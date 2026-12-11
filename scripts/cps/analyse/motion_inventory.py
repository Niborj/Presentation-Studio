"""Inventory transitions, animations and media in existing .pptx/.potx files.

Reads the OOXML directly (zip + regex, no XML entity resolution) so it is safe to
run on untrusted example decks. Produces one record per slide, used to build the
searchable design and motion library (library/index.json).
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

# presetClass -> presetID -> human name (PowerPoint UI names)
PRESETS = {
    "entr": {
        1: "Appear", 2: "Fly In", 3: "Blinds", 4: "Box", 5: "Checkerboard", 6: "Circle",
        7: "Crawl In", 8: "Diamond", 9: "Dissolve In", 10: "Fade", 11: "Flash Once",
        12: "Peek In", 13: "Plus", 14: "Random Bars", 15: "Spiral In", 16: "Split",
        17: "Stretch", 18: "Strips", 19: "Swivel", 20: "Wedge", 21: "Wheel", 22: "Wipe",
        23: "Zoom", 24: "Random Effects", 25: "Boomerang", 26: "Bounce", 27: "Color Typewriter",
        28: "Credits", 29: "Ease In", 30: "Float", 31: "Grow & Turn", 34: "Light Speed",
        35: "Pinwheel", 37: "Rise Up", 38: "Swish", 39: "Thin Line", 40: "Unfold", 41: "Whip",
        42: "Float In", 43: "Center Revolve", 45: "Faded Swivel", 47: "Descend", 48: "Sling",
        49: "Spinner", 50: "Compress", 51: "Zip", 52: "Arc Up", 53: "Fade Zoom",
        54: "Glide", 55: "Expand", 56: "Flip", 58: "Fold",
    },
    "emph": {
        1: "Fill Color", 2: "Change Font", 3: "Font Color", 4: "Font Size", 5: "Font Style",
        6: "Grow/Shrink", 7: "Line Color", 8: "Spin", 9: "Transparency", 10: "Bold Flash",
        14: "Blast", 15: "Bold Reveal", 16: "Brush On Color", 18: "Underline",
        19: "Color Blend", 20: "Color Wave", 21: "Complementary Color", 23: "Contrasting Color",
        24: "Darken", 25: "Desaturate", 26: "Pulse", 27: "Flicker", 28: "Grow With Color",
        30: "Lighten", 31: "Style Emphasis", 32: "Teeter", 33: "Vertical Grow", 34: "Wave",
        35: "Blink", 36: "Shimmer",
    },
    "path": {0: "Custom Path", 63: "Line Right", 64: "Line Up"},
    "mediacall": {1: "Media Play", 2: "Media Pause", 3: "Media Stop"},
}

TRANSITION_TAGS = (
    "fade", "push", "wipe", "split", "cover", "pull", "cut", "randomBar", "zoom", "dissolve",
    "circle", "diamond", "plus", "wedge", "wheel", "newsflash", "blinds", "checker", "comb",
    "strips", "random",
    # p14 (2010+) transitions
    "vortex", "switch", "flip", "ripple", "honeycomb", "prism", "doors", "window", "ferris",
    "gallery", "conveyor", "pan", "glitter", "warp", "flythrough", "flash", "shred",
    "reveal", "wheelReverse",
    # p15 / p159
    "prstTrans", "morph",
)


def _slide_order(z: zipfile.ZipFile) -> list[str]:
    pres = z.read("ppt/presentation.xml").decode("utf8", "ignore")
    rels = z.read("ppt/_rels/presentation.xml.rels").decode("utf8", "ignore")
    rid_target = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="([^"]+)"', rels))
    rid_target.update({a: b for b, a in re.findall(r'Target="([^"]+)"[^>]*Id="(rId\d+)"', rels)})
    order = []
    for rid in re.findall(r'<p:sldId [^>]*r:id="(rId\d+)"', pres):
        t = rid_target.get(rid, "")
        if t:
            order.append("ppt/" + t.lstrip("/").replace("ppt/", "", 1) if not t.startswith("/") else t.lstrip("/"))
    return order


def transition_of(xml: str) -> dict | None:
    m = re.search(r"<mc:AlternateContent[^>]*>\s*<mc:Choice[^>]*>\s*(<p:transition.*?</p:transition>|<p:transition[^>]*/>)", xml, re.S)
    t = m.group(1) if m else None
    if not t:
        m = re.search(r"(<p:transition.*?</p:transition>|<p:transition[^>]*/>)", xml, re.S)
        t = m.group(1) if m else None
    if not t:
        return None
    kinds = [k for k in re.findall(r"<(?:p|p14|p15|p159):(\w+)", t) if k != "transition"]
    dur = re.search(r'p14:dur="(\d+)"', t)
    adv = re.search(r'advTm="(\d+)"', t)
    morph = re.search(r'<p159:morph(?: option="(\w+)")?', t)
    return {
        "type": "morph" if morph else (kinds[0] if kinds else "none"),
        "morph_option": morph.group(1) if morph and morph.group(1) else None,
        "duration_ms": int(dur.group(1)) if dur else None,
        "auto_advance_ms": int(adv.group(1)) if adv else None,
    }


def animations_of(xml: str) -> list[dict]:
    out = []
    for m in re.finditer(r'<p:cTn [^>]*presetID="\d+"[^>]*>', xml):
        tag = m.group(0)
        attr = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        pid, cls = int(attr["presetID"]), attr.get("presetClass", "")
        # longest behaviour duration inside this effect (the visibility <p:set> is dur="1")
        end = xml.find("</p:par>", m.end())
        durs = [int(d) for d in re.findall(r'<p:cTn [^>]*dur="(\d+)"', xml[m.end():end]) if int(d) > 1]
        dur = max(durs) if durs else None
        names = PRESETS.get("entr" if cls == "exit" else cls, {})
        out.append({
            "class": cls, "preset_id": pid, "subtype": int(attr.get("presetSubtype", 0)),
            "name": names.get(pid, f"{cls}#{pid}"), "trigger": attr.get("nodeType"),
            "duration_ms": dur,
        })
    return out


def slide_record(z: zipfile.ZipFile, part: str) -> dict:
    xml = z.read(part).decode("utf8", "ignore")
    rels_part = part.replace("slides/", "slides/_rels/") + ".rels"
    rels = z.read(rels_part).decode("utf8", "ignore") if rels_part in z.namelist() else ""
    texts = [t for t in re.findall(r"<a:t>([^<]{2,})</a:t>", xml)]
    anims = animations_of(xml)
    return {
        "part": part,
        "transition": transition_of(xml),
        "animations": anims,
        "animation_count": len(anims),
        "has_timing": "<p:timing" in xml,
        "motion_paths": xml.count("<p:animMotion"),
        "shape_count": xml.count("<p:sp>") + xml.count("<p:sp "),
        "picture_count": xml.count("<p:pic>") + xml.count("<p:pic "),
        "group_count": xml.count("<p:grpSp>"),
        "chart": "drawingml/2006/chart" in xml,
        "table": "<a:tbl>" in xml,
        "smartart": "drawingml/2006/diagram" in xml,
        "video": bool(re.search(r"<a:videoFile|p14:media|relationships/video", xml + rels)),
        "audio": bool(re.search(r"<a:audioFile|relationships/audio", xml + rels)),
        "gif": ".gif" in rels.lower(),
        "morph_names": sorted(set(re.findall(r'name="(!![^"]+)"', xml))),
        "layout": (re.search(r'Target="\.\./slideLayouts/(slideLayout\d+\.xml)"', rels) or [None, None])[1],
        "text_sample": " | ".join(texts[:6])[:240],
        "word_count": sum(len(t.split()) for t in texts),
    }


def inventory(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        parts = _slide_order(z)
        slides = [slide_record(z, p) for p in parts if p in z.namelist()]
        media = [n for n in z.namelist() if n.startswith("ppt/media/")]
    tcount = Counter(s["transition"]["type"] for s in slides if s["transition"])
    acount = Counter(f'{a["class"]}:{a["name"]}' for s in slides for a in s["animations"])
    return {
        "file": str(path),
        "slide_count": len(slides),
        "transitions": dict(tcount),
        "animations": dict(acount.most_common()),
        "morph_slides": sum(1 for s in slides if s["transition"] and s["transition"]["type"] == "morph"),
        "animated_slides": sum(1 for s in slides if s["animation_count"]),
        "media": {"video": sum(n.endswith((".mp4", ".mov", ".m4v", ".wmv")) for n in media),
                  "gif": sum(n.endswith(".gif") for n in media),
                  "svg": sum(n.endswith(".svg") for n in media),
                  "raster": sum(n.endswith((".png", ".jpg", ".jpeg")) for n in media)},
        "slides": slides,
    }


def main(argv: list[str]) -> None:
    files = []
    for a in argv[1:-1] if len(argv) > 2 else argv[1:]:
        p = Path(a)
        files += sorted(p.rglob("*.pptx")) + sorted(p.rglob("*.potx")) if p.is_dir() else [p]
    out_path = Path(argv[-1]) if len(argv) > 2 else None
    records = []
    for f in files:
        try:
            records.append(inventory(f))
        except Exception as e:  # a broken example must not stop the inventory
            records.append({"file": str(f), "error": repr(e)})
    if out_path:
        out_path.write_text(json.dumps(records, indent=1))
    for r in records:
        if "error" in r:
            print("ERR", r["file"], r["error"])
            continue
        print(f'{Path(r["file"]).name[:48]:48s} slides={r["slide_count"]:3d} anim_slides={r["animated_slides"]:3d} '
              f'morph={r["morph_slides"]:2d} trans={r["transitions"]} media={r["media"]}')


if __name__ == "__main__":
    main(sys.argv)
