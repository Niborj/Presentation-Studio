"""Slide composition canvas.

Every visual is a native, editable PowerPoint object written as DrawingML so we
control fills, alpha, geometry adjustments and naming exactly. Each element is
recorded in `SlideCanvas.elements` (bbox, role, text metrics, colours) - that
registry is what the design QA and the motion planner work from.

Text markup: `*words*` renders in the surface accent colour, `**words**` in bold.
"""
from __future__ import annotations

import math

import html
import re
from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI

from ..core import ASSETS, emu, font_face, mix, surface, tokens
from . import fx, i18n, textfit

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NSDECL = f'xmlns:a="{A}" xmlns:p="{P}" xmlns:r="{R}"'
SVG_EXT = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
PT_PER_IN = 72.0
SOLID_PRST = {"rect", "roundRect", "ellipse", "trapezoid", "homePlate", "chevron", "hexagon", "round2SameRect",
              "snip2SameRect", "flowChartAlternateProcess", "pie", "triangle", "rightArrow"}
RING_PRST = {"donut", "blockArc"}
# The Cato Ring (Brand Hub, catonetworks.com/company/brand/#ring) - see references/brand-system.md "The Ring".
# Every donut a deck draws is one of two things. The Ring itself - the hero, a focal point, a frame, a backdrop, a diagram's
# hub (role ring or backdrop, or named as the Ring) - is drawn exactly as the Hub shows it: official proportion, Cato Green
# flat or the Hub's green gradient, opaque, no glow, shadow or light, never squashed. Anything else ring-shaped (a node's
# outline, a status mark, a gauge track) is a diagram mark: flat, no glow, and thinner than the Ring so it never passes for it.
RING_ROLES = {"ring", "backdrop"}
RING_NAMES = ("!!Ring", "Ring Hero", "Ring Echo")
RING_GREEN = "128461"
HUB_GRADIENT = [("128461", 0, None), ("00392F", 100, None)]     # Hub "green gradient application", top left to bottom right
RING_MARK_MAX = 0.12                # a diagram mark's band, as a share of its diameter (the Ring's is 21.94%)
RING_MIN_CONTRAST = 2.4             # the Ring against its surface (Cato Green on Black is 4.6:1, on Dark Pine 3.2:1)


def is_brand_ring(role: str, name: str) -> bool:
    """True where a ring-shaped part is the Cato Ring rather than a diagram mark."""
    return role in RING_ROLES or any(k in name for k in RING_NAMES)
VIDEO_CT = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".wmv": "video/x-ms-wmv",
            ".avi": "video/x-msvideo"}
RT_MEDIA = "http://schemas.microsoft.com/office/2007/relationships/media"



@dataclass
class Element:
    id: int
    name: str
    role: str                      # title | text | panel | decor | backdrop | ring | diagram | connector | icon | image | chart | table
    x: float
    y: float
    w: float
    h: float
    text: str = ""
    font_role: str | None = None
    size_pt: float | None = None
    color: str | None = None
    fill: str | None = None        # resolved opaque fill (after alpha) for contrast QA
    lines: int = 0
    text_h: float = 0.0            # measured text height (in) at creation
    container: int | None = None   # id of the panel/shape this sits inside (overlap allowed)
    overlap_ok: bool = False       # decorative layer that may sit under/over others
    is_text_shape: bool = True
    is_graphic: bool = False
    meta: dict = field(default_factory=dict)

    @property
    def box(self):
        return self.x, self.y, self.x + self.w, self.y + self.h


def _esc(t: str) -> str:
    return html.escape(t, quote=False)


def parse_markup(text: str) -> list[tuple[str, dict]]:
    """'Plain *accent* and **bold**' -> [(text, {accent?, bold?}), ...]"""
    out = []
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not tok:
            continue
        if tok.startswith("**"):
            out.append((tok[2:-2], {"bold": True}))
        elif tok.startswith("*"):
            out.append((tok[1:-1], {"accent": True}))
        else:
            out.append((tok, {}))
    return out


def plain(text: str) -> str:
    return "".join(t for t, _ in parse_markup(text))


def _balanced_w(paras: list[str], role: str, pt: float, w: float, spacing_pt: float = 0.0,
                always: bool = False) -> float | None:
    """The box width (in) at which these paragraphs keep their line counts with even lines - no lonely last word -
    or None to keep the box as given: nothing wraps, a paragraph runs past four lines (a column, not a label), or,
    unless `always` (headlines), no last line is short. 39% of wrapped headlines and 47% of short texts across ten
    rebuilt decks ended on one word (1.25.0)."""
    box = w * PT_PER_IN
    need, short, wrapped = 0.0, False, False
    for p in paras:
        if not p.strip():
            continue
        lines = textfit.wrap(p, role, pt, box, spacing_pt)
        if len(lines) == 1:
            need = max(need, textfit.width_pt(p, role, pt, spacing_pt))
            continue
        if len(lines) > (3 if always else 4):
            return None
        wrapped = True
        short = short or len(lines[-1].split()) == 1 or textfit.width_pt(lines[-1], role, pt, spacing_pt) < 0.4 * box
        need = max(need, textfit.balance(p, role, pt, box, spacing_pt))
    # PowerPoint needs its end allowance beside a lone long word ("Microsoft" broke in a box 0.02in wider than it):
    # the balanced box keeps that much room past the longest line
    room = textfit.END_EM.get(role, 0.27) * pt
    if not wrapped or (not short and not always) or need + room >= box:
        return None
    if all(textfit.wrap(p, role, pt, need + room, spacing_pt) == textfit.wrap(p, role, pt, box, spacing_pt)
           for p in paras if p.strip()):
        return None                                  # no word moves ("Microsoft / Copilot"): keep the box
    return (need + room) / PT_PER_IN


class SlideCanvas:
    def __init__(self, slide, surface_name: str, deck=None):
        self.slide = slide
        self.deck = deck
        self.surface_name = surface_name
        self.s = surface(surface_name)
        self.tree = slide.shapes._spTree
        self.elements: list[Element] = []
        self.bg_hex = self._surface_bg()

    # ------------------------------------------------------------ basics
    @property
    def look(self):
        return getattr(self.deck, "look", None)

    @property
    def dark(self) -> bool:
        return self.surface_name != "light"

    @property
    def accent_text(self) -> str:
        """Accent for small labels (kickers, tags): on light surfaces the deeper brand green
        006F53 keeps AA contrast even over tinted daylight plates."""
        return "006F53" if self.surface_name == "light" else self.s["accent"]


    def ink(self, fill: str | None = None) -> str:
        """Text colour for words set on a filled shape (the surface accent by default): black on Highlight
        Green and Risk Red, white on Cato Green - whichever reads better."""
        from ..core import contrast
        fill = fill or self.s["accent"]
        return "000000" if contrast(fill, "000000") > contrast(fill, "FFFFFF") else "FFFFFF"

    def _surface_bg(self) -> str:
        b = self.s["background"]
        if "solid" in b:
            return b["solid"]
        a, c = b["gradient"]
        return mix(a, c, 0.25)  # text sits on the darker side of the gradient

    def _next_id(self) -> int:
        ids = [int(x) for x in self.tree.xpath(".//p:cNvPr/@id")]
        return max(ids + [1]) + 1

    def _append(self, xml: str) -> etree._Element:
        el = etree.fromstring(f'<root {NSDECL}>{xml}</root>')[0]
        self.tree.append(el)
        return el

    def record(self, el: Element) -> Element:
        self.elements.append(el)
        return el

    def by_name(self, name: str) -> Element:
        return next(e for e in self.elements if e.name == name)

    # ------------------------------------------------------------ fills
    @staticmethod
    def fill_xml(fill: str | None, alpha: int | None = None, gradient: tuple | None = None, angle: float = 90) -> str:
        if gradient:
            stops = "".join(
                f'<a:gs pos="{int(p * 1000)}"><a:srgbClr val="{c}">{"" if a is None else f"<a:alpha val=\"{a * 1000}\"/>"}</a:srgbClr></a:gs>'
                for c, p, a in gradient)
            return f'<a:gradFill rotWithShape="1"><a:gsLst>{stops}</a:gsLst><a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>'
        if fill is None:
            return "<a:noFill/>"
        al = f'<a:alpha val="{alpha * 1000}"/>' if alpha is not None and alpha < 100 else ""
        return f'<a:solidFill><a:srgbClr val="{fill}">{al}</a:srgbClr></a:solidFill>'

    @staticmethod
    def line_xml(color: str | None, width_pt: float = 1.0, dash: str | None = None, alpha: int | None = None,
                 head: str | None = None, tail: str | None = None, cap: str = "rnd") -> str:
        if color is None:
            return "<a:ln><a:noFill/></a:ln>"
        al = f'<a:alpha val="{alpha * 1000}"/>' if alpha is not None and alpha < 100 else ""
        d = f'<a:prstDash val="{dash}"/>' if dash else ""
        he = f'<a:headEnd type="{head}" w="med" len="med"/>' if head else ""
        te = f'<a:tailEnd type="{tail}" w="med" len="med"/>' if tail else ""
        return (f'<a:ln w="{int(width_pt * 12700)}" cap="{cap}"><a:solidFill><a:srgbClr val="{color}">{al}</a:srgbClr></a:solidFill>'
                f'{d}<a:round/>{he}{te}</a:ln>')

    # ------------------------------------------------------------ shapes
    def shape(self, prst: str, x, y, w, h, *, name: str, role: str = "decor", fill: str | None = None,
              alpha: int | None = None, line: str | None = None, line_w: float = 1.0, adj: dict | None = None,
              gradient: tuple | None = None, angle: float = 90, rot: float = 0, flip_h=False, container=None,
              overlap_ok=False, text_xml: str = "", anchor="ctr", shadow: bool = False, descr: str = "",
              fill_raw: str | None = None, line_raw: str | None = None, effects_raw: str | None = None,
              flat: bool = False, band: bool = False) -> Element:
        sid = self._next_id()
        look = self.look
        strict = self.strict
        ring = None
        if prst == "donut":
            if band or is_brand_ring(role, name):
                # the Cato Ring: official proportion (a double or concentric band brings its own), 1:1, Cato Green flat
                # or the Hub gradient, opaque, no outline and no effect of any kind
                ring = "brand"
                if not band:
                    adj = {"adj": int(round(tokens()["ring"]["foundational"]["thickness_ratio"] * 100000))}
                side = min(w, h)
                x, y, w, h = x + (w - side) / 2, y + (h - side) / 2, side, side
                fill, alpha = RING_GREEN, None
                fill_raw = fx.linear(HUB_GRADIENT, 45) if gradient is not None else None
                gradient, line, line_raw, effects_raw, shadow = None, None, "<a:ln><a:noFill/></a:ln>", "", False
                flat = True
            else:
                # a diagram mark: the colour and weight its diagram asked for, flat, never glowing, thinner than the Ring
                ring = "mark"
                t = (adj or {}).get("adj", 25000) / 100000
                if t > RING_MARK_MAX:
                    adj = {**(adj or {}), "adj": int(RING_MARK_MAX * 100000)}
                if fill:
                    fill_raw, gradient = None, None
                effects_raw, shadow, flat = "", False, True
        elif prst == "blockArc":
            # a ring segment (gauge, progress arc, cycle sector) is a chart mark: flat and without glow
            if fill and fill_raw is None:
                flat = True
            effects_raw, shadow = "", False
        if strict:
            # the Cato Official look: every fill flat, no rim, no depth, no glow - the Hub's flat colour only
            flat, shadow = True, False
            if effects_raw is not None:
                effects_raw = ""
            if fill_raw is not None and "<a:gradFill" in fill_raw and fill and ring != "brand" and role != "backdrop":
                fill_raw = None
        if fill and fill_raw is None and gradient is None and not flat and (role != "backdrop" or prst in RING_PRST):
            # nothing ships flat: shapes take light and depth from their own palette colour
            if prst in RING_PRST:
                fill_raw = fx.ring_fill(fill, alpha)
            elif prst in SOLID_PRST:
                fill_raw = fx.shade_fill(fill, alpha)
                big = max(w, h)
                if line is None and line_raw is None and big >= 0.25:
                    line_raw = fx.rim_line(self.dark, 0.75 if big >= 0.6 else 0.5)
                if effects_raw is None and not shadow and (alpha is None or alpha >= 60):
                    accent = fill if fill.upper() in ("00FFCC",) or (self.dark and fill == self.s["accent"]) else None
                    effects_raw = fx.depth(w, h, self.dark, accent)

        av = "".join(f'<a:gd name="{k}" fmla="val {v}"/>' for k, v in (adj or {}).items())
        rot_a = f' rot="{int(rot * 60000)}"' if rot else ""
        flp = ' flipH="1"' if flip_h else ""
        eff = ('<a:effectLst><a:outerShdw blurRad="190500" dist="38100" dir="5400000" algn="t" rotWithShape="0">'
               '<a:srgbClr val="000000"><a:alpha val="18000"/></a:srgbClr></a:outerShdw></a:effectLst>') if shadow else ""
        body = text_xml or f'<a:p><a:endParaRPr lang="{i18n.lang()}" dirty="0"/></a:p>'
        d = f' descr="{_esc(descr)}"' if descr else ""
        xml = (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{_esc(name)}"{d}/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
               f'<p:spPr><a:xfrm{rot_a}{flp}><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
               f'<a:prstGeom prst="{prst}"><a:avLst>{av}</a:avLst></a:prstGeom>{fill_raw or self.fill_xml(fill, alpha, gradient, angle)}'
               f'{line_raw or self.line_xml(line, line_w)}{effects_raw if effects_raw is not None else eff}</p:spPr>'

               f'<p:txBody><a:bodyPr lIns="91440" tIns="45720" rIns="91440" bIns="45720" rtlCol="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody></p:sp>')
        self._append(xml)
        resolved = None
        if fill:
            resolved = fill if (alpha is None or alpha >= 100) else mix(self.bg_hex, fill, alpha / 100)
        meta = {"prst": prst}
        if ring:
            meta.update(ring=ring, ring_t=(adj or {}).get("adj", 25000) / 100000)
        return self.record(Element(sid, name, role, x, y, w, h, fill=resolved, container=container, overlap_ok=overlap_ok,
                                   meta=meta))

    def custom_shape(self, x, y, w, h, path_xml: str, *, name: str, role: str = "diagram", fill_raw: str = "",
                     line_raw: str = "<a:ln><a:noFill/></a:ln>", effects_raw: str = "", overlap_ok: bool = True,
                     descr: str = "") -> Element:
        """One editable freeform (custGeom) - e.g. a whole unit-chart grid in a single shape.
        path_xml holds <a:path> elements in EMU of the shape's own box."""
        sid = self._next_id()
        d = f' descr="{_esc(descr)}"' if descr else ""
        xml = (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{_esc(name)}"{d}/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
               f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
               f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
               f'<a:pathLst>{path_xml}</a:pathLst></a:custGeom>{fill_raw}{line_raw}{effects_raw}</p:spPr>'
               f'<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
               f'<a:p><a:endParaRPr lang="{i18n.lang()}" dirty="0"/></a:p></p:txBody></p:sp>')
        self._append(xml)
        return self.record(Element(sid, name, role, x, y, w, h, overlap_ok=overlap_ok, meta={"prst": "custom"}))

    def raised(self, prst: str, x, y, w, h, *, name: str, role: str = "panel", adj: dict | None = None,
               face_raw: str | None = None, line_raw: str | None = None, strength: float = 1.0, overlap_ok=False,
               container=None, descr: str = "", flip_h: bool = False, rot: float = 0) -> Element:
        """A part raised out of the surface (the Relief look): two copies of one shape in a group, the back one
        casting a dark shadow down-right and the front one a light shadow up-left, so the edge is drawn by light alone.
        The group is one object - it animates, morphs and reads as one shape; its face is the surface colour unless
        `face_raw` lights it."""
        gid = self._next_id()
        back, front = fx.relief(w, h, self.dark, strength)
        face = face_raw or fx.relief_face(self.bg_hex)
        av = "".join(f'<a:gd name="{k}" fmla="val {v}"/>' for k, v in (adj or {}).items())
        geo = f'<a:prstGeom prst="{prst}"><a:avLst>{av}</a:avLst></a:prstGeom>'
        xf = f'<a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/>'
        # a flipped or turned part (an arrow pointing back) turns its outline only: its shadows keep their direction
        # (rotWithShape="0"), so the light still falls from the top left
        turn = (f' rot="{int(rot * 60000)}"' if rot else "") + (' flipH="1"' if flip_h else "")
        body = f'<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"><a:noAutofit/></a:bodyPr><a:lstStyle/><a:p><a:endParaRPr lang="{i18n.lang()}" dirty="0"/></a:p></p:txBody>'
        d = f' descr="{_esc(descr)}"' if descr else ""

        def part(k: int, label: str, eff: str, ln: str) -> str:
            return (f'<p:sp><p:nvSpPr><p:cNvPr id="{gid + k}" name="{_esc(name)} {label}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
                    f'<p:spPr><a:xfrm{turn}>{xf}</a:xfrm>{geo}{face}{ln}{eff}</p:spPr>{body}</p:sp>')
        nofill = "<a:ln><a:noFill/></a:ln>"
        xml = (f'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="{gid}" name="{_esc(name)}"{d}/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
               f'<p:grpSpPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/>'
               f'<a:chOff x="{emu(x)}" y="{emu(y)}"/><a:chExt cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm></p:grpSpPr>'
               f'{part(1, "Shadow", back, nofill)}{part(2, "Face", front, line_raw or nofill)}</p:grpSp>')
        self._append(xml)
        return self.record(Element(gid, name, role, x, y, w, h, fill=self.bg_hex, container=container, overlap_ok=overlap_ok,
                                   is_text_shape=False, meta={"prst": prst, "material": "relief"}))

    def pressed(self, prst: str, x, y, w, h, *, name: str, role: str = "panel", adj: dict | None = None,
                overlap_ok=False, container=None) -> Element:
        """A well, socket or track sunk into the surface (the Relief look)."""
        f, l, e = fx.pressed(self.bg_hex, self.dark, w, h)
        el = self.shape(prst, x, y, w, h, name=name, role=role, adj=adj, fill_raw=f, line_raw=l, effects_raw=e,
                        overlap_ok=overlap_ok, container=container)
        el.fill = self.bg_hex
        el.meta["material"] = "pressed"
        return el

    def outline_text(self, x, y, w, h, text: str, *, name: str, size: float, color: str, alpha: int = 40,
                     width_pt: float = 1.5, align: str = "r", anchor: str = "b", font_role: str = "headline") -> Element:
        """Type drawn as a stroke with no fill (an oversized outline numeral, Organizational #63-#65): editable
        native text, recorded as decor - it is texture, never the only copy of what it says."""
        sid = self._next_id()
        face, bold = font_face(font_role)
        algn = {"l": "l", "r": "r", "ctr": "ctr"}[align]
        rpr = (f'<a:rPr lang="{i18n.lang()}" sz="{int(size * 100)}" b="{int(bold)}" dirty="0">'
               f'<a:ln w="{int(width_pt * 12700)}"><a:solidFill>{fx.tint(color, alpha=alpha)}</a:solidFill></a:ln>'
               f'<a:noFill/><a:latin typeface="{face}"/></a:rPr>')
        xml = (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{_esc(name)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
               f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
               f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
               f'<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="{anchor}"><a:noAutofit/>'
               f'</a:bodyPr><a:lstStyle/><a:p><a:pPr algn="{algn}"><a:lnSpc><a:spcPct val="80000"/></a:lnSpc></a:pPr>'
               f'<a:r>{rpr}<a:t>{_esc(text)}</a:t></a:r></a:p></p:txBody></p:sp>')
        self._append(xml)
        return self.record(Element(sid, name, "decor", x, y, w, h, text=text, overlap_ok=True,
                                   meta={"outline": True, "decor": "type"}))

    @property
    def strict(self) -> bool:
        """True in the Cato Official look: the Brand Hub exactly - flat colour, no light, glass, glow or depth."""
        return bool(self.look is not None and self.look.strict)

    @property
    def ring_ok(self) -> bool:
        """Whether the Cato Ring can stand on this slide's surface. The Ring is always Cato Green (Brand Hub), so on a
        green surface - Cato Green, Moss, Grass or the green gradient - it would all but vanish: there the slide goes
        without it (validate/visual brand.ring holds the same line, 2.4:1 against the surface)."""
        from ..core import contrast
        b = self.s["background"]
        bg = b["solid"] if "solid" in b else mix(b["gradient"][0], b["gradient"][1], 0.5)
        return contrast(RING_GREEN, bg) >= RING_MIN_CONTRAST

    @property
    def relief(self) -> bool:
        """True where the look moulds parts out of the surface: the Relief look, on a solid surface it can shade."""
        look = self.look
        return bool(look and look.panel == "relief" and self.surface_name in ("pine", "light"))

    def radius(self, r: float | None = None) -> float:
        """A card's corner radius in this deck: the brand radius (or the one asked for), scaled by the deck's corner
        style - soft as before, crisp at half, round at 1.6 (the deck's DNA, archetypes/base.py)."""
        from .archetypes.base import CORNERS
        r = tokens()["radius"]["panel_in"] if r is None else r
        return r * CORNERS.get((getattr(self.deck, "dna", None) or {}).get("corners", "soft"), 1.0)

    def rect(self, x, y, w, h, **kw) -> Element:

        return self.shape("rect", x, y, w, h, **kw)

    def panel(self, x, y, w, h, *, name: str, fill: str | None = None, line: str | None = None, radius: float | None = None,
              alpha: int | None = None, material: str | None = None, prst: str | None = None,
              adj: dict | None = None, **kw) -> Element:
        """Panel in the look's material: glass (dark), lifted card (light), outline (signal), metal (graphite),
        drafted (schematic) or satin (shaded palette colour with a rim and soft depth - applied by shape(),
        never flat). `prst` (with its `adj`) gives the panel another preset outline, such as a hexagon cell."""
        if prst is None:
            r = self.radius(radius)
            adj = {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))} if r else None
            prst = "roundRect" if r else "rect"
        look = self.look
        default_fill = fill is None or fill == self.s["panel"]
        mat = material or (look.panel if look else "satin")
        if mat == "drafted" and self.dark:
            mat = "glass"                      # a drafted sheet on a green section reads as glass
        if mat == "relief" and default_fill and (alpha is None or alpha >= 100) and not kw.get("text_xml"):
            if self.relief:
                return self.raised(prst, x, y, w, h, name=name, adj=adj, overlap_ok=kw.get("overlap_ok", False),
                                   container=kw.get("container"), descr=kw.get("descr", ""),
                                   flip_h=kw.get("flip_h", False), rot=kw.get("rot", 0))
            mat = "glass" if self.dark else "lift"
        if look and mat != "satin" and default_fill and (alpha is None or alpha >= 100):
            if mat == "glass" and self.dark:
                f, l, e = fx.glass()
                resolved = mix(self.bg_hex, "FFFFFF", 0.06)
            elif mat == "outline" and self.dark:
                f = fx.linear([(self.s["panel"], 0, 80), (self.s["panel"], 100, 62)], 90)
                l = (f'<a:ln w="{int(0.9 * 12700)}"><a:solidFill><a:srgbClr val="{self.s["brand"]}"><a:alpha val="70000"/>'
                     f'</a:srgbClr></a:solidFill></a:ln>')
                e = fx.effects(fx.glow(self.s["accent"], 5, 14))
                resolved = mix(self.bg_hex, self.s["panel"], 0.72)
            elif mat == "metal" and self.dark:
                f, l, e = fx.metal()
                resolved = mix(self.bg_hex, "646464", 0.45)
            elif mat == "drafted":
                f, l, e = fx.drafted(self.s["brand"])
                resolved = "FFFFFF"
            else:  # lift (also glass/outline asked for on a light surface)
                f, l, e = fx.lift("FFFFFF" if self.surface_name == "light" else self.s["panel"])
                resolved = "FFFFFF" if self.surface_name == "light" else self.s["panel"]
            el = self.shape(prst, x, y, w, h, name=name, role="panel", adj=adj, fill_raw=f, line_raw=l, effects_raw=e, **kw)
            el.fill = resolved
            el.meta["material"] = mat
            if mat == "glass" and self.dark and not kw.get("text_xml"):
                from . import frost                   # real frost: the atmosphere behind the panel, blurred (g4 G1)
                el = frost.wrap(self, el, adj, prst)
            return el
        eff = None
        if look and not default_fill and fill in (self.s["brand"], self.s["accent"]) and mat != "satin":
            # the one emphasised panel gets light, not just colour
            eff = fx.effects(fx.glow(self.s["accent"], 10, 30)) if look.node_glow else fx.effects(fx.shadow("md"))
        return self.shape(prst, x, y, w, h, name=name, role="panel", fill=self.s["panel"] if fill is None else fill,
                          line=line, adj=adj, alpha=alpha, effects_raw=eff, **kw)

    def ring(self, cx, cy, d, *, name: str, kind: str = "foundational", color: str | None = None, alpha: int | None = None,
             role: str = "ring", overlap_ok: bool = True, thickness: float | None = None,
             gradient: tuple | None = None, effects_raw: str | None = None) -> list[Element]:
        """The Cato Ring (Brand Hub #ring), native donut(s) so it stays editable and morphable. Names prefixed '!!' make
        PowerPoint Morph pair the ring across slides.

        With role ring or backdrop (or a name that says it is the Ring) this is the brand device and the Hub decides
        everything: one of the four forms in its official proportion (`thickness` is ignored), Cato Green flat - or the
        Hub's green gradient where the look's hero Ring takes it - opaque and without effects (`color`, `alpha` and
        `effects_raw` are ignored). With any other role it is a diagram mark (a node, a status mark, a track): its own
        colour and weight, flat, without glow, and no thicker than 12% of its diameter (shape() holds both rules)."""
        rt = tokens()["ring"]
        brand = is_brand_ring(role, name) or kind in ("double", "concentric")
        look = self.look
        hub_grad = None
        if brand and role == "ring" and look is not None and not look.strict and \
                (gradient is not None or look.hero_ring in ("gradient", "gradient_glow")):
            hub_grad = HUB_GRADIENT
        if kind == "disc":
            if brand:                          # the solid disc, the boldest form of the Ring
                el = self.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role=role, fill=RING_GREEN,
                                fill_raw=fx.linear(HUB_GRADIENT, 45) if hub_grad else None, flat=True,
                                line_raw="<a:ln><a:noFill/></a:ln>", effects_raw="", overlap_ok=overlap_ok)
                el.meta.update(ring="brand", ring_kind="disc")
            else:                              # a disc node in a diagram
                el = self.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role=role, fill=color or self.s["ring"],
                                alpha=alpha, overlap_ok=overlap_ok, gradient=gradient)
            return [el]
        if kind in ("foundational", "outline"):
            t = rt["foundational"]["thickness_ratio"] if brand or thickness is None else thickness
            el = self.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, role=role, fill=color or self.s["ring"],
                            alpha=alpha, adj={"adj": int(t * 100000)}, overlap_ok=overlap_ok, gradient=hub_grad,
                            effects_raw=effects_raw)
            if brand:
                el.meta["ring_kind"] = "foundational"
            return [el]
        spec = rt["double" if kind == "double" else "concentric"]
        n = 2 if kind == "double" else spec["count"]
        t, g = spec["thickness_ratio"], spec["gap_ratio"]
        out = []
        dd = d
        for i in range(n):
            th = t * d / dd  # keep absolute thickness constant as rings shrink
            out.append(self.shape("donut", cx - dd / 2, cy - dd / 2, dd, dd, name=f"{name} {i + 1}" if n > 1 else name,
                                  role=role, fill=RING_GREEN, adj={"adj": int(th * 100000)}, overlap_ok=overlap_ok,
                                  container=out[0].id if out else None, band=True, gradient=hub_grad))
            out[-1].meta["ring_kind"] = kind
            dd -= 2 * (t + g) * d
        return out

    def arc(self, cx, cy, d, start_deg: float, end_deg: float, *, name: str, color: str, thickness: float = 0.12,
            alpha: int | None = None, role: str = "diagram", effects_raw: str | None = None) -> Element:
        """Ring segment (blockArc). Angles clockwise from 3 o'clock, PowerPoint convention. Any angle is taken round to
        0-360 first: PowerPoint reads a negative angle (twelve o'clock as -90) as a whole ring, and caps one past 360.
        A segment asked to go all the way round stops a hair short, so it still draws as the full ring it means."""
        a, b = start_deg % 360, end_deg % 360
        if abs(a - b) < 1e-6 and abs(end_deg - start_deg) > 1e-6:
            b = (a - 0.05) % 360
        return self.shape("blockArc", cx - d / 2, cy - d / 2, d, d, name=name, role=role, fill=color, alpha=alpha,
                          adj={"adj1": int(a * 60000), "adj2": int(b * 60000), "adj3": int(thickness * 100000)},
                          overlap_ok=True, effects_raw=effects_raw)

    def line(self, x1, y1, x2, y2, *, name: str, color: str | None = None, width: float = 1.0, dash: str | None = None,
             head: str | None = None, tail: str | None = None, role: str = "connector", alpha: int | None = None) -> Element:
        sid = self._next_id()
        x, y = min(x1, x2), min(y1, y2)
        w, h = abs(x2 - x1), abs(y2 - y1)
        flip = (' flipH="1"' if x2 < x1 else "") + (' flipV="1"' if y2 < y1 else "")
        color = color or self.s["rule"]
        xml = (f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{sid}" name="{_esc(name)}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
               f'<p:spPr><a:xfrm{flip}><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
               f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>{self.line_xml(color, width, dash, alpha, head, tail)}'
               f'{fx.effects(fx.glow(self.s["accent"], 3.5, 30)) if (self.look and self.look.line_glow and self.dark and role == "connector" and width >= 1.2) else ""}'
               f'</p:spPr></p:cxnSp>')
        self._append(xml)
        return self.record(Element(sid, name, role, x, y, max(w, 0.001), max(h, 0.001), overlap_ok=True,
                                   is_text_shape=False, meta={"x1": x1, "y1": y1, "x2": x2, "y2": y2}))

    # ------------------------------------------------------------ text
    def _gradient_text(self) -> str:
        if self.surface_name == "green":       # on the green gradient the light must stay bright to the baseline
            stops = [("FFFFFF", 0, None), ("00FFCC", 100, None)]
        elif self.dark:
            stops = [("00FFCC", 0, None), ("128461", 100, None)]
        else:
            stops = [("128461", 0, None), ("005543", 100, None)]

        return fx.text_gradient(stops, 90)

    def runs_xml(self, text: str, *, size: float, color: str, font_role: str, accent: str | None = None,
                 caps=False, spacing: float | None = None, bold_role: str = "body_bold", number: bool = False) -> str:
        out = []
        look = self.look
        for t, f in parse_markup(text):
            role = bold_role if f.get("bold") else font_role
            face, is_bold = font_face(role)
            clr = (accent or self.s["accent"]) if f.get("accent") else color
            b = ' b="1"' if is_bold else ' b="0"'
            cap = ' cap="all"' if caps else ""
            spc = f' spc="{int(spacing * 100)}"' if spacing else ""
            grad = look is not None and accent is None and (
                (number and look.numbers == "gradient") or
                (f.get("accent") and look.accent_text == "gradient" and size >= 28))
            fill = self._gradient_text() if grad else f'<a:solidFill><a:srgbClr val="{clr}"/></a:solidFill>'
            # a `\n` the author wrote is a real line break: inside <a:t> PowerPoint would set it as a space
            for j, piece in enumerate(t.split("\n")):
                if j:
                    out.append(f'<a:br><a:rPr lang="{i18n.lang()}" sz="{int(round(size * 100))}" dirty="0"/></a:br>')
                if piece:
                    out.append(f'<a:r><a:rPr lang="{i18n.lang()}" sz="{int(round(size * 100))}"{b}{cap}{spc} dirty="0">'
                               f'{fill}<a:latin typeface="{_esc(face)}"/>'
                               f'<a:cs typeface="{_esc(face)}"/></a:rPr><a:t>{_esc(piece)}</a:t></a:r>')
        return "".join(out)

    def paragraphs_xml(self, paras: list[str], *, size, color, font_role, align="l", line_spacing=1.15,
                       space_after_pt: float = 0, bullet: str | None = None, accent=None, caps=False, spacing=None,
                       bold_role="body_bold", number: bool = False) -> str:
        ps = []
        for i, ptxt in enumerate(paras):
            ln = f'<a:lnSpc><a:spcPct val="{int(line_spacing * 100000)}"/></a:lnSpc>'
            sa = f'<a:spcAft><a:spcPts val="{int(space_after_pt * 100)}"/></a:spcAft>' if space_after_pt and i < len(paras) - 1 else ""
            if bullet:
                bu = (f'<a:buClr><a:srgbClr val="{accent or self.s["accent"]}"/></a:buClr><a:buSzPct val="100000"/>'
                      f'<a:buFont typeface="Inter"/><a:buChar char="{bullet}"/>')
                ppr = f'<a:pPr marL="{emu(0.28)}" indent="{-emu(0.28)}" algn="{align}">{ln}{sa}{bu}</a:pPr>'
            else:
                ppr = f'<a:pPr marL="0" indent="0" algn="{align}">{ln}{sa}<a:buNone/></a:pPr>'
            ps.append(f'<a:p>{ppr}{self.runs_xml(ptxt, size=size, color=color, font_role=font_role, accent=accent, caps=caps, spacing=spacing, bold_role=bold_role, number=number)}</a:p>')
        return "".join(ps)

    def text(self, x, y, w, h, text: str | list[str], *, name: str, role: str = "text", size: float = 16,
             color: str | None = None, font_role: str = "body", align: str = "l", anchor: str = "t",
             line_spacing: float = 1.15, space_after_pt: float = 0, bullet: str | None = None, accent: str | None = None,
             caps: bool = False, spacing: float | None = None, min_size: float | None = None, max_lines: int | None = None,
             container: int | None = None, fit: bool = True, autofit: bool = True, descr: str = "",
             bold_role: str = "body_bold", number: bool = False, balance: bool = True) -> Element:
        """Text box with zero insets. If `fit`, the size steps down (to min_size) until the
        wrapped text fits w x h using the real font metrics. A short text whose last line would hold one word
        is narrowed to its balanced width (`balance=False` keeps the box as given)."""
        paras = text if isinstance(text, list) else text.split("\n")
        color = color or self.s["text"]
        if self.strict and container is not None:
            # Cato Official flattens every panel to one Hub colour (fx.flatten), so text set for the panel's darker
            # gradient stop can land on Cato Green; and a number inside a ring sits on whatever shows through the
            # hole, which is White on a light deck. Whatever fails AA there takes the surface's own text colour, or
            # white or black
            from ..core import contrast
            box = next((e for e in self.elements if e.id == container), None)
            under = None
            if box is not None:
                under = box.fill
                if box.meta.get("prst") == "donut":            # inside the hole, not on the band
                    r_in = box.w / 2 - (box.meta.get("ring_t") or 0.2) * box.w
                    if math.hypot(x + w / 2 - box.x - box.w / 2, y + h / 2 - box.y - box.h / 2) < r_in:
                        under = self.fill_under(x + w / 2, y + h / 2) or self.bg_hex
            if under and len(under) == 6:
                best = next((k for k in (self.s["text"], "FFFFFF", "000000") if contrast(k, under) >= 4.5),
                            "FFFFFF" if contrast("FFFFFF", under) >= contrast("000000", under) else "000000")
                color = color if contrast(color, under) >= 4.5 else best
                accent = accent if accent is None or contrast(accent, under) >= 4.5 else best
        if color == self.s["accent"] and self.surface_name == "light" and size < 18.5:
            color = self.accent_text          # small accent text deepens on white for AA contrast

        joined = "\n".join(plain(p) for p in paras)
        spc_pt = (spacing or 0)
        m = textfit.fit(joined, font_role, w * PT_PER_IN, h * PT_PER_IN, size, min_size or size, line_spacing,
                        max_lines=max_lines, spacing_pt=spc_pt, para_space_pt=space_after_pt) if fit else \
            textfit.measure(joined, font_role, size, w * PT_PER_IN, line_spacing, spc_pt, space_after_pt)
        if bullet:  # bullets indent the text by 0.28in
            m = textfit.fit(joined, font_role, (w - 0.28) * PT_PER_IN, h * PT_PER_IN, size, min_size or size, line_spacing,
                            max_lines=max_lines, spacing_pt=spc_pt, para_space_pt=space_after_pt)
        size = m.pt
        if balance and not bullet and not caps:
            bw = _balanced_w([plain(p) for p in paras], font_role, size, w, spc_pt, always=False)
            if bw is not None:
                x, w = x + (w - bw) * {"ctr": 0.5, "r": 1.0}.get(align, 0.0), bw
                fits = m.fits                        # the record describes the lines as set in the narrowed box
                m = textfit.measure(joined, font_role, size, w * PT_PER_IN, line_spacing, spc_pt, space_after_pt)
                m.fits = fits
        body = self.paragraphs_xml(paras, size=size, color=color, font_role=font_role, align=align,
                                   line_spacing=line_spacing, space_after_pt=space_after_pt, bullet=bullet,
                                   accent=accent, caps=caps, spacing=spacing, bold_role=bold_role, number=number)
        sid = self._next_id()
        af = "<a:normAutofit/>" if autofit else "<a:noAutofit/>"
        d = f' descr="{_esc(descr)}"' if descr else ""
        xml = (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{_esc(name)}"{d}/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
               f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
               f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
               f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="{anchor}">{af}</a:bodyPr>'
               f'<a:lstStyle/>{body}</p:txBody></p:sp>')
        self._append(xml)
        return self.record(Element(sid, name, role, x, y, w, h, text=joined, font_role=font_role, size_pt=size, color=color,
                                   lines=len(m.lines), text_h=m.height_pt / PT_PER_IN, container=container,
                                   meta={"fits": m.fits, "broken_word": m.broken_word, "align": align, "anchor": anchor,
                                         "paragraphs": len(paras), "line_spacing": line_spacing,
                                         "text_w": round(m.width_pt / PT_PER_IN, 3)}))

    def title(self, text: str, *, x=None, y=None, w=None, h=None, size: float | None = None, color: str | None = None,
              min_size: float = 26, max_lines: int = 2, line_spacing: float | None = None, name="Headline",
              anchor: str | None = None, align: str = "l") -> Element:
        """Fill the layout's title placeholder (keeps outline view, accessibility and
        'Reset slide' behaviour) and fit the headline with real metrics."""
        ph = next((s for s in self.slide.placeholders if s.placeholder_format.type is not None
                   and s.placeholder_format.idx == 0), None)
        g = tokens()["grid"]
        x = g["margin_left_in"] if x is None else x
        y = g["title_top_in"] if y is None else y
        w = 11.0 if w is None else w
        h = 1.25 if h is None else h
        size = size or tokens()["typography"]["scale_pt"]["h1"]
        ls = line_spacing or tokens()["typography"]["line_spacing"]["headline"]
        color = color or self.s["text"]
        m = textfit.fit(plain(text), "headline", w * PT_PER_IN, h * PT_PER_IN, size, min_size, ls, max_lines=max_lines)
        bw = _balanced_w([plain(text)], "headline", m.pt, w, 0.0, always=True)
        if bw is not None:                           # a two- or three-line headline sets as even lines
            x, w = x + (w - bw) * {"ctr": 0.5, "r": 1.0}.get(align, 0.0), bw
        body = self.paragraphs_xml([text], size=m.pt, color=color, font_role="headline", align=align, line_spacing=ls)
        anchor = anchor or "t"
        if ph is None:
            return self.text(x, y, w, h, text, name=name, role="title", size=m.pt, color=color, font_role="headline",
                             line_spacing=ls, fit=False, anchor=anchor, align=align, balance=False)
        sp = ph._element
        sp.nvSpPr.cNvPr.set("name", name)
        sp_pr = sp.spPr
        for old in sp_pr.findall(f"{{{A}}}xfrm"):
            sp_pr.remove(old)
        xfrm = etree.fromstring(f'<a:xfrm {NSDECL}><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>')
        sp_pr.insert(0, xfrm)
        tx = sp.find(f"{{{P}}}txBody")
        sp.remove(tx)
        tx = etree.fromstring(f'<p:txBody {NSDECL}><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"><a:normAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody>')
        sp.append(tx)
        sid = int(sp.nvSpPr.cNvPr.get("id"))
        return self.record(Element(sid, name, "title", x, y, w, h, text=plain(text), font_role="headline", size_pt=m.pt,
                                   color=color, lines=len(m.lines), text_h=m.height_pt / PT_PER_IN,
                                   meta={"fits": m.fits, "broken_word": m.broken_word, "placeholder": True, "align": align,
                                         "anchor": anchor, "line_spacing": ls}))

    def fill_placeholder(self, idx: int, text: str, *, size: float, color: str | None = None, font_role="body",
                         name: str | None = None, line_spacing=1.1, caps=False, spacing=None,
                         min_size: float | None = None, box: tuple | None = None, align: str = "l") -> Element | None:
        ph = next((s for s in self.slide.placeholders if s.placeholder_format.idx == idx), None)
        if ph is None:
            return None
        color = color or self.s["text"]
        sp = ph._element
        if name:
            sp.nvSpPr.cNvPr.set("name", name)
        if box:
            bx, by, bw, bh = box
            sp_pr = sp.spPr
            for old in sp_pr.findall(f"{{{A}}}xfrm"):
                sp_pr.remove(old)
            sp_pr.insert(0, etree.fromstring(f'<a:xfrm {NSDECL}><a:off x="{emu(bx)}" y="{emu(by)}"/><a:ext cx="{emu(bw)}" cy="{emu(bh)}"/></a:xfrm>'))
            ph_w, ph_h = bw, bh
        else:
            ph_w, ph_h = ph.width / 914400, ph.height / 914400
        if min_size:
            size = textfit.fit(plain(text), font_role, ph_w * PT_PER_IN, ph_h * PT_PER_IN, size, min_size, line_spacing).pt
        tx = sp.find(f"{{{P}}}txBody")
        sp.remove(tx)
        body = self.paragraphs_xml(text.split("\n"), size=size, color=color, font_role=font_role, line_spacing=line_spacing,
                                   caps=caps, spacing=spacing, align=align)

        sp.append(etree.fromstring(f'<p:txBody {NSDECL}><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0"><a:normAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody>'))
        x, y, w, h = box if box else tuple(v / 914400 for v in (ph.left, ph.top, ph.width, ph.height))
        m = textfit.measure(plain(text), font_role, size, w * PT_PER_IN, line_spacing)
        return self.record(Element(int(sp.nvSpPr.cNvPr.get("id")), name or ph.name, "text", x, y, w, h, text=plain(text),
                                   font_role=font_role, size_pt=size, color=color, lines=len(m.lines),
                                   text_h=m.height_pt / PT_PER_IN, meta={"placeholder": True, "fits": m.height_pt <= h * PT_PER_IN + 1}))

    def remove_empty_placeholders(self) -> None:
        """Unused placeholders would show prompt text in edit view - remove them."""
        for ph in list(self.slide.placeholders):
            if not ph.has_text_frame or not ph.text_frame.text.strip():
                if ph.placeholder_format.type is not None and int(ph.placeholder_format.type) in (18,):  # picture
                    pass
                ph._element.getparent().remove(ph._element)

    # ------------------------------------------------------------ media
    def _media_part(self, path: Path, content_type: str) -> str:
        part = self.slide.part
        package = part.package
        cache = self.deck.media_cache if self.deck is not None else {}
        key = str(path)
        media = cache.get(key)
        if media is None:
            partname = package.next_partname("/ppt/media/cps%d" + path.suffix.lower())
            media = Part(PackURI(partname), content_type, package, path.read_bytes())
            cache[key] = media
        return part.relate_to(media, RT.IMAGE)

    def picture(self, path: Path, x, y, w, h, *, name: str, svg: Path | None = None, geometry: str = "rect",
                crop: tuple[float, float, float, float] | None = None, role="image", descr: str = "",
                adj: dict | None = None, alpha: int | None = None, overlap_ok=False) -> Element:
        ext = path.suffix.lower()
        ct = {"png": "image/png", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif"}[ext]
        rid = self._media_part(path, ct)
        svg_xml = ""
        if svg is not None:
            rid_svg = self._media_part(svg, "image/svg+xml")
            svg_xml = (f'<a:extLst><a:ext uri="{SVG_EXT}"><asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" '
                       f'r:embed="{rid_svg}"/></a:ext></a:extLst>')
        src = ""
        if crop:
            l, t, r, b = crop
            src = f'<a:srcRect l="{int(l * 100000)}" t="{int(t * 100000)}" r="{int(r * 100000)}" b="{int(b * 100000)}"/>'
        al = f'<a:alphaModFix amt="{alpha * 1000}"/>' if alpha is not None and alpha < 100 else ""
        av = "".join(f'<a:gd name="{k}" fmla="val {v}"/>' for k, v in (adj or {}).items())
        sid = self._next_id()
        xml = (f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name="{_esc(name)}" descr="{_esc(descr or name)}"/>'
               f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
               f'<p:blipFill><a:blip r:embed="{rid}">{al}{svg_xml}</a:blip>{src}<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
               f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
               f'<a:prstGeom prst="{geometry}"><a:avLst>{av}</a:avLst></a:prstGeom></p:spPr></p:pic>')
        self._append(xml)
        return self.record(Element(sid, name, role, x, y, w, h, is_text_shape=False, overlap_ok=overlap_ok,
                                   meta={"src": str(path), "svg": str(svg) if svg else None}))

    def video(self, path: Path, x, y, w, h, *, name: str, poster: Path, descr: str = "", geometry: str = "rect",
              adj: dict | None = None, duration_ms: int | None = None, overlap_ok: bool = False) -> Element:
        """Embed a video file as PowerPoint does (Insert > Video > Movie from File): one media part
        related twice (the 2006 'video' link and the 2010 p14:media embed), a poster-frame picture,
        and a media hyperlink so a click on the video toggles play/pause."""
        ext = path.suffix.lower()
        ct = VIDEO_CT[ext]
        part = self.slide.part
        package = part.package
        cache = self.deck.media_cache if self.deck is not None else {}
        key = ("video", str(path))
        media = cache.get(key)
        if media is None:
            media = Part(PackURI(package.next_partname("/ppt/media/cps%d" + ext)), ct, package, path.read_bytes())
            cache[key] = media
        rid_media = part.relate_to(media, RT_MEDIA)
        rid_video = part.relate_to(media, RT.VIDEO)
        pct = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}[poster.suffix.lower()]
        rid_poster = self._media_part(poster, pct)
        av = "".join(f'<a:gd name="{k}" fmla="val {v}"/>' for k, v in (adj or {}).items())
        sid = self._next_id()
        xml = (f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name="{_esc(name)}" descr="{_esc(descr or name)}">'
               f'<a:hlinkClick r:id="" action="ppaction://media"/></p:cNvPr>'
               f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
               f'<p:nvPr><a:videoFile r:link="{rid_video}"/><p:extLst><p:ext uri="{{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}}">'
               f'<p14:media xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" r:embed="{rid_media}"/>'
               f'</p:ext></p:extLst></p:nvPr></p:nvPicPr>'
               f'<p:blipFill><a:blip r:embed="{rid_poster}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
               f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
               f'<a:prstGeom prst="{geometry}"><a:avLst>{av}</a:avLst></a:prstGeom></p:spPr></p:pic>')
        self._append(xml)
        return self.record(Element(sid, name, "image", x, y, w, h, is_text_shape=False, overlap_ok=overlap_ok,
                                   meta={"src": str(path), "video": True, "poster": str(poster),
                                         "duration_ms": duration_ms, "bytes": path.stat().st_size}))

    def image_cover(self, path: Path, x, y, w, h, **kw) -> Element:
        """Place an image filling the box (centre crop, no distortion)."""
        from PIL import Image
        with Image.open(path) as im:
            iw, ih = im.size
        box_r, img_r = w / h, iw / ih
        if img_r > box_r:      # image wider: crop sides
            c = (1 - box_r / img_r) / 2
            crop = (c, 0, c, 0)
        else:
            c = (1 - img_r / box_r) / 2
            crop = (0, c, 0, c)
        el = self.picture(path, x, y, w, h, crop=crop, **kw)
        el.meta.update({"px": (iw, ih), "effective_dpi": min(iw / (w * (1 - 2 * crop[0])), ih / (h * (1 - 2 * crop[1])))})
        return el

    def fill_under(self, x: float, y: float) -> str | None:
        """The resolved fill of the topmost card, tile or disc already drawn under this point (None: the slide)."""
        for e in reversed(self.elements):
            if e.role in ("panel", "diagram", "ring") and e.fill and e.meta.get("prst") not in RING_PRST \
                    and e.x <= x <= e.x + e.w and e.y <= y <= e.y + e.h and len(e.fill) == 6:
                return e.fill
        return None

    def icon(self, name: str, x, y, size, *, label: str | None = None, variant: str | None = None, el_name: str | None = None,
             on: str | None = None) -> Element:
        """An official icon. Every icon in a deck is drawn in one ink (the accent on dark, brand green on light,
        white on a green tile, deep green on a lit disc) and its cover shapes take the colour of what it sits on
        (`on`, or whatever is already drawn under its centre), so a row of icons reads as one set on any surface.
        `meta.icons: official` keeps the official three colour families."""
        from ..core import contrast
        from .icons import icon_paths
        surface = variant or ("dark" if self.dark else "light")
        under = on or self.fill_under(x + size / 2, y + size / 2)
        cover = under or self.bg_hex
        if getattr(self.deck, "icons", "matched") == "official":
            png, svg = icon_paths(name, surface, cover=cover if under else None)
        else:
            if variant == "green":
                ink = "FFFFFF"
            elif variant == "light" and self.dark:
                ink = "002C28"                         # on a lit disc
            else:
                ink = self.s["accent"] if self.dark else self.s["brand"]
            if contrast(ink, cover) < 3.0:             # a tile the caller did not name: whichever ink reads on it
                ink = "FFFFFF" if contrast("FFFFFF", cover) >= contrast("002C28", cover) else "002C28"
            png, svg = icon_paths(name, surface, ink=ink, cover=cover)
        return self.picture(png, x, y, size, size, svg=svg, name=el_name or f"Icon {name}", role="icon",
                            descr=label or name.replace("-", " "))

    def logo(self, x, y, w, *, variant: str | None = None, name="Logo") -> Element:
        variant = variant or ("white" if self.dark else "color")
        stem = ASSETS / "logos" / f"cato_logo_rgb_{variant}_art_101"
        h = w / tokens()["logo"]["aspect"]
        return self.picture(stem.with_suffix(".png"), x, y, w, h, svg=stem.with_suffix(".svg"), name=name, role="image",
                            descr="Cato Networks logo")

    def footer_overlay(self) -> list[Element]:
        """Re-draw the layout footer on the slide itself - needed when a full-bleed slide
        object (a motion background) would otherwise cover the layout's footer."""
        g = tokens()["grid"]["footer"]
        out = [self.logo(g["logo"]["x_in"], g["logo"]["y_in"] + 0.02, g["logo"]["w_in"], name="Footer Logo (slide)")]
        conf = self.text(g["confidential"]["x_in"], g["confidential"]["y_in"] + 0.04, 4.5, 0.2, i18n.t("confidential"),
                         name="Footer Confidential (slide)", role="decor", size=8, color=self.s["text_muted"], fit=False,
                         autofit=False)
        sid = self._next_id()
        num = (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Footer Slide Number (slide)"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
               f'<p:spPr><a:xfrm><a:off x="{emu(g["slide_number"]["x_in"])}" y="{emu(g["slide_number"]["y_in"] + 0.06)}"/>'
               f'<a:ext cx="{emu(0.38)}" cy="{emu(0.2)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
               f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
               f'<a:p><a:pPr algn="r"/><a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum"><a:rPr lang="{i18n.lang()}" sz="900">'
               f'<a:solidFill><a:srgbClr val="{self.s["text_secondary"]}"/></a:solidFill><a:latin typeface="+mn-lt"/></a:rPr>'
               f'<a:t>‹#›</a:t></a:fld></a:p></p:txBody></p:sp>')
        self._append(num)
        for e in out + [conf]:
            e.role, e.overlap_ok = "decor", True
        return out + [conf]

    # ------------------------------------------------------------ slide-level

    def image_background(self, path: Path) -> None:
        """Set the slide's own background to an image (Format Background > Picture fill), so shapes with
        'slide background fill' show their slice of it (the Parallax bundle's paper layers)."""
        rid = self._media_part(path, "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png")
        cSld = self.slide._element.find(f"{{{P}}}cSld")
        for old in cSld.findall(f"{{{P}}}bg"):
            cSld.remove(old)
        cSld.insert(0, etree.fromstring(
            f'<p:bg {NSDECL}><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="{rid}"/><a:srcRect/>'
            f'<a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>'))

    def paper(self, pen, *, name: str, shadow_deg: float | None = None, role: str = "backdrop", blur: float = 30,
              dist: float = 4, strength: float = 1.0) -> Element:
        """A layer cut from the slide's own background (useBgFill): invisible at rest but for the soft shadow its cut
        edge casts on the layer below; moved or scaled in a show, it carries its slice of the background with it."""
        sid = self._next_id()
        x0, y0, x1, y1 = pen.bbox()
        geo = (f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
               f'<a:pathLst>{pen.xml((x0, y0, x1, y1))}</a:pathLst></a:custGeom>')
        eff = ""
        if shadow_deg is not None:
            col, a = ("000000", 65 * strength) if self.dark else ("002C28", 25 * strength)
            eff = (f'<a:effectLst><a:outerShdw blurRad="{int(blur * 12700)}" dist="{int(dist * 12700)}" '
                   f'dir="{int(shadow_deg * 60000)}" algn="ctr" rotWithShape="0">{fx.tint(col, alpha=a)}</a:outerShdw></a:effectLst>')
        xml = (f'<p:sp useBgFill="1"><p:nvSpPr><p:cNvPr id="{sid}" name="{_esc(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
               f'<p:spPr><a:xfrm><a:off x="{emu(x0)}" y="{emu(y0)}"/><a:ext cx="{emu(x1 - x0)}" cy="{emu(y1 - y0)}"/></a:xfrm>'
               f'{geo}<a:ln><a:noFill/></a:ln>{eff}</p:spPr>'
               f'<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
               f'<a:p><a:endParaRPr lang="{i18n.lang()}" dirty="0"/></a:p></p:txBody></p:sp>')
        self._append(xml)
        return self.record(Element(sid, name, role, x0, y0, x1 - x0, y1 - y0, overlap_ok=True,
                                   meta={"prst": "custom", "material": "paper", "decor": "paper"}))

    def remove(self, el: Element) -> None:
        """Take an element off the slide (its XML and its record)."""
        node = self._find(el.id)
        node.getparent().remove(node)
        self.elements.remove(el)

    def background(self, kind: str) -> None:
        """Override the layout background (e.g. a green hero moment on a dark deck)."""
        from ..brand.build_base import _bg
        cSld = self.slide._element.find(f"{{{P}}}cSld")
        for old in cSld.findall(f"{{{P}}}bg"):
            cSld.remove(old)
        cSld.insert(0, etree.fromstring(_bg(kind).replace("<p:bg>", f"<p:bg {NSDECL}>", 1)))
        self.surface_name = kind
        self.s = surface(kind)
        self.bg_hex = self._surface_bg()

    def notes(self, text: str) -> None:
        if text:
            self.slide.notes_slide.notes_text_frame.text = text

    def to_front(self, el: Element) -> None:
        """Draw an element above everything placed so far (a layout placeholder starts at the back)."""
        node = self._find(el.id)
        parent = node.getparent()
        parent.remove(node)
        ext = parent.find("{http://schemas.openxmlformats.org/presentationml/2006/main}extLst")
        (ext.addprevious(node) if ext is not None else parent.append(node))

    def above_atmosphere(self, el: Element) -> None:
        """Move an element just above the look's atmosphere layers (below footer and content)."""
        node = self._find(el.id)
        parent = node.getparent()
        parent.remove(node)
        idx = 2
        for k, child in enumerate(list(parent)):
            nm = child.find(".//{http://schemas.openxmlformats.org/presentationml/2006/main}cNvPr")
            if nm is not None and nm.get("name", "").startswith(("Atmosphere", "!!Ambient", "!!Watermark")):
                idx = k + 1
        parent.insert(idx, node)

    def behind_content(self, *els: Element | None) -> None:
        """Move decorative layers beneath the layout placeholders (headline, subtitle) but
        above the atmosphere, keeping their order - slide shapes otherwise draw on top."""
        for el in reversed([e for e in els if e is not None]):
            self.above_atmosphere(el)

    def send_to_back(self, el: Element) -> None:


        node = self._find(el.id)
        parent = node.getparent()
        parent.remove(node)
        # after nvGrpSpPr and grpSpPr
        parent.insert(2, node)
        self.elements.remove(el)
        self.elements.insert(0, el)

    def place_before(self, el: Element, anchor: Element) -> None:
        """Draw `el` directly beneath `anchor` (a halo behind its node, light under the parts it passes)."""
        node, ref = self._find(el.id), self._find(anchor.id)
        node.getparent().remove(node)
        ref.addprevious(node)

    def _find(self, sid: int) -> etree._Element:
        return self.tree.xpath(f".//p:cNvPr[@id='{sid}']/../..")[0]

    def rename(self, el: Element, new: str) -> None:
        self.tree.xpath(f".//p:cNvPr[@id='{el.id}']")[0].set("name", new)
        el.name = new
