"""Procedural brand imagery ("plates") for depth, light and texture.

The Brand Hub asks for abstract imagery "inspired by movement, connectivity, light, data
and technology - expressed in a refined, unexpected way" and the flat Ring as focal
point, frame or backdrop. These plates are generated from the brand palette (never stock),
at 2560x1440, as transparent PNG layers (or opaque JPG where a full background is meant):

  aurora-*          soft light fields of green blooms on black / green (aurora-hero keeps the Ring's side black)
  flow-lines-*      streams of thin lines flowing toward the hero Ring and stopping short of it - data in motion
  particles-*       a depth-graded particle network - connectivity
  globe-dots        a dotted sphere with lit nodes and arcs - global network / PoPs
  grid-perspective  a receding grid floor - technical / blueprint looks
  light-sweep       a soft diagonal light streak for motion sweeps
  horizon-*, contour-*, graphite-sheen, schematic-grid   the 1.5 looks' plates

2.1: no plate draws the Ring itself any more. The Brand Hub keeps the Ring flat, whole and recognisable and is retiring
"dimensional 3D treatments", so the out-of-focus rings (bokeh-*), the ring tunnel and the stacked contour rings were
removed; the Ring is always the vector shape the slide draws on top (compose/canvas.py, is_brand_ring).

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
    """Streams of thin lines drifting across the frame toward the hero Ring - data in motion. They are quiet
    (at `quiet_left` strength) across the left of the frame, where hero headlines sit, and fade out before they reach
    the Ring (the Aurora title Ring at 10.13in, 3.75in, 3.05in across), so they never trace or light its outline."""
    rnd = random.Random(seed)
    s = 2
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    fx, fy = 0.76 * W * s, 0.5 * H * s
    R = 1.525 / 7.5 * H * s                              # the Ring's outer radius
    for i in range(n):
        y0 = rnd.uniform(0.05, 0.95) * H * s
        amp = rnd.uniform(30, 140) * s
        ph = rnd.uniform(0, math.tau)
        target = rnd.uniform(-math.pi * 0.62, math.pi * 0.62) + math.pi   # streams arrive from the left half
        tx, ty = fx + math.cos(target) * R * 1.05, fy + math.sin(target) * R * 1.05
        pts = []
        for k in range(160):
            t = k / 159
            e = t * t * (3 - 2 * t)                      # smoothstep toward the Ring
            x = (-0.05 * W * s) * (1 - e) + tx * e
            y = y0 * (1 - e) + ty * e + amp * math.sin(ph + t * 4.0) * (1 - e) * 0.8
            pts.append((x, y))
        a = int(rnd.uniform(35, 120))
        col = color if i % 3 else GREEN
        dr.line(pts, fill=col + (a,), width=max(1, int(rnd.uniform(1.0, 2.2) * s)), joint="curve")
    img = img.resize((W, H), Image.LANCZOS)
    glow = img.filter(ImageFilter.GaussianBlur(8))
    out = Image.alpha_composite(glow, img)
    a = np.array(out).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.hypot(xx - fx / s, yy - fy / s) / (R / s)
    near = np.clip((dist - 1.12) / (1.9 - 1.12), 0, 1)  # gone by a sixth of the radius outside the Ring
    a[..., 3] *= near * near * (3 - 2 * near)
    if quiet_left < 1:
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
    """Topographic contours (Contour look): irregular terrain lines that crowd on one side of a summit and spread
    on the other, like the lines of a hill. 2.1: they wander like real contours - never circles, so they can never
    read as copies of the Ring around the one the slide draws on the summit.
    summit and d0 are fractions of the height; fade_x (x0, x1) fades the lines in from x0 to x1 (fractions of
    the width), fade_y the same from top to bottom."""
    s = 2
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    rnd = random.Random(len(name) * 31 + n)
    sx, sy = summit[0] * W * s, summit[1] * H * s
    r0 = d0 * H * s / 2
    # one terrain: a few slow lobes shared by every line, growing outward, so neighbouring lines stay parallel
    lobes = [(j, rnd.uniform(0, math.tau), rnd.uniform(0.09, 0.16) / j ** 0.5) for j in (2, 3, 4, 5)]
    for k in range(1, n + 1):
        lx = sx - r0 - left * H * s * k                       # the steep side: evenly spaced
        rx = sx + r0 + right * H * s * k ** 1.5               # the gentle side: opening up
        r = (rx - lx) / 2
        cx, cy = lx + r, sy + 0.012 * H * s * k
        grow = min(1.0, 0.45 + k / n)
        pts = []
        for q in range(721):
            th = q / 720 * math.tau
            w = 1 + grow * sum(amp * math.sin(j * th + ph + 0.16 * k / j) for j, ph, amp in lobes)
            pts.append((cx + r * w * math.cos(th), cy + r * w * 0.94 * math.sin(th)))
        idx = k % index_every == 0
        a = int(alpha * (1 - 0.55 * k / n) * (1.4 if idx else 1))
        dr.line(pts, fill=(HIGHLIGHT if idx else GREEN) + (min(255, a),), width=(3 if idx else 2) * s, joint="curve")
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
    size = (1920, 1080)
    with Image.open(p) as im:
        im.load()
    if im.size[0] > size[0]:
        im.resize(size, Image.LANCZOS).save(p, optimize=True)
    return p


def build_all() -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    out = [
        aurora("aurora-dark-1", 5), aurora("aurora-dark-2", 9),
        # content slides: the light stays in the corners, away from headline and body text
        aurora("aurora-content", 10, blooms=[(1.02, 1.05, 0.42, GREEN, 0.9), (0.62, 1.25, 0.38, MOSS, 0.55),
                                             (-0.05, 1.15, 0.3, FOREST, 0.55), (1.05, -0.12, 0.22, MOSS, 0.45)]),

        aurora("aurora-green", 6, bg=DEEP, blooms=[(0.85, 0.15, 0.55, GREEN, 1.0), (0.95, 0.85, 0.4, MOSS, 0.8),
                                                    (0.1, 1.1, 0.4, PINE, 0.6), (0.75, 0.3, 0.12, HIGHLIGHT, 0.25)]),
        aurora("aurora-light", 8, bg=(255, 255, 255), blooms=[(0.9, 0.0, 0.45, (214, 240, 228), 1.0),
                                                               (0.0, 1.1, 0.4, (232, 246, 240), 1.0)]),
        # hero slides: the light stays low on the headline side and the Ring's side stays black, so the flat Cato
        # Green Ring stands on black as the Brand Hub shows it (2.1)
        aurora("aurora-hero", 14, blooms=[(-0.06, 1.12, 0.52, FOREST, 0.95), (0.34, 1.28, 0.34, MOSS, 0.55),
                                          (-0.12, -0.22, 0.34, PINE, 0.8)]),
        flow_lines("flow-lines", 12), flow_lines("flow-lines-green", 13, color=GREEN),
        particles("particles", 21), globe_dots(), grid_perspective(), light_sweep(),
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
        contours("contour-field", (0.791, 0.5), 0.62, 18, left=0.038, right=0.03, fade_x=(0.5, 0.62), alpha=175),
        # content: a summit off the bottom-right corner; its lines cross only that corner
        contours("contour-corner", (1.06, 1.16), 0.25, 16, left=0.05, right=0.03, fade_x=(0.4, 0.78),
                 fade_y=(0.3, 0.72), alpha=95),
        sheen(), drafting_grid(),
    ]]



if __name__ == "__main__":
    for p in build_all():
        print(p.name, f"{p.stat().st_size // 1024} KB")
