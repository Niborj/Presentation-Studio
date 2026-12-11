"""Study of the Infographics + Vector reference bundles (third reference study, 2026-10-23).

    python -m cps.analyse.infographics skeletons SRC_DIR OUT_DIR    # dedupe slides by geometry
    python -m cps.analyse.infographics render SRC_DIR OUT_DIR        # every unique design through PowerPoint
    python -m cps.analyse.infographics scan SRC_DIR OUT_DIR          # deep per-slide structure (all decks)
    python -m cps.analyse.infographics keynote SRC_DIR OUT_DIR       # Keynote decks: PDF + transitions
    python -m cps.analyse.infographics vector SRC_DIR OUT_DIR        # .ai artboards -> PNG sheets

The bundles are commercial templates bought by the user. Everything is read locally
(zip + XML without entity resolution); outputs stay in the project's reference folder
and nothing from them is copied into generated decks except where a reference doc says so.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

EMU_IN = 914400


def _slides(z: zipfile.ZipFile) -> list[str]:
    names = [n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)]
    try:
        from .motion_inventory import _slide_order
        order = _slide_order(z)
        if sorted(order) == sorted(names):
            return order
    except Exception:
        pass
    return sorted(names, key=lambda s: int(re.findall(r"\d+", s)[-1]))


def skeleton(xml: bytes) -> str:
    """Geometry fingerprint of a slide: shape kinds, presets and boxes (0.1in), not colour or text."""
    toks = []
    rx = rb'<(p:sp|p:pic|p:grpSp|p:graphicFrame|p:cxnSp)\b|prst="(\w+)"|<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"'
    for a, b, x, y, cx, cy in re.findall(rx, xml):
        if a:
            toks.append(a.decode())
        elif b:
            toks.append(b.decode())
        else:
            toks.append(f"{int(x) // 91440},{int(y) // 91440},{int(cx) // 91440},{int(cy) // 91440}")
    return hashlib.md5("|".join(toks).encode()).hexdigest()[:12]


def decks(src: Path) -> list[Path]:
    return sorted(p for p in src.rglob("*.pptx") if not p.name.startswith("~$"))


def cmd_skeletons(src: Path, out: Path) -> dict:
    data = {}
    for p in decks(src):
        z = zipfile.ZipFile(p)
        data[str(p.relative_to(src))] = [skeleton(z.read(n)) for n in _slides(z)]
    # greedy cover, dark decks first: each deck renders only the designs not seen before
    seen, plan = set(), []
    for rel in sorted(data, key=lambda r: ("light" in r.lower(), r)):
        keep = []
        for i, s in enumerate(data[rel]):
            if s not in seen:
                seen.add(s)
                keep.append(i)
        if keep:
            plan.append({"deck": rel, "slides": keep, "total": len(data[rel])})
    out.mkdir(parents=True, exist_ok=True)
    res = {"skeletons": data, "plan": plan, "unique": len(seen), "slides": sum(len(v) for v in data.values())}
    (out / "skeletons.json").write_text(json.dumps(res))
    print(f"{res['unique']} unique designs of {res['slides']} slides; {len(plan)} decks to render")
    return res


def slug(rel: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", rel.rsplit(".", 1)[0]).strip("-")[-90:]


def subset(src: Path, keep: list[int], dst: Path) -> None:
    from pptx import Presentation
    prs = Presentation(str(src))
    lst = prs.slides._sldIdLst
    ks = set(keep)
    for i, sld in reversed(list(enumerate(list(lst)))):
        if i not in ks:
            prs.part.drop_rel(sld.rId)
            lst.remove(sld)
    prs.save(str(dst))


def _font(size: int):
    try:
        from ..core import font_file
        return ImageFont.truetype(str(font_file("body_semibold")), size)
    except Exception:
        return ImageFont.load_default()


def sheets(pngs: list[Path], labels: list[str], out_prefix: Path, title: str, cols: int = 4, rows: int = 4,
           tw: int = 480, bg=(24, 24, 24)) -> list[Path]:
    """Contact sheets of cols x rows tiles, each tile labelled (slide number in the source deck)."""
    th = int(tw * 9 / 16)
    per = cols * rows
    f, ft = _font(15), _font(20)
    outs = []
    for k in range(0, len(pngs), per):
        chunk = pngs[k:k + per]
        r = (len(chunk) + cols - 1) // cols
        im = Image.new("RGB", (cols * (tw + 10) + 10, 44 + r * (th + 34)), bg)
        d = ImageDraw.Draw(im)
        d.text((10, 10), f"{title}  [{k // per + 1}/{(len(pngs) + per - 1) // per}]", font=ft, fill=(235, 235, 235))
        for j, p in enumerate(chunk):
            t = Image.open(p).convert("RGB")
            t.thumbnail((tw, th))
            x, y = 10 + (j % cols) * (tw + 10), 44 + (j // cols) * (th + 34)
            im.paste(t, (x, y))
            d.text((x, y + th + 6), labels[k + j], font=f, fill=(210, 210, 210))
        o = out_prefix.parent / f"{out_prefix.name}-{k // per + 1:02d}.png"
        im.save(o)
        outs.append(o)
    return outs


def cmd_render(src: Path, out: Path, only: str | None = None) -> None:
    from ..render import powerpoint
    import pypdfium2 as pdfium
    sk = json.loads((out / "skeletons.json").read_text())
    rdir = out / "renders"
    rdir.mkdir(parents=True, exist_ok=True)
    index_p = out / "render_index.json"
    index = json.loads(index_p.read_text()) if index_p.exists() else {}
    for item in sk["plan"]:
        rel = item["deck"]
        if only and only not in rel:
            continue
        s = slug(rel)
        d = rdir / s
        if index.get(rel, {}).get("sheets"):
            continue
        d.mkdir(exist_ok=True)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                smp = Path(tmp) / "subset.pptx"
                subset(src / rel, item["slides"], smp)
                pdf = Path(tmp) / "subset.pdf"
                powerpoint.export_pdf(smp, pdf, timeout=1800)
                doc = pdfium.PdfDocument(str(pdf))
                pngs = []
                for i in range(len(doc)):
                    pg = doc[i]
                    p = d / f"s{item['slides'][i] + 1:03d}.png"
                    pg.render(scale=960 / pg.get_width()).to_pil().convert("RGB").save(p)
                    pngs.append(p)
            labels = [f"#{n + 1}" for n in item["slides"]]
            sh = sheets(pngs, labels, d / "sheet", rel)
            index[rel] = {"dir": str(d.relative_to(out)), "slides": [n + 1 for n in item["slides"]],
                          "sheets": [str(x.relative_to(out)) for x in sh]}
            print(f"ok {len(pngs):4d} {rel}", flush=True)
        except Exception as e:
            index[rel] = {"dir": str(d.relative_to(out)), "error": repr(e)[:300]}
            print(f"ERR {rel} {repr(e)[:200]}", flush=True)
        index_p.write_text(json.dumps(index, indent=1))


# ---------------------------------------------------------------- deep structural scan

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "cx": "http://schemas.microsoft.com/office/drawing/2014/chartex",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main",
}
CHART_KINDS = ("barChart", "bar3DChart", "lineChart", "line3DChart", "pieChart", "pie3DChart", "doughnutChart",
               "areaChart", "area3DChart", "radarChart", "scatterChart", "bubbleChart", "ofPieChart", "stockChart",
               "surfaceChart")


def _parser():
    from lxml import etree
    return etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True, recover=True)


def _xml(z: zipfile.ZipFile, name: str):
    from lxml import etree
    try:
        return etree.fromstring(z.read(name), _parser())
    except Exception:
        return None


def _rels(z: zipfile.ZipFile, part: str) -> dict:
    d, f = part.rsplit("/", 1)
    rp = f"{d}/_rels/{f}.rels"
    if rp not in z.namelist():
        return {}
    out = {}
    for rid, tgt in re.findall(rb'Id="([^"]+)"[^>]*Target="([^"]+)"', z.read(rp)) + \
            [(b, a) for a, b in re.findall(rb'Target="([^"]+)"[^>]*Id="([^"]+)"', z.read(rp))]:
        t = tgt.decode()
        if t.startswith("/"):
            t = t.lstrip("/")
        else:
            parts = d.split("/")
            for seg in t.split("/"):
                if seg == "..":
                    parts.pop()
                elif seg != ".":
                    parts.append(seg)
            t = "/".join(parts)
        out[rid.decode()] = t
    return out


def _local(el) -> str:
    return el.tag.split("}")[-1] if isinstance(el.tag, str) else ""


def _inc(d: dict, k, n=1):
    d[k] = d.get(k, 0) + n


def _chart(z: zipfile.ZipFile, part: str) -> dict:
    root = _xml(z, part)
    if root is None:
        return {"part": part, "error": "unreadable"}
    info = {"part": part.split("/")[-1], "kinds": []}
    if "chartEx" in part or root.tag.endswith("}chartSpace") and "chartex" in root.tag:
        for s in root.iter("{%s}series" % NS["cx"]):
            info["kinds"].append("ex:" + s.get("layoutId", "?"))
        return info
    for kind in CHART_KINDS:
        for el in root.iter("{%s}%s" % (NS["c"], kind)):
            k = {"kind": kind, "series": len(el.findall("c:ser", NS))}
            for tag in ("barDir", "grouping", "holeSize", "firstSliceAng", "gapWidth", "overlap", "varyColors",
                        "radarStyle", "scatterStyle", "bubbleScale"):
                v = el.find(f"c:{tag}", NS)
                if v is not None:
                    k[tag] = v.get("val")
            pts = [int(p.get("val")) for p in el.iter("{%s}ptCount" % NS["c"]) if p.get("val", "").isdigit()]
            k["points"] = max(pts) if pts else 0
            k["smooth"] = any(s.get("val") in ("1", None) for s in el.iter("{%s}smooth" % NS["c"]))
            k["markers"] = sum(1 for m in el.iter("{%s}symbol" % NS["c"]) if m.get("val") != "none")
            k["data_labels"] = sum(1 for m in el.iter("{%s}showVal" % NS["c"]) if m.get("val") == "1") + \
                sum(1 for m in el.iter("{%s}showPercent" % NS["c"]) if m.get("val") == "1")
            k["grad_points"] = sum(1 for _ in el.iter("{%s}gradFill" % NS["a"]))
            k["pic_fill"] = sum(1 for _ in el.iter("{%s}blipFill" % NS["a"]))
            info["kinds"].append(k)
    info["axes_deleted"] = sum(1 for d in root.iter("{%s}delete" % NS["c"]) if d.get("val") == "1")
    info["gridlines"] = sum(1 for _ in root.iter("{%s}majorGridlines" % NS["c"]))
    info["legend"] = root.find(".//c:legend", NS) is not None
    info["title"] = root.find(".//c:title", NS) is not None and root.find(".//c:autoTitleDeleted[@val='1']", NS) is None
    st = root.find("{%s}style" % NS["c"])
    if st is not None:
        info["style"] = st.get("val")
    return info


def _radial(centres: list[tuple[float, float]]) -> float | None:
    """Radius of the circle the centres sit on, when 4+ centres are (roughly) equidistant from their mean."""
    if len(centres) < 4:
        return None
    mx = sum(c[0] for c in centres) / len(centres)
    my = sum(c[1] for c in centres) / len(centres)
    ds = [((c[0] - mx) ** 2 + (c[1] - my) ** 2) ** 0.5 for c in centres]
    m = sum(ds) / len(ds)
    if m < 0.4 or max(abs(d - m) for d in ds) > 0.12 * m:
        return None
    return round(m, 2)


def _timing(sld) -> dict:
    """Flatten the animation tree: effects with class/preset/subtype/trigger/timing, motion paths, builds."""
    t = {"effects": [], "click_steps": 0, "paths": [], "builds": []}
    timing = sld.find("p:timing", NS)
    if timing is None:   # newer effects (bounce, p14) sit in an AlternateContent wrapper: read its Choice branch
        timing = sld.find("mc:AlternateContent/mc:Choice/p:timing", NS)
    if timing is None:
        return t
    for par in timing.iter("{%s}cTn" % NS["p"]):
        cls = par.get("presetClass")
        if not cls:
            continue
        e = {"class": cls, "id": int(par.get("presetID", "0") or 0), "sub": par.get("presetSubtype"),
             "node": par.get("nodeType"), "grp": par.get("grpId")}
        if e["node"] == "clickEffect":
            t["click_steps"] += 1
        durs, delays = [], []
        for c in par.iter("{%s}cTn" % NS["p"]):
            if c.get("dur") and c.get("dur").isdigit():
                durs.append(int(c.get("dur")))
            if c.get("repeatCount"):
                e["repeat"] = c.get("repeatCount")
            if c.get("autoRev") == "1":
                e["autorev"] = True
            if c.get("accel") or c.get("decel"):
                e["ease"] = f"{c.get('accel', '0')}/{c.get('decel', '0')}"
        cond = par.find("p:stCondLst/p:cond", NS)
        if cond is not None and (cond.get("delay") or "").isdigit():
            delays.append(int(cond.get("delay")))
        e["dur"] = max(durs) if durs else None
        e["delay"] = delays[0] if delays else 0
        for anim in par.iter():
            ln = _local(anim)
            if ln == "animMotion":
                path = anim.get("path", "")
                t["paths"].append({"path": path[:400], "cmds": len(re.findall(r"[MLCZ]", path)), "origin": anim.get("origin")})
                e.setdefault("anims", []).append("motion")
            elif ln in ("animEffect", "animScale", "animRot", "animClr", "anim", "set", "audio", "cmd"):
                tag = ln
                if ln == "animEffect":
                    tag += ":" + (anim.get("filter") or "")
                elif ln == "anim":
                    attr = anim.find(".//p:attrName", NS)
                    tag += ":" + (attr.text if attr is not None else "")
                if tag not in e.setdefault("anims", []):
                    e["anims"].append(tag)
        it = par.find(".//p:iterate", NS)
        if it is not None:
            e["iterate"] = it.get("type", "el")
        t["effects"].append(e)
    for b in timing.iter("{%s}bldP" % NS["p"]):
        t["builds"].append(b.get("build"))
    for b in timing.iter("{%s}bldGraphic" % NS["p"]):
        bb = b.find(".//p:bldSub", NS)
        t["builds"].append("graphic:" + ("".join(_local(c) + ":" + (c.get("bld") or "") for c in bb) if bb is not None else ""))
    return t


def _transition(raw: bytes) -> dict | None:
    from .motion_inventory import transition_of
    try:
        return transition_of(raw.decode("utf8", "ignore"))
    except Exception:
        return None


def scan_slide(z: zipfile.ZipFile, name: str) -> dict:
    raw = z.read(name)
    sld = _xml(z, name)
    rels = _rels(z, name)
    rec = {"slide": name, "skeleton": skeleton(raw), "counts": {}, "prst": {}, "fills": {}, "effects": {}, "lines": {},
           "text": {"runs": 0, "chars": 0, "sizes": [], "fonts": {}}, "charts": [], "tables": [], "pics": 0,
           "smartart": 0, "ole": 0, "custgeom_cmds": 0, "colors": {}, "scheme": {}}
    if sld is None:
        rec["error"] = "unreadable"
        return rec
    rec["layout"] = next((t.split("/")[-1] for t in rels.values() if "slideLayout" in t), None)
    tree = sld.find("p:cSld/p:spTree", NS)
    texts = []
    shapes_boxes = []
    if tree is not None:
        for el in tree.iter():
            ln = _local(el)
            if ln in ("sp", "pic", "grpSp", "graphicFrame", "cxnSp"):
                _inc(rec["counts"], ln)
            if ln == "prstGeom":
                _inc(rec["prst"], el.get("prst"))
            elif ln == "custGeom":
                _inc(rec["prst"], "custGeom")
                rec["custgeom_cmds"] += sum(1 for c in el.iter() if _local(c) in ("moveTo", "lnTo", "cubicBezTo", "arcTo", "quadBezTo"))
            elif ln == "gradFill":
                kind = "radial" if el.find("a:path", NS) is not None else "linear"
                _inc(rec["fills"], f"grad_{kind}")
                _inc(rec["fills"], f"grad_stops_{len(el.findall('a:gsLst/a:gs', NS))}")
            elif ln in ("solidFill", "blipFill", "pattFill", "noFill", "grpFill"):
                _inc(rec["fills"], ln)
            elif ln == "alpha":
                v = int(el.get("val", "100000")) // 10000 * 10
                _inc(rec["fills"], f"alpha_{v}")
            elif ln in ("outerShdw", "innerShdw", "glow", "softEdge", "reflection", "prstShdw", "blur", "scene3d", "sp3d",
                        "bevelT", "duotone", "grayscl", "alphaModFix", "fillOverlay"):
                key = ln
                if ln == "outerShdw":
                    key += f":b{int(el.get('blurRad', '0')) // 12700}:d{int(el.get('dist', '0')) // 12700}"
                elif ln == "glow":
                    key += f":r{int(el.get('rad', '0')) // 12700}"
                elif ln == "softEdge":
                    key += f":r{int(el.get('rad', '0')) // 12700}"
                elif ln == "bevelT":
                    key += ":" + (el.get("prst") or "circle")
                elif ln == "sp3d" and el.get("extrusionH"):
                    key += ":extrude"
                _inc(rec["effects"], key)
            elif ln == "ln":
                w = int(el.get("w", "0") or 0) / 12700
                _inc(rec["lines"], f"w{round(w * 2) / 2:g}")
                if el.get("cap"):
                    _inc(rec["lines"], "cap_" + el.get("cap"))
            elif ln == "prstDash":
                _inc(rec["lines"], "dash_" + (el.get("val") or ""))
            elif ln in ("headEnd", "tailEnd") and el.get("type") not in (None, "none"):
                _inc(rec["lines"], f"{ln}_{el.get('type')}")
            elif ln == "srgbClr":
                _inc(rec["colors"], el.get("val", "").upper())
            elif ln == "schemeClr":
                _inc(rec["scheme"], el.get("val"))
            elif ln == "r":
                tx = el.find("a:t", NS)
                rpr = el.find("a:rPr", NS)
                if tx is not None and tx.text:
                    rec["text"]["runs"] += 1
                    rec["text"]["chars"] += len(tx.text)
                    sz = int(rpr.get("sz")) / 100 if rpr is not None and rpr.get("sz") else None
                    if sz:
                        rec["text"]["sizes"].append(sz)
                    texts.append((sz or 0, tx.text))
                    lat = rpr.find("a:latin", NS) if rpr is not None else None
                    if lat is not None:
                        _inc(rec["text"]["fonts"], lat.get("typeface"))
            elif ln == "graphicData":
                uri = el.get("uri", "")
                if uri.endswith("/chart"):
                    for c in el:
                        rid = c.get("{%s}id" % NS["r"])
                        if rid and rid in rels:
                            rec["charts"].append(_chart(z, rels[rid]))
                elif "chartex" in uri or uri.endswith("/chartex"):
                    for c in el.iter():
                        rid = c.get("{%s}id" % NS["r"])
                        if rid and rid in rels:
                            rec["charts"].append(_chart(z, rels[rid]))
                elif uri.endswith("/table"):
                    tbl = el.find("a:tbl", NS)
                    if tbl is not None:
                        rows = len(tbl.findall("a:tr", NS))
                        cols = len(tbl.findall("a:tblGrid/a:gridCol", NS))
                        sid = tbl.find("a:tblPr/a:tableStyleId", NS)
                        rec["tables"].append({"rows": rows, "cols": cols, "style": sid.text if sid is not None else None})
                elif "diagram" in uri:
                    rec["smartart"] += 1
                elif "ole" in uri:
                    rec["ole"] += 1
            elif ln == "pic":
                rec["pics"] += 1
        # boxes of top-level shapes (for arrangement analysis)
        for el in tree:
            xfrm = el.find(".//a:xfrm", NS) if _local(el) != "grpSp" else el.find("p:grpSpPr/a:xfrm", NS)
            if xfrm is None:
                continue
            off, ext = xfrm.find("a:off", NS), xfrm.find("a:ext", NS)
            if off is None or ext is None:
                continue
            g = el.find(".//a:prstGeom", NS)
            shapes_boxes.append((_local(el), g.get("prst") if g is not None else ("cust" if el.find(".//a:custGeom", NS) is not None else ""),
                                 int(off.get("x", 0)) / EMU_IN, int(off.get("y", 0)) / EMU_IN,
                                 int(ext.get("cx", 0)) / EMU_IN, int(ext.get("cy", 0)) / EMU_IN))
    # arrangement: repeated same-size shapes -> radial ring / grid / row
    groups = {}
    for kind, prst, x, y, w, h in shapes_boxes:
        if w < 0.15 or h < 0.15 or w > 12 or h > 7:
            continue
        groups.setdefault((kind, prst, round(w, 1), round(h, 1)), []).append((x + w / 2, y + h / 2))
    arr = []
    for (kind, prst, w, h), cs in groups.items():
        if len(cs) < 3:
            continue
        r = _radial(cs)
        if r:
            arr.append(f"radial{len(cs)}:{prst}")
            continue
        xs = sorted({round(c[0], 1) for c in cs})
        ys = sorted({round(c[1], 1) for c in cs})
        if len(ys) == 1:
            arr.append(f"row{len(cs)}:{prst}")
        elif len(xs) == 1:
            arr.append(f"column{len(cs)}:{prst}")
        elif len(xs) * len(ys) <= len(cs) + 2:
            arr.append(f"grid{len(ys)}x{len(xs)}:{prst}")
        else:
            arr.append(f"scatter{len(cs)}:{prst}")
    rec["arrangement"] = sorted(arr)
    rec["top_shapes"] = len(shapes_boxes)
    texts.sort(key=lambda t: -t[0])
    rec["headline"] = texts[0][1][:90] if texts else ""
    rec["transition"] = _transition(raw)
    rec["timing"] = _timing(sld)
    bg = sld.find("p:cSld/p:bg", NS)
    rec["bg"] = None if bg is None else ("grad" if bg.find(".//a:gradFill", NS) is not None else
                                         "pic" if bg.find(".//a:blipFill", NS) is not None else "solid")
    return rec


def scan_deck(path: Path, rel: str) -> dict:
    z = zipfile.ZipFile(path)
    deck = {"deck": rel, "slides": []}
    pres = _xml(z, "ppt/presentation.xml")
    if pres is not None:
        sz = pres.find("p:sldSz", NS)
        if sz is not None:
            deck["size"] = [int(sz.get("cx")) / EMU_IN, int(sz.get("cy")) / EMU_IN]
    th = next((n for n in z.namelist() if re.match(r"ppt/theme/theme\d+\.xml$", n)), None)
    if th:
        t = _xml(z, th)
        if t is not None:
            cs = t.find(".//a:clrScheme", NS)
            if cs is not None:
                deck["theme_colors"] = {_local(c): (c.find("a:srgbClr", NS).get("val") if c.find("a:srgbClr", NS) is not None
                                                    else (c.find("a:sysClr", NS).get("lastClr") if c.find("a:sysClr", NS) is not None else None))
                                        for c in cs}
                deck["scheme_name"] = cs.get("name")
            fs = t.find(".//a:fontScheme", NS)
            if fs is not None:
                mj, mn = fs.find("a:majorFont/a:latin", NS), fs.find("a:minorFont/a:latin", NS)
                deck["theme_fonts"] = [mj.get("typeface") if mj is not None else None, mn.get("typeface") if mn is not None else None]
    deck["layouts"] = len([n for n in z.namelist() if re.match(r"ppt/slideLayouts/slideLayout\d+\.xml$", n)])
    deck["media"] = sorted({n.rsplit(".", 1)[-1].lower() for n in z.namelist() if n.startswith("ppt/media/")})
    for i, n in enumerate(_slides(z)):
        try:
            r = scan_slide(z, n)
        except Exception as e:
            r = {"slide": n, "error": repr(e)[:200]}
        r["index"] = i + 1
        deck["slides"].append(r)
    return deck


def _scan_job(args):
    path, rel = args
    try:
        return scan_deck(Path(path), rel)
    except Exception as e:
        return {"deck": rel, "error": repr(e)[:300], "slides": []}


def cmd_scan(src: Path, out: Path, workers: int = 6) -> None:
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(str(p), str(p.relative_to(src))) for p in decks(src)]
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(workers) as ex, open(out / "scan.jsonl", "w") as fh:
        for d in ex.map(_scan_job, jobs, chunksize=1):
            fh.write(json.dumps(d) + "\n")
            print(f"{len(d['slides']):4d} {d['deck']}" + (f" ERR {d['error']}" if d.get("error") else ""), flush=True)


# ---------------------------------------------------------------- Keynote decks

def _snappy(data: bytes) -> bytes:
    """Raw Snappy block decoder (Keynote IWA chunks); pure Python, bounds-checked."""
    i, n, shift = 0, 0, 0
    while True:
        b = data[i]
        i += 1
        n |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            break
    out = bytearray()
    while i < len(data) and len(out) < n:
        tag = data[i]
        i += 1
        t = tag & 3
        if t == 0:
            ln = tag >> 2
            if ln >= 60:
                k = ln - 59
                ln = int.from_bytes(data[i:i + k], "little")
                i += k
            ln += 1
            out += data[i:i + ln]
            i += ln
            continue
        if t == 1:
            ln = ((tag >> 2) & 7) + 4
            off = ((tag >> 5) << 8) | data[i]
            i += 1
        elif t == 2:
            ln = (tag >> 2) + 1
            off = int.from_bytes(data[i:i + 2], "little")
            i += 2
        else:
            ln = (tag >> 2) + 1
            off = int.from_bytes(data[i:i + 4], "little")
            i += 4
        if off == 0 or off > len(out):
            break
        for _ in range(ln):
            out.append(out[-off])
    return bytes(out)


def iwa_text(blob: bytes) -> bytes:
    """Concatenate the decoded chunks of an .iwa stream (Apple's framing: 0x00 + 3-byte length + snappy block)."""
    out, i = bytearray(), 0
    while i + 4 <= len(blob):
        if blob[i] != 0:
            break
        ln = int.from_bytes(blob[i + 1:i + 4], "little")
        try:
            out += _snappy(blob[i + 4:i + 4 + ln])
        except Exception:
            pass
        i += 4 + ln
    return bytes(out)


def keynote_effects(path: Path) -> dict:
    """Effect identifiers (apple:...) used by builds and transitions anywhere in the deck."""
    z = zipfile.ZipFile(path)
    c: dict[str, int] = {}
    for n in z.namelist():
        if n.endswith(".iwa"):
            txt = iwa_text(z.read(n))
            for m in re.findall(rb"(apple:[a-z0-9\-\.]+|com\.apple\.iWork\.Keynote\.[A-Za-z]+)", txt):
                _inc(c, m.decode())
    return c


def cmd_keynote(src: Path, out: Path) -> None:
    import subprocess
    kd = out / "keynote"
    kd.mkdir(parents=True, exist_ok=True)
    index_p = kd / "index.json"
    index = json.loads(index_p.read_text()) if index_p.exists() else {}
    for p in sorted(src.rglob("*.key")):
        rel = str(p.relative_to(src))
        if rel in index and "pages" in index[rel]:
            continue
        rec = {"effects": keynote_effects(p)}
        pdf = kd / (slug(rel) + ".pdf")
        script = f'''
with timeout of 900 seconds
tell application "Keynote"
  set d to open POSIX file "{_qa(p)}"
  set n to count of slides of d
  set res to ""
  repeat with i from 1 to n
    set tp to transition properties of slide i of d
    set res to res & (transition effect of tp as string) & "|" & (transition duration of tp as string) & "|" & (automatic transition of tp as string) & linefeed
  end repeat
  export d to POSIX file "{_qa(pdf)}" as PDF with properties {{PDF image quality:Better}}
  close d saving no
  return res
end tell
end timeout'''
        try:
            r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=960)
            if r.returncode:
                raise RuntimeError(r.stderr.strip()[:300])
            trans = {}
            for line in r.stdout.strip().splitlines():
                _inc(trans, line.split("|")[0])
            rec["transitions"] = trans
            rec["slides"] = len(r.stdout.strip().splitlines())
            import pypdfium2 as pdfium
            rec["pages"] = len(pdfium.PdfDocument(str(pdf)))
            rec["pdf"] = pdf.name
            print(f"ok {rec['slides']:4d} {rel} {trans}", flush=True)
        except Exception as e:
            rec["error"] = repr(e)[:300]
            print(f"ERR {rel} {rec['error']}", flush=True)
        index[rel] = rec
        index_p.write_text(json.dumps(index, indent=1))


# ---------------------------------------------------------------- Illustrator vectors

def ai_native_art(path: Path) -> str | None:
    """The Illustrator art stream of an .ai saved without PDF content (zstd-compressed AIPrivateData)."""
    b = path.read_bytes()
    objs = {int(m.group(1)): (m.end(), int(m.group(2)))
            for m in re.finditer(rb"(\d+) 0 obj\r?\n?<</Length (\d+)>>stream\r?\n", b)}
    priv = re.search(rb"<</AIMetaData \d+ 0 R(.*?)>>", b, re.S)
    if not priv:
        return None
    # the dictionary lists chunks in lexical key order (1, 10, 100, ...): sort by the key's number
    refs = [int(o) for _, o in sorted((int(k), o) for k, o in re.findall(rb"/AIPrivateData(\d+) (\d+) 0 R", priv.group(1)))]
    data = b"".join(b[objs[r][0]:objs[r][0] + objs[r][1]] for r in refs if r in objs)
    i = data.find(b"%AI24_ZStandard_Data")
    if i >= 0:
        from compression import zstd
        return zstd.decompress(data[i + len(b"%AI24_ZStandard_Data"):]).decode("latin1")
    i = data.find(b"%AI12_CompressedData")      # older files: zlib
    if i >= 0:
        import zlib
        return zlib.decompressobj().decompress(data[i + len(b"%AI12_CompressedData"):]).decode("latin1")
    return None


def ai_to_svg(art: str) -> tuple[str, tuple[float, float, float, float]]:
    """Paths, flat colours, gradients (as linear SVG gradients) and strokes; text and rasters are skipped."""
    bb = re.search(r"%%HiResBoundingBox: ([\-\d\.]+) ([\-\d\.]+) ([\-\d\.]+) ([\-\d\.]+)", art)
    x0, y0, x1, y1 = (float(v) for v in bb.groups())
    grads = {}
    for g in re.finditer(r"%AI5_BeginGradient: \((.*?)\)(.*?)%AI5_EndGradient", art, re.S):
        stops = []
        for ln in g.group(2).splitlines():
            if not (ln.startswith("%_") and ln.endswith(" Bs")):
                continue
            try:
                v = [float(x) for x in ln[2:-3].split()]
            except ValueError:
                continue
            if len(v) >= 12:
                stops.append((v[-1], v[4:7]))
        if stops:
            grads[g.group(1)] = sorted(stops)
    body = art[art.find("%%EndSetup"):]
    out, defs = [], []
    fill, stroke, width, gradient = (0, 0, 0), None, 1.0, None
    cur, compound, comp_d = [], 0, []
    gid = 0

    def rgb(c):
        return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v * 255)))) for v in c)

    def P(x, y):
        return f"{float(x) - x0:.1f} {-float(y) + y1:.1f}"

    def emit(d, op):
        nonlocal gid
        f = None
        if op in "fFbB":
            if gradient and gradient in grads:
                gid += 1
                st = "".join(f'<stop offset="{p / 100:.2f}" stop-color="{rgb(c)}"/>' for p, c in grads[gradient])
                defs.append(f'<linearGradient id="g{gid}">{st}</linearGradient>')
                f = f"url(#g{gid})"
            else:
                f = rgb(fill)
        s = rgb(stroke) if (op in "sSbB" and stroke) else None
        if f is None and s is None:
            return
        out.append(f'<path d="{d}" fill="{f or "none"}" fill-rule="evenodd"'
                   + (f' stroke="{s}" stroke-width="{width:.2f}"' if s else "") + "/>")

    for line in body.splitlines():
        if not line or line[0] == "%":
            continue
        t = line.split()
        if not t:
            continue
        op = t[-1]
        try:
            if op == "m":
                cur.append("M" + P(t[0], t[1]))
            elif op in ("l", "L"):
                cur.append("L" + P(t[0], t[1]))
            elif op in ("c", "C"):
                cur.append("C" + P(t[0], t[1]) + " " + P(t[2], t[3]) + " " + P(t[4], t[5]))
            elif op in ("v", "V"):     # first control point = current point
                cur.append("S" + P(t[0], t[1]) + " " + P(t[2], t[3]))
            elif op in ("y", "Y"):     # second control point = end point
                cur.append("C" + P(t[0], t[1]) + " " + P(t[2], t[3]) + " " + P(t[2], t[3]))
            elif op == "Xa" and len(t) >= 8:
                fill, gradient = tuple(float(v) for v in t[4:7]), None
            elif op == "XA" and len(t) >= 8:
                stroke = tuple(float(v) for v in t[4:7])
            elif op == "Bg":
                m = re.search(r"\((.*?)\)", line)
                gradient = m.group(1) if m else None
            elif op == "w":
                width = float(t[0])
            elif op == "*u":
                compound, comp_d = 1, []
            elif op == "*U":
                compound = 0
                if comp_d:
                    emit(" ".join(d for d, _ in comp_d), comp_d[-1][1])
            elif op in ("f", "F", "s", "S", "b", "B", "n", "N", "h", "H"):
                if cur:
                    d = " ".join(cur) + (" Z" if op in ("f", "s", "b", "n", "h") else "")
                    if compound:
                        comp_d.append((d, op))
                    elif op not in ("n", "N", "h", "H"):
                        emit(d, op)
                cur = []
        except (ValueError, IndexError):
            cur = []
    w, h = x1 - x0, y1 - y0
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.1f} {h:.1f}">'
           f'<defs>{"".join(defs)}</defs><rect width="100%" height="100%" fill="#ffffff"/>{"".join(out)}</svg>')
    return svg, (x0, y0, x1, y1)


def ai_native_tiles(path: Path, out_dir: Path, scale: float = 1.0) -> list[Path]:
    """Render an all-in-one board and cut it into its 800x450 artboards (20pt gutters)."""
    import cairosvg
    import io
    art = ai_native_art(path)
    if art is None:
        return []
    svg, (x0, y0, x1, y1) = ai_to_svg(art)
    Image.MAX_IMAGE_PIXELS = None
    png = cairosvg.svg2png(bytestring=svg.encode(), scale=scale)
    board = Image.open(io.BytesIO(png)).convert("RGB")
    W, H = x1 - x0, y1 - y0
    cols = max(1, round((W + 20) / 820))
    rows = max(1, round((H + 20) / 470))
    gx = (W - cols * 800) / max(1, cols - 1) if cols > 1 else 0
    gy = (H - rows * 450) / max(1, rows - 1) if rows > 1 else 0
    tiles = []
    out_dir.mkdir(parents=True, exist_ok=True)
    for r in range(rows):
        for c in range(cols):
            bx, by = c * (800 + gx), r * (450 + gy)
            tile = board.crop((int(bx * scale), int(by * scale), int((bx + 800) * scale), int((by + 450) * scale)))
            if tile.convert("L").getextrema()[0] > 245:      # empty artboard
                continue
            p = out_dir / f"t{r + 1:02d}-{c + 1}.png"
            tile.save(p)
            tiles.append(p)
    return tiles


def cmd_vector(src: Path, out: Path) -> None:
    import pypdfium2 as pdfium
    vd = out / "vector"
    vd.mkdir(parents=True, exist_ok=True)
    index = {}
    groups: dict[str, list[tuple[Path, str]]] = {}
    for p in sorted(src.rglob("*.ai")):
        rel = str(p.relative_to(src))
        d = vd / slug(rel)
        rec = {}
        try:
            doc = pdfium.PdfDocument(str(p))
            native = "saved without PDF Content" in doc[0].get_textpage().get_text_range()
            pngs = []
            if native:
                pngs = ai_native_tiles(p, d)
                rec["native"] = True
            else:
                d.mkdir(parents=True, exist_ok=True)
                for i in range(len(doc)):
                    q = d / f"p{i + 1:03d}.png"
                    if not q.exists():
                        pg = doc[i]
                        pg.render(scale=960 / pg.get_width()).to_pil().convert("RGB").save(q)
                    pngs.append(q)
            rec["artboards"] = len(pngs)
            key = rel.split("/")[0] if not rel.startswith("29_Maps") else "/".join(rel.split("/")[:2])
            if "/Flags/" in rel:
                key = "29_Maps/Flags-" + rel.split("/")[2]
            groups.setdefault(key, []).extend((q, Path(rel).stem + (f" {q.stem}" if len(pngs) > 1 else "")) for q in pngs)
            print(f"ok {len(pngs):4d} {rel}", flush=True)
        except Exception as e:
            rec["error"] = repr(e)[:300]
            print(f"ERR {rel} {rec['error']}", flush=True)
        index[rel] = rec
    for p in sorted(src.rglob("*.png")):          # flag PNGs
        rel = str(p.relative_to(src))
        groups.setdefault("29_Maps/Flags-" + rel.split("/")[2] + "-png", []).append((p, p.stem))
    sh = {}
    for key, items in groups.items():
        sh[key] = [str(x.relative_to(out)) for x in
                   sheets([i[0] for i in items], [i[1][:40] for i in items], vd / ("sheet-" + slug(key)), key,
                          cols=5, rows=5, tw=384, bg=(200, 200, 200))]
    (vd / "index.json").write_text(json.dumps({"files": index, "sheets": sh}, indent=1))


def _qa(p: Path) -> str:
    return str(p).replace("\\", "\\\\").replace('"', '\\"')


def main(argv):
    cmd, src, out = argv[0], Path(argv[1]), Path(argv[2])
    if cmd == "keynote":
        return cmd_keynote(src, out)
    if cmd == "vector":
        return cmd_vector(src, out)
    if cmd == "skeletons":
        cmd_skeletons(src, out)
    elif cmd == "render":
        cmd_render(src, out, argv[3] if len(argv) > 3 else None)
    elif cmd == "scan":
        cmd_scan(src, out)
    else:
        raise SystemExit(f"unknown command {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
