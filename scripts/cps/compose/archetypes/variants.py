"""Layout variants from the third reference study (references/infographic-study.md): new compositions for
existing archetypes, chosen with `variant:` (or rotated in when an archetype appears more than once).

cycle       aperture (camera-iris blades round a polygon centre), swirl (blades curling into the centre)
timeline    wave (events on a line that swings above and below between them, light running it)
roadmap     road (a road winding through the phases, milestone chips in sockets, a packet travelling it);
            racetrack (5-12 milestones on a road that runs out along the top and back along the bottom)
ring_stats  radial (concentric bars on tracks with a legend), arc (a row of half gauges)
layers      stack (an exploded stack of isometric plates, the traffic passing down through all of them)
hub_spoke   branches (a two-sided mind map: the platform in the middle, pills on S-curves either side)
"""
from __future__ import annotations

import math

from ...core import mix
from .. import fx, glyphs, living, textfit
from ..canvas import PT_PER_IN, plain
from ..glyphs import Pen, glyph, polar, ramp, stroke
from .base import CW, L, R, SRC_Y, Ctx, Motion, clamp_items, diagram_headline, frame_motion, headline_and_kicker, \
    source_line
from .diagrams import _icon_or_none

BOTTOM = 6.32


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _h(text, role, size, w, spacing=1.15):
    return textfit.measure(plain(text or ""), role, size, w * PT_PER_IN, spacing).height_pt / PT_PER_IN


# ------------------------------------------------------------------ cycle: aperture, swirl
def _lemniscate(cx: float, cy: float, a: float, t: float) -> tuple[float, float]:
    """A point on the figure eight (Bernoulli's lemniscate) of half-width a: t = 0 is the right end, pi/2 the centre."""
    d = 1 + math.sin(t) ** 2
    return cx + a * math.cos(t) / d, cy + a * math.sin(t) * math.cos(t) / d


INFINITY_T = {3: (0.25, 1.0, 1.75), 4: (0.25, 0.75, 1.25, 1.75), 5: (0.0, 0.25, 0.75, 1.25, 1.75),
              6: (0.0, 0.25, 0.75, 1.0, 1.25, 1.75)}          # stage positions, in multiples of pi, in travel order


def _cycle_infinity(spec: dict, ctx: Ctx):
    """A loop that never ends (Neumorphic v2 #9, Process #30): the stages sit on a figure eight around the platform at
    its crossing, and light rides the eight forever. In Relief the eight is a groove pressed into the surface."""
    rec = ctx.deck.add("cycle", "Title Only")
    rec.meta["variant"] = "infinity"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    st = clamp_items(spec["stages"], 3, 6, ctx, "cycle.stages")
    n = len(st)
    lead = spec.get("lead")
    lead_el = c.text(L, top, CW * 0.8, 0.7, lead, name="Cycle Lead", size=17, min_size=13, color=c.s["text_secondary"],
                     line_spacing=1.2, max_lines=2) if lead else None
    if lead_el is not None:
        top = lead_el.y + lead_el.text_h + 0.25
    # the two ends carry a stage's words beside them when there are five or six stages: leave them the room
    side = 0.38 + 1.75 if n >= 5 else 0.6
    a = min(4.3, CW / 2 - side)
    cx = 6.667
    cy = top + 0.75 + (BOTTOM - 0.75 - top - 0.75) / 2
    pts = [_lemniscate(cx, cy, a, 2 * math.pi * k / 96) for k in range(97)]
    pen = Pen().move(pts[0])
    for q in pts[1:]:
        pen.line(q)
    lit = _lit(c)
    if c.relief:
        from .relief import groove
        # a groove has round ends: start it at the crossing, where the two strands overlap anyway
        gp = [_lemniscate(cx, cy, a, math.pi / 2 + 2 * math.pi * k / 96) for k in range(97)]
        gpen = Pen().move(gp[0])
        for q in gp[1:]:
            gpen.line(q)
        band = groove(c, gpen, 0.34, name="Infinity Groove")
    else:
        band = stroke(c, pen, name="Infinity Band", color=lit, width=5.5, gradient=[(c.s["brand"], 0, None), (lit, 50, None),
                      (c.s["brand"], 100, None)], angle=0, glow=5 * living.strength(c))
    path = living.Path.polyline(pts)
    path.closed = True
    lit_i = next((i for i, s_ in enumerate(st) if s_.get("highlight")), None)
    nodes = []
    lw = 2.3
    for i, (s_, tk) in enumerate(zip(st, INFINITY_T[n])):
        x, y = _lemniscate(cx, cy, a, math.pi * tk)
        on = i == lit_i
        d = 0.46
        # a solid seat in the surface colour, so the band never shows through behind the number
        seat = None if on else c.shape("ellipse", x - d / 2, y - d / 2, d, d, name=f"Stage {i + 1} Seat", role="panel",
                                       fill=glyphs.cut_color(c) if c.dark else "FFFFFF", overlap_ok=True)
        node = c.ring(x, y, d, name=f"Stage {i + 1} Node", kind="disc" if on else "foundational",
                      color=c.s["accent"] if on else c.s["brand"], thickness=0.2, role="diagram", overlap_ok=False)[0]
        if seat is not None:
            node.container = seat.id
            seat.fill = glyphs.cut_color(c) if c.dark else "FFFFFF"
        num = c.text(x - d / 2, y - 0.13, d, 0.26, f"{i + 1}", name=f"Stage {i + 1} Number", size=11, font_role="body_bold",
                     color=c.ink() if on else c.s["accent"] if c.dark else c.accent_text, align="ctr", anchor="ctr",
                     fit=False, autofit=False, container=node.id)
        # the words outside the eight: above the upper nodes, below the lower ones, beside the two ends
        if abs(y - cy) < 0.2:
            right = x > cx
            ew = min(lw, (R - x - 0.38) if right else (x - 0.38 - L))
            lx = x + 0.38 if right else x - 0.38 - ew
            lab = c.text(lx, y - 0.3, ew, 0.6, s_["title"], name=f"Stage {i + 1} Label", size=16, min_size=12,
                         font_role="body_semibold", align="l" if right else "r", anchor="ctr", max_lines=2,
                         color=c.accent_text if on else c.s["text"])
        else:
            above = y < cy
            lx = min(max(x - lw / 2, L), R - lw)
            lab = c.text(lx, y - 0.32 - 0.62 if above else y + 0.32, lw, 0.62, s_["title"], name=f"Stage {i + 1} Label",
                         size=16, min_size=12, font_role="body_semibold", align="ctr", anchor="b" if above else "t",
                         max_lines=2, color=c.accent_text if on else c.s["text"])
        nodes.append((node, num, lab, tk, seat))
    hub = None
    if spec.get("center"):
        hw, hh = 1.9, 0.5
        hub = c.shape("roundRect", cx - hw / 2, cy - hh / 2, hw, hh, name="Infinity Hub", role="panel", fill=c.s["brand"],
                      adj={"adj": 50000})
        hub_t = c.text(cx - hw / 2 + 0.1, cy - hh / 2, hw - 0.2, hh, spec["center"], name="Infinity Hub Label", size=12,
                       min_size=10.5, font_role="body_bold", color=c.ink(c.s["brand"]), align="ctr", anchor="ctr",
                       max_lines=1, container=hub.id)
    m.add(lead_el, "fade", "after", dur=500)
    m.add(band, "wheel" if not c.relief else "fade", "after", dur=1600, level="subtle")
    for i, (node, num, lab, tk, seat) in enumerate(nodes):
        t_ = int(1600 * tk / 2)
        m.add(seat, "zoom_fade", "with", delay=t_, dur=350, scale_from=0.3, level="subtle")
        m.add(node, "zoom_fade", "with", delay=t_, dur=350, scale_from=0.3, level="subtle")
        m.add(num, "fade", "with", delay=t_ + 120, dur=300, level="subtle")
        m.add(lab, "fade", "with", delay=t_ + 180, dur=400, level="subtle")
        if i == lit_i:
            living.halo(c, m, node, delay=t_ + 400)
    if hub is not None:
        m.add(hub, "zoom_fade", "with", delay=900, dur=500, scale_from=0.6, level="subtle")
        m.add(hub_t, "fade", "with", delay=1100, dur=400, level="subtle")
    living.packets(c, m, path, name="Infinity Light", size=0.15, tail=3, speed=2.4, count=2 if m.on("cinematic") else 1,
                   t0=0.05, delay=1700, loop=True)
    source_line(rec, spec.get("source"))
    return rec


def _cycle_dish(spec: dict, ctx: Ctx):
    """A spoke dish (Neumorphic v2 #106-#111): one moulded dish divided by spokes into the stages, each numbered in
    its sector, its name outside the rim; the lit stage's sector glows and light circles the rim. A calmer cycle
    than ring segments, for a loop that is one machine. Straight spokes only - never hooked arms."""
    from .relief import plate, well
    rec = ctx.deck.add("cycle", "Title Only")
    rec.meta["variant"] = "dish"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {**spec}, w=5.6, max_lines=3)
    frame_motion(m, kicker, head)
    st = clamp_items(spec["stages"], 3, 8, ctx, "cycle.stages")
    n = len(st)
    cx, cy, D = (8.75 if spec.get("lead") else 6.667), 4.1, 3.9     # with nothing beside it, the dish takes the centre
    R = D / 2
    lead = c.text(L, 2.6, 4.0, 3.4, spec["lead"], name="Cycle Lead", size=18, min_size=14, color=c.s["text_secondary"],
                  line_spacing=1.25) if spec.get("lead") else None
    dish = plate(c, "ellipse", cx - R, cy - R, D, D, name="Dish", role="diagram")
    face_r = R * 0.9
    face = well(c, "ellipse", cx - face_r, cy - face_r, 2 * face_r, 2 * face_r, name="Dish Face", container=dish.id,
                size=0.6)
    hub_r = R * 0.24
    lit_i = next((i for i, s_ in enumerate(st) if s_.get("highlight")), None)
    lit = _lit(c)
    glow_sector = None
    if lit_i is not None:
        a0 = -90 + 360 * lit_i / n
        glow_sector = glyph(c, glyphs.sector(cx, cy, hub_r + 0.06, face_r - 0.06, a0 + 2, a0 + 360 / n - 2),
                            name=f"Stage {lit_i + 1} Sector", color=lit,
                            gradient=[(lit, 0, 26 if c.dark else 26), (lit, 100, 8)], angle=45, cut=None,
                            lift=False, line_raw=c.line_xml(lit, 1.0, alpha=70))     # lit by its rim, not a glow
    spokes = []
    for k in range(n):
        a = -90 + 360 * k / n
        a_r = math.radians(a)
        nx, ny = -math.sin(a_r), math.cos(a_r)
        w = 0.045
        p0, p1 = polar(cx, cy, hub_r + 0.02, a), polar(cx, cy, face_r - 0.02, a)
        pen = Pen().poly([(p0[0] + nx * w, p0[1] + ny * w), (p1[0] + nx * w, p1[1] + ny * w),
                          (p1[0] - nx * w, p1[1] - ny * w), (p0[0] - nx * w, p0[1] - ny * w)])
        spokes.append(glyph(c, pen, name=f"Spoke {k + 1}", color=c.s["brand"],
                            gradient=[(c.s["brand"], 0, None), ("006F53", 100, None)], angle=0, cut=None,
                            line_raw="<a:ln><a:noFill/></a:ln>"))
    hub = c.ring(cx, cy, 2 * hub_r, name="Dish Hub", color=c.s["ring"], role="diagram", overlap_ok=True)[0]
    nums, labels = [], []
    for i, s_ in enumerate(st):
        mid = -90 + 360 * (i + 0.5) / n
        on = i == lit_i
        nxp, nyp = polar(cx, cy, (hub_r + face_r) / 2 + 0.05, mid)
        nums.append(c.text(nxp - 0.35, nyp - 0.2, 0.7, 0.4, f"{i + 1:02d}", name=f"Stage {i + 1} Number", size=16,
                           font_role="headline", color=c.s["text"] if on else c.accent_text, align="ctr", anchor="ctr",
                           fit=False, autofit=False, container=face.id))
        lx, ly = polar(cx, cy, R + 0.32, mid)
        lw = 2.0
        cs = math.cos(math.radians(mid))
        sn = math.sin(math.radians(mid))
        if abs(cs) <= 0.3 and sn > 0:            # the lowest stage: beside the rim, clear of the footer
            cs, lx, ly = 1.0, cx + R * 0.55 + 0.2, cy + R * 0.85
        x = lx if cs > 0.3 else (lx - lw if cs < -0.3 else lx - lw / 2)
        x = min(max(x, 5.0 if spec.get("lead") else L), 12.73 - lw)
        y = ly - 0.3 if abs(cs) > 0.3 else (ly - 0.62 if sn < 0 else ly + 0.02)
        labels.append(c.text(x, y, lw, 0.6, s_["title"], name=f"Stage {i + 1} Label", size=16, min_size=12,
                             font_role="body_semibold", color=c.accent_text if on else c.s["text"],
                             align="l" if cs > 0.3 else ("r" if cs < -0.3 else "ctr"), anchor="ctr", max_lines=2))
    m.add(lead, "fade", "after", dur=500)
    m.add(dish, "zoom_fade", "after", dur=700, scale_from=0.92, level="subtle")
    m.add(face, "fade", "with", delay=200, dur=500, level="subtle")
    m.add(hub, "zoom_fade", "with", delay=350, dur=500, scale_from=0.5, level="subtle")
    for k, sp in enumerate(spokes):
        m.add(sp, "fade", "with", delay=500 + 250 * k, dur=350, level="subtle")
    for i, (nm, lb) in enumerate(zip(nums, labels)):
        m.add(nm, "fade", "with", delay=650 + 250 * i, dur=350, level="subtle")
        m.add(lb, "fade", "with", delay=700 + 250 * i, dur=400, level="subtle")
    if glow_sector is not None:
        m.add(glow_sector, "wheel", "with", delay=700 + 250 * n, dur=700, level="subtle")
    living.packets(c, m, living.circle(cx, cy, face_r + (R - face_r) / 2, start_deg=-90), name="Dish Light", size=0.12,
                   tail=3, speed=1.2, t0=0.1, delay=900 + 250 * n)
    source_line(rec, spec.get("source"))
    return rec


ISO = 0.577                     # a circle on the isometric ground plane is an ellipse this flat


def _iso_sector(cx, cy, ri, ro, a0, a1) -> Pen:
    """An annular sector lying on the isometric ground plane."""
    p = Pen().arc(cx, cy, ro, a0, a1, ry=ro * ISO)
    p.arc(cx, cy, ri, a1, a0, ry=ri * ISO)
    return p.close()


def _cycle_iso(spec: dict, ctx: Ctx):
    """The cycle laid on the ground (Isometric #39-#44, g3 I-2): the stages are sectors of a ring on the isometric
    plane, with a darker copy of the ring beneath for depth (no walls), the lit stage lifted off the ring over its own
    shadow, numerals lying on the plane, names upright on ticks, and light circling the ellipse. Sectors rise into
    place clockwise."""
    from .signature import _perspective
    rec = ctx.deck.add("cycle", "Title Only")
    rec.meta["variant"] = "iso"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {**spec}, w=5.6, max_lines=3)
    frame_motion(m, kicker, head)
    st = clamp_items(spec["stages"], 3, 8, ctx, "cycle.stages")
    n = len(st)
    has_lead = bool(spec.get("lead"))
    cx, cy = (8.6 if has_lead else 6.667), 4.45
    ro = 2.3 if has_lead else 2.75
    ri = ro * 0.52
    lead = c.text(L, 2.6, 3.8, 3.4, spec["lead"], name="Cycle Lead", size=18, min_size=14, color=c.s["text_secondary"],
                  line_spacing=1.25) if has_lead else None
    lit_i = next((i for i, s_ in enumerate(st) if s_.get("highlight")), None)
    cols = ramp(c, n, lit_i)
    lit = _lit(c)
    gap = 3.5
    depth, lift = 0.16, 0.2
    ground = []
    for i in range(n):
        a0 = -90 + 360 * i / n + gap / 2
        a1 = -90 + 360 * (i + 1) / n - gap / 2
        ground.append(glyph(c, _iso_sector(cx, cy + depth, ri, ro, a0, a1), name=f"Stage {i + 1} Ground", color="002C28",
                            role="decor", cut=None, lift=False,
                            fill_raw=fx.linear([("002C28" if c.dark else "128461", 0, 70 if c.dark else 30),
                                                ("002C28" if c.dark else "128461", 100, 45 if c.dark else 16)], 90),
                            line_raw="<a:ln><a:noFill/></a:ln>"))
    shadow = None
    if lit_i is not None:
        a0 = -90 + 360 * lit_i / n + gap / 2
        a1 = -90 + 360 * (lit_i + 1) / n - gap / 2
        shadow = glyph(c, _iso_sector(cx, cy, ri, ro, a0, a1), name=f"Stage {lit_i + 1} Shadow", color="000000",
                       role="decor", cut=None, lift=False,
                       fill_raw=fx.linear([("000000" if c.dark else "002C28", 0, 55 if c.dark else 28),
                                           ("000000" if c.dark else "002C28", 100, 55 if c.dark else 28)], 90),
                       line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=fx.effects(fx.soft_edge(5)))
    sectors, nums, ticks, labels = [], [], [], []
    for i, s_ in enumerate(st):
        on = i == lit_i
        a0 = -90 + 360 * i / n + gap / 2
        a1 = -90 + 360 * (i + 1) / n - gap / 2
        yy = cy - (lift if on else 0)
        sec = glyph(c, _iso_sector(cx, yy, ri, ro, a0, a1), name=f"Stage {i + 1} Sector", color=cols[i], cut=None,
                    glow=on, angle=90, line_raw=c.line_xml(lit, 1.0, alpha=80) if on else fx.rim_line(c.dark, 0.5),
                    effects_raw=fx.effects(fx.glow(lit, 8 * living.strength(c), 35)) if on and c.dark else "")
        sectors.append(sec)
        mid = math.radians(-90 + 360 * (i + 0.5) / n)
        rm = (ri + ro) / 2
        nx, ny = cx + rm * math.cos(mid), yy + rm * ISO * math.sin(mid)
        num = c.text(nx - 0.45, ny - 0.3, 0.9, 0.6, f"{i + 1:02d}", name=f"Stage {i + 1} Number", size=26,
                     font_role="headline", color=c.ink(cols[i]), align="ctr", anchor="ctr", fit=False, autofit=False,
                     container=sec.id)
        _perspective(c, [num], "flat")                # the numeral lies on the plane
        nums.append(num)
        # the name: upright, on a short tick from the sector's outer edge (up at the back, down at the front)
        ox, oy = cx + ro * math.cos(mid), yy + ro * ISO * math.sin(mid)
        cs, sn = math.cos(mid), math.sin(mid)
        lw = 2.0 if not has_lead else 1.75
        if abs(cs) > 0.86:                            # the far left and right: beside, on a level tick
            tx1 = ox + (0.32 if cs > 0 else -0.32)
            tick = c.line(ox + (0.06 if cs > 0 else -0.06), oy, tx1, oy, name=f"Stage {i + 1} Tick", color=lit,
                          width=0.75, alpha=70, role="decor")
            x = tx1 + 0.08 if cs > 0 else tx1 - 0.08 - lw
            y, al = oy - 0.3, "l" if cs > 0 else "r"
        else:
            up = sn < 0
            ty1 = oy - 0.42 if up else oy + 0.42
            tick = c.line(ox, oy - (0.05 if up else -0.05), ox, ty1, name=f"Stage {i + 1} Tick", color=lit, width=0.75,
                          alpha=70, role="decor")
            x, y, al = ox - lw / 2, (ty1 - 0.62 if up else ty1 + 0.02), "ctr"
        x = min(max(x, (4.55 if has_lead else L)), R - lw)
        labels.append(c.text(x, y, lw, 0.6, s_["title"], name=f"Stage {i + 1} Label", size=15, min_size=12,
                             font_role="body_semibold", color=c.accent_text if on else c.s["text"], align=al,
                             anchor="b" if (abs(cs) <= 0.86 and sn < 0) else ("t" if abs(cs) <= 0.86 else "ctr"),
                             max_lines=2))
        ticks.append(tick)
    rim = c.shape("ellipse", cx - ri, cy - ri * ISO, 2 * ri, 2 * ri * ISO, name="Inner Rim", role="decor",
                  overlap_ok=True, fill_raw="<a:noFill/>", line_raw=c.line_xml(lit, 0.75, alpha=35))
    hub = c.ring(cx, cy, ri * 1.2, name="Cycle Ring", role="ring")
    _perspective(c, hub, "flat")                      # the Ring lies in the hole, on the same plane
    # motion: the ground darkens in, sectors rise clockwise, the lit stage lifts off, names follow
    m.add(lead, "fade", "after", dur=500)
    for k, g in enumerate(ground):
        m.add(g, "fade", "after" if k == 0 else "with", delay=0 if k == 0 else 60 * k, dur=500, level="subtle")
    m.add(rim, "fade", "with", delay=200, dur=500, level="subtle")
    for e in hub:
        m.add(e, "zoom_fade", "with", delay=300, dur=600, scale_from=0.6, level="subtle")
    calm = living.calm(c)
    for k, (sec, num) in enumerate(zip(sectors, nums)):
        d0 = 400 + 120 * k
        m.add(sec, "glide", "with", delay=d0, dur=700, dy=0.04, bounce=0 if calm else 20, level="subtle")
        m.add(num, "fade", "with", delay=d0 + 500, dur=400, level="subtle")
    if lit_i is not None:
        m.add(shadow, "fade", "with", delay=500 + 120 * n, dur=600, level="subtle")
    for k, (tk, lb) in enumerate(zip(ticks, labels)):
        m.add(tk, "fade", "with", delay=700 + 120 * n + 100 * k, dur=300, level="subtle")
        m.add(lb, "fade", "with", delay=750 + 120 * n + 100 * k, dur=400, level="subtle")
    rr = ro + 0.14
    living.packets(c, m, living.circle(cx, cy, rr, rr * ISO, start_deg=-90), name="Ground Light", size=0.12, tail=3,
                   speed=max(0.6, living.circle(cx, cy, rr, rr * ISO).length() / 20), t0=0.15, delay=1200 + 120 * n)
    source_line(rec, spec.get("source"))
    return rec


def _cycle_frame(spec, ctx, name):
    rec = ctx.deck.add("cycle", "Title Only")
    rec.meta["variant"] = name
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {**spec}, w=5.6, max_lines=3)
    frame_motion(m, kicker, head)
    st = clamp_items(spec["stages"], 3, 8, ctx, "cycle.stages")
    lead = c.text(L, 2.6, 4.0, 3.4, spec["lead"], name="Cycle Lead", size=18, min_size=14, color=c.s["text_secondary"],
                  line_spacing=1.25) if spec.get("lead") else None
    m.add(lead, "fade", "after", dur=500)
    lit_i = next((i for i, s_ in enumerate(st) if s_.get("highlight")), None)
    return rec, c, m, st, lit_i, bool(lead)


def _cycle_labels(c, st, lit_i, ctrs, clear, has_lead, angs, top_above=False):
    """Each stage's name beside its own node, on the outer side: right or left of it, under it at the bottom - the
    top node's name sits beside it, clear of the headline."""
    out = []
    for i, (s_, a, (px, py)) in enumerate(zip(st, angs, ctrs)):
        cs, sn = math.cos(a), math.sin(a)
        left = 4.75 if has_lead else L
        if sn < -0.92 and top_above:                    # the top node of a belt: above the band, clear of the headline
            x, y, al, lw = px + 0.25, py - clear - 0.55, "l", 2.0
        elif sn > 0.92 and py + clear + 0.65 <= BOTTOM:  # the bottom node: its name underneath, when it fits
            lw = 2.0
            x, y, al = min(max(px - lw / 2, left), R - lw), py + clear + 0.05, "ctr"
        elif cs >= -0.05:                               # right half, and the top node: to the right
            x = px + clear + 0.12
            lw = min(2.0, R - x)                        # as wide as the room - never pushed back onto the node
            y, al = py - 0.3, "l"
        else:
            lw = min(2.0, px - clear - 0.12 - left)
            x, y, al = px - clear - 0.12 - lw, py - 0.3, "r"
        on = i == lit_i
        out.append(c.text(x, y, lw, 0.6, s_["title"], name=f"Stage {i + 1} Label", size=16, min_size=12,
                          font_role="body_semibold", color=c.accent_text if on else c.s["text"], align=al,
                          anchor="ctr" if al != "ctr" else "t", max_lines=2))
    return out


def _cycle_rim(spec: dict, ctx: Ctx):
    """Lit-edge discs (Cycle P2 #68-#73, g7 T2): slate discs on the corners of a soft plate, each with a rim of light
    on its inward edge; the current stage's rim is lit and glows, the rest are quiet. The cleanest one-lit ring: on
    consecutive slides the lit rim moves on round the loop ("we are here" in a lifecycle)."""
    rec, c, m, st, lit_i, has_lead = _cycle_frame(spec, ctx, "rim")
    n = len(st)
    cx, cy = (8.75 if has_lead else 6.667), 4.4
    rr = 1.75 if n <= 6 else 1.95
    d = 1.25 if n <= 5 else (1.05 if n <= 6 else 0.9)
    lit = _lit(c)
    angs = [-math.pi / 2 + 2 * math.pi * i / n for i in range(n)]
    ctrs = [(cx + rr * math.cos(a), cy + rr * math.sin(a)) for a in angs]
    plate = glyph(c, Pen().poly(ctrs), name="Cycle Plate", color="000000", role="decor", cut=None, lift=False,
                  fill_raw=fx.linear([("000000" if c.dark else "128461", 0, 22 if c.dark else 10),
                                      ("000000" if c.dark else "128461", 100, 14 if c.dark else 6)], 90),
                  line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=fx.effects(fx.soft_edge(10)))
    plate.fill = None
    discs, rims, nums = [], [], []
    for i, ((px, py), a) in enumerate(zip(ctrs, angs)):
        on = i == lit_i
        face = (fx.linear([("464646", 0, None), ("000000", 100, None)], 90) if c.dark
                else fx.linear([("FFFFFF", 0, None), ("F0F0F0", 100, None)], 90))
        disc = c.shape("ellipse", px - d / 2, py - d / 2, d, d, name=f"Stage {i + 1} Disc", role="panel", fill_raw=face,
                       line_raw=c.line_xml("FFFFFF" if c.dark else "C8C8C8", 0.75, alpha=12 if c.dark else 60),
                       overlap_ok=True, effects_raw=fx.effects(fx.shadow("lg", "000000" if c.dark else "002C28")))
        disc.fill = "1E1E1E" if c.dark else "F7F7F7"
        inward = math.degrees(a) + 180
        ro = d / 2 + 0.05
        rim = glyph(c, glyphs.sector(px, py, ro - 0.11, ro, inward - 70, inward + 70), name=f"Stage {i + 1} Rim",
                    color=lit if on else c.s["brand"], cut=None, lift=False,
                    gradient=[(lit, 0, None), (c.s["brand"], 100, None)] if on else [(c.s["brand"], 0, 60), ("006F53", 100, 50)],
                    angle=math.degrees(a) + 90, line_raw="<a:ln><a:noFill/></a:ln>",
                    effects_raw=fx.effects(fx.glow(lit, 8 * living.strength(c), 40)) if on and c.dark else "")
        num = c.text(px - d / 2, py - d * 0.3, d, d * 0.6, f"{i + 1:02d}", name=f"Stage {i + 1} Number", size=26 if d > 1 else 20,
                     font_role="headline", color=c.accent_text if on else c.s["text"], align="ctr", anchor="ctr",
                     fit=False, autofit=False, container=disc.id)
        discs.append(disc)
        rims.append(rim)
        nums.append(num)
    labels = _cycle_labels(c, st, lit_i, ctrs, d / 2 + 0.08, has_lead, angs)
    centre = c.text(cx - 1.0, cy - 0.35, 2.0, 0.7, spec["center"], name="Cycle Centre", size=14, min_size=11,
                    font_role="body_semibold", color=c.accent_text, align="ctr", anchor="ctr",
                    max_lines=2) if spec.get("center") else None
    m.add(plate, "fade", "after", dur=600, level="subtle")
    for i, (disc, num, lb) in enumerate(zip(discs, nums, labels)):
        m.add(disc, "zoom_fade", "with", delay=120 * i, dur=450, scale_from=0.6, level="subtle")
        m.add(num, "fade", "with", delay=120 * i + 200, dur=300, level="subtle")
        m.add(lb, "fade", "with", delay=120 * i + 260, dur=400, level="subtle")
    for i, rim in enumerate(rims):
        m.add(rim, "wheel", "with", delay=400 + 120 * n + 250 * i, dur=400, level="subtle")
    m.add(centre, "fade", "with", delay=300, dur=500, level="subtle")
    if lit_i is not None:
        living.halo(c, m, discs[lit_i], delay=700 + 120 * n + 250 * n)
    source_line(rec, spec.get("source"))
    return rec


def _cycle_belt(spec: dict, ctx: Ctx):
    """A belt loop (Cycle P2 #104-#109, g7 T1): a band runs round every stage like a pulley belt - hugging each node,
    then crossing on a straight tangent to the next - so the loop reads as one machine in motion. Each stage owns its
    stretch of belt (lit for the current one); graphite nodes sit on top with their numbers, and light runs the belt."""
    rec, c, m, st, lit_i, has_lead = _cycle_frame(spec, ctx, "belt")
    n = len(st)
    cx, cy = (8.75 if has_lead else 6.667), 4.4
    rr = 1.6 if n <= 5 else 1.8
    d = 0.95 if n <= 5 else 0.8
    w = 0.15
    pr = d / 2 + w / 2 + 0.03
    lit = _lit(c)
    angs = [-math.pi / 2 + 2 * math.pi * i / n for i in range(n)]
    ctrs = [(cx + rr * math.cos(a), cy + rr * math.sin(a)) for a in angs]
    # every node is wrapped on its outer side; neighbours are joined by the straight common tangent outside them
    outs = [(math.cos(a), math.sin(a)) for a in angs]
    pens, belt_pts = [], []
    for i in range(n):
        j = (i + 1) % n
        (px, py), (qx, qy) = ctrs[i], ctrs[j]
        ux, uy = qx - px, qy - py
        ln = math.hypot(ux, uy)
        nx, ny = uy / ln, -ux / ln                    # the normal that points away from the ring's centre
        if (nx * outs[i][0] + ny * outs[i][1]) < 0:
            nx, ny = -nx, -ny
        t0 = math.degrees(math.atan2(ny, nx))         # leave node i where the outer tangent touches it
        # arrive from the previous node's tangent
        h = (i - 1) % n
        (hx, hy) = ctrs[h]
        vx, vy = px - hx, py - hy
        lv = math.hypot(vx, vy)
        mx, my = vy / lv, -vx / lv
        if (mx * outs[i][0] + my * outs[i][1]) < 0:
            mx, my = -mx, -my
        s0 = math.degrees(math.atan2(my, mx))
        while t0 < s0:
            t0 += 360
        pen = Pen().arc(px, py, pr, s0, t0)
        pen.line((qx + nx * pr, qy + ny * pr))
        pens.append(pen)
    bands, nodes, nums = [], [], []
    for i, pen in enumerate(pens):
        on = i == lit_i
        a, b = (lit, c.s["brand"]) if on else (c.s["brand"], "006F53")
        bands.append(stroke(c, pen, name=f"Stage {i + 1} Belt", color=a, width=w * 72, gradient=[(a, 0, None), (b, 100, None)],
                            angle=math.degrees(angs[i]) + 90, cap="flat", role="decor", glow=6 if on else 0))
    for i, (px, py) in enumerate(ctrs):
        on = i == lit_i
        face = (fx.linear([("464646", 0, None), ("000000", 100, None)], 90) if c.dark
                else fx.linear([("FFFFFF", 0, None), ("F0F0F0", 100, None)], 90))
        node = c.shape("ellipse", px - d / 2, py - d / 2, d, d, name=f"Stage {i + 1} Node", role="panel", fill_raw=face,
                       line_raw=c.line_xml(lit if on else ("FFFFFF" if c.dark else "C8C8C8"), 1.0 if on else 0.75,
                                           alpha=90 if on else (12 if c.dark else 60)),
                       overlap_ok=True, effects_raw=fx.effects(fx.shadow("lg", "000000" if c.dark else "002C28")))
        node.fill = "1E1E1E" if c.dark else "F7F7F7"
        nums.append(c.text(px - d / 2, py - d * 0.3, d, d * 0.6, f"{i + 1:02d}", name=f"Stage {i + 1} Number", size=20,
                           font_role="headline", color=c.accent_text if on else c.s["text"], align="ctr", anchor="ctr",
                           fit=False, autofit=False, container=node.id))
        nodes.append(node)
    labels = _cycle_labels(c, st, lit_i, ctrs, pr + w / 2 + 0.06, has_lead, angs, top_above=True)
    centre = c.text(cx - 1.0, cy - 0.35, 2.0, 0.7, spec["center"], name="Cycle Centre", size=14, min_size=11,
                    font_role="body_semibold", color=c.accent_text, align="ctr", anchor="ctr",
                    max_lines=2) if spec.get("center") else None
    for i, (band, node, num, lb) in enumerate(zip(bands, nodes, nums, labels)):
        d0 = 300 * i
        m.add(band, "wipe", "after" if i == 0 else "with", delay=0 if i == 0 else d0, dur=450, direction="left",
              level="subtle")
        m.add(node, "zoom_fade", "with", delay=d0 + 250, dur=300, scale_from=0.5, level="subtle")
        m.add(num, "fade", "with", delay=d0 + 400, dur=250, level="subtle")
        m.add(lb, "fade", "with", delay=d0 + 450, dur=400, level="subtle")
    m.add(centre, "fade", "with", delay=300 * n, dur=500, level="subtle")
    whole = glyphs.to_living(pens[0])
    for pen in pens[1:]:
        whole = whole.then(glyphs.to_living(pen))
    living.packets(c, m, whole, name="Belt Light", size=0.1, tail=3, speed=1.6, t0=0.05, loop=True,
                   delay=300 * n + 400)
    if lit_i is not None:
        living.halo(c, m, nodes[lit_i], delay=300 * n + 200)
    source_line(rec, spec.get("source"))
    return rec


def _knot_leg(S, E, P, r, far):
    """The loop for one stage: from S near the centre, on a tangent to the circle (P, r), round its far side and back
    on a tangent to E. Returns (t1, t2, direction) in degrees for the arc between the tangent points."""
    def tangents(Q):
        dx, dy = Q[0] - P[0], Q[1] - P[1]
        d = math.hypot(dx, dy)
        base, off = math.atan2(dy, dx), math.acos(min(1.0, r / d))
        return [base + off, base - off]
    best = None
    for t1 in tangents(S):
        T1 = (P[0] + r * math.cos(t1), P[1] + r * math.sin(t1))
        d1 = 1 if (T1[0] - S[0]) * -math.sin(t1) + (T1[1] - S[1]) * math.cos(t1) > 0 else -1
        for t2 in tangents(E):
            T2 = (P[0] + r * math.cos(t2), P[1] + r * math.sin(t2))
            d2 = 1 if (E[0] - T2[0]) * -math.sin(t2) + (E[1] - T2[1]) * math.cos(t2) > 0 else -1
            if d1 != d2:
                continue
            span = ((t2 - t1) * d1) % (2 * math.pi)
            through = ((far - t1) * d1) % (2 * math.pi) < span        # the arc passes the loop's far side
            if through and (best is None or span > best[0]):
                best = (span, math.degrees(t1), math.degrees(t1) + math.degrees(span) * d1)
    return best


def _cycle_knot(spec: dict, ctx: Ctx):
    """A loop knot (Cycle P1 #122-#127, g7 T3): every stage is one teardrop loop of thick gradient stroke, and the
    legs of neighbouring loops cross at the centre, so the stages read as one inseparable fabric - the single-pass
    engine, the converged platform. Drawn for three, five or six stages only: four curled loops round a centre are
    never drawn (they can read as a forbidden symbol), so four stages fall back to lit-edge discs."""
    st0 = spec["stages"]
    if len(st0) in (4,) or not 3 <= len(st0) <= 6:
        ctx.warnings.append(f"slide {ctx.slide_no}: cycle knot takes 3, 5 or 6 stages - drawn as lit-edge discs")
        return _cycle_rim(spec, ctx)
    rec, c, m, st, lit_i, has_lead = _cycle_frame(spec, ctx, "knot")
    n = len(st)
    cx, cy = (8.75 if has_lead else 6.667), 4.35
    dist = 1.75 if n == 3 else 1.5
    r = {3: 0.78, 5: 0.54, 6: 0.48}[n]
    width = 0.14
    cols = ramp(c, n, lit_i)
    lit = _lit(c)
    loops, eyes, labels, pens = [], [], [], []
    for i, s_ in enumerate(st):
        th = math.radians(-90 + 360 * i / n)
        half = math.pi / n
        P = (cx + dist * math.cos(th), cy + dist * math.sin(th))
        S = (cx + 0.35 * math.cos(th - half), cy + 0.35 * math.sin(th - half))
        E = (cx + 0.35 * math.cos(th + half), cy + 0.35 * math.sin(th + half))
        leg = _knot_leg(S, E, P, r, th)
        if leg is None:
            continue
        _, a1, a2 = leg
        T1 = (P[0] + r * math.cos(math.radians(a1)), P[1] + r * math.sin(math.radians(a1)))
        pen = Pen().move(S).line(T1)
        pen.arc(P[0], P[1], r, a1, a2)
        pen.line(E)
        pens.append(pen)
        on = i == lit_i
        a, b = (lit, c.s["brand"]) if on else (cols[i], mix(cols[i], "000000", 0.0))
        loops.append(stroke(c, pen, name=f"Stage {i + 1} Loop", color=a, width=width * 72, cap="rnd", role="decor",
                            gradient=[(a, 0, None), (cols[i] if not on else c.s["brand"], 100, 80)],
                            angle=math.degrees(th) + 90, glow=6 if on else 0))
        ic = _icon_or_none(c, s_.get("icon") or s_["title"], P[0] - 0.2, P[1] - 0.2, 0.4, s_["title"],
                           f"Stage {i + 1} Icon")
        if ic is None:
            ic = c.text(P[0] - 0.3, P[1] - 0.2, 0.6, 0.4, f"{i + 1:02d}", name=f"Stage {i + 1} Number", size=14,
                        font_role="body_bold", color=c.accent_text if on else c.s["text"], align="ctr", anchor="ctr",
                        fit=False, autofit=False)
        eyes.append(ic)
    # the last loop passes under the first: the start of the first leg is drawn again on top
    if pens:
        S0 = pens[0].cmds[0][1]
        T0 = pens[0].cmds[1][1]
        k = min(1.0, 0.4 / max(0.01, math.dist(S0, T0)))
        top_leg = Pen().move(S0).line((S0[0] + (T0[0] - S0[0]) * k, S0[1] + (T0[1] - S0[1]) * k))
        a0 = lit if lit_i == 0 else cols[0]
        over = stroke(c, top_leg, name="Stage 1 Over", color=a0, width=width * 72, cap="flat", role="decor")
    ctrs = [(cx + dist * math.cos(math.radians(-90 + 360 * i / n)), cy + dist * math.sin(math.radians(-90 + 360 * i / n)))
            for i in range(n)]
    angs = [math.radians(-90 + 360 * i / n) for i in range(n)]
    labels = _cycle_labels(c, st, lit_i, ctrs, r + width / 2 + 0.06, has_lead, angs, top_above=True)
    centre = c.text(cx - 1.4, cy + dist + r + 0.5, 2.8, 0.4, spec["center"], name="Cycle Centre", size=14, min_size=11,
                    font_role="body_semibold", color=c.accent_text, align="ctr", max_lines=1) \
        if spec.get("center") and n != 3 else None
    for i, (lp, ic, lb) in enumerate(zip(loops, eyes, labels)):
        d0 = 450 * i
        m.add(lp, "wipe", "after" if i == 0 else "with", delay=0 if i == 0 else d0, dur=600,
              direction=["top", "right", "bottom", "left", "top", "right"][i % 6], level="subtle")
        m.add(ic, "fade", "with", delay=d0 + 450, dur=350, level="subtle")
        m.add(lb, "fade", "with", delay=d0 + 500, dur=400, level="subtle")
    if pens:
        m.add(over, "fade", "with", delay=450 * (n - 1) + 300, dur=200)
        whole = glyphs.to_living(pens[0])
        for pen in pens[1:]:
            whole = whole.then(glyphs.to_living(pen))
        living.packets(c, m, whole, name="Knot Light", size=0.1, tail=3, speed=1.6, t0=0.1, loop=True,
                       delay=450 * n + 300)
    m.add(centre, "fade", "with", delay=450 * n, dur=500, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def cycle(spec: dict, ctx: Ctx, variant: str):
    if variant == "knot":
        return _cycle_knot(spec, ctx)
    if variant == "rim":
        return _cycle_rim(spec, ctx)
    if variant == "belt":
        return _cycle_belt(spec, ctx)
    if variant == "iso":
        return _cycle_iso(spec, ctx)
    if variant == "infinity":
        return _cycle_infinity(spec, ctx)
    if variant == "dish":
        return _cycle_dish(spec, ctx)
    rec = ctx.deck.add("cycle", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {**spec}, w=5.6, max_lines=3)
    st = clamp_items(spec["stages"], 3, 6, ctx, "cycle.stages")
    n = len(st)
    if variant == "swirl" and n == 4:
        variant = "aperture"       # four rotationally symmetric curled blades read as a forbidden symbol: never drawn
    cx, cy, r = 8.75, 4.08, 1.72
    frame_motion(m, kicker, head)
    lead = c.text(L, 2.6, 4.2, 3.4, spec["lead"], name="Cycle Lead", size=18, min_size=14, color=c.s["text_secondary"],
                  line_spacing=1.25) if spec.get("lead") else None
    m.add(lead, "fade", "after", dur=500)
    lit_i = next((i for i, s in enumerate(st) if s.get("highlight")), None)
    cols = ramp(c, n, lit_i)
    if variant == "aperture":
        pens = glyphs.iris(cx, cy, r, n, hole=0.4)
        hole_r = r * 0.4 * math.cos(math.pi / n)
    else:
        pens = glyphs.swirl(cx, cy, r, n, hole=0.27)
        hole_r = r * 0.27
    blades, labels = [], []
    for i, (pen, s) in enumerate(zip(pens, st)):
        blades.append(glyph(c, pen, name=f"Stage {i + 1} Blade", color=cols[i], cut=3.0, glow=i == lit_i, angle=45))
        mid = -90 + 360 * (i + 0.5) / n + (12 if variant == "aperture" else 0)
        lx, ly = polar(cx, cy, r + 0.38, mid)
        lw = 2.1
        cs = math.cos(math.radians(mid))
        bottom = abs(cs) <= 0.3 and math.sin(math.radians(mid)) > 0
        if bottom:                       # the label beside the lowest blade, clear of the footer
            cs = 1.0
            lx, ly = cx + 0.45, cy + r - 0.05
        x = lx if cs > 0.3 else (lx - lw if cs < -0.3 else lx - lw / 2)
        x = min(max(x, 5.0), R - lw)
        y = ly - 0.3 if abs(cs) > 0.3 else ly - 0.55
        labels.append(c.text(x, y, lw, 0.6, s["title"], name=f"Stage {i + 1} Label", size=16, min_size=12,
                             font_role="body_semibold", color=c.accent_text if i == lit_i else c.s["text"],
                             align="l" if cs > 0.3 else ("r" if cs < -0.3 else "ctr"), anchor="ctr", max_lines=2))
    centre = None
    if spec.get("center"):
        # the caption sits on the hole itself: a disc in the surface colour, so it reads against what is behind it
        hole = c.shape("ellipse", cx - hole_r * 0.98, cy - hole_r * 0.98, hole_r * 1.96, hole_r * 1.96, name="Cycle Hole",
                       role="panel", fill=glyphs.cut_color(c) if c.dark else "FFFFFF", overlap_ok=True)
        cw_ = hole_r * 1.6
        centre = c.text(cx - cw_ / 2, cy - hole_r * 0.7, cw_, hole_r * 1.4, spec["center"], name="Cycle Center", size=14,
                        min_size=10.5, font_role="headline", align="ctr", anchor="ctr", max_lines=3, container=hole.id)
    else:
        centre = c.ring(cx, cy, hole_r * 1.25, name="Cycle Ring", role="ring")[0]
    # motion: blades land clockwise on the 250 ms beat with their labels; light circles the rim forever
    for i, (b, lab) in enumerate(zip(blades, labels)):
        m.add(b, "zoom_fade", "after" if i == 0 else m.step if ctx.trigger == "click" else "with",
              delay=0 if (i == 0 or ctx.trigger == "click") else 250 * i, dur=500, scale_from=0.85, level="subtle")
        m.add(lab, "fade", "with", delay=200, dur=400, level="subtle")
    m.add(centre, "zoom_fade", "after", dur=500, scale_from=0.6, level="subtle")
    living.packets(c, m, living.circle(cx, cy, r + 0.09, start_deg=-90), name="Cycle Comet", size=0.15, tail=3,
                   speed=1.3, count=2 if m.on("cinematic") else 1, t0=0.1, delay=300)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ timeline: wave
def timeline(spec: dict, ctx: Ctx, variant: str):
    rec = ctx.deck.add("timeline", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ev = clamp_items(spec["events"], 3, 7, ctx, "timeline.events")
    n = len(ev)
    ly = (top + BOTTOM) / 2 + 0.05
    x0, x1 = L + 0.55, R - 0.55
    step = (x1 - x0) / (n - 1)
    xs = [x0 + step * i for i in range(n)]
    amp = 0.42
    # one line through every event, swinging above and below between them
    pen = Pen().move((L, ly)).line((xs[0], ly))
    for i in range(n - 1):
        up = -1 if i % 2 == 0 else 1
        a, b = xs[i], xs[i + 1]
        pen.cubic((a + step * 0.28, ly + up * amp * 1.33), (b - step * 0.28, ly + up * amp * 1.33), (b, ly))
    pen.line((R, ly))
    lit = _lit(c)
    wave = stroke(c, pen, name="Timeline Wave", color=lit, width=2.4, gradient=[(c.s["brand"], 0, None), (lit, 100, None)],
                  angle=0, glow=4 * living.strength(c))
    tw = min(2.5, step * 1.05)
    nodes = []
    for i, e in enumerate(ev):
        x = xs[i]
        bx = min(max(x - tw / 2, L), R - tw)           # the end events' words stay inside the margins
        al = "l" if bx == L and x - tw / 2 < L else ("r" if bx == R - tw and x + tw / 2 > R else "ctr")
        hl = e.get("highlight")
        dot = c.ring(x, ly, 0.34, name=f"Event {i + 1} Dot", kind="disc", color=lit if hl else c.s["brand"], role="diagram",
                     overlap_ok=False)[0]
        # each event's words sit on the side its neighbouring swings leave free
        above = i % 2 == 1
        if i == 0:
            above = False
        dh = 0.45
        th = min(0.8, _h(e["title"], "body_semibold", 15, tw))
        xh = _h(e.get("text"), "body", 12, tw) if e.get("text") else 0
        if above:
            yb = ly - amp - 0.22
            text = c.text(bx, yb - min(xh, 0.95), tw, min(xh, 0.95), e["text"], name=f"Event {i + 1} Text", size=12,
                          min_size=10.5, color=c.s["text_secondary"], align=al, anchor="b", max_lines=4) if e.get("text") else None
            yt = (text.y if text else yb) - th - 0.04
            title = c.text(bx, yt, tw, th, e["title"], name=f"Event {i + 1} Title", size=15, min_size=11,
                           font_role="body_semibold", align=al, anchor="b", max_lines=2)
            date = c.text(bx, yt - dh, tw, dh, e["date"], name=f"Event {i + 1} Date", size=22, min_size=15,
                          font_role="headline", color=c.s["accent"], align=al, anchor="b", max_lines=1)
        else:
            yt = ly + amp + 0.18
            date = c.text(bx, yt, tw, dh, e["date"], name=f"Event {i + 1} Date", size=22, min_size=15,
                          font_role="headline", color=c.s["accent"], align=al, max_lines=1)
            title = c.text(bx, yt + dh + 0.02, tw, th, e["title"], name=f"Event {i + 1} Title", size=15, min_size=11,
                           font_role="body_semibold", align=al, max_lines=2)
            text = c.text(bx, title.y + title.text_h + 0.06, tw, min(xh, BOTTOM - (title.y + title.text_h + 0.06)),
                          e["text"], name=f"Event {i + 1} Text", size=12, min_size=10.5, color=c.s["text_secondary"],
                          align=al, max_lines=4) if e.get("text") else None
        nodes.append((dot, date, title, text, hl))
    m.add(wave, "wipe", "after", dur=1400, direction="left", level="subtle")
    for i, (dot, date, title, text, hl) in enumerate(nodes):
        t = int(1400 * (dot.x - L) / CW)
        m.add(dot, "zoom_fade", "with", delay=t, dur=350, scale_from=0.2, level="subtle")
        m.add(date, "fade", "with", delay=t + 100, dur=400, level="subtle")
        m.add(title, "float_up", "with", delay=t + 160, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=t + 240, dur=400)
        if hl:
            living.halo(c, m, dot, delay=t + 400)
    living.packets(c, m, glyphs.to_living(pen), name="Timeline Light", size=0.13, tail=2, speed=2.0, rest=800, t0=0.1,
                   delay=1500)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ roadmap: road
def roadmap(spec: dict, ctx: Ctx, variant: str):
    rec = ctx.deck.add("roadmap", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ph = clamp_items(spec["phases"], 2, 4, ctx, "roadmap.phases")
    n = len(ph)
    current = spec.get("current")
    ly = (top + BOTTOM) / 2 + 0.05
    amp = 1.05
    slot = CW / n
    ms_x = [L + slot * (i + 0.5) for i in range(n)]
    # the road swings between the milestones: down, up, down ... and leaves the slide on the right
    rise = lambda x: 0.42 - 0.84 * (x - L) / CW          # noqa: E731 - the road climbs left to right, as progress does
    steps = spec.get("shape") == "steps"
    switch = spec.get("shape") == "switchback"
    if switch:
        # a hairpin road down the left half (Timeline #17, #18, #53, #69): one run per phase, read top to bottom, the
        # phase's words in a column beside its run
        xa, xb = L + 0.3, L + 5.4
        gap = min(1.35, (BOTTOM - top - 0.95) / max(1, n - 1))
        y_top = (top + BOTTOM) / 2 - gap * (n - 1) / 2 + 0.05
        ys = [y_top + i * gap for i in range(n)]
        corners = [(L - 0.1, ys[0])]
        for i in range(n - 1):
            xe = xb if i % 2 == 0 else xa
            corners += [(xe, ys[i]), (xe, ys[i + 1])]
        corners.append((L - 0.1 if (n - 1) % 2 else xb + 0.2, ys[-1]))
        fp = living.fillet(corners, radius=gap / 2 * 0.98)
        road = Pen().move(fp.start)
        for c1, c2, q in fp.segs:
            road.cubic(c1, c2, q)
        ms_x = [xb - gap / 2 - 0.65] * n
        pts = [corners[0]] + list(zip(ms_x, ys)) + [corners[-1]]
    elif steps:
        # a stair that climbs left to right (Timeline #2, #67): a tread per phase, rounded risers between them, the
        # phase's words under its tread
        lo, hi = BOTTOM - 1.6, top + 0.5
        ys = [lo - i * (lo - hi) / max(1, n - 1) for i in range(n)]
        corners = [(L - 0.1, ys[0])]
        for i in range(n - 1):
            xr = (ms_x[i] + ms_x[i + 1]) / 2
            corners += [(xr, ys[i]), (xr, ys[i + 1])]
        corners.append((R + 0.1, ys[-1]))
        fp = living.fillet(corners, radius=0.3)
        road = Pen().move(fp.start)
        for c1, c2, q in fp.segs:
            road.cubic(c1, c2, q)
        pts = [corners[0]] + list(zip(ms_x, ys)) + [corners[-1]]
    else:
        pts = [(L - 0.1, ly + rise(L) + amp * 0.3)]
        for i, x in enumerate(ms_x):
            pts.append((x, ly + rise(x) + (amp if i % 2 else -amp) * 0.5))
        pts.append((R + 0.1, ly + rise(R) - amp * 0.2))
        road = glyphs.smooth_path(pts, tension=0.9)
    grooved = variant == "groove" or c.relief            # pressed into the surface (Neumorphic v2 #48, #56)
    rec.meta["variant"] = "switchback" if switch else ("groove" if grooved else "road")
    if grooved:
        from .relief import button, groove
        strokes = [groove(c, road, 0.3, name="Groove")]
    else:
        strokes = [stroke(c, road, name="Road Rim", color=c.s["brand"], width=32, alpha=45 if c.dark else 60, role="decor"),
                   stroke(c, road, name="Road", color=c.s["panel"] if c.dark else "464646", width=26, role="decor"),
                   stroke(c, road, name="Road Line", color="FFFFFF", width=1.75, alpha=70, dash="dash", role="decor")]
        for e in strokes:
            e.meta["road"] = True
    path = glyphs.to_living(road)
    lit = _lit(c)
    chips, cards = [], []
    card_w = min(3.4, slot * 1.55 if n > 2 else 5.4)
    # where the words may not go: the road's band (its rim and the air beside it) and the other phases' sockets
    along = [path.at(k / 300) for k in range(301)]
    band = (0.15 if grooved else 0.222) + 0.08
    sockets = [(px - 0.52, py - 0.32, px + 0.52, py + 0.32) for px, py in pts[1:-1]]
    taken: list = []
    for i, p in enumerate(ph):
        x, y = pts[i + 1]
        cur = current is not None and current == i + 1
        done = current is not None and i + 1 < current
        if grooved:
            state = "current" if cur else ("done" if done or current is None else "future")
            sock, well_, face, lab = button(c, x, y, 1.0, 0.6, p["label"], state=state, name=f"Phase {i + 1}")
            chip = face or well_
        else:
            sock = c.shape("roundRect", x - 0.5, y - 0.3, 1.0, 0.6, name=f"Phase {i + 1} Socket", role="panel",
                           fill=glyphs.cut_color(c) if c.dark else "FFFFFF", adj={"adj": 30000}, line=c.s["panel_line"],
                           line_w=0.75, overlap_ok=True)
            fill = lit if cur else ("006F53" if done or current is None else c.s["panel"])
            chip = c.shape("roundRect", x - 0.42, y - 0.22, 0.84, 0.44, name=f"Phase {i + 1} Chip", role="panel", fill=fill,
                           adj={"adj": 26000}, overlap_ok=True, container=sock.id,
                           effects_raw=fx.effects(fx.glow(lit, 7 * living.strength(c), 34)) if cur and c.dark else None)
            lab = c.text(x - 0.42, y - 0.22, 0.84, 0.44, p["label"], name=f"Phase {i + 1} Label", size=12, min_size=10.5,
                         font_role="body_bold", color=c.ink(fill) if (cur or done or current is None) else c.s["text"],
                         align="ctr", anchor="ctr", max_lines=1, container=chip.id)
        chips.append((sock, chip, lab, cur))
        if switch:
            cards.append(_switch_words(c, p, i, xb + 0.6, y))
            continue
        # the phase's words: above the road where it dips, below where it rises
        above = False if steps else y > ly + rise(x)
        cx_ = min(max(x - card_w / 2, L), R - card_w)
        items = p.get("items", [])[:4]
        # the words at full size, or a size down when that is what it takes to keep them off the road
        for sz in ((13, 22, 14), (12, 18, 12)):
            # the items share a line when they fit on one; otherwise each takes its own, so no line breaks inside an
            # item (2.0: "One plant at a time · Existing / network kept as the fallback")
            body = "  ·  ".join(items) if items else ""
            if body and textfit.width_pt(plain(body), "body", sz[2]) / PT_PER_IN > card_w:
                body = "\n".join(items)
            body_lines = len(textfit.wrap(plain(body), "body", sz[2], card_w * PT_PER_IN)) if body else 0
            parts = [(p.get("timeframe"), 0.32 if sz[0] > 12 else 0.29),
                     (p.get("title"), min(0.72 * sz[1] / 22, _h(p.get("title"), "headline", sz[1], card_w, 1.05) + 0.04)),
                     (body, min(1.05, _h(body, "body", sz[2], card_w) + 0.04))]
            total = sum(h for t_, h in parts if t_) + 0.06 * (sum(1 for t_, _ in parts if t_) - 1)
            y0, cx_w, clear, boxes = _road_words(parts, sz, card_w, cx_, x, y, above, total, top, along, band,
                                                 sockets[:i] + sockets[i + 1:], taken)
            if clear:
                break
        taken.extend(boxes)
        block = []
        for k, (t_, h) in enumerate(parts):
            if not t_:
                continue
            if k == 0:
                block.append(c.text(cx_w, y0, card_w, h, t_, name=f"Phase {i + 1} When", size=sz[0],
                                    font_role="body_semibold", color=c.accent_text, max_lines=1, align="ctr"))
            elif k == 1:
                block.append(c.text(cx_w, y0, card_w, h, t_, name=f"Phase {i + 1} Title", size=sz[1], min_size=14,
                                    font_role="headline", align="ctr", max_lines=2, line_spacing=1.05))
            else:
                block.append(c.text(cx_w, y0, card_w, h, t_, name=f"Phase {i + 1} Items", size=sz[2], min_size=10.5,
                                    color=c.s["text_secondary"], align="ctr", max_lines=max(3, body_lines)))
            y0 += h + 0.06
        cards.append(block)
    for k, e in enumerate(strokes):
        m.add(e, "wipe", "after" if k == 0 else "with", delay=80 * k, dur=1600, direction="top" if switch else "left",
              level="subtle" if k < 2 else "standard")
    for i, ((sock, chip, lab, cur), block) in enumerate(zip(chips, cards)):
        t = int(1600 * i / n) if switch else int(1600 * (chip.x - L) / CW)
        m.add(sock, "zoom_fade", "with", delay=t, dur=400, scale_from=0.6, level="subtle")
        m.add(chip, "zoom_fade", "with", delay=t + (250 if grooved else 80), dur=400, scale_from=0.85 if grooved else 0.6,
              level="subtle")
        m.add(lab, "fade", "with", delay=t + (320 if grooved else 150), dur=300, level="subtle")
        m.stagger(block, "float_up", first="with", gap=90, dur=450, level="subtle")
        if cur:
            living.halo(c, m, chip, prst="roundRect", adj={"adj": 26000}, delay=t + 500)
    living.packets(c, m, path, name="Road Light", size=0.14, tail=2, speed=1.8, rest=900, t0=0.05, delay=1800)
    source_line(rec, spec.get("source"))
    return rec


def _road_words(parts, sizes, card_w, cx_, x, y, above, total, top, along, band, others, taken):
    """Where a road phase's words stand: (top, left of the card, clear of everything?, the lines' boxes). On their
    usual side of the road first, as near it as they may sit and moved away from it until every line clears the
    road's band, the other phases' sockets and the words already placed; then on the other side; then nudged
    sideways. With no clear place anywhere, the one that comes nearest (2.0: a title sat on the road's dashed line,
    and QA passed it)."""
    lines = []                                     # each part's set lines, centred in the card: (offset, height, width)
    off = 0.0
    for k, (t_, h) in enumerate(parts):
        if not t_:
            continue
        role, pt = ("body_semibold", "headline", "body")[k], sizes[k]
        w = max(textfit.advance_pt(q, role, pt) for q in textfit.wrap(plain(t_), role, pt, card_w * PT_PER_IN))
        lines.append((off, h, min(card_w, w / PT_PER_IN + 0.06)))
        off += h + 0.06

    def boxes(y0, cx):
        mid = cx + card_w / 2
        return [(mid - w / 2, y0 + o, mid + w / 2, y0 + o + h) for o, h, w in lines]

    def air(bs) -> float:
        """The least room between these lines and anything they must keep off (below 0: they overlap it)."""
        worst = min(math.hypot(max(b[0] - qx, 0, qx - b[2]), max(b[1] - qy, 0, qy - b[3])) - band
                    for b in bs for qx, qy in along)
        for o in others + taken:
            for b in bs:
                worst = min(worst, max(o[0] - b[2], b[0] - o[2], o[1] - b[3], b[1] - o[3]) - 0.06)
        return worst

    best = None
    for dx in (0.0, 0.45, -0.45, 0.9, -0.9):
        cx = min(max(cx_ + dx, L), R - card_w)
        for side in (above, not above):
            base = (y - 0.6 - total) if side else (y + 0.6)
            for k in range(-4, 17):                    # a little toward the road, then up to 1.6in away from it
                y0 = base - 0.1 * k if side else base + 0.1 * k
                if y0 < top + 0.05 or y0 + total > BOTTOM:
                    continue
                room = air(boxes(y0, cx))
                cost = abs(k) * 0.1 + (0.3 if k < 0 else 0) + (0.6 if side != above else 0) + abs(dx)
                key = (room < 0, cost if room >= 0 else -room)
                if best is None or key < best[0]:
                    best = (key, y0, cx)
        if best is not None and not best[0][0]:
            break
    if best is None:                                   # no height on either side keeps the words on the slide
        y0 = max(y - 0.6 - total, top + 0.05) if above else min(y + 0.6, BOTTOM - total)
        best = ((True, 0.0), y0, cx_)
    (blocked, _), y0, cx = best
    return y0, cx, not blocked, boxes(y0, cx)


def _switch_words(c, p: dict, i: int, x0: float, y: float) -> list:
    """A switchback phase's words, left-aligned in the column beside the road and centred on its run."""
    w = R - x0
    items = "  ·  ".join(p.get("items", [])[:4])
    title = p.get("title") or ""
    parts = [(p.get("timeframe"), "When", 0.3), (title, "Title", _h(title, "headline", 20, w, 1.05) + 0.06),
             (items, "Items", _h(items, "body", 13.5, w, 1.1) + 0.04)]
    parts = [q for q in parts if q[0]]
    total = sum(h for _, _, h in parts) + 0.04 * (len(parts) - 1)
    y0 = y - total / 2
    block = []
    for t_, kind, h in parts:
        if kind == "When":
            block.append(c.text(x0, y0, w, h, t_, name=f"Phase {i + 1} When", size=12.5, font_role="body_semibold",
                                color=c.accent_text, max_lines=1))
        elif kind == "Title":
            block.append(c.text(x0, y0, w, h, t_, name=f"Phase {i + 1} Title", size=20, min_size=14, font_role="headline",
                                max_lines=1, line_spacing=1.05))
        else:
            block.append(c.text(x0, y0, w, h, t_, name=f"Phase {i + 1} Items", size=13.5, min_size=10.5, line_spacing=1.1,
                                color=c.s["text_secondary"], max_lines=2))
        y0 += h + 0.04
    return block


# ------------------------------------------------------------------ process: serpentine
def process_serpentine(spec: dict, ctx: Ctx):
    """A folded ribbon (Timeline 21 #77, 28 #24, g6 technique 5): the steps run as one ribbon up and down the slide,
    a column per step joined by hairpin turns - each turn folds, shown by a darker inner band - with a numbered puck
    where each step begins and its words in the open ground beside its column. The ribbon draws step by step, then
    light runs its whole length."""
    rec = ctx.deck.add("process", "Title Only")
    rec.meta["variant"] = "serpentine"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    steps = clamp_items(spec["steps"], 3, 6, ctx, "process.steps")
    n = len(steps)
    lit = _lit(c)
    hl = next((i for i, st in enumerate(steps) if st.get("highlight")), None)
    cols = ramp(c, n, hl)
    bw = 0.46
    text_w = 2.3
    sp = min(2.7, (CW - 0.45 - text_w) / (n - 1))      # a few steps keep tight turns and sit centred
    span_ = 0.3 + sp * (n - 1) + bw / 2 + 0.2 + text_w
    x_start = L + 0.3 + max(0.0, (CW - span_) / 2)
    xs = [x_start + i * sp for i in range(n)]
    ry = 0.5
    yt, yb = top + 0.35 + ry, BOTTOM - 0.1 - ry
    segs, folds, pucks, blocks = [], [], [], []
    whole = None
    # every step's words start on one line: centred one by one, a step with a shorter text sat lower (1.26)
    dims = []
    for i, st in enumerate(steps):
        tx = xs[i] + bw / 2 + 0.2
        tw = min(text_w if i == n - 1 else sp - bw - 0.35, R - tx)
        dims.append((tx, tw, _h(st["title"], "body_semibold", 16, tw, 1.05) + 0.04,
                     _h(st.get("text"), "body", 12.5, tw, 1.15) + 0.04 if st.get("text") else 0))
    block_top = (yt + yb) / 2 - max(th + bh for _, _, th, bh in dims) / 2
    for i in range(n):
        up = i % 2 == 0
        y0, y1 = (yb, yt) if up else (yt, yb)
        pen = Pen().move((xs[i], y0)).line((xs[i], y1))
        if i < n - 1:
            mx = (xs[i] + xs[i + 1]) / 2
            if up:
                pen.arc(mx, yt, sp / 2, 180, 360, ry=ry)          # over the top
            else:
                pen.arc(mx, yb, sp / 2, 180, 0, ry=ry)            # under the bottom
            fold = Pen().arc(mx, yt if up else yb, sp / 2 - bw / 4, 180, 360 if up else 0, ry=ry - bw / 4)
            folds.append(stroke(c, fold, name=f"Step {i + 1} Fold", color="000000", width=bw * 36, alpha=22 if c.dark else 14,
                                role="decor", cap="flat"))
        a, b = (lit, c.s["brand"]) if i == hl else (cols[i], cols[i])
        # the ribbon ends round: cut square past its last column it read as a stub (1.26)
        segs.append(stroke(c, pen, name=f"Step {i + 1} Ribbon", color=a, width=bw * 72,
                           cap="rnd" if i == n - 1 else "flat", role="decor",
                           gradient=[(a, 0, None), (b, 100, 82)], angle=90 if up else 270, glow=6 if i == hl else 0))
        path = glyphs.to_living(pen)
        whole = path if whole is None else whole.then(path)
        # the step's number where it begins, its words beside the column
        py = y0 + (-0.05 if up else 0.05)
        pd = 0.52
        puck = c.shape("ellipse", xs[i] - pd / 2, py - pd / 2, pd, pd, name=f"Step {i + 1} Puck", role="panel",
                       fill_raw=fx.linear([("464646", 0, None), ("000000", 100, None)], 90) if c.dark
                       else fx.linear([("FFFFFF", 0, None), ("F0F0F0", 100, None)], 90),
                       line_raw=c.line_xml(lit if i == hl else c.s["brand"], 1.25), overlap_ok=True,
                       effects_raw=fx.effects(fx.shadow("md", "000000" if c.dark else "002C28")))
        puck.fill = "1E1E1E" if c.dark else "F7F7F7"
        num = c.text(xs[i] - pd / 2, py - pd / 2, pd, pd, f"{i + 1:02d}", name=f"Step {i + 1} Number", size=13,
                     font_role="body_bold", color=c.accent_text if i == hl else c.s["text"], align="ctr", anchor="ctr",
                     fit=False, autofit=False, container=puck.id)
        st = steps[i]
        tx, tw, th, bh = dims[i]
        ty = block_top
        t1 = c.text(tx, ty, tw, th, st["title"], name=f"Step {i + 1} Title", size=16, min_size=12, font_role="body_semibold",
                    color=c.accent_text if i == hl else c.s["text"], max_lines=2, line_spacing=1.05)
        t2 = c.text(tx, ty + th, tw, bh, st["text"], name=f"Step {i + 1} Text", size=12.5, min_size=10.5,
                    color=c.s["text_secondary"], max_lines=4, line_spacing=1.15) if st.get("text") else None
        pucks.append((puck, num))
        blocks.append((t1, t2))
    c.behind_content(*segs)
    for k, sg in enumerate(segs):
        trig = "after" if k == 0 else (m.step if ctx.trigger == "click" else "with")
        d0 = 0 if (k == 0 or ctx.trigger == "click") else 650 * k
        m.add(sg, "wipe", trig, delay=d0, dur=650, direction="bottom" if k % 2 == 0 else "top", level="subtle")
        if k < len(folds):
            m.add(folds[k], "fade", "with", delay=(0 if ctx.trigger == "click" else d0) + 450, dur=300)
        puck, num = pucks[k]
        t1, t2 = blocks[k]
        base = 0 if ctx.trigger == "click" else d0
        m.add(puck, "zoom_fade", "with", delay=base + 100, dur=350, scale_from=0.4, level="subtle")
        m.add(num, "fade", "with", delay=base + 200, dur=250, level="subtle")
        m.add(t1, "fade", "with", delay=base + 250, dur=400, level="subtle")
        m.add(t2, "fade", "with", delay=base + 330, dur=400)
    living.packets(c, m, whole, name="Ribbon Light", size=0.12, tail=3, speed=2.0, rest=900, t0=0.1,
                   delay=650 * n + 300)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ roadmap: perspective
def _inside(poly, x, y) -> bool:
    """Ray-cast point-in-polygon."""
    hit, j = False, len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def _covered(poly, box, step=0.12) -> int:
    """How many grid points of a box fall on a polygon (a cheap overlap measure)."""
    x0, y0, x1, y1 = box
    n, y = 0, y0 + step / 2
    while y < y1:
        x = x0 + step / 2
        while x < x1:
            n += _inside(poly, x, y)
            x += step
        y += step
    return n


def _gap(box, pt) -> float:
    """Distance from a point to the nearest edge of a box (0 inside it)."""
    return math.hypot(max(box[0] - pt[0], 0, pt[0] - box[2]), max(box[1] - pt[1], 0, pt[1] - box[3]))


def _meets(a, b, pad=0.08) -> bool:
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


# where a phase's words may go: beside the pin's head ("r", "l") at a height offset, or hung from a hairline stem rising
# out of the pin ("fr", "fl") that far above its head - the stem ties words that had to move away back to their pin
PLACINGS = (("r", -0.45), ("l", -0.45), ("r", 0.15), ("l", 0.15), ("r", 0.4), ("l", 0.4), ("r", -1.05), ("l", -1.05),
            ("r", 0.75), ("l", 0.75), ("r", -1.5), ("l", -1.5),
            ("fr", 0), ("fl", 0), ("fr", 0.6), ("fl", 0.6), ("fr", 1.2), ("fl", 1.2), ("fr", 1.8), ("fl", 1.8),
            # under the pin, in the open ground below the road (2.0: a far pin near the top right had nowhere else)
            ("br", 0), ("bl", 0), ("br", 0.4), ("bl", 0.4), ("br", 0.8), ("bl", 0.8))
ROAD_AIR = 0.08                     # the least air between a phase's words and the road's edge


def roadmap_perspective(spec: dict, ctx: Ctx):
    """Time runs into the distance (Timeline #36, #4, #49): a ghost road comes in from the near corner (now) and
    winds off to the horizon (the vision), narrowing as it recedes; each phase is a pin standing on it, smaller with
    distance, its words set in the open ground beside it. Pins drop in near to far and land with a bounce; light runs
    off toward the horizon, where the road ends in a glow. A plane drawn in perspective is 2D scaling, not extrusion."""
    rec = ctx.deck.add("roadmap", "Title Only")
    rec.meta["variant"] = "perspective"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ph = clamp_items(spec["phases"], 2, 5, ctx, "roadmap.phases")
    n = len(ph)
    current = spec.get("current")
    lit = _lit(c)
    half = lambda t: 0.5 * (1 - t) ** 1.25 + 0.035              # noqa: E731 - perspective: wide near, a thread far
    # near (bleeds in from the left edge) and far; a source line runs under the near end, so the road rises clear of it
    y0, y1 = (min(6.2, SRC_Y - 0.08 - half(0)) if spec.get("source") else 6.2), top + 0.5
    span = y0 - y1
    ctrl = [(-0.45, y0), (2.4, y0 - 0.06 * span), (4.9, y0 - 0.24 * span), (6.1, y0 - 0.48 * span),
            (7.4, y0 - 0.68 * span), (9.6, y0 - 0.82 * span), (R - 0.75, y1)]
    centre = glyphs.to_living(glyphs.smooth_path(ctrl, tension=0.8))
    N = 120
    smp = [centre.at(k / N) for k in range(N + 1)]
    fine = [(centre.at(k / 480), half(k / 480)) for k in range(481)]

    def clear(box) -> float:
        """How far a box stays off the road's band, its dashed centre line included (below 0: it sits on the road).
        Measured against the band's real width: the far road is a thread a coarse grid steps over (2.0: an item ran
        into the road line near the horizon, in the shipped preview too)."""
        return min(math.hypot(max(box[0] - qx, 0, qx - box[2]), max(box[1] - qy, 0, qy - box[3])) - hw
                   for (qx, qy), hw in fine)

    left, right = [], []
    for k, q in enumerate(smp):
        a, b = smp[max(0, k - 1)], smp[min(N, k + 1)]
        ln = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        nx, ny = -(b[1] - a[1]) / ln, (b[0] - a[0]) / ln
        h = half(k / N)
        left.append((q[0] + nx * h, q[1] + ny * h))
        right.append((q[0] - nx * h, q[1] - ny * h))
    poly = left + right[::-1]
    road = glyph(c, Pen().poly(poly), name="Perspective Road", color=c.s["brand"], role="decor", cut=None, lift=False,
                 gradient=[(c.s["brand"], 0, 38 if c.dark else 30), (c.s["brand"], 100, 6)], angle=315,
                 line_raw=c.line_xml(lit, 0.75, alpha=40 if c.dark else 55))
    road.fill = None        # a ghost winding across its box covers little of it: render.clarity reads the words by pixel
    line = stroke(c, glyphs.smooth_path(ctrl, tension=0.8), name="Perspective Road Line", color=lit, width=1.25,
                  alpha=50, dash="dash", role="decor")
    gx, gy = smp[-1]
    glow = c.shape("ellipse", gx - 0.9, gy - 0.32, 1.8, 0.64, name="Horizon Glow", role="decor", overlap_ok=True,
                   fill_raw=fx.radial([(lit, 0, 34 if c.dark else 26), (lit, 60, 8), (lit, 100, 0)]),
                   line_raw="<a:ln><a:noFill/></a:ln>")
    c.behind_content(glow, road, line)
    # pins first, so the words can be set where neither the road nor a pin is
    pins, pin_boxes = [], []
    for i in range(n):
        t = 0.12 + 0.76 * i / max(1, n - 1)
        x, y = centre.at(t)
        s_ = 0.66 * (1.0 - 0.52 * t)                            # near is large, far is small
        pins.append((t, x, y, s_))
        pin_boxes.append((x - s_ / 2 - 0.12, y - s_ * 1.6 - 0.12, x + s_ / 2 + 0.12, y + 0.1))
    made = []
    for i, (p_, (t, x, y, s_)) in enumerate(zip(ph, pins)):
        cur = current is not None and current == i + 1
        done = current is not None and i + 1 < current
        col = lit if cur else ("006F53" if done or current is None else c.s["panel"])
        foot = c.shape("ellipse", x - s_ * 0.55, y - s_ * 0.1, s_ * 1.1, s_ * 0.2, name=f"Phase {i + 1} Shadow",
                       role="decor", overlap_ok=True,
                       fill_raw=fx.radial([("000000" if c.dark else "002C28", 0, 60 if c.dark else 30),
                                           ("000000" if c.dark else "002C28", 100, 0)]),
                       line_raw="<a:ln><a:noFill/></a:ln>")
        future = not (cur or done or current is None)
        pin = glyph(c, glyphs.pin(x, y, s_), name=f"Phase {i + 1} Pin", color=col, cut=None, glow=cur,
                    line_raw=c.line_xml(lit, 1.0, alpha=80) if future else fx.rim_line(c.dark, 0.75))
        hr = s_ * 0.2
        hx, hy = x, y - s_ * 1.05
        eye = c.shape("ellipse", hx - hr, hy - hr, 2 * hr, 2 * hr, name=f"Phase {i + 1} Pin Eye", role="decor",
                      overlap_ok=True, fill=glyphs.cut_color(c) if c.dark else "FFFFFF")
        tsize, bsize = round(22 - 6 * t), round(14 - 2.5 * t, 1)
        title = p_.get("title") or p_["label"]
        # boxes as wide as their words (so they pack between pins); items on a line each when they will not share one
        cap, wide = 3.3 - 0.7 * t, lambda s, r, z: textfit.width_pt(s, r, z) / PT_PER_IN   # noqa: E731
        its = p_.get("items", [])[:3]
        items = "  ·  ".join(its)
        if wide(items, "body", bsize) + 0.08 > cap:
            items = "\n".join(its)
        # the title on one line, a size down if it must be (measured as drawn, so no empty line is left under it)
        tf = textfit.fit(plain(title), "headline", (cap - 0.08) * PT_PER_IN, 99 * PT_PER_IN, tsize, 14, 1.0, max_lines=1)
        tsize = tf.pt if tf.fits else 14
        tw = min(cap, 0.08 + max([wide(title, "headline", tsize), wide(p_.get("timeframe") or "", "body_semibold", 12)]
                                 + [wide(q, "body", bsize) for q in items.split("\n") if q]))
        bh = (0.3 if p_.get("timeframe") else 0) + 0.12 + _h(title, "headline", tsize, tw) \
            + (0.12 + _h(items, "body", bsize, tw, 1.1) if items else 0)
        crown = y - s_ * 1.55                                   # the top of the pin's head
        cands = []
        for side, dy in PLACINGS:
            if side in ("r", "l"):
                tx, ty = (x + s_ / 2 + 0.25 if side == "r" else x - s_ / 2 - 0.25 - tw), hy + dy
            elif side in ("br", "bl"):
                tx = min(x + 0.1, R - tw) if side == "br" else max(x - 0.1 - tw, L)
                ty = y + half(t) + 0.18 + dy
            else:
                tx, ty = (x + 0.06 if side == "fr" else x - 0.06 - tw), crown - 0.2 - bh - dy
            box = (tx, ty, tx + tw, ty + bh)
            if box[0] < L or box[2] > R or box[1] < top + 0.05 or box[3] > BOTTOM:
                continue
            stem = (x - 0.03, box[1], x + 0.03, crown - 0.05) if side in ("fr", "fl") else None
            reach = [box] + ([stem] if stem else [])
            score = 10 * _covered(poly, (box[0] - 0.1, box[1] - 0.1, box[2] + 0.1, box[3] + 0.1), 0.1) \
                + 100 * sum(_meets(box, o) for o in pin_boxes)
            off = clear(box)
            if off < ROAD_AIR:                                  # words on the road: any placing off it wins
                score += 400 + 4000 * (ROAD_AIR - off)
            if stem:
                score += 10 * _covered(poly, stem, 0.06) \
                    + 100 * sum(_meets(stem, o, 0.02) for j, o in enumerate(pin_boxes) if j != i)
            if side in ("r", "l"):
                own = _gap(box, (x, hy))
                score += 3 * abs((box[1] + box[3]) / 2 - hy) + 150 * sum(
                    _gap(box, (ox, oy - os_ * 1.05)) < own for j, (_, ox, oy, os_) in enumerate(pins) if j != i)
            else:
                score += 2 + 1.5 * dy + (0.5 if side in ("br", "bl") else 0)
            cands.append((score, reach, box, side))
        if not cands:
            tx, ty = min(x + s_ / 2 + 0.25, R - tw), max(top + 0.05, hy - 0.45)
            cands = [(500, [(tx, ty, tx + tw, ty + bh)], (tx, ty, tx + tw, ty + bh), "r")]
        made.append([foot, pin, eye, cands, cur, (p_, tsize, bsize, tw, title, items, crown)])
    # the words: a small beam search over every phase's placings - off the road and the pins, never on each other
    beam = [(0.0, [])]
    for foot, pin, eye, cands, cur, _ in made:
        grown = [(sc + cs + 1000 * sum(_meets(a_, b_) for q in picked for a_ in reach for b_ in q[0]),
                  picked + [(reach, box, side)])
                 for sc, picked in beam for cs, reach, box, side in cands]
        beam = sorted(grown, key=lambda g: g[0])[:40]
    for i, ((_, box, side), row) in enumerate(zip(beam[0][1], made)):
        p_, tsize, bsize, tw, title, items, crown = row[5]
        x = pins[i][1]
        al = "l" if side in ("r", "fr", "br") else "r"
        if side in ("fr", "fl"):
            stem = stroke(c, Pen().move((x, box[1] + 0.04)).line((x, crown - 0.04)), name=f"Phase {i + 1} Stem",
                          color=lit, width=0.75, alpha=70, role="decor")
            row[0] = (row[0], stem)
        tx, ty = box[0], box[1]
        block = []
        if p_.get("timeframe"):
            block.append(c.text(tx, ty, tw, 0.3, p_["timeframe"], name=f"Phase {i + 1} When", size=12,
                                font_role="body_semibold", color=c.accent_text, max_lines=1, align=al))
            ty += 0.3
        th = _h(title, "headline", tsize, tw) + 0.12
        block.append(c.text(tx, ty, tw, th, title, name=f"Phase {i + 1} Title", size=tsize, min_size=14,
                            font_role="headline", max_lines=2, align=al))
        ty += th
        if items:
            block.append(c.text(tx, ty + 0.06, tw, _h(items, "body", bsize, tw, 1.1) + 0.06,
                                items.split("\n") if "\n" in items else items, name=f"Phase {i + 1} Items", size=bsize,
                                min_size=10.5, line_spacing=1.1, color=c.s["text_secondary"], max_lines=3, align=al))
        row[3] = block
    m.add(road, "wipe", "after", dur=1400, direction="left", level="subtle")
    m.add(line, "wipe", "with", delay=200, dur=1400, direction="left")
    m.add(glow, "fade", "with", delay=1200, dur=800, level="subtle")
    for k, (foot, pin, eye, block, cur, _) in enumerate(made):
        d = 900 + 300 * k
        foot, stem = foot if isinstance(foot, tuple) else (foot, None)
        m.add(foot, "fade", "with", delay=d + 300, dur=300)
        if stem is not None:
            m.add(stem, "wipe", "with", delay=d + 450, dur=350, direction="bottom", level="subtle")
        m.add(pin, "glide", "with", delay=d, dur=700, dy=-0.06, bounce=0 if living.calm(c) else 55, level="subtle")
        m.add(eye, "fade", "with", delay=d + 400, dur=300, level="subtle")
        m.stagger(block, "fade", first="with", gap=90, dur=400, level="subtle")
        if cur:
            living.halo(c, m, pin, delay=d + 700)
    living.packets(c, m, centre, name="Road Light", size=0.13, tail=2, speed=1.6, rest=900, t0=0.08,
                   delay=1300 + 300 * n)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ roadmap: phase gauge
def roadmap_gauge(spec: dict, ctx: Ctx):
    """Where we are, as a gauge (30-60-90 #29-#31, g6 technique 3, g9 idea 4): the phases are segments of a half
    dial - done and current filled in the ramp, the rest drawn in outline - and a needle swings from the start to the
    current phase, passing it and settling (PowerPoint's own bounce on a spin). In click mode it steps one phase per
    click. Phase names sit round the dial; the current phase's detail sits under the hub, and light runs the progress."""
    rec = ctx.deck.add("roadmap", "Title Only")
    rec.meta["variant"] = "gauge"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ph = clamp_items(spec["phases"], 2, 5, ctx, "roadmap.phases")
    n = len(ph)
    cur = max(1, min(n, int(spec.get("current") or 1)))
    lit = _lit(c)
    cx, cy = (L + R) / 2, BOTTOM - 0.95
    ro = min(2.85, cy - top - 0.95)
    ri = ro * 0.8
    gap = 3.0
    span = (180 - gap * (n - 1)) / n
    mids, sectors = [], []
    cols = ramp(c, n, cur - 1)
    for i in range(n):
        a0 = 180 + i * (span + gap)
        a1 = a0 + span
        mids.append((a0 + a1) / 2)
        done = i + 1 <= cur
        if done:
            sec = glyph(c, glyphs.sector(cx, cy, ri, ro, a0, a1), name=f"Phase {i + 1} Segment", color=cols[i], cut=None,
                        glow=i + 1 == cur, angle=90, line_raw=fx.rim_line(c.dark, 0.5))
        else:
            sec = glyph(c, glyphs.sector(cx, cy, ri, ro, a0, a1), name=f"Phase {i + 1} Segment", color=c.s["brand"],
                        cut=None, lift=False, fill_raw=fx.linear([(c.s["brand"], 0, 10), (c.s["brand"], 100, 4)], 90),
                        line_raw=c.line_xml(c.s["brand"], 0.9, alpha=80))
        sectors.append(sec)
    # the needle: drawn on a box centred on its pivot, so a spin turns it about the hub
    ln_ = ri - 0.18
    w_ = 0.09
    th = math.radians(mids[cur - 1])
    tip = (cx + ln_ * math.cos(th), cy + ln_ * math.sin(th))
    nx, ny = -math.sin(th), math.cos(th)
    tail = (cx - 0.22 * math.cos(th), cy - 0.22 * math.sin(th))
    pen = Pen().poly([tip, (cx + nx * w_, cy + ny * w_), tail, (cx - nx * w_, cy - ny * w_)])
    box = (cx - ln_, cy - ln_, cx + ln_, cy + ln_)
    needle = c.custom_shape(box[0], box[1], 2 * ln_, 2 * ln_, pen.xml(box), name="Needle", role="decor",
                            fill_raw=fx.linear([(lit, 0, None), (lit, 100, 75)], 90), line_raw=fx.rim_line(c.dark, 0.5),
                            effects_raw=fx.effects(fx.glow(lit, 6 * living.strength(c), 35)) if c.dark
                            else fx.effects(fx.shadow("sm", "002C28")))
    hub = c.ring(cx, cy, 0.62, name="Gauge Hub", role="ring")
    # the phase names round the dial
    labels = []
    for i, (p_, mid) in enumerate(zip(ph, mids)):
        a = math.radians(mid)
        lx_, ly_ = cx + (ro + 0.25) * math.cos(a), cy + (ro + 0.25) * math.sin(a)
        cs = math.cos(a)
        lw = 2.3
        al = "l" if cs > 0.25 else ("r" if cs < -0.25 else "ctr")
        x = lx_ if al == "l" else (lx_ - lw if al == "r" else lx_ - lw / 2)
        x = min(max(x, L), R - lw)
        blk_h = (0.28 if p_.get("timeframe") else 0) + 0.38
        y = ly_ - blk_h if math.sin(a) < -0.5 else ly_ - blk_h / 2
        on = i + 1 == cur
        block = []
        if p_.get("timeframe"):
            block.append(c.text(x, y, lw, 0.28, p_["timeframe"], name=f"Phase {i + 1} When", size=12,
                                font_role="body_semibold", color=c.accent_text, max_lines=1, align=al))
            y += 0.28
        block.append(c.text(x, y, lw, 0.38, p_.get("title") or p_["label"], name=f"Phase {i + 1} Title", size=17,
                            min_size=12, font_role="headline" if on else "body_semibold",
                            color=c.accent_text if on else c.s["text"], max_lines=1, align=al))
        labels.append(block)
    # the current phase in detail, under the hub
    p_ = ph[cur - 1]
    items = "  ·  ".join(p_.get("items", [])[:4])
    now = c.text(cx - 3.2, cy + 0.42, 6.4, 0.36, f"{p_.get('label', 'Now')}: {p_.get('title') or ''}".strip(": "),
                 name="Now Title", size=16, min_size=12, font_role="body_semibold", align="ctr", max_lines=1)
    now_items = c.text(cx - 3.6, cy + 0.8, 7.2, 0.34, items, name="Now Items", size=13, min_size=10.5,
                       color=c.s["text_secondary"], align="ctr", max_lines=1) if items else None
    # motion: the dial wheels in, the names follow, the needle swings to where we are (or steps there per click)
    for k, sec in enumerate(sectors):
        m.add(sec, "wheel", "after" if k == 0 else "with", delay=0 if k == 0 else 160 * k, dur=500, level="subtle")
    for k, block in enumerate(labels):
        m.stagger(block, "fade", first="with", gap=80, dur=400, level="subtle")
    for e in hub:
        m.add(e, "zoom_fade", "with", delay=200, dur=500, scale_from=0.5, level="subtle")
    start = 183.0
    swing = mids[cur - 1] - start
    calm = living.calm(c)
    m.add(needle, "spin", "with", delay=0, dur=10, turn=-swing, level="subtle")       # wound back to the start, unseen
    m.add(needle, "fade", "with", delay=300, dur=300, level="subtle")
    if ctx.trigger == "click":
        prev = start
        for i in range(cur):
            m.add(needle, "spin", m.step, dur=1250, turn=mids[i] - prev, bounce=0 if calm else 80, level="subtle")
            prev = mids[i]
    else:
        m.add(needle, "spin", "after", dur=1250 + 120 * cur, turn=swing, bounce=0 if calm else 80, level="subtle")
    m.add(now, "fade", "after", dur=400, level="subtle")
    m.add(now_items, "fade", "with", delay=100, dur=400)
    r_mid = (ri + ro) / 2
    living.packets(c, m, living.arc(cx, cy, r_mid, 180.5, mids[cur - 1]), name="Progress Light",
                   size=0.11, tail=3, speed=1.2, rest=900, t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ roadmap: racetrack (8-12 milestones)
def racetrack(spec: dict, ctx: Ctx, groove: bool = False):
    """Many milestones on one road (Timeline #57, #65/#66): the road runs right along the top row, turns, and comes
    back along the bottom; each milestone is a chip in a socket on the road, its words above the top row and below
    the bottom one. Light runs the road and lights each chip as it passes. `groove` (and the Relief look) presses the
    road into the surface and makes the milestones dished buttons that light as the light reaches them (Neumorphic
    v1 #35)."""
    rec = ctx.deck.add("roadmap:racetrack", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    grooved = groove or c.relief
    rec.meta["variant"] = "groove" if grooved else "racetrack"
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ms = clamp_items(spec.get("milestones") or spec.get("phases") or [], 5, 12, ctx, "roadmap.milestones")
    n = len(ms)
    k = math.ceil(n / 2)                       # the top row carries the extra one
    current = spec.get("current")
    if current is None:
        current = next((i + 1 for i, s in enumerate(ms) if str(s.get("state", "")).lower() in ("active", "current")), None)
    band = 1.02                                # room for a title and two lines of words above / below a row
    y1, y2 = top + band + 0.08, BOTTOM - band
    r = (y2 - y1) / 2
    xt = R - r - 0.05                          # where the road turns
    xa, xb = L + 0.85, xt - 0.35
    step = (xb - xa) / max(1, k - 1)
    pts = [(xa + step * i, y1) for i in range(k)] + [(xb - step * i, y2) for i in range(n - k)]
    if n - k < k:                              # an odd count: the bottom row spaces out under the top one
        sb = (xb - xa) / max(1, n - k - 1)
        pts[k:] = [(xb - sb * i, y2) for i in range(n - k)]
    pieces = [Pen().move((L - 0.15, y1)).line((xt, y1)), Pen().move((xt, y1)).arc(xt, (y1 + y2) / 2, r, -90, 90),
              Pen().move((xt, y2)).line((L + 0.2, y2))]
    road, lit = [], _lit(c)
    if grooved:
        from .relief import groove as groove_
        whole = Pen().move((L - 0.15, y1)).line((xt, y1)).arc(xt, (y1 + y2) / 2, r, -90, 90).line((L + 0.2, y2))
        road.append(groove_(c, whole, 0.3, name="Groove"))
    for j, pen in enumerate(pieces if not grooved else []):
        made = (stroke(c, pen, name=f"Road Rim {j + 1}", color=c.s["brand"], width=30, alpha=45 if c.dark else 60, role="decor"),
                stroke(c, pen, name=f"Road {j + 1}", color=c.s["panel"] if c.dark else "464646", width=24, role="decor"),
                stroke(c, pen, name=f"Road Line {j + 1}", color="FFFFFF", width=1.5, alpha=70, dash="dash", role="decor"))
        for e in made:
            e.meta["road"] = True
        road.append(made)
    path = glyphs.to_living(pieces[0])
    path.then(glyphs.to_living(pieces[1])).then(glyphs.to_living(pieces[2]))
    smp = [(t / 400, path.at(t / 400)) for t in range(401)]
    chips = []
    tw = min(2.2, step - 0.16)
    for i, (s, (x, y)) in enumerate(zip(ms, pts)):
        cur = current is not None and current == i + 1
        done = current is not None and i + 1 < current
        fill = lit if cur else ("006F53" if done or current is None else c.s["panel"])
        label = str(s.get("label") or s.get("when") or s.get("timeframe") or i + 1)
        cw_ = min(1.2, max(0.62, step - 0.45))
        sw_, sh_ = cw_ + 0.16, 0.58
        if grooved:
            from .relief import button
            state = "current" if cur else ("done" if done or current is None else "future")
            sock, well_, face, lab = button(c, x, y, sw_, sh_, label, state=state, name=f"Milestone {i + 1}")
            chip = face or well_
        else:
            sock = c.shape("roundRect", x - sw_ / 2, y - sh_ / 2, sw_, sh_, name=f"Milestone {i + 1} Socket", role="panel",
                           fill=glyphs.cut_color(c) if c.dark else "FFFFFF", adj={"adj": 50000}, line=c.s["panel_line"],
                           line_w=0.75, overlap_ok=True)
            chip = c.shape("roundRect", x - cw_ / 2, y - 0.21, cw_, 0.42, name=f"Milestone {i + 1} Chip", role="panel",
                           fill=fill, adj={"adj": 50000}, overlap_ok=True, container=sock.id,
                           effects_raw=fx.effects(fx.glow(lit, 7 * living.strength(c), 34)) if cur and c.dark else None)
            lab = c.text(x - cw_ / 2, y - 0.21, cw_, 0.42, label, name=f"Milestone {i + 1} Label", size=12, min_size=10.5,
                         font_role="body_bold", color=c.ink(fill) if (cur or done or current is None) else c.s["text"],
                         align="ctr", anchor="ctr", max_lines=1, container=chip.id)
        # the words: above the top row, below the bottom row; the end milestones keep inside the margins
        bx, ex = max(x - tw / 2, L), min(x + tw / 2, R)       # an end milestone's words narrow, they never shift
        al = "l" if x - tw / 2 < L else ("r" if x + tw / 2 > R else "ctr")
        tw_ = ex - bx
        above = i < k
        th = min(0.5, _h(s.get("title"), "body_semibold", 14, tw_)) if s.get("title") else 0
        xh = min(0.42, _h(s.get("text"), "body", 12, tw_)) if s.get("text") else 0
        if above:
            yb = y - sh_ / 2 - 0.1
            text = c.text(bx, yb - xh, tw_, xh, s["text"], name=f"Milestone {i + 1} Text", size=12, min_size=10.5,
                          color=c.s["text_secondary"], align=al, anchor="b", max_lines=2) if xh else None
            title = c.text(bx, yb - xh - th - (0.02 if xh else 0), tw_, th, s["title"], name=f"Milestone {i + 1} Title",
                           size=14, min_size=11, font_role="body_semibold", align=al, anchor="b", max_lines=2) if th else None
        else:
            yt = y + sh_ / 2 + 0.1
            title = c.text(bx, yt, tw_, th, s["title"], name=f"Milestone {i + 1} Title", size=14, min_size=11,
                           font_role="body_semibold", align=al, max_lines=2) if th else None
            text = c.text(bx, yt + th + (0.02 if th else 0), tw_, xh, s["text"], name=f"Milestone {i + 1} Text", size=12,
                          min_size=10.5, color=c.s["text_secondary"], align=al, max_lines=2) if xh else None
        frac = min(smp, key=lambda q: math.dist(q[1], (x, y)))[0]
        chips.append((frac, sock, chip, lab, title, text, cur))
    lead = c.text(xa + 0.4, y1 + 0.55, xb - xa - 0.8, y2 - y1 - 1.1, spec["lead"], name="Racetrack Lead", size=16,
                  min_size=12, color=c.s["text_secondary"], align="ctr", anchor="ctr", max_lines=3) if spec.get("lead") else None
    # motion: the road draws in its direction of travel (right along the top, round the turn, back along the bottom),
    # each chip pressing in as the road reaches it; then light runs the road for good
    run = 2400
    if grooved:
        m.add(road[0], "fade", "after", dur=700, level="subtle")
    for j, made in enumerate(road if not grooved else []):
        d0 = (0, int(run * 0.62), int(run * 0.74))[j]
        dur = (int(run * 0.62), int(run * 0.12), int(run * 0.62))[j]
        direction = ("left", "top", "right")[j]
        for e in made:
            m.add(e, "wipe", "after" if (j == 0 and e is made[0]) else "with", delay=d0, dur=dur, direction=direction,
                  level="subtle")
    for frac, sock, chip, lab, title, text, cur in sorted(chips, key=lambda q: q[0]):
        t = int(run * frac)
        m.add(sock, "zoom_fade", "with", delay=t, dur=350, scale_from=0.6, level="subtle")
        # grooved: the button is there first, then its well lights as the road reaches it (pressed, then lit)
        m.add(chip, "zoom_fade", "with", delay=t + (250 if grooved else 60), dur=350, scale_from=0.6 if not grooved else 0.85,
              level="subtle")
        m.add(lab, "fade", "with", delay=t + (300 if grooved else 120), dur=300, level="subtle")
        m.add(title, "fade", "with", delay=t + 150, dur=350)
        m.add(text, "fade", "with", delay=t + 220, dur=350)
        if cur:
            living.halo(c, m, chip, prst="roundRect", adj={"adj": 50000}, delay=t + 450)
    m.add(lead, "fade", "with", delay=run, dur=500)
    living.packets(c, m, path, name="Road Light", size=0.14, tail=2, speed=2.2, rest=900, t0=0.08, delay=run + 200)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ ring_stats: radial, arc
def ring_stats(spec: dict, ctx: Ctx, variant: str):
    rec = ctx.deck.add("ring_stats", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    stats = clamp_items(spec["stats"], 1, 4, ctx, "ring_stats.stats")
    n = len(stats)
    lit = _lit(c)
    pcts = [max(0.0, min(100.0, float(str(s.get("percent", s.get("value", 0))).rstrip("%")))) for s in stats]
    if variant == "radial":
        cy = (top + BOTTOM) / 2 + 0.05
        D = min(4.1, BOTTOM - top - 0.2)
        cx = L + D / 2 + 0.3
        t, g = 0.26, 0.11
        hl = [bool(s.get("highlight")) for s in stats]
        if not any(hl):
            hl[0] = True
        cols = ramp(c, n)
        made = []
        for i, (s, p) in enumerate(zip(stats, pcts)):
            d = D - 2 * i * (t + g)
            col = lit if hl[i] else cols[i]
            track = c.ring(cx, cy, d, name=f"Bar {i + 1} Track", thickness=t / d, color=c.s["panel_line"], role="diagram",
                           overlap_ok=True)[0]
            end = (270 + 3.6 * p) % 360 if p < 100 else 269.9
            arc = c.arc(cx, cy, d, 270, end, name=f"Bar {i + 1} Arc", color=col, thickness=t / d,
                        effects_raw=fx.effects(fx.glow(col, 6 * living.strength(c), 34)) if c.dark and hl[i] else None)
            made.append((track, arc, d, col, p))
        # the legend: each value beside a swatch in its bar's colour
        lx = cx + D / 2 + 0.7
        lw = R - lx
        rowh = min(1.35, (BOTTOM - top - 0.2) / n)
        y = cy - rowh * n / 2
        legend = []
        for i, (s, (track, arc, d, col, p)) in enumerate(zip(stats, made)):
            sw = c.shape("roundRect", lx, y + 0.23, 0.42, 0.15, name=f"Bar {i + 1} Swatch", role="diagram", fill=col,
                         adj={"adj": 50000}, overlap_ok=True)
            v = c.text(lx + 0.6, y, lw - 0.6, 0.62, s.get("value", f"{p:g}%"), name=f"Bar {i + 1} Value", size=38, min_size=22,
                       font_role="headline", color=c.s["accent"] if hl[i] else c.s["text"], number=True, max_lines=1, autofit=False)
            lb = c.text(lx + 0.6, y + 0.64, lw - 0.6, rowh - 0.68, s["label"], name=f"Bar {i + 1} Label", size=15, min_size=10.5,
                        color=c.s["text_secondary"], max_lines=2)
            legend.append((sw, v, lb))
            y += rowh
        for i, ((track, arc, d, col, p), (sw, v, lb)) in enumerate(zip(made, legend)):
            m.add(track, "fade", "after" if i == 0 else "with", delay=0 if i == 0 else 120 * i, dur=400, level="subtle")
        for i, ((track, arc, d, col, p), (sw, v, lb)) in enumerate(zip(made, legend)):
            m.add(arc, "wheel", "after" if i == 0 else "with", delay=0 if i == 0 else 250 * i, dur=1000, level="subtle")
            m.stagger([sw, v, lb], "fade", first="with", gap=80, dur=400, level="subtle")
            r_mid = d / 2 - t / 2
            if p > 3:
                living.packets(c, m, living.arc(cx, cy, r_mid, -90, -90 + 3.6 * min(p, 99.5)), name=f"Bar {i + 1} Light",
                               size=0.1, speed=1.4, rest=1300 + 200 * i, delay=1600 + 250 * i, t0=0.5)
    else:   # arc: a row of half gauges, value under the arch
        slot = CW / n
        d = min(3.7, slot - 0.5)
        lab_h = max(_h(s_["label"], "body", 15, slot - 0.4) for s_ in stats)
        block = d / 2 + 0.2 + lab_h
        cy = top + max(0.25, (BOTTOM - top - block) / 2) + d / 2
        for i, (s, p) in enumerate(zip(stats, pcts)):
            cx = L + slot * (i + 0.5)
            col = lit if s.get("highlight", True) else c.s["brand"]
            track = c.arc(cx, cy, d, 180, 0, name=f"Gauge {i + 1} Track", color=c.s["panel_line"], thickness=0.11)
            end = 180 + 1.8 * p
            arc = c.arc(cx, cy, d, 180, end % 360 if p < 100 else 359.9, name=f"Gauge {i + 1} Arc", color=col, thickness=0.11,
                        effects_raw=fx.effects(fx.glow(col, 6 * living.strength(c), 34)) if c.dark else None) if p > 0 else None
            tip_a = math.radians(180 + 1.8 * min(p, 99.9))
            rm = d / 2 - 0.11 * d / 2
            tip = c.shape("ellipse", cx + rm * math.cos(tip_a) - 0.09, cy + rm * math.sin(tip_a) - 0.09, 0.18, 0.18,
                          name=f"Gauge {i + 1} Tip", role="decor", overlap_ok=True, fill_raw=living.dot_fill(c, col)[0],
                          line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=living.dot_fill(c, col)[1])
            val = c.text(cx - d / 2 + 0.3, cy - d * 0.3, d - 0.6, d * 0.3, s.get("value", f"{p:g}%"), name=f"Gauge {i + 1} Value",
                         size=40, min_size=24, font_role="headline", align="ctr", anchor="b", number=True, max_lines=1,
                         autofit=False)
            lab = c.text(cx - slot / 2 + 0.2, cy + 0.2, slot - 0.4, BOTTOM - cy - 0.2, s["label"], name=f"Gauge {i + 1} Label",
                         size=15, min_size=11, align="ctr", max_lines=4, color=c.s["text_secondary"])
            dl = 250 * i
            m.add(track, "fade", "after" if i == 0 else "with", delay=dl, dur=400, level="subtle")
            m.add(arc, "wheel", "with", delay=dl + 150, dur=1000, level="subtle")
            m.add(tip, "zoom_fade", "with", delay=dl + 1100, dur=350, scale_from=0.2, level="subtle")
            m.add(val, "zoom_fade", "with", delay=dl + 300, dur=600, scale_from=0.8, level="subtle")
            m.add(lab, "fade", "with", delay=dl + 450, dur=500, level="subtle")
            if living.alive(m):
                m.add(tip, "breathe", "with", delay=dl + 1500, dur=2400 + 200 * i, repeat=-1, ambient=True, scale_by=1.25,
                      depth=0.55, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ layers: stack
def _stack_closed(spec: dict, ctx: Ctx, ls: list, cx: float, pw: float, squash: float):
    """The first slide of an exploded pair: the platform as one closed block - the plates nearly touching, all quiet,
    its name beside it. The next slide's Morph opens it (Isometric #22, Mockups #10: 'open the platform')."""
    rec = ctx.deck.add("layers:closed", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, {"headline": spec.get("closed_headline") or spec["headline"],
                                               "kicker": spec.get("kicker")})
    frame_motion(m, kicker, head)
    n = len(ls)
    ph = pw * squash
    pitch = 0.16
    y0 = (top + BOTTOM) / 2 - pitch * (n - 1) / 2
    plates = []
    for i in range(n):
        pen = glyphs.iso_plate(cx, y0 + i * pitch, pw, squash, r=0.16)
        plates.append(glyph(c, pen, name=f"!!Layer {i + 1} Plate", color=c.s["panel"],
                            gradient=[(c.s["brand"], 0, 34 if c.dark else 20), (c.s["brand"], 100, 12 if c.dark else 8)],
                            angle=45, cut=None, line_raw=c.line_xml(c.s["brand"], 1.0, alpha=80), lift=True))
    name = c.text(L, y0 - 0.3, 4.35, 0.6, spec.get("closed_label") or "One platform", name="Stack Name", size=26,
                  min_size=18, font_role="headline", max_lines=1, anchor="ctr")
    note = c.text(L, y0 + 0.35, 4.35, 0.9, spec["closed_text"], name="Stack Note", size=15, min_size=12,
                  color=c.s["text_secondary"], max_lines=3) if spec.get("closed_text") else None
    for k, i in enumerate(range(n - 1, -1, -1)):
        m.add(plates[i], "glide", "after" if k == 0 else "with", delay=0 if k == 0 else 200 * k, dur=600, dy=-0.03,
              level="subtle")
    m.add(name, "fade", "after", dur=500, level="subtle")
    m.add(note, "fade", "with", delay=150, dur=500)
    source_line(rec, spec.get("source"))
    return rec



def _word_rows(ls: list, ys: list, top: float, cx: float, pw: float) -> tuple[list, float]:
    """Where each layer's words sit beside an isometric stack, and how wide their column is. The words follow their
    plates while they fit; a column too narrow for one line of items widens into the room before the plates; when even
    that leaves a list on two lines with no height for it, the rows spread down the slide on their own pitch and the
    leaders angle in to their plates."""
    pitch = ys[1] - ys[0] if len(ys) > 1 else 1.05

    def lines(w):
        return max((len(textfit.wrap(plain("  ·  ".join(ly["items"])), "body", 10.5, w * PT_PER_IN))
                    for ly in ls if ly.get("items")), default=1)
    if pitch - 0.46 >= 0.42 or lines(4.35) <= 1:
        return list(ys), 4.35
    wide = max(4.35, cx - pw / 2 - 0.5 - L)
    if lines(wide) <= 1:
        return list(ys), wide
    n = len(ys)
    t0, t1 = top + 0.5, BOTTOM - 0.5
    tp = min(1.05, (t1 - t0) / max(1, n - 1))
    start = max(t0, min((ys[0] + ys[-1]) / 2 - tp * (n - 1) / 2, t1 - tp * (n - 1)))
    return [start + tp * i for i in range(n)], 4.35

def _layers_glass(spec: dict, ctx: Ctx, ls: list):
    """A stack of glass sheets (Glass #14, g4 G4): flat isometric sheets, drawn from the bottom up, each a real pane -
    it hides what it covers (a cut of the slide's own background) and shows the sheet beneath as a soft silhouette,
    under a tint lit from the top left and a rim that catches the light. The lit layer glows in the accent. Sheets
    settle bottom-up, their words follow on dotted leaders, and light falls through the stack."""
    rec = ctx.deck.add("layers", "Title Only")
    rec.meta["variant"] = "glass"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    n = len(ls)
    lit = _lit(c)
    cx, pw, squash = 9.25, 4.9, 0.46
    ph = pw * squash
    span = BOTTOM - top - 0.3 - ph
    pitch = min(0.95, span / max(1, n - 1))
    y0 = top + 0.15 + ph / 2 + (span - pitch * (n - 1)) / 2
    diamond = lambda y: [(cx, y - ph / 2), (cx + pw / 2, y), (cx, y + ph / 2), (cx - pw / 2, y)]   # noqa: E731
    yb = y0 + pitch * (n - 1)
    floor = c.shape("ellipse", cx - pw * 0.5, yb + ph * 0.22, pw, ph * 0.5, name="Stack Shadow", role="decor",
                    overlap_ok=True, fill_raw=fx.radial([("000000" if c.dark else "002C28", 0, 60 if c.dark else 22),
                                                         ("000000" if c.dark else "002C28", 100, 0)]),
                    line_raw="<a:ln><a:noFill/></a:ln>")
    sheets = {}
    for i in range(n - 1, -1, -1):                       # bottom sheet first: each pane lies over the one below it
        y = y0 + i * pitch
        on = bool(ls[i].get("highlight"))
        pen = glyphs.iso_plate(cx, y, pw, squash, r=0.18)
        ground = c.paper(pen, name=f"Layer {i + 1} Ground", role="decor", shadow_deg=90 if not c.dark else None,
                         blur=22, dist=10, strength=0.7)
        parts = [ground]
        if i < n - 1:
            below = _clip_convex(diamond(y + pitch), diamond(y))
            if len(below) >= 3:
                tw_ = glyph(c, Pen().poly(below), name=f"Layer {i + 1} Shows Through", color="FFFFFF", role="decor",
                            cut=None, lift=False,
                            fill_raw=fx.linear([(lit if c.dark else c.s["brand"], 0, 40 if c.dark else 22),
                                                (lit if c.dark else c.s["brand"], 100, 16 if c.dark else 10)], 90),
                            line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=fx.effects(fx.soft_edge(12)))
                tw_.fill = None
                parts.append(tw_)
        if c.dark and not on:
            # glass on black needs light inside it, or it reads as a grey box (g4 G1)
            glow_ = c.shape("ellipse", cx - pw * 0.32, y - ph * 0.3, pw * 0.64, ph * 0.6, name=f"Layer {i + 1} Light",
                            role="decor", overlap_ok=True, fill_raw=fx.radial([(lit, 0, 18), (lit, 100, 0)]),
                            line_raw="<a:ln><a:noFill/></a:ln>")
            parts.append(glow_)
        if on:
            fill = fx.linear([(lit, 0, 46 if c.dark else 38), (lit, 60, 22), (lit, 100, 12)], 45)
            line = c.line_xml(lit, 1.25, alpha=90)
            eff = fx.effects(fx.glow(lit, 10 * living.strength(c), 35)) if c.dark else fx.effects(fx.shadow("md", "002C28"))
        else:
            fill, line, _ = fx.glass("FFFFFF", 1.5 if c.dark else 3.4)
            line = line if c.dark else c.line_xml(c.s["brand"], 0.9, alpha=55)
            eff = ""
        pane = glyph(c, pen, name=f"Layer {i + 1} Plate", color=lit if on else "FFFFFF", cut=None, lift=False,
                     fill_raw=fill, line_raw=line, effects_raw=eff)
        pane.fill = mix(c.bg_hex, lit, 0.3) if on else mix(c.bg_hex, "FFFFFF", 0.08 if c.dark else 0.3)
        parts.append(pane)
        sheets[i] = parts
    texts = []
    tys, tw = _word_rows(ls, [y0 + i * pitch for i in range(n)], top, cx, pw)
    tpitch = tys[1] - tys[0] if n > 1 else 1.05
    for i, layer in enumerate(ls):
        y, ty = y0 + i * pitch, tys[i]
        on = bool(layer.get("highlight"))
        tx = L
        title = c.text(tx, ty - 0.42, tw, 0.42, layer["title"], name=f"Layer {i + 1} Label", size=16, min_size=11,
                       font_role="body_semibold", color=c.accent_text if on else c.s["text"], anchor="b", max_lines=1)
        items = layer.get("items", [])
        room = tpitch - 0.46                                  # down to the next layer's title
        it = c.text(tx, ty + 0.02, tw, max(0.24, min(room, 0.44)), "  ·  ".join(items), name=f"Layer {i + 1} Items",
                    size=12, min_size=10.5, color=c.s["text_secondary"], max_lines=2 if room >= 0.42 else 1) \
            if items else None
        lead = c.line(tx + tw + 0.08, ty, cx - pw / 2 - 0.08, y, name=f"Layer {i + 1} Leader", color=lit, width=0.75,
                      dash="sysDot", role="decor", alpha=70)
        dot = c.shape("ellipse", cx - pw / 2 - 0.13, y - 0.05, 0.1, 0.1, name=f"Layer {i + 1} Dot", role="decor",
                      overlap_ok=True, fill_raw=fx.radial([(lit, 0, None), (lit, 100, 70)]),
                      line_raw="<a:ln><a:noFill/></a:ln>")
        texts.append((title, it, lead, dot))
    m.add(floor, "fade", "after", dur=600, level="subtle")
    for k, i in enumerate(range(n - 1, -1, -1)):
        d0 = 250 * k
        for e in sheets[i]:
            m.add(e, "glide", "with", delay=d0, dur=600, dy=-0.03, level="subtle")
        title, it, lead, dot = texts[i]
        m.add(dot, "zoom_fade", "with", delay=d0 + 350, dur=300, scale_from=0.3, level="subtle")
        m.add(lead, "wipe", "with", delay=d0 + 400, dur=400, direction="right")
        m.add(title, "fade", "with", delay=d0 + 450, dur=400, level="subtle")
        m.add(it, "fade", "with", delay=d0 + 520, dur=400)
    living.packets(c, m, living.Path.line((cx, y0 - ph / 2 + 0.15), (cx, yb + ph / 2 - 0.15)), name="Stack Light",
                   size=0.12, tail=2, speed=1.4, rest=700, delay=600 + 250 * n, t0=0.2)
    source_line(rec, spec.get("source"))
    return rec


def layers(spec: dict, ctx: Ctx, variant: str):
    ls = clamp_items(spec["layers"], 2, 6, ctx, "layers.layers")
    if variant == "glass":
        return _layers_glass(spec, ctx, ls)
    explode = bool(spec.get("explode")) and variant == "stack"
    cx, pw, squash = 9.25, 4.9, 0.42
    recA = _stack_closed(spec, ctx, ls, cx, pw, squash) if explode else None
    rec = ctx.deck.add("layers", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    n = len(ls)
    lit = _lit(c)
    ph = pw * squash
    span = BOTTOM - top - 0.25 - ph
    pitch = min(1.05, span / max(1, n - 1))
    y0 = top + 0.15 + ph / 2 + (span - pitch * (n - 1)) / 2
    spine = c.line(cx, y0 - ph / 2 + 0.05, cx, y0 + pitch * (n - 1) + ph / 2 - 0.05, name="Stack Spine", color=c.s["brand"],
                   width=1.2, dash="sysDot", role="decor")
    c.behind_content(spine)
    plates, texts = [], []
    tys, tw = _word_rows(ls, [y0 + i * pitch for i in range(n)], top, cx, pw)
    tpitch = tys[1] - tys[0] if n > 1 else 1.05
    for i, layer in enumerate(ls):
        y, ty = y0 + i * pitch, tys[i]
        hl = layer.get("highlight")
        pen = glyphs.iso_plate(cx, y, pw, squash, r=0.16)
        pname = f"!!Layer {i + 1} Plate" if explode else f"Layer {i + 1} Plate"   # the Morph pair carries each plate
        if hl:
            pl = glyph(c, pen, name=pname, color=lit, gradient=[(lit, 0, 92), (lit, 100, 62)], angle=90,
                       cut=None, glow=True, line_raw=fx.rim_line(c.dark, 1.0))
        else:
            pl = glyph(c, pen, name=pname, color=c.s["panel"],
                       gradient=[(c.s["brand"], 0, 34 if c.dark else 20), (c.s["brand"], 100, 12 if c.dark else 8)], angle=45,
                       cut=None, line_raw=c.line_xml(c.s["brand"], 1.0, alpha=80), lift=True)
        plates.append(pl)
        # the words on the left, joined to the plate's west corner by a leader
        tx = L
        title = c.text(tx, ty - 0.42, tw, 0.42, layer["title"], name=f"Layer {i + 1} Label", size=16, min_size=11,
                       font_role="body_semibold", color=c.accent_text if hl else c.s["text"], anchor="b", max_lines=1)
        items = layer.get("items", [])
        room = tpitch - 0.46                                  # down to the next layer's title
        it = c.text(tx, ty + 0.02, tw, max(0.24, min(room, 0.44)), "  ·  ".join(items), name=f"Layer {i + 1} Items",
                    size=12, min_size=10.5, color=c.s["text_secondary"], max_lines=2 if room >= 0.42 else 1) \
            if items else None
        lead = c.line(tx + tw + 0.08, ty, cx - pw / 2 - 0.06, y, name=f"Layer {i + 1} Leader", color=c.s["rule"],
                      width=0.75, dash="sysDot", role="decor")
        texts.append((title, it, lead))
    # bottom-up: each plate glides down onto the stack one beat apart; then traffic falls through every layer
    order = list(range(n - 1, -1, -1))
    for k, i in enumerate(order):
        title, it, lead = texts[i]
        m.add(plates[i], "glide", "after" if k == 0 else (m.step if ctx.trigger == "click" else "with"),
              delay=0 if (k == 0 or ctx.trigger == "click") else 250 * k, dur=600, dy=-0.03, level="subtle")
        m.add(lead, "wipe", "with", delay=250, dur=400, direction="right")
        m.add(title, "fade", "with", delay=300, dur=400, level="subtle")
        m.add(it, "fade", "with", delay=360, dur=400)
    m.add(spine, "wipe", "after", dur=600, direction="top")
    living.packets(c, m, living.Path.line((cx, y0 - ph / 2 + 0.1), (cx, y0 + pitch * (n - 1) + ph / 2 - 0.1)),
                   name="Stack Light", size=0.12, tail=2, speed=1.4, rest=700, delay=400, t0=0.2)
    source_line(rec, spec.get("source"))
    if recA is not None:
        # the deck sees the same plates further apart on this slide and opens them with a Morph, dropping their entrances
        return [recA, rec]
    return rec


# ------------------------------------------------------------------ hub_spoke: branches
def _clip_convex(subject: list, clip: list) -> list:
    """Sutherland-Hodgman: the part of a polygon inside a convex one."""
    cx_ = sum(p[0] for p in clip) / len(clip)
    cy_ = sum(p[1] for p in clip) / len(clip)

    def side(a, b, p):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

    def cut(p, q, a, b):
        d1, d2 = side(a, b, p), side(a, b, q)
        t = d1 / (d1 - d2) if d1 != d2 else 0.0
        return (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))

    out = list(subject)
    for i in range(len(clip)):
        a, b = clip[i - 1], clip[i]
        sign = 1 if side(a, b, (cx_, cy_)) >= 0 else -1
        inp, out = out, []
        for j in range(len(inp)):
            cur, prev = inp[j], inp[j - 1]
            ci, pi = sign * side(a, b, cur) >= 0, sign * side(a, b, prev) >= 0
            if ci:
                if not pi:
                    out.append(cut(prev, cur, a, b))
                out.append(cur)
            elif pi:
                out.append(cut(prev, cur, a, b))
        if not out:
            break
    return out


# ------------------------------------------------------------------ hub and spoke: constellation
def _seg_hits_box(a, b, box) -> bool:
    """Does segment a-b cross a box (sampled; boxes here are label-sized)?"""
    n = max(2, int(math.dist(a, b) / 0.05))
    return any(box[0] <= a[0] + (b[0] - a[0]) * k / n <= box[2] and box[1] <= a[1] + (b[1] - a[1]) * k / n <= box[3]
               for k in range(n + 1))


def hub_constellation(spec: dict, ctx: Ctx):
    """The backbone as a living mesh (Social Media #8, g3 S-1): a seeded plexus of points across the slide, the
    platform glowing at its heart, the spokes as discs on its vertices. Light runs along the mesh from every spoke to
    the hub and a few edges shimmer, so the network reads as alive; the mesh is re-seeded per deck, so no two decks
    share it. Words sit on clear ground - no edge crosses a label."""
    import random
    import zlib
    rec = ctx.deck.add("hub_spoke", "Title Only")
    rec.meta["variant"] = "constellation"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    sp = clamp_items(spec["spokes"], 3, 8, ctx, "hub_spoke.spokes")
    n = len(sp)
    lit = _lit(c)
    hl = spec.get("highlight")
    rnd = random.Random(ctx.seed * 7919 + zlib.crc32(plain(spec.get("headline", "")).encode()))
    cx, cy = (L + R) / 2, (top + BOTTOM) / 2 + 0.05
    rx, ry = 3.55, (BOTTOM - top) / 2 - 0.55
    hd, nd = 1.2, 0.74
    # the spokes on a jittered ellipse around the hub, their words beside them on the open side
    nodes, boxes = [], []
    off = math.pi / n if n % 2 == 0 else 0.0
    for i in range(n):
        a = -math.pi / 2 + 2 * math.pi * i / n + off + rnd.uniform(-0.12, 0.12)
        px, py = cx + rx * math.cos(a) * rnd.uniform(0.92, 1.04), cy + ry * math.sin(a) * rnd.uniform(0.9, 1.0)
        right = math.cos(a) >= -0.01
        lw = min(2.5, (R - (px + nd / 2 + 0.18)) if right else (px - nd / 2 - 0.18 - L))
        lx = px + nd / 2 + 0.18 if right else px - nd / 2 - 0.18 - lw
        tx_h = _h(sp[i].get("text"), "body", 12, lw, 1.1) + 0.04 if sp[i].get("text") else 0
        bh = 0.36 + tx_h
        nodes.append((px, py, right, lx, lw, tx_h))
        boxes.append((lx - 0.08, py - bh / 2 - 0.08, lx + lw + 0.08, py + bh / 2 + 0.08))
    hub_box = (cx - 1.3, cy + hd / 2, cx + 1.3, cy + hd / 2 + 0.5)
    boxes.append(hub_box)
    # the plexus: points spread across the content area (never inside a label or a disc), then triangulated
    pts = [(cx, cy)] + [(q[0], q[1]) for q in nodes]
    tries = 0
    while len(pts) < 58 and tries < 4000:
        tries += 1
        q = (rnd.uniform(L - 0.2, R + 0.2), rnd.uniform(top + 0.05, BOTTOM + 0.1))
        if ((q[0] - cx) / 6.6) ** 2 + ((q[1] - cy) / ((BOTTOM - top) / 2 + 0.4)) ** 2 > 1:
            continue                                         # an oval field, so the corners stay dark
        if min(math.dist(q, o) for o in pts) < 0.62:
            continue
        if any(b[0] - 0.1 <= q[0] <= b[2] + 0.1 and b[1] - 0.1 <= q[1] <= b[3] + 0.1 for b in boxes):
            continue
        if math.dist(q, (cx, cy)) < hd / 2 + 0.2 or any(math.dist(q, (o[0], o[1])) < nd / 2 + 0.15 for o in nodes):
            continue
        pts.append(q)
    edges = [e for e in glyphs.delaunay(pts) if math.dist(pts[e[0]], pts[e[1]]) < 1.9
             and not any(_seg_hits_box(pts[e[0]], pts[e[1]], b) for b in boxes)]
    # one network: only what is connected to the platform stays (stray fragments at the rim read as accidents)
    seen, todo = {0}, [0]
    while todo:
        u = todo.pop()
        for a, b in edges:
            v = b if a == u else a if b == u else None
            if v is not None and v not in seen:
                seen.add(v)
                todo.append(v)
    edges = [e for e in edges if e[0] in seen]
    mesh = Pen()
    for a, b in edges:
        mesh.move(pts[a]).line(pts[b])
    web = stroke(c, mesh, name="Constellation Mesh", color=lit if c.dark else c.s["brand"], width=0.6,
                 alpha=24 if c.dark else 32, role="decor")
    sh = Pen()
    picked = rnd.sample(edges, max(4, len(edges) // 8))
    for a, b in picked:
        sh.move(pts[a]).line(pts[b])
    shimmer = stroke(c, sh, name="Constellation Shimmer", color=lit if c.dark else c.s["brand"], width=1.0,
                     alpha=60 if c.dark else 55, role="decor", glow=4)
    dots = Pen()
    for q in (pts[k] for k in sorted(seen) if k > n):
        dots.arc(q[0], q[1], 0.032, 0, 360).close()
        dots.cur = None
    stars = glyph(c, dots, name="Constellation Points", color=lit, role="decor", cut=None, lift=False,
                  fill_raw=fx.linear([(lit if c.dark else c.s["brand"], 0, 60), (lit if c.dark else c.s["brand"], 100, 45)]),
                  line_raw="<a:ln><a:noFill/></a:ln>")
    stars.fill = None           # points scattered across the slide cover none of it: render.clarity reads the words
    c.behind_content(web, shimmer, stars)
    # the hub: the platform, lit from within, the Ring on it
    hub_fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint("128461", 80, 20)}</a:gs>'
                f'<a:gs pos="60000">{fx.tint("003E34")}</a:gs><a:gs pos="100000">{fx.tint("002C28")}</a:gs></a:gsLst>'
                f'<a:path path="circle"><a:fillToRect l="35000" t="30000" r="65000" b="70000"/></a:path>'
                f'<a:tileRect/></a:gradFill>')
    hub = c.shape("ellipse", cx - hd / 2, cy - hd / 2, hd, hd, name="Hub", role="panel", fill_raw=hub_fill,
                  line_raw=c.line_xml(lit, 1.25, alpha=80), overlap_ok=True,
                  effects_raw=fx.effects(fx.glow(lit, 16 * living.strength(c), 45)))
    hub.fill = "003E34"
    ring = c.ring(cx, cy, hd * 0.6, name="Hub Ring", role="ring", color=lit if c.dark else None)
    hub_t = c.text(hub_box[0], hub_box[1] + 0.08, hub_box[2] - hub_box[0], 0.4, spec.get("hub", "Cato SASE Platform"),
                   name="Hub Label", size=14, min_size=11, font_role="body_semibold", align="ctr", max_lines=1)
    discs, labels = [], []
    for i, (s_, (px, py, right, lx, lw, tx_h)) in enumerate(zip(sp, nodes)):
        col = lit if hl == i + 1 else ("128461" if i % 2 == 0 else "006F53")
        fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint(col, 80, 20)}</a:gs>'
                f'<a:gs pos="60000">{fx.tint(col)}</a:gs><a:gs pos="100000">{fx.tint(col, 70)}</a:gs></a:gsLst>'
                f'<a:path path="circle"><a:fillToRect l="35000" t="30000" r="65000" b="70000"/></a:path>'
                f'<a:tileRect/></a:gradFill>')
        disc = c.shape("ellipse", px - nd / 2, py - nd / 2, nd, nd, name=f"Spoke {i + 1} Node", role="diagram",
                       fill_raw=fill, line_raw=fx.rim_line(c.dark, 0.75), overlap_ok=True,
                       effects_raw=fx.effects(fx.glow(col, 14 * living.strength(c), 45)) if hl == i + 1
                       else fx.effects(fx.shadow("md", "000000" if c.dark else "002C28")))
        disc.fill = col
        ic = _icon_or_none(c, s_.get("icon") or s_["title"], px - nd * 0.27, py - nd * 0.27, nd * 0.54, s_["title"],
                           f"Spoke {i + 1} Icon", container=disc.id, variant="dark")
        al = "l" if right else "r"
        bh = 0.36 + tx_h
        t1 = c.text(lx, py - bh / 2, lw, 0.36, s_["title"], name=f"Spoke {i + 1} Label", size=16, min_size=12,
                    font_role="body_semibold", max_lines=1, align=al, anchor="ctr")
        t2 = c.text(lx, py - bh / 2 + 0.36, lw, tx_h, s_["text"], name=f"Spoke {i + 1} Text", size=12, min_size=10.5,
                    color=c.s["text_secondary"], max_lines=2, align=al, line_spacing=1.1) if s_.get("text") else None
        discs.append((disc, ic))
        labels.append((t1, t2))
    # motion: the mesh gathers slowly, the platform lights, the spokes appear one by one, then light starts to run
    m.add(web, "fade", "after", dur=2200, level="subtle")
    m.add(stars, "fade", "with", delay=300, dur=1900, level="subtle")
    m.add(shimmer, "fade", "with", delay=900, dur=1500, level="subtle")
    m.add(hub, "zoom_fade", "with", delay=500, dur=800, scale_from=0.6, level="subtle")
    for e in ring:
        m.add(e, "zoom_fade", "with", delay=750, dur=700, scale_from=0.6, level="subtle")
    m.add(hub_t, "fade", "with", delay=900, dur=500, level="subtle")
    for i, ((disc, ic), (t1, t2)) in enumerate(zip(discs, labels)):
        d0 = 1000 + 250 * i
        m.add(disc, "zoom_fade", "with", delay=d0, dur=500, scale_from=0.5, level="subtle")
        m.add(ic, "fade", "with", delay=d0 + 200, dur=400, level="subtle")
        m.add(t1, "fade", "with", delay=d0 + 250, dur=400, level="subtle")
        m.add(t2, "fade", "with", delay=d0 + 330, dur=400, level="subtle")
    if not living.calm(c):
        m.add(shimmer, "breathe", "with", delay=2600, dur=6700, repeat=-1, ambient=True, scale_by=1.0, depth=0.85,
              level="subtle")
    # light runs the mesh from spokes to the hub, by the shortest way through it
    graph: dict = {}
    for a, b in edges:
        w = math.dist(pts[a], pts[b])
        graph.setdefault(a, []).append((b, w))
        graph.setdefault(b, []).append((a, w))
    import heapq
    dist, prev, heap = {0: 0.0}, {}, [(0.0, 0)]
    while heap:
        dd, u = heapq.heappop(heap)
        if dd > dist.get(u, 1e9):
            continue
        for v, w in graph.get(u, []):
            if dd + w < dist.get(v, 1e9):
                dist[v], prev[v] = dd + w, u
                heapq.heappush(heap, (dd + w, v))
    runs = [i + 1 for i in range(n) if (i + 1) in prev]
    for k, j in enumerate(rnd.sample(runs, min(4, len(runs)))):
        way, u = [], j
        while u != 0:
            way.append(pts[u])
            u = prev[u]
        way.append(pts[0])
        living.packets(c, m, living.Path.polyline(way), name=f"Mesh Light {k + 1}", size=0.11, tail=2, speed=1.3,
                       rest=1400, t0=0.3 + 0.17 * k, delay=2400 + 400 * k)
    if hl:
        living.halo(c, m, discs[hl - 1][0], delay=2200)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ hub and spoke: beacon
def hub_beacon(spec: dict, ctx: Ctx):
    """A beacon (Isometric #12, g3 I-6): the platform as a pedestal on the ground with a beam of light rising from it
    and the Ring floating in the beam; an isometric orbit round the pedestal, straight spokes from its rim to dots on
    the orbit, and each spoke's card on glass outside. Reveals one engine as the centre of a system."""
    rec = ctx.deck.add("hub_spoke", "Title Only")
    rec.meta["variant"] = "beacon"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    sp = clamp_items(spec["spokes"], 3, 6, ctx, "hub_spoke.spokes")
    n = len(sp)
    lit = _lit(c)
    cx = (L + R) / 2
    dw, dh = 2.4, 2.4 * ISO
    cy = BOTTOM - 1.35
    beam_h = min(2.4, cy - top - 0.15)
    ow, oh = dw * 2.0, dh * 2.0
    floor = c.shape("ellipse", cx - dw * 0.62, cy - dh * 0.5 + 0.2, dw * 1.24, dh * 1.1, name="Pedestal Shadow",
                    role="decor", overlap_ok=True,
                    fill_raw=fx.radial([("000000" if c.dark else "002C28", 0, 60 if c.dark else 18),
                                        ("000000" if c.dark else "002C28", 100, 0)]), line_raw="<a:ln><a:noFill/></a:ln>")
    orbit = c.shape("ellipse", cx - ow / 2, cy - oh / 2, ow, oh, name="Beacon Orbit", role="decor", overlap_ok=True,
                    fill_raw="<a:noFill/>", line_raw=c.line_xml(lit, 0.75, alpha=30))
    disc_fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint("128461", 80, 20)}</a:gs>'
                 f'<a:gs pos="60000">{fx.tint("128461")}</a:gs><a:gs pos="100000">{fx.tint("003E34")}</a:gs></a:gsLst>'
                 f'<a:path path="circle"><a:fillToRect l="45000" t="35000" r="55000" b="65000"/></a:path>'
                 f'<a:tileRect/></a:gradFill>')
    disc = c.shape("ellipse", cx - dw / 2, cy - dh / 2, dw, dh, name="Pedestal", role="panel", fill_raw=disc_fill,
                   line_raw=c.line_xml(lit, 1.0, alpha=45), overlap_ok=True)
    disc.fill = "128461"
    rim = c.shape("ellipse", cx - dw * 0.4, cy - dh * 0.4, dw * 0.8, dh * 0.8, name="Pedestal Rim", role="decor",
                  overlap_ok=True, fill_raw="<a:noFill/>", line_raw=c.line_xml(lit, 0.75, alpha=25))
    # the beam: its foot is the front half of the disc, so the light stands on the pedestal
    bw = dw * 0.62
    pts = [(cx - bw / 2, cy - beam_h), (cx + bw / 2, cy - beam_h)]
    for k in range(25):
        x = cx + bw / 2 - bw * k / 24
        y = cy + dh / 2 * math.sqrt(max(0.0, 1 - ((x - cx) / (dw / 2)) ** 2))
        pts.append((x, y))
    beam = glyph(c, Pen().poly(pts), name="Beam", color=lit, role="decor", cut=None, lift=False,
                 fill_raw=fx.linear([(lit, 0, 0), (lit, 70, 18 if c.dark else 22), (lit, 100, 38 if c.dark else 45)], 90),
                 line_raw="<a:ln><a:noFill/></a:ln>")
    beam.fill = None
    rd = min(1.15, beam_h * 0.45)
    ry_ = cy - beam_h * 0.6
    ring = c.ring(cx, ry_, rd, name="Beacon Ring", role="ring")
    # the engine's name under the pedestal, in the clear band before the orbit's front
    hub_t = c.text(cx - 1.5, cy + dh / 2 + 0.12, 3.0, 0.36, spec.get("hub", "Cato SASE Platform"), name="Hub Label",
                   size=14, min_size=11, font_role="body_semibold", align="ctr", max_lines=1)
    # spokes to the orbit and cards on glass outside it, half each side
    left, right = sp[: (n + 1) // 2], sp[(n + 1) // 2:]
    cards, spokes = [], []
    cw_ = min(3.0, (cx - ow / 2 - 0.35) - L)
    for side, group in ((-1, left), (1, right)):
        k_n = len(group)
        ys = [top + 0.35 + (BOTTOM - top - 0.7) * (j + 0.5) / k_n for j in range(k_n)]
        for j, (s_, y) in enumerate(zip(group, ys)):
            i = sp.index(s_)
            x0 = L if side < 0 else R - cw_
            ch_ = 0.9 if s_.get("text") else 0.6
            card = c.panel(x0, y - ch_ / 2, cw_, ch_, name=f"Spoke {i + 1} Card", radius=0.12)
            t1 = c.text(x0 + 0.18, y - ch_ / 2 + 0.1, cw_ - 0.36, 0.36, s_["title"], name=f"Spoke {i + 1} Label", size=15,
                        min_size=12, font_role="body_semibold", max_lines=1, anchor="ctr", container=card.id,
                        align="r" if side < 0 else "l")
            t2 = c.text(x0 + 0.18, y - ch_ / 2 + 0.46, cw_ - 0.36, 0.34, s_["text"], name=f"Spoke {i + 1} Text", size=12,
                        min_size=10.5, color=c.s["text_secondary"], max_lines=1, container=card.id,
                        align="r" if side < 0 else "l") if s_.get("text") else None
            # where the spoke meets the orbit: on the bearing from the pedestal to the card
            ax = x0 + cw_ if side < 0 else x0
            a = math.atan2((y - cy) / (oh / 2), (ax - cx) / (ow / 2))
            ox, oy = cx + ow / 2 * math.cos(a), cy + oh / 2 * math.sin(a)
            px, py = cx + dw / 2 * math.cos(a), cy + dh / 2 * math.sin(a)
            spoke = c.line(px, py, ox, oy, name=f"Spoke {i + 1}", color=lit, width=1.0, alpha=60, role="decor")
            lead = c.line(ox, oy, ax + (0.06 if side < 0 else -0.06), y, name=f"Spoke {i + 1} Leader", color=lit, width=0.75,
                          dash="sysDot", alpha=45, role="decor")
            dot = c.shape("ellipse", ox - 0.06, oy - 0.06, 0.12, 0.12, name=f"Spoke {i + 1} Dot", role="decor",
                          overlap_ok=True, fill_raw=fx.radial([(lit, 0, None), (lit, 100, 80)]),
                          line_raw="<a:ln><a:noFill/></a:ln>")
            spokes.append((spoke, dot, lead))
            cards.append((card, t1, t2))
    c.behind_content(*[e for trio in spokes for e in trio])
    # motion: the pedestal settles, the beam rises, the Ring appears in it, then the spokes reach out to the cards
    m.add(floor, "fade", "after", dur=500, level="subtle")
    m.add(disc, "zoom_fade", "with", dur=600, scale_from=0.8, level="subtle")
    m.add(rim, "fade", "with", delay=200, dur=500, level="subtle")
    m.add(beam, "wipe", "with", delay=400, dur=900, direction="bottom", level="subtle")
    for e in ring:
        m.add(e, "zoom_fade", "with", delay=1000, dur=700, scale_from=0.6, level="subtle")
    m.add(hub_t, "fade", "with", delay=1300, dur=400, level="subtle")
    m.add(orbit, "fade", "with", delay=1100, dur=600, level="subtle")
    for k, ((spoke, dot, lead), (card, t1, t2)) in enumerate(zip(spokes, cards)):
        d0 = 1500 + 200 * k
        m.add(spoke, "wipe", "with", delay=d0, dur=350, direction="left" if card.x > cx else "right")
        m.add(dot, "zoom_fade", "with", delay=d0 + 300, dur=250, scale_from=0.3)
        m.add(lead, "wipe", "with", delay=d0 + 350, dur=300, direction="left" if card.x > cx else "right")
        m.add(card, "fade", "with", delay=d0 + 450, dur=400, level="subtle")
        m.add(t1, "fade", "with", delay=d0 + 550, dur=350, level="subtle")
        m.add(t2, "fade", "with", delay=d0 + 620, dur=350)
    if not living.calm(c):
        m.add(beam, "breathe", "with", delay=2600, dur=5400, repeat=-1, ambient=True, scale_by=1.0, depth=0.35,
              level="subtle")
    living.packets(c, m, living.circle(cx, cy, ow / 2, oh / 2, start_deg=90), name="Orbit Light", size=0.1, tail=3,
                   speed=1.2, t0=0.3, delay=2400 + 200 * n)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ hub and spoke: glass lens
def hub_lens(spec: dict, ctx: Ctx):
    """A glass lens over the hub (Glass #15-#20, g4 G3): the spokes are lit discs on a ring, and a frosted polygon with
    as many sides sits over the centre, its corners reaching into the inner third of each disc. What the glass covers
    shows through it blurred - a twin of each covered part, clipped to the glass and softened - over the slide's own
    background cut out beneath (useBgFill), so the frost is real rather than a grey box. Numbers sit on the glass at
    each disc, the platform's name at its heart, and light circles inside the rim."""
    rec = ctx.deck.add("hub_spoke", "Title Only")
    rec.meta["variant"] = "lens"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    sp = clamp_items(spec["spokes"], 3, 8, ctx, "hub_spoke.spokes")
    n = len(sp)
    lit = _lit(c)
    hl = spec.get("highlight")
    off = math.pi / n if n % 2 == 0 else 0.0
    angs = [-math.pi / 2 + 2 * math.pi * i / n + off for i in range(n)]
    smax, smin = max(math.sin(a) for a in angs), min(math.sin(a) for a in angs)
    avail = BOTTOM - top - 0.25
    nd = 1.45
    while nd > 0.8:
        rr = max(1.2 * nd, (nd + 0.16) / (2 * math.sin(math.pi / n)))
        if (smax - smin) * rr + nd <= avail:
            break
        nd -= 0.05
    cx = (L + R) / 2
    cy = top + 0.1 + nd / 2 + (-smin) * rr + (avail - (smax - smin) * rr - nd) / 2
    # the glass: a regular polygon with a flat side facing each disc (a disc for three), over its inner third
    r_in = rr - nd / 2 + nd / 3
    rp = r_in if n == 3 else r_in / math.cos(math.pi / n)
    gl = [(cx + rp * math.cos(2 * math.pi * k / 96), cy + rp * math.sin(2 * math.pi * k / 96)) for k in range(96)] \
        if n == 3 else [(cx + rp * math.cos(a + math.pi / n), cy + rp * math.sin(a + math.pi / n)) for a in angs]
    tones = ["128461", "006F53"]
    nodes, icons, twins = [], [], []
    for i, (s_, a) in enumerate(zip(sp, angs)):
        px, py = cx + rr * math.cos(a), cy + rr * math.sin(a)
        col = lit if hl == i + 1 else tones[i % 2]
        # radial light from the upper left, in the disc's own colour (lumMod/lumOff keep it on the palette)
        fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint(col, 80, 20)}</a:gs>'
                f'<a:gs pos="55000">{fx.tint(col)}</a:gs><a:gs pos="100000">{fx.tint(col, 75)}</a:gs></a:gsLst>'
                f'<a:path path="circle"><a:fillToRect l="35000" t="30000" r="65000" b="70000"/></a:path>'
                f'<a:tileRect/></a:gradFill>')
        node = c.shape("ellipse", px - nd / 2, py - nd / 2, nd, nd, name=f"Spoke {i + 1} Node", role="diagram",
                       fill_raw=fill, line_raw=fx.rim_line(c.dark, 0.75), overlap_ok=True,
                       effects_raw=fx.effects(fx.glow(lit, 8 * living.strength(c), 30)) if hl == i + 1 and c.dark
                       else fx.effects(fx.shadow("md", "002C28" if not c.dark else "000000")))
        node.fill = col
        nodes.append(node)
        # the icon sits in the part of the disc the glass leaves clear
        isz = nd * 0.36
        ix, iy = px + math.cos(a) * nd * 0.14 - isz / 2, py + math.sin(a) * nd * 0.14 - isz / 2
        icons.append(_icon_or_none(c, s_.get("icon") or s_["title"], ix, iy, isz, s_["title"], f"Spoke {i + 1} Icon",
                                   container=node.id, variant="dark"))
        disc = [(px + nd / 2 * math.cos(2 * math.pi * k / 64), py + nd / 2 * math.sin(2 * math.pi * k / 64)) for k in range(64)]
        part = _clip_convex(disc, gl)
        twins.append((i, col, part))
    occ = c.paper(Pen().poly(gl), name="Lens Ground", role="decor", shadow_deg=None if c.dark else 45, blur=26, dist=12,
                  strength=1.0)
    bloom = c.shape("ellipse", cx - r_in, cy - r_in, 2 * r_in, 2 * r_in, name="Lens Light", role="decor", overlap_ok=True,
                    fill_raw=fx.radial([(lit, 0, 22 if c.dark else 12), (lit, 70, 4), (lit, 100, 0)]),
                    line_raw="<a:ln><a:noFill/></a:ln>")
    soft, twin_of = [], {}
    for i, col, part in twins:
        if len(part) < 3:
            continue
        xs, ys = [q[0] for q in part], [q[1] for q in part]
        short = min(max(xs) - min(xs), max(ys) - min(ys))
        tw_ = glyph(c, Pen().poly(part), name=f"Spoke {i + 1} Twin", color=col, role="decor", cut=None, lift=False,
                    fill_raw=fx.radial([(col, 0, 100 if c.dark else 60), (col, 100, 80 if c.dark else 45)]),
                    line_raw="<a:ln><a:noFill/></a:ln>",
                    effects_raw=fx.effects(fx.soft_edge(min(14, max(5, 0.16 * short * 72)))))
        if not c.dark:
            tw_.fill = mix(mix(c.bg_hex, col, 0.5), "FFFFFF", 0.25)   # what shows through the milky glass
        soft.append(tw_)
        twin_of[i] = tw_
    gfill, gline, _ = fx.glass("FFFFFF", 1.5 if c.dark else 3.2)
    glass = glyph(c, Pen().poly(gl), name="Lens", color="FFFFFF", role="panel", cut=None, lift=False, fill_raw=gfill,
                  line_raw=gline if c.dark else c.line_xml(c.s["brand"], 0.75, alpha=45), effects_raw="")
    glass.fill = mix(c.bg_hex, "FFFFFF", 0.1 if c.dark else 0.3)
    # on the glass: each disc's number just inside its corner, and the platform at the heart
    nums = []
    for i, a in enumerate(angs):
        rn = r_in - 0.22
        nx, ny = cx + rn * math.cos(a), cy + rn * math.sin(a)
        nums.append(c.text(nx - 0.3, ny - 0.16, 0.6, 0.32, f"{i + 1:02d}", name=f"Spoke {i + 1} Number", size=13,
                           font_role="body_semibold", color=c.ink(lit) if hl == i + 1 and c.dark else c.s["text"],
                           align="ctr", anchor="ctr", fit=False, autofit=False, container=(twin_of.get(i) or glass).id))
    rd = min(0.62, r_in * 0.55)
    ring = c.ring(cx, cy - 0.12 - rd / 2 + 0.1, rd, name="Hub Ring", role="ring")
    hub_t = c.text(cx - r_in * 0.75, cy + 0.12, r_in * 1.5, 0.5, spec.get("hub", "Cato SASE Platform"), name="Hub Label",
                   size=13, min_size=10.5, font_role="body_semibold", align="ctr", max_lines=2, container=glass.id)
    # the words outside, beside each disc
    labels = []
    for i, (s_, a) in enumerate(zip(sp, angs)):
        px, py = cx + rr * math.cos(a), cy + rr * math.sin(a)
        right = math.cos(a) >= -0.01
        lw = (R - (px + nd / 2 + 0.2)) if right else (px - nd / 2 - 0.2 - L)
        lw = min(3.2, lw)
        lx = px + nd / 2 + 0.2 if right else px - nd / 2 - 0.2 - lw
        al = "l" if right else "r"
        th = 0.4
        tx_h = _h(s_.get("text"), "body", 12.5, lw, 1.1) + 0.04 if s_.get("text") else 0
        y0 = py - (th + tx_h) / 2
        t1 = c.text(lx, y0, lw, th, s_["title"], name=f"Spoke {i + 1} Label", size=17, min_size=13, font_role="body_semibold",
                    max_lines=1, align=al, anchor="ctr")
        t2 = c.text(lx, y0 + th, lw, tx_h, s_["text"], name=f"Spoke {i + 1} Text", size=12.5, min_size=10.5,
                    color=c.s["text_secondary"], max_lines=2, align=al, line_spacing=1.1) if s_.get("text") else None
        labels.append((t1, t2))
    # motion: the discs fade in one by one, then the glass frosts over them and its words settle
    for i, (node, ic) in enumerate(zip(nodes, icons)):
        m.add(node, "fade", "after" if i == 0 else "with", delay=0 if i == 0 else 250 * i, dur=750, level="subtle")
        m.add(ic, "fade", "with", delay=250 * i + 200, dur=500, level="subtle")
    g0 = 250 * n + 150
    for e in [occ, bloom] + soft + [glass]:
        m.add(e, "fade", "with", delay=g0, dur=1500, level="subtle")
    for e in ring:
        m.add(e, "zoom_fade", "with", delay=g0 + 700, dur=800, scale_from=0.6, level="subtle")
    m.add(hub_t, "fade", "with", delay=g0 + 900, dur=700, level="subtle")
    for i, e in enumerate(nums):
        m.add(e, "fade", "with", delay=g0 + 900 + 120 * i, dur=500, level="subtle")
    for i, (t1, t2) in enumerate(labels):
        m.stagger([t1, t2], "fade", first="with", gap=90, dur=450, level="subtle")
    living.packets(c, m, living.circle(cx, cy, r_in - 0.55), name="Lens Packet", size=0.1, tail=2, speed=2.2, rest=600,
                   delay=g0 + 1600)
    if hl:
        living.halo(c, m, nodes[hl - 1], delay=g0 + 1200)
    source_line(rec, spec.get("source"))
    return rec


BR_PW, BR_PH = 3.3, 0.86              # a branches pill that carries a spoke's text under its title


def _branch_text(spokes) -> float | None:
    """The size a branches pill sets its spokes' `text` at, or None: no spoke has text, or a spoke's text (or its
    title, which then has one line) will not go in the pill. 2.0: the pills dropped spoke text without a word."""
    sp = [s_ for s_ in (spokes or [])[:8] if isinstance(s_, dict)]
    if not any(str(s_.get("text") or "").strip() for s_ in sp):
        return None
    tw = (BR_PW - 0.94) * PT_PER_IN
    if any(not textfit.fit(plain(str(s_.get("title") or "")), "body_semibold", tw, 99 * PT_PER_IN, 14, 12, 1.0,
                           max_lines=1).fits for s_ in sp):
        return None
    pt = 11.5
    for s_ in sp:
        if str(s_.get("text") or "").strip():
            f = textfit.fit(plain(str(s_["text"])), "body", tw, 99 * PT_PER_IN, 11.5, 10.5, 1.1, max_lines=2)
            if not f.fits or f.broken_word:
                return None
            pt = min(pt, f.pt)
    return pt


def _branch_drops(spec: dict) -> tuple:
    """What branches would leave out: spoke text it cannot set in its pills (registered in DROPS by narrative.py,
    which loads with the package: this module loads only when a slide needs it)."""
    has = any(isinstance(s_, dict) and str(s_.get("text") or "").strip() for s_ in spec.get("spokes") or [])
    return ("spokes.text",) if has and _branch_text(spec.get("spokes")) is None else ()


def hub_spoke(spec: dict, ctx: Ctx, variant: str):
    rec = ctx.deck.add("hub_spoke", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    sp = clamp_items(spec["spokes"], 3, 8, ctx, "hub_spoke.spokes")
    n = len(sp)
    tpt = _branch_text(sp)                   # the spokes' text goes in the pills (None: titles only)
    left, right = sp[: n // 2], sp[n // 2:]
    cx, cy = (L + R) / 2, (top + BOTTOM) / 2 + 0.05
    hd = 1.9
    lit = _lit(c)
    hub = c.shape("ellipse", cx - hd / 2, cy - hd / 2, hd, hd, name="Hub", role="panel", fill=c.s["panel"] if c.dark else "FFFFFF",
                  line=c.s["brand"], line_w=1.0,
                  effects_raw=fx.effects(fx.glow(lit, 10 * living.strength(c), 28)) if c.dark else fx.effects(fx.shadow("lg", "002C28")))
    ring = c.ring(cx, cy - 0.22, 0.78, name="Hub Ring", role="ring")
    hub_t = c.text(cx - 0.8, cy + 0.25, 1.6, 0.55, spec.get("hub", "Cato SASE Platform"), name="Hub Label", size=12.5,
                   min_size=10.5, font_role="body_semibold", align="ctr", max_lines=2, container=hub.id)
    pw, phh = (BR_PW, BR_PH) if tpt else (3.0, 0.66)
    made = []
    for side, items in (("l", left), ("r", right)):
        k = len(items)
        if not k:
            continue
        span = min(BOTTOM - top - 0.2, k * (1.1 if tpt else 0.95))
        for j, it in enumerate(items):
            y = cy - span / 2 + span * (j + 0.5) / k
            x = L if side == "l" else R - pw
            hl = it.get("highlight")
            pill = c.shape("roundRect", x, y - phh / 2, pw, phh, name=f"Branch {len(made) + 1}", role="panel",
                           fill=lit if hl else c.s["panel"], adj={"adj": 50000}, line=None if hl else c.s["panel_line"],
                           effects_raw=fx.effects(fx.glow(lit, 6, 30)) if hl and c.dark else None)
            ink = c.ink(pill.fill) if hl else c.s["text"]
            isz = 0.4
            ic = _icon_or_none(c, it.get("icon") or it.get("title"), x + 0.16 if side == "l" else x + pw - 0.16 - isz,
                               y - isz / 2, isz, it.get("title"), f"Branch {len(made) + 1} Icon", container=pill.id,
                               variant="light" if ink == "000000" else None)
            tx = x + (0.7 if (ic and side == "l") else 0.24)
            sub = str(it.get("text") or "").strip() if tpt else ""
            if sub:
                # the title on one line and the spoke's text under it, the pair centred in the pill
                th = textfit.first_line_pt(14) / PT_PER_IN
                sh = textfit.measure(plain(sub), "body", tpt, (pw - 0.94) * PT_PER_IN, 1.1).height_pt / PT_PER_IN
                ty = y - (th + 0.05 + sh) / 2
                t = c.text(tx if side == "l" else x + 0.24, ty, pw - 0.94, th + 0.04, it["title"],
                           name=f"Branch {len(made) + 1} Title", size=14, min_size=12, font_role="body_semibold",
                           color=ink, align="l", max_lines=1, container=pill.id)
                t2 = c.text(tx if side == "l" else x + 0.24, ty + th + 0.05, pw - 0.94, sh + 0.06, sub,
                            name=f"Branch {len(made) + 1} Text", size=tpt, min_size=10.5, line_spacing=1.1,
                            color=ink if hl else c.s["text_secondary"], align="l", max_lines=2, container=pill.id)
                t = (t, t2)
            else:
                t = c.text(tx if side == "l" else x + 0.24, y - phh / 2, pw - 0.94, phh, it["title"],
                           name=f"Branch {len(made) + 1} Title", size=14, min_size=10.5, font_role="body_semibold",
                           color=ink, anchor="ctr", align="l", max_lines=2, container=pill.id)
            a = (x + pw + 0.02, y) if side == "l" else (x - 0.02, y)
            fan = max(-40.0, min(40.0, (y - cy) * 26))          # attach round the hub, fanned by height
            b = polar(cx, cy, hd / 2 + 0.03, 180 - fan if side == "l" else fan)
            path = living.s_curve(a, b, axis="h") if side == "l" else living.s_curve(b, a, axis="h")
            ln = living.link(c, path, name=f"Branch {len(made) + 1} Link", color=lit if hl else c.s["brand"], width=1.6, lit=True)
            c.behind_content(ln)
            made.append((pill, ic, t, ln, side))
    m.add(hub, "zoom_fade", "after", dur=600, scale_from=0.6, level="subtle")
    m.add(ring[0], "zoom_fade", "with", delay=150, dur=700, scale_from=0.5, level="subtle")
    m.add(hub_t, "fade", "with", delay=300, dur=400)
    living.halo(c, m, hub, delay=600, pad=0.09)
    for i, (pill, ic, t, ln, side) in enumerate(made):
        m.add(ln, "wipe", "after" if i == 0 else "with", delay=0 if i == 0 else 160 * i, dur=600,
              direction="right" if side == "l" else "left", level="subtle")
        m.add(pill, "glide", "with", delay=160 * i + 300, dur=500, dx=0.02 if side == "l" else -0.02, level="subtle")
        m.add(ic, "fade", "with", delay=160 * i + 450, dur=350)
        t, t2 = t if isinstance(t, tuple) else (t, None)
        m.add(t, "fade", "with", delay=160 * i + 450, dur=350, level="subtle")
        m.add(t2, "fade", "with", delay=160 * i + 550, dur=350, level="subtle")
        living.packets(c, m, ln.path if side == "r" else ln.path.reversed(), name=f"Branch {i + 1} Light", size=0.08,
                       speed=1.3, rest=600 + 180 * i, delay=2000 + 160 * i, t0=0.3)
    source_line(rec, spec.get("source"))
    return rec
