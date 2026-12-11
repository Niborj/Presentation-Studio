"""Variety across decks: the studio remembers what it built lately and steers the next deck away from it.

Every CLI build records a fingerprint of the deck (look, arc, the running order of archetypes, the layout variants,
how it opens and how it closes) in `state/history.jsonl`. `./cps plan` reads it to suggest a look and an arc that
have not been used lately, and the build's QA warns when a new deck reads like a recent one (`variety.recent`).
Rebuilding the same deck replaces its own record, so a deck is never compared with itself.

    CPS_HISTORY=/path/to/history.jsonl   use another history file (tests, a shared team history)
"""
from __future__ import annotations

import json
import os
import time
from difflib import SequenceMatcher
from pathlib import Path

from .core import SKILL_ROOT
from .validate.result import Check

# looks that suit each mode, best first: the planner picks the first one not used lately
MODE_LOOKS = {
    "executive": ["obsidian", "boardroom", "graphite", "horizon", "editorial", "brief"],
    "pitch": ["aurora", "horizon", "contour", "graphite", "momentum", "pulse", "obsidian"],
    "keynote": ["momentum", "horizon", "pulse", "aurora", "editorial"],
    "strategy": ["daylight", "contour", "schematic", "brief", "editorial", "obsidian"],
    "technical": ["signal", "schematic", "graphite", "boardroom", "pulse", "obsidian"],
    "training": ["daylight", "schematic", "pulse", "brief", "contour"],
    "proposal": ["brief", "daylight", "contour", "schematic", "boardroom", "graphite"],
    "review": ["graphite", "obsidian", "horizon", "contour", "daylight", "signal"],
    "readout": ["signal", "schematic", "graphite", "relief", "daylight", "obsidian"],
    "competitive": ["aurora", "graphite", "pulse", "obsidian", "signal", "horizon"],
    "workshop": ["schematic", "daylight", "contour", "relief", "brief", "pulse"],
    "launch": ["momentum", "pulse", "aurora", "horizon", "relief", "editorial"],
}


def history_path() -> Path:
    return Path(os.environ.get("CPS_HISTORY") or SKILL_ROOT / "state" / "history.jsonl")


def load(path: Path | None = None) -> list[dict]:
    p = path or history_path()
    if not p.exists():
        return []
    out = []
    for line in p.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def seed_of(meta: dict) -> int:
    """The deck's own seed: `meta.seed` when it is a number, else a hash of `meta.seed` or the title."""
    import zlib
    return int(meta["seed"]) if str(meta.get("seed", "")).lstrip("-").isdigit() else \
        zlib.crc32(str(meta.get("seed") or meta.get("title") or "deck").encode())


def form_keys(rec: dict) -> list[str]:
    """Every form a recorded deck used, as "archetype:variant". Slides recorded without a variant (decks built before
    1.26) used their archetype's original composition."""
    from .compose.archetypes.base import VARIANTS
    if rec.get("forms"):
        return list(rec["forms"])
    seen = list(rec.get("variants") or [])
    named = {v.split(":")[0] for v in seen}
    return seen + [f"{a}:{VARIANTS[a][0]}" for a in dict.fromkeys(rec.get("archetypes") or []) if a in VARIANTS and a not in named]


def avoid_from(past: list[dict]) -> dict:
    """What the next deck should steer away from: every form and style choice of the last decks, weighted by how
    recently (the last deck 1, the one before 1/2, then 1/3...) - a form two recent decks used weighs their sum."""
    out: dict = {}
    for i, rec in enumerate(reversed(past)):
        w = 1.0 / (i + 1)
        keys = set(form_keys(rec)) | {f"dna.{k}:{v}" for k, v in (rec.get("dna") or {}).items()}
        for k in keys:
            out[k] = round(out.get(k, 0.0) + w, 3)
    return out


def deal(spec: dict, spec_path: Path | None = None, out: Path | None = None, history: Path | None = None,
         reshuffle: bool = False, n: int = 6) -> dict:
    """The hand a deck plays: its seed, what to avoid, and whether it keeps the classic chooser.

    A deck is dealt once. Its first build looks at the last `n` decks in the history and steers away from the forms
    and style choices they used; the deal is stored in the deck's manifest and its history record, and every rebuild
    plays it again, so a deck's layouts do not move while it is being edited. `--reshuffle` deals again. A deck first
    built before 1.26 has no stored deal: it keeps the classic chooser, so it rebuilds as it was, until
    `meta.variety: fresh` moves it onto the deal. `meta.variety: classic` asks for the classic chooser outright;
    changing `meta.seed` deals again."""
    meta = spec.get("meta", {})
    base = seed_of(meta)
    want = str(meta.get("variety", "")).lower()
    fid = str(Path(spec_path).resolve()) if spec_path else meta.get("title", "")
    if want == "classic":
        return {"seed": base, "base": base, "classic": True, "avoid": {}}
    if not reshuffle:
        prev = None
        man = (Path(out) / "presentation-source" / "manifest.json") if out else None
        if man is not None and man.exists():
            try:
                old = json.loads(man.read_text())
                if (old.get("meta") or {}).get("title") == meta.get("title"):
                    prev = old.get("variety") or {"classic": True}
                    prev = {**prev, "look": (old.get("meta") or {}).get("look")}
            except ValueError:
                prev = None
        if prev is None and history is not None:
            rec = next((r for r in load(history) if r.get("id") == fid), None)
            if rec is not None:
                prev = rec.get("deal") or {"classic": True}
                prev = {**prev, "forms": rec.get("forms"), "dna": rec.get("dna"), "look": rec.get("look")}
        if prev is not None and prev.get("classic"):
            if want != "fresh":                          # `fresh` moves an older deck onto the deal, once
                return {"seed": base, "base": base, "classic": True, "avoid": {}}
        elif prev is not None:
            if prev.get("base", base) == base:
                # the hand itself comes back too, not just the seed it was dealt from: a layout added to the studio
                # after this deck was made must not move the deck's slides when it is next rebuilt
                return {"seed": int(prev.get("seed", base)), "base": base, "classic": False, "avoid": dict(prev.get("avoid") or {}),
                        "kept": {"forms": list(prev.get("forms") or []), "dna": dict(prev.get("dna") or {}),
                                 "look": prev.get("look")}}
    seed = base
    if reshuffle:
        import zlib
        seed = zlib.crc32(f"{base}:{time.time()}".encode())
    past = recent(fid, n=n, path=history) if history is not None else []
    return {"seed": seed, "base": base, "classic": False, "avoid": avoid_from(past)}


def fingerprint(spec: dict, manifest: dict, spec_path: Path | None = None) -> dict:
    from .validate.voice import _shape
    meta = spec.get("meta", {})
    slides = manifest["slides"]
    arch = [s["archetype"].split(":")[0] for s in slides]
    title_head = next((e.get("text") for e in slides[0]["elements"] if e["name"] in ("Headline", "Title")), "") if slides else ""
    var = manifest.get("variety") or {}
    return {
        **({"deal": {k: var[k] for k in ("seed", "base", "classic", "avoid") if k in var}, "dna": var.get("dna") or {},
            # every form the deck was dealt, the originals included: a slide that drew its type's first layout
            # records no variant of its own, and left out here it would look unused to the next deck's deal
            "forms": list(var.get("forms") or [f"{s['archetype'].split(':')[0]}:{s['variant']}" for s in slides
                                                if s.get("variant")])} if var else {}),
        "id": str(Path(spec_path).resolve()) if spec_path else meta.get("title", ""),
        "at": time.strftime("%Y-%m-%d %H:%M"),
        "title": meta.get("title", ""),
        "mode": meta.get("mode", "executive"),
        "look": meta.get("look") or "",
        "arc": meta.get("arc", ""),
        "archetypes": arch,
        "variants": [f"{s['archetype'].split(':')[0]}:{s['variant']}" for s in slides if s.get("variant")],
        "opens": arch[1:4],
        "closes": arch[-2:],
        "title_shape": _shape(title_head or "") or "plain",
    }


def record(fp: dict, path: Path | None = None, keep: int = 60) -> None:
    """Add (or replace) this deck's fingerprint; the history keeps the last `keep` decks."""
    p = path or history_path()
    rows = [r for r in load(p) if r.get("id") != fp["id"]] + [fp]
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows[-keep:]))


def recent(exclude_id: str | None = None, n: int = 8, path: Path | None = None) -> list[dict]:
    return [r for r in load(path) if r.get("id") != exclude_id][-n:]


def similarity(a: dict, b: dict) -> float:
    """How alike two running orders are (0-1): the archetype sequence, weighted with how they open and close."""
    seq = SequenceMatcher(None, a["archetypes"], b["archetypes"]).ratio()
    ends = (a["opens"] == b["opens"]) * 0.5 + (a["closes"] == b["closes"]) * 0.5
    return round(0.75 * seq + 0.25 * ends, 2)


def check_recent(fp: dict, past: list[dict]) -> list[Check]:
    """QA against what was built lately: a deck that reads like a recent one is a template, not a story."""
    out: list[Check] = []
    if not past:
        return [Check("variety.recent", "info", "no recent decks to compare with yet")]
    worst = max(past, key=lambda r: similarity(fp, r))
    sim = similarity(fp, worst)
    if sim >= 0.7:
        out.append(Check("variety.recent", "warn", f"this deck's running order is {sim:.0%} like '{worst['title']}' "
                         f"({worst['at']}) - try another arc or reorder the middle (./cps plan --mode {fp['mode']} "
                         "lists the arcs)", [" ".join(worst["archetypes"][:12])]))
    same_mode = [r for r in past if r.get("mode") == fp["mode"]][-2:]
    if fp["look"] and len(same_mode) == 2 and all(r.get("look") == fp["look"] for r in same_mode):
        out.append(Check("variety.recent", "warn", f"the last two {fp['mode']} decks also used the '{fp['look']}' look - "
                         f"choose another unless the audience needs it (./cps plan suggests one)"))
    if fp["title_shape"] != "plain" and sum(r.get("title_shape") == fp["title_shape"] for r in past[-4:]) >= 2:
        out.append(Check("variety.recent", "warn", f"recent title slides were also built as {fp['title_shape']} - "
                         "give this one a different shape"))
    # the hand itself: layouts and style choices a recent deck already showed (1.26)
    if fp.get("forms") or fp.get("dna"):
        share, shared, like = max(((*reuse(fp, r), r) for r in past[-4:]), key=lambda t: t[0])
        if share >= 0.6 and len(shared) >= 4:
            out.append(Check("variety.recent", "warn", f"{share:.0%} of this deck's layouts and style choices were also in "
                             f"'{like['title']}' ({like['at']}) - rebuild with --reshuffle for another hand, or set "
                             "`variant:` on the slides that matter", shared[:10]))
    if not out:
        share = max((reuse(fp, r)[0] for r in past[-4:]), default=0.0) if (fp.get("forms") or fp.get("dna")) else None
        out.append(Check("variety.recent", "pass", f"reads differently from the last {len(past)} decks "
                         f"(closest running order: '{worst['title']}', {sim:.0%}"
                         + (f"; layouts shared with any of the last four: {share:.0%} at most" if share is not None else "") + ")"))
    return out


def reuse(fp: dict, rec: dict) -> tuple[float, list[str]]:
    """How much of this deck's hand a recent deck already played: the share of its dealt choices (the form of every
    archetype that has more than one, and each DNA choice) that the other deck made too, and the ones shared."""
    from .compose.archetypes.base import EXPLICIT, VARIANTS
    mine = {f for f in set(form_keys(fp)) if len(VARIANTS.get(f.split(":")[0], ())) + len(EXPLICIT.get(f.split(":")[0], ())) > 1}
    charts = "chart" in (fp.get("archetypes") or [])       # the chart manner only counts in a deck that has a chart
    mine |= {f"dna.{k}:{v}" for k, v in (fp.get("dna") or {}).items() if k != "drift" and (k != "chart" or charts)}
    theirs = set(form_keys(rec)) | {f"dna.{k}:{v}" for k, v in (rec.get("dna") or {}).items()}
    if not mine:
        return 0.0, []
    shared = sorted(mine & theirs)
    return round(len(shared) / len(mine), 2), shared


def suggest_archetypes(past: list[dict], n: int = 6) -> dict:
    """Slide types worth reaching for (no recent deck used them) and worn ones (most recent decks did): the planner
    passes both on, so the running order itself varies and not only how each slide is drawn."""
    from .compose.archetypes import CATALOG
    recent_ = past[-n:]
    used = [set(r.get("archetypes") or []) for r in recent_]
    skip = {"title", "closing", "section", "template_slide", "screen", "demo", "device", "source_page", "image_ring",
            "photo_split", "zoom_focus", "build_step", "team", "topology", "sequence"}     # dictated by the material
    fresh = [a for a, e in CATALOG.items() if a not in skip and not any(a in u for u in used)]
    worn = {a: f"in {sum(a in u for u in used)} of the last {len(used)} decks" for a in CATALOG
            if a not in skip and len(used) >= 3 and sum(a in u for u in used) >= max(3, 0.7 * len(used))}
    return {"fresh": fresh, "worn": worn}


def suggest_look(mode: str, past: list[dict]) -> tuple[str, list[str]]:
    """The first look that suits the mode and was not used in the last three decks, and the rest of the fit list."""
    fit = MODE_LOOKS.get(mode, MODE_LOOKS["executive"])
    used = [r.get("look") for r in past[-3:]]
    pick = next((lk for lk in fit if lk not in used), fit[0])
    return pick, [lk for lk in fit if lk != pick]


def suggest_arc(mode: str, arcs: dict, past: list[dict]) -> str:
    """The arc that reads least like the last three decks of the mode: one a recent deck named is out, and
    otherwise each arc's running order is compared with what those decks actually did (decks built before arcs
    had names still count)."""
    recent_mode = [r for r in past if r.get("mode") == mode][-3:]

    def score(name):
        seq = [beat[1][0] for beat in arcs[name][1]]
        named = any(r.get("arc") == name for r in recent_mode)
        like = max((SequenceMatcher(None, seq, r["archetypes"]).ratio() for r in recent_mode), default=0.0)
        return (named, round(like, 2))
    return min(arcs, key=score)


def _is_studio_test(title: str) -> bool:
    """The studio's own examples and checks are not decks anyone presented."""
    import re
    if re.match(r"^(look: |look showcase|signature compositions|pulse look|transition verification|hero moments|"
                r"embedded motion|rise test|smoke|video check|variants)", title, re.I):
        return True
    from .core import SKILL_ROOT
    import yaml
    for spec in (SKILL_ROOT / "examples").glob("*/*.yaml"):
        try:
            if (yaml.safe_load(spec.read_text()).get("meta") or {}).get("title") == title:
                return True
        except Exception:
            continue
    return False


def backfill(roots: list[Path], path: Path | None = None) -> int:
    """Learn from decks built before the history existed: every `presentation-source/manifest.json` under the
    folders (with its copied spec) becomes one record - the newest build of each spec wins."""
    import yaml
    found = {}
    for r in roots:
        for man_p in Path(r).rglob("presentation-source/manifest.json"):
            spec_p = man_p.parent / "deck-spec.yaml"
            try:
                man = json.loads(man_p.read_text())
                spec = yaml.safe_load(spec_p.read_text()) if spec_p.exists() else {"meta": man.get("meta", {})}
            except Exception:
                continue
            meta = {**(spec.get("meta") or {}), **{k: v for k, v in (man.get("meta") or {}).items() if v}}
            if not meta.get("title") or len(man.get("slides") or []) < 8 or _is_studio_test(meta["title"]):
                continue                                    # smoke tests, look previews and the skill's own examples
            key = meta["title"]
            mt = man_p.stat().st_mtime
            if key in found and found[key][0] >= mt:
                continue
            fp = fingerprint({**spec, "meta": meta}, man)
            fp["id"], fp["at"] = f"import:{key}", time.strftime("%Y-%m-%d %H:%M", time.localtime(mt))
            if not fp["look"]:
                from .compose.looks import MODE_LOOK
                fp["look"] = MODE_LOOK.get(fp["mode"], "obsidian")
            found[key] = (mt, fp)
    for _, fp in sorted(found.values(), key=lambda t: t[0]):
        record(fp, path)
    return len(found)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="The studio's deck history (what the next deck should not repeat).")
    ap.add_argument("--import", dest="imp", nargs="+", type=Path, help="learn from decks built earlier under these folders")
    a = ap.parse_args(argv)
    if a.imp:
        print(f"imported {backfill(a.imp)} decks into {history_path()}")
    for r in load()[-12:]:
        print(f"{r['at']}  {r['mode']:9s} {r.get('arc') or '-':22s} {r.get('look'):10s} {r['title'][:60]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
