"""Real frosted glass (Glassmorphism bundle, g4 G1): a glass panel shows what sits behind it, blurred.

PowerPoint cannot blur what lies under a shape, so the studio does it the way the Glass bundle's own slides do
(Glass #21): it composes the slide's atmosphere - the surface, the look's plates and its bloom - as PowerPoint will
draw it, blurs it, and places the panel's own crop of that blur beneath the panel's tint and rim. Frost and tint are
one group, so the panel still animates, Morphs and contains its words as one object.
"""
from __future__ import annotations

import math
import tempfile
from pathlib import Path

from lxml import etree

PX = 72                                   # composite resolution (pixels per inch): blurred, so detail is wasted
W, H = round(13.333 * PX), round(7.5 * PX)
BLUR_IN = 0.3                             # how frosted: the blur radius in inches
_TMP: Path | None = None
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"


def _tmp() -> Path:
    global _TMP
    if _TMP is None:
        _TMP = Path(tempfile.mkdtemp(prefix="cps-frost-"))
    return _TMP


def _rgb(h: str) -> tuple[int, int, int]:
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _surface(c):
    import numpy as np
    from PIL import Image
    bg = c.s["background"]
    if "solid" in bg:
        return Image.new("RGB", (W, H), _rgb(c.bg_hex if c.bg_hex else bg["solid"]))
    c0, c1 = (np.array(_rgb(h), dtype=float) for h in bg["gradient"][:2])
    a = math.radians(bg.get("angle", 90))
    ys, xs = np.mgrid[0:H, 0:W]
    t = xs * math.cos(a) + ys * math.sin(a)
    t = (t - t.min()) / max(1e-6, t.max() - t.min())
    arr = c0 + (c1 - c0) * t[..., None]
    return Image.fromarray(arr.clip(0, 255).astype("uint8"), "RGB")


def _cover(img, w: int, h: int):
    iw, ih = img.size
    k = max(w / iw, h / ih)
    img = img.resize((max(1, round(iw * k)), max(1, round(ih * k))))
    x0, y0 = (img.size[0] - w) // 2, (img.size[1] - h) // 2
    return img.crop((x0, y0, x0 + w, y0 + h))


def _bloom(e, look):
    a0 = (look.bloom if look is not None else 20) / 100
    return _radial(e, "128461", [(0, a0), (0.34, a0 * 0.42), (0.68, 0)])


def _radial(e, hex_: str, stops: list):
    """A soft radial light (the bloom, an orb) drawn into its box: stops are (radius 0-1, alpha 0-1)."""
    import numpy as np
    from PIL import Image
    x0, y0, w, h = round(e.x * PX), round(e.y * PX), max(1, round(e.w * PX)), max(1, round(e.h * PX))
    ys, xs = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xs - w / 2) / (w / 2)) ** 2 + ((ys - h / 2) / (h / 2)) ** 2)
    alpha = np.interp(r, [q[0] for q in stops] + [10], [q[1] for q in stops] + [0])
    rgba = np.zeros((h, w, 4), dtype="uint8")
    rgba[..., :3] = _rgb(hex_)
    rgba[..., 3] = (alpha * 255).clip(0, 255).astype("uint8")
    return Image.fromarray(rgba, "RGBA"), (x0, y0)


def backdrop(c):
    """The slide's atmosphere as PowerPoint draws it under the content, blurred - or None when there is nothing to
    frost (a plain surface reads the same through glass)."""
    if hasattr(c, "_frost"):
        return c._frost
    from PIL import Image, ImageFilter
    layers = [e for e in c.elements if e.role == "backdrop" and (
        (e.meta.get("plate") and e.meta.get("src"))
        or e.name.endswith("Ambient Bloom") or e.meta.get("orb"))]
    if not layers:
        c._frost = None
        return None
    img = _surface(c).convert("RGBA")
    for e in layers:
        if e.meta.get("orb"):
            hex_, stops = e.meta["orb"]
            layer, at = _radial(e, hex_, stops)
        elif e.name.endswith("Ambient Bloom"):
            layer, at = _bloom(e, c.look)
        else:
            src = Path(e.meta["src"])
            if not src.exists():
                continue
            w, h = max(1, round(e.w * PX)), max(1, round(e.h * PX))
            layer = _cover(Image.open(src).convert("RGBA"), w, h)
            k = e.meta.get("alpha", 100) / 100
            if k < 1:
                layer.putalpha(layer.getchannel("A").point(lambda v: int(v * k)))
            at = (round(e.x * PX), round(e.y * PX))
        canvas = Image.new("RGBA", img.size, (0, 0, 0, 0))
        canvas.paste(layer, at, layer)
        img = Image.alpha_composite(img, canvas)
    c._frost = img.convert("RGB").filter(ImageFilter.GaussianBlur(PX * BLUR_IN))
    return c._frost


def wrap(c, el, adj: dict | None, prst: str | None = None):
    """Put a frosted view of the atmosphere under a glass panel and group the two; returns the group's record (or the
    panel unchanged when there is nothing behind it to frost)."""
    from PIL import Image
    from .canvas import Element, _esc
    img = backdrop(c)
    if img is None:
        return el
    box = (max(0, round(el.x * PX)), max(0, round(el.y * PX)), min(W, round((el.x + el.w) * PX)),
           min(H, round((el.y + el.h) * PX)))
    if box[2] - box[0] < 4 or box[3] - box[1] < 4:
        return el
    size = (box[2] - box[0], box[3] - box[1])
    crop = img.crop(box)
    if c.dark:
        # the glass is a little deeper than the light behind it, so words on it keep their contrast where the
        # atmosphere is brightest (Aurora's light fields read 4.1:1 under secondary text at full strength)
        crop = Image.blend(crop, Image.new("RGB", size, (0, 0, 0)), 0.14)
    crop = Image.blend(crop, Image.new("RGB", size, (255, 255, 255)), 0.03)
    path = _tmp() / f"frost-{id(c)}-{el.id}.jpg"
    crop.save(path, quality=85)
    pic = c.picture(path, el.x, el.y, el.w, el.h, name=f"{el.name} Frost", geometry=prst or ("roundRect" if adj else "rect"),
                    adj=adj, role="decor", overlap_ok=True, descr="Frosted view of the atmosphere behind the panel")
    node, frost_node = c._find(el.id), c._find(pic.id)
    gid = c._next_id()
    emu = lambda v: int(round(v * 914400))   # noqa: E731
    xf = f'<a:off x="{emu(el.x)}" y="{emu(el.y)}"/><a:ext cx="{emu(el.w)}" cy="{emu(el.h)}"/>'
    grp = etree.fromstring(
        f'<p:grpSp xmlns:p="{P}" xmlns:a="{A}"><p:nvGrpSpPr><p:cNvPr id="{gid}" name="{_esc(el.name)}"/><p:cNvGrpSpPr/>'
        f'<p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>{xf}<a:chOff x="{emu(el.x)}" y="{emu(el.y)}"/>'
        f'<a:chExt cx="{emu(el.w)}" cy="{emu(el.h)}"/></a:xfrm></p:grpSpPr></p:grpSp>')
    node.addprevious(grp)
    grp.append(frost_node)
    grp.append(node)
    node.find(f"{{{P}}}nvSpPr/{{{P}}}cNvPr").set("name", f"{el.name} Glass")
    c.elements.remove(el)
    c.elements.remove(pic)
    return c.record(Element(gid, el.name, el.role, el.x, el.y, el.w, el.h, fill=el.fill, container=el.container,
                            overlap_ok=el.overlap_ok, is_text_shape=False, meta={**el.meta, "frost": True}))


def words_under_glass(c, text: str, x: float, top: float, size: float, line_pitch: float, lines: list[str],
                      colour: str, accent: str, band: tuple[float, float, float, float], blur_frac: float = 0.07):
    """The frosted headline band (Glass #2, g4 G7): the slide's atmosphere and the headline's own letters, drawn as
    PowerPoint sets them and blurred by a fraction of their cap height, cropped to the band. Returns the JPEG path."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    from ..core import font_file
    from .textfit import cap_height_pt
    base = backdrop(c)
    if base is None:
        base = _surface(c)
    base = base.convert("RGBA")
    # which characters are accented (*...* in the spec), mapped onto the plain lines
    flags, on = [], False
    for ch in text:
        if ch == "*":
            on = not on
            continue
        flags.append(on)
    plain_text = text.replace("*", "")
    font = ImageFont.truetype(str(font_file("headline")), size=max(1, round(size * PX / 72)))
    # measured against PowerPoint for Mac's own render: at display sizes it sets the headline face at FreeType's
    # advances (below 40pt the blurred letters read best a touch wider), and its baseline sits a touch higher
    stretch = 1.045 if size < 40 else 1.0
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    pos = 0
    for k, line in enumerate(lines):
        at = plain_text.find(line, pos)
        at = pos if at < 0 else at
        pos = at + len(line)
        cx = x * PX
        baseline = (top + k * line_pitch) * PX + (0.96 if size < 40 else 0.916) * size * PX / 72
        for j, ch in enumerate(line):
            fl = flags[at + j] if at + j < len(flags) else False
            draw.text((cx, baseline), ch, font=font, fill=_rgb(accent if fl else colour) + (255,), anchor="ls")
            cx += font.getlength(ch) * stretch
    radius = max(1.0, cap_height_pt("headline", size) * blur_frac * PX / 72)
    layer = layer.filter(ImageFilter.GaussianBlur(radius))
    img = Image.alpha_composite(base, layer).convert("RGB")
    bx0, by0, bx1, by1 = (round(v * PX) for v in (band[0], band[1], band[0] + band[2], band[1] + band[3]))
    crop = img.crop((max(0, bx0), max(0, by0), min(W, bx1), min(H, by1)))
    crop = Image.blend(crop, Image.new("RGB", crop.size, (255, 255, 255)), 0.05)
    path = _tmp() / f"band-{id(c)}-{round(top * 100)}.jpg"
    crop.save(path, quality=88)
    return path
