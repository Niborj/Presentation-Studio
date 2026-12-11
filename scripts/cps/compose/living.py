"""Living diagrams: every diagram is drawn in light, with lines shaped by what they mean, and never stands still.

lines    the shape follows the relationship, so a diagram mixes them: straight for a sequence or two aligned
         parts, straight diagonals for spokes radiating from a hub, filleted elbows for architectures on a grid,
         S-curves where a fan of sources merges or splits, arcs and ellipses for loops, orbits and cycles, and
         loose bows only where the mess is the point (point-to-point integrations). Each is one editable
         freeform (right-click > Edit Points; straight runs are true straight segments) that a motion path can
         follow exactly. `Path.shape()` names the shape, and every link records it in its manifest meta.
neon     on dark surfaces a lit link is a light tube: a pale-hot core stroke inside a glow of its own colour,
         and lit nodes get a halo of the same light. On white the stroke keeps its colour with a soft bloom.
         Neutral parts (what is not Cato) stay unlit, so the light still means something.
motion   packets of light run every lit path on a loop (fading up as they leave, out as they arrive),
         halos breathe, orbit rings turn, comets circle loops and scan beams sweep layers. All of it is
         ambient: it starts with the part it belongs to, never holds up the build, never takes a click,
         and in static renders the packets sit mid-flight so a handout still shows a network that moves.

Strength follows the look (`Look.neon`); the deck's motion level `none` keeps the light and drops the loops.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..core import emu
from . import fx
from .canvas import Element

SLIDE_W, SLIDE_H = 13.333, 7.5
Pt = tuple[float, float]
K_ARC = 0.5523          # cubic control length for a quarter circle


# ------------------------------------------------------------------ paths
def _bez(p0: Pt, c1: Pt, c2: Pt, p1: Pt, s: float) -> Pt:
    u = 1 - s
    return (u * u * u * p0[0] + 3 * u * u * s * c1[0] + 3 * u * s * s * c2[0] + s * s * s * p1[0],
            u * u * u * p0[1] + 3 * u * u * s * c1[1] + 3 * u * s * s * c2[1] + s * s * s * p1[1])


@dataclass
class Path:
    """A chain of cubic segments in slide inches: start, then (control 1, control 2, end) per segment."""
    start: Pt
    segs: list[tuple[Pt, Pt, Pt]] = field(default_factory=list)
    closed: bool = False
    kind: str | None = None           # set by arc() and circle(); otherwise shape() reads the geometry

    # -------- construction
    @staticmethod
    def line(a: Pt, b: Pt) -> "Path":
        return Path(a, [((a[0] + (b[0] - a[0]) / 3, a[1] + (b[1] - a[1]) / 3),
                         (a[0] + 2 * (b[0] - a[0]) / 3, a[1] + 2 * (b[1] - a[1]) / 3), b)])

    @staticmethod
    def polyline(pts: list[Pt]) -> "Path":
        p = Path(pts[0])
        for a, b in zip(pts, pts[1:]):
            p.segs += Path.line(a, b).segs
        return p

    def then(self, other: "Path") -> "Path":
        """Continue with another path (joined to this one's end)."""
        if math.dist(self.end, other.start) > 0.01:
            self.segs += Path.line(self.end, other.start).segs
        self.segs += other.segs
        return self

    @property
    def end(self) -> Pt:
        return self.segs[-1][2] if self.segs else self.start

    def reversed(self) -> "Path":
        pts = [self.start] + [s[2] for s in self.segs]
        out = Path(pts[-1], closed=self.closed)
        for i in range(len(self.segs) - 1, -1, -1):
            c1, c2, _ = self.segs[i]
            out.segs.append((c2, c1, pts[i]))
        return out

    def transformed(self, f) -> "Path":
        return Path(f(self.start), [(f(a), f(b), f(c)) for a, b, c in self.segs], self.closed, self.kind)

    def outside(self, centre: Pt, r: float, at_end: bool = True) -> "Path":
        """Cut a one-segment path where it enters (at_end) or leaves a circle, so it stops at a ring's rim."""
        p0, (c1, c2, p1) = self.start, self.segs[0]
        inside = lambda s_: math.dist(_bez(p0, c1, c2, p1, s_), centre) < r  # noqa: E731
        lo, hi = (0.0, 1.0)
        for _ in range(30):                    # bisect for the crossing
            mid = (lo + hi) / 2
            if inside(mid) == at_end:
                hi = mid
            else:
                lo = mid
        return self.split((lo + hi) / 2)[0 if at_end else 1]

    def split(self, s: float) -> tuple["Path", "Path"]:
        """De Casteljau split of a one-segment path at curve parameter s."""
        p0, (c1, c2, p1) = self.start, self.segs[0]
        lerp = lambda a, b: (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)  # noqa: E731
        a, b, c_ = lerp(p0, c1), lerp(c1, c2), lerp(c2, p1)
        d, e = lerp(a, b), lerp(b, c_)
        f = lerp(d, e)
        return Path(p0, [(a, d, f)]), Path(f, [(e, c_, p1)])

    # -------- measurement
    def _samples(self, per_seg: int = 24) -> list[tuple[float, Pt]]:
        out, acc, prev = [(0.0, self.start)], 0.0, self.start
        p0 = self.start
        for c1, c2, p1 in self.segs:
            for k in range(1, per_seg + 1):
                q = _bez(p0, c1, c2, p1, k / per_seg)
                acc += math.dist(prev, q)
                out.append((acc, q))
                prev = q
            p0 = p1
        return out

    def length(self) -> float:
        return self._samples()[-1][0]

    def at(self, t: float) -> Pt:
        """The point a fraction t of the way along (by arc length)."""
        smp = self._samples()
        total = smp[-1][0] or 1e-6
        goal = max(0.0, min(1.0, t)) * total
        for (l0, q0), (l1, q1) in zip(smp, smp[1:]):
            if l1 >= goal:
                f = 0 if l1 == l0 else (goal - l0) / (l1 - l0)
                return q0[0] + (q1[0] - q0[0]) * f, q0[1] + (q1[1] - q0[1]) * f
        return smp[-1][1]

    def bbox(self) -> tuple[float, float, float, float]:
        pts = [q for _, q in self._samples(12)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def _seg_straight(self, i: int, tol: float = 0.004) -> bool:
        p0 = self.start if i == 0 else self.segs[i - 1][2]
        c1, c2, p1 = self.segs[i]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        n = math.hypot(dx, dy)
        if n < 1e-6:
            return True
        off = lambda q: abs((q[0] - p0[0]) * dy - (q[1] - p0[1]) * dx) / n  # noqa: E731
        return off(c1) < tol and off(c2) < tol

    def shape(self) -> str:
        """What the line is: straight | diagonal | elbow | arc | ellipse | curve."""
        if self.kind:
            return self.kind
        if self.closed:
            return "ellipse"
        straight = [self._seg_straight(i) for i in range(len(self.segs))]
        if all(straight):
            pts = [self.start] + [s[2] for s in self.segs]
            dirs = {(round(math.atan2(b[1] - a[1], b[0] - a[0]), 2)) for a, b in zip(pts, pts[1:]) if math.dist(a, b) > 1e-4}
            if len(dirs) <= 1:
                (x1, y1), (x2, y2) = self.start, self.end
                return "straight" if min(abs(x2 - x1), abs(y2 - y1)) < 0.02 else "diagonal"
            return "elbow"
        return "elbow" if any(straight) else "curve"

    def heading(self) -> str:
        """Where a wipe should enter from: the side the path starts on, by its overall travel."""
        (x1, y1), (x2, y2) = self.start, self.end
        if abs(x2 - x1) >= abs(y2 - y1):
            return "left" if x2 >= x1 else "right"
        return "top" if y2 >= y1 else "bottom"

    # -------- output
    def custgeom(self) -> tuple[float, float, float, float, str]:
        """(x, y, w, h, <a:path>) for an editable open (or closed) freeform drawn through the controls."""
        x0, y0, x1, y1 = self.bbox()
        cx = [self.start[0]] + [v[0] for s in self.segs for v in s]
        cy = [self.start[1]] + [v[1] for s in self.segs for v in s]
        x0, y0 = min(x0, *cx), min(y0, *cy)           # controls may overshoot the curve - keep them in the box
        x1, y1 = max(x1, *cx), max(y1, *cy)
        w, h = max(x1 - x0, 0.01), max(y1 - y0, 0.01)
        pt = lambda p: f'<a:pt x="{emu(p[0] - x0)}" y="{emu(p[1] - y0)}"/>'  # noqa: E731
        # a straight run is written as a straight segment, so Edit Points shows a line, not a curve with handles
        body = f"<a:moveTo>{pt(self.start)}</a:moveTo>" + "".join(
            f"<a:lnTo>{pt(c)}</a:lnTo>" if self._seg_straight(i) else f"<a:cubicBezTo>{pt(a)}{pt(b)}{pt(c)}</a:cubicBezTo>"
            for i, (a, b, c) in enumerate(self.segs))
        if self.closed:
            body += "<a:close/>"
        return x0, y0, w, h, f'<a:path w="{emu(w)}" h="{emu(h)}" fill="none">{body}</a:path>'

    def motion(self, origin: Pt) -> str:
        """The same curve as a PowerPoint motion path, relative to a shape centred on `origin`."""
        f = lambda p: f"{(p[0] - origin[0]) / SLIDE_W:.4f} {(p[1] - origin[1]) / SLIDE_H:.4f}"  # noqa: E731
        return f"M {f(self.start)} " + " ".join(f"C {f(a)} {f(b)} {f(c)}" for a, b, c in self.segs) + " E"


def s_curve(a: Pt, b: Pt, axis: str = "h", tension: float = 0.55) -> Path:
    """Leave a horizontally (or vertically) and arrive at b the same way - the flow-diagram fan curve."""
    if axis == "h":
        d = (b[0] - a[0]) * tension
        return Path(a, [((a[0] + d, a[1]), (b[0] - d, b[1]), b)])
    d = (b[1] - a[1]) * tension
    return Path(a, [((a[0], a[1] + d), (b[0], b[1] - d), b)])


def bow(a: Pt, b: Pt, bend: float = 0.15) -> Path:
    """A shallow arc from a to b whose apex stands `bend` x chord length off the chord
    (positive bends to the left of travel: a left-to-right arc bows upward)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1e-6
    nx, ny = dy / n, -dx / n
    q = ((a[0] + b[0]) / 2 + nx * 2 * bend * n, (a[1] + b[1]) / 2 + ny * 2 * bend * n)
    return Path(a, [((a[0] + 2 / 3 * (q[0] - a[0]), a[1] + 2 / 3 * (q[1] - a[1])),
                     (b[0] + 2 / 3 * (q[0] - b[0]), b[1] + 2 / 3 * (q[1] - b[1])), b)])


def fillet(pts: list[Pt], radius: float = 0.2) -> Path:
    """A polyline with rounded corners - an elbow link that turns like a circuit trace."""
    if len(pts) < 3:
        return Path.polyline(pts)
    p = Path(pts[0])
    cur = pts[0]
    for i in range(1, len(pts) - 1):
        a, c, b = pts[i - 1], pts[i], pts[i + 1]
        lin, lout = math.dist(a, c), math.dist(c, b)
        r = min(radius, lin / 2 if i > 1 else lin * 0.9, lout / 2 if i < len(pts) - 2 else lout * 0.9)
        if r < 0.01:
            p.then(Path.line(cur, c))
            cur = c
            continue
        u_in = ((c[0] - a[0]) / lin, (c[1] - a[1]) / lin)
        u_out = ((b[0] - c[0]) / lout, (b[1] - c[1]) / lout)
        e0 = (c[0] - u_in[0] * r, c[1] - u_in[1] * r)
        e1 = (c[0] + u_out[0] * r, c[1] + u_out[1] * r)
        if math.dist(cur, e0) > 0.005:
            p.then(Path.line(cur, e0))
        # a quadratic through the corner, as a cubic: a near-circular fillet
        p.segs.append(((e0[0] + 2 / 3 * (c[0] - e0[0]), e0[1] + 2 / 3 * (c[1] - e0[1])),
                       (e1[0] + 2 / 3 * (c[0] - e1[0]), e1[1] + 2 / 3 * (c[1] - e1[1])), e1))
        cur = e1
    p.then(Path.line(cur, pts[-1]))
    return p


def smooth(pts: list[Pt], tension: float = 0.5) -> list[Path]:
    """A smooth curve through every point (Catmull-Rom), one Path per span so spans can differ in style."""
    out = []
    ext = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        out.append(Path(p1, [(c1, c2, p2)]))
    return out


def circle(cx: float, cy: float, rx: float, ry: float | None = None, start_deg: float = -90, clockwise: bool = True) -> Path:
    """A closed ellipse starting at `start_deg` (0 = 3 o'clock, screen angles, clockwise positive)."""
    ry = rx if ry is None else ry
    sgn = 1 if clockwise else -1
    p = Path((0.0, 0.0), closed=True, kind="ellipse")
    pts = []
    for q in range(5):
        a = math.radians(start_deg + sgn * 90 * q)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a), a))
    p.start = pts[0][:2]
    for (x0, y0, a0), (x1, y1, a1) in zip(pts, pts[1:]):
        t0 = (-math.sin(a0) * rx * sgn, math.cos(a0) * ry * sgn)
        t1 = (-math.sin(a1) * rx * sgn, math.cos(a1) * ry * sgn)
        p.segs.append(((x0 + K_ARC * t0[0], y0 + K_ARC * t0[1]), (x1 - K_ARC * t1[0], y1 - K_ARC * t1[1]), (x1, y1)))
    return p


def arc(cx: float, cy: float, r: float, a0: float, a1: float) -> Path:
    """A circular arc from angle a0 to a1 (degrees, clockwise from 3 o'clock), in <=90 degree cubic pieces."""
    span = a1 - a0
    n = max(1, math.ceil(abs(span) / 90))
    step = math.radians(span / n)
    k = 4 / 3 * math.tan(step / 4)
    pt = lambda a: (cx + r * math.cos(a), cy + r * math.sin(a))  # noqa: E731
    a = math.radians(a0)
    p = Path(pt(a), kind="arc")
    for _ in range(n):
        b = a + step
        p0, p1 = pt(a), pt(b)
        p.segs.append(((p0[0] - k * r * math.sin(a), p0[1] + k * r * math.cos(a)),
                       (p1[0] + k * r * math.sin(b), p1[1] - k * r * math.cos(b)), p1))
        a = b
    return p


# ------------------------------------------------------------------ light
def strength(c) -> float:
    look = getattr(c, "look", None)
    return getattr(look, "neon", 1.0) if look is not None else 1.0


def calm(c) -> bool:
    """A calm look (Boardroom): light stays, life slows - sparse unhurried packets, still halos, no comets,
    orbits, radar or scan beams."""
    look = getattr(c, "look", None)
    return look is not None and getattr(look, "ambient", 1.0) < 1.0


def _calm_m(m) -> bool:
    look = getattr(getattr(getattr(m, "ctx", None), "deck", None), "look", None)
    return look is not None and getattr(look, "ambient", 1.0) < 1.0


def neon_line(c, color: str, width: float = 1.4, *, lit: bool = True, dash: str | None = None, head: str | None = None,
              tail: str | None = None, alpha: float | None = None, reach: float | None = None) -> tuple[str, str]:
    """(line, effects) for a stroke. Lit on dark: a pale-hot core of the colour inside its own glow - a neon tube.
    Lit on white: the colour itself with a soft bloom. Unlit: a quiet line with no light. `reach` caps the glow's
    radius (pt) where words sit close beside the line."""
    s = strength(c)
    if alpha is not None and alpha <= 1:
        alpha *= 100          # opacity is a percentage; a fraction (0.6) meant 60%, and set as 0.6% it drew no line at all
    cap = (lambda r: min(r, reach)) if reach is not None else (lambda r: r)
    if lit and s > 0 and c.dark:
        # a full-strength tube has a pale-hot core; a calm one keeps more of its own colour
        core = fx.tint(color, 45, 55, alpha) if s >= 0.8 else fx.tint(color, 80, 20, alpha)
        fill = f"<a:solidFill>{core}</a:solidFill>"
        eff = fx.effects(fx.glow(color, cap((2.6 + 2.4 * width) * s), min(68, 50 * s)))
    elif lit and s > 0:
        fill = f"<a:solidFill>{fx.tint(color, 100, 0, alpha)}</a:solidFill>"
        eff = fx.effects(fx.glow(color, cap((1.5 + 1.6 * width) * s), 20 * s))
    else:
        fill = f"<a:solidFill>{fx.tint(color, 100, 0, alpha)}</a:solidFill>"
        eff = ""
    d = f'<a:prstDash val="{dash}"/>' if dash else ""
    he = f'<a:headEnd type="{head}" w="med" len="med"/>' if head else ""
    te = f'<a:tailEnd type="{tail}" w="med" len="med"/>' if tail else ""
    return f'<a:ln w="{int(width * 12700)}" cap="rnd">{fill}{d}<a:round/>{he}{te}</a:ln>', eff


def link(c, path: Path, *, name: str, color: str | None = None, width: float = 1.4, lit: bool = True,
         dash: str | None = None, head: str | None = None, tail: str | None = None, alpha: float | None = None,
         role: str = "connector", reach: float | None = None) -> Element:
    """Draw a path as one editable freeform in neon (or quiet, when not lit)."""
    color = color or c.s["accent"]
    x, y, w, h, xml = path.custgeom()
    ln, eff = neon_line(c, color, width, lit=lit, dash=dash, head=head, tail=tail, alpha=alpha, reach=reach)
    el = c.custom_shape(x, y, w, h, xml, name=name, role=role, fill_raw="<a:noFill/>", line_raw=ln, effects_raw=eff)
    el.meta.update({"shape": path.shape(), "lit": lit, "path_start": path.start, "path_end": path.end,
                    "direction": path.heading()})
    el.path = path                       # kept off the manifest: packets and wipes read it while composing
    return el


def dot_fill(c, color: str) -> tuple[str, str]:
    """A point of light: bright core falling off to the colour, haloed (on white: a lit bead with a bloom)."""
    s = strength(c)
    if c.dark:
        return fx.light_point(color), fx.effects(fx.glow(color, 5 + 3 * s, min(70, 50 * s)))
    return fx.radial([(color, 0, None), (color, 100, None)]).replace(
        f'<a:gs pos="0"><a:srgbClr val="{color}"></a:srgbClr></a:gs>', f'<a:gs pos="0">{fx.tint(color, 80, 20)}</a:gs>', 1), \
        fx.effects(fx.glow(color, 3 + 2 * s, 28 * s))


# ------------------------------------------------------------------ motion
def alive(m) -> bool:
    return m is not None and m.on("subtle")


def _tag(c, name: str) -> str:
    """Light is named per slide, so Morph never pairs (and carries) two slides' traffic."""
    return f"Light S{len(getattr(c.deck, 'slides', []) or [])} {name}"


def packets(c, m, path: Path, *, name: str, color: str | None = None, count: int | None = None, speed: float = 2.4,
            delay: int = 0, t0: float = 0.52, size: float = 0.12, rest: int = 700, tail: int = 0,
            loop: bool | None = None, trigger: str = "with", avoid=()) -> list[Element]:
    """Points of light that run `path` forever. Open paths fade in and out at their ends and rest between runs;
    closed paths (loop) circle without a seam. Each sits mid-flight in static renders, clear of the boxes in
    `avoid` (x0, y0, x1, y1) - a label centred on its link is where a mid-flight light would sit. With m=None they
    are only drawn - animate_packet sends them later."""
    color = color or c.s["accent"]
    loop = path.closed if loop is None else loop
    if getattr(c, "strict", False):
        return []                                     # Cato Official: no points of light (2.1)
    if calm(c):
        if loop:
            return []                                 # no comets circling in a calm look
        count, tail = 1, 0
    if count is None:
        count = 2 if (m is not None and m.on("cinematic")) or path.length() > 6.5 else 1
    length = max(path.length(), 0.05)
    run = int(max(900, min(9000, length / speed * 1000)))
    period = run + (0 if loop else rest)
    # A tail is a comet: each bead smaller and fainter than the one ahead and half-covered by it, so the eye reads
    # one tapering streak. Beads of nearly one size set a bead apart drew three separate dots - an ellipsis on the
    # line, or stations that lead nowhere (the 2.0 review).
    sizes = [size * 0.8 ** j for j in range(tail + 1)]
    behind = [0.0]
    for j in range(1, tail + 1):
        behind.append(behind[-1] + 0.55 * sizes[j - 1])
    fill, eff = dot_fill(c, color)
    out = []
    salt = len(c.elements)                       # packets on one slide rest for different times, so they drift apart
    for k in range(count):
        rest_k = int(rest * MISMATCH[(salt + k) % len(MISMATCH)])
        tk = _clear(path, (t0 + k / count) % 1.0, avoid, size / 2 + 0.1, loop) if avoid else (t0 + k / count) % 1.0
        for j in range(tail + 1):
            sz, back = sizes[j], behind[j] / length
            p = path.at((tk - back) % 1.0 if loop else max(0.0, tk - back))
            a = max(14, 74 - 24 * j)
            dot = c.shape("ellipse", p[0] - sz / 2, p[1] - sz / 2, sz, sz,
                          name=_tag(c, f"{name} {k + 1}" + (f" Trail {j}" if j else "")),
                          role="decor", overlap_ok=True, line_raw="<a:ln><a:noFill/></a:ln>",
                          fill_raw=fill if j == 0 else fx.radial([(color, 0, a), (color, 100, a * 0.55)]),
                          effects_raw=eff if j == 0 else "")
            dot.meta.update({"packet": True, "decor": "light"})
            out.append(dot)
            animate_packet(m, dot, path, delay=delay + int(period * k / count) + int(run * back), speed=speed,
                           rest=rest_k, trigger=trigger if not (k or j) else "with", loop=loop)
    return out


def _clear(path: Path, t: float, avoid, pad: float, loop: bool) -> float:
    """The nearest point of the run to t whose light (and its glow, `pad`) sits clear of every box in avoid; t itself
    when no point of the run is clear."""
    def ok(u):
        x, y = path.at(u % 1.0 if loop else u)
        return not any(x0 - pad < x < x1 + pad and y0 - pad < y < y1 + pad for x0, y0, x1, y1 in avoid)
    for d in range(100):
        for u in (t - d / 100, t + d / 100):
            if (loop or 0.06 <= u <= 0.94) and ok(u):
                return u % 1.0
    return t


def animate_packet(m, dot: Element, path: Path, *, delay: int = 0, speed: float = 2.4, rest: int = 700,
                   trigger: str = "with", loop: bool | None = None) -> None:
    """Send a packet drawn by packets(c, None, ...) on its way (for archetypes that add motion after drawing)."""
    if not alive(m):
        return
    loop = path.closed if loop is None else loop
    if _calm_m(m):
        speed, rest = speed * 0.6, rest * 3 + 1200   # unhurried: slower runs, long rests between them
    run = int(max(900, min(9000, max(path.length(), 0.05) / speed * 1000)))
    here = (dot.x + dot.w / 2, dot.y + dot.h / 2)
    m.add(dot, "appear", trigger, delay=delay, dur=1, level="subtle", ambient=True)
    m.add(dot, "travel", "with", delay=delay, dur=run, path=path.motion(here), repeat=-1, ambient=True, decel=False,
          fade_ends=not loop, rest_ms=0 if loop else rest, level="subtle")


def halo(c, m, el: Element, *, color: str | None = None, prst: str = "ellipse", pad: float = 0.07, delay: int = 0,
         period: int = 3200, adj: dict | None = None, width: float = 1.1) -> Element:
    """A ring of light just outside a node, behind it, that breathes for as long as the slide is up."""
    color = color or c.s["accent"]
    s = strength(c)
    if getattr(c, "strict", False):
        # Cato Official draws no light: the halo stays as an empty, invisible shape so callers keep their element
        h = c.shape(prst, el.x - pad, el.y - pad, el.w + 2 * pad, el.h + 2 * pad, name=f"{el.name} Halo", role="decor",
                    overlap_ok=True, adj=adj, fill_raw="<a:noFill/>", line_raw="<a:ln><a:noFill/></a:ln>", effects_raw="")
        h.container = el.container
        c.place_before(h, el)
        return h
    h = c.shape(prst, el.x - pad, el.y - pad, el.w + 2 * pad, el.h + 2 * pad, name=f"{el.name} Halo", role="decor",
                overlap_ok=True, adj=adj, fill_raw="<a:noFill/>",
                line_raw=f'<a:ln w="{int(width * 12700)}"><a:solidFill>{fx.tint(color, 60, 40, 70 if c.dark else 55)}</a:solidFill></a:ln>',
                effects_raw=fx.effects(fx.glow(color, (7 + 4 * s) if c.dark else 4, min(55, 40 * s) if c.dark else 22)))
    h.container = el.container
    h.meta["decor"] = "light"
    c.place_before(h, el)
    animate_halo(m, h, delay=delay, period=period)
    return h


MISMATCH = (1.0, 1.19, 0.87, 1.31, 0.93, 1.43, 1.07)   # loop-period factors: no two in step for long


def animate_halo(m, h: Element | None, *, delay: int = 0, period: int = 3200, trigger: str = "with") -> None:
    """Bring a halo in with its node (call right after the node's own entrance), then let it breathe.
    halo(c, None, ...) draws without animating, for archetypes that add the node's motion later."""
    if h is None or not alive(m):
        return
    m.add(h, "fade", trigger, delay=delay, dur=500, level="subtle", ambient=True)
    if _calm_m(m):
        return                                        # a calm look: the halo glows, it does not breathe
    # neighbouring halos breathe at mismatched periods (not multiples of each other), so the slide never pulses in
    # step - the Keynote bundle's idle loops run at 4.9, 6.2 and 7.3 s for the same reason
    period = int(period * MISMATCH[h.id % len(MISMATCH)])
    m.add(h, "breathe", "with", delay=delay + 500, dur=period, repeat=-1, ambient=True, scale_by=1.04, depth=0.65,
          level="subtle")


def comets(c, m, cx: float, cy: float, radii: list[float], *, name: str, delay: int = 0, spans=(150, 118, 168),
           width: float = 1.75) -> list[Element]:
    """Comet arcs (Keynote Neumorphic v1 #3, g8 idea 5): thin arcs whose stroke fades from nothing at the tail to a
    bright head, each on its own radius a touch off centre. They need no glow, so they survive any renderer. Each is
    one shape boxed on its own circle, so it turns about the hub; neighbours turn at mismatched periods and in
    opposite senses. A calm look keeps them still."""
    from .glyphs import Pen
    head_c = c.s["accent"] if c.dark else c.s["brand"]
    tail_c = "128461" if c.dark else "7BCF91"
    out = []
    for k, r in enumerate(radii):
        span = spans[k % len(spans)]
        a0 = 35 + 127 * k
        a1 = a0 + span
        ox, oy = cx + 0.025 * (k % 2 * 2 - 1), cy - 0.02 * k
        box = (ox - r, oy - r, ox + r, oy + r)
        arc = Pen().arc(ox, oy, r, a0, a1)
        hx, hy = ox + r * math.cos(math.radians(a1)), oy + r * math.sin(math.radians(a1))
        tx, ty = ox + r * math.cos(math.radians(a0)), oy + r * math.sin(math.radians(a0))
        hr = width / 72 * 1.6
        head = Pen().arc(hx, hy, hr, 0, 360).close()
        ang = math.degrees(math.atan2(hy - ty, hx - tx)) % 360
        ln = (f'<a:ln w="{int(width * 12700)}" cap="rnd"><a:gradFill flip="none" rotWithShape="1"><a:gsLst>'
              f'<a:gs pos="0">{fx.tint(tail_c, alpha=0)}</a:gs><a:gs pos="55000">{fx.tint(tail_c, alpha=45)}</a:gs>'
              f'<a:gs pos="100000">{fx.tint(head_c)}</a:gs></a:gsLst><a:lin ang="{int(ang * 60000)}" scaled="0"/>'
              f'</a:gradFill><a:round/></a:ln>')
        fill = fx.radial([(head_c, 0, None), (head_c, 100, 85)])
        el = c.custom_shape(box[0], box[1], 2 * r, 2 * r, arc.xml(box, fill=False) + head.xml(box), name=_tag(c, f"{name} {k + 1}"),
                            role="decor", fill_raw=fill, line_raw=ln)
        el.meta.update({"decor": "light"})
        out.append(el)
        if m is not None:
            m.add(el, "fade", "with", delay=delay + 220 * k, dur=900, level="subtle", ambient=True)
            if not _calm_m(m):
                period = int(16000 * MISMATCH[(k + 2) % len(MISMATCH)])
                m.add(el, "spin_slow", "with", delay=delay + 220 * k, dur=period, repeat=-1, ambient=True,
                      turn=360 if k % 2 == 0 else -360, level="subtle")
    return out


def sonar(c, m, ox: float, oy: float, *, name: str, facing: float = 180, r0: float = 0.45, step: float = 0.27,
          count: int = 12, delay: int = 0, seed: int = 0) -> list[Element]:
    """Sonar arcs (Neumorphic v1 PPT #9, g8 idea 6): broken concentric arcs radiating from one point - detection,
    visibility, a signal going out. Each arc spans 60-140 degrees around `facing` with an uneven gap, one hue, fading
    outward; in the show they appear outward 80 ms apart and a ripple runs out through them every seven seconds."""
    import random
    from .glyphs import Pen, stroke
    rnd = random.Random(seed or 11)
    col = c.s["accent"] if c.dark else c.s["brand"]
    out = []
    for k in range(count):
        r = r0 + step * k
        half = rnd.uniform(30, 70)
        mid = facing + rnd.uniform(-14, 14)
        alpha = 80 - 55 * k / max(1, count - 1)
        pen = Pen().arc(ox, oy, r, mid - half, mid + half)
        if rnd.random() < 0.55:                    # an uneven break in some arcs
            cut = rnd.uniform(mid - half * 0.4, mid + half * 0.4)
            pen = Pen().arc(ox, oy, r, mid - half, cut - 4)
            pen.cur = None
            pen.arc(ox, oy, r, cut + 4, mid + half)
        el = stroke(c, pen, name=f"{name} {k + 1}", color=col, width=1.4, alpha=alpha, role="decor")
        el.meta["decor"] = "light"
        out.append(el)
        if m is not None:
            m.add(el, "fade", "with", delay=delay + 80 * k, dur=500, level="subtle")
            if not _calm_m(m):
                m.add(el, "breathe", "with", delay=delay + 1500 + 80 * k, dur=7000, repeat=-1, ambient=True,
                      scale_by=1.0, depth=0.8, level="subtle")
    return out


def orbit(c, m, cx: float, cy: float, d: float, *, name: str, color: str | None = None, dash: str = "sysDot",
          alpha: float = 55, width: float = 1.0, period: int = 30000, turn: float = 360, delay: int = 0,
          dy: float | None = None) -> Element:
    """A dotted ring of light around a centre that turns slowly (and forever). None in a calm look."""
    if calm(c):
        return None
    color = color or c.s["accent"]
    hh = d if dy is None else dy
    ln, eff = neon_line(c, color, width, dash=dash, alpha=alpha)
    el = c.shape("ellipse", cx - d / 2, cy - hh / 2, d, hh, name=name, role="decor", overlap_ok=True,
                 fill_raw="<a:noFill/>", line_raw=ln, effects_raw=eff)
    el.meta["decor"] = "light"
    if alive(m):
        m.add(el, "fade", "with", delay=delay, dur=800, level="subtle", ambient=True)
        m.add(el, "spin_slow", "with", delay=delay, dur=period, repeat=-1, ambient=True, turn=turn, level="subtle")
    return el


def beam(c, m, x: float, y: float, w: float, h: float, *, name: str, color: str | None = None, delay: int = 0,
         run: int = 2600, rest: int = 1800, t0: float = 0.62) -> Element:
    """A soft vertical blade of light that sweeps across a bar, like a scanner reading it.
    beam(c, None, ...) draws it where it rests in static renders; animate_beam starts the sweep. None in a calm look."""
    if calm(c):
        return None
    color = color or c.s["accent"]
    bw = max(0.35, min(0.8, w * 0.08))
    a = 22 if c.dark else 16
    el = c.shape("rect", x + (w - bw) * t0, y, bw, h, name=_tag(c, name), role="decor", overlap_ok=True,
                 fill_raw=fx.linear([(color, 0, 0), (color, 50, a), (color, 100, 0)], 0), line_raw="<a:ln><a:noFill/></a:ln>")
    el.meta["decor"] = "light"
    animate_beam(m, el, x, w, delay=delay, run=run, rest=rest)
    return el


def animate_beam(m, el: Element | None, x: float, w: float, *, delay: int = 0, run: int = 2600, rest: int = 1800,
                 trigger: str = "with") -> None:
    if el is None or not alive(m):
        return
    cy = el.y + el.h / 2
    here = (el.x + el.w / 2, cy)
    sweep = Path.line((x + el.w / 2, cy), (x + w - el.w / 2, cy))
    m.add(el, "appear", trigger, delay=delay, dur=1, level="subtle", ambient=True)
    m.add(el, "travel", "with", delay=delay, dur=run, path=sweep.motion(here), repeat=-1, ambient=True, decel=False,
          fade_ends=True, rest_ms=rest, level="subtle")


def radar(c, m, cx: float, cy: float, d: float, *, name: str, color: str | None = None, period: int = 6500,
          delay: int = 0, sweep: float = 70) -> Element | None:
    """A sweep of light turning around a hub (dark surfaces only): the platform is always looking."""
    if not c.dark or calm(c):
        return None
    color = color or c.s["accent"]
    el = c.shape("pie", cx - d / 2, cy - d / 2, d, d, name=name, role="decor", overlap_ok=True,
                 adj={"adj1": int((360 - sweep) * 60000), "adj2": 0},
                 fill_raw=fx.linear([(color, 0, 0), (color, 50, 20 * strength(c)), (color, 100, 0)], 90),
                 line_raw="<a:ln><a:noFill/></a:ln>")                 # brightest along the leading edge
    el.meta["decor"] = "light"
    if alive(m):
        m.add(el, "fade", "with", delay=delay, dur=800, level="subtle", ambient=True)
        m.add(el, "spin_slow", "with", delay=delay, dur=period, repeat=-1, ambient=True, level="subtle")
    return el
