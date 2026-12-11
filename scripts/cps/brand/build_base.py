"""Build templates/base/cato-base.pptx from the official Cato template.

What is kept from the official .potx (precedence 2 - template conventions):
  * the package itself: presentation settings, 16:9 size, notes/handout masters,
    table styles and the MSIP sensitivity label in docProps/custom.xml
  * two masters (Light = master 1, Dark = master 2) and the layout names /
    title geometry users already know (title inset 0.53-0.6in, footer band)

What is replaced because the Brand Hub overrides it (precedence 1):
  * fonts Poppins -> Archivo Medium (headlines) / Inter (body)
  * colour scheme -> Brand Hub palette, one theme per master
  * 3D ring artwork and glow pictures -> removed (dimensional ring is retired);
    flat rings are composed per slide as native shapes so they can Morph
  * inset rounded "frame" panel -> full-bleed canvas (Brand Hub PowerPoint preview)
  * footer -> official logo (SVG + PNG fallback), confidentiality line, slide number

Everything that is removed is listed in references/brand-system.md (conflicts).
"""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.oxml import parse_xml

from ..core import ASSETS, BASE_TEMPLATE, OFFICIAL_TEMPLATE, emu, surface, tokens

NSDECL = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
          'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
SVG_EXT = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
YEAR = 2026
CONFIDENTIAL = f"©{YEAR} Cato Networks, Inc. Confidential and proprietary."


# ----------------------------------------------------------------- theme XML
def theme_xml(original: str, dark: bool) -> str:
    t = tokens()
    if dark:
        c = dict(dk1="000000", lt1="FFFFFF", dk2="002C28", lt2="C8C8C8",
                 accent1="128461", accent2="00FFCC", accent3="00D8E0", accent4="7BCF91",
                 accent5="FFC820", accent6="FF3749", hlink="00FFCC", folHlink="7BCF91")
    else:
        c = dict(dk1="002C28", lt1="FFFFFF", dk2="003E34", lt2="F0F0F0",
                 accent1="128461", accent2="003E34", accent3="7BCF91", accent4="00D8E0",
                 accent5="FFC820", accent6="FF3749", hlink="128461", folHlink="006F53")
    scheme = "".join(f"<a:{k}><a:srgbClr val=\"{v}\"/></a:{k}>" for k, v in c.items())
    name = "Cato Brand Hub 2026 " + ("Dark" if dark else "Light")
    x = re.sub(r"<a:clrScheme name=\"[^\"]*\">.*?</a:clrScheme>",
               f"<a:clrScheme name=\"{name}\">{scheme}</a:clrScheme>", original, flags=re.S)
    head = t["typography"]["families"]["headline"]["name"]
    body = t["typography"]["families"]["body"]["name"]
    x = re.sub(r"(<a:majorFont>\s*<a:latin typeface=\")[^\"]*(\")", rf"\g<1>{head}\g<2>", x)
    x = re.sub(r"(<a:minorFont>\s*<a:latin typeface=\")[^\"]*(\")", rf"\g<1>{body}\g<2>", x)
    x = re.sub(r"<a:fontScheme name=\"[^\"]*\">", "<a:fontScheme name=\"Cato Archivo Inter\">", x)
    x = re.sub(r"(<a:theme [^>]*name=\")[^\"]*(\")", rf"\g<1>{name}\g<2>", x)
    # panose/pitch hints describe the old faces; drop them so PowerPoint matches by name
    x = re.sub(r' panose="[0-9A-F]+"', "", x)
    return x


# ------------------------------------------------------------- shape helpers
def _sp_ph(id_, name, ph_type, idx, x, y, w, h, *, anchor="t", body_pr_extra="", lst_style="",
           prompt="", size=None):
    ph_attr = f' type="{ph_type}"' if ph_type else ""
    idx_attr = f' idx="{idx}"' if idx is not None else ""
    sz = f' sz="{size}"' if size else ""
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{id_}" name="{name}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            f'<p:nvPr><p:ph{ph_attr}{sz}{idx_attr}/></p:nvPr></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"{body_pr_extra}><a:normAutofit/></a:bodyPr>'
            f'<a:lstStyle>{lst_style}</a:lstStyle><a:p><a:r><a:rPr lang="en-US"/><a:t>{prompt}</a:t></a:r></a:p></p:txBody></p:sp>')


def _lvl1(size_pt, color=None, font=None, bold=False, caps=False, spacing=None, line=None):
    clr = f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>' if color else ""
    fnt = f'<a:latin typeface="{font}"/>' if font else ""
    b = ' b="1"' if bold else ' b="0"'
    cap = ' cap="all"' if caps else ""
    spc = f' spc="{spacing}"' if spacing is not None else ""
    ln = f'<a:lnSpc><a:spcPct val="{int(line * 100000)}"/></a:lnSpc>' if line else ""
    return (f'<a:lvl1pPr marL="0" indent="0">{ln}<a:buNone/>'
            f'<a:defRPr sz="{int(size_pt * 100)}"{b}{cap}{spc}>{clr}{fnt}</a:defRPr></a:lvl1pPr>')


def _textbox(id_, name, x, y, w, h, text_xml, anchor="t"):
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{id_}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr>'
            f'<a:lstStyle/>{text_xml}</p:txBody></p:sp>')


def _pic(id_, name, rid_png, rid_svg, x, y, w, h):
    svg = (f'<a:extLst><a:ext uri="{SVG_EXT}"><asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" '
           f'r:embed="{rid_svg}"/></a:ext></a:extLst>') if rid_svg else ""
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="{id_}" name="{name}" descr="Cato Networks logo"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
            f'<p:nvPr userDrawn="1"/></p:nvPicPr><p:blipFill><a:blip r:embed="{rid_png}">{svg}</a:blip><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')


def _bg(kind: str) -> str:
    bg = surface(kind)["background"]
    if "gradient" in bg:
        a, b = bg["gradient"]
        ang = int(bg["angle"] * 60000)
        hold = '<a:gs pos="55000"><a:srgbClr val="%s"/></a:gs>' % a if kind == "green" else ""
        return (f'<p:bg><p:bgPr><a:gradFill flip="none" rotWithShape="1"><a:gsLst>'
                f'<a:gs pos="0"><a:srgbClr val="{a}"/></a:gs>{hold}'
                f'<a:gs pos="100000"><a:srgbClr val="{b}"/></a:gs></a:gsLst>'
                f'<a:lin ang="{ang}" scaled="0"/></a:gradFill><a:effectLst/></p:bgPr></p:bg>')
    return f'<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{bg["solid"]}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'


# --------------------------------------------------------------- footer
def _footer(start_id: int, logo_rids: tuple[str, str | None], surface_name: str, with_number=True) -> str:
    g = tokens()["grid"]["footer"]
    s = surface(surface_name)
    lw = g["logo"]["w_in"]
    lh = lw / tokens()["logo"]["aspect"]
    parts = [_pic(start_id, "Footer Logo", logo_rids[0], logo_rids[1], g["logo"]["x_in"], g["logo"]["y_in"] + 0.02, lw, lh)]
    conf = (f'<a:p><a:r><a:rPr lang="en-US" sz="800" dirty="0"><a:solidFill><a:srgbClr val="{s["text_muted"]}"/></a:solidFill>'
            f'<a:latin typeface="+mn-lt"/></a:rPr><a:t>{CONFIDENTIAL}</a:t></a:r></a:p>')
    parts.append(_textbox(start_id + 1, "Footer Confidential", g["confidential"]["x_in"], g["confidential"]["y_in"] + 0.04,
                          4.5, 0.2, conf))
    if with_number:
        num = (f'<a:p><a:pPr algn="r"/><a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum">'
               f'<a:rPr lang="en-US" sz="900"><a:solidFill><a:srgbClr val="{s["text_secondary"]}"/></a:solidFill>'
               f'<a:latin typeface="+mn-lt"/></a:rPr><a:t>‹#›</a:t></a:fld></a:p>')
        sp = _textbox(start_id + 2, "Footer Slide Number", g["slide_number"]["x_in"], g["slide_number"]["y_in"] + 0.06,
                      0.38, 0.2, num)
        parts.append(sp.replace('wrap="none"', 'wrap="square"'))
    return "".join(parts)


# --------------------------------------------------------------- layouts
TITLE_X, TITLE_Y, TITLE_W, TITLE_H = 0.6, 0.62, 11.0, 1.25


def layout_specs(dark: bool) -> list[dict]:
    """Layout set per master. 'surface' drives background, text colour and logo variant."""
    base = "dark" if dark else "light"
    return [
        {"name": "Title", "surface": "green", "footer": False, "hero_logo": True, "ph": [
            ("ctrTitle", None, "Title", 0.6, 2.35, 7.6, 2.0, "b", "Presentation title"),
            ("subTitle", 1, "Subtitle", 0.6, 4.55, 7.2, 0.8, "t", "Subtitle"),
            ("body", 13, "Presenter", 0.6, 6.15, 6.0, 0.3, "t", "Presenter name"),
            ("body", 14, "Presenter Role", 0.6, 6.47, 6.0, 0.3, "t", "Role · Date")]},
        {"name": "Section Divider", "surface": "green", "footer": True, "ph": [
            ("title", None, "Title", 0.6, 3.0, 8.0, 1.6, "b", "Section title"),
            ("body", 10, "Section Number", 0.6, 1.7, 3.0, 1.0, "b", "01"),
            ("body", 11, "Section Lead", 0.6, 4.75, 7.5, 0.9, "t", "One line on what this section proves")]},
        {"name": "Title Only", "surface": base, "footer": True, "ph": [
            ("title", None, "Title", TITLE_X, TITLE_Y, TITLE_W, TITLE_H, "t", "Takeaway headline")]},
        {"name": "Title and Content", "surface": base, "footer": True, "ph": [
            ("title", None, "Title", TITLE_X, TITLE_Y, TITLE_W, TITLE_H, "t", "Takeaway headline"),
            ("body", 1, "Content", 0.6, 2.15, 12.1, 4.3, "t", "Supporting points")]},
        {"name": "Two Content", "surface": base, "footer": True, "ph": [
            ("title", None, "Title", TITLE_X, TITLE_Y, TITLE_W, TITLE_H, "t", "Takeaway headline"),
            ("body", 1, "Left Content", 0.6, 2.15, 5.85, 4.3, "t", "Left"),
            ("body", 2, "Right Content", 6.85, 2.15, 5.85, 4.3, "t", "Right")]},
        {"name": "Title and Picture", "surface": base, "footer": True, "ph": [
            ("title", None, "Title", TITLE_X, TITLE_Y, 5.6, TITLE_H, "t", "Takeaway headline"),
            ("body", 1, "Content", 0.6, 2.15, 5.6, 4.3, "t", "Supporting points"),
            ("pic", 12, "Picture", 6.85, 0.62, 5.88, 5.88, "t", "")]},
        {"name": "Statement", "surface": base, "footer": True, "ph": [
            ("title", None, "Statement", 0.6, 1.6, 10.6, 3.9, "ctr", "One idea, said boldly")]},
        {"name": "Statement Green", "surface": "green", "footer": True, "ph": [
            ("title", None, "Statement", 0.6, 1.6, 10.6, 3.9, "ctr", "One idea, said boldly")]},
        {"name": "Blank", "surface": base, "footer": True, "ph": []},
        {"name": "Blank Green", "surface": "green", "footer": True, "ph": []},
        {"name": "Closing", "surface": "green", "footer": False, "hero_logo": True, "ph": [
            ("title", None, "Closing Line", 0.6, 2.6, 7.6, 1.8, "b", "Thank you"),
            ("body", 10, "Contact", 0.6, 4.6, 7.0, 0.9, "t", "name@catonetworks.com")]},
    ]


def _ph_lst_style(spec_ph, surf: dict) -> str:
    kind = spec_ph[0]
    if kind in ("ctrTitle",):
        return _lvl1(48, line=0.95)
    if kind == "title":
        if spec_ph[2] == "Statement":
            return _lvl1(48, line=0.95)
        if spec_ph[2] == "Closing Line":
            return _lvl1(54, line=0.95)
        return ""
    if kind == "subTitle":
        return _lvl1(20, surf["text_secondary"], line=1.1)
    if spec_ph[2] == "Section Number":
        return _lvl1(66, surf["accent"], font="+mj-lt")
    if spec_ph[2] == "Presenter":
        return _lvl1(13, surf["text"], font="Inter", bold=True)   # Hub subhead weight
    if spec_ph[2] == "Presenter Role":
        return _lvl1(12, surf["text_secondary"])
    if spec_ph[2] in ("Section Lead", "Contact"):
        return _lvl1(18, surf["text_secondary"], line=1.1)
    return ""


def layout_xml(spec: dict, logo_rids: dict) -> str:
    surf_name = spec["surface"]
    surf = surface(surf_name)
    shapes = []
    sid = 2
    for ph in spec["ph"]:
        kind, idx, name, x, y, w, h, anchor, prompt = ph
        shapes.append(_sp_ph(sid, name, kind, idx, x, y, w, h, anchor=anchor,
                             lst_style=_ph_lst_style(ph, surf), prompt=prompt))
        sid += 1
    logo_variant = "color" if surf_name == "light" else "white"
    if spec.get("hero_logo"):
        lw = 1.15
        shapes.append(_pic(sid, "Hero Logo", *logo_rids[logo_variant], 0.6, 0.6, lw, lw / tokens()["logo"]["aspect"]))
        sid += 1
    if spec["footer"]:
        shapes.append(_footer(sid, logo_rids[logo_variant], surf_name))
    clr = ('<p:clrMapOvr><a:overrideClrMapping bg1="dk1" tx1="lt1" bg2="dk2" tx2="lt2" accent1="accent1" accent2="accent2" '
           'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/></p:clrMapOvr>'
           if surf_name == "green" and spec.get("_light_master") else '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>')
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:sldLayout {NSDECL} showMasterSp="0" preserve="1" userDrawn="1">'
            f'<p:cSld name="{spec["name"]}">{_bg(surf_name)}<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            f'<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f'{"".join(shapes)}</p:spTree></p:cSld>{clr}</p:sldLayout>')


# --------------------------------------------------------------- masters
def master_xml(dark: bool, layout_rids: list[str], logo_rids: dict) -> str:
    surf_name = "dark" if dark else "light"
    s = surface(surf_name)
    clrmap = ('bg1="dk1" tx1="lt1" bg2="dk2" tx2="lt2"' if dark else 'bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2"')
    clrmap += (' accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" '
               'accent6="accent6" hlink="hlink" folHlink="folHlink"')
    title = _sp_ph(2, "Title Placeholder", "title", None, TITLE_X, TITLE_Y, TITLE_W, TITLE_H, prompt="Takeaway headline")
    body = _sp_ph(3, "Text Placeholder", "body", 1, 0.6, 2.15, 12.1, 4.3, prompt="Supporting points")
    logo_variant = "white" if dark else "color"
    footer = _footer(4, logo_rids[logo_variant], surf_name)
    ids = "".join(f'<p:sldLayoutId id="{2147483700 + (100 if dark else 0) + i}" r:id="{rid}"/>' for i, rid in enumerate(layout_rids))
    head_pt = 34
    t = tokens()["typography"]
    lead = t["line_spacing"]["headline"]
    title_style = (f'<p:titleStyle><a:lvl1pPr algn="l" defTabSz="914400" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1">'
                   f'<a:lnSpc><a:spcPct val="{int(lead * 100000)}"/></a:lnSpc><a:spcBef><a:spcPct val="0"/></a:spcBef><a:buNone/>'
                   f'<a:defRPr sz="{head_pt * 100}" b="0" kern="1200" spc="-20"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill>'
                   f'<a:latin typeface="+mj-lt"/><a:ea typeface="+mj-ea"/><a:cs typeface="+mj-cs"/></a:defRPr></a:lvl1pPr></p:titleStyle>')

    def lvl(n, sz, bullet, marl, indent, color="tx1"):
        bu = (f'<a:buClr><a:srgbClr val="{s["accent"]}"/></a:buClr><a:buFont typeface="Inter"/><a:buChar char="{bullet}"/>'
              if bullet else '<a:buNone/>')
        return (f'<a:lvl{n}pPr marL="{marl}" indent="{indent}" algn="l" defTabSz="914400" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1">'
                f'<a:lnSpc><a:spcPct val="115000"/></a:lnSpc><a:spcBef><a:spcPts val="600"/></a:spcBef>{bu}'
                f'<a:defRPr sz="{sz}" kern="1200"><a:solidFill><a:schemeClr val="{color}"/></a:solidFill>'
                f'<a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/><a:cs typeface="+mn-cs"/></a:defRPr></a:lvl{n}pPr>')
    body_style = ("<p:bodyStyle>" + lvl(1, 1600, None, 0, 0) + lvl(2, 1600, "–", 285750, -285750)
                  + lvl(3, 1400, "–", 571500, -285750) + lvl(4, 1400, "–", 857250, -285750)
                  + lvl(5, 1200, "–", 1143000, -285750) + "".join(lvl(n, 1200, "–", 1143000 + 285750 * (n - 5), -285750) for n in range(6, 10))
                  + "</p:bodyStyle>")
    other = ('<p:otherStyle><a:defPPr><a:defRPr lang="en-US"/></a:defPPr>'
             + "".join(f'<a:lvl{n}pPr marL="{(n - 1) * 457200}" algn="l" defTabSz="914400" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1">'
                       f'<a:defRPr sz="1600" kern="1200"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="+mn-lt"/>'
                       f'<a:ea typeface="+mn-ea"/><a:cs typeface="+mn-cs"/></a:defRPr></a:lvl{n}pPr>' for n in range(1, 10))
             + '</p:otherStyle>')
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:sldMaster {NSDECL} preserve="1">'
            f'<p:cSld name="Cato {"Dark" if dark else "Light"}">{_bg(surf_name)}<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            f'<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f'{title}{body}{footer}</p:spTree></p:cSld><p:clrMap {clrmap}/><p:sldLayoutIdLst>{ids}</p:sldLayoutIdLst>'
            f'<p:txStyles>{title_style}{body_style}{other}</p:txStyles></p:sldMaster>')


# --------------------------------------------------------------- packaging
def _open_template(path: Path) -> Presentation:
    """Load the .potx as a presentation (python-pptx refuses the template content type)."""
    src = zipfile.ZipFile(path)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
        for item in src.infolist():
            if item.filename.startswith("[trash]"):
                continue
            data = src.read(item.filename)
            if item.filename == "[Content_Types].xml":
                data = data.replace(b"presentationml.template.main+xml", b"presentationml.presentation.main+xml")
            out.writestr(item, data)
    buf.seek(0)
    return Presentation(buf)


_MEDIA_CACHE: dict[tuple[int, Path], Part] = {}


def _add_media(part, package, path: Path, content_type: str) -> str:
    """Relate `part` to one shared media part per file (no duplicate logo copies)."""
    key = (id(package), path)
    media = _MEDIA_CACHE.get(key)
    if media is None:
        ext = path.suffix.lstrip(".")
        partname = package.next_partname("/ppt/media/cato%d." + ext)
        media = Part(PackURI(partname), content_type, package, path.read_bytes())
        _MEDIA_CACHE[key] = media
    return part.relate_to(media, RT.IMAGE)


class _LazyLogos(dict):
    """Logo rIds created on first use, so each layout only references the variant it shows."""

    def __init__(self, part, package):
        super().__init__()
        self.part, self.package = part, package

    def __missing__(self, variant):
        stem = ASSETS / "logos" / f"cato_logo_rgb_{variant}_art_101"
        val = (_add_media(self.part, self.package, stem.with_suffix(".png"), "image/png"),
               _add_media(self.part, self.package, stem.with_suffix(".svg"), "image/svg+xml"))
        self[variant] = val
        return val


def _logo_rids(part, package) -> dict:
    return _LazyLogos(part, package)


def _clear_rels(part, keep_types=(RT.SLIDE_MASTER, RT.THEME)) -> None:
    """Forget every relationship except the structural ones (old 3D ring art, glows, logos)."""
    for rid, rel in list(part.rels.items()):
        if rel.reltype not in keep_types:
            part.rels.pop(rid)


def build(out: Path = BASE_TEMPLATE, src: Path = OFFICIAL_TEMPLATE) -> Path:
    prs = _open_template(src)
    pres_part = prs.part
    package = pres_part.package

    # 1. drop the 72 example slides (assets live on in the component library)
    sld_id_lst = prs.slides._sldIdLst
    for sld_id in list(sld_id_lst):
        pres_part.drop_rel(sld_id.rId)
        sld_id_lst.remove(sld_id)

    # 2. drop revision history and SharePoint metadata; keep the MSIP label (docProps/custom.xml)
    for rid, rel in list(pres_part.rels.items()):
        if any(k in rel.reltype for k in ("changesInfo", "customXml")):
            pres_part.drop_rel(rid)
    # remove sections that referenced the example slides
    pres_el = pres_part._element
    for ext in pres_el.findall(".//{http://schemas.openxmlformats.org/presentationml/2006/main}ext"):
        if ext.find("{http://schemas.microsoft.com/office/powerpoint/2010/main}sectionLst") is not None:
            ext.getparent().remove(ext)

    # 3. rebuild masters and their layouts
    for mi, master in enumerate(prs.slide_masters):
        dark = mi == 1
        mpart = master.part
        theme_part = mpart.part_related_by(RT.THEME)
        theme_part._blob = theme_xml(theme_part.blob.decode("utf8"), dark).encode("utf8")

        layouts = list(master.slide_layouts)
        specs = layout_specs(dark)
        keep = layouts[:len(specs)]
        # remove surplus layouts from this master
        lst = master._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}sldLayoutIdLst")
        for lay in layouts[len(specs):]:
            for el in list(lst):
                if mpart.related_part(el.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")) is lay.part:
                    mpart.drop_rel(el.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"))
                    lst.remove(el)
        layout_rids = []
        for el in lst:
            layout_rids.append(el.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"))
        for lay, spec in zip(keep, specs):
            lp = lay.part
            _clear_rels(lp)
            rids = _logo_rids(lp, package)
            spec = {**spec, "_light_master": not dark}
            lp._element = parse_xml(layout_xml(spec, rids).encode("utf8"))
        _clear_rels(mpart, keep_types=(RT.THEME, RT.SLIDE_LAYOUT))
        rids = _logo_rids(mpart, package)
        mpart._element = parse_xml(master_xml(dark, layout_rids, rids).encode("utf8"))

    # 4. notes and handout masters: brand fonts for speaker notes and handouts
    for rel in pres_part.rels.values():
        if rel.reltype in (RT.NOTES_MASTER, RT.HANDOUT_MASTER):
            nm = rel.target_part
            th = nm.part_related_by(RT.THEME)
            th._blob = theme_xml(th.blob.decode("utf8"), dark=False).encode("utf8")

    prs.core_properties.title = "Cato Networks presentation"
    prs.core_properties.author = "Cato Networks"
    prs.core_properties.revision = 1
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out)
    return out


if __name__ == "__main__":
    print(build())
