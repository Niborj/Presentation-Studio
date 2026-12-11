"""Archetypes from the third reference study (references/infographic-study.md): the infographic families
the 46 originals lacked, rebuilt natively in Cato's materials and motion.

gantt        - a programme plan: workstreams against weeks, bars by state, milestones, a today line
single_pass  - one traffic path looping through each inspection engine, light circling every loop
converge     - many become one: a bow-tie (inputs -> platform -> outcomes) or a spiral of tails into the Ring
funnel       - narrowing stages with sourced values (events -> alerts -> stories -> actions)
maturity     - a staircase of levels with 'you are here' and the target
switchboard  - controls as toggles; the ones Cato switches on slide home and light up
acronym      - an acronym unpacked letter by letter (SASE, ZTNA, XDR ...): each letter large on its own card
calendar     - a real month with the plan on it: change windows, a freeze, milestones and workshops, named in a rail
"""
from __future__ import annotations

import math

from .. import fx, glyphs, living, textfit
from ..canvas import PT_PER_IN, plain
from ..glyphs import Pen, glyph, polar, ramp, stroke
from .base import CW, L, R, Ctx, Motion, clamp_items, diagram_headline, frame_motion, headline_and_kicker, source_line
from .diagrams import _icon_or_none

BOTTOM = 6.32


def _h(text: str, role: str, size: float, w: float, spacing: float = 1.15) -> float:
    return textfit.measure(plain(text or ""), role, size, w * PT_PER_IN, spacing).height_pt / PT_PER_IN


# ------------------------------------------------------------------ gantt
STATES = ("done", "active", "planned", "risk")


def gantt(spec: dict, ctx: Ctx):
    """Workstreams against weeks (or sprints, months): the rollout plan every technical proposal needs."""
    rec = ctx.deck.add("gantt", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    cols = [str(x) for x in spec.get("columns", [])][:16]
    if len(cols) < 2:
        cols = [f"W{i + 1}" for i in range(int(spec.get("weeks", 8)))]
    nc = len(cols)
    rows = clamp_items(spec["rows"], 2, 9, ctx, "gantt.rows")
    for r in rows:
        if "bars" not in r:      # one bar per row: {label, start, end, state, note} - the note is the bar's own text
            r["bars"] = [{**{k: r[k] for k in ("start", "end", "state") if k in r},
                          **({"label": r["note"]} if r.get("note") else {})}]
    phases = spec.get("phases", [])[:4]
    miles = spec.get("milestones", [])[:6]
    today = spec.get("today")
    # label column sized to the longest workstream name
    lw = min(3.0, max(1.6, max(textfit.measure(plain(r["label"]), "body_semibold", 13, 9e9, 1.0).width_pt / 72 for r in rows) + 0.3))
    gx, gw = L + lw + 0.12, R - (L + lw + 0.12)
    cw = gw / nc
    y = top + (0.34 if today is not None else 0.06)
    hdr = []
    if phases:
        k = 1
        for i, ph in enumerate(phases):
            span = ph.get("span") or [k, k + int(ph.get("weeks", 1)) - 1]
            k = span[1] + 1
            x0, x1 = gx + (span[0] - 1) * cw, gx + span[1] * cw
            lit = ph.get("current") or ph.get("active")
            tile = c.shape("roundRect", x0 + 0.02, y, x1 - x0 - 0.04, 0.32, name=f"Phase {i + 1}", role="panel",
                           fill=(c.s["accent"] if c.dark else c.s["brand"]) if lit else c.s["panel"], adj={"adj": 18000},
                           line=None if lit else c.s["panel_line"])
            t = c.text(x0 + 0.1, y, x1 - x0 - 0.2, 0.32, ph["name"], name=f"Phase {i + 1} Name", size=11.5, min_size=10.5,
                       font_role="body_semibold", color=c.ink(tile.fill) if lit else c.s["text"], anchor="ctr", align="ctr",
                       max_lines=1, container=tile.id)
            hdr += [tile, t]
        y += 0.38
    for j, name in enumerate(cols):
        t = c.text(gx + j * cw, y, cw, 0.26, name, name=f"Column {j + 1}", size=10.5, color=c.s["text_secondary"],
                   align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False)
        hdr.append(t)
    y += 0.32
    mile_y = None
    if miles:
        mile_y = y
        y += 0.44
    avail = BOTTOM - y
    rh = min(0.66, avail / len(rows))
    bh = rh * 0.62
    grid_top = y
    # quiet column guides: the week grid without boxes
    guides = []
    for j in range(1, nc):
        guides.append(c.line(gx + j * cw, grid_top - 0.04, gx + j * cw, y + rh * len(rows), name=f"Guide {j}",
                             color=c.s["rule"], width=0.5, dash="sysDot", role="decor"))
    c.behind_content(*guides)
    els_rows, active_bars = [], []
    for i, r in enumerate(rows):
        ry = y + i * rh
        # on a light look the track is a wash of the brand green and the bars are white capsules on it: grey tracks
        # under pale outlines made the whole plan look switched off (1.26)
        track = c.shape("roundRect", gx, ry + (rh - bh) / 2 - 0.04, gw, bh + 0.08, name=f"Row {i + 1} Track", role="panel",
                        fill=c.s["panel"], alpha=55 if c.dark else 70, adj={"adj": 50000}, overlap_ok=True,
                        **({} if c.dark else {"fill_raw": fx.linear([(c.s["brand"], 0, 6), (c.s["brand"], 100, 13)], 0),
                                              "line_raw": "<a:ln><a:noFill/></a:ln>"}))
        c.behind_content(track)
        lab = c.text(L, ry, lw, rh, r["label"], name=f"Row {i + 1} Label", size=13, min_size=10.5, font_role="body_semibold",
                     anchor="ctr", max_lines=2)
        bars, spans = [], []
        for b, bar in enumerate(r["bars"][:4]):
            s0, s1 = float(bar.get("start", 1)), float(bar.get("end", bar.get("start", 1)))
            x0 = gx + (s0 - 1) * cw + 0.03
            x1 = max(gx + s1 * cw - 0.03, x0 + 0.12)
            spans.append((x0, x1))
        if any(a[1] > b_[0] + 0.02 for a, b_ in zip(sorted(spans), sorted(spans)[1:])):
            ctx.warnings.append(f"slide {ctx.slide_no}: gantt row '{r['label']}' has overlapping bars (end one before the next starts)")
        for b, bar in enumerate(r["bars"][:4]):
            x0, x1 = spans[b]
            state = bar.get("state", "planned")
            if state not in STATES:
                ctx.warnings.append(f"slide {ctx.slide_no}: gantt bar state '{state}' is not one of {', '.join(STATES)}")
                state = "planned"
            by = ry + (rh - bh) / 2
            if state == "done":     # done recedes: deep green on dark, light moss on white, so the bar in flight leads
                el = c.shape("roundRect", x0, by, x1 - x0, bh, name=f"Bar {i + 1}.{b + 1}", role="panel",
                             fill="006F53" if c.dark else c.s["accent_soft"], adj={"adj": 50000})
            elif state == "active":
                col = c.s["accent"] if c.dark else c.s["brand"]
                el = c.shape("roundRect", x0, by, x1 - x0, bh, name=f"Bar {i + 1}.{b + 1}", role="panel", fill=col,
                             adj={"adj": 50000},
                             effects_raw=fx.effects(fx.glow(col, 6 * living.strength(c), 34 * living.strength(c))) if c.dark else None)
                active_bars.append(el)
            elif state == "risk":
                el = c.shape("roundRect", x0, by, x1 - x0, bh, name=f"Bar {i + 1}.{b + 1}", role="panel",
                             fill=c.s["panel"] if c.dark else "FFFFFF", adj={"adj": 50000}, line=c.s["risk"], line_w=1.5,
                             effects_raw=None if c.dark else fx.effects(fx.shadow("sm", "002C28")))
            else:   # planned: drawn, not yet filled
                el = c.shape("roundRect", x0, by, x1 - x0, bh, name=f"Bar {i + 1}.{b + 1}", role="panel",
                             fill=c.s["panel"] if c.dark else "FFFFFF", alpha=70 if c.dark else None, adj={"adj": 50000},
                             line=c.s["accent_soft"] if c.dark else c.s["brand"], line_w=0.9,
                             effects_raw=None if c.dark else fx.effects(fx.shadow("sm", "002C28")))
            bars.append(el)
            if bar.get("label"):
                txt = bar["label"]
                need = textfit.measure(plain(txt), "body_semibold", 10.5, 9e9, 1.0).width_pt / 72 + 0.24
                right_free = min([sx for sx, _ in spans if sx > x1 - 0.01] + [R]) - x1 - 0.1
                left_free = x0 - max([ex for _, ex in spans if ex < x0 + 0.01] + [gx]) - 0.1
                if need <= x1 - x0:
                    ink = c.ink(el.fill) if state in ("done", "active") else c.s["text"]
                    bars.append(c.text(x0 + 0.1, by, x1 - x0 - 0.2, bh, txt, name=f"Bar {i + 1}.{b + 1} Label", size=10.5,
                                       font_role="body_semibold", color=ink, anchor="ctr", max_lines=1, fit=False,
                                       autofit=False, container=el.id))
                elif need <= right_free:
                    bars.append(c.text(x1 + 0.08, by, need, bh, txt, name=f"Bar {i + 1}.{b + 1} Label", size=10.5,
                                       color=c.s["text_secondary"], anchor="ctr", max_lines=1, fit=False, autofit=False))
                elif need <= left_free:
                    bars.append(c.text(x0 - 0.08 - need, by, need, bh, txt, name=f"Bar {i + 1}.{b + 1} Label", size=10.5,
                                       color=c.s["text_secondary"], anchor="ctr", align="r", max_lines=1, fit=False,
                                       autofit=False))
                else:
                    ctx.warnings.append(f"slide {ctx.slide_no}: gantt label '{txt}' has no room beside its bar (shorten it)")
        els_rows.append((track, lab, bars))
    mile_els = []
    for k, ms in enumerate(miles):
        x = gx + float(ms["at"]) * cw - (cw / 2 if ms.get("mid") else 0)
        x = min(max(x, gx + 0.1), R - 0.1)
        mcol = c.s["accent"] if c.dark else c.s["brand"]
        dia = c.shape("diamond", x - 0.11, mile_y + 0.06, 0.22, 0.22, name=f"Milestone {k + 1}", role="diagram", fill=mcol,
                      fill_raw=fx.shade_fill(mcol), overlap_ok=True,
                      effects_raw=fx.effects(fx.glow(mcol, 5, 34)) if c.dark else fx.effects(fx.shadow("sm", "002C28")))
        lw_ = textfit.measure(plain(ms["label"]), "body_semibold", 11, 9e9, 1.0).width_pt / 72 + 0.1
        lx = x + 0.18 if x + 0.18 + lw_ <= R else x - 0.18 - lw_
        lab = c.text(lx, mile_y, lw_, 0.34, ms["label"], name=f"Milestone {k + 1} Label", size=11, font_role="body_semibold",
                     color=c.s["text"], anchor="ctr", max_lines=1, fit=False, autofit=False)
        drop = c.line(x, mile_y + 0.3, x, y + rh * len(rows), name=f"Milestone {k + 1} Drop", color=c.s["accent_soft"]
                      if c.dark else c.s["brand"], width=0.75, dash="dash", role="decor")
        c.behind_content(drop)
        mile_els.append((dia, lab, drop))
    tline = tpill = None
    if today is not None:
        tx = gx + float(today) * cw
        col = c.s["accent"] if c.dark else c.s["brand"]
        tline = c.line(tx, top + 0.3, tx, y + rh * len(rows), name="Today Line", color=col, width=1.5, role="decor")
        tpill = c.shape("roundRect", tx - 0.33, top + 0.02, 0.66, 0.26, name="Today Tag", role="panel", fill=col,
                        adj={"adj": 50000}, overlap_ok=True)
        tt = c.text(tx - 0.33, top + 0.02, 0.66, 0.26, spec.get("today_label", "Today"), name="Today Label", size=10.5,
                    font_role="body_bold", color=c.ink(col), align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False,
                    container=tpill.id)
    # motion: header, then each workstream wipes in from the left on the bundles' 250 ms beat, then the milestones
    # land and the today line drops; light keeps running along whatever is in flight
    m.stagger(hdr, "fade", first="after", gap=30, dur=350)
    for i, (track, lab, bars) in enumerate(els_rows):
        m.add(track, "fade", "after" if i == 0 else "with", delay=0 if i == 0 else 250 * i, dur=400)
        m.add(lab, "fade", "with", delay=250 * i, dur=400)
        for b, el in enumerate(bars):
            # the bars are the plan arriving: they build in a calm deck too (a strategy deck's gantt stood still
            # between a table and an options slide that both built, 1.26)
            m.add(el, "wipe" if el.role == "panel" else "fade", "with", delay=250 * i + 150 + 80 * b, dur=600,
                  direction="left", level="subtle")
    for k, (dia, lab, drop) in enumerate(mile_els):
        m.add(drop, "wipe", "with", delay=250 * len(rows) + 200 + 150 * k, dur=500, direction="top")
        m.add(dia, "zoom_fade", "with", delay=250 * len(rows) + 300 + 150 * k, dur=450, scale_from=0.3)
        m.add(lab, "fade", "with", delay=250 * len(rows) + 400 + 150 * k, dur=400)
    if tline:
        m.add(tline, "wipe", "after", dur=700, direction="top", level="subtle")
        m.add(tpill, "zoom_fade", "with", delay=300, dur=400, scale_from=0.5, level="subtle")
        m.add(tt, "fade", "with", delay=400, dur=300, level="subtle")
    for k, el in enumerate(active_bars):
        # light runs the top rim of a bar in flight, never across its words
        path = living.Path.line((el.x + el.h / 2, el.y + 0.035), (el.x + el.w - el.h / 2, el.y + 0.035))
        if path.length() > 0.5:
            living.packets(c, m, path, name=f"Active {k + 1}", color="FFFFFF" if c.dark else c.s["accent_soft"], size=0.06,
                           speed=0.9, rest=900, delay=1800 + 300 * k, t0=0.3)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ single pass
def single_pass(spec: dict, ctx: Ctx):
    """One path through every engine: the cable loops once through each inspection step and light circles each
    loop - single-pass inspection, or any journey that goes through stages rather than past them."""
    rec = ctx.deck.add("single_pass", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    steps = clamp_items(spec["steps"], 3, 6, ctx, "single_pass.steps")
    n = len(steps)
    src = spec.get("input") or {}
    dst = spec.get("output") or {}
    x_start, x_end = L + 1.45, R - 1.45
    spacing = (x_end - x_start) / n
    r = min(0.78, 0.36 * spacing, (BOTTOM - top - 2.1) / 2)
    yb = top + 0.62 + 2 * r + 0.18
    xs = [x_start + spacing * (i + 0.5) for i in range(n)]
    pen = Pen().move((L + 0.55, yb))
    for x in xs:
        pen.line((x, yb)).arc(x, yb - r, r, 90, -270)
    pen.line((R - 0.55, yb))
    lit_col = c.s["accent"] if c.dark else c.s["brand"]
    grad = [("006F53", 0, None), ("128461", 55, None), (lit_col, 100, None)] if c.dark else \
        [("005543", 0, None), ("128461", 100, None)]
    cable = stroke(c, pen, name="Pass Path", color=lit_col, width=4.5, gradient=grad, angle=0, glow=5 * living.strength(c))
    # the two ends: traffic in, clean traffic out
    ends = []
    for side, d, x in (("Source", src, L + 0.45), ("Destination", dst, R - 0.45)):
        disc = c.shape("ellipse", x - 0.2, yb - 0.2, 0.4, 0.4, name=f"{side} Node", role="diagram",
                       fill=c.s["panel"] if side == "Source" else lit_col, line=c.s["brand"], line_w=1.2)
        room = xs[0] - r - 0.12 - L if side == "Source" else R - (xs[-1] + r + 0.12)
        lab = c.text(L if side == "Source" else R - room, yb - 0.92, room, 0.66,
                     d.get("label", "Traffic in" if side == "Source" else "Clean traffic"), name=f"{side} Label", size=12,
                     min_size=10.5, font_role="body_semibold", color=c.s["text_secondary"],
                     align="l" if side == "Source" else "r", anchor="b", max_lines=3)
        ends.append((disc, lab))
    loops = []
    tw = min(spacing - 0.15, 2.3)
    for i, (x, st) in enumerate(zip(xs, steps)):
        hl = st.get("highlight")
        ring = None
        if hl:
            ring = c.ring(x, yb - r, 2 * r + 0.16, name=f"Engine {i + 1} Lit", kind="outline", color=lit_col,
                          thickness=0.035, role="diagram")[0]
        icon = _icon_or_none(c, st.get("icon") or st.get("title"), x - r * 0.42, yb - r - r * 0.42, r * 0.84,
                             st.get("title"), f"Engine {i + 1} Icon")
        th = _h(st["title"], "body_semibold", 15, tw)
        title = c.text(x - tw / 2, yb - 2 * r - 0.16 - min(th, 0.62), tw, min(th, 0.62) + 0.02, st["title"],
                       name=f"Engine {i + 1} Title", size=15, min_size=11, font_role="body_semibold", align="ctr",
                       anchor="b", max_lines=2, color=lit_col if hl else c.s["text"])
        body = c.text(x - tw / 2, yb + 0.22, tw, BOTTOM - yb - 0.22, st["text"], name=f"Engine {i + 1} Text", size=12.5,
                      min_size=10.5, color=c.s["text_secondary"], align="ctr", max_lines=5) if st.get("text") else None
        loops.append((x, ring, icon, title, body))
    # motion: the cable draws left to right; each engine lands as the line reaches it; light circles every loop
    m.add(cable, "wipe", "after", dur=2200, direction="left", level="subtle")
    for disc, lab in ends[:1]:
        m.add(disc, "zoom_fade", "with", dur=400, scale_from=0.4, level="subtle")
        m.add(lab, "fade", "with", delay=100, dur=400)
    for i, (x, ring, icon, title, body) in enumerate(loops):
        t = int(2200 * (x - L) / (R - L))
        m.add(ring, "zoom_fade", "with", delay=t, dur=500, scale_from=0.6, level="subtle")
        m.add(icon, "zoom_fade", "with", delay=t, dur=450, scale_from=0.5, level="subtle")
        m.add(title, "fade", "with", delay=t + 100, dur=450, level="subtle")
        m.add(body, "fade", "with", delay=t + 200, dur=450)
        if ring is not None:
            living.halo(c, m, ring, delay=t + 500)
    disc, lab = ends[1]
    m.add(disc, "zoom_fade", "with", delay=2100, dur=450, scale_from=0.4, level="subtle")
    m.add(lab, "fade", "with", delay=2200, dur=400)
    path = glyphs.to_living(pen)
    living.packets(c, m, path, name="Pass Light", size=0.13, speed=1.6, rest=600, delay=2500, t0=0.04,
                   count=2 if path.length() > 14 else 1, tail=2)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ converge
def converge(spec: dict, ctx: Ctx):
    """Many become one. bowtie: inputs narrow as beams of light into the platform and fan out as outcomes.
    spiral: each capability's tail sweeps into the Ring at the centre."""
    from .base import VARIANTS
    v = ctx.variant("converge", spec) if "converge" in VARIANTS else "bowtie"
    inputs = spec.get("inputs") or spec.get("items") or []
    if v == "spiral" and len(inputs) == 4:
        v = "bowtie"      # four rotationally symmetric hooked tails read as a forbidden symbol: never draw them
    if v == "lock":
        if len(inputs) in (2, 4):
            return _converge_lock(spec, ctx)
        ctx.warnings.append(f"slide {ctx.slide_no}: converge lock takes 2 or 4 inputs (halves or quarters) - "
                            "drawn as a bowtie")
        v = "bowtie"
    return (_converge_spiral if v == "spiral" else _converge_bowtie)(spec, ctx)


def _converge_lock(spec: dict, ctx: Ctx):
    """Converge and lock (Isometric #20 -> #23, g3 I-4): one platform plate on the isometric ground, cut into halves or
    quarters. Each part flies in along an isometric diagonal - a pinwheel, so no two cross - and the parts lock into
    one: the seams light, a rim wipes round the whole plate and the platform's name rises. Light then circles it."""
    rec = ctx.deck.add("converge", "Title Only")
    rec.meta["variant"] = "lock"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ins = (spec.get("inputs") or spec.get("items"))[:4]
    n = len(ins)
    hub = spec.get("hub") or {}
    hub = {"title": hub} if isinstance(hub, str) else hub
    lit = c.s["accent"] if c.dark else c.s["brand"]
    has_lead = bool(spec.get("lead"))
    # beside a lead the plate is a size smaller, so the notes each side of it keep a column a sentence can sit in
    cx = 8.45 if has_lead else 6.667
    W = 5.4 if not has_lead else 4.0
    LEAD_W = 3.35
    H = W * 0.577
    cy = top + 0.95 + H / 2
    T, Rt, B, Lf = (cx, cy - H / 2), (cx + W / 2, cy), (cx, cy + H / 2), (cx - W / 2, cy)
    a_ = (Rt[0] - T[0], Rt[1] - T[1])                      # the plate's two isometric axes
    b_ = (Lf[0] - T[0], Lf[1] - T[1])

    def at(s_, t_):
        return T[0] + s_ * a_[0] + t_ * b_[0], T[1] + s_ * a_[1] + t_ * b_[1]

    def region(s0, s1, t0, t1, inset=0.012):
        return [at(s0 + inset, t0 + inset), at(s1 - inset, t0 + inset), at(s1 - inset, t1 - inset), at(s0 + inset, t1 - inset)]
    # quarters sit top / right / bottom / left; halves are the top-left and bottom-right of the plate
    if n == 4:
        parts = [((0, .5, 0, .5), (1, -1)), ((.5, 1, 0, .5), (1, 1)), ((.5, 1, .5, 1), (-1, 1)), ((0, .5, .5, 1), (-1, -1))]
    else:
        parts = [((0, .5, 0, 1), (-1, -1)), ((.5, 1, 0, 1), (1, 1))]
    cols = ramp(c, n, next((i for i, it in enumerate(ins) if it.get("highlight")), None))
    floor = c.shape("ellipse", cx - W * 0.46, cy + H * 0.18, W * 0.92, H * 0.6, name="Platform Shadow", role="decor",
                    overlap_ok=True, fill_raw=fx.radial([("000000" if c.dark else "002C28", 0, 60 if c.dark else 12),
                                                         ("000000" if c.dark else "002C28", 100, 0)]),
                    line_raw="<a:ln><a:noFill/></a:ln>")
    pieces, notes = [], []
    left_edge = L + LEAD_W + 0.2 if has_lead else L
    for i, (it, ((s0, s1, t0, t1), (dx, dy))) in enumerate(zip(ins, parts)):
        poly = region(s0, s1, t0, t1)
        pc = glyph(c, Pen().poly(poly), name=f"Part {i + 1}", color=cols[i], gradient=[(cols[i], 0, None),
                   (cols[i], 100, 78)], angle=45, cut=None, line_raw=fx.rim_line(c.dark, 0.75), lift=True)
        pieces.append((pc, dx, dy))
        # the part's name on a short tick from its outer corner, upright
        mx, my = at((s0 + s1) / 2, (t0 + t1) / 2)
        ox, oy = (mx - cx), (my - cy)
        side = "r" if ox > 0.3 else ("l" if ox < -0.3 else ("t" if oy < 0 else "b"))
        lw = 2.4
        if side in ("r", "l"):
            ex = max(q[0] for q in poly) if side == "r" else min(q[0] for q in poly)
            ey = my
            x1 = ex + (0.35 if side == "r" else -0.35)
            tick = c.line(ex + (0.05 if side == "r" else -0.05), ey, x1, ey, name=f"Part {i + 1} Tick", color=lit, width=0.75,
                          alpha=70, role="decor")
            lw = min(2.6, (R - x1 - 0.08) if side == "r" else (x1 - 0.08 - left_edge))   # never clamped back onto the plate
            tx = x1 + 0.08 if side == "r" else x1 - 0.08 - lw
            ty, al = ey - 0.3, "l" if side == "r" else "r"
        else:
            ey = min(q[1] for q in poly) if side == "t" else max(q[1] for q in poly)
            y1 = ey - 0.4 if side == "t" else ey + 0.4
            tick = c.line(mx, ey - 0.05 if side == "t" else ey + 0.05, mx, y1, name=f"Part {i + 1} Tick", color=lit,
                          width=0.75, alpha=70, role="decor")
            tx, ty, al = mx - lw / 2, (y1 - 0.62 if side == "t" else y1 + 0.02), "ctr"
        t1_ = c.text(tx, ty, lw, 0.34, it["title"], name=f"Part {i + 1} Label", size=15, min_size=12,
                     font_role="body_semibold", align=al, max_lines=1, anchor="ctr")
        # beside the plate a note has the room to run to three lines (with a lead, its column is under 1.5in wide)
        t2_ = c.text(tx, ty + 0.34, lw, _h(it["text"], "body", 11.5, lw, 1.1) + 0.04, it["text"], name=f"Part {i + 1} Text",
                     size=11.5, min_size=10.5, color=c.s["text_secondary"], align=al, max_lines=3 if side in "lr" else 2,
                     line_spacing=1.1) if it.get("text") else None
        notes.append((tick, t1_, t2_))
    # the lock: lit seams and a rim round the whole plate
    seams = Pen()
    if n == 4:
        seams.move(at(.5, 0)).line(at(.5, 1)).move(at(0, .5)).line(at(1, .5))
    else:
        seams.move(at(.5, 0)).line(at(.5, 1))
    seam = stroke(c, seams, name="Seams", color=lit, width=1.25, alpha=55, role="decor")
    rim_pen = glyphs.iso_plate(cx, cy, W, 0.577, r=0.05)
    rim = stroke(c, rim_pen, name="Platform Rim", color=lit, width=1.5, alpha=90, role="decor", glow=6)
    # the platform's name lands on the plate as a lit badge where the seams cross
    title = hub.get("title", "Cato SASE Platform")
    bw = min(W * 0.62, textfit.width_pt(title, "body_semibold", 16) / PT_PER_IN + 0.6)
    badge = c.shape("roundRect", cx - bw / 2, cy - 0.27, bw, 0.54, name="Platform Badge", role="panel", adj={"adj": 50000},
                    fill_raw=fx.shade_fill(lit), line_raw=fx.rim_line(c.dark, 0.75), overlap_ok=True,
                    effects_raw=fx.effects(fx.glow(lit, 10 * living.strength(c), 40)) if c.dark
                    else fx.effects(fx.shadow("md", "002C28")))
    badge.fill = lit
    name = c.text(cx - bw / 2, cy - 0.27, bw, 0.54, title, name="Platform Name", size=16, min_size=12,
                  font_role="body_semibold", color=c.ink(lit), align="ctr", anchor="ctr", max_lines=1, container=badge.id)
    lead = c.text(L, top + 0.5, LEAD_W, 3.4, spec["lead"], name="Lead", size=18, min_size=14, color=c.s["text_secondary"],
                  line_spacing=1.25) if has_lead else None
    sub = None
    if hub.get("text"):
        sy = (lead.y + lead.text_h + 0.35) if lead is not None else (cy + H / 2 + 0.3 if n == 2 else BOTTOM - 0.45)
        sx, sw = (L, LEAD_W if lead is not None else 3.75) if (lead is not None or n == 4) else (cx - 2.6, 5.2)
        sub = c.text(sx, sy, sw, 0.4, hub["text"], name="Platform Text", size=14, min_size=10.5, color=c.accent_text,
                     align="l" if sx == L else "ctr", max_lines=2)
    m.add(lead, "fade", "after", dur=500)
    m.add(floor, "fade", "after" if lead is None else "with", dur=600, level="subtle")
    calm = living.calm(c)
    D = 1.6
    for k, (pc, dx, dy) in enumerate(pieces):
        m.add(pc, "glide", "with", delay=150 + 250 * k, dur=1500, dx=dx * D * 0.866 / 13.333, dy=dy * D * 0.5 / 7.5,
              bounce=0 if calm else 15, level="subtle")
    lock = 150 + 250 * (n - 1) + 1500 + 150
    m.add(seam, "fade", "with", delay=lock, dur=500, level="subtle")
    m.add(rim, "wipe", "with", delay=lock + 100, dur=700, direction="left", level="subtle")
    m.add(badge, "zoom_fade", "with", delay=lock + 350, dur=500, scale_from=0.5, level="subtle")
    m.add(name, "fade", "with", delay=lock + 500, dur=400, level="subtle")
    m.add(sub, "fade", "with", delay=lock + 550, dur=500)
    for k, (tick, t1_, t2_) in enumerate(notes):
        m.add(tick, "fade", "with", delay=lock + 600 + 100 * k, dur=300)
        m.add(t1_, "fade", "with", delay=lock + 650 + 100 * k, dur=400, level="subtle")
        m.add(t2_, "fade", "with", delay=lock + 700 + 100 * k, dur=400)
    edge = living.Path.polyline([T, Rt, B, Lf, T])
    living.packets(c, m, edge, name="Platform Light", size=0.11, tail=3, speed=1.5, t0=0.1, loop=True,
                   delay=lock + 1200)
    source_line(rec, spec.get("source"))
    return rec


def _band(c, x, y, w, h, item, name, fill, icon_side="left", lit=False):
    band = c.shape("roundRect", x, y, w, h, name=name, role="panel", fill=fill, adj={"adj": 14000},
                   line=None, effects_raw=fx.effects(fx.glow(fill, 6, 30)) if lit and c.dark else None)
    ink = c.ink(fill)
    pad = 0.14
    isz = min(0.42, h - 0.18)
    ic = _icon_or_none(c, item.get("icon"), x + pad if icon_side == "left" else x + w - pad - isz, y + (h - isz) / 2, isz,
                       item.get("title"), f"{name} Icon", container=band.id,
                       variant="light" if ink == "000000" else "dark") if item.get("icon") and h >= 0.5 else None
    tx = x + pad + (isz + 0.12 if ic and icon_side == "left" else 0)
    tw = w - 2 * pad - (isz + 0.12 if ic else 0)
    body = item.get("text") if h >= 0.62 else None
    th = min(_h(item["title"], "body_semibold", 13.5, tw, 1.05), 0.46)
    bh = min(_h(body, "body", 11, tw, 1.15), 0.4) if body else 0
    block = th + (0.04 + bh if body else 0)
    ty = y + max(0.06, (h - block) / 2)        # the words sit centred on the band, level with its icon
    title = c.text(tx, ty, tw, th + 0.02, item["title"], name=f"{name} Title", size=13.5, min_size=10.5,
                   font_role="body_semibold", color=ink, anchor="t", max_lines=2, container=band.id)
    text = c.text(tx, ty + th + 0.04, tw, bh + 0.04, body, name=f"{name} Text", size=11, min_size=10.5, color=ink,
                  max_lines=2, container=band.id) if body else None
    return band, [e for e in (ic, title, text) if e]


def _converge_bowtie(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("converge", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ins = clamp_items(spec.get("inputs") or spec.get("items"), 3, 6, ctx, "converge.inputs")
    outs = (spec.get("outputs") or [])[:6]
    hub = spec.get("hub") or {}
    cy = (top + 0.15 + BOTTOM) / 2
    stack_h = min(BOTTOM - top - 0.15, 0.82 * 6)
    hub_d = min(2.3, stack_h * 0.55)
    hx = (L + R) / 2 if outs else R - hub_d / 2 - 0.4
    bw = 2.75 if outs else 3.2
    slot = 0.13 * stack_h

    def column(items, x, side):
        n = len(items)
        gap = 0.07
        h = (stack_h - gap * (n - 1)) / n
        y0 = cy - stack_h / 2
        cols = ["464646" if c.dark else "646464"] * n if side == "in" else ramp(c, n)
        if side == "in" and not c.dark:
            cols = ["F0F0F0"] * n
        made = []
        for i, it in enumerate(items):
            y = y0 + i * (h + gap)
            lit = it.get("highlight")
            fill = (c.s["accent"] if c.dark else c.s["brand"]) if lit else cols[i]
            band, inner = _band(c, x, y, bw, h, it, f"{'Input' if side == 'in' else 'Outcome'} {i + 1}", fill, lit=lit)
            # the beam: from the band's inner edge to its slot at the hub, fading as it narrows
            sy0 = cy - slot / 2 + slot * i / n
            sy1 = cy - slot / 2 + slot * (i + 1) / n
            if side == "in":
                ex, hx_edge = x + bw, hx - hub_d / 2 * 0.86
                pen = Pen().poly([(ex, y + 0.03), (hx_edge, sy0), (hx_edge, sy1), (ex, y + h - 0.03)])
                g = [(fill, 0, 55 if c.dark else 45), (fill, 100, 12)]
            else:
                ex, hx_edge = x, hx + hub_d / 2 * 0.86
                pen = Pen().poly([(hx_edge, sy0), (ex, y + 0.03), (ex, y + h - 0.03), (hx_edge, sy1)])
                g = [(fill, 0, 12), (fill, 100, 55 if c.dark else 45)]
            beam = glyph(c, pen, name=f"{'Input' if side == 'in' else 'Outcome'} {i + 1} Beam", color=fill, gradient=g,
                         angle=0, cut=None, lift=False, role="decor")
            c.place_before(beam, band)
            centre = living.Path.line(((ex + hx_edge) / 2 - (hx_edge - ex) * 0.48, (y + h / 2 + (sy0 + sy1) / 2) / 2),
                                      (hx_edge, (sy0 + sy1) / 2)) if side == "in" else \
                living.Path.line((hx_edge, (sy0 + sy1) / 2), (ex, y + h / 2))
            made.append((band, inner, beam, centre))
        return made

    left = column(ins, L, "in")
    right = column(outs, R - bw, "out") if outs else []
    lit_col = c.s["accent"] if c.dark else c.s["brand"]
    disc = c.shape("ellipse", hx - hub_d / 2, cy - hub_d / 2, hub_d, hub_d, name="Hub", role="panel",
                   fill=c.s["panel"] if c.dark else "FFFFFF", line=c.s["brand"], line_w=1.0,
                   effects_raw=fx.effects(fx.glow(lit_col, 12 * living.strength(c), 30)) if c.dark else fx.effects(fx.shadow("lg", "002C28")))
    ring = c.ring(hx, cy - hub_d * 0.13, hub_d * 0.42, name="Hub Ring", role="ring")
    hub_label = c.text(hx - hub_d * 0.42, cy + hub_d * 0.13, hub_d * 0.84, hub_d * 0.3, hub.get("title", "Cato SASE Platform"),
                       name="Hub Label", size=13, min_size=10.5, font_role="body_semibold", align="ctr", anchor="t",
                       max_lines=2, container=disc.id)
    # motion: inputs glide in from the left on the 250 ms beat; their beams wipe toward the hub; the hub lands;
    # outcomes fan out; light keeps flowing in along every beam and out the other side
    for i, (band, inner, beam, _) in enumerate(left):
        m.add(band, "glide", "after" if i == 0 else "with", delay=0 if i == 0 else 120 * i, dur=600, dx=-0.03, level="subtle")
        m.stagger(inner, "fade", first="with", gap=60, dur=350)
        m.add(beam, "wipe", "with", delay=300 + 120 * i, dur=600, direction="left", level="subtle")
    m.add(disc, "zoom_fade", "after", dur=600, scale_from=0.6, level="subtle")
    m.add(ring[0], "zoom_fade", "with", delay=150, dur=700, scale_from=0.5, level="subtle")
    m.add(hub_label, "fade", "with", delay=300, dur=400)
    living.halo(c, m, disc, delay=600, pad=0.09)
    for i, (band, inner, beam, _) in enumerate(right):
        m.add(beam, "wipe", "with" if i else "after", delay=120 * i, dur=600, direction="left", level="subtle")
        m.add(band, "glide", "with", delay=250 + 120 * i, dur=600, dx=-0.025, level="subtle")
        m.stagger(inner, "fade", first="with", gap=60, dur=350)
    for i, (_, _, _, centre) in enumerate(left + right):
        living.packets(c, m, centre, name=f"Flow {i + 1}", size=0.08, speed=1.3, rest=400 + 170 * i, delay=2400 + 140 * i,
                       t0=0.2 + 0.13 * (i % 5))
    source_line(rec, spec.get("source"))
    return rec


def _converge_spiral(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("converge", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=4.6, max_lines=3)
    frame_motion(m, kicker, head)
    items = clamp_items(spec.get("inputs") or spec.get("items"), 3, 8, ctx, "converge.inputs")
    n = len(items)
    cx, cy = 8.95, 4.0
    R_ = 2.05
    rn = 0.3
    lit_col = c.s["accent"] if c.dark else c.s["brand"]
    cols = ramp(c, n, next((i for i, it in enumerate(items) if it.get("highlight")), None))
    lead = c.text(L, 2.6, 4.3, 3.5, spec["lead"], name="Lead", size=17, min_size=12, color=c.s["text_secondary"],
                  line_spacing=1.25) if spec.get("lead") else None
    m.add(lead, "fade", "after", dur=500)
    core = c.ring(cx, cy, 0.95, name="Core Ring", role="ring")[0]
    cap_t = (spec.get("hub") or {}).get("title", "Cato SASE Platform")
    cap_w = min(2.2, textfit.measure(plain(cap_t), "body_semibold", 12, 9e9, 1.0).width_pt / 72 + 0.34)
    # the caption sits on a chip in the surface colour, above the tails that run in under it
    chip = c.shape("roundRect", cx - cap_w / 2, cy + 0.6, cap_w, 0.34, name="Core Tag", role="panel",
                   fill=glyphs.cut_color(c) if c.dark else "FFFFFF", adj={"adj": 50000}, overlap_ok=True,
                   line=c.s["brand"], line_w=0.75)
    cap = c.text(cx - cap_w / 2, cy + 0.6, cap_w, 0.34, cap_t, name="Core Label", size=12, min_size=10.5,
                 font_role="body_semibold", align="ctr", anchor="ctr", max_lines=1, container=chip.id)
    nodes = []
    for i, it in enumerate(items):
        a = -90 + 360 * i / n
        nx, ny = polar(cx, cy, R_, a)
        # the tail: leaves the node's outer ring and sweeps ~120 degrees clockwise into the core
        tail = Pen().move(polar(nx, ny, rn * 1.32, a + 120))
        p_end = polar(cx, cy, 0.52, a + 118)
        c1 = polar(cx, cy, R_ * 0.95, a + 52)
        c2 = polar(cx, cy, R_ * 0.55, a + 105)
        tail.cubic(c1, c2, p_end)
        tl = stroke(c, tail, name=f"Tail {i + 1}", color=cols[i], width=3.5, gradient=[(cols[i], 0, None), (lit_col, 100, None)],
                    angle=0, glow=4 * living.strength(c))
        c.behind_content(tl)
        outer = c.shape("arc", nx - rn * 1.32, ny - rn * 1.32, rn * 2.64, rn * 2.64, name=f"Node {i + 1} Arc", role="decor",
                        overlap_ok=True, rot=a, adj={"adj1": 150 * 60000, "adj2": 90 * 60000},   # open where the tail leaves
                        fill_raw="<a:noFill/>", line_raw=living.neon_line(c, cols[i], 3.5)[0],
                        effects_raw=living.neon_line(c, cols[i], 3.5)[1])
        disc = c.shape("ellipse", nx - rn, ny - rn, 2 * rn, 2 * rn, name=f"Node {i + 1}", role="diagram", fill=cols[i])
        ic = _icon_or_none(c, it.get("icon") or it.get("title"), nx - rn * 0.6, ny - rn * 0.6, rn * 1.2, it.get("title"),
                           f"Node {i + 1} Icon", container=disc.id, variant="light" if c.ink(cols[i]) == "000000" else "dark")
        lx = math.cos(math.radians(a))
        if abs(lx) <= 0.25 and math.sin(math.radians(a)) > 0:
            lx = 1.0                       # a node at the bottom labels to its side, clear of the footer
        if lx > 0.25:
            tx = nx + rn * 1.5
            lw = min(1.9, R - tx)
        elif lx < -0.25:
            lw = min(1.9, nx - rn * 1.5 - 5.15)
            tx = nx - rn * 1.5 - lw
        else:
            lw = 1.9
            tx = nx - lw / 2
        ty = ny - 0.27 if abs(lx) > 0.25 else ny - rn * 1.4 - 0.55
        lab = c.text(tx, ty, lw, 0.55, it["title"], name=f"Node {i + 1} Label", size=13.5, min_size=10.5,
                     font_role="body_semibold", align="l" if lx > 0.25 else ("r" if lx < -0.25 else "ctr"),
                     anchor="ctr", max_lines=2)
        nodes.append((disc, outer, ic, lab, tl, glyphs.to_living(tail)))
    m.add(core, "zoom_fade", "after", dur=700, scale_from=0.5, level="subtle")
    m.add(chip, "fade", "with", delay=300, dur=400)
    m.add(cap, "fade", "with", delay=300, dur=400)
    for i, (disc, outer, ic, lab, tl, path) in enumerate(nodes):
        d = 250 * i
        m.add(disc, "zoom_fade", "with", delay=400 + d, dur=450, scale_from=0.4, level="subtle")
        m.add(ic, "fade", "with", delay=500 + d, dur=350)
        m.add(outer, "wheel", "with", delay=550 + d, dur=600, level="subtle")
        m.add(tl, "wipe", "with", delay=700 + d, dur=700, direction="left", level="subtle")
        m.add(lab, "fade", "with", delay=550 + d, dur=400)
        living.packets(c, m, path, name=f"Tail {i + 1} Light", size=0.09, speed=1.1, rest=600 + 150 * i,
                       delay=1200 + 250 * n + 180 * i, t0=0.25)
    living.halo(c, m, core, delay=900)
    for el in (chip, cap):                   # the caption stays above the light running in under it
        node = c._find(el.id)
        node.getparent().append(node)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ funnel
def funnel(spec: dict, ctx: Ctx):
    """Narrowing stages: the noise that goes in, the few things that come out. Values must be sourced."""
    rec = ctx.deck.add("funnel", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    st = clamp_items(spec["stages"], 3, 6, ctx, "funnel.stages")
    n = len(st)
    cx = L + 2.95
    w_top, w_bot = 5.7, 1.35
    gap = 0.08
    y0 = top + 0.2
    h = (BOTTOM - 0.35 - y0 - gap * (n - 1)) / n
    lit = next((i for i, s in enumerate(st) if s.get("highlight")), n - 1)
    cols = list(reversed(ramp(c, n)))
    cols[lit] = c.s["accent"] if c.dark else c.s["brand"]
    tiers, rows = [], []
    for i, s in enumerate(st):
        y = y0 + i * (h + gap)
        wt = w_top - (w_top - w_bot) * i / n
        wb = w_top - (w_top - w_bot) * (i + 1) / n
        tier = glyph(c, glyphs.funnel_tier(cx, y, wt, wb, h, radius=0.07), name=f"Stage {i + 1}", color=cols[i],
                     glow=i == lit, cut=None)
        ink = c.ink(cols[i])
        val = c.text(cx - wb / 2 + 0.05, y, wb - 0.1, h, s.get("value") or s["title"], name=f"Stage {i + 1} Value",
                     size=26 if s.get("value") else 15, min_size=12, font_role="headline" if s.get("value") else "body_semibold",
                     color=ink, align="ctr", anchor="ctr", max_lines=1 if s.get("value") else 2, container=tier.id)
        # the explanation sits right of the funnel on a dotted leader from the tier's edge
        tx = cx + w_top / 2 + 0.55
        tw = R - tx
        lead = c.line(cx + wt / 2 - (wt - wb) / 4 + 0.06, y + h / 2, tx - 0.12, y + h / 2, name=f"Stage {i + 1} Leader",
                      color=c.s["rule"], width=0.75, dash="sysDot", role="decor")
        title = c.text(tx, y + 0.02, tw, 0.36, s["title"] if s.get("value") else s.get("label", ""), name=f"Stage {i + 1} Title",
                       size=15, min_size=11, font_role="body_semibold", color=c.accent_text if i == lit else c.s["text"],
                       max_lines=1) if (s.get("value") or s.get("label")) else None
        ty = y + 0.02 + (0.38 if title else 0)
        text = c.text(tx, ty, tw, max(0.3, y + h - ty), s["text"], name=f"Stage {i + 1} Text", size=12.5, min_size=10.5,
                      color=c.s["text_secondary"], max_lines=3) if s.get("text") else None
        tiers.append((tier, val))
        rows.append((lead, title, text))
    # the result drips out of the spout as light
    spout_y = y0 + n * (h + gap) - gap
    drop = c.shape("ellipse", cx - 0.09, spout_y + 0.12, 0.18, 0.18, name="Result Light", role="decor", overlap_ok=True,
                   fill_raw=living.dot_fill(c, cols[lit])[0], line_raw="<a:ln><a:noFill/></a:ln>",
                   effects_raw=living.dot_fill(c, cols[lit])[1])
    for i, (tier, val) in enumerate(tiers):
        m.add(tier, "wipe", "after" if i == 0 else "with", delay=250 * i, dur=500, direction="top", level="subtle")
        m.add(val, "zoom_fade", "with", delay=250 * i + 250, dur=450, scale_from=0.7)
        lead, title, text = rows[i]
        m.add(lead, "wipe", "with", delay=250 * i + 300, dur=400, direction="left")
        m.add(title, "fade", "with", delay=250 * i + 350, dur=400)
        m.add(text, "fade", "with", delay=250 * i + 420, dur=400)
    m.add(drop, "zoom_fade", "with", delay=250 * n + 300, dur=400, scale_from=0.3, level="subtle")
    if living.alive(m):
        m.add(drop, "breathe", "with", delay=250 * n + 800, dur=2600, repeat=-1, ambient=True, scale_by=1.3, depth=0.5,
              level="subtle")
    # noise falls in at the top and thins out on the way down
    for k in range(3 if m.on("standard") else 1):
        xk = cx + (k - 1) * w_top * 0.22
        path = living.Path.polyline([(xk, y0 + 0.05), (cx + (xk - cx) * 0.25, y0 + n * (h + gap) * 0.75), (cx, spout_y + 0.2)])
        living.packets(c, m, path, name=f"Fall {k + 1}", size=0.07, speed=1.1, rest=500 + 400 * k, delay=1600 + 350 * k,
                       t0=0.15 + 0.25 * k, color=c.s["text_muted"] if k else cols[lit])
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ maturity
def maturity(spec: dict, ctx: Ctx):
    """A staircase of levels: where the customer is, where the plan takes them, and the steps between."""
    rec = ctx.deck.add("maturity", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    lv = clamp_items(spec["levels"], 3, 6, ctx, "maturity.levels")
    n = len(lv)
    # `current: 0` (or none): nobody has said where the customer stands, so no step is lit and no tag is drawn
    raw_cur = spec.get("current", 1)
    cur = -1 if raw_cur in (0, False, None, "0", "none", "None") else int(raw_cur) - 1
    tgt = int(spec.get("target", n)) - 1
    gap = 0.1
    sw = (CW - gap * (n - 1)) / n
    base = BOTTOM
    rise = (BOTTOM - top - 2.15) / max(1, n - 1)
    h0 = 1.25
    lit_col = c.s["accent"] if c.dark else c.s["brand"]
    steps, labels, edge = [], [], []
    for i, l_ in enumerate(lv):
        x = L + i * (sw + gap)
        hh = h0 + rise * i
        y = base - hh
        done = i < cur
        here = i == cur
        fill = lit_col if here else ("006F53" if done else c.s["panel"])
        if not (done or here) and not c.dark:
            # on a light look a step not yet reached is one of the look's own cards: a shaded grey block read as
            # switched off, and dull beside the white cards of the slides around it (1.26)
            blk = c.panel(x, y, sw, hh, name=f"Level {i + 1}")
        else:
            blk = c.shape("roundRect", x, y, sw, hh, name=f"Level {i + 1}", role="panel", fill=fill, alpha=None if (done or here) else 80,
                          adj={"adj": 9000}, line=None if (done or here) else (c.s["accent_soft"] if c.dark else c.s["brand"]),
                          line_w=0.9, effects_raw=fx.effects(fx.glow(lit_col, 8 * living.strength(c), 32)) if here and c.dark else None)
        ink = c.ink(fill) if (done or here) else c.s["text"]
        num = c.text(x + 0.16, y + 0.12, sw - 0.32, 0.6, f"{i + 1:02d}", name=f"Level {i + 1} Number", size=30, min_size=20,
                     font_role="headline", color=ink if (done or here) else c.accent_text, number=not (done or here), max_lines=1,
                     container=blk.id, autofit=False)
        title = c.text(x + 0.16, num.y + num.text_h + 0.04, sw - 0.32, 0.62, l_["title"], name=f"Level {i + 1} Title", size=15,
                       min_size=11, font_role="body_semibold", color=ink, max_lines=2, container=blk.id)
        ty = title.y + title.text_h + 0.06
        text = c.text(x + 0.16, ty, sw - 0.32, max(0.3, base - 0.12 - ty), l_["text"], name=f"Level {i + 1} Text", size=12,
                      min_size=10.5, color=ink if (done or here) else c.s["text_secondary"], max_lines=6, container=blk.id) \
            if l_.get("text") and base - 0.12 - ty > 0.3 else None
        if l_.get("text") and text is None:
            ctx.warnings.append(f"slide {ctx.slide_no}: maturity level {i + 1} has no room for its text on the staircase "
                                "(the low steps are short); it is not shown. Shorten the level's title or move the "
                                "detail to the lead")
        steps.append((blk, [num, title] + ([text] if text else [])))
        edge += [(x, y - 0.12), (x + sw, y - 0.12)]
    # the climb: a lit line along the tops of the steps, as far as today; a tag on the current step; a ring on the target
    climb = Pen().move(edge[0])
    for p in edge[1:2 * (cur + 1)]:
        climb.line(p)
    climb_el = stroke(c, climb, name="Climb", color=lit_col, width=2.2, glow=5 * living.strength(c)) if cur >= 0 else None
    rest = Pen().move(edge[max(0, 2 * cur + 1)]) if cur < n - 1 else None
    if rest:
        for p in edge[max(1, 2 * cur + 2):]:
            rest.line(p)
    rest_el = stroke(c, rest, name="Ahead", color=c.s["accent_soft"] if c.dark else c.s["brand"], width=1.2, dash="dash") \
        if rest else None
    bx = L + cur * (sw + gap)
    tag_w = 1.45
    tag = c.shape("roundRect", bx + sw / 2 - tag_w / 2, edge[2 * cur][1] - 0.44, tag_w, 0.3, name="Here Tag", role="panel",
                  fill=lit_col, adj={"adj": 50000}, overlap_ok=True) if cur >= 0 else None
    tag_t = c.text(tag.x, tag.y, tag.w, tag.h, spec.get("current_label", "We are here"), name="Here Label", size=10.5,
                   font_role="body_bold", color=c.ink(lit_col), align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False,
                   container=tag.id) if tag is not None else None
    target = None
    if tgt != cur and 0 <= tgt < n:
        tx = L + tgt * (sw + gap) + sw / 2
        target = c.ring(tx, edge[2 * tgt][1] - 0.28, 0.4, name="Target Ring", kind="outline", color=lit_col, thickness=0.14,
                        role="diagram")[0]
    lead = None
    if spec.get("lead"):
        # the open space above the low steps carries the argument
        lw_ = sw * max(1, n // 2) + gap * (max(1, n // 2) - 1) - 0.1
        lh = base - h0 - rise * (max(1, n // 2) - 1) - 0.75 - (top + 0.15)
        if lh > 0.5:
            lead = c.text(L, top + 0.15, lw_, lh, spec["lead"], name="Lead", size=16, min_size=12, color=c.s["text_secondary"],
                          line_spacing=1.22)
    m.add(lead, "fade", "after", dur=500)
    for i, (blk, inner) in enumerate(steps):
        m.add(blk, "glide", "after" if i == 0 else "with", delay=250 * i, dur=600, dy=0.04, level="subtle")
        m.stagger(inner, "fade", first="with", gap=80, dur=350)
    m.add(climb_el, "wipe", "after", dur=900, direction="left", level="subtle")
    m.add(rest_el, "wipe", "with", delay=700, dur=700, direction="left")
    m.add(tag, "glide", "with", delay=600, dur=500, dy=-0.03, level="subtle")
    m.add(tag_t, "fade", "with", delay=700, dur=300, level="subtle")
    m.add(target, "zoom_fade", "with", delay=1000, dur=500, scale_from=0.5)
    if target is not None:
        living.halo(c, m, target, delay=1500)
    if climb_el is not None and cur > 0:
        living.packets(c, m, glyphs.to_living(climb), name="Climb Light", size=0.1, speed=1.2, rest=900, delay=2200, t0=0.3)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ switchboard
def switchboard(spec: dict, ctx: Ctx):
    """Controls as switches: what the policy turns on. The 'on' switches slide home and light up on entry."""
    rec = ctx.deck.add("switchboard", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    items = clamp_items(spec["items"], 3, 10, ctx, "switchboard.items")
    n = len(items)
    cols = 1 if n <= 4 else 2
    per = math.ceil(n / cols)
    colw = (CW - 0.5 * (cols - 1)) / cols
    rh = min(1.05, (BOTTOM - top - 0.1) / per)
    lit_col = c.s["accent"] if c.dark else c.s["brand"]
    made = []
    for i, it in enumerate(items):
        col, row = divmod(i, per)
        x = L + col * (colw + 0.5)
        y = top + 0.1 + row * rh
        on = str(it.get("state", "on")).lower() in ("on", "true", "1", "yes")
        tw_, th_ = 0.9, 0.44
        ty = y + (min(rh, 0.9) - th_) / 2
        if c.relief and not on:                     # Relief: an off switch is a well pressed into the surface
            track = c.pressed("roundRect", x, ty, tw_, th_, name=f"Switch {i + 1}", adj={"adj": 50000})
        else:
            track = c.shape("roundRect", x, ty, tw_, th_, name=f"Switch {i + 1}", role="panel", fill=lit_col if on else c.s["panel"],
                            adj={"adj": 50000}, line=None if on else c.s["panel_line"],
                            effects_raw=fx.effects(fx.glow(lit_col, 6 * living.strength(c), 30)) if on and c.dark else None)
        kd = th_ - 0.1
        kx = x + tw_ - kd - 0.05 if on else x + 0.05
        if c.relief and not on:                     # ... with its knob moulded out of the surface
            knob = c.raised("ellipse", kx, ty + 0.05, kd, kd, name=f"Switch {i + 1} Knob", role="decor", overlap_ok=True,
                            container=track.id)
        else:
            knob = c.shape("ellipse", kx, ty + 0.05, kd, kd, name=f"Switch {i + 1} Knob", role="decor", overlap_ok=True,
                           fill="FFFFFF" if (on or c.dark) else "C8C8C8", container=track.id)
        tx = x + tw_ + 0.25
        title = c.text(tx, y + 0.04, colw - tw_ - 0.25, 0.36, it["title"], name=f"Switch {i + 1} Title", size=15, min_size=11,
                       font_role="body_semibold", color=c.s["text"] if on else c.s["text_secondary"], max_lines=1)
        text = c.text(tx, y + 0.42, colw - tw_ - 0.25, max(0.3, rh - 0.5), it["text"], name=f"Switch {i + 1} Text", size=12,
                      min_size=10.5, color=c.s["text_secondary"], max_lines=2) if it.get("text") and rh > 0.8 else None
        made.append((on, track, knob, title, text))
    for i, (on, track, knob, title, text) in enumerate(made):
        m.add(track, "fade", "after" if i == 0 else "with", delay=0 if i == 0 else 90 * i, dur=350, level="subtle")
        m.add(title, "fade", "with", delay=90 * i + 80, dur=350)
        m.add(text, "fade", "with", delay=90 * i + 140, dur=350)
    k = 0
    for on, track, knob, title, text in made:
        # the power-on moment: each 'on' knob slides from off to on, one beat apart
        if on:
            m.add(knob, "glide", "after" if k == 0 else "with", delay=0 if k == 0 else 250 * k, dur=450,
                  dx=-(track.w - knob.w - 0.1) / 13.333, level="subtle")
            living.halo(c, m, track, prst="roundRect", adj={"adj": 50000}, delay=250 * k + 450, period=3600 + 300 * k)
            k += 1
        else:
            m.add(knob, "fade", "with", dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ acronym
def acronym(spec: dict, ctx: Ctx):
    """An acronym unpacked letter by letter (SWOT #17, McKinsey #5): each letter set large on its own card in the
    look's material, a lit rule under it, then its term and a line on what it means. The letters rise one beat
    apart and spell the word before the words arrive. A `highlight` letter gets the lit card."""
    from .signature import feature_panel
    rec = ctx.deck.add("acronym", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    items = clamp_items(spec.get("letters") or [], 2, 6, ctx, "acronym.letters")
    n = len(items)
    word = spec.get("word") or "".join(str(it.get("letter") or it["term"][0]) for it in items)
    gap, pad = 0.28, 0.32
    cw = (CW - gap * (n - 1)) / n
    top = top + 0.2
    lit_i = next((i for i, it in enumerate(items) if it.get("highlight")), None)
    # one size for every letter, as large as the narrowest card allows
    lsize = min(150, min(textfit.fit(str(it.get("letter") or it["term"][0]), "headline", (cw - 2 * pad) * PT_PER_IN,
                                     2.0 * PT_PER_IN, 150, 60, 0.85, max_lines=1).pt for it in items))
    lh = max(textfit.measure(str(it.get("letter") or it["term"][0]), "headline", lsize, (cw - 2 * pad) * PT_PER_IN,
                             0.85).height_pt for it in items) / PT_PER_IN + 0.04
    term_h = max(_h(it["term"], "headline", 20 if n <= 4 else 17, cw - 2 * pad) for it in items)
    text_h = max((_h(it.get("text"), "body", 13, cw - 2 * pad) for it in items), default=0)
    ch = min(BOTTOM - top, pad + lh + 0.35 + term_h + (0.12 + text_h if text_h else 0) + pad + 0.1)
    y0 = top + max(0.0, (BOTTOM - top - ch) / 2)
    made = []
    for i, it in enumerate(items):
        x = L + i * (cw + gap)
        lit = i == lit_i
        card = feature_panel(c, x, y0, cw, ch, name=f"Letter {i + 1} Card") if lit else \
            c.panel(x, y0, cw, ch, name=f"Letter {i + 1} Card")
        letter = str(it.get("letter") or it["term"][0]).upper()
        let = c.text(x + pad, y0 + pad, cw - 2 * pad, lh, letter, name=f"Letter {i + 1}", role="title", size=lsize,
                     min_size=lsize, font_role="headline", color="FFFFFF" if lit else c.s["accent"], anchor="b",
                     line_spacing=0.85, max_lines=1, fit=False, autofit=False, container=card.id)
        ry = y0 + pad + lh + 0.15
        rule = c.shape("rect", x + pad, ry, cw - 2 * pad, 0.035, name=f"Letter {i + 1} Rule", role="decor",
                       overlap_ok=True, container=card.id, line_raw="<a:ln><a:noFill/></a:ln>",
                       fill_raw=fx.linear([("FFFFFF" if lit else c.s["accent"], 0, 90), (c.s["brand"], 60, 40),
                                           (c.s["brand"], 100, 0)], 0))
        term = c.text(x + pad, ry + 0.2, cw - 2 * pad, term_h + 0.04, it["term"], name=f"Letter {i + 1} Term",
                      size=20 if n <= 4 else 17, min_size=13, font_role="headline", max_lines=2, line_spacing=1.05,
                      color="FFFFFF" if lit else c.s["text"], container=card.id)
        txt = c.text(x + pad, ry + 0.2 + term_h + 0.12, cw - 2 * pad, text_h + 0.04, it["text"], name=f"Letter {i + 1} Text",
                     size=13, min_size=10.5, max_lines=4, line_spacing=1.2, color="FFFFFF" if lit else c.s["text_secondary"],
                     container=card.id) if it.get("text") else None
        made.append((card, let, rule, term, txt, lit))
    rec.meta["word"] = word
    # the letters rise one beat apart and spell the word; then each card's rule draws and its words follow
    for i, (card, let, rule, term, txt, lit) in enumerate(made):
        m.add(card, "zoom_fade" if lit else "float_up", "after" if i == 0 else "with", delay=150 * i, dur=600,
              scale_from=0.94, level="subtle")
        m.add(let, "glide", "with", delay=150 * i + 100, dur=750, dy=-0.05, bounce=0 if living.calm(c) else 55,
              level="subtle")                       # each letter drops onto its card and bounces as it lands
    for i, (card, let, rule, term, txt, lit) in enumerate(made):
        m.add(rule, "wipe", "after" if i == 0 else "with", delay=120 * i, dur=450, direction="left")
        m.add(term, "fade", "with", delay=120 * i + 150, dur=400, level="subtle")
        m.add(txt, "fade", "with", delay=120 * i + 250, dur=400)
        if lit:
            living.halo(c, m, card, prst="roundRect", adj={"adj": 8000}, delay=120 * i + 400)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ calendar
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]
KINDS = ("window", "freeze", "milestone", "workshop")


def calendar(spec: dict, ctx: Ctx):
    """A real month with the plan on it (Calendar 2026 #1, #37, #85): change windows as lit bars running behind the
    days, a change freeze in Risk, milestones ringed, workshops dotted, and every event named in a rail beside the
    grid. Weekends stay quiet. The grid lands, the windows wipe across their days, the milestones ring in."""
    import calendar as cal
    rec = ctx.deck.add("calendar", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    mo = spec.get("month", 1)
    if isinstance(mo, int):
        month = max(1, min(12, mo))
    else:
        key = str(mo).strip().lower()[:3]
        month = next((k + 1 for k, n in enumerate(MONTHS) if n.startswith(key)), 1)
    year = int(spec.get("year", 2026))
    sunday = str(spec.get("week_start", "mon")).lower().startswith("sun")
    weeks = cal.Calendar(6 if sunday else 0).monthdayscalendar(year, month)
    names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"] if sunday else ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    weekend = {0, 6} if sunday else {5, 6}
    events = clamp_items(spec.get("events") or [], 1, 6, ctx, "calendar.events")
    rail_w = 3.7
    gx, gw = L, CW - rail_w - 0.45
    cw_ = gw / 7
    title_y = top + 0.05
    grid_top = title_y + 0.62
    rows = len(weeks)
    rh = min(0.72, (BOTTOM - (grid_top + 0.45) - (0.38 if spec.get("note") else 0.05)) / rows)
    accent = c.s["accent"] if c.dark else c.s["brand"]
    mtitle = c.text(gx, title_y, gw, 0.42, f"{cal.month_name[month]} {year}", name="Calendar Month", size=20, min_size=15,
                    font_role="headline", max_lines=1)
    heads = [c.text(gx + k * cw_, grid_top, cw_, 0.26, nm.upper(), name=f"Weekday {k + 1}", size=10.5,
                    font_role="body_semibold", color=c.s["text_secondary"],
                    align="ctr", spacing=1.2, fit=False, autofit=False) for k, nm in enumerate(names)]
    rule = c.line(gx, grid_top + 0.36, gx + gw, grid_top + 0.36, name="Calendar Rule", color=c.s["rule"], width=0.75,
                  role="decor")
    y0 = grid_top + 0.45
    where = {}
    for r, wk in enumerate(weeks):
        for k, d in enumerate(wk):
            if d:
                where[d] = (r, k)
    # the plan behind the days: windows and freezes as bars, one per week row they cross
    bars, marks = [], []
    for i, ev in enumerate(events):
        kind = ev.get("kind", "window" if ev.get("from") else "milestone")
        if kind not in KINDS:
            ctx.warnings.append(f"slide {ctx.slide_no}: calendar event kind '{kind}' (use {', '.join(KINDS)})")
            kind = "milestone"
        ev["_kind"] = kind
        d0 = int(ev.get("from") or ev.get("date") or 1)
        d1 = int(ev.get("to") or d0)
        ev["_days"] = (d0, d1)
        if kind in ("window", "freeze"):
            risk = kind == "freeze"
            col = c.s["risk"] if risk else c.s["brand"]
            segs = {}
            for d in range(d0, d1 + 1):
                if d in where:
                    r, k = where[d]
                    segs.setdefault(r, [k, k])
                    segs[r][0], segs[r][1] = min(segs[r][0], k), max(segs[r][1], k)
            for r, (k0, k1) in sorted(segs.items()):
                bh = rh * 0.62
                bar = c.shape("roundRect", gx + k0 * cw_ + 0.05, y0 + r * rh + (rh - bh) / 2, (k1 - k0 + 1) * cw_ - 0.1, bh,
                              name=f"Event {i + 1} Bar {r + 1}", role="decor", overlap_ok=True, adj={"adj": 50000},
                              fill_raw=fx.linear([(col, 0, 34 if c.dark else 26), (col, 100, 22 if c.dark else 16)], 0),
                              line_raw=c.line_xml(col if risk else accent, 1.0, alpha=80 if ev.get("active") or risk else 40),
                              effects_raw=fx.effects(fx.glow(accent, 6, 30)) if ev.get("active") and c.dark else "")
                bar.meta["decor"] = "plan"
                bars.append((i, bar))
    nums = {}
    for d, (r, k) in where.items():
        nums[d] = c.text(gx + k * cw_, y0 + r * rh + (rh - 0.32) / 2, cw_, 0.32, str(d), name=f"Day {d}", size=14,
                         min_size=11, font_role="body_semibold" if d in {e["_days"][0] for e in events} else "body",
                         color=c.s["text_secondary"] if k in weekend else c.s["text"], align="ctr", anchor="ctr",
                         fit=False, autofit=False)
    for i, ev in enumerate(events):
        d = ev["_days"][0]
        if d not in where:
            ctx.warnings.append(f"slide {ctx.slide_no}: calendar event day {d} is not in {cal.month_name[month]}")
            continue
        r, k = where[d]
        cx_, cy_ = gx + (k + 0.5) * cw_, y0 + (r + 0.5) * rh
        if ev["_kind"] == "milestone":
            dd = min(0.52, rh * 0.86)
            ring = c.ring(cx_, cy_, dd, name=f"Event {i + 1} Ring", color=accent, thickness=0.1, role="decor")[0]
            marks.append((i, ring))
        elif ev["_kind"] == "workshop":
            dot = c.shape("ellipse", cx_ - 0.045, cy_ + 0.17, 0.09, 0.09, name=f"Event {i + 1} Dot", role="decor",
                          overlap_ok=True, fill=accent)
            marks.append((i, dot))
    # the rail: every event named, in date order, with the mark it carries on the grid
    rx = R - rail_w
    rail_line = c.line(rx - 0.22, grid_top, rx - 0.22, BOTTOM - 0.1, name="Rail Line", color=c.s["rule"], width=0.75,
                       role="decor")
    order = sorted(range(len(events)), key=lambda j: events[j]["_days"])
    pitch = min(0.82, (BOTTOM - grid_top - 0.1) / max(1, len(events)))
    rail = []
    for n_, j in enumerate(order):
        ev = events[j]
        y = grid_top + n_ * pitch
        kind = ev["_kind"]
        if kind in ("window", "freeze"):
            col = c.s["risk"] if kind == "freeze" else accent
            sw = c.shape("roundRect", rx, y + 0.08, 0.42, 0.16, name=f"Rail {n_ + 1} Key", role="decor", overlap_ok=True,
                         adj={"adj": 50000}, fill_raw=fx.linear([(col, 0, 70), (col, 100, 45)], 0),
                         line_raw="<a:ln><a:noFill/></a:ln>")
        elif kind == "milestone":
            sw = c.ring(rx + 0.21, y + 0.16, 0.24, name=f"Rail {n_ + 1} Key", color=accent, thickness=0.16, role="decor")[0]
        else:
            sw = c.shape("ellipse", rx + 0.16, y + 0.11, 0.1, 0.1, name=f"Rail {n_ + 1} Key", role="decor",
                         overlap_ok=True, fill=accent)
        d0, d1 = ev["_days"]
        when = f"{d0}" if d0 == d1 else f"{d0}-{d1}"
        mon = cal.month_abbr[month]
        dt = c.text(rx + 0.55, y, rail_w - 0.55, 0.26, f"{when} {mon}".upper(), name=f"Rail {n_ + 1} Date", size=10.5,
                    font_role="body_semibold", color=c.s["text"] if kind == "freeze" else c.accent_text, spacing=1.2,
                    fit=False, autofit=False)
        lab = c.text(rx + 0.55, y + 0.26, rail_w - 0.55, max(0.3, pitch - 0.32), ev["label"], name=f"Rail {n_ + 1} Label",
                     size=14, min_size=11, max_lines=2, line_spacing=1.1)
        rail.append((j, sw, dt, lab))
    note = c.text(gx, y0 + rows * rh + 0.1, gw, 0.26, spec["note"], name="Calendar Note", size=11, min_size=10.5,
                  color=c.s["text_muted"], max_lines=1) if spec.get("note") else None
    # motion: the month lands, the windows wipe across their days, the milestones ring in, the rail names them
    m.add(mtitle, "fade", "after", dur=400, level="subtle")
    m.stagger(heads, "fade", first="with", gap=40, dur=300)
    m.add(rule, "wipe", "with", direction="left", dur=500)
    for k, d in enumerate(sorted(nums)):
        m.add(nums[d], "fade", "with", delay=200 + 12 * k, dur=300, level="subtle")
    m.add(rail_line, "wipe", "with", direction="top", delay=300, dur=600)
    t = 900
    for n_, (j, sw, dt, lab) in enumerate(rail):
        for i, bar in bars:
            if i == j:
                m.add(bar, "wipe", "with", delay=t, dur=600, direction="left", level="subtle")
        for i, mk in marks:
            if i == j:
                m.add(mk, "zoom_fade", "with", delay=t, dur=450, scale_from=0.3, level="subtle")
        m.add(sw, "fade", "with", delay=t, dur=350, level="subtle")
        m.add(dt, "fade", "with", delay=t + 100, dur=350, level="subtle")
        m.add(lab, "fade", "with", delay=t + 150, dur=400, level="subtle")
        t += 250
    m.add(note, "fade", "with", delay=t, dur=400)
    for i, bar in bars:
        if events[i].get("active"):
            living.halo(c, m, bar, prst="roundRect", adj={"adj": 50000}, delay=t + 200)
            break
    source_line(rec, spec.get("source"))
    return rec
