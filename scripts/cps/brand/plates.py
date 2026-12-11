"""Procedural brand imagery ("plates") for depth, light and texture.

The Brand Hub asks for abstract imagery "inspired by movement, connectivity, light, data
and technology - expressed in a refined, unexpected way" and the flat Ring as focal
point, frame or backdrop. These plates are generated from the brand palette (never stock),
at 2560x1440, as transparent PNG layers (or opaque JPG where a full background is meant):

  bokeh-rings-*     out-of-focus Cato rings at several depths (true gaussian depth of field)
  aurora-*          soft light fields of green blooms on black / green
  flow-lines-*      streams of thin lines converging - data in motion
  particles-*       a depth-graded particle network - connectivity
  globe-dots        a dotted sphere with lit nodes and arcs - global network / PoPs
  grid-perspective  a receding grid floor - technical / blueprint looks
  topo-rings        concentric contour rings - a ring-derived texture
  ring-tunnel       rings receding in perspective - cinematic openers
  light-sweep       a soft diagonal light streak for motion sweeps

    python -m cps.brand.plates            # (re)generate all into assets/plates
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..core import ASSETS

OUT = ASSETS / "plates"
W, H = 2560, 1440
GREEN = (18, 132, 97)
HIGHLIGHT = (0, 255, 204)
MOSS = (0, 111, 83)
FOREST = (0, 62, 52)
PINE = (0, 44, 40)
DEEP = (0, 57, 47)       # gradient end 00392F
WHITE = (255, 255, 255)


def _rgba(w=W, h=H):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def _ring(layer: Image.Image, cx, cy, d, color, alpha, thickness=0.2194):
    dr = ImageDraw.Draw(layer)
    r = d / 2
    t = d * thickness
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (alpha,), width=max(1, int(t)))


def bokeh_rings(name: str, seed: int, layout: str = "right", light=False, rings=None) -> Path:
    """Rings at 4 depths: far (big blur, faint), mid, near (sharp edges are left to native shapes).
    rings: explicit [(cx, cy, d as fraction of height, depth 0-3, colour, thickness)] instead of random."""
    rnd = random.Random(seed)
    base = _rgba()
    depths = [(48, 34, 0.9), (22, 52, 0.6), (9, 78, 0.35), (2, 120, 0.2)]  # (blur px, alpha, size scale)
    if rings:
        for li, (blur, alpha, _) in enumerate(depths):
            layer = _rgba()
            for cx, cy, d, depth, col, t in rings:
                if depth == li:
                    _ring(layer, cx * W, cy * H, d * H, col, alpha, thickness=t)
            base = Image.alpha_composite(base, layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer)
        p = OUT / f"{name}.png"
        base.save(p, optimize=True)
        return p
    for li, (blur, alpha, scale) in enumerate(depths):
        layer = _rgba()
        for _ in range([2, 2, 2, 1][li]):
            if layout == "right":
                cx, cy = rnd.uniform(0.55, 1.05) * W, rnd.uniform(-0.1, 1.1) * H
            elif layout == "left":
                cx, cy = rnd.uniform(-0.05, 0.45) * W, rnd.uniform(-0.1, 1.1) * H
            else:
                cx, cy = rnd.uniform(-0.05, 1.05) * W, rnd.uniform(-0.1, 1.1) * H
            d = rnd.uniform(0.18, 0.55) * H * (1 + scale)
            col = rnd.choice([GREEN, GREEN, MOSS, HIGHLIGHT]) if not light else rnd.choice([GREEN, (123, 207, 145)])
            _ring(layer, cx, cy, d, col, alpha if not light else int(alpha * 0.6),
                  thickness=rnd.choice([0.2194, 0.12, 0.06]))
        base = Image.alpha_composite(base, layer.filter(ImageFilter.GaussianBlur(blur)))
    p = OUT / f"{name}.png"
    base.save(p, optimize=True)
    return p


def bokeh_hero(name: str = "bokeh-hero") -> Path:
    """Out-of-focus rings composed around the title's hero Ring (right), never inside its
    hole - depth of field without suggesting the retired 3D ring."""
    return bokeh_rings(name, 0, rings=[(0.40, 1.08, 0.95, 0, GREEN, 0.2194), (0.60, -0.06, 0.55, 0, MOSS, 0.2194),
                                        (0.99, 0.10, 0.36, 1, GREEN, 0.12), (0.57, 0.84, 0.17, 2, HIGHLIGHT, 0.06),
                                        (0.10, -0.10, 0.30, 1, FOREST, 0.12)])


def aurora(name: str, seed: int, bg=(0, 0, 0), blooms=None) -> Path:

    """Opaque light field: large soft green blooms on a dark base (or the green gradient)."""
    rnd = random.Random(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), np.float32) + np.array(bg, np.float32)
    blooms = blooms or [(rnd.uniform(0.55, 0.95), rnd.uniform(0.0, 0.5), rnd.uniform(0.35, 0.6), GREEN, 0.95),
                        (rnd.uniform(0.6, 1.0), rnd.uniform(0.6, 1.1), rnd.uniform(0.25, 0.45), MOSS, 0.7),
                        (rnd.uniform(0.0, 0.35), rnd.uniform(0.7, 1.2), rnd.uniform(0.25, 0.4), FOREST, 0.6),
                        (rnd.uniform(0.7, 0.9), rnd.uniform(0.15, 0.35), rnd.uniform(0.08, 0.14), HIGHLIGHT, 0.35)]
    for bx, by, rad, col, k in blooms:
        d2 = ((xx - bx * W) ** 2 + (yy - by * H) ** 2) / (rad * W) ** 2
        g = np.exp(-d2 * 2.2)[..., None] * k
        img = img + (np.array(col, np.float32) - img) * g * 0.85
    noise = np.random.default_rng(seed).normal(0, 1.6, img.shape)   # fine dither prevents banding
    img = np.clip(img + noise, 0, 255).astype(np.uint8)
    p = OUT / f"{name}.jpg"
    Image.fromarray(img, "RGB").save(p, quality=92, subsampling=0)
    return p


def flow_lines(name: str, seed: int, n=140, color=HIGHLIGHT, quiet_left: float = 0.22) -> Path:
    """Streams of thin lines drifting across the frame and wrapping into a ring - data in motion. They are quiet
    (at `quiet_left` strength) across the left of the frame, where hero headlines sit, and full where they converge."""
    rnd = random.Random(seed)
    s = 2
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    fx, fy, R = 0.76 * W * s, 0.5 * H * s, 0.2 * H * s
    for i in range(n):
        y0 = rnd.uniform(0.05, 0.95) * H * s
        amp = rnd.uniform(30, 140) * s
        ph = rnd.uniform(0, math.tau)
        target = rnd.uniform(-math.pi, math.pi)
        tx, ty = fx + math.cos(target) * R, fy + math.sin(target) * R * 0.92
        pts = []
        for k in range(160):
            t = k / 159
            e = t * t * (3 - 2 * t)                      # smoothstep into the ring
            x = (-0.05 * W * s) * (1 - e) + tx * e
            y = y0 * (1 - e) + ty * e + amp * math.sin(ph + t * 4.0) * (1 - e) * 0.8
            pts.append((x, y))
        # then follow the ring for a short arc
        for k in range(1, 40):
            a = target + k * 0.035
            pts.append((fx + math.cos(a) * R, fy + math.sin(a) * R * 0.92))
        a = int(rnd.uniform(35, 120))
        col = color if i % 3 else GREEN
        dr.line(pts, fill=col + (a,), width=max(1, int(rnd.uniform(1.0, 2.2) * s)), joint="curve")
    img = img.resize((W, H), Image.LANCZOS)
    glow = img.filter(ImageFilter.GaussianBlur(8))
    out = Image.alpha_composite(glow, img)
    if quiet_left < 1:
        a = np.array(out).astype(np.float32)
        xs = np.linspace(0, 1, W)[None, :]
        t = np.clip((xs - 0.08) / (0.6 - 0.08), 0, 1)
        a[..., 3] *= quiet_left + (1 - quiet_left) * t * t * (3 - 2 * t)
        out = Image.fromarray(a.astype(np.uint8), "RGBA")
    p = OUT / f"{name}.png"
    out.save(p, optimize=True)
    return p


def particles(name: str, seed: int, n=320) -> Path:
    """Depth-graded network: near nodes larger, brighter and sharp; far nodes small and blurred."""
    rnd = random.Random(seed)
    pts = [(rnd.uniform(-0.05, 1.05) * W, rnd.uniform(-0.05, 1.05) * H, rnd.uniform(0, 1)) for _ in range(n)]
    layers = []
    for lo, hi, blur in [(0.0, 0.35, 5), (0.35, 0.7, 2), (0.7, 1.01, 0)]:
        layer = _rgba()
        dr = ImageDraw.Draw(layer)
        sel = [p for p in pts if lo <= p[2] < hi]
        for i, (x, y, z) in enumerate(sel):
            for (x2, y2, z2) in sel[i + 1:]:
                dd = math.hypot(x - x2, y - y2)
                if dd < 330:
                    dr.line([(x, y), (x2, y2)], fill=GREEN + (int(130 * (1 - dd / 330) * (0.35 + z)),), width=1 + int(z * 2))
        for (x, y, z) in sel:
            r = 2 + z * 6
            col = HIGHLIGHT if rnd.random() < 0.18 else GREEN
            dr.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(80 + 150 * z),))
        layers.append(layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer)
    out = _rgba()
    for l in layers:
        out = Image.alpha_composite(out, l)
    p = OUT / f"{name}.png"
    out.save(p, optimize=True)
    return p


def globe_dots(name: str = "globe-dots", seed: int = 7, size=1800) -> Path:
    """Fibonacci sphere of dots with depth shading, lit nodes and great-circle arcs."""
    rnd = random.Random(seed)
    s = 2
    S = size * s
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    R = S * 0.46
    c = S / 2
    tilt = math.radians(18)
    n = 2600
    nodes = []
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - y * y)
        th = math.pi * (3 - math.sqrt(5)) * i
        x, z = r * math.cos(th), r * math.sin(th)
        y2 = y * math.cos(tilt) - z * math.sin(tilt)
        z2 = y * math.sin(tilt) + z * math.cos(tilt)
        if z2 < -0.15:
            continue
        depth = (z2 + 0.15) / 1.15
        px, py = c + x * R, c - y2 * R
        rr = (2.2 + 3.2 * depth) * s
        dr.ellipse([px - rr, py - rr, px + rr, py + rr], fill=GREEN + (int(40 + 170 * depth),))
        if depth > 0.55 and rnd.random() < 0.02:
            nodes.append((px, py))
    for (ax, ay), (bx, by) in zip(nodes[::2], nodes[1::2]):
        mx, my = (ax + bx) / 2, (ay + by) / 2 - math.hypot(ax - bx, ay - by) * 0.35
        pts = [((1 - t) ** 2 * ax + 2 * (1 - t) * t * mx + t * t * bx, (1 - t) ** 2 * ay + 2 * (1 - t) * t * my + t * t * by)
               for t in [k / 40 for k in range(41)]]
        dr.line(pts, fill=HIGHLIGHT + (150,), width=2 * s)
    for (px, py) in nodes:
        rr = 7 * s
        dr.ellipse([px - rr, py - rr, px + rr, py + rr], fill=HIGHLIGHT + (255,))
    img = img.resize((size, size), Image.LANCZOS)
    glow = img.filter(ImageFilter.GaussianBlur(10))
    out = Image.alpha_composite(glow, img)
    p = OUT / f"{name}.png"
    out.save(p, optimize=True)
    return p


def grid_perspective(name: str = "grid-perspective") -> Path:
    """Receding grid floor fading into the horizon (technical / blueprint looks)."""
    s = 2
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    hz = 0.42 * H * s
    vx = 0.5 * W * s
    for k in range(-30, 31):
        x_far = vx + k * 18 * s
        x_near = vx + k * 260 * s
        dr.line([(x_far, hz), (x_near, H * s * 1.3)], fill=GREEN + (150,), width=2 * s)
    for i in range(1, 40):
        t = (i / 40) ** 2.2
        y = hz + t * (H * s * 1.0)
        dr.line([(0, y), (W * s, y)], fill=GREEN + (int(60 + 150 * t),), width=max(1, int(2 * s * t + 1)))
    img = img.resize((W, H), Image.LANCZOS)
    a = np.array(img).astype(np.float32)
    yy = np.linspace(0, 1, H)[:, None]
    fade = np.clip((yy - 0.42) / 0.35, 0, 1)
    a[..., 3] *= fade
    p = OUT / f"{name}.png"
    Image.fromarray(a.astype(np.uint8), "RGBA").save(p, optimize=True)
    return p


def topo_rings(name: str = "topo-rings", seed: int = 3) -> Path:
    rnd = random.Random(seed)
    s = 2
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    cx, cy = 0.74 * W * s, 0.55 * H * s
    for k in range(34):
        base = (60 + k * 46) * s
        pts = []
        ph = [rnd.uniform(0, math.tau) for _ in range(3)]
        for j in range(361):
            a = math.radians(j)
            wob = 1 + 0.035 * math.sin(3 * a + ph[0]) + 0.025 * math.sin(5 * a + ph[1]) + 0.015 * math.sin(7 * a + ph[2])
            pts.append((cx + math.cos(a) * base * wob, cy + math.sin(a) * base * wob * 0.92))
        al = int(140 * (1 - k / 34) + 20)
        dr.line(pts, fill=(GREEN if k % 5 else HIGHLIGHT) + (al,), width=2 * s if k % 5 else 3 * s)
    p = OUT / f"{name}.png"
    img.resize((W, H), Image.LANCZOS).save(p, optimize=True)
    return p


def ring_tunnel(name: str = "ring-tunnel", fx: float = 0.72, fy: float = 0.5) -> Path:
    """Rings receding to a vanishing point at (fx, fy) - the 'portal' opener."""
    s = 2
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    cx, cy = fx * W * s, fy * H * s
    for k in range(22, 0, -1):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        t = k / 22
        d = (0.08 + 1.9 * t ** 2.2) * H * s
        a = int(30 + 200 * (1 - t))
        _ring(layer, cx + (t * 0.25) * W * s * 0.3, cy, d, GREEN if k % 4 else HIGHLIGHT, a, thickness=0.05 if k % 4 else 0.08)
        blur = int(t ** 2 * 24 * s)
        img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer)
    p = OUT / f"{name}.png"
    img.resize((W, H), Image.LANCZOS).save(p, optimize=True)
    return p


def light_sweep(name: str = "light-sweep") -> Path:
    w, h = 900, 1600
    a = np.zeros((h, w), np.float32)
    xx = np.linspace(-1, 1, w)[None, :]
    a += np.exp(-(xx ** 2) * 9) * 0.55
    img = np.zeros((h, w, 4), np.uint8)
    img[..., 0:3] = 255
    img[..., 3] = (a * 255).astype(np.uint8)
    p = OUT / f"{name}.png"
    Image.fromarray(img, "RGBA").rotate(-18, expand=True, resample=Image.BICUBIC).save(p, optimize=True)
    return p


def horizon(name: str = "horizon-dawn", hz: float = 0.713, cx: float = 0.75, k: float = 1.0) -> Path:
    """Dawn on a horizon (Horizon look): green light rising behind a thin lit horizon at `hz` of the
    height, centred at `cx`, with a faint reflection on the dark ground below. Opaque."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    X = (xx - cx * W) / W
    Y = (yy - hz * H) / H
    sky = Y < 0
    glow = np.where(sky, np.exp(-(X ** 2 / 0.10 + Y ** 2 / 0.045)), np.exp(-(X ** 2 / 0.08 + Y ** 2 / 0.0025)) * 0.3)
    core = np.where(sky, np.exp(-(X ** 2 / 0.010 + Y ** 2 / 0.004)), 0)
    line = np.exp(-((yy - hz * H) / 2.4) ** 2) * np.exp(-X ** 2 / 0.09)
    img = np.zeros((H, W, 3), np.float32)
    img += np.array(GREEN, np.float32) * (glow * 0.9 * k)[..., None]
    img += (np.array(HIGHLIGHT, np.float32) - img) * (core * 0.22 * k)[..., None]
    img += (np.array(HIGHLIGHT, np.float32) - img) * (line * 0.85 * k)[..., None]
    noise = np.random.default_rng(31).normal(0, 1.4, img.shape)
    img = np.clip(img + noise, 0, 255).astype(np.uint8)
    p = OUT / f"{name}.jpg"
    Image.fromarray(img, "RGB").save(p, quality=92, subsampling=0)
    return p


def contours(name: str, summit: tuple, d0: float, n: int, *, left: float = 0.026, right: float = 0.05,
             fade_x: tuple | None = None, fade_y: tuple | None = None, alpha: int = 110, index_every: int = 4) -> Path:
    """Topographic contours derived from the Ring (Contour look): perfect circles - never a distorted
    Ring - that crowd on one side of a summit and spread on the other, like the lines of a hill.
    summit and d0 are fractions of the height; fade_x (x0, x1) fades the lines in from x0 to x1 (fractions of
    the width), fade_y the same from top to bottom."""
    s = 2
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    sx, sy = summit[0] * W * s, summit[1] * H * s
    r0 = d0 * H * s / 2
    for k in range(1, n + 1):
        lx = sx - r0 - left * H * s * k                       # the steep side: evenly spaced
        rx = sx + r0 + right * H * s * k ** 1.5               # the gentle side: opening up
        r = (rx - lx) / 2
        cx, cy = lx + r, sy + 0.012 * H * s * k
        idx = k % index_every == 0
        a = int(alpha * (1 - 0.55 * k / n) * (1.4 if idx else 1))
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(HIGHLIGHT if idx else GREEN) + (min(255, a),),
                   width=(3 if idx else 2) * s)
    img = img.resize((W, H), Image.LANCZOS)
    a = np.array(img).astype(np.float32)
    for f, axis in ((fade_x, np.linspace(0, 1, W)[None, :]), (fade_y, np.linspace(0, 1, H)[:, None])):
        if f:
            t = np.clip((axis - f[0]) / (f[1] - f[0]), 0, 1)
            a[..., 3] *= t * t * (3 - 2 * t)
    img = Image.fromarray(a.astype(np.uint8), "RGBA")
    p = OUT / f"{name}.png"
    img.save(p, optimize=True)
    return p


def sheen(name: str = "graphite-sheen") -> Path:
    """A soft diagonal sheen of white light falling from the top right (Graphite look): the neutral
    gradient reads as a material catching light, not a flat grey."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx / W) * 0.8 - (yy / H) * 0.45                       # distance along the diagonal
    band = np.exp(-((u - 0.62) / 0.16) ** 2) * np.exp(-((yy / H) / 0.75) ** 2)
    a = np.zeros((H, W, 4), np.uint8)
    a[..., 0:3] = 255
    # the sheen is only 20 alpha levels deep: rounded plainly it set as 20 hard diagonal bands (the film grain used
    # to hide them). A one-level dither at rounding keeps the ramp smooth; it is under 1/255 of white, not a texture
    lift = np.random.default_rng(7).random(band.shape, dtype=np.float32)
    a[..., 3] = np.floor(band * 20 - 0.5 + lift).clip(0, 255).astype(np.uint8)   # -0.5: as bright as the banded plate was
    p = OUT / f"{name}.png"
    Image.fromarray(a, "RGBA").save(p, optimize=True)
    return p


def drafting_grid(name: str = "schematic-grid") -> Path:
    """A drafting sheet (Schematic look): Cato Green dots every quarter inch, hairlines every inch and
    registration marks in the corners - the grid the slide is drawn on, faint enough to read through."""
    s = 2
    w, h = W * s, H * s
    ppi = w / 13.333
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    for i in range(0, int(13.333 * 4) + 1):
        x = i * ppi / 4
        for j in range(0, int(7.5 * 4) + 1):
            y = j * ppi / 4
            if i % 4 and j % 4:
                dr.ellipse([x - 1.6 * s, y - 1.6 * s, x + 1.6 * s, y + 1.6 * s], fill=GREEN + (60,))
    for i in range(0, 14):
        dr.line([(i * ppi, 0), (i * ppi, h)], fill=GREEN + (26,), width=s)
    for j in range(0, 8):
        dr.line([(0, j * ppi), (w, j * ppi)], fill=GREEN + (26,), width=s)
    m, L = 0.22 * ppi, 0.3 * ppi
    for (x, y, dx, dy) in [(m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)]:
        dr.line([(x, y), (x + dx * L, y)], fill=GREEN + (150,), width=2 * s)
        dr.line([(x, y), (x, y + dy * L)], fill=GREEN + (150,), width=2 * s)
    p = OUT / f"{name}.png"
    img.resize((W, H), Image.LANCZOS).save(p, optimize=True)
    return p


def ship(p: Path) -> Path:
    """Shrink a generated PNG plate to the size that ships inside decks: blurred depth layers lose nothing
    visible below 2560 px, and every deck embeds them (keep decks light to email)."""
    if p.suffix != ".png" or p.stem in ("globe-dots", "light-sweep"):
        return p
    size = (1600, 900) if p.stem.startswith("bokeh") else (1920, 1080)
    with Image.open(p) as im:
        im.load()
    if im.size[0] > size[0]:
        im.resize(size, Image.LANCZOS).save(p, optimize=True)
    return p


def build_all() -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    out = [
        bokeh_rings("bokeh-rings-right", 1, "right"), bokeh_rings("bokeh-rings-left", 2, "left"),
        bokeh_rings("bokeh-rings-scatter", 3, "scatter"), bokeh_rings("bokeh-rings-light", 4, "right", light=True),
        bokeh_hero(),
        aurora("aurora-dark-1", 5), aurora("aurora-dark-2", 9),
        # content slides: the light stays in the corners, away from headline and body text
        aurora("aurora-content", 10, blooms=[(1.02, 1.05, 0.42, GREEN, 0.9), (0.62, 1.25, 0.38, MOSS, 0.55),
                                             (-0.05, 1.15, 0.3, FOREST, 0.55), (1.05, -0.12, 0.22, MOSS, 0.45)]),

        aurora("aurora-green", 6, bg=DEEP, blooms=[(0.85, 0.15, 0.55, GREEN, 1.0), (0.95, 0.85, 0.4, MOSS, 0.8),
                                                    (0.1, 1.1, 0.4, PINE, 0.6), (0.75, 0.3, 0.12, HIGHLIGHT, 0.25)]),
        aurora("aurora-light", 8, bg=(255, 255, 255), blooms=[(0.9, 0.0, 0.45, (214, 240, 228), 1.0),
                                                               (0.0, 1.1, 0.4, (232, 246, 240), 1.0)]),
        flow_lines("flow-lines", 12), flow_lines("flow-lines-green", 13, color=GREEN),
        particles("particles", 21), globe_dots(), grid_perspective(), topo_rings(), ring_tunnel(),
        ring_tunnel("ring-tunnel-center", 0.5, 0.34), light_sweep(),
        *build_looks_2(),
    ]
    return [ship(p) for p in out]


def build_looks_2() -> list[Path]:
    """Plates of the five looks added in 1.5 (Horizon, Contour, Graphite, Schematic; Brief has none)."""
    OUT.mkdir(parents=True, exist_ok=True)
    return [ship(p) for p in [
        horizon(),
        # content slides: the dawn sits low on the right, under the footer, away from text
        horizon("horizon-content", hz=1.02, cx=0.68, k=0.55),
        # hero: contours spread from the hero Ring (10.55in, 3.75in) and stay right of the headline
        contours("contour-field", (0.791, 0.5), 0.95, 16, left=0.04, right=0.035, fade_x=(0.52, 0.64), alpha=150),
        # content: a summit off the bottom-right corner; its lines cross only that corner
        contours("contour-corner", (1.06, 1.16), 0.25, 16, left=0.05, right=0.03, fade_x=(0.4, 0.78),
                 fade_y=(0.3, 0.72), alpha=95),
        sheen(), drafting_grid(),
    ]]



if __name__ == "__main__":
    for p in build_all():
        print(p.name, f"{p.stat().st_size // 1024} KB")
