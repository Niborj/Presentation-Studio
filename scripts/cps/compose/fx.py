"""Native DrawingML light, depth and material effects.

Everything here is an editable PowerPoint fill or effect (Format Shape > Fill / Effects),
learned from the reference library (radial blooms, soft-edged out-of-focus shapes, glows,
glass panels) and verified in PowerPoint renders. Pre-rendered plates live in
cps.brand.plates for what DrawingML cannot do (true optical blur).
"""
from __future__ import annotations

EMU_PT = 12700


def _clr(hex_: str, alpha: float | None = None, extra: str = "") -> str:
    al = f'<a:alpha val="{int(alpha * 1000)}"/>' if alpha is not None and alpha < 100 else ""
    return f'<a:srgbClr val="{hex_}">{al}{extra}</a:srgbClr>'


# ------------------------------------------------------------------ fills
def linear(stops: list[tuple[str, float, float | None]], angle: float = 90, rot_with_shape=True) -> str:
    """stops: (hex, position 0-100, alpha 0-100 or None)."""
    gs = "".join(f'<a:gs pos="{int(p * 1000)}">{_clr(c, a)}</a:gs>' for c, p, a in stops)
    return (f'<a:gradFill flip="none" rotWithShape="{int(rot_with_shape)}"><a:gsLst>{gs}</a:gsLst>'
            f'<a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>')


def radial(stops: list[tuple[str, float, float | None]], cx: float = 50, cy: float = 50) -> str:
    """Radial (path=circle) gradient focused at (cx, cy) in % of the shape box."""
    gs = "".join(f'<a:gs pos="{int(p * 1000)}">{_clr(c, a)}</a:gs>' for c, p, a in stops)
    l, t = int(cx * 1000), int(cy * 1000)
    return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
            f'<a:path path="circle"><a:fillToRect l="{l}" t="{t}" r="{100000 - l}" b="{100000 - t}"/></a:path>'
            f'<a:tileRect/></a:gradFill>')


def solid(hex_: str, alpha: float | None = None) -> str:
    return f"<a:solidFill>{_clr(hex_, alpha)}</a:solidFill>"


# ------------------------------------------------------------------ effects
def effects(*parts: str) -> str:
    """Combine effect elements in schema order (blur, fillOverlay, glow, innerShdw, outerShdw, prstShdw, reflection, softEdge)."""
    order = ["<a:blur", "<a:fillOverlay", "<a:glow", "<a:innerShdw", "<a:outerShdw", "<a:prstShdw", "<a:reflection", "<a:softEdge"]
    ps = sorted((p for p in parts if p), key=lambda p: next((i for i, o in enumerate(order) if p.startswith(o)), 99))
    return f"<a:effectLst>{''.join(ps)}</a:effectLst>" if ps else ""


def glow(hex_: str, radius_pt: float = 8, alpha: float = 40) -> str:
    return f'<a:glow rad="{int(radius_pt * EMU_PT)}">{_clr(hex_, alpha)}</a:glow>'


def soft_edge(radius_pt: float) -> str:
    return f'<a:softEdge rad="{int(radius_pt * EMU_PT)}"/>'


def shadow(level: str = "md", hex_: str = "000000") -> str:
    """Elevation shadows: soft, large-radius, low-alpha (no hard drop shadows)."""
    blur, dist, alpha = {"sm": (12, 2, 22), "md": (28, 6, 30), "lg": (48, 12, 38), "xl": (80, 20, 45)}[level]
    return (f'<a:outerShdw blurRad="{blur * EMU_PT}" dist="{dist * EMU_PT}" dir="5400000" algn="t" rotWithShape="0">'
            f'{_clr(hex_, alpha)}</a:outerShdw>')


def inner_light(hex_: str = "FFFFFF", alpha: float = 18, blur_pt: float = 10) -> str:
    """Rim light along the top inner edge - the 'glass' highlight."""
    return (f'<a:innerShdw blurRad="{int(blur_pt * EMU_PT)}" dist="{int(2 * EMU_PT)}" dir="5400000">'
            f'{_clr(hex_, alpha)}</a:innerShdw>')


# ------------------------------------------------------------------ materials (fill, line, effects)
def glass(tint: str = "FFFFFF", strength: float = 1.0, edge: str = "FFFFFF") -> tuple[str, str, str]:
    """Frosted-glass panel for dark surfaces, lit from the top left as the Glassmorphism bundle lights it (g4 G1):
    a body that is brightest at the lit corner, a hairline rim that catches the light there and dies away by the far
    corner, soft elevation."""
    fill = linear([(tint, 0, 12 * strength), (tint, 55, 5 * strength), (tint, 100, 3 * strength)], angle=45)
    line = (f'<a:ln w="{int(0.75 * EMU_PT)}"><a:gradFill><a:gsLst><a:gs pos="0">{_clr(edge, 42)}</a:gs>'
            f'<a:gs pos="40000">{_clr(edge, 12)}</a:gs><a:gs pos="82000">{_clr(edge, 3)}</a:gs>'
            f'<a:gs pos="100000">{_clr(edge, 3)}</a:gs></a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill></a:ln>')
    return fill, line, effects(shadow("lg"))


def lift(fill_hex: str) -> tuple[str, str, str]:
    """Raised card on light surfaces: the card's own colour, a touch deeper toward its foot (never a flat
    fill), no line, soft elevation shadow."""
    return _fall(fill_hex, 96), '<a:ln><a:noFill/></a:ln>', effects(shadow("md", "002C28"))


def _fall(hex_: str, foot: float) -> str:
    """A fill that holds its colour for most of its height, then deepens to lumMod `foot` at the bottom."""
    return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{tint(hex_)}</a:gs>'
            f'<a:gs pos="58000">{tint(hex_)}</a:gs><a:gs pos="100000">{tint(hex_, foot)}</a:gs></a:gsLst>'
            f'<a:lin ang="5400000" scaled="0"/></a:gradFill>')


def metal() -> tuple[str, str, str]:
    """Machined panel for the neutral gradient (Graphite): Hub greys falling from a lit top edge to
    black, a bright rim along the top, and a deep soft shadow - satin metal, not chrome, never a bevel."""
    fill = linear([("646464", 0, 70), ("464646", 42, 58), ("000000", 100, 52)], 90)
    line = (f'<a:ln w="{int(0.75 * EMU_PT)}"><a:gradFill><a:gsLst><a:gs pos="0">{_clr("FFFFFF", 48)}</a:gs>'
            f'<a:gs pos="35000">{_clr("FFFFFF", 12)}</a:gs><a:gs pos="100000">{_clr("FFFFFF", 4)}</a:gs></a:gsLst>'
            f'<a:lin ang="5400000" scaled="0"/></a:gradFill></a:ln>')
    return fill, line, effects(shadow("lg"))


def drafted(brand: str = "128461") -> tuple[str, str, str]:
    """A drafted card on the drawing board (Schematic): white paper falling to a whisper of grey,
    a Cato Green hairline border and the lightest lift off the sheet."""
    line = f'<a:ln w="{int(0.75 * EMU_PT)}"><a:solidFill>{_clr(brand, 62)}</a:solidFill></a:ln>'
    return _fall("FFFFFF", 97), line, effects(shadow("sm", "002C28"))


# ------------------------------------------------------------------ relief (the neumorphic bundle, infographic-study.md)
# A raised part is the surface itself lifted by two soft shadows, a dark one falling down-right and a light one up-left;
# PowerPoint allows one outer shadow per shape, so a raised part is two copies of one shape (canvas.raised). A pressed
# well is the surface sunk under an inner shadow from the top left, with its far rim catching the light.
RELIEF = {  # pine relief on Dark Pine, porcelain relief on Pale Grey: (highlight, alpha, shadow, alpha)
    "dark": ("003E34", 90, "000000", 58),
    "light": ("FFFFFF", 100, "002C28", 20),
}


def _shdw(tag: str, hex_: str, alpha: float, blur_pt: float, dist_pt: float, deg: float) -> str:
    algn = ' algn="ctr" rotWithShape="0"' if tag == "outerShdw" else ""
    return (f'<a:{tag} blurRad="{int(blur_pt * EMU_PT)}" dist="{int(dist_pt * EMU_PT)}" dir="{int(deg * 60000)}"{algn}>'
            f'{_clr(hex_, alpha)}</a:{tag}>')


def relief_sizes(w: float, h: float) -> tuple[float, float]:
    """(blur, distance) in points of the dark shadow, from the part's smaller side: the bundle's buttons (14/9 pt at
    about 100 pt) and plates (19/13 pt) on one rule, a whisper for chips."""
    d = min(w, h) * 72
    return max(3.0, min(20.0, 0.15 * d)), max(2.5, min(13.0, 0.09 * d))


def relief(w: float, h: float, dark: bool, strength: float = 1.0) -> tuple[str, str]:
    """Effects for the two copies of a raised part: (back: the dark shadow down-right, front: the light one up-left)."""
    hi, hi_a, sh, sh_a = RELIEF["dark" if dark else "light"]
    blur, dist = relief_sizes(w, h)
    back = effects(_shdw("outerShdw", sh, sh_a * strength, blur, dist, 45))
    front = effects(_shdw("outerShdw", hi, hi_a * strength, blur * 0.75, dist * 0.9, 225))
    return back, front


def relief_face(surface: str) -> str:
    """The face of a raised part: the surface colour with a 3% fall from the lit top-left corner (never flat)."""
    return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{tint(surface, 100, 3)}</a:gs>'
            f'<a:gs pos="100000">{tint(surface, 97)}</a:gs></a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill>')


def dome(surface: str) -> str:
    """A small dome (knob, bead, fader cap): the surface lit at the top left and falling away (Neumorphic v1 #16)."""
    return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{tint(surface, 100, 14)}</a:gs>'
            f'<a:gs pos="100000">{tint(surface, 82)}</a:gs></a:gsLst><a:path path="circle">'
            f'<a:fillToRect l="25000" t="25000" r="75000" b="75000"/></a:path><a:tileRect/></a:gradFill>')


def pressed(surface: str, dark: bool, w: float, h: float, size: float | None = None) -> tuple[str, str, str]:
    """A well, socket or track sunk into the surface: an inner shadow from the top left and a far rim a shade lighter.
    `size` (inches) sets the shadow scale where the box is not the part's width (a long groove)."""
    _, _, sh, sh_a = RELIEF["dark" if dark else "light"]
    d = (size or min(w, h)) * 72
    blur, dist = max(4.0, min(14.0, 0.2 * d)), max(3.0, min(7.0, 0.1 * d))
    fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{tint(surface, 96)}</a:gs>'
            f'<a:gs pos="70000">{tint(surface, 100)}</a:gs><a:gs pos="100000">{tint(surface, 100, 6 if dark else 3)}</a:gs>'
            f'</a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill>')
    inner = _shdw("innerShdw", sh, min(90, sh_a * (1.15 if dark else 2.4)), blur, dist, 225)
    return fill, "<a:ln><a:noFill/></a:ln>", effects(inner)


def bloom(hex_: str, intensity: float = 55) -> str:
    """Light bloom: radial fade from colour to transparent (use on an ellipse)."""
    return radial([(hex_, 0, intensity), (hex_, 45, intensity * 0.35), (hex_, 100, 0)])


def vignette(edge: str = "000000", strength: float = 70) -> str:
    """Transparent centre, darker edges (use on a full-slide rectangle)."""
    return radial([(edge, 0, 0), (edge, 55, strength * 0.12), (edge, 100, strength)])


def text_gradient(stops: list[tuple[str, float, float | None]], angle: float = 90) -> str:
    """Gradient fill for text runs (hero numbers, statement accents)."""
    return linear(stops, angle, rot_with_shape=True)


# ------------------------------------------------------------------ dimensional materials for every filled shape
# Nothing ships flat: chips, pills, panels, discs and rings get light and depth. Shades are
# expressed as lumMod/lumOff transforms of the palette colour itself (as Office theme tints are),
# so every colour on the slide is still a Brand Hub colour.
def tint(hex_: str, lum_mod: float = 100, lum_off: float = 0, alpha: float | None = None) -> str:
    t = ""
    if lum_mod != 100:
        t += f'<a:lumMod val="{int(lum_mod * 1000)}"/>'
    if lum_off:
        t += f'<a:lumOff val="{int(lum_off * 1000)}"/>'
    if alpha is not None and alpha < 100:
        t += f'<a:alpha val="{int(alpha * 1000)}"/>'
    return f'<a:srgbClr val="{hex_}">{t}</a:srgbClr>'


def _lum(hex_: str) -> float:
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def shade_fill(hex_: str, alpha: float | None = None, angle: float = 90) -> str:
    """Vertical light: a light colour gets brighter at the top (dark text stays legible); a mid or
    dark colour only deepens toward the bottom (white text never loses contrast)."""
    if _lum(hex_) > 0.45:
        stops = [tint(hex_, 80, 20, alpha), tint(hex_, 100, 0, alpha), tint(hex_, 90, 0, alpha)]
    else:
        stops = [tint(hex_, 100, 0, alpha), tint(hex_, 90, 0, alpha), tint(hex_, 72, 0, alpha)]
    gs = "".join(f'<a:gs pos="{p}">{c}</a:gs>' for p, c in zip((0, 52000, 100000), stops))
    return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
            f'<a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>')


def rim_line(dark: bool, width_pt: float = 0.75, strength: float = 1.0) -> str:
    """A light-catching hairline: bright on the top edge, fading out along the sides."""
    top, bot = (32 * strength, 3) if dark else (90 * strength, 30 * strength)
    return (f'<a:ln w="{int(width_pt * EMU_PT)}"><a:gradFill><a:gsLst>'
            f'<a:gs pos="0">{_clr("FFFFFF", top)}</a:gs><a:gs pos="100000">{_clr("FFFFFF", bot)}</a:gs>'
            f'</a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill></a:ln>')


def depth(w: float, h: float, dark: bool, accent: str | None = None, glow_ok: bool = True) -> str:
    """Elevation scaled to the object: tiny marks get a whisper of shadow, panels a soft lift.
    An accent-coloured object on a dark canvas emits light instead of casting shadow."""
    big = max(w, h)
    if accent and dark and glow_ok:
        return effects(glow(accent, min(10, 3 + big * 4), 28 if big < 1 else 18), shadow("sm"))
    if big < 0.35:
        return effects(shadow("sm", "000000" if dark else "002C28")) if big >= 0.15 else ""
    level = "sm" if big < 1.2 else ("md" if big < 4 else "lg")
    return effects(shadow(level, "000000" if dark else "002C28"))


def ring_fill(hex_: str, alpha: float | None = None) -> str:
    """A ring-shaped part's fill: flat (2.1). The Ring is never lit or shaded - the Hub retired every dimensional
    treatment - and a diagram mark shaped like it is not either. The Hub's own gradient is canvas.HUB_GRADIENT."""
    return f'<a:solidFill>{tint(hex_, 100, 0, alpha)}</a:solidFill>'


def light_point(hex_: str) -> str:
    """A glowing point (PoP, satellite): a bright core falling off to the colour - light, not a sphere."""
    return radial([(hex_, 0, None), (hex_, 100, None)]).replace(
        f'<a:gs pos="0"><a:srgbClr val="{hex_}"></a:srgbClr></a:gs>',
        f'<a:gs pos="0">{tint(hex_, 40, 60)}</a:gs>', 1)


# ------------------------------------------------------------------ 2.1: Cato Official
HUB_GRADIENTS = ({"128461", "00392F"}, {"474747", "000000"})


def flatten(tree) -> int:
    """The Cato Official look's last pass over a slide: flat Brand Hub colour and nothing else. A gradient that is not
    one of the Hub's two becomes its most opaque colour (a wash or glow with no stop above 50% goes), every effect
    (glow, shadow, soft edge, reflection) and any 3D is removed. Returns the number of changes."""
    from lxml import etree
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    n = 0
    for grad in list(tree.iter(f"{A}gradFill")):
        parent = grad.getparent()
        if parent is None or etree.QName(parent).localname in ("bgPr", "rPr", "defRPr"):
            continue
        stops = []
        for gs in grad.iter(f"{A}gs"):
            clr = gs.find(f"{A}srgbClr")
            if clr is None:
                continue
            a = clr.find(f"{A}alpha")
            stops.append((clr.get("val").upper(), int(a.get("val")) if a is not None else 100000))
        cols = {c for c, _ in stops}
        if not stops or any(cols <= g for g in HUB_GRADIENTS):
            continue
        col, alpha = max(stops, key=lambda t: t[1])
        if alpha < 50000:
            new = etree.SubElement(parent, f"{A}noFill")
        else:
            new = etree.SubElement(parent, f"{A}solidFill")
            clr = etree.SubElement(new, f"{A}srgbClr", val=col)
            if alpha < 100000:
                etree.SubElement(clr, f"{A}alpha", val=str(alpha))
        parent.remove(new)
        parent.replace(grad, new)
        n += 1
    for eff in list(tree.iter(f"{A}effectLst")):
        for child in list(eff):
            eff.remove(child)
            n += 1
    for tag in ("scene3d", "sp3d"):
        for el in list(tree.iter(f"{A}{tag}")):
            el.getparent().remove(el)
            n += 1
    return n
