"""Narrative archetypes: summaries, lists that are not bullet lists, comparisons,
journeys over time, customer proof and the ask."""
from __future__ import annotations

import math

from ...core import mix, tokens
from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import BOTTOM, CW, DROPS, FITS, L, R, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line


def _quote_inset(c, x, y, w, h, text: str, *, name: str, risk: bool, container: int | None = None, size: float = 12):
    """What a step looks like in the wild: a faint inset with a coloured rule on its left (Risk Red for an attack)."""
    col = c.s["risk"] if risk else c.s["brand"]
    box = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj={"adj": int(0.06 / min(w, h) * 100000)},
                  container=container, fill_raw=fx.linear([(c.s["text"], 0, 7), (c.s["text"], 100, 3)], 90),
                  line_raw="<a:ln><a:noFill/></a:ln>", effects_raw="")
    box.fill = mix(c.bg_hex, c.s["text"], 0.05)
    bar = c.shape("rect", x, y, 0.05, h, name=f"{name} Rule", role="decor", overlap_ok=True,
                  fill_raw=fx.linear([(col, 0, None), (col, 100, 70)], 90), line_raw="<a:ln><a:noFill/></a:ln>", effects_raw="")
    t = c.text(x + 0.25, y + 0.1, w - 0.42, h - 0.16, text, name=f"{name} Text", size=size, min_size=10.5, color=c.s["text"],
               line_spacing=1.15, container=box.id)
    return [box, bar, t]


def _exec_grid(rec, spec: dict, ctx: Ctx, c, m, pts, top: float):
    """Four points as a 2 x 2 grid of cards (number, title, detail, optional quote inset) - for steps that each
    carry a paragraph and an example, where rows would be too short."""
    gap = 0.28
    cw, ch = (CW - gap) / 2, (6.4 - top - gap) / 2
    for i, p in enumerate(pts):
        x = L + (i % 2) * (cw + gap)
        y = top + (i // 2) * (ch + gap)
        risk = p.get("tone") == "risk"
        card = c.panel(x, y, cw, ch, name=f"Point {i + 1} Card", radius=0.14)
        num = c.text(x + 0.3, y + 0.2, 0.6, 0.36, f"{i + 1:02d}", name=f"Point {i + 1} Number", size=18, font_role="headline",
                     color=c.s["risk"] if risk else c.s["accent"], fit=False, autofit=False, container=card.id)
        ttl = c.text(x + 0.92, y + 0.2, cw - 1.2, 0.36, p["title"], name=f"Point {i + 1} Claim", size=18, min_size=14,
                     font_role="body_semibold", max_lines=1, container=card.id)
        q_h = 0.0
        if p.get("quote"):
            q_h = textfit.measure(plain(p["quote"]), "body", 11, (cw - 0.6 - 0.42) * 72, 1.15).height_pt / 72 + 0.2
        dy = y + 0.64
        txt = c.text(x + 0.3, dy, cw - 0.6, ch - 0.64 - 0.2 - (q_h + 0.12 if q_h else 0), p.get("text", ""),
                     name=f"Point {i + 1} Detail", size=14, min_size=10.5, color=c.s["text_secondary"], line_spacing=1.12,
                     container=card.id) if p.get("text") else None
        quote = _quote_inset(c, x + 0.3, y + ch - 0.2 - q_h, cw - 0.6, q_h, p["quote"], name=f"Point {i + 1} Quote",
                             risk=risk, container=card.id, size=11) if q_h else []
        m.add(card, "float_up", "after" if i == 0 else m.step, dur=550, offset=0.02, level="subtle")
        m.stagger([num, ttl, txt], "fade", first="with", gap=90, dur=450, level="subtle")
        m.stagger(quote, "fade", first="with", gap=60, dur=450, level="subtle")


def _rows_plan(pts: list, top: float, bottom: float = 6.4):
    """exec_summary rows: where the detail column starts, the size of a metric set beside its detail, each row's
    detail column (metric beside it?, its x, quote height, its height, metric width) and whether every claim and every
    detail fits at its floor size. The split as it falls first; else a wider detail column; else the metrics a size
    down: the first that holds it all."""
    row_h = (bottom - top) / len(pts)
    # the detail column widens (and the claims narrow) when a detail would not fit beside a long claim
    detail_x = 7.05
    if any(p.get("text") and not p.get("metric") and textfit.measure(plain(p["text"]), "body", 12, (R - 7.05) * 72, 1.2)
           .height_pt / 72 > row_h - 0.4 for p in pts):
        detail_x = 6.05

    def plan(dx: float, mpt: float):
        out = []
        for p in pts:
            # four rows leave no room to stack metric over detail: set them side by side instead, the metric in a box
            # as wide as it is (2.0: a fixed 2.3in box squeezed a detail onto three lines it did not have)
            beside = bool(p.get("metric") and p.get("text") and row_h < 1.3)
            mw = min(2.3, textfit.width_pt(plain(str(p["metric"])), "headline", mpt) / 72 + 0.12) if beside else 2.3
            tx_x = dx + mw + 0.3 if beside else dx
            q_h = textfit.measure(plain(p["quote"]), "body", 12, (R - tx_x - 0.42) * 72, 1.15).height_pt / 72 + 0.2 \
                if p.get("quote") else 0.0
            tx_h = row_h - (0.4 if beside or not p.get("metric") else 0.98) - (q_h + 0.12 if q_h else 0)
            out.append((beside, tx_x, q_h, tx_h, mw))
        ok = all(textfit.fit(plain(p["title"]), "body_semibold", (dx - 1.95) * 72, (row_h - 0.38) * 72, 20, 15, 1.1,
                             max_lines=3).fits for p in pts) and \
            all(textfit.fit(plain(p["text"]), "body", (R - tx_x) * 72, tx_h * 72, 15, 11, 1.12 if q_h else 1.2).fits
                for p, (_, tx_x, q_h, tx_h, _) in zip(pts, out) if p.get("text"))
        return out, ok

    plans = [(dx, mpt) + plan(dx, mpt) for dx, mpt in dict.fromkeys([(detail_x, 30), (6.05, 30), (detail_x, 24),
                                                                       (6.05, 24)])]
    return next((q for q in plans if q[3]), plans[0])


def _rows_fits(spec: dict) -> bool:
    """Rows are dealt only points they hold (2.0: four rows, one with a metric, failed a detail at 11pt). Measured
    under the headline as headline_and_kicker sets it, allowing for a chapter eyebrow."""
    pts = spec.get("points")
    if not isinstance(pts, list) or not pts or any(not isinstance(p, dict) or not str(p.get("title") or "").strip()
                                                    for p in pts):
        return True                                  # malformed points are the validator's business, not the deal's
    if spec.get("layout") == "grid" and len(pts) == 4:
        return True
    hl = plain(str(spec.get("headline") or ""))
    t = tokens()["typography"]
    head_end = 0.86 + (textfit.fit(hl, "headline", 11.0 * 72, 1.2 * 72, t["scale_pt"]["h1"], 26,
                                   t["line_spacing"]["headline"], max_lines=2).height_pt / 72 if hl else 0.0)
    return _rows_plan(pts[:4], max(2.3, head_end + 0.35))[3]


FITS[("exec_summary", "rows")] = _rows_fits


def _branches_drop(spec: dict) -> tuple:
    """hub_spoke branches is drawn in variants.py, which loads only when a slide needs it: its DROPS rule is
    registered here, so the deal knows before any slide is drawn which spoke text the pills cannot hold."""
    from .variants import _branch_drops               # imported late: variants imports diagrams
    return _branch_drops(spec)


DROPS["hub_spoke:branches"] = _branches_drop
# the radial hub (diagrams.py) sets each spoke's title and nothing else: a deck whose spokes carry text is dealt a
# layout that shows it, and asking for radial by name says the text is left out
DROPS["hub_spoke:radial"] = lambda s: ("spokes.text",) if any(
    isinstance(x, dict) and str(x.get("text") or "").strip() for x in s.get("spokes") or []) else ()


def exec_summary(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("exec_summary", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    grid = spec.get("layout") == "grid" and len(spec["points"]) == 4
    kicker, head = headline_and_kicker(rec, spec, **({"w": CW, "max_lines": 1} if grid else {}))
    pts = clamp_items(spec["points"], 2, 4, ctx, "exec_summary.points")
    top, bottom = max(2.3, (head.y + head.text_h + 0.35) if head is not None else 2.3), 6.4
    frame_motion(m, kicker, head)
    if grid:
        _exec_grid(rec, spec, ctx, c, m, pts, max(1.6, (head.y + head.text_h + 0.3) if head is not None else 1.6))
        source_line(rec, spec.get("source"))
        return rec
    row_h = (bottom - top) / len(pts)
    detail_x, metric_pt, rows, _ = _rows_plan(pts, top, bottom)
    claim_w = detail_x - 1.95
    # one type size per role down the rows: the largest at which every claim (and every detail) fits
    claim_pt = min(textfit.fit(plain(p["title"]), "body_semibold", claim_w * 72, (row_h - 0.38) * 72, 20, 15, 1.1,
                               max_lines=3).pt for p in pts)
    detail_pt = min((textfit.fit(plain(p["text"]), "body", (R - tx_x) * 72, tx_h * 72, 15, 11, 1.12 if q_h else 1.2).pt
                     for p, (_, tx_x, q_h, tx_h, _) in zip(pts, rows) if p.get("text")), default=15)
    for i, (p, (beside, tx_x, q_h, tx_h, mw)) in enumerate(zip(pts, rows)):
        y = top + i * row_h
        risk = p.get("tone") == "risk"
        rule = c.line(L, y, R, y, name=f"Row {i + 1} Rule", color=c.s["rule"], width=0.75)
        num = c.text(L, y + 0.24, 0.8, 0.45, f"{i + 1:02d}", name=f"Point {i + 1} Number", size=20, font_role="headline",
                     color=c.s["risk"] if risk else c.s["accent"], fit=False, autofit=False)
        claim = c.text(1.5, y + 0.22, claim_w, row_h - 0.38, p["title"], name=f"Point {i + 1} Claim", size=claim_pt,
                       min_size=min(claim_pt, 15), font_role="body_semibold", max_lines=3, line_spacing=1.1)
        metric = None
        if p.get("metric"):
            metric = c.text(detail_x, y + 0.14, mw if beside else R - detail_x, 0.62, p["metric"], name=f"Point {i + 1} Metric",
                            number=True, size=metric_pt if beside else 30, min_size=20, font_role="headline",
                            color=c.s["accent"], max_lines=1, autofit=False)
        tx_y = y + (0.24 if beside or not metric else 0.82)
        txt = c.text(tx_x, tx_y, R - tx_x, tx_h, p.get("text", ""), name=f"Point {i + 1} Detail", size=detail_pt,
                     min_size=min(detail_pt, 11), color=c.s["text_secondary"], line_spacing=1.2 if not q_h else 1.12) \
            if p.get("text") else None
        quote = _quote_inset(c, tx_x, (txt.y + txt.text_h + 0.1) if txt is not None else tx_y, R - tx_x, q_h, p["quote"],
                             name=f"Point {i + 1} Quote", risk=risk) if q_h else []
        m.add(rule, "wipe", "after" if i == 0 else m.step, direction="left", dur=450, level="standard")
        m.stagger([num, claim, metric, txt], "float_up", first="with", gap=110, dur=550)
        m.stagger(quote, "fade", first="with", gap=60, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def agenda(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("agenda", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    variant = rec.meta["variant"] = ctx.variant("agenda", spec)
    if variant == "tiles" and len(spec["items"]) <= 5:
        return _agenda_tiles(spec, ctx, rec, c, m)
    head = c.title(spec.get("headline", i18n.t("agenda")), x=L, y=0.62, w=4.7, h=2.6, size=40, min_size=30, max_lines=3)
    lead = c.text(L, 0.62 + head.text_h + 0.35, 4.5, 2.0, spec["lead"], name="Agenda Lead", size=16, min_size=13,
                  color=c.s["text_secondary"]) if spec.get("lead") else None
    items = clamp_items(spec["items"], 2, 7, ctx, "agenda.items")
    active = spec.get("active")
    n = len(items)
    row_h = min(1.0 if n > 3 else 1.35, 5.4 / n)
    y0 = 0.95 + (5.4 - row_h * n) / 2
    big = n <= 3                                   # a short agenda reads as chapter titles, not a list
    rd = 0.78 if big else 0.62
    lit = c.s["accent"] if c.dark else c.s["brand"]
    # the chapters are one journey: a spine joins each ring to the next, lit as far as the chapter we're in
    rails = []
    for k in range(n - 1):
        ya, yb = y0 + (k + 0.5) * row_h + rd / 2 + 0.08, y0 + (k + 1.5) * row_h - rd / 2 - 0.08
        if yb - ya >= 0.12:
            on = active is None or k + 2 <= active
            path = living.Path.line((6.25, ya), (6.25, yb))
            rails.append((k, on, living.link(c, path, name=f"Agenda {k + 1} Path", color=lit if on else c.s["text_muted"],
                                             width=1.2, alpha=0.6 if on else 0.35), path))
    c.behind_content(*[ln for _, _, ln, _ in rails])
    els = []
    for i, it in enumerate(items):
        cy = y0 + i * row_h + row_h / 2
        is_active = active is not None and i + 1 == active
        dim = active is not None and not is_active
        ring = c.ring(6.25, cy, rd, name=f"Agenda {i + 1} Ring", kind="disc" if is_active else "foundational",
                      color=c.s["accent"] if is_active else c.s["brand"], thickness=0.09, role="diagram", overlap_ok=False)[0]
        num = c.text(6.25 - rd / 2, cy - 0.17, rd, 0.34, f"{i + 1}", name=f"Agenda {i + 1} Number", size=18 if big else 15,
                     font_role="headline",
                     align="ctr", anchor="ctr", color=(c.ink() if is_active else c.s["accent"]), fit=False, autofit=False,
                     container=ring.id)
        label = it if isinstance(it, str) else it["title"]
        chapter = ctx.section_count == n          # agenda items are the chapters: Morph grows each into its divider
        txt = c.text(6.9, cy - row_h / 2 + 0.08, 5.83, row_h - 0.16, label,
                     name=f"!!Chapter {i + 1}" if chapter else f"Agenda {i + 1} Item", size=32 if big else 22, min_size=16,
                     font_role="headline", anchor="ctr", max_lines=2,
                     color=c.s["text_muted"] if dim else c.s["text"])
        els.append((ring, num, txt))
    m.add(head, "fade", "after", dur=500)
    m.add(lead, "fade", "with", delay=150, dur=500)
    for i, (ring, num, txt) in enumerate(els):
        m.add(ring, "zoom_fade", "with" if i else "after", delay=i * 120, dur=450, scale_from=0.6)
        m.add(num, "fade", "with", delay=i * 120 + 100, dur=350)
        m.add(txt, "float_up", "with", delay=i * 120 + 60, dur=500)
        # the rings breathe on dark; a "you are here" agenda breathes only at the chapter we're in
        if (c.dark and active is None) or i + 1 == active:
            living.halo(c, m, ring, color=lit, pad=0.05, delay=900 + i * 120)
    for k, on, ln, path in rails:                   # each stretch draws down as the ring below it arrives
        m.add(ln, "wipe", "with", delay=(k + 1) * 120, dur=400, direction="top", level="subtle")
    for k, on, ln, path in rails:                   # and light runs the lit stretches, toward the chapter we're in
        if on and path.length() >= 0.3:
            living.packets(c, m, path, name=f"Agenda {k + 1} Light", color=lit, count=1, size=0.08,
                           delay=1500 + 400 * k, rest=2000)
    return rec


def pillars(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("pillars", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    items = clamp_items(spec["pillars"], 2, 4, ctx, "pillars.pillars")
    n = len(items)
    variant = rec.meta["variant"] = ctx.variant("pillars", spec)
    if variant == "rows":
        return _pillars_rows(spec, ctx, rec, c, m, items, kicker, head)
    look = ctx.deck.look
    cards = bool(look and look.cards and look.panel != "flat")
    gap = 0.3 if cards else 0.55
    col_w = (CW - (n - 1) * gap) / n
    top = 2.55
    frame_motion(m, kicker, head)
    # one type size per role across the pillars (a single pillar shrunk alone reads as a mistake), and on cards a
    # smaller mark so the body has room: measure every pillar first, then set them all at the sizes that fit all
    cw_ = col_w - 0.68 if cards else col_w
    mark_d, t_off = (0.9, 1.2) if cards else (1.1, 1.5)
    t_pt = min(textfit.fit(plain(p["title"]), "headline", cw_ * 72, 1.0 * 72, 28 if cards else 32, 22, 1.0, 2).pt
               for p in items)

    def _body_h(p):
        th_ = textfit.measure(plain(p["title"]), "headline", t_pt, cw_ * 72, 1.0).height_pt / 72
        ty_ = top + t_off + th_ + 0.25
        return min(3.3 - th_ - 0.25 - (0.3 if cards else 0), (6.32 - 0.3 - 0.26 if cards else 6.4) - ty_)
    b_pt = min((textfit.fit(plain(p["text"]), "body", cw_ * 72, _body_h(p) * 72, 17, 13, 1.25, step=0.5).pt
                for p in items if p.get("text")), default=17)
    for i, p in enumerate(items):
        x = L + i * (col_w + gap)
        card = None
        if cards:
            # each pillar on its own card in the look's material (glass / lifted / outline)
            card = c.panel(x, top - 0.3, col_w, 6.32 - top, name=f"Pillar {i + 1} Card")
            m.add(card, "float_up", "after" if i == 0 else "with", delay=i * 140, dur=650, offset=0.02)
            x, col_w_in = x + 0.34, col_w - 0.68
        elif i:
            rule = c.line(x - gap / 2, top, x - gap / 2, 6.25, name=f"Pillar {i} Divider", color=c.s["rule"], width=0.75)
            m.add(rule, "fade", "with", delay=i * 160, dur=400)
        cw = col_w_in if cards else col_w
        mark = None
        if p.get("icon"):
            from ..icons import find
            name = find(p["icon"], c.surface_name)
            if name:
                mark = c.icon(name, x, top, mark_d, label=p["title"], el_name=f"Pillar {i + 1} Icon")
        if mark is None:
            # concentric rings with this pillar's ring lit - one ring per pillar (Brand Hub)
            rings = c.ring(x + mark_d / 2 + 0.05, top + mark_d / 2 + 0.05, mark_d + 0.1, name=f"Pillar {i + 1} Ring",
                           kind="concentric", color=c.s["panel_line"],
                           role="diagram", overlap_ok=False)
            lit = rings[min(i, len(rings) - 1)]
            c._find(lit.id).find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr").set("val", c.s["accent"])
            lit.fill = c.s["accent"]
            mark = rings[0]
            for extra in rings[1:]:
                m.add(extra, "fade", "with", delay=i * 120 + 60, dur=500)
        if card is not None:
            mark.container = card.id

        t = c.text(x, top + t_off, cw, 1.0, p["title"], name=f"Pillar {i + 1} Title", size=t_pt, min_size=t_pt,
                   font_role="headline", max_lines=2, line_spacing=1.0, container=card.id if card else None)
        ty = top + t_off + t.text_h + 0.25
        # a two-line title pushes the body down: it ends inside the card (or above the source line) regardless
        th = min(3.3 - t.text_h - 0.25 - (0.3 if cards else 0), (6.32 - 0.3 - 0.26 if cards else 6.4) - ty)
        tx = c.text(x, ty, cw, th, p.get("text", ""),
                    name=f"Pillar {i + 1} Text", size=b_pt, min_size=b_pt, color=c.s["text_secondary"], line_spacing=1.25,
                    container=card.id if card else None) if p.get("text") else None
        m.stagger([mark, t, tx], "float_up", first="after" if i == 0 and not cards else "with", gap=120, dur=550)

    source_line(rec, spec.get("source"))
    return rec


def stat_row(spec: dict, ctx: Ctx):
    """2-4 numbers as a set: each on its own card in the look's material, one type size for every value, a lit rule
    drawn under it, the label and the source at the card's foot. A `highlight` stat gets the lit feature card and the
    Ring, as a bento's feature tile does. The cards fill the content area, so the slide never ends halfway down."""
    from .signature import feature_panel
    if ctx.variant("stat_row", spec) == "glass":
        return _stat_row_glass(spec, ctx)
    rec = ctx.deck.add("stat_row", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    stats = clamp_items(spec["stats"], 2, 4, ctx, "stat_row.stats")
    n = len(stats)
    frame_motion(m, kicker, head)
    gap, pad = 0.3, 0.36
    cw_ = (CW - gap * (n - 1)) / n
    top = max(2.0, (head.y + head.text_h + 0.5) if head is not None else 1.6)
    bottom = 6.25 if not spec.get("source") else 6.2
    lab_h = max(min(1.3, textfit.measure(plain(st["label"]), "body", 17, (cw_ - 2 * pad) * 72, 1.15).height_pt / 72)
                for st in stats)
    lit_i = next((i for i, st in enumerate(stats) if st.get("highlight")), None)
    ring_d = min(1.35, cw_ * 0.36)
    # one type size for the row: the largest at which every value fits beside the lit card's Ring. Four cards of
    # money ($15.64M) need about 36pt: a 40pt floor wrapped "M" onto a line of its own (SE QBR rebuild, 1.24.0)
    vw = cw_ - 2 * pad - (ring_d * 0.8 if lit_i is not None else 0)
    fits = [textfit.fit(plain(st["value"]), "headline", vw * 72, 1.5 * 72, spec.get("size", 84), 28, 0.9, max_lines=1)
            for st in stats]
    size = min(f.pt for f in fits)
    if not all(f.fits for f in fits):
        ctx.warnings.append(f"slide {ctx.slide_no}: a stat_row value is too long for its card even at 28pt - "
                            "shorten it ($15.6M, not $15,640,000) or use fewer stats")
    vh = max(textfit.measure(plain(st["value"]), "headline", size, vw * 72, 0.9).height_pt / 72 for st in stats) + 0.04
    notes = any(st.get("source") for st in stats)
    ch = min(bottom - top, max(2.6, pad + 0.55 + vh + 0.45 + lab_h + (0.5 if notes else 0.1) + pad))
    y0 = top + max(0.0, (bottom - top - ch) / 2)
    vy = y0 + pad + 0.55
    rule_y = vy + vh + 0.2
    made = []
    for i, st in enumerate(stats):
        x = L + i * (cw_ + gap)
        lit = i == lit_i
        card = feature_panel(c, x, y0, cw_, ch, name=f"Stat {i + 1} Card") if lit else \
            c.panel(x, y0, cw_, ch, name=f"Stat {i + 1} Card")
        ink = "FFFFFF" if lit else None
        idx = c.text(x + pad, y0 + pad, 1.2, 0.26, f"{i + 1:02d}", name=f"Stat {i + 1} Index", size=11,
                     font_role="body_semibold", color="FFFFFF" if lit else c.accent_text, spacing=1.6, fit=False,
                     autofit=False, container=card.id)
        ring = c.ring(x + cw_ - pad - ring_d / 2, y0 + pad + ring_d / 2, ring_d, name=f"Stat {i + 1} Ring",
                      color="00FFCC" if c.dark else "FFFFFF", alpha=26, role="decor")[0] if lit else None
        if ring is not None:
            ring.container = card.id
        v = c.text(x + pad, vy, vw, vh, st["value"], name=f"Stat {i + 1} Value", number=not lit, size=size, min_size=size,
                   font_role="headline", color=ink or c.s["accent"], anchor="b", max_lines=1, line_spacing=0.9,
                   autofit=False, container=card.id)
        rule = c.shape("rect", x + pad, rule_y, cw_ - 2 * pad, 0.035, name=f"Stat {i + 1} Rule", role="decor", overlap_ok=True,
                       fill_raw=fx.linear([("FFFFFF" if lit else c.s["accent"], 0, 90), (c.s["brand"], 55, 45),
                                           (c.s["brand"], 100, 0)], 0), line_raw="<a:ln><a:noFill/></a:ln>",
                       container=card.id)
        lab = c.text(x + pad, rule_y + 0.25, cw_ - 2 * pad, lab_h + 0.05, st["label"], name=f"Stat {i + 1} Label", size=17,
                     min_size=12, max_lines=4, line_spacing=1.15, color=ink or c.s["text"], container=card.id)
        note = c.text(x + pad, y0 + ch - pad - 0.26, cw_ - 2 * pad, 0.26, st["source"], name=f"Stat {i + 1} Source",
                      size=10, color="FFFFFF" if lit else c.s["text_secondary"], max_lines=1, min_size=8,
                      container=card.id) if st.get("source") else None     # satin and relief cards shade toward the foot
        made.append((card, idx, ring, v, rule, lab, note))
    # motion: the cards rise on the 250 ms beat; in each the number lands, its rule draws, the words follow
    for i, (card, idx, ring, v, rule, lab, note) in enumerate(made):
        d = 250 * i
        m.add(card, "zoom_fade" if i == lit_i else "float_up", "after" if i == 0 else "with", delay=d, dur=650,
              scale_from=0.92, level="subtle")
        m.add(ring, "wheel", "with", delay=d + 200, dur=1000)
        m.add(idx, "fade", "with", delay=d + 150, dur=400)
        m.add(v, "zoom_fade", "with", delay=d + 200, dur=700, scale_from=0.85, level="subtle")
        m.add(rule, "wipe", "with", delay=d + 450, direction="left", dur=500)
        m.add(lab, "fade", "with", delay=d + 550, dur=500, level="subtle")
        m.add(note, "fade", "with", delay=d + 650, dur=400)
    source_line(rec, spec.get("source"))
    return rec


def _rrect(x, y, w, h, r):
    from ..glyphs import Pen
    p = Pen().arc(x + r, y + r, r, 180, 270)
    p.arc(x + w - r, y + r, r, 270, 360)
    p.arc(x + w - r, y + h - r, r, 0, 90)
    p.arc(x + r, y + h - r, r, 90, 180)
    return p.close()


def _stat_row_glass(spec: dict, ctx: Ctx):
    """Numbers on glass (Glass #12, g4 G5): two to four cards of frosted glass in front of two light orbs. Each card is
    a real pane - it hides what it covers and shows the orb behind it blurred - under a tint lit from the top left and
    a rim; a smaller, sharp orb sits in front of the last card for depth. A stat with `trend` (values from the source)
    draws its sparkline in the card's foot. The highlight card is lit."""
    from ..glyphs import Pen, glyph, stroke
    from .variants import _clip_convex
    rec = ctx.deck.add("stat_row", "Title Only")
    rec.meta["variant"] = "glass"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    stats = clamp_items(spec["stats"], 2, 4, ctx, "stat_row.stats")
    n = len(stats)
    frame_motion(m, kicker, head)
    lit = c.s["accent"] if c.dark else c.s["brand"]
    gap, pad, rad = 0.4, 0.34, 0.22
    cw_ = min(3.7, (CW - gap * (n - 1)) / n)
    x0 = (L + R) / 2 - (cw_ * n + gap * (n - 1)) / 2
    top = max(2.05, (head.y + head.text_h + 0.5) if head is not None else 1.6)
    bottom = 6.2
    ch = min(4.0, bottom - top)
    y0 = top + (bottom - top - ch) / 2
    lit_i = next((i for i, st in enumerate(stats) if st.get("highlight")), None)
    vw = cw_ - 2 * pad
    fits = [textfit.fit(plain(st["value"]), "headline", vw * 72, 1.2 * 72, spec.get("size", 60), 28, 0.9, max_lines=1)
            for st in stats]
    size = min(f.pt for f in fits)
    if not all(f.fits for f in fits):
        ctx.warnings.append(f"slide {ctx.slide_no}: a stat_row value is too long for its glass card even at 28pt - "
                            "shorten it ($15.6M, not $15,640,000) or use fewer stats")
    # light behind the glass: two orbs, half hidden by the first and last cards
    orbs = [(x0 + 0.35, y0 + 0.55, 1.35), (x0 + n * cw_ + (n - 1) * gap - 0.4, y0 + ch - 0.55, 1.15)]
    orb_els = []
    for k, (ox, oy, r) in enumerate(orbs):
        orb_els.append(c.shape("ellipse", ox - r, oy - r, 2 * r, 2 * r, name=f"Light Orb {k + 1}", role="decor",
                               overlap_ok=True, fill_raw=fx.radial([(lit, 0, 70 if c.dark else 45), (lit, 55, 30 if c.dark else 18),
                                                                    (lit, 100, 0)]), line_raw="<a:ln><a:noFill/></a:ln>"))
    c.behind_content(*orb_els)
    made = []
    for i, st in enumerate(stats):
        x = x0 + i * (cw_ + gap)
        on = i == lit_i
        pen = _rrect(x, y0, cw_, ch, rad)
        ground = c.paper(pen, name=f"Stat {i + 1} Ground", role="decor", shadow_deg=None if c.dark else 90, blur=26,
                         dist=12, strength=0.8)
        parts = [ground]
        box = [(x, y0), (x + cw_, y0), (x + cw_, y0 + ch), (x, y0 + ch)]
        for k, (ox, oy, r) in enumerate(orbs):
            disc = [(ox + r * 0.8 * math.cos(2 * math.pi * j / 48), oy + r * 0.8 * math.sin(2 * math.pi * j / 48))
                    for j in range(48)]
            part = _clip_convex(disc, box)
            if len(part) >= 3:
                # the orb seen through frosted glass: a glow from the orb's own centre, fading across the pane
                bx0, by0 = min(q[0] for q in part), min(q[1] for q in part)
                bw, bh = max(q[0] for q in part) - bx0, max(q[1] for q in part) - by0
                fx_ = min(100, max(0, (ox - bx0) / bw * 100))
                fy_ = min(100, max(0, (oy - by0) / bh * 100))
                tw_ = glyph(c, Pen().poly(part), name=f"Stat {i + 1} Orb {k + 1}", color=lit, role="decor", cut=None,
                            lift=False, fill_raw=fx.radial([(lit, 0, 48 if c.dark else 30), (lit, 45, 16 if c.dark else 10),
                                                            (lit, 100, 0)], cx=fx_, cy=fy_),
                            line_raw="<a:ln><a:noFill/></a:ln>")
                tw_.fill = None
                parts.append(tw_)
        if on:
            fill = fx.linear([(lit, 0, 42 if c.dark else 30), (lit, 60, 18), (lit, 100, 10)], 45)
            line = c.line_xml(lit, 1.25, alpha=85)
        else:
            fill, line, _ = fx.glass("FFFFFF", 1.4 if c.dark else 3.2)
            line = line if c.dark else c.line_xml(c.s["brand"], 0.9, alpha=45)
        pane = glyph(c, pen, name=f"Stat {i + 1} Card", color="FFFFFF", role="panel", cut=None, lift=False,
                     fill_raw=fill, line_raw=line, effects_raw="")
        pane.fill = mix(c.bg_hex, lit, 0.25) if on else mix(c.bg_hex, "FFFFFF", 0.08 if c.dark else 0.35)
        parts.append(pane)
        # the small words sit over the orbs' light, so they take the text colours rather than accent or muted ones
        idx = c.text(x + pad, y0 + pad, 1.0, 0.26, f"{i + 1:02d}", name=f"Stat {i + 1} Index", size=11,
                     font_role="body_semibold", color=c.s["text"], spacing=1.6,
                     fit=False, autofit=False, container=pane.id)
        lab_h = min(0.9, textfit.measure(plain(st["label"]), "body_semibold", 14, vw * 72, 1.15).height_pt / 72 + 0.04)
        lab = c.text(x + pad, y0 + pad + 0.36, vw, lab_h, st["label"], name=f"Stat {i + 1} Label", size=14, min_size=11,
                     font_role="body_semibold", max_lines=3, line_spacing=1.15, container=pane.id)
        trend = [float(t) for t in st.get("trend", []) if isinstance(t, (int, float))]
        vh = textfit.measure(plain(st["value"]), "headline", size, vw * 72, 0.9).height_pt / 72 + 0.06
        vy = y0 + pad + 0.36 + lab_h + 0.2
        if len(trend) < 3:                       # no line to draw: the number takes the middle of the pane
            foot = y0 + ch - pad - (0.3 if st.get("source") else 0)
            vy = max(vy, (vy + foot) / 2 - vh / 2)
        v = c.text(x + pad, vy, vw, vh, st["value"], name=f"Stat {i + 1} Value", number=True, size=size, min_size=size,
                   font_role="headline", color=c.s["accent"], max_lines=1, line_spacing=0.9, autofit=False,
                   container=pane.id)
        spark = area = dot = ring = None
        if on and len(trend) < 3:
            rd = min(1.5, cw_ * 0.45)
            ring = c.ring(x + cw_ - pad - rd / 2 + 0.25, y0 + ch - pad - rd / 2 + 0.25, rd, name=f"Stat {i + 1} Ring",
                          color="00FFCC" if c.dark else "FFFFFF", alpha=22, role="decor")[0]
            ring.container = pane.id
        if len(trend) >= 3:
            sx0, sx1 = x + pad, x + cw_ - pad
            sy1 = y0 + ch - pad - (0.3 if st.get("source") else 0.05)
            sy0 = max(vy + vh + 0.25, sy1 - 1.0)
            lo, hi = min(trend), max(trend)
            pts = [(sx0 + (sx1 - sx0) * k / (len(trend) - 1), sy1 - (sy1 - sy0) * ((t - lo) / ((hi - lo) or 1)))
                   for k, t in enumerate(trend)]
            area = glyph(c, Pen().poly(pts + [(sx1, sy1), (sx0, sy1)]), name=f"Stat {i + 1} Trend Area", color=lit,
                         role="decor", cut=None, lift=False, fill_raw=fx.linear([(lit, 0, 34), (lit, 100, 0)], 90),
                         line_raw="<a:ln><a:noFill/></a:ln>")
            area.fill = None
            line_pen = Pen().move(pts[0])
            for q in pts[1:]:
                line_pen.line(q)
            spark = stroke(c, line_pen, name=f"Stat {i + 1} Trend", color=lit, width=2.0, role="decor")
            ex, ey = pts[-1]
            dot = c.shape("ellipse", ex - 0.07, ey - 0.07, 0.14, 0.14, name=f"Stat {i + 1} Trend Dot", role="decor",
                          overlap_ok=True, fill_raw=fx.radial([(lit, 0, None), (lit, 100, 80)]),
                          line_raw="<a:ln><a:noFill/></a:ln>")
        note = c.text(x + pad, y0 + ch - pad - 0.26, vw, 0.26, st["source"], name=f"Stat {i + 1} Source", size=10,
                      color=c.s["text_secondary"], max_lines=1, min_size=8, container=pane.id) if st.get("source") else None
        made.append((parts + ([ring] if ring is not None else []), idx, lab, v, area, spark, dot, note))
    lx, ly, lr = x0 + n * cw_ + (n - 1) * gap - 0.15, y0 + 0.2, 0.32
    front = c.shape("ellipse", lx - lr, ly - lr, 2 * lr, 2 * lr, name="Front Orb", role="decor", overlap_ok=True,
                    fill_raw=fx.radial([(lit, 0, 95), (lit, 70, 80), (lit, 100, 55)], cx=40, cy=35),
                    line_raw="<a:ln><a:noFill/></a:ln>",
                    effects_raw=fx.effects(fx.glow(lit, 8, 35)) if c.dark else fx.effects(fx.shadow("md", "002C28")))
    # motion: the light comes up, the panes rise in front of it on the beat, their numbers land and lines draw
    for k, e in enumerate(orb_els):
        m.add(e, "fade", "after" if k == 0 else "with", delay=200 * k, dur=900, level="subtle")
    for i, (parts, idx, lab, v, area, spark, dot, note) in enumerate(made):
        d = 300 + 250 * i
        for e in parts:
            m.add(e, "glide", "with", delay=d, dur=650, dy=-0.03, level="subtle")
        m.add(idx, "fade", "with", delay=d + 300, dur=300)
        m.add(lab, "fade", "with", delay=d + 350, dur=400, level="subtle")
        m.add(v, "zoom_fade", "with", delay=d + 400, dur=650, scale_from=0.85, level="subtle")
        m.add(area, "fade", "with", delay=d + 700, dur=600)
        m.add(spark, "wipe", "with", delay=d + 650, dur=700, direction="left")
        m.add(dot, "zoom_fade", "with", delay=d + 1300, dur=300, scale_from=0.3)
        m.add(note, "fade", "with", delay=d + 800, dur=400)
    m.add(front, "zoom_fade", "with", delay=400 + 250 * n, dur=600, scale_from=0.4, level="subtle")
    if not living.calm(c):
        m.add(front, "breathe", "with", delay=1200 + 250 * n, dur=5200, repeat=-1, ambient=True, scale_by=1.05,
              depth=0.3, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def comparison(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("comparison", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    left, right = spec["left"], spec["right"]
    variant = rec.meta["variant"] = ctx.variant("comparison", spec)
    if variant == "pairs" and len(left["points"]) == len(right["points"]) <= 5:
        return _comparison_pairs(spec, ctx, rec, c, m, kicker, head)
    rows = max(len(left["points"]), len(right["points"]))
    if rows > 5:
        ctx.warnings.append(f"slide {ctx.slide_no}: comparison has {rows} rows; showing 5")
        rows = 5
    col_w = 5.55
    lx, rx = L + 0.35, R - col_w
    top = 2.3
    panel = c.panel(rx - 0.35, top - 0.1, col_w + 0.35 + 0.0, 6.35 - top + 0.1, name="Right Panel", fill=c.s["panel"])
    # the old way gets the same frame, ghosted: a dashed outline with nothing inside it (fragmented, unlit)
    r_ = c.radius()
    ghost = c.shape("roundRect", L, top - 0.1, col_w + 0.35, 6.35 - top + 0.1, name="Left Panel", role="decor",
                    overlap_ok=True, adj={"adj": int(r_ / (col_w + 0.35) * 100000)}, fill_raw="<a:noFill/>",
                    line_raw=c.line_xml(c.s["rule"], 1.0, "dash", alpha=80))
    # "Today" / "With Cato" only when the comparison is the old way against Cato; any other pair (inside vs outside,
    # option A vs B) gets the tags the spec gives, or none - a default tag would put words in the slide's mouth
    cato = "cato" in plain(right["label"]).lower()
    lt = left.get("tag", i18n.t("today") if cato else "")
    rt = right.get("tag", i18n.t("with_cato") if cato else "")
    ltag = c.text(lx, top + 0.15, col_w - 0.35, 0.25, lt.upper(), name="Left Tag", size=11,
                  font_role="body_semibold", color=c.s["text_muted"], spacing=1.4, fit=False, autofit=False) if lt else None
    llab = c.text(lx, top + 0.45, col_w - 0.35, 0.55, left["label"], name="Left Label", size=24, min_size=18, font_role="headline",
                  color=c.s["text_secondary"], max_lines=1)
    rtag = c.text(rx, top + 0.15, col_w - 0.3, 0.25, rt.upper(), name="Right Tag", size=11, font_role="body_semibold",
                  color=c.s["accent"], spacing=1.4, fit=False, autofit=False, container=panel.id) if rt else None
    rlab = c.text(rx, top + 0.45, col_w - 0.3, 0.55, right["label"], name="Right Label", size=24, min_size=18,
                  font_role="headline", max_lines=1, container=panel.id)
    y0 = top + 1.3
    row_h = (6.15 - y0) / rows
    lrows, rrows = [], []
    for i in range(rows):
        y = y0 + i * row_h
        if i < len(left["points"]):
            dot = c.ring(lx + 0.08, y + 0.17, 0.16, name=f"Left {i + 1} Marker", thickness=0.2, color=c.s["text_muted"],
                         role="diagram", overlap_ok=False)[0]
            t = c.text(lx + 0.35, y, col_w - 0.7, row_h - 0.12, left["points"][i], name=f"Left {i + 1}", size=16, min_size=12,
                       color=c.s["text_secondary"], max_lines=3)
            lrows.append((dot, t))
        if i < len(right["points"]):
            dot = c.ring(rx + 0.08, y + 0.17, 0.16, name=f"Right {i + 1} Marker", kind="disc", color=c.s["accent"],
                         role="diagram", overlap_ok=False)[0]
            dot.container = panel.id
            t = c.text(rx + 0.35, y, col_w - 0.7, row_h - 0.12, right["points"][i], name=f"Right {i + 1}", size=16, min_size=12,
                       max_lines=3, container=panel.id)
            rrows.append((dot, t))
    frame_motion(m, kicker, head)
    m.add(ghost, "fade", "after", dur=450)
    m.stagger([ltag, llab], "fade", first="with", gap=100, dur=450)
    for i, (d, t) in enumerate(lrows):
        m.add(d, "fade", "with", delay=150 + i * 110, dur=350)
        m.add(t, "fade", "with", delay=150 + i * 110, dur=450)
    m.add(panel, "fade", m.step, dur=600, level="subtle")
    m.stagger([rtag, rlab], "float_up", first="with", gap=100, dur=500)
    for i, (d, t) in enumerate(rrows):
        m.add(d, "zoom_fade", "with", delay=250 + i * 130, dur=400, scale_from=0.3)
        m.add(t, "float_up", "with", delay=250 + i * 130, dur=500)
    source_line(rec, spec.get("source"))
    return rec


# scatter positions for the "fragmented" half of a before/after pair (fractions of content box)
_SCATTER = [(0.04, 0.10), (0.38, 0.02), (0.73, 0.14), (0.16, 0.55), (0.52, 0.44), (0.83, 0.62), (0.30, 0.86), (0.66, 0.92),
            (0.02, 0.88), (0.90, 0.30)]


def before_after(spec: dict, ctx: Ctx):
    """Two slides joined by Morph: scattered point products -> converged around the Cato Ring."""
    before, after = spec["before"], spec["after"]
    items = clamp_items(before["items"], 3, 10, ctx, "before_after.items")
    chip_w, chip_h = 1.95, 0.6

    # --- slide A: fragmented
    rec = ctx.deck.add("before_after:before", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {"headline": before["headline"], "kicker": before.get("kicker")})
    bx, by, bw, bh = 0.9, 2.4, 11.5 - chip_w, 3.0
    pos = [(bx + fx * bw, by + fy * bh) for fx, fy in _SCATTER[:len(items)]]
    lines = []
    for i in range(len(items)):
        for j in (i + 2, i + 3):
            if j < len(items) and (i + j) % 2 == 0 or j == i + 3 and j < len(items):
                (x1, y1), (x2, y2) = pos[i], pos[j]
                # point-to-point integrations: a tangle of straight cross-wires and loose curves bending every
                # which way - the mess is the message, so no two links agree on a shape
                a_, b_ = (x1 + chip_w / 2, y1 + chip_h / 2), (x2 + chip_w / 2, y2 + chip_h / 2)
                bend = (0.22, None, -0.3, None, 0.34, -0.18)[len(lines) % 6]
                lines.append(living.link(c, living.Path.line(a_, b_) if bend is None else living.bow(a_, b_, bend),
                                         name=f"Tangle {len(lines) + 1}", color=c.s["text_muted"], width=0.75, dash="dash",
                                         alpha=60, lit=False, role="diagram"))
    chips = []
    for i, (label, (x, y)) in enumerate(zip(items, pos)):
        chip = c.panel(x, y, chip_w, chip_h, name=f"!!Chip {i + 1}", fill=c.s["panel"] if c.surface_name != "light" else "FFFFFF",
                       line=c.s["text_muted"], radius=0.3, text_xml=c.paragraphs_xml([label], size=14, color=c.s["text_secondary"],
                                                                                   font_role="body_medium", align="ctr", line_spacing=1.0))
        chip.text, chip.size_pt, chip.color, chip.font_role = label, 14, c.s["text_secondary"], "body_medium"
        chips.append(chip)
    note = c.text(L, 6.2, 9, 0.3, before["caption"], name="Before Caption", size=14, color=c.s["text_muted"], max_lines=1) if before.get("caption") else None
    # every tool raises its own alerts: a few chips carry a Risk light that flickers out of step with the others
    # (on the converged slide they are gone - Morph lets them fade, which is the point)
    alerts = []
    for k, i in enumerate(i for i in (1, 4, 7) if i < len(chips)):
        ch = chips[i]
        fill, eff = living.dot_fill(c, c.s["risk"])
        dot = c.shape("ellipse", ch.x + ch.w - 0.13, ch.y - 0.05, 0.16, 0.16, name=f"Alert {k + 1}", role="decor",
                      overlap_ok=True, fill_raw=fill, line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=eff)
        dot.meta["decor"] = "light"
        alerts.append(dot)
    frame_motion(m, kicker, head)
    order = [3, 0, 6, 1, 8, 4, 2, 9, 5, 7]
    for k, idx in enumerate([o for o in order if o < len(chips)]):
        m.add(chips[idx], "zoom_fade", "after" if k == 0 else "with", delay=k * 90, dur=380, scale_from=0.8)
    for k, ln in enumerate(lines):
        m.add(ln, "fade", "with", delay=400 + k * 40, dur=400)
    for k, dot in enumerate(alerts):
        m.add(dot, "zoom_fade", "with", delay=900 + 220 * k, dur=300, scale_from=0.2)
        if living.alive(m):
            m.add(dot, "breathe", "with", delay=1300 + 220 * k, dur=int(1700 * living.MISMATCH[k + 1]), repeat=-1,
                  ambient=True, scale_by=1.35, depth=0.7, level="subtle")
    m.add(note, "fade", "after", dur=400)
    rec.transition = "fade"

    # --- slide B: converged
    rec2 = ctx.deck.add("before_after:after", "Title Only")
    c2, m2 = rec2.canvas, Motion(rec2, ctx)
    kicker2, head2 = headline_and_kicker(rec2, {"headline": after["headline"], "kicker": after.get("kicker")})
    # the chips stand on an ellipse tall enough for the orbit to pass inside the top and bottom ones: at 1.52in
    # the platform's orbit ran through both (1.26)
    cx, cy, d = 6.67, 4.1, 2.15
    n = len(items)
    rx_, ry_ = 4.55, 1.69
    spokes, chips2 = [], []
    for i, label in enumerate(after.get("items", items)[:n]):
        a = -math.pi / 2 + 2 * math.pi * i / n
        px, py = cx + rx_ * math.cos(a), cy + ry_ * math.sin(a)
        ex, ey = cx + (d / 2) * math.cos(a), cy + (d / 2) * math.sin(a) * 0.98
        # converged: every product now runs straight into the platform
        path = living.Path.line((ex, ey), (px - (chip_w / 2) * math.cos(a) * 0.9, py - (chip_h / 2) * math.sin(a)))
        spokes.append(living.link(c2, path, name=f"Spoke {i + 1}", color=c2.s["accent"], width=1.25))
        spokes[-1].path = path
    ring = c2.ring(cx, cy, d, name="!!Ring Hero", color=c2.s["ring"], role="diagram", overlap_ok=False)[0]
    hub = c2.text(cx - 0.62, cy - 0.32, 1.24, 0.64, after.get("center", "Cato SASE Platform"), name="Hub Label", size=13,
                  min_size=10, font_role="body_semibold", align="ctr", anchor="ctr", max_lines=3, container=ring.id,
                  line_spacing=1.0)
    for i, label in enumerate(after.get("items", items)[:n]):
        a = -math.pi / 2 + 2 * math.pi * i / n
        px, py = cx + rx_ * math.cos(a), cy + ry_ * math.sin(a)
        chip = c2.panel(px - chip_w / 2, py - chip_h / 2, chip_w, chip_h, name=f"!!Chip {i + 1}", fill=c2.s["panel"],
                        line=c2.s["brand"], radius=0.3,
                        text_xml=c2.paragraphs_xml([label], size=14, color=c2.s["text"], font_role="body_medium", align="ctr",
                                                   line_spacing=1.0))
        chip.text, chip.size_pt, chip.color, chip.font_role = label, 14, c2.s["text"], "body_medium"
        chips2.append(chip)
    cap = c2.text(L, 6.2, 9, 0.3, after["caption"], name="After Caption", size=14, color=c2.s["text_secondary"], max_lines=1) if after.get("caption") else None
    # spokes draw out from the ring once the Morph lands
    m2.add(hub, "fade", "after", dur=500, level="standard")
    for k, sp in enumerate(spokes):
        m2.add(sp, "fade", "with", delay=150 + k * 70, dur=450)
    # once converged, every product's traffic runs through the platform
    for k, sp in enumerate(spokes):
        living.packets(c2, m2, sp.path.reversed() if k % 2 == 0 else sp.path, name=f"Spoke {k + 1} Traffic",
                       delay=700 + 160 * k, speed=1.8, rest=900, t0=0.4 + 0.1 * (k % 3))
    orb = living.orbit(c2, None, cx, cy, d * 1.2, name="Platform Orbit", alpha=55, width=1.0)
    c2.behind_content(orb)
    if living.alive(m2):
        m2.add(orb, "fade", "with", delay=300, dur=800, level="subtle", ambient=True)
        m2.add(orb, "spin_slow", "with", delay=300, dur=32000, repeat=-1, ambient=True, level="subtle")
    m2.add(cap, "fade", "after", dur=450)
    rec2.transition = "morph" if m2.on("subtle") else "fade"
    rec2.transition_ms = 1900
    source_line(rec2, spec.get("source"))
    return [rec, rec2]


def timeline(spec: dict, ctx: Ctx):
    v = ctx.variant("timeline", spec)
    if v == "horizon":
        if not spec.get("span"):
            from .planet import timeline_horizon
            return timeline_horizon(spec, ctx)
        ctx.warnings.append(f"slide {ctx.slide_no}: timeline horizon has no exposure span - drawn as the axis")
        v = "axis"
    if v != "axis":
        from . import variants
        return variants.timeline(spec, ctx, v)
    rec = ctx.deck.add("timeline", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    ev = clamp_items(spec["events"], 3, 7, ctx, "timeline.events")
    n = len(ev)
    alternate = n > 4
    has_text = any(e.get("text") for e in ev)
    ly = 4.1 if alternate else (3.35 if has_text else 3.65)   # optical centre of the content area
    x0, x1 = 0.9, 12.43
    axis = living.link(c, living.Path.line((L, ly), (R, ly)), name="Timeline Axis", color=c.s["brand"], width=1.5)

    slot = (x1 - x0) / n
    w_lab = min(2.6, slot * (1.9 if alternate else 0.92))
    frame_motion(m, kicker, head)
    # in an auto build each event lands as the drawing axis reaches it (Keynote 22 #2-#4): the axis takes its time and
    # the events ride its front; in click mode the presenter brings them in one by one after a quick axis
    timed = ctx.trigger != "click"
    axis_ms = 700 + 300 * n if timed else 900
    m.add(axis, "wipe", "after", direction="left", dur=axis_ms, level="subtle")
    # time keeps moving: light runs the axis, beneath the event dots
    comet = living.packets(c, m, living.Path.line((L + 0.05, ly), (R - 0.05, ly)), name="Timeline Light", size=0.14, tail=2,
                           speed=2.2, rest=900, t0=0.18, delay=700)
    first_dot = None
    for i, e in enumerate(ev):
        x = x0 + slot * (i + 0.5)
        above = alternate and i % 2 == 0
        hl = e.get("highlight")
        dot = c.ring(x, ly, 0.26, name=f"Event {i + 1} Dot", kind="disc", color=c.s["accent"] if hl else c.s["brand"],
                     role="diagram", overlap_ok=False)[0]
        if first_dot is None:
            first_dot = dot
            for p_ in comet:
                c.place_before(p_, dot)
        glow = living.halo(c, None, dot, pad=0.07) if hl else None
        if above:
            date = c.text(x - w_lab / 2, 2.25, w_lab, 0.5, e["date"], name=f"Event {i + 1} Date", size=24, min_size=16,
                          font_role="headline", color=c.s["accent"], align="ctr", max_lines=1, anchor="b")
            title = c.text(x - w_lab / 2, 2.8, w_lab, 0.98, e["title"], name=f"Event {i + 1} Title", size=16, min_size=12,
                           font_role="body_semibold", align="ctr", anchor="b", max_lines=3)
            tick = c.line(x, 3.82, x, ly - 0.14, name=f"Event {i + 1} Tick", color=c.s["rule"], width=0.75)
            text = None
        else:
            date = c.text(x - w_lab / 2, ly + 0.32, w_lab, 0.5, e["date"], name=f"Event {i + 1} Date", size=24, min_size=16,
                          font_role="headline", color=c.s["accent"], align="ctr", max_lines=1)
            title = c.text(x - w_lab / 2, ly + 0.88, w_lab, 0.75 if e.get("text") else 1.0, e["title"], name=f"Event {i + 1} Title",
                           size=16, min_size=12, font_role="body_semibold", align="ctr", max_lines=3)
            tick = None
            text = c.text(x - w_lab / 2, ly + 1.62, w_lab, 0.8, e["text"], name=f"Event {i + 1} Text", size=12, min_size=10,
                          color=c.s["text_secondary"], align="ctr", max_lines=3) if e.get("text") and not alternate else None
        if timed:
            at = int(axis_ms * (x - L) / (R - L)) - 60     # the moment the axis front passes the dot
            m.add(dot, "zoom_fade", "with", delay=at, dur=350, scale_from=0.2, level="subtle")
        else:
            at = 0
            m.add(dot, "zoom_fade", m.step if i else "after", dur=350, scale_from=0.2, level="subtle")
        living.animate_halo(m, glow, delay=at + 250, period=2600)
        m.add(tick, "wipe", "with", delay=at, direction="bottom" if above else "top", dur=250)
        m.add(date, "fade", "with", delay=at + 120, dur=400, level="subtle")
        m.add(title, "float_up", "with", delay=at + 180, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=at + 260, dur=400)
    span = spec.get("span")
    if span:
        # an interval on the axis (the exposure window between an alert and the protective change):
        # a Risk band over the axis between two events, its label above, landing on its own click
        a, b = int(span.get("from", 1)) - 1, int(span.get("to", n)) - 1
        xa, xb = x0 + slot * (a + 0.5), x0 + slot * (b + 0.5)
        tone = c.s["risk"] if span.get("tone", "risk") == "risk" else c.s["accent"]
        by = ly - 0.62 if not alternate else 1.98
        band = c.shape("roundRect", xa, by, xb - xa, 0.16, name="Span Band", role="diagram", adj={"adj": 50000},
                       fill_raw=fx.linear([(tone, 0, 85), (tone, 100, 35)], 0),
                       line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=fx.effects(fx.glow(tone, 6, 28)) if c.dark else None)
        band.fill = tone
        # each end drops a dashed leg to its event's dot - unless that event's year and title stand above the
        # axis (alternating layout), where a leg would cut through them; the band's end then sits over the year
        ends = [c.line(x_, by + 0.16, x_, ly - 0.16, name=f"Span End {k + 1}", color=tone, width=1.0, dash="sysDash", role="diagram")
                for k, (i_, x_) in enumerate(((a, xa), (b, xb))) if not (alternate and i_ % 2 == 0)]
        lab = c.text(xa, by - 0.5, xb - xa, 0.42, span["label"], name="Span Label", size=17, min_size=13,
                     font_role="body_semibold", align="ctr", anchor="b", max_lines=1) if span.get("label") else None
        m.add(band, "wipe", m.step, direction="left", dur=900, level="subtle")
        m.stagger(ends, "fade", first="with", gap=600, dur=300)
        m.add(lab, "fade", "with", delay=300, dur=500, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def roadmap(spec: dict, ctx: Ctx):
    v = ctx.variant("roadmap", spec)
    if v == "perspective" and not spec.get("milestones"):
        from . import variants
        return variants.roadmap_perspective(spec, ctx)
    if v == "gauge" and not spec.get("milestones"):
        from . import variants
        return variants.roadmap_gauge(spec, ctx)
    if spec.get("milestones") or v == "racetrack":
        from . import variants             # many milestones: the racetrack, pressed in as a groove when asked
        return variants.racetrack(spec, ctx, groove=v == "groove")
    if v != "track":
        from . import variants
        return variants.roadmap(spec, ctx, v)
    rec = ctx.deck.add("roadmap", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    ph = clamp_items(spec["phases"], 2, 4, ctx, "roadmap.phases")
    n = len(ph)
    gap = 0.3
    col_w = (CW - (n - 1) * gap) / n
    top = 2.3
    current = spec.get("current")
    track = living.link(c, living.Path.line((L, top + 0.24), (R, top + 0.24)), name="Roadmap Track", color=c.s["brand"],
                        width=1.5, tail="triangle")
    frame_motion(m, kicker, head)
    m.add(track, "wipe", "after", direction="left", dur=800)
    # progress never stops: light runs the track towards the arrow, under the phase pills
    lights = living.packets(c, m, living.Path.line((L + 0.05, top + 0.24), (R - 0.2, top + 0.24)), name="Roadmap Light",
                            size=0.13, tail=2, speed=2.4, rest=1100, t0=0.12, delay=600)
    for i, p in enumerate(ph):
        x = L + i * (col_w + gap)
        is_cur = current is not None and current == i + 1
        bg = c.panel(x, top + 0.75, col_w, 6.3 - top - 0.75, name=f"Phase {i + 1} Panel",
                     fill=c.s["panel"], alpha=100 if is_cur else 55) if is_cur or spec.get("panels", True) else None
        frame = None
        if is_cur and bg is not None:
            # the phase we are in is the lit one: an edge of light round its card, so the eye lands there first
            # (its glass alone read duller than the tinted cards of the phases still to come)
            r_ = c.radius(None)
            frame = c.shape("roundRect" if r_ else "rect", bg.x, bg.y, bg.w, bg.h, name=f"Phase {i + 1} Frame", role="decor",
                            overlap_ok=True, container=bg.id, fill_raw="<a:noFill/>",
                            adj={"adj": int(min(50000, r_ / max(0.01, min(bg.w, bg.h)) * 100000))} if r_ else None,
                            line_raw=c.line_xml(c.s["accent"] if c.dark else c.s["brand"], 1.25, alpha=85),
                            effects_raw=fx.effects(fx.glow(c.s["accent"], 6 * living.strength(c), 26)) if c.dark else "")
        pill_w = min(col_w, 2.4)
        risk = p.get("tone") == "risk"
        # on white the accent and the brand are the same Cato Green, so the phases that are not current go pale
        later = c.s["brand"] if c.dark or current is None else c.s["panel"]
        pill_fill = c.s["risk"] if risk else (c.s["accent"] if is_cur else later)
        pill_ink = c.ink(pill_fill) if (is_cur or risk) else ("FFFFFF" if later == c.s["brand"] else c.s["text"])
        pill = c.panel(x, top, pill_w, 0.48, name=f"Phase {i + 1} Pill", fill=pill_fill,
                       radius=0.24, text_xml=c.paragraphs_xml([p["label"]], size=13, color=pill_ink,
                                                              font_role="body_semibold", align="ctr", line_spacing=1.0))
        pill.text, pill.size_pt, pill.color, pill.font_role = p["label"], 13, pill_ink, "body_semibold"
        if i == 0:
            for p_ in lights:
                c.place_before(p_, bg or pill)
        when = c.text(x + 0.25, top + 0.95, col_w - 0.5, 0.3, p.get("timeframe", ""), name=f"Phase {i + 1} When", size=12,
                      font_role="body_semibold", color=c.s["accent"], max_lines=1, container=bg.id if bg else None) if p.get("timeframe") else None
        ttl = c.text(x + 0.25, top + 1.3, col_w - 0.5, 0.8, p.get("title", ""), name=f"Phase {i + 1} Title", size=22, min_size=15,
                     font_role="headline", max_lines=2, container=bg.id if bg else None) if p.get("title") else None
        y_items = top + (2.15 if p.get("title") else 1.4)
        quote = qtext = None
        y_end = 6.15
        if p.get("quote"):
            # what the step looks like in the wild: an inset at the foot of the panel, rule on its left
            qw = col_w - 0.5
            qh = min(1.6, textfit.measure(plain(p["quote"]), "body", 12, (qw - 0.3) * 72, 1.2).height_pt / 72 + 0.3)
            qy = 6.15 - qh
            quote = c.shape("roundRect", x + 0.25, qy, qw, qh, name=f"Phase {i + 1} Quote", role="panel",
                            adj={"adj": int(0.06 / min(qw, qh) * 100000)},
                            container=bg.id if bg else None,
                            fill_raw=fx.linear([("000000", 0, 55), ("000000", 100, 40)], 90) if c.dark else
                            fx.linear([("128461", 0, 6), ("128461", 100, 10)], 90),   # a whisper of Cato Green, on palette
                            line_raw=c.line_xml(c.s["risk"] if risk else c.s["brand"], 0.75, alpha=60), effects_raw="")
            quote.fill = "050505" if c.dark else "EEF4F1"
            qtext = c.text(x + 0.4, qy + 0.14, qw - 0.3, qh - 0.24, p["quote"], name=f"Phase {i + 1} Quote Text", size=12,
                           min_size=10.5, color=c.s["text"], line_spacing=1.2, container=quote.id)
            y_end = qy - 0.15
        items = c.text(x + 0.25, y_items, col_w - 0.5, y_end - y_items, p.get("items", []), name=f"Phase {i + 1} Items",
                       size=16, min_size=11, color=c.s["text_secondary"], bullet="–" if len(p.get("items", [])) > 1 else None,
                       space_after_pt=6, line_spacing=1.15, container=bg.id if bg else None) if p.get("items") else None
        trig = m.step if i else "after"
        m.add(pill, "zoom_fade", trig, dur=400, scale_from=0.7, level="subtle")
        m.add(bg, "fade", "with", delay=100, dur=500)
        m.add(frame, "fade", "with", delay=250, dur=600)
        m.stagger([when, ttl, items], "float_up", first="with", gap=100, dur=500, level="subtle")
        m.stagger([quote, qtext], "fade", first="with", gap=80, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def case_study(spec: dict, ctx: Ctx):
    """A customer story read as a journey: the challenge and the approach on quiet cards, joined by lit links whose
    light runs into the outcome - the one lit card, where the results are the hero."""
    from .signature import feature_panel
    rec = ctx.deck.add("case_study", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kk = spec.get("kicker") or " · ".join(x for x in (spec.get("customer"), spec.get("industry")) if x)
    kicker, head = headline_and_kicker(rec, {**spec, "kicker": kk})
    frame_motion(m, kicker, head)
    top = max(2.1, (head.y + head.text_h + 0.5) if head is not None else 1.7)
    bottom = 6.25 if not spec.get("source") else 6.2
    gap, pad = 0.55, 0.32
    w3 = (CW - 2 * gap) / 3
    outs = clamp_items(spec.get("outcomes", []), 1, 3, ctx, "case_study.outcomes")
    body_h = max(textfit.measure(plain(t or ""), "body", 17, (w3 - 2 * pad) * 72, 1.25).height_pt / 72
                 for t in (spec.get("challenge"), spec.get("solution")))
    ch = min(bottom - top, max(2.8, pad + 0.5 + body_h + pad, pad + 0.55 + 1.45 * max(1, len(outs)) + pad))
    y0 = top + max(0.0, (bottom - top - ch) / 2)
    cards = []
    for i, (label, body) in enumerate((("challenge", spec.get("challenge", "")), ("approach", spec.get("solution", "")))):
        x = L + i * (w3 + gap)
        card = c.panel(x, y0, w3, ch, name=f"{label.title()} Card")
        tag = c.text(x + pad, y0 + pad, w3 - 2 * pad, 0.26, f"{i + 1:02d}  ·  {i18n.t(label).upper()}", name=f"{label.title()} Tag",
                     size=11, font_role="body_semibold", color=c.s["text_secondary"], spacing=1.4, fit=False, autofit=False,
                     container=card.id)
        txt = c.text(x + pad, y0 + pad + 0.5, w3 - 2 * pad, ch - 2 * pad - 0.5, body, name=f"{label.title()} Text", size=17,
                     min_size=12, color=c.s["text_secondary"], line_spacing=1.25, container=card.id)
        cards.append((card, tag, txt))
    x = L + 2 * (w3 + gap)
    panel = feature_panel(c, x, y0, w3, ch, name="Outcome Panel")
    tag = c.text(x + pad, y0 + pad, w3 - 2 * pad, 0.26, f"03  ·  {i18n.t('outcome').upper()}", name="Outcome Tag", size=11,
                 font_role="body_semibold", color="FFFFFF", spacing=1.4, fit=False, autofit=False, container=panel.id)
    room = ch - 2 * pad - 0.55
    step = room / max(1, len(outs))
    vsize = min(textfit.fit(plain(o["value"]), "headline", (w3 - 2 * pad) * 72, min(0.95, step * 0.55) * 72, 54, 26, 0.9,
                            max_lines=1).pt for o in outs) if outs else 40
    results = []
    y = y0 + pad + 0.55
    for i, o in enumerate(outs):
        vh = textfit.measure(plain(o["value"]), "headline", vsize, (w3 - 2 * pad) * 72, 1.0).height_pt / 72 + 0.04
        v = c.text(x + pad, y, w3 - 2 * pad, vh, o["value"], name=f"Outcome {i + 1} Value", size=vsize, min_size=vsize,
                   font_role="headline", color="FFFFFF", max_lines=1, container=panel.id, autofit=False, line_spacing=1.0)
        lab = c.text(x + pad, y + vh + 0.04, w3 - 2 * pad, max(0.3, step - vh - 0.14), o["label"], name=f"Outcome {i + 1} Label",
                     size=14, min_size=11, max_lines=2, color="FFFFFF", container=panel.id)
        results.append((v, lab))
        y += step
    # the story's links: challenge -> approach -> outcome, light running toward the result
    mid = y0 + ch / 2
    links = []
    for i in range(2):
        x0 = L + i * (w3 + gap) + w3 + 0.06
        path = living.Path.line((x0, mid), (x0 + gap - 0.12, mid))
        links.append((path, living.link(c, path, name=f"Story Link {i + 1}", width=1.6, tail="triangle")))
    for i, (card, tag_, txt) in enumerate(cards):
        d = 250 * i
        m.add(card, "float_up", "after" if i == 0 else "with", delay=d, dur=600, level="subtle")
        m.add(tag_, "fade", "with", delay=d + 150, dur=400)
        m.add(txt, "fade", "with", delay=d + 250, dur=500, level="subtle")
    for i, (path, link) in enumerate(links):
        m.add(link, "wipe", "with", delay=350 + 250 * i, dur=400, direction="left", level="subtle")
    m.add(panel, "zoom_fade", m.step if ctx.trigger == "click" else "with", delay=0 if ctx.trigger == "click" else 750,
          dur=650, scale_from=0.92, level="subtle")
    m.add(tag, "fade", "with", delay=150, dur=400)
    for i, (v, lab) in enumerate(results):
        m.add(v, "zoom_fade", "with", delay=250 + i * 220, dur=600, scale_from=0.8, level="subtle")
        m.add(lab, "fade", "with", delay=380 + i * 220, dur=450, level="subtle")
    for i, (path, link) in enumerate(links):
        living.packets(c, m, path, name=f"Story Light {i + 1}", size=0.11, speed=0.8, rest=1400, delay=1600 + 300 * i, t0=0.3)
    source_line(rec, spec.get("source"))
    return rec


def cta(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("cta", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    steps = clamp_items(spec["steps"], 1, 4, ctx, "cta.steps")
    n = len(steps)
    variant = rec.meta["variant"] = ctx.variant("cta", spec)
    if variant == "climb":
        if spec.get("ask"):
            from .climb import cta_climb
            return cta_climb(spec, ctx, rec, c, m, steps, kicker, head)
        ctx.warnings.append(f"slide {ctx.slide_no}: cta climb leads to an `ask` - drawn as columns")
        variant = rec.meta["variant"] = "columns"
    if variant == "rows":
        return _cta_rows(spec, ctx, rec, c, m, steps, kicker, head)
    gap = 0.45
    col_w = (CW - (n - 1) * gap) / n
    top = 2.55
    frame_motion(m, kicker, head)
    for i, s in enumerate(steps):
        x = L + i * (col_w + gap)
        ring = c.ring(x + 0.36, top + 0.36, 0.72, name=f"Step {i + 1} Ring", color=c.s["brand"], thickness=0.1, role="diagram",
                      overlap_ok=False)[0]
        num = c.text(x, top + 0.17, 0.72, 0.38, str(i + 1), name=f"Step {i + 1} Number", size=17, font_role="headline",
                     color=c.s["accent"], align="ctr", anchor="ctr", fit=False, autofit=False, container=ring.id)
        if i < n - 1:
            ln = c.line(x + 0.9, top + 0.36, x + col_w + gap - 0.2, top + 0.36, name=f"Step {i + 1} Link", color=c.s["rule"],
                        width=1, dash="dash")
            m.add(ln, "wipe", "with", delay=i * 200 + 250, direction="left", dur=400)
        t = c.text(x, top + 1.05, col_w - 0.2, 1.0, s["title"], name=f"Step {i + 1} Title", size=23, min_size=16,
                   font_role="headline", max_lines=3)
        meta = " · ".join(v for v in (s.get("owner"), s.get("when")) if v)
        mt = c.text(x, top + 1.1 + t.text_h + 0.15, col_w - 0.2, 0.6, meta, name=f"Step {i + 1} Owner", size=14, min_size=12,
                    font_role="body_semibold", color=c.s["accent"], max_lines=2) if meta else None
        ty = top + 1.1 + t.text_h + (0.15 + mt.text_h + 0.15 if meta else 0.2)
        # with an ask the step text must end above the lit bar (5.62in), so it fits to that height
        tx_h = max(0.5, min(1.4, 5.62 - 0.16 - ty)) if spec.get("ask") else 1.4
        tx = c.text(x, ty, col_w - 0.2, tx_h, s["text"], name=f"Step {i + 1} Text",
                    size=15, min_size=11, color=c.s["text_secondary"]) if s.get("text") else None
        m.add(ring, "zoom_fade", "after" if i == 0 else "with", delay=i * 200, dur=450, scale_from=0.6, level="subtle")
        m.add(num, "fade", "with", delay=i * 200 + 120, dur=350, level="subtle")
        m.stagger([t, mt, tx], "float_up", first="with", gap=90, dur=500, level="subtle")
    if spec.get("ask"):
        ask_w = min(CW, textfit.width_pt(plain(spec["ask"]), "body_semibold", 16) / 72 + 0.9)
        ask = c.panel(L, 5.62, ask_w, 0.62, name="Ask", fill=c.s["accent"], radius=0.31,
                      text_xml=c.paragraphs_xml([spec["ask"]], size=16, color=c.ink(), font_role="body_semibold", align="ctr",
                                                line_spacing=1.0))
        ask.text, ask.size_pt, ask.color, ask.font_role = plain(spec["ask"]), 16, c.ink(), "body_semibold"
        m.add(ask, "float_up", "after", dur=600, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ alternate layouts (references/variety.md)
def _agenda_tiles(spec, ctx, rec, c, m):
    """The chapters as a row of tiles under a full-width headline: a large number, the chapter's name, the active
    one lit. Item names keep their '!!Chapter' names, so Morph still grows each into its divider."""
    head = c.title(spec.get("headline", i18n.t("agenda")), x=L, y=0.62, w=CW, h=1.25, size=40, min_size=30, max_lines=2)
    lead = c.text(L, 0.62 + head.text_h + 0.25, 9.0, 0.8, spec["lead"], name="Agenda Lead", size=16, min_size=13,
                  color=c.s["text_secondary"], max_lines=2) if spec.get("lead") else None
    items = spec["items"]
    n, active = len(items), spec.get("active")
    gap = 0.25
    tw = (CW - (n - 1) * gap) / n
    top, th = 2.75, 3.3
    chapter = ctx.section_count == n
    els = []
    for i, it in enumerate(items):
        x = L + i * (tw + gap)
        is_active = active is not None and i + 1 == active
        dim = active is not None and not is_active
        # the chapter we are in is the one lit tile (the feature material), the others wait quietly
        from .signature import feature_panel
        tile = feature_panel(c, x, top, tw, th, name=f"Agenda {i + 1} Tile", radius=0.16) if is_active else \
            c.panel(x, top, tw, th, name=f"Agenda {i + 1} Tile", radius=0.16)
        num = c.text(x + 0.3, top + 0.25, tw - 0.6, 1.0, f"{i + 1:02d}", name=f"Agenda {i + 1} Number", number=not is_active,
                     size=54, min_size=40, font_role="headline_light",
                     color="FFFFFF" if is_active else (c.s["text_muted"] if dim else c.s["accent"]), max_lines=1,
                     autofit=False, container=tile.id)
        bar = c.shape("rect", x + 0.3, top + 1.4, 0.5, 0.05, name=f"Agenda {i + 1} Rule", role="decor", overlap_ok=True,
                      fill="FFFFFF" if is_active else (c.s["accent"] if active is None else c.s["text_muted"]))
        label = it if isinstance(it, str) else it["title"]
        txt = c.text(x + 0.3, top + 1.65, tw - 0.6, th - 1.9, label,
                     name=f"!!Chapter {i + 1}" if chapter else f"Agenda {i + 1} Item", size=24 if n <= 4 else 20, min_size=15,
                     font_role="headline", max_lines=4, line_spacing=1.05, container=tile.id,
                     color="FFFFFF" if is_active else (c.s["text_muted"] if dim else c.s["text"]))
        els.append((tile, num, bar, txt))
    m.add(head, "fade", "after", dur=500)
    m.add(lead, "fade", "with", delay=150, dur=500)
    for i, (tile, num, bar, txt) in enumerate(els):
        lit = active is not None and i + 1 == active
        m.add(tile, "zoom_fade" if lit else "float_up", "with" if i else "after", delay=i * 130, dur=550, offset=0.02,
              scale_from=0.92)
        m.add(num, "fade", "with", delay=i * 130 + 150, dur=400)
        m.add(bar, "wipe", "with", direction="left", delay=i * 130 + 250, dur=350)
        m.add(txt, "fade", "with", delay=i * 130 + 200, dur=450)
    return rec


def _pillars_rows(spec, ctx, rec, c, m, items, kicker, head):
    """The pillars as rows across the slide: the mark, the pillar's name and what it means side by side - for
    pillars that carry a sentence each, read top to bottom."""
    n = len(items)
    top, bottom = 2.35, 6.3
    pitch = (bottom - top) / n
    t_pt = min(textfit.fit(plain(p["title"]), "headline", 3.4 * 72, (pitch - 0.2) * 72, 30, 20, 1.0, 2).pt for p in items)
    b_pt = min((textfit.fit(plain(p["text"]), "body", 7.0 * 72, (pitch - 0.25) * 72, 18, 13, 1.25, step=0.5).pt
                for p in items if p.get("text")), default=18)
    frame_motion(m, kicker, head)
    for i, p in enumerate(items):
        y = top + i * pitch
        mark_d = min(0.9, pitch - 0.3)
        mark = None
        if p.get("icon"):
            from ..icons import find
            nm = find(p["icon"], c.surface_name)
            if nm:
                mark = c.icon(nm, L, y + (pitch - mark_d) / 2, mark_d, label=p["title"], el_name=f"Pillar {i + 1} Icon")
        if mark is None:
            rings = c.ring(L + mark_d / 2, y + pitch / 2, mark_d, name=f"Pillar {i + 1} Ring", kind="concentric",
                           color=c.s["panel_line"], role="diagram", overlap_ok=False)
            lit = rings[min(i, len(rings) - 1)]
            c._find(lit.id).find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr").set("val", c.s["accent"])
            lit.fill = c.s["accent"]
            mark = rings[0]
            for extra in rings[1:]:
                m.add(extra, "fade", "with", delay=i * 140 + 60, dur=500)
            # a point of light circles the lit ring: the mark is alive, and the ring it rides (outer, middle, inner)
            # tells the pillars apart
            r = lit.w / 2 - tokens()["ring"]["concentric"]["thickness_ratio"] * mark_d / 2
            living.packets(c, m, living.circle(L + mark_d / 2, y + pitch / 2, r, start_deg=-90 + 120 * i),
                           name=f"Pillar {i + 1} Light", color=c.s["accent"] if c.dark else c.s["brand"], size=0.07,
                           tail=3, speed=1.2, loop=True, delay=900 + 300 * i)
        t = c.text(L + mark_d + 0.4, y + 0.1, 3.4, pitch - 0.2, p["title"], name=f"Pillar {i + 1} Title", size=t_pt,
                   min_size=t_pt, font_role="headline", anchor="ctr", max_lines=2, line_spacing=1.0)
        tx = c.text(L + mark_d + 4.1, y + 0.12, R - (L + mark_d + 4.1), pitch - 0.24, p["text"], name=f"Pillar {i + 1} Text",
                    size=b_pt, min_size=b_pt, color=c.s["text_secondary"], anchor="ctr", line_spacing=1.25) \
            if p.get("text") else None
        rule = c.line(L, y + pitch, R, y + pitch, name=f"Pillar {i + 1} Rule", color=c.s["rule"], width=0.75) \
            if i < n - 1 else None
        m.stagger([mark, t, tx], "float_up", first="after" if i == 0 else "with", gap=110, dur=520)
        m.add(rule, "wipe", "with", direction="left", delay=200, dur=500)
    source_line(rec, spec.get("source"))
    return rec


def _comparison_pairs(spec, ctx, rec, c, m, kicker, head):
    """Point for point: each thing on the left faces its answer on the right across a lit arrow, the right
    column on the look's panel - for a comparison whose rows correspond."""
    left, right = spec["left"], spec["right"]
    rows = len(left["points"])
    lw, rx = 5.0, 7.3
    rw = R - rx - 0.2
    top = 2.25
    panel = c.panel(rx - 0.25, top - 0.1, R + 0.15 - (rx - 0.25), 6.35 - top + 0.1, name="Right Panel", fill=c.s["panel"])
    llab = c.text(L, top + 0.1, lw, 0.5, left["label"], name="Left Label", size=22, min_size=16, font_role="headline",
                  color=c.s["text_secondary"], max_lines=1)
    rlab = c.text(rx, top + 0.1, rw, 0.5, right["label"], name="Right Label", size=22, min_size=16, font_role="headline",
                  max_lines=1, container=panel.id)
    y0 = top + 0.95
    pitch = (6.2 - y0) / rows
    pt = min(min(textfit.fit(plain(a), "body", lw * 72, (pitch - 0.12) * 72, 17, 12, 1.15, step=0.5).pt,
                 textfit.fit(plain(b), "body_semibold", rw * 72, (pitch - 0.12) * 72, 17, 12, 1.15, step=0.5).pt)
             for a, b in zip(left["points"], right["points"]))
    frame_motion(m, kicker, head)
    m.add(llab, "fade", "after", dur=450)
    m.add(panel, "fade", "with", delay=150, dur=600, level="subtle")
    m.add(rlab, "fade", "with", delay=250, dur=450)
    for i, (a, b) in enumerate(zip(left["points"], right["points"])):
        cy = y0 + i * pitch + pitch / 2
        lt = c.text(L, cy - pitch / 2 + 0.06, lw, pitch - 0.12, a, name=f"Left {i + 1}", size=pt, min_size=pt,
                    color=c.s["text_secondary"], anchor="ctr", line_spacing=1.15)
        arrow = living.link(c, living.Path.line((L + lw + 0.2, cy), (rx - 0.45, cy)), name=f"Pair {i + 1} Arrow",
                            color=c.s["accent"], width=1.4, tail="triangle")
        rt = c.text(rx, cy - pitch / 2 + 0.06, rw, pitch - 0.12, b, name=f"Right {i + 1}", size=pt, min_size=pt,
                    font_role="body_semibold", anchor="ctr", line_spacing=1.15, container=panel.id)
        trig = m.step if (ctx.trigger == "click" and i) else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 160
        m.add(lt, "fade", trig, delay=dl, dur=400)
        m.add(arrow, "wipe", "with", direction="left", delay=dl + 200, dur=400)
        m.add(rt, "float_up", "with", delay=dl + 420, dur=450)
    source_line(rec, spec.get("source"))
    return rec


def _cta_rows(spec, ctx, rec, c, m, steps, kicker, head):
    """The next steps as rows: number, what happens, then who and when in their own column - a plan you can read
    across, with the ask lit beneath it."""
    n = len(steps)
    top = 2.35
    bottom = 5.35 if spec.get("ask") else 6.3
    pitch = (bottom - top) / n
    frame_motion(m, kicker, head)
    lit = c.s["accent"] if c.dark else c.s["brand"]
    d = min(0.62, pitch - 0.25)
    # the plan leads somewhere: a lit spine joins each ring to the next and runs on into the ask, light travelling
    # down it toward the decision
    spine = [(top + k * pitch + pitch / 2 + d / 2 + 0.08, top + (k + 1) * pitch + pitch / 2 - d / 2 - 0.08)
             for k in range(n - 1)]
    if spec.get("ask"):
        spine.append((top + (n - 0.5) * pitch + d / 2 + 0.08, 5.62 - 0.03))
    rails = []
    for k, (y0, y1) in enumerate(spine):
        if y1 - y0 >= 0.12:
            path = living.Path.line((L + d / 2, y0), (L + d / 2, y1))
            rails.append((k, living.link(c, path, name=f"Step {k + 1} Path", color=lit, width=1.2, alpha=0.6), path))
    c.behind_content(*[ln for _, ln, _ in rails])
    for i, s_ in enumerate(steps):
        y = top + i * pitch
        cy = y + pitch / 2
        ring = c.ring(L + d / 2, cy, d, name=f"Step {i + 1} Ring", color=c.s["brand"], thickness=0.1, role="diagram",
                      overlap_ok=False)[0]
        num = c.text(L, cy - 0.17, d, 0.34, str(i + 1), name=f"Step {i + 1} Number", size=16, font_role="headline",
                     color=c.s["accent"], align="ctr", anchor="ctr", fit=False, autofit=False, container=ring.id)
        tx0 = L + d + 0.4
        has_text = bool(s_.get("text"))
        t = c.text(tx0, y + 0.08, 6.6, (pitch - 0.16) * (0.55 if has_text else 1), s_["title"], name=f"Step {i + 1} Title",
                   size=22, min_size=15, font_role="headline", anchor="b" if has_text else "ctr", max_lines=2)
        tx = c.text(tx0, y + 0.08 + (pitch - 0.16) * 0.55 + 0.05, 6.6, (pitch - 0.16) * 0.45 - 0.05, s_["text"],
                    name=f"Step {i + 1} Text", size=14, min_size=11, color=c.s["text_secondary"], max_lines=2) if has_text else None
        meta = " · ".join(v for v in (s_.get("owner"), s_.get("when")) if v)
        mt = c.text(tx0 + 6.9, y + 0.08, R - (tx0 + 6.9), pitch - 0.16, meta, name=f"Step {i + 1} Owner", size=15, min_size=12,
                    font_role="body_semibold", color=c.accent_text, anchor="ctr", align="r", max_lines=2) if meta else None
        # the rule starts at the words: the ring column is the spine's
        rule = c.line(tx0 - 0.15, y + pitch, R, y + pitch, name=f"Step {i + 1} Rule", color=c.s["rule"],
                      width=0.75) if i < n - 1 else None
        m.add(ring, "zoom_fade", "after" if i == 0 else "with", delay=i * 200, dur=450, scale_from=0.6, level="subtle")
        m.add(num, "fade", "with", delay=i * 200 + 120, dur=350, level="subtle")
        m.stagger([t, tx, mt], "float_up", first="with", gap=90, dur=500, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=i * 200 + 200, dur=450)
        if c.dark:                                   # the stations on the spine breathe, like the team's rings
            living.halo(c, m, ring, color=lit, pad=0.05, delay=900 + i * 200)
    if spec.get("ask"):
        ask_w = min(CW, textfit.width_pt(plain(spec["ask"]), "body_semibold", 16) / 72 + 0.9)
        ask = c.panel(L, 5.62, ask_w, 0.62, name="Ask", fill=c.s["accent"], radius=0.31,
                      text_xml=c.paragraphs_xml([spec["ask"]], size=16, color=c.ink(), font_role="body_semibold", align="ctr",
                                                line_spacing=1.0))
        ask.text, ask.size_pt, ask.color, ask.font_role = plain(spec["ask"]), 16, c.ink(), "body_semibold"
    for k, ln, path in rails:                       # each stretch draws in as the step below it arrives
        if k < n - 1:
            m.add(ln, "wipe", "with", delay=(k + 1) * 200, dur=400, direction="top", level="subtle")
    if spec.get("ask"):
        m.add(ask, "float_up", "after", dur=600, level="subtle")
        for k, ln, path in rails:                   # the last stretch runs into the ask, and arrives with it
            if k == n - 1:
                m.add(ln, "wipe", "with", delay=150, dur=450, direction="top", level="subtle")
    for k, ln, path in rails:
        if spine[k][1] - spine[k][0] >= 0.3:        # light runs only a stretch long enough to read as moving
            living.packets(c, m, path, name=f"Step {k + 1} Light", color=lit, count=1, size=0.08,
                           delay=1800 + 450 * k, rest=2000)
    source_line(rec, spec.get("source"))
    return rec
