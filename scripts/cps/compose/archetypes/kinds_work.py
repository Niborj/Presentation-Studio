"""Four new kinds of slide for how work moves (2.0): who acts where, what is on the board, the shape of a day and
what waits on what.

swimlanes     lanes   lane bands with each owner at the left, a card wherever a lane acts, lit links carrying the work
              board   the column heads as a band of chevrons, the lanes as bands under them, a card wherever one acts
kanban        board   the columns as wells with their cards stacked inside, a count on each head, one column lit
              stacks  each column a stack of overlapping cards, the top card readable, the count set large
day_plan      rows    a time rail down the left, each slot a row against its time; breaks slim, exercises marked; a bar
                      at the right of each row shows how long the slot runs
              clock   the slots as arcs round a clock dial at their real times, numbered, the list at the right
dependencies  chain   the items in columns by depth, elbow links to what each needs, the longest chain lit
              web     the most depended-on item at the centre, the others round it, chords between dependent ones

Each layout plans its geometry with one function (`_*_plan`): `fits` asks whether a plan exists, the layout draws it.
A kind's own layout holds anything inside the kind's limits (it steps its type down); the other layout of each kind
hands the slide back when it cannot hold the content.
"""
from __future__ import annotations

import math
import re

from .. import fx, living, textfit
from ..canvas import plain
from .base import (CW, L, R, Ctx, Motion, clamp_items, diagram_headline, form, frame_motion, hand_back, kind,
                   source_line)

NOLINE = "<a:ln><a:noFill/></a:ln>"
FLOOR = 6.32                        # content ends here (the source line is below)


# ================================================================== shared pieces
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text, role: str, pt: float) -> float:
    return textfit.width_pt(plain(str(text)), role, pt) / 72


def _lines(text, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72)) if str(text).strip() else 0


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


def _line_h(pt: float, ls: float = 1.15) -> float:
    return textfit.text_height_pt(1, "body", pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _top(spec: dict) -> float:
    """Where content may start under `diagram_headline`, known before the slide exists. Measured at 11in (the width
    the Editorial and Brief looks give a headline), so the plan never assumes one line where a look sets two."""
    hl = plain(spec.get("headline") or "")
    one = textfit.fit(hl, "headline", 11.0 * 72, 99 * 72, 30, 24, 1.0, max_lines=1) if hl else None
    return 1.78 if (one is None or (one.fits and len(one.lines) <= 1)) else 2.18


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _cell(c, *a, **kw):
    """A cell of a board or grid set as text: marked tabular, so the density check counts it as a table's cell."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _hairline(c, x: float, y: float, w: float, *, name: str, alpha: int = 55, color: str | None = None):
    """A horizontal rule that fades out at both ends (never a flat line)."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _tint_box(c, x, y, w, h, *, name: str, color: str | None = None, a0: float = 12, a1: float = 4, angle: float = 0,
              rim: float | None = None, radius: float | None = None):
    """A quiet tinted surface (a lane band, a well): a gradient of one palette colour at low alpha, never flat."""
    col = color or c.s["brand"]
    r = c.radius() if radius is None else radius
    adj = {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))}
    line = (f'<a:ln w="6350"><a:solidFill>{fx.tint(col, alpha=rim)}</a:solidFill></a:ln>' if rim else NOLINE)
    return c.shape("roundRect", x, y, w, h, name=name, role="decor", overlap_ok=True, adj=adj,
                   fill_raw=fx.linear([(col, 0, a0), (col, 100, a1)], angle), line_raw=line)


def _pill(c, x, y, word: str, *, name: str, pt: float = 10.5, container=None, fill: str | None = None):
    """A tag: a brand-filled pill with ink that reads on it (a badge must read on every surface)."""
    fill = fill or c.s["brand"]
    w = _one_line(word, "body_semibold", pt) + 0.26
    h = _line_h(pt, 1.0) + 0.1
    p = c.shape("roundRect", x, y, w, h, name=name, role="diagram", fill=fill, adj={"adj": 50000}, overlap_ok=True,
                container=container)
    t = c.text(x + 0.13, y + 0.05, w - 0.26, h - 0.1, word, name=f"{name} Label", size=pt, min_size=pt,
               font_role="body_semibold", color=c.ink(fill), align="ctr", anchor="ctr", max_lines=1, fit=False,
               autofit=False, balance=False, container=p.id)
    return p, t


def _pill_w(word: str, pt: float = 10.5) -> float:
    return _one_line(word, "body_semibold", pt) + 0.26


def _txt(v) -> str:
    if v is None:
        return ""
    if isinstance(v, dict):
        return str(v.get("text") or v.get("title") or "").strip()
    return str(v).strip()


def _same(a, b) -> bool:
    return plain(str(a)).strip().lower() == plain(str(b)).strip().lower()


def _ring_mark(c, cx, cy, d, *, name: str, filled: bool = False, color: str | None = None, number: str | None = None,
               container=None, pt: float | None = None, alpha: int | None = None):
    """A marker: an open Ring, or a filled disc when it stands for something done or chosen; a number inside."""
    col = color or c.s["brand"]
    if filled:
        el = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=col, overlap_ok=True,
                     alpha=alpha, container=container)
    else:
        el = c.ring(cx, cy, d, name=name, color=col, thickness=0.1 if d >= 0.3 else 0.16, role="diagram", alpha=alpha)[0]
        el.container = container
    num = None
    if number is not None:
        size = pt or max(10.5, round(d * 30, 1))
        num = c.text(cx - d / 2, cy - d / 2, d, d, number, name=f"{name} Number", size=size, min_size=size,
                     font_role="body_semibold", align="ctr", anchor="ctr", fit=False, autofit=False, balance=False,
                     color=c.ink(col) if filled else (c.accent_text if col in (c.s["brand"], c.s["accent"]) else col),
                     container=el.id)
    return el, num


# ------------------------------------------------------------------ state marks (dependencies)
def _state_kind(v) -> str | None:
    t = plain(str(v or "")).strip().lower()
    if not t:
        return None
    if re.search(r"\b(block\w*|risk\w*|stuck|late|slip\w*|overdue|failed)\b", t):
        return "risk"
    if t.startswith(("not ", "no ")) or re.search(r"\b(planned|waiting|pending|queued|next|to do|todo|open)\b", t):
        return "open"
    if re.search(r"\b(done|complete\w*|live|ready|signed|closed|shipped|finished|delivered|approved)\b", t):
        return "done"
    if re.search(r"\b(progress|underway|doing|started|building|testing|running|pilot\w*|draft\w*|ongoing|review\w*|"
                 r"half)\b", t):
        return "part"
    return "open"


def _state_mark(c, k: str, cx: float, cy: float, d: float, *, name: str, container=None, on_lit: bool = False):
    """Status by shape as well as colour: a filled disc (done), a half disc in a Ring (under way), an open Ring
    (not started) and a struck Ring in the one red (blocked). Returns the shapes."""
    lit = "FFFFFF" if on_lit else _lit(c)
    x, y = cx - d / 2, cy - d / 2
    if k == "done":
        return [c.shape("ellipse", x, y, d, d, name=name, role="diagram", fill=lit, overlap_ok=True, container=container,
                        effects_raw="")]
    if k == "part":
        ring = c.shape("donut", x, y, d, d, name=name, role="diagram", fill=lit, adj={"adj": 11000}, overlap_ok=True,
                       container=container)
        half = c.shape("pie", x + d * 0.17, y + d * 0.17, d * 0.66, d * 0.66, name=f"{name} Half", role="diagram",
                       fill=lit, adj={"adj1": 5400000, "adj2": 16200000}, overlap_ok=True, container=ring.id,
                       effects_raw="")
        return [ring, half]
    if k == "risk":
        return [c.shape("noSmoking", x, y, d, d, name=name, role="diagram", adj={"adj": 13000}, overlap_ok=True,
                        container=container, fill_raw=fx.ring_fill(c.s["risk"]), line_raw=NOLINE)]
    return [c.shape("donut", x, y, d, d, name=name, role="diagram", fill="FFFFFF" if on_lit else c.s["text_muted"],
                    adj={"adj": 11000}, overlap_ok=True, container=container, effects_raw="")]


# ================================================================== swimlanes
def _swim_data(spec: dict):
    across = [str(a) for a in (spec.get("across") or []) if a is not None]
    lanes = []
    for ln in spec.get("lanes") or []:
        if isinstance(ln, dict):
            lanes.append({"name": str(ln.get("name") or ""), "cells": [_txt(v) for v in (ln.get("cells") or [])]})
    return across, lanes


def _hl_col(spec: dict, across: list) -> int | None:
    h = spec.get("highlight")
    if isinstance(h, bool) or h is None:
        return None
    if isinstance(h, int):
        return h - 1 if 1 <= h <= len(across) else None
    return next((j for j, a in enumerate(across) if _same(a, h)), None)


def _swim_ok(across, lanes) -> bool:
    return (2 <= len(across) <= 5 and 2 <= len(lanes) <= 5
            and not any(any(ln["cells"][len(across):]) for ln in lanes)
            and any(v for ln in lanes for v in ln["cells"])
            and all(plain(ln["name"]).strip() for ln in lanes))


def _label_col(names, pt: float, lo: float = 1.7, hi: float = 2.5):
    """The lane-label column: as wide as the longest name needs (within lo-hi), names in at most two lines."""
    need = max([_one_line(n, "body_semibold", pt) for n in names] + [0.6]) + 0.42
    lw = min(hi, max(lo, need))
    if any(_lines(n, "body_semibold", pt, lw - 0.42) > 2 for n in names):
        return None
    return lw


def _lanes_plan(spec: dict, loose: bool = False):
    across, lanes = _swim_data(spec)
    if not loose and not _swim_ok(across, lanes):
        return None
    across, lanes = across[:5] or [""], lanes[:5]
    n_c, n_l = len(across), max(1, len(lanes))
    for ln in lanes:
        ln["cells"] = (ln["cells"] + [""] * n_c)[:n_c]
    cells = [v for ln in lanes for v in ln["cells"] if v]
    top = _top(spec)
    tiers = [(17, 16, 19, 1.45), (16, 15, 17, 1.3), (15, 14, 15.5, 1.15), (14, 13.5, 14, 1.0), (13.5, 13, 12.5, 0.9)]
    if loose:
        tiers += [(12, 12, 10.5, 0.8)]
    for name_pt, head_pt, card_hi, lh_cap in tiers:
        lw = _label_col([ln["name"] for ln in lanes], name_pt)
        if lw is None:
            continue
        gx0 = L + lw
        pitch = (R - gx0) / n_c
        cw = min(3.9, pitch - 0.5)
        head_w = pitch - 0.16
        if any(_lines(a, "body_semibold", head_pt, head_w) > 2 for a in across):
            continue
        hh = max(_h(a, "body_semibold", head_pt, head_w, 1.05) for a in across) + 0.22
        y_l = top + hh + 0.06
        lh = min(lh_cap, (FLOOR - y_l) / n_l)
        if lh < 0.64:
            continue
        lo = 10.5 if loose and card_hi <= 10.5 else max(12, card_hi - 3)
        pt = _size(cells, "body", cw - 0.28, lh - 0.36, card_hi, lo, 1.08, 3)
        if pt is None:
            continue
        th = max([_h(v, "body", pt, cw - 0.28, 1.08) for v in cells] + [0.2])
        ch = min(lh - 0.14, max(0.52, th + 0.3, min(lh - 0.22, (lh - 0.1) * 0.6)))
        return {"across": across, "lanes": lanes, "n_c": n_c, "n_l": n_l, "lw": lw, "gx0": gx0, "pitch": pitch,
                "cw": cw, "hh": hh, "lh": lh, "ch": ch, "pt": pt, "name_pt": name_pt, "head_pt": head_pt, "top": top}
    return None


def _swim_order(lanes, n_c):
    """The cards in reading order: column by column, top lane first."""
    return [(j, i) for j in range(n_c) for i in range(len(lanes)) if lanes[i]["cells"][j]]


@kind("swimlanes", group="diagram",
      purpose="Show who does what at each stage: one lane per team or owner, the work handed from lane to lane.",
      use_when="A process that crosses teams (a change, a cutover, an onboarding): 2-5 stages across and 2-5 owners, "
               "each cell a short phrase or empty.",
      required=["headline", "across", "lanes"], optional=["highlight", "kicker", "source"],
      limits={"across": [2, 5], "lanes": [2, 5], "cell_words": 6, "name_words": 3},
      motion="The lanes draw in, then the work moves: each card lands in reading order with its link wiping in "
             "ahead of it, a stage at a time; light keeps running the hand-offs.",
      original="lanes", fits=lambda s: _lanes_plan(s) is not None, signature={"across", "lanes"},
      aliases=("swim_lanes", "handoffs", "lane_flow"))
def swimlanes(spec: dict, ctx: Ctx):
    """Lane bands, one per owner, with the owner's name at the left and a card wherever that lane acts in a stage;
    lit elbow links carry the work from card to card in reading order. For a process that crosses teams."""
    rec = ctx.deck.add("swimlanes", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    across, lanes = _swim_data(spec)
    clamp_items(across, 2, 5, ctx, "swimlanes.across")
    clamp_items(lanes, 2, 5, ctx, "swimlanes.lanes")
    if any(any(ln["cells"][len(across):]) for ln in lanes[:5]):
        ctx.warnings.append(f"slide {ctx.slide_no}: swimlanes: a lane has more cells than there are stages; "
                            "the extra cells are not shown")
    plan = _lanes_plan(spec) or _lanes_plan(spec, loose=True)
    if plan is None:
        source_line(rec, spec.get("source"))
        return rec
    across, lanes, n_c, n_l = plan["across"], plan["lanes"], plan["n_c"], plan["n_l"]
    lw, gx0, pitch, cw, hh, lh, ch, pt = (plan[k] for k in ("lw", "gx0", "pitch", "cw", "hh", "lh", "ch", "pt"))
    top = plan["top"]
    total = hh + 0.06 + n_l * lh
    y0 = top + max(0.0, (FLOOR - top - total) * 0.42)
    y_l = y0 + hh + 0.06
    hl = _hl_col(spec, across)
    lit = _lit(c)
    band = None
    if hl is not None:
        bx = gx0 + hl * pitch + 0.05
        band = c.shape("roundRect", bx, y0 - 0.08, pitch - 0.1, y_l + n_l * lh - y0 + 0.04, name="Highlight Stage",
                       role="decor", overlap_ok=True, adj={"adj": int(min(50000, c.radius() / (pitch - 0.1) * 100000))},
                       fill_raw=fx.linear([(c.s["brand"], 0, 34 if c.dark else 16), (c.s["brand"], 100, 12 if c.dark else 6)], 90),
                       line_raw=f'<a:ln w="9525"><a:solidFill>{fx.tint(lit, alpha=45)}</a:solidFill></a:ln>')
    heads = []
    for j, a in enumerate(across):
        heads.append(c.text(gx0 + j * pitch + 0.08, y0, pitch - 0.16, hh - 0.14, a, name=f"Stage {j + 1}",
                            size=plan["head_pt"], min_size=plan["head_pt"], font_role="body_semibold", align="ctr",
                            anchor="b", max_lines=2, line_spacing=1.05,
                            color=c.accent_text if j == hl else c.s["text"]))
    bands, names = [], []
    for i, ln in enumerate(lanes):
        y = y_l + i * lh
        bh = lh - 0.1
        b = _tint_box(c, L, y, CW, bh, name=f"Lane {i + 1} Band", a0=15 if c.dark else 11, a1=4 if c.dark else 3)
        bar = c.shape("rect", L + 0.14, y + 0.17, 0.045, bh - 0.34, name=f"Lane {i + 1} Mark", role="decor",
                      overlap_ok=True, line_raw=NOLINE, fill_raw=fx.linear([(lit, 0, None), (c.s["brand"], 100, 45)], 90))
        nm = c.text(L + 0.3, y, lw - 0.42, bh, ln["name"], name=f"Lane {i + 1} Owner", size=plan["name_pt"],
                    min_size=plan["name_pt"], font_role="body_semibold", anchor="ctr", max_lines=2, line_spacing=1.05,
                    balance=False)
        bands.append((b, bar))
        names.append(nm)
    cards, boxes = {}, []
    for j in range(n_c):
        for i, ln in enumerate(lanes):
            v = ln["cells"][j]
            if not v:
                continue
            x = gx0 + j * pitch + (pitch - cw) / 2
            y = y_l + i * lh + (lh - 0.1 - ch) / 2
            card = c.panel(x, y, cw, ch, name=f"Lane {i + 1} Stage {j + 1} Card")
            t = _cell(c, x + 0.14, y + 0.08, cw - 0.28, ch - 0.16, v, name=f"Lane {i + 1} Stage {j + 1}", size=pt,
                      min_size=pt, align="ctr", anchor="ctr", max_lines=3, line_spacing=1.08, container=card.id)
            cards[(i, j)] = (card, t)
            boxes.append((x, y, x + cw, y + ch))
    for nm in names:
        boxes.append((nm.x, nm.y + 0.1, nm.x + nm.w, nm.y + nm.h - 0.1))
    order = _swim_order(lanes, n_c)
    links, runs = {}, []
    for k in range(1, len(order)):
        (ja, ia), (jb, ib) = order[k - 1], order[k]
        ca, cb = cards[(ia, ja)][0], cards[(ib, jb)][0]
        if ja == jb:
            xm = ca.x + ca.w / 2
            path = living.Path.line((xm, ca.y + ca.h + 0.02), (xm, cb.y - 0.05))
        else:
            ya, yb = ca.y + ca.h / 2, cb.y + cb.h / 2
            xg = gx0 + jb * pitch
            if abs(ya - yb) < 0.02:
                path = living.Path.line((ca.x + ca.w + 0.02, ya), (cb.x - 0.05, yb))
            else:
                path = living.fillet([(ca.x + ca.w + 0.02, ya), (xg, ya), (xg, yb), (cb.x - 0.05, yb)], 0.14)
        el = living.link(c, path, name=f"Hand-off {k}", color=lit, width=1.4, tail="triangle")
        links[order[k]] = el
        if ia != ib and path.length() >= 1.0:
            runs.append(path)
    # motion: the stages' heads, the lanes, then the work a stage at a time
    m.add(band, "wipe", "after", direction="top", dur=600)
    m.stagger(heads, "fade", first="after" if band is None else "with", gap=70, dur=350)
    for i, ((b, bar), nm) in enumerate(zip(bands, names)):
        m.add(b, "wipe", "after" if i == 0 else "with", direction="left", delay=i * 90, dur=500)
        m.add(bar, "wipe", "with", direction="top", delay=i * 90 + 200, dur=300)
        m.add(nm, "fade", "with", delay=i * 90 + 160, dur=380, level="subtle")
    col, d0 = None, 0
    for (j, i) in order:
        card, t = cards[(i, j)]
        lk = links.get((j, i))
        if j != col:
            col, d0, trig = j, 0, m.step
        else:
            d0, trig = d0 + 380, "with"
        if lk is not None:
            m.add(lk, "wipe", trig, direction=lk.meta.get("direction", "left"), delay=d0 if trig == "with" else 0,
                  dur=300, level="subtle")
            trig, dl = "with", d0 + 200
        else:
            dl = d0 if trig == "with" else 0
        m.add(card, "zoom_fade", trig, delay=dl, dur=420, scale_from=0.9, level="subtle")
        m.add(t, "fade", "with", delay=dl + 120, dur=320, level="subtle")
    for k, path in enumerate(runs):
        living.packets(c, m, path, name=f"Hand-off Light {k + 1}", delay=300 + 500 * k, tail=2, count=1, avoid=boxes)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ swimlanes: board
def _board_plan(spec: dict):
    across, lanes = _swim_data(spec)
    if not _swim_ok(across, lanes):
        return None
    n_c, n_l = len(across), len(lanes)
    for ln in lanes:
        ln["cells"] = (ln["cells"] + [""] * n_c)[:n_c]
    cells = [v for ln in lanes for v in ln["cells"] if v]
    if len(cells) < 0.4 * n_c * n_l:
        return None                          # a board mostly empty reads as an unfilled form: the lanes draw it
    top = _top(spec)
    gap = 0.07
    for name_pt, head_pt, cell_hi, bh, rh_cap in ((17, 17, 19, 0.78, 1.3), (16, 15.5, 17, 0.72, 1.15),
                                                  (15, 14.5, 15.5, 0.68, 1.0), (14, 13.5, 14, 0.64, 0.9),
                                                  (13.5, 13, 13, 0.6, 0.82)):
        lw = _label_col([ln["name"] for ln in lanes], name_pt, 1.8, 2.6)
        if lw is None:
            continue
        gx0 = L + lw
        nd = round(bh * 0.34, 3)
        pitch = (R - gx0 + gap - nd) / n_c
        zone = pitch - gap - nd - 0.2
        if zone < 0.9 or any(_lines(a, "body_semibold", head_pt, zone) > 2 for a in across) or \
                max(_h(a, "body_semibold", head_pt, zone, 1.02) for a in across) > bh - 0.12:
            continue
        y_g = top + bh + 0.38
        rh = min(rh_cap, (FLOOR - y_g) / n_l)
        cell_w = pitch - gap - 0.06
        if rh < 0.62:
            continue
        pt = _size(cells, "body", cell_w - 0.26, rh - 0.26, cell_hi, max(12, cell_hi - 4), 1.08, 3)
        if pt is None or any(_lines(ln["name"], "body_semibold", name_pt, lw - 0.52) > 2 for ln in lanes):
            continue
        return {"across": across, "lanes": lanes, "n_c": n_c, "n_l": n_l, "lw": lw, "gx0": gx0, "nd": nd, "gap": gap,
                "pitch": pitch, "zone": zone, "bh": bh, "rh": rh, "cell_w": cell_w, "pt": pt, "name_pt": name_pt,
                "head_pt": head_pt, "top": top}
    return None


@form("swimlanes", "board", fits=lambda s: _board_plan(s) is not None)
def swimlanes_board(spec: dict, ctx: Ctx):
    """A grid board: the stages as a band of interlocking chevrons across the top, each owner a lane band under
    them with the owner on a tab at the left and a card wherever the lane acts; where it does nothing the lane shows
    through. For a who-does-what matrix that is mostly filled."""
    plan = _board_plan(spec)
    if plan is None:
        return hand_back("swimlanes", spec, ctx, "swimlanes 'board' holds 2-5 stages and 2-5 lanes of short cells, "
                         "most of them filled; drawn as lanes")
    rec = ctx.deck.add("swimlanes", "Title Only")
    rec.meta["variant"] = "board"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    across, lanes, n_c, n_l = plan["across"], plan["lanes"], plan["n_c"], plan["n_l"]
    lw, gx0, nd, gap, pitch, zone, bh, rh, cell_w, pt = (plan[k] for k in (
        "lw", "gx0", "nd", "gap", "pitch", "zone", "bh", "rh", "cell_w", "pt"))
    top = plan["top"]
    total = bh + 0.38 + n_l * rh
    y0 = top + max(0.0, (FLOOR - top - total) * 0.42)
    y_r = y0 + bh + 0.18
    y_g = y0 + bh + 0.38
    hl = _hl_col(spec, across)
    lit = _lit(c)
    # the stages: one band of plates, each pointing into the next
    plates, labels = [], []
    for j, a in enumerate(across):
        xa = gx0 + j * pitch
        w = pitch - gap + nd
        col = lit if j == hl else (c.accent_text if (not c.dark and hl is not None) else c.s["brand"])
        prst = "homePlate" if j == 0 else "chevron"
        p = c.shape(prst, xa, y0, w, bh, name=f"Stage {j + 1} Plate", role="diagram", fill=col, overlap_ok=True,
                    adj={"adj": int(nd / bh * 100000)},
                    effects_raw=fx.effects(fx.glow(lit, 9, 38)) if j == hl and c.dark else
                    (fx.effects(fx.glow(col, 8, 30), fx.shadow("md", c.s["text"])) if j == hl else None))
        tx = xa + (nd + 0.1 if j else 0.16)
        labels.append(c.text(tx, y0 + 0.06, zone, bh - 0.12, a, name=f"Stage {j + 1}", size=plan["head_pt"],
                             min_size=plan["head_pt"], font_role="body_semibold", color=c.ink(col), align="ctr",
                             anchor="ctr", max_lines=2, line_spacing=1.02, container=p.id, balance=False))
        plates.append(p)
    # the track the work runs along, from the first stage to the last plate's point
    track = living.Path.line((gx0 + 0.05, y_r), (R - 0.05, y_r))
    rail = living.link(c, track, name="Stage Track", color=lit, width=1.0, alpha=60)
    col_band = None
    if hl is not None:
        bx = gx0 + hl * pitch + nd / 2
        col_band = _tint_box(c, bx - 0.04, y_g - 0.08, cell_w + 0.08, n_l * rh + 0.04, name="Highlight Stage Cells",
                             a0=26 if c.dark else 12, a1=8 if c.dark else 4, angle=90)
    tabs, rows = [], []
    for i, ln in enumerate(lanes):
        y = y_g + i * rh
        band = _tint_box(c, L, y, CW, rh - 0.12, name=f"Lane {i + 1} Band", a0=15 if c.dark else 11,
                         a1=4 if c.dark else 3)
        tab = c.panel(L, y, lw - 0.2, rh - 0.12, name=f"Lane {i + 1} Tab")
        nm = c.text(L + 0.2, y, lw - 0.52, rh - 0.12, ln["name"], name=f"Lane {i + 1} Owner", size=plan["name_pt"],
                    min_size=plan["name_pt"], font_role="body_semibold", anchor="ctr", max_lines=2, line_spacing=1.05,
                    container=tab.id, balance=False)
        tabs.append((band, tab, nm))
        row = []
        for j in range(n_c):
            x = gx0 + j * pitch + nd / 2
            v = ln["cells"][j]
            if v:                            # an empty cell draws nothing: the lane band shows through
                card = c.panel(x, y + 0.05, cell_w, rh - 0.22, name=f"Lane {i + 1} Stage {j + 1} Card")
                t = _cell(c, x + 0.13, y + 0.05, cell_w - 0.26, rh - 0.22, v, name=f"Lane {i + 1} Stage {j + 1}",
                          size=pt, min_size=pt, align="ctr", anchor="ctr", max_lines=3, line_spacing=1.08,
                          container=card.id)
                row.append((j, card, t))
        rows.append(row)
    for j, p in enumerate(plates):
        m.add(p, "wipe", "after" if j == 0 else "with", direction="left", delay=j * 140, dur=420, level="subtle")
        m.add(labels[j], "fade", "with", delay=j * 140 + 160, dur=350, level="subtle")
    m.add(rail, "wipe", "with", direction="left", delay=200, dur=800)
    m.add(col_band, "fade", "with", delay=500, dur=500)
    for i, (band, tab, nm) in enumerate(tabs):
        m.add(band, "wipe", "after" if i == 0 else "with", direction="left", delay=i * 90, dur=500)
        m.add(tab, "float_up", "with", delay=i * 90 + 80, dur=420, offset=0.02)
        m.add(nm, "fade", "with", delay=i * 90 + 200, dur=320, level="subtle")
    for j in range(n_c):                     # the work, a stage at a time
        col = [(el, t) for row in rows for (jj, el, t) in row if jj == j]
        for k, (el, t) in enumerate(col):
            m.add(el, "zoom_fade", m.step if k == 0 else "with", delay=k * 90, dur=420, scale_from=0.92, level="subtle")
            m.add(t, "fade", "with", delay=k * 90 + 120, dur=320, level="subtle")
    if hl is not None:                       # the light rests under the lit stage, never under another one
        xc = gx0 + hl * pitch + nd / 2 + cell_w / 2
        t_hl = min(0.94, max(0.06, (xc - (gx0 + 0.05)) / max(0.1, R - gx0 - 0.1)))
        living.packets(c, m, track, name="Stage Track Light", delay=400, tail=2, count=1, t0=t_hl)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== kanban
PROGRESS = re.compile(r"\b(in progress|progress|doing|under ?way|in flight|building|this week|now|active|working|"
                      r"testing|in pilot|piloting|rolling out|wip)\b", re.I)


def _kb_data(spec: dict):
    cols = []
    for col in spec.get("board") or []:
        if not isinstance(col, dict):
            continue
        cards = []
        for cd in col.get("cards") or []:
            t, tag = ((cd.get("title") or cd.get("text") or ""), (cd.get("tag") or "")) if isinstance(cd, dict) else (cd, "")
            if str(t or "").strip():
                cards.append({"title": str(t).strip(), "tag": str(tag or "").strip()})
        cols.append({"title": str(col.get("title") or "").strip(), "cards": cards})
    return cols


def _kb_ok(cols) -> bool:
    return 2 <= len(cols) <= 4 and all(1 <= len(col["cards"]) <= 5 and plain(col["title"]).strip() for col in cols)


def _kb_lit(spec: dict, cols) -> int:
    """The lit column: the one `highlight` names (a number or a title), else the one in progress, else the second."""
    h = spec.get("highlight")
    if isinstance(h, int) and not isinstance(h, bool) and 1 <= h <= len(cols):
        return h - 1
    if isinstance(h, str):
        k = next((j for j, col in enumerate(cols) if _same(col["title"], h)), None)
        if k is not None:
            return k
    k = next((j for j, col in enumerate(cols) if PROGRESS.search(plain(col["title"]))), None)
    if k is not None:
        return k
    return 1 if len(cols) >= 3 else 0


def _kb_plan(spec: dict, loose: bool = False):
    cols = _kb_data(spec)
    if not loose and not _kb_ok(cols):
        return None
    cols = [dict(col, cards=col["cards"][:5]) for col in cols[:4]] or [{"title": "", "cards": []}]
    n = len(cols)
    mx = max(1, max(len(col["cards"]) for col in cols))
    top = _top(spec)
    gap = 0.26 if n == 4 else 0.34
    ww = (CW - (n - 1) * gap) / n
    pad, g = (0.16, 0.12) if mx <= 3 else (0.12, 0.08)
    inner = ww - 2 * pad
    hi = {1: 24, 2: 21, 3: 18, 4: 16.5}.get(mx, 15)
    cap = {1: 1.5, 2: 1.2, 3: 0.95, 4: 0.8}.get(mx, 0.7)
    sizes = [p for p in (24, 22, 21, 20, 19, 18, 17, 16.5, 16, 15.5, 15, 14.5, 14, 13.5, 13, 12.5, 12) if p <= hi]
    if loose:
        sizes += [11.5, 11, 10.5]
    last = None
    for pt in sizes:
        head_pt = max(14, min(18, pt))
        if any(_lines(col["title"], "body_semibold", head_pt, ww - 0.8) > 2 for col in cols):
            continue
        hh = max(0.6, max(_h(col["title"], "body_semibold", head_pt, ww - 0.8, 1.05) for col in cols) + 0.24)
        need, ok = 0.0, True
        vpad = 0.3 if pt >= 15 else 0.22
        for col in cols:
            for cd in col["cards"]:
                tw = inner - 0.3 - (_pill_w(cd["tag"]) + 0.1 if cd["tag"] else 0)
                if tw < 0.8 or _lines(cd["title"], "body_semibold", pt, tw) > (3 if loose else 2):
                    ok = False
                    break
                need = max(need, _h(cd["title"], "body_semibold", pt, tw, 1.06) + vpad, 0.46 if cd["tag"] else 0)
            if not ok:
                break
        if not ok and not loose:
            continue
        avail = FLOOR - top - hh - 0.1
        ch = max(need, min(cap, (avail - 2 * pad - (mx - 1) * g) / mx))
        well = 2 * pad + mx * ch + (mx - 1) * g
        last = {"cols": cols, "n": n, "mx": mx, "gap": gap, "ww": ww, "pad": pad, "g": g, "inner": inner, "pt": pt,
                "head_pt": head_pt, "hh": hh, "ch": ch, "well": well, "top": top}
        if ok and well <= avail:
            return last
    return last if loose else None


def _count_ring(c, cx, cy, n: int, *, name: str, on_lit: bool = False, container=None, d: float = 0.44):
    col = "FFFFFF" if on_lit else c.s["brand"]
    ring = c.ring(cx, cy, d, name=name, color=col, thickness=0.09, role="diagram")[0]
    ring.container = container
    num = c.text(cx - d / 2, cy - d / 2, d, d, str(n), name=f"{name} Number", size=14, min_size=14,
                 font_role="body_semibold", align="ctr", anchor="ctr", fit=False, autofit=False, balance=False,
                 color="FFFFFF" if on_lit else c.accent_text, container=container)
    return ring, num


@kind("kanban", group="narrative",
      purpose="Show where the work stands: a board of columns (to do, doing, done) with the items in each.",
      use_when="A status update, a rollout tracker or a pilot review: 2-4 columns of 1-5 short items, an optional tag "
               "on any item (blocked, pilot, this week).",
      required=["headline", "board"], optional=["highlight", "kicker", "source"],
      limits={"board": [2, 4], "cards": [1, 5], "card_words": 6, "tag_words": 2},
      motion="The columns open, then each column's cards rise into its well, a column at a time; the lit column "
             "carries the light.",
      original="board", fits=lambda s: _kb_plan(s) is not None, signature={"board"},
      aliases=("task_board", "status_board", "work_board"))
def kanban(spec: dict, ctx: Ctx):
    """A board: each column a well with its cards stacked inside and a count on its head, one column lit (the one in
    progress, or the one `highlight` names). For a status update where the items themselves matter."""
    from .signature import feature_panel
    rec = ctx.deck.add("kanban", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    cols = _kb_data(spec)
    clamp_items(cols, 2, 4, ctx, "kanban.board")
    for col in cols[:4]:
        clamp_items(col["cards"], 1, 5, ctx, f"kanban.board '{plain(col['title'])}'")
    plan = _kb_plan(spec) or _kb_plan(spec, loose=True)
    if plan is None:
        source_line(rec, spec.get("source"))
        return rec
    cols, n, mx, gap, ww, pad, g, inner, pt, hh, ch, well, top = (plan[k] for k in (
        "cols", "n", "mx", "gap", "ww", "pad", "g", "inner", "pt", "hh", "ch", "well", "top"))
    hot = _kb_lit(spec, cols)
    total = hh + 0.1 + well
    y0 = top + max(0.0, (FLOOR - top - total) * 0.4)
    y_w = y0 + hh + 0.1
    made = []
    for j, col in enumerate(cols):
        x = L + j * (ww + gap)
        lit = j == hot
        plate, on = None, None
        if lit:
            plate = feature_panel(c, x, y0, ww, hh, name=f"Column {j + 1} Head")
            on = plate.id
            base = _tint_box(c, x, y_w, ww, well, name=f"Column {j + 1} Well", a0=24 if c.dark else 15,
                             a1=8 if c.dark else 6, angle=90, rim=55, color=_lit(c))
        else:
            base = _tint_box(c, x, y_w, ww, well, name=f"Column {j + 1} Well", a0=13 if c.dark else 10,
                             a1=5 if c.dark else 4, angle=90, rim=26, color=c.s["brand"])
        title = c.text(x + pad + 0.02, y0, ww - 0.8, hh, col["title"], name=f"Column {j + 1} Title",
                       size=plan["head_pt"], min_size=plan["head_pt"], font_role="body_semibold", anchor="ctr",
                       max_lines=2, line_spacing=1.05, color="FFFFFF" if lit else c.s["text"], container=on,
                       balance=False)
        ring, num = _count_ring(c, x + ww - pad - 0.24, y0 + hh / 2, len(col["cards"]), name=f"Column {j + 1} Count",
                                on_lit=lit, container=on)
        cards = []
        for k, cd in enumerate(col["cards"]):
            y = y_w + pad + k * (ch + g)
            card = c.panel(x + pad, y, inner, ch, name=f"Column {j + 1} Card {k + 1}")
            pw = _pill_w(cd["tag"]) if cd["tag"] else 0.0
            tw = inner - 0.3 - (pw + 0.1 if cd["tag"] else 0)
            t = _cell(c, x + pad + 0.15, y + 0.06, tw, ch - 0.12, cd["title"], name=f"Column {j + 1} Card {k + 1} Title",
                      size=pt, min_size=pt, font_role="body_semibold", anchor="ctr", max_lines=3, line_spacing=1.06,
                      container=card.id, balance=False)
            tag = _pill(c, x + pad + inner - 0.15 - pw, y + ch / 2 - (_line_h(10.5, 1.0) + 0.1) / 2, cd["tag"],
                        name=f"Column {j + 1} Card {k + 1} Tag", container=card.id) if cd["tag"] else None
            cards.append((card, t, tag))
        made.append((base, title, ring, num, cards, lit, plate))
    for j, (base, title, ring, num, cards, lit, plate) in enumerate(made):
        m.add(base, "fade", "after" if j == 0 else "with", delay=j * 120, dur=520)
        m.add(plate, "zoom_fade", "with", delay=j * 120, dur=520, scale_from=0.94, level="subtle")
        m.add(title, "fade", "with", delay=j * 120 + 150, dur=360, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=j * 120 + 220, dur=380, scale_from=0.5)
        m.add(num, "fade", "with", delay=j * 120 + 300, dur=300)
    for j, (base, title, ring, num, cards, lit, plate) in enumerate(made):
        for k, (card, t, tag) in enumerate(cards):
            trig = m.step if k == 0 else "with"
            dl = 0 if k == 0 else k * 110
            m.add(card, "float_up", trig, delay=dl, dur=460, offset=0.03, level="subtle")
            m.add(t, "fade", "with", delay=dl + 140, dur=320, level="subtle")
            if tag:
                m.add(tag[0], "zoom_fade", "with", delay=dl + 240, dur=300, scale_from=0.6)
                m.add(tag[1], "fade", "with", delay=dl + 280, dur=260)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ kanban: stacks
def _stacks_plan(spec: dict):
    cols = _kb_data(spec)
    if not _kb_ok(cols):
        return None
    n = len(cols)
    top = _top(spec)
    gap = 0.42 if n < 4 else 0.34
    cw = (CW - (n - 1) * gap) / n
    inset = 0.08
    mx = max(len(col["cards"]) for col in cols)
    tiers = ((72, 18, 20, 14), (64, 17, 18, 13.5), (60, 16, 17, 13), (54, 15, 16, 12.5), (50, 14.5, 15, 12))
    if mx <= 2:
        tiers = ((110, 22, 26, 16), (96, 20, 24, 15)) + tiers
    for count_pt, head_pt, f_pt, s_pt in tiers:
        cnt_w = max(_one_line(str(len(col["cards"])), "headline", count_pt) for col in cols) + 0.22
        tw = cw - cnt_w
        if tw < 1.0 or any(_lines(col["title"], "body_semibold", head_pt, tw) > 2 for col in cols):
            continue
        row_h = max(textfit.text_height_pt(1, "headline", count_pt, 0.9) / 72 + 0.04,
                    max(_h(col["title"], "body_semibold", head_pt, tw, 1.05) for col in cols))
        ok, th, tagged = True, 0.0, False
        ps = _line_h(s_pt, 1.0) + 0.2
        for col in cols:
            front = col["cards"][0]
            if _lines(front["title"], "body_semibold", f_pt, cw - 0.44) > 3:
                ok = False
                break
            th = max(th, _h(front["title"], "body_semibold", f_pt, cw - 0.44, 1.08))
            tagged = tagged or bool(front["tag"])
            for k, cd in enumerate(col["cards"][1:], start=1):
                room = cw - 2 * k * inset - 0.4 - (_pill_w(cd["tag"]) + 0.1 if cd["tag"] else 0)
                if room < 0.6 or _one_line(cd["title"], "body", s_pt) > room:
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        fh = 0.44 + th + ((0.14 + _line_h(10.5, 1.0) + 0.1) if tagged else 0)
        if mx <= 2:                                    # short stacks: the top card grows rather than float
            fh = max(fh, min(1.5, (FLOOR - top - row_h - 0.3 - (mx - 1) * ps) * 0.5))
        stack = fh + (mx - 1) * ps
        if row_h + 0.3 + stack > FLOOR - top:
            continue
        return {"cols": cols, "n": n, "gap": gap, "cw": cw, "inset": inset, "count_pt": count_pt, "head_pt": head_pt,
                "f_pt": f_pt, "s_pt": s_pt, "cnt_w": cnt_w, "row_h": row_h, "fh": fh, "ps": ps, "th": th,
                "stack": stack, "top": top}
    return None


@form("kanban", "stacks", fits=lambda s: _stacks_plan(s) is not None)
def kanban_stacks(spec: dict, ctx: Ctx):
    """Each column a stack of cards seen from above: the count set large, the top card readable in full and the
    cards behind it showing their titles on the edges that peek out. For a status at a glance, short titles."""
    from .signature import feature_panel
    plan = _stacks_plan(spec)
    if plan is None:
        return hand_back("kanban", spec, ctx, "kanban 'stacks' holds 2-4 columns of 1-5 short titles that fit a "
                         "card's edge; drawn as a board")
    rec = ctx.deck.add("kanban", "Title Only")
    rec.meta["variant"] = "stacks"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    cols, n, gap, cw, inset, fh, ps, top = (plan[k] for k in ("cols", "n", "gap", "cw", "inset", "fh", "ps", "top"))
    hot = _kb_lit(spec, cols)
    total = plan["row_h"] + 0.3 + plan["stack"]
    y0 = top + max(0.0, (FLOOR - top - total) * 0.4)
    y_f = y0 + plan["row_h"] + 0.3
    groups = []
    for j, col in enumerate(cols):
        x = L + j * (cw + gap)
        lit = j == hot
        cnt = c.text(x, y0, plan["cnt_w"], plan["row_h"], str(len(col["cards"])), name=f"Column {j + 1} Count",
                     size=plan["count_pt"], min_size=plan["count_pt"], font_role="headline", anchor="b",
                     line_spacing=0.9, max_lines=1, fit=False, autofit=False, balance=False,
                     number=not lit, color=c.accent_text if lit else None)
        ttl = c.text(x + plan["cnt_w"], y0, cw - plan["cnt_w"], plan["row_h"] - 0.06, col["title"],
                     name=f"Column {j + 1} Title", size=plan["head_pt"], min_size=plan["head_pt"],
                     font_role="body_semibold", anchor="b", max_lines=2, line_spacing=1.05, balance=False,
                     color=c.accent_text if lit else c.s["text"])
        backs = []
        for k in range(len(col["cards"]) - 1, 0, -1):
            cd = col["cards"][k]
            bx, bw = x + k * inset, cw - 2 * k * inset
            tuck = 0.08                                 # the card behind shows through glass: keep it under no text
            card = c.panel(bx, y_f + fh + (k - 1) * ps - tuck, bw, ps + tuck, name=f"Column {j + 1} Card {k + 1}",
                           overlap_ok=True)
            pw = _pill_w(cd["tag"]) if cd["tag"] else 0.0
            sy = y_f + fh + (k - 1) * ps
            t = _cell(c, bx + 0.2, sy + 0.02, bw - 0.4 - (pw + 0.1 if cd["tag"] else 0), ps - tuck - 0.04, cd["title"],
                      name=f"Column {j + 1} Card {k + 1} Title", size=plan["s_pt"], min_size=plan["s_pt"],
                      anchor="ctr", max_lines=1, color=c.s["text_secondary"], container=card.id, balance=False)
            tag = _pill(c, bx + bw - 0.2 - pw, sy + (ps - tuck - _line_h(10.5, 1.0) - 0.1) / 2, cd["tag"],
                        name=f"Column {j + 1} Card {k + 1} Tag", container=card.id) if cd["tag"] else None
            backs.append((card, t, tag))
        front = col["cards"][0]
        fc = feature_panel(c, x, y_f, cw, fh, name=f"Column {j + 1} Card 1") if lit else \
            c.panel(x, y_f, cw, fh, name=f"Column {j + 1} Card 1")
        # a front card with no tag centres its title, so the row a sibling's tag needs is not left as a gap
        ph = _line_h(10.5, 1.0) + 0.1
        blk = plan["th"] + 0.14 + ph                    # a tagged title and its tag sit centred as one block
        ty, tbh, anc = (y_f + (fh - blk) / 2, plan["th"] + 0.04, "t") if front["tag"] else (y_f + 0.1, fh - 0.2, "ctr")
        ft = _cell(c, x + 0.22, ty, cw - 0.44, tbh, front["title"], name=f"Column {j + 1} Card 1 Title",
                   size=plan["f_pt"], min_size=plan["f_pt"], font_role="body_semibold", max_lines=3, line_spacing=1.08,
                   anchor=anc, color="FFFFFF" if lit else c.s["text"], container=fc.id, balance=False)
        ftag = _pill(c, x + 0.22, ty + plan["th"] + 0.14, front["tag"], name=f"Column {j + 1} Card 1 Tag",
                     container=fc.id, fill=c.s["accent"] if lit and c.dark else ("FFFFFF" if lit else None)) \
            if front["tag"] else None
        groups.append((cnt, ttl, backs, fc, ft, ftag, lit))
    for j, (cnt, ttl, backs, fc, ft, ftag, lit) in enumerate(groups):
        m.add(cnt, "zoom_fade", m.step, dur=520, scale_from=0.7, level="subtle")
        m.add(ttl, "fade", "with", delay=120, dur=380, level="subtle")
        for k, (card, t, tag) in enumerate(backs):
            m.add(card, "float_up", "with", delay=160 + k * 90, dur=420, offset=0.04)
            m.add(t, "fade", "with", delay=260 + k * 90, dur=300, level="subtle")
            if tag:
                m.add(tag[0], "fade", "with", delay=300 + k * 90, dur=260)
                m.add(tag[1], "fade", "with", delay=300 + k * 90, dur=260)
        dl = 200 + len(backs) * 90
        m.add(fc, "zoom_fade" if lit else "float_up", "with", delay=dl, dur=520, scale_from=0.94, offset=0.04,
              level="subtle")
        m.add(ft, "fade", "with", delay=dl + 160, dur=340, level="subtle")
        if ftag:
            m.add(ftag[0], "zoom_fade", "with", delay=dl + 260, dur=300, scale_from=0.6)
            m.add(ftag[1], "fade", "with", delay=dl + 300, dur=260)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== day_plan
_CLOCK = re.compile(r"^\s*(\d{1,2})(?:\s*[:.hH]\s*(\d{2}))?\s*(a\.?\s?m\.?|p\.?\s?m\.?)?", re.I)


def _minutes(t) -> int | None:
    mt = _CLOCK.match(plain(str(t or "")))
    if not mt:
        return None
    h, mi = int(mt.group(1)), int(mt.group(2) or 0)
    ap = re.sub(r"[.\s]", "", (mt.group(3) or "").lower())
    if h > 24 or mi > 59 or (ap and h > 12):
        return None
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    return h * 60 + mi


def _span(t) -> tuple:
    """(start, end or None) in minutes from a slot's time: "09:00", "9:30 am", "14:00-15:30"."""
    parts = re.split(r"\s*(?:-|–|—|\bto\b|\buntil\b)\s*", plain(str(t or "")).strip(), maxsplit=1)
    return _minutes(parts[0]), (_minutes(parts[1]) if len(parts) > 1 and parts[1] else None)


def _start_label(t) -> str:
    return re.split(r"\s*(?:-|–|—|\bto\b|\buntil\b)\s*", plain(str(t or "")).strip(), maxsplit=1)[0]


def _slots(spec: dict) -> list:
    out = []
    for s in spec.get("slots") or []:
        if not isinstance(s, dict):
            continue
        k = plain(str(s.get("kind") or "")).strip().lower()
        out.append({"time": str(s.get("time") or "").strip(), "title": str(s.get("title") or "").strip(),
                    "text": str(s.get("text") or "").strip(), "kind": k if k in ("break", "exercise") else ""})
    return out


def _slots_ok(slots) -> bool:
    return 3 <= len(slots) <= 8 and all(s["time"] and s["title"] for s in slots) and \
        any(s["kind"] != "break" for s in slots)


def _times(slots, end=None):
    """Each slot's (start, end) in minutes, or None when a time cannot be read or the times do not run in order.
    A 12-hour time that falls before the one above it is read as the afternoon."""
    spans = [_span(s["time"]) for s in slots]
    if any(a is None for a, _ in spans):
        return None
    starts, prev = [], None
    for a, _ in spans:
        if prev is not None and a <= prev and a < 780 and a + 720 > prev:
            a += 720
        if prev is not None and a <= prev:
            return None
        starts.append(a)
        prev = a
    ends = []
    for k, (a, b) in enumerate(spans):
        nxt = starts[k + 1] if k + 1 < len(starts) else None
        if b is not None:
            if b <= starts[k]:
                b += 720
            if b <= starts[k] or (nxt is not None and b > nxt):
                return None
        else:
            b = nxt
        ends.append(b)
    if ends[-1] is None:
        e = _minutes(end) if end else None
        if e is not None and e <= starts[-1]:
            e += 720
        if e is None or e <= starts[-1]:
            gaps = sorted(ends[k] - starts[k] for k in range(len(starts) - 1)) or [60]
            e = starts[-1] + gaps[len(gaps) // 2]
        ends[-1] = e
    return list(zip(starts, ends))


def _dp_hl(spec: dict, slots) -> int | None:
    h = spec.get("highlight")
    k = None
    if isinstance(h, int) and not isinstance(h, bool) and 1 <= h <= len(slots):
        k = h - 1
    elif isinstance(h, str):
        k = next((i for i, s in enumerate(slots) if _same(s["title"], h) or _same(s["time"], h)), None)
    return None if k is None or slots[k]["kind"] == "break" else k


ROW_TIERS = ((21, 16.5, 19, 0.2, 0.16), (19, 15.5, 18, 0.18, 0.14), (17.5, 14.5, 16.5, 0.15, 0.12),
             (16, 13.5, 15, 0.13, 0.1), (15, 13, 14, 0.11, 0.08), (14, 12.5, 13.5, 0.1, 0.07), (13, 12, 13, 0.08, 0.06))


def _row_heights(slots, x_text: float, w_text: float, t_pt, d_pt, pad, loose=False, pill=0.0):
    """Each slot's row height and the measured title/text heights, or None when a slot will not fit its row."""
    out = []
    b_pt = max(12, t_pt - 3)
    for s in slots:
        if s["kind"] == "break":
            label = s["title"] + (f" · {s['text']}" if s["text"] else "")
            if _lines(label, "body", b_pt, w_text) > (2 if loose else 1):
                return None
            out.append((max(0.36, _h(label, "body", b_pt, w_text, 1.1) + 0.14), 0.0, 0.0))
            continue
        tw = w_text - (pill + 0.16 if s["kind"] == "exercise" else 0)
        if _lines(s["title"], "body_semibold", t_pt, tw) > 2 or (s["text"] and _lines(s["text"], "body", d_pt, w_text) > (3 if loose else 2)):
            return None
        th = _h(s["title"], "body_semibold", t_pt, tw, 1.08)
        dh = _h(s["text"], "body", d_pt, w_text, 1.15) if s["text"] else 0.0
        out.append((2 * pad + th + ((0.05 + dh) if dh else 0.0), th, dh))
    return out


def _durations(slots, end) -> list | None:
    """How long each slot runs, in minutes, read from the times; None for a slot whose end nobody wrote down (the last
    slot with no `end` and no range), so no length is ever guessed. None when the times cannot be read."""
    tm = _times(slots, end or None)
    if tm is None:
        return None
    out = [b - a for a, b in tm]
    if not end and _span(slots[-1]["time"])[1] is None:
        out[-1] = None
    return out if any(v for v in out) else None


def _dur_text(m: int) -> str:
    if m < 120:
        return f"{m} min"
    return f"{m / 60:g} h" if m % 30 == 0 else f"{m // 60} h {m % 60} min"


def _card_w(slots, t_pt: float, d_pt: float, pill: float, w: float, bars: bool) -> float:
    """How wide the session cards are: as wide as their words need on one line, with room either side. Beside a
    column of time bars they keep to under two thirds of the row; with no bars they keep at least 55% of it."""
    b_pt = max(12, t_pt - 3)
    need = 0.0
    for s in slots:
        if s["kind"] == "break":
            label = s["title"] + (f" · {s['text']}" if s["text"] else "")
            need = max(need, _one_line(label, "body", b_pt))
            continue
        need = max(need, _one_line(s["title"], "body_semibold", t_pt) + (pill + 0.16 if s["kind"] == "exercise" else 0.0))
        if s["text"]:
            need = max(need, _one_line(s["text"], "body", d_pt))
    need += 0.56
    if bars:
        return max(min(need, w - 3.4), min(w * 0.46, w - 3.4))
    return min(w, max(need, w * 0.55))


def _rows_plan(spec: dict, loose: bool = False):
    slots = _slots(spec)
    if not loose and not _slots_ok(slots):
        return None
    slots = slots[:8]
    top = _top(spec)
    end = str(spec.get("end") or "").strip()
    pill = _pill_w("Exercise") if any(s["kind"] == "exercise" for s in slots) else 0.0
    mins = _durations(slots, end)
    tiers = ROW_TIERS + (((12, 11, 12, 0.07, 0.05), (11, 10.5, 11, 0.06, 0.04)) if loose else ())
    for t_pt, d_pt, tm_pt, pad, gap in tiers:
        tw = min(2.2, max([_one_line(s["time"], "body_semibold", tm_pt) for s in slots] +
                          [_one_line(end, "body_semibold", tm_pt) if end else 0.0]) + 0.04)
        xr = L + tw + 0.3
        x0 = xr + 0.3
        # the cards take the width their words need; the rest of the row shows how long each slot runs
        w = _card_w(slots, t_pt, d_pt, pill, R - x0, mins is not None)
        rows = _row_heights(slots, x0, w - 0.5, t_pt, d_pt, pad, loose, pill)
        if rows is None:
            continue
        total = sum(r[0] for r in rows) + gap * (len(rows) - 1) + (0.5 if end else 0.0)
        sess = sum(1 for s in slots if s["kind"] != "break")
        room = (FLOOR - top) * 0.8 - total
        if total <= FLOOR - top and room > 0 and sess:
            pad += min(0.14, room / (2 * sess))        # a short day grows its rows rather than floating
            rows = _row_heights(slots, x0, w - 0.5, t_pt, d_pt, pad, loose, pill)
            total = sum(r[0] for r in rows) + gap * (len(rows) - 1) + (0.5 if end else 0.0)
        if total <= FLOOR - top or (loose and t_pt <= 11):
            bar = None
            if mins is not None:
                l_pt = max(12.0, min(15.0, tm_pt - 3))
                lab_w = max(_one_line(_dur_text(v), "body_semibold", l_pt) for v in mins if v) + 0.1
                bx = x0 + w + 0.4
                bar = {"bx": bx, "len": max(0.6, R - bx - lab_w - 0.14), "l_pt": l_pt, "lab_w": lab_w,
                       "vmax": max(v for v in mins if v)}
            return {"slots": slots, "rows": rows, "t_pt": t_pt, "d_pt": d_pt, "tm_pt": tm_pt, "pad": pad, "gap": gap,
                    "tw": tw, "xr": xr, "x0": x0, "w": w, "total": total, "top": top, "end": end, "pill": pill,
                    "mins": mins, "bar": bar}
    return None


def _marker(c, s: dict, cx: float, cy: float, *, name: str, lit: bool = False):
    """A slot's mark on the rail: a disc for a session, a Ring round a lit disc for an exercise, a small quiet dot for
    a break - shape tells them apart as well as colour."""
    if s["kind"] == "break":
        return [c.shape("ellipse", cx - 0.06, cy - 0.06, 0.12, 0.12, name=name, role="diagram", fill=c.s["text_muted"],
                        overlap_ok=True, effects_raw="")]
    if s["kind"] == "exercise":
        ring = c.ring(cx, cy, 0.34, name=name, color=_lit(c), thickness=0.12, role="diagram")[0]
        dot = c.shape("ellipse", cx - 0.08, cy - 0.08, 0.16, 0.16, name=f"{name} Core", role="diagram", fill=_lit(c),
                      overlap_ok=True, container=ring.id)
        return [ring, dot]
    d = 0.24 if lit else 0.2
    return [c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=_lit(c) if lit else c.s["brand"],
                    overlap_ok=True, effects_raw=fx.effects(fx.glow(_lit(c), 6, 40)) if lit and c.dark else None)]


@kind("day_plan", group="narrative",
      purpose="Lay out a day with its times: sessions, breaks and hands-on exercises, in order.",
      use_when="A workshop, onsite, training day or event agenda that has times: 3-8 slots, each a time and a title, "
               "an optional line of detail, breaks and exercises marked.",
      required=["headline", "slots"], optional=["end", "highlight", "kicker", "source"],
      limits={"slots": [3, 8], "title_words": 7, "text_words": 14},
      motion="The time rail draws down, then the slots arrive in order beside their times, each one's time bar "
             "growing out to its length; light runs down the rail.",
      original="rows", fits=lambda s: _rows_plan(s) is not None, signature={"slots"},
      aliases=("day_agenda", "timetable", "run_of_show"))
def day_plan(spec: dict, ctx: Ctx):
    """A time rail down the left with every slot a row against its time: sessions on cards as wide as their words,
    breaks slim and quiet, exercises marked with a lit Ring and a tag, and at the right of each row a bar as long as
    the slot runs (against the day's longest), its minutes at the tip, so the shape of the day shows at a glance. For
    a workshop or onsite agenda that has times; when they cannot be read the cards keep to their words."""
    from .signature import feature_panel
    rec = ctx.deck.add("day_plan", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    clamp_items(_slots(spec), 3, 8, ctx, "day_plan.slots")
    plan = _rows_plan(spec) or _rows_plan(spec, loose=True)
    if plan is None:
        source_line(rec, spec.get("source"))
        return rec
    slots, rows, t_pt, d_pt, tm_pt, pad, gap = (plan[k] for k in ("slots", "rows", "t_pt", "d_pt", "tm_pt", "pad", "gap"))
    tw, xr, x0, w, top, end, pill = (plan[k] for k in ("tw", "xr", "x0", "w", "top", "end", "pill"))
    hl = _dp_hl(spec, slots)
    lit = _lit(c)
    y = top + max(0.0, (FLOOR - top - plan["total"]) * 0.38)
    line1 = _line_h(t_pt, 1.08)
    b_pt = max(12, t_pt - 3)
    made, marks_y, boxes = [], [], []
    bars = []
    B = plan["bar"]

    def time_bar(i: int, s: dict, my: float, on: bool):
        """How long the slot runs: a bar against the longest slot of the day, its minutes at the tip. Exercises and
        the highlighted slot lit, breaks thin and quiet."""
        v = plan["mins"][i] if B else None
        if not v:
            return
        brk, ex = s["kind"] == "break", s["kind"] == "exercise"
        bh = 0.08 if brk else (0.2 if (ex or on) else 0.15)
        bw = max(bh, B["len"] * v / B["vmax"])
        if brk:
            fill = fx.linear([(c.s["text_muted"], 0, 55), (c.s["text_muted"], 100, 30)], 0)
            eff = ""
        elif ex or on:
            fill = fx.linear([(c.s["brand"], 0, None), (lit, 100, None)], 0)
            eff = fx.effects(fx.glow(lit, 6 * living.strength(c), 34)) if c.dark else ""
        else:
            fill = fx.linear([(c.s["brand"], 0, 62 if c.dark else 48), (c.s["brand"], 100, 38 if c.dark else 28)], 0)
            eff = ""
        bar = c.shape("roundRect", B["bx"], my - bh / 2, bw, bh, name=f"Slot {i + 1} Length", role="diagram",
                      adj={"adj": 50000}, fill_raw=fill, line_raw=NOLINE, effects_raw=eff, overlap_ok=True,
                      descr=f"{plain(s['title'])}: {_dur_text(v)}")
        lh = _line_h(B["l_pt"], 1.0) + 0.06
        lab = _cell(c, B["bx"] + bw + 0.14, my - lh / 2, B["lab_w"], lh, _dur_text(v), name=f"Slot {i + 1} Minutes",
                    size=B["l_pt"], min_size=B["l_pt"], font_role="body" if brk else "body_semibold", anchor="ctr",
                    max_lines=1, fit=False, autofit=False, balance=False,
                    color=c.s["text_secondary"] if brk else (c.accent_text if (ex or on) else c.s["text"]))
        bars.append((i, bar, lab))

    for i, (s, (rh, th, dh)) in enumerate(zip(slots, rows)):
        if s["kind"] == "break":
            my = y + rh / 2
            label = s["title"] + (f" · {s['text']}" if s["text"] else "")
            t = c.text(x0 + 0.25, y, w - 0.5, rh, label, name=f"Slot {i + 1} Title", size=b_pt, min_size=b_pt,
                       anchor="ctr", max_lines=2, color=c.s["text_secondary"], balance=False)
            tm = _cell(c, L, my - _line_h(b_pt) / 2, tw, _line_h(b_pt), s["time"], name=f"Slot {i + 1} Time", size=b_pt,
                        min_size=b_pt, align="r", anchor="ctr", max_lines=1, color=c.s["text_secondary"], fit=False, autofit=False,
                        balance=False)
            made.append((None, [t], tm, _marker(c, s, xr, my, name=f"Slot {i + 1} Mark"), None))
            time_bar(i, s, my, False)
        else:
            on_lit = i == hl
            card = feature_panel(c, x0, y, w, rh, name=f"Slot {i + 1}") if on_lit else c.panel(x0, y, w, rh, name=f"Slot {i + 1}")
            my = y + pad + line1 / 2
            ink, sec = ("FFFFFF", "FFFFFF") if on_lit else (c.s["text"], c.s["text_secondary"])
            tw_t = w - 0.5 - (pill + 0.16 if s["kind"] == "exercise" else 0)
            els = [c.text(x0 + 0.25, y + pad, tw_t, th + 0.04, s["title"], name=f"Slot {i + 1} Title", size=t_pt,
                          min_size=t_pt, font_role="body_semibold", color=ink, max_lines=2, line_spacing=1.08,
                          container=card.id, balance=False)]
            if s["text"]:
                els.append(c.text(x0 + 0.25, y + pad + th + 0.05, w - 0.5, dh + 0.04, s["text"], name=f"Slot {i + 1} Text",
                                  size=d_pt, min_size=d_pt, color=sec, max_lines=3, container=card.id, balance=False))
            tag = None
            if s["kind"] == "exercise":
                ph = _line_h(10.5, 1.0) + 0.1
                tag = _pill(c, x0 + w - 0.25 - pill, my - ph / 2, "Exercise", name=f"Slot {i + 1} Tag", container=card.id,
                            fill=c.s["accent"] if on_lit and c.dark else ("FFFFFF" if on_lit else None))
            tm = _cell(c, L, my - _line_h(tm_pt) / 2, tw, _line_h(tm_pt), s["time"], name=f"Slot {i + 1} Time", size=tm_pt,
                        min_size=tm_pt, font_role="body_semibold", align="r", anchor="ctr", max_lines=1, fit=False,
                        autofit=False, balance=False, color=c.accent_text if on_lit else c.s["text"])
            made.append((card, els, tm, _marker(c, s, xr, my, name=f"Slot {i + 1} Mark", lit=on_lit), tag))
            time_bar(i, s, my, on_lit)
        marks_y.append(my)
        boxes.append((xr - 0.2, my - 0.2, xr + 0.2, my + 0.2))
        y += rh + gap
    end_el = None
    if end:
        ey = y - gap + 0.32
        ring = c.ring(xr, ey, 0.2, name="Day End Mark", color=c.s["brand"], thickness=0.22, role="diagram")[0]
        et = c.text(L, ey - _line_h(tm_pt) / 2, tw, _line_h(tm_pt), end, name="Day End Time", size=tm_pt, min_size=tm_pt,
                    font_role="body_semibold", align="r", anchor="ctr", max_lines=1, fit=False, autofit=False,
                    balance=False, color=c.s["text_secondary"])
        end_el = (ring, et)
        marks_y.append(ey)
        boxes.append((xr - 0.2, ey - 0.2, xr + 0.2, ey + 0.2))
    rail_path = living.Path.line((xr, marks_y[0]), (xr, marks_y[-1]))
    rail = living.link(c, rail_path, name="Time Rail", color=lit, width=1.25, alpha=70)
    c.behind_content(rail)
    m.add(rail, "wipe", "after", direction="top", dur=900, level="subtle")
    for i, (card, els, tm, marks, tag) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 160
        m.add(tm, "fade", trig, delay=dl, dur=360, level="subtle")
        for mk in marks:
            m.add(mk, "zoom_fade", "with", delay=dl + 60, dur=360, scale_from=0.4)
        m.add(card, "float_up", "with", delay=dl + 80, dur=460, offset=0.02, level="subtle")
        for k, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 180 + k * 80, dur=340, level="subtle")
        if tag:
            m.add(tag[0], "zoom_fade", "with", delay=dl + 300, dur=300, scale_from=0.6)
            m.add(tag[1], "fade", "with", delay=dl + 340, dur=260)
        for _, bar, lab in (b for b in bars if b[0] == i):
            m.add(bar, "wipe", "with", direction="left", delay=dl + 260, dur=520, level="subtle")
            m.add(lab, "fade", "with", delay=dl + 620, dur=300)
    if end_el:
        m.add(end_el[0], "zoom_fade", "with", delay=len(made) * 160, dur=360, scale_from=0.4)
        m.add(end_el[1], "fade", "with", delay=len(made) * 160 + 60, dur=320)
    if rail_path.length() >= 1.0:
        living.packets(c, m, rail_path, name="Time Rail Light", delay=600, tail=2, count=1, avoid=boxes, speed=1.2)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ day_plan: clock
def _clock_plan(spec: dict):
    slots = _slots(spec)
    if not _slots_ok(slots):
        return None
    tm = _times(slots, spec.get("end"))
    if tm is None or tm[-1][1] - tm[0][0] > 720 or tm[-1][1] - tm[0][0] < 60:
        return None
    top = _top(spec)
    r = min(1.9, (FLOOR - top) / 2 - 0.42)
    if r < 1.35:
        return None
    rm, md = r + 0.3, 0.4
    # the numbered markers sit outside the dial at their slot's middle: neighbours must not touch
    mids = [((a + b) / 2 % 720) / 720 * 360 for (a, b), s in zip(tm, slots) if s["kind"] != "break"]
    pts = [(rm * math.cos(math.radians(t - 90)), rm * math.sin(math.radians(t - 90))) for t in mids]
    for k in range(len(pts)):
        for q in range(k + 1, len(pts)):
            if math.dist(pts[k], pts[q]) < md + 0.06:
                return None
    cx = L + rm + md / 2 + 0.02
    cy = (top + FLOOR) / 2
    x_l = cx + rm + md / 2 + 0.55
    w = R - x_l
    pill = _pill_w("Exercise") if any(s["kind"] == "exercise" for s in slots) else 0.0
    for t_pt, d_pt, tm_pt, pad, gap in ROW_TIERS[1:]:
        tw = max(_one_line(s["time"], "body_semibold", tm_pt) for s in slots) + 0.04
        x_t = x_l + 0.56 + tw + 0.22
        rows = _row_heights(slots, x_t, R - x_t, t_pt, d_pt, pad, False, pill)
        if rows is None or R - x_t < 2.6:
            continue
        total = sum(rh for rh, _, _ in rows) + gap * (len(rows) - 1)
        if total <= FLOOR - top:
            return {"slots": slots, "tm": tm, "r": r, "rm": rm, "md": md, "cx": cx, "cy": cy, "x_l": x_l, "w": w,
                    "rows": rows, "t_pt": t_pt, "d_pt": d_pt, "tm_pt": tm_pt, "pad": pad, "gap": gap, "tw": tw,
                    "x_t": x_t, "total": total, "top": top, "pill": pill}
    return None


@form("day_plan", "clock", fits=lambda s: _clock_plan(s) is not None)
def day_plan_clock(spec: dict, ctx: Ctx):
    """The day on a clock face: each slot an arc at its real time round a dial at the left (breaks thin and quiet,
    exercises thick and lit), numbered, with the list at the right keyed by number. For a day that fits on one face."""
    plan = _clock_plan(spec)
    if plan is None:
        return hand_back("day_plan", spec, ctx, "day_plan 'clock' needs readable times in order within twelve hours, "
                         "slots long enough to number on a dial; drawn as rows")
    rec = ctx.deck.add("day_plan", "Title Only")
    rec.meta["variant"] = "clock"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    slots, tm, r, rm, md, cx, cy = (plan[k] for k in ("slots", "tm", "r", "rm", "md", "cx", "cy"))
    hl = _dp_hl(spec, slots)
    lit = _lit(c)
    t = 0.26                                            # the arcs' thickness (in)
    d = 2 * r
    track = c.shape("donut", cx - r, cy - r, d, d, name="Dial Track", role="decor", overlap_ok=True,
                    adj={"adj": int(t / d * 100000)}, fill_raw=fx.ring_fill(c.s["text_muted"], 16 if c.dark else 14),
                    line_raw=NOLINE)
    ticks = []
    for hr in range(12):
        a = math.radians(hr * 30 - 90)
        rr = r - t - 0.16
        big = hr % 3 == 0
        dd = 0.07 if big else 0.045
        ticks.append(c.shape("ellipse", cx + rr * math.cos(a) - dd / 2, cy + rr * math.sin(a) - dd / 2, dd, dd,
                             name=f"Dial Hour {hr if hr else 12}", role="decor", overlap_ok=True,
                             fill=c.s["text_muted"], alpha=70 if big else 45, effects_raw=""))
    arcs, markers, num = [], [], 0
    keys = []
    for i, (s, (a, b)) in enumerate(zip(slots, tm)):
        a0 = (a % 720) / 720 * 360 - 90 + 0.9
        a1 = (b % 720) / 720 * 360 - 90 - 0.9
        if a1 <= a0:
            a1 += 360
        brk, ex, on = s["kind"] == "break", s["kind"] == "exercise", i == hl
        tt = t * (0.45 if brk else 1.3 if ex else 1.0)
        dd = d - (t - tt)                               # every arc is centred on the track's mid-line
        col = c.s["text_muted"] if brk else (lit if on else c.s["brand"])
        arc = c.arc(cx, cy, dd, a0 % 360, a1 % 360, name=f"Slot {i + 1} Arc", color=col, thickness=tt / dd,
                    alpha=55 if brk else None, effects_raw=fx.effects(fx.glow(lit, 8, 45)) if on and c.dark else
                    (fx.effects(fx.glow(lit, 6, 30)) if on else ""))
        arcs.append(arc)
        if brk:
            keys.append(None)
            markers.append(None)
            continue
        num += 1
        mid = math.radians(((a + b) / 2 % 720) / 720 * 360 - 90)
        mx_, my_ = cx + rm * math.cos(mid), cy + rm * math.sin(mid)
        mk = _ring_mark(c, mx_, my_, md, name=f"Slot {i + 1} Marker", filled=ex or on, number=str(num),
                        color=lit if (on or ex) else c.s["brand"], pt=12.5)
        markers.append(mk)
        keys.append(num)
    # the day's span in the dial's centre
    first, last = _start_label(slots[0]["time"]), str(spec.get("end") or "").strip()
    if not last:
        e = tm[-1][1] % 1440
        last = f"{e // 60:02d}:{e % 60:02d}"
    st = c.text(cx - r + 0.5, cy - 0.5, d - 1.0, 0.56, first, name="Day Start", size=30, min_size=22,
                font_role="headline", align="ctr", anchor="b", max_lines=1, number=True, balance=False)
    et = c.text(cx - r + 0.5, cy + 0.08, d - 1.0, 0.34, last, name="Day End", size=16, min_size=13, align="ctr",
                max_lines=1, color=c.s["text_secondary"], balance=False)
    rule = _hairline(c, cx - 0.4, cy, 0.8, name="Day Span Rule", alpha=70)
    # the list, keyed by number
    rows, t_pt, d_pt, tm_pt, pad, gap, tw, x_l, x_t = (plan[k] for k in ("rows", "t_pt", "d_pt", "tm_pt", "pad", "gap",
                                                                          "tw", "x_l", "x_t"))
    y = plan["top"] + max(0.0, (FLOOR - plan["top"] - plan["total"]) * 0.45)
    line1 = _line_h(t_pt, 1.08)
    b_pt = max(12, t_pt - 3)
    listed = []
    for i, (s, (rh, th, dh), key) in enumerate(zip(slots, rows, keys)):
        rule_i = _hairline(c, x_l, y - gap / 2, R - x_l, name=f"Row {i + 1} Rule", alpha=40) if i else None
        if s["kind"] == "break":
            label = s["title"] + (f" · {s['text']}" if s["text"] else "")
            els = [_cell(c, x_l + 0.56, y, tw, rh, s["time"], name=f"Row {i + 1} Time", size=b_pt, min_size=b_pt,
                          anchor="ctr", max_lines=1, color=c.s["text_secondary"], fit=False, autofit=False, balance=False),
                   c.text(x_t, y, R - x_t, rh, label, name=f"Row {i + 1} Title", size=b_pt, min_size=b_pt,
                          anchor="ctr", max_lines=2, color=c.s["text_secondary"], balance=False)]
            listed.append((rule_i, None, els))
            y += rh + gap
            continue
        on, ex = i == hl, s["kind"] == "exercise"
        my = y + pad + line1 / 2
        mk = _ring_mark(c, x_l + 0.2, my, 0.36, name=f"Row {i + 1} Marker", filled=ex or on, number=str(key),
                        color=lit if (on or ex) else c.s["brand"], pt=12)
        tw_t = R - x_t - (plan["pill"] + 0.16 if ex else 0)
        els = [_cell(c, x_l + 0.56, my - _line_h(tm_pt) / 2, tw, _line_h(tm_pt), s["time"], name=f"Row {i + 1} Time",
                      size=tm_pt, min_size=tm_pt, font_role="body_semibold", max_lines=1, anchor="ctr", fit=False,
                      autofit=False, balance=False, color=c.accent_text),
               c.text(x_t, y + pad, tw_t, th + 0.04, s["title"], name=f"Row {i + 1} Title", size=t_pt, min_size=t_pt,
                      font_role="body_semibold", max_lines=2, line_spacing=1.08, balance=False,
                      color=c.accent_text if on else c.s["text"])]
        if s["text"]:
            els.append(c.text(x_t, y + pad + th + 0.05, R - x_t, dh + 0.04, s["text"], name=f"Row {i + 1} Text",
                              size=d_pt, min_size=d_pt, max_lines=2, color=c.s["text_secondary"], balance=False))
        if ex:
            ph = _line_h(10.5, 1.0) + 0.1
            els += list(_pill(c, R - plan["pill"], my - ph / 2, "Exercise", name=f"Row {i + 1} Tag"))
        listed.append((rule_i, mk, els))
        y += rh + gap
    m.add(track, "fade", "after", dur=500)
    m.stagger(ticks, "fade", first="with", gap=25, dur=250)
    m.add(st, "fade", "with", delay=200, dur=400, level="subtle")
    m.add(rule, "wipe", "with", direction="left", delay=300, dur=400)
    m.add(et, "fade", "with", delay=380, dur=400, level="subtle")
    for i, (arc, mk, (rule_i, lmk, els)) in enumerate(zip(arcs, markers, listed)):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 240
        m.add(arc, "wheel", trig, delay=dl, dur=520, level="subtle")
        if mk:
            m.add(mk[0], "zoom_fade", "with", delay=dl + 260, dur=360, scale_from=0.5)
            m.add(mk[1], "fade", "with", delay=dl + 320, dur=300)
        m.add(rule_i, "wipe", "with", direction="left", delay=dl + 100, dur=400)
        if lmk:
            m.add(lmk[0], "zoom_fade", "with", delay=dl + 200, dur=360, scale_from=0.5)
            m.add(lmk[1], "fade", "with", delay=dl + 260, dur=300)
        for k, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 220 + k * 60, dur=340, level="subtle")
    # light runs the day itself, start to end, never the quiet part of the dial
    d0 = (tm[0][0] % 720) / 720 * 360 - 90
    d1 = d0 + (tm[-1][1] - tm[0][0]) / 720 * 360
    if d1 - d0 >= 45:
        boxes = [(cx + rm * math.cos(math.radians(q)) - md / 2, cy + rm * math.sin(math.radians(q)) - md / 2,
                  cx + rm * math.cos(math.radians(q)) + md / 2, cy + rm * math.sin(math.radians(q)) + md / 2)
                 for q in [((a + b) / 2 % 720) / 720 * 360 - 90 for (a, b) in tm]]
        # at rest the light sits on the lit slot (or the longest session), never on a break
        rest = hl if hl is not None else max((k for k in range(len(slots)) if slots[k]["kind"] != "break"),
                                             key=lambda k: tm[k][1] - tm[k][0])
        t_rest = ((tm[rest][0] + tm[rest][1]) / 2 - tm[0][0]) / max(1, tm[-1][1] - tm[0][0])
        living.packets(c, m, living.arc(cx, cy, r - t / 2, d0, d1), name="Dial Light", delay=800, tail=2, count=1,
                       speed=1.1, t0=t_rest)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== dependencies
def _dep_data(spec: dict) -> list:
    items = []
    for d in spec.get("dependencies") or []:
        if isinstance(d, str):
            d = {"title": d}
        if not isinstance(d, dict):
            continue
        ns = d.get("needs") or []
        if isinstance(ns, str):
            ns = [ns]
        items.append({"title": str(d.get("title") or "").strip(),
                      "needs": [str(x).strip() for x in ns if str(x or "").strip()],
                      "owner": str(d.get("owner") or "").strip(), "state": str(d.get("state") or "").strip()})
    return items


def _dep_ok(items) -> bool:
    keys = [plain(it["title"]).strip().lower() for it in items]
    return 3 <= len(items) <= 7 and all(keys) and len(set(keys)) == len(keys)


def _dep_graph(items):
    """Each item's needs as indices, how many needs were dropped (naming nothing, itself, or closing a loop), each
    item's depth (0 = needs nothing) and the longest chain, first to last."""
    key = {}
    for i, it in enumerate(items):
        key.setdefault(plain(it["title"]).strip().lower(), i)
    needs, bad = [], 0
    for i, it in enumerate(items):
        ns = []
        for raw in it["needs"]:
            j = key.get(plain(raw).strip().lower())
            if j is None or j == i:
                bad += 1
            elif j not in ns:
                ns.append(j)
        needs.append(ns)
    mark = [0] * len(items)

    def visit(i):
        nonlocal bad
        mark[i] = 1
        for j in list(needs[i]):
            if mark[j] == 1:
                needs[i].remove(j)
                bad += 1
            elif mark[j] == 0:
                visit(j)
        mark[i] = 2

    for i in range(len(items)):
        if not mark[i]:
            visit(i)
    depth = [None] * len(items)

    def dep(i):
        if depth[i] is None:
            depth[i] = 1 + max((dep(j) for j in needs[i]), default=-1)
        return depth[i]

    for i in range(len(items)):
        dep(i)
    chain = [max(range(len(items)), key=lambda i: (depth[i], -i))] if items else []
    while chain and needs[chain[-1]]:
        chain.append(max(needs[chain[-1]], key=lambda j: (depth[j], -j)))
    chain.reverse()
    return needs, bad, depth, chain


def _dep_rows(cols, needs, n):
    """A row (may be fractional) for each item: columns sorted by where their links come from, so links run
    straight where they can and cross as little as possible."""
    rr = max(len(col) for col in cols)
    dependents = [[i for i in range(n) if j in needs[i]] for j in range(n)]
    row = {}
    for col in cols:
        for k, i in enumerate(col):
            row[i] = (rr - len(col)) / 2 + k

    def place(col, want):
        order = sorted(col, key=lambda i: (want[i], i))
        pos = []
        for i in order:
            pos.append(max(want[i], 0.0, pos[-1] + 1 if pos else 0.0))
        for q in range(len(pos) - 1, -1, -1):
            pos[q] = min(pos[q], rr - 1 if q == len(pos) - 1 else pos[q + 1] - 1)
        for i, p in zip(order, pos):
            row[i] = p

    def forward():
        for col in cols[1:]:
            place(col, {i: sum(row[j] for j in needs[i]) / len(needs[i]) for i in col})

    for _ in range(2):
        forward()
        for col in reversed(cols[:-1]):
            place(col, {i: (sum(row[k] for k in dependents[i]) / len(dependents[i]) if dependents[i] else row[i])
                        for i in col})
    forward()
    return row, rr


def _chain_plan(spec: dict, loose: bool = False):
    items = _dep_data(spec)
    if not loose and not _dep_ok(items):
        return None
    items = [it for it in items if plain(it["title"]).strip()][:7]
    if not items:
        return None
    needs, bad, depth, chain = _dep_graph(items)
    if not loose and (bad or len(chain) < 2):
        return None
    n = len(items)
    nd = max(depth) + 1
    cols = [[i for i in range(n) if depth[i] == d] for d in range(nd)]
    row, rr = _dep_rows(cols, needs, n)
    top = _top(spec)
    owners, states = any(it["owner"] for it in items), any(it["state"] for it in items)
    gmin = 0.62 if nd <= 4 else 0.46
    cw = min({1: 4.2, 2: 3.8, 3: 3.4, 4: 2.8}.get(nd, 9.0), (CW - (nd - 1) * gmin) / nd)
    g = (CW - nd * cw) / (nd - 1) if nd > 1 else 0.0
    tw = cw - 0.38
    avail = FLOOR - top - 0.05
    tiers = [(24, 16), (22, 15), (20, 15), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13, 12)]
    tiers = [t for t in tiers if t[0] <= max(13, cw * 13)]       # narrow cards in a long chain keep modest type
    if loose:
        tiers += [(12, 11), (11, 10.5), (10.5, 10.5)]
    for t_pt, o_pt in tiers:
        if any(_lines(it["title"], "body_semibold", t_pt, tw) > (4 if loose else 3 if t_pt <= 18 else 2) for it in items):
            continue
        if any(it["owner"] and _lines(it["owner"], "body", o_pt, tw) > (2 if loose else 1) for it in items):
            continue
        if any(it["state"] and _lines(it["state"], "body", o_pt, tw - 0.3) > (2 if loose else 1) for it in items):
            continue
        th = max(_h(it["title"], "body_semibold", t_pt, tw, 1.06) for it in items)
        oh = max((_h(it["owner"], "body", o_pt, tw, 1.1) for it in items if it["owner"]), default=0.0)
        sh = max((max(0.22, _h(it["state"], "body", o_pt, tw - 0.3, 1.1)) for it in items if it["state"]), default=0.0)
        content = th + ((0.05 + oh) if owners else 0.0) + ((0.1 + sh) if states else 0.0)
        pad = 0.16 if rr <= 3 else 0.11
        vg = (0.3 if not loose else 0.2) if rr > 1 else 0.0
        cap_h = {1: 1.35, 2: 1.3, 3: 1.15}.get(rr, 0.95)
        ch = max(content + 2 * pad, min(cap_h, (avail - (rr - 1) * vg) / rr))
        if rr * ch + (rr - 1) * vg <= avail or (loose and t_pt <= 10.5):
            return {"items": items, "needs": needs, "bad": bad, "depth": depth, "chain": chain, "nd": nd, "cols": cols,
                    "row": row, "rr": rr, "cw": cw, "g": g, "tw": tw, "t_pt": t_pt, "o_pt": o_pt, "ch": ch, "vg": vg,
                    "pad": pad, "top": top, "avail": avail, "owners": owners, "states": states}
    return None


def _dep_card(c, it: dict, i: int, x: float, y: float, w: float, h: float, *, t_pt, o_pt, bar: bool = False,
              lit_card: bool = False):
    """One item: its title, owner and state (a mark and the word), centred in its card; a lit bar on the chain."""
    from .signature import feature_panel
    card = feature_panel(c, x, y, w, h, name=f"Item {i + 1}") if lit_card else c.panel(x, y, w, h, name=f"Item {i + 1}")
    x0, tw = x + 0.24, w - 0.38
    th = _h(it["title"], "body_semibold", t_pt, tw, 1.06)
    oh = _h(it["owner"], "body", o_pt, tw, 1.1) if it["owner"] else 0.0
    sh = max(0.22, _h(it["state"], "body", o_pt, tw - 0.3, 1.1)) if it["state"] else 0.0
    content = th + ((0.05 + oh) if oh else 0.0) + ((0.1 + sh) if sh else 0.0)
    yy = y + (h - content) / 2
    ink, sec = ("FFFFFF", "FFFFFF") if lit_card else (c.s["text"], c.s["text_secondary"])
    els = []
    if bar:
        els.append(c.shape("roundRect", x + 0.1, y + 0.14, 0.05, h - 0.28, name=f"Item {i + 1} Chain Mark",
                           role="diagram", fill=_lit(c), overlap_ok=True, container=card.id, effects_raw=""))
    els.append(c.text(x0, yy, tw, th + 0.04, it["title"], name=f"Item {i + 1} Title", size=t_pt, min_size=t_pt,
                      font_role="body_semibold", max_lines=4, line_spacing=1.06, color=ink, container=card.id,
                      balance=False))
    yy += th
    if oh:
        yy += 0.05
        els.append(c.text(x0, yy, tw, oh + 0.04, it["owner"], name=f"Item {i + 1} Owner", size=o_pt, min_size=o_pt,
                          max_lines=2, color=sec, container=card.id, balance=False))
        yy += oh
    if sh:
        yy += 0.1
        k = _state_kind(it["state"])
        els += _state_mark(c, k, x0 + 0.1, yy + _line_h(o_pt, 1.1) / 2, 0.2, name=f"Item {i + 1} State Mark",
                           container=card.id, on_lit=lit_card)
        els.append(c.text(x0 + 0.3, yy, tw - 0.3, sh + 0.04, it["state"], name=f"Item {i + 1} State", size=o_pt,
                          min_size=o_pt, max_lines=2, color=sec, container=card.id, balance=False))
    return card, els


@kind("dependencies", group="diagram",
      purpose="Show what has to happen before what: pieces of work and the ones each of them waits on.",
      use_when="A plan, a readiness review or a launch with 3-7 pieces of work where order matters: each a short "
               "title and the titles it needs, an optional owner and state.",
      required=["headline", "dependencies"], optional=["kicker", "source"],
      limits={"dependencies": [3, 7], "title_words": 4, "owner_words": 2, "state_words": 2},
      motion="The work that needs nothing arrives first, then each column after the links that feed it; light runs "
             "along the longest chain.",
      original="chain", fits=lambda s: _chain_plan(s) is not None, signature={"dependencies"},
      aliases=("depends_on", "dependency_map", "prerequisites"))
def dependencies(spec: dict, ctx: Ctx):
    """Pieces of work laid left to right by how much comes before them, an elbow link from each to what it needs,
    the longest chain lit with light running along it. For a readiness review or a plan where order matters."""
    rec = ctx.deck.add("dependencies", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    clamp_items(_dep_data(spec), 3, 7, ctx, "dependencies")
    plan = _chain_plan(spec) or _chain_plan(spec, loose=True)
    if plan is None:
        source_line(rec, spec.get("source"))
        return rec
    items, needs, depth, chain, cols, row, rr = (plan[k] for k in ("items", "needs", "depth", "chain", "cols", "row", "rr"))
    cw, g, ch, vg, top, avail = (plan[k] for k in ("cw", "g", "ch", "vg", "top", "avail"))
    if plan["bad"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: dependencies: {plan['bad']} need(s) named no other item or closed "
                            "a loop; drawn without them")
    n = len(items)
    pitch = ch + vg
    rmin, rmax = min(row.values()), max(row.values())
    total = (rmax - rmin) * pitch + ch
    y_base = top + max(0.0, (avail - total) * 0.45) - rmin * pitch
    xs = [L + depth[i] * (cw + g) for i in range(n)]
    ys = [y_base + row[i] * pitch for i in range(n)]
    yc = [y + ch / 2 for y in ys]
    on_chain = set(chain)
    chain_edges = {(chain[k], chain[k + 1]) for k in range(len(chain) - 1)}

    def blocked(y, d1, d2, pad=0.1):
        return any(d1 <= depth[k] <= d2 and abs(yc[k] - y) < ch / 2 + pad for k in range(n))

    def uses(e, rt):
        """The gutter verticals (gutter, y0, y1) and gutter horizontals (gutter, y) a route runs along."""
        j, i = e
        dj, di, sy, ty = depth[j], depth[i], yc[j], yc[i]
        if rt[0] == "line":
            return [], [(q, sy) for q in range(dj, di)]
        if rt[0] == "t":
            return [(di - 1, sy, ty)], [(q, sy) for q in range(dj, di)] + [(di - 1, ty)]
        if rt[0] == "s":
            return [(dj, sy, ty)], [(dj, sy)] + [(q, ty) for q in range(dj, di)]
        yy = rt[1]
        return [(dj, sy, yy), (di - 1, yy, ty)], [(dj, sy)] + [(q, yy) for q in range(dj, di)] + [(di - 1, ty)]

    def clashes(e, yy):
        """How many links a channel at yy would cross or run along. Links from one source or into one target share
        a track, so they merge rather than cross."""
        V, H = uses(e, ("ch", yy))
        hits = 0
        for e2, rt2 in routes.items():
            if rt2[0] == "ch" and rt2[1] is None or e2[0] == e[0] or e2[1] == e[1]:
                continue
            V2, H2 = uses(e2, rt2)
            for (va, hb) in ((V, H2), (V2, H)):
                for (gv, a, b) in va:
                    lo, hi = min(a, b) + 0.02, max(a, b) - 0.02
                    hits += sum(1 for (gh, y) in hb if gh == gv and lo < y < hi)
            hits += sum(1 for (g1, y1) in H for (g2, y2) in H2 if g1 == g2 and abs(y1 - y2) < 0.06 and abs(y1 - yy) < 0.01)
        return hits

    # route every link: straight, one elbow (on the target's or the source's track) or round through a channel; a
    # channel takes the gap that crosses the fewest other links (the 2.0 review: one jogged through a drop)
    edges = [(j, i) for i in range(n) for j in needs[i]]
    routes, keys = {}, {}
    lo_y, hi_y = min(ys) - 0.22, max(ys) + ch + 0.22
    for (j, i) in edges:
        dj, di, sy, ty = depth[j], depth[i], yc[j], yc[i]
        if abs(sy - ty) < 0.02 and not blocked(sy, dj + 1, di - 1):
            routes[(j, i)] = ("line",)
        elif not blocked(sy, dj + 1, di - 1):
            routes[(j, i)] = ("t",)
            keys.setdefault(di - 1, set()).add(("t", i))
        elif not blocked(ty, dj + 1, di - 1):
            routes[(j, i)] = ("s",)
            keys.setdefault(dj, set()).add(("s", j))
        else:
            routes[(j, i)] = ("ch", None)                   # its gap is chosen once the other links are known
            keys.setdefault(di - 1, set()).add(("t", i))
            keys.setdefault(dj, set()).add(("s", j))
    for (j, i) in edges:
        if routes[(j, i)] != ("ch", None):
            continue
        dj, di, sy, ty = depth[j], depth[i], yc[j], yc[i]
        cands = [lo_y + q * 0.05 for q in range(int((hi_y - lo_y) / 0.05) + 1)]
        cands = [y for y in cands if top - 0.05 <= y <= FLOOR + 0.05 and not blocked(y, dj + 1, di - 1, 0.12)]
        yy = min(cands, key=lambda y: (clashes((j, i), y), abs(y - (sy + ty) / 2))) if cands else hi_y
        routes[(j, i)] = ("ch", yy)
    track = {}
    for gi, ks in keys.items():
        gx0, gx1 = L + gi * (cw + g) + cw, L + (gi + 1) * (cw + g)
        ks = sorted(ks, key=lambda kk: (yc[kk[1]], kk[0]))
        for q, kk in enumerate(ks):
            track[(gi, kk)] = gx0 + (q + 1) * (gx1 - gx0) / (len(ks) + 1)
    paths = {}
    for (j, i), rt in routes.items():
        sx, tx, sy, ty = xs[j] + cw + 0.02, xs[i] - 0.05, yc[j], yc[i]
        if rt[0] == "line":
            paths[(j, i)] = living.Path.line((sx, sy), (tx, ty))
            continue
        xt = track.get((depth[i] - 1, ("t", i)))
        xsr = track.get((depth[j], ("s", j)))
        if rt[0] == "t":
            pts = [(sx, sy), (xt, sy), (xt, ty), (tx, ty)]
        elif rt[0] == "s":
            pts = [(sx, sy), (xsr, sy), (xsr, ty), (tx, ty)]
        else:
            pts = [(sx, sy), (xsr, sy), (xsr, rt[1]), (xt, rt[1]), (xt, ty), (tx, ty)]
        paths[(j, i)] = living.fillet(pts, 0.12)
    lit = _lit(c)
    links = {}
    for e in sorted(edges, key=lambda e: e in chain_edges):      # quiet links first, the lit chain over them
        on = e in chain_edges
        links[e] = living.link(c, paths[e], name=f"Needs {e[1] + 1}-{e[0] + 1}", color=lit if on else c.s["text_muted"],
                               lit=on, width=1.6 if on else 1.1, alpha=None if on else 80, tail="triangle")
    cards = {}
    for i, it in enumerate(items):
        cards[i] = _dep_card(c, it, i, xs[i], ys[i], cw, ch, t_pt=plan["t_pt"], o_pt=plan["o_pt"],
                             bar=i in on_chain and 1 < len(chain) < n)
    boxes = [(xs[i] - 0.04, ys[i], xs[i] + cw + 0.04, ys[i] + ch) for i in range(n)]
    for d, col in enumerate(cols):
        col = sorted(col, key=lambda i: row[i])
        into = [e for e in edges if depth[e[1]] == d]
        trig = "after" if d == 0 else m.step
        for q, e in enumerate(into):
            m.add(links[e], "wipe", trig if q == 0 else "with", direction=links[e].meta.get("direction", "left"),
                  delay=0 if q == 0 else q * 60, dur=380, level="subtle" if e in chain_edges else "standard")
        dl0 = 200 if into else 0
        for q, i in enumerate(col):
            card, els = cards[i]
            t = trig if (q == 0 and not into) else "with"
            m.add(card, "zoom_fade", t, delay=0 if t != "with" else dl0 + q * 110, dur=420, scale_from=0.92,
                  level="subtle")
            for k, el in enumerate(els):
                m.add(el, "fade", "with", delay=dl0 + q * 110 + 120 + k * 50, dur=320, level="subtle")
    for k in range(len(chain) - 1):
        p = paths[(chain[k], chain[k + 1])]
        if p.length() >= 0.6:
            living.packets(c, m, p, name=f"Chain Light {k + 1}", delay=500 + 420 * k, tail=2, count=1, avoid=boxes)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ dependencies: web
WEB_ANGLES = {2: (180, 0), 3: (180, 330, 30), 4: (210, 330, 30, 150), 5: (180, 215, 325, 35, 145),
              6: (145, 180, 215, 325, 0, 35)}


def _in_box(p, b, pad=0.0) -> bool:
    return b[0] - pad <= p[0] <= b[2] + pad and b[1] - pad <= p[1] <= b[3] + pad


def _web_plan(spec: dict):
    items = _dep_data(spec)
    if not _dep_ok(items):
        return None
    needs, bad, depth, chain = _dep_graph(items)
    n = len(items)
    if bad:
        return None
    deps_n = [sum(1 for i in range(n) if j in needs[i]) for j in range(n)]
    hub = max(range(n), key=lambda j: (deps_n[j], -j))
    if deps_n[hub] < 2 or sorted(deps_n)[-2] == deps_n[hub]:
        return None                                    # no single item that most of the work waits on
    ring = [i for i in range(n) if i != hub]
    angles = WEB_ANGLES[len(ring)]
    edges = [(j, i) for i in range(n) for j in needs[i]]
    chords = [(j, i) for (j, i) in edges if hub not in (j, i)]

    def sep(a, b):
        d_ = abs(a - b) % 360
        return min(d_, 360 - d_)

    import itertools
    spoked = {i if j == hub else j for (j, i) in edges if hub in (j, i)}

    def between(a, b, x):                              # x strictly inside the clockwise arc a -> b
        return 0 < (x - a) % 360 < (b - a) % 360

    def cost(p):
        at = {k: angles[p.index(k)] for k in ring}
        cross = 0
        for (j, i) in chords:
            a, b = at[j], at[i]
            if (b - a) % 360 > 180:
                a, b = b, a                            # the minor arc: the nodes there sit outside the chord
            cross += sum(1 for k in spoked if k not in (i, j) and between(a, b, at[k]))
        for q, (j, i) in enumerate(chords):
            for (j2, i2) in chords[q + 1:]:
                if len({j, i, j2, i2}) == 4 and between(at[j], at[i], at[j2]) != between(at[j], at[i], at[i2]):
                    cross += 1
        return (cross, sum(sep(at[j], at[i]) for j, i in chords), p)

    best = min(itertools.permutations(ring), key=cost)
    ang = {i: angles[best.index(i)] for i in ring}
    top = _top(spec)
    cx, cy = (L + R) / 2, (top + FLOOR) / 2 + 0.04
    nd_ = 0.46
    for t_pt, o_pt in ((18, 13.5), (17, 13), (16, 13), (15, 12.5), (14, 12), (13, 12)):
        lw = 2.5
        rx = CW / 2 - nd_ / 2 - 0.16 - lw
        # as tall as the labels at the top and bottom nodes allow, so the web fills the frame
        ry = min(rx * 0.8, ((FLOOR - top) / 2 - 0.62) / max(0.3, max(abs(math.sin(math.radians(a))) for a in angles)))
        pos = {i: (cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for i, a in ang.items()}
        labels, ok = {}, True
        for i in ring:
            it, (nx, ny) = items[i], pos[i]
            left = math.cos(math.radians(ang[i])) < 0
            room = (nx - nd_ / 2 - 0.16 - L) if left else (R - nx - nd_ / 2 - 0.16)
            w = min(3.0, room)
            sub = " · ".join(v for v in (it["owner"], it["state"]) if v)
            if _lines(it["title"], "body_semibold", t_pt, w) > 2 or (sub and _lines(sub, "body", o_pt, w) > 1):
                ok = False
                break
            th = _h(it["title"], "body_semibold", t_pt, w, 1.06)
            oh = _h(sub, "body", o_pt, w, 1.1) if sub else 0.0
            lh = th + ((0.04 + oh) if sub else 0.0)
            x0 = nx - nd_ / 2 - 0.16 - w if left else nx + nd_ / 2 + 0.16
            labels[i] = {"x": x0, "y": ny - lh / 2, "w": w, "h": lh, "th": th, "oh": oh, "sub": sub, "left": left}
        if not ok:
            continue
        lb = [(v["x"], v["y"], v["x"] + v["w"], v["y"] + v["h"]) for v in labels.values()]
        if any(b[1] < top - 0.02 or b[3] > FLOOR + 0.05 for b in lb):
            continue
        if any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] + 0.06 and b[1] < a[3] + 0.06
               for q, a in enumerate(lb) for b in lb[q + 1:]):
            continue
        # the centre: the item most of the work waits on, as the one lit card
        hi_ = items[hub]
        hub_pt = t_pt + 2
        hub_sub = " · ".join(v for v in (hi_["owner"], hi_["state"]) if v)
        hw = min(3.0, max(2.2, _one_line(hi_["title"], "body_semibold", hub_pt) + 0.56))
        if _lines(hi_["title"], "body_semibold", hub_pt, hw - 0.5) > 2 or \
                (hub_sub and _lines(hub_sub, "body", o_pt, hw - 0.8) > 1):
            continue
        hth = _h(hi_["title"], "body_semibold", hub_pt, hw - 0.5, 1.06)
        hoh = _h(hub_sub, "body", o_pt, hw - 0.8, 1.1) if hub_sub else 0.0
        hh = 0.44 + hth + ((0.08 + max(0.22, hoh)) if hub_sub else 0.0)
        hub_box = (cx - hw / 2, cy - hh / 2, cx + hw / 2, cy + hh / 2)
        if any(((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 > 0.62 for px in (hub_box[0] - 0.2, hub_box[2] + 0.2)
               for py in (hub_box[1] - 0.15, hub_box[3] + 0.15)):
            continue
        # spokes: straight, hub edge to node rim, pointing the way the work flows
        spokes = {}
        for (j, i) in edges:
            if hub not in (j, i):
                continue
            r_ = i if j == hub else j
            nx, ny = pos[r_]
            dx, dy = nx - cx, ny - cy
            dd = math.hypot(dx, dy)
            ux, uy = dx / dd, dy / dd
            tt = min((hw / 2 + 0.06) / abs(ux) if abs(ux) > 1e-6 else 99, (hh / 2 + 0.06) / abs(uy) if abs(uy) > 1e-6 else 99)
            a_ = (cx + ux * tt, cy + uy * tt)
            b_ = (nx - ux * (nd_ / 2 + 0.07), ny - uy * (nd_ / 2 + 0.07))
            if math.dist(a_, b_) < 0.45:
                ok = False
                break
            spokes[(j, i)] = living.Path.line(a_, b_) if j == hub else living.Path.line(b_, a_)
        if not ok:
            continue
        # chords: a bow from node to node that clears the centre card, the other nodes and every label
        tips = [(p.end if e[0] == hub else p.start, e[1] if e[0] == hub else e[0]) for e, p in spokes.items()]
        bows = {}
        for (j, i) in chords:
            pa, pb = pos[j], pos[i]
            mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
            dx, dy = pb[0] - pa[0], pb[1] - pa[1]
            dd = math.hypot(dx, dy) or 1e-6
            left_n = (dy / dd, -dx / dd)                 # the side `bow` bends to for a positive bend
            outward = 1 if (left_n[0] * (mid[0] - cx) + left_n[1] * (mid[1] - cy)) > 0 else -1
            found = None
            for bend in (0.0, 0.08, -0.08, 0.16, -0.16, 0.24, -0.24, 0.32, -0.32, 0.4, -0.4):
                p = living.bow(pa, pb, bend * outward)
                p = p.outside(pa, nd_ / 2 + 0.06, at_end=False).outside(pb, nd_ / 2 + 0.07, at_end=True)
                pts = [p.at(q / 40) for q in range(41)]
                if any(_in_box(pt, hub_box, 0.14) for pt in pts):
                    continue
                if any(math.dist(pt, pos[k]) < nd_ / 2 + 0.2 for pt in pts for k in ring if k not in (i, j)):
                    continue
                if any(_in_box(pt, b, 0.05) for pt in pts for b in lb):
                    continue
                if any(math.dist(pt, tp) < 0.34 for pt in pts for tp, k in tips if k not in (i, j)):
                    continue
                if any(pt[1] < top or pt[1] > FLOOR + 0.05 for pt in pts):
                    continue
                found = p
                break
            if found is None:
                ok = False
                break
            bows[(j, i)] = found
        if not ok:
            continue
        return {"items": items, "needs": needs, "hub": hub, "ring": ring, "ang": ang, "pos": pos, "labels": labels,
                "t_pt": t_pt, "o_pt": o_pt, "hub_pt": hub_pt, "hub_sub": hub_sub, "hw": hw, "hh": hh, "hth": hth,
                "hoh": hoh, "hub_box": hub_box, "spokes": spokes, "bows": bows, "nd": nd_, "cx": cx, "cy": cy}
    return None


@form("dependencies", "web", fits=lambda s: _web_plan(s) is not None)
def dependencies_web(spec: dict, ctx: Ctx):
    """The one piece of work most of the rest waits on, lit at the centre, the others round it on a circle with
    spokes to the centre and chords between the ones that depend on each other. For a plan with a clear bottleneck."""
    from .signature import feature_panel
    plan = _web_plan(spec)
    if plan is None:
        return hand_back("dependencies", spec, ctx, "dependencies 'web' needs one item that more work waits on than "
                         "any other, and links that clear the labels; drawn as a chain")
    rec = ctx.deck.add("dependencies", "Title Only")
    rec.meta["variant"] = "web"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    items, hub, ring, ang, pos, labels, nd_ = (plan[k] for k in ("items", "hub", "ring", "ang", "pos", "labels", "nd"))
    t_pt, o_pt, cx, cy, hw, hh = (plan[k] for k in ("t_pt", "o_pt", "cx", "cy", "hw", "hh"))
    lit = _lit(c)
    # chords and spokes first, so the nodes and the centre card sit over their ends
    chords = {e: living.link(c, p, name=f"Needs {e[1] + 1}-{e[0] + 1}", color=c.s["text_muted"], lit=False, width=1.1,
                             alpha=85, tail="triangle") for e, p in plan["bows"].items()}
    spokes = {e: living.link(c, p, name=f"Needs {e[1] + 1}-{e[0] + 1}", color=lit, width=1.5, tail="triangle")
              for e, p in plan["spokes"].items()}
    hi_ = items[hub]
    card = feature_panel(c, cx - hw / 2, cy - hh / 2, hw, hh, name=f"Item {hub + 1}")
    hx = cx - hw / 2 + 0.25
    ht = c.text(hx, cy - hh / 2 + 0.22, hw - 0.5, plan["hth"] + 0.04, hi_["title"], name=f"Item {hub + 1} Title",
                size=plan["hub_pt"], min_size=plan["hub_pt"], font_role="body_semibold", max_lines=2, line_spacing=1.06,
                color="FFFFFF", container=card.id, balance=False)
    hub_els = [ht]
    if plan["hub_sub"]:
        sy = cy - hh / 2 + 0.22 + plan["hth"] + 0.08
        k = _state_kind(hi_["state"]) if hi_["state"] else None
        sx = hx
        if k:
            hub_els += _state_mark(c, k, hx + 0.1, sy + _line_h(o_pt, 1.1) / 2, 0.2, name=f"Item {hub + 1} State Mark",
                                   container=card.id, on_lit=True)
            sx = hx + 0.3
        hub_els.append(c.text(sx, sy, hw - 0.5 - (sx - hx), max(0.22, plan["hoh"]) + 0.04, plan["hub_sub"],
                              name=f"Item {hub + 1} Detail", size=o_pt, min_size=o_pt, max_lines=1, color="FFFFFF",
                              container=card.id, balance=False))
    nodes = {}
    for i in ring:
        it, (nx, ny), lb = items[i], pos[i], labels[i]
        k = _state_kind(it["state"]) if it["state"] else None
        if k:
            mk = _state_mark(c, k, nx, ny, nd_, name=f"Item {i + 1} Node")
        else:
            mk = [c.ring(nx, ny, nd_, name=f"Item {i + 1} Node", color=c.s["brand"], thickness=0.16, role="diagram")[0]]
        al = "r" if lb["left"] else "l"
        els = [c.text(lb["x"], lb["y"], lb["w"], lb["th"] + 0.04, it["title"], name=f"Item {i + 1} Title", size=t_pt,
                      min_size=t_pt, font_role="body_semibold", align=al, max_lines=2, line_spacing=1.06, balance=False)]
        if lb["sub"]:
            els.append(c.text(lb["x"], lb["y"] + lb["th"] + 0.04, lb["w"], lb["oh"] + 0.04, lb["sub"],
                              name=f"Item {i + 1} Detail", size=o_pt, min_size=o_pt, align=al, max_lines=1,
                              color=c.s["text_secondary"], balance=False))
        nodes[i] = (mk, els)
    m.add(card, "zoom_fade", "after", dur=560, scale_from=0.9, level="subtle")
    for k_, el in enumerate(hub_els):
        m.add(el, "fade", "with", delay=200 + k_ * 60, dur=360, level="subtle")
    living.halo(c, m, card, prst="roundRect", pad=0.08, delay=700,
                adj={"adj": int(min(50000, (c.radius() + 0.08) / (min(hw, hh) + 0.16) * 100000))})
    order = sorted(ring, key=lambda i: (ang[i] - 90) % 360)       # clockwise from the top
    for q, i in enumerate(order):
        mk, els = nodes[i]
        sp = [(e, el) for e, el in spokes.items() if i in e]
        trig = m.step
        for e, el in sp:
            m.add(el, "wipe", trig, direction=el.meta.get("direction", "left"), dur=380, level="subtle")
            trig = "with"
        for k_, el in enumerate(mk):
            m.add(el, "zoom_fade", trig if k_ == 0 else "with", delay=0 if (trig != "with" or k_) else 220, dur=380,
                  scale_from=0.5)
            trig = "with"
        for k_, el in enumerate(els):
            m.add(el, "fade", "with", delay=260 + k_ * 60, dur=340, level="subtle")
    for q, el in enumerate(chords.values()):
        m.add(el, "wipe", m.step if q == 0 else "with", direction=el.meta.get("direction", "left"), delay=q * 120,
              dur=420)
    avoid = [plan["hub_box"]] + [(pos[i][0] - nd_ / 2, pos[i][1] - nd_ / 2, pos[i][0] + nd_ / 2, pos[i][1] + nd_ / 2)
                                 for i in ring]
    for q, (e, p) in enumerate(plan["spokes"].items()):
        if p.length() >= 0.6:
            living.packets(c, m, p, name=f"Spoke Light {q + 1}", delay=600 + 300 * q, tail=2, count=1, avoid=avoid)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SWIM_2 = {"headline": "Who does what when a *new site* opens",
           "across": ["Order", "Go live"],
           "lanes": [{"name": "Branch IT", "cells": ["Ships the socket", "Plugs it in"]},
                     {"name": "Network team", "cells": ["", "Pushes the site policy"]}]}
_SWIM_4 = {"headline": "A policy change passes through *three teams*", "kicker": "Change process",
           "across": ["Request", "Review", "Build", "Release"],
           "lanes": [{"name": "Security", "cells": ["", "Checks the risk", "Writes the rule", ""]},
                     {"name": "Network", "cells": ["", "", "Tests it on the pilot", "Pushes it to every PoP"]},
                     {"name": "App owner", "cells": ["Asks for access", "", "", "Confirms it works"]}]}
_SWIM_5 = {"headline": "Moving a branch to Cato, stage by stage and *team by team*", "kicker": "Site cutover",
           "across": ["Plan", "Order", "Install", "Cut over", "Hand over"], "highlight": 4,
           "lanes": [{"name": "Project lead", "cells": ["Picks the cutover date", "Books the engineer", "", "", "Closes the change"]},
                     {"name": "Branch IT", "cells": ["", "Confirms the rack space", "Racks the socket", "Moves the users", ""]},
                     {"name": "Network team", "cells": ["Builds the site in the console", "", "Checks both tunnels", "Swings the default route", ""]},
                     {"name": "Security team", "cells": ["", "", "", "Watches the first hour", "Reviews the events"]},
                     {"name": "Service desk", "cells": ["", "", "", "", "Takes the first calls"]}],
           "source": "Sample content for the form check"}

_KB_2 = {"headline": "Two sites left before the *pilot closes*",
         "board": [{"title": "In progress", "cards": ["Lyon office"]},
                   {"title": "Live", "cards": ["Rotterdam warehouse"]}]}
_KB_3 = {"headline": "The rollout is *halfway* and nothing is stuck", "kicker": "Rollout status",
         "board": [{"title": "Next", "cards": ["Austin", "Denver", {"title": "Mexico City", "tag": "New ISP"}]},
                   {"title": "In progress", "cards": ["Lyon", {"title": "Madrid", "tag": "This week"}]},
                   {"title": "Live", "cards": ["Rotterdam", "Leeds", "Porto", "Gdansk"]}]}
_KB_4 = {"headline": "Where every workstream of the *migration* stands", "kicker": "Programme board",
         "highlight": "Testing",
         "board": [{"title": "Not started", "cards": ["Retire the old VPN", "Move guest Wi-Fi",
                                                       {"title": "Data centre links", "tag": "Q3"}]},
                   {"title": "Building", "cards": ["Site policies", {"title": "Client rollout plan", "tag": "Blocked"},
                                                    "Log export to the SIEM", "Admin roles", "Change templates"]},
                   {"title": "Testing", "cards": [{"title": "Branch sockets", "tag": "Pilot"}, "Remote users",
                                                   "Failover drills", "Firewall rules"]},
                   {"title": "Done", "cards": ["Account set up", "Identity provider linked", "Pilot sites chosen",
                                                "Support contacts agreed", "Training booked"]}],
         "source": "Sample content for the form check"}

_KB_STACKS = {"headline": "Forty sites, and *eleven* still to move", "kicker": "Cutover tracker", "highlight": 2,
              "board": [{"title": "Waiting", "cards": ["Austin", "Denver", {"title": "Mexico City", "tag": "New ISP"},
                                                         "Monterrey", "Lima"]},
                        {"title": "Moving this week", "cards": [{"title": "Lyon", "tag": "Friday"}, "Madrid", "Turin",
                                                                  "Bilbao"]},
                        {"title": "Live", "cards": ["Rotterdam", "Leeds", "Porto", "Gdansk", "Ghent"]},
                        {"title": "On hold", "cards": [{"title": "Cairo", "tag": "Lease"}, "Dubai"]}],
              "source": "Sample content for the form check"}

_DAY_3 = {"headline": "One morning to see the *platform working*",
          "slots": [{"time": "09:00", "title": "Where the network is today"},
                    {"time": "10:00", "title": "Build a site together", "kind": "exercise"},
                    {"time": "11:30", "title": "What we change first"}],
          "end": "12:30"}
_DAY_6 = {"headline": "The workshop day, *hour by hour*", "kicker": "Onsite agenda",
          "slots": [{"time": "09:00", "title": "Welcome and goals", "text": "What the pilot has to prove by June."},
                    {"time": "09:30", "title": "How traffic reaches the nearest PoP"},
                    {"time": "10:45", "title": "Coffee", "kind": "break"},
                    {"time": "11:00", "title": "Write a policy for the finance team", "kind": "exercise",
                     "text": "Small groups, one laptop each."},
                    {"time": "12:30", "title": "Lunch", "kind": "break"},
                    {"time": "13:30", "title": "Read the events from the pilot sites"}],
          "end": "15:00"}
_DAY_8 = {"headline": "A full day with both teams, from *first coffee* to the plan",
          "kicker": "Design workshop", "highlight": 4,
          "slots": [{"time": "08:30", "title": "Coffee", "kind": "break"},
                    {"time": "09:00", "title": "Where we are today", "text": "Sites, users and this year's renewals."},
                    {"time": "09:45", "title": "One policy for every user"},
                    {"time": "10:45", "title": "Design the first ten sites", "kind": "exercise",
                     "text": "Two groups, then we compare."},
                    {"time": "12:15", "title": "Lunch", "text": "upstairs", "kind": "break"},
                    {"time": "13:00", "title": "Threats and data in one rule base"},
                    {"time": "14:15", "title": "Plan the cutover weekends", "kind": "exercise"},
                    {"time": "15:30", "title": "What we agree today"}],
          "end": "16:15", "source": "Sample content for the form check"}

_DEP_3 = {"headline": "The pilot starts once *two things* land",
          "dependencies": [{"title": "Order signed"},
                           {"title": "Sockets shipped", "needs": ["Order signed"]},
                           {"title": "Pilot starts", "needs": ["Sockets shipped"]}]}
_DEP_3W = {"headline": "Everything starts with the *signed order*",
           "dependencies": [{"title": "Order signed"},
                            {"title": "Sockets shipped", "needs": ["Order signed"]},
                            {"title": "Engineers booked", "needs": ["Order signed"]}]}
_DEP_5 = {"headline": "The *identity provider* holds up three teams", "kicker": "Rollout order",
          "dependencies": [{"title": "Identity provider linked"},
                           {"title": "Remote user rollout", "needs": ["Identity provider linked"]},
                           {"title": "Site policies", "needs": ["Identity provider linked"]},
                           {"title": "Admin roles", "needs": ["Identity provider linked"]},
                           {"title": "Pilot sign-off", "needs": ["Site policies", "Remote user rollout"]}]}
_DEP_7 = {"headline": "What stands between us and the *first cutover*", "kicker": "Migration plan",
          "dependencies": [
              {"title": "Contract signed", "owner": "Procurement", "state": "Done"},
              {"title": "Identity provider linked", "needs": ["Contract signed"], "owner": "Security", "state": "Done"},
              {"title": "Sockets shipped", "needs": ["Contract signed"], "owner": "Logistics", "state": "In progress"},
              {"title": "Site policies", "needs": ["Identity provider linked"], "owner": "Network",
               "state": "In progress"},
              {"title": "Client rollout", "needs": ["Identity provider linked"], "owner": "Desktop team",
               "state": "Blocked"},
              {"title": "Admin roles", "needs": ["Identity provider linked"], "owner": "Security", "state": "Done"},
              {"title": "First cutover", "needs": ["Site policies", "Sockets shipped", "Client rollout"],
               "owner": "Project lead", "state": "Not started"}],
          "source": "Sample content for the form check"}
# the chain's fullest sample: the admin roles feed the cutover too, so no item is left as a dead end
_DEP_7C = {**_DEP_7, "dependencies": [dict(d, needs=["Site policies", "Sockets shipped", "Client rollout", "Admin roles"])
                                      if d["title"] == "First cutover" else d for d in _DEP_7["dependencies"]]}

SAMPLES = {
    "swimlanes": [_SWIM_2, _SWIM_4, _SWIM_5],
    ("dependencies", "chain"): [_DEP_3, _DEP_5, _DEP_7C],
    ("dependencies", "web"): [_DEP_3W, _DEP_5, _DEP_7],
    "day_plan": [_DAY_3, _DAY_6, _DAY_8],
    ("kanban", "board"): [_KB_2, _KB_3, _KB_4],
    ("kanban", "stacks"): [_KB_2, _KB_3, _KB_STACKS],
}
