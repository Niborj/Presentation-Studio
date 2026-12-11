"""Build a Cato deck from a deck spec.

    python -m cps.build deck.yaml --out ./output [--no-render] [--movie [--keep-movie]]

Outputs (in --out):
  presentation.pptx          editable, animated deck (primary deliverable)
  presentation-preview.pdf   static preview rendered by PowerPoint
  slide-contact-sheet.png    overview with archetype + motion badges
  qa-report.md               design, compatibility and animation validation
  presentation-source/       spec, manifest, read-back, renders, sources - everything to rebuild
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from .compose.archetypes import CATALOG, resolve, select
from .compose.archetypes.base import Ctx
from .compose.deck import Deck
from .core import tokens
from .validate import content as vcontent
from .validate import motion as vmotion
from .validate import package as vpackage
from .validate import report as vreport
from .validate import visual as vvisual
from .validate import voice as vvoice
from .validate.result import Check, summarize

MODES = {  # presets: theme, motion intensity, build trigger
    "executive": {"theme": "dark", "motion": "subtle", "trigger": "auto"},
    "pitch": {"theme": "dark", "motion": "standard", "trigger": "auto"},
    "keynote": {"theme": "dark", "motion": "cinematic", "trigger": "click"},
    "strategy": {"theme": "light", "motion": "subtle", "trigger": "auto"},
    "technical": {"theme": "dark", "motion": "standard", "trigger": "click"},
    "training": {"theme": "light", "motion": "standard", "trigger": "click"},
    # 2.0: six more deck types (references/storytelling-rules.md)
    "proposal": {"theme": "light", "motion": "subtle", "trigger": "auto"},        # an RFP or RFI response: read closely, often printed
    "review": {"theme": "dark", "motion": "standard", "trigger": "auto"},         # a quarterly or account review: numbers against targets
    "readout": {"theme": "dark", "motion": "standard", "trigger": "click"},       # results of a pilot, proof of concept or assessment
    "competitive": {"theme": "dark", "motion": "standard", "trigger": "auto"},    # an internal brief on an alternative
    "workshop": {"theme": "light", "motion": "standard", "trigger": "click"},     # a working session: the room does something with each slide
    "launch": {"theme": "dark", "motion": "cinematic", "trigger": "click"},       # a product launch or what's-new briefing
}
LIMITATIONS = [
    "Archivo and Inter are referenced by name, not embedded: presenting machines need them installed "
    "(free, SIL OFL - assets/fonts) or PowerPoint substitutes a fallback face. PowerPoint for Mac can embed them via "
    "Preferences > Save > Embed fonts before sending.",
    "Morph needs PowerPoint 2019, 2021, 365 (Windows/Mac) or PowerPoint for the web; older versions show the "
    "fallback Fade that is written alongside every Morph.",
    "Tables animate as a single object - PowerPoint has no native per-row table animation.",
    "Animation QA proves PowerPoint parses every effect, target and transition as planned (read-back) and checks the "
    "plan itself (motion.plan); it does not judge whether the motion is tasteful - present the deck, or build once "
    "with --movie to watch it.",
]


def load_spec(path: Path) -> dict:
    text = path.read_text()
    if path.suffix.lower() in (".yaml", ".yml"):
        import yaml
        return yaml.safe_load(text)
    return json.loads(text)


MEDIA_KEYS = ("image", "screenshot", "background", "photo", "video", "poster", "logo")


def _resolve_media(spec: dict, spec_path: Path) -> None:
    """Relative media paths in slides resolve against the spec's folder, then the skill folder."""
    from .core import SKILL_ROOT
    for s in spec.get("slides", []):
        for k in MEDIA_KEYS:
            v = s.get(k)
            if not isinstance(v, str) or not v or Path(v).is_absolute() or not Path(v).suffix:
                continue
            for base in (spec_path.parent, SKILL_ROOT, Path.cwd()):
                if (base / v).exists():
                    s[k] = str((base / v).resolve())
                    break
        # media inside a slide's lists: a person's photo, a device's screenshot, a device layer's screen
        for key, field in (("people", "photo"), ("devices", "image"), ("layers", "image")):
            for item in s.get(key, []) if isinstance(s.get(key), list) else []:
                v = item.get(field) if isinstance(item, dict) else None
                if isinstance(v, str) and v and not Path(v).is_absolute():
                    hit = next((b / v for b in (spec_path.parent, SKILL_ROOT, Path.cwd()) if (b / v).exists()), None)
                    if hit:
                        item[field] = str(hit.resolve())
        if isinstance(s.get("images"), list):
            out = []
            for v in s["images"]:
                hit = next((b / v for b in (spec_path.parent, SKILL_ROOT, Path.cwd()) if not Path(v).is_absolute() and (b / v).exists()), None)
                out.append(str(hit.resolve()) if hit else v)
            s["images"] = out


class SlideError(ValueError):
    """A slide whose content its slide type could not draw: said in plain words, with the slide and the field."""

    def __init__(self, index: int, archetype: str, err: Exception):
        if isinstance(err, KeyError):
            why = f"it needs a field called {err.args[0]!r} that is not there (perhaps inside one of its items)"
        else:
            why = f"one of its fields is not in the shape this slide type expects ({type(err).__name__}: {err})"
        super().__init__(f"Slide {index} ({archetype}) could not be drawn: {why}. Check its fields against the "
                         f"`{archetype}` section of references/archetypes.md. Set CPS_TRACE=1 to see the full error.")
        self.slide, self.archetype = index, archetype


def validate_spec(spec: dict) -> list[Check]:
    out = []
    for i, s in enumerate(spec.get("slides", []), 1):
        a = resolve(s.get("archetype", "auto"))
        if a == "auto":
            continue
        if a not in CATALOG:
            out.append(Check("spec.archetype", "fail", f"unknown archetype '{a}'", list(CATALOG), i))
            continue
        miss = [f for f in CATALOG[a]["required"] if not any(x in s for x in f.split("|"))]   # "a|b": either field
        if miss:
            out.append(Check("spec.fields", "fail", f"{a} is missing {miss}", [], i))
    return out


def compose(spec: dict, deal: dict | None = None) -> tuple[Deck, Ctx, list]:
    """Compose the deck. `deal` (variety.deal) is the hand this deck plays: its seed, what the last decks used and
    so should be avoided, and whether it keeps the classic chooser; without one the deck is dealt from its title."""
    meta = spec.get("meta", {})
    mode = meta.get("mode", "executive")
    preset = MODES.get(mode, MODES["executive"])
    from .compose import looks as _looks
    look = None if meta.get("look") == "none" else _looks.get(meta.get("look"), mode)
    theme = meta.get("theme") or (look.theme if look else preset["theme"])

    motion_level = meta.get("motion", preset["motion"])
    from .compose import i18n
    i18n.use(meta.get("language"))
    from .core import set_strict_type
    set_strict_type(bool(look and look.strict))      # the Cato Official look sets the Hub's three type styles only
    deck = Deck(theme, look=look, motion=motion_level)
    deck.icons = "official" if str(meta.get("icons", "")).lower() == "official" else "matched"
    ctx = Ctx(deck, motion=motion_level, trigger=meta.get("trigger", preset["trigger"]), mode=mode, theme=theme)
    # the variety seed: which layout variants this deck gets (stable across rebuilds; `meta.seed` to reshuffle)
    from . import variety
    from .compose.archetypes.base import deal_dna
    deal = deal or {"seed": variety.seed_of(meta), "classic": str(meta.get("variety", "")).lower() == "classic", "avoid": {}}
    ctx.seed, ctx.classic, ctx.avoid = int(deal["seed"]), bool(deal.get("classic")), dict(deal.get("avoid") or {})
    kept = deal.get("kept") or {}
    if kept and kept.get("look") in (None, look.name if look else "none"):   # a restyle (--look) is dealt for its new look
        for f in kept.get("forms") or []:
            a_, _, v_ = str(f).partition(":")
            ctx.replay.setdefault(a_, []).append(v_)
        ctx.kept_dna = dict(kept.get("dna") or {})
    # the deck's DNA: corner style, frame mark, progress device, title composition, where the light starts
    deck.dna = deal_dna(ctx, look, meta)

    slides = spec["slides"]
    # a chapter starts at a section divider, or at a content slide that names one (`chapter:`) when
    # the running order has no room for dividers - both give the eyebrow and the Pulse rhythm
    ctx.section_count = sum(1 for s in slides if resolve(s.get("archetype", "")) == "section" or s.get("chapter"))
    # cinematic continuity: the Cato Ring never leaves the stage - a small anchor on content
    # slides that Morphs into every hero ring and back (meta.continuity overrides)
    continuity = meta.get("continuity", ctx.motion == "cinematic")
    # the appendix: from a divider marked `appendix: true` (or titled Appendix, Anexo, Annexe...) to the end - reference
    # pages after the close, reached from an index on that divider (compose/appendix.py)
    from .compose import appendix
    opens = appendix.start(slides, resolve)
    loose = appendix.loose(slides, resolve) if opens is None else None    # reference pages after the close, no divider
    prev: list[str] = []
    expanded = []
    for i, s in enumerate(slides, 1):
        s = dict(s)
        a = resolve(s.get("archetype", "auto"))
        if a == "auto":
            a = select(s, prev)
            s["_auto"] = True
        if opens is not None and i - 1 >= opens:
            s["_appendix"] = "divider" if i - 1 == opens else "page"
        elif loose is not None and i - 1 >= loose:
            s["_appendix"] = "page"
        if a == "section" or s.get("chapter"):
            ctx.section_index += 1
        deck.section = (ctx.section_index, ctx.section_count)
        if s.get("chapter") and a != "section":
            from .compose.canvas import plain as _plain
            deck.chapter = (ctx.section_index, _plain(s["chapter"]))

        ctx.slide_no = len(deck.slides) + 1
        saved = (ctx.motion, ctx.trigger)
        ctx.motion = s.get("motion", ctx.motion)
        ctx.trigger = s.get("trigger", ctx.trigger)
        try:
            recs = CATALOG[a]["fn"](s, ctx)
        except (KeyError, TypeError, IndexError, AttributeError) as e:
            raise SlideError(i, a, e) from e
        ctx.motion, ctx.trigger = saved
        recs = recs if isinstance(recs, list) else [recs]
        for r in recs:
            has_ring = any(e.name == "!!Ring Hero" for e in r.canvas.elements)
            if continuity and not has_ring and a not in ("template_slide",) and r.canvas.ring_ok:
                # (2.1: never on a green surface, where the Cato Green Ring would vanish)
                # the corner belongs to the folio (Editorial, Brief) or the bezel (Graphite) in some looks: step left of it
                lk = deck.look
                ax, ay = (11.85, 0.74) if lk is not None and (lk.watermark or lk.bezel) else (12.5, 0.88)
                r.canvas.ring(ax, ay, 0.34, name="!!Ring Hero", color=r.canvas.s["brand"], role="ring")
                prev_rec = deck.slides[r.index - 2] if r.index > 1 else None
                if prev_rec and prev_rec.archetype in ("title", "section", "statement", "quote", "image_ring") \
                        and ctx.motion == "cinematic" and "transition" not in s:
                    r.transition, r.transition_ms = "morph", 1300

            r.spec_id = s.get("id", f"s{i}")
            r.notes = s.get("notes", "")
            r.facts = s.get("facts", [])
            if s.get("detail") and not s.get("_appendix"):
                r.meta["detail"] = s["detail"]               # its footer links to that appendix page (appendix.furnish)
            if s.get("_appendix"):
                r.meta["appendix"] = s["_appendix"] if r is recs[0] else "page"
                r.meta["appendix_label"] = (s.get("kicker"), s.get("headline")) if r is recs[0] else (None, None)
            if "transition" in s and r is recs[-1]:
                r.transition = s["transition"]
                r.meta["transition_fixed"] = True

            if "transition_ms" in s:
                r.transition_ms = s["transition_ms"]
            if ctx.motion == "none" and r.transition == "morph":
                r.transition = "fade"
            expanded.append(s)
        prev.append(a)
        ctx.prev_archetype = a
    if opens is not None or loose is not None:
        appendix.furnish(deck, ctx)
    spec["_expanded_slides"] = expanded
    return deck, ctx, expanded


def build(spec_path: Path, out: Path, render: bool = True, movie: bool = False, readback: bool = True,
          look: str | None = None, keep_movie: bool = False, history: Path | None = None, reshuffle: bool = False) -> dict:
    t0 = time.time()
    spec = load_spec(spec_path)
    if look:                                   # restyle without editing the spec
        spec.setdefault("meta", {})["look"] = look
    _resolve_media(spec, spec_path)
    out.mkdir(parents=True, exist_ok=True)
    src = out / "presentation-source"
    src.mkdir(exist_ok=True)
    checks: list[Check] = validate_spec(spec)
    if any(c.status == "fail" for c in checks):
        for c in checks:
            print(f"[{c.status}] slide {c.slide}: {c.message}", file=sys.stderr)
        raise SystemExit(2)
    meta = spec.get("meta", {})
    from . import variety
    deal = variety.deal(spec, spec_path, out, history, reshuffle=reshuffle)
    deck, ctx, _ = compose(spec, deal)
    pptx = out / "presentation.pptx"
    deck.save(pptx)
    manifest = deck.manifest()
    # the hand this deck was dealt: a rebuild plays the same one, so its layouts stay where they are
    manifest["variety"] = {**{k: v for k, v in deal.items() if k != "kept"}, "dna": dict(deck.dna), "forms": list(ctx.forms)}
    manifest["meta"] = {**meta, "theme": ctx.theme, "motion": ctx.motion if "motion" not in meta else meta["motion"],
                        "look": deck.look.name if deck.look else "none"}
    (src / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str))
    shutil.copy2(spec_path, src / ("deck-spec" + spec_path.suffix))
    if look:   # the copy must rebuild the same deck: record the override in it
        import yaml
        raw = load_spec(spec_path)
        raw.setdefault("meta", {})["look"] = look
        (src / "deck-spec.yaml").write_text(yaml.safe_dump(raw, sort_keys=False, allow_unicode=True))
        if spec_path.suffix.lower() not in (".yaml", ".yml"):
            (src / ("deck-spec" + spec_path.suffix)).unlink()
    from .core import SKILL_ROOT

    for s in spec.get("sources", []) or []:
        p = s.get("path")
        cand = [Path(p), spec_path.parent / p, SKILL_ROOT / p] if p else []
        hit = next((c for c in cand if c.exists()), None)
        if hit:
            (src / "sources").mkdir(exist_ok=True)
            shutil.copy2(hit, src / "sources" / hit.name)

    log = [f"composed {manifest['slide_count']} slides in {time.time() - t0:.1f}s"]

    # structural QA
    checks += vpackage.check_package(pptx)
    allowed = {f["name"] for f in tokens()["typography"]["families"].values()}
    checks += vpackage.check_fonts(pptx, allowed, strict=bool(deck.look and deck.look.strict))
    checks += vvisual.check_slides(manifest, ctx.mode, spec)      # the spec: density counts the writer's words only
    checks += vvisual.check_brand_colors(pptx)
    checks += vvisual.check_ring(pptx, manifest, strict=bool(deck.look and deck.look.strict))
    checks += vcontent.check_content(spec, manifest)
    checks += vvoice.check_voice(spec, manifest)
    checks += vmotion.check_plan(manifest)          # motion proof without a movie: milliseconds, no disk
    if history is not None:
        # variety across decks: compare with what the studio built lately, then remember this deck
        fp = variety.fingerprint({**spec, "meta": manifest["meta"]}, manifest, spec_path)
        checks += variety.check_recent(fp, variety.recent(fp["id"], path=history))
        variety.record(fp, history)

    outputs = {"presentation.pptx": "editable, animated deck"}
    from .render import powerpoint
    if render and powerpoint.available():
        from .render import raster
        pdf = out / "presentation-preview.pdf"
        try:
            powerpoint.export_pdf(pptx, pdf)
        except powerpoint.PowerPointTimeout as err:
            checks.append(Check("render.powerpoint", "warn", f"PowerPoint did not finish the PDF export ({err}) - no "
                                "render, read-back or render-clarity check; rebuild once PowerPoint is free"))
            log.append(f"PDF export gave up: {err}")
            pdf = None
            readback = movie = False                # the same stuck PowerPoint would hold these too
        if pdf:
            pngs = raster.pdf_to_pngs(pdf, src / "renders")
            raster.contact_sheet(pngs, manifest, out / "slide-contact-sheet.png",
                                 title=meta.get("title", "Cato presentation"))
            checks += vvisual.check_renders(pngs, manifest)
            checks += vvisual.check_clarity(pngs, manifest)
            outputs["presentation-preview.pdf"] = "static preview rendered by PowerPoint"
            outputs["slide-contact-sheet.png"] = "overview with archetype and motion badges"
            log.append(f"rendered PDF/PNG in {time.time() - t0:.1f}s")
        if readback:
            rb, why = None, ""
            try:
                rb = powerpoint.readback(pptx)
            except powerpoint.PowerPointTimeout as err:
                why = str(err)                      # a stuck PowerPoint stays stuck: no retry, keep the report
            except RuntimeError as err:
                # -1728 / -2753 mid-read: another process drove PowerPoint at the same moment; one calm retry
                log.append(f"read-back retried after: {str(err)[-120:]}")
                time.sleep(15)
                try:
                    rb = powerpoint.readback(pptx)
                except RuntimeError as err2:
                    why = str(err2)[-160:]
            if rb is None:
                # the deck, PDF and renders are already written and checked; say what went unchecked, not crash
                checks.append(Check("motion.readback", "warn", f"PowerPoint did not finish reading the deck back "
                                    f"({why}) - transitions, animation steps and PowerPoint's own text measurements "
                                    "went unchecked; rebuild once PowerPoint is free"))
                log.append(f"read-back gave up: {why}")
            else:
                (src / "powerpoint-readback.json").write_text(json.dumps(rb, indent=1))
                checks += vmotion.check_readback(manifest, rb)
                checks += vvisual.check_readback_layout(manifest, rb)
                log.append(f"read back from PowerPoint in {time.time() - t0:.1f}s")
        if movie:
            mp4 = src / "motion-check.mp4"
            powerpoint.export_movie(pptx, mp4)
            if not mp4.exists() or mp4.stat().st_size < 10_000:
                # an export that hung (or met another session driving PowerPoint) leaves an empty file: report it
                checks.append(Check("motion.movie", "fail", "PowerPoint wrote an empty movie (the export hung or was "
                                    "interrupted); rebuild with --movie once no other build is running"))
                log.append("movie export produced an empty file")
            else:
                info = vmotion.movie_motion(mp4, src / "motion-frames")
                (src / "motion-check.json").write_text(json.dumps({k: v for k, v in info.items() if k != "diffs"}, indent=1))
                checks += vmotion.check_movie(info, manifest)
                vmotion.motion_strip(src / "motion-frames", info, src / "motion-strip.png")
                shutil.rmtree(src / "motion-frames", ignore_errors=True)
                if keep_movie:
                    outputs["presentation-source/motion-check.mp4"] = "PowerPoint-rendered movie of every transition and animation"
                else:
                    mp4.unlink(missing_ok=True)             # the strip and the numbers are the evidence; the MP4 is ~200 MB
                outputs["presentation-source/motion-strip.png"] = "frames sampled inside every motion window of the movie"

                log.append(f"movie export + motion analysis in {time.time() - t0:.1f}s")
    elif render:
        checks.append(Check("render.powerpoint", "warn", "Microsoft PowerPoint not found - no PDF/PNG render, read-back or render-clarity check"))
    outputs["presentation-source/"] = "spec, manifest, read-back, renders and sources to rebuild or edit"
    outputs["qa-report.md"] = "this report"
    (src / "qa.json").write_text(json.dumps([c.as_dict() for c in checks], indent=1))
    vreport.write(out / "qa-report.md", title=meta.get("title", "Cato presentation"), checks=checks, manifest=manifest,
                  outputs=outputs, limitations=LIMITATIONS, warnings=ctx.warnings,
                  meta={"mode": ctx.mode, "motion": ctx.motion, "trigger": ctx.trigger, "theme": ctx.theme})
    log.append(f"done in {time.time() - t0:.1f}s")
    (src / "build.log").write_text("\n".join(log))
    # the composers' own notes (a layout asked for that could not hold the content and what was drawn instead, a slide
    # left without its screenshot): not QA failures or warnings, but the author has to read them, so the terminal
    # summary carries them too, not only qa-report.md (2.0 trials: "warn 0" while a fallback note sat in the report)
    notes = list(dict.fromkeys(ctx.warnings))
    res = {"out": str(out), "summary": {**summarize(checks), "notes": len(notes)}, "seconds": round(time.time() - t0, 1),
           "fails": [f"slide {c.slide}: {c.message}" if c.slide else c.message for c in checks if c.status == "fail"],
           "warns": [f"slide {c.slide}: {c.message}" if c.slide else c.message for c in checks if c.status == "warn"],
           "notes": notes}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--no-render", action="store_true", help="skip PowerPoint PDF/PNG render and read-back")
    ap.add_argument("--no-readback", action="store_true")
    ap.add_argument("--movie", action="store_true", help="also export an MP4 through PowerPoint and frame-check it (slow, "
                    "~1 min per deck; not needed - the read-back and motion.plan prove the motion)")
    ap.add_argument("--keep-movie", action="store_true", help="with --movie: keep the MP4 (deleted after analysis otherwise)")
    ap.add_argument("--no-history", action="store_true", help="do not compare with or record into the studio's deck history")
    ap.add_argument("--reshuffle", action="store_true", help="deal this deck a new hand: other layouts, corner style, frame "
                    "mark and progress device than its last build (a rebuild otherwise keeps them)")
    ap.add_argument("--look", help="override meta.look: obsidian | aurora | momentum | signal | daylight | editorial | pulse | "
                    "boardroom | horizon | contour | graphite | schematic | brief | relief | official (Cato Official) | none")
    a = ap.parse_args(argv)
    try:
        res = build(a.spec, a.out, render=not a.no_render, movie=a.movie or a.keep_movie, readback=not a.no_readback,
                    look=a.look, keep_movie=a.keep_movie,
                    history=None if a.no_history else __import__("cps.variety", fromlist=["x"]).history_path(),
                    reshuffle=a.reshuffle)
    except SlideError as e:
        import os
        if os.environ.get("CPS_TRACE"):
            raise
        print(str(e), file=sys.stderr)
        return 2
    print(json.dumps(res, indent=1))
    return 0 if not res["summary"]["fail"] else 1


if __name__ == "__main__":
    sys.exit(main())
