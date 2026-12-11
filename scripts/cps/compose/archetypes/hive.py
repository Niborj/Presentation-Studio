"""The hive: `capability_grid` with `variant: hive`.

Every capability is a cell of one honeycomb - flat-topped hexagons in the look's own panel material (frosted glass,
metal, drafted paper, a raised relief cell), interlocking in a strip that steps up and down, so the cells share their
walls the way the services share the platform. The lit capability glows. One outline runs round the whole hive and
light travels it: many services, one platform. Holds three to six capabilities, each with its icon, name and a line.
"""
from __future__ import annotations

import math

from ...core import mix
from .. import fx, glyphs, living, textfit
from ..canvas import PT_PER_IN, plain
from .base import CW, L, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line

HEX = {"adj": 28868, "vf": 115470}      # PowerPoint's hexagon preset drawn regular: point inset w/4 of a sqrt(3)/2 box
SQ3 = math.sqrt(3)
TOP, BOTTOM = 2.35, 6.35
GAP = 0.95                              # each cell drawn a little smaller than its place, so the walls read as seams


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _corners(cx: float, cy: float, r: float) -> list[tuple[float, float]]:
    return [(round(cx + r * math.cos(math.radians(60 * j)), 4), round(cy + r * math.sin(math.radians(60 * j)), 4))
            for j in range(6)]


def outline(centres: list[tuple[float, float]], r: float) -> list[tuple[float, float]]:
    """The hive's outer edge as one closed loop: every hexagon edge that only one cell owns, chained end to end."""
    count: dict = {}
    for cx, cy in centres:
        pts = _corners(cx, cy, r)
        for j in range(6):
            key = tuple(sorted((pts[j], pts[(j + 1) % 6])))
            count[key] = count.get(key, 0) + 1
    nxt: dict = {}
    for (a, b), k in count.items():
        if k == 1:
            nxt.setdefault(a, []).append(b)
            nxt.setdefault(b, []).append(a)
    start = min(nxt, key=lambda p: (p[0], p[1]))
    loop, prev, here = [start], None, start
    while True:
        step = next(q for q in nxt[here] if q != prev) if prev is not None else min(nxt[here], key=lambda q: q[1])
        if step == start:
            return loop
        loop.append(step)
        prev, here = here, step


def _radius(n: int) -> float:
    return min(1.5, CW / (1.5 * n + 0.5), (BOTTOM - TOP) / (1.5 * SQ3))


def words_fit(spec: dict) -> bool:
    """Every cell's name and line fit inside its walls at the smallest sizes (a hive of long descriptions keeps the
    grid, which gives each line the width it needs)."""
    items = spec.get("items") or []
    if not 3 <= len(items) <= 6:
        return False
    r = _radius(len(items))
    for it in items:
        if not textfit.fit(plain(it["title"]), "body_semibold", 1.5 * r * PT_PER_IN, 0.3 * r * PT_PER_IN, 11, 11, 1.05,
                           max_lines=2).fits:
            return False
        if it.get("text") and not textfit.fit(plain(it["text"]), "body", 1.15 * r * PT_PER_IN, 0.56 * r * PT_PER_IN,
                                              10.5, 10.5, 1.15).fits:
            return False
    return True


def capability_hive(spec: dict, ctx: Ctx):
    from .diagrams import _icon_or_none
    rec = ctx.deck.add("capability_grid", "Title Only")
    rec.meta["variant"] = "hive"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    items = clamp_items(spec["items"], 3, 6, ctx, "capability_grid.items")
    n = len(items)
    lit = _lit(c)
    # the strip: columns 1.5r apart, odd columns half a cell lower; as large as the width and height allow
    r = _radius(n)
    h = SQ3 * r
    x0 = L + (CW - r * (1.5 * n + 0.5)) / 2
    yc = (TOP + BOTTOM) / 2
    centres = [(x0 + r + 1.5 * r * k, yc - h / 4 + (k % 2) * h / 2) for k in range(n)]
    lit_i = next((i for i, it in enumerate(items) if it.get("highlight")), None)

    # one outline round the whole hive, under the cells; light runs it once the cells are in
    loop = outline(centres, r)
    path = living.Path.polyline(loop + [loop[0]])
    path.closed = True
    edge = living.link(c, path, name="Hive Outline", color=lit, width=1.0, alpha=0.55 if c.dark else 0.45)
    c.behind_content(edge)

    # one type size per role across the hive: the largest at which every cell's words fit their part of the cell
    # (the line is fitted a little short of its box: PowerPoint sets small body text a touch taller)
    tw, xw = 1.5 * r, 1.15 * r                      # title and text widths that stay inside the slanted walls
    t_pt = min(textfit.fit(plain(it["title"]), "body_semibold", tw * PT_PER_IN, 0.3 * r * PT_PER_IN, 17, 11, 1.05,
                           max_lines=2).pt for it in items)
    d_pt = min((textfit.fit(plain(it["text"]), "body", xw * PT_PER_IN, 0.56 * r * PT_PER_IN, 13, 10.5, 1.15).pt
                for it in items if it.get("text")), default=13)
    cells = []
    for i, (it, (cx, cy)) in enumerate(zip(items, centres)):
        w_, h_ = 2 * r * GAP, h * GAP           # interlocking cells: their boxes overlap, the hexagons never do
        bx, by = cx - w_ / 2, cy - h_ / 2
        on = i == lit_i
        if on and c.relief:
            cell = c.raised("hexagon", bx, by, w_, h_, name=f"Cell {i + 1}", adj=HEX, overlap_ok=True,
                            face_raw=fx.linear([(lit, 0, None), (lit, 100, 72)], 45))
            cell.fill = mix(lit, c.bg_hex, 0.12)            # what the words sit on: the lit face, not the surface
        elif on:
            # on a dark surface the lit cell is a deep green of its own (a tint would let a light sheen through
            # under the words); on paper, a soft tint of the brand green
            cell = c.shape("hexagon", bx, by, w_, h_, name=f"Cell {i + 1}", role="panel", adj=HEX, overlap_ok=True,
                           fill_raw=('<a:gradFill flip="none" rotWithShape="1"><a:gsLst>'
                                     f'<a:gs pos="0">{fx.tint(lit, 50)}</a:gs><a:gs pos="60000">{fx.tint(lit, 34)}</a:gs>'
                                     f'<a:gs pos="100000">{fx.tint(lit, 26)}</a:gs></a:gsLst>'
                                     '<a:lin ang="2700000" scaled="0"/></a:gradFill>') if c.dark
                           else fx.linear([(lit, 0, 30), (lit, 60, 16), (lit, 100, 8)], 45),
                           line_raw=c.line_xml(lit, 1.25, alpha=85),
                           effects_raw=fx.effects(fx.glow(lit, 10 * living.strength(c), 35)) if c.dark
                           else fx.effects(fx.shadow("lg", "002C28")))
            cell.fill = mix(lit, "000000", 0.5) if c.dark else mix(c.bg_hex, lit, 0.2)
        else:
            cell = c.panel(bx, by, w_, h_, name=f"Cell {i + 1}", prst="hexagon", adj=HEX, overlap_ok=True)
        has_text = bool(it.get("text"))
        # words on the lit cell: the surface's own colour on Relief's lit face, full-strength text on a lit tint
        ink, ink2 = (glyphs.cut_color(c),) * 2 if on and c.relief else \
            ((c.s["text"],) * 2 if on and c.dark else (c.s["text"], c.s["text_secondary"]))
        # icon in the narrow top of the cell, the name across its waist, the line in the wide middle below
        isz = 0.36 * r
        top = cy - (0.68 if has_text else 0.5) * r
        ic = _icon_or_none(c, it.get("icon") or it["title"], cx - isz / 2, top, isz, it["title"], f"Cell {i + 1} Icon",
                           container=cell.id, variant="light" if on and c.relief else ("dark" if c.dark else None))
        ty = top + (isz + 0.04 * r if ic else 0.1 * r)
        t = c.text(cx - tw / 2, ty, tw, 0.3 * r, it["title"], name=f"Cell {i + 1} Title", size=t_pt, min_size=t_pt,
                   font_role="body_semibold", align="ctr", anchor="t", max_lines=2, line_spacing=1.05,
                   color=ink, container=cell.id)
        d = c.text(cx - xw / 2, cy + 0.02 * r, xw, 0.58 * r, it["text"], name=f"Cell {i + 1} Text", size=d_pt,
                   min_size=d_pt, align="ctr", anchor="t", line_spacing=1.15, color=ink2,
                   container=cell.id) if has_text else None
        cells.append((cell, ic, t, d))

    # motion: the cells set in left to right, each a beat after the last; then the outline draws and light runs it
    for i, (cell, ic, t, d) in enumerate(cells):
        dl = i * 140
        m.add(cell, "zoom_fade", "after" if i == 0 else "with", delay=dl, dur=520, scale_from=0.72)
        m.add(ic, "fade", "with", delay=dl + 180, dur=400)
        m.add(t, "float_up", "with", delay=dl + 220, dur=450, level="subtle")
        m.add(d, "fade", "with", delay=dl + 300, dur=450, level="subtle")
    settle = n * 140 + 500
    m.add(edge, "wipe", "with", delay=settle, dur=900, direction="left", level="subtle")
    if lit_i is not None:
        living.halo(c, m, cells[lit_i][0], prst="hexagon", adj=HEX, pad=0.06, delay=settle + 400)
    living.packets(c, m, path, name="Hive Light", count=2, color=lit, delay=settle + 900, speed=1.6, size=0.1)
    source_line(rec, spec.get("source"))
    return rec
