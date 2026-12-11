"""Time on the planet's edge: `timeline` with `variant: horizon`.

The events stand on the lit limb of a planet that curves across the slide - the dates in the sky above the edge, the
names and lines on the ground below it. The ground glows faintly under the edge and fades into the slide; a soft band of
atmosphere hangs over the limb. The limb draws from the past (left) to the present, each event landing as the edge
reaches it, and light keeps travelling it after. 3-6 events; a `span` keeps the axis.
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import PT_PER_IN, plain
from ..glyphs import Pen, glyph, stroke
from .base import L, R, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line

APEX = 3.55                 # the top of the limb (slide inches)
RADIUS = 18.9               # the planet: a gentle curve, 1in of drop at the slide's edges
CX = 13.333 / 2
GROUND = 6.45               # where the ground's glow has faded out, above the footer


def _edge_y(x: float, apex: float = APEX) -> float:
    return apex + RADIUS - math.sqrt(RADIUS ** 2 - (x - CX) ** 2)


def timeline_horizon(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("timeline", "Title Only")
    rec.meta["variant"] = "horizon"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    ev = clamp_items(spec["events"], 3, 7, ctx, "timeline.events")
    n = len(ev)
    lit = c.s["accent"] if c.dark else c.s["brand"]
    x0, x1 = 0.9, 12.43
    slot = (x1 - x0) / n
    xs = [x0 + slot * (i + 0.5) for i in range(n)]
    w = min(2.6, slot * 0.92)
    has_text = any(e.get("text") for e in ev)
    apex = APEX if has_text else APEX + 0.35            # names alone need less ground: the edge sits lower

    def _y(x: float) -> float:
        return _edge_y(x, apex)

    # the ground under the edge, the atmosphere over it, and the limb itself
    edge = [(13.333 * k / 48, _y(13.333 * k / 48)) for k in range(49)]
    ground = glyph(c, Pen().poly(edge + [(13.333, GROUND), (0.0, GROUND)]), name="Planet Ground", color=lit,
                   role="decor", cut=None, lift=False,
                   fill_raw=fx.linear([(lit, 0, 22 if c.dark else 10), (lit, 45, 6 if c.dark else 3), (lit, 100, 0)], 90),
                   line_raw="<a:ln><a:noFill/></a:ln>")
    ground.fill = None                                  # a faint glow: the words below read against the slide itself
    air_pen = Pen().move(edge[0])
    for p in edge[1:]:
        air_pen.line(p)
    air = stroke(c, air_pen, name="Planet Atmosphere", color=lit, width=16, alpha=9 if c.dark else 6, role="decor")
    a_edge = math.degrees(math.asin(CX / RADIUS))
    limb_path = living.arc(CX, apex + RADIUS, RADIUS, -90 - a_edge, -90 + a_edge)
    limb = living.link(c, limb_path, name="Planet Limb", color=lit, width=2.0)
    c.behind_content(ground, air, limb)

    # one size per role across the events: the largest at which every name (and line) fits its share of the ground
    lowest = max(_y(x) for x in xs)
    room = 6.3 - (lowest + 0.3)
    t_pt = min(textfit.fit(plain(e["title"]), "body_semibold", w * PT_PER_IN, 0.8 * PT_PER_IN, 16, 12, 1.1,
                           max_lines=3).pt for e in ev)
    t_h = max(textfit.measure(plain(e["title"]), "body_semibold", t_pt, w * PT_PER_IN, 1.1).height_pt
              for e in ev) / PT_PER_IN
    x_pt = min((textfit.fit(plain(e["text"]), "body", w * PT_PER_IN, (room - t_h - 0.12) * PT_PER_IN, 12, 10.5, 1.2,
                            max_lines=4).pt for e in ev if e.get("text")), default=12)

    timed = ctx.trigger != "click"
    draw_ms = 900 + 300 * n if timed else 1000
    m.add(ground, "fade", "after", dur=700, level="subtle")
    m.add(air, "fade", "with", delay=200, dur=900, level="subtle")
    m.add(limb, "wipe", "with", direction="left", dur=draw_ms, level="subtle")
    living.packets(c, m, limb_path, name="Planet Light", size=0.14, tail=2, speed=2.2, rest=1100, t0=0.12,
                   delay=draw_ms)
    for i, (e, x) in enumerate(zip(ev, xs)):
        y = _y(x)
        hl = bool(e.get("highlight"))
        dot = c.ring(x, y, 0.3 if hl else 0.24, name=f"Event {i + 1} Dot", kind="disc", role="diagram",
                     color=c.s["accent"] if hl else lit, overlap_ok=False)[0]
        glow = living.halo(c, None, dot, pad=0.08) if hl else None
        lift = 0.3 if hl else 0.2                       # the lit event's halo needs a little more air under its date
        date = c.text(x - w / 2, y - lift - 0.58, w, 0.58, e["date"], name=f"Event {i + 1} Date", size=30, min_size=18,
                      font_role="headline", color=c.accent_text if hl or c.dark else c.s["brand"], align="ctr",
                      anchor="b", max_lines=1)
        title = c.text(x - w / 2, y + 0.3, w, t_h + 0.04, e["title"], name=f"Event {i + 1} Title", size=t_pt,
                       min_size=t_pt, font_role="body_semibold", align="ctr", max_lines=3, line_spacing=1.1)
        text = c.text(x - w / 2, y + 0.3 + t_h + 0.12, w, 6.3 - (y + 0.3 + t_h + 0.12), e["text"],
                      name=f"Event {i + 1} Text", size=x_pt, min_size=x_pt, color=c.s["text_secondary"], align="ctr",
                      max_lines=4, line_spacing=1.2) if e.get("text") and has_text else None
        if timed:
            at = int(draw_ms * x / 13.333) - 60                 # the moment the drawing edge reaches the event
            m.add(dot, "zoom_fade", "with", delay=at, dur=350, scale_from=0.2, level="subtle")
        else:
            at = 0
            m.add(dot, "zoom_fade", m.step if i else "after", dur=350, scale_from=0.2, level="subtle")
        living.animate_halo(m, glow, delay=at + 250, period=2600)
        m.add(date, "fade", "with", delay=at + 120, dur=400, level="subtle")
        m.add(title, "float_up", "with", delay=at + 180, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=at + 260, dur=400)
    source_line(rec, spec.get("source"))
    return rec
