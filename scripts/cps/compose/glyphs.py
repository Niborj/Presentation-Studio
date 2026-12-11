"""Parametric custom geometry: the shape vocabulary of the infographic bundles, rebuilt natively.

The third reference study (references/infographic-study.md) found that 89% of the bundles' 3,818 unique
designs are built from freeform paths, not presets: petals, iris blades, swirl blades, elbow arrows,
funnel tiers, iso plates, roads. This module draws those pieces from parameters (never copied art),
as editable freeforms, in slide inches:

    pen = Pen().move(p).line(q).cubic(c1, c2, r).arc(cx, cy, r, a0, a1).close()
    glyph(c, pen, name=..., color=...)          # shaded fill, light-catching rim, cut in the background colour

Angles are degrees clockwise from 3 o'clock (screen y points down), as PowerPoint draws.
"""
from __future__ import annotations

import math

from ..core import emu
from . import fx

Pt = tuple[float, float]


def polar(cx: float, cy: float, r: float, deg: float) -> Pt:
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


class Pen:
    """A multi-subpath outline: lines, cubic Beziers and circular arcs (as Beziers), in slide inches."""

    def __init__(self) -> None:
        self.cmds: list[tuple] = []
        self.cur: Pt | None = None

    def move(self, p: Pt) -> "Pen":
        self.cmds.append(("M", p))
        self.cur = p
        return self

    def line(self, p: Pt) -> "Pen":
        self.cmds.append(("L", p))
        self.cur = p
        return self

    def cubic(self, c1: Pt, c2: Pt, p: Pt) -> "Pen":
        self.cmds.append(("C", c1, c2, p))
        self.cur = p
        return self

    def arc(self, cx: float, cy: float, r: float, a0: float, a1: float, ry: float | None = None) -> "Pen":
        """Circular (or elliptical) arc from angle a0 to a1 (either direction), joined to the current point."""
        ry = r if ry is None else ry
        p0 = (cx + r * math.cos(math.radians(a0)), cy + ry * math.sin(math.radians(a0)))
        if self.cur is None:
            self.move(p0)
        elif math.dist(self.cur, p0) > 1e-6:
            self.line(p0)
        n = max(1, math.ceil(abs(a1 - a0) / 90))
        step = (a1 - a0) / n
        k = 4 / 3 * math.tan(math.radians(step) / 4)
        for i in range(n):
            t0, t1 = math.radians(a0 + i * step), math.radians(a0 + (i + 1) * step)
            q0 = (cx + r * math.cos(t0), cy + ry * math.sin(t0))
            q1 = (cx + r * math.cos(t1), cy + ry * math.sin(t1))
            c1 = (q0[0] - k * r * math.sin(t0), q0[1] + k * ry * math.cos(t0))
            c2 = (q1[0] + k * r * math.sin(t1), q1[1] - k * ry * math.cos(t1))
            self.cubic(c1, c2, q1)
        return self

    def close(self) -> "Pen":
        self.cmds.append(("Z",))
        return self

    def poly(self, pts: list[Pt], closed: bool = True) -> "Pen":
        self.move(pts[0])
        for p in pts[1:]:
            self.line(p)
        return self.close() if closed else self

    def extend(self, other: "Pen") -> "Pen":
        self.cmds += other.cmds
        self.cur = other.cur
        return self

    def points(self) -> list[Pt]:
        return [p for c in self.cmds for p in c[1:]]

    def bbox(self, pad: float = 0.0) -> tuple[float, float, float, float]:
        pts = self.points()
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad

    def xml(self, box: tuple[float, float, float, float] | None = None, fill: bool = True) -> str:
        x0, y0, x1, y1 = box or self.bbox()
        W, H = max(1, emu(x1 - x0)), max(1, emu(y1 - y0))

        def pt(p):
            return f'<a:pt x="{emu(p[0] - x0)}" y="{emu(p[1] - y0)}"/>'
        out = []
        for c in self.cmds:
            if c[0] == "M":
                out.append(f"<a:moveTo>{pt(c[1])}</a:moveTo>")
            elif c[0] == "L":
                out.append(f"<a:lnTo>{pt(c[1])}</a:lnTo>")
            elif c[0] == "C":
                out.append(f"<a:cubicBezTo>{pt(c[1])}{pt(c[2])}{pt(c[3])}</a:cubicBezTo>")
            else:
                out.append("<a:close/>")
        return f'<a:path w="{W}" h="{H}"{"" if fill else " fill=\"none\""}>{"".join(out)}</a:path>'

    def transformed(self, f) -> "Pen":
        p = Pen()
        p.cmds = [(c[0], *[f(q) for q in c[1:]]) for c in self.cmds]
        p.cur = f(self.cur) if self.cur else None
        return p


# ------------------------------------------------------------------ pieces
def sector(cx, cy, r_in, r_out, a0, a1) -> Pen:
    """Annular sector (a ring segment) from a0 to a1."""
    p = Pen().arc(cx, cy, r_out, a0, a1)
    p.arc(cx, cy, r_in, a1, a0) if r_in > 0 else p.line((cx, cy))
    return p.close()


def iris(cx, cy, r, n: int, hole: float = 0.36, start: float = -90) -> list[Pen]:
    """Camera-iris blades: each edge of the N-gon hole extended as a chord to the rim; blade i lies between
    chord i and chord i+1. The empty polygon in the middle holds the Ring or a number."""
    rh = r * hole
    v = [polar(cx, cy, rh, start + 360 * i / n) for i in range(n)]

    def rim_hit(a: Pt, b: Pt) -> Pt:           # ray a->b beyond b, meeting the outer circle
        dx, dy = b[0] - a[0], b[1] - a[1]
        fx_, fy_ = a[0] - cx, a[1] - cy
        A = dx * dx + dy * dy
        B = 2 * (fx_ * dx + fy_ * dy)
        C = fx_ * fx_ + fy_ * fy_ - r * r
        t = (-B + math.sqrt(B * B - 4 * A * C)) / (2 * A)
        return a[0] + t * dx, a[1] + t * dy

    hits = [rim_hit(v[i], v[(i + 1) % n]) for i in range(n)]
    ang = [math.degrees(math.atan2(h[1] - cy, h[0] - cx)) for h in hits]
    out = []
    for i in range(n):
        j = (i + 1) % n
        a0, a1 = ang[i], ang[j]
        while a1 < a0:
            a1 += 360
        p = Pen().move(v[j]).line(hits[i]).arc(cx, cy, r, a0, a1).line(v[(j + 1) % n]).line(v[j]).close()
        out.append(p)
    return out


def swirl(cx, cy, r, n: int, hole: float = 0.24, curl: float = 140, start: float = -90) -> list[Pen]:
    """Blades that curl into a central hole; every blade is the same piece rotated, so they tile the ring."""
    rh = r * hole

    def edge(a: float) -> list[Pt]:               # rim point at angle a curling in to the hole at a + curl
        p0, p3 = polar(cx, cy, r, a), polar(cx, cy, rh, a + curl)
        c1 = polar(cx, cy, r * 0.62, a + curl * 0.25)
        c2 = polar(cx, cy, r * 0.42, a + curl * 0.78)
        return [p0, c1, c2, p3]

    out = []
    for i in range(n):
        a0, a1 = start + 360 * i / n, start + 360 * (i + 1) / n
        e0, e1 = edge(a0), edge(a1)
        p = Pen().arc(cx, cy, r, a0, a1).cubic(e1[1], e1[2], e1[3])
        p.arc(cx, cy, rh, a1 + curl, a0 + curl).cubic(e0[2], e0[1], e0[0]).close()
        out.append(p)
    return out


def petal(cx, cy, r_in, r_out, a, spread: float = 46) -> Pen:
    """A teardrop petal on the axis `a`: a point near the hub swelling to a round head at r_out."""
    tip = polar(cx, cy, r_in, a)
    head = r_out - (r_out - r_in) * 0.3
    hr = (r_out - r_in) * 0.3
    hc = polar(cx, cy, head, a)
    left, right = polar(hc[0], hc[1], hr, a - 90), polar(hc[0], hc[1], hr, a + 90)
    sl = polar(cx, cy, r_in + (head - r_in) * 0.45, a - spread / 2)
    sr = polar(cx, cy, r_in + (head - r_in) * 0.45, a + spread / 2)
    p = Pen().move(tip).cubic(sr, polar(right[0], right[1], hr * 0.6, a - 180), right)
    p.arc(hc[0], hc[1], hr, a + 90, a - 90)
    return p.cubic(polar(left[0], left[1], hr * 0.6, a - 180), sl, tip).close()


def elbow_arrow(x0, y0, x1, y1, w: float, head: float = 2.2, side: str = "auto") -> Pen:
    """A shaft of width w rising from (x0, y0), bending once with a constant-radius quarter turn and running
    horizontally to an arrow head at (x1, y1). Used by branch diagrams and road junctions."""
    s = 1 if x1 >= x0 else -1
    rr = w * 1.2                     # bend radius at the centre line
    hl, hw = w * 1.1, w * head
    hx = x1 - s * hl
    ro, ri = rr + w / 2, rr - w / 2
    cx = x0 + s * rr
    cy = y1 + rr
    p = Pen().move((x0 - w / 2 * s, y0))
    if s > 0:
        p.line((x0 - w / 2, cy)).arc(cx, cy, ro, 180, 270)
    else:
        p.line((x0 + w / 2, cy)).arc(cx, cy, ro, 0, -90)
    p.line((hx, y1 - w / 2)).line((hx, y1 - hw / 2)).line((x1, y1)).line((hx, y1 + hw / 2)).line((hx, y1 + w / 2))
    if s > 0:
        p.line((cx, y1 + w / 2)).arc(cx, cy, ri, 270, 180)
    else:
        p.line((cx, y1 + w / 2)).arc(cx, cy, ri, -90, 0)
    return p.line((x0 + w / 2 * s, y0)).close()


def funnel_tier(cx, y, w_top, w_bot, h, radius: float = 0.06, lip: float = 0.0) -> Pen:
    """One slice of a flat funnel: a trapezoid with softened corners and an optional concave top lip."""
    l0, r0 = cx - w_top / 2, cx + w_top / 2
    l1, r1 = cx - w_bot / 2, cx + w_bot / 2
    p = Pen().move((l0 + radius, y))
    if lip:
        p.cubic((cx - w_top / 4, y + lip), (cx + w_top / 4, y + lip), (r0 - radius, y))
    else:
        p.line((r0 - radius, y))
    p.cubic((r0, y), (r0, y), (r0 - (r0 - r1) * radius / h, y + radius))
    p.line((r1 + (r0 - r1) * radius / h, y + h - radius)).cubic((r1, y + h), (r1, y + h), (r1 - radius, y + h))
    p.line((l1 + radius, y + h)).cubic((l1, y + h), (l1, y + h), (l1 - (l1 - l0) * radius / h, y + h - radius))
    p.line((l0 + (l1 - l0) * radius / h, y + radius)).cubic((l0, y), (l0, y), (l0 + radius, y))
    return p.close()


def iso_plate(cx, cy, w, d, r: float = 0.12) -> Pen:
    """A flat plate seen in isometric projection: a rhombus with rounded corners, no walls (no extrusion).
    w is the plate's side length on the ground; d the drawn height factor (0.577 for true isometric)."""
    pts = [(cx, cy - w * d / 2 * 1.0), (cx + w / 2 * 1.0, cy), (cx, cy + w * d / 2), (cx - w / 2, cy)]
    p = Pen()
    k = r / max(w, 0.01)
    for i in range(4):
        a, b, c_ = pts[i - 1], pts[i], pts[(i + 1) % 4]
        p_in = (b[0] + (a[0] - b[0]) * k * 2, b[1] + (a[1] - b[1]) * k * 2)
        p_out = (b[0] + (c_[0] - b[0]) * k * 2, b[1] + (c_[1] - b[1]) * k * 2)
        (p.move(p_in) if i == 0 else p.line(p_in)).cubic(b, b, p_out)
    return p.close()


def smooth_path(pts: list[Pt], tension: float = 0.5) -> Pen:
    """An open Catmull-Rom curve through points (roads, ribbons, wave lines)."""
    p = Pen().move(pts[0])
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        p.cubic(c1, c2, p2)
    return p


def pin(x, y, s: float) -> Pen:
    """A map pin whose point sits at (x, y): a round head on a tapering stem."""
    r = s / 2
    cy = y - s * 1.05
    p = Pen().move((x, y)).cubic((x - r * 0.35, y - s * 0.35), (x - r, cy + r * 0.55), (x - r, cy))
    p.arc(x, cy, r, 180, 360)
    return p.cubic((x + r, cy + r * 0.55), (x + r * 0.35, y - s * 0.35), (x, y)).close()


def to_living(p: Pen):
    """The same outline as a living.Path (for light that travels along it)."""
    from .living import Path
    out, cur = None, None
    for c in p.cmds:
        if c[0] == "M":
            out = Path(c[1]) if out is None else out
            cur = c[1]
        elif c[0] == "L":
            out.segs += Path.line(cur, c[1]).segs
            cur = c[1]
        elif c[0] == "C":
            out.segs.append((c[1], c[2], c[3]))
            cur = c[3]
    return out


# ------------------------------------------------------------------ drawing
def cut_color(c) -> str:
    """The surface colour for cuts, gaps and sockets, kept on the Brand Hub palette: a solid background as it is, a
    gradient background (charcoal, green) as the stop nearest the colour text sits on."""
    from ..core import brand_colors, contrast
    if getattr(c, "relief", False):
        return c.bg_hex                           # Relief's porcelain sits on Pale Grey, not the white slide
    b = c.s["background"]
    if "solid" in b:
        return b["solid"]
    stops = [s for s in b["gradient"] if s.upper() in brand_colors() | {"000000", "FFFFFF"}] or ["000000"]
    return min(stops, key=lambda s: contrast(s, c.bg_hex))


def glyph(c, pen: Pen, *, name: str, color: str, alpha: float | None = None, role: str = "diagram",
          cut: float | None = 2.5, gradient: tuple | None = None, angle: float = 90, glow: bool = False,
          lift: bool = True, overlap_ok: bool = True, line_raw: str | None = None, effects_raw: str | None = None,
          fill_raw: str | None = None):
    """Draw a pen as one editable freeform in the studio's material: a shaded fill from its own palette colour
    (or a given gradient), cut from its neighbours by a stroke in the background colour - so overlaps read as
    clean cuts and the cuts follow the surface when a look flips light/dark - and soft depth or, for the one
    accent on a dark canvas, light."""
    x0, y0, x1, y1 = pen.bbox()
    if fill_raw is None:
        fill_raw = fx.linear(gradient, angle) if gradient else fx.shade_fill(color, alpha, angle)
    if line_raw is None:
        line_raw = (f'<a:ln w="{int(cut * 12700)}"><a:solidFill><a:srgbClr val="{cut_color(c)}"/></a:solidFill>'
                    f'<a:round/></a:ln>') if cut else "<a:ln><a:noFill/></a:ln>"
    if effects_raw is None:
        if glow and c.dark:
            from . import living
            effects_raw = fx.effects(fx.glow(color, 7 * living.strength(c), 34 * living.strength(c)))
        elif lift:
            effects_raw = fx.depth(x1 - x0, y1 - y0, c.dark)
        else:
            effects_raw = ""
    el = c.custom_shape(x0, y0, x1 - x0, y1 - y0, pen.xml((x0, y0, x1, y1)), name=name, role=role, fill_raw=fill_raw,
                        line_raw=line_raw, effects_raw=effects_raw, overlap_ok=overlap_ok)
    el.fill = color
    return el


def stroke(c, pen: Pen, *, name: str, color: str, width: float = 3.0, alpha: float | None = None, dash: str | None = None,
           glow: float = 0.0, role: str = "connector", gradient: tuple | None = None, angle: float = 0,
           cap: str = "rnd", head: str | None = None, tail: str | None = None):
    """Draw a pen as an open stroked freeform (roads, filaments, lanes); optional gradient along it and a glow."""
    x0, y0, x1, y1 = pen.bbox()
    paint = fx.linear(gradient, angle) if gradient else fx.solid(color, alpha)
    d = f'<a:prstDash val="{dash}"/>' if dash else ""
    he = f'<a:headEnd type="{head}" w="med" len="med"/>' if head else ""
    te = f'<a:tailEnd type="{tail}" w="med" len="med"/>' if tail else ""
    ln = f'<a:ln w="{int(width * 12700)}" cap="{cap}">{paint}{d}<a:round/>{he}{te}</a:ln>'
    eff = fx.effects(fx.glow(color, glow, 30)) if glow and c.dark else ""
    w, h = max(x1 - x0, 0.01), max(y1 - y0, 0.01)
    return c.custom_shape(x0, y0, w, h, pen.xml((x0, y0, x0 + w, y0 + h), fill=False), name=name, role=role,
                          fill_raw="<a:noFill/>", line_raw=ln, effects_raw=eff, overlap_ok=True)


def delaunay(pts: list[Pt]) -> set[tuple[int, int]]:
    """The edges of a Delaunay triangulation (Bowyer-Watson) as index pairs - the plexus mesh of a constellation."""
    n = len(pts)
    if n < 3:
        return {(0, 1)} if n == 2 else set()
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    mx, my, d = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(max(xs) - min(xs), max(ys) - min(ys)) * 20
    P = list(pts) + [(mx - d, my - d), (mx + d, my - d), (mx, my + d)]

    def circ(t):
        (ax, ay), (bx, by), (cx_, cy_) = P[t[0]], P[t[1]], P[t[2]]
        dd = 2 * (ax * (by - cy_) + bx * (cy_ - ay) + cx_ * (ay - by)) or 1e-12
        ux = ((ax * ax + ay * ay) * (by - cy_) + (bx * bx + by * by) * (cy_ - ay) + (cx_ * cx_ + cy_ * cy_) * (ay - by)) / dd
        uy = ((ax * ax + ay * ay) * (cx_ - bx) + (bx * bx + by * by) * (ax - cx_) + (cx_ * cx_ + cy_ * cy_) * (bx - ax)) / dd
        return ux, uy, (ax - ux) ** 2 + (ay - uy) ** 2
    tris = {(n, n + 1, n + 2): circ((n, n + 1, n + 2))}
    for i, (px, py) in enumerate(pts):
        bad = [t for t, (ux, uy, r2) in tris.items() if (px - ux) ** 2 + (py - uy) ** 2 < r2]
        count: dict = {}
        for t in bad:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                k = (min(e), max(e))
                count[k] = count.get(k, 0) + 1
            del tris[t]
        for a, b in (e for e, k in count.items() if k == 1):
            t = (a, b, i)
            tris[t] = circ(t)
    out = set()
    for t in tris:
        if max(t) < n:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                out.add((min(e), max(e)))
    return out


def ramp(c, n: int, lit: int | None = None) -> list[str]:
    """Item colours as a brand green ramp (the bundles' rainbow, re-cut in Cato greens): the lit item in the
    surface accent, the rest stepping from Cato Green down to Forest (dark) or up from Dark Pine (light)."""
    from ..core import contrast
    steps = ["128461", "006F53", "005543", "003E34"] if c.dark else ["128461", "006F53", "005543", "002C28"]
    steps = [s for s in steps if contrast(s, c.bg_hex) >= 1.45] or ["128461"]   # never the surface's own green
    if len(steps) < 3 and c.dark:
        steps = ["7BCF91"] + steps
    out = [steps[min(len(steps) - 1, round(i * (len(steps) - 1) / max(1, n - 1)))] for i in range(n)]
    if lit is not None and 0 <= lit < n:
        out[lit] = c.s["accent"] if c.dark else c.s["brand"]
    return out
