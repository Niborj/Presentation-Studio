"""Plug-in forms for data slides (2.0, second wave): eight more ways to draw numbers, all from native shapes.

chart       ranked     one series as horizontal bars, longest first, the category left of each bar, its value at the end
            slope      two points in time: one line per thing from its first value to its last, labelled at both ends
            spark      small multiples: a row of quiet cards, one small line each, its last value set large
range_bars  dumbbell   each range as two dots joined by a bar on a shared scale, low dot left, high dot right
dot_matrix  hundred    a ten by ten square of cells with the counted share lit, the number large beside it
funnel      bars       the stages as centred bars narrowing down the slide, the share kept written between them
matrix      cards      four cards in a two by two, the axes named as ramps of light along the left and the foot
table       spotlight  one column lifted out of a quiet ruled grid as a lit plate that runs the table's full height

Each form plans its layout with one function (`_*_plan`): `fits` asks whether a plan exists, the form draws the plan,
and a form asked for by name with content it cannot hold hands the slide back to the archetype's original layout.
"""
from __future__ import annotations

import math
import re

from ...core import emu
from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, diagram_headline, form, frame_motion, hand_back, headline_and_kicker, \
    source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
ON_LIT = "FFFFFF"                   # words and marks on a lit feature panel
FLOOR = 6.3                         # content ends here (the source line is below)
TOP = 2.3                           # content starts here under a two-line headline


# ================================================================== shared pieces
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text, role: str, pt: float) -> float:
    return textfit.width_pt(plain(str(text)), role, pt) / 72


def _lines(text, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72))


def _size(texts, role: str, w: float, h: float, hi: float, lo: float, ls: float = 1.15, lines: int | None = None):
    """The largest size from `hi` down to `lo` at which every text fits w x h in `lines` lines; None when one cannot."""
    pt = hi
    for t in texts:
        if not t:
            continue
        m = textfit.fit(plain(str(t)), role, max(0.2, w) * 72, h * 72, pt, lo, ls, max_lines=lines)
        if not m.fits or m.broken_word:
            return None
        pt = min(pt, m.pt)
    return pt


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _quiet(c) -> str:
    """The colour of the marks that are not lit: the brand green where the lit colour is the accent, else the soft
    green (on white the lit colour is the brand green itself; on the green surface the brand is the accent)."""
    lit = _lit(c)
    return c.s["brand"] if c.s["brand"].upper() != lit.upper() else c.s["accent_soft"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _small_ink(c) -> str:
    """Small type straight on the slide: secondary on dark grounds, where a look's backdrop glow can rise behind it."""
    return c.s["text_secondary"] if c.dark else _caption(c)


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60,
              color: str | None = None):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _cell(c, *a, **kw):
    """A short label in a set of them (a value, a category): marked tabular, as a table's cells are."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _rr(c, w: float, h: float, radius: float | None = None) -> dict:
    return {"adj": int(min(50000, c.radius(radius) / max(0.01, min(w, h)) * 100000))}


def _diagram_top(spec: dict) -> float:
    """Where a diagram may start under `diagram_headline`, known before the slide exists. Measured at the narrower
    headline width of the looks that set a page number top right, so no look draws the headline deeper than this."""
    hl = plain(spec.get("headline") or "")
    one = textfit.fit(hl, "headline", 11.0 * 72, 99 * 72, 30, 24, 1.0, max_lines=1) if hl else None
    return 1.58 if (one is None or (one.fits and len(one.lines) <= 1)) else 2.0


# ------------------------------------------------------------------ numbers
_NUM = re.compile(r"^\s*([-−+]?)\s*([$€£¥]?)\s*(\d[\d,]*(?:\.\d+)?|\.\d+)\s*([kKmMbB]n?|%|x|×)?\s*$")
_MULT = {"k": 1e3, "m": 1e6, "b": 1e9, "bn": 1e9}


def _num(v) -> float | None:
    """A value as a number: 42, 4.2, '3,400', '1.2M', '45%'; None for anything that is not one number."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    mt = _NUM.match(plain(str(v)))
    if not mt:
        return None
    x = float(mt.group(3).replace(",", ""))
    suf = (mt.group(4) or "").lower()
    x *= _MULT.get(suf, 1.0)
    return -x if mt.group(1) in ("-", "−") else x


def _decimals(vals) -> int:
    """How many decimals the data itself uses (at most two), so 4.5 and 12 are set as 4.5 and 12.0 only when they must."""
    d = 0
    for v in vals:
        if v is None:
            continue
        s = f"{abs(v):.6f}".rstrip("0")
        d = max(d, len(s.split(".")[1]) if "." in s else 0)
    return min(d, 2)


def _fmt(v: float, dec: int = 0, unit: str = "") -> str:
    s = f"{abs(v):,.{dec}f}"
    s = ("-" if v < 0 else "") + s
    u = (unit or "").strip()
    if not u:
        return s
    if u in ("%", "x", "×", "pp") or u.startswith("%"):
        return s + u
    if u in ("$", "€", "£", "¥"):
        return ("-" if v < 0 else "") + u + s.lstrip("-")
    return f"{s} {u}"


_XFMT = re.compile(r'^(?:"([^"]*)"|([$€£¥]))?\s*([#,0]*0)(?:\.(0+))?\s*(%)?\s*(?:"([^"]*)")?$')


def _labeller(ch: dict, vals):
    """How the chart's values are written: from its label_format (the simple Excel formats: 0, 0.0, #,##0, a
    currency or quoted prefix, a quoted suffix, a percent sign) when it sets one, else from the data and its unit.
    None when the label_format is one these layouts cannot honour."""
    fmt = ch.get("label_format")
    unit = str(ch.get("unit") or "")
    if not fmt:
        dec = _decimals(vals)
        return lambda v: _fmt(v, dec, unit)
    mt = _XFMT.match(str(fmt).split(";")[0].strip())
    if not mt:
        return None
    pre = mt.group(1) or mt.group(2) or ""
    dec = len(mt.group(4) or "")
    pct = bool(mt.group(5))
    suf = mt.group(6) or ""
    sep = "," if "," in mt.group(3) else ""

    def out(v: float) -> str:
        x = v * 100 if pct else v
        body = f"{abs(x):{sep}.{dec}f}"
        return ("-" if x < 0 else "") + pre + body + ("%" if pct else "") + suf
    return out


# ------------------------------------------------------------------ chart specs
def _chart(spec: dict):
    """The chart's categories, series and values as floats, or None when it is not a plain numeric chart."""
    ch = spec.get("chart")
    if not isinstance(ch, dict) or ch.get("data_table"):
        return None                                   # the chart's own data table is a part these layouts do not draw
    cats = [plain(str(x)) for x in ch.get("categories") or []]
    ser = [s for s in ch.get("series") or [] if isinstance(s, dict)]
    if not cats or not ser or len(ser) != len(ch.get("series") or []):
        return None
    vals = []
    for s in ser:
        v = list(s.get("values") or [])
        if len(v) != len(cats) or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in v):
            return None
        vals.append([float(x) for x in v])
    return ch, cats, ser, vals


def _insight(spec: dict) -> dict | None:
    ins = spec.get("insight")
    if isinstance(ins, str):
        ins = {"text": ins}
    if not isinstance(ins, dict) or not (ins.get("text") or ins.get("value")):
        return None
    return ins


INS_W = 3.55                        # the insight column beside a chart


def _insight_plan(ins: dict | None, h: float):
    """Sizes for the insight column (value large, its sentence under it), or None when it will not fit."""
    if ins is None:
        return {}
    w = INS_W - 0.36
    v_pt = 0
    vh = 0.0
    if ins.get("value"):
        v_pt = _size([ins["value"]], "headline", w, 1.2, 60, 36, 0.9, 1)
        if v_pt is None:
            return None
        vh = textfit.text_height_pt(1, "headline", v_pt, 0.9) / 72
    t_pt = _size([ins.get("text")], "body", w, h - vh - 0.3, 18, 14, 1.2, 7) if ins.get("text") else 0
    if t_pt is None:
        return None
    th = _h(ins["text"], "body", t_pt, w, 1.2) if ins.get("text") else 0.0
    return {"v_pt": v_pt, "vh": vh, "t_pt": t_pt, "th": th}


def _draw_insight(c, m, ins: dict, plan: dict, x: float, y0: float, y1: float, delay: int = 0):
    """The insight column: a fading rule, the value large in the accent, the sentence under it."""
    rule = _hairline(c, x, y0 + 0.05, 0, name="Insight Rule", vertical=True, length=y1 - y0 - 0.1)
    tx, w = x + 0.36, INS_W - 0.36
    block = plan["vh"] + ((0.22 + plan["th"]) if plan["th"] else 0.0)
    y = y0 + max(0.0, (y1 - y0 - block) * 0.42)
    v = c.text(tx, y, w, plan["vh"] + 0.04, plain(str(ins["value"])), name="Insight Value", number=True,
               size=plan["v_pt"], min_size=plan["v_pt"], font_role="headline", color=c.accent_text, max_lines=1,
               line_spacing=0.9, autofit=False, balance=False) if ins.get("value") else None
    t = c.text(tx, y + (plan["vh"] + 0.22 if v else 0.0), w, plan["th"] + 0.06, ins["text"], name="Insight Text",
               size=plan["t_pt"], min_size=plan["t_pt"], line_spacing=1.2, color=c.s["text"], balance=False) \
        if ins.get("text") else None
    m.add(rule, "wipe", "after", direction="top", delay=delay, dur=450)
    m.add(v, "zoom_fade", "with", delay=delay + 150, dur=600, scale_from=0.85, level="subtle")
    m.add(t, "fade", "with", delay=delay + 300, dur=500, level="subtle")
    return rule, v, t


# ================================================================== chart: ranked
def _ranked_plan(spec: dict):
    got = _chart(spec)
    if got is None:
        return None
    ch, cats, ser, vals = got
    if ch.get("type", "column") not in ("bar", "column") or len(ser) != 1 or ch.get("data_table"):
        return None
    n = len(cats)
    v = vals[0]
    if not 3 <= n <= 10 or min(v) < 0 or max(v) <= 0:
        return None
    ins = _insight(spec)
    ip = _insight_plan(ins, FLOOR - TOP)
    if ip is None:
        return None
    x1 = (R - INS_W - 0.45) if ins else R          # the bars' region ends here
    order = sorted(range(n), key=lambda i: -v[i])  # longest first; equal values keep the order given
    hl = ch.get("highlight")
    lit = hl - 1 if isinstance(hl, int) and not isinstance(hl, bool) and 1 <= hl <= n else order[0]
    fm = _labeller(ch, v)
    if fm is None:
        return None
    labels = [fm(x) for x in v]
    pitch = min({3: 1.12, 4: 1.0, 5: 0.86}.get(n, 0.8), (FLOOR - TOP) / n)
    for l_pt, v_pt in ((22, 26), (20, 24), (19, 22), (18, 20), (17, 19), (16, 18), (15, 16), (14, 15), (13, 14)):
        # one line per label where the row is thin, two where it has the height for them
        two = pitch >= 0.62 + (l_pt - 13) * 0.03
        lw = min(3.6, max(1.2, max(_one_line(cat, "body_semibold", l_pt) for cat in cats) + 0.1))
        if any(_lines(cat, "body_semibold", l_pt, lw) > (2 if two else 1) for cat in cats):
            continue
        if any(_h(cat, "body_semibold", l_pt, lw, 1.05) > pitch - 0.08 for cat in cats):
            continue
        vw = max(_one_line(s, "headline", v_pt) for s in labels) + 0.1
        x0 = L + lw + 0.36                         # the bars' common baseline
        track = x1 - x0 - 0.18 - vw
        if track < 3.2 or v_pt > pitch * 72 * 0.62:
            continue
        bh = min(0.52, max(0.2, pitch * 0.5))
        return {"cats": cats, "v": v, "labels": labels, "order": order, "lit": lit, "n": n, "pitch": pitch, "bh": bh,
                "l_pt": l_pt, "v_pt": v_pt, "lw": lw, "x0": x0, "track": track, "vw": vw, "ins": ins, "ip": ip,
                "x1": x1, "y0": TOP + max(0.0, (FLOOR - TOP - pitch * n) * 0.42)}
    return None


@form("chart", "ranked", original="classic", fits=lambda s: _ranked_plan(s) is not None)
def chart_ranked(spec: dict, ctx: Ctx):
    """One series as ranked horizontal bars, longest first: each category at the left of its bar and its value at the
    bar's end, the highlighted (or the first) bar lit. For 3-10 categories of one measure where the order is the point."""
    plan = _ranked_plan(spec)
    if plan is None:
        return hand_back("chart", spec, ctx, "chart 'ranked' holds one series of 3-10 bar or column values; drawn as a chart")
    rec = ctx.deck.add("chart", "Title Only")
    rec.meta["variant"] = "ranked"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    cats, v, labels, order, lit_i = plan["cats"], plan["v"], plan["labels"], plan["order"], plan["lit"]
    pitch, bh, x0, track, y0 = plan["pitch"], plan["bh"], plan["x0"], plan["track"], plan["y0"]
    vmax = max(v)
    lit, quiet = _lit(c), _quiet(c)
    base = _hairline(c, x0 - 0.02, y0 + 0.06, 0, name="Baseline", vertical=True, length=pitch * plan["n"] - 0.12, alpha=70)
    rows, lit_bar = [], None
    for k, i in enumerate(order):
        cy = y0 + pitch * k + pitch / 2
        on = i == lit_i
        lab = _cell(c, L, cy - (pitch - 0.08) / 2, plan["lw"], pitch - 0.08, cats[i], name=f"Category {k + 1} Label",
                    size=plan["l_pt"], min_size=plan["l_pt"], font_role="body_semibold", anchor="ctr", line_spacing=1.05,
                    color=c.accent_text if on else c.s["text"], max_lines=2, balance=False)
        # a zero draws no bar at all, its value standing on the baseline (a sliver would claim a little)
        w = track * v[i] / vmax if v[i] > 0 else 0.0
        if w > 0:
            w = max(0.05, w)
        col = lit if on else quiet
        bar = c.shape("roundRect", x0, cy - bh / 2, w, bh, name=f"Category {k + 1} Bar", role="diagram", overlap_ok=True,
                      adj=_rr(c, w, bh, 0.06), descr=f"{cats[i]}: {labels[i]}",
                      fill_raw=fx.linear([(col, 0, 62 if on else 45), (col, 100, 100 if on else 85)], 0),
                      line_raw=fx.rim_line(c.dark, 0.5) if bh >= 0.25 else NOLINE,
                      effects_raw=fx.effects(fx.glow(lit, 6, 30)) if (on and c.dark) else fx.depth(w, bh, c.dark)) \
            if w > 0 else None
        val = _cell(c, x0 + w + 0.16, cy - 0.3, plan["vw"], 0.6, labels[i], name=f"Category {k + 1} Value",
                    size=plan["v_pt"], min_size=plan["v_pt"], font_role="headline", anchor="ctr", max_lines=1,
                    color=c.accent_text if on else c.s["text_secondary"], autofit=False, balance=False)
        rows.append((lab, bar, val))
        if on and bar is not None:
            lit_bar = bar
    m.add(base, "wipe", "after", direction="top", dur=450)
    for k, (lab, bar, val) in enumerate(rows):
        dl = 120 + k * 140
        m.add(lab, "fade", "with", delay=dl, dur=380, level="subtle")
        m.add(bar, "wipe", "with", delay=dl + 60, dur=620, direction="left", level="subtle")
        m.add(val, "fade", "with", delay=dl + 480, dur=360)
    if lit_bar is not None and lit_bar.w >= 1.2:
        # a sweep of light rests on the lit bar: the one part lit for a reason
        living.beam(c, m, lit_bar.x, lit_bar.y, lit_bar.w, lit_bar.h, name="Lit Bar Sweep", color=ON_LIT,
                    delay=140 * len(rows) + 900)
    if plan["ins"]:
        _draw_insight(c, m, plan["ins"], plan["ip"], plan["x1"] + 0.45, y0, y0 + pitch * plan["n"])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== chart: slope
def _slope_lines(spec: dict):
    """(names, pairs, ends, lit index, chart) for a slope chart, or None. Two orientations: two categories (the two
    points in time) and a line per series, or two series (before and after) and a line per category."""
    got = _chart(spec)
    if got is None:
        return None
    ch, cats, ser, vals = got
    kind = ch.get("type", "column")
    if kind in ("doughnut", "stacked", "area", "butterfly"):
        return None
    hl = ch.get("highlight")
    # two by two reads either way: a line chart runs along its categories, a column chart's series are the moments
    per_series = len(cats) == 2 and (kind == "line" or len(ser) != 2 or isinstance(hl, str))
    if per_series:
        names = [plain(str(s.get("name") or "")) for s in ser]
        pairs = [(v[0], v[1]) for v in vals]
        ends = cats
        lit = next((i for i, nm in enumerate(names) if isinstance(hl, str) and nm == plain(hl)), None)
    elif len(ser) == 2:
        names = cats
        pairs = list(zip(vals[0], vals[1]))
        ends = [plain(str(s.get("name") or "")) for s in ser]
        lit = hl - 1 if isinstance(hl, int) and not isinstance(hl, bool) and 1 <= hl <= len(cats) else None
    else:
        return None
    if not 2 <= len(names) <= 8 or not all(names) or not all(ends):
        return None
    if lit is None:                                   # the steepest line is the story
        lit = max(range(len(pairs)), key=lambda i: (abs(pairs[i][1] - pairs[i][0]), -i))
    return names, pairs, ends, lit, ch


def _spread(want: list[float], gap: float, lo: float, hi: float) -> list[float]:
    """Label centres as near their points as they can be, at least `gap` apart and inside lo..hi."""
    order = sorted(range(len(want)), key=lambda i: want[i])
    ys = [want[i] for i in order]
    for k in range(1, len(ys)):
        ys[k] = max(ys[k], ys[k - 1] + gap)
    over = ys[-1] - hi
    if over > 0:
        ys[-1] -= over
        for k in range(len(ys) - 2, -1, -1):
            ys[k] = min(ys[k], ys[k + 1] - gap)
    if ys[0] < lo:
        shift = lo - ys[0]
        ys = [y + shift for y in ys]
    out = [0.0] * len(want)
    for k, i in enumerate(order):
        out[i] = ys[k]
    return out


def _slope_plan(spec: dict):
    got = _slope_lines(spec)
    if got is None:
        return None
    names, pairs, ends, lit, ch = got
    n = len(names)
    ins = _insight(spec)
    ip = _insight_plan(ins, FLOOR - TOP)
    if ip is None:
        return None
    x1 = (R - INS_W - 0.45) if ins else R
    flat = [v for p in pairs for v in p]
    fm = _labeller(ch, flat)
    if fm is None:
        return None
    vals = [(fm(a), fm(b)) for a, b in pairs]
    yt, yb = TOP + 0.62, FLOOR - 0.2                # the points' range; the two end names sit above it
    lo, hi = min(flat), max(flat)
    span = hi - lo

    def Y(v):
        return (yt + yb) / 2 if span <= 0 else yb - (v - lo) / span * (yb - yt)
    pa, pb = [Y(a) for a, _ in pairs], [Y(b) for _, b in pairs]
    best = None
    for l_pt in (19, 18, 17, 16, 15, 14, 13):
        v_pt = l_pt + 1
        gap = max(l_pt, v_pt) * 1.42 / 72
        lh = max(l_pt, v_pt) * 1.4 / 72
        if gap * (n - 1) > FLOOR - lh / 2 - (yt - 0.1):
            continue
        nw = max(_one_line(nm, "body_semibold", l_pt) for nm in names) + 0.08
        vw = max(_one_line(s, "headline", v_pt) for pr in vals for s in pr) + 0.08
        both = x1 - L - 2 * (nw + vw + 0.5)       # names at both ends
        one = x1 - L - (nw + vw + 0.5) - (vw + 0.4)
        # more than three lines meet the right axis in a crowd: each end is named there or nobody can tell where a line
        # ended (2.0 review), so they take smaller type for the room, and a slide that cannot name them goes elsewhere
        if both >= (3.4 if (ins or n > 3) else 4.6):
            names_right, plot = True, both
        elif one >= 3.4 and n <= 3:
            names_right, plot = False, one
        else:
            continue
        xa = L + nw + vw + 0.5
        xb = xa + plot
        la = _spread(pa, gap, yt - 0.1, FLOOR - lh / 2)
        lb = _spread(pb, gap, yt - 0.1, FLOOR - lh / 2)
        e_pt = 16
        if any(_one_line(e, "body_semibold", e_pt) > (nw + vw + 0.3 if k == 0 else (x1 - xb) - 0.1) for k, e in enumerate(ends)):
            e_pt = 13
            if any(_one_line(e, "body_semibold", e_pt) > (nw + vw + 0.3 if k == 0 else (x1 - xb) - 0.1)
                   for k, e in enumerate(ends)):
                continue
        # how far the most crowded label has to move off its point: smaller type until that is small
        push = max(abs(u - w) for u, w in zip(la + lb, pa + pb))
        got = {"names": names, "pairs": pairs, "ends": ends, "lit": lit, "vals": vals, "n": n, "l_pt": l_pt,
               "v_pt": v_pt, "e_pt": e_pt, "nw": nw, "vw": vw, "xa": xa, "xb": xb, "x1": x1, "yt": yt, "yb": yb,
               "pa": pa, "pb": pb, "la": la, "lb": lb, "lh": lh, "names_right": names_right, "ins": ins, "ip": ip,
               "push": push}
        if push <= 0.3:
            return got
        if best is None or push < best["push"] - 0.05 and l_pt >= 15:
            best = got
    return best


@form("chart", "slope", original="classic", fits=lambda s: _slope_plan(s) is not None)
def chart_slope(spec: dict, ctx: Ctx):
    """Two points in time as a slope chart: one line per thing, from its first value on the left axis to its last on
    the right, labelled at both ends, the steepest (or the highlighted) line lit. For before-and-after comparisons
    of 2-8 things, where who moved most is the point. More than three lines are named at both ends."""
    plan = _slope_plan(spec)
    if plan is None:
        return hand_back("chart", spec, ctx, "chart 'slope' needs two points in time (two categories or two series) and "
                         "2-8 lines; drawn as a chart")
    rec = ctx.deck.add("chart", "Title Only")
    rec.meta["variant"] = "slope"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    xa, xb, yt, yb, n = plan["xa"], plan["xb"], plan["yt"], plan["yb"], plan["n"]
    lit_i = plan["lit"]
    lit, quiet = _lit(c), c.s["accent_soft"]          # the context lines in the soft green, the story in the lit one
    l_pt, v_pt, lh = plan["l_pt"], plan["v_pt"], plan["lh"]
    # the two moments: a fading axis under each, its name above it
    axes = [_hairline(c, x, yt - 0.3, 0, name=f"Axis {k + 1}", vertical=True, length=yb - yt + 0.6, alpha=55)
            for k, x in enumerate((xa, xb))]
    e0 = c.text(L, TOP, xa - L + 0.0, 0.34, plan["ends"][0], name="Start Label", size=plan["e_pt"], min_size=plan["e_pt"],
                font_role="body_semibold", color=c.s["text_secondary"], align="r", max_lines=1, autofit=False, balance=False)
    e1 = c.text(xb, TOP, plan["x1"] - xb, 0.34, plan["ends"][1], name="End Label", size=plan["e_pt"], min_size=plan["e_pt"],
                font_role="body_semibold", color=c.s["text_secondary"], max_lines=1, autofit=False, balance=False)
    order = [i for i in range(n) if i != lit_i] + [lit_i]       # the lit line is drawn last, over the others
    made = {}
    boxes = []
    for i in order:
        on = i == lit_i
        col = lit if on else quiet
        pa, pb = (xa, plan["pa"][i]), (xb, plan["pb"][i])
        path = living.Path.line(pa, pb)
        ln = living.link(c, path, name=f"Line {i + 1}", color=col, width=3.0 if on else 1.6, lit=on,
                         alpha=None if on else (60 if c.dark else 90),
                         role="diagram")
        d = 0.2 if on else 0.14
        dots = [c.shape("ellipse", p[0] - d / 2, p[1] - d / 2, d, d, name=f"Line {i + 1} Dot {k + 1}", role="diagram",
                        overlap_ok=True, line_raw=NOLINE,
                        fill_raw=living.dot_fill(c, col)[0] if on else fx.shade_fill(col),
                        effects_raw=living.dot_fill(c, col)[1] if on else "") for k, p in enumerate((pa, pb))]
        # left: the name, then the first value against the axis; right: the last value, then (room allowing) the name
        ya, yb_ = plan["la"][i], plan["lb"][i]
        ink = c.accent_text if on else c.s["text"]
        sec = c.accent_text if on else c.s["text_secondary"]
        nm_l = _cell(c, L, ya - lh / 2, plan["nw"], lh, plan["names"][i], name=f"Line {i + 1} Name", size=l_pt, min_size=l_pt,
                     font_role="body_semibold", color=ink, align="r", anchor="ctr", max_lines=1, line_spacing=1.0, autofit=False, balance=False)
        v_l = _cell(c, xa - 0.22 - plan["vw"], ya - lh / 2, plan["vw"], lh, plan["vals"][i][0], name=f"Line {i + 1} First Value",
                    size=v_pt, min_size=v_pt, font_role="headline", color=sec, align="r", anchor="ctr", max_lines=1, line_spacing=1.0,
                    autofit=False, balance=False)
        v_r = _cell(c, xb + 0.22, yb_ - lh / 2, plan["vw"], lh, plan["vals"][i][1], name=f"Line {i + 1} Last Value",
                    size=v_pt, min_size=v_pt, font_role="headline", color=sec, max_lines=1, line_spacing=1.0, autofit=False, balance=False,
                    anchor="ctr")
        nm_r = _cell(c, xb + 0.22 + plan["vw"] + 0.14, yb_ - lh / 2, plan["nw"], lh, plan["names"][i],
                     name=f"Line {i + 1} End Name", size=l_pt, min_size=l_pt, font_role="body_semibold", color=ink,
                     anchor="ctr", max_lines=1, line_spacing=1.0, autofit=False, balance=False) if plan["names_right"] else None
        # a label pushed off its point is tied back to it by a short leader
        leads = []
        for k, (p, ly, x_lab) in enumerate(((pa, ya, xa - 0.2), (pb, yb_, xb + 0.2))):
            if abs(ly - p[1]) > 0.06:
                leads.append(c.line(p[0], p[1], x_lab, ly, name=f"Line {i + 1} Leader {k + 1}", color=c.s["text_muted"],
                                    width=0.75, role="decor"))
        made[i] = (ln, dots, [nm_l, v_l, v_r, nm_r], leads, path)
        boxes += [e.box for e in (nm_l, v_l, v_r, nm_r) if e is not None]
    m.stagger(axes, "wipe", first="after", gap=120, direction="top", dur=500)
    m.add(e0, "fade", "with", delay=150, dur=400)
    m.add(e1, "fade", "with", delay=270, dur=400)
    k = 0
    for i in order:
        ln, dots, labels, leads, path = made[i]
        on = i == lit_i
        trig = m.step if (on and ctx.trigger == "click") else ("after" if on else "with")
        dl = 0 if trig != "with" else 350 + k * 110
        m.add(dots[0], "zoom_fade", trig, delay=dl, dur=320, scale_from=0.4)
        m.add(labels[0], "fade", "with", delay=dl, dur=320, level="subtle" if on else "standard")
        m.add(labels[1], "fade", "with", delay=dl, dur=320, level="subtle" if on else "standard")
        m.add(ln, "wipe", "with", delay=dl + 120, dur=700 if on else 520, direction="left", level="subtle" if on else "standard")
        m.add(dots[1], "zoom_fade", "with", delay=dl + 700, dur=320, scale_from=0.4)
        for e in labels[2:] + leads:
            m.add(e, "fade", "with", delay=dl + 760, dur=320, level="subtle" if on else "standard")
        k += 1
    ln, dots, labels, leads, path = made[lit_i]
    if path.length() > 1.2:
        # light runs the lit line and comes to rest inside its end dot: never mid-line, where it would read as a
        # value between the two moments
        end = (xb, plan["pb"][lit_i])
        living.packets(c, m, living.Path.line((xa, plan["pa"][lit_i]), end), name="Lit Line Light", color=lit, tail=1,
                       delay=1600, t0=0.999, count=1, size=0.11)
    if plan["ins"]:
        _draw_insight(c, m, plan["ins"], plan["ip"], plan["x1"] + 0.45, TOP, FLOOR)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== chart: spark
def _spark_cards(spec: dict):
    """(names, series of points, first and last point names, lit index, chart): one card per series over the
    categories, or one per category over the series when the series are the points in time."""
    got = _chart(spec)
    if got is None:
        return None
    ch, cats, ser, vals = got
    kind = ch.get("type", "column")
    if kind in ("doughnut", "stacked", "butterfly"):
        return None
    hl = ch.get("highlight")
    if 2 <= len(ser) <= 6 and len(cats) >= 3:
        names = [plain(str(s.get("name") or "")) for s in ser]
        pts = vals
        ends = (cats[0], cats[-1])
        lit = next((i for i, nm in enumerate(names) if isinstance(hl, str) and nm == plain(hl)), None)
    elif kind != "line" and len(ser) >= 3 and 2 <= len(cats) <= 6:
        names = cats
        pts = [[vals[s][i] for s in range(len(ser))] for i in range(len(cats))]
        ends = (plain(str(ser[0].get("name") or "")), plain(str(ser[-1].get("name") or "")))
        lit = hl - 1 if isinstance(hl, int) and not isinstance(hl, bool) and 1 <= hl <= len(cats) else None
    else:
        return None
    if not all(names) or len(pts[0]) > 24:
        return None
    return names, pts, ends, lit, ch


def _spark_plan(spec: dict):
    got = _spark_cards(spec)
    if got is None:
        return None
    names, pts, ends, lit, ch = got
    n = len(names)
    gap = 0.24
    cw = (CW - gap * (n - 1)) / n
    pad = 0.28 if cw >= 2.2 else 0.22
    iw = cw - 2 * pad
    fm = _labeller(ch, [v for p in pts for v in p])
    if fm is None:
        return None
    first = [fm(p[0]) for p in pts]
    last = [fm(p[-1]) for p in pts]
    ins = _insight(spec)
    ins_h, ins_v, ins_t = 0.0, 0, 0
    if ins:
        iv = plain(str(ins.get("value") or ""))
        ins_v = _size([iv], "headline", 3.2, 0.9, 48, 32, 0.9, 1) if iv else 0
        vw_ = (_one_line(iv, "headline", ins_v) + 0.5) if iv else 0.0
        ins_t = _size([ins.get("text")], "body", CW - vw_ - 0.6, 0.8, 18, 14, 1.2, 2) if ins.get("text") else 0
        if ins_v is None or ins_t is None:
            return None
        ins_h = 0.84
    room = FLOOR - TOP - (ins_h + 0.2 if ins else 0.0)
    t_pt = _size(names, "body_semibold", iw, 0.62, 19 if n <= 3 else 17, 13, 1.05, 2)
    if t_pt is None:
        return None
    th = max(_h(nm, "body_semibold", t_pt, iw, 1.05) for nm in names)
    e_pt = 10.5 if n >= 5 else 11
    ew = max(_one_line(e, "body", e_pt) for e in ends)
    if 2 * ew + 0.3 > iw:
        return None
    v_hi = {2: 64, 3: 54, 4: 46, 5: 38, 6: 32}.get(n, 32)
    for v_try in range(v_hi, 25, -4):
        # the number steps down before the line gets too flat to read a shape in
        v_pt = _size(last, "headline", iw, 1.1, v_try, 24, 0.9, 1)
        if v_pt is None:
            return None
        vh = textfit.text_height_pt(1, "headline", v_pt, 0.9) / 72
        sh = room - (pad + th + 0.12 + vh + 0.22 + 0.26 + pad)   # the line's own height
        if sh >= 0.7:
            break
    else:
        return None
    sh = min(sh, 2.2)
    ch_ = pad + th + 0.12 + vh + 0.22 + sh + 0.26 + pad
    return {"names": names, "pts": pts, "ends": ends, "lit": lit, "n": n, "cw": cw, "gap": gap, "pad": pad, "iw": iw,
            "first": first, "last": last, "t_pt": t_pt, "th": th, "v_pt": v_pt, "vh": vh, "e_pt": e_pt, "sh": sh, "ch": ch_,
            "ins": ins, "ins_h": ins_h, "ins_v": ins_v, "ins_t": ins_t,
            "y0": TOP + max(0.0, (room - ch_) * 0.4)}


def _spark_path(xs: float, ys: float, w: float, h: float, pts: list[float]):
    lo, hi = min(pts), max(pts)
    k = len(pts)
    out = []
    for j, v in enumerate(pts):
        x = xs + w * j / (k - 1)
        y = ys + h / 2 if hi == lo else ys + h - (v - lo) / (hi - lo) * h
        out.append((x, y))
    return out


@form("chart", "spark", original="classic", fits=lambda s: _spark_plan(s) is not None)
def chart_spark(spec: dict, ctx: Ctx):
    """Small multiples: a row of quiet cards, one small line each and its last value set large. For showing that
    several things all moved the same way; each line keeps its own scale, so the shape is what compares."""
    from ..glyphs import Pen, stroke
    from .signature import feature_panel
    plan = _spark_plan(spec)
    if plan is None:
        return hand_back("chart", spec, ctx, "chart 'spark' needs 2-6 series (or categories) over three or more points "
                         "with short names; drawn as a chart")
    rec = ctx.deck.add("chart", "Title Only")
    rec.meta["variant"] = "spark"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    n, cw, gap, pad, iw, y0 = plan["n"], plan["cw"], plan["gap"], plan["pad"], plan["iw"], plan["y0"]
    ch_ = plan["ch"]
    made, lit_path = [], None
    for i in range(n):
        x = L + i * (cw + gap)
        on = i == plan["lit"]
        card = feature_panel(c, x, y0, cw, ch_, name=f"Card {i + 1}") if on else c.panel(x, y0, cw, ch_, name=f"Card {i + 1}")
        ink = ON_LIT if on else c.s["text"]
        col = ON_LIT if on else _lit(c)
        cap = ON_LIT if on else _caption(c, card.fill)
        on_card = {"container": card.id}
        y = y0 + plan["pad"]
        title = c.text(x + pad, y, iw, plan["th"] + 0.04, plan["names"][i], name=f"Card {i + 1} Title", size=plan["t_pt"],
                       min_size=plan["t_pt"], font_role="body_semibold", color=ink, max_lines=2, line_spacing=1.05,
                       balance=False, **on_card)
        y += plan["th"] + 0.12
        val = c.text(x + pad, y, iw, plan["vh"] + 0.04, plan["last"][i], name=f"Card {i + 1} Value", size=plan["v_pt"],
                     min_size=plan["v_pt"], font_role="headline", color=ink, number=not on, max_lines=1, line_spacing=0.9,
                     autofit=False, balance=False, **on_card)
        y += plan["vh"] + 0.22
        sx0, sw = x + pad + 0.06, iw - 0.12
        xy = _spark_path(sx0, y + 0.08, sw, plan["sh"] - 0.16, plan["pts"][i])
        pen = Pen().move(xy[0])
        for p in xy[1:]:
            pen.line(p)
        area_pen = Pen().move((xy[0][0], y + plan["sh"]))
        for p in xy:
            area_pen.line(p)
        area_pen.line((xy[-1][0], y + plan["sh"])).close()
        bx0, by0, bx1, by1 = area_pen.bbox()
        area = c.custom_shape(bx0, by0, bx1 - bx0, by1 - by0, area_pen.xml((bx0, by0, bx1, by1)), name=f"Card {i + 1} Area",
                              role="decor", fill_raw=fx.linear([(col, 0, 30 if on else 24), (col, 100, 0)], 90),
                              line_raw=NOLINE)
        area.container = card.id
        line = stroke(c, pen, name=f"Card {i + 1} Line", color=col, width=2.4, role="diagram",
                      glow=4 if (c.dark and not on) else 0.0)
        line.container = card.id
        d = 0.16
        end = c.shape("ellipse", xy[-1][0] - d / 2, xy[-1][1] - d / 2, d, d, name=f"Card {i + 1} End", role="diagram",
                      overlap_ok=True, line_raw=NOLINE, fill_raw=living.dot_fill(c, col)[0],
                      effects_raw=living.dot_fill(c, col)[1], container=card.id)
        y += plan["sh"] + 0.04
        e0 = c.text(x + pad, y, iw / 2, 0.22, plan["ends"][0], name=f"Card {i + 1} Start", size=plan["e_pt"],
                    min_size=plan["e_pt"], color=cap, max_lines=1, autofit=False, balance=False, **on_card)
        e1 = c.text(x + pad + iw / 2, y, iw / 2, 0.22, plan["ends"][1], name=f"Card {i + 1} End Label", size=plan["e_pt"],
                    min_size=plan["e_pt"], color=cap, align="r", max_lines=1, autofit=False, balance=False, **on_card)
        made.append((card, title, val, area, line, end, e0, e1, on))
        if on:
            lit_path = living.Path.polyline(xy)
    for i, (card, title, val, area, line, end, e0, e1, on) in enumerate(made):
        trig = m.step if (on and ctx.trigger == "click") else ("after" if i == 0 or on else "with")
        dl = 0 if trig != "with" else i * 160
        m.add(card, "zoom_fade" if on else "float_up", trig, delay=dl, dur=560, scale_from=0.94, offset=0.02, level="subtle")
        m.add(title, "fade", "with", delay=dl + 140, dur=360)
        m.add(val, "zoom_fade", "with", delay=dl + 200, dur=480, scale_from=0.85, level="subtle")
        m.add(line, "wipe", "with", delay=dl + 300, dur=800, direction="left", level="subtle")
        m.add(area, "wipe", "with", delay=dl + 360, dur=800, direction="left")
        m.add(end, "zoom_fade", "with", delay=dl + 1050, dur=300, scale_from=0.4)
        m.add(e0, "fade", "with", delay=dl + 300, dur=300)
        m.add(e1, "fade", "with", delay=dl + 1000, dur=300)
    if lit_path is not None and lit_path.length() > 1.2:
        living.packets(c, m, lit_path, name="Lit Line Light", color=ON_LIT, tail=2, delay=1800, t0=0.5)
    if plan["ins"]:
        ins = plan["ins"]
        iy = y0 + ch_ + 0.2
        band = c.panel(L, iy, CW, plan["ins_h"], name="Insight Band")
        iv = plain(str(ins.get("value") or ""))
        vw_ = (_one_line(iv, "headline", plan["ins_v"]) + 0.12) if iv else 0.0
        v = c.text(L + 0.36, iy, vw_, plan["ins_h"], iv, name="Insight Value", number=True, size=plan["ins_v"],
                   min_size=plan["ins_v"], font_role="headline", color=c.accent_text, anchor="ctr", max_lines=1,
                   line_spacing=0.9, autofit=False, balance=False, container=band.id) if iv else None
        tx = L + 0.36 + (vw_ + 0.36 if iv else 0.0)
        t = c.text(tx, iy + 0.1, R - 0.36 - tx, plan["ins_h"] - 0.2, ins["text"], name="Insight Text", size=plan["ins_t"],
                   min_size=plan["ins_t"], anchor="ctr", line_spacing=1.2, color=c.s["text"], max_lines=2,
                   container=band.id) if ins.get("text") else None
        m.add(band, "float_up", "after", dur=500, offset=0.02)
        m.add(v, "zoom_fade", "with", delay=150, dur=500, scale_from=0.85, level="subtle")
        m.add(t, "fade", "with", delay=250, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== range_bars: dumbbell
def _nice_ticks(lo: float, hi: float, k: int = 5) -> list[float]:
    """Round tick values from at or below `lo` to at or above `hi`, about k of them."""
    span = hi - lo
    if span <= 0:
        span = abs(hi) or 1.0
    raw = span / max(1, k - 1)
    mag = 10 ** math.floor(math.log10(raw))
    step = next(s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw)
    start = math.floor(lo / step + 1e-9) * step
    out, v = [], start
    while v < hi - 1e-9 or not out:
        out.append(round(v, 10))
        v += step
    out.append(round(v, 10))
    return out


def _dumbbell_plan(spec: dict):
    ranges = spec.get("ranges")
    if not isinstance(ranges, list) or not 2 <= len(ranges) <= 6:
        return None
    rows = []
    for r in ranges:
        if not isinstance(r, dict) or not plain(str(r.get("label") or "")):
            return None
        lo, hi = _num(r.get("min")), _num(r.get("max"))
        if lo is None or hi is None or lo > hi:
            return None
        rows.append((plain(str(r["label"])), lo, hi, plain(str(r["value"])) if r.get("value") not in (None, "") else None,
                     bool(r.get("highlight"))))
    n = len(rows)
    unit = str(spec.get("unit") or "")
    dlo, dhi = min(r[1] for r in rows), max(r[2] for r in rows)
    vmin = _num(spec.get("min")) if spec.get("min") is not None else (0.0 if dlo >= 0 else None)
    vmax = _num(spec.get("max")) if spec.get("max") is not None else None
    if spec.get("ticks"):
        ticks = [_num(t) for t in spec["ticks"]]
        if any(t is None for t in ticks) or len(ticks) < 2:
            return None
        vmin = min(ticks) if vmin is None else vmin
        vmax = max(ticks) if vmax is None else vmax
    else:
        nt = _nice_ticks(dlo if vmin is None else vmin, dhi if vmax is None else vmax)
        vmin = nt[0] if vmin is None else vmin
        vmax = nt[-1] if vmax is None else vmax
        ticks = [t for t in _nice_ticks(vmin, vmax) if vmin - 1e-9 <= t <= vmax + 1e-9]
    if vmax <= vmin or dlo < vmin - 1e-9 or dhi > vmax + 1e-9:
        return None                                   # a range off its own scale would be drawn wrong
    ticks = [t for t in ticks if vmin - 1e-9 <= t <= vmax + 1e-9]
    dec = _decimals([v for r in rows for v in r[1:3]])
    lows = [None if r[3] else _fmt(r[1], dec, unit) for r in rows]
    highs = [r[3] if r[3] else _fmt(r[2], dec, unit) for r in rows]
    for i, r in enumerate(rows):                     # one point: one label, at its right
        if r[3] is None and r[1] == r[2]:
            lows[i] = None
    lit = [i for i, r in enumerate(rows) if r[4]]
    if not lit:                                       # the best range: lowest where lower is better, else highest
        mid = [(r[1] + r[2]) / 2 for r in rows]
        pick = min if spec.get("lower_is_better") else max
        best = pick(mid)
        lit = [mid.index(best)]
    cap = unit + (f"  ·  {i18n.t('lower_better')}" if spec.get("lower_is_better") else "") if unit or spec.get("lower_is_better") else ""
    if cap.startswith("  ·  "):
        cap = cap[5:]
    axis_room = 0.62                                   # the axis and its tick numbers under the rows
    room = FLOOR - TOP - axis_room
    for l_pt in (21, 20, 19, 18, 17, 16, 15, 14, 13):
        v_pt = max(13, min(17, l_pt - 3))
        pitch = min(1.1, room / n)
        if pitch < l_pt * 1.2 * 2 / 72 + 0.12 and any(_lines(r[0], "body_semibold", l_pt, 3.4) > 1 for r in rows):
            continue
        if pitch < l_pt * 1.2 / 72 + 0.2:
            continue
        wls = [(_one_line(s, "body_semibold", v_pt) + 0.06 if s else 0.0) for s in lows]
        wrs = [_one_line(s, "body_semibold", v_pt) + 0.06 for s in highs]
        wl, wr = max(wls), max(wrs)
        if wr > 2.8:
            continue
        d = 0.26
        tdec = _decimals(ticks)
        tick_w = max(_one_line(_fmt(t, tdec), "body", 11) for t in ticks) + 0.1
        fl = [(r[1] - vmin) / (vmax - vmin) for r in rows]
        fh = [(r[2] - vmin) / (vmax - vmin) for r in rows]
        full = min(4.2, max(_one_line(r[0], "body_semibold", l_pt) for r in rows))
        two = pitch >= l_pt * 2.5 / 72 + 0.1
        got = None
        # names on one line while the scale keeps its room; else long names wrap to two where the rows have the height
        for lw, need in ((full, 4.6 if full > 3.4 and two else 3.6), (3.4, 3.6)):
            if lw > full or any(_lines(r[0], "body_semibold", l_pt, lw) > (2 if two else 1) for r in rows):
                continue
            # the scale is as wide as the labels let it be: each value label needs room beside its own dot only
            c0 = L + lw + 0.3
            ax0, ax1 = c0 + d / 2 + 0.1, R - tick_w / 2
            for _ in range(4):
                a0 = max([c0 + d / 2 + 0.1] + [(c0 + w + 0.12 + d / 2 - f * ax1) / (1 - f)
                                               for w, f in zip(wls, fl) if w and f < 0.999])
                a1 = min([R - tick_w / 2] + [(R - w - 0.12 - d / 2 - ax0 * (1 - g)) / g for w, g in zip(wrs, fh) if g > 0.001])
                ax0, ax1 = a0, a1
            if ax1 - ax0 >= need:
                got = (lw, ax0, ax1)
                break
        if got is None:
            continue
        lw, ax0, ax1 = got
        cap_w = lw + 0.2
        cap_pt = 11
        if cap and _one_line(cap, "body", cap_pt) > cap_w:
            if _lines(cap, "body", cap_pt, cap_w) > 2:
                continue
        X = lambda v: ax0 + (v - vmin) / (vmax - vmin) * (ax1 - ax0)  # noqa: E731
        keep = []                                     # ticks too close to the one before are left out
        for t in ticks:
            if not keep or X(t) - X(keep[-1]) >= tick_w + 0.15:
                keep.append(t)
        block = pitch * n + axis_room
        y0 = TOP + max(0.0, (FLOOR - TOP - block) * 0.42)
        return {"rows": rows, "n": n, "lows": lows, "highs": highs, "lit": lit, "l_pt": l_pt, "v_pt": v_pt, "lw": lw,
                "wl": wl, "wr": wr, "wls": wls, "wrs": wrs, "d": d, "ax0": ax0, "ax1": ax1, "vmin": vmin, "vmax": vmax, "ticks": keep,
                "tdec": tdec, "tick_w": tick_w, "pitch": pitch, "y0": y0, "cap": cap, "cap_w": cap_w}
    return None


@form("range_bars", "dumbbell", original="bars", fits=lambda s: _dumbbell_plan(s) is not None)
def range_bars_dumbbell(spec: dict, ctx: Ctx):
    """Each range as two dots joined by a bar on one shared scale: the low end an open dot at the left, the high end
    a solid dot at the right, both values written beside them. Rows stack under one axis and the best range (or the
    highlighted ones) is lit. For comparing spreads, where both ends of each range matter."""
    plan = _dumbbell_plan(spec)
    if plan is None:
        return hand_back("range_bars", spec, ctx, "range_bars 'dumbbell' needs 2-6 ranges with numeric min and max "
                         "inside the scale; drawn as bars")
    rec = ctx.deck.add("range_bars", "Title Only")
    rec.meta["variant"] = "dumbbell"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    n, pitch, y0, d = plan["n"], plan["pitch"], plan["y0"], plan["d"]
    ax0, ax1, vmin, vmax = plan["ax0"], plan["ax1"], plan["vmin"], plan["vmax"]
    X = lambda v: ax0 + (v - vmin) / (vmax - vmin) * (ax1 - ax0)  # noqa: E731
    lit, quiet = _lit(c), c.s["accent_soft"]
    l_pt, v_pt = plan["l_pt"], plan["v_pt"]
    ay = y0 + pitch * n + 0.08                          # the shared axis under the rows
    axis = _hairline(c, ax0 - d / 2, ay, ax1 - ax0 + d, name="Axis", alpha=70)
    tick_els = []
    for k, t in enumerate(plan["ticks"]):
        tx = X(t)
        mark = c.line(tx, ay, tx, ay + 0.07, name=f"Tick Mark {k + 1}", color=c.s["text_muted"], width=0.75, role="decor")
        tl = _cell(c, tx - plan["tick_w"] / 2, ay + 0.1, plan["tick_w"], 0.24, _fmt(t, plan["tdec"]), name=f"Tick {k + 1}",
                   size=11, min_size=11, color=_small_ink(c), align="ctr", max_lines=1, autofit=False, balance=False)
        tick_els += [mark, tl]
    cap = c.text(L, ay + 0.1, plan["cap_w"], 0.5, plan["cap"], name="Axis Unit", size=11, min_size=11, color=_small_ink(c),
                 max_lines=2, balance=False) if plan["cap"] else None
    made = []
    for i, (label, lo, hi, _v, _h_) in enumerate(plan["rows"]):
        on = i in plan["lit"]
        col = lit if on else quiet
        cy = y0 + pitch * i + pitch / 2
        lab_h = _h(label, "body_semibold", l_pt, plan["lw"] + 0.05, 1.05) + 0.08     # sized to its words, centred on the row
        lab = c.text(L, cy - lab_h / 2, plan["lw"] + 0.05, lab_h, label, name=f"Range {i + 1} Label",
                     size=l_pt, min_size=l_pt, font_role="body_semibold", color=c.accent_text if on else c.s["text"],
                     anchor="ctr", max_lines=2, line_spacing=1.05, balance=False)
        x0, x1 = X(lo), X(hi)
        dd = d + (0.04 if on else 0.0)
        th = 0.11 if on else 0.07
        bar = None
        if x1 - x0 > dd:
            bar = c.shape("rect", x0 + dd / 2, cy - th / 2, x1 - x0 - dd, th, name=f"Range {i + 1} Bar", role="diagram",
                          overlap_ok=True, line_raw=NOLINE,
                          fill_raw=fx.linear([(col, 0, 35 if on else 30), (col, 100, 100 if on else 75)], 0))
        ring = c.shape("ellipse", x0 - dd / 2, cy - dd / 2, dd, dd, name=f"Range {i + 1} Low", role="diagram",
                       overlap_ok=True, fill_raw="<a:noFill/>",
                       line_raw=c.line_xml(col, 2.25 if on else 1.75, None, None if on else 85, None, None))
        dot = c.shape("ellipse", x1 - dd / 2, cy - dd / 2, dd, dd, name=f"Range {i + 1} High", role="diagram",
                      overlap_ok=True, line_raw=NOLINE, fill_raw=living.dot_fill(c, col)[0],
                      effects_raw=living.dot_fill(c, col)[1] if on else "")
        vh = v_pt * 1.4 / 72
        sec = c.accent_text if on else c.s["text_secondary"]
        lo_t = _cell(c, x0 - dd / 2 - 0.12 - plan["wls"][i], cy - vh / 2, plan["wls"][i], vh, plan["lows"][i],
                     name=f"Range {i + 1} Low Value", size=v_pt, min_size=v_pt, font_role="body_semibold", color=sec,
                     align="r", anchor="ctr", max_lines=1, line_spacing=1.0, autofit=False,
                     balance=False) if plan["lows"][i] else None
        hi_t = _cell(c, x1 + dd / 2 + 0.12, cy - vh / 2, plan["wrs"][i], vh, plan["highs"][i], name=f"Range {i + 1} High Value",
                     size=v_pt, min_size=v_pt, font_role="body_semibold", color=sec, anchor="ctr", max_lines=1,
                     line_spacing=1.0, autofit=False, balance=False)
        made.append((on, lab, bar, ring, dot, lo_t, hi_t, (x0, x1, cy)))
    m.add(axis, "wipe", "after", direction="left", dur=500)
    for k, e in enumerate(tick_els):
        m.add(e, "fade", "with", delay=80 + (k // 2) * 50, dur=300)
    m.add(cap, "fade", "with", delay=250, dur=350)
    first_lit = True
    for i, (on, lab, bar, ring, dot, lo_t, hi_t, _xy) in enumerate(made):
        trig = m.step if (on and first_lit and ctx.trigger == "click") else "with"
        if on:
            first_lit = False
        dl = 0 if trig != "with" else 300 + i * 170
        m.add(lab, "fade", trig, delay=dl, dur=380, level="subtle" if on else "standard")
        m.add(ring, "zoom_fade", "with", delay=dl + 80, dur=320, scale_from=0.4)
        m.add(lo_t, "fade", "with", delay=dl + 80, dur=320)
        m.add(bar, "wipe", "with", delay=dl + 220, dur=560, direction="left", level="subtle")
        m.add(dot, "zoom_fade", "with", delay=dl + 700, dur=320, scale_from=0.4)
        m.add(hi_t, "fade", "with", delay=dl + 740, dur=320)
    for on, lab, bar, ring, dot, lo_t, hi_t, (x0, x1, cy) in made:
        if on and x1 - x0 >= 1.2:
            # light runs from the low end to the high end of the lit range and rests inside the high end's dot: never
            # mid-bar, where a glowing point reads as a third value
            living.packets(c, m, living.Path.line((x0 + d / 2, cy), (x1, cy)), name="Lit Range Light", color=lit,
                           tail=2, delay=170 * n + 1100, t0=0.999, count=1, size=0.11)
            break
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== dot_matrix: hundred
def _hundred_share(spec: dict):
    """The share as whole cells of a hundred, or None: from count of total, else from a percentage value."""
    total = _num(spec.get("total"))
    if total is None or total < 10 or total > 2400:
        return None
    val = str(spec.get("value") or "").strip()
    pct = _num(val[:-1]) if val.endswith("%") else None
    share = None
    if spec.get("count") is not None:
        cnt = _num(spec.get("count"))
        if cnt is None or cnt < 0 or cnt > total:
            return None
        share = cnt / total * 100
    if pct is not None:
        if share is not None and abs(share - pct) > 1.0:
            return None                               # the number and the count disagree
        share = pct if share is None else share
    if share is None:
        return None
    if total != 100 and pct is None:
        return None                                   # a hundred cells would show a share the number never states
    k = round(share)
    if abs(share - k) > 0.15 or not 1 <= k <= 100:
        return None
    if spec.get("caption") and total != 100:
        return None                                   # a caption names what one dot is; here a cell is one per cent
    return k


def _hundred_plan(spec: dict):
    k = _hundred_share(spec)
    if k is None:
        return None
    value = plain(str(spec.get("value") or ""))
    label = plain(str(spec.get("label") or ""))
    if not value or not label:
        return None
    cap = spec.get("caption")
    cap_h = 0.0
    if cap:
        if _lines(cap, "body", 12, 3.9) > 1:
            return None
        cap_h = 0.42
    S = min(3.9, FLOOR - TOP - cap_h)
    x = L + S + 0.75
    w = R - x
    ctx_t = spec.get("context")
    for v_hi in (132, 120, 110, 96, 84, 72, 60):
        v_pt = _size([value], "headline", w, 2.2, v_hi, 56, 0.9, 1)
        if v_pt is None:
            return None
        vh = textfit.text_height_pt(1, "headline", v_pt, 0.9) / 72
        l_pt = _size([label], "body_semibold", w, 1.5, 28, 16, 1.15, 3)
        if l_pt is None:
            return None
        lh = _h(label, "body_semibold", l_pt, w, 1.15)
        c_pt, ch = 0, 0.0
        if ctx_t:
            c_pt = _size([ctx_t], "body", w, 1.4, 18, 13, 1.25, 4)
            if c_pt is None:
                return None
            ch = _h(ctx_t, "body", c_pt, w, 1.25)
        block = vh + 0.16 + lh + (0.28 + ch if ctx_t else 0.0)
        if block <= S + cap_h + 0.2:
            break
    else:
        return None
    gy = TOP + max(0.0, (FLOOR - TOP - S - cap_h) * 0.4)
    ty = max(TOP, gy + (S - block) / 2)
    return {"k": k, "S": S, "gy": gy, "x": x, "w": w, "value": value, "label": label, "v_pt": v_pt, "vh": vh,
            "l_pt": l_pt, "lh": lh, "c_pt": c_pt, "ch": ch, "ty": ty, "cap_h": cap_h}


def _cells_path(cells: list[tuple[float, float]], s: float, r: float, w: float, h: float) -> str:
    """One <a:path> drawing every cell as a rounded square of side s (corner radius r), EMU of the shape box."""
    S_, R_ = emu(s), emu(r)
    parts = []
    for x, y in cells:
        X, Y = emu(x), emu(y)
        parts.append(f'<a:moveTo><a:pt x="{X + R_}" y="{Y}"/></a:moveTo>'
                     f'<a:lnTo><a:pt x="{X + S_ - R_}" y="{Y}"/></a:lnTo>'
                     f'<a:arcTo wR="{R_}" hR="{R_}" stAng="16200000" swAng="5400000"/>'
                     f'<a:lnTo><a:pt x="{X + S_}" y="{Y + S_ - R_}"/></a:lnTo>'
                     f'<a:arcTo wR="{R_}" hR="{R_}" stAng="0" swAng="5400000"/>'
                     f'<a:lnTo><a:pt x="{X + R_}" y="{Y + S_}"/></a:lnTo>'
                     f'<a:arcTo wR="{R_}" hR="{R_}" stAng="5400000" swAng="5400000"/>'
                     f'<a:lnTo><a:pt x="{X}" y="{Y + R_}"/></a:lnTo>'
                     f'<a:arcTo wR="{R_}" hR="{R_}" stAng="10800000" swAng="5400000"/><a:close/>')
    return f'<a:path w="{emu(w)}" h="{emu(h)}">{"".join(parts)}</a:path>'


@form("dot_matrix", "hundred", original="classic", fits=lambda s: _hundred_plan(s) is not None)
def dot_matrix_hundred(spec: dict, ctx: Ctx):
    """A share as a hundred cells: a ten by ten square at the left with the share lit from the bottom up, the number
    large at the right with its claim under it. For a percentage that should feel like a part of a whole; each cell
    is one per cent, so the share must be (near) whole."""
    plan = _hundred_plan(spec)
    if plan is None:
        return hand_back("dot_matrix", spec, ctx, "dot_matrix 'hundred' needs a whole percentage (a count of the total or "
                         "a value like 62%); drawn as dots")
    rec = ctx.deck.add("dot_matrix", "Title Only")
    rec.meta["variant"] = "hundred"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    S, gy, k = plan["S"], plan["gy"], plan["k"]
    p = S / 10
    cs = p * 0.82
    rad = cs * 0.2
    off = (p - cs) / 2
    # filled like a level: the bottom row first, left to right
    order = [(col, row) for row in range(9, -1, -1) for col in range(10)]
    pts = [(col * p + off, row * p + off) for col, row in order]
    lit_c = c.s["risk"] if spec.get("color", "risk") == "risk" else _lit(c)
    base = c.custom_shape(L, gy, S, S, _cells_path(pts[k:], cs, rad, S, S), name="Cell Grid", role="diagram",
                          fill_raw=fx.shade_fill(c.s["text_muted"], 40 if c.dark else 30), line_raw=NOLINE,
                          descr=f"{100 - k} of 100 cells unlit") if k < 100 else None
    lit = c.custom_shape(L, gy, S, S, _cells_path(pts[:k], cs, rad, S, S), name="Cell Grid Lit", role="diagram",
                         fill_raw=fx.linear([(lit_c, 0, 100), (lit_c, 100, 78)], 90), line_raw=NOLINE,
                         effects_raw=fx.effects(fx.glow(lit_c, 3, 30)) if c.dark else "",
                         descr=f"{k} of 100 cells lit")
    if base is not None:
        lit.container = base.id
    # the leading cell, where the count stops, breathes
    lx, ly = pts[k - 1]
    lead = c.shape("roundRect", L + lx, gy + ly, cs, cs, name="Leading Cell", role="diagram", overlap_ok=True,
                   line_raw=NOLINE, fill_raw=fx.shade_fill(lit_c), adj={"adj": 20000},
                   effects_raw=fx.effects(fx.glow(lit_c, 5, 45)) if c.dark else "")
    lead.container = (base or lit).id
    cap = c.text(L, gy + S + 0.12, S, 0.3, spec["caption"], name="Grid Caption", size=12, min_size=12,
                 color=_small_ink(c), max_lines=1, balance=False) if spec.get("caption") else None
    x, w, y = plan["x"], plan["w"], plan["ty"]
    val = c.text(x, y, w, plan["vh"] + 0.06, plan["value"], name="Hero Number", role="title", number=True,
                 size=plan["v_pt"], min_size=plan["v_pt"], font_role="headline", color=c.accent_text, max_lines=1,
                 line_spacing=0.9, autofit=False, balance=False)
    y += plan["vh"] + 0.16
    lab = c.text(x, y, w, plan["lh"] + 0.06, plan["label"], name="Number Label", size=plan["l_pt"], min_size=plan["l_pt"],
                 font_role="body_semibold", max_lines=3, line_spacing=1.15)
    y += plan["lh"] + 0.28
    ctxt = c.text(x, y, w, plan["ch"] + 0.06, spec["context"], name="Context", size=plan["c_pt"], min_size=plan["c_pt"],
                  color=c.s["text_secondary"], line_spacing=1.25, max_lines=4) if spec.get("context") else None
    m.add(base, "fade", "after", dur=700)
    m.add(lit, "wipe", m.step if ctx.trigger == "click" else "after", direction="bottom", dur=1400, level="subtle")
    m.add(lead, "zoom_fade", "with", delay=1300, dur=400, scale_from=0.6)
    m.add(val, "zoom_fade", "with", delay=500, dur=700, scale_from=0.85, level="subtle")
    m.add(lab, "fade", "with", delay=800, dur=500, level="subtle")
    m.add(ctxt, "fade", "with", delay=1000, dur=500)
    m.add(cap, "fade", "with", delay=1100, dur=400)
    m.add(lead, "breathe", "with", delay=2200, dur=2600, repeat=-1, ambient=True, scale_by=1.14, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== funnel: bars
FUNNEL_RANGE = 20                   # the widest stage at most this many times the narrowest, so every width is drawn true


def _kept(a: float, b: float) -> str:
    """The share of `a` that is left at `b`, as a percentage set to the precision it needs."""
    p = b / a * 100
    if p >= 10 or p == 0:
        return f"{p:.0f}%"
    return f"{p:.1f}%" if p >= 1 else f"{p:.2f}%"


def _funnel_plan(spec: dict, top: float | None = None):
    st = spec.get("stages")
    if not isinstance(st, list) or not 3 <= len(st) <= 6:
        return None
    vals, shown, titles, texts = [], [], [], []
    for s in st:
        if not isinstance(s, dict):
            return None
        v = _num(s.get("value"))
        t = plain(str(s.get("title") or ""))
        if v is None or v < 0 or not t:
            return None
        vals.append(v)
        shown.append(plain(str(s.get("value"))) if not isinstance(s.get("value"), (int, float)) else _fmt(v, _decimals([v])))
        titles.append(t)
        texts.append(plain(str(s.get("text") or "")))
    if vals[0] <= 0 or any(b > a for a, b in zip(vals, vals[1:])):
        return None                                   # a funnel only narrows
    if vals[-1] <= 0 or vals[0] / vals[-1] > FUNNEL_RANGE:
        return None                                   # past this the narrow stages would all be one sliver wide
    n = len(st)
    lit = next((i for i, s in enumerate(st) if s.get("highlight")), n - 1)
    if top is None:
        top = _diagram_top(spec) + (0.3 if spec.get("kicker") else 0.0)
    top += 0.28
    g = 0.46 if n <= 4 else 0.38                      # the gap between bars holds the share kept
    h = min(0.8, (FLOOR - top - g * (n - 1)) / n)
    if h < 0.3:
        return None
    P = h + g
    tw = 4.1
    for l_pt, t_pt in ((19, 14), (18, 14), (17, 13), (16, 13), (15, 12), (14, 12)):
        tl = max(_lines(t, "body_semibold", l_pt, tw) for t in titles)
        if tl > 2:
            continue
        th = max(_h(t, "body_semibold", l_pt, tw, 1.1) for t in titles)
        xh = max([_h(x, "body", t_pt, tw, 1.2) for x in texts if x] or [0.0])
        if th + (0.06 + xh if xh else 0.0) <= P - 0.1:
            break
    else:
        return None
    bx0 = L + tw + 0.55
    maxw = R - bx0
    cx = bx0 + maxw / 2
    widths = [max(0.08, maxw * v / vals[0]) for v in vals]
    v_pt = max(14, min(26, int(h * 72 * 0.5)))
    inside = []
    for i, (w, s) in enumerate(zip(widths, shown)):
        need = _one_line(s, "headline", v_pt) + 0.3
        if w >= need:
            inside.append(True)
        else:
            if cx + w / 2 + 0.14 + need > R + 0.05:
                return None
            inside.append(False)
    kept = [_kept(a, b) if a > 0 else "" for a, b in zip(vals, vals[1:])]
    k_pt = 13
    total = n * h + (n - 1) * g
    y0 = top + max(0.0, (FLOOR - top - total) * 0.35)
    return {"n": n, "vals": vals, "shown": shown, "titles": titles, "texts": texts, "lit": lit, "h": h, "g": g,
            "tw": tw, "l_pt": l_pt, "t_pt": t_pt, "bx0": bx0, "cx": cx, "widths": widths, "v_pt": v_pt,
            "inside": inside, "kept": kept, "k_pt": k_pt, "y0": y0}


@form("funnel", "bars", original="classic", fits=lambda s: _funnel_plan(s) is not None)
def funnel_bars(spec: dict, ctx: Ctx):
    """The funnel as centred bars that narrow down the slide, each as wide as its count, the count inside it, and
    the share kept from the stage above written in the gap between. Stage names and their lines sit at the left.
    For a funnel whose numbers are the point: every stage needs a numeric value, they only narrow, and the first is
    at most twenty times the last (a wider range goes to a funnel that does not draw widths)."""
    if _funnel_plan(spec) is None:
        return hand_back("funnel", spec, ctx, "funnel 'bars' needs 3-6 stages, each with a title and a numeric value "
                         "that only narrows, the first at most twenty times the last; drawn as a funnel")
    rec = ctx.deck.add("funnel", "Title Only")
    rec.meta["variant"] = "bars"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    plan = _funnel_plan(spec, top) or _funnel_plan(spec)
    n, h, g, cx, y0 = plan["n"], plan["h"], plan["g"], plan["cx"], plan["y0"]
    lit_c, quiet = _lit(c), _quiet(c)
    made = []
    lit_bar = None
    for i in range(n):
        on = i == plan["lit"]
        y = y0 + i * (h + g)
        w = plan["widths"][i]
        col = lit_c if on else quiet
        bar = c.shape("roundRect", cx - w / 2, y, w, h, name=f"Stage {i + 1} Bar", role="diagram", line_raw=NOLINE, fill=col,
                      adj=_rr(c, w, h, 0.06),
                      # the lit stage on paper deepens toward its foot instead of thinning out, so its white figure
                      # keeps its contrast however wide the bar
                      fill_raw=fx.shade_fill(col) if (on and not c.dark) else
                      fx.linear([(col, 0, 100 if (on or c.dark) else 80), (col, 100, 82 if on else (70 if c.dark else 52))], 90),
                      effects_raw=fx.effects(fx.glow(col, 6, 35)) if (on and c.dark) else "")
        if plan["inside"][i]:
            vt = _cell(c, cx - w / 2 + 0.1, y, w - 0.2, h, plan["shown"][i], name=f"Stage {i + 1} Value", size=plan["v_pt"],
                       min_size=plan["v_pt"], font_role="headline", color=c.ink(col), align="ctr", anchor="ctr", max_lines=1,
                       line_spacing=1.0, autofit=False, balance=False, container=bar.id)
        else:
            vw = _one_line(plan["shown"][i], "headline", plan["v_pt"]) + 0.12
            vt = _cell(c, cx + w / 2 + 0.14, y, vw, h, plan["shown"][i], name=f"Stage {i + 1} Value", size=plan["v_pt"],
                       min_size=plan["v_pt"], font_role="headline", color=c.accent_text if on else c.s["text"],
                       anchor="ctr", max_lines=1, line_spacing=1.0, autofit=False, balance=False)
        # the stage's name and line, centred on its bar at the left
        th = _h(plan["titles"][i], "body_semibold", plan["l_pt"], plan["tw"], 1.1)
        xh = _h(plan["texts"][i], "body", plan["t_pt"], plan["tw"], 1.2) if plan["texts"][i] else 0.0
        bh = th + (0.06 + xh if xh else 0.0)
        ty = y + h / 2 - bh / 2
        title = c.text(L, ty, plan["tw"], th + 0.04, plan["titles"][i], name=f"Stage {i + 1} Title", size=plan["l_pt"],
                       min_size=plan["l_pt"], font_role="body_semibold", color=c.accent_text if on else c.s["text"],
                       max_lines=2, line_spacing=1.1, balance=False)
        text = c.text(L, ty + th + 0.06, plan["tw"], xh + 0.04, plan["texts"][i], name=f"Stage {i + 1} Text",
                      size=plan["t_pt"], min_size=plan["t_pt"], color=c.s["text_secondary"], line_spacing=1.2,
                      max_lines=4, balance=False) if xh else None
        kept = None
        if i < n - 1 and plan["kept"][i]:
            ky = y + h + g / 2
            k_on = i + 1 == plan["lit"]
            kc = c.accent_text if k_on else _small_ink(c)
            kw = _one_line(plan["kept"][i], "body_semibold", plan["k_pt"]) + 0.1
            tri = c.shape("triangle", cx - kw / 2 - 0.2, ky - 0.045, 0.12, 0.09, name=f"Kept {i + 1} Mark", role="decor",
                          rot=180, line_raw=NOLINE, fill_raw=fx.shade_fill(kc))
            kt = _cell(c, cx - kw / 2, ky - 0.15, kw, 0.3, plan["kept"][i], name=f"Kept {i + 1}", size=plan["k_pt"],
                       min_size=plan["k_pt"], font_role="body_semibold", color=kc, align="ctr", anchor="ctr", max_lines=1,
                       line_spacing=1.0, autofit=False, balance=False)
            kept = (tri, kt)
        made.append((on, bar, vt, title, text, kept))
        if on:
            lit_bar = bar
    for i, (on, bar, vt, title, text, kept) in enumerate(made):
        trig = m.step if (on and ctx.trigger == "click") else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 380
        m.add(bar, "wipe", trig, delay=dl, dur=520, direction="top", level="subtle")
        m.add(vt, "fade", "with", delay=dl + 300, dur=360)
        m.add(title, "fade", "with", delay=dl + 120, dur=380, level="subtle" if on else "standard")
        m.add(text, "fade", "with", delay=dl + 200, dur=380)
        if kept:
            m.add(kept[0], "fade", "with", delay=dl + 420, dur=300)
            m.add(kept[1], "fade", "with", delay=dl + 420, dur=300)
    if lit_bar is not None:
        # a breathing edge of light round the lit stage (a blade of light resting beside its number read as a glitch)
        living.halo(c, m, lit_bar, prst="roundRect", adj=_rr(c, lit_bar.w + 0.08, h + 0.08, 0.1), pad=0.04,
                    delay=380 * n + 900, period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== matrix: cards
def _items(text) -> list[str]:
    """A quadrant's words as the items it lists: a list as given, lines of a string, else the string as one item."""
    if isinstance(text, (list, tuple)):
        return [plain(str(t)) for t in text if plain(str(t))]
    t = str(text or "").strip()
    if not t:
        return []
    return [plain(x) for x in t.split("\n") if plain(x)]


def _cards_plan(spec: dict, top: float | None = None):
    q = spec.get("quadrants")
    if not isinstance(q, list) or len(q) != 4 or any(not isinstance(x, dict) or not plain(str(x.get("title") or "")) for x in q):
        return None
    titles = [plain(str(x["title"])) for x in q]
    items = [_items(x.get("text")) for x in q]
    if any(len(it) > 5 for it in items) or not any(items):
        return None
    xl, yl = plain(str(spec.get("x_label") or "")), plain(str(spec.get("y_label") or ""))
    lead = spec.get("lead")
    if top is None:
        top = _diagram_top(spec) + (0.3 if spec.get("kicker") else 0.0)
    top += 0.1 if lead else 0.2
    lead_pt = _size([lead], "body", CW, 0.66, 17, 14, 1.2, 2) if lead else 0
    if lead_pt is None:
        return None
    lead_h = _h(lead, "body", lead_pt, CW, 1.2) if lead else 0.0
    yw = 0.0
    if yl:                                            # the vertical axis: a column at the left with its name
        if _lines(yl, "body_semibold", 13, 1.3) > 4:
            return None
        yw = 1.62
    gx0, gx1 = L + yw, R
    gy0 = top + ((lead_h + 0.24) if lead else 0.0)
    gy1 = FLOOR - (0.52 if xl else 0.0)
    if xl and _one_line(xl, "body_semibold", 13) > (gx1 - gx0) * 0.6:
        return None
    gap = 0.18
    cw = (gx1 - gx0 - gap) / 2
    ch = (gy1 - gy0 - gap) / 2
    pad = 0.26
    tw = cw - 2 * pad
    iw = tw - 0.26                                    # an item's words sit right of its marker
    for t_pt, i_pt in ((24, 17), (22, 16), (20, 16), (20, 15), (18, 14), (17, 13)):
        if any(_lines(t, "headline", t_pt, tw) > 2 for t in titles):
            continue
        if any(_lines(x, "body", i_pt, iw) > 2 for it in items for x in it):
            continue
        th = max(_h(t, "headline", t_pt, tw, 1.05) for t in titles)
        room = ch - (pad + th + 0.16 + pad)
        need, ncols, ok = 0.0, [], True
        for it in items:
            best = None
            # one column while it fits; a longer list of short items runs in two columns across the card
            for k in (1, 2):
                if k == 2 and len(it) < 4:
                    break
                w_ = (tw - 0.3) / 2 - 0.26 if k == 2 else iw
                if any(_lines(x, "body", i_pt, w_) > 2 for x in it):
                    continue
                hs = [_h(x, "body", i_pt, w_, 1.15) for x in it]
                per = math.ceil(len(hs) / k) if hs else 1
                colh = max([sum(hs[j * per:(j + 1) * per]) + 0.08 * max(0, len(hs[j * per:(j + 1) * per]) - 1)
                            for j in range(k)] or [0.0])
                best = (k, colh)
                if colh <= room:
                    break
            if best is None or best[1] > room:
                ok = False
                break
            ncols.append(best[0])
            need = max(need, best[1])
        if ok:
            break
    else:
        return None
    if ch < 1.2:
        return None
    # a card is as tall as its words need with room to breathe; the grid sits a little above the middle
    ch_fit = min(ch, max(pad + th + 0.16 + need + pad + 0.34, 1.55))
    slack = (2 * ch + gap) - (2 * ch_fit + gap)
    gy0 += slack * 0.35
    ch = ch_fit
    gy1 = gy0 + 2 * ch + gap
    return {"titles": titles, "items": items, "xl": xl, "yl": yl, "lead": lead, "lead_pt": lead_pt, "lead_h": lead_h,
            "top": top, "gx0": gx0, "gx1": gx1, "gy0": gy0, "gy1": gy1, "gap": gap, "cw": cw, "ch": ch, "pad": pad,
            "tw": tw, "iw": iw, "t_pt": t_pt, "i_pt": i_pt, "th": th, "ncols": ncols}


@form("matrix", "cards", original="classic", fits=lambda s: _cards_plan(s) is not None)
def matrix_cards(spec: dict, ctx: Ctx):
    """The two by two as four cards, each listing its items under its title, with the axes as rising ramps named
    along the left and the foot. The highlighted quadrant is the one lit card. Suits quadrants that hold a short
    list each (a list, or lines in the text) more than a sentence."""
    from .signature import feature_panel
    if _cards_plan(spec) is None:
        return hand_back("matrix", spec, ctx, "matrix 'cards' holds four quadrants with a title and up to five short "
                         "items each; drawn beside its lead")
    rec = ctx.deck.add("matrix", "Title Only")
    rec.meta["variant"] = "cards"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    p = _cards_plan(spec, top) or _cards_plan(spec)
    lit = _lit(c)
    lead = c.text(L, p["top"], CW, p["lead_h"] + 0.06, p["lead"], name="Matrix Lead", size=p["lead_pt"],
                  min_size=p["lead_pt"], color=c.s["text_secondary"], line_spacing=1.2, max_lines=2) if p["lead"] else None
    m.add(lead, "fade", "after", dur=450)
    gx0, gy0, gy1, cw, ch, gap, pad = p["gx0"], p["gy0"], p["gy1"], p["cw"], p["ch"], p["gap"], p["pad"]
    # the axes: ramps of light that rise towards more, named where they end
    axes = []
    if p["yl"]:
        rx = gx0 - 0.34
        ramp = c.shape("roundRect", rx, gy0 + 0.16, 0.07, gy1 - gy0 - 0.16, name="Y Axis Ramp", role="decor", overlap_ok=True,
                       line_raw=NOLINE, adj={"adj": 50000}, fill_raw=fx.linear([(lit, 0, 100), (lit, 100, 8)], 90))
        tip = c.shape("triangle", rx - 0.065, gy0, 0.2, 0.15, name="Y Axis Head", role="decor", overlap_ok=True,
                      line_raw=NOLINE, fill_raw=fx.shade_fill(lit))
        lab = c.text(L, gy0 - 0.02, rx - L - 0.18, 1.2, p["yl"], name="Y Label", size=13, min_size=13,
                     font_role="body_semibold", color=c.s["text_secondary"], align="r", max_lines=4, line_spacing=1.1)
        axes.append((ramp, tip, lab, "bottom"))
    if p["xl"]:
        ry = gy1 + 0.2
        ramp = c.shape("roundRect", gx0, ry, p["gx1"] - gx0 - 0.16, 0.07, name="X Axis Ramp", role="decor", overlap_ok=True,
                       line_raw=NOLINE, adj={"adj": 50000}, fill_raw=fx.linear([(lit, 0, 8), (lit, 100, 100)], 0))
        tip = c.shape("triangle", p["gx1"] - 0.15, ry - 0.065, 0.2, 0.15, name="X Axis Head", role="decor", overlap_ok=True,
                      rot=90, line_raw=NOLINE, fill_raw=fx.shade_fill(lit))
        xw = _one_line(p["xl"], "body_semibold", 13) + 0.1
        lab = c.text(p["gx1"] - xw, ry + 0.14, xw, 0.26, p["xl"], name="X Label", size=13, min_size=13,
                     font_role="body_semibold", color=c.s["text_secondary"], align="r", max_lines=1, autofit=False,
                     balance=False)
        axes.append((ramp, tip, lab, "left"))
    for k, (ramp, tip, lab, side) in enumerate(axes):
        m.add(ramp, "wipe", "after" if k == 0 else "with", direction=side, dur=600)
        m.add(tip, "fade", "with", delay=450, dur=300)
        m.add(lab, "fade", "with", delay=350, dur=400)
    hl = spec.get("highlight")
    hl_i = hl - 1 if isinstance(hl, int) and not isinstance(hl, bool) and 1 <= hl <= 4 else None
    cells = [(0, 0), (1, 0), (0, 1), (1, 1)]
    lit_card = None
    for i, (cx_, cy_) in enumerate(cells):
        x = gx0 + cx_ * (cw + gap)
        y = gy0 + cy_ * (ch + gap)
        on = i == hl_i
        card = feature_panel(c, x, y, cw, ch, name=f"Quadrant {i + 1}") if on else c.panel(x, y, cw, ch, name=f"Quadrant {i + 1}")
        ink = ON_LIT if on else c.s["text"]
        sec = ON_LIT if on else c.s["text_secondary"]
        mk = ON_LIT if on else lit
        t = c.text(x + pad, y + pad, p["tw"], p["th"] + 0.04, p["titles"][i], name=f"Quadrant {i + 1} Title", size=p["t_pt"],
                   min_size=p["t_pt"], font_role="headline", color=ink, max_lines=2, line_spacing=1.05, balance=False,
                   container=card.id)
        y_items = y + pad + p["th"] + 0.16
        rows = []
        its = p["items"][i]
        k = p["ncols"][i]
        per = math.ceil(len(its) / k) if its else 0
        colw = (p["tw"] - 0.3) / 2 if k == 2 else p["tw"]
        for j, it in enumerate(its):
            col_k, row_k = (j // per, j % per) if per else (0, 0)
            if row_k == 0:
                iy = y_items
            ix = x + pad + col_k * (colw + 0.3)
            ih = _h(it, "body", p["i_pt"], colw - 0.26, 1.15)
            lh1 = p["i_pt"] * 1.15 * 1.2 / 72
            dot = c.shape("roundRect", ix + 0.02, iy + lh1 / 2 - 0.045, 0.09, 0.09, name=f"Quadrant {i + 1} Mark {j + 1}",
                          role="decor", overlap_ok=True, line_raw=NOLINE, adj={"adj": 30000}, fill_raw=fx.shade_fill(mk),
                          container=card.id)
            tx = c.text(ix + 0.26, iy, colw - 0.26, ih + 0.04, it, name=f"Quadrant {i + 1} Item {j + 1}", size=p["i_pt"],
                        min_size=p["i_pt"], color=sec, max_lines=2, line_spacing=1.15, balance=False, container=card.id)
            rows.append((dot, tx))
            iy += ih + 0.08
        trig = m.step if (on and ctx.trigger == "click") else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 200
        m.add(card, "zoom_fade" if on else "float_up", trig, delay=dl, dur=520, scale_from=0.95, offset=0.02,
              level="subtle")
        m.add(t, "fade", "with", delay=dl + 150, dur=380, level="subtle" if on else "standard")
        for j, (dot, tx) in enumerate(rows):
            m.add(dot, "zoom_fade", "with", delay=dl + 260 + j * 90, dur=300, scale_from=0.4)
            m.add(tx, "fade", "with", delay=dl + 280 + j * 90, dur=340)
        if on:
            lit_card = card
    if lit_card is not None:
        glow = living.halo(c, None, lit_card, prst="roundRect", pad=0.06, adj=_rr(c, cw + 0.12, ch + 0.12))
        living.animate_halo(m, glow, delay=300, period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== table: spotlight
def _spot_plan(spec: dict, top: float | None = None):
    cols = spec.get("columns")
    rows = spec.get("rows")
    if not isinstance(cols, list) or not isinstance(rows, list) or not cols or not rows:
        return None
    if any(not isinstance(r, (list, tuple)) for r in rows) or spec.get("ask") or spec.get("density") == "compact":
        return None
    cols = [plain(str(x)) for x in cols]
    rows = [[plain("" if v is None else str(v)) for v in list(r)[:len(cols)]] + [""] * (len(cols) - len(r)) for r in rows]
    n_c, n_r = len(cols), len(rows)
    hl = spec.get("highlight_column")
    if not isinstance(hl, int) or isinstance(hl, bool) or not 2 <= hl <= n_c:
        return None                                   # the spotlight needs a column to lift out
    if not (3 <= n_c <= 6 and 2 <= n_r <= 7):
        return None
    if sum(len(v.split()) for r in rows for v in r) > 80 or any(len(v.split()) > 7 for r in rows for v in r):
        return None                                   # short cells only: a wordy table stays a grid
    k_hl = hl - 1
    widths = spec.get("widths") if isinstance(spec.get("widths"), list) and len(spec["widths"]) == n_c and \
        all(isinstance(w, (int, float)) and w > 0 for w in spec["widths"]) else None
    shares = list(widths) if widths else [1.45] + [1.0] * (n_c - 1)
    if not widths:
        shares[k_hl] = 1.15
    gutter = 0.16                                     # room each side of the plate
    inner = CW - 2 * gutter
    ws = [inner * s_ / sum(shares) for s_ in shares]
    note = spec.get("note")
    n_pt = 14
    note_h = (_h(note, "body", n_pt, CW, 1.2) + 0.26) if note else 0.0
    if note and _lines(note, "body", n_pt, CW) > 2:
        return None
    if top is None:
        top = _diagram_top(spec) + (0.3 if spec.get("kicker") else 0.0)
    y0 = top + 0.22                                   # the plate's top; the header sits inside it
    hd_pt = 12
    for pt in (17, 16, 15, 14, 13, 12):
        pad_x = 0.14
        ins = [pad_x if k else 0.0 for k in range(n_c)]   # the first column lines up with the headline
        if any(_lines(cols[k].upper(), "body_semibold", hd_pt, ws[k] - 2 * pad_x) > 2 for k in range(n_c)):
            continue
        if any(_lines(v, "body_semibold" if k in (0, k_hl) else "body", pt, ws[k] - 2 * pad_x) > 2
               for r in rows for k, v in enumerate(r)):
            continue
        hh = max(_h(cols[k].upper(), "body_semibold", hd_pt, ws[k] - 2 * pad_x, 1.1) for k in range(n_c)) + 0.2
        hs = []
        for r in rows:
            tall = max(_h(v, "body_semibold" if k in (0, k_hl) else "body", pt, ws[k] - 2 * pad_x, 1.15)
                       for k, v in enumerate(r))
            hs.append(max({2: 0.9, 3: 0.8, 4: 0.66}.get(n_r, 0.42 if n_r > 5 else 0.56), tall + (0.18 if n_r > 5 else 0.24)))
        total = 0.2 + hh + sum(hs) + 0.2
        if y0 + total + note_h <= FLOOR:
            break
    else:
        return None
    # the plate takes a gutter each side of its column, so the columns beside it keep their own inset
    xs = [L + sum(ws[:k]) + (2 * gutter if k > k_hl else (gutter if k == k_hl else 0.0)) for k in range(n_c)]
    y0 += max(0.0, FLOOR - (y0 + total + note_h)) * 0.3   # a short table sits a little lower, not under the headline
    return {"cols": cols, "rows": rows, "n_c": n_c, "n_r": n_r, "k_hl": k_hl, "ws": ws, "xs": xs, "pt": pt,
            "hd_pt": hd_pt, "hh": hh, "hs": hs, "y0": y0, "total": total, "note": note, "n_pt": n_pt, "pad_x": pad_x,
            "gutter": gutter, "ins": ins}


@form("table", "spotlight", original="classic", fits=lambda s: _spot_plan(s) is not None)
def table_spotlight(spec: dict, ctx: Ctx):
    """The highlighted column lifted out of the table as one lit plate that runs past the header and the last row;
    the other columns stay a quiet grid of hairlines. For a comparison where one option (usually ours) is the
    answer: it needs a highlighted column and short cells."""
    from .signature import feature_panel
    plan = _spot_plan(spec)
    if plan is None:
        return hand_back("table", spec, ctx, "table 'spotlight' needs a highlighted column, 3-6 columns, 2-7 rows of "
                         "short cells and no ask; drawn as a grid")
    rec = ctx.deck.add("table", "Title Only")
    rec.meta["variant"] = "spotlight"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    plan = _spot_plan(spec, top) or plan
    n_c, k_hl, ws, xs, pt, pad_x = plan["n_c"], plan["k_hl"], plan["ws"], plan["xs"], plan["pt"], plan["pad_x"]
    y0 = plan["y0"]
    hy = y0 + 0.2                                     # the header row
    ry = hy + plan["hh"]                              # the first body row
    px0, px1 = xs[k_hl] - plan["gutter"] + 0.02, xs[k_hl] + ws[k_hl] + plan["gutter"] - 0.02
    ins = plan["ins"]
    plate = feature_panel(c, px0, y0, px1 - px0, plan["total"], name="Spotlight Plate")
    # hairlines: under the header and between rows, stopping short of the plate on either side
    spans = [(L, px0 - 0.08), (px1 + 0.08, R)]
    rules = []
    yy = ry
    for j in range(plan["n_r"] + 1):
        for a, b in spans:
            if b - a > 0.3:
                rules.append(_hairline(c, a, yy, b - a, name=f"Rule {j + 1}{'A' if a == L else 'B'}",
                                       alpha=70 if j == 0 else 40))
        if j < plan["n_r"]:
            yy += plan["hs"][j]
    heads, body, lit_cells = [], [], []
    for k, name in enumerate(plan["cols"]):
        on = k == k_hl
        h_ = c.text(xs[k] + ins[k], hy, ws[k] - 2 * pad_x, plan["hh"] - 0.08, name.upper(), name=f"Header {k + 1}",
                    size=plan["hd_pt"], min_size=plan["hd_pt"], font_role="body_semibold", spacing=0.8,
                    color=ON_LIT if on else _small_ink(c), anchor="b", max_lines=2, line_spacing=1.1, balance=False,
                    **({"container": plate.id} if on else {}))
        (lit_cells if on else heads).append(h_)
    yy = ry
    for j, r in enumerate(plan["rows"]):
        row = []
        for k, v in enumerate(r):
            on = k == k_hl
            if not v:
                continue
            el = _cell(c, xs[k] + ins[k], yy + 0.04, ws[k] - 2 * pad_x, plan["hs"][j] - 0.08, v, name=f"Row {j + 1} Cell {k + 1}",
                       size=pt, min_size=pt, font_role="body_semibold" if k in (0, k_hl) else "body",
                       color=ON_LIT if on else c.s["text"], anchor="ctr", max_lines=2, line_spacing=1.15, balance=False,
                       **({"container": plate.id} if on else {}))
            (lit_cells if on else row).append(el)
        body.append(row)
        yy += plan["hs"][j]
    note = c.text(L, y0 + plan["total"] + 0.22, CW, plan["n_pt"] * 2.6 / 72, plan["note"], name="Table Note",
                  size=plan["n_pt"], min_size=plan["n_pt"], color=c.s["text_secondary"], max_lines=2,
                  line_spacing=1.2) if plan["note"] else None
    m.stagger(rules, "wipe", first="after", gap=40, direction="left", dur=420)
    for k, h_ in enumerate(heads):
        m.add(h_, "fade", "with", delay=150 + k * 60, dur=360)
    for j, row in enumerate(body):
        for k, el in enumerate(row):
            m.add(el, "fade", "with", delay=260 + j * 110 + k * 30, dur=360)
    # the answer rises out of the grid last
    m.add(plate, "float_up", m.step if ctx.trigger == "click" else "after", dur=620, offset=0.05, level="subtle")
    for k, el in enumerate(lit_cells):
        m.add(el, "fade", "with", delay=250 + k * 90, dur=380, level="subtle")
    glow = living.halo(c, None, plate, prst="roundRect", pad=0.05, adj=_rr(c, px1 - px0 + 0.1, plan["total"] + 0.1))
    living.animate_halo(m, glow, delay=500, period=3600)
    m.add(note, "fade", "after", dur=400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples for the form check
SAMPLES = {
    ("chart", "ranked"): [
        {"headline": "Most of the saving comes from *two sites*",
         "chart": {"type": "bar", "categories": ["Rotterdam", "Lyon", "Austin"],
                   "series": [{"name": "Saving", "values": [42, 18, 9]}], "unit": "%"}},
        {"headline": "Where remote users connect from *each week*", "kicker": "Pilot telemetry",
         "chart": {"type": "column", "categories": ["Home broadband", "Mobile hotspot", "Hotel wifi", "Customer site",
                                                     "Airport lounge", "Coffee shop"],
                   "series": [{"name": "Sessions", "values": [1240, 610, 220, 160, 45, 12]}], "highlight": 2},
         "source": "Pilot session logs, weeks 1 to 4"},
        {"headline": "Ten sites carry *most of the traffic* on the new network", "kicker": "Traffic by site",
         "chart": {"type": "bar", "categories": ["Frankfurt distribution centre", "Rotterdam port office", "Lyon plant",
                                                 "Austin campus", "Milan showroom", "Warsaw shared services",
                                                 "Madrid sales office", "Dublin finance hub", "Oslo depot", "Porto lab"],
                   "series": [{"name": "Traffic", "values": [9.4, 7.1, 6.8, 5.5, 3.2, 3.2, 2.0, 1.1, 0.3, 0]}],
                   "unit": "TB", "highlight": 1},
         "insight": {"value": "74%", "text": "of all traffic runs through the first four sites, so they cut over first."},
         "source": "Monthly traffic report, placeholder values"},
    ],
    ("chart", "slope"): [
        {"headline": "Both regions got faster, Europe *most of all*",
         "chart": {"type": "line", "categories": ["Before", "After"],
                   "series": [{"name": "Europe", "values": [140, 38]}, {"name": "Americas", "values": [95, 61]}],
                   "unit": "ms"}},
        {"headline": "Every office spends less on circuits *after the move*", "kicker": "Monthly circuit cost",
         "chart": {"type": "column", "categories": ["Rotterdam", "Lyon", "Austin", "Milan", "Warsaw"],
                   "series": [{"name": "Before", "values": [18000, 12500, 9000, 9000, 4200]},
                              {"name": "After", "values": [7100, 8000, 5200, 6000, 4200]}],
                   "unit": "$", "highlight": 1},
         "source": "Finance model, placeholder values"},
        {"headline": "Tickets fell at every site, and *Frankfurt fell furthest*", "kicker": "Network tickets per quarter",
         "chart": {"type": "line", "categories": ["Q1 2025", "Q1 2026"], "highlight": "Frankfurt",
                   "series": [{"name": "Frankfurt", "values": [410, 60]}, {"name": "Lyon", "values": [380, 140]},
                              {"name": "Rotterdam", "values": [220, 210]}, {"name": "Austin", "values": [200, 90]},
                              {"name": "Milan", "values": [150, 120]}, {"name": "Warsaw", "values": [150, 40]},
                              {"name": "Madrid", "values": [90, 75]}, {"name": "Oslo", "values": [12, 0]}]},
         "insight": {"value": "-54%", "text": "fewer network tickets across the eight sites in a year."},
         "source": "Service desk export, placeholder values"},
    ],
    ("chart", "spark"): [
        {"headline": "Both regions *moved the same way*",
         "chart": {"type": "line", "categories": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
                   "series": [{"name": "Sites online", "values": [4, 9, 15, 22, 30, 41]},
                              {"name": "Users on ZTNA", "values": [120, 300, 650, 900, 1400, 2100]}]}},
        {"headline": "Every pilot measure rose *week on week*", "kicker": "Pilot, weeks 1 to 8",
         "chart": {"type": "line", "categories": ["W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"],
                   "series": [{"name": "Sites live", "values": [2, 3, 5, 5, 7, 8, 9, 9]},
                              {"name": "Users connected", "values": [80, 140, 210, 260, 300, 380, 410, 460]},
                              {"name": "Policies retired", "values": [0, 12, 30, 41, 55, 60, 72, 80]},
                              {"name": "Tickets closed", "values": [3, 5, 9, 14, 15, 21, 25, 31]}],
                   "highlight": "Users connected"},
         "source": "Pilot dashboard, placeholder values"},
        {"headline": "Adoption climbed in every region *in the same six months*", "kicker": "Adoption by region",
         "chart": {"type": "line", "categories": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"], "highlight": "Europe and Middle East",
                   "series": [{"name": "Europe and Middle East", "values": [12, 18, 25, 31, 38, 44]},
                              {"name": "North America", "values": [10, 10, 16, 24, 30, 39]},
                              {"name": "Latin America", "values": [4, 7, 9, 14, 18, 26]},
                              {"name": "Asia Pacific", "values": [6, 8, 13, 17, 22, 30]}],
                   "unit": "%"},
         "insight": {"value": "4 of 4", "text": "regions more than doubled the share of users on the platform since January."},
         "source": "Adoption report, placeholder values"},
    ],
    ("range_bars", "dumbbell"): [
        {"headline": "New sites go live *in days* on the new network",
         "ranges": [{"label": "Branch on MPLS", "min": 21, "max": 60}, {"label": "Branch on the new network", "min": 2, "max": 5}],
         "unit": "days", "lower_is_better": True},
        {"headline": "Latin America sees *the widest swing* in latency to cloud apps",
         "ranges": [{"label": "Europe", "min": 18, "max": 42}, {"label": "North America", "min": 22, "max": 55},
                    {"label": "Latin America", "min": 35, "max": 90, "highlight": True},
                    {"label": "Asia Pacific", "min": 28, "max": 70}],
         "unit": "ms", "lower_is_better": True, "source": "Pilot probes, placeholder values"},
        {"headline": "Throughput per site *after the move*", "kicker": "Site throughput",
         "ranges": [{"label": "Frankfurt distribution centre", "min": 400, "max": 1000, "highlight": True},
                    {"label": "Rotterdam port office", "min": 250, "max": 620},
                    {"label": "Lyon plant", "min": 180, "max": 180, "value": "180 Mbps, fixed line"},
                    {"label": "Austin campus", "min": 120, "max": 450},
                    {"label": "Oslo depot", "min": 0, "max": 40},
                    {"label": "Porto lab", "min": 10, "max": 10}],
         "unit": "Mbps", "min": 0, "max": 1000, "ticks": [0, 250, 500, 750, 1000],
         "source": "Site survey, placeholder values"},
    ],
    ("dot_matrix", "hundred"): [
        {"headline": "Most phishing never reaches *an inbox*", "total": 100, "value": "7%",
         "label": "of phishing attempts got past the first check"},
        {"headline": "The attack surface shrank by *more than half*", "total": 2400, "count": 1488, "value": "62%",
         "label": "of exposed services were taken off the internet",
         "context": "Every branch now reaches its apps through the private backbone, so the old public addresses closed.",
         "color": "accent", "source": "Exposure scan, placeholder values"},
        {"headline": "Almost every user is *already on the platform*", "kicker": "Rollout status",
         "total": 100, "count": 94, "value": "94%", "label": "of remote users connect through the client today",
         "context": "The last six per cent are contractors whose laptops arrive next month.",
         "caption": "Each cell is one per cent of remote users", "color": "accent",
         "source": "Client inventory, placeholder values"},
    ],
    ("funnel", "bars"): [
        {"headline": "From every alert to *the few that need a person*",
         "stages": [{"value": "820", "title": "Alerts raised"}, {"value": "190", "title": "Correlated stories"},
                    {"value": "42", "title": "Cases for an analyst"}]},
        {"headline": "How the pilot users moved *onto the platform*", "kicker": "Pilot funnel",
         "stages": [{"value": 1200, "title": "Invited", "text": "Every remote user in the two pilot regions."},
                    {"value": 960, "title": "Installed the client", "text": "Pushed by the device management tool."},
                    {"value": 890, "title": "Connected in week one"},
                    {"value": 640, "title": "Use it every day", "text": "Seen on four or more days a week.",
                     "highlight": True}],
         "source": "Pilot telemetry, placeholder values"},
        {"headline": "Most sites are through *the hard part* of the rollout", "kicker": "Rollout pipeline",
         "stages": [{"value": "480", "title": "Sites in scope", "text": "Every branch, plant and store in the plan."},
                    {"value": "455", "title": "Surveyed"},
                    {"value": "410", "title": "Circuits ordered", "text": "Local broadband where the survey allowed."},
                    {"value": "330", "title": "Socket installed"},
                    {"value": "260", "title": "Cut over to the new network"},
                    {"value": "120", "title": "Old kit collected and returned", "text": "Picked up by the leasing firm.",
                     "highlight": True}],
         "source": "Rollout tracker, placeholder values"},
    ],
    ("matrix", "cards"): [
        {"headline": "Where each site sits *before the move*",
         "quadrants": [{"title": "Move first", "text": ["Rotterdam", "Lyon"]},
                       {"title": "Move with care", "text": ["Frankfurt"]},
                       {"title": "Move any time", "text": ["Oslo", "Porto"]},
                       {"title": "Leave for last", "text": ["Austin"]}]},
        {"headline": "Which apps to put behind ZTNA *first*",
         "quadrants": [{"title": "Quick wins", "text": "Payroll portal\nExpense tool\nWiki"},
                       {"title": "Plan carefully", "text": "ERP\nDesign file share"},
                       {"title": "Batch later", "text": "Lunch menu\nRoom booking"},
                       {"title": "Leave as is", "text": "Legacy print server"}],
         "x_label": "Effort to move", "y_label": "Risk if left open", "highlight": 1},
        {"headline": "Four kinds of AI use and *what each needs*", "kicker": "AI usage policy",
         "lead": "Sorted by how sensitive the data is and how widely each tool is used.",
         "quadrants": [{"title": "Shadow tools", "text": ["Block tagged uploads", "Coach users"]},
                       {"title": "Approved assistants",
                        "text": ["Data rules on", "Log every prompt", "Review each quarter", "Report to owners"]},
                       {"title": "Experiments", "text": ["Guest network only"]},
                       {"title": "Team pilots", "text": ["Pilot group only", "End date set"]}],
         "x_label": "Number of users", "y_label": "Sensitivity of the data", "highlight": 2,
         "source": "Usage discovery, placeholder"},
    ],
    ("table", "spotlight"): [
        {"headline": "One platform covers what *three boxes* used to",
         "columns": ["Need", "New platform", "Today"],
         "rows": [["Branch firewall", "Included", "Separate appliance"], ["Secure web access", "Included", "Proxy service"]],
         "highlight_column": 2},
        {"headline": "The new design wins on *every line that matters*", "kicker": "Option review",
         "columns": ["Measure", "Keep MPLS", "SASE platform", "Hybrid"],
         "rows": [["Time to add a site", "8 weeks", "5 days", "4 weeks"],
                  ["Yearly cost", "$1.4M", "$0.9M", "$1.2M"],
                  ["Remote users", "Separate VPN", "Same policy", "Separate VPN"],
                  ["Teams to run it", "3", "1", "2"]],
         "highlight_column": 3, "source": "Design review, placeholder values"},
        {"headline": "Ours costs least *in year one*", "kicker": "Year one cost",
         "columns": ["Line item", "Option A", "Option B", "Option C", "Option D", "Ours"],
         "rows": [["Licences", "$410k", "$380k", "$450k", "$390k", "$300k"],
                  ["Hardware", "$220k", "$0", "$180k", "$90k", "$0"],
                  ["Services", "$120k", "$140k", "$60k", "$100k", "$80k"],
                  ["Staff time", "2.5 FTE", "2 FTE", "3 FTE", "2 FTE", "1 FTE"],
                  ["Weeks to roll out", "30", "26", "34", "28", "12"],
                  ["Total", "$750k", "$520k", "$690k", "$580k", "$380k"]],
         "highlight_column": 6, "widths": [1.6, 1, 1, 1, 1, 1.1],
         "note": "Staff time is the share of a network engineer kept busy running each option.",
         "source": "Bid comparison, placeholder values"},
    ],
}
