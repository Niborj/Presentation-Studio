"""Fast visual-style + motion scan of many decks (zip + regex, safe on untrusted files).

    python -m cps.analyse.style_inventory <dir> <out.json> [--workers 8]

Per deck: slide count, transitions (incl. Morph), animation presets, motion paths, and
styling signals - gradient fills (linear/radial), transparency, glow, soft edges, blur,
shadows, reflections, 3D, picture recolouring, full-bleed pictures, freeform art, media.
Used to rank decks for visual study and to quantify which techniques premium decks use.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .motion_inventory import PRESETS

SIGNALS = {
    "grad": rb"<a:gradFill", "grad_radial": rb'<a:path path="(?:circle|shape|rect)"', "alpha": rb"<a:alpha val=",
    "glow": rb"<a:glow ", "soft_edge": rb"<a:softEdge", "blur": rb"<a:blur ", "outer_shadow": rb"<a:outerShdw",
    "inner_shadow": rb"<a:innerShdw", "reflection": rb"<a:reflection", "scene3d": rb"<a:scene3d", "sp3d": rb"<a:sp3d",
    "duotone": rb"<a:duotone", "grayscale": rb"<a:grayscl", "alpha_mod_fix": rb"<a:alphaModFix", "custgeom": rb"<a:custGeom",
    "pic": rb"<p:pic>", "video": rb"<a:videoFile|<p14:media", "group": rb"<p:grpSp>", "blip_fill_shape": rb"<a:blipFill",
    "artistic": rb"<a14:imgEffect|artisticBlur|artisticGlass", "pattern": rb"<a:pattFill",
}


def scan(path: str) -> dict:
    out = {"file": path, "slides": 0, "signals": {k: 0 for k in SIGNALS}, "transitions": {}, "effects": {},
           "motion_paths": 0, "morph": 0, "full_bleed_pics": 0, "dark_slides": 0}
    try:
        z = zipfile.ZipFile(path)
    except Exception as e:
        out["error"] = repr(e)
        return out
    names = [n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)]
    out["slides"] = len(names)
    for n in names:
        try:
            x = z.read(n)
        except Exception:
            continue
        for k, rx in SIGNALS.items():
            out["signals"][k] += len(re.findall(rx, x))
        t = re.search(rb"<p:transition[^>]*>(.*?)</p:transition>", x, re.S)
        if re.search(rb"p159:morph", x):
            out["morph"] += 1
            out["transitions"]["morph"] = out["transitions"].get("morph", 0) + 1
        elif t:
            kind = re.findall(rb"<(?:p|p14|p15):(\w+)", t.group(1))
            k = kind[0].decode() if kind else "none"
            out["transitions"][k] = out["transitions"].get(k, 0) + 1
        for m in re.finditer(rb'presetID="(\d+)" presetClass="(\w+)"', x):
            pid, cls = int(m.group(1)), m.group(2).decode()
            nm = f'{cls}:{PRESETS.get("entr" if cls == "exit" else cls, {}).get(pid, pid)}'
            out["effects"][nm] = out["effects"].get(nm, 0) + 1
        out["motion_paths"] += x.count(b"<p:animMotion")
        for m in re.finditer(rb"<p:pic>.*?<a:ext cx=\"(\d+)\" cy=\"(\d+)\"", x, re.S):
            if int(m.group(1)) > 11_000_000 and int(m.group(2)) > 6_000_000:
                out["full_bleed_pics"] += 1
        bg = re.search(rb"<p:bg>.*?srgbClr val=\"([0-9A-Fa-f]{6})\"", x, re.S)
        if bg:
            h = bg.group(1).decode()
            r, g, b = int(h[:2], 16), int(h[2:4], 16), int(h[4:], 16)
            if 0.2126 * r + 0.7152 * g + 0.0722 * b < 70:
                out["dark_slides"] += 1
    s = out["signals"]
    n = max(1, out["slides"])
    # crude "premium styling" score: depth & light techniques, motion sophistication, restraint
    out["style_score"] = round((s["grad"] + 3 * s["grad_radial"] + 2 * s["glow"] + 2 * s["soft_edge"] + 2 * s["blur"]
                                + s["outer_shadow"] + s["alpha"] * 0.5 + 6 * out["morph"] + 3 * out["full_bleed_pics"]) / n, 2)
    return out


def main(argv):
    d, out = Path(argv[0]), Path(argv[1])
    workers = int(argv[argv.index("--workers") + 1]) if "--workers" in argv else 8
    files = sorted(str(p) for p in d.rglob("*.pptx"))
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(scan, files, chunksize=4))
    out.write_text(json.dumps(res, indent=0))
    print(len(res), "decks scanned")


if __name__ == "__main__":
    main(sys.argv[1:])
