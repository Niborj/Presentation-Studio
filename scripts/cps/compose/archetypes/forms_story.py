"""Plug-in forms for the slides that carry the story (1.26): the summary, the agenda, the customer's words, the ask.

exec_summary  spine    claims set right-aligned up to a lit spine, a numbered Ring per point on it, the proof to its right
              lead     the first point is the conclusion on one lit plate; the others are cards beneath it
agenda        arc      the chapters along the rim of one very large Ring that bleeds off the left edge
              spine    a centred agenda: numbered Rings down a lit line, the chapters alternating left and right of it
quote         card     the words on one large card in the look's material, the byline on a lit bar along its foot
              pull     the words set very large behind a tall lit bar, who said them in a column at the right
cta           runway   the steps as lit markers along one path that runs into the ask, a lit plate at its end

Every form is dealt only where it holds the content (`fits`), and each plan function is shared by `fits` and the
drawing, so the two cannot disagree (`python -m cps.formcheck exec_summary agenda quote cta`).
"""
from __future__ import annotations

import math

from ...core import tokens
from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import BOTTOM, CW, L, R, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line
from .forms_data import NOLINE, _h, _hairline, _one_line

TOP = 2.3                           # content starts here under a headline of up to two lines
FLOOR = 6.3                         # and ends here (the source line is below)
MID_X = 13.333 / 2


# ================================================================== shared pieces
def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _lines(text, role: str, pt: float, w: float, ls: float = 1.15) -> int:
    return len(textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).lines)


def _fl(pt: float, ls: float = 1.0) -> float:
    """The height of a text's first line: two texts whose first lines share a centre read as one row."""
    return textfit.first_line_pt(pt, ls) / 72


def _head_end(spec: dict) -> float:
    """Where the headline ends at the latest, measured as headline_and_kicker sets it (a chapter eyebrow can add the
    kicker's line, so `fits` always allows for one)."""
    hl = plain(str(spec.get("headline") or ""))
    if not hl:
        return 0.86
    t = tokens()["typography"]
    f = textfit.fit(hl, "headline", 11.0 * 72, 1.2 * 72, t["scale_pt"]["h1"], 26, t["line_spacing"]["headline"], max_lines=2)
    return 0.86 + f.height_pt / 72


def _fade(c, x: float, y: float, w: float, h: float, color: str, a0: float, a1: float, *, name: str, down: bool = False):
    """A thin bar of light that runs from one strength to another (left to right, or downward): never a flat line."""
    return c.shape("rect", x, y, w, h, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear([(color, 0, a0), (color, 100, a1)], 90 if down else 0), line_raw=NOLINE)


def _move_tab(c, x: float, y: float):
    """A look that hangs a short tab over the headline (Brief) keeps it over the headline when a form sets the
    headline somewhere else."""
    tab = next((e for e in c.elements if e.name == "Report Tab"), None)
    if tab is None:
        return None
    c.remove(tab)
    return c.shape("rect", x, y, 0.55, 0.06, name="Report Tab", role="decor", overlap_ok=True, fill=c.s["accent"])


def _points(spec: dict):
    pts = spec.get("points")
    if not isinstance(pts, list) or any(not isinstance(p, dict) or not str(p.get("title") or "").strip() for p in pts):
        return None
    return pts


# ================================================================== exec_summary: spine
def _spine_plan(spec: dict, top: float | None = None):
    pts = _points(spec)
    if pts is None or not 2 <= len(pts) <= 4 or spec.get("layout") == "grid":
        return None
    n = len(pts)
    if sum(1 for p in pts if p.get("text") or p.get("metric") or p.get("quote")) < n - 1:
        return None                                    # claims alone would leave the right of the spine empty
    top = max(TOP, _head_end(spec) + 0.35) if top is None else top
    room = FLOOR - top
    metrics = any(p.get("metric") for p in pts)
    if metrics and not all(p.get("metric") for p in pts):
        # a number beside one finding and a gap beside the rest read as numbers left out (the 2.0 review): the spine
        # carries a number on every row or on none
        return None
    sx = 4.75 if metrics else 5.45                     # the spine: left of centre, the claims lead up to it
    d = 0.62 if n <= 3 else 0.54
    cw = sx - 0.62 - L
    mx, mw = sx + 0.62, 2.1
    dx = mx + mw + 0.3 if metrics else mx
    dw = min(R - dx, 6.3)
    m_pt = None
    if metrics:
        m_pt = next((pt for pt in (30, 28, 26, 24, 22)
                     if all(_one_line(p["metric"], "headline", pt) <= mw for p in pts if p.get("metric"))), None)
        if m_pt is None:
            return None                                # a number that is a sentence
    gap_min = 0.3 if n <= 3 else 0.2
    for c_pt, t_pt in ((24, 15), (22, 15), (22, 14), (20, 14), (20, 13), (18, 13), (18, 12), (16, 12)):
        if any(_lines(p["title"], "headline", c_pt, cw, 1.0) > 3 for p in pts):
            continue
        rows = []
        for p in pts:
            ch = _h(p["title"], "headline", c_pt, cw, 1.0)
            th = _h(p["text"], "body", t_pt, dw, 1.18) if p.get("text") else 0.0
            qh = _h(p["quote"], "body", 11.5, dw - 0.42, 1.15) + 0.2 if p.get("quote") else 0.0
            if th:
                block = -_fl(t_pt, 1.18) / 2 + th + (0.14 + qh if qh else 0)
            else:
                block = -d / 2 + qh
            down = max(d / 2, ch - _fl(c_pt) / 2, block, _fl(m_pt) / 2 if p.get("metric") else 0)
            rows.append({"ch": ch, "th": th, "qh": qh, "down": down})
        ext = [d / 2 + r["down"] for r in rows]
        if sum(ext) + gap_min * (n - 1) > room:
            continue
        pitch = min(1.6, room / n)
        if max(ext) + gap_min <= pitch:                # even stations where every row has the room
            cys = [d / 2 + i * pitch for i in range(n)]
        else:                                          # else each row takes what it needs, with even gaps
            gap = min(0.6, (room - sum(ext)) / (n - 1))
            cys, y = [], 0.0
            for e in ext:
                cys.append(y + d / 2)
                y += e + gap
        block_h = cys[-1] + rows[-1]["down"]
        y0 = top + max(0.0, (room - block_h) / 2 - 0.12)
        return {"pts": pts, "rows": rows, "cy": [y0 + v for v in cys], "sx": sx, "d": d, "cw": cw, "mx": mx, "mw": mw,
                "dx": dx, "dw": dw, "m_pt": m_pt, "c_pt": c_pt, "t_pt": t_pt}
    return None


@form("exec_summary", "spine", original="rows", fits=lambda s: _spine_plan(s) is not None)
def exec_summary_spine(spec: dict, ctx: Ctx):
    """The points hang on one lit spine: each claim is set right-aligned up to a numbered Ring on it, and its proof
    (a number, a detail, what someone said) reads away from it on the right. Light runs down the spine from point
    to point. For two to four claims that each have something to back them."""
    if _spine_plan(spec) is None:
        return hand_back("exec_summary", spec, ctx, "exec_summary 'spine' holds 2-4 points with claims of three lines at "
                         "most, nearly all with a detail or a quote, and a number on every point or on none; drawn as rows")
    from .narrative import _quote_inset
    rec = ctx.deck.add("exec_summary", "Title Only")
    rec.meta["variant"] = "spine"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    top = max(TOP, head.y + head.text_h + 0.35) if head is not None else TOP
    p = _spine_plan(spec, top) or _spine_plan(spec)
    pts, sx, d, lit = p["pts"], p["sx"], p["d"], _lit(c)
    n = len(pts)
    fl_c, fl_t = _fl(p["c_pt"]), _fl(p["t_pt"], 1.18)
    links = []
    for k in range(n - 1):
        path = living.Path.line((sx, p["cy"][k] + d / 2 + 0.07), (sx, p["cy"][k + 1] - d / 2 - 0.07))
        links.append((living.link(c, path, name=f"Point {k + 1} Path", color=lit, width=1.3), path))
    tail = None                                        # the spine ends at the last Ring: a short fading tail read as a stub (1.26)
    for i, (pt_, row) in enumerate(zip(pts, p["rows"])):
        cy = p["cy"][i]
        risk = pt_.get("tone") == "risk"
        ring = c.ring(sx, cy, d, name=f"Point {i + 1} Ring", color=c.s["risk"] if risk else c.s["brand"], thickness=0.1,
                      role="diagram", overlap_ok=False)[0]
        num = c.text(sx - d / 2, cy - 0.17, d, 0.34, str(i + 1), name=f"Point {i + 1} Number", size=16 if d >= 0.6 else 15,
                     font_role="headline", align="ctr", anchor="ctr", color=c.s["text"] if risk else c.s["accent"],
                     fit=False, autofit=False, container=ring.id)
        claim = c.text(L, cy - fl_c / 2, p["cw"], row["ch"] + 0.06, pt_["title"], name=f"Point {i + 1} Claim",
                       size=p["c_pt"], min_size=p["c_pt"], font_role="headline", align="r", line_spacing=1.0, max_lines=3)
        metric = None
        if pt_.get("metric"):
            fl_m = _fl(p["m_pt"])
            metric = c.text(p["mx"], cy - fl_m / 2, p["mw"], fl_m + 0.06, pt_["metric"], name=f"Point {i + 1} Metric",
                            number=True, size=p["m_pt"], min_size=p["m_pt"], font_role="headline", color=c.s["accent"],
                            max_lines=1, autofit=False, balance=False)
        txt = c.text(p["dx"], cy - fl_t / 2, p["dw"], row["th"] + 0.06, pt_["text"], name=f"Point {i + 1} Detail",
                     size=p["t_pt"], min_size=p["t_pt"], color=c.s["text_secondary"], line_spacing=1.18) \
            if pt_.get("text") else None
        quote = []
        if row["qh"]:
            qy = cy - fl_t / 2 + row["th"] + 0.14 if txt is not None else cy - d / 2
            quote = _quote_inset(c, p["dx"], qy, p["dw"], row["qh"], pt_["quote"], name=f"Point {i + 1} Quote", risk=risk,
                                 size=11.5)
        first, base = ("after", 0) if i == 0 else (m.step, 200)
        if i:                                          # the spine reaches down to the point, then the point arrives
            if m.add(links[i - 1][0], "wipe", first, direction="top", dur=350, level="subtle") is not None:
                first = "with"
        m.add(ring, "zoom_fade", first, delay=base, dur=450, scale_from=0.6, level="subtle")
        m.add(num, "fade", "with", delay=base + 120, dur=350, level="subtle")
        for j, e in enumerate(x for x in (claim, metric, txt) if x is not None):
            m.add(e, "float_up", "with", delay=base + 80 + j * 90, dur=500, level="subtle")
        for j, e in enumerate(quote):
            m.add(e, "fade", "with", delay=base + 320 + j * 60, dur=450, level="subtle")
        if c.dark and not risk:
            living.halo(c, m, ring, color=lit, pad=0.05, delay=base + 500)
        if i and links[i - 1][1].length() >= 0.3:
            living.packets(c, m, links[i - 1][1], name=f"Point {i} Light", color=lit, count=1, size=0.08,
                           delay=base + 700, rest=2200)
    m.add(tail, "wipe", "with", direction="top", delay=300, dur=400, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== exec_summary: lead
LEAD_PAD, LEAD_IN, CARD_PAD, CARD_GAP = 0.34, 1.0, 0.28, 0.22


def _lead_plan(spec: dict, top: float | None = None):
    pts = _points(spec)
    if pts is None or not 3 <= len(pts) <= 4 or spec.get("layout") == "grid":
        return None
    if any(p.get("quote") for p in pts) or pts[0].get("tone") == "risk":
        return None                                    # the cards hold no quotes; the lit plate is never a warning
    top = max(2.2, _head_end(spec) + 0.3) if top is None else top
    room = FLOOR - top
    first, rest = pts[0], pts[1:]
    k = len(rest)
    mw = 3.0 if first.get("metric") else 0.0
    tw = min(9.4, CW - LEAD_IN - (mw + 0.75 if mw else LEAD_PAD) - LEAD_PAD)
    lm_pt = None
    if mw:
        lm_pt = next((pt for pt in (54, 48, 44, 40, 36, 32) if _one_line(first["metric"], "headline", pt) <= mw), None)
        if lm_pt is None:
            return None
    cwid = (CW - CARD_GAP * (k - 1)) / k
    iw = cwid - 2 * CARD_PAD
    cm_pt = None
    if any(p.get("metric") for p in rest):
        cm_pt = next((pt for pt in (26, 24, 22, 20)
                      if all(_one_line(p["metric"], "headline", pt) <= iw - 0.8 for p in rest if p.get("metric"))), None)
        if cm_pt is None:
            return None
    for lc, lt, cc, ct in ((30, 16, 18, 14), (28, 15, 17, 13.5), (26, 15, 16, 13), (24, 14, 16, 12.5), (22, 13, 15, 12)):
        if _lines(first["title"], "headline", lc, tw, 1.0) > 2:
            continue
        if first.get("text") and _lines(first["text"], "body", lt, tw, 1.18) > 3:
            continue
        lch = _h(first["title"], "headline", lc, tw, 1.0)
        lth = _h(first["text"], "body", lt, tw, 1.18) if first.get("text") else 0.0
        lead_h = max(1.3, LEAD_PAD + lch + (0.1 + lth if lth else 0) + LEAD_PAD)
        if any(_lines(p["title"], "body_semibold", cc, iw, 1.1) > 3 for p in rest):
            continue
        cards = [{"ch": _h(p["title"], "body_semibold", cc, iw, 1.1),
                  "th": _h(p["text"], "body", ct, iw, 1.18) if p.get("text") else 0.0} for p in rest]
        chm, thm = max(x["ch"] for x in cards), max(x["th"] for x in cards)
        need = 0.76 + chm + (0.1 + thm if thm else 0) + 0.26   # the cards share their rows: details start under the tallest claim
        if lead_h + CARD_GAP + need > room:
            continue
        card_h = min(max(need, 1.75), need + 0.45, room - lead_h - CARD_GAP)
        y0 = top + max(0.0, (room - (lead_h + CARD_GAP + card_h)) / 2 - 0.08)
        return {"pts": pts, "y0": y0, "lead_h": lead_h, "card_h": card_h, "cards": cards, "chm": chm, "tw": tw, "mw": mw,
                "lm_pt": lm_pt, "cm_pt": cm_pt, "cwid": cwid, "iw": iw, "lc": lc, "lt": lt, "cc": cc, "ct": ct,
                "lch": lch, "lth": lth}
    return None


@form("exec_summary", "lead", original="rows", fits=lambda s: _lead_plan(s) is not None)
def exec_summary_lead(spec: dict, ctx: Ctx):
    """The first point is the conclusion: it is set large on one lit plate across the slide, its number beside it.
    The other two or three points are cards beneath it, the reasons it rests on. For a summary whose first line is
    the answer."""
    if _lead_plan(spec) is None:
        return hand_back("exec_summary", spec, ctx, "exec_summary 'lead' holds 3-4 points without quotes, the first a claim "
                         "of two lines at most; drawn as rows")
    from .signature import feature_panel
    rec = ctx.deck.add("exec_summary", "Title Only")
    rec.meta["variant"] = "lead"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    top = max(2.2, head.y + head.text_h + 0.3) if head is not None else 2.2
    p = _lead_plan(spec, top) or _lead_plan(spec)
    first, rest, y0, lh = p["pts"][0], p["pts"][1:], p["y0"], p["lead_h"]
    plate = feature_panel(c, L, y0, CW, lh, name="Point 1 Plate", radius=0.16)
    ink = c.ink(plate.fill)
    body_h = p["lch"] + (0.1 + p["lth"] if p["lth"] else 0)
    ty = y0 + (lh - body_h) / 2
    fl = _fl(p["lc"])
    num = c.text(L + LEAD_PAD, ty + (fl - _fl(20)) / 2, 0.6, _fl(20) + 0.04, "01", name="Point 1 Number", size=20,
                 font_role="headline", color=c.s["accent"] if c.dark else ink, fit=False, autofit=False, container=plate.id)
    claim = c.text(L + LEAD_IN, ty, p["tw"], p["lch"] + 0.06, first["title"], name="Point 1 Claim", size=p["lc"],
                   min_size=p["lc"], font_role="headline", color=ink, line_spacing=1.0, max_lines=2, container=plate.id)
    txt = c.text(L + LEAD_IN, ty + p["lch"] + 0.1, p["tw"], p["lth"] + 0.06, first["text"], name="Point 1 Detail",
                 size=p["lt"], min_size=p["lt"], color=ink, line_spacing=1.18, container=plate.id) if first.get("text") else None
    rule = metric = None
    if p["mw"]:
        mx = R - LEAD_PAD - p["mw"]
        rule = c.shape("rect", mx - 0.38, y0 + 0.24, 0.016, lh - 0.48, name="Point 1 Rule", role="decor", overlap_ok=True,
                       fill_raw=fx.linear([(ink, 0, 0), (ink, 50, 55), (ink, 100, 0)], 90), line_raw=NOLINE)
        metric = c.text(mx, y0 + 0.12, p["mw"], lh - 0.24, first["metric"], name="Point 1 Metric", size=p["lm_pt"],
                        min_size=p["lm_pt"], font_role="headline", color=ink, align="r", anchor="ctr", max_lines=1,
                        autofit=False, balance=False, container=plate.id)
    m.add(plate, "float_up", "after", dur=600, offset=0.02, level="subtle")
    for j, e in enumerate(x for x in (num, claim, txt, rule, metric) if x is not None):
        m.add(e, "fade", "with", delay=180 + j * 80, dur=420, level="subtle")
    cy = y0 + lh + CARD_GAP
    for j, (pt_, card_) in enumerate(zip(rest, p["cards"])):
        x = L + j * (p["cwid"] + CARD_GAP)
        risk = pt_.get("tone") == "risk"
        card = c.panel(x, cy, p["cwid"], p["card_h"], name=f"Point {j + 2} Card", radius=0.14)
        # a short tab of light on the card's top edge: Risk Red where the point is a warning
        tab = _fade(c, x + CARD_PAD, cy, 0.62, 0.05, c.s["risk"] if risk else _lit(c), 100, 35, name=f"Point {j + 2} Tab")
        idx = c.text(x + CARD_PAD, cy + 0.24, 0.7, 0.42, f"{j + 2:02d}", name=f"Point {j + 2} Number", size=20,
                     font_role="headline", color=c.s["text"] if risk else c.s["accent"], fit=False, autofit=False,
                     container=card.id)
        cm = c.text(x + CARD_PAD + 0.8, cy + 0.2, p["iw"] - 0.8, 0.5, pt_["metric"], name=f"Point {j + 2} Metric",
                    number=not risk, size=p["cm_pt"], min_size=p["cm_pt"], font_role="headline",
                    color=c.s["text"] if risk else c.s["accent"], align="r",     # a warning's number is not set in green
                    max_lines=1, autofit=False, balance=False, container=card.id) if pt_.get("metric") else None
        ttl = c.text(x + CARD_PAD, cy + 0.76, p["iw"], card_["ch"] + 0.06, pt_["title"], name=f"Point {j + 2} Claim",
                     size=p["cc"], min_size=p["cc"], font_role="body_semibold", line_spacing=1.1, max_lines=3,
                     container=card.id)
        det = c.text(x + CARD_PAD, cy + 0.76 + p["chm"] + 0.1, p["iw"], card_["th"] + 0.06, pt_["text"],
                     name=f"Point {j + 2} Detail", size=p["ct"], min_size=p["ct"], color=c.s["text_secondary"],
                     line_spacing=1.18, container=card.id) if pt_.get("text") else None
        m.add(card, "float_up", m.step, dur=550, offset=0.02, level="subtle")
        m.add(tab, "wipe", "with", delay=200, direction="left", dur=350, level="subtle")
        for q, e in enumerate(x_ for x_ in (idx, cm, ttl, det) if x_ is not None):
            m.add(e, "fade", "with", delay=150 + q * 80, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== agenda: arc
ARC_X, ARC_Y, ARC_R = 1.72, 3.62, 3.05      # the Ring's centre and outer radius: it bleeds off the left edge
ARC_HEAD_W = 2.3                             # the headline sits in the Ring's hole: at least this wide...
ARC_HOLE = ARC_R * (1 - 2 * tokens()["ring"]["foundational"]["thickness_ratio"])   # ...and as wide as the hole allows


def _hole_w(hb: float) -> float:
    """The width the Ring's hole gives a block of words hb tall, centred on the Ring, from the left margin (its widest
    line is its top or bottom one), kept 0.15in off the Ring's inner edge; never less than ARC_HEAD_W."""
    dy = hb / 2 + 0.05
    if dy >= ARC_HOLE:
        return ARC_HEAD_W
    return max(ARC_HEAD_W, ARC_X + math.sqrt(ARC_HOLE ** 2 - dy ** 2) - 0.15 - L)


def _no(why: list | None, cause: str):
    """A plan that cannot be made: note the cause it failed on (for the hand-back note) and return None."""
    if why is not None:
        why.append(cause)
    return None


def _items(spec: dict):
    items = spec.get("items")
    if not isinstance(items, list):
        return None
    out = [it if isinstance(it, str) else (it.get("title") if isinstance(it, dict) else None) for it in items]
    return None if any(not str(t or "").strip() for t in out) else [str(t) for t in out]


def _active(spec: dict, n: int):
    a = spec.get("active")
    return a if isinstance(a, int) and not isinstance(a, bool) and 1 <= a <= n else None


def _arc_plan(spec: dict, why: list | None = None):
    labels = _items(spec)
    if labels is None:
        return _no(why, "every chapter needs a name")
    if not 2 <= len(labels) <= 7:
        return _no(why, f"it holds 2 to 7 chapters and this slide has {len(labels)}")
    n = len(labels)
    title = str(spec.get("headline") or i18n.t("agenda"))
    ls = tokens()["typography"]["line_spacing"]["headline"]
    lead_h = 0.0
    if spec.get("lead"):
        lf = textfit.fit(plain(str(spec["lead"])), "body", ARC_HEAD_W * 72, 1.3 * 72, 13, 12, 1.15, max_lines=5)
        if not lf.fits or lf.broken_word:
            return _no(why, "the `lead` runs past five short lines inside the Ring: shorten it or leave it out")
        lead_h = lf.height_pt / 72
    below = 0.2 + lead_h if lead_h else 0.0
    # the fewest lines first: a short headline is set large on one line before it is broken over two, and over two
    # before three. It may take the hole's real width, which is wider than ARC_HEAD_W for a short block (2.0: "Numbers
    # first, asks last" was broken over three lines in 2.3in when two fit the hole at 28pt)
    hf = hw = None
    for k, hi, lo in ((1, 40, 32), (2, 38, 26), (3, 32, 28)):
        for pt in range(hi, lo - 1, -1):
            w = _hole_w(textfit.text_height_pt(k, "headline", pt, ls) / 72 + below)
            f = textfit.fit(plain(title), "headline", w * 72, 1.9 * 72, pt, pt, ls, max_lines=k)
            if f.fits and not f.broken_word:
                hf, hw = f, w
                break
        if hf is not None:
            break
    if hf is None:
        return _no(why, "the headline is too long to stand inside the Ring in three lines: shorten it")
    head_h = hf.height_pt / 72
    if head_h + below > 2.15:
        return _no(why, "the headline and the `lead` together are too tall for the Ring's centre: shorten the lead or "
                   "leave it out")
    pitch = min(1.25, 5.3 / n)
    pt0 = 30 if n <= 3 else 24 if n <= 5 else 20
    spots = []
    for i in range(n):
        dy = (i - (n - 1) / 2) * pitch
        spots.append((ARC_X + math.sqrt(ARC_R ** 2 - dy ** 2), ARC_Y + dy, math.degrees(math.asin(dy / ARC_R))))
    for pt in range(pt0, 15, -2):
        iw = _one_line("00", "headline_light", pt) + 0.24
        if all(textfit.fit(plain(t), "headline", (R - (x + 0.38 + iw)) * 72, (pitch - 0.1) * 72, pt, pt, 1.0, max_lines=2).fits
               for t, (x, _, _) in zip(labels, spots)):
            return {"labels": labels, "title": title, "head_h": head_h, "head_pt": hf.pt, "head_lines": len(hf.lines),
                    "head_w": hw, "lead_h": lead_h, "pitch": pitch, "pt": pt, "iw": iw, "spots": spots}
    return _no(why, "a chapter name runs past two lines beside the Ring: shorten it")


def _item_name(ctx: Ctx, labels, i: int) -> str:
    """An agenda whose items are the deck's chapters names them as the dividers do, so Morph grows each item into
    its divider (the built-in list and tiles do the same)."""
    return f"!!Chapter {i + 1}" if ctx.section_count == len(labels) else f"Agenda {i + 1} Item"


@form("agenda", "arc", fits=lambda s: _arc_plan(s) is not None)
def agenda_arc(spec: dict, ctx: Ctx):
    """The chapters sit along the rim of one very large Cato Ring that bleeds off the left edge, each a point of
    light on the rim with its number and name beside it; the headline stands in the Ring's hole. The rim is lit as
    far as the chapter we are in. For an agenda with a short headline and up to seven chapters."""
    why: list = []
    p = _arc_plan(spec, why)
    if p is None:
        return hand_back("agenda", spec, ctx, f"agenda 'arc' cannot hold this slide: {why[0]}; drawn as a list")
    rec = ctx.deck.add("agenda", "Title Only")
    rec.meta["variant"] = "arc"
    c, m = rec.canvas, Motion(rec, ctx)
    labels, spots, pitch, pt, iw = p["labels"], p["spots"], p["pitch"], p["pt"], p["iw"]
    n, lit = len(labels), _lit(c)
    active = _active(spec, n)
    # 2.1: the arc the stops sit on is a hairline track, no longer a faint tone-on-tone Ring (Brand Hub: the Ring is
    # Cato Green and whole, never a ghost of itself)
    big = c.ring(ARC_X, ARC_Y, 2 * ARC_R, name="Agenda Ring", color=c.s["ring_backdrop"], alpha=min(60, 2 * c.s["ring_backdrop_alpha"]),
                 thickness=0.006, role="decor")[0]
    c.behind_content(big)
    hb = p["head_h"] + (0.2 + p["lead_h"] if p["lead_h"] else 0)
    hy = ARC_Y - hb / 2 - 0.04
    head = c.title(p["title"], x=L, y=hy, w=p["head_w"], h=1.9, size=p["head_pt"], min_size=p["head_pt"],
                   max_lines=p["head_lines"])
    lead = c.text(L, hy + head.text_h + 0.2, ARC_HEAD_W, p["lead_h"] + 0.06, spec["lead"], name="Agenda Lead", size=13,
                  min_size=12, color=c.s["text_secondary"], max_lines=5) if spec.get("lead") else None
    tab = _move_tab(c, L, hy - 0.24)
    # the rim: lit from the first chapter as far as the one we are in, quiet beyond it
    a0, a1 = spots[0][2] - 9, spots[-1][2] + 9
    cut = spots[active - 1][2] if active else a1
    lit_path = living.arc(ARC_X, ARC_Y, ARC_R, a0, cut)
    rim = living.link(c, lit_path, name="Agenda Rim", color=lit, width=1.6)
    rest = living.link(c, living.arc(ARC_X, ARC_Y, ARC_R, cut, a1), name="Agenda Rim Ahead", color=c.s["text_muted"],
                       width=1.0, lit=False, alpha=55) if active else None
    els = []
    for i, (label, (x, y, _)) in enumerate(zip(labels, spots)):
        here = active is not None and i + 1 == active
        dim = active is not None and not here
        nd = 0.34 if here else 0.22 if active is None else 0.18
        col = lit if (here or active is None) else (c.s["brand"] if i + 1 < active else c.s["text_muted"])
        node = c.ring(x, y, nd, name=f"Agenda {i + 1} Node", kind="disc", color=col, role="diagram", overlap_ok=False)[0]
        num = c.text(x + 0.38, y - (pitch - 0.1) / 2, iw, pitch - 0.1, f"{i + 1:02d}", name=f"Agenda {i + 1} Number", size=pt,
                     font_role="headline_light", anchor="ctr", color=c.s["text_muted"] if dim else c.s["accent"], fit=False,
                     autofit=False)
        tx = x + 0.38 + iw
        txt = c.text(tx, y - (pitch - 0.1) / 2, R - tx, pitch - 0.1, label, name=_item_name(ctx, labels, i), size=pt, min_size=pt,
                     font_role="headline", anchor="ctr", line_spacing=1.0, max_lines=2,
                     color=c.s["text_muted"] if dim else c.s["text"])
        els.append((node, num, txt))
    m.add(big, "fade", "after", dur=700)
    m.add(head, "fade", "with", delay=150, dur=500)
    m.add(tab, "wipe", "with", delay=250, direction="left", dur=400)
    m.add(lead, "fade", "with", delay=300, dur=500)
    m.add(rim, "wipe", "after", direction="top", dur=700, level="subtle")
    m.add(rest, "fade", "with", delay=500, dur=500, level="subtle")
    for i, (node, num, txt) in enumerate(els):
        m.add(node, "zoom_fade", "with", delay=80 + i * 110, dur=420, scale_from=0.5)
        m.add(num, "fade", "with", delay=140 + i * 110, dur=380)
        m.add(txt, "float_up", "with", delay=140 + i * 110, dur=480)
        if (c.dark and active is None) or i + 1 == active:
            living.halo(c, m, node, color=lit, pad=0.05, delay=900 + i * 110)
    if lit_path.length() >= 0.6:                       # light runs the rim toward the chapter we are in
        dots = living.packets(c, m, lit_path, name="Agenda Light", color=lit, count=1, size=0.09, tail=2, delay=1500, rest=1800,
                              avoid=[(x - 0.2, y - 0.2, x + 0.2, y + 0.2) for x, y, _ in spots])   # it rests between chapters
        for dot in dots:
            c.place_before(dot, els[0][0])
    return rec


# ================================================================== agenda: spine
def _zip_plan(spec: dict):
    labels = _items(spec)
    if labels is None or not 2 <= len(labels) <= 6:
        return None
    n = len(labels)
    title = str(spec.get("headline") or i18n.t("agenda"))
    ls = tokens()["typography"]["line_spacing"]["headline"]
    hf = textfit.fit(plain(title), "headline", CW * 72, 1.25 * 72, 40, 30, ls, max_lines=2)
    if not hf.fits:
        return None
    y = 0.62 + hf.height_pt / 72
    lead_h = 0.0
    if spec.get("lead"):
        lf = textfit.fit(plain(str(spec["lead"])), "body", 8.4 * 72, 0.75 * 72, 16, 13, 1.15, max_lines=2)
        if not lf.fits:
            return None
        lead_h = lf.height_pt / 72
        y += 0.2 + lead_h
    top = y + 0.5
    room = BOTTOM - top
    pitch = min(1.2 if n <= 3 else 1.05, room / n)     # a short agenda opens up instead of huddling mid-slide
    if pitch < 0.62:
        return None                                    # the chapters would crowd the line
    d = min(0.62 if n <= 3 else 0.56, pitch * 0.6)
    active = _active(spec, n)
    da = min(d * 1.32, pitch - 0.14) if active else d
    off = da / 2 + 0.44                                # the labels start this far from the line, on either side
    side_w = MID_X - off - (L + 0.25)
    box_h = min(2 * pitch - 0.3, 1.2)
    pt0 = 30 if n <= 3 else 26 if n == 4 else 22 if n == 5 else 20
    fits = [textfit.fit(plain(t), "headline", side_w * 72, box_h * 72, pt0, 16, 1.0, max_lines=2) for t in labels]
    if any(not f.fits or f.broken_word for f in fits):
        return None
    pt = min(f.pt for f in fits)
    pt_a = pt
    if active and textfit.fit(plain(labels[active - 1]), "headline", side_w * 72, box_h * 72, pt * 1.2, pt * 1.2, 1.0,
                              max_lines=2).fits:
        pt_a = pt * 1.2                                # the chapter we are in is set a size up
    y0 = top + (room - n * pitch) / 2
    return {"labels": labels, "title": title, "lead_h": lead_h, "pitch": pitch, "d": d, "da": da, "off": off,
            "side_w": side_w, "box_h": box_h, "pt": pt, "pt_a": pt_a, "y0": y0, "active": active}


@form("agenda", "spine", fits=lambda s: _zip_plan(s) is not None)
def agenda_spine(spec: dict, ctx: Ctx):
    """A centred agenda: the headline stands over one lit line down the middle of the slide, a numbered Ring on it
    for each chapter, the chapters' names alternating left and right of it. The chapter we are in is lit and set a
    size up. For two to six chapters."""
    p = _zip_plan(spec)
    if p is None:
        return hand_back("agenda", spec, ctx, "agenda 'spine' holds 2-6 chapters under a headline of two lines at most; "
                         "drawn as a list")
    rec = ctx.deck.add("agenda", "Title Only")
    rec.meta["variant"] = "spine"
    c, m = rec.canvas, Motion(rec, ctx)
    labels, pitch, d, da, off, active = p["labels"], p["pitch"], p["d"], p["da"], p["off"], p["active"]
    n, lit = len(labels), _lit(c)
    head = c.title(p["title"], x=L, y=0.62, w=CW, h=1.25, size=40, min_size=30, max_lines=2, align="ctr")
    lead = c.text(MID_X - 4.2, 0.62 + head.text_h + 0.2, 8.4, p["lead_h"] + 0.06, spec["lead"], name="Agenda Lead", size=16,
                  min_size=13, color=c.s["text_secondary"], align="ctr", max_lines=2) if spec.get("lead") else None
    tab = _move_tab(c, MID_X - 0.275, 0.4)
    cys = [p["y0"] + (i + 0.5) * pitch for i in range(n)]
    rad = [(da if active and i + 1 == active else d) / 2 for i in range(n)]
    rails = []
    for k in range(n - 1):
        ya, yb = cys[k] + rad[k] + 0.06, cys[k + 1] - rad[k + 1] - 0.06
        if yb - ya >= 0.1:
            on = active is None or k + 2 <= active
            path = living.Path.line((MID_X, ya), (MID_X, yb))
            rails.append((k, on, living.link(c, path, name=f"Agenda {k + 1} Path", color=lit if on else c.s["text_muted"],
                                             width=1.3, lit=on, alpha=None if on else 55), path))
    lead_in = _fade(c, MID_X - 0.009, cys[0] - rad[0] - 0.06 - 0.26, 0.018, 0.26, lit, 0, 80, name="Agenda Lead In", down=True)
    tail_len = min(0.3, BOTTOM - (cys[-1] + rad[-1] + 0.06))
    tail_col = lit if active is None or active == n else c.s["text_muted"]
    tail = _fade(c, MID_X - 0.009, cys[-1] + rad[-1] + 0.06, 0.018, tail_len, tail_col, 70, 0, name="Agenda Tail",
                 down=True) if tail_len >= 0.12 else None
    els = []
    for i, label in enumerate(labels):
        cy, r = cys[i], rad[i]
        here = active is not None and i + 1 == active
        dim = active is not None and not here
        left = i % 2 == 0
        ring = c.ring(MID_X, cy, 2 * r, name=f"Agenda {i + 1} Ring", kind="disc" if here else "foundational",
                      color=lit if here else c.s["brand"], thickness=0.1, role="diagram", overlap_ok=False)[0]
        num = c.text(MID_X - r, cy - 0.17, 2 * r, 0.34, str(i + 1), name=f"Agenda {i + 1} Number",
                     size=17 if here else 15 if d >= 0.5 else 13, font_role="headline", align="ctr", anchor="ctr",
                     color=c.ink(lit) if here else (c.s["text_muted"] if dim else c.s["accent"]), fit=False, autofit=False,
                     container=ring.id)
        # a short stroke of light leaves the Ring toward its chapter, so the eye knows which side to read
        tcol = lit if not dim else c.s["text_muted"]
        tick = _fade(c, MID_X - r - 0.05 - 0.24, cy - 0.008, 0.24, 0.016, tcol, 0, 85, name=f"Agenda {i + 1} Tick") if left \
            else _fade(c, MID_X + r + 0.05, cy - 0.008, 0.24, 0.016, tcol, 85, 0, name=f"Agenda {i + 1} Tick")
        size = p["pt_a"] if here else p["pt"]
        txt = c.text(L + 0.25 if left else MID_X + off, cy - p["box_h"] / 2, p["side_w"], p["box_h"], label,
                     name=_item_name(ctx, labels, i), size=size, min_size=size, font_role="headline", anchor="ctr",
                     align="r" if left else "l", line_spacing=1.0, max_lines=2,
                     color=c.s["text_muted"] if dim else c.s["text"])
        els.append((ring, num, tick, txt))
    m.add(head, "fade", "after", dur=500)
    m.add(tab, "wipe", "with", delay=100, direction="left", dur=400)
    m.add(lead, "fade", "with", delay=150, dur=500)
    m.add(lead_in, "wipe", "after", direction="top", dur=300, level="subtle")
    for i, (ring, num, tick, txt) in enumerate(els):
        m.add(ring, "zoom_fade", "with", delay=150 + i * 130, dur=450, scale_from=0.6)
        m.add(num, "fade", "with", delay=250 + i * 130, dur=350)
        m.add(tick, "wipe", "with", delay=300 + i * 130, dur=300, direction="right" if i % 2 == 0 else "left")
        m.add(txt, "float_up", "with", delay=260 + i * 130, dur=500)
        if (c.dark and active is None) or i + 1 == active:
            living.halo(c, m, ring, color=lit, pad=0.05, delay=1000 + i * 130)
    for k, on, ln, path in rails:                      # each stretch draws down as the Ring below it arrives
        m.add(ln, "wipe", "with", delay=150 + (k + 1) * 130, dur=350, direction="top", level="subtle")
    m.add(tail, "wipe", "with", delay=150 + n * 130, dur=350, direction="top", level="subtle")
    for k, on, ln, path in rails:                      # and light runs the lit stretches, toward the chapter we are in
        if on and path.length() >= 0.3:
            living.packets(c, m, path, name=f"Agenda {k + 1} Light", color=lit, count=1, size=0.08, delay=1600 + 400 * k,
                           rest=2000)
    return rec


# ================================================================== quote: shared
def _quote_ok(spec: dict) -> bool:
    return bool(str(spec.get("quote") or "").strip()) and bool(str(spec.get("name") or "").strip())


def _quote_size(spec: dict, steps: tuple, lo: float, hi: float) -> float:
    """The size the words start at: the spec's `size`, else by how many words there are (a short line is set big)."""
    try:
        asked = float(spec.get("size")) if spec.get("size") else None
    except (TypeError, ValueError):
        asked = None
    if asked is None:
        words = len(plain(str(spec["quote"])).split())
        asked = next((pt for limit, pt in steps if words <= limit), steps[-1][1])
    return max(lo, min(hi, asked))


def _quote_slide(spec: dict, ctx: Ctx):
    """The slide a quote stands on: the look's hero surface for it (green unless the look or the spec says otherwise)."""
    from ..looks import hero_surface
    surface = spec.get("surface") or hero_surface(ctx.deck.look, "quote", ctx.deck.theme) or "green"
    return ctx.deck.add("quote", "Blank Green" if surface == "green" else "Blank",
                        surface=None if surface in ("green", ctx.theme) else surface)


# ================================================================== quote: card
CARD_X, CARD_W, BAR_H = 1.05, 11.233, 0.88


def _card_plan(spec: dict):
    if not _quote_ok(spec):
        return None
    q = plain(str(spec["quote"]))
    tw = CARD_W - 1.5
    start = _quote_size(spec, ((10, 44), (18, 40), (30, 34), (999, 30)), 24, 54)
    f = textfit.fit(q, "headline", tw * 72, 3.1 * 72, start, 24, 1.05, max_lines=6)
    if not f.fits or f.broken_word:
        return None
    bar_w = CARD_W - 0.32
    name_w = _one_line(spec["name"], "body_semibold", 17)
    by = " · ".join(str(x) for x in (spec.get("role"), spec.get("company")) if x)
    role_w = bar_w - 1.7 - name_w
    by_pt = next((pt for pt in (14, 13, 12) if _one_line(by, "body", pt) <= role_w), None) if by else 14
    if by_pt is None or name_w > bar_w - 1.7:
        return None                                    # a byline longer than the bar
    qh = f.height_pt / 72
    h = 0.8 + qh + 0.5 + BAR_H + 0.16
    y = min(max(0.95, 3.6 - h / 2), FLOOR - h)
    if y < 0.9:
        return None
    return {"pt": f.pt, "qh": qh, "h": h, "y": y, "tw": tw, "name_w": name_w, "role_w": role_w, "by": by, "by_pt": by_pt}


@form("quote", "card", fits=lambda s: _card_plan(s) is not None)
def quote_card(spec: dict, ctx: Ctx):
    """The words stand on one large card in the look's material, an oversized quotation mark set as type across its
    top edge; who said them is on a lit bar along the card's foot. For a quote of up to six lines with a byline that
    fits one line."""
    p = _card_plan(spec)
    if p is None:
        return hand_back("quote", spec, ctx, "quote 'card' holds a quote of six lines at most and a byline of one line; "
                         "drawn left-aligned")
    from .signature import feature_panel
    rec = _quote_slide(spec, ctx)
    rec.meta["variant"] = "card"
    c, m = rec.canvas, Motion(rec, ctx)
    y, h = p["y"], p["h"]
    card = c.panel(CARD_X, y, CARD_W, h, name="Quote Card", radius=0.2)
    mark = c.text(CARD_X + 0.6, y - 0.66, 1.9, 1.9, "“", name="Quote Mark", role="decor", size=200, font_role="headline",
                  color=c.s["accent"], fit=False, autofit=False, line_spacing=0.8)
    mark.overlap_ok = True
    q = c.text(CARD_X + 0.75, y + 0.8, p["tw"], p["qh"] + 0.12, spec["quote"], name="Quote", size=p["pt"],
               min_size=24, font_role="headline", line_spacing=1.05, max_lines=6, container=card.id)
    bar = feature_panel(c, CARD_X + 0.16, y + h - 0.16 - BAR_H, CARD_W - 0.32, BAR_H, name="Quote Byline", radius=0.1,
                        container=card.id)
    ink = c.ink(bar.fill)
    by_cy = bar.y + BAR_H / 2
    ring = c.ring(bar.x + 0.5, by_cy, 0.36, name="Quote Ring", color=c.s["accent"] if c.dark else ink, role="decor")[0]
    name = c.text(bar.x + 0.86, bar.y + 0.1, p["name_w"] + 0.12, BAR_H - 0.2, spec["name"], name="Quote Name", size=17,
                  font_role="body_semibold", color=ink, anchor="ctr", max_lines=1, fit=False, autofit=False,
                  container=bar.id, balance=False)
    who = c.text(bar.x + bar.w - 0.4 - p["role_w"], bar.y + 0.1, p["role_w"], BAR_H - 0.2, p["by"], name="Quote Role",
                 size=p["by_pt"], min_size=p["by_pt"], color=ink, align="r", anchor="ctr", max_lines=1, container=bar.id,
                 balance=False) if p["by"] else None
    src = source_line(rec, spec.get("source"))
    m.add(card, "float_up", "after", dur=600, offset=0.02, level="subtle")
    m.add(mark, "fade", "with", delay=200, dur=500, level="subtle")
    m.add(q, "kinetic_word" if m.on("cinematic") else "fade", "with", delay=280, dur=450 if m.on("cinematic") else 700,
          level="subtle", word_gap_pct=10)
    m.add(bar, "wipe", "after", direction="left", dur=500)
    m.add(ring, "zoom_fade", "with", delay=250, dur=400, scale_from=0.6)
    m.add(name, "fade", "with", delay=300, dur=450)
    m.add(who, "fade", "with", delay=380, dur=450)
    m.add(src, "fade", "with", delay=450, dur=400)
    return rec


# ================================================================== quote: pull
PULL_X, PULL_W, COL_X, PULL_MID = 1.12, 7.3, 9.4, 3.55


def _pull_plan(spec: dict):
    if not _quote_ok(spec):
        return None
    q = plain(str(spec["quote"]))
    start = _quote_size(spec, ((8, 60), (14, 52), (22, 44), (30, 38), (999, 34)), 28, 64)
    f = textfit.fit(q, "headline", PULL_W * 72, 4.9 * 72, start, 28, 1.05, max_lines=7)
    if not f.fits or f.broken_word:
        return None
    cw = R - COL_X
    nf = textfit.fit(plain(str(spec["name"])), "headline", cw * 72, 0.95 * 72, 24, 18, 1.0, max_lines=2)
    rf = textfit.fit(plain(str(spec["role"])), "body", cw * 72, 0.7 * 72, 15, 12, 1.15, max_lines=2) if spec.get("role") else None
    cf = textfit.fit(plain(str(spec["company"])), "body_semibold", cw * 72, 0.7 * 72, 14, 12, 1.15, max_lines=2) \
        if spec.get("company") else None
    if any(x is not None and (not x.fits or x.broken_word) for x in (nf, rf, cf)):
        return None
    return {"f": f, "nf": nf, "rf": rf, "cf": cf, "cw": cw}


@form("quote", "pull", fits=lambda s: _pull_plan(s) is not None)
def quote_pull(spec: dict, ctx: Ctx):
    """A pull quote: the words are set very large in the left two thirds, hanging from a tall lit bar; the name, the
    role and the company stand in a column at the right under a Cato Ring. For a quote of up to seven lines."""
    p = _pull_plan(spec)
    if p is None:
        return hand_back("quote", spec, ctx, "quote 'pull' holds a quote of seven lines at most at 28pt, and a name, role and "
                         "company of two lines each; drawn left-aligned")
    rec = _quote_slide(spec, ctx)
    rec.meta["variant"] = "pull"
    c, m = rec.canvas, Motion(rec, ctx)
    lit = _lit(c)
    f, nf, rf, cf, cw = p["f"], p["nf"], p["rf"], p["cf"], p["cw"]
    qh = f.height_pt / 72
    qy = max(0.9, PULL_MID - qh / 2)
    bar = c.shape("roundRect", L + 0.04, qy + 0.07, 0.1, qh - 0.1, name="Quote Bar", role="decor", overlap_ok=True,
                  adj={"adj": 50000}, fill_raw=fx.linear([(lit, 0, None), (lit, 100, 45)], 90), line_raw=NOLINE,
                  effects_raw=fx.effects(fx.glow(lit, 7, 32)) if c.dark else "")
    q = c.text(PULL_X, qy, PULL_W, qh + 0.12, spec["quote"], name="Quote", size=f.pt, min_size=28,
               font_role="headline", line_spacing=1.05, max_lines=7)
    rd = 1.1
    parts = [(nf, 0.34), (rf, 0.12), (cf, 0.1)]
    col_h = rd + sum(gap + x.height_pt / 72 for x, gap in parts if x is not None)
    cy0 = PULL_MID - col_h / 2
    span = max(qh, col_h) * 0.82
    rule = _hairline(c, COL_X - 0.48, PULL_MID - span / 2, 0, name="Quote Divider", vertical=True, length=span)
    # the lit colour of the surface: the deep brand green would sink into a dark or green hero's glow
    # 2.1: the Cato Ring where it can be seen; on a green hero it is the speaker's mark instead (thin, lit, not the Ring)
    ring = c.ring(COL_X + rd / 2, cy0 + rd / 2, rd, name="Quote Ring", color=lit, role="ring" if c.ring_ok else "diagram",
                  thickness=0.1)[0]
    y = cy0 + rd + 0.34
    name = c.text(COL_X, y, cw, nf.height_pt / 72 + 0.06, spec["name"], name="Quote Name", size=nf.pt, min_size=18,
                  font_role="headline", line_spacing=1.0, max_lines=2)
    y += nf.height_pt / 72
    role = comp = None
    if rf is not None:
        role = c.text(COL_X, y + 0.12, cw, rf.height_pt / 72 + 0.06, spec["role"], name="Quote Role", size=rf.pt, min_size=12,
                      max_lines=2)
        y += 0.12 + rf.height_pt / 72
    if cf is not None:
        comp = c.text(COL_X, y + 0.1, cw, cf.height_pt / 72 + 0.06, spec["company"], name="Quote Company", size=cf.pt,
                      min_size=12, font_role="body_semibold", color=c.accent_text, max_lines=2)
    src = source_line(rec, spec.get("source"))
    m.add(bar, "wipe", "after", direction="top", dur=550, level="subtle")
    m.add(q, "kinetic_word" if m.on("cinematic") else "fade", "with", delay=180, dur=450 if m.on("cinematic") else 700,
          level="subtle", word_gap_pct=10)
    m.add(rule, "fade", "after", dur=400)
    m.add(ring, "zoom_fade", "with", delay=100, dur=550, scale_from=0.7)
    for j, e in enumerate(x for x in (name, role, comp) if x is not None):
        m.add(e, "fade", "with", delay=260 + j * 110, dur=450)
    m.add(src, "fade", "with", delay=600, dur=400)
    return rec


# ================================================================== cta: runway
RUN_D = 0.56                                 # a step's marker
RUN_UP, RUN_DROP, RUN_FOOT = 0.8, 0.62, 0.38  # the plate's top above the path, the words below it, the plate's foot


def _ask_parts(ask: str) -> tuple[str | None, str]:
    """'Decision today: approve the pilot' -> ('Decision today', 'Approve the pilot')."""
    head, sep, rest = ask.partition(":")
    if sep and rest.strip() and len(head.split()) <= 4:
        rest = rest.strip()
        return head.strip(), rest[:1].upper() + rest[1:]
    return None, ask


def _runway_plan(spec: dict, top: float | None = None):
    steps, ask = spec.get("steps"), str(spec.get("ask") or "").strip()
    if not ask or not isinstance(steps, list) or not 1 <= len(steps) <= 4:
        return None                                    # a runway leads somewhere: it needs the ask
    if any(not isinstance(s, dict) or not str(s.get("title") or "").strip() for s in steps):
        return None
    n = len(steps)
    pw = (3.7, 3.7, 3.35, 3.0)[n - 1]
    px = R - pw
    pitch = (px - 0.5 - L) / n
    tw = min(pitch - 0.32, 4.4)
    aw = pw - 0.7
    top = max(TOP, _head_end(spec) + 0.4) if top is None else top
    room = FLOOR - top
    k_txt, a_txt = _ask_parts(ask)
    if k_txt and textfit.width_pt(k_txt.upper(), "body_semibold", 11, 1.6) / 72 > pw - 1.3:
        k_txt, a_txt = None, ask                       # a label too long for the plate stays in the sentence
    af = textfit.fit(plain(a_txt), "headline", aw * 72, 2.7 * 72, 26, 17, 1.0, max_lines=5)
    if not af.fits or af.broken_word:
        return None
    ah = af.height_pt / 72
    who = [[str(v) for v in (s.get("owner"), s.get("when")) if v] for s in steps]
    metas = [" · ".join(x) for x in who]
    if any(mt and _lines(mt, "body_semibold", 13, tw, 1.1) > 1 for mt in metas):
        # one owner and date too long for a line: every step then sets the owner over the date, so no line breaks
        # mid-phrase and the steps still share their rows
        metas = ["\n".join(x) for x in who]
    if any(mt and _lines(mt, "body_semibold", 13, tw, 1.1) > 2 for mt in metas):
        return None
    sizes = ((22, 14), (20, 14), (20, 13), (18, 13), (18, 12), (16, 12), (15, 11.5))
    # titles of two lines at most read as one row across the steps: a third line is taken only when no size from
    # 18pt up avoids it
    for t_pt, x_pt, cap in [(t, x, 2) for t, x in sizes if t >= 18] + [(t, x, 3) for t, x in sizes]:
        if any(_lines(s["title"], "headline", t_pt, tw, 1.0) > cap or textfit.measure(plain(str(s["title"])), "headline", t_pt,
                                                                                      tw * 72, 1.0).broken_word for s in steps):
            continue
        cols = [{"th": _h(s["title"], "headline", t_pt, tw, 1.0),
                 "mh": _h(mt, "body_semibold", 13, tw, 1.1) if mt else 0.0,
                 "xh": _h(s["text"], "body", x_pt, tw, 1.18) if s.get("text") else 0.0} for s, mt in zip(steps, metas)]
        # the steps share their rows: every owner line starts under the tallest title, every text under the tallest owner
        th, mh, xh = (max(x[k] for x in cols) for k in ("th", "mh", "xh"))
        body = max(th + (0.1 + mh if mh else 0) + (0.12 + xh if xh else 0), ah, 1.2)
        block = RUN_UP + RUN_DROP + body + RUN_FOOT
        if block > room:
            continue
        y0 = top + max(0.0, (room - block) / 2 - 0.1)
        return {"steps": steps, "metas": metas, "cols": cols, "th": th, "mh": mh, "pw": pw, "px": px, "pitch": pitch,
                "tw": tw, "aw": aw, "k_txt": k_txt, "a_txt": a_txt, "a_pt": af.pt, "ah": ah, "t_pt": t_pt, "x_pt": x_pt,
                "py": y0 + RUN_UP, "plate_h": block}
    return None


@form("cta", "runway", fits=lambda s: _runway_plan(s) is not None)
def cta_runway(spec: dict, ctx: Ctx):
    """The steps are lit markers along one path that runs across the slide into the ask: a lit plate at the path's
    end, read as the last and largest step. Light travels the path toward it. For one to four steps that lead to a
    decision."""
    if _runway_plan(spec) is None:
        return hand_back("cta", spec, ctx, "cta 'runway' leads 1-4 steps with short titles into an `ask` of five lines at "
                         "most; drawn as columns")
    from .signature import feature_panel
    rec = ctx.deck.add("cta", "Title Only")
    rec.meta["variant"] = "runway"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    top = max(TOP, head.y + head.text_h + 0.4) if head is not None else TOP
    p = _runway_plan(spec, top) or _runway_plan(spec)
    steps, py, px, pw, lit = p["steps"], p["py"], p["px"], p["pw"], _lit(c)
    n = len(steps)
    xs = [L + i * p["pitch"] + RUN_D / 2 for i in range(n)]
    ends = xs[1:] + [None]
    links = []
    for i, x in enumerate(xs):
        x1 = ends[i] - RUN_D / 2 - 0.07 if ends[i] is not None else px - 0.05
        links.append(living.link(c, living.Path.line((x + RUN_D / 2 + 0.07, py), (x1, py)), name=f"Step {i + 1} Path",
                                 color=lit, width=1.6))
    made = []
    ty = py + RUN_DROP
    my = ty + p["th"] + 0.1                            # the owners' row and the texts' row, shared by every step
    xy = my + (p["mh"] + 0.12 if p["mh"] else 0.02)
    for i, (s, mt, col) in enumerate(zip(steps, p["metas"], p["cols"])):
        x = xs[i]
        disc = c.ring(x, py, RUN_D, name=f"Step {i + 1} Marker", kind="disc", color=lit, role="diagram", overlap_ok=False)[0]
        num = c.text(x - RUN_D / 2, py - 0.17, RUN_D, 0.34, str(i + 1), name=f"Step {i + 1} Number", size=16,
                     font_role="headline", color=c.ink(lit), align="ctr", anchor="ctr", fit=False, autofit=False,
                     container=disc.id)
        x0 = x - RUN_D / 2
        t = c.text(x0, ty, p["tw"], col["th"] + 0.06, s["title"], name=f"Step {i + 1} Title", size=p["t_pt"],
                   min_size=p["t_pt"], font_role="headline", line_spacing=1.0, max_lines=3)
        who = tx = None
        if mt:
            who = c.text(x0, my, p["tw"], col["mh"] + 0.06, mt, name=f"Step {i + 1} Owner", size=13, min_size=13,
                         font_role="body_semibold", color=c.accent_text, line_spacing=1.1, max_lines=2)
        if s.get("text"):
            tx = c.text(x0, xy, p["tw"], col["xh"] + 0.06, s["text"], name=f"Step {i + 1} Text", size=p["x_pt"],
                        min_size=p["x_pt"], color=c.s["text_secondary"], line_spacing=1.18)
        made.append((disc, num, t, who, tx))
    plate = feature_panel(c, px, py - RUN_UP, pw, p["plate_h"], name="Ask Plate", radius=0.18)
    ink = c.ink(plate.fill)
    ring = c.ring(px + 0.35 + 0.19, py, 0.38, name="Ask Ring", color=c.s["accent"] if c.dark else ink, role="decor")[0]
    ask_k = c.text(px + 0.35 + 0.52, py - 0.16, pw - 1.3 + 0.1, 0.32, p["k_txt"].upper(), name="Ask Kicker", size=11,
                   font_role="body_semibold", color=ink, spacing=1.6, anchor="ctr", max_lines=1, fit=False, autofit=False,
                   container=plate.id, balance=False) if p["k_txt"] else None
    ask = c.text(px + 0.35, ty, p["aw"], p["ah"] + 0.08, p["a_txt"], name="Ask", size=p["a_pt"], min_size=17,
                 font_role="headline", color=ink, line_spacing=1.0, max_lines=5, container=plate.id)
    for i, (disc, num, t, who, tx) in enumerate(made):
        m.add(disc, "zoom_fade", "after" if i == 0 else "with", delay=i * 220, dur=450, scale_from=0.6, level="subtle")
        m.add(num, "fade", "with", delay=i * 220 + 120, dur=350, level="subtle")
        for j, e in enumerate(x for x in (t, who, tx) if x is not None):
            m.add(e, "float_up", "with", delay=i * 220 + 100 + j * 90, dur=500, level="subtle")
        m.add(links[i], "wipe", "with", delay=i * 220 + 220, direction="left", dur=420, level="subtle")
        if c.dark:
            living.halo(c, m, disc, color=lit, pad=0.05, delay=900 + i * 220)
    # light travels the whole path, slipping behind each marker, toward the ask
    xa, xb = xs[0] + RUN_D / 2 + 0.07, px - 0.05
    run = living.Path.line((xa, py), (xb, py))
    keep = [(x - RUN_D / 2, py - RUN_D / 2, x + RUN_D / 2, py + RUN_D / 2) for x in xs]
    # in a still render each light rests in the middle of a stretch (the last one, then the first), never against a marker
    rests = [(xs[-1] + RUN_D / 2 + px) / 2, (xs[0] + xs[1]) / 2] if n > 1 else [xa + (xb - xa) * 0.68, xa + (xb - xa) * 0.3]
    half = (int(max(900, min(9000, (xb - xa) / 2.4 * 1000))) + 900) // 2
    for k, rx in enumerate(rests[:1] if living.calm(c) else rests):
        dots = living.packets(c, m, run, name="Runway Light" if k == 0 else "Runway Light Behind", color=lit, count=1,
                              size=0.1, tail=2, delay=1300 + k * half, rest=900, t0=(rx - xa) / (xb - xa), avoid=keep)
        for dot in dots:
            c.place_before(dot, made[0][0])
    m.add(plate, "float_up", m.step, dur=650, offset=0.02, level="subtle")
    m.add(ring, "zoom_fade", "with", delay=220, dur=400, scale_from=0.6, level="subtle")
    m.add(ask_k, "fade", "with", delay=260, dur=400, level="subtle")
    m.add(ask, "fade", "with", delay=320, dur=500, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples for the form check
_SRC = "Sample content for the form check"

SAMPLES = {
    ("exec_summary", "spine"): [
        {"headline": "Three findings from the network review",
         "points": [
             {"title": "New sites wait weeks for a circuit", "metric": "23 days",
              "text": "Average lead time for a branch link last year."},
             {"title": "Most traffic already goes to the cloud", "metric": "64%",
              "text": "It still passes through the two data centres first."},
             {"title": "Firewall renewals land in March", "metric": "41 sites",
              "text": "Deciding before then avoids another three-year term."}]},
        {"kicker": "Executive summary", "headline": "What the incident review found", "source": _SRC,
         "points": [
             {"title": "The alert fired on time", "metric": "4 min",
              "text": "Detection worked. The first login was flagged within minutes."},
             {"title": "Nobody owned the response", "tone": "risk", "metric": "2 days",
              "text": "The ticket sat in two queues over the weekend.",
              "quote": "We each thought the other team had it."},
             {"title": "One console would have shown the whole attack", "metric": "3 tools",
              "text": "Network and security events lived in separate places."}]},
        {"headline": "Where the branch network stands today and what we propose to change",
         "points": [
             {"title": "Every branch runs its own firewall and router",
              "text": "Each pair is patched by hand, one site at a time."},
             {"title": "Remote users rely on two ageing VPN concentrators",
              "text": "Both leave vendor support in the autumn."},
             {"title": "Cloud traffic takes the long way round",
              "text": "It crosses the data centre before it reaches the internet."},
             {"title": "We propose one service for sites and users",
              "text": "The pilot covers nine sites and starts in spring."}]},
    ],
    ("exec_summary", "lead"): [
        {"headline": "The short version for the board",
         "points": [
             {"title": "Move the branches to one service", "metric": "41 sites",
              "text": "It replaces the firewall and SD-WAN contracts that end next March."},
             {"title": "Start with the nine sites that renew first",
              "text": "Their hardware leaves support in the autumn."},
             {"title": "Keep the data centres as they are",
              "text": "Nothing changes there until the second phase."},
             {"title": "Review after ninety days",
              "text": "We bring the pilot numbers back to this group."}]},
        {"kicker": "Recommendation", "headline": "What we are asking the committee to decide", "source": _SRC,
         "points": [
             {"title": "Approve a pilot at nine sites this spring", "metric": "12 weeks",
              "text": "It runs beside the current network, so nothing is switched off."},
             {"title": "The current contracts cost more each year", "metric": "+8%", "tone": "risk",
              "text": "The renewal quote arrived last week."},
             {"title": "The pilot is funded from this year's budget", "metric": "0 new spend",
              "text": "It uses the hardware refresh line already approved."}]},
        {"headline": "Our recommendation after six weeks with the infrastructure and security teams",
         "points": [
             {"title": "Replace the branch firewalls and the VPN with one cloud service",
              "text": "One policy then follows every site and every remote user."},
             {"title": "Run the first nine sites as a pilot before signing",
              "text": "They are the sites whose hardware leaves support first."},
             {"title": "Leave the two data centres untouched in this phase",
              "text": "They connect to the service like any other site."},
             {"title": "Bring the measured results back here in June",
              "text": "We report latency and the hours spent on changes."}]},
    ],
    ("agenda", "arc"): [
        {"items": ["Where the network stands", "What the review found", "The proposal", "Next steps"]},
        {"headline": "Today", "lead": "Ninety minutes, with a break after the demo.", "active": 3,
         "items": [{"title": "Your priorities for the year"}, {"title": "What we heard from the sites"},
                   {"title": "A live look at the console"}, {"title": "Pilot scope and timing"},
                   {"title": "Questions"}]},
        {"headline": "What we will cover", "lead": "Stop us at any point. The order can change.",
         "items": ["Why the estate costs more each year", "How traffic moves between sites today",
                   "What a single service would replace", "Security for people working from home",
                   "The pilot at nine sites", "Cost over three years", "What we need from you"]},
        # 2.0 trial: a short headline with a lead; it balances into two lines in the hole instead of three
        {"headline": "Numbers first, *asks* last",
         "lead": "Four parts, about ten minutes each, with time left for your questions.",
         "items": ["How the service ran", "The move off MPLS", "What we will do better", "Next quarter's asks"]},
    ],
    ("agenda", "spine"): [
        {"items": ["Where the network stands", "What the review found", "The proposal"]},
        {"headline": "Today's session", "lead": "Ninety minutes, with a break after the demo.", "active": 2,
         "items": [{"title": "Your priorities for the year"}, {"title": "What we heard from the sites"},
                   {"title": "A live look at the console"}, {"title": "Pilot scope and timing"},
                   {"title": "Questions"}]},
        {"headline": "What we will cover this morning", "lead": "Stop us at any point. The order can change.",
         "items": ["Why the estate costs more each year", "How traffic moves between sites today",
                   "What a single service would replace", "Security for people working from home",
                   "The pilot at nine sites", "What we need from you"]},
    ],
    ("quote", "card"): [
        {"quote": "We closed four data centres and nobody in the business noticed.",
         "name": "Sample Speaker", "role": "Head of Infrastructure"},
        {"quote": "The first week, my team stopped asking which box a rule lived on. *There was one place to look.*",
         "name": "Example Speaker", "role": "Network Operations Lead", "company": "Example Logistics", "surface": "pine",
         "size": 36, "source": _SRC},
        {"quote": "I expected the migration to take a year. We moved forty sites in eleven weeks, mostly at lunchtime, and "
                  "the only calls we had were from people asking why the video meetings had stopped freezing.",
         "name": "Placeholder Name", "role": "Chief Information Officer", "company": "Example Retail Group"},
    ],
    ("quote", "pull"): [
        {"quote": "We closed four data centres and nobody noticed.", "name": "Sample Speaker"},
        {"quote": "The first week, my team stopped asking which box a rule lived on. *There was one place to look.*",
         "name": "Example Speaker", "role": "Network Operations Lead", "company": "Example Logistics", "surface": "dark",
         "size": 44, "source": _SRC},
        {"quote": "I expected the migration to take a year. We moved forty sites in eleven weeks, mostly at lunchtime, and "
                  "the only calls we had were from people asking why the video meetings had stopped freezing.",
         "name": "Placeholder Name", "role": "Chief Information Officer and Head of Shared Services",
         "company": "Example Retail Group"},
    ],
    ("cta", "runway"): [
        {"headline": "Three steps to a decision in June",
         "steps": [{"title": "Agree the nine pilot sites"}, {"title": "Run the pilot for twelve weeks"},
                   {"title": "Review the numbers together"}],
         "ask": "Decision today: approve the pilot"},
        {"kicker": "Next steps", "headline": "What happens after today", "source": _SRC,
         "steps": [{"title": "Share the site list", "owner": "Your network team", "when": "This week",
                    "text": "Addresses, circuits and contract end dates."},
                   {"title": "Design workshop", "owner": "Cato and your architects", "when": "Week 2",
                    "text": "Half a day, on site."}],
         "ask": "We need a sponsor and a start date"},
        {"headline": "From today to the first live site",
         "steps": [{"title": "Confirm the pilot sites", "owner": "IT", "when": "Week 1",
                    "text": "Nine sites, chosen by renewal date."},
                   {"title": "Ship and install", "owner": "Cato", "when": "Week 3",
                    "text": "One box per site, plugged in locally."},
                   {"title": "Move the first users", "owner": "Both teams", "when": "Week 5",
                    "text": "Start with the IT department."},
                   {"title": "Review the results", "owner": "Steering group", "when": "Week 12",
                    "text": "Measured against today."}],
         "ask": "Your decision: fund the twelve-week pilot"},
    ],
}
