"""Build the searchable design & motion library from example decks.

    python -m cps.analyse.library <examples_dir> <library_dir> [--no-render]

For every deck: motion/structure inventory (motion_inventory), a PowerPoint-rendered
thumbnail per slide and a contact sheet, plus heuristic technique tags. The
index (library_dir/index.json) is what references/motion-library.md summarises.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .motion_inventory import inventory

TAG_RULES = [  # (tag, regex over file name + slide text)
    ("timeline", r"timeline|history|milestone|roadmap|\b(19|20)\d\d\b"),
    ("process", r"process|step|diagram|workflow|formula|phase"),
    ("data", r"statistic|report|chart|graph|finance|sales|growth|analysis|%"),
    ("comparison", r"comparison|vs\.?|versus|price|pricing|pros|cons"),
    ("circular", r"circular|cycle|circle|ring"),
    ("team", r"team|bios|about us|who we are|our people"),
    ("cover", r"cover|title|welcome"),
    ("contact", r"contact|thank|get in touch"),
    ("map", r"location|map|global|countries"),
    ("device-mockup", r"device|mockup|laptop|phone|screen"),
    ("values", r"values|mission|vision|philosophy"),
    ("services", r"services|features|what we do"),
]


def tags_for(name: str, text: str) -> list[str]:
    hay = f"{name} {text}".lower()
    return [t for t, rx in TAG_RULES if re.search(rx, hay)]


def motion_signature(slide: dict) -> list[str]:
    sig = []
    names = [a["name"] for a in slide["animations"]]
    trig = {a["trigger"] for a in slide["animations"]}
    if slide["transition"] and slide["transition"]["type"] == "morph":
        sig.append("morph")
    if slide["motion_paths"]:
        sig.append("motion-path")
    if names and trig <= {"withEffect", "afterEffect"}:
        sig.append("auto-build")
    if "clickEffect" in trig:
        sig.append("click-build")
    if len(names) >= 8:
        sig.append("staggered-build")
    if any(n in ("Grow/Shrink", "Pulse", "Spin", "Teeter") for n in names):
        sig.append("emphasis")
    if slide["video"] or slide["gif"]:
        sig.append("embedded-media")
    return sig


def build(examples: Path, lib: Path, render: bool = True) -> Path:
    lib.mkdir(parents=True, exist_ok=True)
    files = sorted(examples.rglob("*.pptx")) + sorted(examples.rglob("*.potx"))
    index = []
    for f in files:
        rec = {"file": str(f.relative_to(examples)), "deck": f.stem}
        try:
            inv = inventory(f)
        except Exception as e:
            rec["error"] = repr(e)
            index.append(rec)
            continue
        deck_dir = lib / re.sub(r"[^A-Za-z0-9]+", "-", f.stem).strip("-")
        thumbs = []
        if render:
            try:
                from ..render import powerpoint, raster
                pdf = deck_dir / "deck.pdf"
                if not pdf.exists():
                    powerpoint.export_pdf(f, pdf)
                if not list(deck_dir.glob("slide-*.png")):
                    raster.pdf_to_pngs(pdf, deck_dir, width_px=480)
                thumbs = sorted(str(p.relative_to(lib)) for p in deck_dir.glob("slide-*.png"))
                pdf.unlink(missing_ok=True)
            except Exception as e:  # rendering an example must never stop the library build
                rec["render_error"] = repr(e)
        slides = []
        for i, s in enumerate(inv["slides"]):
            slides.append({
                "n": i + 1, "thumb": thumbs[i] if i < len(thumbs) else None,
                "tags": tags_for(f.stem, s["text_sample"]), "motion": motion_signature(s),
                "transition": s["transition"]["type"] if s["transition"] else None,
                "effects": sorted({a["name"] for a in s["animations"]}),
                "effect_count": s["animation_count"], "words": s["word_count"],
                "shapes": s["shape_count"], "pictures": s["picture_count"], "chart": s["chart"], "table": s["table"],
            })
        rec.update({"slides": slides, "slide_count": inv["slide_count"], "transitions": inv["transitions"],
                    "animations": inv["animations"], "morph_slides": inv["morph_slides"], "media": inv["media"],
                    "deck_tags": tags_for(f.stem, "")})
        index.append(rec)
        print(f"{f.stem[:50]:50s} {inv['slide_count']:3d} slides {len(thumbs):3d} thumbs", flush=True)
    out = lib / "index.json"
    out.write_text(json.dumps(index, indent=1))
    return out


def search(lib: Path, tag: str | None = None, motion: str | None = None, effect: str | None = None, limit: int = 20):
    idx = json.loads((lib / "index.json").read_text())
    hits = []
    for d in idx:
        for s in d.get("slides", []):
            if tag and tag not in s["tags"]:
                continue
            if motion and motion not in s["motion"]:
                continue
            if effect and effect not in s["effects"]:
                continue
            hits.append((d["deck"], s["n"], s["thumb"], s["motion"], s["effects"][:4]))
    return hits[:limit]


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    print(build(Path(args[0]), Path(args[1]), render="--no-render" not in sys.argv))
