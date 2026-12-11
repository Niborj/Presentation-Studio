"""Imagery, product demonstration and reuse of approved template slides."""
from __future__ import annotations

import copy
import hashlib
import re
from functools import lru_cache
from pathlib import Path

from lxml import etree
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI

from ...core import OFFICIAL_TEMPLATE
from ..canvas import Element
from ..icons import brand_svg

from .base import CW, L, R, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line


def image_ring(spec: dict, ctx: Ctx):
    """Brand Hub 'frame and silhouette': imagery revealed through the Cato Ring."""
    rec = ctx.deck.add("image_ring", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=6.0, max_lines=3)
    d = 6.1
    cx, cy = 9.85, 3.75
    img = spec.get("image")
    if img and Path(img).exists():
        ring = c.image_cover(Path(img), cx - d / 2, cy - d / 2, d, d, name="!!Ring Hero", geometry="donut",
                             adj={"adj": 28000}, descr=spec.get("alt", "Image framed by the Cato Ring"), role="image",
                             overlap_ok=True)
        if ring.meta.get("effective_dpi", 300) < 110:
            ctx.warnings.append(f"slide {ctx.slide_no}: image {Path(img).name} is low resolution "
                                f"({ring.meta['effective_dpi']:.0f} dpi at this size)")
    else:
        if img:
            ctx.warnings.append(f"slide {ctx.slide_no}: image not found: {img} - used a gradient ring")
        ring = c.ring(cx, cy, d, name="!!Ring Hero", thickness=0.28, gradient=(("128461", 0, None), ("00392F", 100, None)),
                      role="ring")[0]
    body = c.text(L, 3.1, 5.6, 3.1, spec.get("text", ""), name="Body", size=18, min_size=14, color=c.s["text_secondary"],
                  line_spacing=1.25) if spec.get("text") else None
    frame_motion(m, kicker, head)
    m.add(ring, "zoom_fade", "after", dur=1000, scale_from=0.9, level="subtle")
    m.add(body, "fade", "with", delay=300, dur=600, level="subtle")
    source_line(rec, spec.get("source"))
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1500
    return rec


def demo(spec: dict, ctx: Ctx):
    """Product demonstration: screenshot in a browser frame with numbered callouts."""
    rec = ctx.deck.add("demo", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    fx, fy, fw, fh = L, 2.2, 7.9, 4.25
    frame = c.panel(fx, fy, fw, fh, name="Screen Frame", fill=c.s["panel"], line=c.s["panel_line"], radius=0.1)
    bar_dots = [c.ring(fx + 0.22 + i * 0.2, fy + 0.18, 0.11, name=f"Window Dot {i + 1}", kind="disc", color=c.s["panel_line"],
                       role="decor")[0] for i in range(3)]
    shot = spec.get("screenshot")
    inner = (fx + 0.12, fy + 0.36, fw - 0.24, fh - 0.48)
    if shot and Path(shot).exists():
        pic = c.image_cover(Path(shot), *inner, name="Screenshot", descr=spec.get("alt", "Product screenshot"))
        pic.container = frame.id
    else:
        ctx.warnings.append(f"slide {ctx.slide_no}: demo has no screenshot - a labelled placeholder was used")
        pic = c.text(inner[0], inner[1], inner[2], inner[3], "Product screenshot", name="Screenshot Placeholder", role="decor",
                     size=16, color=c.s["text_muted"], align="ctr", anchor="ctr", container=frame.id)
        pic.overlap_ok = True

    calls = clamp_items(spec.get("callouts", []), 1, 5, ctx, "demo.callouts")
    lx = fx + fw + 0.45
    lw = R - lx
    frame_motion(m, kicker, head)
    m.add(frame, "fade", "after", dur=500, level="subtle")
    m.add(pic, "fade", "with", delay=150, dur=600, level="subtle")
    y = 2.3
    # four callouts with text must still end above the source line: tighten the pitch to fit
    pitch = min(1.37, (6.42 - y) / max(len(calls), 1)) if any(co.get("text") for co in calls) else 0.82
    for i, co in enumerate(calls):
        px = inner[0] + inner[2] * co.get("x", 0.2 + 0.15 * i)
        py = inner[1] + inner[3] * co.get("y", 0.3 + 0.12 * i)
        marker = c.ring(px, py, 0.42, name=f"Callout {i + 1} Marker", kind="disc", color=c.s["accent"], role="diagram")[0]
        marker.container = frame.id
        num = c.text(px - 0.21, py - 0.15, 0.42, 0.3, str(i + 1), name=f"Callout {i + 1} Number", size=13, font_role="headline",
                     color=c.ink(), align="ctr", anchor="ctr", fit=False, autofit=False, container=marker.id)
        num.overlap_ok = True               # the number sits on its own marker disc, by design over the screenshot
        badge = c.text(lx, y, 0.4, 0.4, f"{i + 1}", name=f"Callout {i + 1} Badge", size=18, font_role="headline",
                       color=c.s["accent"], fit=False, autofit=False)
        t = c.text(lx + 0.45, y, lw - 0.45, 0.45, co["title"], name=f"Callout {i + 1} Title", size=16, min_size=13,
                   font_role="body_semibold", max_lines=1)
        tx = c.text(lx + 0.45, y + 0.42, lw - 0.45, min(0.62, pitch - 0.48), co.get("text", ""), name=f"Callout {i + 1} Text",
                    size=13, min_size=11, color=c.s["text_secondary"], max_lines=3 if pitch >= 1.3 else 2) if co.get("text") else None
        m.add(marker, "zoom_fade", m.step, dur=400, scale_from=0.3, level="subtle")
        m.add(num, "fade", "with", delay=100, dur=300, level="subtle")
        m.stagger([badge, t, tx], "float_up", first="with", gap=90, dur=450, level="subtle")
        y += pitch
    source_line(rec, spec.get("source"))
    return rec


# ---------------------------------------------------------------- template reuse
COMPONENTS = {
    # name: (light slide no, dark slide no, include layout artwork, default headline)
    "marketechture": (34, 70, False, "One platform, every edge, every engine"),
    "platform": (35, 71, False, "The Cato SASE Platform"),
    "world-map": (7, 43, True, "A global private backbone, close to every user"),
    "product-features": (33, 69, False, "Product features"),
}
FONT_MAP = {"Poppins Medium": "Archivo Medium", "Poppins SemiBold": "Archivo Medium", "Poppins Light": "Inter",
            "Poppins": "Inter", "Aptos": "Inter", "Aptos Display": "Archivo Medium",
            # weights the Brand Hub does not list (2.1): the nearest Hub style
            "Archivo SemiBold": "Archivo Medium", "Inter SemiBold": "Inter", "Calibri": "Inter", "Calibri Light": "Inter",
            "Arial": "Inter"}
COLOR_MAP = {"light": {"158864": "128461", "38DAA8": "128461", "62E3B1": "128461", "FF715B": "FF3749", "FFC857": "FFC820",
                       "182D29": "002C28", "182E2A": "002C28", "152A26": "002C28", "9955BA": "561E9B", "55CBF2": "00D8E0",
                       "2A3033": "464646", "B5CCCB": "C8C8C8", "EFEFF0": "F0F0F0", "F6F6F7": "FFFFFF",
                       # the light marketechture's own greys and ink (seen on white looks)
                       "F7F7F7": "F0F0F0", "F2F2F2": "F0F0F0", "F2F7F5": "F0F0F0", "FAFAFA": "FFFFFF",
                       "222C33": "002C28", "3F3F3F": "464646"},
             "dark": {"158864": "128461", "38DAA8": "00FFCC", "62E3B1": "00FFCC", "FF715B": "FF3749", "FFC857": "FFC820",
                      "182D29": "000000", "182E2A": "000000", "152A26": "000000", "9955BA": "561E9B", "55CBF2": "00D8E0",
                      "2A3033": "464646", "B5CCCB": "C8C8C8", "EFEFF0": "F0F0F0", "F6F6F7": "FFFFFF"}}



@lru_cache(maxsize=1)
def _source():
    from ...brand.build_base import _open_template
    return _open_template(OFFICIAL_TEMPLATE)


def _remap_xml(xml: str, variant: str) -> str:
    for a, b in FONT_MAP.items():
        xml = xml.replace(f'typeface="{a}"', f'typeface="{b}"')
    for a, b in COLOR_MAP[variant].items():
        xml = re.sub(f'val="{a}"', f'val="{b}"', xml, flags=re.I)
    return re.sub(r' panose="[0-9A-F]+"', "", xml)


def _copy_part(deck, part, variant):
    blob = part.blob
    if part.content_type == "image/svg+xml":
        blob = brand_svg(blob.decode("utf8", "ignore"), "light" if variant == "light" else "dark").encode("utf8")
    key = ("tpl", hashlib.sha1(blob).hexdigest())
    if key in deck.media_cache:
        return deck.media_cache[key]
    ext = Path(str(part.partname)).suffix
    pkg = deck.prs.part.package
    new = Part(PackURI(pkg.next_partname("/ppt/media/tpl%d" + ext)), part.content_type, pkg, blob)
    deck.media_cache[key] = new
    return new


def _shade_imported(node) -> None:
    """Approved template artwork keeps its shapes and colours, but no flat fills: every shape fill
    becomes a shaded gradient of its own (re-themed) palette colour."""
    from .. import fx
    P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
    A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
    import copy
    for sppr in node.iter(f"{{{P_NS}}}spPr"):
        sf = sppr.find(f"{{{A_NS}}}solidFill")
        if sf is None or not len(sf):
            continue
        clr = sf[0]
        if etree.QName(clr).localname == "srgbClr":
            al = clr.find(f"{{{A_NS}}}alpha")
            alpha = int(al.get("val")) / 1000 if al is not None else None
            grad = etree.fromstring(f'<r xmlns:a="{A_NS}">{fx.shade_fill(clr.get("val"), alpha)}</r>')[0]
        else:                                          # theme colour: shade it with the same transforms
            grad = etree.fromstring(f'<r xmlns:a="{A_NS}"><a:gradFill rotWithShape="1"><a:gsLst/>'
                                    f'<a:lin ang="5400000" scaled="0"/></a:gradFill></r>')[0]
            for pos, mod in ((0, 100), (52000, 90), (100000, 75)):
                gs = etree.SubElement(grad[0], f"{{{A_NS}}}gs", pos=str(pos))
                c_ = copy.deepcopy(clr)
                if mod != 100:
                    etree.SubElement(c_, f"{{{A_NS}}}lumMod", val=str(mod * 1000))
                gs.append(c_)
        sppr.replace(sf, grad)


def template_slide(spec: dict, ctx: Ctx):
    """Import an approved, editable component slide from the official template, re-themed
    to the Brand Hub (fonts, colours, SVG artwork). Relationship ids are rewritten so
    every picture resolves in the new package."""
    key = spec["component"]
    light_no, dark_no, layout_art, default_head = COMPONENTS[key]
    variant = "light" if ctx.theme == "light" else "dark"
    src = _source().slides[(light_no if variant == "light" else dark_no) - 1]
    rec = ctx.deck.add(f"template_slide:{key}", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {"headline": spec.get("headline", default_head), "kicker": spec.get("kicker")})
    R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    trees = []
    if layout_art:
        trees.append((src.slide_layout.part, src.slide_layout.shapes._spTree))
    trees.append((src.part, src.shapes._spTree))
    A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
    P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"

    def _xfrm(node):
        x = node.find(f".//{{{A_NS}}}xfrm")
        if x is None:
            x = node.find(f".//{{{P_NS}}}xfrm")
        if x is None:
            return None
        off, ext = x.find(f"{{{A_NS}}}off"), x.find(f"{{{A_NS}}}ext")
        if off is None or ext is None or not ext.get("cx"):
            return None
        return int(off.get("x")), int(off.get("y")), int(ext.get("cx")), int(ext.get("cy"))

    nodes = []
    for part, tree in trees:
        for child in tree.iterchildren():
            tag = etree.QName(child).localname
            if tag not in ("sp", "pic", "grpSp", "cxnSp", "graphicFrame"):
                continue
            if child.find(f".//{{{P_NS}}}ph") is not None:
                continue  # placeholders (old title) are replaced by our headline
            xf = _xfrm(child)
            if tag == "sp" and xf and xf[1] < 1.4 * 914400 and child.find(f".//{{{A_NS}}}t") is not None:
                continue  # the asset slide's own title text box ("Marketechture") - our headline replaces it
            node = etree.fromstring(_remap_xml(etree.tostring(child).decode("utf8"), variant))
            _shade_imported(node)
            for el in node.iter():
                for attr in ("embed", "link", "id"):
                    rid = el.get(f"{{{R_NS}}}{attr}")
                    if rid and rid in part.rels:
                        rel = part.rels[rid]
                        if rel.is_external:
                            continue
                        new_part = _copy_part(ctx.deck, rel.target_part, variant)
                        el.set(f"{{{R_NS}}}{attr}", c.slide.part.relate_to(new_part, rel.reltype))
            if _xfrm(node):
                nodes.append(node)
    # wrap the artwork in one native group, scaled to the content area (keeps it editable,
    # clear of the headline and footer, and animatable as a unit)
    boxes = [_xfrm(n) for n in nodes]
    bx0 = min(b[0] for b in boxes); by0 = min(b[1] for b in boxes)
    bx1 = max(b[0] + b[2] for b in boxes); by1 = max(b[1] + b[3] for b in boxes)
    bw, bh = bx1 - bx0, by1 - by0
    from ...core import emu as _emu
    area = (L, 2.0, CW, 4.45)
    scale = min(_emu(area[2]) / bw, _emu(area[3]) / bh)
    gw, gh = int(bw * scale), int(bh * scale)
    gx = _emu(area[0]) + (_emu(area[2]) - gw) // 2
    gy = _emu(area[1]) + (_emu(area[3]) - gh) // 2
    gid = c._next_id()
    grp = etree.fromstring(
        f'<p:grpSp xmlns:p="{P_NS}" xmlns:a="{A_NS}"><p:nvGrpSpPr><p:cNvPr id="{gid}" name="Template Artwork - {key}" '
        f'descr="Approved component from the official Cato template, re-themed"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        f'<p:grpSpPr><a:xfrm><a:off x="{gx}" y="{gy}"/><a:ext cx="{gw}" cy="{gh}"/><a:chOff x="{bx0}" y="{by0}"/>'
        f'<a:chExt cx="{bw}" cy="{bh}"/></a:xfrm></p:grpSpPr></p:grpSp>')
    nid = gid + 1
    for n in nodes:
        for cnv in n.iter(f"{{{P_NS}}}cNvPr"):
            cnv.set("id", str(nid))
            nid += 1
        grp.append(n)
    c.tree.append(grp)
    art = c.record(Element(gid, f"Template Artwork - {key}", "imported", gx / 914400, gy / 914400, gw / 914400, gh / 914400,
                           is_text_shape=False, meta={"source": f"official template slide {light_no if variant == 'light' else dark_no}",
                                                      "shapes": len(nodes), "scale": round(scale, 3)}))
    frame_motion(m, kicker, head)
    m.add(art, "zoom_fade", "after", dur=800, scale_from=0.94, level="subtle")
    source_line(rec, spec.get("source"))
    rec.meta = {"reused_from": key}
    return rec
