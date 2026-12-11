"""Plug-in kinds for four classic shapes (2.0): a pyramid, an iceberg, a bullseye and a fishbone, each in two layouts.

pyramid   tiers      a true pyramid of stacked bands narrowing to the apex, each labelled beside it on a short leader
          steps      a stepped ziggurat seen from the side, each tier a slab with its words on it, widest at the base
iceberg   berg       a waterline across the slide, a small lit faceted tip above it and a far larger mass below
          waterline  no drawn ice: a slim lit band of what is seen above a waterline, a deep band of cards beneath it
bullseye  rings      concentric rings at the left, the centre lit, each ring tied by a leader to its words at the right
          sectors    a half target rising from the foot of the slide, each ring's words set around its rim
fishbone  bones      the cause-and-effect diagram: a lit spine into the effect, causes branching above and below
          branches   causes as cards in two staggered rows, each on a slanted rib into a spine that ends in the effect

Every layout plans its geometry with one function (`_*_plan`): `fits` asks whether a plan exists, the layout draws it.
A kind's own layout holds anything inside the kind's limits (it steps its type down); a second layout asked for with
content it cannot hold hands the slide back to the kind's own.
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from ..glyphs import Pen, glyph, sector, stroke
from .base import CW, L, R, Ctx, Motion, clamp_items, diagram_headline, form, frame_motion, hand_back, kind, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
FLOOR = 6.3                         # diagrams end here (the source line is below)
MID = 13.333 / 2


# ================================================================== shared pieces
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _n_lines(text, role: str, pt: float, w: float) -> int:
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, 1.0)
    return 99 if m.broken_word else len(m.lines)


def _one_line(text, role: str, pt: float) -> float:
    return textfit.width_pt(plain(str(text)), role, pt) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _diagram_top(spec: dict) -> float:
    """Where a diagram may start under `diagram_headline`, known before the slide exists (a kicker is assumed)."""
    hl = plain(spec.get("headline") or "")
    one = textfit.fit(hl, "headline", CW * 72, 99 * 72, 30, 24, 1.0, max_lines=1) if hl else None
    return 1.58 if (one is None or (one.fits and len(one.lines) <= 1)) else 2.0


def _poly(pts: list, r: float = 0.05) -> Pen:
    """A closed polygon with softened corners (a plate cut by hand, not a preset)."""
    pen = Pen()
    n = len(pts)
    for i in range(n):
        a, b, d = pts[i - 1], pts[i], pts[(i + 1) % n]
        la = max(1e-6, math.dist(a, b))
        ld = max(1e-6, math.dist(d, b))
        rr = min(r, la / 2.2, ld / 2.2)
        p_in = (b[0] + (a[0] - b[0]) * rr / la, b[1] + (a[1] - b[1]) * rr / la)
        p_out = (b[0] + (d[0] - b[0]) * rr / ld, b[1] + (d[1] - b[1]) * rr / ld)
        pen.move(p_in) if i == 0 else pen.line(p_in)
        pen.cubic((p_in[0] + (b[0] - p_in[0]) * 0.56, p_in[1] + (b[1] - p_in[1]) * 0.56),
                  (p_out[0] + (b[0] - p_out[0]) * 0.56, p_out[1] + (b[1] - p_out[1]) * 0.56), p_out)
    return pen.close()


def _lum(hex_: str) -> float:
    ch = [int(hex_[k:k + 2], 16) / 255 for k in (0, 2, 4)]
    r, g, b = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _tones(c, n: int, hl: int | None = None) -> list:
    """(fill, ink) for n stacked parts: three greens of the palette from Cato Green down to Grass (never a rainbow),
    only those that stand off this surface, with at most one part lit."""
    from ...core import contrast
    steps = [g for g in ("128461", "006F53", "005543") if contrast(g, c.bg_hex) >= 1.45] or ["128461"]
    cols = [steps[min(len(steps) - 1, round(i * (len(steps) - 1) / max(1, n - 1)))] for i in range(n)]
    if hl is not None and 0 <= hl < n:
        if not c.dark:
            cols = [c.accent_text if col == c.s["brand"] else col for col in cols]
        else:
            cols = [c.s["brand"] if _lum(col) > 0.35 else col for col in cols]
        cols[hl] = _lit(c)
    return [(col, c.ink(col)) for col in cols]


def _plate(c, pen: Pen, *, name: str, color: str, lit: bool = False, fill_raw: str | None = None, lift: bool = True,
           bloom: float = 9):
    """A freeform plate with a shaded fill and a light-catching rim; the lit one glows (a bloom of its own green on
    white, where the surface accent is the brand green itself)."""
    eff = None
    if lit and not c.dark:
        eff = fx.effects(fx.glow(color, bloom, 38), fx.shadow("md", c.s["text"]))
    elif not lit and not lift:
        eff = ""
    return glyph(c, pen, name=name, color=color, cut=None, glow=lit, lift=lift, fill_raw=fill_raw,
                 line_raw=fx.rim_line(c.dark, 0.75), effects_raw=eff)


def _grad(stops: list, angle: float = 90) -> str:
    """A gradient from (position 0-100, tint xml) stops; tints keep every colour a palette colour."""
    gs = "".join(f'<a:gs pos="{int(p * 1000)}">{t}</a:gs>' for p, t in stops)
    return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
            f'<a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>')


def _two_face(col: str, pale: bool = False, depth: float = 0.5) -> str:
    """A band of a pyramid seen from the front: the left face in the light, the right face a shade deeper, the ridge
    between them a clean edge. Pale bands (on white, beside a lit one) are light tints of Cato Green itself, a little
    stronger toward the base (`depth` 0 at the apex, 1 at the base) - tints of the deep greens read as a grey sage
    and the tiers looked switched off (2.0 review)."""
    if pale:
        a = 24 + 16 * depth
        return _grad([(0, fx.tint(col, 100, 0, a)), (50, fx.tint(col, 100, 0, a + 6)), (50, fx.tint(col, 86, 0, a + 18)),
                      (100, fx.tint(col, 86, 0, a + 24))], 0)
    return _grad([(0, fx.tint(col, 92, 8)), (50, fx.tint(col, 100, 0)), (50, fx.tint(col, 80, 0)),
                  (100, fx.tint(col, 70, 0))], 0)


def _hairline(c, x: float, y: float, w: float, *, name: str, alpha: int = 60, color: str | None = None):
    """A rule that fades out at both ends (never a flat line)."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _vrule(c, x: float, y: float, length: float, *, name: str, color: str, alpha: int = 45, container=None):
    stops = [(color, 0, 0), (color, 22, alpha), (color, 78, alpha), (color, 100, 0)]
    return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True, container=container,
                   fill_raw=fx.linear(stops, 90), line_raw=NOLINE)


def _dot(c, x: float, y: float, d: float, *, name: str, color: str):
    """A small bead where a leader leaves its shape."""
    return c.shape("ellipse", x - d / 2, y - d / 2, d, d, name=name, role="decor", overlap_ok=True, fill=color,
                   line_raw=NOLINE)


def _entries(raw) -> list[dict]:
    """Items as {title, text, highlight}: a string is a title alone."""
    out = []
    for it in raw or []:
        if isinstance(it, str):
            it = {"title": it}
        if not isinstance(it, dict):
            continue
        t = str(it.get("title") or it.get("label") or it.get("name") or "").strip()
        if not t:
            continue
        out.append({"title": t, "text": str(it.get("text") or it.get("detail") or "").strip(),
                    "highlight": bool(it.get("highlight")), "raw": it})
    return out


def _edge_x(pts: list, y: float, side: int = 1) -> float | None:
    """Where a level line at y crosses a closed polygon: its rightmost (side 1) or leftmost (-1) crossing."""
    xs = []
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        if y0 != y1 and (y0 - y) * (y1 - y) <= 0:
            xs.append(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
    if not xs:
        return None
    return max(xs) if side > 0 else min(xs)


def _block(c, x: float, y: float, w: float, title: str, text: str, *, name: str, t_pt: float, x_pt: float, th: float,
           xh: float, t_role: str = "headline", t_color: str | None = None, x_color: str | None = None,
           align: str = "l", container=None, gap: float = 0.06, balance: bool = True):
    """A title with its words under it, at planned sizes: (title, text or None)."""
    on = {"container": container} if container is not None else {}
    t = c.text(x, y, w, th + 0.04, title, name=f"{name} Title", size=t_pt, min_size=t_pt, font_role=t_role,
               color=t_color or c.s["text"], max_lines=2, line_spacing=1.0 if t_role == "headline" else 1.05, align=align,
               balance=balance, **on)
    x_el = None
    if text:
        x_el = c.text(x, y + th + gap, w, xh + 0.04, text, name=f"{name} Text", size=x_pt, min_size=x_pt,
                      color=x_color or c.s["text_secondary"], max_lines=4, line_spacing=1.15, align=align,
                      balance=balance, **on)
    return t, x_el


def _measure(items: list[dict], w: float, t_pt: float, x_pt: float, t_role: str = "headline", t_lines: int = 2,
             x_lines: int = 3, gap: float = 0.06):
    """(title heights, text heights, block heights) at these sizes in width w, or None when a title or a text runs
    past its lines."""
    ths, xhs = [], []
    for it in items:
        if _n_lines(it["title"], t_role, t_pt, w) > t_lines:
            return None
        if it["text"] and _n_lines(it["text"], "body", x_pt, w) > x_lines:
            return None
        ths.append(_h(it["title"], t_role, t_pt, w, 1.0 if t_role == "headline" else 1.05))
        xhs.append(_h(it["text"], "body", x_pt, w, 1.15) if it["text"] else 0.0)
    return ths, xhs, [t + ((gap + x) if x else 0.0) for t, x in zip(ths, xhs)]


SIZES = ((26, 18), (24, 17), (22, 16), (20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12),
         (13, 11.5), (12, 11), (11.5, 10.5))


# ================================================================== pyramid: tiers (the kind's own layout)
def _tiers(spec: dict) -> list[dict]:
    return _entries(spec.get("tiers"))


def _pyramid_plan(spec: dict, tiers: list[dict] | None = None, strict: bool = True):
    tiers = _tiers(spec) if tiers is None else tiers
    n = len(tiers)
    if not tiers or (strict and not 3 <= n <= 5):
        return None
    top = _diagram_top(spec) + 0.12
    y_a, y_b = top, FLOOR
    H = y_b - y_a
    W = min(5.7, H * 1.32)
    cut = 0.07
    hb = (H - cut * (n - 1)) / n
    cx = L + W / 2
    half = lambda y: (y - y_a) / H * W / 2  # noqa: E731
    mids = [y_a + i * (hb + cut) + hb / 2 for i in range(n)]
    lead = 0.55
    xl = [cx + half(mids[i]) + lead for i in range(n)]
    w_lab = min(6.4, R - xl[-1])
    room = hb + cut - 0.12
    got = None
    for t_pt, x_pt in SIZES:
        if t_pt > 15 + hb * 8:
            continue                              # five thin bands keep their words in proportion
        got = _measure(tiers, w_lab, t_pt, x_pt, t_lines=1)
        if got and max(got[2]) <= room:
            break
        got = None
    if got is None:
        if strict:
            return None
        t_pt, x_pt = SIZES[-1]
        got = _measure(tiers, w_lab, t_pt, x_pt, t_lines=9, x_lines=9)
    ths, xhs, blocks = got
    return {"tiers": tiers, "n": n, "top": top, "y_a": y_a, "y_b": y_b, "H": H, "W": W, "cut": cut, "hb": hb, "cx": cx,
            "mids": mids, "xl": xl, "w_lab": w_lab, "t_pt": t_pt, "x_pt": x_pt, "ths": ths, "xhs": xhs, "blocks": blocks}


@kind("pyramid", group="diagram",
      purpose="Show what rests on what: a few tiers that narrow from a broad base to the one thing at the top.",
      use_when="A hierarchy of needs, priorities or capabilities where each layer depends on the one beneath it. "
               "3-5 tiers, apex first; one may be lit.",
      required=["headline", "tiers"], optional=["kicker", "source"],
      limits={"tiers": [3, 5], "title_words": 5, "text_words": 16},
      motion="The bands arrive from the apex down, each with its leader and words; then light climbs the pyramid's "
             "lit edge to the apex and keeps climbing.",
      original="tiers", signature={"tiers"}, aliases=("triangle", "maslow"))
def pyramid(spec: dict, ctx: Ctx):
    """A true pyramid of stacked bands narrowing to the apex, each band labelled beside it on a short leader and one
    `highlight` tier lit. For what rests on what: the base everything stands on and the one thing at the top."""
    rec = ctx.deck.add("pyramid", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    tiers = clamp_items(_tiers(spec), 3, 5, ctx, "pyramid.tiers")
    p = _pyramid_plan(spec, tiers, strict=False)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    n, y_a, y_b, H, W, cut, hb, cx = (p[k] for k in ("n", "y_a", "y_b", "H", "W", "cut", "hb", "cx"))
    half = lambda y: (y - y_a) / H * W / 2  # noqa: E731
    hl = next((i for i, t in enumerate(tiers) if t["highlight"]), None)
    tones = _tones(c, n, hl)
    ground = _hairline(c, cx - W / 2 - 0.3, y_b + 0.05, W + 0.6, name="Pyramid Ground")
    made = []
    for i, t in enumerate(tiers):
        y0 = y_a + i * (hb + cut)
        y1 = y0 + hb
        h0, h1 = half(y0), half(y1)
        pts = [(cx, y0), (cx + h1, y1), (cx - h1, y1)] if i == 0 else [(cx - h0, y0), (cx + h0, y0), (cx + h1, y1), (cx - h1, y1)]
        col = tones[i][0]
        lit = i == hl
        pale = hl is not None and not lit and not c.dark      # on white the lit tier stands out against pale ones
        band = _plate(c, _poly(pts, 0.04), name=f"Tier {i + 1} Band", color=c.s["brand"] if pale else col, lit=lit,
                      fill_raw=_two_face(c.s["brand"] if pale else col, pale=pale, depth=i / max(1, n - 1)))
        ym, bh = p["mids"][i], p["blocks"][i]
        by = ym - bh / 2
        title, text = _block(c, p["xl"][i], by, p["w_lab"], t["title"], t["text"], name=f"Tier {i + 1}", t_pt=p["t_pt"],
                             x_pt=p["x_pt"], th=p["ths"][i], xh=p["xhs"][i], t_color=c.accent_text if lit else None,
                             balance=False)
        # the leader meets the title's first line, from the band's own edge at that height
        yt = by + p["t_pt"] * 1.2 / 72 / 2
        ex = cx + half(min(max(yt, y0 + 0.08), y1 - 0.04)) + 0.06
        lead = living.link(c, living.Path.line((ex, yt), (p["xl"][i] - 0.12, yt)), name=f"Tier {i + 1} Leader",
                           color=_lit(c) if lit else c.s["text_muted"], width=1.4 if lit else 1.0, lit=lit)
        bead = _dot(c, ex, yt, 0.09, name=f"Tier {i + 1} Bead", color=_lit(c) if lit else c.s["text_secondary"])
        made.append((band, lead, bead, title, text))
    # the lit edge: light climbs the left slope to the apex
    nx, ny = -H, -W / 2
    k = 0.07 / math.hypot(nx, ny)
    a, b = (cx - W / 2 + nx * k, y_b + ny * k), (cx + nx * k, y_a + ny * k + 0.02)
    path = living.Path.line(a, b)
    edge = living.link(c, path, name="Pyramid Edge", width=1.6)
    m.add(ground, "fade", "after", dur=400)
    for i, (band, lead, bead, title, text) in enumerate(made):
        trig = "after" if i == 0 else m.step
        m.add(band, "zoom_fade", trig, dur=520, scale_from=0.9, level="subtle")
        m.add(bead, "fade", "with", delay=220, dur=250)
        m.add(lead, "wipe", "with", direction="left", delay=240, dur=320)
        m.add(title, "fade", "with", delay=320, dur=400, level="subtle")
        m.add(text, "fade", "with", delay=400, dur=420, level="subtle")
    m.add(edge, "wipe", "after", direction="bottom", dur=700)
    living.packets(c, m, path, name="Pyramid Light", size=0.12, tail=2, speed=1.6, rest=1200, t0=0.46)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== pyramid: steps
STEP_SIZES = ((22, 16), (20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12))


def _steps_plan(spec: dict):
    tiers = _tiers(spec)
    n = len(tiers)
    if not 3 <= n <= 5:
        return None
    top = _diagram_top(spec) + 0.2
    g = 0.07
    sh = min(1.32, (FLOOR - top - g * (n - 1)) / n)
    pad = 0.34
    for t_pt, x_pt in STEP_SIZES:
        if t_pt > 12 + sh * 8:
            continue
        for f in (0.36, 0.42, 0.48, 0.55):
            w_min = CW * f
            ws = [w_min + (CW - w_min) * i / (n - 1) for i in range(n)]
            ths, xhs, ok = [], [], True
            for i, t in enumerate(tiers):
                iw = ws[i] - 2 * pad
                if _n_lines(t["title"], "headline", t_pt, iw) > 1 or (t["text"] and _n_lines(t["text"], "body", x_pt, iw) > 2):
                    ok = False
                    break
                ths.append(_h(t["title"], "headline", t_pt, iw, 1.0))
                xhs.append(_h(t["text"], "body", x_pt, iw, 1.15) if t["text"] else 0.0)
                if ths[-1] + ((0.05 + xhs[-1]) if xhs[-1] else 0.0) > sh - 0.22:
                    ok = False
                    break
            if ok:
                return {"tiers": tiers, "n": n, "top": top, "g": g, "sh": sh, "pad": pad, "ws": ws, "t_pt": t_pt,
                        "x_pt": x_pt, "ths": ths, "xhs": xhs}
    return None


@form("pyramid", "steps", original="tiers", fits=lambda s: _steps_plan(s) is not None)
def pyramid_steps(spec: dict, ctx: Ctx):
    """A stepped ziggurat seen from the side, each tier a slab with its words on it, widest at the base, with light
    climbing the steps to the summit. For tiers whose words are short enough to sit on the slabs."""
    p = _steps_plan(spec)
    if p is None:
        return hand_back("pyramid", spec, ctx, "pyramid 'steps' holds 3-5 tiers with a one-line title and up to two "
                         "lines of words that fit the top slab; drawn as the pyramid")
    rec = ctx.deck.add("pyramid", "Title Only")
    rec.meta["variant"] = "steps"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    tiers, n, g, sh, pad, ws = (p[k] for k in ("tiers", "n", "g", "sh", "pad", "ws"))
    hl = next((i for i, t in enumerate(tiers) if t["highlight"]), None)
    tones = _tones(c, n, hl)
    total = n * sh + (n - 1) * g
    y0 = FLOOR - total
    made, ys, xs = [], [], []
    for i, t in enumerate(tiers):
        y = y0 + i * (sh + g)
        x = MID - ws[i] / 2
        ys.append(y)
        xs.append(x)
        col, ink = tones[i]
        lit = i == hl
        slab = _plate(c, _poly([(x, y), (x + ws[i], y), (x + ws[i], y + sh), (x, y + sh)], c.radius(0.1)),
                      name=f"Tier {i + 1} Slab", color=col, lit=lit)
        if lit:
            glow = living.halo(c, None, slab, prst="roundRect", pad=0.06,
                               adj={"adj": int(min(50000, (c.radius(0.1) + 0.06) / (sh + 0.12) * 100000))})
        th, xh = p["ths"][i], p["xhs"][i]
        blk = th + ((0.05 + xh) if xh else 0.0)
        title, text = _block(c, x + pad, y + (sh - blk) / 2, ws[i] - 2 * pad, t["title"], t["text"], name=f"Tier {i + 1}",
                             t_pt=p["t_pt"], x_pt=p["x_pt"], th=th, xh=xh, t_color=ink, x_color=ink, align="ctr",
                             container=slab.id, gap=0.05)
        made.append((slab, title, text))
    # the light's road: up the risers and along the treads of the left side, to the middle of the summit
    o = 0.045
    pts = [(xs[-1] - o, FLOOR)]
    for i in range(n - 1, -1, -1):
        pts.append((xs[i] - o, ys[i] - o))
        if i:
            pts.append((xs[i - 1] - o, ys[i] - o))
    road = living.fillet(pts, 0.06)
    edge = living.link(c, road, name="Steps Edge", width=1.5, reach=4)
    for i, (slab, title, text) in enumerate(made):
        trig = "after" if i == 0 else m.step
        m.add(slab, "float_up", trig, dur=520, offset=0.03, level="subtle")
        if i == hl:
            living.animate_halo(m, glow, delay=300, period=3200)
        m.add(title, "fade", "with", delay=200, dur=400, level="subtle")
        m.add(text, "fade", "with", delay=280, dur=420, level="subtle")
    m.add(edge, "wipe", "after", direction="bottom", dur=800)
    living.packets(c, m, road, name="Steps Light", size=0.12, tail=2, speed=1.8, rest=1200, t0=0.55)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== iceberg: berg (the kind's own layout)
# The ice in unit coordinates of its box (x across, y down): the mass under the waterline and the tip above it, each cut
# into facets that take one of six shades (0 the lightest), lit from the upper left. Every facet is one editable
# freeform; the cuts between them are drawn in the surface colour, as the infographic bundles cut their pieces.
BERG = {"A": (0.30, 0.0), "B": (0.72, 0.0), "C": (0.93, 0.2), "D": (1.0, 0.48), "E": (0.85, 0.78), "F": (0.56, 1.0),
        "G": (0.28, 0.92), "H": (0.06, 0.68), "I": (0.0, 0.36), "J": (0.12, 0.12), "P": (0.53, 0.3), "Q": (0.45, 0.66)}
BERG_OUT = "ABCDEFGHIJ"
BERG_FACETS = (("ABP", 1), ("BCDP", 3), ("PDEQ", 4), ("QEF", 5), ("QFG", 4), ("HQG", 3), ("IPQH", 2), ("JAPI", 0))
TIP = {"a": (0.0, 1.0), "k": (0.14, 0.44), "p": (0.42, 0.0), "s": (0.66, 0.3), "t": (0.86, 0.55), "b": (1.0, 1.0),
       "m": (0.5, 0.64)}
TIP_OUT = "akpstb"
TIP_FACETS = (("kpm", 0), ("akm", 1), ("psm", 2), ("amb", 2), ("stbm", 3))
SHADES = ((80, 20), (100, 0), (90, 0), (78, 0), (66, 0), (56, 0))


def _ice(spec: dict):
    return _entries(spec.get("above")), _entries(spec.get("below"))


def _berg_plan(spec: dict, above=None, below=None, strict: bool = True):
    a0, b0 = _ice(spec)
    above, below = (a0 if above is None else above), (b0 if below is None else below)
    na, nb = len(above), len(below)
    if not above or not below or (strict and not (1 <= na <= 3 and 2 <= nb <= 5)):
        return None
    top = _diagram_top(spec) + 0.12
    W = 5.0
    xb = L + 0.05
    x_col = xb + W + 0.8
    w_col = R - x_col
    gap_a = 0.4
    cw_a = (w_col - gap_a * (na - 1)) / na
    got = None
    # the hidden things: a title over its words while there is depth for it at 16pt or more, else each title with its
    # words beside it
    for t_pt, x_pt, inline in [(t, x, False) for t, x in SIZES if 16 <= t <= 20] + [(t, x, True) for t, x in SIZES if t <= 20]:
        ga = _measure(above, cw_a, t_pt, x_pt, t_role="body_semibold", t_lines=1, x_lines=3)
        if not ga:
            continue
        row = max(ga[2])
        air = max(1.3, row + 0.5)
        y_w = top + air
        depth = FLOOR - y_w
        if depth < 2.5:
            continue
        if not inline:
            gb = _measure(below, w_col, t_pt, x_pt, t_role="body_semibold", t_lines=1, x_lines=2)
            if gb and sum(gb[2]) + 0.2 * (nb - 1) + 0.3 <= depth:
                got = (t_pt, x_pt, ga, gb, row, air, y_w, 0.0)
                break
            continue
        tw = max(_one_line(it["title"], "body_semibold", t_pt) for it in below) + 0.3
        if tw > w_col * 0.42:
            continue
        gx = _measure([{"title": it["text"] or "-", "text": ""} for it in below], w_col - tw, x_pt, x_pt, t_role="body",
                      t_lines=2)
        if not gx:
            continue
        ths = [t_pt * 1.2 / 72] * nb
        xhs = [gx[0][j] if it["text"] else 0.0 for j, it in enumerate(below)]
        gb = (ths, xhs, [max(a, b) for a, b in zip(ths, xhs)])
        if sum(gb[2]) + 0.2 * (nb - 1) + 0.3 <= depth:
            got = (t_pt, x_pt, ga, gb, row, air, y_w, tw)
            break
    if got is None:
        if strict:
            return None
        t_pt, x_pt = SIZES[-1]
        ga = _measure(above, cw_a, t_pt, x_pt, t_role="body_semibold", t_lines=9, x_lines=9)
        gb = _measure(below, w_col, t_pt, x_pt, t_role="body_semibold", t_lines=9, x_lines=9)
        row = max(ga[2])
        air = max(1.3, row + 0.5)
        got = (t_pt, x_pt, ga, gb, row, air, top + air, 0.0)
    t_pt, x_pt, ga, gb, row, air, y_w, tw = got
    return {"above": above, "below": below, "na": na, "nb": nb, "top": top, "W": W, "xb": xb, "x_col": x_col,
            "w_col": w_col, "gap_a": gap_a, "cw_a": cw_a, "t_pt": t_pt, "x_pt": x_pt, "ga": ga, "gb": gb, "row": row,
            "air": air, "y_w": y_w, "tip_h": min(1.75, air - 0.1), "tw": tw}


@kind("iceberg", group="diagram",
      purpose="Show that what everyone sees is the small part: a few visible things above a waterline, the larger "
              "hidden ones under it.",
      use_when="Hidden costs, hidden risk or hidden work: the licence bill everyone knows about and the effort nobody "
               "counts. 1-3 things above the surface, 2-5 below.",
      required=["headline", "above", "below"], optional=["kicker", "source"],
      limits={"above": [1, 3], "below": [2, 5], "title_words": 5, "text_words": 12},
      motion="The waterline draws across with light running along it; the lit tip rises with what everyone sees, then "
             "the mass below is revealed and each hidden thing arrives on its leader, deepest last.",
      original="berg", signature={"above", "below"}, aliases=("hidden_costs", "tip_of_the_iceberg"))
def iceberg(spec: dict, ctx: Ctx):
    """A waterline across the slide, a small lit faceted tip above it and a far larger mass below, each hidden thing
    tied to the mass by a leader at its own depth. For hidden costs, risk or effort that the visible part does not show."""
    rec = ctx.deck.add("iceberg", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    a0, b0 = _ice(spec)
    above = clamp_items(a0, 1, 3, ctx, "iceberg.above")
    below = clamp_items(b0, 2, 5, ctx, "iceberg.below")
    p = _berg_plan(spec, above, below, strict=False)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    W, xb, x_col, w_col, y_w, tip_h = (p[k] for k in ("W", "xb", "x_col", "w_col", "y_w", "tip_h"))
    t_pt, x_pt = p["t_pt"], p["x_pt"]
    H = FLOOR - y_w
    lit = _lit(c)
    tip_x0, tip_w = xb + BERG["A"][0] * W, (BERG["B"][0] - BERG["A"][0]) * W
    sub = {k: (xb + u * W, y_w + v * H) for k, (u, v) in BERG.items()}
    tip = {k: (tip_x0 + u * tip_w, y_w - tip_h + v * tip_h) for k, (u, v) in TIP.items()}
    # the water: a wash that deepens under the line and fades out before the footer
    wash = c.shape("rect", 0.0, y_w, 13.333, 6.5 - y_w, name="Water", role="decor", overlap_ok=True, line_raw=NOLINE,
                   fill_raw=fx.linear([(c.s["brand"], 0, 18 if c.dark else 11), (c.s["brand"], 100, 0)], 90))
    water = living.Path.line((L, y_w), (R, y_w))
    line = living.link(c, water, name="Waterline", width=1.5)
    m.add(wash, "fade", "after", dur=500)
    m.add(line, "wipe", "with", direction="left", dur=800, level="subtle")
    tip_box = (tip_x0 - 0.1, y_w - 0.25, tip_x0 + tip_w + 0.1, y_w + 0.25)
    living.packets(c, m, water, name="Surface Light", size=0.11, tail=2, speed=2.2, rest=900, t0=0.72,
                   avoid=[tip_box, (x_col - 0.3, y_w - 0.3, R, y_w + 0.3)])
    # the tip, lit
    tips = []
    for keys, shade in TIP_FACETS:
        mod, off = SHADES[shade]
        pen = Pen().poly([tip[k] for k in keys])
        tips.append(glyph(c, pen, name=f"Tip Facet {len(tips) + 1}", color=lit, cut=1.25, glow=True,
                          fill_raw=_grad([(0, fx.tint(lit, mod, off)), (100, fx.tint(lit, mod * 0.92, off * 0.6))])))
    # the mass under the water: shades of Cato Green that fade with depth
    base = c.s["brand"] if c.s["brand"] != c.s["accent"] or not c.dark else "128461"
    depth_a = lambda y: (92 - 52 * (y - y_w) / H) if c.dark else (66 - 40 * (y - y_w) / H)  # noqa: E731
    mass = []
    for keys, shade in BERG_FACETS:
        mod, off = SHADES[shade] if c.dark else (100 - 7 * shade, 0)
        pts = [sub[k] for k in keys]
        y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
        mass.append(glyph(c, Pen().poly(pts), name=f"Mass Facet {len(mass) + 1}", color=base, cut=1.25, lift=False,
                          effects_raw="", fill_raw=_grad([(0, fx.tint(base, mod, off, depth_a(y0))),
                                                          (100, fx.tint(base, mod * 0.9, off * 0.5, depth_a(y1)))])))
    for i, el in enumerate(tips):
        m.add(el, "float_up", "after" if i == 0 else "with", delay=i * 70, dur=520, offset=0.04, level="subtle")
    # what everyone sees: a row beside the tip, on one leader from it
    ga, row = p["ga"], p["row"]
    ry = p["top"] + max(0.0, (y_w - 0.3 - p["top"] - row) / 2)
    yt = ry + t_pt * 1.2 / 72 / 2
    tip_pts = [tip[k] for k in TIP_OUT]
    ex = (_edge_x(tip_pts, min(max(yt, tip["p"][1] + 0.05), y_w - 0.05), 1) or tip["p"][0]) + 0.07
    a_lead = living.link(c, living.Path.line((ex, yt), (x_col - 0.14, yt)), name="Above Leader", color=lit, width=1.3)
    a_bead = _dot(c, ex, yt, 0.09, name="Above Bead", color=lit)
    m.add(a_bead, "fade", "after", dur=250)
    m.add(a_lead, "wipe", "with", direction="left", delay=80, dur=420)
    for j, it in enumerate(p["above"]):
        x = x_col + j * (p["cw_a"] + p["gap_a"])
        rule = _vrule(c, x - p["gap_a"] / 2, ry - 0.04, row + 0.08, name=f"Above {j + 1} Rule", color=c.s["text_muted"]) if j else None
        t, tx = _block(c, x, ry, p["cw_a"], it["title"], it["text"], name=f"Above {j + 1}", t_pt=t_pt, x_pt=x_pt,
                       th=ga[0][j], xh=ga[1][j], t_role="body_semibold", balance=False)
        m.add(rule, "fade", "with", delay=200 + j * 120, dur=300)
        m.add(t, "fade", "with", delay=240 + j * 120, dur=400, level="subtle")
        m.add(tx, "fade", "with", delay=320 + j * 120, dur=400, level="subtle")
    for i, el in enumerate(mass):
        m.add(el, "wipe", "after" if i == 0 else "with", direction="top", delay=i * 60, dur=700, level="subtle")
    # what lies beneath: a column in the water, each tied to the mass at its own depth
    gb = p["gb"]
    nb = len(p["below"])
    span = FLOOR - (y_w + 0.3)
    free = span - sum(gb[2])
    gap = min(1.15, free / (nb - 1)) if nb > 1 else 0.0
    y = y_w + 0.3 + max(0.0, (free - gap * (nb - 1)) * 0.45)
    out = [sub[k] for k in BERG_OUT]
    for j, it in enumerate(p["below"]):
        yt = y + t_pt * 1.2 / 72 / 2
        edge = _edge_x(out, min(yt, FLOOR - 0.1), 1)
        ex = (edge if edge is not None else xb + W * 0.6) + 0.07
        lead = living.link(c, living.Path.line((ex, yt), (x_col - 0.14, yt)), name=f"Below {j + 1} Leader",
                           color=c.s["text_muted"], width=1.0, lit=False)
        bead = _dot(c, ex, yt, 0.09, name=f"Below {j + 1} Bead", color=c.s["text_secondary"])
        if p["tw"]:
            tw = p["tw"]
            t = c.text(x_col, y, tw, gb[0][j] + 0.04, it["title"], name=f"Below {j + 1} Title", size=t_pt, min_size=t_pt,
                       font_role="body_semibold", max_lines=1, line_spacing=1.0, balance=False)
            dy = (t_pt - x_pt) * 1.2 / 72 / 2
            tx = c.text(x_col + tw, y + dy, w_col - tw, gb[1][j] + 0.04, it["text"], name=f"Below {j + 1} Text",
                        size=x_pt, min_size=x_pt, color=c.s["text_secondary"], max_lines=2, balance=False) \
                if it["text"] else None
        else:
            t, tx = _block(c, x_col, y, w_col, it["title"], it["text"], name=f"Below {j + 1}", t_pt=t_pt, x_pt=x_pt,
                           th=gb[0][j], xh=gb[1][j], t_role="body_semibold", balance=False)
        m.add(bead, "fade", "after" if j == 0 else m.step, dur=250)
        m.add(lead, "wipe", "with", direction="left", delay=60, dur=380)
        m.add(t, "fade", "with", delay=220, dur=400, level="subtle")
        m.add(tx, "fade", "with", delay=300, dur=420, level="subtle")
        y += gb[2][j] + gap
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== iceberg: waterline
def _waterline_plan(spec: dict):
    above, below = _ice(spec)
    na, nb = len(above), len(below)
    if not (1 <= na <= 3 and 2 <= nb <= 5):
        return None
    top = _diagram_top(spec) + 0.15
    pad, gap_a = 0.34, 0.6
    cw_a = (CW - 2 * pad - gap_a * (na - 1)) / na
    inset, gap_b, cpad = 0.22, 0.18, 0.2
    cw_b = (CW - 2 * inset - gap_b * (nb - 1)) / nb
    for t_pt, x_pt in SIZES:
        if t_pt > 24:
            continue
        ga = _measure(above, cw_a, t_pt, x_pt, t_role="body_semibold", t_lines=1, x_lines=2)
        gb = _measure(below, cw_b - 2 * cpad, t_pt, x_pt, t_role="body_semibold", t_lines=1, x_lines=4)
        if not ga or not gb:
            continue
        band_h = max(ga[2]) + 0.56
        th_b, xh_b = max(gb[0]), max(gb[1])
        card_h = 2 * cpad + th_b + ((0.08 + xh_b) if xh_b else 0.0)
        deep_h = card_h + 2 * inset
        total = band_h + 0.62 + deep_h
        if total <= FLOOR - top:
            # spare height: the bands breathe a little, a title-only card grows, the rest is deep water below the cards
            extra = FLOOR - top - total
            grow_b = min(0.3, extra * 0.2)
            grow_c = 0.0 if xh_b else min(0.35, extra * 0.2)
            band_h += grow_b
            card_h += grow_c
            deep_h += grow_c + min(1.2, max(0.0, extra - grow_b - grow_c) * 0.7)
            total = band_h + 0.62 + deep_h
            return {"above": above, "below": below, "na": na, "nb": nb, "top": top, "pad": pad, "gap_a": gap_a,
                    "cw_a": cw_a, "inset": inset, "gap_b": gap_b, "cpad": cpad, "cw_b": cw_b, "t_pt": t_pt, "x_pt": x_pt,
                    "ga": ga, "gb": gb, "band_h": band_h, "th_b": th_b, "card_h": card_h, "deep_h": deep_h,
                    "total": total}
    return None


@form("iceberg", "waterline", original="berg", fits=lambda s: _waterline_plan(s) is not None)
def iceberg_waterline(spec: dict, ctx: Ctx):
    """No drawn ice: what everyone sees on a slim lit band, a waterline with light running along it, and a deep band
    beneath holding a card for each thing under the surface. For hidden costs told in words more than in pictures."""
    from .signature import feature_panel
    p = _waterline_plan(spec)
    if p is None:
        return hand_back("iceberg", spec, ctx, "iceberg 'waterline' holds 1-3 short things above and 2-5 below; "
                         "drawn as the berg")
    rec = ctx.deck.add("iceberg", "Title Only")
    rec.meta["variant"] = "waterline"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    top, total, band_h, deep_h = p["top"], p["total"], p["band_h"], p["deep_h"]
    t_pt, x_pt = p["t_pt"], p["x_pt"]
    y0 = top + (FLOOR - top - total) * 0.4
    band = feature_panel(c, L, y0, CW, band_h, name="Surface Band")
    ga = p["ga"]
    tops = []
    for j, it in enumerate(p["above"]):
        x = L + p["pad"] + j * (p["cw_a"] + p["gap_a"])
        rule = _vrule(c, x - p["gap_a"] / 2, y0 + 0.2, band_h - 0.4, name=f"Above {j + 1} Rule", color="FFFFFF",
                      alpha=40, container=band.id) if j else None
        t, tx = _block(c, x, y0 + (band_h - ga[2][j]) / 2, p["cw_a"], it["title"], it["text"], name=f"Above {j + 1}",
                       t_pt=t_pt, x_pt=x_pt, th=ga[0][j], xh=ga[1][j], t_role="body_semibold", t_color="FFFFFF",
                       x_color="FFFFFF", container=band.id, balance=False)
        tops.append((rule, t, tx))
    y_w = y0 + band_h + 0.31
    water = living.Path.line((L, y_w), (R, y_w))
    line = living.link(c, water, name="Waterline", width=1.5)
    yd = y_w + 0.31
    deep = c.shape("roundRect", L, yd, CW, deep_h, name="Deep Band", role="decor", overlap_ok=True, line_raw=NOLINE,
                   adj={"adj": int(min(50000, c.radius() / deep_h * 100000))},
                   fill_raw=fx.linear([(c.s["brand"], 0, 10 if c.dark else 7), (c.s["brand"], 100, 30 if c.dark else 26)], 90))
    gb = p["gb"]
    cards = []
    for j, it in enumerate(p["below"]):
        x = L + p["inset"] + j * (p["cw_b"] + p["gap_b"])
        y = yd + (deep_h - p["card_h"]) * 0.42
        card = c.panel(x, y, p["cw_b"], p["card_h"], name=f"Below {j + 1} Card")
        cp = p["cpad"]
        ty = y + cp if any(b_["text"] for b_ in p["below"]) else y + (p["card_h"] - p["th_b"]) / 2
        t = c.text(x + cp, ty, p["cw_b"] - 2 * cp, p["th_b"] + 0.04, it["title"], name=f"Below {j + 1} Title",
                   size=t_pt, min_size=t_pt, font_role="body_semibold", max_lines=2, line_spacing=1.05,
                   container=card.id, balance=False)
        tx = c.text(x + cp, y + cp + p["th_b"] + 0.08, p["cw_b"] - 2 * cp, gb[1][j] + 0.04, it["text"],
                    name=f"Below {j + 1} Text", size=x_pt, min_size=x_pt, color=c.s["text"], max_lines=4,
                    container=card.id, balance=False) if it["text"] else None
        cards.append((card, t, tx))
    m.add(band, "wipe", "after", direction="left", dur=650, level="subtle")
    for j, (rule, t, tx) in enumerate(tops):
        m.add(rule, "fade", "with", delay=300 + j * 120, dur=300)
        m.add(t, "fade", "with", delay=320 + j * 120, dur=400, level="subtle")
        m.add(tx, "fade", "with", delay=400 + j * 120, dur=400, level="subtle")
    m.add(line, "wipe", "after", direction="left", dur=700, level="subtle")
    living.packets(c, m, water, name="Surface Light", size=0.11, tail=2, speed=2.4, rest=900, t0=0.38)
    m.add(deep, "wipe", "with", direction="top", delay=200, dur=700)
    for j, (card, t, tx) in enumerate(cards):
        trig = "after" if j == 0 else ("with" if ctx.trigger != "click" else m.step)
        dl = j * 140 if trig == "with" else 0
        m.add(card, "float_up", trig, delay=dl, dur=520, offset=0.03, level="subtle")
        m.add(t, "fade", "with", delay=dl + 160, dur=380, level="subtle")
        m.add(tx, "fade", "with", delay=dl + 240, dur=400, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== bullseye: rings (the kind's own layout)
def _rings(spec: dict) -> list[dict]:
    return _entries(spec.get("rings"))


def _ring_tones(c, n: int) -> list:
    """(colour, alpha) for the bands outside the centre: one green that fades toward the edge."""
    alphas = (88, 64, 44) if c.dark else (60, 40, 24)
    return [(c.s["brand"] if c.s["brand"] != c.s["accent"] else "128461", alphas[min(k, 2)]) for k in range(n - 1)]


def _rings_plan(spec: dict, rings=None, strict: bool = True):
    rings = _rings(spec) if rings is None else rings
    n = len(rings)
    if not rings or (strict and not 2 <= n <= 4):
        return None
    top = _diagram_top(spec) + 0.1
    D = min(4.5, FLOOR - top - 0.05)
    Rt = D / 2
    cx, cy = L + Rt + 0.02, top + (FLOOR - top) / 2
    x_t = cx + Rt + 0.9
    w_t = min(6.2, R - x_t)
    room = FLOOR - top - 0.1
    got = None
    for t_pt, x_pt in SIZES:
        if t_pt > (26 if n <= 2 else 23 if n == 3 else 21):
            continue
        got = _measure(rings, w_t, t_pt, x_pt, t_lines=1, x_lines=3)
        if got and sum(got[2]) + 0.3 * (n - 1) <= room:
            break
        got = None
    if got is None:
        if strict:
            return None
        t_pt, x_pt = SIZES[-1]
        got = _measure(rings, w_t, t_pt, x_pt, t_lines=9, x_lines=9)
    ths, xhs, blocks = got
    gap = min(0.7, (room - sum(blocks)) / (n - 1)) if n > 1 else 0.0
    return {"rings": rings, "n": n, "top": top, "Rt": Rt, "cx": cx, "cy": cy, "x_t": x_t, "w_t": w_t, "t_pt": t_pt,
            "x_pt": x_pt, "ths": ths, "xhs": xhs, "blocks": blocks, "gap": gap}


@kind("bullseye", group="diagram",
      purpose="Rank a few things by how close to the centre they sit: what is core, what comes next, what is at the edge.",
      use_when="Priorities, scope or focus: the one thing that matters most and the rings around it. 2-4 rings, centre "
               "first.",
      required=["headline", "rings"], optional=["kicker", "source"],
      limits={"rings": [2, 4], "title_words": 5, "text_words": 16},
      motion="The lit centre lands first with its words, then each ring grows out around it as its leader and words "
             "arrive; the centre keeps breathing and light runs out along its leader.",
      original="rings", signature={"rings"}, aliases=("target", "priorities"))
def bullseye(spec: dict, ctx: Ctx):
    """Concentric rings at the left with the centre lit, each ring tied by a leader from inside its band to its words at
    the right. For priorities and scope: what is core, what comes next and what sits at the edge."""
    rec = ctx.deck.add("bullseye", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    rings = clamp_items(_rings(spec), 2, 4, ctx, "bullseye.rings")
    p = _rings_plan(spec, rings, strict=False)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    n, Rt, cx, cy, x_t, w_t, gap = (p[k] for k in ("n", "Rt", "cx", "cy", "x_t", "w_t", "gap"))
    lit = _lit(c)
    cut = 0.06
    rs = [Rt * (k + 1) / n for k in range(n)]
    tones = _ring_tones(c, n)
    bands = {}
    for k in range(n - 1, 0, -1):
        r_out, r_in = rs[k], rs[k - 1] + cut / 2
        col, al = tones[k - 1]
        bands[k] = c.shape("donut", cx - r_out, cy - r_out, 2 * r_out, 2 * r_out, name=f"Ring {k + 1} Band", role="diagram",
                           fill=col, alpha=al, adj={"adj": int((r_out - r_in) / (2 * r_out) * 100000)}, overlap_ok=True)
    r0 = rs[0] - cut / 2
    core = c.shape("ellipse", cx - r0, cy - r0, 2 * r0, 2 * r0, name="Ring 1 Centre", role="diagram", fill=lit,
                   overlap_ok=True)
    bands[0] = core
    glow = living.halo(c, None, core, pad=0.08)
    ys = []
    y = p["top"] + (FLOOR - p["top"] - 0.1 - sum(p["blocks"]) - gap * (n - 1)) / 2
    made, avoid = [], []
    for k, it in enumerate(rings):
        ys.append(y)
        yt = y + p["t_pt"] * 1.2 / 72 / 2
        ax, ay = x_t - 0.16, yt
        dxu, dyu = ax - cx, ay - cy
        dd = math.hypot(dxu, dyu) or 1.0
        ux, uy = dxu / dd, dyu / dd
        rm = rs[0] * 0.55 if k == 0 else (rs[k - 1] + rs[k]) / 2
        sx, sy = cx + ux * rm, cy + uy * rm
        on_core = k == 0
        bead = _dot(c, sx, sy, 0.11, name=f"Ring {k + 1} Bead", color=c.ink(lit) if on_core else c.s["text"])
        path = living.Path.line((sx + ux * 0.08, sy + uy * 0.08), (ax, ay))
        lead = living.link(c, path, name=f"Ring {k + 1} Leader", color=lit if on_core else c.s["text_secondary"],
                           width=1.4 if on_core else 1.0, lit=on_core, alpha=None if on_core else 70)
        t, tx = _block(c, x_t, y, w_t, it["title"], it["text"], name=f"Ring {k + 1}", t_pt=p["t_pt"], x_pt=p["x_pt"],
                       th=p["ths"][k], xh=p["xhs"][k], t_color=c.accent_text if on_core else None, balance=False)
        made.append((bands[k], bead, lead, t, tx, path))
        avoid += [(sx - 0.15, sy - 0.15, sx + 0.15, sy + 0.15), (x_t - 0.3, y - 0.1, R, y + p["blocks"][k] + 0.1)]
        y += p["blocks"][k] + gap
    for k, (band, bead, lead, t, tx, path) in enumerate(made):
        trig = "after" if k == 0 else m.step
        m.add(band, "zoom_fade", trig, dur=560, scale_from=0.85 if k else 0.6, level="subtle")
        if k == 0:
            living.animate_halo(m, glow, delay=300, period=3000)
        m.add(bead, "fade", "with", delay=260, dur=250)
        m.add(lead, "wipe", "with", direction="left", delay=300, dur=420)
        m.add(t, "fade", "with", delay=420, dur=400, level="subtle")
        m.add(tx, "fade", "with", delay=500, dur=420, level="subtle")
    living.packets(c, m, made[0][5], name="Core Light", size=0.11, tail=2, speed=1.8, rest=1400, t0=0.62, avoid=avoid)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== bullseye: sectors
SECTOR_ANGLES = {2: ((232, 308), (208, 332)), 3: ((212, 270, 328), (200, 270, 340)),
                 4: ((205, 250, 290, 335), (200, 250, 290, 340))}


def _sectors_plan(spec: dict):
    rings = _rings(spec)
    n = len(rings)
    if not 2 <= n <= 4:
        return None
    top = _diagram_top(spec) + 0.1
    yb = FLOOR
    half = lambda Rt, y: math.sqrt(max(0.0, Rt * Rt - (yb - y) ** 2)) if yb - y < Rt else 0.0  # noqa: E731
    # words of 16pt or more around the biggest dome that holds them, then smaller words
    cands = [(r, ai, t, x) for r in (4.2, 4.0, 3.8, 3.6, 3.4, 3.2, 3.0, 2.8, 2.6) for ai in range(len(SECTOR_ANGLES[n]))
             for t, x in SIZES if t <= 21]
    cands.sort(key=lambda q: (q[2] < 16, -q[0], q[1], -q[2]))
    for Rt, ai, t_pt, x_pt in cands:
        angles = SECTOR_ANGLES[n][ai]
        boxes, ok = [], True
        for k, a in enumerate(angles):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            px, py = MID + (Rt + 0.28) * ca, yb + (Rt + 0.28) * sa
            side = "l" if ca < -0.3 else "r" if ca > 0.3 else "t"
            w = 3.6
            got = _measure([rings[k]], w, t_pt, x_pt, t_lines=1 if side != "t" else 2, x_lines=3)
            if not got:
                ok = False
                break
            bh, th, xh = got[2][0], got[0][0], got[1][0]
            tl = t_pt * 1.2 / 72
            if side == "t":
                box = (px - w / 2, py - 0.1 - bh, px + w / 2, py - 0.1)
                qx = px
            else:
                y0, y1 = py - tl / 2, py - tl / 2 + bh
                clear = MID - half(Rt, y1) - 0.14 if side == "l" else MID + half(Rt, y1) + 0.14
                qx = min(px - 0.3, clear) if side == "l" else max(px + 0.3, clear)
                room = (qx - 0.1 - L) if side == "l" else (R - qx - 0.1)
                w = min(w, room)
                if w < 2.5:
                    ok = False
                    break
                got = _measure([rings[k]], w, t_pt, x_pt, t_lines=1, x_lines=3)
                if not got:
                    ok = False
                    break
                bh, th, xh = got[2][0], got[0][0], got[1][0]
                y1 = py - tl / 2 + bh
                if (side == "l" and qx - 0.1 > MID - half(Rt, y1) - 0.12) or \
                        (side == "r" and qx + 0.1 < MID + half(Rt, y1) + 0.12):
                    ok = False
                    break
                box = (qx - 0.1 - w, y0, qx - 0.1, y1) if side == "l" else (qx + 0.1, y0, qx + 0.1 + w, y1)
            if box[1] < top or box[3] > FLOOR + 0.02:
                ok = False
                break
            if any(not (box[2] <= b[0] or b[2] <= box[0] or box[3] + 0.12 <= b[1] or b[3] + 0.12 <= box[1])
                   for b, *_ in boxes):
                ok = False
                break
            boxes.append((box, side, a, (px, py), qx, th, xh))
        if ok:
            return {"rings": rings, "n": n, "top": top, "yb": yb, "Rt": Rt, "t_pt": t_pt, "x_pt": x_pt, "boxes": boxes}
    return None


@form("bullseye", "sectors", original="rings", fits=lambda s: _sectors_plan(s) is not None)
def bullseye_sectors(spec: dict, ctx: Ctx):
    """A half target rising from the foot of the slide with its centre lit, each ring's words set around the rim on a
    leader from inside its band and read clockwise. For two to four rings with a few words each."""
    p = _sectors_plan(spec)
    if p is None:
        return hand_back("bullseye", spec, ctx, "bullseye 'sectors' holds 2-4 rings whose words fit around a half "
                         "target; drawn as the rings")
    rec = ctx.deck.add("bullseye", "Title Only")
    rec.meta["variant"] = "sectors"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    rings, n, yb, Rt, t_pt, x_pt = (p[k] for k in ("rings", "n", "yb", "Rt", "t_pt", "x_pt"))
    lit = _lit(c)
    rs = [Rt * (k + 1) / n for k in range(n)]
    tones = _ring_tones(c, n)
    ground = _hairline(c, MID - Rt - 0.4, yb + 0.03, 2 * Rt + 0.8, name="Target Ground")
    bands = []
    for k in range(n):
        r_in = rs[k - 1] if k else 0.0
        pen = sector(MID, yb, r_in, rs[k], 180, 360)
        if k == 0:
            bands.append(glyph(c, pen, name="Ring 1 Centre", color=lit, cut=2.0, glow=True))
        else:
            col, al = tones[k - 1]
            bands.append(glyph(c, pen, name=f"Ring {k + 1} Band", color=col, alpha=al, cut=2.0, lift=False, effects_raw=""))
    rim = stroke(c, Pen().arc(MID, yb, rs[0] + 0.07, 180, 360), name="Ring 1 Halo", color=lit, width=1.1, alpha=70,
                 glow=6, role="decor")
    made, avoid = [], []
    for k, (box, side, a, (px, py), qx, th, xh) in enumerate(p["boxes"]):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        rm = rs[0] * 0.55 if k == 0 else (rs[k - 1] + rs[k]) / 2
        sx, sy = MID + rm * ca, yb + rm * sa
        on_core = k == 0
        bead = _dot(c, sx, sy, 0.11, name=f"Ring {k + 1} Bead", color=c.ink(lit) if on_core else c.s["text"])
        pts = [(sx + ca * 0.08, sy + sa * 0.08), (px, py)] + ([] if side == "t" else [(qx, py)])
        path = living.fillet(pts, 0.12) if len(pts) > 2 else living.Path.line(*pts)
        lead = living.link(c, path, name=f"Ring {k + 1} Leader", color=lit if on_core else c.s["text_secondary"],
                           width=1.4 if on_core else 1.0, lit=on_core, alpha=None if on_core else 70)
        align = "r" if side == "l" else "ctr" if side == "t" else "l"
        t, tx = _block(c, box[0], box[1], box[2] - box[0], rings[k]["title"], rings[k]["text"], name=f"Ring {k + 1}",
                       t_pt=t_pt, x_pt=x_pt, th=th, xh=xh, t_color=c.accent_text if on_core else None, align=align,
                       balance=False)
        made.append((bands[k], bead, lead, t, tx))
        if k == 0:                                   # where the centre's leader leaves its lit rim
            cxp, cyp = MID + (rs[0] + 0.07) * ca, yb + (rs[0] + 0.07) * sa
            avoid.append((cxp - 0.22, cyp - 0.22, cxp + 0.22, cyp + 0.22))
    m.add(ground, "fade", "after", dur=400)
    for k, (band, bead, lead, t, tx) in enumerate(made):
        trig = "with" if k == 0 else m.step
        m.add(band, "wipe" if k else "zoom_fade", trig, direction="bottom", scale_from=0.6, dur=560, level="subtle")
        if k == 0:
            living.animate_halo(m, rim, delay=300, period=3000)
        m.add(bead, "fade", "with", delay=260, dur=250)
        m.add(lead, "wipe", "with", direction="right" if p["boxes"][k][1] == "l" else "left", delay=300, dur=420)
        m.add(t, "fade", "with", delay=420, dur=400, level="subtle")
        m.add(tx, "fade", "with", delay=500, dur=420, level="subtle")
    # a glint runs the centre's lit rim, a ring that is drawn (2.0 review: on an undrawn arc outside the target the
    # light floated in empty space, and its comet tail read as a teardrop)
    rim_path = living.arc(MID, yb, rs[0] + 0.07, 180, 360)
    living.packets(c, m, rim_path, name="Rim Light", size=0.1, tail=0, speed=0.9, rest=1400, count=1,
                   t0=0.66 if p["boxes"][0][2] < 270 else 0.34, avoid=avoid)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== fishbone: shared
def _causes(spec: dict) -> list[dict]:
    out = []
    for it in spec.get("causes") or []:
        if isinstance(it, str):
            it = {"title": it}
        if not isinstance(it, dict):
            continue
        t = str(it.get("title") or it.get("label") or it.get("name") or "").strip()
        if not t:
            continue
        subs = it.get("subs") or it.get("sub_causes") or it.get("items") or it.get("points") or []
        subs = [str((s.get("title") or s.get("text") or "") if isinstance(s, dict) else s).strip() for s in subs]
        out.append({"title": t, "subs": [s for s in subs if s], "raw": it})
    return out


def _effect(spec: dict) -> str:
    return str(spec.get("effect") or "").strip()


def _effect_fit(effect: str, widths=(2.5, 2.9, 3.3), hi: float = 26, lo: float = 18, lines: int = 4, h: float = 2.2):
    """(plate width, size, text height) for the effect: the largest size in the narrowest plate that sets it in a few
    lines without stranding a short word on a line of its own."""
    for W_e in widths:
        pt = hi
        while pt >= lo:
            mm = textfit.measure(plain(effect), "headline", pt, (W_e - 0.56) * 72, 1.0)
            ok = not mm.broken_word and len(mm.lines) <= lines and mm.height_pt / 72 <= h and \
                not (len(mm.lines) > 1 and (sum(len(ln.split()) == 1 for ln in mm.lines) > 1 or
                                            any(len(ln.split()) == 1 and len(ln) <= 4 for ln in mm.lines)))
            if ok:
                return W_e, pt, mm.height_pt / 72
            pt -= 1
    return None


# ================================================================== fishbone: bones (the kind's own layout)
BONE_SIZES = ((20, 15), (19, 14.5), (18, 14), (17, 14), (16, 13.5), (15, 13), (14, 12.5), (13, 12), (12, 11.5),
              (11.5, 10.5))


def _bones_plan(spec: dict, causes=None, strict: bool = True):
    causes = _causes(spec) if causes is None else causes
    effect = _effect(spec)
    n = len(causes)
    if not effect or not causes or (strict and (not 3 <= n <= 6 or any(len(cz["subs"]) > 3 for cz in causes))):
        return None
    ef = _effect_fit(effect) or (None if strict else (3.3, 18, 2.2))
    if ef is None:
        return None
    W_e, e_pt, eh = ef
    top = _diagram_top(spec) + 0.12
    y_s = (top + FLOOR) / 2
    H_e = max(1.3, eh + 0.6)
    x_e = R - W_e
    m_max = max(len(cz["subs"]) for cz in causes)
    subs = [s_ for cz in causes for s_ in cz["subs"]]
    last = None
    for t_pt, s_pt in BONE_SIZES:
        tw = max(_one_line(cz["title"], "body_semibold", t_pt) for cz in causes) + 0.34
        sw = max((_one_line(s_, "body", s_pt) for s_ in subs), default=0.0) + 0.06
        tl = 1
        for _ in range(2):
            box_h = tl * t_pt * 1.2 / 72 + 0.3
            bh = (y_s - top) - box_h
            dx = bh * 0.55
            x_first = L + 0.14 + dx
            # the last bone and whatever it carries to its right end short of the effect plate
            ext = max(-dx - 0.14 + tw, (0.27 + sw) if subs else 0.0)
            step = (x_e - 0.4 - x_first - ext) / max(1, n - 1)
            w_box = min(tw, 2 * step - 0.3)
            w_sub = min(sw, 2 * step - 0.45)
            tl = max(_n_lines(cz["title"], "body_semibold", t_pt, w_box - 0.3) for cz in causes)
        if tl > (1 if t_pt > 14 else 2) or step < 0.9:
            continue
        slot = (bh - 0.5) / max(1, m_max)
        shs = [[_h(s_, "body", s_pt, w_sub) for s_ in cz["subs"]] for cz in causes]
        ok = bh >= 1.1 and all(_n_lines(s_, "body", s_pt, w_sub) <= 2 for s_ in subs) and \
            all(h_ <= slot - 0.03 for row in shs for h_ in row)
        last = {"causes": causes, "effect": effect, "n": n, "top": top, "y_s": y_s, "W_e": W_e, "e_pt": e_pt, "eh": eh,
                "H_e": H_e, "x_e": x_e, "t_pt": t_pt, "s_pt": s_pt, "box_h": box_h, "bh": bh, "dx": dx,
                "x_first": x_first, "step": step, "w_sub": w_sub, "w_box": w_box, "slot": slot, "shs": shs}
        if ok:
            return last
    return None if strict else last


@kind("fishbone", group="diagram",
      purpose="Trace an effect back to its causes: the problem at the head, the groups of causes branching off one "
              "spine, the specific reasons on each branch.",
      use_when="A root-cause review, a post-incident readout or a workshop that sorts why something happens. One effect "
               "and 3-6 causes, each with up to three short sub-causes.",
      required=["headline", "effect", "causes"], optional=["kicker", "source"],
      limits={"causes": [3, 6], "subs": [0, 3], "title_words": 4, "sub_words": 6, "effect_words": 12},
      motion="The spine draws into the lit effect; then the causes branch off it one by one, above and below in turn, "
             "each bone growing out from the spine to its title with its sub-causes after it. Light runs the spine "
             "into the effect.",
      original="bones", signature={"effect", "causes"}, aliases=("ishikawa", "root_cause", "cause_and_effect"))
def fishbone(spec: dict, ctx: Ctx):
    """The classic cause-and-effect diagram: a lit spine into the effect at the right, causes branching off it above
    and below in turn, each cause's `subs` as short ticks along its bone. For a root-cause review or incident readout."""
    from .signature import feature_panel
    rec = ctx.deck.add("fishbone", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    causes = clamp_items(_causes(spec), 3, 6, ctx, "fishbone.causes")
    for cz in causes:
        if len(cz["subs"]) > 3:
            ctx.warnings.append(f"slide {ctx.slide_no}: fishbone cause '{cz['title']}' has {len(cz['subs'])} sub-causes; "
                                "showing 3")
            cz["subs"] = cz["subs"][:3]
    p = _bones_plan(spec, causes, strict=False)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    n, y_s, x_e, W_e, H_e, bh, dx, step = (p[k] for k in ("n", "y_s", "x_e", "W_e", "H_e", "bh", "dx", "step"))
    t_pt, s_pt, w_sub, w_box, box_h, slot = (p[k] for k in ("t_pt", "s_pt", "w_sub", "w_box", "box_h", "slot"))
    plate = feature_panel(c, x_e, y_s - H_e / 2, W_e, H_e, name="Effect Plate")
    eff = c.text(x_e + 0.28, y_s - H_e / 2 + 0.2, W_e - 0.56, H_e - 0.4, p["effect"], name="Effect", size=p["e_pt"],
                 min_size=p["e_pt"], font_role="headline", color="FFFFFF", anchor="ctr", line_spacing=1.0, max_lines=4,
                 container=plate.id)
    halo = living.halo(c, None, plate, prst="roundRect", pad=0.07,
                       adj={"adj": int(min(50000, c.radius() / H_e * 100000))})
    spine_path = living.Path.line((L, y_s), (x_e - 0.04, y_s))
    spine = living.link(c, spine_path, name="Spine", width=2.4, tail="triangle")
    made, stations = [], []
    for i, cz in enumerate(causes):
        up = i % 2 == 0
        xj = p["x_first"] + i * step
        tx_, ty_ = xj - dx, (y_s - bh) if up else (y_s + bh)
        box = c.panel(tx_ - 0.14, ty_ - box_h if up else ty_, w_box, box_h, name=f"Cause {i + 1} Plate")
        title = c.text(tx_ - 0.14 + 0.15, box.y + 0.1, w_box - 0.3, box_h - 0.2, cz["title"], name=f"Cause {i + 1} Title",
                       size=t_pt, min_size=t_pt, font_role="body_semibold", anchor="ctr", max_lines=2, line_spacing=1.05,
                       container=box.id, balance=False)
        bone = living.link(c, living.Path.line((xj, y_s), (tx_, ty_)), name=f"Cause {i + 1} Bone",
                           color=c.s["brand"] if c.s["brand"] != c.s["accent"] else c.s["text_secondary"], width=2.0,
                           lit=False)
        stations.append((xj - 0.22, y_s - 0.22, xj + 0.22, y_s + 0.22))
        subs = []
        for k, s_ in enumerate(cz["subs"]):
            yk = (y_s - bh + 0.25 + slot * (k + 0.5)) if up else (y_s + 0.25 + slot * (k + 0.5))
            bx = xj - dx * abs(y_s - yk) / bh
            tick = living.link(c, living.Path.line((bx + 0.05, yk), (bx + 0.2, yk)), name=f"Cause {i + 1} Tick {k + 1}",
                               color=c.s["text_muted"], width=1.0, lit=False)
            hh = p["shs"][i][k]
            st = c.text(bx + 0.27, yk - hh / 2 - 0.02, w_sub, hh + 0.04, s_, name=f"Cause {i + 1} Sub {k + 1}", size=s_pt,
                        min_size=s_pt, color=c.s["text_secondary"], max_lines=2, balance=False)
            subs.append((tick, st))
        made.append((box, title, bone, subs, up))
    m.add(spine, "wipe", "after", direction="left", dur=700, level="subtle")
    m.add(plate, "zoom_fade", "with", delay=450, dur=560, scale_from=0.9, level="subtle")
    living.animate_halo(m, halo, delay=800, period=3400)
    m.add(eff, "fade", "with", delay=600, dur=450, level="subtle")
    for i, (box, title, bone, subs, up) in enumerate(made):
        trig = "after" if i == 0 else m.step
        m.add(bone, "wipe", trig, direction="bottom" if up else "top", dur=420, level="subtle")
        m.add(box, "float_up", "with", delay=260, dur=480, offset=0.02, level="subtle")
        m.add(title, "fade", "with", delay=360, dur=380, level="subtle")
        for k, (tick, st) in enumerate(subs):
            m.add(tick, "wipe", "with", direction="left", delay=440 + k * 110, dur=220)
            m.add(st, "fade", "with", delay=480 + k * 110, dur=380)
    living.packets(c, m, spine_path, name="Spine Light", size=0.12, tail=2, speed=2.0, rest=900, t0=0.5, avoid=stations)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== fishbone: branches
BRANCH_SIZES = ((22, 16), (20, 15), (19, 14.5), (18, 14.5), (17, 14), (16, 13.5), (15, 13), (14, 12.5), (13, 12))


def _branches_plan(spec: dict):
    causes, effect = _causes(spec), _effect(spec)
    n = len(causes)
    if not effect or not 3 <= n <= 6 or any(len(cz["subs"]) > 3 for cz in causes):
        return None
    ef = _effect_fit(effect, (2.6, 3.0), hi=26, lo=18, lines=4, h=3.0)
    if ef is None:
        return None
    W_e, e_pt, eh = ef
    top = _diagram_top(spec) + 0.12
    kt = (n + 1) // 2
    kb = n - kt
    x_e = R - W_e
    gap, pad, lg = 0.24, 0.22, 0.42
    area = x_e - 0.55 - L
    pitch = (area + gap) / (kt + (0.5 if kb == kt else 0.0))
    cw = pitch - gap
    iw = cw - 2 * pad
    for t_pt, s_pt in BRANCH_SIZES:
        if any(_n_lines(cz["title"], "body_semibold", t_pt, iw) > (1 if t_pt >= 15 else 2) for cz in causes):
            continue
        if any(_n_lines(s_, "body", s_pt, iw - 0.28) > (1 if t_pt >= 17 else 2) for cz in causes for s_ in cz["subs"]):
            continue
        th = max(_h(cz["title"], "body_semibold", t_pt, iw, 1.05) for cz in causes)
        # bulleted lines sit 0.28in in, 3.6pt apart, as the canvas sets them
        shs = [textfit.measure("\n".join(plain(s_) for s_ in cz["subs"]), "body", s_pt, (iw - 0.28) * 72, 1.1, 0,
                               3.6).height_pt / 72 if cz["subs"] else 0.0 for cz in causes]
        sh = max(shs)
        ch = 2 * pad + th + ((0.12 + sh) if sh else 0.0)
        if not sh:
            ch = max(ch, 1.0)                 # a card that holds a title alone sets it in the middle
        if 2 * ch + 2 * lg <= FLOOR - top:
            lg = max(lg, min(0.95, (FLOOR - top - 2 * ch) / 2 * 0.5))
            return {"causes": causes, "effect": effect, "n": n, "kt": kt, "kb": kb, "top": top, "W_e": W_e,
                    "e_pt": e_pt, "eh": eh, "x_e": x_e, "gap": gap, "pad": pad, "lg": lg, "pitch": pitch, "cw": cw,
                    "iw": iw, "t_pt": t_pt, "s_pt": s_pt, "th": th, "shs": shs, "ch": ch}
    return None


@form("fishbone", "branches", original="bones", fits=lambda s: _branches_plan(s) is not None)
def fishbone_branches(spec: dict, ctx: Ctx):
    """The causes as cards in two staggered rows, each on a rib slanting into one spine that runs into a tall lit plate
    holding the effect. For a root-cause slide whose causes read as short lists rather than a drawing."""
    from .signature import feature_panel
    p = _branches_plan(spec)
    if p is None:
        return hand_back("fishbone", spec, ctx, "fishbone 'branches' holds 3-6 causes with up to three short sub-causes "
                         "and an effect of a few words; drawn as the bones")
    rec = ctx.deck.add("fishbone", "Title Only")
    rec.meta["variant"] = "branches"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    causes, top, x_e, W_e, pitch, cw, pad, lg, ch = (p[k] for k in ("causes", "top", "x_e", "W_e", "pitch", "cw", "pad",
                                                                     "lg", "ch"))
    t_pt, s_pt, th, iw = p["t_pt"], p["s_pt"], p["th"], p["iw"]
    total = 2 * ch + 2 * lg
    y_s = top + (FLOOR - top) / 2
    y_top = y_s - lg - ch
    plate = feature_panel(c, x_e, y_top, W_e, total, name="Effect Plate")
    eff = c.text(x_e + 0.28, y_top + 0.3, W_e - 0.56, total - 0.6, p["effect"], name="Effect", size=p["e_pt"],
                 min_size=p["e_pt"], font_role="headline", color="FFFFFF", anchor="ctr", line_spacing=1.0, max_lines=5,
                 container=plate.id)
    halo = living.halo(c, None, plate, prst="roundRect", pad=0.07,
                       adj={"adj": int(min(50000, c.radius() / min(W_e, total) * 100000))})
    x0 = L + cw / 2
    spine_path = living.Path.line((x0, y_s), (x_e - 0.04, y_s))
    spine = living.link(c, spine_path, name="Spine", width=2.4, tail="triangle")
    made, stations = [], []
    quiet = c.s["brand"] if c.s["brand"] != c.s["accent"] else c.s["text_secondary"]
    for i, cz in enumerate(causes):
        up = i % 2 == 0
        col = i // 2
        x = L + col * pitch + (0.0 if up else pitch / 2)
        y = y_top if up else y_s + lg
        card = c.panel(x, y, cw, ch, name=f"Cause {i + 1} Card")
        alone = not any(cz_["subs"] for cz_ in causes)
        title = c.text(x + pad, y + (pad if not alone else (ch - th) / 2), iw, th + 0.04, cz["title"],
                       name=f"Cause {i + 1} Title", size=t_pt, min_size=t_pt, font_role="body_semibold", max_lines=2,
                       line_spacing=1.05, container=card.id, balance=False)
        subs = c.text(x + pad, y + pad + th + 0.12, iw, p["shs"][i] + 0.06, cz["subs"], name=f"Cause {i + 1} Subs",
                      size=s_pt, min_size=s_pt, color=c.s["text_secondary"], bullet="•", accent=c.accent_text,
                      line_spacing=1.1, space_after_pt=3.6, container=card.id, balance=False) if cz["subs"] else None
        # a rib: straight from the card's edge, leaning back from the head as a fish's bones do, into the spine
        # (2.0 review: J-hook elbows read as cards hung on a rail, not a fishbone)
        xc = x + cw / 2
        ye = y + ch if up else y
        dx = max(0.32, lg * 0.85)
        xj = xc + dx / 2
        elbow = living.link(c, living.Path.line((xc - dx / 2, ye), (xj, y_s)), name=f"Cause {i + 1} Link",
                            color=quiet, width=2.0, lit=False)
        stations.append(xj)
        made.append((card, title, subs, elbow, up))
    m.add(spine, "wipe", "after", direction="left", dur=700, level="subtle")
    m.add(plate, "zoom_fade", "with", delay=450, dur=560, scale_from=0.92, level="subtle")
    living.animate_halo(m, halo, delay=800, period=3400)
    m.add(eff, "fade", "with", delay=600, dur=450, level="subtle")
    for i, (card, title, subs, elbow, up) in enumerate(made):
        trig = "after" if i == 0 else m.step
        m.add(elbow, "wipe", trig, direction="bottom" if up else "top", dur=360, level="subtle")
        m.add(card, "float_up", "with", delay=200, dur=480, offset=0.03, level="subtle")
        m.add(title, "fade", "with", delay=300, dur=380, level="subtle")
        m.add(subs, "fade", "with", delay=380, dur=400, level="subtle")
    # one light runs the spine into the effect; in a still it rests past the last rib, where nothing joins the spine,
    # so it never reads as one more junction (2.0 review). With no clear stretch there it is left out.
    run = spine_path.length()
    clear0 = (max(stations) + 0.45 - x0) / max(0.01, run)
    if clear0 < 0.9:
        living.packets(c, m, spine_path, name="Spine Light", size=0.12, tail=2, speed=2.0, rest=900, count=1,
                       t0=(clear0 + 0.94) / 2, avoid=[(x0 - 0.5, y_s - 0.3, max(stations) + 0.3, y_s + 0.3)])
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_PYR_MIN = {"headline": "Three layers hold up *every site*",
            "tiers": ["One policy", "Shared backbone", "Sockets at every branch"]}
_PYR_MID = {"headline": "Most sites only need the *bottom two layers*", "kicker": "How the rollout stacks up",
            "tiers": [{"title": "Custom rules", "text": "Written for the few sites with special needs."},
                      {"title": "Regional controls", "text": "Local breakout and data rules for each region."},
                      {"title": "Shared policy", "text": "One rule base every branch inherits on day one.", "highlight": True},
                      {"title": "The backbone", "text": "Every site on the private network through its nearest PoP."}]}
_PYR_MAX = {"headline": "What the pilot has to prove, from the ground up", "kicker": "Pilot scope",
            "tiers": [{"title": "A case for the board", "text": "Costs and risk next to the incumbent."},
                      {"title": "Users notice nothing", "text": "No speed tickets in two weeks."},
                      {"title": "Policy holds everywhere", "text": "One rule set at the office and on the road.",
                       "highlight": True},
                      {"title": "Sites stay up", "text": "Failover tested at two branches."},
                      {"title": "Traffic reaches a PoP", "text": "Every pilot site on a socket."}],
            "source": "Illustrative example"}
_STEPS_MID = {"headline": "Each layer of the rollout *stands on the last*",
              "tiers": [{"title": "Remote users", "text": "Laptops join once the offices are stable."},
                        {"title": "Branch offices", "text": "Forty sites move in waves of ten.", "highlight": True},
                        {"title": "Data centres", "text": "Both hubs connect first, with failover tested."}]}

_ICE_MIN = {"headline": "The licence is the *smallest cost* of the old network",
            "above": ["Annual licence renewals"],
            "below": ["Engineer hours on patching", "Outages during upgrades"]}
_ICE_MID = {"headline": "What the firewall estate really costs", "kicker": "Total cost of ownership",
            "above": [{"title": "Hardware refresh", "text": "Boxes replaced every five years."},
                      {"title": "Support contracts", "text": "Renewed per appliance, per site."}],
            "below": [{"title": "Patching windows", "text": "Weekend work at every site, four times a year."},
                      {"title": "Rule sprawl", "text": "Thousands of rules nobody dares to delete."},
                      {"title": "Backhauled traffic", "text": "Cloud apps routed through the data centre."},
                      {"title": "Audit prep", "text": "Weeks of evidence gathering before each review."}]}
_ICE_MAX = {"headline": "Most of the old network's cost *never shows up on an invoice*", "kicker": "Hidden effort",
            "above": [{"title": "Licences", "text": "Firewalls, proxies and VPN seats."},
                      {"title": "Circuits", "text": "MPLS links to every branch."},
                      {"title": "Appliances", "text": "Racked at forty sites."}],
            "below": [{"title": "Change requests", "text": "Two weeks to open one port."},
                      {"title": "Patching", "text": "Weekend windows at every site."},
                      {"title": "Troubleshooting", "text": "Four consoles per slow call."},
                      {"title": "Audits", "text": "Logs pulled by hand."},
                      {"title": "Travel", "text": "A site visit for every swap."}],
            "source": "Illustrative example"}
_RINGS_MIN = {"headline": "Start with the users who *feel it most*",
              "rings": ["Remote staff", "Everyone else"]}
_RINGS_MID = {"headline": "The pilot works from the *centre out*", "kicker": "Pilot scope",
              "rings": [{"title": "Finance team", "text": "Thirty users on the apps that close the quarter."},
                        {"title": "Head office", "text": "Every user in the main building, on the office socket."},
                        {"title": "Branches", "text": "Two sites with the most help-desk tickets about speed."}]}
_RINGS_MAX = {"headline": "What we protect first, and what can wait for phase two", "kicker": "Priorities",
              "rings": [{"title": "Payment systems", "text": "Card data and the apps that touch it."},
                        {"title": "Customer records", "text": "The CRM and the shared drives that copy from it."},
                        {"title": "Internal tools", "text": "Wikis, ticketing and the build pipeline."},
                        {"title": "Guest access", "text": "Wi-Fi for visitors, kept apart from everything else."}],
              "source": "Illustrative example"}
_BONES_MIN = {"headline": "Why branch calls keep dropping", "effect": "Calls drop at branches",
              "causes": [{"title": "Links"}, {"title": "Routing"}, {"title": "Devices"}]}
_BONES_MID = {"headline": "Four reasons the VPN gets the blame", "kicker": "Root cause review",
              "effect": "Remote users say the VPN is slow",
              "causes": [{"title": "Backhaul", "subs": ["All traffic via head office", "Cloud apps take the long way"]},
                         {"title": "Capacity", "subs": ["Concentrator at its limit", "No spare for peaks"]},
                         {"title": "Home networks", "subs": ["Shared Wi-Fi", "Old routers"]},
                         {"title": "Client", "subs": ["Three versions in use", "Reconnects after sleep"]}]}
_BONES_MAX = {"headline": "Everything that made the outage last four hours", "kicker": "Post-incident review",
              "effect": "Four hours of lost access at twelve sites",
              "causes": [{"title": "Change process", "subs": ["Friday push", "No review", "No rollback"]},
                         {"title": "Monitoring", "subs": ["Shared inbox", "No path checks"]},
                         {"title": "Architecture", "subs": ["One hub", "No breakout", "Single ISP"]},
                         {"title": "People", "subs": ["One on call", "Old runbook"]},
                         {"title": "Vendors", "subs": ["Slow carrier", "Duplicate tickets"]},
                         {"title": "Tooling", "subs": ["Four consoles", "Short log retention", "No packet capture"]}],
              "source": "Illustrative example"}
SAMPLES = {
    ("pyramid", "tiers"): [_PYR_MIN, _PYR_MID, _PYR_MAX],
    ("pyramid", "steps"): [{"headline": "Three layers hold up *every site*",
                            "tiers": ["One policy", "Shared backbone", "A socket at every branch"]},
                           _STEPS_MID,
                           {**_PYR_MAX, "headline": "What the pilot proves, *layer by layer*",
                            "tiers": [{"title": "A case for the board", "text": "Costs and risk next to the incumbent."},
                                      {"title": "Users notice nothing", "text": "No speed tickets in two weeks."},
                                      {"title": "Policy holds everywhere", "text": "The same rules at the office and at home.",
                                       "highlight": True},
                                      {"title": "Sites stay up", "text": "Failover tested at two branches."},
                                      {"title": "Traffic reaches a PoP", "text": "Every pilot site on a socket."}]}],
    ("iceberg", "berg"): [_ICE_MIN, _ICE_MID, _ICE_MAX],
    ("iceberg", "waterline"): [_ICE_MIN, _ICE_MID, {**_ICE_MAX, "headline": "Most of the work *never shows up on an invoice*"}],
    ("bullseye", "rings"): [_RINGS_MIN, _RINGS_MID, _RINGS_MAX],
    ("bullseye", "sectors"): [_RINGS_MIN, _RINGS_MID, _RINGS_MAX],
    ("fishbone", "bones"): [_BONES_MIN, _BONES_MID, _BONES_MAX],
    ("fishbone", "branches"): [_BONES_MIN, _BONES_MID, _BONES_MAX],
}
