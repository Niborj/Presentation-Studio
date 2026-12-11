"""Check plug-in forms: build them in every look and say what the QA found.

    python -m cps.formcheck                       every plug-in form, every look, no render
    python -m cps.formcheck table:ledger quote    only these forms (an archetype alone means all its plug-in forms)
    python -m cps.formcheck table --looks signal,daylight --render --out /tmp/forms

A form is built from the samples its module declares (`SAMPLES` in archetypes/forms_*.py: by archetype, or by
(archetype, variant) when a form needs content of its own). Every sample goes in with `variant:` set, so the form
is drawn whether or not the deck would have been dealt it. `--render` also renders through PowerPoint and writes a
contact sheet per look - look at it: the QA proves a form is sound, not that it is handsome.
"""
from __future__ import annotations

import argparse
import importlib
import json
import tempfile
from pathlib import Path

import yaml

from . import build as B
from .compose import looks as _looks
from .compose.archetypes import base
from .compose import archetypes as _arch

# deck-level notes that say nothing about a form. The word budget (content.density) is a writing rule for decks a
# person writes; a form's samples sit at the layout's capacity on purpose, and text.overflow already proves they fit
# (2.0: once density counted the writer's words in list lines and cells, the fullest samples tripped it)
QUIET = ("variety", "narrative", "deck.repetition", "content.density")


def samples() -> dict:
    out: dict = {}
    for name in _arch.FORM_MODULES:
        out.update(getattr(importlib.import_module(f"{_arch.__name__}.{name}"), "SAMPLES", {}))
    return out


def originals() -> dict:
    """Plug-in kinds (2.0): archetype -> the name of the layout its own function draws (None when it has one layout
    and no name for it)."""
    return {k: (base.VARIANTS.get(k) or (None,))[0] for k in base.KINDS}


def forms(names: list[str] | None = None) -> list[tuple[str, str | None]]:
    """Every plug-in layout: the forms registered with @form, and each plug-in kind's own layout."""
    every = sorted(list(base.PLUG) + list(originals().items()), key=lambda k: (k[0], k[1] or ""))
    if not names:
        return every
    out = []
    for n in names:
        a, _, v = n.partition(":")
        hit = [k for k in every if k[0] == a and (not v or k[1] == v)]
        if not hit:
            raise SystemExit(f"no plug-in form '{n}' (have: {', '.join(':'.join(x for x in k if x) for k in every)})")
        out += hit
    return out


def _picked(got: list, pick: int | None) -> list:
    """Every sample of a layout, or only its `pick`-th (the last one when it has fewer)."""
    return got if pick is None or not got else [got[min(pick, len(got) - 1)]]


def spec_for(pairs: list[tuple[str, str]], look: str, dna: dict | None = None, pick: int | None = None) -> dict:
    lib = samples()
    slides = [{"archetype": "title", "headline": "Forms under *test*", "subtitle": f"{look} look"}]
    for a, v in pairs:
        for s in _picked(lib.get((a, v)) or lib.get(a) or [], pick):
            # sample numbers are not claims: one fact per slide keeps the number ledger quiet
            slides.append({"facts": ["Sample content for the form check"], **s, "archetype": a,
                           **({"variant": v} if v else {})})
    slides.append({"archetype": "closing", "headline": "Done"})
    return {"meta": {"title": f"Form check {look}", "mode": "pitch", "look": look, **({"dna": dna} if dna else {})},
            "slides": slides}


def check(pairs: list[tuple[str, str]], look: str, out: Path, render: bool = False, dna: dict | None = None,
          pick: int | None = None) -> dict:
    from .compose import looks as _looks
    from .compose.archetypes.base import STRICT_OFF
    skipped = []
    if _looks.get(look).strict:                  # Cato Official never deals the art-directed layouts: nothing to check
        skipped = [f"{a}:{v}" for a, v in pairs if f"{a}:{v}" in STRICT_OFF]
        pairs = [(a, v) for a, v in pairs if f"{a}:{v}" not in STRICT_OFF]
    spec = spec_for(pairs, look, dna, pick)
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{look}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    res = B.build(p, out / look, render=render, readback=False, history=None)
    report = (out / look / "qa-report.md").read_text()
    man = json.loads((out / look / "presentation-source" / "manifest.json").read_text())
    notes = [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l) and not any(q in l for q in QUIET)]
    composer = []
    if "## Composer notes" in report:
        composer = [l for l in report.split("## Composer notes", 1)[1].split("\n## ", 1)[0].splitlines() if l.startswith("- ")]
    drawn = [(s["archetype"].split(":")[0], s.get("variant")) for s in man["slides"][1:-1]]
    asked = [(s["archetype"], s.get("variant")) for s in spec["slides"][1:-1]]
    fell_back = [f"slide {i + 2}: asked for {a}:{v}, drew {d[1] or 'the original'}" for i, ((a, v), d) in
                 enumerate(zip(asked, drawn)) if d[1] != v]
    return {"look": look, "notes": notes, "composer": composer, "fell_back": fell_back, "out": str(out / look), "res": res,
            "skipped": skipped}


def previews(pairs: list[tuple[str, str]], out: Path, pick: int | None = None, which: int = 0) -> list[Path]:
    """Copy one rendered sample of each form to templates/archetypes/<archetype>-<form>.png: the picture the
    archetype docs show beside the form's name (run after `--render`; `out` is one look's build folder). `which`
    is the sample shown (the first by default; 1 is the typical one of a layout whose samples run least, typical,
    most); with `pick` the deck holds one sample per form and that one is the picture."""
    import shutil
    from .core import SKILL_ROOT
    lib, dest, done, n = samples(), SKILL_ROOT / "templates" / "archetypes", [], 2          # slide 1 is the title
    own = originals()
    for a, v in pairs:
        k = len(_picked(lib.get((a, v)) or lib.get(a) or [], pick))
        at = n + (min(which, k - 1) if k and pick is None else 0)
        render = out / "presentation-source" / "renders" / f"slide-{at:02d}.png"
        if k and render.exists():
            # a plug-in kind's own layout is the kind's picture (<kind>.png); every other form is <kind>-<form>.png
            name = a if a in own and own[a] == v else f"{a}-{v}"
            shutil.copy(render, dest / f"{name}.png")
            done.append(dest / f"{name}.png")
        n += k
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("forms", nargs="*", help="archetype or archetype:variant (default: every plug-in form)")
    ap.add_argument("--looks", default="all", help="comma-separated looks, or all")
    ap.add_argument("--render", action="store_true", help="render through PowerPoint and write a contact sheet per look")
    ap.add_argument("--out", type=Path, help="where to build (default: a temporary folder)")
    ap.add_argument("--dna", help="fix the deck's DNA, e.g. corners=crisp,frame=bar")
    ap.add_argument("--previews", action="store_true", help="with --render: copy each form's first sample (from the first "
                    "look given) to templates/archetypes/ for the archetype docs")
    ap.add_argument("--preview-sample", type=int, default=0, help="with --previews: which sample is the picture (0 the "
                    "first, 1 the typical one)")
    ap.add_argument("--pick", type=int, help="build only this sample of each form (0 the least content, 2 the most): "
                    "one slide per form, for a quick pass over many looks")
    a = ap.parse_args(argv)
    pairs = forms(a.forms)
    names = list(_looks.LOOKS) if a.looks == "all" else [x.strip() for x in a.looks.split(",") if x.strip()]
    out = a.out or Path(tempfile.mkdtemp(prefix="cps-forms-"))
    dna = dict(kv.split("=", 1) for kv in a.dna.split(",")) if a.dna else None
    bad = 0
    print(f"{len(pairs)} forms x {len(names)} looks -> {out}")
    for k, look in enumerate(names):
        r = check(pairs, look, out, a.render, dna, a.pick)
        if a.previews and a.render and k == 0:
            n_prev = len(previews(pairs, Path(r['out']), a.pick, a.preview_sample))
            print(f"    previews: {n_prev} written to templates/archetypes/")
        lines = r["notes"] + r["composer"] + r["fell_back"]
        bad += len(lines)
        print(f"[{'ok' if not lines else 'NOTES'}] {look}" + ("" if not a.render else f"  {r['out']}/slide-contact-sheet.png")
              + (f"  ({len(r['skipped'])} art-directed layouts it never deals not checked)" if r.get("skipped") else ""))
        for l in lines:
            print("   ", l[:300])
    print("clean" if not bad else f"{bad} notes to fix")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
