"""Draft layouts (third2) for kinds added in 2.0: a second composition for a heatmap, findings, a recommendation, a
SWOT, a gap analysis, a battlecard, a Harvey comparison and objection handling.

heatmap         strips   rows sorted by their total, each a strip of cells with its total as a short bar; the hottest framed
findings        lanes    a lane per severity, high at the top, headed by its mark and its count, its findings as cards
recommendation  path     the reasons as stepping stones joined by living links, leading to a lit destination plate
swot            wheel    four quarter arcs round a Ring, the letter large in each quarter, the items listed beside it
gap             ladder   a five-step staircase per dimension: a marker on the step it stands on, a flag on the target
battlecard      sheet    one card: a lit column naming the alternative over the proof, ruled sections for the rest
harvey          meters   every score as a short segmented meter, our column of meters lit, the names over the columns
objections      ledger   three columns on one sheet, rows parted by hairlines, the replies on a lit plate full height

Every layout plans from the measured words and returns the geometry or None; `fits` asks whether a plan exists and the
layout draws the plan. Built in all fourteen looks by
`CPS_DRAFT_FORMS=draft_third2 python -m cps.formcheck heatmap:strips findings:lanes ...`.
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words and marks on the lit feature panel
HILITE = "00FFCC"                   # an accented word on the lit feature panel
TOP = 2.2                           # content starts here under a headline of up to two lines
GAP = 0.24                          # between sibling cards
LIFT = 0.42                         # a block shorter than the frame stands a little above its middle


# ================================================================== measuring and small parts
def _floor(spec: dict) -> float:
    """Where content ends: a little higher when a source line sits under it."""
    return 6.3 if spec.get("source") else 6.38


def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _n(text, role: str, pt: float, w: float, ls: float = 1.15) -> int:
    """How many lines a text runs to; a word too long for the width counts as far too many."""
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return 99 if f.broken_word else len(f.lines)


def _fit(text, role: str, pt: float, w: float, lines: int, ls: float = 1.15) -> float | None:
    """The height of a text set at `pt` in a box `w` wide, or None when it runs past `lines` lines or breaks a word."""
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return None if len(f.lines) > lines or f.broken_word else f.height_pt / 72


def _w1(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _lh(n: int, role: str, pt: float, ls: float = 1.15) -> float:
    return textfit.text_height_pt(n, role, pt, ls) / 72


def _mid(pt: float, ls: float = 1.15) -> float:
    """How far under the top of a text box the middle of its first line's letters sits (where a marker goes)."""
    return 0.56 * textfit.first_line_pt(pt, ls) / 72


def _emu(v: float) -> int:
    return int(round(v * 914400))


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """A small label's colour: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _backdrop_ink(c) -> str:
    """A small label set straight on the slide: the secondary text colour, which still reads over a look's arcs."""
    return c.s["text_secondary"]


def _strs(v) -> list[str]:
    if isinstance(v, str):
        v = [v]
    return [str(x).strip() for x in (v or []) if isinstance(x, (str, int, float)) and str(x).strip()]


def _labels(spec: dict) -> dict:
    return spec["labels"] if isinstance(spec.get("labels"), dict) else {}


def _cell(c, *a, **kw):
    """A cell of the slide's own table set as text: marked tabular, as the table forms mark theirs."""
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


def _fade(c, x: float, y: float, w: float, h: float, color: str, a0: float, a1: float, *, name: str, container=None):
    """A thin bar of light that runs from one strength to another, left to right: never a flat line."""
    el = c.shape("rect", x, y, w, h, name=name, role="decor", overlap_ok=True,
                 fill_raw=fx.linear([(color, 0, a0), (color, 100, a1)], 0), line_raw=NOLINE)
    el.container = container
    return el


def _caps(c, x: float, y: float, w: float, text: str, *, name: str, color: str, size: float = 11, align: str = "l",
          h: float = 0.24, anchor: str = "ctr", spacing: float = 1.4, container=None, lines: int = 1):
    """A small label in tracked capitals."""
    return c.text(x, y, w, h, plain(text).upper(), name=name, size=size, font_role="body_semibold", color=color,
                  spacing=spacing, align=align, anchor=anchor, max_lines=lines, line_spacing=1.1, fit=False, autofit=False,
                  balance=False, container=container)


def _caps_w(text: str, size: float = 11, spacing: float = 1.4) -> float:
    return _w1(plain(text).upper(), "body_semibold", size, spacing) + 0.06


def _round(w: float, h: float, r: float = 0.05) -> dict:
    return {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))}


def _edge(color: str, alpha: int = 55, width_pt: float = 0.75) -> str:
    """A hairline outline in a shape's own colour, so a faint fill still has an edge."""
    return (f'<a:ln w="{int(width_pt * 12700)}"><a:solidFill><a:srgbClr val="{color}"><a:alpha val="{alpha * 1000}"/>'
            f'</a:srgbClr></a:solidFill></a:ln>')


def _numbered_ring(c, cx: float, cy: float, d: float, n: int, *, name: str, color: str | None = None,
                   ink: str | None = None, container=None):
    """The default marker: a thin Ring with its number inside."""
    ring = c.ring(cx, cy, d, name=f"{name} Ring", kind="foundational", color=color or c.s["brand"], thickness=0.1,
                  role="diagram")[0]
    ring.container = container
    num = c.text(cx - d / 2, cy - d / 2, d, d, str(n), name=f"{name} Number", size=15 if d >= 0.5 else 12,
                 font_role="headline" if d >= 0.5 else "body_bold", align="ctr", anchor="ctr", color=ink or c.accent_text,
                 fit=False, autofit=False, balance=False, container=ring.id)
    return ring, num


def _dot(c, cx: float, cy: float, d: float, *, name: str, color: str, container: int | None = None, solid: bool = False,
         thickness: float = 0.22):
    """An item's mark: a small Ring, or a filled disc where the item is ours."""
    el = c.ring(cx, cy, d, name=name, kind="disc" if solid else "foundational", color=color, thickness=thickness,
                role="diagram")[0]
    el.container = container
    return el


def _arrow(c, x: float, y: float, *, name: str, color: str, length: float = 0.2):
    """The small arrow an action stands behind."""
    return living.link(c, living.Path.line((x, y), (x + length, y)), name=name, color=color, width=1.6, tail="triangle")


ARROW = 0.34                        # the arrow and the gap to the words behind it


def _segments(c, x: float, y: float, w: float, h: float, n: int, gap: float, *, name: str, fill_raw: str,
              line_raw: str = NOLINE, container=None, descr: str = ""):
    """A row of `n` equal segments as one editable freeform: a meter's track, or its filled part."""
    W, H = _emu(w), _emu(h)
    sw = (w - gap * (n - 1)) / n
    parts = []
    for k in range(n):
        a, b = _emu(k * (sw + gap)), _emu(k * (sw + gap) + sw)
        parts.append(f'<a:moveTo><a:pt x="{a}" y="0"/></a:moveTo><a:lnTo><a:pt x="{b}" y="0"/></a:lnTo>'
                     f'<a:lnTo><a:pt x="{b}" y="{H}"/></a:lnTo><a:lnTo><a:pt x="{a}" y="{H}"/></a:lnTo><a:close/>')
    el = c.custom_shape(x, y, w, h, f'<a:path w="{W}" h="{H}">{"".join(parts)}</a:path>', name=name, role="diagram",
                        fill_raw=fill_raw, line_raw=line_raw, effects_raw="", descr=descr)
    el.container = container
    return el


# ================================================================== heatmap: strips
STEPS = 5
_CELL_ALPHA = ((7, 3), (33, 25), (56, 47), (79, 70), (None, 90))      # (top, foot) opacity of each step's cell
_STRIP_TIERS = ((20, 15), (19, 15), (18, 14.5), (17, 14), (16, 13.5), (15, 13), (14, 12.5), (13, 12), (12.5, 11.5), (12, 11))
SPAD = 0.26                         # a strip's inner margin
TOT_GAP, TOT_BAR, TOT_NUM = 0.42, 1.2, 0.66     # the total at a strip's right end: the air before it, its bar, its figure
STRIP_GAP = 0.12


def _val(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except ValueError:
        return None


def _heat(spec: dict):
    across = [str(a) for a in (spec.get("across") or [])]
    rows = []
    for r in spec.get("down") or []:
        if not isinstance(r, dict):
            continue
        vals = [_val(v) for v in (r.get("values") or [])]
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


def _legend_space(item, nxt) -> float:
    step, word = item
    return 0.06 if (word is None and nxt[1] is None) else 0.12 if (word is None or step is None) else 0.3


def _legend_w(items: list[tuple], pt: float, sw: float) -> float:
    w = 0.0
    for i, (step, word) in enumerate(items):
        w += sw if step is not None else 0.0
        w += (0.08 if step is not None else 0.0) + _w1(word, "body", pt) + 0.06 if word is not None else 0.0
        if i + 1 < len(items):
            w += _legend_space(items[i], items[i + 1])
    return w


def _cell_fill(c, step: int) -> tuple[str, str]:
    """A cell's (fill, line): the lit colour at one of five opacities, a touch deeper at its foot (never flat). The
    leading strip's cells take these same colours: the legend reads every row alike."""
    col = _lit(c)
    top, foot = _CELL_ALPHA[step]
    return fx.linear([(col, 0, top), (col, 100, foot)], 90), _edge(col, 30 if step == 0 else 45, 0.5)


def _scale_word(h: dict, step: int) -> str:
    sc = h["scale"]
    return sc[round(step * (len(sc) - 1) / (STEPS - 1))] if sc else f"{step} of {STEPS - 1}"


def _strips_plan(spec: dict):
    """The strips' label column, cell pitch, strip height and type sizes, or None: every row needs a full set of
    values, and one row must stand alone at the top (two rows tied for hottest would leave nothing to light)."""
    h = _heat(spec)
    raw, across, rows = spec.get("down") or [], h["across"], h["rows"]
    n_c, n_r = len(across), len(rows)
    if not (3 <= n_c <= 8 and 2 <= n_r <= 7) or n_r != len(raw) or n_c != len(spec.get("across") or []):
        return None
    if any(not isinstance(r, dict) or len(r.get("values") or []) != n_c for r in raw):
        return None
    if any(not plain(a).strip() for a in across) or any(not plain(r["label"]).strip() for r in rows):
        return None
    totals = [sum(r["values"]) for r in rows]
    order = sorted(range(n_r), key=lambda i: (-totals[i], i))
    if totals[order[0]] == totals[order[1]]:
        return None
    room = _floor(spec) - TOP
    items = _legend_items(h["scale"])
    lg_pt, sw = 11.5, 0.24
    lg_w = _legend_w(items, lg_pt, sw)
    note = str(spec.get("note") or "").strip()
    beside = bool(note) and _w1(note, "body", lg_pt) + 0.1 <= CW - lg_w - 0.6
    if note and not beside and _n(note, "body", 13, CW) > 2:
        return None
    under = _h(note, "body", 13, CW) + 0.14 if note and not beside else 0.0
    foot = 0.2 + 0.3 + under                        # the air, the legend's line, a note under it
    bar = TOT_BAR if n_c <= 5 else 0.9
    tail = TOT_GAP + bar + 0.16 + TOT_NUM
    gap = STRIP_GAP if n_r <= 4 else 0.08 if n_r == 5 else 0.06
    cap = {2: 20, 3: 20, 4: 19, 5: 17}.get(n_r, 15)
    for r_pt, top in _STRIP_TIERS:
        if r_pt > cap:
            continue
        lw = min(3.4, max(1.7, max(_w1(r["label"], "body_semibold", r_pt) for r in rows) + 0.4))
        if max(_n(r["label"], "body_semibold", r_pt, lw - 0.3, 1.1) for r in rows) > 2:
            continue
        px = (CW - 2 * SPAD - lw - tail) / n_c
        if px < 0.55:
            continue
        # the column labels take the largest size (no larger than the row labels') at which each fits two lines
        c_pt = next((pt for pt in (15, 14.5, 14, 13.5, 13, 12.5, 12, 11.5, 11, 10.5) if pt <= top
                     and max(_n(a, "body_semibold", pt, px - 0.18, 1.05) for a in across) <= 2), None)
        if c_pt is None:
            continue
        col_n = max(_n(a, "body_semibold", c_pt, px - 0.18, 1.05) for a in across)
        ch = _lh(col_n, "body_semibold", c_pt, 1.05)
        head = ch + 0.16
        lab_h = max(_h(r["label"], "body_semibold", r_pt, lw - 0.3, 1.1) for r in rows)
        sh = min({2: 1.25, 3: 1.1}.get(n_r, 0.92), (room - head - foot - gap * (n_r - 1)) / n_r)
        if sh < max(0.38, lab_h + 0.12) or (sh < 0.6 and r_pt > 15) or (sh < 0.46 and r_pt > 13):
            continue
        return {"h": h, "n_c": n_c, "n_r": n_r, "totals": totals, "order": order, "room": room, "lw": lw, "px": px,
                "ch": ch, "head": head, "sh": sh, "r_pt": r_pt, "c_pt": c_pt, "items": items, "lg_pt": lg_pt, "sw": sw,
                "note": note, "beside": beside, "under": under, "foot": foot, "bar": bar, "gap": gap,
                "total": head + n_r * sh + gap * (n_r - 1) + foot}
    return None


@form("heatmap", "strips", original="grid", fits=lambda s: _strips_plan(s) is not None)
def heatmap_strips(spec: dict, ctx: Ctx):
    """Each row a strip of its own, sorted by its total so the hottest row is on top, with the total as a short bar at
    the strip's right end. The leader is marked by a lit frame, its name and its total in the lit colour; its cells keep
    the legend's colours, as every row's do. For a heatmap whose ranking matters as much as its pattern."""
    p = _strips_plan(spec)
    if p is None:
        return hand_back("heatmap", spec, ctx, "heatmap 'strips' needs a full row of values for each of 2-7 rows and one "
                         "row whose total stands alone at the top; drawn as the grid")
    rec = ctx.deck.add("heatmap", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    h, n_c, lw, px, sh = p["h"], p["n_c"], p["lw"], p["px"], p["sh"]
    y0 = TOP + max(0.0, (p["room"] - p["total"]) / 2 - 0.06)
    gx = L + SPAD + lw                                  # the first cell's column
    bx = gx + n_c * px + TOT_GAP                        # the total's bar
    quiet, lit = _backdrop_ink(c), _lit(c)
    # ---- the column labels, once, over the strips
    heads = [_cell(c, gx + j * px + 0.04, y0, px - 0.08, p["ch"] + 0.04, a, name=f"Column {j + 1} Label", size=p["c_pt"],
                   min_size=10.5, font_role="body_semibold", color=quiet, align="ctr", anchor="b", line_spacing=1.05,
                   max_lines=2, balance=False) for j, a in enumerate(h["across"])]
    heads.append(_cell(c, bx, y0, p["bar"] + 0.16 + TOT_NUM, p["ch"] + 0.04, "Total", name="Total Label", size=p["c_pt"],
                       min_size=10.5, font_role="body_semibold", color=quiet, align="r", anchor="b", max_lines=1,
                       balance=False))
    tp = min(26, p["r_pt"] + 6)
    bh = 0.16
    strips = []
    for rank, i in enumerate(p["order"]):
        r = h["rows"][i]
        y = y0 + p["head"] + rank * (sh + p["gap"])
        hot = rank == 0
        # every strip is the same panel, so a cell's colour means what the legend says on every row (2.0 review: a lit
        # leader turned its cells white, the legend's "not started"); the leader is framed in light instead
        strip = c.panel(L, y, CW, sh, name=f"Strip {rank + 1}")
        on = {"container": strip.id}
        rim = None
        if hot:
            ra = {"adj": int(min(50000, c.radius() / max(0.01, min(CW, sh)) * 100000))}
            rim = c.shape("roundRect", L, y, CW, sh, name="Strip 1 Rim", role="decor", overlap_ok=True, adj=ra,
                          fill_raw="<a:noFill/>", line_raw=_edge(lit, 90, 1.75),
                          effects_raw=fx.effects(fx.glow(lit, 4, 30)) if c.dark else "", **on)
        ink = c.accent_text if hot else c.s["text"]
        label = _cell(c, L + SPAD, y + 0.04, lw - 0.3, sh - 0.08, r["label"], name=f"Strip {rank + 1} Label", size=p["r_pt"],
                      min_size=10.5, font_role="body_semibold", color=ink, anchor="ctr", line_spacing=1.1, max_lines=2,
                      balance=False, **on)
        cp = min(0.14, 0.15 * sh)
        cells = []
        for j, v in enumerate(r["values"]):
            fill, line = _cell_fill(c, v)
            w, hh = px - 0.07, sh - 2 * cp
            cells.append(c.shape("roundRect", gx + j * px + 0.035, y + cp, w, hh, name=f"Strip {rank + 1} Cell {j + 1}",
                                 role="diagram", overlap_ok=True, adj=_round(w, hh, 0.06), fill_raw=fill, line_raw=line,
                                 effects_raw="", descr=f"{plain(r['label'])}, {plain(h['across'][j])}: {_scale_word(h, v)}",
                                 **on))
        tot = p["totals"][i]
        frac = tot / (4 * n_c)
        base = c.s["text_muted"]
        track = c.shape("roundRect", bx, y + sh / 2 - bh / 2, p["bar"], bh, name=f"Strip {rank + 1} Total Track", role="decor",
                        overlap_ok=True, adj={"adj": 50000}, fill_raw=fx.linear([(base, 0, 26), (base, 100, 14)], 90),
                        line_raw=NOLINE, effects_raw="", **on)
        bar = None
        if tot > 0:
            col = lit
            bar = c.shape("roundRect", bx, y + sh / 2 - bh / 2, max(bh, p["bar"] * frac), bh, name=f"Strip {rank + 1} Total Bar",
                          role="diagram", overlap_ok=True, adj={"adj": 50000}, line_raw=NOLINE, effects_raw="",
                          fill_raw=fx.linear([(col, 0, None), (col, 100, 78)], 0),
                          descr=f"{plain(r['label'])}: total {tot} of {4 * n_c}", **on)
        num = _cell(c, bx + p["bar"] + 0.16, y, TOT_NUM, sh, str(tot), name=f"Strip {rank + 1} Total", size=tp, min_size=tp,
                    font_role="headline", color=ink, align="r", anchor="ctr", max_lines=1, fit=False, autofit=False,
                    balance=False, **on)
        strips.append((strip, rim, label, cells, track, bar, num))
    # ---- the legend along the foot, and the note beside it or under it
    legend = []
    ly = y0 + p["head"] + p["n_r"] * sh + p["gap"] * (p["n_r"] - 1) + 0.2
    x, cy, pt, sw = L, ly + 0.15, p["lg_pt"], p["sw"]
    items = p["items"]
    for k, (step, word) in enumerate(items):
        if step is not None:
            fill, line = _cell_fill(c, step)
            legend.append(c.shape("roundRect", x, cy - sw / 2, sw, sw, name=f"Legend Step {step}", role="decor",
                                  overlap_ok=True, adj=_round(sw, sw, 0.04), fill_raw=fill, line_raw=line, effects_raw=""))
            x += sw
        if word is not None:
            x += 0.08 if step is not None else 0.0
            tw = _w1(word, "body", pt) + 0.06
            legend.append(c.text(x, cy - 0.13, tw, 0.26, word, name=f"Legend Label {k + 1}", size=pt, min_size=10.5,
                                 color=quiet, anchor="ctr", max_lines=1, autofit=False, balance=False))
            x += tw
        if k + 1 < len(items):
            x += _legend_space(items[k], items[k + 1])
    if p["note"] and p["beside"]:
        nw = _w1(p["note"], "body", pt) + 0.1
        legend.append(c.text(R - nw, cy - 0.13, nw, 0.26, p["note"], name="Heatmap Note", size=pt, min_size=10.5, color=quiet,
                             align="r", anchor="ctr", max_lines=1, autofit=False, balance=False))
    elif p["note"]:
        legend.append(c.text(L, ly + 0.44, CW, p["under"] - 0.1, p["note"], name="Heatmap Note", size=13, min_size=12,
                             color=quiet, max_lines=2))
    # ---- motion: the columns named, then the strips from the hottest down, each total running out to its length
    m.stagger(heads, "fade", first="after", gap=50, dur=340)
    for rank, (strip, rim, label, cells, track, bar, num) in enumerate(strips):
        dl = rank * 140
        m.add(strip, "float_up", "after" if rank == 0 else "with", delay=dl, dur=500, offset=0.02)
        m.add(rim, "fade", "with", delay=dl + 260, dur=420, level="subtle")
        m.add(label, "fade", "with", delay=dl + 120, dur=340)
        for j, e in enumerate(cells):
            m.add(e, "zoom_fade", "with", delay=dl + 160 + j * 45, dur=360, scale_from=0.6, level="subtle")
        m.add(track, "fade", "with", delay=dl + 200, dur=320)
        m.add(bar, "wipe", "with", direction="left", delay=dl + 260 + n_c * 45, dur=480, level="subtle")
        m.add(num, "fade", "with", delay=dl + 320 + n_c * 45, dur=320)
    m.stagger(legend, "fade", first="after", gap=40, dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== findings: lanes
WORDS = {"high": "High", "medium": "Medium", "low": "Low", "info": "Info", "recommend": "We recommend",
         "needs": "What it takes", "by": "By", "strengths": "Strengths", "weaknesses": "Weaknesses",
         "opportunities": "Opportunities", "threats": "Threats", "now": "Now", "target": "Target"}
SEVERITIES = ("high", "medium", "low", "info")
_SEV_OTHER = {"critical": "high", "severe": "high", "major": "high", "urgent": "high", "moderate": "medium", "med": "medium",
              "minor": "low", "note": "info", "informational": "info", "information": "info", "observation": "info"}


def _label(spec: dict, key: str) -> str:
    """A word the layout writes itself: the spec's own (`labels: {because: "Why"}`) or the English default."""
    return str(_labels(spec).get(key) or WORDS[key])


def _sev(v) -> str | None:
    t = str(v or "").strip().lower()
    t = _SEV_OTHER.get(t, t)
    return t if t in SEVERITIES else None


def _findings(spec: dict) -> list[dict]:
    out = []
    for f in spec.get("findings") or []:
        if isinstance(f, str):
            f = {"title": f}
        if isinstance(f, dict) and str(f.get("title") or "").strip():
            out.append({"title": str(f["title"]).strip(), "severity": _sev(f.get("severity")) or "info",
                        "evidence": str(f.get("evidence") or "").strip(), "action": str(f.get("action") or "").strip()})
    return out


def _amber(c) -> str:
    """The warning yellow as a fill: lit from the top left like every Ring, deepened on a white surface."""
    col = c.s["warning"]
    if c.dark:
        return fx.ring_fill(col)
    return ('<a:gradFill flip="none" rotWithShape="1"><a:gsLst>'
            f'<a:gs pos="0">{fx.tint(col, 88)}</a:gs><a:gs pos="100000">{fx.tint(col, 66)}</a:gs>'
            '</a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill>')


def _sev_mark(c, cx: float, cy: float, d: float, level: str, *, name: str, word: str = "", container=None) -> list:
    """Severity as a shape, one diameter for all four: a filled disc (high), a half Ring (medium), an open Ring (low),
    a dotted ring (info). Colour only repeats what the shape and the word beside it already say."""
    x, y = cx - d / 2, cy - d / 2
    kw = {"role": "diagram", "overlap_ok": True, "container": container, "descr": word}
    if level == "high":
        col = c.s["risk"]
        return [c.shape("ellipse", x, y, d, d, name=name, fill=col,
                        effects_raw=fx.effects(fx.glow(col, 5, 34)) if c.dark else None, **kw)]
    if level == "medium":
        col = c.s["warning"]
        ring = c.shape("donut", x, y, d, d, name=name, fill=col, fill_raw=_amber(c), adj={"adj": 11000}, **kw)
        inset = 0.15 * d
        half = c.shape("pie", x + inset, y + inset, d - 2 * inset, d - 2 * inset, name=f"{name} Half", role="diagram", fill=col,
                       fill_raw=_amber(c), adj={"adj1": 5400000, "adj2": 16200000}, overlap_ok=True, container=ring.id)
        return [ring, half]
    if level == "low":
        return [c.shape("donut", x, y, d, d, name=name, fill=c.s["text_secondary"], adj={"adj": 11000}, **kw)]
    return [c.shape("ellipse", x + 0.012, y + 0.012, d - 0.024, d - 0.024, name=name, fill_raw="<a:noFill/>",
                    line_raw=c.line_xml(c.s["text_muted"], 1.25, dash="sysDash"), effects_raw="", **kw)]


def _sev_ink(c, level: str, fill: str | None = None) -> str:
    return c.s["text"] if level in ("high", "medium") else _caption(c, fill)


HEADW = 1.95                        # a lane's head: its severity mark, its count and its word
MARK = 0.44                         # the severity mark at the head of a lane
HEAD_MIN = 0.92                     # a lane is never shorter than its head
LANE_GAP = 0.26                     # between two lanes: a hairline runs along the middle of it
CARD_GAP = 0.2
LPAD = 0.2                          # a finding card's inner margin
WIDE = 6.0                          # a card this wide sets its action in a column of its own, beside the finding
SPLIT = 0.6                         # the wide card's share for the finding and its evidence
_LANE_TIERS = ((19, 15, 15), (18, 14.5, 14.5), (17, 14, 14), (16, 13.5, 13.5), (15, 13, 13), (14, 12.5, 12.5),
               (13.5, 12, 12), (13, 12, 12))                                 # title, evidence, action
_LANE_BARE = (28, 26, 24, 22, 20, 19, 18, 17, 16)


ACT_MIN, FIND_MIN = 1.5, 2.0        # in a card narrower than WIDE with the action beside: its column, the finding's least


def _lane_cols(iw: float, wide: bool) -> tuple[float, float]:
    """A card's (finding column, action words) widths: one column in a card of ordinary width, two in a wide one. A
    card narrower than WIDE asked to hold the action beside (so it stands where it does in the wider lanes) gives
    the action a fixed column and the finding the rest."""
    if not wide:
        return iw, iw - ARROW
    if iw >= WIDE:
        fw = iw * SPLIT
    else:
        fw = iw - 0.5 - ARROW - max(ACT_MIN, iw * 0.34)
    return fw, iw - fw - 0.5 - ARROW


def _lanes_plan(spec: dict):
    """The lanes (the severities present, worst first), each lane's card width and height, and one type size per
    role, or None: two severities at least, three findings to a lane at most, and evidence and actions on every
    finding or on none."""
    raw = spec.get("findings") or []
    fs = _findings(spec)
    n = len(fs)
    if not 2 <= n <= 5 or n != len(raw):
        return None
    if any(isinstance(f, dict) and f.get("severity") is not None and _sev(f.get("severity")) is None for f in raw):
        return None
    lanes = [(s, [f for f in fs if f["severity"] == s]) for s in SEVERITIES]
    lanes = [x for x in lanes if x[1]]
    nl = len(lanes)
    if nl < 2 or max(len(v) for _, v in lanes) > 3:
        return None
    ev, ac = [bool(f["evidence"]) for f in fs], [bool(f["action"]) for f in fs]
    if any(ev) != all(ev) or any(ac) != all(ac):
        return None
    any_ev, any_ac = all(ev), all(ac)
    bare = not (any_ev or any_ac)
    if MARK + 0.2 + max(_caps_w(_label(spec, s), 11, 1.2) for s, _ in lanes) > HEADW - 0.12:
        return None
    room = _floor(spec) - TOP
    span = R - L - HEADW
    # the action stands in one place in every lane (2.0 review: a lane of one had its action beside, behind a divider,
    # and a lane of two at the foot): beside in every card when every card has the room for the two columns, else at
    # the foot of every card; a slide that fits neither way goes to the cards
    narrowest = min((span - CARD_GAP * (len(v) - 1)) / len(v) - 2 * LPAD for _, v in lanes)
    modes = ((True, False) if narrowest - 0.5 - ARROW - max(ACT_MIN, narrowest * 0.34) >= FIND_MIN else (False,)) \
        if any_ac else (False,)
    # beside, every action column is as wide as the narrowest card's, so the last card's action in every lane stands
    # in one column down the slide
    aw_c = _lane_cols(narrowest, True)[1]
    role, ls = ("headline", 1.05) if bare else ("body_semibold", 1.1)
    tiers = [(t, 0, 0) for t in _LANE_BARE] if bare else _LANE_TIERS
    for wide_all, (tpt, bpt, apt) in ((w_, t_) for w_ in modes for t_ in tiers):
        ok, made = True, []
        for s, v in lanes:
            k = len(v)
            w = (span - CARD_GAP * (k - 1)) / k
            iw = w - 2 * LPAD
            wide = wide_all
            fw, aw = (iw - 0.5 - ARROW - aw_c, aw_c) if wide else _lane_cols(iw, False)
            th = eh = ah = 0.0
            for f in v:
                ok = ok and _n(f["title"], role, tpt, fw, ls) <= 2
                th = max(th, _h(f["title"], role, tpt, fw, ls))
                if any_ev:
                    ok = ok and _n(f["evidence"], "body", bpt, fw, 1.18) <= 2
                    eh = max(eh, _h(f["evidence"], "body", bpt, fw, 1.18))
                if any_ac:
                    ok = ok and _n(f["action"], "body_semibold", apt, aw, 1.12) <= 2
                    ah = max(ah, _h(f["action"], "body_semibold", apt, aw, 1.12))
            body = th + (0.08 + eh if any_ev else 0.0)
            need = 2 * LPAD + (max(body, ah) if wide else body + (0.16 + ah if any_ac else 0.0))
            made.append({"sev": s, "items": v, "w": w, "iw": iw, "wide": wide, "fw": fw, "aw": aw, "th": th, "eh": eh,
                         "ah": ah, "need": max(HEAD_MIN, need)})
        if not ok:
            continue
        total = sum(x["need"] for x in made) + LANE_GAP * (nl - 1)
        if total > room:
            continue
        return {"lanes": made, "bare": bare, "any_ev": any_ev, "any_ac": any_ac, "role": role, "ls": ls, "tpt": tpt,
                "bpt": bpt, "apt": apt, "room": room, "total": total}
    return None


@form("findings", "lanes", original="cards", fits=lambda s: _lanes_plan(s) is not None)
def findings_lanes(spec: dict, ctx: Ctx):
    """The findings sorted into lanes by severity, the worst at the top: each lane headed by its severity mark, how
    many findings it holds and its word, with its findings as cards along it. For a readout where how the findings
    spread across the severities is the first thing the room should see."""
    p = _lanes_plan(spec)
    if p is None:
        return hand_back("findings", spec, ctx, "findings 'lanes' holds 2-5 findings across two severities or more, three "
                         "to a lane, with evidence and actions on all or none; drawn as cards")
    rec = ctx.deck.add("findings", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lanes, nl = p["lanes"], len(p["lanes"])
    spare = p["room"] - p["total"]
    add = min(0.7 if p["bare"] else 0.45, spare / nl)
    total = p["total"] + add * nl
    y = TOP + max(0.0, (p["room"] - total) * LIFT)
    lit = _lit(c)
    x0 = L + HEADW
    made, rules = [], []
    for li, lane in enumerate(lanes):
        lh = lane["need"] + add
        if li:
            rules.append(_hairline(c, L, y - LANE_GAP / 2, CW, name=f"Lane {li} Rule", alpha=50))
        s, word = lane["sev"], _label(spec, lane["sev"])
        cy = y + lh / 2
        # the head: the mark, the count beside it, the word under the count
        fh = 30 * 1.0 / 72
        block = fh + 0.06 + 0.22
        by = cy - block / 2
        marks = _sev_mark(c, L + MARK / 2, by + fh / 2, MARK, s, name=f"Lane {li + 1} Mark", word=word)
        fx_ = L + MARK + 0.2
        count = c.text(fx_, by - 0.04, HEADW - MARK - 0.3, fh + 0.08, str(len(lane["items"])), name=f"Lane {li + 1} Numeral",
                       size=30, font_role="headline", color=c.s["text"], anchor="ctr", line_spacing=1.0, max_lines=1,
                       fit=False, autofit=False, balance=False)
        sev = _caps(c, fx_, by + fh + 0.06, HEADW - MARK - 0.3, word, name=f"Lane {li + 1} Severity",
                    color=_sev_ink(c, s), size=11, spacing=1.2, h=0.22)
        cards = []
        for k, f in enumerate(lane["items"]):
            x = x0 + k * (lane["w"] + CARD_GAP)
            card = c.panel(x, y, lane["w"], lh, name=f"Lane {li + 1} Finding {k + 1}")
            on = {"container": card.id}
            nm = f"Lane {li + 1} Finding {k + 1}"
            iw, fw, aw = lane["iw"], lane["fw"], lane["aw"]
            ev = foot = None
            if p["bare"]:
                title = c.text(x + LPAD, y + LPAD, iw, lh - 2 * LPAD, f["title"], name=f"{nm} Title", size=p["tpt"],
                               min_size=p["tpt"], font_role="headline", line_spacing=p["ls"], anchor="ctr", max_lines=2, **on)
            else:
                # a wide card centres the finding on its height; an ordinary one stands it at the top
                body = lane["th"] + (0.08 + lane["eh"] if p["any_ev"] else 0.0)
                ty = y + (lh - body) / 2 if lane["wide"] else y + LPAD
                title = c.text(x + LPAD, ty, fw, lane["th"] + 0.05, f["title"], name=f"{nm} Title", size=p["tpt"],
                               min_size=p["tpt"], font_role="body_semibold", line_spacing=p["ls"], max_lines=2, **on)
                if f["evidence"]:
                    ev = c.text(x + LPAD, ty + lane["th"] + 0.08, fw, lane["eh"] + 0.05, f["evidence"],
                                name=f"{nm} Evidence", size=p["bpt"], min_size=p["bpt"], color=c.s["text_secondary"],
                                line_spacing=1.18, max_lines=2, **on)
                if f["action"]:
                    if lane["wide"]:                         # its own column, behind a hairline, on the card's middle
                        sx = x + LPAD + fw + 0.25
                        sep = _hairline(c, sx, y + LPAD, lh - 2 * LPAD, name=f"{nm} Divider", vertical=True, alpha=50,
                                        container=card.id)
                        ax, ay = sx + 0.25, y + (lh - lane["ah"]) / 2
                    else:                                    # every action of a lane stands on the card's foot
                        sep, ax, ay = None, x + LPAD, y + lh - LPAD - lane["ah"]
                    arrow = _arrow(c, ax, ay + 0.54 * textfit.first_line_pt(p["apt"], 1.12) / 72, name=f"{nm} Arrow",
                                   color=lit)
                    act = c.text(ax + ARROW, ay, aw, lane["ah"] + 0.05, f["action"], name=f"{nm} Action",
                                 size=p["apt"], min_size=p["apt"], font_role="body_semibold", line_spacing=1.12,
                                 max_lines=2, **on)
                    foot = (arrow, act, sep)
            cards.append((card, title, ev, foot))
        made.append((marks, count, sev, cards, s))
        y += lh + LANE_GAP
    # ---- motion: lane by lane from the worst down; each head lands, then its cards run out along the lane
    for li, (marks, count, sev, cards, s) in enumerate(made):
        if li:
            m.add(rules[li - 1], "wipe", "after", direction="left", dur=380)
        for e in marks:
            m.add(e, "zoom_fade", "after" if li == 0 and e is marks[0] else "with", dur=380, scale_from=0.4, level="subtle")
        m.add(count, "fade", "with", delay=120, dur=320, level="subtle")
        m.add(sev, "fade", "with", delay=160, dur=320)
        for k, (card, title, ev, foot) in enumerate(cards):
            dl = 200 + k * 130
            m.add(card, "float_up", "with", delay=dl, dur=480, offset=0.02, level="subtle")
            m.add(title, "fade", "with", delay=dl + 120, dur=360)
            m.add(ev, "fade", "with", delay=dl + 200, dur=360)
            if foot:
                m.add(foot[2], "wipe", "with", direction="top", delay=dl + 220, dur=320)
                m.add(foot[0], "wipe", "with", direction="left", delay=dl + 260, dur=300)
                m.add(foot[1], "fade", "with", delay=dl + 300, dur=360)
    for li, (marks, *_rest, s) in enumerate(made):
        if s == "high":
            living.halo(c, m, marks[0], color=c.s["risk"], pad=0.05, delay=900, period=3000)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== recommendation: path
_OWN_LEAD = {"by", "before", "until", "within", "in", "on", "from", "after", "as", "asap", "now", "today", "immediately",
             "no", "not", "this", "next", "at", "end-of", "early", "late", "mid"}
APPROACH = 0.95                     # the last stretch of the path, into the plate: long enough for light to run
ROW_GAP = 0.5                       # between the upper and the lower stones: the path turns through it
SAME_GAP = 0.7                      # between two stones of one row: the path runs out through it
STONE_PAD = 0.24
STONE_RING = 0.46
PLATE_PAD = 0.36
NPAD = 0.22                         # the needs card's inner margin


def _reco(spec: dict):
    return str(spec.get("recommend") or "").strip(), _strs(spec.get("because")), _strs(spec.get("needs")), \
        str(spec.get("by") or "").strip()


def _by_text(spec: dict, by: str) -> str:
    """The date tag's words: '30 June' is set as 'By 30 June'; a `by` that opens with its own preposition stands as
    written, and `labels: {by: ""}` sets it bare."""
    if not by:
        return ""
    own = _labels(spec)
    lead = str(own["by"]) if "by" in own and own["by"] is not None else WORDS["by"]
    first = plain(by).split()[0].lower().strip(",.:")
    return by if not lead or first in _OWN_LEAD or first == lead.lower() else f"{lead} {by}"


def _tag(c, x: float, y: float, w: float, text: str, *, name: str, container=None, h: float = 0.36):
    """The date tag: a pill in the brand's own fill with ink that reads on it."""
    lit = _lit(c)
    pill = c.shape("roundRect", x, y, w, h, name=name, role="panel", fill=lit, adj={"adj": 50000}, overlap_ok=True,
                   container=container)
    word = c.text(x, y, w, h, text, name=f"{name} Label", size=12, font_role="body_bold", color=c.ink(lit), align="ctr",
                  anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False, container=pill.id)
    return pill, word


def _tag_w(text: str) -> float:
    return _w1(text, "body_bold", 12) + 0.5


def _needs_block(spec: dict, needs: list[str], by_t: str, w: float):
    """What it takes, under the plate: a card with its label, the date tag at the label's end and the needs in one
    column or two; the tag alone when there are no needs; nothing when there is neither."""
    if not needs and not by_t:
        return {"h": 0.0}
    tag_w = _tag_w(by_t) if by_t else 0.0
    if not needs:
        return {"h": 0.36, "tag_w": tag_w} if tag_w <= w else None
    iw = w - 2 * NPAD
    lab = _label(spec, "needs")
    lab_w = _caps_w(lab)
    if lab_w + (tag_w + 0.3 if by_t else 0.0) > iw:
        return None
    cols = 1 if len(needs) <= 2 else 2
    colw = (iw - 0.24 * (cols - 1)) / cols
    tw = colw - 0.28
    # every need on one line if a readable size allows it, else on two
    npt = next((pt for lines in (1, 2) for pt in (15, 14, 13.5, 13)
                if all(_n(t, "body", pt, tw, 1.15) <= lines for t in needs)), None)
    if npt is None:
        return None
    rows = math.ceil(len(needs) / cols)
    ih = max(_h(t, "body", npt, tw, 1.15) for t in needs)
    return {"h": NPAD + 0.36 + 0.14 + rows * ih + (rows - 1) * 0.1 + NPAD - 0.04, "tag_w": tag_w, "lab": lab, "lab_w": lab_w,
            "cols": cols, "colw": colw, "tw": tw, "npt": npt, "rows": rows, "ih": ih}


def _path_plan(spec: dict):
    """The plate's width, the stones' width and height and the type sizes, or None: the stones zigzag between two
    rows so the path between them is long enough to carry light; 2-4 reasons, up to four needs."""
    text, because, needs, by = _reco(spec)
    nb = len(because)
    if not text or not 2 <= nb <= 4 or len(needs) > 4:
        return None
    by_t = _by_text(spec, by)
    room = _floor(spec) - TOP
    best, key = None, None
    for pw in (4.6, 4.3, 4.0, 3.7, 3.4):
        nd = _needs_block(spec, needs, by_t, pw)
        if nd is None:
            continue
        span = R - pw - APPROACH - L
        sw = (span - (nb - 1) * SAME_GAP / 2) / (1 + (nb - 1) / 2)
        dx = sw / 2 + SAME_GAP / 2
        for beside in (True, False):                # the number beside the words where the stone is wide enough, else above
            tw = sw - 2 * STONE_PAD - (STONE_RING + 0.16 if beside else 0.0)
            if tw < (2.0 if beside else 1.6):
                continue
            for rp in (22, 21, 20, 19, 18, 17, 16, 15, 14, 13):
                if rp > {2: 22, 3: 20}.get(nb, 18):
                    continue
                hs = [_fit(t, "body", rp, tw, 3) for t in because]
                if None in hs:
                    continue
                th = max(hs)
                sh = 2 * STONE_PAD + (max(STONE_RING, th) if beside else STONE_RING + 0.12 + th)
                need = 2 * sh + ROW_GAP
                if need > room:
                    continue
                got = None
                for H in (min(room, need + 0.6), room):
                    ph = H - (nd["h"] + 0.2 if nd["h"] else 0.0)
                    f = textfit.fit(plain(text), "headline", (pw - 2 * PLATE_PAD) * 72, (ph - 2 * PLATE_PAD - 0.46) * 72,
                                    34, 20, 1.08, max_lines=8)
                    if f.fits:
                        got = (H, ph, f.pt)
                        break
                if got is None:
                    continue
                k = rp + 0.45 * got[2]
                if key is None or k > key:
                    best, key = {"text": text, "because": because, "needs": needs, "by": by_t, "nd": nd, "pw": pw,
                                 "sw": sw, "dx": dx, "beside": beside, "tw": tw, "rp": rp, "th": th, "sh": sh,
                                 "need": need, "H": got[0], "ph": got[1], "spt": got[2], "room": room}, k
                break
            if best is not None and best["pw"] == pw:
                break
    return best


@form("recommendation", "path", original="brief", fits=lambda s: _path_plan(s) is not None)
def recommendation_path(spec: dict, ctx: Ctx):
    """The reasons as stepping stones that zigzag from the left toward the recommendation, joined by a path with light
    running along it into the lit destination plate; what it takes and by when sit under the plate. For advice the
    room should see being arrived at, one reason after another."""
    p = _path_plan(spec)
    if p is None:
        return hand_back("recommendation", spec, ctx, "recommendation 'path' holds 2-4 reasons short enough for a stepping "
                         "stone each, up to four needs and a sentence the plate sets at 20pt or more; drawn as a brief")
    rec = ctx.deck.add("recommendation", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    pw, sw, dx, H, ph, nd = p["pw"], p["sw"], p["dx"], p["H"], p["ph"], p["nd"]
    nb = len(p["because"])
    y0 = TOP + max(0.0, (p["room"] - H) * LIFT)
    px0 = R - pw
    # ---- the stones: the first at the top left, then down and up again across the two rows
    sh = min((H - ROW_GAP) / 2, p["sh"] + 0.3)
    ys = y0 + (H - (2 * sh + ROW_GAP)) / 2
    stones, boxes = [], []
    for i, t in enumerate(p["because"]):
        x = L + i * dx
        y = ys if i % 2 == 0 else ys + sh + ROW_GAP
        stone = c.panel(x, y, sw, sh, name=f"Reason {i + 1} Stone")
        on = {"container": stone.id}
        th = _h(t, "body", p["rp"], p["tw"])
        if p["beside"]:
            # the number level with the first line of a long reason, level with the middle of a short one
            if th >= STONE_RING:
                ty = y + (sh - th) / 2
                ry = ty + _mid(p["rp"])
            else:
                ty, ry = y + (sh - th) / 2, y + sh / 2
            ring, num = _numbered_ring(c, x + STONE_PAD + STONE_RING / 2, ry, STONE_RING, i + 1, name=f"Reason {i + 1}",
                                       container=stone.id)
            words = c.text(x + STONE_PAD + STONE_RING + 0.16, ty, p["tw"], th + 0.05, t, name=f"Reason {i + 1} Text",
                           size=p["rp"], min_size=p["rp"], line_spacing=1.15, max_lines=3, **on)
        else:
            block = STONE_RING + 0.12 + p["th"]
            by = y + (sh - block) / 2
            ring, num = _numbered_ring(c, x + STONE_PAD + STONE_RING / 2, by + STONE_RING / 2, STONE_RING, i + 1,
                                       name=f"Reason {i + 1}", container=stone.id)
            words = c.text(x + STONE_PAD, by + STONE_RING + 0.12, p["tw"], p["th"] + 0.05, t, name=f"Reason {i + 1} Text",
                           size=p["rp"], min_size=p["rp"], line_spacing=1.15, max_lines=3, **on)
        stones.append((stone, ring, num, words, x, y))
        boxes.append((x, y, x + sw, y + sh))
    # ---- the destination: the lit plate, and what it takes under it
    plate = feature_panel(c, px0, y0, pw, ph, name="Recommendation Plate")
    pon = {"container": plate.id}
    plabel = _caps(c, px0 + PLATE_PAD, y0 + PLATE_PAD, pw - 2 * PLATE_PAD, _label(spec, "recommend"),
                   name="Recommendation Label", color=WHITE, spacing=1.6, **pon)
    ptick = _fade(c, px0 + PLATE_PAD, y0 + PLATE_PAD + 0.34, 0.62, 0.03, WHITE, 90, 20, name="Recommendation Tick", **pon)
    sentence = c.text(px0 + PLATE_PAD, y0 + PLATE_PAD + 0.46, pw - 2 * PLATE_PAD, ph - 2 * PLATE_PAD - 0.46, p["text"],
                      name="Recommendation", size=p["spt"], min_size=p["spt"], font_role="headline", color=WHITE,
                      accent=HILITE, line_spacing=1.08, anchor="ctr", max_lines=8, **pon)
    boxes.append((px0, y0, R, y0 + ph))
    needs_parts, card, tag = [], None, None
    if nd["h"]:
        ny = y0 + ph + 0.2
        if p["needs"]:
            card = c.panel(px0, ny, pw, nd["h"], name="Needs Card")
            con = {"container": card.id}
            needs_parts.append(_caps(c, px0 + NPAD, ny + NPAD, nd["lab_w"], nd["lab"], name="Needs Label",
                                     color=_caption(c, card.fill), h=0.36, **con))
            if p["by"]:
                tag = _tag(c, R - NPAD - nd["tag_w"], ny + NPAD, nd["tag_w"], p["by"], name="By Tag", **con)
            iy = ny + NPAD + 0.36 + 0.14
            for k, t in enumerate(p["needs"]):
                r_, q = divmod(k, nd["cols"])
                x = px0 + NPAD + q * (nd["colw"] + 0.24)
                yy = iy + r_ * (nd["ih"] + 0.1)
                dot = c.ring(x + 0.08, yy + _mid(nd["npt"]), 0.16, name=f"Need {k + 1} Mark", color=lit, thickness=0.24,
                             role="diagram")[0]
                dot.container = card.id
                words = c.text(x + 0.28, yy, nd["tw"], nd["ih"] + 0.05, t, name=f"Need {k + 1}", size=nd["npt"],
                               min_size=nd["npt"], line_spacing=1.15, max_lines=2, **con)
                needs_parts.append((dot, words))
            boxes.append((px0, ny, R, ny + nd["h"]))
        else:
            tag = _tag(c, px0, ny, nd["tag_w"], p["by"], name="By Tag")
    # ---- the path: out of each stone's end, turning through the gap between the rows into the next stone
    links = []
    for i in range(nb - 1):
        x, y = stones[i][4], stones[i][5]
        nx_, ny_ = stones[i + 1][4], stones[i + 1][5]
        cy, xt = y + sh / 2, x + sw + SAME_GAP / 2
        end = ny_ - 0.06 if i % 2 == 0 else ny_ + sh + 0.06
        path = living.fillet([(x + sw + 0.06, cy), (xt, cy), (xt, end)], radius=0.24)
        links.append((living.link(c, path, name=f"Path {i + 1}", color=lit, width=1.6, tail="triangle"), path))
    lx, ly = stones[-1][4] + sw, stones[-1][5] + sh / 2
    ty = min(max(ly, y0 + 0.5), y0 + ph - 0.5)
    a, b = (lx + 0.06, ly), (px0 - 0.06, ty)
    path = living.Path.line(a, b) if abs(ty - ly) < 0.02 else living.s_curve(a, b, axis="h")
    links.append((living.link(c, path, name="Path Into Plate", color=lit, width=1.8, tail="triangle"), path))
    # ---- motion: the stones one by one, each path drawing on to the next, then the plate it leads to
    for i, (stone, ring, num, words, _x, _y) in enumerate(stones):
        trig = "after"
        m.add(stone, "float_up", trig, dur=460, offset=0.02, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=120, dur=340, scale_from=0.5)
        m.add(num, "fade", "with", delay=180, dur=280)
        m.add(words, "fade", "with", delay=160, dur=380, level="subtle")
        if i < len(links) - 1:
            m.add(links[i][0], "wipe", "with", direction="left", delay=360, dur=420)
    m.add(links[-1][0], "wipe", "after", direction="left", dur=420, level="subtle")
    m.add(plate, "zoom_fade", "with", delay=260, dur=560, scale_from=0.94, level="subtle")
    m.add(plabel, "fade", "with", delay=440, dur=320)
    m.add(ptick, "wipe", "with", direction="left", delay=480, dur=320)
    m.add(sentence, "fade", "with", delay=520, dur=480)
    if card is not None:
        m.add(card, "float_up", m.step, dur=480, offset=0.02)
        m.add(needs_parts[0], "fade", "with", delay=160, dur=320)
        for k, (dot, words) in enumerate(needs_parts[1:]):
            m.add(dot, "zoom_fade", "with", delay=220 + k * 100, dur=320, scale_from=0.4)
            m.add(words, "fade", "with", delay=260 + k * 100, dur=340)
    if tag:
        m.add(tag[0], "zoom_fade", "after" if card is None else "with", delay=0 if card is None else 300, dur=360, scale_from=0.7)
        m.add(tag[1], "fade", "with", delay=80 if card is None else 380, dur=300)
    for i, (_el, path) in enumerate(links):
        if path.length() >= 1.0:
            living.packets(c, m, path, name=f"Path {i + 1} Light", color=lit, size=0.1, tail=2, speed=0.9, rest=1500,
                           delay=1200 + i * 450, t0=0.5, avoid=boxes)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== swot: wheel
SWOT = ("strengths", "weaknesses", "opportunities", "threats")
HELPFUL = {"strengths", "opportunities"}
WHEEL_GAP = 0.6                     # between the wheel and the lists beside it
_QUARTER = {"strengths": (180, 270), "weaknesses": (270, 360), "threats": (0, 90), "opportunities": (90, 180)}


def _swot(spec: dict) -> dict:
    return {k: _strs(spec.get(k)) for k in SWOT}


def _swot_ink(c, key: str, fill: str | None = None) -> str:
    """Helpful lists carry the accent; harmful ones the quiet text colour (never red: a weakness is a fact about
    today, not a failed check)."""
    return c.accent_text if key in HELPFUL else _caption(c, fill)


def _swot_mark(c, x: float, y: float, key: str, *, name: str, container=None):
    """An item's marker: a lit dot where the list helps, an open ring where it harms."""
    if key in HELPFUL:
        fill, eff = living.dot_fill(c, _lit(c))
        return c.shape("ellipse", x, y - 0.05, 0.1, 0.1, name=name, role="diagram", overlap_ok=True, fill_raw=fill,
                       line_raw=NOLINE, effects_raw=eff, container=container)
    el = c.ring(x + 0.055, y, 0.12, name=name, color=c.s["text_muted"], thickness=0.2, role="diagram")[0]
    el.container = container
    return el


def _wheel_plan(spec: dict):
    """The wheel's size, the lists' width and the one type size every item takes, or None: 1-4 items in each list,
    each list no taller than its half of the frame."""
    q = _swot(spec)
    if not all(1 <= len(v) <= 4 for v in q.values()):
        return None
    if any(len(v) != len(spec.get(k) if isinstance(spec.get(k), list) else [spec.get(k)]) for k, v in q.items()):
        return None
    room = _floor(spec) - TOP
    d = min(3.5, room - 0.5)
    side = (CW - d - 2 * WHEEL_GAP) / 2
    half = (room - 0.24) / 2
    tw = side - 0.26
    if max(_caps_w(_label(spec, k), 12, 1.4) for k in SWOT) > side:
        return None
    for pt in (19, 18, 17, 16, 15, 14, 13.5, 13):
        sp = 0.42 * pt / 72
        if any(_n(t, "body", pt, tw, 1.12) > 2 for v in q.values() for t in v):
            continue
        hs = {k: [_h(t, "body", pt, tw, 1.12) for t in v] for k, v in q.items()}
        blocks = {k: 0.4 + sum(h) + sp * (len(h) - 1) for k, h in hs.items()}
        if max(blocks.values()) > half:
            continue
        return {"q": q, "d": d, "side": side, "half": half, "tw": tw, "pt": pt, "sp": sp, "hs": hs, "blocks": blocks,
                "room": room}
    return None


@form("swot", "wheel", original="cross", fits=lambda s: _wheel_plan(s) is not None)
def swot_wheel(spec: dict, ctx: Ctx):
    """A wheel of four quarter arcs round a central Ring, each quarter carrying its letter large, with its items listed
    outside the wheel beside it: what helps lit at the left, what harms quiet at the right. For a SWOT that should read
    as one picture before it reads as four lists."""
    p = _wheel_plan(spec)
    if p is None:
        return hand_back("swot", spec, ctx, "swot 'wheel' holds 1-4 items in each list, short enough to stand beside the "
                         "wheel; drawn as a cross")
    rec = ctx.deck.add("swot", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    d, side, half, pt, sp = p["d"], p["side"], p["half"], p["pt"], p["sp"]
    cx, cy = L + CW / 2, TOP + p["room"] / 2
    lit = _lit(c)
    t = 0.1                                             # the arcs' thickness, as a share of the wheel
    dc = 0.9                                            # the Ring at the centre
    r_in = d / 2 - t * d
    off = (dc / 2 + r_in) / 2 / math.sqrt(2)            # where a letter sits on its quarter's diagonal
    lb = 0.84
    made = []
    for key in SWOT:
        a0, a1 = _QUARTER[key]
        helps = key in HELPFUL
        arc = c.arc(cx, cy, d, a0 + 2.5, a1 - 2.5, name=f"{key.capitalize()} Arc", color=lit if helps else c.s["text_secondary"],
                    thickness=t, alpha=None if helps else 55)
        sx = -1 if key in ("strengths", "opportunities") else 1
        sy = -1 if key in ("strengths", "weaknesses") else 1
        word = _label(spec, key)
        letter = c.text(cx + sx * off - lb / 2, cy + sy * off - lb / 2, lb, lb, plain(word)[:1].upper(),
                        name=f"{key.capitalize()} Letter", size=40, font_role="headline",
                        color=c.accent_text if helps else c.s["text_secondary"], align="ctr", anchor="ctr", line_spacing=1.0,
                        fit=False, autofit=False, balance=False)
        # the list beside its quarter: at the left of the wheel for strengths and opportunities, at the right for the rest
        x = L if sx < 0 else cx + d / 2 + WHEEL_GAP
        # the two lists of a half start on one line, the taller of them centred on the half
        pair = ("strengths", "weaknesses") if sy < 0 else ("opportunities", "threats")
        block = max(p["blocks"][k] for k in pair)
        y = (TOP if sy < 0 else TOP + half + 0.24) + (half - block) / 2
        name = _caps(c, x, y, side, word, name=f"{key.capitalize()} Word", color=_swot_ink(c, key), size=12, h=0.26)
        rule = _fade(c, x, y + 0.31, min(side, 1.2), 0.02, lit if helps else c.s["text_muted"], 80, 0,
                     name=f"{key.capitalize()} Rule")
        iy = y + 0.4
        items = []
        for k, txt in enumerate(p["q"][key]):
            hh = p["hs"][key][k]
            mark = _swot_mark(c, x, iy + 0.54 * textfit.first_line_pt(pt, 1.12) / 72, key, name=f"{key.capitalize()} {k + 1} Mark")
            words = c.text(x + 0.26, iy, p["tw"], hh + 0.05, txt, name=f"{key.capitalize()} {k + 1}", size=pt, min_size=pt,
                           line_spacing=1.12, max_lines=2)
            items.append((mark, words))
            iy += hh + sp
        made.append((arc, letter, name, rule, items))
    hub = c.ring(cx, cy, dc, name="Centre Ring", role="ring")[0]
    # ---- motion: the Ring lands, then each quarter turns in with its letter and its list, in reading order
    m.add(hub, "zoom_fade", "after", dur=480, scale_from=0.5)
    for j, (arc, letter, name, rule, items) in enumerate(made):
        dl = j * 200
        m.add(arc, "wheel", "after" if j == 0 else "with", delay=dl, dur=560, level="subtle")
        m.add(letter, "zoom_fade", "with", delay=dl + 200, dur=380, scale_from=0.6, level="subtle")
        m.add(name, "fade", "with", delay=dl + 260, dur=320)
        m.add(rule, "wipe", "with", direction="left", delay=dl + 300, dur=320)
        for k, (mk, words) in enumerate(items):
            m.add(mk, "zoom_fade", "with", delay=dl + 340 + k * 70, dur=300, scale_from=0.4)
            m.add(words, "fade", "with", delay=dl + 360 + k * 70, dur=340)
    living.halo(c, m, hub, color=lit, pad=0.08, delay=600, period=3600)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== gap: ladder
FLAG_ROOM = 0.46                    # the flag's height over the top step
_LADDER_TIERS = ((20, 14.5), (19, 14), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13, 11.5))


def _lvl(v):
    try:
        return min(5.0, max(0.0, float(v)))
    except (TypeError, ValueError):
        return None


def _gaps(spec: dict) -> list[dict]:
    out = []
    for g in spec.get("gaps") or []:
        if not isinstance(g, dict) or not str(g.get("label") or "").strip():
            continue
        now, tgt = _lvl(g.get("now")), _lvl(g.get("target"))
        if now is None:
            continue
        out.append({"label": str(g["label"]).strip(), "now": now, "target": now if tgt is None else tgt,
                    "note": str(g.get("note") or "").strip()})
    return out


def _scale(spec: dict) -> list[str]:
    return _strs(spec.get("scale"))[:6]


def _flag(c, x: float, base: float, *, name: str, color: str, h: float = 0.42, container=None) -> list:
    """The target's flag: a thin pole standing on `base` and a pennant at its head, pointing on up the stairs."""
    pole = c.shape("rect", x - 0.013, base - h, 0.026, h, name=f"{name} Pole", role="diagram", overlap_ok=True,
                   fill_raw=fx.linear([(c.s["text"], 0, 90), (c.s["text"], 100, 60)], 90), line_raw=NOLINE, effects_raw="")
    pole.container = container
    pw_, ph_ = 0.2, 0.15
    W, H = _emu(pw_), _emu(ph_)
    pen = c.custom_shape(x + 0.013, base - h, pw_, ph_,
                         f'<a:path w="{W}" h="{H}"><a:moveTo><a:pt x="0" y="0"/></a:moveTo><a:lnTo><a:pt x="{W}" y="{H // 2}"/>'
                         f'</a:lnTo><a:lnTo><a:pt x="0" y="{H}"/></a:lnTo><a:close/></a:path>',
                         name=f"{name} Pennant", role="diagram", fill_raw=fx.shade_fill(color), line_raw=NOLINE)
    pen.container = container
    return [pole, pen]


def _ladder_plan(spec: dict):
    """The cards' width, the staircase's height and the type sizes, or None: 2-4 dimensions in whole steps with the
    target at or above today, notes on all or none, and a scale that names the ends, the five steps, or all six."""
    gs, scale = _gaps(spec), _scale(spec)
    n = len(gs)
    if not 2 <= n <= 4 or n != len(spec.get("gaps") or []) or len(scale) not in (0, 2, 5, 6):
        return None
    if any(abs(g[k] - round(g[k])) > 0.01 for g in gs for k in ("now", "target")) or any(g["target"] < g["now"] for g in gs):
        return None
    notes = [bool(g["note"]) for g in gs]
    if any(notes) != all(notes):
        return None
    room = _floor(spec) - TOP
    gut = 0.0
    if scale:
        gut = max(_w1(s, "body", 10.5) for s in scale) + 0.32
        if gut > 1.6:
            return None
    legend_h = 0.44
    cw = (CW - gut - GAP * (n - 1)) / n
    pad = 0.3 if n <= 3 else 0.26
    iw = cw - 2 * pad
    pos = iw / 6                                        # the ground and the five steps
    if pos < 0.33:
        return None
    for lpt, npt in _LADDER_TIERS[{2: 0, 3: 1, 4: 3}[n]:]:
        if max(_n(g["label"], "body_semibold", lpt, iw, 1.1) for g in gs) > 2 or \
                (notes[0] and max(_n(g["note"], "body", npt, iw, 1.2) for g in gs) > 3):
            continue
        lh = max(_h(g["label"], "body_semibold", lpt, iw, 1.1) for g in gs)
        nh = max(_h(g["note"], "body", npt, iw, 1.2) for g in gs) if notes[0] else 0.0
        text_h = lh + (0.06 + nh if notes[0] else 0.0)
        stair = min(room - legend_h - 2 * pad - text_h - 0.2 - FLAG_ROOM, 2.3, iw * 0.8)
        if stair < (1.4 if scale else 1.1):
            continue
        ch = 2 * pad + text_h + 0.2 + FLAG_ROOM + stair
        return {"gs": gs, "scale": scale, "n": n, "gut": gut, "legend_h": legend_h, "cw": cw, "pad": pad, "iw": iw,
                "pos": pos, "lpt": lpt, "npt": npt, "lh": lh, "nh": nh, "notes": notes[0], "stair": stair, "ch": ch,
                "room": room, "total": legend_h + ch}
    return None


@form("gap", "ladder", original="tracks", fits=lambda s: _ladder_plan(s) is not None)
def gap_ladder(spec: dict, ctx: Ctx):
    """A small staircase of five steps for each dimension: a marker on the step it stands on today, a flag planted on
    the target step and the steps still to climb lit between them. Suits two to four dimensions scored in whole steps,
    where the climb ahead is the message."""
    p = _ladder_plan(spec)
    if p is None:
        return hand_back("gap", spec, ctx, "gap 'ladder' holds 2-4 dimensions scored in whole steps, with targets at or "
                         "above today and notes on all or none; drawn as tracks")
    rec = ctx.deck.add("gap", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    gs, n, cw, pad, iw, pos, stair = p["gs"], p["n"], p["cw"], p["pad"], p["iw"], p["pos"], p["stair"]
    lit, quiet, muted = _lit(c), c.s["text_secondary"], c.s["text_muted"]
    y0 = TOP + max(0.0, (p["room"] - p["total"]) * LIFT)
    cy0 = y0 + p["legend_h"]
    base = cy0 + p["ch"] - pad                          # the ground every staircase stands on
    dd = min(0.26, pos * 0.6)
    # ---- the legend: the marker for today and the flag for the target, each with its word
    legend = []
    lx, ly = L, y0 + 0.16
    fill = c.s["text"]
    legend.append(c.shape("ellipse", lx, ly - 0.09, 0.18, 0.18, name="Legend Now", role="decor", fill=fill, overlap_ok=True,
                          effects_raw=""))
    w_ = _w1(_label(spec, "now"), "body", 11) + 0.08
    legend.append(c.text(lx + 0.27, ly - 0.12, w_, 0.24, _label(spec, "now"), name="Legend Now Label", size=11,
                         color=_backdrop_ink(c), anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False))
    fx0 = lx + 0.27 + w_ + 0.36
    legend += _flag(c, fx0, ly + 0.13, name="Legend Target", color=lit, h=0.3)
    w_ = _w1(_label(spec, "target"), "body", 11) + 0.08
    legend.append(c.text(fx0 + 0.3, ly - 0.12, w_, 0.24, _label(spec, "target"), name="Legend Target Label", size=11,
                         color=_backdrop_ink(c), anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False))
    # ---- the scale, once, beside the first staircase: a word level with each step it names
    scale_els = []
    if p["scale"]:
        sc = p["scale"]
        at = {0: 0, 1: 5} if len(sc) == 2 else {j: j + (1 if len(sc) == 5 else 0) for j in range(len(sc))}
        for j, s in enumerate(sc):
            yy = base - at[j] / 5 * stair
            scale_els.append(c.text(L, yy - 0.13, p["gut"] - 0.18, 0.26, s, name=f"Scale Step {at[j]}", size=10.5,
                                    color=_backdrop_ink(c), align="r", anchor="ctr", max_lines=1, fit=False, autofit=False,
                                    balance=False))
    r_top = {"adj1": int(min(50000, 0.05 / max(0.01, pos - 0.06) * 100000)), "adj2": 0}
    made = []
    for i, g in enumerate(gs):
        x = L + p["gut"] + i * (cw + GAP)
        card = c.panel(x, cy0, cw, p["ch"], name=f"Ladder {i + 1}")
        on = {"container": card.id}
        now, tgt = int(round(g["now"])), int(round(g["target"]))
        label = c.text(x + pad, cy0 + pad, iw, p["lh"] + 0.05, g["label"], name=f"Ladder {i + 1} Label", size=p["lpt"],
                       min_size=p["lpt"], font_role="body_semibold", line_spacing=1.1, max_lines=2, **on)
        note = c.text(x + pad, cy0 + pad + p["lh"] + 0.06, iw, p["nh"] + 0.05, g["note"], name=f"Ladder {i + 1} Note",
                      size=p["npt"], min_size=p["npt"], color=c.s["text_secondary"], line_spacing=1.2, max_lines=3, **on) \
            if g["note"] else None
        ground = _hairline(c, x + pad, base + 0.02, iw, name=f"Ladder {i + 1} Ground", alpha=60, container=card.id)
        steps = []
        for k in range(1, 6):
            hk = stair * k / 5
            sx, sw_ = x + pad + k * pos + 0.03, pos - 0.06
            if k <= now:
                f_, l_, state = fx.linear([(quiet, 0, 40 if c.dark else 30), (quiet, 100, 24 if c.dark else 18)], 90), NOLINE, "now"
            elif k <= tgt:
                f_, l_, state = fx.linear([(lit, 0, None), (lit, 100, 72)], 90), NOLINE, "climb"
            else:
                f_, l_, state = (fx.linear([(muted, 0, 16), (muted, 100, 5)], 90),
                                 c.line_xml(muted, 0.75, dash="sysDash", alpha=60), "rest")
            el = c.shape("round2SameRect", sx, base - hk, sw_, hk, name=f"Ladder {i + 1} Step {k}", role="diagram",
                         overlap_ok=True, adj=r_top, fill_raw=f_, line_raw=l_, effects_raw="",
                         descr=f"{plain(g['label'])}: now {now}, target {tgt}" if k == 1 else "", **on)
            steps.append((el, state))
        top_now = base - stair * now / 5
        top_tgt = base - stair * tgt / 5
        # already at the target: one mark, centred on the step, the flag planted in the marker (as the tracks close
        # the dot inside the target's Ring), never the two side by side on one narrow step
        mx = x + pad + now * pos + pos / 2
        fxp = x + pad + tgt * pos + pos / 2
        fh_ = FLAG_ROOM - 0.04 + (0.06 if tgt == now else 0.0)    # the pennant flies clear over the marker
        flag = _flag(c, fxp, top_tgt - 0.02, name=f"Ladder {i + 1} Flag", color=lit, h=fh_, container=card.id)
        marker = c.shape("ellipse", mx - dd / 2, top_now - dd - 0.03, dd, dd, name=f"Ladder {i + 1} Now", role="diagram",
                         fill=c.s["text"], overlap_ok=True, container=card.id,
                         descr=f"{plain(g['label'])}: now {now}, target {tgt}")
        made.append((card, label, note, ground, steps, marker, flag, now, tgt))
    # ---- motion: the legend and scale, then each staircase: the steps climbed, the marker, the climb lit, the flag
    m.stagger(legend + scale_els, "fade", first="after", gap=40, dur=300)
    for i, (card, label, note, ground, steps, marker, flag, now, tgt) in enumerate(made):
        dl = i * 160
        m.add(card, "float_up", "after" if i == 0 else "with", delay=dl, dur=500, offset=0.02)
        m.add(label, "fade", "with", delay=dl + 140, dur=340)
        m.add(note, "fade", "with", delay=dl + 200, dur=340)
        m.add(ground, "wipe", "with", direction="left", delay=dl + 200, dur=360)
        for k, (el, state) in enumerate(steps):
            if state == "now":
                m.add(el, "wipe", "with", direction="bottom", delay=dl + 260 + k * 70, dur=300)
            elif state == "rest":
                m.add(el, "fade", "with", delay=dl + 300, dur=320)
        m.add(marker, "zoom_fade", "with", delay=dl + 300 + now * 70, dur=360, scale_from=0.4, level="subtle")
        for k, (el, state) in enumerate(steps):
            if state == "climb":
                m.add(el, "wipe", "with", direction="bottom", delay=dl + 480 + now * 70 + (k - now) * 110, dur=320,
                      level="subtle")
        m.add(flag[0], "wipe", "with", direction="bottom", delay=dl + 560 + tgt * 90, dur=300, level="subtle")
        m.add(flag[1], "zoom_fade", "with", delay=dl + 760 + tgt * 90, dur=300, scale_from=0.3, level="subtle")
    # one step keeps breathing: the top of the climb with the furthest to go (the first, on a tie)
    far = max(range(len(made)), key=lambda i: (made[i][8] - made[i][7], -i))
    steps, now, tgt = made[far][4], made[far][7], made[far][8]
    if tgt > now:
        el = steps[tgt - 1][0]
        living.halo(c, m, el, color=lit, prst="roundRect", adj=_round(el.w, el.h, 0.06), pad=0.04, delay=1500 + far * 160,
                    period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== battlecard: sheet
_BATTLE = {"against": "Against", "win": "Where we win", "watch": "Where they push back",
           "ask": "Questions to ask", "proof": "Proof"}
COL_W = 3.0                         # the lit column at the left of the sheet
COL_PAD = 0.32
SEC_LAB = 1.45                      # a section's label column
SEC_PAD = 0.14                      # above and below a section's lines
MW = 0.38                           # the marker column beside a section's lines


def _battle(spec: dict) -> dict:
    return {"against": plain(str(spec.get("against") or "")).strip(), "win": _strs(spec.get("win")),
            "watch": _strs(spec.get("watch")), "ask": _strs(spec.get("ask")),
            "proof": str(spec.get("proof") or "").strip(), "lab": _labels(spec)}


def _word(b: dict, key: str) -> str:
    return plain(str(b["lab"].get(key) or _BATTLE[key]))


def _sheet_plan(spec: dict):
    """The lit column's type sizes and each section's rows, or None: 2-4 wins, 1-4 pushbacks and questions, lines of
    up to three lines in a column of two, and the alternative's name on three lines at most."""
    b = _battle(spec)
    if not b["against"] or not (2 <= len(b["win"]) <= 4 and 1 <= len(b["watch"]) <= 4 and 1 <= len(b["ask"]) <= 4):
        return None
    # the lit column's shadow falls on a source line set right under it (brief look): stop the sheet a little higher
    room = _floor(spec) - TOP - (0.16 if spec.get("source") else 0.0)
    ciw = COL_W - 2 * COL_PAD
    if _caps_w(_word(b, "against")) > ciw or (b["proof"] and _caps_w(_word(b, "proof"), 10.5) > ciw):
        return None
    # the name as large as the column allows with the proof under it: three lines of name at most, six of proof
    col = None
    for name_pt in (32, 30, 28, 26, 24, 22, 20):
        if _n(b["against"], "headline", name_pt, ciw, 1.05) > 3:
            continue
        name_h = _h(b["against"], "headline", name_pt, ciw, 1.05)
        for pp in ((15, 14, 13) if b["proof"] else (14,)):
            if b["proof"] and _n(b["proof"], "body", pp, ciw, 1.2) > 6:
                continue
            ph = 0.3 + 0.22 + _h(b["proof"], "body", pp, ciw, 1.2) if b["proof"] else 0.0
            col_need = COL_PAD + 0.26 + 0.16 + name_h + (0.4 + ph if b["proof"] else 0.0) + COL_PAD
            if col_need <= room:
                col = (name_pt, name_h, pp, ph, col_need)
                break
        if col:
            break
    if col is None:
        return None
    name_pt, name_h, pp, ph, col_need = col
    sx0 = L + COL_W + 0.36
    ix0 = sx0 + SEC_LAB + 0.2
    iw = R - 0.3 - ix0
    labs = {k: min(2, _n(_word(b, k).upper(), "body_semibold", 11, SEC_LAB, 1.1)) for k in ("win", "watch", "ask")}
    if any(_n(_word(b, k).upper(), "body_semibold", 11, SEC_LAB, 1.1) > 2 for k in labs):
        return None
    n_lines = sum(len(b[k]) for k in ("win", "watch", "ask"))
    for pt in (19, 18, 17, 16, 15, 14, 13.5, 13):
        if pt > (19 if n_lines <= 5 else 17 if n_lines <= 8 else 16):
            continue
        secs, ok = {}, True
        for key in ("win", "watch", "ask"):
            items = b[key]
            cols = 1 if len(items) == 1 else 2
            colw = (iw - 0.36 * (cols - 1)) / cols
            tw = colw - MW
            role = "body_semibold" if key == "win" else "body"
            hs = [_fit(t, role, pt, tw, 3) for t in items]
            if None in hs:
                ok = False
                break
            rows = [max(hs[r * cols:(r + 1) * cols]) for r in range(math.ceil(len(items) / cols))]
            body = sum(rows) + 0.12 * (len(rows) - 1)
            secs[key] = {"cols": cols, "colw": colw, "tw": tw, "role": role, "rows": rows, "body": body,
                         "h": max(body, 0.2 + 0.19 * labs[key]) + 2 * SEC_PAD}
        if not ok:
            continue
        need = sum(s["h"] for s in secs.values()) + 0.2
        if max(need, col_need) > room:
            continue
        return {"b": b, "room": room, "ciw": ciw, "name_pt": name_pt, "name_h": name_h, "pp": pp, "ph": ph,
                "col_need": col_need, "sx0": sx0, "ix0": ix0, "iw": iw, "pt": pt, "secs": secs, "need": need, "labs": labs}
    return None


@form("battlecard", "sheet", original="zones", fits=lambda s: _sheet_plan(s) is not None)
def battlecard_sheet(spec: dict, ctx: Ctx):
    """The battlecard as one card: a narrow lit column at the left names the alternative, with the proof at its foot,
    and ruled sections fill the rest with where we win, where they push back and what to ask. For a seller who wants
    the whole brief on one page they can glance at."""
    p = _sheet_plan(spec)
    if p is None:
        return hand_back("battlecard", spec, ctx, "battlecard 'sheet' holds lines of up to three lines in columns of two "
                         "and the alternative's name on three lines at most; drawn as zones")
    rec = ctx.deck.add("battlecard", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    b, secs = p["b"], p["secs"]
    lit = _lit(c)
    H = min(p["room"], max(p["need"], p["col_need"]) + 0.45)
    y0 = TOP + max(0.0, (p["room"] - H) * LIFT)
    sheet = c.panel(L, y0, CW, H, name="Battle Sheet")
    son = {"container": sheet.id}
    col = feature_panel(c, L, y0, COL_W, H, name="Against Column", overlap_ok=True)
    col.container = sheet.id
    con = {"container": col.id}
    # ---- the lit column: who we are up against, and the proof at its foot
    x = L + COL_PAD
    clab = _caps(c, x, y0 + COL_PAD, p["ciw"], _word(b, "against"), name="Against Label", color=WHITE, size=11, h=0.26, **con)
    ctick = _fade(c, x, y0 + COL_PAD + 0.32, 0.6, 0.03, WHITE, 90, 20, name="Against Tick", **con)
    cname = c.text(x, y0 + COL_PAD + 0.42, p["ciw"], p["name_h"] + 0.06, b["against"], name="Against Name", size=p["name_pt"],
                   min_size=p["name_pt"], font_role="headline", color=WHITE, line_spacing=1.05, max_lines=3, **con)
    proof = []
    if b["proof"]:
        py = y0 + H - COL_PAD - p["ph"]
        th = p["ph"] - 0.52
        proof = [_hairline(c, x, py + 0.06, p["ciw"], name="Proof Rule", color=WHITE, alpha=45, container=col.id),
                 _caps(c, x, py + 0.24, p["ciw"], _word(b, "proof"), name="Proof Label", color=WHITE, size=10.5, h=0.22, **con),
                 c.text(x, py + 0.52, p["ciw"], th + 0.05, b["proof"], name="Proof", size=p["pp"], min_size=p["pp"],
                        color=WHITE, line_spacing=1.2, max_lines=5, **con)]
    # ---- the ruled sections: each its label at the left and its lines in a column or two, their marks beside them
    spare = H - 0.2 - sum(s["h"] for s in secs.values())
    add = spare / 3
    sy = y0 + 0.1
    sections, rules = [], []
    inks = {"win": c.accent_text, "watch": _caption(c, sheet.fill), "ask": c.accent_text}
    for j, key in enumerate(("win", "watch", "ask")):
        s = secs[key]
        hh = s["h"] + add
        if j:
            rules.append(_hairline(c, p["sx0"], sy, R - 0.3 - p["sx0"], name=f"{key.title()} Rule", alpha=55, container=sheet.id))
        by = sy + (hh - s["body"]) / 2
        lab = _caps(c, p["sx0"], by, SEC_LAB, _word(b, key), name=f"{key.title()} Label", color=inks[key], size=11,
                    h=0.2 + 0.19 * p["labs"][key], anchor="t", lines=2, **son)
        lines, ry = [], by
        for r_, rh in enumerate(s["rows"]):
            for q in range(s["cols"]):
                k = r_ * s["cols"] + q
                if k >= len(b[key]):
                    break
                ix = p["ix0"] + q * (s["colw"] + 0.36)
                my = ry + _mid(p["pt"])
                if key == "win":
                    marks = [_dot(c, ix + 0.12, my, 0.2, name=f"Win {k + 1} Mark", color=lit, solid=True, container=sheet.id)]
                elif key == "watch":
                    marks = [_dot(c, ix + 0.12, my, 0.2, name=f"Watch {k + 1} Mark", color=c.s["text_muted"],
                                  container=sheet.id)]
                else:
                    ring = c.ring(ix + 0.15, my, 0.3, name=f"Ask {k + 1} Ring", color=lit, thickness=0.1, role="diagram")[0]
                    ring.container = sheet.id
                    num = c.text(ix, my - 0.15, 0.3, 0.3, str(k + 1), name=f"Ask {k + 1} Number", size=10.5,
                                 font_role="body_bold", align="ctr", anchor="ctr", color=c.s["text"], fit=False,
                                 autofit=False, balance=False, container=ring.id)
                    marks = [ring, num]
                txt = _cell(c, ix + MW, ry, s["tw"], rh + 0.05, b[key][k], name=f"{key.title()} {k + 1}", size=p["pt"],
                            min_size=p["pt"], font_role=s["role"], color=c.s["text"], max_lines=3, **son)
                lines.append((marks, txt))
            ry += rh + 0.12
        sections.append((lab, lines))
        sy += hh
    # ---- motion: the sheet, the lit column and its name, then the sections from the top, the wins as the build
    m.add(sheet, "float_up", "after", dur=520, offset=0.02)
    m.add(col, "zoom_fade", "with", delay=160, dur=560, scale_from=0.96, level="subtle")
    m.add(clab, "fade", "with", delay=320, dur=320)
    m.add(ctick, "wipe", "with", direction="left", delay=360, dur=320)
    m.add(cname, "fade", "with", delay=400, dur=420, level="subtle")
    for j, e in enumerate(proof):
        m.add(e, "wipe" if j == 0 else "fade", "with", delay=560 + j * 80, dur=380, **({"direction": "left"} if j == 0 else {}))
    for j, (lab, lines) in enumerate(sections):
        trig = "after" if j == 0 else m.step
        if j:
            m.add(rules[j - 1], "wipe", trig, direction="left", dur=380)
        m.add(lab, "fade", "after" if j == 0 else "with", delay=0 if j == 0 else 120, dur=320)
        for k, (marks, txt) in enumerate(lines):
            for e in marks:
                m.add(e, "zoom_fade", "with", delay=120 + k * 110, dur=320, scale_from=0.4, level="subtle" if j == 0 else "standard")
            m.add(txt, "fade", "with", delay=140 + k * 110, dur=380, level="subtle" if j == 0 else "standard")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== harvey: meters
SEGS = 4                            # a score runs 0-4: none, a quarter, a half, three quarters, full
SEG_GAP = 0.05
_HSCALE = {"none": "None", "full": "Full"}


def _score(v) -> int:
    try:
        return max(0, min(4, int(round(float(v)))))
    except (TypeError, ValueError):
        return 0


def _harvey(spec: dict):
    vendors = [plain(str(v)).strip() for v in (spec.get("vendors") or []) if str(v).strip()]
    caps = []
    for it in spec.get("capabilities") or []:
        if isinstance(it, dict) and str(it.get("label") or "").strip():
            sc = list(it.get("scores") or []) if isinstance(it.get("scores"), (list, tuple)) else []
            caps.append({"label": str(it["label"]).strip(), "scores": [_score(sc[k]) if k < len(sc) else 0
                                                                      for k in range(len(vendors))], "given": len(sc)})
    hl = spec.get("highlight")
    hl = hl - 1 if isinstance(hl, int) and not isinstance(hl, bool) and 1 <= hl <= len(vendors) else None
    return vendors, caps, hl


def _meter(c, x: float, y: float, w: float, h: float, score: int, *, name: str, color: str, alt: str = "",
           role: str = "diagram", gap: float = SEG_GAP, soft: bool = False) -> list:
    """A short meter of four segments, filled from the left one segment for each quarter of the score: the track is
    quiet with a fine edge, the filled part shaded in `color` (held back a little where `soft`, for the options that
    are not ours)."""
    muted = c.s["text_muted"]
    track = _segments(c, x, y, w, h, SEGS, gap, name=f"{name} Track",
                      fill_raw=fx.linear([(muted, 0, 22 if c.dark else 16), (muted, 100, 10 if c.dark else 7)], 90),
                      line_raw=_edge(muted, 45, 0.5), descr=alt)
    track.role = role
    out = [track]
    if score > 0:
        sw = (w - gap * (SEGS - 1)) / SEGS
        fw = score * sw + (score - 1) * gap
        fill = _segments(c, x, y, fw, h, score, gap, name=f"{name} Fill",
                         fill_raw=fx.linear([(color, 0, 62), (color, 100, 46)] if soft else
                                            [(color, 0, None), (color, 100, 80)], 90), line_raw=NOLINE)
        fill.role = role
        out.append(fill)
    return out


LG_M, LG_GAP = 0.42, 0.12           # the legend's small meters and the air between them


def _meters_legend_w(spec: dict) -> float:
    lab = _labels(spec)
    words = [plain(str(lab.get(k) or _HSCALE[k])) for k in ("none", "full")]
    return sum(_w1(w, "body", 11) + 0.06 for w in words) + 0.24 + 5 * LG_M + 4 * LG_GAP


def _meters_plan(spec: dict):
    """The label column, the vendor columns, the row height and the type sizes, or None: 2-5 vendors, 3-8
    capabilities each scored for every vendor, names on two lines at most. The legend takes the corner over the
    labels, so the rows have the whole height."""
    vendors, caps, hl = _harvey(spec)
    n_v, n_r = len(vendors), len(caps)
    if not (2 <= n_v <= 5 and 3 <= n_r <= 8) or len(spec.get("vendors") or []) != n_v \
            or len(spec.get("capabilities") or []) != n_r or any(cp["given"] != n_v for cp in caps):
        return None
    legend = spec.get("legend", True) is not False
    lg_w = _meters_legend_w(spec) if legend else 0.0
    room = _floor(spec) - TOP
    for pt, low in ((19, 0.8), (18, 0.74), (17, 0.66), (16, 0.58), (15, 0.5), (14, 0.44), (13, 0.4)):
        if pt > {3: 19, 4: 18, 5: 17, 6: 16}.get(n_r, 15):
            continue
        need = max(_w1(cp["label"], "body_semibold", pt) for cp in caps) + 0.4
        lw = min(max(2.8, lg_w + 0.3, need), 4.6)
        if CW - lw < n_v * 1.5 or lg_w + 0.3 > lw:
            continue
        cw = (CW - lw) / n_v
        vp = next((v for v in (16, 15, 14, 13, 12) if v <= pt + 2 and all(_fit(x, "body_semibold", v, cw - 0.36, 2, 1.0) is not None
                                                                      for x in vendors)), None)
        if vp is None or any(_fit(cp["label"], "body_semibold", pt, lw - 0.4, 2) is None for cp in caps):
            continue
        hh = max(_h(x, "body_semibold", vp, cw - 0.36, 1.0) for x in vendors) + 0.36
        tall = max(_h(cp["label"], "body_semibold", pt, lw - 0.4) for cp in caps)
        rh = min(0.86, (room - hh) / n_r)
        if rh < max(low, tall + 0.14):
            continue
        mw = min(cw - 0.6, 2.2)
        mh = max(0.15, min(0.22, rh * 0.28))
        return {"vendors": vendors, "caps": caps, "hl": hl, "legend": legend, "room": room, "pt": pt, "vp": vp, "lw": lw,
                "cw": cw, "hh": hh, "rh": rh, "mw": mw, "mh": mh}
    return None


@form("harvey", "meters", original="grid", fits=lambda s: _meters_plan(s) is not None)
def harvey_meters(spec: dict, ctx: Ctx):
    """A row for each capability and a column for each option, every score a short segmented meter filled by quarters
    from none to full; our column of meters is lit and our name stands on a tag. For a comparison read across a row,
    where lengths are quicker to compare than balls."""
    p = _meters_plan(spec)
    if p is None:
        return hand_back("harvey", spec, ctx, "harvey 'meters' holds 2-5 options and 3-8 capabilities, each scored for "
                         "every option, with names on two lines at most; drawn as the grid")
    rec = ctx.deck.add("harvey", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    vendors, caps, hl, lw, cw, hh, rh = p["vendors"], p["caps"], p["hl"], p["lw"], p["cw"], p["hh"], p["rh"]
    n_v, n_r = len(vendors), len(caps)
    total = hh + rh * n_r
    y0 = TOP + max(0.0, (p["room"] - total) * LIFT)
    ry = y0 + hh
    lit = _lit(c)
    quiet = c.s["text_secondary"] if hl is not None else lit          # what is not ours stays unlit
    xs = [L + lw + cw * (k + 0.5) for k in range(n_v)]
    # ---- the names over the columns: ours on a tag in the brand's fill
    heads = []
    for k, v in enumerate(vendors):
        vh = _h(v, "body_semibold", p["vp"], cw - 0.36, 1.0)
        if k == hl:
            tw = min(cw - 0.16, max(_w1(ln, "body_semibold", p["vp"]) for ln in
                                    textfit.wrap(plain(v), "body_semibold", p["vp"], (cw - 0.36) * 72)) + 0.44)
            th = vh + 0.16
            pill = c.shape("roundRect", xs[k] - tw / 2, ry - 0.14 - th, tw, th, name=f"Vendor {k + 1} Tag", role="panel",
                           fill=c.s["brand"], adj=_round(tw, th, min(th / 2, 0.2)), overlap_ok=True)
            heads += [pill, _cell(c, xs[k] - tw / 2, ry - 0.14 - th, tw, th, v, name=f"Vendor {k + 1}", size=p["vp"],
                                  min_size=p["vp"], font_role="body_semibold", align="ctr", anchor="ctr", max_lines=2,
                                  line_spacing=1.0, color=c.ink(c.s["brand"]), balance=False, container=pill.id)]
        else:
            heads.append(_cell(c, xs[k] - cw / 2 + 0.18, y0, cw - 0.36, hh - 0.22, v, name=f"Vendor {k + 1}", size=p["vp"],
                               min_size=p["vp"], font_role="body_semibold", align="ctr", anchor="b", max_lines=2,
                               line_spacing=1.0, color=c.s["text"], balance=False))
    rows = []
    for i, cp in enumerate(caps):
        y = ry + i * rh
        rule = _hairline(c, L, y, CW, name=f"Row {i + 1} Rule", alpha=55)
        label = _cell(c, L, y + 0.04, lw - 0.4, rh - 0.08, cp["label"], name=f"Capability {i + 1}", size=p["pt"],
                      min_size=p["pt"], font_role="body_semibold", anchor="ctr", max_lines=2, balance=False)
        meters = []
        for k in range(n_v):
            s = cp["scores"][k]
            meters.append(_meter(c, xs[k] - p["mw"] / 2, y + rh / 2 - p["mh"] / 2, p["mw"], p["mh"], s,
                                 name=f"Row {i + 1} Meter {k + 1}", color=lit if (hl is None or k == hl) else quiet,
                                 alt=f"{vendors[k]}, {plain(cp['label'])}: {s} of 4", soft=hl is not None and k != hl))
        rows.append((rule, label, meters))
    closing = _hairline(c, L, ry + n_r * rh, CW, name="Closing Rule", alpha=55)
    # ---- the legend, in the corner over the labels: none to full, the five readings a meter can give
    legend = []
    if p["legend"]:
        lab = _labels(spec)
        words = [plain(str(lab.get(k) or _HSCALE[k])) for k in ("none", "full")]
        ly = ry - 0.14 - 0.26
        w0 = _w1(words[0], "body", 11) + 0.06
        legend.append(c.text(L, ly, w0, 0.26, words[0], name="Legend None", size=11, color=_backdrop_ink(c), anchor="ctr",
                             max_lines=1, fit=False, autofit=False, balance=False))
        bx = L + w0 + 0.12
        for s in range(5):
            legend += _meter(c, bx + s * (LG_M + LG_GAP), ly + 0.13 - 0.055, LG_M, 0.11, s, name=f"Legend Meter {s}",
                             color=lit, role="decor", gap=0.03)
        tx = bx + 5 * LG_M + 4 * LG_GAP + 0.12
        legend.append(c.text(tx, ly, _w1(words[1], "body", 11) + 0.06, 0.26, words[1], name="Legend Full", size=11,
                             color=_backdrop_ink(c), anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False))
    # ---- motion: the names and the legend, then each row with its meters filling left to right; ours carry the build
    m.stagger(heads + legend, "fade", first="after", gap=50, dur=340)
    for i, (rule, label, meters) in enumerate(rows):
        dl = i * 100
        m.add(rule, "wipe", "after" if i == 0 else "with", direction="left", delay=dl, dur=420)
        m.add(label, "fade", "with", delay=dl + 60, dur=360)
        for k, parts in enumerate(meters):
            m.add(parts[0], "fade", "with", delay=dl + 140 + k * 50, dur=300)
            if len(parts) > 1:
                m.add(parts[1], "wipe", "with", direction="left", delay=dl + 200 + k * 50, dur=380,
                      level="subtle" if (hl is None or k == hl) else "standard")
    m.add(closing, "wipe", "with", direction="left", delay=n_r * 100, dur=420)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== objections: ledger
_SAY = {"they": "They say", "you": "You say", "proof": "Proof"}
LED_NUM = 0.56                      # the numbers' column at the left of the sheet
LED_PAD = 0.26                      # the sheet's side margin
PLATE_IN = 0.32                     # the lit plate's inner margin
ROW_PAD = 0.18                      # above and below a row's words
STAND = 0.1                         # how far the lit plate stands beyond the sheet, top and foot


def _objections(spec: dict) -> list[dict]:
    out = []
    for o in spec.get("objections") or []:
        if isinstance(o, dict) and str(o.get("they") or "").strip() and str(o.get("you") or "").strip():
            out.append({"they": str(o["they"]).strip(), "you": str(o["you"]).strip(), "proof": str(o.get("proof") or "").strip()})
    return out


def _oledger_plan(spec: dict):
    """The columns' widths, each row's height and one type size, or None: 2-4 objections, every one with a proof or
    none (no proof, no column), each part on four lines at most."""
    objs = _objections(spec)
    n = len(objs)
    if not 2 <= n <= 4 or n != len(spec.get("objections") or []):
        return None
    has = [bool(o["proof"]) for o in objs]
    if any(has) != all(has):
        return None
    proof = all(has)
    room = _floor(spec) - TOP - 2 * STAND
    w1, w3 = (3.2, 2.45) if proof else (4.2, 0.0)
    x1 = L + LED_PAD + LED_NUM
    x2 = x1 + w1 + 0.3
    x3 = R - LED_PAD - w3
    w2 = (x3 - 0.3 if proof else R - LED_PAD) - x2
    head = 0.46
    for pt in (20, 19, 18, 17, 16, 15, 14, 13):
        if pt > {2: 20, 3: 18}.get(n, 17):
            continue
        pp = 14 if pt >= 16 else 13
        rows = []
        for o in objs:
            th = _fit(o["they"], "body", pt, w1, 4)
            yh = _fit(o["you"], "body_semibold", pt, w2 - 2 * PLATE_IN, 4)
            ph = _fit(o["proof"], "body", pp, w3 - 0.26, 4) if proof else 0.0
            if None in (th, yh, ph):
                rows = None
                break
            rows.append((th, yh, ph, max(th, yh, ph, 0.34) + 2 * ROW_PAD))
        if rows is None:
            continue
        total = head + sum(r[3] for r in rows) + 0.06
        if total > room:
            continue
        return {"objs": objs, "proof": proof, "pt": pt, "pp": pp, "x1": x1, "x2": x2, "x3": x3, "w1": w1, "w2": w2,
                "w3": w3, "head": head, "rows": rows, "total": total, "room": room}
    return None


@form("objections", "ledger", original="bubbles", fits=lambda s: _oledger_plan(s) is not None)
def objections_ledger(spec: dict, ctx: Ctx):
    """The objections as a ledger on one sheet: what they say, what you say and the proof in three columns, rows parted
    by hairlines, and the replies on a lit plate that runs the full height of the sheet. Calmer than a conversation;
    for answers read row by row, every one with a proof or none."""
    p = _oledger_plan(spec)
    if p is None:
        return hand_back("objections", spec, ctx, "objections 'ledger' holds 2-4 objections of up to four lines a part, "
                         "every one with a proof or none; drawn as bubbles")
    rec = ctx.deck.add("objections", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    objs, pt, pp, x1, x2, x3, w1, w2, w3 = (p[k] for k in ("objs", "pt", "pp", "x1", "x2", "x3", "w1", "w2", "w3"))
    n = len(objs)
    add = min(0.36, (p["room"] - p["total"]) / n)
    hs = [r[3] + add for r in p["rows"]]
    total = p["head"] + sum(hs) + 0.06
    y0 = TOP + STAND + max(0.0, (p["room"] - total) * LIFT)
    lit = _lit(c)
    sheet = c.panel(L, y0, CW, total, name="Ledger Sheet")
    son = {"container": sheet.id}
    plate = feature_panel(c, x2, y0 - STAND, w2, total + 2 * STAND, name="Reply Plate", overlap_ok=True)
    plate.container = sheet.id
    pon = {"container": plate.id}
    lab = _labels(spec)
    words = {k: plain(str(lab.get(k) or _SAY[k])) for k in _SAY}
    cap_ink = _caption(c, sheet.fill)
    caps = [_caps(c, x1, y0 + 0.14, w1, words["they"], name="They Caption", color=cap_ink, h=0.26, **son),
            _caps(c, x2 + PLATE_IN, y0 + 0.14, w2 - 2 * PLATE_IN, words["you"], name="You Caption", color=WHITE, h=0.26, **pon)]
    if p["proof"]:
        caps.append(_caps(c, x3, y0 + 0.14, w3, words["proof"], name="Proof Caption", color=cap_ink, h=0.26, **son))

    def rule(y: float, name: str) -> list:
        """A hairline across the sheet, broken by the plate: quiet either side of it, white on it."""
        out = [_hairline(c, L + LED_PAD, y, x2 - 0.16 - L - LED_PAD, name=f"{name} Left", alpha=55, container=sheet.id),
               _hairline(c, x2 + PLATE_IN, y, w2 - 2 * PLATE_IN, name=f"{name} Plate", color=WHITE, alpha=40,
                         container=plate.id)]
        if p["proof"]:
            out.append(_hairline(c, x2 + w2 + 0.16, y, R - LED_PAD - x2 - w2 - 0.16, name=f"{name} Right", alpha=55,
                                 container=sheet.id))
        return out
    rules = [rule(y0 + p["head"], "Header Rule")]
    made, y = [], y0 + p["head"]
    for i, (o, (th, yh, ph, _), h) in enumerate(zip(objs, p["rows"], hs)):
        if i:
            rules.append(rule(y, f"Row {i + 1} Rule"))
        ty = y + ROW_PAD + add / 2
        ring, num = _numbered_ring(c, L + LED_PAD + 0.18, ty + _mid(pt), 0.36, i + 1, name=f"Objection {i + 1}",
                                   color=c.s["text_muted"], ink=c.s["text_secondary"], container=sheet.id)
        said = _cell(c, x1, ty, w1, th + 0.05, o["they"], name=f"Objection {i + 1}", size=pt, min_size=pt,
                     color=c.s["text_secondary"], max_lines=4, **son)
        reply = _cell(c, x2 + PLATE_IN, ty, w2 - 2 * PLATE_IN, yh + 0.05, o["you"], name=f"Reply {i + 1}", size=pt,
                      min_size=pt, font_role="body_semibold", color=WHITE, max_lines=4, **pon)
        proof = []
        if p["proof"]:
            proof = [_dot(c, x3 + 0.08, ty + _mid(pp), 0.14, name=f"Proof {i + 1} Mark", color=lit, solid=True,
                          container=sheet.id),
                     _cell(c, x3 + 0.26, ty, w3 - 0.26, ph + 0.05, o["proof"], name=f"Proof {i + 1}", size=pp, min_size=pp,
                           color=c.s["text_secondary"], max_lines=4, **son)]
        made.append((ring, num, said, reply, proof))
        y += h
    # ---- motion: the sheet and its lit column, the captions, then the ledger row by row
    m.add(sheet, "float_up", "after", dur=500, offset=0.02)
    m.add(plate, "wipe", "with", direction="top", delay=200, dur=620, level="subtle")
    m.stagger(caps + rules[0], "fade", first="with", gap=60, dur=320)
    for i, (ring, num, said, reply, proof) in enumerate(made):
        if i:                                           # each further row is a step of its own
            m.stagger(rules[i], "wipe", first=m.step, gap=40, dur=380, direction="left")
        m.add(ring, "zoom_fade", "after", dur=320, scale_from=0.4)
        m.add(num, "fade", "with", delay=60, dur=280)
        m.add(said, "fade", "with", delay=80, dur=380)
        m.add(reply, "fade", "with", delay=320, dur=420, level="subtle")
        for j, e in enumerate(proof):
            m.add(e, "fade", "with", delay=520 + j * 60, dur=340)
    source_line(rec, spec.get("source"))
    return rec



# ================================================================== samples (python -m cps.formcheck heatmap:strips ...)
_SRC = "Sample content for the form check"
_SWOT_SHORT = {"strengths": ["A network team that knows every site"], "weaknesses": ["Five consoles for one policy"],
               "opportunities": ["Three contracts end this year"], "threats": ["Appliances near the end of support"]}
_SWOT_MID = {"strengths": ["Strong network team", "Clean address plan", "Budget already approved"],
             "weaknesses": ["Five consoles for one policy", "VPN for every remote user"],
             "opportunities": ["Three contracts end this year", "Store refresh is planned", "New sites need no hardware"],
             "threats": ["Appliances leave support in 2027", "Another acquisition is likely"]}
_SWOT_FULL = {"strengths": ["Experienced network team", "Approved budget", "Clean address plan", "Board sponsor"],
              "weaknesses": ["Five policy consoles", "Slow change process", "Ageing firewalls", "No inline data protection"],
              "opportunities": ["Carrier contracts ending", "Planned store refresh", "Cloud move underway",
                                "Two new regions"],
              "threats": ["Appliances leaving support", "Scarce security skills", "Another acquisition", "Stricter audits"]}

SAMPLES = {
    ("heatmap", "strips"): [
        {"headline": "Europe is ahead on all three controls",
         "across": ["Firewall", "Threat prevention", "Remote access"],
         "down": [{"label": "Americas", "values": [3, 2, 1]}, {"label": "Europe", "values": [4, 3, 3]}]},
        {"headline": "Northern Europe leads, and *Asia Pacific* goes next", "kicker": "Readiness by region",
         "across": ["Firewall", "Web gateway", "Threat prevention", "Remote access", "Data controls"],
         "down": [{"label": "Southern Europe", "values": [4, 3, 3, 2, 1]},
                  {"label": "Asia Pacific", "values": [2, 2, 1, 1, 0]},
                  {"label": "Northern Europe", "values": [4, 4, 4, 3, 2]},
                  {"label": "North America", "values": [4, 4, 3, 2, 1]}],
         "scale": ["Not started", "In pilot", "Live"]},
        {"headline": "Every region ranked by *how far it has come*", "kicker": "Coverage review",
         "across": ["Firewall", "Web gateway", "Threat prevention", "Remote access", "Data controls", "Cloud apps",
                    "Device posture", "Managed detection"],
         "down": [{"label": "UK and Ireland", "values": [4, 4, 4, 4, 3, 3, 2, 2]},
                  {"label": "Northern Europe", "values": [4, 4, 4, 3, 3, 2, 2, 1]},
                  {"label": "Southern Europe", "values": [4, 3, 3, 3, 2, 2, 1, 0]},
                  {"label": "North America", "values": [4, 4, 4, 4, 4, 3, 3, 2]},
                  {"label": "Latin America", "values": [3, 3, 2, 2, 1, 1, 0, 0]},
                  {"label": "Middle East", "values": [3, 2, 2, 1, 1, 0, 0, 0]},
                  {"label": "Asia Pacific", "values": [4, 3, 3, 2, 2, 1, 1, 0]}],
         "scale": ["Not started", "Planned", "In pilot", "Rolling out", "Live"],
         "note": "Scored by each regional lead against one checklist", "source": _SRC},
    ],
    ("findings", "lanes"): [
        {"headline": "The pilot turned up one thing that cannot wait",
         "findings": [{"title": "Guest Wi-Fi can reach the store tills", "severity": "high"},
                      {"title": "Some laptops still run the old VPN client", "severity": "low"}]},
        {"headline": "What the pilot *turned up*", "kicker": "Pilot readout",
         "findings": [{"title": "Guest Wi-Fi reaches the tills", "severity": "high",
                       "evidence": "No rule between them in nine stores.", "action": "Segment the tills"},
                      {"title": "Files leave through personal accounts", "severity": "medium",
                       "evidence": "Forty uploads a day, none approved.", "action": "Turn on the upload policy"},
                      {"title": "SaaS takes the long way", "severity": "medium",
                       "evidence": "Two regions route through head office.", "action": "Break out locally"},
                      {"title": "An old VPN client", "severity": "low",
                       "evidence": "Fourteen laptops, all due for refresh.", "action": "Swap them next quarter"}]},
        {"headline": "The assessment, sorted by *how much it matters*", "source": _SRC,
         "findings": [{"title": "Payment network reachable", "severity": "high",
                       "evidence": "No rule in nine stores.", "action": "Segment now"},
                      {"title": "Admin lacks a second factor", "severity": "high",
                       "evidence": "Six shared logins.", "action": "Move behind SSO"},
                      {"title": "Personal cloud uploads", "severity": "medium",
                       "evidence": "Forty a day.", "action": "Enforce the policy"},
                      {"title": "SaaS hairpins via head office", "severity": "medium",
                       "evidence": "Adds 80 ms.", "action": "Break out locally"},
                      {"title": "Logs kept thirty days", "severity": "low",
                       "evidence": "Policy asks for ninety.", "action": "Extend retention"}]},
    ],
    ("recommendation", "path"): [
        {"headline": "Our advice after the pilot",
         "recommend": "Move the remaining stores to Cato before the leases renew.",
         "because": ["Every pilot store went live on its planned night", "The incumbent's contract ends in the autumn"]},
        {"headline": "Every reason points *the same way*", "kicker": "Recommendation",
         "recommend": "Roll out to all 140 stores in three waves, starting with the north.",
         "because": ["Pilot stores cut help desk calls by a third", "Store hardware is due for refresh anyway",
                     "The data centres can follow once the stores are stable"],
         "needs": ["Budget sign-off in April", "A named project lead"], "by": "30 June"},
        {"headline": "Start in spring, while the contracts allow it", "kicker": "Our advice", "source": _SRC,
         "recommend": "Replace the branch firewalls and the VPN with one Cato service, *region by region*.",
         "because": ["Nine pilot sites, no outages", "Three renewals due this year", "One policy replaces four",
                     "The team knows the console"],
         "needs": ["Budget in April", "A project lead", "Carrier notice", "Two engineers"],
         "by": "end of Q3"},
    ],
    ("swot", "wheel"): [
        {"headline": "An honest look at the network today", **_SWOT_SHORT},
        {"headline": "Why this is *the year* to change", "kicker": "Where we stand", **_SWOT_MID},
        {"headline": "More going for the programme than against it", "kicker": "Assessment", "source": _SRC, **_SWOT_FULL},
    ],
    ("gap", "ladder"): [
        {"headline": "Remote access has the furthest to climb",
         "gaps": [{"label": "Remote access", "now": 1, "target": 4}, {"label": "Site connectivity", "now": 3, "target": 4}]},
        {"headline": "One step up on *every measure* by year end", "kicker": "Maturity assessment",
         "scale": ["Ad hoc", "Automated"],
         "gaps": [{"label": "Site connectivity", "now": 3, "target": 4, "note": "MPLS still runs at nine sites"},
                  {"label": "Remote access", "now": 1, "target": 3, "note": "One VPN for everyone"},
                  {"label": "Threat prevention", "now": 2, "target": 4, "note": "Tuned one appliance at a time"}]},
        {"headline": "Where each capability stands against the target the team set", "kicker": "Self-assessment",
         "source": _SRC, "scale": ["Ad hoc", "Repeatable", "Defined", "Managed", "Optimised"],
         "gaps": [{"label": "Site connectivity", "now": 3, "target": 4, "note": "MPLS and broadband mixed"},
                  {"label": "Remote access", "now": 1, "target": 4, "note": "One VPN concentrator"},
                  {"label": "Visibility", "now": 2, "target": 5, "note": "Logs kept in three places"},
                  {"label": "Operations", "now": 3, "target": 3, "note": "Change windows work well"}]},
    ],
    ("battlecard", "sheet"): [
        {"headline": "Against a firewall refresh, lead with *the calendar*", "against": "A firewall refresh",
         "win": ["No hardware to ship or stage", "One policy for every site"],
         "watch": ["The boxes are already paid for"],
         "ask": ["How long does a new site take today?"]},
        {"headline": "Where we beat the incumbent *after day one*", "kicker": "Competitive brief",
         "against": "The incumbent SD-WAN vendor",
         "win": ["A new site goes live in a day, secured", "Remote users get the office policy",
                 "Upgrades happen in the cloud, in working hours"],
         "watch": ["Their appliances are already installed", "The team knows their console"],
         "ask": ["Who patches the firewalls, and how often?", "What does a remote user connect to?",
                 "How many consoles show one incident?"],
         "proof": "Nine pilot sites went live in three weeks, with no change freeze."},
        {"headline": "Vendor A is selling a refresh, so sell *the last one*", "kicker": "Deal review",
         "against": "Vendor A's renewal bundle", "source": _SRC,
         "win": ["One policy for sites and users", "A new branch live in a day", "Threat prevention in the PoP",
                 "One subscription, one renewal"],
         "watch": ["Two years left on the lease", "Their engineers are certified", "A late-quarter bundle discount",
                   "No cloud service run in-house"],
         "ask": ["How many change windows did the last upgrade take?", "Which sites wait if ten open next month?",
                 "Where is a home worker's traffic inspected?", "Who owns an incident across both teams?"],
         "proof": "The pilot moved nine branches in three weeks and retired four consoles."},
    ],
    ("harvey", "meters"): [
        {"headline": "A refresh or a service, *need by need*", "vendors": ["A firewall refresh", "One cloud service"],
         "capabilities": [{"label": "Remote users", "scores": [1, 4]}, {"label": "New sites", "scores": [2, 4]},
                          {"label": "Data centre firewall", "scores": [4, 2]}]},
        {"headline": "How far each option *covers* what the customer asked for",
         "vendors": ["Today", "Vendor A", "Vendor B", "Cato"], "highlight": 4,
         "capabilities": [{"label": "Private access without a VPN", "scores": [1, 3, 2, 4]},
                          {"label": "Threat prevention on every flow", "scores": [2, 3, 3, 4]},
                          {"label": "One policy for sites and users", "scores": [0, 2, 1, 4]},
                          {"label": "Firewall inside the data centre", "scores": [3, 4, 2, 2]},
                          {"label": "A new site live in a day", "scores": [0, 1, 3, 4]}]},
        {"headline": "Against the requirements list, one service *leads on six lines*",
         "kicker": "Coverage, option by option", "source": _SRC,
         "vendors": ["Today", "The incumbent", "Vendor A", "Vendor B", "Cato"], "highlight": 5,
         "capabilities": [{"label": "Private access without a VPN", "scores": [1, 0, 3, 2, 4]},
                          {"label": "Threat prevention on every flow", "scores": [2, 2, 3, 3, 4]},
                          {"label": "One policy for sites and users", "scores": [0, 1, 2, 1, 4]},
                          {"label": "Firewall inside the data centre", "scores": [3, 3, 4, 2, 2]},
                          {"label": "A new site live in a day", "scores": [0, 0, 1, 3, 4]},
                          {"label": "Inline data protection for SaaS", "scores": [0, 1, 2, 3, 3]},
                          {"label": "A single management console", "scores": [0, 0, 1, 2, 4]},
                          {"label": "Uses hardware already owned", "scores": [4, 4, 4, 1, 1]}]},
    ],
    ("objections", "ledger"): [
        {"headline": "What you will hear in *the first meeting*",
         "objections": [{"they": "We already own the firewalls.",
                         "you": "Keep them where they earn their place. The branches are what renews each year."},
                        {"they": "Our team knows the current console.",
                         "you": "They keep that knowledge and lose the upgrade weekends."}]},
        {"headline": "Each objection has an answer *and a proof*", "kicker": "Objection handling",
         "objections": [{"they": "A cloud service adds latency.",
                         "you": "Traffic joins the backbone at the nearest PoP, a few milliseconds away.",
                         "proof": "Pilot latency report, week three"},
                        {"they": "We signed a three-year hardware deal.",
                         "you": "Run the service beside it, and move each site as its contract ends.",
                         "proof": "Co-existence design in the plan"},
                        {"they": "Security belongs with the security vendor.",
                         "you": "The same engines inspect every flow, and one team writes the policy.",
                         "proof": "Single-pass architecture brief"}]},
        {"headline": "What Vendor A's champion will raise, with *answers you can prove*",
         "kicker": "Objection handling", "source": _SRC,
         "objections": [{"they": "Your price is higher than the quote on my desk.",
                         "you": "That quote leaves out circuits, VPN licences and the next refresh.",
                         "proof": "Three-year cost model, tab two"},
                        {"they": "We cannot move forty sites at once.",
                         "you": "Nobody should. Sites move one at a time beside the old network.",
                         "proof": "Pilot plan, nine sites in three weeks"},
                        {"they": "Our auditors want the firewall on site.",
                         "you": "They want control and evidence, and both sit in one log.",
                         "proof": "Audit evidence pack"},
                        {"they": "Users hated the last cloud gateway.",
                         "you": "That one crossed the public internet. This one runs on a private backbone.",
                         "proof": "Backbone latency by region"}]},
    ],
}
