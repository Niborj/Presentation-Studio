"""The network on the ground (Isometric #8, #11, g3 I-5): `topology` with `projection: iso`.

Zones (sites, the Cato cloud, a data centre) are translucent plates on the isometric ground, laid side by side along
one isometric axis; their parts are flat pads along the other, each with its icon standing up on it and its name
underneath. Links run only along the two isometric axes, turning one isometric corner, over a faint ground lattice,
and light travels every lit link. Positions come from zone membership, not coordinates: an engineering drawing keeps
the flat `topology`; this is the same story told as a place.
"""
from __future__ import annotations

import math

from .. import fx, glyphs, living, textfit
from ..canvas import PT_PER_IN, plain
from ..glyphs import Pen, glyph, stroke
from ..icons import find as find_icon
from .base import L, R, Ctx, Motion, clamp_items, diagram_headline, frame_motion, source_line

BOTTOM = 6.32
C30, S30 = math.cos(math.radians(30)), 0.5


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def topology_iso(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("topology", "Title Only")
    rec.meta["variant"] = "iso"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    zones = list(spec.get("zones", []))[:4]
    nodes = clamp_items(spec["nodes"], 3, 9, ctx, "topology.nodes")
    zone_ids = [z["id"] for z in zones]
    groups = {zid: [n for n in nodes if n.get("zone") == zid] for zid in zone_ids}
    loose = [n for n in nodes if n.get("zone") not in zone_ids]
    columns = [(z, groups[z["id"]]) for z in zones if groups[z["id"]]] + ([(None, loose)] if loose else [])
    ncol = len(columns)
    deepest = max(len(g) for _, g in columns)
    # the ground plan: columns along u (down and to the right on the slide), parts along v (up and to the right)
    zstep, nstep = 2.9, 1.85

    raw = {}
    for ci, (z, g) in enumerate(columns):
        for ni, nd in enumerate(g):
            raw[nd["id"]] = (ci * zstep, (ni - (len(g) - 1) / 2) * nstep)
    us = [p[0] for p in raw.values()]
    vs = [p[1] for p in raw.values()]
    pad_u, pad_v = 1.1, 1.0
    corners = [(u, v) for u in (min(us) - pad_u, max(us) + pad_u) for v in (min(vs) - pad_v, max(vs) + pad_v)]
    sxs = [(u - v) * C30 for u, v in corners]
    sys_ = [(u + v) * S30 for u, v in corners]
    k = min((R - L - 0.2) / (max(sxs) - min(sxs)), (BOTTOM - top - 0.55) / (max(sys_) - min(sys_)), 1.0)
    ox = (L + R) / 2 - k * (max(sxs) + min(sxs)) / 2
    oy = top + 0.3 + (BOTTOM - top - 0.55) / 2 - k * (max(sys_) + min(sys_)) / 2

    def scr(u, v):
        return ox + k * (u - v) * C30, oy + k * (u + v) * S30

    # the ground lattice: two families of faint lines on the isometric axes, under everything
    lat = Pen()
    u0, u1, v0, v1 = min(us) - pad_u - 0.6, max(us) + pad_u + 0.6, min(vs) - pad_v - 0.6, max(vs) + pad_v + 0.6
    step_ = 0.6
    u = u0
    while u <= u1 + 1e-6:
        lat.move(scr(u, v0)).line(scr(u, v1))
        u += step_
    v = v0
    while v <= v1 + 1e-6:
        lat.move(scr(u0, v)).line(scr(u1, v))
        v += step_
    lattice = stroke(c, lat, name="Ground Lattice", color=c.s["brand"], width=0.5, alpha=14 if c.dark else 18,
                     role="decor")
    # zones: plates on the ground under their pads, named at their far corner
    plates, plate_labels, zone_named = [], [], []
    for ci, (z, g) in enumerate(columns):
        if z is None:
            continue
        cu = ci * zstep
        vv = [raw[n["id"]][1] for n in g]
        a0, a1 = cu - 0.95, cu + 0.95
        b0, b1 = min(vv) - 0.95, max(vv) + 0.95
        quad = [scr(a0, b0), scr(a1, b0), scr(a1, b1), scr(a0, b1)]
        cato = z.get("tone") == "cato"
        col = lit if cato else c.s["brand"]
        pl = glyph(c, Pen().poly(quad), name=f"Zone {z['id']}", color=col, role="decor", cut=None, lift=False,
                   fill_raw=fx.linear([(col, 0, 16 if cato else 9), (col, 100, 6 if cato else 4)], 90),
                   line_raw=c.line_xml(col, 0.9 if cato else 0.75, alpha=60 if cato else 40))
        pl.fill = None
        plates.append(pl)
        zone_named.append((z, cato, (a0, a1, b0, b1)))
    c.behind_content(lattice, *plates)
    # links: along the two isometric axes, one isometric corner each, lit ones carrying traffic
    links = []
    for lk in spec.get("links", []):
        a, b = raw.get(lk.get("from")), raw.get(lk.get("to"))
        if a is None or b is None:
            continue
        pts = [scr(*a), scr(b[0], a[1]), scr(*b)] if abs(a[0] - b[0]) > 1e-6 and abs(a[1] - b[1]) > 1e-6 \
            else [scr(*a), scr(*b)]
        tone = lk.get("tone", "cato")
        col = {"cato": lit, "risk": c.s["risk"]}.get(tone, c.s["text_muted"])
        pen = Pen().poly(pts, closed=False)
        el = stroke(c, pen, name=f"Link {lk.get('from')}-{lk.get('to')}", color=col, width=1.5,
                    alpha=75 if tone in ("cato", "risk") else 60, role="connector", glow=4 if tone == "cato" else 0)
        path = living.Path.polyline(pts)
        links.append((el, path, tone, bool(lk.get("both")), int(lk.get("step", 1))))
    c.behind_content(*[l_[0] for l_ in links])
    c.behind_content(lattice, *plates)                    # the ground stays under the links
    # the pads: a flat isometric square per part, its icon standing on it, its name underneath
    pads = []
    ground = glyphs.cut_color(c)            # the surface's own palette colour (bg_hex is a mix on gradient surfaces)
    for nd in nodes:
        u, v = raw[nd["id"]]
        hero = bool(nd.get("hero")) or nd.get("tone") == "cato"
        side = 0.62 if not nd.get("hero") else 0.8
        quad = [scr(u - side / 2, v - side / 2), scr(u + side / 2, v - side / 2), scr(u + side / 2, v + side / 2),
                scr(u - side / 2, v + side / 2)]
        col = lit if hero else "128461"
        fill = fx.linear([(col, 0, None), (col, 100, 70 if hero else 80)], 45) if hero else \
            (fx.linear([("464646", 0, None), ("000000", 100, None)], 90) if c.dark
             else fx.linear([("FFFFFF", 0, None), ("F0F0F0", 100, None)], 90))
        pad = glyph(c, Pen().poly(quad), name=f"Node {nd['id']}", color=col, role="diagram", cut=None, lift=True,
                    fill_raw=fill, line_raw=c.line_xml(lit, 1.0 if hero else 0.75, alpha=90 if hero else 50),
                    effects_raw=fx.effects(fx.glow(lit, 10 * living.strength(c), 40)) if hero and c.dark
                    else fx.effects(fx.shadow("md", "000000" if c.dark else "002C28")))
        pad.fill = col if hero else ("1E1E1E" if c.dark else "F7F7F7")
        cx_, cy_ = scr(u, v)
        isz = 0.44 * k / 0.85 if k < 0.85 else 0.44
        icon = None
        iname = find_icon(nd["icon"], "dark" if (c.dark or hero) else "light") if nd.get("icon") else None
        if iname:
            icon = c.icon(iname, cx_ - isz / 2, cy_ - isz * 0.95, isz, label=nd["title"], el_name=f"Node {nd['id']} Icon")
            icon.container = pad.id
        # the name on a small chip under the pad, so a link passing behind it never runs through the words
        w1 = textfit.measure(plain(nd["title"]), "body_semibold", 13, 9 * PT_PER_IN, 1.0).width_pt / PT_PER_IN
        w2 = textfit.measure(plain(nd.get("subtitle") or ""), "body", 11, 9 * PT_PER_IN, 1.0).width_pt / PT_PER_IN
        tw = max(w1, w2) + 0.3
        ly = cy_ + side * S30 * k + 0.08
        lh = 0.34 + (0.26 if nd.get("subtitle") else 0)
        a0, a1 = (82, 72) if c.dark else (96, 90)       # on paper a lit link shows through a thinner chip
        chip = c.shape("roundRect", cx_ - tw / 2, ly, tw, lh, name=f"Node {nd['id']} Tag", role="decor", overlap_ok=True,
                       adj={"adj": 30000}, fill_raw=fx.linear([(ground, 0, a0), (ground, 100, a1)], 90),
                       line_raw="<a:ln><a:noFill/></a:ln>")
        chip.fill = ground
        title = c.text(cx_ - tw / 2, ly + 0.02, tw, 0.3, nd["title"], name=f"Node {nd['id']} Title",
                       size=13, min_size=10.5, font_role="body_semibold", color=c.accent_text if hero else c.s["text"],
                       align="ctr", max_lines=1, container=chip.id)
        sub = c.text(cx_ - tw / 2, ly + 0.31, tw, 0.24, nd["subtitle"], name=f"Node {nd['id']} Role",
                     size=11, min_size=10.5, color=c.s["text_secondary"], align="ctr", max_lines=1, container=chip.id) \
            if nd.get("subtitle") else None
        halo = living.halo(c, None, pad, pad=0.08) if nd.get("hero") else None
        pads.append((pad, icon, title, sub, halo, int(nd.get("step", 0)), chip))
    # each zone's name, upright, at the first of its plate's corners that is clear of every pad, name and other zone name
    taken = [(e.x, e.y, e.x + e.w, e.y + e.h) for row in pads for e in (row[0], row[6]) if e is not None]
    hit = lambda b: any(b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3] for o in taken)   # noqa: E731
    for z, cato, (a0, a1, b0, b1) in zone_named:
        tw = textfit.measure(plain(z["title"]).upper(), "body_semibold", 11, 9 * PT_PER_IN, 1.0).width_pt / PT_PER_IN + 0.2
        options = []
        (lx, ly), (tx_, ty_), (rx, ry_), (bx, by) = scr(a0, b1), scr(a0, b0), scr(a1, b0), scr(a1, b1)
        options += [(lx - 0.12 - tw, ly - 0.15, "r"), (tx_ - tw / 2, ty_ - 0.42, "ctr"), (rx + 0.12, ry_ - 0.15, "l"),
                    (bx - tw / 2, by + 0.1, "ctr")]
        pick = next(((x_, y_, al) for x_, y_, al in options
                     if x_ >= L and x_ + tw <= R and y_ >= top + 0.05 and y_ + 0.3 <= BOTTOM
                     and not hit((x_, y_, x_ + tw, y_ + 0.3))), options[0])
        x_, y_, al = pick
        taken.append((x_, y_, x_ + tw, y_ + 0.3))
        plate_labels.append(c.text(x_, y_, tw, 0.3, z["title"].upper(), name=f"Zone {z['id']} Label", size=11,
                                   font_role="body_semibold", color=c.accent_text if cato else c.s["text_secondary"],
                                   align=al, max_lines=1, fit=False, autofit=False))
    # motion: the ground and its plates, the pads land on the beat, then each step of links draws and carries traffic
    m.add(lattice, "fade", "after", dur=700, level="subtle")
    for i, pl in enumerate(plates):
        m.add(pl, "fade", "with", delay=150 * i, dur=600, level="subtle")
    for i, lb in enumerate(plate_labels):
        m.add(lb, "fade", "with", delay=150 * i + 250, dur=400, level="subtle")
    for i, (pad, icon, title, sub, halo, _, chip) in enumerate(pads):
        d0 = 400 + 140 * i
        m.add(pad, "glide", "with", delay=d0, dur=500, dy=-0.03, level="subtle")
        m.add(chip, "fade", "with", delay=d0 + 250, dur=300, level="subtle")
        m.add(icon, "fade", "with", delay=d0 + 250, dur=350, level="subtle")
        m.add(title, "fade", "with", delay=d0 + 300, dur=350, level="subtle")
        m.add(sub, "fade", "with", delay=d0 + 360, dur=350)
        living.animate_halo(m, halo, delay=d0 + 400, period=3100)
    for step in sorted({l_[4] for l_ in links}):
        first = True
        for n, (el, path, tone, both, st) in enumerate(l_ for l_ in links if l_[4] == step):
            trig = (m.step if ctx.trigger == "click" else "after") if first else "with"
            m.add(el, "wipe", trig, delay=0 if first else 90 * n, dur=500,
                  direction="left" if path.end[0] >= path.start[0] else "right", level="subtle")
            first = False
            if tone in ("cato", "risk"):
                col = c.s["risk"] if tone == "risk" else lit
                living.packets(c, m, path, name=f"{el.name} Traffic", color=col, size=0.09, tail=2, speed=1.6,
                               rest=700 + 120 * (n % 4), t0=0.35, delay=600 + 90 * n)
                if both:
                    living.packets(c, m, path.reversed(), name=f"{el.name} Return", color=col, size=0.09, tail=2,
                                   speed=1.6, rest=900, t0=0.7, delay=1200 + 90 * n)
    source_line(rec, spec.get("source"))
    return rec
