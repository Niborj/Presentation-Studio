"""Diagram archetypes - native shapes only, built step by step."""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import PT_PER_IN, plain
from ..icons import find as find_icon
from .base import CW, L, R, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line


def _icon_or_none(c, query, x, y, size, label, name, container=None, variant=None):
    if not query:
        return None
    n = find_icon(query, variant or c.surface_name)
    if not n:
        return None
    on = next((e.fill for e in c.elements if e.id == container and e.fill and len(e.fill) == 6
               and e.meta.get("prst") not in ("donut", "blockArc")), None) if container else None
    el = c.icon(n, x, y, size, label=label, el_name=name, variant=variant, on=on)
    el.container = container
    return el


def process(spec: dict, ctx: Ctx):
    variant = ctx.variant("process", spec)
    if variant == "serpentine":
        from . import variants
        return variants.process_serpentine(spec, ctx)
    rec = ctx.deck.add("process", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    steps = clamp_items(spec["steps"], 2, 6, ctx, "process.steps")
    n = len(steps)
    rec.meta["variant"] = variant
    if variant == "column" and n <= 5:
        return _process_column(spec, ctx, rec, c, m, steps, kicker, head)
    slot = CW / n
    node_d = 1.15 if n <= 4 else 0.95
    cy = 3.45
    w_lab = min(2.8, slot - 0.25)
    frame_motion(m, kicker, head)
    # hops: the steps stand in one row, so each hands on to the next along a straight lit connector, and one
    # point of light relays down the chain forever
    hop_run = 1100
    hops = []
    for i in range(n - 1):
        x0, x1 = L + slot * (i + 0.5) + node_d / 2 + 0.12, L + slot * (i + 1.5) - node_d / 2 - 0.12
        hops.append(living.Path.line((x0, cy), (x1, cy)))
    for i, s in enumerate(steps):
        cx = L + slot * (i + 0.5)
        hl = s.get("highlight")
        node = c.ring(cx, cy, node_d, name=f"Step {i + 1} Ring", kind="disc" if hl else "foundational",
                      color=c.s["accent"] if hl else c.s["brand"], thickness=0.1, role="diagram", overlap_ok=False)[0]
        glow = living.halo(c, None, node, pad=0.08 if hl else 0.05, color=c.s["accent"] if hl else c.s["brand"])
        # on the lit disc the icon takes the ink that reads on its fill: dark on the bright accent, white on brand green
        icon = _icon_or_none(c, s.get("icon"), cx - node_d * 0.27, cy - node_d * 0.27, node_d * 0.54, s["title"], f"Step {i + 1} Icon",
                             container=node.id, variant=("light" if c.dark else "green") if hl else None)
        num = None
        if icon is None:
            num = c.text(cx - node_d / 2, cy - 0.22, node_d, 0.44, f"{i + 1:02d}", name=f"Step {i + 1} Number", size=19,
                         font_role="headline", align="ctr", anchor="ctr", color=c.ink() if hl else c.s["accent"],
                         fit=False, autofit=False, container=node.id)
        t = c.text(cx - w_lab / 2, cy + node_d / 2 + 0.32, w_lab, 0.8, s["title"], name=f"Step {i + 1} Title", size=19, min_size=14,
                   font_role="body_semibold", align="ctr", max_lines=2)
        d = c.text(cx - w_lab / 2, cy + node_d / 2 + 0.32 + t.text_h + 0.14, w_lab, 1.5, s["text"], name=f"Step {i + 1} Text",
                   size=15, min_size=12, color=c.s["text_secondary"], align="ctr", max_lines=4, line_spacing=1.2) if s.get("text") else None
        trig = "after" if i == 0 else m.step
        m.add(node, "zoom_fade", trig, dur=500, scale_from=0.6, level="subtle")
        living.animate_halo(m, glow, delay=200, period=2600 + 230 * i)
        m.add(icon or num, "fade", "with", delay=150, dur=400, level="subtle")
        m.add(t, "float_up", "with", delay=200, dur=500, level="subtle")
        m.add(d, "fade", "with", delay=320, dur=500, level="subtle")
        if i < n - 1:
            ln = living.link(c, hops[i], name=f"Flow {i + 1}", color=c.s["accent"], width=1.75, tail="triangle")
            m.add(ln, "wipe", "after", direction="left", dur=420, level="subtle")
    # the relay, once the whole chain is there: hop k lights up as hop k-1 lands, so one point of light
    # walks the process from first step to last, forever
    for i, hop in enumerate(hops):
        living.packets(c, m, hop, name=f"Relay {i + 1}", trigger="after" if i == 0 else "with", delay=hop_run * i,
                       speed=hop.length() / (hop_run / 1000), rest=hop_run * (n - 2) + 600, count=1, t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


def _process_column(spec, ctx, rec, c, m, steps, kicker, head):
    """The steps run down the page: a node per step on a straight lit spine, the step's title beside it and what
    happens in a measure to the right - a mechanism read like a checklist rather than a road."""
    n = len(steps)
    top, bottom = 2.2, 6.3
    pitch = (bottom - top) / n
    node_d = min(0.8, pitch - 0.22)
    nx = L + node_d / 2 + 0.05
    frame_motion(m, kicker, head)
    nodes = []
    for i, s_ in enumerate(steps):
        cy = top + pitch * (i + 0.5)
        hl = s_.get("highlight")
        node = c.ring(nx, cy, node_d, name=f"Step {i + 1} Ring", kind="disc" if hl else "foundational",
                      color=c.s["accent"] if hl else c.s["brand"], thickness=0.1, role="diagram", overlap_ok=False)[0]
        glow = living.halo(c, None, node, pad=0.06 if hl else 0.04, color=c.s["accent"] if hl else c.s["brand"])
        icon = _icon_or_none(c, s_.get("icon"), nx - node_d * 0.27, cy - node_d * 0.27, node_d * 0.54, s_["title"],
                             f"Step {i + 1} Icon", container=node.id, variant=("light" if c.dark else "green") if hl else None)
        num = None if icon is not None else c.text(nx - node_d / 2, cy - 0.2, node_d, 0.4, f"{i + 1:02d}", name=f"Step {i + 1} Number",
                                                   size=16, font_role="headline", align="ctr", anchor="ctr",
                                                   color=c.ink() if hl else c.s["accent"], fit=False, autofit=False,
                                                   container=node.id)
        t = c.text(L + node_d + 0.45, cy - 0.3, 4.1, 0.6, s_["title"], name=f"Step {i + 1} Title", size=20, min_size=14,
                   font_role="body_semibold", anchor="ctr", max_lines=2, line_spacing=1.05)
        d = c.text(L + node_d + 4.85, cy - pitch / 2 + 0.1, R - (L + node_d + 4.85), pitch - 0.2, s_["text"],
                   name=f"Step {i + 1} Text", size=16, min_size=12, color=c.s["text_secondary"], anchor="ctr", max_lines=3,
                   line_spacing=1.2) if s_.get("text") else None
        nodes.append((cy, node, glow, icon or num, t, d))
    spine = []
    for (y0, *_), (y1, *__) in zip(nodes, nodes[1:]):
        spine.append(living.Path.line((nx, y0 + node_d / 2 + 0.08), (nx, y1 - node_d / 2 - 0.08)))
    for i, (cy, node, glow, mark, t, d) in enumerate(nodes):
        trig = "after" if i == 0 else m.step
        m.add(node, "zoom_fade", trig, dur=450, scale_from=0.6, level="subtle")
        living.animate_halo(m, glow, delay=200, period=2600 + 230 * i)
        m.add(mark, "fade", "with", delay=120, dur=350, level="subtle")
        m.add(t, "float_up", "with", delay=180, dur=450, level="subtle")
        m.add(d, "fade", "with", delay=300, dur=450, level="subtle")
        if i < n - 1:
            ln = living.link(c, spine[i], name=f"Flow {i + 1}", color=c.s["accent"], width=1.75, tail="triangle")
            m.add(ln, "wipe", "after", direction="top", dur=380, level="subtle")
    run = 900
    for i, hop in enumerate(spine):
        living.packets(c, m, hop, name=f"Relay {i + 1}", trigger="after" if i == 0 else "with", delay=run * i,
                       speed=hop.length() / (run / 1000), rest=run * (n - 2) + 600, count=1, t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


def cycle(spec: dict, ctx: Ctx):
    v = ctx.variant("cycle", spec)
    if v != "ring":
        from . import variants
        return variants.cycle(spec, ctx, v)
    rec = ctx.deck.add("cycle", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {**spec}, w=5.6, max_lines=3)
    st = clamp_items(spec["stages"], 3, 6, ctx, "cycle.stages")
    n = len(st)
    cx, cy, d = 8.75, 4.25, 3.8
    gap = 5.0
    frame_motion(m, kicker, head)
    co = spec.get("callout")
    lead = c.text(L, 2.6, 4.2, 2.05 if co else 3.4, spec["lead"], name="Cycle Lead", size=18, min_size=14,
                  color=c.s["text_secondary"], line_spacing=1.25, space_after_pt=6 if isinstance(spec["lead"], list) else 0) \
        if spec.get("lead") else None
    m.add(lead, "fade", "after", dur=500)
    callout = []
    if co:
        # a documented case beside the loop: the evidence that makes the abstract loop real
        body, ttl = co.get("text", ""), (co.get("title") or "").upper()
        bh = textfit.measure(plain(body), "body", 13, 3.9 * PT_PER_IN, 1.15).height_pt / PT_PER_IN
        th = textfit.measure(ttl, "body_semibold", 10.5, 3.9 * PT_PER_IN, 1.1, 1.4).height_pt / PT_PER_IN + 0.04 if ttl else 0
        ch = 0.18 + (th + 0.1 if ttl else 0) + bh + 0.24
        cy0 = 6.3 - ch
        box = c.panel(L, cy0, 4.35, ch, name="Callout", radius=0.12)
        callout.append(box)
        if ttl:
            callout.append(c.text(L + 0.22, cy0 + 0.18, 3.9, th, ttl, name="Callout Title", size=10.5, font_role="body_semibold",
                                  color=c.accent_text, spacing=1.4, line_spacing=1.1, max_lines=2, fit=False, autofit=False,
                                  container=box.id))
        ty = cy0 + 0.18 + (th + 0.1 if ttl else 0)
        callout.append(c.text(L + 0.22, ty, 3.9, cy0 + ch - 0.12 - ty, body, name="Callout Text", size=13, min_size=11,
                              line_spacing=1.15, container=box.id))
    center = c.text(cx - 0.95, cy - 0.45, 1.9, 0.9, spec.get("center", ""), name="Cycle Center", size=17, min_size=12,
                    font_role="headline", align="ctr", anchor="ctr", max_lines=3) if spec.get("center") else None
    for i, s in enumerate(st):
        a0 = 270 + 360 * i / n + gap / 2
        a1 = 270 + 360 * (i + 1) / n - gap / 2
        col = c.s["accent"] if s.get("highlight") else c.s["brand"]
        lit = fx.effects(fx.glow(col, 7 * living.strength(c), 34 * living.strength(c))) if c.dark else None
        seg = c.arc(cx, cy, d, a0 % 360, a1 % 360, name=f"Stage {i + 1} Segment", color=col, thickness=0.12, effects_raw=lit)
        mid = math.radians((a0 + a1) / 2)
        lx, ly = cx + (d / 2 + 0.35) * math.cos(mid), cy + (d / 2 + 0.35) * math.sin(mid)
        lw = 2.1
        right = math.cos(mid) >= -0.05
        x = lx if right else lx - lw
        if abs(math.cos(mid)) < 0.3:
            x = lx - lw / 2
        x = min(max(x, L), R - lw)
        lab = c.text(x, ly - 0.3, lw, 0.6, s["title"], name=f"Stage {i + 1} Label", size=17, min_size=12,
                     font_role="body_semibold", align="l" if right and abs(math.cos(mid)) >= 0.3 else ("r" if not right and abs(math.cos(mid)) >= 0.3 else "ctr"),
                     anchor="ctr", max_lines=2)
        trig = "after" if i == 0 else m.step
        m.add(seg, "wheel", trig, dur=600, level="subtle")
        m.add(lab, "fade", "with", delay=250, dur=400, level="subtle")
    m.add(center, "fade", "after", dur=500)
    # the loop never stops: a comet circles the band and an inner orbit turns the other way
    band = d * 0.12                                         # a diagram's ring: no thicker than canvas.RING_MARK_MAX
    inner = living.orbit(c, None, cx, cy, d * 0.6, name="Cycle Orbit", alpha=45, width=0.9)
    c.behind_content(inner)
    if living.alive(m):
        m.add(inner, "fade", "with", delay=200, dur=800, level="subtle", ambient=True)
        m.add(inner, "spin_slow", "with", delay=200, dur=30000, turn=-360, repeat=-1, ambient=True, level="subtle")
    living.packets(c, m, living.circle(cx, cy, d / 2 - band / 2, start_deg=-90), name="Cycle Comet", size=0.17, tail=3,
                   speed=1.35, count=2 if m.on("cinematic") else 1, t0=0.08, delay=300)
    if callout:
        m.add(callout[0], "float_up", m.step, dur=550, offset=0.02, level="subtle")
        m.stagger(callout[1:], "fade", first="with", gap=120, dur=400, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def layers(spec: dict, ctx: Ctx):
    """Layered architecture. Layers are listed top->bottom, built bottom-up."""
    strict = getattr(ctx.deck.look, "strict", False)        # Cato Official: no exploded isometric stack
    v = "stack" if spec.get("explode") and not spec.get("variant") and not strict else ctx.variant("layers", spec)
    if v != "bars":
        from . import variants
        return variants.layers(spec, ctx, v)
    rec = ctx.deck.add("layers", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    ls = clamp_items(spec["layers"], 2, 6, ctx, "layers.layers")
    n = len(ls)
    top, bottom = 2.25, 6.35
    gap = 0.14
    h = (bottom - top - (n - 1) * gap) / n
    label_w = 2.55
    bar_x = L + label_w + 0.25
    bar_w = R - bar_x
    frame_motion(m, kicker, head)
    built = []
    for i, layer in enumerate(ls):
        y = top + i * (h + gap)
        hl = layer.get("highlight")
        bar = c.panel(bar_x, y, bar_w, h, name=f"Layer {i + 1} Bar", fill=c.s["brand"] if hl else c.s["panel"],
                      line=None if hl else c.s["panel_line"], radius=0.1)
        lab = c.text(L, y, label_w, h, layer["title"], name=f"Layer {i + 1} Label", size=16, min_size=12,
                     font_role="body_semibold", anchor="ctr", max_lines=3, color=c.s["accent"] if hl else c.s["text"])
        items = layer.get("items", [])
        chips = []
        if items:
            k = len(items)
            cg = 0.14
            cw = (bar_w - 0.4 - (k - 1) * cg) / k
            ch = min(0.56, h - 0.28)
            # an item that wraps gets the smaller size and a chip deep enough for its two lines
            c_pt = 12 if cw > 1.2 else 10.5
            if any(len(textfit.wrap(plain(it), "body_medium", c_pt, (cw - 0.2) * PT_PER_IN)) > 1 for it in items):
                c_pt = 10.5
                lines = max(len(textfit.wrap(plain(it), "body_medium", c_pt, (cw - 0.2) * PT_PER_IN)) for it in items)
                ch = max(ch, min(h - 0.1, lines * c_pt * 1.2 / PT_PER_IN + 0.14))
            for j, it in enumerate(items):
                chip = c.panel(bar_x + 0.2 + j * (cw + cg), y + (h - ch) / 2, cw, ch, name=f"Layer {i + 1} Item {j + 1}",
                               fill="005543" if (hl and c.surface_name == "light") else ("000000" if hl else
                                                                                         ("FFFFFF" if c.surface_name == "light" else c.s["panel_line"])),
                               alpha=None if not hl or c.surface_name == "light" else 35, radius=0.08, container=None,
                               text_xml=c.paragraphs_xml([it], size=c_pt,
                                                         color=c.s["text"] if not hl else "FFFFFF", font_role="body_medium",
                                                         align="ctr", line_spacing=1.0))
                chip.text, chip.size_pt, chip.color, chip.font_role = it, c_pt, (c.s["text"] if not hl else "FFFFFF"), "body_medium"
                chip.container = bar.id
                chips.append(chip)
        # a scan beam sweeps every layer, over its chips: the stack is being read, all the time
        sweep = living.beam(c, None, bar_x + 0.06, y + 0.05, bar_w - 0.12, h - 0.1, name=f"Layer {i + 1} Scan", t0=0.25 + 0.17 * (i % 4))
        glow = living.halo(c, None, bar, prst="roundRect", pad=0.05, adj={"adj": int(min(50000, 0.14 / min(bar_w, h) * 100000))}) \
            if hl else None
        built.append((bar, lab, chips, sweep, glow, y))
    for k, (bar, lab, chips, sweep, glow, y) in enumerate(reversed(built)):
        trig = "after" if k == 0 else m.step
        m.add(bar, "float_up", trig, dur=550, offset=0.02, level="subtle")
        living.animate_halo(m, glow, delay=300, period=3000)
        m.add(lab, "fade", "with", delay=120, dur=450, level="subtle")
        for j, ch in enumerate(chips):
            m.add(ch, "fade", "with", delay=200 + j * 70, dur=350)
        living.animate_beam(m, sweep, bar_x + 0.06, bar_w - 0.12, delay=600 + 450 * k, rest=1400 + 300 * (k % 3))
    source_line(rec, spec.get("source"))
    return rec


def hub_spoke(spec: dict, ctx: Ctx):
    v = ctx.variant("hub_spoke", spec)
    if v == "lens":
        from . import variants
        return variants.hub_lens(spec, ctx)
    if v == "constellation":
        from . import variants
        return variants.hub_constellation(spec, ctx)
    if v == "beacon":
        from . import variants
        return variants.hub_beacon(spec, ctx)
    if v != "radial":
        from . import variants
        return variants.hub_spoke(spec, ctx, v)
    rec = ctx.deck.add("hub_spoke", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    sp = clamp_items(spec["spokes"], 3, 8, ctx, "hub_spoke.spokes")
    n = len(sp)
    cx, cy, d = 6.67, 4.15, 2.15
    rx, ry = 4.55, 1.6
    nd = 0.95 if n < 7 else 0.85          # seven or eight spokes: the flank nodes sit closer, so they get smaller
    # under a two-line headline a label above a top spoke would meet the headline: set it beside its node instead
    head_bottom = head.y + head.text_h + 0.15 if head is not None else 0.0
    frame_motion(m, kicker, head)
    # the platform's field: a radar sweep and two counter-turning orbits of light behind everything
    sweep = living.radar(c, None, cx, cy, d * 1.95, name="Hub Radar")
    orbit_a = living.orbit(c, None, cx, cy, d * 1.34, name="Hub Orbit", alpha=60, width=1.1)
    orbit_b = living.orbit(c, None, cx, cy, d * 1.66, name="Hub Orbit Outer", dash="lgDashDot", alpha=30, width=0.75)
    c.behind_content(sweep, orbit_b, orbit_a)
    lines, nodes, paths = [], [], []
    for i, s in enumerate(sp):
        a = -math.pi / 2 + 2 * math.pi * i / n + (math.pi / n if n % 2 == 0 else 0)
        px, py = cx + rx * math.cos(a), cy + ry * math.sin(a)
        ex, ey = cx + (d / 2 + 0.05) * math.cos(a), cy + (d / 2 + 0.05) * math.sin(a)
        # spokes radiate: a straight line from the platform's rim to each node (diagonal where the node is),
        # while the orbits behind keep the circular motion
        path = living.Path.line((ex, ey), (px - (nd / 2 + 0.06) * math.cos(a), py - (nd / 2 + 0.06) * math.sin(a)))
        paths.append(path)
        lines.append(living.link(c, path, name=f"Spoke {i + 1} Line", color=c.s["accent"], width=1.3))
        chip = c.ring(px, py, nd, name=f"Spoke {i + 1} Node", color=c.s["brand"], thickness=0.06, role="diagram",
                      overlap_ok=False)[0]
        glow = living.halo(c, None, chip, pad=0.05)
        icon = _icon_or_none(c, s.get("icon") or s["title"], px - 0.27, py - 0.27, 0.54, s["title"], f"Spoke {i + 1} Icon",
                             container=chip.id)
        lw = 2.2
        top_node = math.sin(a) < -0.6
        lx = min(max(px - lw / 2, L), R - lw)
        gap_ = 0.16 if n < 7 else 0.09          # clear of the node's halo; a crowded ring has less room to give
        ly = py - nd / 2 - 0.5 - gap_ if top_node else py + nd / 2 + gap_
        if top_node and ly < head_bottom:
            right, sw = math.cos(a) >= -1e-6, 1.7      # narrower, so it stops short of the next spoke's label
            lx = px + nd / 2 + 0.2 if right else px - nd / 2 - 0.2 - sw
            lab = c.text(lx, py - 0.25, sw, 0.5, s["title"], name=f"Spoke {i + 1} Label", size=15, min_size=11,
                         font_role="body_semibold", align="l" if right else "r", anchor="ctr", max_lines=2)
        else:
            lab = c.text(lx, ly, lw, 0.5, s["title"], name=f"Spoke {i + 1} Label", size=15, min_size=11,
                         font_role="body_semibold", align="ctr", anchor="b" if top_node else "t", max_lines=2)
        nodes.append((chip, glow, icon, lab))
    ring = c.ring(cx, cy, d, name="!!Ring Hero", color=c.s["ring"], role="diagram", overlap_ok=False)[0]
    hub = c.text(cx - 0.62, cy - 0.34, 1.24, 0.68, spec.get("hub", "Cato SASE Platform"), name="Hub Label", size=13,
                 min_size=10, font_role="body_semibold", align="ctr", anchor="ctr", max_lines=3, container=ring.id, line_spacing=1.0)
    m.add(ring, "zoom_fade", "after", dur=700, scale_from=0.7, level="subtle")
    m.add(hub, "fade", "with", delay=250, dur=450, level="subtle")
    for k, el in enumerate((sweep, orbit_a, orbit_b)):
        if el is not None and living.alive(m):
            m.add(el, "fade", "with", delay=300 + k * 150, dur=900, level="subtle", ambient=True)
            m.add(el, "spin_slow", "with", delay=300 + k * 150, dur=(6500, 30000, 36000)[k], turn=(360, 360, -360)[k],
                  repeat=-1, ambient=True, level="subtle")
    if c.dark and m.on("standard"):
        # a radar ripple keeps the platform 'live' while the presenter talks
        from ...animate.engine import Effect
        rip = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name="Hub Ripple", role="decor", overlap_ok=True, adj={"adj": 2500},
                      fill_raw=fx.ring_fill(c.s["accent"], 55), line_raw="<a:ln><a:noFill/></a:ln>")
        c.behind_content(rip)
        m.add(rip, "fade", "with", delay=400, dur=300)
        rec.plan.add(Effect(rip.id, "ripple", "with", delay_ms=1200, dur_ms=3200, repeat=-1, ambient=True,
                            is_text_shape=rip.is_text_shape))
    for i, (ln, path, (chip, glow, icon, lab)) in enumerate(zip(lines, paths, nodes)):
        trig = m.step if (ctx.trigger == "click" and i) else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 140
        m.add(ln, "wipe", trig, delay=dl, dur=420, direction=path.heading())
        m.add(chip, "zoom_fade", "with", delay=dl + 120, dur=400, scale_from=0.5)
        living.animate_halo(m, glow, delay=dl + 300, period=2700 + 190 * i)
        m.add(icon, "fade", "with", delay=dl + 200, dur=350)
        m.add(lab, "fade", "with", delay=dl + 220, dur=400)
        # traffic both ways: even spokes carry light in to the platform, odd ones carry it out
        living.packets(c, m, path.reversed() if i % 2 == 0 else path, name=f"Spoke {i + 1} Traffic", delay=dl + 520 + 170 * i,
                       speed=1.9, rest=900, t0=0.42 + 0.08 * (i % 3))
    source_line(rec, spec.get("source"))
    return rec


def _core_layout(items: list[str], core_w: float, core_h: float) -> dict:
    """Fit the flow core's item pills: one size for every pill, on one line where it fits (13 -> 11pt), else two
    lines (13 -> 10.5pt), else one line at 10.5pt. The ring and title give up height before the pills do."""
    full = {"pad": 0.4, "ring": 1.1, "gap": 0.15, "title_h": 0.55, "head": 2.35, "rgap": 0.12}
    if not items:
        return {**full, "cols": 1, "cw": 0.0, "chh": 0.0, "pt": 13.0, "lines": 1, "fits": True}
    cols = 2 if len(items) > 3 else 1
    rows = math.ceil(len(items) / cols)
    cw = (core_w - 0.6 - (cols - 1) * 0.16) / cols
    inner = (cw - 0.2) * PT_PER_IN - 1                      # a pill keeps PowerPoint's 0.1in side insets

    def lines(pt):
        wraps = [textfit.wrap(it, "body_medium", pt, inner) for it in items]
        broken = any(textfit.width_pt(ln, "body_medium", pt) > inner + 0.5 for w in wraps for ln in w)
        return max(len(w) for w in wraps), broken

    sizes = (13.0, 12.5, 12.0, 11.5, 11.0)
    pick = None
    for pt, most in [(p, 1) for p in sizes] + [(p, 2) for p in sizes + (10.5,)] + [(10.5, 1)]:
        n, broken = lines(pt)
        if broken or n > most:
            continue
        need = textfit.text_height_pt(n, "body_medium", pt) / PT_PER_IN + 0.16      # insets and a little air
        pick = (pt, n, need)
        room = core_h - (rows * need + (rows - 1) * 0.1 + 0.18)
        if room >= 2.35:                                    # the roomy core: pills up to 0.5in as before
            chh = max(need, min(0.5, (core_h - 2.6 - (rows - 1) * 0.12) / rows))
            return {**full, "cols": cols, "cw": cw, "chh": chh, "pt": pt, "lines": n, "fits": True}
        if room >= 1.45:                                    # the smallest head: 0.2 pad, 0.6 ring, 0.45 title
            t = (room - 1.45) / 0.9
            return {"pad": 0.2 + 0.2 * t, "ring": 0.6 + 0.5 * t, "gap": 0.1 + 0.05 * t, "title_h": 0.45 + 0.1 * t,
                    "head": room, "rgap": 0.1, "cols": cols, "cw": cw, "chh": need, "pt": pt, "lines": n, "fits": True}
    # nothing fits: the smallest head, pills squeezed into what is left (QA fails the overflowing text)
    pt, n, _ = pick or (10.5, lines(10.5)[0], 0.0)
    chh = max(0.2, (core_h - 1.45 - 0.18 - (rows - 1) * 0.1) / rows)
    return {"pad": 0.2, "ring": 0.6, "gap": 0.1, "title_h": 0.45, "head": 1.45, "rgap": 0.1, "cols": cols, "cw": cw,
            "chh": chh, "pt": pt, "lines": n, "fits": False}


def flow(spec: dict, ctx: Ctx):
    """Data path: sources fan into the Cato core and out to destinations on lit S-curves, with light streaming through."""
    rec = ctx.deck.add("flow", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    srcs = clamp_items(spec["sources"], 1, 5, ctx, "flow.sources")
    dsts = clamp_items(spec["destinations"], 1, 5, ctx, "flow.destinations")
    core = spec.get("core", {"title": "Cato SASE Platform", "items": []})
    top, bottom = 2.3, 6.3
    if spec.get("labels"):
        top = max(2.75, (head.y + head.text_h + 0.95) if head is not None else 2.75)
    col_w = 2.35
    core_x, core_w = 4.3, 4.73
    frame_motion(m, kicker, head)

    def column(items, x, prefix):
        out = []
        n = len(items)
        h = min(0.82, (bottom - top - (n - 1) * 0.22) / n)
        span = n * h + (n - 1) * 0.22
        y0 = top + (bottom - top - span) / 2
        for i, it in enumerate(items):
            y = y0 + i * (h + 0.22)
            box = c.panel(x, y, col_w, h, name=f"{prefix} {i + 1} Box", fill=c.s["panel"], line=c.s["panel_line"], radius=0.1)
            ic = _icon_or_none(c, it.get("icon") or it["title"], x + 0.16, y + (h - 0.46) / 2, 0.46, it["title"], f"{prefix} {i + 1} Icon",
                               container=box.id)
            tx = c.text(x + (0.75 if ic else 0.2), y + 0.08, col_w - (0.9 if ic else 0.4), h - 0.16, it["title"],
                        name=f"{prefix} {i + 1} Label", size=15, min_size=11, font_role="body_semibold", anchor="ctr",
                        max_lines=2, container=box.id)
            out.append((box, ic, tx, y + h / 2))
        return out

    left = column(srcs, L, "Source")
    right = column(dsts, R - col_w, "Destination")
    # optional column eyebrows: what each third of the path means ("shared context" -> "reasoning" -> "enforcement")
    labs = []
    for j, (lab, x, w) in enumerate(zip(spec.get("labels") or [], (L, core_x, R - col_w), (col_w, core_w, col_w))):
        if lab:
            labs.append(c.text(x, top - 0.56, w, 0.44, plain(lab).upper(), name=f"Column {j + 1} Label", size=10.5,
                               font_role="body_semibold", color=c.accent_text if j == 1 else c.s["text_secondary"], spacing=1.2,
                               line_spacing=1.1, align="l" if j == 0 else ("ctr" if j == 1 else "r"), max_lines=2, anchor="b",
                               min_size=10.5))
    core_box = c.panel(core_x, top, core_w, bottom - top, name="Core Panel", fill=c.s["panel"], line=c.s["brand"], radius=0.18)
    core_box_adj = {"adj": int(min(50000, 0.24 / min(core_w, bottom - top) * 100000))}
    items = core.get("items", [])
    lay = _core_layout([plain(it) for it in items], core_w, bottom - top)
    if not lay["fits"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: flow core items do not fit their pills at 10.5pt - shorten them "
                            f"(about 14 characters) or use fewer")
    core_ring = c.ring(core_x + core_w / 2, top + lay["pad"] + lay["ring"] / 2, lay["ring"], name="!!Ring Hero",
                       color=c.s["ring"], role="diagram", overlap_ok=True)[0]
    core_ring.container = core_box.id
    ct = c.text(core_x + 0.3, top + lay["pad"] + lay["ring"] + lay["gap"], core_w - 0.6, lay["title_h"], core["title"],
                name="Core Title", size=19, min_size=15, font_role="headline", align="ctr", max_lines=1, container=core_box.id)
    chips = []
    cols, cw, chh, pt = lay["cols"], lay["cw"], lay["chh"], lay["pt"]
    for j, it in enumerate(items):
        r_, k_ = divmod(j, cols)
        x = core_x + 0.3 + k_ * (cw + 0.16)
        y = top + lay["head"] + r_ * (chh + lay["rgap"])
        chip = c.panel(x, y, cw, chh, name=f"Core Item {j + 1}", fill=c.s["panel_line"], radius=0.08,
                       text_xml=c.paragraphs_xml([it], size=pt, color=c.s["text"], font_role="body_medium", align="ctr",
                                                 line_spacing=1.0))
        chip.text, chip.size_pt, chip.color, chip.font_role, chip.container = it, pt, c.s["text"], "body_medium", core_box.id
        chip.lines, chip.text_h = lay["lines"], textfit.text_height_pt(lay["lines"], "body_medium", pt) / PT_PER_IN
        chip.meta["fits"] = lay["fits"]
        chips.append(chip)
    # the fan: every source curves into the core and the core curves out to every destination, so the
    # diagram reads as one stream through Cato; light runs it continuously once each side is drawn
    mid = (top + bottom) / 2
    halo = living.halo(c, None, core_box, prst="roundRect", pad=0.06, adj=core_box_adj, color=c.s["accent"])

    def fan(rows, x0, x1, inbound):
        out = []
        k = len(rows)
        for i, (_, _, _, yy) in enumerate(rows):
            port = mid + (i - (k - 1) / 2) * 0.14          # a bundle at the core, not a single pinch point
            a, b = ((x0, yy), (x1, port)) if inbound else ((x0, port), (x1, yy))
            out.append(living.s_curve(a, b, tension=0.6))
        return out

    paths_l = fan(left, L + col_w + 0.05, core_x - 0.05, True)
    paths_r = fan(right, core_x + core_w + 0.05, R - col_w - 0.05, False)
    links_l = [living.link(c, p, name=f"Ingress {i + 1}", color=c.s["accent"], width=1.3) for i, p in enumerate(paths_l)]
    links_r = [living.link(c, p, name=f"Egress {i + 1}", color=c.s["accent"], width=1.3, tail="triangle")
               for i, p in enumerate(paths_r)]
    m.stagger(labs, "fade", first="after", gap=120, dur=400, level="subtle")
    for k, (box, ic, tx, _) in enumerate(left):
        m.stagger([box, ic, tx], "fade", first="after" if (k == 0 and not labs) else "with", gap=60, dur=400, level="subtle")
    for k, ln in enumerate(links_l):
        m.add(ln, "wipe", "after" if k == 0 else "with", direction="left", delay=k * 60, dur=450)
    streams = spec.get("packet", True)
    for k, p in enumerate(paths_l if streams else []):
        living.packets(c, m, p, name=f"Ingress {k + 1} Traffic", delay=500 + k * 260, speed=2.1, rest=700, t0=0.35 + 0.1 * k)
    m.add(core_box, "zoom_fade", m.step, dur=600, scale_from=0.92, level="subtle")
    living.animate_halo(m, halo, delay=350, period=3400)
    m.add(core_ring, "zoom_fade", "with", delay=200, dur=600, scale_from=0.6, level="subtle")
    m.add(ct, "fade", "with", delay=300, dur=450, level="subtle")
    for j, ch in enumerate(chips):
        m.add(ch, "fade", "with", delay=400 + j * 80, dur=350)
    for k, ln in enumerate(links_r):
        m.add(ln, "wipe", m.step if k == 0 else "with", direction="left", delay=k * 60, dur=450)
    for k, (box, ic, tx, _) in enumerate(right):
        m.stagger([box, ic, tx], "fade", first="with", gap=60, dur=400, level="subtle")
    for k, p in enumerate(paths_r if streams else []):
        living.packets(c, m, p, name=f"Egress {k + 1} Traffic", delay=450 + k * 260, speed=2.1, rest=700, t0=0.6 - 0.1 * k)
    source_line(rec, spec.get("source"))
    return rec


def matrix(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("matrix", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=5.4, max_lines=3)
    lead = c.text(L, 2.95, 4.9, 3.2, spec["lead"], name="Matrix Lead", size=17, min_size=13, color=c.s["text_secondary"],
                  line_spacing=1.2) if spec.get("lead") else None
    x0, y0, w, h = 6.55, 1.0, 6.0, 5.2
    q = clamp_items(spec["quadrants"], 4, 4, ctx, "matrix.quadrants")
    hl = spec.get("highlight")
    frame_motion(m, kicker, head)
    m.add(lead, "fade", "after", dur=500)
    ax = living.link(c, living.Path.line((x0, y0 + h), (x0 + w, y0 + h)), name="X Axis", color=c.s["accent"], width=1.25,
                     tail="triangle", alpha=80)
    ay = living.link(c, living.Path.line((x0, y0 + h), (x0, y0)), name="Y Axis", color=c.s["accent"], width=1.25,
                     tail="triangle", alpha=80)
    # axis names in the stronger grey (small text over a look's light) and clear of the lit axis arrows
    xl = c.text(x0 + w - 3.0, y0 + h + 0.14, 3.0, 0.3, spec.get("x_label", ""), name="X Label", size=11, font_role="body_semibold",
                color=c.s["text_secondary"], align="r", max_lines=1) if spec.get("x_label") else None
    yl = c.text(x0 + 0.22, y0 - 0.05, 3.0, 0.3, spec.get("y_label", ""), name="Y Label", size=11, font_role="body_semibold",
                color=c.s["text_secondary"], max_lines=1) if spec.get("y_label") else None
    m.add(ax, "wipe", "after", direction="left", dur=500)
    m.add(ay, "wipe", "with", direction="bottom", dur=500)
    m.add(xl, "fade", "with", delay=300, dur=400)
    m.add(yl, "fade", "with", delay=300, dur=400)
    gw, gh = (w - 0.45) / 2, (h - 0.55) / 2
    cells = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for i, (qd, (cx_, cy_)) in enumerate(zip(q, cells)):
        x = x0 + 0.25 + cx_ * (gw + 0.12)
        y = y0 + 0.3 + cy_ * (gh + 0.12)
        is_hl = hl == i + 1
        p = c.panel(x, y, gw, gh, name=f"Quadrant {i + 1}", fill=c.s["brand"] if is_hl else c.s["panel"], radius=0.1)
        t = c.text(x + 0.25, y + 0.25, gw - 0.5, 0.75, qd["title"], name=f"Quadrant {i + 1} Title", size=20, min_size=14,
                   font_role="headline", max_lines=2, container=p.id, color="FFFFFF" if is_hl else c.s["text"])
        tx = c.text(x + 0.25, y + 0.3 + t.text_h + 0.12, gw - 0.5, gh - t.text_h - 0.65, qd.get("text", ""), name=f"Quadrant {i + 1} Text",
                    size=15, min_size=11, color="FFFFFF" if is_hl else c.s["text_secondary"], container=p.id) if qd.get("text") else None
        m.stagger([p, t, tx], "fade", first="after" if i == 0 else "with", gap=80, dur=400, level="subtle")
        if is_hl:
            hl_el = p
    if hl:
        m.add(hl_el, "pulse", "after", dur=700)
        glow = living.halo(c, None, hl_el, prst="roundRect", pad=0.06, adj={"adj": int(min(50000, 0.16 / min(gw, gh) * 100000))})
        living.animate_halo(m, glow, delay=200, period=3200)
        # light runs up both axes towards the corner that matters
        living.packets(c, m, living.Path.line((x0, y0 + h), (x0 + w - 0.15, y0 + h)), name="X Axis Light", speed=1.6, rest=1600,
                       t0=0.6, delay=300)
        living.packets(c, m, living.Path.line((x0, y0 + h), (x0, y0 + 0.15)), name="Y Axis Light", speed=1.6, rest=1600,
                       t0=0.6, delay=900)
    source_line(rec, spec.get("source"))
    return rec


def capability_grid(spec: dict, ctx: Ctx):
    if ctx.variant("capability_grid", spec) == "hive":
        from .hive import capability_hive, words_fit
        if words_fit(spec):
            return capability_hive(spec, ctx)
        ctx.warnings.append(f"slide {ctx.slide_no}: capability_grid hive holds 3-6 capabilities with short lines - "
                            "drawn as the grid")
    rec = ctx.deck.add("capability_grid", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    items = clamp_items(spec["items"], 3, 8, ctx, "capability_grid.items")
    n = len(items)
    cols = 4 if n in (4, 7, 8) else 3
    rows = math.ceil(n / cols)
    gap_x, gap_y = 0.45, 0.35
    cw = (CW - (cols - 1) * gap_x) / cols
    top, bottom = 2.35, 6.35
    ch = (bottom - top - (rows - 1) * gap_y) / rows
    frame_motion(m, kicker, head)
    if rows == 1:
        # one row: stacked tiles (big icon, title, text), centred in the content area
        th = 3.2
        y0 = top + (bottom - top - th) / 2
        for i, it in enumerate(items):
            x = L + i * (cw + gap_x)
            rule = c.line(x, y0, x + cw, y0, name=f"Tile {i + 1} Rule", color=c.s["brand"] if it.get("highlight") else c.s["rule"],
                          width=2 if it.get("highlight") else 0.75)
            ic = _icon_or_none(c, it.get("icon") or it["title"], x, y0 + 0.35, 0.95, it["title"], f"Tile {i + 1} Icon")
            ty = y0 + (1.55 if ic else 0.35)
            t = c.text(x, ty, cw, 0.85, it["title"], name=f"Tile {i + 1} Title", size=22, min_size=15, font_role="headline",
                       max_lines=2, line_spacing=1.0)
            d = c.text(x, ty + t.text_h + 0.2, cw, y0 + th - (ty + t.text_h + 0.2), it["text"], name=f"Tile {i + 1} Text",
                       size=16, min_size=12, color=c.s["text_secondary"], line_spacing=1.2) if it.get("text") else None
            dl = i * 150
            m.add(rule, "wipe", "after" if i == 0 else "with", direction="left", delay=dl, dur=450)
            m.add(ic, "zoom_fade", "with", delay=dl + 120, dur=500, scale_from=0.7)
            m.add(t, "float_up", "with", delay=dl + 200, dur=500, level="subtle")
            m.add(d, "fade", "with", delay=dl + 300, dur=500, level="subtle")
        source_line(rec, spec.get("source"))
        return rec
    # one type size per role across the grid: the largest at which every tile's title (and text) fits
    def shared(key, role, w, h, size, lo, ls, lines=None):
        fits = [textfit.fit(plain(it[key]), role, w * PT_PER_IN, h * PT_PER_IN, size, lo, ls, max_lines=lines).pt
                for it in items if it.get(key)]
        return min(fits, default=size)
    t_pt = shared("title", "body_semibold", cw - 0.8, 0.6, 19, 14, 1.15, 2)
    d_pt = shared("text", "body", cw, ch - 1.1, 15, 12, 1.2)
    for i, it in enumerate(items):
        r_, k_ = divmod(i, cols)
        x = L + k_ * (cw + gap_x)
        y = top + r_ * (ch + gap_y)

        rule = c.line(x, y, x + cw, y, name=f"Tile {i + 1} Rule", color=c.s["brand"] if it.get("highlight") else c.s["rule"],
                      width=2 if it.get("highlight") else 0.75)
        ic = _icon_or_none(c, it.get("icon") or it["title"], x, y + 0.24, 0.6, it["title"], f"Tile {i + 1} Icon")
        tx0 = x + (0.8 if ic else 0)
        t = c.text(tx0, y + 0.24, cw - (0.8 if ic else 0), 0.6, it["title"], name=f"Tile {i + 1} Title", size=t_pt,
                   min_size=min(t_pt, 14), font_role="body_semibold", anchor="ctr" if ic else "t", max_lines=2)
        d = c.text(x, y + 1.02, cw, ch - 1.1, it["text"], name=f"Tile {i + 1} Text", size=d_pt, min_size=min(d_pt, 12),
                   color=c.s["text_secondary"], line_spacing=1.2) if it.get("text") else None

        dl = (r_ * cols + k_) * 90
        m.add(rule, "wipe", "after" if i == 0 else "with", direction="left", delay=dl, dur=400)
        m.add(ic, "fade", "with", delay=dl + 120, dur=400)
        m.add(t, "float_up", "with", delay=dl + 150, dur=450, level="subtle")
        m.add(d, "fade", "with", delay=dl + 230, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def ring_stats(spec: dict, ctx: Ctx):
    """Percentages as Cato Ring gauges: a track ring with an arc that sweeps to the value.
    Adapted from the example library's donut-progress stat slides, rendered flat in brand colours."""
    v = ctx.variant("ring_stats", spec)
    if v in ("dial", "faders"):
        from . import relief
        return relief.dial(spec, ctx) if v == "dial" else relief.faders(spec, ctx)
    if v != "gauges":
        from . import variants
        return variants.ring_stats(spec, ctx, v)
    rec = ctx.deck.add("ring_stats", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    stats = clamp_items(spec["stats"], 1, 4, ctx, "ring_stats.stats")
    n = len(stats)
    slot = CW / n
    d = min(2.6, slot - 0.6)
    cy = 3.65
    frame_motion(m, kicker, head)
    for i, st in enumerate(stats):
        cx = L + slot * (i + 0.5)
        pct = max(0.0, min(100.0, float(str(st["percent"]).rstrip("%"))))
        track = c.ring(cx, cy, d, name=f"Gauge {i + 1} Track", thickness=0.07, color=c.s["panel_line"], role="diagram",
                       overlap_ok=False)[0]
        start = 270.0
        end = (start + 3.6 * pct) % 360 if pct < 100 else start - 0.1
        col = c.s["accent"] if st.get("highlight", True) else c.s["brand"]
        arc = c.arc(cx, cy, d, start, end, name=f"Gauge {i + 1} Arc", color=col, thickness=0.07,
                    effects_raw=fx.effects(fx.glow(col, 7 * living.strength(c), 36 * living.strength(c))) if c.dark else None)
        arc.container = track.id
        # light keeps running up to the value, and the value's tip breathes
        r_mid = d / 2 - 0.07 * d / 2
        sweep = living.arc(cx, cy, r_mid, -90, -90 + 3.6 * min(pct, 99.9)) if pct > 2 else None
        ta = math.radians(-90 + 3.6 * min(pct, 99.9))
        tip = c.shape("ellipse", cx + r_mid * math.cos(ta) - 0.1, cy + r_mid * math.sin(ta) - 0.1, 0.2, 0.2,
                      name=f"Gauge {i + 1} Tip", role="decor", overlap_ok=True, fill_raw=living.dot_fill(c, col)[0],
                      line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=living.dot_fill(c, col)[1])
        val = c.text(cx - d / 2 + 0.2, cy - 0.45, d - 0.4, 0.9, st.get("value", f"{pct:g}%"), name=f"Gauge {i + 1} Value", number=True,
                     size=44, min_size=26, font_role="headline", align="ctr", anchor="ctr", max_lines=1, container=track.id,
                     autofit=False)
        lab = c.text(cx - slot / 2 + 0.2, cy + d / 2 + 0.3, slot - 0.4, 1.1, st["label"], name=f"Gauge {i + 1} Label", size=17,
                     min_size=13, align="ctr", max_lines=3, line_spacing=1.15)
        dl = i * 220
        m.add(track, "fade", "after" if i == 0 else "with", delay=dl, dur=400, level="subtle")
        m.add(arc, "wheel", "with", delay=dl + 150, dur=1100, level="subtle")
        m.add(tip, "zoom_fade", "with", delay=dl + 1150, dur=350, scale_from=0.2, level="subtle")
        if living.alive(m):
            m.add(tip, "breathe", "with", delay=dl + 1500, dur=2400 + 200 * i, repeat=-1, ambient=True, scale_by=1.25,
                  depth=0.55, level="subtle")
        if sweep is not None:
            living.packets(c, m, sweep, name=f"Gauge {i + 1} Light", speed=max(1.2, sweep.length() / 1.6), rest=1300,
                           delay=dl + 1700, t0=0.55)
        m.add(val, "zoom_fade", "with", delay=dl + 350, dur=600, scale_from=0.8, level="subtle")
        m.add(lab, "fade", "with", delay=dl + 500, dur=500, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def venn(spec: dict, ctx: Ctx):
    """Overlapping rings: two or three domains converging on one idea at the centre."""
    rec = ctx.deck.add("venn", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=5.3, max_lines=3)
    sets = clamp_items(spec["sets"], 2, 3, ctx, "venn.sets")
    lead = c.text(L, 2.75, 4.6, 3.3, spec["lead"], name="Venn Lead", size=18, min_size=14, color=c.s["text_secondary"],
                  line_spacing=1.25) if spec.get("lead") else None
    cx, cy, d = 9.25, 4.25, 3.0
    off = d * 0.32
    pos = ([(cx - off, cy), (cx + off, cy)] if len(sets) == 2 else
           [(cx, cy - off * 0.95), (cx - off, cy + off * 0.6), (cx + off, cy + off * 0.6)])
    frame_motion(m, kicker, head)
    m.add(lead, "fade", "after", dur=500)
    for i, (sname, (x, y)) in enumerate(zip(sets, pos)):
        # on dark each domain is a ring of light, so the overlap reads as light adding up
        r = c.ring(x, y, d, name=f"Set {i + 1} Ring", thickness=0.035, color=c.s["brand"], role="diagram",
                   effects_raw=fx.effects(fx.glow(c.s["accent"], 6 * living.strength(c), 30 * living.strength(c))) if c.dark
                   else None)[0]
        ang = math.atan2(y - cy, x - cx) if (x, y) != (cx, cy) else -math.pi / 2
        lx, ly = x + math.cos(ang) * d * 0.28, y + math.sin(ang) * d * 0.28
        lw, lh, lines = 2.0, 0.5, 2
        if len(sets) == 3 and i:
            # the lower domains are narrow outside the overlaps: a short, deeper label below the centre keeps off the rings
            lx, ly = x + (-1 if x < cx else 1) * d * 0.13, y + d * 0.22
            lw, lh, lines = d * 0.44, 0.72, 3
        # the label starts at a size whose longest word clears the box with room to spare: at the edge of the fit
        # PowerPoint broke "boundaries" in two where the studio's measure held it on one line (1.26)
        from .. import textfit as _tf
        from ..canvas import plain as _plain
        sname_ = sname if isinstance(sname, str) else sname["title"]
        lab_pt = 17 if lines == 2 else 15
        while lab_pt > 12 and max((_tf.width_pt(w_, "body_semibold", lab_pt) for w_ in _plain(sname_).split()),
                                  default=0) > lw * 72 * 0.9:
            lab_pt -= 1
        lab = c.text(lx - lw / 2, ly - lh / 2, lw, lh, sname_,
                     name=f"Set {i + 1} Label", size=lab_pt, min_size=min(12, lab_pt), font_role="body_semibold",
                     align="ctr", anchor="ctr", max_lines=lines)
        lab.overlap_ok = True
        m.add(r, "zoom_fade", m.step if i else "after", dur=600, scale_from=0.8, level="subtle")
        m.add(lab, "fade", "with", delay=200, dur=450, level="subtle")
    # the Ring's solid disc at the centre of the sets: Cato Green (Brand Hub), so the word on it is white (4.6:1)
    core = c.ring(cx, cy + (0.0 if len(sets) == 2 else off * 0.08), 0.95, name="!!Ring Hero", kind="disc", role="ring")[0]
    ct = c.text(cx - 0.42, cy - 0.22 + (0.0 if len(sets) == 2 else off * 0.08), 0.84, 0.44, spec.get("center", "Cato"), name="Venn Centre",
                size=13, font_role="body_bold", color="FFFFFF", align="ctr", anchor="ctr", max_lines=2, container=core.id, fit=True,
                min_size=10.5, line_spacing=1.0)
    ct.overlap_ok = True
    m.add(core, "zoom_fade", "after", dur=700, scale_from=0.3, level="subtle")
    m.add(ct, "fade", "with", delay=250, dur=400, level="subtle")
    m.add(core, "pulse", "after", dur=700)
    glow = living.halo(c, None, core, pad=0.08)
    living.animate_halo(m, glow, delay=0, period=2800)
    # an orbit of light holds the domains together and a comet runs it
    span = d + off * 2 + 0.25
    oy = cy + (0.0 if len(sets) == 2 else off * 0.1)
    tall = span * (0.78 if len(sets) == 2 else 0.86)           # clear of the footer band
    orb = living.orbit(c, None, cx, oy, span, name="Venn Orbit", alpha=40, width=0.9, dy=tall)
    c.behind_content(orb)
    if living.alive(m):
        m.add(orb, "fade", "with", delay=300, dur=900, level="subtle", ambient=True)
    living.packets(c, m, living.circle(cx, oy, span / 2, tall / 2, start_deg=-150),
                   name="Venn Comet", size=0.15, tail=3, speed=1.3, t0=0.1, delay=500)
    source_line(rec, spec.get("source"))
    return rec
