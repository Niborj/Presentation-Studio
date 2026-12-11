"""Extract the official icon set from the template's asset slides.

Each icon on the "Platform icons", "Network icons / Security icons" and
"Product features" slides is a picture (SVG with PNG fallback) captioned by the
nearest text box underneath. Light-mode slides give the variant for light
surfaces, dark-mode slides the variant for dark/green surfaces.
"""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

from ..core import ASSETS, OFFICIAL_TEMPLATE

ICON_SLIDES = {  # template slide file -> (variant, category)
    "slide31.xml": ("light", "platform"), "slide32.xml": ("light", "network-security"), "slide33.xml": ("light", "product"),
    "slide67.xml": ("dark", "platform"), "slide68.xml": ("dark", "network-security"), "slide69.xml": ("dark", "product"),
}


def slug(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "icon"


def _slide_parts(z: zipfile.ZipFile) -> dict[int, str]:
    pres = z.read("ppt/presentation.xml").decode()
    rels = z.read("ppt/_rels/presentation.xml.rels").decode()
    rid_t = {m.group(1): m.group(2) for m in re.finditer(r'Id="(rId\d+)"[^>]*?Target="([^"]+)"', rels)}
    rid_t.update({m.group(2): m.group(1) for m in re.finditer(r'Target="([^"]+)"[^>]*?Id="(rId\d+)"', rels)})
    order = re.findall(r'<p:sldId [^>]*r:id="(rId\d+)"', pres)
    return {i + 1: "ppt/" + rid_t[r] for i, r in enumerate(order)}


def extract(src: Path = OFFICIAL_TEMPLATE, out_dir: Path = ASSETS / "icons") -> list[dict]:
    z = zipfile.ZipFile(src)
    parts = _slide_parts(z)
    by_file = {Path(p).name: p for p in parts.values()}
    index = []
    for fname, (variant, category) in ICON_SLIDES.items():
        part = by_file.get(fname)
        if not part:
            continue
        xml = z.read(part).decode("utf8")
        rels = z.read(part.replace("slides/", "slides/_rels/") + ".rels").decode()
        rmap = dict(re.findall(r'Id="(rId\d+)"[^>]*?Target="\.\./media/([^"]+)"', rels))
        rmap.update({b: a for a, b in re.findall(r'Target="\.\./media/([^"]+)"[^>]*?Id="(rId\d+)"', rels)})
        pics, labels = [], []
        for m in re.finditer(r"<p:pic>.*?</p:pic>", xml, re.S):
            p = m.group(0)
            off = re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"', p)
            png = re.search(r'<a:blip r:embed="(rId\d+)"', p)
            svg = re.search(r'svgBlip[^>]*r:embed="(rId\d+)"', p)
            if off and (png or svg):
                x, y, w, h = (int(v) / 914400 for v in off.groups())
                pics.append({"x": x, "y": y, "w": w, "h": h, "png": rmap.get(png.group(1)) if png else None,
                             "svg": rmap.get(svg.group(1)) if svg else None})
        for m in re.finditer(r"<p:sp>.*?</p:sp>", xml, re.S):
            s = m.group(0)
            if 'type="title"' in s:
                continue
            off = re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"', s)
            # runs inside a paragraph are fragments of one word sequence ("M" + "obile"); paragraphs are lines
            paras = re.findall(r"<a:p>(.*?)</a:p>", s, re.S)
            txt = " ".join("".join(re.findall(r"<a:t>([^<]*)</a:t>", para)) for para in paras).strip()
            if off and txt:
                x, y, w, h = (int(v) / 914400 for v in off.groups())
                labels.append({"x": x, "y": y, "w": w, "h": h, "text": re.sub(r"\s+", " ", txt)})
        for pic in pics:
            if pic["w"] > 2.5 or pic["h"] > 2.5:   # composite illustrations, not icons
                continue
            cx = pic["x"] + pic["w"] / 2
            below = [l for l in labels if l["y"] >= pic["y"] + pic["h"] * 0.6 and l["y"] - (pic["y"] + pic["h"]) < 0.6
                     and abs(l["x"] + l["w"] / 2 - cx) < max(0.6, l["w"] / 2)]
            if not below:
                continue
            lab = min(below, key=lambda l: (l["y"], abs(l["x"] + l["w"] / 2 - cx)))["text"]
            name = slug(lab)
            vdir = out_dir / variant
            vdir.mkdir(parents=True, exist_ok=True)
            rec = {"name": name, "label": lab, "variant": variant, "category": category, "source": f"template {fname}"}
            if pic["svg"]:
                (vdir / f"{name}.svg").write_bytes(z.read("ppt/media/" + pic["svg"]))
                rec["svg"] = f"{variant}/{name}.svg"
            if pic["png"] and pic["png"].lower().endswith(".png"):
                (vdir / f"{name}.png").write_bytes(z.read("ppt/media/" + pic["png"]))
                rec["png"] = f"{variant}/{name}.png"
            elif pic["svg"]:
                # PowerPoint needs a raster fallback next to every SVG blip
                import cairosvg
                cairosvg.svg2png(bytestring=z.read("ppt/media/" + pic["svg"]), write_to=str(vdir / f"{name}.png"),
                                 output_width=512, output_height=512)
                rec["png"] = f"{variant}/{name}.png"
            index.append(rec)
    # de-duplicate by (variant, name)
    seen, uniq = set(), []
    for r in index:
        k = (r["variant"], r["name"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    (out_dir / "index.json").write_text(json.dumps(uniq, indent=1))
    return uniq


if __name__ == "__main__":
    recs = extract()
    for r in recs:
        print(r["variant"], r["category"], r["name"], "svg" if "svg" in r else "", "png" if "png" in r else "")
    print(len(recs), "icons")
