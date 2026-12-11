"""Plug-in kinds for business and account reviews (2.0): numbers against targets, what moved, what comes next.

kpi        tiles     a tile per KPI: the value large, its label, a Ring-shaped trend mark with a word beside it, the
                     target, and a sparkline whose last point is lit
           bullets   rows of bullet graphs on one plate: a track per KPI filled to its share of the target, a tick
                     where the target stands, the value at the right
retro      columns   what went well, what to improve and what comes next as columns of note cards under Ring marks
           lanes     the same groups as lanes down the slide, each with its label on a tab at the left
waterfall  bridge    floating columns from a start total to an end total, joined by hairlines
           ledger    the same bridge lying down: a row per step along one shared scale, the running total at the right
heatmap    grid      rows by columns of cells in five steps of the brand colour, with a legend
           dots      the same data as discs of five sizes and depths of green on a light lattice

Every layout plans before it draws: one function measures the content and returns the geometry, `fits` asks whether
a plan exists, and the layout draws the plan. A kind's own layout (tiles, columns, bridge, grid) holds anything
inside the kind's limits; its second layout hands back what it cannot hold.

Scorecard cells (labels, values, targets), retro notes and chart labels are marked tabular, as the cells of a table
drawn in shapes are (`forms_data._cell`): the density check counts the prose around them, not the figures.
"""
from __future__ import annotations

from .. import fx, living, textfit
from ..canvas import plain
from .base import BOTTOM, CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"
TOP = 2.2                            # content starts here, under a headline of up to two lines
NOTE_PT = 14                         # a note under a plate, as under the studio's tables


# ================================================================== shared pieces
def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _n_lines(text: str, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72))


def _lh(n: int, role: str, pt: float, ls: float = 1.15) -> float:
    return textfit.text_height_pt(n, role, pt, ls) / 72


def _fit_one(text: str, role: str, w: float, max_pt: float, min_pt: float) -> float:
    """The largest size at which `text` sets on one line `w` inches wide, with the margin that keeps PowerPoint from
    breaking it; `min_pt` when nothing larger does."""
    pt = max_pt
    while pt > min_pt and _one_line(text, role, pt) > w:
        pt -= 1
    return max(pt, min_pt)


def _emu(v: float) -> int:
    return int(round(v * 914400))


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _floor(spec: dict) -> float:
    """Where content ends: a little higher when a source line sits under it."""
    return 6.3 if spec.get("source") else BOTTOM - 0.05


def _cell(c, *a, **kw):
    """A figure or label of a chart or scorecard set as text: marked tabular, as a native table's cells are."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _hairline(c, x: float, y: float, length: float, *, name: str, vertical: bool = False, alpha: int = 60,
              color: str | None = None, container: int | None = None):
    """A rule that fades out at both ends (never a flat line): from (x, y) rightwards, or downwards if `vertical`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    box = (x - 0.008, y, 0.016, length) if vertical else (x, y - 0.008, length, 0.016)
    el = c.shape("rect", *box, name=name, role="decor", overlap_ok=True, fill_raw=fx.linear(stops, 90 if vertical else 0),
                 line_raw=NOLINE)
    el.container = container
    return el


def _edge(color: str, alpha: int = 55, width_pt: float = 0.75) -> str:
    """A hairline outline in a shape's own colour, so a faint fill still has an edge."""
    return (f'<a:ln w="{int(width_pt * 12700)}"><a:solidFill><a:srgbClr val="{color}"><a:alpha val="{alpha * 1000}"/>'
            f'</a:srgbClr></a:solidFill></a:ln>')


def _round(w: float, h: float, r: float = 0.05) -> dict:
    return {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))}


def _open(name: str, spec: dict, ctx: Ctx, variant: str | None = None):
    rec = ctx.deck.add(name, "Title Only")
    if variant:
        rec.meta["variant"] = variant
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    return rec, c, m


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").replace("−", "-").strip())
    except ValueError:
        return None


# ================================================================== kpi
# The words beside a KPI's mark. `good`/`bad` are an open period's ("On track": the figure is still moving), `met`/
# `missed` a closed period's (the quarter has ended and the figure is an actual against its target).
KPI_WORDS = {"good": "On track", "bad": "Off track", "met": "Target met", "missed": "Target missed", "target": "Target",
             "up": "Rising", "down": "Falling", "flat": "Steady"}
PERIODS = {"closed": "closed", "close": "closed", "ended": "closed", "final": "closed", "actual": "closed",
           "actuals": "closed", "past": "closed",
           "open": "open", "in flight": "open", "inflight": "open", "current": "open", "ongoing": "open", "live": "open",
           "running": "open", "forecast": "open"}
CLOSED_MODES = ("review", "readout")  # deck types whose figures are a closed period's actuals unless a slide says not


def _kpi_items(spec: dict) -> list[dict]:
    out = []
    for k in spec.get("kpis") or []:
        if not isinstance(k, dict):
            continue
        trend = str(k.get("trend") or "").strip().lower()
        sp = k.get("spark")
        sp = [_num(v) for v in sp] if isinstance(sp, (list, tuple)) else []
        sp = sp[-12:] if len(sp) >= 4 and all(v is not None for v in sp) else None
        p = _num(k.get("progress"))
        out.append({"label": str(k.get("label") or ""), "value": str("" if k.get("value") is None else k["value"]),
                    "target": str("" if k.get("target") is None else k["target"]).strip(),
                    "trend": trend if trend in ("up", "down", "flat") else "",
                    "good": k["good"] if isinstance(k.get("good"), bool) else None,
                    "status": str(k.get("status") or "").strip(),
                    "spark": sp, "note": str(k.get("note") or "").strip(), "progress": p})
    return out


def _period(spec: dict, ctx: Ctx | None = None) -> str | None:
    """"closed" when the slide's figures are actuals for a period that has ended (a quarter in a QBR), "open" when they
    are still moving. `period:` on the slide says which; without it a review or readout deck reads closed and every
    other deck type open. None when neither the slide nor a deck says: a layout's `fits` sees the slide alone."""
    raw = spec.get("period")
    if raw is not None:
        got = PERIODS.get(" ".join(str(raw).lower().replace("-", " ").replace("_", " ").split()))
        if got:
            return got
    if ctx is None:
        return None
    return "closed" if ctx.mode in CLOSED_MODES else "open"


def _kpi_warn(spec: dict, ctx: Ctx) -> None:
    raw = spec.get("period")
    if raw is not None and _period(spec) is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: kpi period '{raw}' is not closed or open; read as "
                            f"{_period({}, ctx)} for a {ctx.mode} deck")


def _kpi_words(spec: dict) -> dict:
    """The words beside the marks. `labels: {good, bad, met, missed, target, up, down, flat}` replaces any of them
    (another language, or a house term such as "Ahead" and "Behind"); `words:` is the older name for the same field
    and still works. A slide that renames good and bad but not met and missed keeps its own words in a closed period
    too. The slide's `period`, when it gives one, rides along as words["period"]."""
    given = {}
    for key in ("words", "labels"):                  # `labels:` wins where both name a word
        if isinstance(spec.get(key), dict):
            given.update({str(k): v for k, v in spec[key].items() if str(v or "").strip()})
    out = {k: str(given.get(k) or v).strip() for k, v in KPI_WORDS.items()}
    for closed, opened in (("met", "good"), ("missed", "bad")):
        if closed not in given and opened in given:
            out[closed] = out[opened]
    out["period"] = _period(spec)
    return out


def _status(k: dict, words: dict) -> str:
    """The word beside a KPI's mark: its own `status:` if it has one; else, where `good` is set, met or missed in a
    closed period and on or off track in an open one; else the trend's word."""
    if k.get("status"):
        return k["status"]
    closed = words.get("period") == "closed"
    if k["good"] is True:
        return words["met" if closed else "good"]
    if k["good"] is False:
        return words["missed" if closed else "bad"]
    return words.get(k["trend"], "")


def _statuses(k: dict, words: dict) -> list[str]:
    """Every word a KPI's status could read: both periods' while the period is not known yet (a layout's `fits` sees
    the slide and not its deck), so a layout that fits the slide holds the word the deck then draws."""
    if words.get("period") is not None:
        return [_status(k, words)]
    return [_status(k, {**words, "period": p}) for p in ("open", "closed")]


def _settled(spec: dict, ctx: Ctx) -> dict:
    """The slide with its period settled, by the slide or else by the deck type. A layout plans again with it, so it
    measures the words it draws rather than both periods' words, as its `fits` had to (it never needs more room)."""
    _kpi_warn(spec, ctx)
    return {**spec, "period": _period(spec, ctx)}


def _has_status(k: dict) -> bool:
    return bool(k["trend"]) or k["good"] is not None or bool(k.get("status"))


def _target_text(k: dict, words: dict) -> str:
    return f'{words["target"]} {k["target"]}'


def _trend_mark(c, cx: float, cy: float, d: float, trend: str, good, *, name: str, container: int | None = None,
                on_lit: bool = False) -> list:
    """The trend as a Ring: a lit disc where the trend is the right way, an open Ring in Risk Red where it is the wrong
    way, an open grey Ring where nobody said. The arrow inside points where the number is heading."""
    lit = WHITE if on_lit else _lit(c)
    if good is True:
        ring = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=lit, overlap_ok=True)
        ink = c.ink(lit)
    else:
        col = c.s["risk"] if good is False else c.s["text_muted"]
        ring = c.ring(cx, cy, d, name=name, color=col, thickness=0.12, role="diagram")[0]
        ink = c.s["risk"] if good is False else c.s["text_secondary"]
    ring.container = container
    out = [ring]
    if trend:
        aw, ah = d * 0.52, d * 0.46
        out.append(c.shape("rightArrow", cx - aw / 2, cy - ah / 2, aw, ah, name=f"{name} Arrow", role="diagram", fill=ink,
                           rot={"up": 315, "down": 45}.get(trend, 0), adj={"adj1": 40000, "adj2": 54000}, overlap_ok=True,
                           container=ring.id, line_raw=NOLINE, effects_raw=""))
    return out


def _area(path, floor: float):
    """The region under a path down to `floor` as one freeform: (x, y, w, h, path xml)."""
    xs = [path.start[0]] + [p[0] for s in path.segs for p in s]
    ys = [path.start[1]] + [p[1] for s in path.segs for p in s]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(max(ys), floor)
    w, h = max(x1 - x0, 0.01), max(y1 - y0, 0.01)

    def pt(p):
        return f'<a:pt x="{_emu(p[0] - x0)}" y="{_emu(p[1] - y0)}"/>'
    body = f"<a:moveTo>{pt(path.start)}</a:moveTo>" + "".join(
        f"<a:cubicBezTo>{pt(a)}{pt(b)}{pt(e)}</a:cubicBezTo>" for a, b, e in path.segs)
    body += f"<a:lnTo>{pt((path.end[0], floor))}</a:lnTo><a:lnTo>{pt((path.start[0], floor))}</a:lnTo><a:close/>"
    return x0, y0, w, h, f'<a:path w="{_emu(w)}" h="{_emu(h)}">{body}</a:path>'


def _spark(c, vals: list, x: float, y: float, w: float, h: float, *, name: str, container: int | None, area: bool = True):
    """A sparkline in a box: the line as one path, the area under it fading to nothing (`area`, for a sparkline tall
    enough to carry one), the last point lit. A series that barely moves (under 2% of its own size, as uptime does)
    draws nearly flat, as it is, where stretching it to the box would draw a steady number as a wild swing."""
    lo, hi = min(vals), max(vals)
    least = 0.02 * max(abs(lo), abs(hi))
    if hi - lo < least:
        mid = (hi + lo) / 2
        lo, hi = mid - least / 2, mid + least / 2
    r = 0.075
    n = len(vals)
    pts = [(x + (w - r) * i / (n - 1), y + h - r - (h - 2 * r) * ((v - lo) / (hi - lo) if hi > lo else 0.5))
           for i, v in enumerate(vals)]
    spans = living.smooth(pts, tension=0.35)
    path = spans[0]
    for s in spans[1:]:
        path.segs += s.segs
    lit = _lit(c)
    area = c.custom_shape(*_area(path, y + h), name=f"{name} Area", role="decor",
                          fill_raw=fx.linear([(lit, 0, 34 if c.dark else 24), (lit, 100, 0)], 90)) if area else None
    line = living.link(c, path, name=f"{name} Line", color=lit, width=2.0, role="diagram")
    fill, eff = living.dot_fill(c, lit)
    ex, ey = pts[-1]
    dot = c.shape("ellipse", ex - r, ey - r, 2 * r, 2 * r, name=f"{name} Now", role="diagram", overlap_ok=True,
                  fill_raw=fill, line_raw=NOLINE, effects_raw=eff)
    for e in (area, line, dot):
        if e is not None:
            e.container = container
    return area, line, dot


# (columns, rows) -> (largest value pt, label pt, body pt), tried in order until the tile holds its content
_TILE_SIZES = {
    (2, 1): ((120, 22, 16), (104, 20, 16), (92, 19, 15), (80, 18, 15), (68, 17, 14), (56, 16, 14), (46, 15, 13),
             (38, 14, 12.5)),
    (3, 1): ((80, 18, 15), (68, 17, 14), (58, 16, 14), (48, 15, 13), (40, 14, 13), (34, 13, 12), (28, 12.5, 11.5)),
    (4, 1): ((58, 15, 13), (52, 15, 13), (44, 14, 13), (38, 13.5, 12.5), (32, 13, 12), (28, 12, 11.5), (24, 12, 11)),
    (3, 2): ((44, 14, 12.5), (40, 13.5, 12), (36, 13, 12), (32, 13, 11.5), (28, 12, 11.5), (24, 12, 11)),
}


def _tiles_plan(spec: dict, items: list[dict] | None = None):
    """Tile grid and type sizes for a set of KPIs: the largest sizes at which every tile holds its parts. The last
    step is returned even when it is tight (`ok` false): the kind's own layout has nowhere to hand the slide."""
    items = _kpi_items(spec) if items is None else items
    n = len(items)
    if not n:
        return None
    cols, rows = (max(2, n), 1) if n <= 4 else (3, 2)
    gap = 0.22
    cw = (CW - gap * (cols - 1)) / cols
    pad = {2: 0.34, 3: 0.3}.get(cols, 0.26) if rows == 1 else 0.26
    iw = cw - 2 * pad
    room = _floor(spec) - TOP
    avail = room if rows == 1 else (room - gap) / 2
    # a tile in two rows is set tighter: less air above and below, smaller gaps between its parts
    vp, g1, g2, g3 = (pad, 0.05, 0.2, 0.14) if rows == 1 else (0.19, 0.02, 0.15, 0.08)
    words = _kpi_words(spec)
    spark = all(k["spark"] for k in items)             # a sparkline on every tile, or on none
    side = spark and rows == 2                         # short tiles set it beside the value
    stat = [k for k in items if _has_status(k)]
    targ = [k for k in items if k["target"]]
    notes = [k for k in items if k["note"]]
    plan = None
    for v_max, l_pt, b_pt in _TILE_SIZES[(cols, rows)]:
        vroom = iw - (1.5 if side else 0.0)
        v_pt = min(_fit_one(k["value"] or "0", "headline", vroom, v_max, 20) for k in items)
        vh = _lh(1, "headline", v_pt, 0.9) + 0.05
        vw = max(_one_line(k["value"], "headline", v_pt) for k in items) + 0.06
        lab_n = max(_n_lines(k["label"], "body_semibold", l_pt, iw) for k in items)
        lab_h = _lh(lab_n, "body_semibold", l_pt, 1.1)
        bd = round(max(0.3, b_pt * 0.026), 2) if rows == 1 else round(max(0.27, b_pt * 0.024), 2)
        row_h = max(bd, _lh(1, "body_semibold", b_pt) + 0.02)
        word_w = max((_one_line(w, "body_semibold", b_pt) for k in stat for w in _statuses(k, words)), default=0.0) + 0.1
        targ_w = max((_one_line(_target_text(k, words), "body", b_pt) for k in targ), default=0.0) + 0.1
        inline = not (stat and targ) or bd + 0.1 + word_w + 0.2 + targ_w <= iw
        st_h = 0.0 if not (stat or targ) else row_h + (0.0 if inline else 0.05 + _lh(1, "body", b_pt))
        n_pt = max(10.5, b_pt - 1)
        note_n = max((_n_lines(k["note"], "body", n_pt, iw) for k in notes), default=0)
        note_h = _lh(note_n, "body", n_pt) if note_n else 0.0
        need = vp + lab_h + g1 + vh + (g2 + st_h if st_h else 0.0) + (g3 + note_h if note_h else 0.0) + vp - 0.04
        sp_h = 0.0
        if spark and not side:
            sp_h = max({2: 0.9, 3: 0.8}.get(cols, 0.6), min(1.3, avail - need - 0.16))
            need += 0.16 + sp_h
        ok = (vw - 0.06 <= vroom + 1e-6 and lab_n <= 2 and note_n <= (3 if rows == 1 else 2) and need <= avail + 1e-6
              and (not side or iw - vw - 0.3 >= 1.1) and (not stat or bd + 0.1 + word_w <= iw + 1e-6))
        plan = {"items": items, "cols": cols, "rows": rows, "gap": gap, "cw": cw, "pad": pad, "iw": iw, "room": room,
                "vp": vp, "g1": g1, "g2": g2, "g3": g3,
                "avail": avail, "words": words, "spark": spark, "side": side, "v_pt": v_pt, "vh": vh, "vw": vw, "l_pt": l_pt,
                "lab_h": lab_h, "b_pt": b_pt, "bd": bd, "row_h": row_h, "inline": inline, "st_h": st_h, "n_pt": n_pt,
                "note_n": note_n, "note_h": note_h, "need": need, "sp_h": sp_h, "ok": ok}
        if ok:
            break
    return plan


@kind("kpi", group="data",
      purpose="Show a handful of measures against their targets: each value, which way it is heading and whether that is good.",
      use_when="A quarterly or account review that opens on the numbers. 2-6 KPIs, each a display value with an optional "
               "target, trend and recent history. `good: true` or `false` on a KPI says whether it is where it should be, "
               "and its word depends on the period. A closed period (`period: closed`, a quarter that has ended; the "
               "default in review and readout decks) reads \"Target met\" or \"Target missed\": set `good` by whether the "
               "figure met its target. An open period (`period: open`, the default in every other deck type) reads \"On "
               "track\" or \"Off track\". A KPI's own `status:` (up to three words) replaces its word; `labels:` renames "
               "any of them (good, bad, met, missed, target, up, down, flat), and `words:` still works for the same.",
      required=["headline", "kpis"], optional=["kicker", "source", "period", "labels", "words"],
      limits={"kpis": [2, 6], "label_words": 4, "value_chars": 8, "target_chars": 8, "note_words": 8, "status_words": 3,
              "spark": [4, 12], "period": ["closed", "open"]},
      motion="Tiles rise in reading order and each value lands with its tile; the sparklines then draw left to right "
             "and their last points light and keep breathing.",
      original="tiles", signature={"kpis"}, aliases=("scorecard", "metrics"))
def kpi(spec: dict, ctx: Ctx):
    """A tile per KPI: the value large under its label, a Ring-shaped trend mark with a word beside it (lit when the
    trend is the right way, an open red Ring when it is not), the target, and a sparkline with its last point lit when
    every KPI brings its history. For the scorecard that opens a quarterly or account review."""
    rec, c, m = _open("kpi", spec, ctx)
    items = clamp_items(_kpi_items(spec), 2, 6, ctx, "kpi.kpis")
    p = _tiles_plan(_settled(spec, ctx), items)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    cols, rows, gap, cw, pad, iw = (p[k] for k in ("cols", "rows", "gap", "cw", "pad", "iw"))
    words, lit = p["words"], _lit(c)
    # a tile is as tall as its content, and never a strip: a few short tiles still stand as cards
    th = min(p["avail"], max(p["need"], p["room"] * {2: 0.74, 3: 0.62, 4: 0.54}.get(cols, 0.5) if rows == 1 else 0.0))
    lift = max(0.0, (th - p["need"]) / 2)
    total = rows * th + (rows - 1) * gap
    y0 = TOP + max(0.0, (p["room"] - total) / 2 - 0.1)
    made = []
    for i, k in enumerate(items):
        r, j = divmod(i, cols)
        in_row = min(cols, len(items) - r * cols)
        x0 = L if rows == 1 or in_row == cols else L + (CW - (in_row * cw + (in_row - 1) * gap)) / 2   # a short last row sits centred
        x, y = x0 + j * (cw + gap), y0 + r * (th + gap)
        tile = c.panel(x, y, cw, th, name=f"KPI {i + 1} Tile")
        on = {"container": tile.id}
        ty = y + lift + p["vp"] - 0.02
        label = _cell(c, x + pad, ty, iw, p["lab_h"] + 0.04, k["label"], name=f"KPI {i + 1} Label", size=p["l_pt"], min_size=10.5,
                      font_role="body_semibold", color=c.s["text_secondary"], line_spacing=1.1, max_lines=2, balance=False, **on)
        vy = ty + p["lab_h"] + p["g1"]
        value = _cell(c, x + pad, vy, (p["vw"] + 0.1) if p["side"] else iw, p["vh"], k["value"], name=f"KPI {i + 1} Value",
                      size=p["v_pt"], min_size=min(p["v_pt"], 20), font_role="headline", number=True, max_lines=1,
                      line_spacing=0.9, autofit=False, balance=False, **on)
        yy = vy + p["vh"]
        rule, mark, small = None, [], []
        if p["st_h"]:
            rule = c.shape("rect", x + pad, yy + p["g2"] * 0.4, iw, 0.02, name=f"KPI {i + 1} Rule", role="decor", overlap_ok=True,
                           line_raw=NOLINE, fill_raw=fx.linear([(lit, 0, 80), (lit, 100, 0)], 0), **on)
            sy, bd, row_h, b_pt = yy + p["g2"], p["bd"], p["row_h"], p["b_pt"]
            has = _has_status(k)
            if has:
                mark = _trend_mark(c, x + pad + bd / 2, sy + row_h / 2, bd, k["trend"], k["good"], name=f"KPI {i + 1} Trend",
                                   container=tile.id)
                word = _status(k, words)
                small.append(_cell(c, x + pad + bd + 0.1, sy, _one_line(word, "body_semibold", b_pt) + 0.1, row_h, word,
                                   name=f"KPI {i + 1} Status", size=b_pt, min_size=10.5, font_role="body_semibold", anchor="ctr",
                                   max_lines=1, autofit=False, balance=False, **on))
            if k["target"]:
                tt = _target_text(k, words)
                tw_ = _one_line(tt, "body", b_pt) + 0.1
                if p["inline"] or not has:
                    small.append(_cell(c, x + pad + iw - tw_ if has else x + pad, sy, tw_, row_h, tt, name=f"KPI {i + 1} Target",
                                       size=b_pt, min_size=10.5, color=c.s["text_secondary"], align="r" if has else "l",
                                       anchor="ctr", max_lines=1, autofit=False, balance=False, **on))
                else:
                    small.append(_cell(c, x + pad, sy + row_h + 0.05, iw, _lh(1, "body", b_pt) + 0.04, tt,
                                       name=f"KPI {i + 1} Target", size=b_pt, min_size=10.5, color=c.s["text_secondary"],
                                       max_lines=1, autofit=False, balance=False, **on))
            yy = sy + p["st_h"]
        spark = None
        if p["spark"]:
            if p["side"]:
                spark = _spark(c, k["spark"], x + pad + p["vw"] + 0.3, vy + 0.06, iw - p["vw"] - 0.3, p["vh"] - 0.1,
                               name=f"KPI {i + 1} Spark", container=tile.id, area=False)
            else:
                spark = _spark(c, k["spark"], x + pad, yy + 0.16, iw, p["sp_h"], name=f"KPI {i + 1} Spark", container=tile.id)
                yy += 0.16 + p["sp_h"]
        note = c.text(x + pad, yy + p["g3"], iw, p["note_h"] + 0.04, k["note"], name=f"KPI {i + 1} Note", size=p["n_pt"],
                      min_size=10.5, color=c.s["text_secondary"], max_lines=max(1, p["note_n"]), **on) if k["note"] else None
        made.append((tile, label, value, rule, mark, small, spark, note))
    for i, (tile, label, value, rule, mark, small, spark, note) in enumerate(made):
        dl = i * 110
        m.add(tile, "float_up", "after" if i == 0 else "with", delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(label, "fade", "with", delay=dl + 120, dur=360, level="subtle")
        m.add(value, "zoom_fade", "with", delay=dl + 180, dur=520, scale_from=0.88, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 300, dur=420)
        for e in mark:
            m.add(e, "zoom_fade", "with", delay=dl + 380, dur=360, scale_from=0.4)
        for e in small:
            m.add(e, "fade", "with", delay=dl + 420, dur=360)
        m.add(note, "fade", "with", delay=dl + 480, dur=360)
    drawn = [(i, x[6]) for i, x in enumerate(made) if x[6]]
    for n_, (i, (area, line, dot)) in enumerate(drawn):
        dl = n_ * 140
        m.add(line, "wipe", "after" if n_ == 0 else "with", direction="left", delay=dl, dur=800, level="subtle")
        m.add(area, "fade", "with", delay=dl + 250, dur=600)
        m.add(dot, "zoom_fade", "with", delay=dl + 700, dur=320, scale_from=0.3, level="subtle")
        living.halo(c, m, dot, pad=0.05, delay=dl + 1000)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ kpi: bullets
_BULLET_SIZES = {   # KPIs -> (row cap, ((label pt, value pt, body pt, track height), ...))
    2: (1.85, ((28, 66, 17, 0.32), (26, 60, 16, 0.3), (24, 54, 15, 0.26), (22, 48, 15, 0.24), (20, 44, 14, 0.22))),
    3: (1.28, ((22, 50, 15, 0.24), (20, 46, 14, 0.22), (19, 40, 14, 0.2), (18, 36, 13, 0.2))),
    4: (0.98, ((18, 38, 13, 0.19), (17, 34, 13, 0.18), (16, 30, 12.5, 0.17))),
    5: (0.8, ((16, 32, 12.5, 0.17), (15, 28, 12, 0.16), (14, 26, 12, 0.15))),
    6: (0.67, ((15, 28, 12, 0.15), (14, 26, 11.5, 0.14), (13.5, 24, 11, 0.14), (13, 22, 11, 0.13))),
}


def _bullets_plan(spec: dict):
    """Row geometry for the bullet graphs, or None when a KPI has no `progress`, brings a sparkline to draw, or its
    words do not fit the row."""
    raw = spec.get("kpis") or []
    items = _kpi_items(spec)
    n = len(items)
    if not (2 <= n <= 6) or n != len(raw):
        return None
    if any(k["progress"] is None or not 0 <= k["progress"] <= 100 or not k["label"] or not k["value"] for k in items):
        return None
    if all(k["spark"] for k in items):
        return None                                   # a history to draw belongs on tiles
    words = _kpi_words(spec)
    room = _floor(spec) - TOP
    pad, vpad = 0.36, 0.14
    inner = CW - 2 * pad
    stat = [k for k in items if _has_status(k)]
    targ = [k for k in items if k["target"]]
    cap, sizes = _BULLET_SIZES[n]
    rh = min(cap, (room - 2 * vpad) / n)
    for l_pt, v_pt, b_pt, th in sizes:
        lw = min(3.7, max(2.2, max(_one_line(k["label"], "body_semibold", l_pt) for k in items) + 0.12))
        n_pt = max(10.5, b_pt - 0.5)
        blocks = [_h(k["label"], "body_semibold", l_pt, lw, 1.1) + (0.04 + _h(k["note"], "body", n_pt, lw) if k["note"] else 0.0)
                  for k in items]
        if max(blocks) > rh - 0.14 or any(_n_lines(k["label"], "body_semibold", l_pt, lw) > 2 or
                                          (k["note"] and _n_lines(k["note"], "body", n_pt, lw) > 2) for k in items):
            continue
        vw = max(_one_line(k["value"], "headline", v_pt) for k in items) + 0.1
        bd = round(max(0.28, b_pt * 0.024), 2)
        line = _lh(1, "body_semibold", b_pt)
        word_w = max((bd + 0.1 + _one_line(w, "body_semibold", b_pt) for k in stat for w in _statuses(k, words)),
                     default=0.0)
        targ_w = max((_one_line(_target_text(k, words), "body", b_pt) for k in targ), default=0.0)
        info_w = max(word_w, targ_w) + (0.1 if stat or targ else 0.0)
        info_h = (max(bd, line) if stat else 0.0) + (0.04 if stat and targ else 0.0) + (line if targ else 0.0)
        tw = inner - lw - 0.4 - 0.4 - vw - (0.34 + info_w if info_w else 0.0)
        if vw > 3.4 or tw < 3.2 or info_h > rh - 0.1 or _lh(1, "headline", v_pt, 0.9) > rh - 0.08:
            continue
        return {"items": items, "n": n, "rh": rh, "pad": pad, "vpad": vpad, "lw": lw, "vw": vw, "tw": tw, "info_w": info_w,
                "l_pt": l_pt, "v_pt": v_pt, "b_pt": b_pt, "n_pt": n_pt, "th": th, "bd": bd, "line": line, "words": words,
                "room": room, "stat": bool(stat), "targ": bool(targ)}
    return None


@form("kpi", "bullets", fits=lambda s: _bullets_plan(s) is not None)
def kpi_bullets(spec: dict, ctx: Ctx):
    """Rows of bullet graphs on one plate: the label at the left, a track filled to the share of the target reached
    with a tick where the target stands, the value at the right with its trend mark and target. For KPIs that are
    progress toward a number; every KPI needs `progress` (0 to 100)."""
    p = _bullets_plan(spec)
    if p is None:
        return hand_back("kpi", spec, ctx, "kpi 'bullets' needs `progress` (0-100) on each of 2-6 KPIs, short labels and no "
                         "sparklines; drawn as tiles")
    rec, c, m = _open("kpi", spec, ctx, "bullets")
    p = _bullets_plan(_settled(spec, ctx)) or p                 # measured with the words this deck draws
    items, n, rh, pad, lw, vw, tw = (p[k] for k in ("items", "n", "rh", "pad", "lw", "vw", "tw"))
    words, lit, th, bd, b_pt = {**p["words"], "period": _period(spec, ctx)}, _lit(c), p["th"], p["bd"], p["b_pt"]
    ph = n * rh + 2 * p["vpad"]
    y0 = TOP + max(0.0, (p["room"] - ph) / 2 - 0.08)
    plate = c.panel(L, y0, CW, ph, name="KPI Plate")
    on = {"container": plate.id}
    tx = L + pad + lw + 0.4
    vx = tx + tw + 0.4
    ix = vx + vw + 0.34
    made = []
    for i, k in enumerate(items):
        y = y0 + p["vpad"] + i * rh
        cy = y + rh / 2
        rule = _hairline(c, L + pad, y, CW - 2 * pad, name=f"KPI {i + 1} Rule", container=plate.id) if i else None
        lab_h = _h(k["label"], "body_semibold", p["l_pt"], lw, 1.1)
        note_h = _h(k["note"], "body", p["n_pt"], lw) if k["note"] else 0.0
        by = cy - (lab_h + (0.04 + note_h if note_h else 0.0)) / 2
        label = _cell(c, L + pad, by, lw, lab_h + 0.04, k["label"], name=f"KPI {i + 1} Label", size=p["l_pt"], min_size=12,
                      font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False, **on)
        note = c.text(L + pad, by + lab_h + 0.04, lw, note_h + 0.04, k["note"], name=f"KPI {i + 1} Note", size=p["n_pt"],
                      min_size=10.5, color=c.s["text_secondary"], max_lines=2, balance=False, **on) if k["note"] else None
        muted = c.s["text_muted"]
        track = c.shape("roundRect", tx, cy - th / 2, tw, th, name=f"KPI {i + 1} Track", role="decor", overlap_ok=True,
                        adj={"adj": 50000}, fill_raw=fx.linear([(muted, 0, 34), (muted, 100, 18)], 90), line_raw=NOLINE, **on)
        fw = max(th, tw * k["progress"] / 100)
        stops = [(c.s["brand"], 0, None), (lit, 100, None)] if c.dark else [(lit, 0, 62), (lit, 100, None)]
        fill = c.shape("roundRect", tx, cy - th / 2, fw, th, name=f"KPI {i + 1} Progress", role="diagram", overlap_ok=True,
                       adj={"adj": 50000}, fill_raw=fx.linear(stops, 0), line_raw=NOLINE,
                       effects_raw=fx.effects(fx.glow(lit, 5, 28)) if c.dark else fx.effects(fx.shadow("sm", c.s["text"])),
                       descr=f"{plain(k['label'])}: {k['progress']:.0f}% of target", **on)
        met = k["progress"] >= 100
        tcol = lit if met else c.s["text"]
        tick = c.shape("rect", tx + tw - 0.02, cy - th / 2 - 0.1, 0.04, th + 0.2, name=f"KPI {i + 1} Target Tick",
                       role="diagram", overlap_ok=True, line_raw=NOLINE,
                       fill_raw=fx.linear([(tcol, 0, 0), (tcol, 24, 95), (tcol, 76, 95), (tcol, 100, 0)], 90), **on)
        value = _cell(c, vx, y + 0.04, vw, rh - 0.08, k["value"], name=f"KPI {i + 1} Value", size=p["v_pt"], min_size=20,
                      font_role="headline", number=True, align="r", anchor="ctr", max_lines=1, line_spacing=0.9,
                      autofit=False, balance=False, **on)
        has = _has_status(k)
        line = p["line"]
        block = (max(bd, line) if has else 0.0) + (0.04 if has and k["target"] else 0.0) + (line if k["target"] else 0.0)
        sy = cy - block / 2
        mark, small = [], []
        if has:
            row_h = max(bd, line)
            mark = _trend_mark(c, ix + bd / 2, sy + row_h / 2, bd, k["trend"], k["good"], name=f"KPI {i + 1} Trend",
                               container=plate.id)
            word = _status(k, words)
            small.append(_cell(c, ix + bd + 0.1, sy, _one_line(word, "body_semibold", b_pt) + 0.1, row_h, word,
                               name=f"KPI {i + 1} Status", size=b_pt, min_size=10.5, font_role="body_semibold", anchor="ctr",
                               max_lines=1, autofit=False, balance=False, **on))
            sy += row_h + 0.04
        if k["target"]:
            tt = _target_text(k, words)
            small.append(_cell(c, ix, sy, _one_line(tt, "body", b_pt) + 0.1, line + 0.02, tt, name=f"KPI {i + 1} Target",
                               size=b_pt, min_size=10.5, color=c.s["text_secondary"], max_lines=1, autofit=False,
                               balance=False, **on))
        made.append((rule, label, note, track, fill, tick, value, mark, small))
    m.add(plate, "float_up", "after", dur=560, offset=0.02, level="subtle")
    for i, (rule, label, note, track, fill, tick, value, mark, small) in enumerate(made):
        dl = 160 + i * 150
        m.add(rule, "wipe", "with", direction="left", delay=dl - 60, dur=450)
        m.add(label, "fade", "with", delay=dl, dur=380, level="subtle")
        m.add(note, "fade", "with", delay=dl + 80, dur=360)
        m.add(track, "fade", "with", delay=dl + 60, dur=360)
        m.add(tick, "fade", "with", delay=dl + 160, dur=320)
    for i, (rule, label, note, track, fill, tick, value, mark, small) in enumerate(made):
        dl = i * 170
        m.add(fill, "wipe", "after" if i == 0 else "with", direction="left", delay=dl, dur=750, level="subtle")
        m.add(value, "fade", "with", delay=dl + 350, dur=420, level="subtle")
        for e in mark:
            m.add(e, "zoom_fade", "with", delay=dl + 480, dur=340, scale_from=0.4)
        for e in small:
            m.add(e, "fade", "with", delay=dl + 520, dur=340)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== retro
LS = 1.15                            # line spacing of a retro note
_RETRO = (("went_well", "Went well", "Went Well"), ("to_improve", "To improve", "To Improve"), ("next", "Next", "Next"))


def _retro_groups(spec: dict) -> list[tuple]:
    """(key, label, name, items) for each group the slide carries: `next` only when it has items."""
    labels = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    out = []
    for key, default, name in _RETRO:
        raw = spec.get(key)
        items = [str(x) for x in raw if str(x).strip()] if isinstance(raw, (list, tuple)) else ([str(raw)] if raw else [])
        if key == "next" and not items:
            continue
        out.append((key, str(labels.get(key) or default), name, items))
    return out


def _retro_mark(c, key: str, cx: float, cy: float, d: float, *, name: str, ink: str | None = None) -> list:
    """A group's head mark, drawn from the Ring: filled for what went well, open with a gap for what to improve,
    opened by an arrow for what comes next."""
    lit = ink or _lit(c)
    if key == "went_well":
        ring = c.ring(cx, cy, d, name=name, color=lit, thickness=0.13, role="diagram")[0]
        core = c.shape("ellipse", cx - d * 0.23, cy - d * 0.23, d * 0.46, d * 0.46, name=f"{name} Core", role="diagram",
                       fill=lit, overlap_ok=True, container=ring.id, line_raw=NOLINE)
        return [ring, core]
    if key == "to_improve":
        return [c.arc(cx, cy, d, 335, 275, name=name, color=ink or c.s["text_secondary"], thickness=0.13)]
    ring = c.arc(cx, cy, d, 38, 322, name=name, color=lit, thickness=0.13)
    arrow = c.shape("rightArrow", cx - d * 0.14, cy - d * 0.2, d * 0.8, d * 0.4, name=f"{name} Arrow", role="diagram",
                    fill=lit, adj={"adj1": 34000, "adj2": 62000}, overlap_ok=True, container=ring.id, line_raw=NOLINE)
    return [ring, arrow]


def _item_mark(c, key: str, cx: float, cy: float, d: float, *, name: str, container: int | None):
    """The small mark on a note: the group's head mark again at reading size (a disc, an open Ring, a chevron)."""
    lit = _lit(c)
    if key == "went_well":
        el = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=lit, overlap_ok=True)
    elif key == "to_improve":
        el = c.ring(cx, cy, d, name=name, color=c.s["text_secondary"], thickness=0.2, role="diagram")[0]
    else:
        el = c.shape("chevron", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=lit, adj={"adj": 55000},
                     overlap_ok=True, line_raw=NOLINE)
    el.container = container
    return el


def _columns_plan(groups: list[tuple], spec: dict):
    """Column geometry and one type size for every note: the largest at which the longest column fits."""
    cols = len(groups)
    if not cols:
        return None
    wide = max(2, cols)
    gap = 0.3
    cw = (CW - gap * (wide - 1)) / wide
    room = _floor(spec) - TOP
    most = max(len(g[3]) for g in groups) or 1
    start = {1: 30, 2: 24, 3: 19, 4: 17}.get(most, 15)
    plan = None
    for pt in [s for s in (30, 28, 26, 24, 22, 20, 19, 18, 17, 16, 15, 14, 13, 12.5, 12, 11.5, 11) if s <= start]:
        k = (pt - 11) / 19
        pad_x, pad_y, gap_y = 0.2 + 0.14 * k, 0.07 + 0.2 * k, 0.06 + 0.12 * k
        md = 0.12 + 0.12 * k
        tw = cw - 2 * pad_x - md - 0.13
        hd = 0.4 + 0.42 * k
        h_pt = min(textfit.fit(plain(g[1]) or "-", "headline", (cw - hd * 1.18 - 0.2) * 72, 99 * 72, min(34, pt + 6), 13, 1.0,
                               max_lines=1).pt for g in groups)
        head_h = hd + 0.22 + 0.12 * k
        lines = [[_n_lines(t, "body", pt, tw) for t in g[3]] for g in groups]
        flat = [x for col in lines for x in col] or [1]
        even = max(flat) - min(flat) <= 1              # one card height when the notes are within a line of each other
        cards = [[_lh(max(flat) if even else x, "body", pt, LS) + 2 * pad_y for x in col] for col in lines]
        need = max(head_h + sum(col) + gap_y * max(0, len(col) - 1) for col in cards)
        ok = max(flat) <= (3 if pt > 12 else 4) and need <= room + 1e-6
        plan = {"cols": cols, "gap": gap, "cw": cw, "room": room, "pt": pt, "pad_x": pad_x, "pad_y": pad_y, "gap_y": gap_y,
                "md": md, "tw": tw, "hd": hd, "h_pt": h_pt, "head_h": head_h, "cards": cards, "need": need, "ok": ok}
        if ok:
            break
    return plan


@kind("retro", group="data",
      purpose="Look back on a quarter, a pilot or a rollout: what went well, what to improve, and what happens next.",
      use_when="A review that has to be honest about both sides and end on actions. 1-5 short notes a group.",
      required=["headline", "went_well", "to_improve"], optional=["next", "labels", "kicker", "source"],
      limits={"went_well": [1, 5], "to_improve": [1, 5], "next": [0, 5], "note_words": 10, "label_words": 3},
      motion="The three marks arrive left to right; under each, its notes rise one after another.",
      original="columns", signature={"went_well", "to_improve"}, aliases=("retrospective", "wins_misses"))
def retro(spec: dict, ctx: Ctx):
    """Three columns of note cards (two when nothing is listed as next), each under a mark drawn from the Ring: filled
    for what went well, open with a gap for what to improve, opened by an arrow for what comes next. For the honest
    look back in a quarterly or pilot review; columns may run to different lengths."""
    rec, c, m = _open("retro", spec, ctx)
    groups = [(key, label, name, clamp_items(items, 0 if key == "next" else 1, 5, ctx, f"retro.{key}"))
              for key, label, name, items in _retro_groups(spec)]
    p = _columns_plan(groups, spec)
    cw, gap, pt, hd = p["cw"], p["gap"], p["pt"], p["hd"]
    y0 = TOP + max(0.0, (p["room"] - p["need"]) / 2 - 0.1)
    lit = _lit(c)
    made = []
    for j, (key, label, name, items) in enumerate(groups):
        x = L + j * (cw + gap)
        mark = _retro_mark(c, key, x + hd / 2, y0 + hd / 2, hd, name=f"{name} Mark")
        head = c.text(x + hd * 1.18 + 0.14, y0, cw - hd * 1.18 - 0.14, hd, label, name=f"{name} Label", size=p["h_pt"], min_size=13,
                      font_role="headline", anchor="ctr", max_lines=1, line_spacing=1.0, autofit=False, balance=False)
        tone = c.s["text_muted"] if key == "to_improve" else lit
        rule = c.shape("rect", x, y0 + hd + 0.12, cw, 0.024, name=f"{name} Rule", role="decor", overlap_ok=True,
                       line_raw=NOLINE, fill_raw=fx.linear([(tone, 0, 90), (tone, 100, 0)], 0))
        y, cards = y0 + p["head_h"], []
        for i, t in enumerate(items):
            ch = p["cards"][j][i]
            card = c.panel(x, y, cw, ch, name=f"{name} Card {i + 1}")
            mk = _item_mark(c, key, x + p["pad_x"] + p["md"] / 2, y + ch / 2, p["md"], name=f"{name} Card {i + 1} Mark",
                            container=card.id)
            txt = _cell(c, x + p["pad_x"] + p["md"] + 0.13, y + p["pad_y"] - 0.02, p["tw"], ch - 2 * p["pad_y"] + 0.04, t,
                        name=f"{name} Note {i + 1}", size=pt, min_size=min(pt, 10.5), line_spacing=LS, anchor="ctr",
                        max_lines=4, balance=False, container=card.id)
            cards.append((card, mk, txt))
            y += ch + p["gap_y"]
        made.append((mark, head, rule, cards))
    for j, (mark, head, rule, cards) in enumerate(made):
        dl = j * 160
        for e in mark:
            m.add(e, "zoom_fade", "after" if j == 0 and e is mark[0] else "with", delay=dl, dur=420, scale_from=0.5,
                  level="subtle")
        m.add(head, "fade", "with", delay=dl + 80, dur=380, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 160, dur=450)
    first = True
    for j, (mark, head, rule, cards) in enumerate(made):
        for i, (card, mk, txt) in enumerate(cards):
            trig = (m.step if i == 0 and j else "after") if i == 0 and (first or ctx.trigger == "click") else "with"
            dl = 0 if trig != "with" else (i * 110 + (j * 260 if ctx.trigger != "click" else 0))
            first = False
            m.add(card, "float_up", trig, delay=dl, dur=480, offset=0.02, level="subtle")
            m.add(mk, "zoom_fade", "with", delay=dl + 140, dur=320, scale_from=0.4)
            m.add(txt, "fade", "with", delay=dl + 140, dur=360, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ retro: lanes
def _lanes_plan(spec: dict):
    """Lane geometry, or None when a group is empty or over five notes, or the notes do not fit across their lane."""
    groups = _retro_groups(spec)
    if len(groups) < 2 or any(not 1 <= len(g[3]) <= 5 for g in groups):
        return None
    for key, _, _ in _RETRO:
        raw = spec.get(key)
        if isinstance(raw, (list, tuple)) and len(raw) != len([x for x in raw if str(x).strip()]):
            return None
    rows = len(groups)
    room = _floor(spec) - TOP
    gap = 0.16
    most = max(len(g[3]) for g in groups)
    start = {1: 28, 2: 22, 3: 17, 4: 15}.get(most, 14)
    sizes = [s for s in (28, 26, 24, 22, 20, 18, 17, 16, 15, 14, 13, 12) if s <= start]
    for even in (True, False):                          # lanes of one height first; of their own heights if no size gives that
        for pt in sizes:
            k = (pt - 12) / 16
            hd = 0.4 + 0.34 * k
            h_pt = min(28, pt + 3)
            lab_w = max(_one_line(g[1], "headline", h_pt) for g in groups) + 0.1
            tab_w = max(2.3, 0.26 + hd * 1.18 + 0.14 + lab_w + 0.2)
            if tab_w > 3.5:
                continue
            lane_x = L + tab_w + 0.1
            lane_w = R - lane_x
            md = 0.13 + 0.07 * k
            pad_y = 0.17 + 0.13 * k
            hs, deep = [], 0
            for g in groups:
                cell = (lane_w - 0.16) / len(g[3])
                nl = max(_n_lines(t, "body", pt, cell - 0.4 - md - 0.12) for t in g[3])
                deep = max(deep, nl)
                hs.append(max(hd + 0.36, _lh(nl, "body", pt, LS) + 2 * pad_y))
            if deep > (3 if even else 4):
                continue
            if even:
                # two or three lanes stand tall enough to fill the frame
                hs = [max(max(hs), min((room - gap * (rows - 1)) / rows, 1.5 if rows == 2 else 1.3))] * rows
            if sum(hs) + gap * (rows - 1) <= room + 1e-6:
                return {"groups": groups, "rows": rows, "room": room, "gap": gap, "pt": pt, "hd": hd, "h_pt": h_pt,
                        "tab_w": tab_w, "lab_w": lab_w, "lane_x": lane_x, "lane_w": lane_w, "md": md, "pad_y": pad_y, "hs": hs}
    return None


@form("retro", "lanes", fits=lambda s: _lanes_plan(s) is not None)
def retro_lanes(spec: dict, ctx: Ctx):
    """The same groups as lanes stacked down the slide: each has its mark and label on a tab at the left and its notes
    running to the right, side by side. What comes next sits on the lit tab. For a look back with a few short notes a
    group, read row by row."""
    from .signature import feature_panel
    p = _lanes_plan(spec)
    if p is None:
        return hand_back("retro", spec, ctx, "retro 'lanes' holds 1-5 short notes a group, side by side; drawn as columns")
    rec, c, m = _open("retro", spec, ctx, "lanes")
    groups, pt, hd, tab_w, lane_x, lane_w, md = (p[k] for k in ("groups", "pt", "hd", "tab_w", "lane_x", "lane_w", "md"))
    total = sum(p["hs"]) + p["gap"] * (p["rows"] - 1)
    y = TOP + max(0.0, (p["room"] - total) / 2 - 0.1)
    made = []
    for j, (key, label, name, items) in enumerate(groups):
        h = p["hs"][j]
        hot = key == "next"
        tab = feature_panel(c, L, y, tab_w, h, name=f"{name} Tab") if hot else c.panel(L, y, tab_w, h, name=f"{name} Tab")
        mark = _retro_mark(c, key, L + 0.26 + hd / 2, y + h / 2, hd, name=f"{name} Mark", ink=WHITE if hot else None)
        for e in mark:
            e.container = e.container or tab.id
        head = c.text(L + 0.26 + hd * 1.18 + 0.14, y + 0.06, p["lab_w"] + 0.06, h - 0.12, label, name=f"{name} Label", size=p["h_pt"],
                      min_size=p["h_pt"], font_role="headline", color=WHITE if hot else c.s["text"], anchor="ctr", max_lines=1,
                      line_spacing=1.0, autofit=False, balance=False, container=tab.id)
        lane = c.panel(lane_x, y, lane_w, h, name=f"{name} Lane")
        cell = (lane_w - 0.16) / len(items)
        notes = []
        for i, t in enumerate(items):
            x = lane_x + 0.08 + i * cell
            div = _hairline(c, x, y + 0.16, h - 0.32, name=f"{name} Divider {i}", vertical=True, alpha=70,
                            container=lane.id) if i else None
            mk = _item_mark(c, key, x + 0.2 + md / 2, y + h / 2, md, name=f"{name} Note {i + 1} Mark", container=lane.id)
            txt = _cell(c, x + 0.2 + md + 0.12, y + 0.06, cell - 0.4 - md - 0.12, h - 0.12, t, name=f"{name} Note {i + 1}",
                        size=pt, min_size=pt, line_spacing=LS, anchor="ctr", max_lines=4, balance=False, container=lane.id)
            notes.append((div, mk, txt))
        made.append((tab, mark, head, lane, notes))
        y += h + p["gap"]
    for j, (tab, mark, head, lane, notes) in enumerate(made):
        trig = "after" if j == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else j * 320
        m.add(tab, "float_up", trig, delay=dl, dur=500, offset=0.02, level="subtle")
        for e in mark:
            m.add(e, "zoom_fade", "with", delay=dl + 160, dur=380, scale_from=0.5)
        m.add(head, "fade", "with", delay=dl + 200, dur=360, level="subtle")
        m.add(lane, "wipe", "with", direction="left", delay=dl + 140, dur=560, level="subtle")
        for i, (div, mk, txt) in enumerate(notes):
            m.add(div, "fade", "with", delay=dl + 380 + i * 90, dur=300)
            m.add(mk, "zoom_fade", "with", delay=dl + 420 + i * 90, dur=300, scale_from=0.4)
            m.add(txt, "fade", "with", delay=dl + 420 + i * 90, dur=360, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== waterfall
def _decimals(v: float) -> int:
    return 0 if float(v).is_integer() else min(2, len(f"{abs(v):.6f}".rstrip("0").split(".")[1]))


def _bridge(spec: dict):
    """The bridge as numbers: start, deltas, the running totals and how a value is written. None without a start
    value or a delta."""
    st = spec.get("start") if isinstance(spec.get("start"), dict) else {}
    sv = _num(st.get("value"))
    deltas = [{"label": str(d.get("label") or ""), "value": _num(d.get("value")), "bad": bool(d.get("bad"))}
              for d in (spec.get("deltas") or []) if isinstance(d, dict) and _num(d.get("value")) is not None]
    if sv is None or not deltas:
        return None
    end = spec.get("end") if isinstance(spec.get("end"), dict) else {}
    unit = spec.get("unit") if isinstance(spec.get("unit"), dict) else {}
    pre, suf = str(unit.get("prefix") or ""), str(unit.get("suffix") or "").strip()
    word = bool(suf) and suf[0].isalpha() and len(suf) > 2     # "sites", "users": a word, where "M", "k", "%" are marks
    dec = max(_decimals(v) for v in [sv] + [d["value"] for d in deltas])
    run = [sv]
    for d in deltas:
        run.append(round(run[-1] + d["value"], 6))

    def fmt(v: float, signed: bool = False, total: bool = True) -> str:
        """A value as the slide writes it. A unit that is a word stands off the number and is said on the totals
        only (`total`): a step reads "+9", the total it leads to "188 sites"."""
        sign = ("−" if v < 0 else "+" if signed else "")
        return f"{sign}{pre}{abs(v):,.{dec}f}{(' ' + suf if total else '') if word else suf}"
    return {"start": str(st.get("label") or ""), "sv": sv, "deltas": deltas, "end": str(end.get("label") or "Total"),
            "run": run, "fmt": fmt, "lo": min(0.0, *run), "hi": max(0.0, *run)}


def _bar_fill(c, tone: str, bad: bool, rise: bool, angle: float) -> tuple[str, str]:
    """(fill, line) of a floating step: it gathers colour toward the end it moves to. Rises are the lit green (brand
    green on a light slide, where on a dark one brand green sinks below the grey of the falls), falls a quiet grey,
    and Risk Red only marks a step flagged bad. On a dark slide a rise stops short of full strength, so the totals
    stay the brightest columns."""
    col = c.s["risk"] if bad else tone if rise else c.s["text_muted"]
    far, near = ((88 if c.dark and not bad else None), 40) if (rise or bad) else (70, 30)
    stops = [(col, 0, near), (col, 100, far)]
    return fx.linear(stops, angle), _edge(col, 60 if (rise or bad) else 45)


def _total_fill(c) -> str:
    """A total: a solid column lit from its top."""
    return fx.linear([(c.s["accent"], 0, None), (c.s["brand"], 100, None)], 90) if c.dark and c.s["accent"] != c.s["brand"] \
        else fx.shade_fill(c.s["brand"])


_BRIDGE_SIZES = {4: (20, 17, 34), 5: (18, 16, 30), 6: (17, 15, 28), 7: (15, 14, 24), 8: (14, 13, 22)}


def _bridge_plan(b: dict, spec: dict):
    """Column geometry and type sizes for the bridge: one size a role, stepped down until labels and values fit."""
    cols = len(b["deltas"]) + 2
    room = _floor(spec) - TOP
    note_h = 0.0
    if spec.get("note"):
        note_h = min(_h(spec["note"], "body", NOTE_PT, CW), _lh(2, "body", NOTE_PT)) + 0.14
    ph = room - note_h
    padx = 0.4
    cw = (CW - 2 * padx) / cols
    bw, tbw = min(1.45, cw * 0.54), min(1.7, cw * 0.66)
    v0, l0, t0 = _BRIDGE_SIZES[min(8, max(4, cols))]
    fmt, run = b["fmt"], b["run"]
    vals = [fmt(d["value"], True, False) for d in b["deltas"]]
    v_pt = min(_fit_one(v, "body_semibold", cw - 0.4, v0, 11) for v in vals)
    t_pt = min(_fit_one(fmt(v), "headline", cw - 0.14, t0, 14) for v in (run[0], run[-1]))
    labels = [b["start"]] + [d["label"] for d in b["deltas"]] + [b["end"]]
    lw = cw - 0.16
    l_pt, lab_n = l0, 1
    for l_pt in [s for s in (17, 16, 15, 14, 13, 12, 11.5, 11) if s <= l0]:
        lab_n = max(_n_lines(t, "body_semibold", l_pt, lw) for t in labels)
        if lab_n <= (2 if l_pt > 13 else 3) and not any(
                textfit.measure(plain(t), "body_semibold", l_pt, lw * 72).broken_word for t in labels):
            break
    lab_h = _lh(lab_n, "body_semibold", l_pt, 1.1)
    head = max(_lh(1, "headline", t_pt, 1.0), _lh(1, "body_semibold", v_pt, 1.0)) + 0.12
    return {"cols": cols, "room": room, "ph": ph, "note_h": note_h, "padx": padx, "cw": cw, "bw": bw, "tbw": tbw, "v_pt": v_pt,
            "t_pt": t_pt, "l_pt": l_pt, "lab_n": lab_n, "lab_h": lab_h, "head": head, "labels": labels,
            "ok": lab_n <= 3 and ph - 0.36 - head - 0.14 - lab_h - 0.24 >= 1.3}


def _flag(c, cx: float, cy: float, d: float, *, name: str, container: int | None):
    """The mark beside a step flagged bad: an open Ring in Risk Red (shape as well as colour)."""
    el = c.ring(cx, cy, d, name=name, color=c.s["risk"], thickness=0.2, role="diagram")[0]
    el.container = container
    return el


@kind("waterfall", group="data",
      purpose="Walk from one total to another through the steps that moved it: what added, what took away, where it landed.",
      use_when="A cost, revenue, headcount or site-count bridge in a review or a business case. A start value and 2-6 "
               "signed steps; the end total is worked out.",
      required=["headline", "start", "deltas"], optional=["end", "unit", "note", "kicker", "source"],
      limits={"deltas": [2, 6], "label_words": 4, "note_words": 16},
      motion="The start column rises from the baseline; each step then draws from where the last one ended, its value "
             "landing above it; the end total rises last and keeps a soft halo.",
      original="bridge", signature={"start", "deltas"}, aliases=("bridge_chart", "value_bridge"))
def waterfall(spec: dict, ctx: Ctx):
    """Floating columns on one plate, from the start total to the end total: each step begins where the last one
    ended, joined to it by a hairline, with its signed value above it. Rises are brand green, falls a quiet grey, and
    a step flagged `bad` is Risk Red with an open Ring beside its value. For the bridge slide of a review or a
    business case."""
    rec, c, m = _open("waterfall", spec, ctx)
    b = _bridge(spec)
    if b is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: waterfall needs `start.value` and at least one delta with a number")
        source_line(rec, spec.get("source"))
        return rec
    b["deltas"] = clamp_items(b["deltas"], 2, 6, ctx, "waterfall.deltas")
    b["run"] = b["run"][:len(b["deltas"]) + 1]
    b["lo"], b["hi"] = min(0.0, *b["run"]), max(0.0, *b["run"])
    p = _bridge_plan(b, spec)
    fmt, run, cols, cw = b["fmt"], b["run"], p["cols"], p["cw"]
    py = TOP
    plate = c.panel(L, py, CW, p["ph"], name="Bridge Plate")
    on = {"container": plate.id}
    x0 = L + p["padx"]
    y_top = py + 0.36 + p["head"]
    y_base = py + p["ph"] - 0.24 - p["lab_h"] - 0.14
    span = (b["hi"] - b["lo"]) or 1.0

    def yv(v: float) -> float:
        return y_base - (v - b["lo"]) / span * (y_base - y_top)
    lit = _lit(c)
    base = _hairline(c, x0, yv(0), CW - 2 * p["padx"], name="Bridge Baseline", alpha=75, container=plate.id)
    steps = []
    for j in range(cols):
        cx = x0 + cw * (j + 0.5)
        total = j in (0, cols - 1)
        if total:
            v = run[0] if j == 0 else run[-1]
            w, top, h = p["tbw"], min(yv(v), yv(0)), max(0.05, abs(yv(v) - yv(0)))
            bar = c.shape("roundRect", cx - w / 2, top, w, h, name="Start Column" if j == 0 else "End Column", role="diagram",
                          overlap_ok=True, adj=_round(w, h), fill_raw=_total_fill(c), line_raw=fx.rim_line(c.dark, 0.75),
                          effects_raw=fx.effects(fx.glow(lit, 9, 30)) if (c.dark and j) else
                          fx.effects(fx.shadow("sm", "000000" if c.dark else c.s["text"])),
                          descr=f"{plain(p['labels'][j])}: {fmt(v)}", **on)
            up = 0.19 if j else 0.07                   # the end value stands clear of the halo round its column
            val = _cell(c, cx - cw / 2 + 0.05, top - up - p["head"], cw - 0.1, p["head"], fmt(v),
                        name="Start Value" if j == 0 else "End Value", size=p["t_pt"], min_size=14, font_role="headline",
                        color=c.accent_text if j else c.s["text"], align="ctr", anchor="b", max_lines=1, line_spacing=1.0,
                        autofit=False, balance=False, **on)
            flag = None
        else:
            d = b["deltas"][j - 1]
            a, z = run[j - 1], run[j]
            rise = z >= a
            w, top, h = p["bw"], min(yv(a), yv(z)), max(0.05, abs(yv(a) - yv(z)))
            fill, line = _bar_fill(c, lit, d["bad"], rise, 270 if rise else 90)
            bar = c.shape("roundRect", cx - w / 2, top, w, h, name=f"Step {j} Column", role="diagram", overlap_ok=True,
                          adj=_round(w, h), fill_raw=fill, line_raw=line, effects_raw="",
                          descr=f"{plain(d['label'])}: {fmt(d['value'], True)}", **on)
            txt = fmt(d["value"], True, False)
            tw_ = _one_line(txt, "body_semibold", p["v_pt"]) + 0.1
            fd = 0.15 if d["bad"] else 0.0
            vx = cx - (tw_ + (fd + 0.07 if fd else 0.0)) / 2
            vh = _lh(1, "body_semibold", p["v_pt"], 1.0) + 0.04
            flag = _flag(c, vx + fd / 2, top - 0.07 - vh / 2 + 0.01, fd, name=f"Step {j} Flag", container=plate.id) if fd else None
            val = _cell(c, vx + (fd + 0.07 if fd else 0.0), top - 0.07 - vh, tw_, vh, txt, name=f"Step {j} Value",
                        size=p["v_pt"], min_size=11, font_role="body_semibold", align="ctr", anchor="b", max_lines=1,
                        line_spacing=1.0, autofit=False, balance=False, **on)
        lab = _cell(c, cx - cw / 2 + 0.08, y_base + 0.14, cw - 0.16, p["lab_h"] + 0.04, p["labels"][j], name=f"Column {j + 1} Label",
                    size=p["l_pt"], min_size=10.5, font_role="body_semibold", color=c.s["text"] if total else c.s["text_secondary"],
                    align="ctr", line_spacing=1.1, max_lines=3, balance=False, **on)
        steps.append({"cx": cx, "w": w, "bar": bar, "val": val, "lab": lab, "flag": flag, "total": total,
                      "rise": total or run[j] >= run[j - 1]})
    links = []
    for j in range(cols - 1):
        a, z = steps[j], steps[j + 1]
        yy = yv(run[min(j, len(run) - 1)])
        path = living.Path.line((a["cx"] + a["w"] / 2 + 0.03, yy), (z["cx"] - z["w"] / 2 - 0.03, yy))
        el = living.link(c, path, name=f"Bridge Link {j + 1}", color=c.s["text_muted"], width=1.0, lit=False, dash="sysDash",
                         alpha=85)
        el.container = plate.id
        links.append(el)
    note = c.text(L, py + p["ph"] + 0.14, CW, p["note_h"] - 0.1, spec["note"], name="Bridge Note", size=NOTE_PT, min_size=12,
                  color=c.s["text_secondary"], max_lines=2) if spec.get("note") else None
    m.add(plate, "float_up", "after", dur=560, offset=0.02, level="subtle")
    m.add(base, "wipe", "with", direction="left", delay=200, dur=600)
    for j, s in enumerate(steps):
        m.add(s["lab"], "fade", "with", delay=260 + j * 70, dur=360, level="subtle")
    for j, s in enumerate(steps):
        last = j == cols - 1
        trig = "after" if j == 0 else (m.step if ctx.trigger == "click" else "after")
        if j:
            m.add(links[j - 1], "wipe", trig, direction="left", dur=220)
        m.add(s["bar"], "wipe", "with" if j else trig, direction="bottom" if s["rise"] else "top", delay=160 if j else 0,
              dur=620 if s["total"] else 460, level="subtle")
        m.add(s["flag"], "zoom_fade", "with", delay=420, dur=300, scale_from=0.4)
        m.add(s["val"], "zoom_fade" if last else "fade", "with", delay=420, dur=420, scale_from=0.85, level="subtle")
        if last:
            living.halo(c, m, s["bar"], prst="roundRect", adj=_round(s["bar"].w + 0.14, s["bar"].h + 0.14, 0.09), pad=0.07,
                        delay=900)
    m.add(note, "fade", "after", dur=400)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ waterfall: ledger
_LEDGER_SIZES = {4: (19, 22, 0.92), 5: (18, 20, 0.8), 6: (16, 18, 0.68), 7: (15, 17, 0.6), 8: (14, 16, 0.52)}


def _ledger_plan(spec: dict):
    """Row geometry for the bridge lying down, or None when its labels or figures do not fit a row."""
    b = _bridge(spec)
    if b is None or not 2 <= len(b["deltas"]) <= 6 or len(b["deltas"]) != len(spec.get("deltas") or []):
        return None
    if not b["start"] or any(not d["label"] for d in b["deltas"]):
        return None
    k = len(b["deltas"]) + 2
    room = _floor(spec) - TOP
    note_h = 0.0
    if spec.get("note"):
        if _n_lines(spec["note"], "body", NOTE_PT, CW) > 1:
            return None
        note_h = _lh(1, "body", NOTE_PT) + 0.16
    avail = room - note_h
    l0, t0, cap = _LEDGER_SIZES[k]
    rh = cap
    while rh > 0.36 and (k - 1) * rh + 0.2 + 0.12 + max(0.74, 1.3 * rh) > avail:
        rh -= 0.01
    end_h = max(0.74, 1.3 * rh)
    if (k - 1) * rh + 0.32 + end_h > avail + 1e-6:
        return None
    fmt, run = b["fmt"], b["run"]
    padx = 0.34
    labels = [b["start"]] + [d["label"] for d in b["deltas"]]
    for l_pt, t_pt in ((l0, t0), (l0 - 1, t0 - 1), (l0 - 2, t0 - 2)):
        if l_pt < 12:
            break
        e_pt = round(t_pt * 1.5)
        lw = min(4.0, max(2.2, max(max(_one_line(t, "body_semibold", l_pt) for t in labels),
                                   _one_line(b["end"], "body_semibold", l_pt + 2)) + 0.14))
        if any(_n_lines(t, "body_semibold", l_pt, lw) > 1 for t in labels) or _n_lines(b["end"], "body_semibold", l_pt + 2, lw) > 1:
            continue
        tw_ = max(_one_line(fmt(run[0]), "body_semibold", t_pt), _one_line(fmt(run[-1]), "headline", e_pt),
                  max(_one_line(fmt(v, total=False), "body_semibold", t_pt) for v in run)) + 0.12
        fd = 0.17 if any(d["bad"] for d in b["deltas"]) else 0.0
        dw = max(_one_line(fmt(d["value"], True, False), "body", t_pt - 1) for d in b["deltas"]) + 0.12 + (fd + 0.08 if fd else 0.0)
        bx0 = L + padx + lw + 0.3
        bx1 = R - padx - tw_ - 0.34 - dw - 0.3
        if bx1 - bx0 < 3.2 or _lh(1, "body_semibold", l_pt) > rh - 0.1 or _lh(1, "headline", e_pt, 1.0) > end_h - 0.14:
            continue
        return {"b": b, "k": k, "room": room, "note_h": note_h, "rh": rh, "end_h": end_h, "padx": padx, "l_pt": l_pt,
                "t_pt": t_pt, "e_pt": e_pt, "lw": lw, "tw": tw_, "dw": dw, "fd": fd, "bx0": bx0, "bx1": bx1}
    return None


@form("waterfall", "ledger", fits=lambda s: _ledger_plan(s) is not None)
def waterfall_ledger(spec: dict, ctx: Ctx):
    """The bridge lying down, read like a ledger: a row per step, each a bar that steps right or left along one shared
    scale from where the row above ended, the signed change and the running total at the right. The end total stands
    on a lit band under the sheet. For bridges whose steps have names worth reading in full."""
    from .signature import feature_panel
    p = _ledger_plan(spec)
    if p is None:
        return hand_back("waterfall", spec, ctx, "waterfall 'ledger' holds 2-6 named steps with one-line labels and a "
                         "one-line note; drawn as the bridge")
    rec, c, m = _open("waterfall", spec, ctx, "ledger")
    b, k, rh, end_h, padx = (p[x] for x in ("b", "k", "rh", "end_h", "padx"))
    fmt, run = b["fmt"], b["run"]
    sheet_h = (k - 1) * rh + 0.2
    total = sheet_h + 0.12 + end_h + p["note_h"]
    y0 = TOP + max(0.0, (p["room"] - total) / 2 - 0.08)
    sheet = c.panel(L, y0, CW, sheet_h, name="Ledger Sheet")
    band = feature_panel(c, L, y0 + sheet_h + 0.12, CW, end_h, name="Ledger Total Band")
    span = (b["hi"] - b["lo"]) or 1.0

    def xv(v: float) -> float:
        return p["bx0"] + (v - b["lo"]) / span * (p["bx1"] - p["bx0"])
    bh = max(0.14, min(0.3, rh * 0.36))
    rx = R - padx
    lit = _lit(c)
    rows = []
    for i in range(k):
        last = i == k - 1
        host = band if last else sheet
        on = {"container": host.id}
        y = (y0 + sheet_h + 0.12) if last else (y0 + 0.1 + i * rh)
        hh = end_h if last else rh
        cy = y + hh / 2
        ink = WHITE if last else c.s["text"]
        rule = _hairline(c, L + padx, y, CW - 2 * padx, name=f"Row {i + 1} Rule", container=sheet.id) if 0 < i < k - 1 else None
        text = b["end"] if last else b["start"] if i == 0 else b["deltas"][i - 1]["label"]
        l_pt = p["l_pt"] + (2 if last else 0)
        lab = _cell(c, L + padx, y + 0.04, p["lw"], hh - 0.08, text, name=f"Row {i + 1} Label", size=l_pt, min_size=12,
                    font_role="body_semibold" if (last or i == 0) else "body", color=ink, anchor="ctr", max_lines=1,
                    autofit=False, balance=False, **on)
        flag = chg = None
        if last or i == 0:
            v = run[-1] if last else run[0]
            xa, xz = sorted((xv(0), xv(v)))
            w = max(0.06, xz - xa)
            hb = bh * (1.25 if last else 1.0)
            if last:
                col = c.s["accent"] if c.dark else WHITE
                bar = c.shape("roundRect", xa, cy - hb / 2, w, hb, name="End Bar", role="diagram", overlap_ok=True,
                              adj=_round(w, hb, 0.04), fill_raw=fx.linear([(col, 0, 72), (col, 100, None)], 0), line_raw=NOLINE,
                              effects_raw=fx.effects(fx.glow(col, 6, 30)) if c.dark else "", descr=f"{plain(text)}: {fmt(v)}", **on)
            else:
                bar = c.shape("roundRect", xa, cy - hb / 2, w, hb, name="Start Bar", role="diagram", overlap_ok=True,
                              adj=_round(w, hb, 0.04), fill_raw=_total_fill(c) if not c.dark else fx.shade_fill(c.s["brand"]),
                              line_raw=NOLINE, effects_raw="", descr=f"{plain(text)}: {fmt(v)}", **on)
            rise = True
        else:
            d = b["deltas"][i - 1]
            a, z = run[i - 1], run[i]
            rise = z >= a
            xa, xz = sorted((xv(a), xv(z)))
            w = max(0.06, xz - xa)
            fill, line = _bar_fill(c, lit, d["bad"], rise, 0)
            bar = c.shape("homePlate", xa, cy - bh / 2, w, bh, name=f"Row {i + 1} Bar", role="diagram", overlap_ok=True,
                          rot=0 if rise else 180, adj={"adj": 50000}, fill_raw=fill, line_raw=line, effects_raw="",
                          descr=f"{plain(text)}: {fmt(d['value'], True)}", **on)
            txt = fmt(d["value"], True, False)
            dx1 = rx - p["tw"] - 0.34
            tw_ = _one_line(txt, "body", p["t_pt"] - 1) + 0.1
            chg = _cell(c, dx1 - tw_, y + 0.04, tw_, hh - 0.08, txt, name=f"Row {i + 1} Change", size=p["t_pt"] - 1, min_size=11,
                        color=c.s["text_secondary"], align="r", anchor="ctr", max_lines=1, autofit=False, balance=False, **on)
            if d["bad"]:
                flag = _flag(c, dx1 - tw_ - 0.08 - p["fd"] / 2, cy, p["fd"], name=f"Row {i + 1} Flag", container=sheet.id)
        tot = _cell(c, rx - p["tw"], y + 0.04, p["tw"], hh - 0.08, fmt(run[-1] if last else run[i], total=last or i == 0),
                    name=f"Row {i + 1} Total",
                    size=p["e_pt"] if last else p["t_pt"], min_size=12, font_role="headline" if last else "body_semibold",
                    color=ink, align="r", anchor="ctr", max_lines=1, line_spacing=1.0, autofit=False, balance=False, **on)
        rows.append({"rule": rule, "lab": lab, "bar": bar, "chg": chg, "flag": flag, "tot": tot, "cy": cy, "rise": rise,
                     "hb": bh * (1.25 if last else 1.0)})
    drops = []
    for i in range(k - 1):
        a, z = rows[i], rows[i + 1]
        x = xv(run[i])
        path = living.Path.line((x, a["cy"] + a["hb"] / 2 + 0.03), (x, z["cy"] - z["hb"] / 2 - 0.03))
        drops.append(living.link(c, path, name=f"Ledger Step {i + 1}", color=c.s["text_muted"], width=1.0, lit=False,
                                 dash="sysDash", alpha=85))
    note = c.text(L, y0 + sheet_h + 0.12 + end_h + 0.14, CW, p["note_h"] - 0.1, spec["note"], name="Ledger Note", size=NOTE_PT,
                  min_size=12, color=c.s["text_secondary"], max_lines=1) if spec.get("note") else None
    m.add(sheet, "float_up", "after", dur=540, offset=0.02, level="subtle")
    for i, r in enumerate(rows[:-1]):
        m.add(r["rule"], "wipe", "with", direction="left", delay=120 + i * 60, dur=420)
        m.add(r["lab"], "fade", "with", delay=160 + i * 70, dur=360, level="subtle")
    for i, r in enumerate(rows):
        last = i == k - 1
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "after")
        if last:
            m.add(band, "zoom_fade", trig, dur=560, scale_from=0.97, level="subtle")
            m.add(r["lab"], "fade", "with", delay=160, dur=360, level="subtle")
            m.add(drops[i - 1], "wipe", "with", direction="top", delay=120, dur=220)
            m.add(r["bar"], "wipe", "with", direction="left", delay=260, dur=620, level="subtle")
            m.add(r["tot"], "zoom_fade", "with", delay=420, dur=460, scale_from=0.85, level="subtle")
            continue
        if i:
            m.add(drops[i - 1], "wipe", trig, direction="top", dur=200)
        m.add(r["bar"], "wipe", "with" if i else trig, direction="left" if r["rise"] else "right", delay=140 if i else 0,
              dur=520, level="subtle")
        m.add(r["flag"], "zoom_fade", "with", delay=360, dur=300, scale_from=0.4)
        m.add(r["chg"], "fade", "with", delay=360, dur=360, level="subtle")
        m.add(r["tot"], "fade", "with", delay=420, dur=360, level="subtle")
    m.add(note, "fade", "after", dur=400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== heatmap
STEPS = 5
_CELL_ALPHA = ((7, 3), (33, 25), (56, 47), (79, 70), (None, 90))      # (top, foot) opacity of each step's cell
_DOT_SIZE = (0.24, 0.44, 0.63, 0.82, 1.0)                              # each step's disc as a share of the largest
DOT_SHARE = 0.84                                                       # the largest disc as a share of its lattice cell


def _heat(spec: dict):
    across = [str(a) for a in (spec.get("across") or [])]
    rows = []
    for r in spec.get("down") or []:
        if not isinstance(r, dict):
            continue
        vals = [(_num(v) if not isinstance(v, bool) else None) for v in (r.get("values") or [])]
        vals = [0 if v is None else int(max(0, min(STEPS - 1, round(v)))) for v in vals][:len(across)]
        rows.append({"label": str(r.get("label") or ""), "values": vals + [0] * (len(across) - len(vals))})
    scale = [str(s) for s in (spec.get("scale") or []) if str(s).strip()][:STEPS]
    return {"across": across, "rows": rows, "scale": scale if len(scale) >= 2 else []}


def _legend_items(scale: list[str]) -> list[tuple]:
    """What the legend shows, as (step or None, word or None): five labelled steps; two words either side of the five
    steps; three or four words on the steps they name; with no words, the steps numbered as the data numbers them."""
    k = len(scale)
    if k == 2:
        return [(None, scale[0])] + [(s, None) for s in range(STEPS)] + [(None, scale[1])]
    if k >= 3:
        return [(round(i * (STEPS - 1) / (k - 1)), w) for i, w in enumerate(scale)]
    return [(s, str(s)) for s in range(STEPS)]


def _legend_w(items: list[tuple], pt: float, sw: float) -> float:
    w = 0.0
    for i, (step, word) in enumerate(items):
        nxt = items[i + 1] if i + 1 < len(items) else None
        w += sw if step is not None else 0.0
        w += (0.08 if step is not None else 0.0) + _one_line(word, "body", pt) + 0.06 if word is not None else 0.0
        if nxt is not None:
            w += 0.06 if (word is None and nxt[1] is None) else 0.12 if (word is None or step is None) else 0.3
    return w


def _heat_plan(spec: dict, dots: bool = False, h: dict | None = None):
    """Plate geometry shared by the grid and the dots: label column, column pitch, row pitch, type sizes and where the
    legend and note go. The last step is returned even when it is tight (`ok` false) for the kind's own layout."""
    h = _heat(spec) if h is None else h
    across, rows = h["across"], h["rows"]
    n_c, n_r = len(across), len(rows)
    if not n_c or not n_r:
        return None
    room = _floor(spec) - TOP
    pad, vpad = 0.3, 0.24
    inner = CW - 2 * pad
    items = _legend_items(h["scale"])
    lg_pt, sw = 11.5, (0.3 if dots else 0.24)
    lg_w = _legend_w(items, lg_pt, sw)
    note = str(spec.get("note") or "")
    beside = bool(note) and _one_line(note, "body", lg_pt) <= inner - lg_w - 0.5      # the note shares the legend's line
    under = _lh(min(2, _n_lines(note, "body", NOTE_PT, CW)), "body", NOTE_PT) + 0.14 if note and not beside else 0.0
    plan = None
    for r_pt, c_pt in ((18, 15), (17, 14.5), (16, 14), (15, 13.5), (14, 13), (13, 12), (12, 11.5), (12, 11)):
        lw = min(3.7, max(1.5, max(_one_line(r["label"], "body_semibold", r_pt) for r in rows) + 0.3))
        row_n = max(_n_lines(r["label"], "body_semibold", r_pt, lw - 0.2) for r in rows)
        px = (inner - lw) / n_c
        col_n = max(_n_lines(a, "body_semibold", c_pt, px - 0.14) for a in across)
        broken = any(textfit.measure(plain(a), "body_semibold", c_pt, (px - 0.14) * 72).broken_word for a in across)
        ch = _lh(col_n, "body_semibold", c_pt, 1.05)
        fixed = vpad + ch + 0.14 + 0.2 + 0.3 + vpad - 0.04          # column labels, the gap to the legend, the legend
        py = min((1.25 if n_r <= 2 else 1.05 if n_r == 3 else 0.92), (room - under - fixed) / n_r)
        ok = (col_n <= 2 and row_n <= 2 and not broken and py >= max(0.4 if dots else 0.34, _lh(row_n, "body_semibold", r_pt, 1.1) + 0.08)
              and (py >= 0.62 or r_pt <= 15) and (py >= 0.48 or r_pt <= 13))
        plan = {"h": h, "n_c": n_c, "n_r": n_r, "room": room, "pad": pad, "vpad": vpad, "lw": lw, "px": px, "py": py, "ch": ch,
                "r_pt": r_pt, "c_pt": c_pt, "items": items, "lg_pt": lg_pt, "sw": sw, "lg_w": lg_w, "note": note,
                "beside": beside, "under": under, "ph": fixed + n_r * py, "ok": ok}
        if ok:
            break
    return plan


def _cell_fill(c, step: int) -> tuple[str, str]:
    """A cell's (fill, line): the lit colour at one of five opacities, a touch deeper at its foot (never flat). More
    opacity means more of the colour over a dark slide, a white one and a green one alike."""
    lit = _lit(c)
    top, foot = _CELL_ALPHA[step]
    return fx.linear([(lit, 0, top), (lit, 100, foot)], 90), _edge(lit, 30 if step == 0 else 45, 0.5)


def _heat_frame(c, p: dict, spec: dict):
    """The plate, the row and column labels and the origin of the cells: shared by the grid and the dots."""
    h = p["h"]
    total = p["ph"] + p["under"]
    y0 = TOP + max(0.0, (p["room"] - total) / 2 - 0.08)
    plate = c.panel(L, y0, CW, p["ph"], name="Heatmap Plate")
    on = {"container": plate.id}
    gx = L + p["pad"] + p["lw"]
    gy = y0 + p["vpad"] + p["ch"] + 0.14
    heads = [_cell(c, gx + j * p["px"] + 0.07, y0 + p["vpad"] - 0.02, p["px"] - 0.14, p["ch"] + 0.04, a, name=f"Column {j + 1} Label",
                   size=p["c_pt"], min_size=10.5, font_role="body_semibold", color=c.s["text_secondary"], align="ctr", anchor="b",
                   line_spacing=1.05, max_lines=2, balance=False, **on) for j, a in enumerate(h["across"])]
    labels = [_cell(c, L + p["pad"], gy + i * p["py"] + 0.03, p["lw"] - 0.2, p["py"] - 0.06, r["label"], name=f"Row {i + 1} Label",
                    size=p["r_pt"], min_size=10.5, font_role="body_semibold", anchor="ctr", line_spacing=1.1, max_lines=2,
                    balance=False, **on) for i, r in enumerate(h["rows"])]
    return plate, on, gx, gy, heads, labels, y0


def _heat_legend(c, p: dict, plate, y: float, swatch) -> list:
    """The legend along the plate's foot, and the note beside it or under the plate. `swatch(step, x, cy, size, name)`
    draws one step's mark."""
    out, x = [], L + p["pad"]
    cy = y + 0.15
    items, pt, sw = p["items"], p["lg_pt"], p["sw"]
    for i, (step, word) in enumerate(items):
        nxt = items[i + 1] if i + 1 < len(items) else None
        if step is not None:
            out.append(swatch(step, x, cy, sw, f"Legend Step {step}"))
            x += sw
        if word is not None:
            x += 0.08 if step is not None else 0.0
            tw_ = _one_line(word, "body", pt) + 0.06
            out.append(c.text(x, cy - 0.13, tw_, 0.26, word, name=f"Legend Label {i + 1}", size=pt, min_size=10.5,
                              color=c.s["text_secondary"], anchor="ctr", max_lines=1, autofit=False, balance=False,
                              container=plate.id))
            x += tw_
        if nxt is not None:
            x += 0.06 if (word is None and nxt[1] is None) else 0.12 if (word is None or step is None) else 0.3
    if p["note"] and p["beside"]:
        nw = _one_line(p["note"], "body", pt) + 0.1
        out.append(c.text(R - p["pad"] - nw, cy - 0.13, nw, 0.26, p["note"], name="Heatmap Note", size=pt, min_size=10.5,
                          color=c.s["text_secondary"], align="r", anchor="ctr", max_lines=1, autofit=False, balance=False,
                          container=plate.id))
    elif p["note"]:
        out.append(c.text(L, plate.y + plate.h + 0.14, CW, p["under"] - 0.1, p["note"], name="Heatmap Note", size=NOTE_PT, min_size=12,
                          color=c.s["text_secondary"], max_lines=2))
    return out


def _scale_word(h: dict, step: int) -> str:
    sc = h["scale"]
    return sc[round(step * (len(sc) - 1) / (STEPS - 1))] if sc else f"{step} of {STEPS - 1}"


@kind("heatmap", group="data",
      purpose="Show how much of something there is across two dimensions at once, so the pattern reads before any cell does.",
      use_when="Coverage, readiness, adoption or risk by site and by control, by team and by quarter. 2-7 rows by 3-8 "
               "columns, each cell a level from 0 to 4.",
      required=["headline", "across", "down"], optional=["scale", "note", "kicker", "source"],
      limits={"across": [3, 8], "down": [2, 7], "values": [0, 4], "scale": [2, 5], "label_words": 3, "note_words": 14},
      motion="Column labels fade in; the rows then fill one after another, each cell arriving left to right; the legend "
             "follows.",
      original="grid", signature={"across", "down"}, aliases=("heat_grid",))
def heatmap(spec: dict, ctx: Ctx):
    """Rows by columns of cells on one plate, each cell one of five steps of the brand colour from a faint outline to
    full strength, with the row labels at the left, the column labels above and a legend at the foot. For coverage or
    readiness across sites and controls, where the pattern matters more than any one cell."""
    rec, c, m = _open("heatmap", spec, ctx)
    h = _heat(spec)
    h["across"] = clamp_items(h["across"], 3, 8, ctx, "heatmap.across")
    h["rows"] = clamp_items(h["rows"], 2, 7, ctx, "heatmap.down")
    for r in h["rows"]:
        r["values"] = r["values"][:len(h["across"])]
    p = _heat_plan(spec, False, h)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    plate, on, gx, gy, heads, labels, y0 = _heat_frame(c, p, spec)
    px, py, g = p["px"], p["py"], 0.07

    def swatch(step, x, cy, size, name):
        fill, line = _cell_fill(c, step)
        return c.shape("roundRect", x, cy - size / 2, size, size, name=name, role="decor", overlap_ok=True,
                       adj=_round(size, size, 0.04), fill_raw=fill, line_raw=line, effects_raw="", **on)
    cells = []
    for i, r in enumerate(h["rows"]):
        row = []
        for j, v in enumerate(r["values"]):
            fill, line = _cell_fill(c, v)
            w, hh = px - g, py - g
            row.append(c.shape("roundRect", gx + j * px + g / 2, gy + i * py + g / 2, w, hh, name=f"Row {i + 1} Cell {j + 1}",
                               role="diagram", overlap_ok=True, adj=_round(w, hh, 0.06), fill_raw=fill, line_raw=line,
                               effects_raw="", descr=f"{plain(r['label'])}, {plain(h['across'][j])}: {_scale_word(h, v)}", **on))
        cells.append(row)
    legend = _heat_legend(c, p, plate, gy + p["n_r"] * py + 0.2, swatch)
    m.add(plate, "float_up", "after", dur=540, offset=0.02, level="subtle")
    m.stagger(heads, "fade", first="with", gap=50, dur=340)
    for i, row in enumerate(cells):
        dl = i * 130
        m.add(labels[i], "fade", "after" if i == 0 else "with", delay=dl, dur=360, level="subtle")
        for j, e in enumerate(row):
            m.add(e, "zoom_fade", "with", delay=dl + 80 + j * 45, dur=380, scale_from=0.6, level="subtle")
    m.stagger(legend, "fade", first="after", gap=40, dur=300)
    source_line(rec, spec.get("source"))
    return rec


def _dots_plan(spec: dict):
    h = _heat(spec)
    raw = spec.get("down") or []
    if not (3 <= len(h["across"]) <= 8 and 2 <= len(h["rows"]) <= 7) or len(h["rows"]) != len(raw):
        return None
    if any(not isinstance(r, dict) or len(r.get("values") or []) != len(h["across"]) for r in raw):
        return None
    p = _heat_plan(spec, True, h)
    if p is None or not p["ok"] or min(p["px"], p["py"]) * DOT_SHARE < 0.42:
        return None                                   # five sizes need a largest disc you can tell from the next
    return p


_DOT_LIGHT = {1: (30, 70), 2: (52, 48), 3: (76, 24), 4: (100, 0)}     # (lumMod, lumOff) of the brand green, step 1-4
_DOT_DARK = {1: 42, 2: 58, 3: 77, 4: 96}                               # lumMod of the lit colour on a dark plate


@form("heatmap", "dots", fits=lambda s: _dots_plan(s) is not None)
def heatmap_dots(spec: dict, ctx: Ctx):
    """The same rows and columns as discs on a light lattice: five sizes, bigger and deeper green meaning more, and an
    open Ring where there is none. Calmer than tinted cells, and the sizes read without colour. For a pattern shown to
    a room that should not be shouted at."""
    p = _dots_plan(spec)
    if p is None:
        return hand_back("heatmap", spec, ctx, "heatmap 'dots' needs a full row of values for each of 2-7 rows and room "
                         "for five sizes of disc; drawn as the grid")
    rec, c, m = _open("heatmap", spec, ctx, "dots")
    h = p["h"]
    plate, on, gx, gy, heads, labels, y0 = _heat_frame(c, p, spec)
    px, py = p["px"], p["py"]
    dmax = min(0.9, min(px, py) * DOT_SHARE)
    ink, muted = c.s["brand"], c.s["text_muted"]

    def mark(step, cx, cy, size, name, role="diagram", descr=""):
        # two channels, as the 2.0 review asked: size, and a depth of green that deepens with the step (five sizes
        # alone were hard to tell apart across a room); every disc opaque, so the lattice never shows through one
        d = max(0.09, size * _DOT_SIZE[step])
        if step == 0:
            el = c.ring(cx, cy, d, name=name, color=muted, thickness=0.2, role=role)[0]
        else:
            if c.dark:
                # on a dark plate the brand green sinks: the lit colour, dimmer for the lower steps
                col, mod = c.s["accent"], _DOT_DARK[step]
                top, foot = fx.tint(col, mod), fx.tint(col, round(mod * 0.69))
            else:
                # on paper the brand green, paler for the lower steps (lifted toward white, never transparent)
                col, (mod, off) = ink, _DOT_LIGHT[step]
                top, foot = fx.tint(col, mod, off), fx.tint(col, min(100, mod + 6), max(0, off - 8))
            el = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role=role, overlap_ok=True, descr=descr,
                         fill_raw=(f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{top}</a:gs>'
                                   f'<a:gs pos="100000">{foot}</a:gs></a:gsLst>'
                                   f'<a:lin ang="{60 * 60000}" scaled="0"/></a:gradFill>'),
                         line_raw=_edge(col, 60, 0.75) if step <= 2 else NOLINE,
                         effects_raw="" if (c.dark or d < 0.3) else None)
        el.container = plate.id
        return el
    xs = [gx + (j + 0.5) * px for j in range(p["n_c"])]
    ys = [gy + (i + 0.5) * py for i in range(p["n_r"])]
    lines = []
    for i, y in enumerate(ys):
        lines.append(("left", c.shape("rect", xs[0], y - 0.006, xs[-1] - xs[0], 0.012, name=f"Lattice Row {i + 1}", role="decor",
                                      overlap_ok=True, line_raw=NOLINE,
                                      fill_raw=fx.linear([(muted, 0, 26), (muted, 50, 46), (muted, 100, 26)], 0), **on)))
    for j, x in enumerate(xs):
        lines.append(("top", c.shape("rect", x - 0.006, ys[0], 0.012, ys[-1] - ys[0], name=f"Lattice Column {j + 1}",
                                     role="decor", overlap_ok=True, line_raw=NOLINE,
                                     fill_raw=fx.linear([(muted, 0, 26), (muted, 50, 46), (muted, 100, 26)], 90), **on)))
    discs = []
    for i, r in enumerate(h["rows"]):
        discs.append([mark(v, xs[j], ys[i], dmax, f"Row {i + 1} Disc {j + 1}",
                           descr=f"{plain(r['label'])}, {plain(h['across'][j])}: {_scale_word(h, v)}")
                      for j, v in enumerate(r["values"])])
    legend = _heat_legend(c, p, plate, gy + p["n_r"] * py + 0.2,
                          lambda step, x, cy, size, name: mark(step, x + size / 2, cy, size, name, role="decor"))
    m.add(plate, "float_up", "after", dur=540, offset=0.02, level="subtle")
    m.stagger(heads, "fade", first="with", gap=50, dur=340)
    for n_, (side, e) in enumerate(lines):
        m.add(e, "wipe", "with", direction=side, delay=200 + n_ * 40, dur=520)
    for i, row in enumerate(discs):
        dl = i * 130
        m.add(labels[i], "fade", "after" if i == 0 else "with", delay=dl, dur=360, level="subtle")
        for j, e in enumerate(row):
            m.add(e, "zoom_fade", "with", delay=dl + 80 + j * 45, dur=380, scale_from=0.4, level="subtle")
    m.stagger(legend, "fade", first="after", gap=40, dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SRC = "Sample content for the form check"
_KPI_4 = [{"label": "Sites on the platform", "value": "41", "target": "45", "trend": "up", "good": True,
           "spark": [22, 26, 29, 33, 38, 41]},
          {"label": "Service uptime", "value": "99.95%", "target": "99.9%", "trend": "flat", "good": True,
           "spark": [99.93, 99.96, 99.94, 99.95, 99.96, 99.95]},
          {"label": "Open tickets", "value": "12", "target": "10", "trend": "down", "good": True,
           "spark": [31, 27, 22, 19, 15, 12]},
          {"label": "Days to add a site", "value": "6", "target": "3", "trend": "up", "good": False,
           "spark": [3, 3, 4, 4, 5, 6]}]
_KPI_6 = [{"label": "Sites on the platform", "value": "41", "target": "45", "trend": "up", "good": True,
           "spark": [18, 20, 22, 24, 26, 29, 31, 33, 35, 38, 40, 41], "note": "Four sites wait on new circuits."},
          {"label": "Remote users enrolled", "value": "2,860", "target": "3,000", "trend": "up", "good": True,
           "spark": [900, 1200, 1450, 1700, 1980, 2150, 2300, 2480, 2600, 2710, 2800, 2860],
           "note": "The last two teams enrol in October."},
          {"label": "Service uptime", "value": "99.95%", "target": "99.9%", "trend": "flat", "good": True,
           "spark": [99.93, 99.96, 99.94, 99.95, 99.96, 99.95, 99.97, 99.94, 99.95, 99.96, 99.95, 99.95],
           "note": "One planned window, no outages."},
          {"label": "Open support tickets", "value": "12", "target": "10", "trend": "down", "good": True,
           "spark": [44, 40, 37, 31, 29, 27, 22, 21, 19, 15, 14, 12], "note": "Most are requests for policy changes."},
          {"label": "Days to add a site", "value": "6", "target": "3", "trend": "up", "good": False,
           "spark": [3, 3, 3, 4, 4, 4, 5, 4, 5, 5, 6, 6], "note": "Circuit lead times grew in two regions."},
          {"label": "Threats blocked a week", "value": "1,340", "target": "1,000", "trend": "up", "good": True,
           "spark": [620, 700, 760, 840, 910, 980, 1040, 1100, 1180, 1250, 1300, 1340],
           "note": "Phishing links lead the list."}]
# a quarter that has closed: `good` says whether each figure met its target, and the tiles say "Target met" or
# "Target missed" (the default in a review or readout deck; the form check builds a pitch deck, so it says so here)
_KPI_CLOSED = [{"label": "Sites on the platform", "value": "45", "target": "45", "trend": "up", "good": True,
                "spark": [26, 29, 33, 38, 41, 45]},
               {"label": "Service uptime", "value": "99.95%", "target": "99.9%", "trend": "flat", "good": True,
                "spark": [99.93, 99.96, 99.94, 99.95, 99.96, 99.95]},
               {"label": "Open tickets", "value": "9", "target": "10", "trend": "down", "good": True,
                "spark": [27, 22, 19, 15, 12, 9]},
               {"label": "Days to add a site", "value": "6", "target": "3", "trend": "up", "good": False,
                "spark": [3, 3, 4, 4, 5, 6]}]
_BULLETS_CLOSED = [{"label": "Sites migrated", "value": "45", "target": "45", "progress": 100, "trend": "up", "good": True},
                   {"label": "Remote users enrolled", "value": "3,040", "target": "3,000", "progress": 100, "trend": "up",
                    "good": True},
                   {"label": "Legacy firewalls retired", "value": "23", "target": "52", "progress": 44, "trend": "flat",
                    "good": False},
                   {"label": "Policies merged", "value": "7", "target": "7", "progress": 100, "trend": "up", "good": True,
                    "status": "Met in May"}]
_BULLETS_4 = [{"label": "Sites migrated", "value": "41", "target": "45", "progress": 91, "trend": "up", "good": True},
              {"label": "Remote users enrolled", "value": "2,860", "target": "3,000", "progress": 95, "trend": "up", "good": True},
              {"label": "Legacy firewalls retired", "value": "23", "target": "52", "progress": 44, "trend": "flat", "good": False},
              {"label": "Policies merged", "value": "7", "target": "7", "progress": 100, "trend": "up", "good": True}]
_RETRO_3 = {"headline": "What the first wave of sites taught us", "kicker": "Rollout review",
            "went_well": ["Every site cut over on its planned night", "The help desk took fewer calls than a normal week",
                          "One policy now covers stores and offices"],
            "to_improve": ["Circuits were ordered after the hardware shipped", "Store managers heard about the change late",
                           "Two printers needed rules nobody had listed"],
            "next": ["Order circuits eight weeks ahead", "Brief each region a fortnight before", "Add a device survey to the site checklist"]}
_BRIDGE_COST = {"headline": "Where the network budget goes *after the move*", "kicker": "Annual run rate",
                "start": {"label": "Run rate today", "value": 4.2},
                "deltas": [{"label": "Cato subscription", "value": 1.1}, {"label": "MPLS circuits ended", "value": -1.6},
                           {"label": "Firewall refresh avoided", "value": -0.9}, {"label": "Support contracts dropped", "value": -0.4}],
                "end": {"label": "Run rate after"}, "unit": {"prefix": "$", "suffix": "M"},
                "note": "Annual figures from the finance model, in millions."}
_BRIDGE_MIN = {"headline": "The estate shrinks to nine boxes",
               "start": {"label": "Boxes today", "value": 52},
               "deltas": [{"label": "Branch firewalls retired", "value": -38}, {"label": "VPN concentrators retired", "value": -5}]}
_BRIDGE_MAX = {"headline": "How the count of connected sites moved over the year, wave by wave", "kicker": "Sites on the platform",
               "start": {"label": "Sites last January", "value": 120},
               "deltas": [{"label": "Pilot sites added", "value": 9}, {"label": "Wave one cut over", "value": 34},
                          {"label": "Two acquisitions joined", "value": 22}, {"label": "Stores closed", "value": -14},
                          {"label": "Held back by circuits", "value": -11, "bad": True}, {"label": "Wave two cut over", "value": 28}],
               "end": {"label": "Sites this January"}, "unit": {"suffix": "sites"},
               "note": "Eleven sites wait on circuits and move into the first wave of next year.", "source": _SRC}
_HEAT_MIN = {"headline": "Both regions are covered where it counts",
             "across": ["Firewall", "Threat prevention", "Remote access"],
             "down": [{"label": "Europe", "values": [4, 3, 2]}, {"label": "Americas", "values": [4, 2, 1]}]}
_HEAT_TYP = {"headline": "Rollout by region shows *where the next wave goes*", "kicker": "Readiness by control",
             "across": ["Firewall", "Web gateway", "Threat prevention", "Remote access", "Data controls"],
             "down": [{"label": "Northern Europe", "values": [4, 4, 4, 3, 2]}, {"label": "Southern Europe", "values": [4, 3, 3, 2, 1]},
                      {"label": "North America", "values": [4, 4, 3, 3, 1]}, {"label": "Asia Pacific", "values": [2, 2, 1, 1, 0]}],
             "scale": ["Not started", "In pilot", "Live"]}
_HEAT_MAX = {"headline": "Seven regions against eight controls, as the steering group scored them in March",
             "kicker": "Coverage review",
             "across": ["Firewall", "Web gateway", "Threat prevention", "Remote access", "Data controls", "Cloud apps",
                        "Device posture", "Managed detection"],
             "down": [{"label": "United Kingdom and Ireland", "values": [4, 4, 4, 4, 3, 3, 2, 2]},
                      {"label": "Northern Europe", "values": [4, 4, 4, 3, 3, 2, 2, 1]},
                      {"label": "Southern Europe", "values": [4, 3, 3, 3, 2, 2, 1, 0]},
                      {"label": "North America", "values": [4, 4, 4, 4, 4, 3, 3, 2]},
                      {"label": "Latin America", "values": [3, 3, 2, 2, 1, 1, 0, 0]},
                      {"label": "Middle East and Africa", "values": [3, 2, 2, 1, 1, 0, 0, 0]},
                      {"label": "Asia Pacific", "values": [4, 3, 3, 2, 2, 1, 1, 0]}],
             "scale": ["Not started", "Planned", "In pilot", "Rolling out", "Live"],
             "note": "Scored by each regional lead against the same checklist.", "source": _SRC}
_HEAT_DOTS = {"headline": "Five regions scored against seven controls by the people who run them", "kicker": "Coverage review",
              "across": ["Firewall", "Web gateway", "Threat prevention", "Remote access", "Data controls", "Cloud apps",
                         "Device posture"],
              "down": [{"label": "Northern Europe", "values": [4, 4, 4, 3, 3, 2, 2]},
                       {"label": "Southern Europe", "values": [4, 3, 3, 3, 2, 2, 1]},
                       {"label": "North America", "values": [4, 4, 4, 4, 4, 3, 3]},
                       {"label": "Latin America", "values": [3, 3, 2, 2, 1, 1, 0]},
                       {"label": "Asia Pacific", "values": [4, 3, 3, 2, 2, 1, 0]}],
              "scale": ["Not started", "Planned", "In pilot", "Rolling out", "Live"],
              "note": "Scored by each regional lead against the same checklist.", "source": _SRC}
SAMPLES = {
    ("kpi", "tiles"): [
        {"headline": "Two numbers sum up the pilot", "kpis": [{"label": "Sites live", "value": "9"},
                                                              {"label": "Service uptime", "value": "99.95%"}]},
        {"headline": "The quarter closed ahead on *three of four* measures", "kicker": "Q3 scorecard", "kpis": _KPI_4},
        {"headline": "The six measures the steering group reviews, with this quarter's targets beside them",
         "kicker": "Quarterly scorecard", "kpis": _KPI_6, "source": _SRC},
        {"headline": "Q3 closed with *three of four* targets met", "kicker": "Q3 results", "period": "closed",
         "kpis": _KPI_CLOSED, "source": _SRC},
    ],
    ("kpi", "bullets"): [
        {"headline": "The migration is most of the way there",
         "kpis": [{"label": "Sites migrated", "value": "41", "progress": 91},
                  {"label": "Users enrolled", "value": "2,860", "progress": 95}]},
        {"headline": "Progress against the targets we set in January", "kicker": "Rollout scorecard", "kpis": _BULLETS_4},
        {"headline": "Every workstream against its year-end target, with the one that needs help",
         "kicker": "Programme scorecard",
         "kpis": [{**_BULLETS_4[0], "note": "Four sites wait on circuits."},
                  {**_BULLETS_4[1], "note": "Two teams enrol in October."},
                  {**_BULLETS_4[2], "note": "Blocked by a lease that ends in May."},
                  {**_BULLETS_4[3], "note": "One rule base since August."},
                  {"label": "Staff trained on the console", "value": "64", "target": "80", "progress": 80, "trend": "up",
                   "good": True, "note": "Two sessions left this year."},
                  {"label": "Runbooks rewritten", "value": "11", "target": "30", "progress": 37, "trend": "down",
                   "good": False, "note": "The authors moved to the pilot."}],
         "source": _SRC},
        {"headline": "The year closed with *three of four* workstreams on target", "kicker": "Year-end scorecard",
         "period": "closed", "kpis": _BULLETS_CLOSED, "source": _SRC},
    ],
    ("retro", "columns"): [
        {"headline": "The pilot left us with one win and one fix",
         "went_well": ["Every site cut over on its planned night"],
         "to_improve": ["Order the circuits before the hardware ships"]},
        _RETRO_3,
        {"headline": "A full year on the platform, looked at honestly by the people who ran it",
         "kicker": "Annual review", "labels": {"went_well": "Worked", "to_improve": "Fell short", "next": "Next quarter"},
         "went_well": ["All 41 sites cut over inside their planned change window",
                       "The help desk took fewer calls than in a normal week",
                       "One policy now covers stores, offices and people at home",
                       "New sites come online in days, where it used to take weeks",
                       "Security and network events arrive on a single screen"],
         "to_improve": ["Circuits were ordered after the hardware had shipped",
                        "Store managers heard about each cutover too late",
                        "Two printer models needed rules that nobody had listed",
                        "Runbooks still describe the firewalls we have retired",
                        "Reports for the board are still assembled by hand"],
         "next": ["Order every circuit eight weeks before its site",
                  "Brief each region a fortnight before its first cutover",
                  "Add a device survey to the site readiness checklist",
                  "Rewrite the runbooks with the operations team",
                  "Build the board report once and schedule it monthly"],
         "source": _SRC},
    ],
    ("retro", "lanes"): [
        {"headline": "The pilot left us with one win and one fix",
         "went_well": ["Every site cut over on its planned night"],
         "to_improve": ["Order the circuits before the hardware ships"]},
        _RETRO_3,
        {"headline": "The first wave, looked at honestly by the people who ran it", "kicker": "Wave one review",
         "labels": {"went_well": "Worked", "to_improve": "Fell short", "next": "Next wave"},
         "went_well": ["Every site cut over in its window", "Fewer help desk calls than a normal week",
                       "One policy for stores and offices", "New sites come online in days"],
         "to_improve": ["Circuits ordered after the hardware", "Store managers told too late",
                        "Printer rules nobody had listed", "Runbooks describe retired firewalls"],
         "next": ["Order circuits eight weeks ahead", "Brief each region a fortnight before",
                  "Survey devices at every site", "Rewrite runbooks with operations"],
         "source": _SRC},
    ],
    "waterfall": [_BRIDGE_MIN, _BRIDGE_COST, _BRIDGE_MAX],
    ("heatmap", "grid"): [_HEAT_MIN, _HEAT_TYP, _HEAT_MAX],
    ("heatmap", "dots"): [_HEAT_MIN, _HEAT_TYP, _HEAT_DOTS],
}
