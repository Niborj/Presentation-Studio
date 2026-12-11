"""Plug-in kinds for meetings and working sessions (2.0): what the room said, what it decided, what to remember, and
a day in someone's working life.

poll         bars    ranked bars, each as long as its share against the leader's, the share at the tip, the leader lit
             dots    one dot per vote gathered under each label, the leader's dots lit, a key saying what a dot stands for
decisions    log     a register: numbered rows each led by a ticked Ring, the decision in headline type, owner and date
                     in their own columns at the right; an open decision (not yet agreed) has an open Ring and blank
                     fill-in rules where its owner and date will go
             cards   one card per decision, the owner and the date on a strip across its foot (blank rules when open)
takeaways    cards   large numbered cards side by side, the first (or the highlighted one) lit
             bands   full-width bands stacked down the slide, a very large numeral at the left of each
day_in_life  strip   the day as a strip from morning to night under the sun's low arc, moments flagged above and below
                     it in turn, the painful ones in an open red Ring
             dial    the moments round a twelve-hour dial at the left, the list keyed by number at the right

Every layout plans before it draws: one function measures the content and returns the geometry, `fits` asks whether
a plan exists, and the layout draws the plan. A kind's own layout (bars, log, cards, strip) holds anything inside the
kind's limits; its second layout hands back what it cannot hold.
"""
from __future__ import annotations

import math
import re

from .. import fx, living, textfit
from ..canvas import plain
from .base import BOTTOM, CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"
TOP = 2.2                            # content starts here, under a headline of up to two lines


# ================================================================== shared pieces
def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _n_lines(text: str, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72))


def _lh(n: int, role: str, pt: float, ls: float = 1.15) -> float:
    return textfit.text_height_pt(n, role, pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _floor(spec: dict) -> float:
    """Where content ends: a little higher when a source line sits under it."""
    return 6.3 if spec.get("source") else BOTTOM - 0.05


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _cell(c, *a, **kw):
    """A figure or a short field (a count, an owner, a date) set as text: marked tabular, as a native table's cells are,
    so the density check counts the prose around it."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _hairline(c, x: float, y: float, length: float, *, name: str, vertical: bool = False, alpha: int = 60,
              color: str | None = None, container: int | None = None):
    """A rule that fades out at both ends (never a flat line): from (x, y) rightwards, or downwards if `vertical`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 14, alpha), (col, 86, alpha), (col, 100, 0)]
    box = (x - 0.008, y, 0.016, length) if vertical else (x, y - 0.008, length, 0.016)
    el = c.shape("rect", *box, name=name, role="decor", overlap_ok=True, fill_raw=fx.linear(stops, 90 if vertical else 0),
                 line_raw=NOLINE)
    el.container = container
    return el


def _open(name: str, spec: dict, ctx: Ctx, variant: str | None = None):
    rec = ctx.deck.add(name, "Title Only")
    if variant:
        rec.meta["variant"] = variant
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    return rec, c, m, head


def _top(head) -> float:
    """Where content may start: under the headline, never above the grid's content top."""
    return max(TOP, (head.y + head.text_h + 0.38) if head is not None else TOP)


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v).replace(",", "").replace("%", "").replace("−", "-").strip()
    try:
        return float(t)
    except ValueError:
        return None


def _fmt(v: float) -> str:
    return f"{int(round(v)):,}" if abs(v - round(v)) < 1e-9 else f"{v:,.1f}"


def _words(spec: dict, base: dict) -> dict:
    """The few words a layout sets itself. `words: {...}` in the spec replaces any of them (another language, a house
    term)."""
    w = spec.get("words") if isinstance(spec.get("words"), dict) else {}
    return {k: str(w.get(k) or v) for k, v in base.items()}


def _tick_pen(cx: float, cy: float, d: float):
    """A tick mark centred in a circle of diameter d, as an open stroke."""
    from ..glyphs import Pen
    s = d * 0.5
    return Pen().move((cx - 0.42 * s, cy + 0.02 * s)).line((cx - 0.12 * s, cy + 0.32 * s)).line((cx + 0.45 * s, cy - 0.3 * s))


def _ticked_ring(c, cx: float, cy: float, d: float, *, name: str, on_lit: bool = False, container: int | None = None):
    """The Ring with a tick drawn inside it: agreed, done. Lit on a lit card (white), else in the deck's light."""
    from ..glyphs import stroke
    col = WHITE if on_lit else _lit(c)
    ring = c.ring(cx, cy, d, name=name, color=col, thickness=0.12, role="diagram")[0]
    ring.container = container
    w = max(1.6, d * 6.2)
    tick = stroke(c, _tick_pen(cx, cy, d), name=f"{name} Tick", color=col, width=w, role="decor",
                  gradient=[(col, 0, None), (col, 100, None)], angle=0)
    tick.container = ring.id
    return ring, tick


def _open_ring(c, cx: float, cy: float, d: float, *, name: str, on_lit: bool = False, container: int | None = None):
    """The Ring with nothing inside it: a decision still open. Quieter than the ticked Ring beside it."""
    ring = c.ring(cx, cy, d, name=name, color=WHITE if on_lit else _lit(c), alpha=None if on_lit else 62, thickness=0.12,
                  role="diagram")[0]
    ring.container = container
    return ring


def _fill_rule(c, x: float, y: float, length: float, *, name: str, on_lit: bool = False, container: int | None = None):
    """A blank to fill in (an owner, a date): a native rule the room writes on. Underscores typed as text read as a
    line struck through the words; this is a shape, so nothing runs through any text."""
    col = WHITE if on_lit else c.s["text_secondary"]
    a0, a1 = (80, 55) if on_lit else (70, 42)
    el = c.shape("rect", x, y - 0.011, length, 0.022, name=name, role="decor", overlap_ok=True,
                 fill_raw=fx.linear([(col, 0, a0), (col, 100, a1)], 0), line_raw=NOLINE)
    el.container = container
    return el


# ================================================================== poll
def _poll(spec: dict) -> dict:
    """The votes as numbers: each option's value, its share of the room and whether it leads. A value written with %
    is a share already; otherwise values are counts, shared out over `total` (how many answered) when it is given
    and at least the largest count, else over the votes cast."""
    raw = [v for v in (spec.get("votes") or []) if isinstance(v, dict)]
    pct = any("%" in str(v.get("value", "")) for v in raw)
    items = []
    for i, v in enumerate(raw):
        n = _num(v.get("value"))
        items.append({"i": i, "label": str(v.get("label") or "").strip(), "value": max(0.0, n or 0.0)})
    total = _num(spec.get("total"))
    total = total if total and total > 0 else None
    cast = sum(it["value"] for it in items)
    top = max((it["value"] for it in items), default=0.0)
    over = total if (total and not pct and total >= top) else cast
    for it in items:
        it["share"] = it["value"] if pct else (100.0 * it["value"] / over if over else 0.0)
        it["lead"] = top > 0 and it["value"] == top
    words = _words(spec, {"asked": "We asked", "answered": "answered", "dot": "One dot", "about": "about", "in_all": "in all"})
    unit = str(spec.get("unit") or "votes").strip() or "votes"
    return {"items": items, "pct": pct, "total": total, "cast": cast, "unit": unit, "words": words,
            "question": str(spec.get("question") or "").strip(), "tie": sum(1 for it in items if it["lead"]) > 1}


def _share_text(s: float) -> str:
    return "<1%" if 0 < s < 0.5 else f"{int(round(s))}%"


def _unit(P: dict, v: float) -> str:
    u = P["unit"]
    return u[:-1] if abs(v - 1) < 1e-9 and u.endswith("s") and len(u) > 2 else u


def _count_text(P: dict, v: float) -> str | None:
    return None if P["pct"] else f"{_fmt(v)} {_unit(P, v)}"


def _total_block(P: dict) -> tuple[str, str] | None:
    """(number, caption) for how many answered, or None when the slide does not say."""
    if P["total"]:
        return _fmt(P["total"]), P["words"]["answered"]
    if not P["pct"] and P["cast"]:
        return _fmt(P["cast"]), P["unit"]
    return None


def _poll_head_plan(P: dict, w: float = CW) -> dict | None:
    """The question band over a poll: a small tag, the question (two lines at most) and, at the right, how many
    answered. None when the spec gives neither a question nor a total worth showing."""
    tot = _total_block(P)
    q = P["question"]
    if not q and not tot:
        return None
    t_pt = 32
    tot_w = (max(_one_line(tot[0], "headline", t_pt), _one_line(tot[1], "body", 13)) + 0.1) if tot else 0.0
    qw = w - (tot_w + 0.6 if tot else 0.0)
    q_pt, q_n = 20, 0
    if q:
        # one line when a point or two buys it (the band stays shallow and leaves the room to the answers)
        one = next((pt for pt in (21, 20, 19) if _n_lines(q, "body_semibold", pt, qw) == 1), None)
        if one:
            q_pt, q_n = one, 1
        else:
            for q_pt in (21, 20, 19, 18, 17, 16):
                q_n = _n_lines(q, "body_semibold", q_pt, qw)
                if q_n <= 2:
                    break
            q_n = min(q_n, 2)
    qh = (0.3 + _lh(q_n, "body_semibold", q_pt, 1.12)) if q else 0.0
    th = (_lh(1, "headline", t_pt, 0.9) + 0.05 + 0.24) if tot else 0.0
    return {"q": q, "q_pt": q_pt, "q_n": q_n, "qw": qw, "tot": tot, "t_pt": t_pt, "tot_w": tot_w,
            "h": max(qh, th)}


def _poll_head(c, m, H: dict | None, P: dict, y: float, *, delay: int = 0) -> float:
    """Draw the question band at y; returns where the rows may start."""
    if H is None:
        return y
    els = []
    if H["q"]:
        els.append(c.text(L, y, H["qw"], 0.24, P["words"]["asked"].upper(), name="Poll Question Tag", size=10.5,
                          font_role="body_semibold", color=c.accent_text, spacing=1.6, fit=False, autofit=False))
        els.append(c.text(L, y + 0.3, H["qw"], _lh(H["q_n"], "body_semibold", H["q_pt"], 1.12) + 0.04, H["q"],
                          name="Poll Question", size=H["q_pt"], min_size=min(H["q_pt"], 14), font_role="body_semibold",
                          line_spacing=1.12, max_lines=2))
    tot = None
    if H["tot"]:
        x = R - H["tot_w"] if H["q"] else L
        al = "r" if H["q"] else "l"
        vh = _lh(1, "headline", H["t_pt"], 0.9) + 0.05
        ty = y + max(0.0, H["h"] - vh - 0.24)
        tot = _cell(c, x, ty, H["tot_w"], vh, H["tot"][0], name="Poll Total", size=H["t_pt"], min_size=H["t_pt"],
                    font_role="headline", number=True, align=al, max_lines=1, line_spacing=0.9, autofit=False,
                    balance=False)
        els.append(_cell(c, x, ty + vh, H["tot_w"], 0.24, H["tot"][1], name="Poll Total Caption", size=13, min_size=12,
                         color=c.s["text_secondary"], align=al, max_lines=1, autofit=False, balance=False))
    rule = _hairline(c, L, y + H["h"] + 0.22, CW, name="Poll Question Rule", alpha=50)
    m.stagger(els, "fade", first="after" if not delay else "with", gap=90, dur=400)
    m.add(tot, "zoom_fade", "with", delay=delay + 150, dur=500, scale_from=0.85)
    m.add(rule, "wipe", "with", direction="left", delay=delay + 200, dur=500)
    return y + H["h"] + 0.5


# (label pt, bar height, share pt, count pt), largest first; a poll of n options starts at _BAR_START[n]
_BAR_SIZES = ((26, 0.62, 50, 17), (24, 0.54, 44, 16), (22, 0.46, 38, 15), (20, 0.4, 34, 14), (19, 0.34, 30, 13.5),
              (18, 0.3, 27, 13), (17, 0.27, 24, 12.5), (16, 0.24, 22, 12), (15, 0.22, 20, 11.5), (14, 0.2, 18, 11))
_BAR_START = {1: 0, 2: 0, 3: 1, 4: 2, 5: 3, 6: 4}
SIDE_W = 3.45                        # the question's column at the left of the bars


def _side_plan(P: dict, room: float) -> dict | None:
    """The question in a column at the left: a small tag, the question at the largest size that fits, a rule and how
    many answered. None when the poll has no question."""
    q = P["question"]
    if not q:
        return None
    tot = _total_block(P)
    t_pt = 44
    th = (0.32 + _lh(1, "headline", t_pt, 0.9) + 0.06 + 0.26) if tot else 0.0
    for q_pt in (24, 22, 21, 20, 19, 18, 17, 16, 15):
        q_n = _n_lines(q, "body_semibold", q_pt, SIDE_W)
        qh = _lh(q_n, "body_semibold", q_pt, 1.12)
        need = 0.32 + qh + th
        if q_n <= 6 and need <= room:
            return {"q": q, "q_pt": q_pt, "q_n": q_n, "qh": qh, "tot": tot, "t_pt": t_pt, "th": th, "h": need}
    return {"q": q, "q_pt": 15, "q_n": q_n, "qh": qh, "tot": tot, "t_pt": t_pt, "th": th, "h": need, "tight": True}


def _bars_plan(spec: dict, P: dict | None = None):
    """Rows of ranked bars and their type sizes: the largest at which the question's column and every row fit. The last
    step is returned even when tight (`ok` false): the kind's own layout has nowhere to hand the slide."""
    P = _poll(spec) if P is None else P
    items = sorted(P["items"], key=lambda it: -it["value"])        # ranked; ties keep the order they were given
    n = len(items)
    if not n:
        return None
    room = _floor(spec) - TOP
    S = _side_plan(P, room)
    x0 = L + (SIDE_W + 0.6 if S else 0.0)
    aw = R - x0
    tot = _total_block(P)
    foot_h = 0.46 if (tot and not S) else 0.0
    vmax = max(it["value"] for it in items) or 1.0
    plan = None
    for l_pt, bh, s_pt, c_pt in _BAR_SIZES[_BAR_START.get(n, 4):]:
        sw = max(_one_line(_share_text(it["share"]), "headline", s_pt) for it in items)
        cnt = [_count_text(P, it["value"]) for it in items]
        cw_ = max((_one_line(t, "body", c_pt) for t in cnt if t), default=0.0)
        reserve = 0.2 + sw + (0.14 + cw_ if cw_ else 0.0) + 0.05
        tw = aw - reserve
        lab_n = max(_n_lines(it["label"] or " ", "body_semibold", l_pt, aw) for it in items)
        lab_h = _lh(lab_n, "body_semibold", l_pt, 1.1)
        sh = _lh(1, "headline", s_pt, 0.9) + 0.04
        bar_zone = max(bh, sh - 0.06)
        row_h = lab_h + 0.08 + bar_zone
        gap_min = 0.14 if n >= 5 else 0.24
        need = n * row_h + (n - 1) * gap_min + foot_h
        ok = lab_n <= 2 and need <= room + 1e-6 and tw >= 4.0 and not (S and S.get("tight"))
        plan = {"P": P, "items": items, "n": n, "room": room, "S": S, "x0": x0, "aw": aw, "foot_h": foot_h, "tot": tot,
                "l_pt": l_pt, "bh": bh, "s_pt": s_pt, "c_pt": c_pt, "sw": sw, "cw": cw_, "tw": tw, "lab_h": lab_h,
                "sh": sh, "bar_zone": bar_zone, "row_h": row_h, "gap_min": gap_min, "need": need, "vmax": vmax, "ok": ok}
        if ok:
            break
    return plan


@kind("poll", group="data",
      purpose="Show what the room said: the answers to one question, each option's share, the leader lit.",
      use_when="A workshop, session readout or survey result. 2-6 options, each a `label` and a `value` (a count of "
               "votes, or a share written with %); optional `question` and `total` (how many answered).",
      required=["headline", "votes"], optional=["kicker", "question", "total", "unit", "words", "source"],
      limits={"votes": [2, 6], "label_words": 8, "question_words": 22},
      motion="The question lands first; the bars grow from the left in rank order and each share arrives at its tip. "
             "A sweep of light keeps crossing the leader's bar.",
      original="bars", signature={"votes"}, aliases=("survey", "show_of_hands"))
def poll(spec: dict, ctx: Ctx):
    """Ranked bars, each as long as its share against the leader's, with the share set at the tip and the count beside
    it; the leader's bar is lit and a sweep of light crosses it. For a show of hands or a survey question with two to
    six answers; the question and how many answered stand in a column at the left."""
    rec, c, m, head = _open("poll", spec, ctx)
    P = _poll(spec)
    P["items"] = clamp_items(P["items"], 2, 6, ctx, "poll.votes")
    p = _bars_plan(spec, P)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    items, n, l_pt, bh, s_pt, c_pt, S, x0 = (p[k] for k in ("items", "n", "l_pt", "bh", "s_pt", "c_pt", "S", "x0"))
    floor = _floor(spec)
    top = TOP
    room = floor - top
    cap = 0.62 if n <= 3 else 0.4
    gap = p["gap_min"] if n == 1 else min(cap, p["gap_min"] + max(0.0, room - p["need"]) / (n - 1))
    rows_h = n * p["row_h"] + (n - 1) * gap + p["foot_h"]
    group = max(rows_h, S["h"] if S else 0.0)
    y0 = top + max(0.0, (room - group) / 2 - 0.08)
    lit, brand = _lit(c), c.s["brand"]
    sh = p["sh"]

    # ---- the question, in a column at the left
    side = []
    if S:
        sy = y0 + max(0.0, (group - S["h"]) / 2) if rows_h > S["h"] else y0
        side.append(c.text(L, sy, SIDE_W, 0.24, P["words"]["asked"].upper(), name="Poll Question Tag", size=10.5,
                           font_role="body_semibold", color=c.accent_text, spacing=1.6, fit=False, autofit=False))
        side.append(c.text(L, sy + 0.32, SIDE_W, S["qh"] + 0.04, S["q"], name="Poll Question", size=S["q_pt"],
                           min_size=min(S["q_pt"], 14), font_role="body_semibold", line_spacing=1.12, max_lines=6,
                           balance=False))
        if S["tot"]:
            ry = sy + 0.32 + S["qh"] + 0.22
            side.append(_hairline(c, L, ry, 1.2, name="Poll Question Rule", alpha=70, color=lit))
            vh = _lh(1, "headline", S["t_pt"], 0.9) + 0.06
            side.append(_cell(c, L, ry + 0.12, SIDE_W, vh, S["tot"][0], name="Poll Total", size=S["t_pt"], min_size=S["t_pt"],
                              font_role="headline", number=True, max_lines=1, line_spacing=0.9, autofit=False, balance=False))
            side.append(_cell(c, L, ry + 0.12 + vh, SIDE_W, 0.26, S["tot"][1], name="Poll Total Caption", size=14,
                              min_size=12, color=c.s["text_secondary"], max_lines=1, autofit=False, balance=False))
        div = _hairline(c, L + SIDE_W + 0.3, y0, group, name="Poll Divider", vertical=True, alpha=45)
        side.append(div)

    # ---- the bars, ranked
    y = y0 + (max(0.0, (group - rows_h) / 2) if S else 0.0)
    made = []
    for i, it in enumerate(items):
        lead = it["lead"]
        lab = c.text(x0, y, p["aw"], p["lab_h"] + 0.04, it["label"], name=f"Vote {i + 1} Label", size=l_pt,
                     min_size=min(l_pt, 12), font_role="body_semibold", color=c.s["text"], line_spacing=1.1, max_lines=2)
        cy = y + p["lab_h"] + 0.08 + p["bar_zone"] / 2
        by = cy - bh / 2
        bw = p["tw"] * it["value"] / p["vmax"]
        bar = None
        if bw > 0.005:
            bw = max(bw, bh)                                  # a sliver still reads as a capsule, not a dash
            if lead:
                fill = fx.linear([(brand, 0, None), (lit, 100, None)], 0)
                eff = fx.effects(fx.glow(lit, 6 * living.strength(c), 34)) if c.dark else fx.effects(fx.shadow("sm", "002C28"))
            else:
                fill = fx.linear([(brand, 0, 62 if c.dark else 46), (brand, 100, 40 if c.dark else 30)], 0)
                eff = ""
            bar = c.shape("roundRect", x0, by, bw, bh, name=f"Vote {i + 1} Bar", role="diagram", adj={"adj": 50000},
                          fill_raw=fill, line_raw=NOLINE, effects_raw=eff,
                          descr=f"{plain(it['label'])}: {_share_text(it['share'])}")
        st = _share_text(it["share"])
        sw = _one_line(st, "headline", s_pt)
        sx = x0 + (bw if bar is not None else 0.0) + 0.2
        share = _cell(c, sx, cy - sh / 2, sw + 0.04, sh, st, name=f"Vote {i + 1} Share", size=s_pt, min_size=s_pt,
                      font_role="headline", number=not lead, color=c.accent_text if lead else c.s["text"], anchor="ctr",
                      max_lines=1, line_spacing=0.9, autofit=False, balance=False)
        ct = _count_text(P, it["value"])
        cnt = _cell(c, sx + sw + 0.14, cy - 0.16, p["cw"] + 0.08, 0.32, ct, name=f"Vote {i + 1} Count", size=c_pt,
                    min_size=min(c_pt, 11), color=c.s["text_secondary"], anchor="ctr", max_lines=1, autofit=False,
                    balance=False) if ct else None
        made.append((lab, bar, share, cnt, lead, (x0, by, bw, bh)))
        y += p["row_h"] + gap
    foot = None
    if p["foot_h"]:
        t = p["tot"]
        foot = _cell(c, x0, y - gap + 0.16, p["aw"], 0.3, f"{t[0]} {t[1]}" + (f" {P['words']['in_all']}" if t[1] == P["unit"] else ""),
                     name="Poll Total", size=13, min_size=12, color=c.s["text_secondary"], max_lines=1, autofit=False,
                     balance=False)

    # ---- motion: the question, then the bars in rank order
    m.stagger(side, "fade", first="after", gap=90, dur=400, level="subtle")
    for i, (lab, bar, share, cnt, lead, box) in enumerate(made):
        dl = i * 170
        m.add(lab, "fade", "after" if i == 0 else "with", delay=0 if i == 0 else dl, dur=380, level="subtle")
        m.add(bar, "wipe", "with", direction="left", delay=dl + 120, dur=650, level="subtle")
        m.add(share, "zoom_fade", "with", delay=dl + 560, dur=380, scale_from=0.7, level="subtle")
        m.add(cnt, "fade", "with", delay=dl + 640, dur=360)
    m.add(foot, "fade", "after", dur=360)
    lead_bar = next((x for x in made if x[4] and x[1] is not None), None)
    if lead_bar is not None and lead_bar[5][2] >= 1.2:
        bx, by_, bw_, bh_ = lead_bar[5]
        living.beam(c, m, bx, by_, bw_, bh_, name="Leader Sweep", delay=900 + 170 * n, t0=0.7)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ poll: dots
_DOT_SIZES = {2: ((24, 56, 16), (22, 50, 15), (20, 44, 14)), 3: ((22, 48, 15), (20, 42, 14), (19, 38, 14)),
              4: ((20, 40, 14), (19, 36, 13.5), (18, 32, 13)), 5: ((18, 34, 13), (17, 30, 12.5), (16, 28, 12)),
              6: ((17, 30, 12.5), (16, 28, 12), (15, 26, 11.5))}
_SCALES = (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000, 10000)


def _ndots(v: float, k: int) -> int:
    """Dots for a value at k per dot: rounded, and never none for a value that is not nothing."""
    return 0 if v <= 0 else max(1, int(math.floor(v / k + 0.5)))


def _dots_plan(spec: dict):
    """Columns, type sizes and the dot grid for one dot per vote (or per k votes when there are many), or None when
    the poll will not set that way: 2-6 options, labels of two lines, dots large enough to count."""
    P = _poll(spec)
    items = P["items"]
    n = len(items)
    if not 2 <= n <= 6 or n != len(spec.get("votes") or []) or any(not it["label"] for it in items):
        return None
    if not any(it["value"] > 0 for it in items):
        return None
    room = _floor(spec) - TOP
    H = _poll_head_plan(P) if P["question"] else None     # without a question, the total goes in the key
    head_h = (H["h"] + 0.5) if H else 0.0
    g = 0.42 if n <= 3 else 0.3
    cw = (CW - g * (n - 1)) / n
    vals = [it["value"] if not P["pct"] else it["share"] for it in items]
    for l_pt, s_pt, c_pt in _DOT_SIZES[n]:
        lab_n = max(_n_lines(it["label"], "body_semibold", l_pt, cw) for it in items)
        if lab_n > 2:
            continue
        lab_h = _lh(lab_n, "body_semibold", l_pt, 1.1)
        cnt = [_count_text(P, it["value"]) for it in items]
        if any(t and _one_line(_share_text(it["share"]), "headline", s_pt) + 0.14 + _one_line(t, "body", c_pt) > cw
               for t, it in zip(cnt, items)):
            continue
        sh = _lh(1, "headline", s_pt, 0.9) + 0.04
        block = lab_h + 0.1 + sh + 0.24
        legend_h = 0.5
        avail = room - head_h - block - legend_h
        if avail < 0.9:
            continue
        for k in _SCALES:
            dots = [_ndots(v, k) for v in vals]
            mx = max(dots)
            if mx > 160:
                continue
            fit_cols = max(1, int(cw // 0.2))
            mcols = max(1, min(fit_cols, round(math.sqrt(mx * cw / avail))))
            rows = math.ceil(mx / mcols)
            pitch = min(cw / mcols, avail / rows, 0.78)
            if pitch / 1.32 < 0.15:
                continue
            exact = all(abs(v / k - round(v / k)) < 1e-9 for v in vals)
            return {"P": P, "items": items, "n": n, "g": g, "cw": cw, "l_pt": l_pt, "s_pt": s_pt, "c_pt": c_pt,
                    "lab_h": lab_h, "sh": sh, "block": block, "legend_h": legend_h, "H": H, "head_h": head_h, "k": k,
                    "dots": dots, "mcols": mcols, "rows": rows, "pitch": pitch, "d": pitch / 1.32, "exact": exact,
                    "room": room}
    return None


def _dots_path(pts: list, r: float, w: float, h: float) -> str:
    """One <a:path> drawing every dot as a closed circle (EMU of the shape box)."""
    from ...core import emu
    re_ = emu(r)
    parts = []
    for x, y in pts:
        cx, cy = emu(x), emu(y)
        parts.append(f'<a:moveTo><a:pt x="{cx + re_}" y="{cy}"/></a:moveTo>'
                     f'<a:arcTo wR="{re_}" hR="{re_}" stAng="0" swAng="21600000"/><a:close/>')
    return f'<a:path w="{emu(w)}" h="{emu(h)}">{"".join(parts)}</a:path>'


@form("poll", "dots", original="bars", fits=lambda s: _dots_plan(s) is not None)
def poll_dots(spec: dict, ctx: Ctx):
    """One dot per vote, gathered in a cluster under each answer in the order they were offered, so the room's
    weight shows as mass; the leader's dots are lit. When there are many votes a dot stands for several, and the key
    under the clusters says how many."""
    p = _dots_plan(spec)
    if p is None:
        return hand_back("poll", spec, ctx, "poll 'dots' holds 2-6 answers with labels of two lines and some votes cast; "
                         "drawn as bars")
    rec, c, m, head = _open("poll", spec, ctx, "dots")
    P, items, n, cw, g = p["P"], p["items"], p["n"], p["cw"], p["g"]
    floor = _floor(spec)
    top = max(TOP, _top(head) - 0.18)
    room = floor - top
    pitch, d, mcols = p["pitch"], p["d"], p["mcols"]
    grid_h = p["rows"] * pitch
    total = p["head_h"] + p["block"] + grid_h + p["legend_h"]
    y = top + max(0.0, (room - total) / 2 - 0.1)
    y = _poll_head(c, m, p["H"], P, y)
    lit, brand = _lit(c), c.s["brand"]
    gy = y + p["block"]
    made = []
    for i, it in enumerate(items):
        x = L + i * (cw + g)
        lab = c.text(x, y, cw, p["lab_h"] + 0.04, it["label"], name=f"Vote {i + 1} Label", size=p["l_pt"],
                     min_size=min(p["l_pt"], 12), font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False)
        sy = y + p["lab_h"] + 0.1
        st = _share_text(it["share"])
        share = _cell(c, x, sy, _one_line(st, "headline", p["s_pt"]) + 0.08, p["sh"], st, name=f"Vote {i + 1} Share",
                      size=p["s_pt"], min_size=p["s_pt"], font_role="headline", number=not it["lead"],
                      color=c.accent_text if it["lead"] else c.s["text"], max_lines=1, line_spacing=0.9, autofit=False,
                      balance=False)
        ct = _count_text(P, it["value"])
        cnt = _cell(c, x + _one_line(st, "headline", p["s_pt"]) + 0.14, sy + p["sh"] - 0.36, cw - _one_line(st, "headline", p["s_pt"]) - 0.14,
                    0.3, ct, name=f"Vote {i + 1} Count", size=p["c_pt"], min_size=min(p["c_pt"], 11),
                    color=c.s["text_secondary"], anchor="b", max_lines=1, autofit=False, balance=False) if ct else None
        k = p["dots"][i]
        cluster = None
        if k:
            rows_i = math.ceil(k / mcols)
            w_ = min(k, mcols) * pitch
            h_ = rows_i * pitch
            pts = [((j % mcols) * pitch + pitch / 2, (j // mcols) * pitch + pitch / 2) for j in range(k)]
            if it["lead"]:
                fill = fx.shade_fill(lit)
                eff = fx.effects(fx.glow(lit, 3.5 * living.strength(c), 34)) if c.dark else fx.effects(fx.shadow("sm", "002C28"))
            else:
                fill = fx.shade_fill(brand, 58 if c.dark else 42)
                eff = ""
            cluster = c.custom_shape(x, gy, w_, h_, _dots_path(pts, d / 2, w_, h_), name=f"Vote {i + 1} Dots",
                                     role="diagram", fill_raw=fill, line_raw=NOLINE, effects_raw=eff,
                                     descr=f"{plain(it['label'])}: {k} dots")
        made.append((lab, share, cnt, cluster))
    # the key: what one dot stands for, and how many in all
    w = P["words"]
    k = p["k"]
    unit1 = _unit(P, 1.0)
    if P["pct"]:
        what = f"{w['dot']} = {k}%" if p["exact"] else f"{w['dot']} = {w['about']} {k}%"
    else:
        what = f"{w['dot']} = {_fmt(k)} {_unit(P, k)}" if p["exact"] else f"{w['dot']} = {w['about']} {_fmt(k)} {_unit(P, k)}"
    tot = _total_block(P)
    if tot and not p["H"]:
        what += f"  ·  {tot[0]} {tot[1]}" + (f" {w['in_all']}" if tot[1] == P["unit"] else "")
    ly = gy + grid_h + 0.24
    kd = min(0.2, d)
    key_dot = c.shape("ellipse", L, ly + 0.15 - kd / 2, kd, kd, name="Dot Key Mark", role="decor", overlap_ok=True,
                      fill_raw=fx.shade_fill(brand, 58 if c.dark else 42), line_raw=NOLINE)
    key = _cell(c, L + kd + 0.12, ly, CW - kd - 0.12, 0.3, what, name="Dot Key", size=12.5, min_size=11,
                color=c.s["text_secondary"], anchor="ctr", max_lines=1, autofit=False, balance=False)
    del unit1
    for i, (lab, share, cnt, cluster) in enumerate(made):
        dl = i * 160
        m.add(lab, "fade", "after" if i == 0 else "with", delay=0 if i == 0 else dl, dur=380, level="subtle")
        m.add(share, "zoom_fade", "with", delay=dl + 120, dur=420, scale_from=0.75, level="subtle")
        m.add(cnt, "fade", "with", delay=dl + 200, dur=360)
        m.add(cluster, "wipe", "with", direction="top", delay=dl + 260, dur=700, level="subtle")
    m.add(key_dot, "fade", "after", dur=300)
    m.add(key, "fade", "with", delay=60, dur=360)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== decisions
def _decisions(spec: dict) -> list[dict]:
    """The decisions as written. `open: true` on a decision says it is not agreed yet; `open: true` on the slide makes
    every decision open (a blank log the room fills in), unless a decision says `open: false`."""
    out = []
    every = spec.get("open") is True
    for d in spec.get("decisions") or []:
        if isinstance(d, str):
            d = {"title": d}
        if not isinstance(d, dict):
            continue
        out.append({"title": str(d.get("title") or "").strip(), "by": str(d.get("by") or "").strip(),
                    "when": str(d.get("when") or "").strip(), "text": str(d.get("text") or "").strip(),
                    "hl": bool(d.get("highlight")), "open": bool(d.get("open")) if "open" in d else every})
    return out


_BLANK_BY, _BLANK_WHEN = 1.7, 1.2     # the width of a blank owner and a blank date: room to write a name, a date


def _dec_words(spec: dict) -> dict:
    return _words(spec, {"decision": "Decision", "note": "Note", "owner": "Owner", "when": "When",
                         "unassigned": "Unassigned", "no_date": "No date"})


# (title pt, text pt, ring diameter), largest first; a log of n decisions starts at _LOG_START[n]
_LOG_SIZES = ((28, 17, 0.62), (26, 16, 0.56), (24, 15, 0.52), (22, 14.5, 0.48), (20, 14, 0.44), (19, 13.5, 0.42),
              (18, 13, 0.4), (17, 12.5, 0.38), (16, 12, 0.36), (15, 11.5, 0.34))
_LOG_START = {1: 0, 2: 0, 3: 1, 4: 2, 5: 3, 6: 4}


def _log_plan(spec: dict, items: list[dict] | None = None):
    """Columns and type sizes for the register: the largest sizes at which every row holds its title (two lines),
    its note and its owner and date. Notes sit under their titles while the rows have the height; a long log sets
    them in a column of their own beside the titles. The last step is returned when nothing fits (`ok` false): the
    kind's own layout has nowhere to hand the slide."""
    items = _decisions(spec) if items is None else items
    n = len(items)
    if not n:
        return None
    words = _dec_words(spec)
    room = _floor(spec) - TOP
    # an open decision is still to be filled in: both columns show, its owner and date as blank rules to write on
    blank_by = any(d["open"] and not d["by"] for d in items)
    blank_when = any(d["open"] and not d["when"] for d in items)
    has_by = any(d["by"] for d in items) or blank_by
    has_when = any(d["when"] for d in items) or blank_when
    has_text = any(d["text"] for d in items)
    plan = None
    for mode in (("stack", "side") if has_text else ("stack",)):
        for t_pt, b_pt, d in _LOG_SIZES[_LOG_START.get(n, 4):]:
            f_pt = max(12.0, min(b_pt, 15.0))
            by_w = (max([_one_line(d_["by"] or words["unassigned"], "body_semibold", f_pt) for d_ in items
                         if d_["by"] or not d_["open"]] or [0.0]) + 0.1) if has_by else 0.0
            by_w = min(2.6, max(by_w, _BLANK_BY if blank_by else 0.0,
                                _one_line(words["owner"].upper(), "body_semibold", 10.5, 1.2) + 0.1)) if has_by else 0.0
            wh_w = (max([_one_line(d_["when"] or words["no_date"], "body", f_pt) for d_ in items
                         if d_["when"] or not d_["open"]] or [0.0]) + 0.1) if has_when else 0.0
            wh_w = min(2.0, max(wh_w, _BLANK_WHEN if blank_when else 0.0,
                                _one_line(words["when"].upper(), "body_semibold", 10.5, 1.2) + 0.1)) if has_when else 0.0
            num_w = _one_line("00", "body_semibold", 14) + 0.2
            tx = L + d + 0.28 + num_w
            right = (by_w + 0.4 if has_by else 0.0) + (wh_w + 0.4 if has_when else 0.0)
            span = R - right - tx
            if mode == "side":
                tw = span * 0.54
                nw = span - tw - 0.4
                nx = tx + tw + 0.4
            else:
                tw, nw, nx = span, span, tx
            if tw < 3.2:
                continue
            t_n = max(_n_lines(d_["title"], "headline", t_pt, tw) for d_ in items)
            x_max = 3 if (n <= 3 or mode == "side") else 2
            b_n = max((_n_lines(d_["text"], "body", b_pt, nw) for d_ in items if d_["text"]), default=0)
            by_n = max((_n_lines(d_["by"], "body_semibold", f_pt, by_w) for d_ in items if d_["by"]), default=1)
            ths = [_lh(_n_lines(d_["title"], "headline", t_pt, tw), "headline", t_pt, 1.0) for d_ in items]
            nhs = [_lh(_n_lines(d_["text"], "body", b_pt, nw), "body", b_pt, 1.15) if d_["text"] else 0.0 for d_ in items]
            blocks = [(th + (0.08 + nh if nh else 0.0)) if mode == "stack" else max(th, nh) for th, nh in zip(ths, nhs)]
            pad = 0.24 if n <= 3 else (0.16 if n <= 4 else 0.1)
            row_h = max(max(blocks), d, _lh(by_n, "body_semibold", f_pt)) + 2 * pad
            head_h = 0.4
            need = head_h + n * row_h
            ok = t_n <= 2 and b_n <= x_max and by_n <= 2 and need <= room + 1e-6
            plan = {"items": items, "n": n, "words": words, "room": room, "t_pt": t_pt, "b_pt": b_pt, "f_pt": f_pt,
                    "d": d, "num_w": num_w, "tx": tx, "tw": tw, "nx": nx, "nw": nw, "mode": mode, "by_w": by_w,
                    "wh_w": wh_w, "has_by": has_by, "has_when": has_when, "ths": ths, "nhs": nhs, "blocks": blocks,
                    "pad": pad, "row_h": row_h, "head_h": head_h, "need": need, "ok": ok}
            if ok:
                return plan
    return plan


@kind("decisions", group="narrative",
      purpose="Record what a session decided: each decision in plain words, who owns it and by when.",
      use_when="The end of a workshop, steering meeting or working session. 2-6 decisions, each a `title` with an "
               "optional `by` (owner), `when` and a line of `text`; `highlight: true` lights the one that matters most. "
               "A decision not agreed yet takes `open: true`: it draws an open Ring with no tick, and any owner or date "
               "it lacks as a blank rule to write on. `open: true` on the slide opens every decision: a blank log the "
               "room fills in during the session (leave `by` and `when` out; never type underscores).",
      required=["headline", "decisions"], optional=["open", "kicker", "words", "source"],
      limits={"decisions": [2, 6], "title_words": 12, "text_words": 20, "by_words": 4, "when_words": 3},
      motion="Rows land one after another; each Ring's tick draws as its row arrives, as if the decision were being "
             "signed off. An open decision's blank rules draw in where the tick would.",
      original="log", signature={"decisions"}, aliases=("decision_log", "agreed_actions"))
def decisions(spec: dict, ctx: Ctx):
    """A register of what was decided: numbered rows each led by a ticked Ring, the decision in headline type with any
    note under it, and the owner and the date in their own columns at the right. For the close of a working session
    or a steering meeting; a highlighted decision stands on a lit band."""
    from .signature import feature_panel
    rec, c, m, head = _open("decisions", spec, ctx)
    items = clamp_items(_decisions(spec), 2, 6, ctx, "decisions.decisions")
    p = _log_plan(spec, items)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    n, words, t_pt, b_pt, f_pt, d = (p[k] for k in ("n", "words", "t_pt", "b_pt", "f_pt", "d"))
    floor = _floor(spec)
    room = floor - TOP
    rh = min(p["row_h"] * (1.18 if n <= 3 else 1.08), (room - p["head_h"]) / n)
    rh = max(rh, p["row_h"])
    group = p["head_h"] + n * rh
    y0 = TOP + max(0.0, (room - group) / 2 - 0.1)
    lit = _lit(c)
    wx = R - p["wh_w"] if p["has_when"] else R
    bx = (wx - 0.4 - p["by_w"]) if p["has_when"] else R - p["by_w"]
    heads = [c.text(p["tx"], y0, 3.0, 0.24, words["decision"].upper(), name="Log Decision Label", size=10.5,
                    font_role="body_semibold", color=c.accent_text, spacing=1.2, fit=False, autofit=False)]
    if p["mode"] == "side":
        heads.append(c.text(p["nx"], y0, p["nw"], 0.24, words["note"].upper(), name="Log Note Label", size=10.5,
                            font_role="body_semibold", color=_caption(c), spacing=1.2, fit=False, autofit=False))
    if p["has_by"]:
        heads.append(c.text(bx, y0, p["by_w"], 0.24, words["owner"].upper(), name="Log Owner Label", size=10.5,
                            font_role="body_semibold", color=_caption(c), spacing=1.2, fit=False, autofit=False))
    if p["has_when"]:
        heads.append(c.text(wx, y0, p["wh_w"], 0.24, words["when"].upper(), name="Log When Label", size=10.5,
                            font_role="body_semibold", color=_caption(c), spacing=1.2, fit=False, autofit=False))
    hl = next((i for i, d_ in enumerate(items) if d_["hl"]), None)
    made = []
    y = y0 + p["head_h"]
    for i, it in enumerate(items):
        on_lit = i == hl
        band = feature_panel(c, L - 0.16, y + 0.04, CW + 0.32, rh - 0.08, name=f"Decision {i + 1} Band") if on_lit else None
        on = {"container": band.id} if band is not None else {}
        rule = _hairline(c, L, y, CW, name=f"Decision {i + 1} Rule", alpha=55) if not on_lit and (i == 0 or i - 1 != hl) else None
        cy = y + rh / 2
        if it["open"]:
            ring, tick = _open_ring(c, L + d / 2, cy, d, name=f"Decision {i + 1} Ring", on_lit=on_lit,
                                    container=band.id if band is not None else None), None
        else:
            ring, tick = _ticked_ring(c, L + d / 2, cy, d, name=f"Decision {i + 1} Ring", on_lit=on_lit,
                                      container=band.id if band is not None else None)
        bh = p["blocks"][i]
        ty = cy - bh / 2
        ink = WHITE if on_lit else c.s["text"]
        num_y = (cy - p["ths"][i] / 2 if p["mode"] == "side" else ty) + max(0.0, (_lh(1, "headline", t_pt, 1.0) - 0.26) / 2)
        num = c.text(L + d + 0.28, num_y, p["num_w"], 0.28, f"{i + 1:02d}", name=f"Decision {i + 1} Number", size=14,
                     font_role="body_semibold", color=WHITE if on_lit else c.accent_text, fit=False, autofit=False,
                     balance=False, **on)
        t_h, n_h = p["ths"][i], p["nhs"][i]
        side = p["mode"] == "side"
        if side:
            ty = cy - t_h / 2
        title = c.text(p["tx"], ty, p["tw"], t_h + 0.06, it["title"], name=f"Decision {i + 1} Title", size=t_pt,
                       min_size=min(t_pt, 14), font_role="headline", color=ink, line_spacing=1.0, max_lines=2,
                       balance=not side, **on)
        text = c.text(p["nx"], (cy - n_h / 2) if side else ty + t_h + 0.08, p["nw"], n_h + 0.06, it["text"],
                      name=f"Decision {i + 1} Text", size=b_pt, min_size=min(b_pt, 10.5),
                      color=WHITE if on_lit else c.s["text_secondary"], line_spacing=1.15, max_lines=3,
                      **on) if it["text"] else None
        fields, blanks = [], []
        base = cy + _lh(1, "body", f_pt) / 2 - 0.04          # where a written owner or date would stand
        if p["has_by"] and it["open"] and not it["by"]:
            blanks.append(_fill_rule(c, bx, base, p["by_w"], name=f"Decision {i + 1} Owner Blank", on_lit=on_lit,
                                     container=band.id if band is not None else None))
        elif p["has_by"]:
            v = it["by"] or words["unassigned"]
            fh = _lh(_n_lines(v, "body_semibold", f_pt, p["by_w"]), "body_semibold", f_pt)
            fields.append(_cell(c, bx, cy - fh / 2 - 0.02, p["by_w"], fh + 0.06, v, name=f"Decision {i + 1} Owner", size=f_pt,
                                min_size=min(f_pt, 10.5), font_role="body_semibold" if it["by"] else "body",
                                color=ink if it["by"] else (WHITE if on_lit else c.s["text_secondary"]), max_lines=2, balance=False, **on))
        if p["has_when"] and it["open"] and not it["when"]:
            blanks.append(_fill_rule(c, wx, base, p["wh_w"], name=f"Decision {i + 1} When Blank", on_lit=on_lit,
                                     container=band.id if band is not None else None))
        elif p["has_when"]:
            v = it["when"] or words["no_date"]
            fields.append(_cell(c, wx, cy - 0.17, p["wh_w"], 0.34, v, name=f"Decision {i + 1} When", size=f_pt,
                                min_size=min(f_pt, 10.5), color=(WHITE if on_lit else c.s["text_secondary"]) if it["when"]
                                else (WHITE if on_lit else c.s["text_secondary"]), anchor="ctr", max_lines=1, autofit=False,
                                balance=False, **on))
        made.append((band, rule, ring, tick, num, title, text, fields, blanks))
        y += rh
    last = _hairline(c, L, y, CW, name="Log End Rule", alpha=55) if hl != n - 1 else None
    m.stagger(heads, "fade", first="after", gap=60, dur=350)
    click = ctx.trigger == "click"
    for i, (band, rule, ring, tick, num, title, text, fields, blanks) in enumerate(made):
        trig = m.step if (click and i) else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 260
        m.add(band, "zoom_fade", trig, delay=dl, dur=520, scale_from=0.97, level="subtle")
        m.add(rule, "wipe", "with" if band is not None else trig, direction="left", delay=dl, dur=450)
        m.add(ring, "zoom_fade", "with", delay=dl + 80, dur=380, scale_from=0.5, level="subtle")
        m.add(tick, "wipe", "with", direction="left", delay=dl + 360, dur=320, level="subtle")
        m.add(num, "fade", "with", delay=dl + 120, dur=360)
        m.add(title, "fade", "with", delay=dl + 140, dur=420, level="subtle")
        m.add(text, "fade", "with", delay=dl + 240, dur=420)
        for j, e in enumerate(fields):
            m.add(e, "fade", "with", delay=dl + 300 + j * 80, dur=360)
        for j, e in enumerate(blanks):
            m.add(e, "wipe", "with", direction="left", delay=dl + 340 + j * 90, dur=380)
    m.add(last, "wipe", "with", direction="left", delay=(n - 1) * 260 + 200 if not click else 200, dur=450)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ decisions: cards
def _cards_plan(spec: dict):
    """A card per decision with its owner and date on a strip across the foot, or None when the decisions will not set
    that way: 2-6 of them, every one carrying the same of owner and date (and a note on all or none), titles of three
    lines and notes of four at most. An open decision carries both, as blanks where it has no words yet."""
    items = _decisions(spec)
    n = len(items)
    if not 2 <= n <= 6 or n != len(spec.get("decisions") or []) or any(not d["title"] for d in items):
        return None
    by = [bool(d["by"]) or d["open"] for d in items]
    wh = [bool(d["when"]) or d["open"] for d in items]
    tx = [bool(d["text"]) for d in items]
    if any(0 < sum(f) < n for f in (by, wh, tx)) or not (all(by) or all(wh)):
        return None                                    # every card says the same things, and every foot strip has words
    if sum(1 for d in items if d["hl"]) > 1:
        return None
    rows = 1 if n <= 4 else 2
    cols = math.ceil(n / rows)
    gap = 0.26
    cw = (CW - gap * (cols - 1)) / cols
    pad = 0.3 if cols <= 3 else 0.26
    d = 0.5 if rows == 1 and cols <= 3 else 0.42
    iw = cw - 2 * pad
    top = rows == 1                                    # one row: the ticked Ring stands over the words; two rows: beside them
    tw = iw if top else iw - d - 0.22
    room = _floor(spec) - TOP
    avail = room if rows == 1 else (room - gap) / 2
    sizes = {2: ((32, 18, 17), (30, 17, 16), (28, 17, 16), (26, 16, 15), (24, 15, 14)),
             3: ((26, 16, 15), (24, 16, 15), (22, 15, 14), (20, 14, 13)),
             4: ((21, 15, 13.5), (20, 14, 13), (18, 13.5, 12.5)),
             6: ((19, 13.5, 13), (18, 13, 12.5), (17, 12.5, 12), (16, 12, 12))}
    both = all(by) and all(wh)
    for t_pt, b_pt, f_pt in (sizes[cols] if rows == 1 else sizes[6]):
        t_n = max(_n_lines(x["title"], "headline", t_pt, tw) for x in items)
        b_n = max((_n_lines(x["text"], "body", b_pt, tw) for x in items if x["text"]), default=0)
        if t_n > 3 or b_n > 4:
            continue
        foot_line = max(_foot_part(x, "by", f_pt) + 0.3 + _foot_part(x, "when", f_pt) for x in items) if both else 0.0
        stacked = both and foot_line > iw
        if max(max(_foot_part(x, "by", f_pt), _foot_part(x, "when", f_pt)) for x in items) > iw:
            continue
        lh1 = _lh(1, "body", f_pt) + 0.04
        foot_h = (0.2 + 2 * lh1) if stacked else (0.2 + lh1)
        th = _lh(t_n, "headline", t_pt, 1.02)
        bh = _lh(b_n, "body", b_pt, 1.18) if b_n else 0.0
        need = pad + ((d + 0.2 + th) if top else max(d, th)) + (0.12 + bh if bh else 0.0) + 0.24 + foot_h + 0.12
        if need <= avail + 1e-6:
            return {"items": items, "n": n, "rows": rows, "cols": cols, "gap": gap, "cw": cw, "pad": pad, "iw": iw,
                    "tw": tw, "top": top, "t_pt": t_pt, "b_pt": b_pt, "f_pt": f_pt, "th": th, "bh": bh, "foot_h": foot_h,
                    "stacked": stacked, "both": both, "lh1": lh1, "d": d, "need": need, "avail": avail, "room": room}
    return None


def _foot_part(x: dict, key: str, f_pt: float, words: dict | None = None) -> float:
    """The width one field takes on a card's foot strip: its words, or for an open decision without them a small
    label and a blank rule to write on."""
    if x[key]:
        return _one_line(x[key], "body_semibold" if key == "by" else "body", f_pt)
    if not x["open"]:
        return 0.0
    words = words or _dec_words({})
    lab = words["owner" if key == "by" else "when"].upper()
    return _one_line(lab, "body_semibold", 10.5, 1.2) + 0.16 + (1.0 if key == "by" else 0.7)


@form("decisions", "cards", original="log", fits=lambda s: _cards_plan(s) is not None)
def decisions_cards(spec: dict, ctx: Ctx):
    """One card per decision: a ticked Ring beside the decision in headline type, any note under it, and the owner
    and the date on a strip across the card's foot. For two to six decisions that each have an owner or a date; a
    highlighted decision is the one lit card."""
    from .signature import feature_panel
    p = _cards_plan(spec)
    if p is None:
        return hand_back("decisions", spec, ctx, "decisions 'cards' holds 2-6 decisions that all carry an owner or all a "
                         "date, or are all open (and a note on all or none); drawn as the log")
    rec, c, m, head = _open("decisions", spec, ctx, "cards")
    items, n, rows, cols, gap, cw, pad, iw, tw = (p[k] for k in ("items", "n", "rows", "cols", "gap", "cw", "pad", "iw", "tw"))
    floor = _floor(spec)
    room = floor - TOP
    # a card is as tall as its words, with a little air when the row is short; the words stand centred over the strip
    ch = min(p["avail"], max(p["need"], min(p["need"] + 0.45, p["avail"] * 0.62) if rows == 1 else 0.0))
    lift = (ch - p["need"]) / 2
    total = rows * ch + (rows - 1) * gap
    y0 = TOP + max(0.0, (room - total) / 2 - 0.08)
    d = p["d"]
    made = []
    for i, it in enumerate(items):
        r, k = divmod(i, cols)
        in_row = min(cols, n - r * cols)
        x0 = L + (CW - (in_row * cw + (in_row - 1) * gap)) / 2 if in_row < cols else L
        x, y = x0 + k * (cw + gap), y0 + r * (ch + gap)
        hot = it["hl"]
        card = feature_panel(c, x, y, cw, ch, name=f"Decision {i + 1} Card") if hot else c.panel(x, y, cw, ch, name=f"Decision {i + 1} Card")
        on = {"container": card.id}
        ink, sec = (WHITE, WHITE) if hot else (c.s["text"], c.s["text_secondary"])
        line1 = _lh(1, "headline", p["t_pt"], 1.02)
        if p["top"]:
            ty, ry, tx = y + lift + pad + d + 0.2, y + lift + pad + d / 2, x + pad
        else:
            ty = y + lift + pad + max(0.0, (d - line1) / 2) if p["th"] <= d else y + lift + pad
            ry, tx = (ty + line1 / 2) if p["th"] > d else y + lift + pad + d / 2, x + pad + d + 0.22
        if it["open"]:
            ring, tick = _open_ring(c, x + pad + d / 2, ry, d, name=f"Decision {i + 1} Ring", on_lit=hot,
                                    container=card.id), None
        else:
            ring, tick = _ticked_ring(c, x + pad + d / 2, ry, d, name=f"Decision {i + 1} Ring", on_lit=hot,
                                      container=card.id)
        title = c.text(tx, ty, tw, p["th"] + 0.06, it["title"], name=f"Decision {i + 1} Title", size=p["t_pt"],
                       min_size=min(p["t_pt"], 14), font_role="headline", color=ink, line_spacing=1.02, max_lines=3,
                       balance=False, **on)
        text = c.text(tx, ty + p["th"] + 0.12, tw, p["bh"] + 0.06, it["text"], name=f"Decision {i + 1} Text",
                      size=p["b_pt"], min_size=min(p["b_pt"], 10.5), color=sec, line_spacing=1.18, max_lines=4,
                      **on) if it["text"] else None
        # the foot strip: owner at the left, the date at the right (or under it when the pair is too long for one line)
        fh = p["foot_h"]
        fy = y + ch - fh - 0.12
        sx, sw = x + 0.12, cw - 0.24
        if c.relief and not hot:
            strip = c.pressed("roundRect", sx, fy, sw, fh, name=f"Decision {i + 1} Foot", adj={"adj": 30000}, overlap_ok=True,
                              container=card.id)
        else:
            # on the lit card the strip deepens the green under white words; elsewhere it is a faint wash of light
            tone = (c.s["panel"] if c.dark else c.s["text"]) if hot else (WHITE if c.dark else c.s["brand"])
            a0, a1 = (30, 18) if hot else ((8, 4) if c.dark else (9, 5))
            strip = c.shape("roundRect", sx, fy, sw, fh, name=f"Decision {i + 1} Foot", role="decor", overlap_ok=True,
                            adj={"adj": int(min(50000, c.radius() * 0.7 / fh * 100000))}, line_raw=NOLINE,
                            fill_raw=fx.linear([(tone, 0, a0), (tone, 100, a1)], 90), container=card.id)
        fields, blanks = [], []
        f_pt, lh1 = p["f_pt"], p["lh1"]
        wcol = WHITE if hot else c.accent_text
        words = _dec_words(spec)

        def lab_w(key: str) -> float:
            return _one_line(words["owner" if key == "by" else "when"].upper(), "body_semibold", 10.5, 1.2) + 0.04

        def blank(key: str, bx0: float, bx1: float, row_y: float, row_h: float, lw: float | None = None):
            """An open field: its name small, then a blank rule to the end of its room, on the line's baseline. `lw`
            starts the rule further in, so the rules of two stacked blanks begin together."""
            lab = words["owner" if key == "by" else "when"].upper()
            lw = max(lw or 0.0, lab_w(key))
            fields.append(c.text(bx0, row_y, lab_w(key) + 0.04, row_h, lab,
                                 name=f"Decision {i + 1} {'Owner' if key == 'by' else 'When'} Label", size=10.5,
                                 min_size=10.5, font_role="body_semibold", color=WHITE if hot else _caption(c, card.fill),
                                 spacing=1.2, anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False, **on))
            blanks.append(_fill_rule(c, bx0 + lw + 0.12, row_y + row_h / 2 + 0.08, max(0.4, bx1 - bx0 - lw - 0.12),
                                     name=f"Decision {i + 1} {'Owner' if key == 'by' else 'When'} Blank", on_lit=hot,
                                     container=card.id))

        if p["stacked"]:
            lw2 = max(lab_w("by"), lab_w("when")) if not (it["by"] or it["when"]) else None
            if it["by"]:
                fields.append(_cell(c, x + pad, fy + 0.1, iw, lh1, it["by"], name=f"Decision {i + 1} Owner", size=f_pt,
                                    min_size=min(f_pt, 10.5), font_role="body_semibold", color=ink, max_lines=1, autofit=False,
                                    balance=False, **on))
            elif it["open"]:
                blank("by", x + pad, x + pad + iw, fy + 0.1, lh1, lw2)
            if it["when"]:
                fields.append(_cell(c, x + pad, fy + 0.1 + lh1, iw, lh1, it["when"], name=f"Decision {i + 1} When", size=f_pt,
                                    min_size=min(f_pt, 10.5), color=wcol, max_lines=1, autofit=False, balance=False, **on))
            elif it["open"]:
                blank("when", x + pad, x + pad + min(iw, 0.62 * iw + 0.5), fy + 0.1 + lh1, lh1, lw2)
        elif it["open"] and not (it["by"] and it["when"]):
            # an open decision: what it already has in words, a blank rule for the rest
            wpart = _foot_part(it, "when", f_pt, words) if p["both"] or it["when"] else 0.0
            wx0 = x + pad + iw - wpart
            if it["by"]:
                bw = _one_line(it["by"], "body_semibold", f_pt) + 0.06
                fields.append(_cell(c, x + pad, fy, bw, fh, it["by"], name=f"Decision {i + 1} Owner", size=f_pt,
                                    min_size=min(f_pt, 10.5), font_role="body_semibold", color=ink, anchor="ctr", max_lines=1,
                                    autofit=False, balance=False, **on))
            elif p["both"] or not it["when"]:
                blank("by", x + pad, (wx0 - 0.3) if wpart else x + pad + iw, fy, fh)
            if it["when"]:
                ww = _one_line(it["when"], "body", f_pt) + 0.06
                fields.append(_cell(c, x + pad + iw - ww, fy, ww, fh, it["when"], name=f"Decision {i + 1} When", size=f_pt,
                                    min_size=min(f_pt, 10.5), color=wcol, align="r", anchor="ctr", max_lines=1,
                                    autofit=False, balance=False, **on))
            elif wpart:
                blank("when", wx0, x + pad + iw, fy, fh)
        else:
            if it["by"]:
                bw = _one_line(it["by"], "body_semibold", f_pt) + 0.06
                fields.append(_cell(c, x + pad, fy, bw, fh, it["by"], name=f"Decision {i + 1} Owner", size=f_pt,
                                    min_size=min(f_pt, 10.5), font_role="body_semibold", color=ink, anchor="ctr", max_lines=1,
                                    autofit=False, balance=False, **on))
            if it["when"]:
                ww = _one_line(it["when"], "body", f_pt) + 0.06
                wx = x + pad + iw - ww if it["by"] else x + pad
                fields.append(_cell(c, wx, fy, ww, fh, it["when"], name=f"Decision {i + 1} When", size=f_pt,
                                    min_size=min(f_pt, 10.5), color=wcol, align="r" if it["by"] else "l", anchor="ctr",
                                    max_lines=1, autofit=False, balance=False, **on))
        made.append((hot, card, ring, tick, title, text, strip, fields, blanks))
    order = [k for k, x in enumerate(made) if not x[0]] + [k for k, x in enumerate(made) if x[0]]
    click = ctx.trigger == "click"
    for j, k in enumerate(order):
        hot, card, ring, tick, title, text, strip, fields, blanks = made[k]
        trig = m.step if (hot and click) else ("after" if j == 0 or hot else "with")
        dl = 0 if trig != "with" else j * 140
        m.add(card, "zoom_fade" if hot else "float_up", trig, delay=dl, dur=620 if hot else 520, scale_from=0.94,
              offset=0.025, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl + 160, dur=380, scale_from=0.5, level="subtle")
        m.add(tick, "wipe", "with", direction="left", delay=dl + 420, dur=300, level="subtle")
        m.add(title, "fade", "with", delay=dl + 220, dur=420, level="subtle")
        m.add(text, "fade", "with", delay=dl + 300, dur=420)
        m.add(strip, "wipe", "with", direction="left", delay=dl + 320, dur=420)
        for q, e in enumerate(fields):
            m.add(e, "fade", "with", delay=dl + 420 + q * 70, dur=360)
        for q, e in enumerate(blanks):
            m.add(e, "wipe", "with", direction="left", delay=dl + 480 + q * 90, dur=380)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== takeaways
def _takeaways(spec: dict) -> list[dict]:
    out = []
    for t in spec.get("takeaways") or []:
        if isinstance(t, str):
            t = {"title": t}
        if not isinstance(t, dict):
            continue
        out.append({"title": str(t.get("title") or "").strip(), "text": str(t.get("text") or "").strip(),
                    "hl": bool(t.get("highlight"))})
    return out


def _lit_index(items: list[dict]) -> int:
    """The one lit takeaway: the highlighted one, else the first."""
    return next((i for i, t in enumerate(items) if t["hl"]), 0)


# (numeral pt, title pt, text pt), largest first, by the number of cards
_TK_CARD_SIZES = {2: ((120, 34, 19), (110, 32, 18), (100, 30, 18), (92, 28, 17), (84, 26, 16), (76, 24, 15), (68, 22, 14)),
                  3: ((104, 30, 17), (96, 28, 17), (88, 26, 16), (80, 24, 16), (72, 22, 15), (64, 20, 14), (60, 19, 13.5)),
                  4: ((88, 26, 16), (80, 24, 15.5), (72, 22, 15), (66, 21, 14.5), (60, 20, 14), (56, 18, 13.5), (52, 17, 13))}


def _tk_cards_plan(spec: dict, items: list[dict]):
    n = len(items)
    room = _floor(spec) - TOP
    gap = 0.3 if n <= 3 else 0.24
    cw = (CW - gap * (n - 1)) / n
    pad = 0.4 if n <= 2 else (0.34 if n == 3 else 0.28)
    iw = cw - 2 * pad
    has_text = any(t["text"] for t in items)
    t_max, x_max = 3, (5 if n <= 3 else 6)

    def lone_last(t, pt):
        lines = textfit.wrap(plain(t), "headline", pt, iw * 72)
        return len(lines) > 1 and len(lines[-1].split()) == 1

    plan = first = None
    for nu, t_pt, b_pt in _TK_CARD_SIZES[n]:
        nh = nu / 72 * 0.86                              # the figures' cap height, give or take
        t_n = max(_n_lines(t["title"], "headline", t_pt, iw) for t in items)
        b_n = max((_n_lines(t["text"], "body", b_pt, iw) for t in items if t["text"]), default=0)
        th = _lh(t_n, "headline", t_pt, 1.02)
        bh = _lh(b_n, "body", b_pt, 1.2) if b_n else 0.0
        need = pad + nh + 0.34 + th + ((0.16 + bh) if has_text else 0.0) + pad
        plan = {"n": n, "room": room, "gap": gap, "cw": cw, "pad": pad, "iw": iw, "nu": nu, "nh": nh, "t_pt": t_pt,
                "b_pt": b_pt, "th": th, "bh": bh, "need": need, "has_text": has_text,
                "ok": t_n <= t_max and b_n <= x_max and need <= room + 1e-6}
        if plan["ok"]:
            # four narrow cards: a step or two smaller, down to 20pt, rather than leave a heading's last word alone on
            # its line; else the largest size that fits
            if n < 4 or not any(lone_last(t["title"], t_pt) for t in items):
                return plan
            first = first or plan
            if t_pt <= 20:
                return first
    return first or plan


@kind("takeaways", group="narrative",
      purpose="Leave the room with the two to four things to remember, each big enough to read from the back.",
      use_when="The close of a talk, a workshop or a training module: 2-4 takeaways, each a short `title` with an "
               "optional line of `text`. The first is lit, or the one with `highlight: true`.",
      required=["headline", "takeaways"], optional=["kicker", "source"],
      limits={"takeaways": [2, 4], "title_words": 10, "text_words": 28},
      motion="The cards rise in reading order; the lit card arrives last on its own beat.",
      original="cards", signature={"takeaways"}, aliases=("key_takeaways", "remember_this"))
def takeaways(spec: dict, ctx: Ctx):
    """Large numbered cards side by side, one per takeaway: a big numeral, the point in headline type and a line of
    support under it. The first card, or the highlighted one, is lit."""
    from .signature import feature_panel
    rec, c, m, head = _open("takeaways", spec, ctx)
    items = clamp_items(_takeaways(spec), 2, 4, ctx, "takeaways.takeaways")
    if len(items) < 2:
        source_line(rec, spec.get("source"))
        return rec
    p = _tk_cards_plan(spec, items)
    n, gap, cw, pad, iw = (p[k] for k in ("n", "gap", "cw", "pad", "iw"))
    room = p["room"]
    ch = min(room, p["need"] + min(0.5, room - p["need"]) if p["need"] < room else room)
    y0 = TOP + max(0.0, (room - ch) / 2 - 0.08)
    lit_i = _lit_index(items)
    made = []
    for i, it in enumerate(items):
        x = L + i * (cw + gap)
        hot = i == lit_i
        card = feature_panel(c, x, y0, cw, ch, name=f"Takeaway {i + 1} Card") if hot else c.panel(x, y0, cw, ch, name=f"Takeaway {i + 1} Card")
        on = {"container": card.id}
        num_h = p["nu"] / 72 * 1.08
        numeral = c.text(x + pad - 0.04, y0 + pad - (num_h - p["nh"]) * 0.55, iw, num_h, str(i + 1),
                         name=f"Takeaway {i + 1} Numeral", size=p["nu"], min_size=p["nu"], font_role="headline",
                         color=WHITE if hot else c.accent_text, line_spacing=0.9, fit=False, autofit=False,
                         balance=False, number=not hot, **on)
        # the words sit at the foot of the card; any air the card has falls between them and the numeral
        bottom = y0 + ch - pad
        bh = p["bh"] if it["text"] else 0.0
        ty = bottom - (bh + 0.16 if p["has_text"] else 0.0) - p["th"]
        # balanced: a title that would end on a lone word (four narrow cards) shares its words out over its lines
        title = c.text(x + pad, ty, iw, p["th"] + 0.06, it["title"], name=f"Takeaway {i + 1} Title", size=p["t_pt"],
                       min_size=min(p["t_pt"], 15), font_role="headline", color=WHITE if hot else c.s["text"],
                       line_spacing=1.02, max_lines=3, **on)
        text = c.text(x + pad, ty + p["th"] + 0.16, iw, p["bh"] + 0.06, it["text"], name=f"Takeaway {i + 1} Text",
                      size=p["b_pt"], min_size=min(p["b_pt"], 10.5), color=WHITE if hot else c.s["text_secondary"],
                      line_spacing=1.2, max_lines=6, **on) if it["text"] else None
        made.append((hot, card, numeral, title, text))
    click = ctx.trigger == "click"
    order = [k for k in range(n) if k != lit_i] + [lit_i]
    for j, k in enumerate(order):
        hot, card, numeral, title, text = made[k]
        trig = m.step if (hot and click) else ("after" if j == 0 or hot else "with")
        dl = 0 if trig != "with" else j * 160
        m.add(card, "zoom_fade" if hot else "float_up", trig, delay=dl, dur=640 if hot else 520, scale_from=0.94,
              offset=0.03, level="subtle")
        m.add(numeral, "zoom_fade", "with", delay=dl + 160, dur=480, scale_from=0.7, level="subtle" if hot else "standard")
        m.add(title, "fade", "with", delay=dl + 260, dur=440)
        m.add(text, "fade", "with", delay=dl + 360, dur=440)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ takeaways: bands
_TK_BAND_SIZES = {2: ((32, 18), (30, 18), (28, 17), (26, 16)), 3: ((28, 17), (26, 16), (24, 16), (22, 15)),
                  4: ((24, 16), (23, 15.5), (22, 15), (20, 14))}


def _bands_plan(spec: dict):
    """Full-width bands, or None: 2-4 takeaways, a note on all or none, titles of two lines and notes of two (three
    in two bands) that fit the bands' height. A note sits under its title while the band has the height, else in a
    column beside it."""
    items = _takeaways(spec)
    n = len(items)
    if not 2 <= n <= 4 or n != len(spec.get("takeaways") or []) or any(not t["title"] for t in items):
        return None
    has_text = [bool(t["text"]) for t in items]
    if 0 < sum(has_text) < n or sum(1 for t in items if t["hl"]) > 1:
        return None
    has_text = all(has_text)
    room = _floor(spec) - TOP
    gap = 0.18 if n <= 3 else 0.14
    bh = min(1.9, (room - gap * (n - 1)) / n)
    nu = int(min(120, bh * 72 * 0.8))
    nw = max(_one_line(str(i + 1), "headline", nu) for i in range(n)) + 0.1
    pad = 0.36 if n <= 3 else 0.3
    col = max(nw, 0.9 if n == 4 else 1.1)
    tx = L + pad + col + 0.5
    span = R - pad - tx
    for mode in (("stack", "side") if has_text else ("stack",)):
        tw = span if mode == "stack" else span * 0.44
        xw = span if mode == "stack" else span - tw - 0.45
        xx = tx if mode == "stack" else tx + tw + 0.45
        for t_pt, b_pt in _TK_BAND_SIZES[n]:
            t_n = max(_n_lines(t["title"], "headline", t_pt, tw) for t in items)
            b_n = max((_n_lines(t["text"], "body", b_pt, xw) for t in items if t["text"]), default=0)
            th = _lh(t_n, "headline", t_pt, 1.02)
            xh = _lh(b_n, "body", b_pt, 1.18) if b_n else 0.0
            need = (th + ((0.1 + xh) if has_text else 0.0) if mode == "stack" else max(th, xh)) + 0.26
            if t_n <= 2 and b_n <= (3 if n == 2 or mode == "side" else 2) and need <= bh + 1e-6:
                return {"items": items, "n": n, "room": room, "gap": gap, "bh": bh, "nu": nu, "nw": nw, "col": col,
                        "pad": pad, "tx": tx, "tw": tw, "xx": xx, "xw": xw, "mode": mode, "t_pt": t_pt, "b_pt": b_pt,
                        "th": th, "xh": xh, "has_text": has_text}
    return None


@form("takeaways", "bands", original="cards", fits=lambda s: _bands_plan(s) is not None)
def takeaways_bands(spec: dict, ctx: Ctx):
    """Full-width bands stacked down the slide, one per takeaway, each led by a very large numeral with the point and
    its note beside it. The first band, or the highlighted one, is lit."""
    from .signature import feature_panel
    p = _bands_plan(spec)
    if p is None:
        return hand_back("takeaways", spec, ctx, "takeaways 'bands' holds 2-4 takeaways, a note on all or none, that set "
                         "in two lines a band; drawn as cards")
    rec, c, m, head = _open("takeaways", spec, ctx, "bands")
    items, n, gap, bh, pad = (p[k] for k in ("items", "n", "gap", "bh", "pad"))
    total = n * bh + (n - 1) * gap
    y0 = TOP + max(0.0, (p["room"] - total) / 2 - 0.06)
    lit_i = _lit_index(items)
    made = []
    for i, it in enumerate(items):
        y = y0 + i * (bh + gap)
        hot = i == lit_i
        band = feature_panel(c, L, y, CW, bh, name=f"Takeaway {i + 1} Band") if hot else c.panel(L, y, CW, bh, name=f"Takeaway {i + 1} Band")
        on = {"container": band.id}
        num_h = p["nu"] / 72 * 1.1
        numeral = c.text(L + pad, y + (bh - num_h) / 2, p["col"], num_h, str(i + 1), name=f"Takeaway {i + 1} Numeral",
                         size=p["nu"], min_size=p["nu"], font_role="headline", color=WHITE if hot else c.accent_text,
                         align="ctr", anchor="ctr", line_spacing=0.9, fit=False, autofit=False, balance=False, number=not hot, **on)
        rule = _hairline(c, L + pad + p["col"] + 0.25, y + 0.18, bh - 0.36, name=f"Takeaway {i + 1} Divider", vertical=True,
                         alpha=70 if hot else 50, color=WHITE if hot else None, container=band.id)
        side = p["mode"] == "side"
        block = p["th"] + ((0.1 + p["xh"]) if p["has_text"] else 0.0)
        ty = y + (bh - (p["th"] if side else block)) / 2
        title = c.text(p["tx"], ty, p["tw"], p["th"] + 0.06, it["title"], name=f"Takeaway {i + 1} Title", size=p["t_pt"],
                       min_size=min(p["t_pt"], 15), font_role="headline", color=WHITE if hot else c.s["text"],
                       line_spacing=1.02, max_lines=2, balance=not side, **on)
        text = c.text(p["xx"], (y + (bh - p["xh"]) / 2) if side else ty + p["th"] + 0.1, p["xw"], p["xh"] + 0.06,
                      it["text"], name=f"Takeaway {i + 1} Text",
                      size=p["b_pt"], min_size=min(p["b_pt"], 10.5), color=WHITE if hot else c.s["text_secondary"],
                      line_spacing=1.18, max_lines=3, **on) if it["text"] else None
        made.append((hot, band, numeral, rule, title, text))
    click = ctx.trigger == "click"
    for i, (hot, band, numeral, rule, title, text) in enumerate(made):
        trig = m.step if (click and i) else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 220
        m.add(band, "wipe", trig, direction="left", delay=dl, dur=560, level="subtle" if hot else "standard")
        m.add(numeral, "zoom_fade", "with", delay=dl + 200, dur=480, scale_from=0.6, level="subtle" if hot else "standard")
        m.add(rule, "wipe", "with", direction="top", delay=dl + 300, dur=380)
        m.add(title, "fade", "with", delay=dl + 320, dur=440)
        m.add(text, "fade", "with", delay=dl + 420, dur=440)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== day_in_life
_CLOCK = re.compile(r"^(\d{1,2})(?:[:.h](\d{2}))?\s*(?:([ap])\.?\s*m?\.?)?$")


def _hours(v) -> float | None:
    """'07:30', '7.30', '7am', '7:30 pm', '19:00', 'noon', 'midnight' as hours since midnight; None for anything
    else ('Lunch', 'Late')."""
    t = str(v or "").strip().lower()
    if t in ("noon", "midday"):
        return 12.0
    if t == "midnight":
        return 24.0
    mt = _CLOCK.match(t)
    if not mt:
        return None
    h, mi, ap = int(mt.group(1)), int(mt.group(2) or 0), mt.group(3)
    if mi >= 60 or h > 24:
        return None
    if ap:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if ap == "p" else 0)
    elif mt.group(2) is None:
        return None                                   # a bare number is not a time of day
    return h + mi / 60


def _moments(spec: dict) -> list[dict]:
    out = []
    for mo in spec.get("moments") or []:
        if not isinstance(mo, dict):
            continue
        out.append({"time": str(mo.get("time") or "").strip(), "title": str(mo.get("title") or "").strip(),
                    "text": str(mo.get("text") or "").strip(), "pain": bool(mo.get("pain")), "h": _hours(mo.get("time"))})
    return out


def _day_words(spec: dict) -> dict:
    return _words(spec, {"pain": "Pain point", "pain_one": "pain point in the day", "pains": "pain points in the day",
                         "to": "to"})


def _pain_pill(c, x: float, y: float, h: float, label: str, *, name: str):
    """'PAIN POINT' on a pill tinted with the risk colour: the label says it, the colour and the open Ring repeat it."""
    w = _one_line(label, "body_semibold", 10.5, 1.2) + 0.24
    risk = c.s["risk"]
    pill = c.shape("roundRect", x, y, w, h, name=f"{name} Pill", role="decor", overlap_ok=True, adj={"adj": 50000},
                   fill_raw=fx.linear([(risk, 0, 22 if c.dark else 14), (risk, 100, 12 if c.dark else 8)], 0),
                   line_raw=f'<a:ln w="9525">{fx.linear([(risk, 0, 70), (risk, 100, 40)], 0)}</a:ln>')
    txt = c.text(x, y, w, h, label, name=f"{name} Label", size=10.5, font_role="body_semibold", color=c.s["text"],
                 align="ctr", anchor="ctr", spacing=1.2, fit=False, autofit=False, balance=False, container=pill.id)
    return pill, txt, w


def _pole(c, x: float, y_from: float, y_to: float, color: str, *, name: str, alpha: tuple = (85, 18)):
    """A stem from a marker on the strip (y_from) to its words (y_to), brightest where it leaves the strip."""
    y0, y1 = min(y_from, y_to), max(y_from, y_to)
    a0, a1 = alpha if y_from <= y_to else alpha[::-1]
    return c.shape("rect", x - 0.011, y0, 0.022, max(0.02, y1 - y0), name=name, role="decor", overlap_ok=True,
                   line_raw=NOLINE, fill_raw=fx.linear([(color, 0, a0), (color, 100, a1)], 90))


def _place(items: list[dict], x0: float, x1: float):
    """Where each moment sits on the strip: by its time, on one scale from the first moment to the last, when every
    time reads as a clock time and they run in order (`timed`); else evenly, in their order. A moment is never moved
    off its time to make room for words: `_pack` moves the words instead."""
    n = len(items)
    hs = [it["h"] for it in items]
    if n >= 2 and all(h is not None for h in hs) and all(b >= a for a, b in zip(hs, hs[1:])) and hs[-1] > hs[0]:
        return [x0 + (h - hs[0]) / (hs[-1] - hs[0]) * (x1 - x0) for h in hs], True
    return [x0 + (x1 - x0) * i / max(1, n - 1) for i in range(n)], False


def _pack(ps: list[float], fw: float, off: float, gap: float = 0.26):
    """Each moment's words: a side of the strip and a left edge. The words start at the moment's stem unless the words
    before them on that side are in the way; then they move along just far enough and a leader bends from the moment
    to them. Each moment takes the side where its words move least, the two sides taking turns when both are clear.
    None when the words cannot all fit across the slide."""
    sides, lefts = [], []
    end = {"u": -1e9, "d": -1e9}
    prev = "d"
    for x in ps:
        want = x + off
        alt = "u" if prev == "d" else "d"
        other = "d" if alt == "u" else "u"
        cost = {s: max(0.0, end[s] + gap - want) for s in "ud"}
        s = alt if cost[alt] <= cost[other] + 1e-6 else other
        sides.append(s)
        lefts.append(want + cost[s])
        end[s] = lefts[-1] + fw
        prev = s
    for s in "ud":                                    # back from the right edge where the words ran past it
        idx = [i for i in range(len(ps)) if sides[i] == s]
        lim = R
        for i in reversed(idx):
            lefts[i] = min(lefts[i], lim - fw)
            lim = lefts[i] - gap
        if idx and lefts[idx[0]] < L - 1e-6:
            return None
    return sides, lefts


def _flag_h(c_or_none, it: dict, t_pt: float, b_pt: float, m_pt: float, fw: float):
    mh = _lh(1, "body_semibold", m_pt) + 0.04
    tn = _n_lines(it["title"], "headline", t_pt, fw)
    th = _lh(tn, "headline", t_pt, 1.02)
    bn = _n_lines(it["text"], "body", b_pt, fw) if it["text"] else 0
    bh = _lh(bn, "body", b_pt, 1.15) if bn else 0.0
    return {"h": mh + 0.06 + th + ((0.06 + bh) if bn else 0.0), "mh": mh, "th": th, "bh": bh, "tn": tn, "bn": bn}


# (title pt, text pt, time pt), largest first; n moments start at _STRIP_START[n]
_STRIP_SIZES = ((24, 16, 15), (22, 15, 14), (20, 14.5, 13.5), (19, 14, 13), (18, 13.5, 12.5), (17, 13, 12),
                (16, 12.5, 12), (15, 12, 11.5), (14, 11.5, 11))
_STRIP_START = {2: 0, 3: 0, 4: 0, 5: 1, 6: 2, 7: 3}


def _strip_plan(spec: dict, items: list[dict] | None = None):
    items = _moments(spec) if items is None else items
    n = len(items)
    if n < 2:
        return None
    words = _day_words(spec)
    room = _floor(spec) - TOP
    off, x0 = 0.16, L + 0.36
    arc_gap, strip_h = 0.66, 0.3
    pill_w = _one_line(words["pain"].upper(), "body_semibold", 10.5, 1.2) + 0.24
    plan = best = None
    for ti, (t_pt, b_pt, m_pt) in enumerate(_STRIP_SIZES[_STRIP_START.get(n, 3):]):
        time_w = max(_one_line(it["time"], "body_semibold", m_pt) for it in items) + 0.06
        for fw in (3.4, 3.15, 2.9, 2.65, 2.4, 2.15, 1.95, 1.75):
            if any(it["pain"] for it in items) and time_w + 0.12 + pill_w > fw:
                continue
            ps, timed = _place(items, x0, R - off - fw)
            packed = _pack(ps, fw, off)
            if packed is None:
                continue
            sides, lefts = packed
            moved = [abs(lx - off - x) for lx, x in zip(lefts, ps)]
            # words below the strip that had to move get a deeper gap for their leaders to bend in
            low_gap = 0.5 if any(mv > 0.02 for mv, s in zip(moved, sides) if s == "d") else 0.32
            fl = [_flag_h(None, it, t_pt, b_pt, m_pt, fw) for it in items]
            up = max((f["h"] for f, s in zip(fl, sides) if s == "u"), default=0.0)
            dn = max((f["h"] for f, s in zip(fl, sides) if s == "d"), default=0.0)
            total = up + arc_gap + strip_h + low_gap + dn
            ok = all(f["tn"] <= 2 and f["bn"] <= 3 for f in fl) and total <= room + 1e-6
            plan = {"items": items, "n": n, "words": words, "room": room, "off": off, "fw": fw, "ps": ps, "timed": timed,
                    "sides": sides, "lefts": lefts, "moved": moved, "fl": fl, "up": up, "dn": dn, "arc_gap": arc_gap,
                    "strip_h": strip_h, "low_gap": low_gap, "total": total, "t_pt": t_pt, "b_pt": b_pt, "m_pt": m_pt,
                    "ok": ok}
            # the least moved words win (in quarter inches), then the larger type, then the wider column
            key = (round(max(moved) / 0.25), ti, -fw)
            if ok and (best is None or key < best[0]):
                best = (key, plan)
    return best[1] if best else plan


def _day_fill(c) -> str:
    """The strip's light: soft morning, the brightest midday, the deck's green into the evening, night at the end."""
    if c.dark:
        return fx.linear([(c.s["accent_soft"], 0, 70), (c.s["accent"], 38, 85), (c.s["brand"], 70, 95),
                          (c.s["panel_line"], 100, 100)], 0)
    return fx.linear([(c.s["accent_soft"], 0, 75), (c.s["accent_soft"], 22, 100), (c.s["brand"], 62, None),
                      (c.s["text"], 100, None)], 0)


def _moment_words(c, it: dict, x: float, yt: float, fw: float, f: dict, sizes: tuple, words: dict, *, name: str,
                  container: int | None = None):
    """Time (and the pain pill), title and note of one moment, from (x, yt) down."""
    t_pt, b_pt, m_pt = sizes
    on = {"container": container} if container is not None else {}
    tw = _one_line(it["time"], "body_semibold", m_pt) + 0.06
    out = [_cell(c, x, yt, tw, f["mh"], it["time"], name=f"{name} Time", size=m_pt, font_role="body_semibold",
                 color=c.accent_text, fit=False, autofit=False, balance=False, max_lines=1, **on)]
    if it["pain"]:
        ph = min(f["mh"], 0.26)
        out.extend(_pain_pill(c, x + tw + 0.12, yt + (f["mh"] - ph) / 2, ph, words["pain"].upper(), name=f"{name} Pain")[:2])
    ty = yt + f["mh"] + 0.06
    out.append(c.text(x, ty, fw, f["th"] + 0.06, it["title"], name=f"{name} Title", size=t_pt, min_size=min(t_pt, 13),
                      font_role="headline", color=c.s["text"], line_spacing=1.02, max_lines=2, balance=False, **on))
    if it["text"]:
        out.append(c.text(x, ty + f["th"] + 0.06, fw, f["bh"] + 0.06, it["text"], name=f"{name} Text", size=b_pt,
                          min_size=min(b_pt, 10.5), color=c.s["text_secondary"], line_spacing=1.15, max_lines=3, **on))
    return out


@kind("day_in_life", group="narrative",
      purpose="Walk through one person's working day, morning to night, and show where it hurts.",
      use_when="A persona or user-journey moment in a discovery readout, workshop or pitch: 3-7 moments in time order, "
               "each a `time` and a `title` with an optional line of `text`; `pain: true` marks the moments that hurt.",
      required=["headline", "moments"], optional=["kicker", "words", "source"],
      limits={"moments": [3, 7], "title_words": 8, "text_words": 16},
      motion="The day draws across the slide, then each moment lands in time order on its stem; the painful ones keep "
             "a slow red halo and the sun keeps travelling its arc.",
      original="strip", signature={"moments"}, aliases=("a_day_in_the_life", "user_day"))
def day_in_life(spec: dict, ctx: Ctx):
    """The day as a strip from morning to night under the low arc of the sun's path, each moment placed by its time
    and flagged on a stem above or below it in turn. Where two moments' words would meet, the words move along with a
    leader bent back to the moment; the moment never moves. Painful moments sit in an open red Ring with a pain-point
    label."""
    rec, c, m, head = _open("day_in_life", spec, ctx)
    items = clamp_items(_moments(spec), 3, 7, ctx, "day_in_life.moments")
    p = _strip_plan(spec, items)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    n, ps, fl, fw, off, words = (p[k] for k in ("n", "ps", "fl", "fw", "off", "words"))
    sizes = (p["t_pt"], p["b_pt"], p["m_pt"])
    room = p["room"]
    y0 = TOP + max(0.0, (room - p["total"]) / 2 - 0.04)
    yb_up = y0 + p["up"]
    ys = yb_up + p["arc_gap"]
    sh = p["strip_h"]
    ym = ys + sh / 2
    y_low = ys + sh + p["low_gap"]
    lit = _lit(c)
    strip = c.shape("roundRect", L, ys, CW, sh, name="Day Strip", role="diagram", overlap_ok=True, adj={"adj": 50000},
                    fill_raw=_day_fill(c), line_raw=NOLINE,
                    effects_raw=fx.effects(fx.glow(c.s["accent"], 6, 22) if c.dark else fx.shadow("sm")))
    chord = CW - 0.6
    sun_path = living.bow((L + 0.3, ys + 0.02), (R - 0.3, ys + 0.02), bend=(p["arc_gap"] - 0.18) / chord)
    # the sun's path is a line you can see, so the light travelling it is never adrift above the strip
    arc = living.link(c, sun_path, name="Sun Path", color=lit, width=1.0, lit=False, alpha=72, role="decor")
    made = []
    avoid = []
    for i, it in enumerate(items):
        x, f = ps[i], fl[i]
        up = p["sides"][i] == "u"
        xs_ = p["lefts"][i] - off                     # the words' own stem: at the moment, or moved along with a leader
        col = c.s["risk"] if it["pain"] else lit
        name = f"Moment {i + 1}"
        if it["pain"]:
            mk = c.ring(x, ym, 0.4, name=f"{name} Marker", color=c.s["risk"], thickness=0.2, role="diagram")[0]
            r = 0.2
        else:
            fill, eff = living.dot_fill(c, lit)
            mk = c.shape("ellipse", x - 0.11, ym - 0.11, 0.22, 0.22, name=f"{name} Marker", role="diagram", overlap_ok=True,
                         fill_raw=fill, effects_raw=eff,
                         line_raw=f'<a:ln w="19050">{fx.linear([(c.s["panel"], 0, None), (c.s["panel"], 100, 85)], 90)}</a:ln>')
            r = 0.11
        yt = (yb_up - f["h"]) if up else y_low
        if p["moved"][i] > 0.02:
            # the words moved along: a leader bends from the moment to their stem, which runs beside them as usual
            y_m, y_w = ((ym - r), yb_up) if up else ((ym + r), y_low)
            step = -0.1 if up else 0.1
            bend = living.Path.polyline([(x, y_m), (x, y_m + step), (xs_, y_w - step), (xs_, y_w)])
            lead = living.link(c, bend, name=f"{name} Leader", color=col, width=1.2, lit=False, alpha=85, role="decor")
            pole = [lead, _pole(c, xs_, y_w, yt if up else yt + f["h"], col, name=f"{name} Stem")]
        else:
            pole = [_pole(c, x, (ym - r) if up else (ym + r), yt if up else yt + f["h"], col, name=f"{name} Stem")]
        wds = _moment_words(c, it, xs_ + off, yt, fw, f, sizes, words, name=name)
        made.append((it, mk, pole, wds, up))
        avoid.append((min(x, xs_) - 0.14, yb_up, max(x, xs_) + 0.14, ys))
    # the sun: a point of light that keeps travelling its arc, resting clear of the stems it crosses
    m.add(strip, "wipe", "after", direction="left", dur=900, level="subtle")
    m.add(arc, "wipe", "with", direction="left", delay=250, dur=1100)
    click = ctx.trigger == "click"
    base = 700
    for i, (it, mk, pole, wds, up) in enumerate(made):
        trig = m.step if (click and i) else "with"
        dl = (base + i * 260) if trig == "with" else 0
        m.add(mk, "zoom_fade", trig, delay=dl, dur=420, scale_from=0.3, level="subtle")
        for q, el in enumerate(pole):
            m.add(el, "wipe", "with", direction="bottom" if up else "top", delay=dl + 120 + 160 * q, dur=420)
        for j, e in enumerate(wds):
            m.add(e, "fade", "with", delay=dl + 260 + j * 50, dur=420)
    end = base + n * 260 + 400
    for i, (it, mk, pole, wds, up) in enumerate(made):
        if it["pain"]:
            living.halo(c, m, mk, color=c.s["risk"], delay=end + i * 200, period=3600)
    living.packets(c, m, sun_path, name="Sun", color=lit, size=0.24, count=1, speed=1.1, rest=1800, delay=end, t0=0.42,
                   avoid=avoid)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ day_in_life: dial
_DIAL_SIZES = ((21, 15, 15), (20, 14.5, 14), (19, 14, 13.5), (18, 13.5, 13), (17, 13, 12.5), (16, 12.5, 12),
               (15, 12, 12), (14.5, 11.5, 11.5))


DIAL_SWEEP = 300.0                     # the day's arc: from lower left, over the top, to lower right


def _dial_scale(hs: list[float], r_num: float):
    """The hours the dial spans and how it is ticked and numbered: from the first moment's hour rounded down to the
    last one's rounded up, so the arc covers only the hours of this day and morning never sits beside evening.
    (h0, h1, tick step, numeral step) in hours."""
    span = hs[-1] - hs[0]
    step = next(s for s in (0.25, 0.5, 1.0, 2.0) if span / s <= 20)
    h0 = math.floor(hs[0] / step + 1e-9) * step
    h1 = max(math.ceil(hs[-1] / step - 1e-9) * step, h0 + 2 * step)
    per = math.radians(DIAL_SWEEP / (h1 - h0)) * r_num                # inches of numeral circle per hour
    lab = next((s for s in (0.5, 1.0, 2.0, 3.0, 4.0, 6.0) if s >= step and per * s >= 0.66
                and abs(s / step - round(s / step)) < 1e-9), 6.0)
    return h0, h1, step, lab


def _dial_deg(h: float, h0: float, h1: float) -> float:
    """Where an hour sits on the dial: clock degrees, 0 at twelve, clockwise; the day runs from -150 to +150."""
    return -DIAL_SWEEP / 2 + (h - h0) / (h1 - h0) * DIAL_SWEEP


def _hour_text(h: float, ampm: bool) -> str:
    hh, mm = int(h + 1e-9), int(round((h - int(h + 1e-9)) * 60))
    if ampm:
        if hh % 24 == 12 and not mm:
            return "noon"
        if hh % 24 == 0 and not mm:
            return "midnight"
        return f"{hh % 12 or 12}{f':{mm:02d}' if mm else ''}{'am' if hh % 24 < 12 else 'pm'}"
    return f"{hh:02d}:{mm:02d}"


def _dial_plan(spec: dict):
    """An arc of the day's own hours with the list keyed beside it, or None: 3-7 moments whose times all read as
    clock times, in order, each marker clear of its neighbours at its true time, titles of two lines and notes of
    two that fit the slide's height."""
    items = _moments(spec)
    n = len(items)
    if not 3 <= n <= 7 or n != len(spec.get("moments") or []) or any(not it["title"] or it["h"] is None for it in items):
        return None
    hs = [it["h"] for it in items]
    if any(b < a for a, b in zip(hs, hs[1:])) or hs[-1] <= hs[0]:
        return None
    words = _day_words(spec)
    room = _floor(spec) - TOP
    D = min(4.2, room - 0.02)
    md = 0.42
    rm = D / 2 - md / 2
    fr = rm - md / 2 - 0.07
    h0, h1, step, lab = _dial_scale(hs, fr - 0.48)
    # every marker stays at its own time: two that would touch there are not pushed apart, the strip draws them
    pts = [(rm * math.sin(math.radians(_dial_deg(h, h0, h1))), -rm * math.cos(math.radians(_dial_deg(h, h0, h1))))
           for h in hs]
    if any(math.dist(a, b) < md + 0.06 for a, b in zip(pts, pts[1:])):
        return None
    ampm = any((_CLOCK.match(it["time"].strip().lower()) or [None] * 4)[3] for it in items) or \
        any(it["time"].strip().lower() in ("noon", "midday", "midnight") for it in items)
    lx = L + D + 0.6
    bd = 0.34                                          # the key badge in the list
    pill_w = _one_line(words["pain"].upper(), "body_semibold", 10.5, 1.2) + 0.24
    any_pain = any(it["pain"] for it in items)
    for t_pt, b_pt, m_pt in _DIAL_SIZES:
        tcol = max(max(_one_line(it["time"], "body_semibold", m_pt) for it in items) + 0.08, pill_w if any_pain else 0.0)
        tx = lx + bd + 0.2 + tcol + 0.24
        tw = R - tx
        if tw < 3.0:
            continue
        rows = []
        for it in items:
            tn = _n_lines(it["title"], "headline", t_pt, tw)
            bn = _n_lines(it["text"], "body", b_pt, tw) if it["text"] else 0
            th, bh = _lh(tn, "headline", t_pt, 1.02), (_lh(bn, "body", b_pt, 1.15) if bn else 0.0)
            mh = _lh(1, "body_semibold", m_pt) + 0.04
            left = mh + ((0.06 + 0.26) if it["pain"] else 0.0)
            rows.append({"tn": tn, "bn": bn, "th": th, "bh": bh, "mh": mh, "h": max(th + ((0.04 + bh) if bn else 0.0), left, bd)})
        gap_min = 0.16 if n >= 6 else 0.22
        need = sum(r_["h"] for r_ in rows) + gap_min * (n - 1)
        if all(r_["tn"] <= 2 and r_["bn"] <= 2 for r_ in rows) and need <= room + 1e-6:
            return {"items": items, "n": n, "words": words, "room": room, "D": D, "md": md, "lx": lx, "bd": bd,
                    "tcol": tcol, "tx": tx, "tw": tw, "rows": rows, "need": need, "gap_min": gap_min,
                    "t_pt": t_pt, "b_pt": b_pt, "m_pt": m_pt, "rm": rm, "fr": fr, "h0": h0, "h1": h1, "step": step,
                    "lab": lab, "ampm": ampm}
    return None


@form("day_in_life", "dial", original="strip", fits=lambda s: _dial_plan(s) is not None)
def day_in_life_dial(spec: dict, ctx: Ctx):
    """The moments on an arc of the day's own hours at the left (morning at lower left, over the top, evening at lower
    right), each a numbered marker at its true time, with the list keyed by number at the right. The dial's centre
    counts the moments that hurt; those sit in an open red Ring."""
    from ..glyphs import Pen, stroke
    p = _dial_plan(spec)
    if p is None:
        return hand_back("day_in_life", spec, ctx, "day_in_life 'dial' needs 3-7 moments in order, every time a clock time "
                         "(07:30, 7am) far enough from the next to mark at its own time, set in two lines each; drawn "
                         "as the strip")
    rec, c, m, head = _open("day_in_life", spec, ctx, "dial")
    items, n, words, room, D, md, bd = (p[k] for k in ("items", "n", "words", "room", "D", "md", "bd"))
    h0, h1, step, lab_step = p["h0"], p["h1"], p["step"], p["lab"]
    lit = _lit(c)
    risk = c.s["risk"]
    cy = TOP + room / 2 - 0.02
    cx = L + D / 2
    rm, fr = p["rm"], p["fr"]                          # the markers' track, just outside the face; the face
    # the face's corners are empty: the markers round its rim stand clear of the circle, not of its bounding box
    face = c.panel(cx - fr, cy - fr, 2 * fr, 2 * fr, name="Dial Face", prst="ellipse", overlap_ok=True)
    # the day's hours: a tick at every step, a longer one at every numbered hour, nothing in the gap at the foot
    tick = Pen()
    k_ticks = int(round((h1 - h0) / step))
    big_at = []
    for k in range(k_ticks + 1):
        h = h0 + k * step
        big = abs(h / lab_step - round(h / lab_step)) < 1e-6
        a = math.radians(_dial_deg(h, h0, h1) - 90)
        r0 = fr - (0.3 if big else 0.2)
        tick.move((cx + r0 * math.cos(a), cy + r0 * math.sin(a))).line((cx + (fr - 0.1) * math.cos(a), cy + (fr - 0.1) * math.sin(a)))
        if big:
            big_at.append(h)
    mute = c.s["text_muted"]
    ticks = stroke(c, tick, name="Dial Ticks", color=mute, width=1.3, role="decor",
                   gradient=[(mute, 0, None), (mute, 100, None)], angle=0)
    ticks.container = face.id
    nums, num_box = [], []
    for h in big_at:
        a = math.radians(_dial_deg(h, h0, h1) - 90)
        lab = _hour_text(h, p["ampm"])
        iw_ = _one_line(lab, "body_semibold", 11)
        # in from the long tick's inner end by the numeral's own reach along the radius: a wide one at nine or three
        # o'clock sits further in than one at the top, so no tick runs into its digits
        rr = fr - 0.38 - (abs(math.cos(a)) * iw_ / 2 + abs(math.sin(a)) * 0.08)
        nx, ny = cx + rr * math.cos(a), cy + rr * math.sin(a)
        nw = iw_ + 0.08
        num_box.append((nx - nw / 2, ny - 0.13, nx + nw / 2, ny + 0.13))
        nums.append(c.text(nx - nw / 2, ny - 0.13, nw, 0.26, lab,
                           name=f"Dial {lab} Numeral", size=11, font_role="body_semibold", color=_caption(c, face.fill),
                           align="ctr", anchor="ctr", fit=False, autofit=False, balance=False, container=face.id))
    # the day's arc: the line the markers sit on and the light travels, from the first hour to the last
    a0, a1 = _dial_deg(h0, h0, h1) - 90, _dial_deg(h1, h0, h1) - 90
    day_path = living.arc(cx, cy, rm, a0, a1)
    day_arc = living.link(c, day_path, name="Day Arc", color=lit, width=1.5, lit=False, alpha=70, role="decor")
    # the centre: how many moments hurt (or, when none does, the span of the day)
    pains = sum(1 for it in items if it["pain"])
    if pains:
        big, small = str(pains), words["pain_one"] if pains == 1 else words["pains"]
    else:
        big, small = items[0]["time"], f'{words["to"]} {items[-1]["time"]}'
    big_pt = 44 if pains else 26
    bh_ = _lh(1, "headline", big_pt, 1.0)
    fw_ = _one_line(big, "headline", big_pt)

    def _centre(cw):
        # the figure and its caption at this width, each in a box as wide as its own words, and whether both boxes
        # stand clear of every numeral round them
        lines = textfit.wrap(plain(small), "body", 13, cw * 72) or [small]
        sh = _lh(len(lines), "body", 13, 1.1)
        y_ = cy - (bh_ + 0.04 + sh) / 2
        fwb = min(cw, fw_ + 0.16)
        swb = min(cw, max(_one_line(t, "body", 13) for t in lines) + 0.12)
        boxes = ((cx - fwb / 2, y_, cx + fwb / 2, y_ + bh_ + 0.04),
                 (cx - swb / 2, y_ + bh_ + 0.04, cx + swb / 2, y_ + bh_ + 0.1 + sh))
        hit = any(a_[0] < b_[2] + 0.03 and b_[0] < a_[2] + 0.03 and a_[1] < b_[3] + 0.02 and b_[1] < a_[3] + 0.02
                  for a_ in boxes for b_ in num_box)
        return len(lines) <= 2 and not hit, sh, y_, fwb, swb

    # the caption narrows onto two lines rather than run into the numerals at its sides
    widths = [2 * (fr - 0.8) - 0.1 * k for k in range(9)]
    cw_ = next((w_ for w_ in widths if _centre(w_)[0]), widths[0])
    _, sm_h, cy0, fwb, swb = _centre(cw_)
    centre = [c.text(cx - fwb / 2, cy0, fwb, bh_ + 0.04, big, name="Dial Centre Figure", size=big_pt, min_size=big_pt,
                     font_role="headline", color=c.s["text"], align="ctr", anchor="ctr", line_spacing=1.0, fit=False,
                     autofit=False, balance=False, number=True, container=face.id),
              c.text(cx - swb / 2, cy0 + bh_ + 0.04, swb, sm_h + 0.06, small, name="Dial Centre Caption", size=13,
                     min_size=12, color=c.s["text_secondary"], align="ctr", line_spacing=1.1, max_lines=2, container=face.id)]

    def badge(x, y, d, i, it, name):
        if it["pain"]:
            back = c.shape("ellipse", x - d / 2, y - d / 2, d, d, name=f"{name} Back", role="decor", overlap_ok=True,
                           line_raw=NOLINE, fill_raw=fx.radial([(c.s["panel"], 0, None), (c.s["panel"], 100, 85)]))
            ring = c.ring(x, y, d, name=name, color=risk, thickness=0.16, role="diagram")[0]
            fill_for = c.bg_hex
            el, extra = ring, [back]
        else:
            eff = fx.effects(fx.glow(lit, 6, 40)) if c.dark else fx.effects(fx.shadow("sm"))
            el = c.shape("ellipse", x - d / 2, y - d / 2, d, d, name=name, role="diagram", overlap_ok=True,
                         fill_raw=fx.shade_fill(lit), effects_raw=eff, line_raw=NOLINE)
            el.fill = lit                              # what the number is read against
            fill_for, extra = lit, []
        num = c.text(x - d / 2, y - d / 2, d, d, str(i + 1), name=f"{name} Number", size=12 if d < 0.4 else 13,
                     font_role="body_semibold", color=c.ink(fill_for) if not it["pain"] else c.s["text"], align="ctr",
                     anchor="ctr", fit=False, autofit=False, balance=False, container=el.id)
        return extra + [el], num

    marks = []
    for i, it in enumerate(items):
        a = math.radians(_dial_deg(it["h"], h0, h1) - 90)          # at its own time, never nudged
        x, y = cx + rm * math.cos(a), cy + rm * math.sin(a)
        shapes, num = badge(x, y, md, i, it, f"Moment {i + 1} Marker")
        marks.append((it, shapes, num, (x - md / 2, y - md / 2, x + md / 2, y + md / 2)))
    # the list, keyed by number
    rows = p["rows"]
    gap = min(0.5, max(p["gap_min"], (room - sum(r_["h"] for r_ in rows)) / max(1, n - 1) * 0.6))
    total = sum(r_["h"] for r_ in rows) + gap * (n - 1)
    y = TOP + max(0.0, (room - total) / 2 - 0.02)
    t_pt, b_pt, m_pt = p["t_pt"], p["b_pt"], p["m_pt"]
    lines = []
    for i, (it, r_) in enumerate(zip(items, rows)):
        line1 = _lh(1, "headline", t_pt, 1.02)
        shapes, num = badge(p["lx"] + bd / 2, y + line1 / 2, bd, i, it, f"Moment {i + 1} Key")
        tx_ = p["lx"] + bd + 0.2
        els = [_cell(c, tx_, y + (line1 - r_["mh"]) / 2, p["tcol"], r_["mh"], it["time"], name=f"Moment {i + 1} Time",
                     size=m_pt, font_role="body_semibold", color=c.accent_text, fit=False, autofit=False, balance=False,
                     max_lines=1)]
        if it["pain"]:
            els.extend(_pain_pill(c, tx_, y + (line1 - r_["mh"]) / 2 + r_["mh"] + 0.06, 0.26, words["pain"].upper(),
                                  name=f"Moment {i + 1} Pain")[:2])
        els.append(c.text(p["tx"], y, p["tw"], r_["th"] + 0.06, it["title"], name=f"Moment {i + 1} Title", size=t_pt,
                          min_size=min(t_pt, 13), font_role="headline", color=c.s["text"], line_spacing=1.02, max_lines=2,
                          balance=False))
        if it["text"]:
            els.append(c.text(p["tx"], y + r_["th"] + 0.04, p["tw"], r_["bh"] + 0.06, it["text"], name=f"Moment {i + 1} Text",
                              size=b_pt, min_size=min(b_pt, 10.5), color=c.s["text_secondary"], line_spacing=1.15,
                              max_lines=2))
        lines.append((shapes, num, els))
        y += r_["h"] + gap
    # motion: the dial, then each moment's marker with its line of the list, in time order
    m.add(face, "zoom_fade", "after", dur=700, scale_from=0.9, level="subtle")
    m.add(ticks, "fade", "with", delay=200, dur=500)
    m.add(day_arc, "wipe", "with", direction="left", delay=250, dur=900)
    m.stagger(nums, "fade", first="with", gap=60, dur=400)
    m.stagger(centre, "fade", first="with", gap=120, dur=500)
    click = ctx.trigger == "click"
    for i, ((it, shapes, num, box), (kshapes, knum, els)) in enumerate(zip(marks, lines)):
        trig = m.step if (click and i) else "with"
        dl = (700 + i * 280) if trig == "with" else 0
        for q, e in enumerate(shapes):
            m.add(e, "zoom_fade", trig if q == 0 else "with", delay=dl, dur=420, scale_from=0.3, level="subtle")
        m.add(num, "fade", "with", delay=dl + 160, dur=320)
        for e in kshapes:
            m.add(e, "zoom_fade", "with", delay=dl + 80, dur=380, scale_from=0.4)
        m.add(knum, "fade", "with", delay=dl + 200, dur=320)
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 220 + j * 60, dur=420)
    end = 700 + n * 280 + 300
    for i, (it, shapes, num, box) in enumerate(marks):
        if it["pain"]:
            living.halo(c, m, shapes[-1], color=risk, delay=end + i * 180, period=3600)
    # the light runs the day's own arc, on the line the markers sit on, resting clear of every marker
    living.packets(c, m, day_path, name="Dial Comet", color=lit, size=0.15, tail=2, count=1, speed=0.9,
                   delay=end, t0=0.3, avoid=[b for *_, b in marks])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples for `python -m cps.formcheck`
_POLL_SHORT = {"headline": "The room *split evenly* on where to start",
               "votes": [{"label": "Branch sites first", "value": 12}, {"label": "Remote users first", "value": 12}]}
_POLL_TYPICAL = {"headline": "Most of the room wants the *branches* moved first",
                 "kicker": "Show of hands",
                 "question": "Which group should move to the new network first?",
                 "votes": [{"label": "Branch offices", "value": 19}, {"label": "Remote and hybrid staff", "value": 11},
                           {"label": "The two data centres", "value": 6}, {"label": "Leave it to the pilot results", "value": 0}],
                 "total": 36}
_POLL_LONG = {"headline": "Rule reviews worry people more than the *cutover nights*",
              "kicker": "Workshop survey",
              "question": "Looking at the rollout plan as it stands, which part worries your team the most?",
              "votes": [{"label": "Reviewing every firewall rule before go-live", "value": 41},
                        {"label": "Cutover nights at the larger sites", "value": 27},
                        {"label": "Training the service desk in time", "value": 18},
                        {"label": "Moving remote users off the old VPN", "value": 14},
                        {"label": "Agreeing who owns policy changes", "value": 9},
                        {"label": "Nothing in particular", "value": 3}],
              "total": 112, "unit": "answers", "source": "Sample content for the form check"}
_POLL_DOTS_LONG = {"headline": "The service desk is the part of the plan *people doubt*",
                   "kicker": "Pulse check",
                   "question": "Which part of the rollout needs more time?",
                   "votes": [{"label": "Rule review", "value": 9}, {"label": "Cutover nights", "value": 7},
                             {"label": "Service desk training", "value": 16}, {"label": "Remote users", "value": 5},
                             {"label": "Policy ownership", "value": 4}, {"label": "None of these", "value": 1}],
                   "total": 42, "source": "Sample content for the form check"}
_POLL_PCT = {"headline": "Most people would *switch the VPN off* this year",
             "question": "Should the remote access VPN be switched off before the end of the year?",
             "votes": [{"label": "Yes, this year", "value": "64%"}, {"label": "Next year", "value": "29%"},
                       {"label": "Not sure", "value": "7%"}],
             "total": 240}

_DEC_SHORT = {"headline": "What we settled *before lunch*",
              "decisions": [{"title": "The pilot starts with the Leeds office", "by": "Network team", "when": "May"},
                            {"title": "Remote users stay on the VPN until summer", "by": "IT security", "when": "June"}]}
_DEC_TYPICAL = {"headline": "What we agreed today, and *who owns it*",
                "kicker": "Decision log",
                "decisions": [{"title": "Nine sites move in the first wave", "by": "Network team", "when": "Week 2"},
                              {"title": "One policy for users and sites from day one", "by": "IT security",
                               "when": "Week 2", "highlight": True},
                              {"title": "The old firewalls stay on standby for a month", "by": "Operations", "when": "Week 6"},
                              {"title": "The service desk gets a runbook before go-live", "by": "Service desk",
                               "when": "Week 4"}]}
_DEC_LONG = {"headline": "The steering group *signed off* the plan",
             "decisions": [{"title": "Start with the smallest branches", "by": "Network team", "when": "1 March",
                            "text": "Their links are simplest."},
                           {"title": "Write one policy for users and sites", "by": "IT security", "when": "15 March",
                            "text": "Old rules mapped first."},
                           {"title": "Keep old firewalls on standby", "by": "Operations", "when": "30 April",
                            "text": "For one month."},
                           {"title": "Move remote users last", "by": "End-user team", "when": "May",
                            "text": "The VPN runs to June."},
                           {"title": "Train the service desk first", "by": "Service desk", "when": "Before wave 1",
                            "text": "Two sessions."},
                           {"title": "Report at every steering meeting", "by": "Programme lead", "when": "Monthly",
                            "text": "One page."}],
             "source": "Sample content for the form check"}
_DEC_CARDS_LONG = {"headline": "Every site decision now *has an owner*",
                   "decisions": [{"title": "Start with the smallest branches", "by": "Network team", "when": "1 March"},
                                 {"title": "One policy for users and sites", "by": "IT security", "when": "15 March"},
                                 {"title": "Old firewalls stay on standby", "by": "Operations", "when": "30 April"},
                                 {"title": "Remote users move last", "by": "End-user team", "when": "May"},
                                 {"title": "The service desk is trained first", "by": "Service desk", "when": "Before wave 1"},
                                 {"title": "Progress goes to every steering meeting", "by": "Programme lead",
                                  "when": "Monthly"}],
                   "source": "Sample content for the form check"}
_DEC_NOTES = {"headline": "The pilot's rules, as *agreed in the room*",
              "decisions": [{"title": "Nine sites, chosen by region", "by": "Network team", "when": "Week 2",
                             "text": "Every region sends a small site and a large one."},
                            {"title": "One policy from day one", "by": "IT security", "when": "Week 2",
                             "text": "Rules from the old firewalls are mapped first, then retired.", "highlight": True},
                            {"title": "A runbook before go-live", "by": "Service desk", "when": "Week 4",
                             "text": "Written with the pilot team and tested on the first two sites."}]}
_DEC_GAPS = {"headline": "Most of it is settled, but *two items need an owner*",
             "decisions": [{"title": "The pilot covers nine sites", "by": "Network team", "when": "Week 2"},
                           {"title": "Guest Wi-Fi moves with the stores", "when": "Week 5"},
                           {"title": "Firewall rules are reviewed by region", "by": "IT security"},
                           {"title": "The old VPN is switched off in June", "by": "End-user team", "when": "June"},
                           {"title": "Branch printers stay on the local network"}]}
_DEC_OPEN = {"headline": "We leave with *an owner and a date* for each", "kicker": "To decide today", "open": True,
             "decisions": [{"title": "Which sites move in the first wave"},
                           {"title": "Who approves a new site type"},
                           {"title": "When the old VPN is switched off"},
                           {"title": "What we park for the next session"}],
             "source": "Sample content for the form check"}
_DEC_MIXED = {"headline": "Two agreed, *two still open*",
              "decisions": [{"title": "Nine sites move in the first wave", "by": "Network team", "when": "Week 2"},
                            {"title": "One policy for users and sites", "by": "IT security", "when": "Week 2"},
                            {"title": "Who signs off a new site type", "open": True},
                            {"title": "When remote users move", "by": "End-user team", "open": True}]}

_TK_SHORT = {"headline": "Take these back *to your team*",
             "takeaways": [{"title": "Start with the sites that hurt most"},
                           {"title": "Write the policy once, for everyone"}]}
_TK_TYPICAL = {"headline": "What to remember from *today's session*",
               "kicker": "Takeaways",
               "takeaways": [{"title": "One policy covers users and sites",
                              "text": "Rules are written once and follow people wherever they connect."},
                             {"title": "The pilot proves it in weeks",
                              "text": "Nine sites, chosen with the regions, before any wider rollout."},
                             {"title": "The service desk is ready first",
                              "text": "Runbooks and training land before the first cutover night."}]}
_TK_LONG = {"headline": "What to *hold on to* after the workshop",
            "kicker": "Before you go",
            "takeaways": [{"title": "Every retired box is one less patch",
                           "text": "Night work drops as sites move."},
                          {"title": "Remote users get the same rules",
                           "text": "Home and office traffic share one set of checks."},
                          {"title": "Cutover is a weekend per site",
                           "text": "The old firewall waits a month as fallback.", "highlight": True},
                          {"title": "Progress is reported monthly",
                           "text": "One page: sites live, issues open."}],
            "source": "Sample content for the form check"}

_DAY_SHORT = {"headline": "A store manager's Monday *starts with a ticket*",
              "moments": [{"time": "07:30", "title": "Tills will not connect", "pain": True},
                          {"time": "12:00", "title": "Stock counts sync on time"},
                          {"time": "18:30", "title": "Cameras upload overnight"}]}
_DAY_TYPICAL = {"headline": "Where a remote engineer's *day slows down*",
                "kicker": "A day in the life",
                "moments": [{"time": "8am", "title": "Signs in from home", "text": "The VPN needs a restart.",
                             "pain": True},
                            {"time": "10:00", "title": "Pulls a build", "text": "Routed via head office."},
                            {"time": "1:30 pm", "title": "Joins a call from a cafe", "text": "Guest Wi-Fi blocks it.",
                             "pain": True},
                            {"time": "16:00", "title": "Opens a supplier file", "text": "Scanned first."},
                            {"time": "19:00", "title": "Hands over to the night team", "text": "Same rules."}]}
_DAY_LONG = {"headline": "Most of the friction lands *before lunch*",
             "kicker": "Field engineer",
             "moments": [{"time": "06:45", "title": "Checks overnight alerts", "text": "Three tools.", "pain": True},
                         {"time": "08:00", "title": "Drives to site", "text": "Phone tethered."},
                         {"time": "09:30", "title": "Asset system unreachable", "text": "Link down.", "pain": True},
                         {"time": "11:00", "title": "Waits on a rule change", "text": "Two days.", "pain": True},
                         {"time": "13:30", "title": "Logs the repair", "text": "From a tablet."},
                         {"time": "16:00", "title": "Uploads site photos", "text": "Scanned in transit."},
                         {"time": "21:30", "title": "Night desk calls", "text": "Signs in from home."}],
             "words": {"pain": "Friction", "pain_one": "point of friction", "pains": "points of friction"},
             "source": "Sample content for the form check"}
_DAY_DIAL_LONG = {"headline": "Most of the friction lands *before lunch*",
                  "kicker": "Field engineer",
                  "moments": [{"time": "06:45", "title": "Checks overnight alerts in three tools", "pain": True},
                              {"time": "08:00", "title": "Drives to the first site"},
                              {"time": "09:30", "title": "Can't reach the asset system", "pain": True},
                              {"time": "11:00", "title": "Waits two days on a rule change", "pain": True},
                              {"time": "13:30", "title": "Logs the repair from a tablet"},
                              {"time": "16:00", "title": "Uploads site photos"},
                              {"time": "21:30", "title": "Signs in for the night desk"}],
                  "words": {"pain": "Friction", "pain_one": "point of friction", "pains": "points of friction"},
                  "source": "Sample content for the form check"}
_DAY_LOOSE = {"headline": "The day of a ward nurse, *told by the network*",
              "moments": [{"time": "Early", "title": "Shift handover on a shared screen"},
                          {"time": "Rounds", "title": "Tablet drops off the ward Wi-Fi", "pain": True},
                          {"time": "Lunch", "title": "Results arrive from the lab"},
                          {"time": "Late", "title": "Notes sync before the night shift"}]}

SAMPLES = {
    ("day_in_life", "strip"): [_DAY_SHORT, _DAY_TYPICAL, _DAY_LONG, _DAY_LOOSE],
    ("day_in_life", "dial"): [_DAY_SHORT, _DAY_TYPICAL, _DAY_DIAL_LONG],
    ("takeaways", "cards"): [_TK_SHORT, _TK_TYPICAL, _TK_LONG],
    ("takeaways", "bands"): [_TK_SHORT, _TK_TYPICAL, _TK_LONG],
    ("decisions", "log"): [_DEC_SHORT, _DEC_TYPICAL, _DEC_LONG, _DEC_GAPS, _DEC_NOTES, _DEC_OPEN, _DEC_MIXED],
    ("decisions", "cards"): [_DEC_SHORT, _DEC_TYPICAL, _DEC_CARDS_LONG, _DEC_NOTES, _DEC_OPEN, _DEC_MIXED],
    ("poll", "bars"): [_POLL_SHORT, _POLL_TYPICAL, _POLL_LONG, _POLL_PCT],
    ("poll", "dots"): [_POLL_SHORT, _POLL_TYPICAL, _POLL_DOTS_LONG, _POLL_PCT],
}
