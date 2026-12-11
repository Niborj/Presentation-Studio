"""Plug-in kinds for proposals and RFP responses (2.0): what is met, what is in and out, what could go wrong, who does
what, and the questions a buyer asks. These slides are read closely and often printed, so every state is drawn as a
shape and a word as well as a colour.

criteria  ticks     a sheet of requirements, each with its state mark (a filled, half or open Ring, or a dash) and
                    state word, beside a tally card whose lit arc is the share met
          gates     the same criteria grouped by state into columns, each under a plate with its count set large
scope     fence     a lit boundary around what is in scope, what is out set quieter outside it, assumptions in a strip
          columns   in scope, out of scope and what we assume as columns under three distinct marks
risks     register  a row per risk: a severity stamp worked out from likelihood and impact, the risk, two small level
                    meters, the mitigation and the owner
          heat      a 3 by 3 grid of likelihood against impact with a numbered marker for each risk in its cell, and
                    a numbered legend beside it
raci      (one)     tasks down, roles across, a lettered chip in each cell: R and A filled, C and I quiet
faq       (one)     each question at the left beside a lit Q mark, its answer at the right, rows parted by fading rules

Every layout plans before it draws: one function measures the content and returns the geometry, `fits` asks whether a
plan exists, and the layout draws the plan. A kind's own layout holds anything inside the kind's limits (it steps the
type down); its second layout hands back what it cannot hold.

raci and faq have one layout each (named `grid` and `pairs` in the plan). They are registered without a layout name:
the deal records a layout name only for kinds that have forms, so a named single layout reads as a fall-back in the
form check. Give `original="grid"` / `original="pairs"` when a second form is added.

Requirement lines, register cells, RACI rows and FAQ pairs are marked tabular, as the cells of a table drawn in shapes
are (`forms_data._cell`): they are a table's rows set as shapes, and the density check counts the prose around them.
"""
from __future__ import annotations

import re

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"
TOP = 2.2                            # content starts here, under a headline of up to two lines
TEXT_FLOOR = 6.42                    # text with no card under it may run this low (the source line sits at 6.56)
CAP = 10.5                           # small tracked capitals: state words, column labels


# ================================================================== shared pieces
def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _w1(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _nl(text: str, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72))


def _lh(n: int, role: str, pt: float, ls: float = 1.15) -> float:
    return textfit.text_height_pt(n, role, pt, ls) / 72


def _floor(spec: dict) -> float:
    """Where cards end: their shadows stay clear of the source line."""
    return 6.3 if spec.get("source") else 6.36


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 5.2 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60,
              container: int | None = None, color: str | None = None):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True, container=container,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True, container=container,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _t(c, x, y, w, h, text, *, name: str, pt: float, role: str = "body", color: str | None = None, ls: float = 1.15,
       container: int | None = None, tabular: bool = True, balance: bool = True, **kw):
    """Text set at the size its plan measured (it never steps down on its own: the plan already chose). Balancing
    keeps the line count the plan measured and only evens the lines, so no line ends on one lonely word."""
    el = c.text(x, y, w, h, text, name=name, size=pt, min_size=pt, font_role=role, color=color, line_spacing=ls,
                container=container, balance=balance, **kw)
    if tabular:
        el.meta["tabular"] = True
    return el


def _caps(c, x, y, w, text, *, name: str, color: str, pt: float = CAP, align: str = "l", spacing: float = 1.2,
          container: int | None = None):
    """A small tracked capital label on one line."""
    return c.text(x, y, w, 0.24, plain(str(text)).upper(), name=name, size=pt, min_size=pt, font_role="body_semibold",
                  color=color, spacing=spacing, max_lines=1, autofit=False, balance=False, align=align,
                  container=container)


def _open(name: str, spec: dict, ctx: Ctx, variant: str | None = None):
    rec = ctx.deck.add(name, "Title Only")
    if variant:
        rec.meta["variant"] = variant
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    return rec, c, m


def _glow(c, col: str, r: float = 5, a: float = 38):
    return fx.effects(fx.glow(col, r, a)) if c.dark else None


def _half(c, x: float, y: float, d: float, col: str, *, name: str, container: int | None = None) -> list:
    """A Ring half filled: the outline and its left half."""
    ring = c.shape("donut", x, y, d, d, name=name, fill=col, adj={"adj": 12000}, role="diagram", overlap_ok=True,
                   container=container)
    ins = d * 0.13
    half = c.shape("pie", x + ins, y + ins, d - 2 * ins, d - 2 * ins, name=f"{name} Half", fill=col, role="diagram",
                   overlap_ok=True, adj={"adj1": 5400000, "adj2": 16200000}, container=ring.id)
    return [ring, half]


# ------------------------------------------------------------------ states (criteria) drawn as shapes
STATES = ("met", "partial", "open", "na")
WORDS = {"met": "Met", "partial": "Partly", "open": "Open", "na": "N/A"}
_STATE = {"met": "met", "yes": "met", "done": "met", "pass": "met", "passed": "met", "compliant": "met", "complete": "met",
          "full": "met", "true": "met",
          "partial": "partial", "partly": "partial", "part": "partial", "in progress": "partial", "some": "partial",
          "partially met": "partial", "limited": "partial",
          "open": "open", "no": "open", "not met": "open", "gap": "open", "missing": "open", "false": "open", "fail": "open",
          "failed": "open", "todo": "open", "to do": "open", "planned": "open", "roadmap": "open",
          "na": "na", "n/a": "na", "n.a.": "na", "not applicable": "na", "none": "na", "-": "na"}


def _state(v) -> str | None:
    t = re.sub(r"[_\s]+", " ", plain(str(v if v is not None else "")).strip().lower())
    return _STATE.get(t) or _STATE.get(t.replace("-", " "))


# the line for the met requirements a `total` counts but the slide does not list ({n} is how many)
UNLISTED = {"unlisted": "The other {n}, met in full"}


def _labels(spec: dict) -> dict:
    lab = {**WORDS, **UNLISTED}
    given = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    for k, v in given.items():
        key = _state(k) or ("unlisted" if str(k).strip().lower() == "unlisted" else None)
        if key and str(v).strip():
            lab[key] = str(v).strip()
    return lab


def _criteria(spec: dict) -> list[dict]:
    out = []
    for it in spec.get("criteria") or []:
        if isinstance(it, str):
            it = {"text": it}
        if not isinstance(it, dict) or not str(it.get("text", "")).strip():
            continue
        out.append({"text": str(it["text"]).strip(), "state": _state(it.get("state")) or "open",
                    "raw": it.get("state"), "note": str(it.get("note") or "").strip()})
    return out


def _shows_tally(spec: dict) -> bool:
    """`tally: false` hides every count, in every layout (and `total` with them)."""
    return spec.get("tally", True) is not False


def _total(spec: dict, n: int) -> int:
    """`total`: how many requirements there are in all when the slide lists only some (46, beside the five that are not
    met in full). 0 when the slide gives none, or one that is not a whole number at least as large as its list."""
    v = spec.get("total")
    if v is None or isinstance(v, bool):
        return 0
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    try:
        t = int(str(v).replace(",", "").strip())
    except ValueError:
        return 0
    return t if t >= n else 0


def _tally(spec: dict, items: list[dict]) -> dict:
    """What the counts read. Against `total` when the slide gives one: the requirements it does not list count as met
    ("41 of 46" beside five exceptions), so no count ever claims "4 of 5" of a list that is a subset. `count` is each
    state's count, `of` the whole the share met is of (not applicable ones left out), `whole` every requirement, and
    `extra` how many are met but not listed."""
    count = {s: sum(1 for it in items if it["state"] == s) for s in STATES}
    total = _total(spec, len(items)) if _shows_tally(spec) else 0
    extra = max(0, total - len(items))
    count["met"] += extra
    whole = total or len(items)
    return {"count": count, "of": whole - count["na"], "whole": whole, "extra": extra}


def _mark(c, state: str, cx: float, cy: float, d: float, *, name: str, container: int | None = None,
          on_lit: bool = False) -> list:
    """A state as a shape: a filled Ring (met), a half-filled Ring (partly), an open Ring (open), a dash (n/a)."""
    lit = WHITE if on_lit else _lit(c)
    kw = {"role": "diagram", "overlap_ok": True, "container": container}
    x, y = cx - d / 2, cy - d / 2
    if state == "met":
        return [c.shape("ellipse", x, y, d, d, name=name, fill=lit, effects_raw=None if on_lit else _glow(c, lit), **kw)]
    if state == "partial":
        return _half(c, x, y, d, lit, name=name, container=container)
    if state == "open":
        col = WHITE if on_lit else c.s["text_secondary"]
        return [c.shape("donut", x, y, d, d, name=name, fill=col, adj={"adj": 12000}, **kw)]
    col = WHITE if on_lit else c.s["text_muted"]
    w, h = d * 0.66, max(0.045, d * 0.15)
    return [c.shape("roundRect", cx - w / 2, cy - h / 2, w, h, name=name, fill=col, adj={"adj": 50000}, **kw)]


def _word_color(c, state: str, fill: str | None) -> str:
    return c.accent_text if state == "met" else c.s["text_secondary"] if state in ("partial", "open") else _caption(c, fill)


# ================================================================== criteria: ticks (the kind's own layout)
TICK_ONE = ((20, 15, 0.34), (19, 14.5, 0.33), (18, 14, 0.32), (17, 13.5, 0.31), (16, 13, 0.3), (15, 12.5, 0.29),
            (14, 12, 0.28), (13, 11.5, 0.27), (12, 11, 0.26))
TICK_TWO = ((15, 12.5, 0.28), (14, 12, 0.27), (13.5, 11.5, 0.26), (13, 11, 0.26), (12.5, 11, 0.25), (12, 10.5, 0.24),
            (11.5, 10.5, 0.24))
TALLY_MIN = 3.0                       # the tally card's least height: its Ring, the count and the legend


def _ticks_plan(spec: dict, items: list | None = None, force: bool = False):
    items = _criteria(spec) if items is None else items
    n = len(items)
    if not n or (not 3 <= n <= 10 and not force):
        return None
    lab = _labels(spec)
    tally = _shows_tally(spec)
    t = _tally(spec, _criteria(spec))              # every criterion the slide gives, whether or not the sheet holds it
    room = _floor(spec) - TOP
    px, py, cgap = 0.32, 0.1, 0.5
    configs = (([(1, 3.1)] if n <= 5 else []) + [(2, 2.4)]) if tally else (([(1, 0.0)] if n <= 4 else []) + [(2, 0.0)])
    used = [s for s in STATES if t["count"][s]]    # the legend: a row for each state the counts hold
    last = None
    for cols, card_w in configs:
        gap = 0.35 if tally else 0.0
        lw = CW - (card_w + gap if tally else 0.0)
        per = -(-n // cols)
        colw = (lw - 2 * px - (cols - 1) * cgap) / cols
        for tp, np_, d in (TICK_ONE if cols == 1 else TICK_TWO):
            tw = colw - d - 0.2
            ok, body = True, []
            for it in items:
                ww = _w1(lab[it["state"]].upper(), "body_semibold", CAP, 1.2) + 0.16
                tl = _nl(it["text"], "body_semibold", tp, tw)
                nl = _nl(it["note"], "body", np_, tw - ww) if it["note"] else 0
                ok = ok and tl <= (3 if cols == 1 else 2) and nl <= 2 and tw - ww > 1.0
                th = _lh(tl, "body_semibold", tp, 1.12)
                mh = max(_lh(1, "body_semibold", CAP), _lh(nl, "body", np_) if nl else 0.0)
                body.append({"th": th, "mh": mh, "nh": _lh(nl, "body", np_) if nl else 0.0, "ww": ww,
                             "h": th + 0.04 + mh})
            groups = [list(range(k * per, min(n, (k + 1) * per))) for k in range(cols)]
            rp = 0.08
            need = max(sum(body[i]["h"] + 2 * rp for i in g) for g in groups) + 2 * py
            last = {"items": items, "lab": lab, "tally": tally, "card_w": card_w, "lw": lw, "gap": gap, "px": px,
                    "py": py, "cgap": cgap, "cols": cols, "per": per, "colw": colw, "tp": tp, "np": np_, "d": d,
                    "tw": tw, "body": body, "groups": groups, "rp": rp, "need": need, "room": room, "used": used,
                    "t": t}
            if ok and need <= room:
                return _ticks_finish(last)
    return _ticks_finish(last) if force and last else None


def _ticks_finish(p: dict) -> dict:
    """Short lists grow: the rows take more air (to a cap) so the sheet fills the frame, and the sheet is never
    shorter than the tally card beside it."""
    slack = max(0.0, p["room"] - p["need"])
    p["rp"] += min(0.2, slack * 0.55 / (2 * p["per"]))
    hs = [sum(p["body"][i]["h"] + 2 * p["rp"] for i in g) for g in p["groups"]]
    p["col_hs"] = hs
    p["list_h"] = max(hs) + 2 * p["py"]
    p["H"] = min(p["room"], max(p["list_h"], TALLY_MIN if p["tally"] else 0.0))
    p["y0"] = TOP + max(0.0, (p["room"] - p["H"]) / 2 - 0.06)
    return p


def _criteria_warn(ctx: Ctx, spec: dict) -> None:
    items = _criteria(spec)
    for it in items:
        if it["raw"] is not None and _state(it["raw"]) is None:
            ctx.warnings.append(f"slide {ctx.slide_no}: criteria state '{it['raw']}' is not met, partial, open or na; "
                                "drawn as open")
    v = spec.get("total")
    if v is not None and _shows_tally(spec) and not _total(spec, len(items)):
        ctx.warnings.append(f"slide {ctx.slide_no}: criteria total '{v}' is not a whole number at least as large as the "
                            f"{len(items)} criteria listed; the counts are of the list alone")


@kind("criteria", group="proof",
      purpose="Show where each requirement or success criterion stands: met, partly met, open or not applicable.",
      use_when="An RFP compliance summary, the acceptance criteria of a pilot, or the exit gates of a phase. 3-10 "
               "criteria of a short line each, every one with a state and an optional note of a few words. When the "
               "slide lists only some of a larger set (the five exceptions of 46 requirements), give `total: 46`: every "
               "count then reads against it (\"41 of 46\"), and the requirements not listed count as met, so list every "
               "one that is not. `tally: false` hides every count in every layout, `total` with them.",
      required=["headline", "criteria"], optional=["kicker", "total", "tally", "labels", "source"],
      limits={"criteria": [3, 10], "text_words": 8, "note_words": 6, "states": ["met", "partial", "open", "na"]},
      motion="The sheet rises and its lines arrive in reading order, each state mark landing with its line; then the "
             "tally's lit arc sweeps round to the share met and the count lands inside it.",
      original="ticks", fits=lambda s: _ticks_plan(s) is not None, signature={"criteria"},
      aliases=("requirements", "compliance", "acceptance"))
def criteria(spec: dict, ctx: Ctx):
    """A sheet of requirements, each with a state mark and word under it, beside a tally card whose lit arc is the
    share met and which reads "7 of 9" inside (or "41 of 46" with a `total`, when the sheet lists the exceptions)."""
    rec, c, m = _open("criteria", spec, ctx)
    _criteria_warn(ctx, spec)
    items = clamp_items(_criteria(spec), 3, 10, ctx, "criteria.criteria")
    p = _ticks_plan(spec, items, force=True)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    lab, lw, H, y0, d = p["lab"], p["lw"], p["H"], p["y0"], p["d"]
    lit = _lit(c)
    sheet = c.panel(L, y0, lw, H, name="Criteria Sheet")
    on = sheet.id
    base = y0 + p["py"] + (H - p["list_h"]) / 2
    flh = _lh(1, "body_semibold", p["tp"], 1.12)
    rows = []
    for k, g in enumerate(p["groups"]):
        x0 = L + p["px"] + k * (p["colw"] + p["cgap"])
        y = base
        for j, i in enumerate(g):
            it, b = items[i], p["body"][i]
            rule = _hairline(c, x0, y, p["colw"], name=f"Criterion {i + 1} Rule", container=on) if j else None
            top = y + p["rp"]
            marks = _mark(c, it["state"], x0 + d / 2, top + flh / 2, d, name=f"Criterion {i + 1} Mark", container=on)
            tx = x0 + d + 0.2
            title = _t(c, tx, top, p["tw"], b["th"] + 0.05, it["text"], name=f"Criterion {i + 1} Text", pt=p["tp"],
                       role="body_semibold", ls=1.12, container=on,
                       color=c.s["text"] if it["state"] != "na" else c.s["text_secondary"])
            my = top + b["th"] + 0.04
            lift = max(0.0, (_lh(1, "body", p["np"]) - _lh(1, "body_semibold", CAP)) * 0.6) if it["note"] else 0.0
            word = _caps(c, tx, my + lift, b["ww"], lab[it["state"]], name=f"Criterion {i + 1} State",
                         color=_word_color(c, it["state"], sheet.fill), container=on)
            note = _t(c, tx + b["ww"], my, p["tw"] - b["ww"], b["nh"] + 0.05, it["note"], name=f"Criterion {i + 1} Note",
                      pt=p["np"], container=on, color=c.s["text_secondary"]) if it["note"] else None
            rows.append((rule, marks, word, title, note))
            y += b["h"] + 2 * p["rp"]
    divider = None
    if p["cols"] == 2:
        divider = _hairline(c, L + p["px"] + p["colw"] + p["cgap"] / 2, base + 0.06, 0, name="Column Divider",
                            vertical=True, length=max(p["col_hs"]) - 0.12, container=on)

    # ---- the tally card
    card = track = num = tword = None
    arcs, legend = [], []
    if p["tally"]:
        cw_ = p["card_w"]
        cx0 = L + lw + p["gap"]
        card = c.panel(cx0, y0, cw_, H, name="Tally Card")
        count, appl = p["t"]["count"], p["t"]["of"]          # against `total` when the slide gives one
        used = p["used"]
        leg_h = 0.3 * len(used)
        dr = max(1.3, min(cw_ - 0.7, H - 0.62 - 0.26 - leg_h, 2.3))
        block = dr + 0.26 + leg_h
        ry = y0 + (H - block) / 2
        ccx, ccy = cx0 + cw_ / 2, ry + dr / 2
        th = 0.1
        track = c.ring(ccx, ccy, dr, name="Tally Track", color=c.s["text_muted"], alpha=30, thickness=th, role="decor")[0]
        track.container = card.id
        share = count["met"] / appl if appl else 0.0
        if share >= 0.999:
            arcs.append(c.ring(ccx, ccy, dr, name="Tally Met", color=lit, thickness=th, role="diagram",
                               effects_raw=_glow(c, lit, 6, 40))[0])
        elif share > 0:
            arcs.append(c.arc(ccx, ccy, dr, 270, (270 + 360 * share) % 360, name="Tally Met", color=lit, thickness=th,
                              effects_raw=_glow(c, lit, 6, 40)))
        if count["partial"] and appl:
            s0 = 270 + 360 * share
            arcs.append(c.arc(ccx, ccy, dr, s0 % 360, (s0 + 360 * count["partial"] / appl) % 360, name="Tally Partly",
                              color=lit, alpha=38, thickness=th))
        for a in arcs:
            a.container = card.id
        inner = dr * (1 - 2 * th) * 0.78
        txt = f"{count['met']} of {appl}"
        size = textfit.fit(txt, "headline", inner * 72, 0.9 * 72, 40, 18, 0.9, max_lines=1).pt
        vh = _lh(1, "headline", size, 0.9) + 0.04
        grp = vh + 0.04 + 0.22
        num = c.text(ccx - inner / 2, ccy - grp / 2, inner, vh, txt, name="Tally Count", size=size, min_size=size,
                     font_role="headline", align="ctr", line_spacing=0.9, number=True, max_lines=1, autofit=False,
                     balance=False, container=card.id)
        tword = _caps(c, ccx - inner / 2, ccy - grp / 2 + vh + 0.04, inner, lab["met"], name="Tally Word",
                      color=c.accent_text, align="ctr", container=card.id)
        lx, lwid = cx0 + 0.32, cw_ - 0.64
        for j, s in enumerate(used):
            yy = ry + dr + 0.26 + j * 0.3
            mk = _mark(c, s, lx + 0.1, yy + 0.13, 0.2, name=f"Legend {WORDS[s]} Mark", container=card.id)
            lt = _t(c, lx + 0.32, yy + 0.015, lwid - 0.32 - 0.42, 0.26, lab[s], name=f"Legend {WORDS[s]}", pt=13,
                    color=c.s["text"], container=card.id, max_lines=1)
            ln = _t(c, lx + lwid - 0.42, yy + 0.015, 0.42, 0.26, str(count[s]), name=f"Legend {WORDS[s]} Count", pt=13,
                    role="body_semibold", align="r", container=card.id, max_lines=1)
            legend.append((mk, lt, ln))

    # ---- motion: the sheet and its lines in reading order, then the tally sweeps round
    m.add(sheet, "float_up", "after", dur=520, offset=0.02, level="subtle")
    m.add(divider, "wipe", "with", direction="top", delay=200, dur=500)
    for i, (rule, marks, word, title, note) in enumerate(rows):
        dl = 160 + i * 100
        m.add(rule, "wipe", "with", direction="left", delay=dl - 60, dur=420)
        for e in marks:
            m.add(e, "zoom_fade", "with", delay=dl + 60, dur=380, scale_from=0.4, level="subtle")
        m.add(title, "fade", "with", delay=dl, dur=380, level="subtle")
        m.add(word, "fade", "with", delay=dl + 120, dur=340)
        m.add(note, "fade", "with", delay=dl + 140, dur=380)
    if card is not None:
        m.add(card, "float_up", "with", delay=240, dur=520, offset=0.02, level="subtle")
        m.add(track, "fade", "with", delay=420, dur=400)
        for k, a in enumerate(arcs):
            m.add(a, "wheel", m.step if k == 0 else "after", dur=900 if k == 0 else 500, level="subtle")
        m.add(num, "zoom_fade", "with", delay=250, dur=500, scale_from=0.8, level="subtle")
        m.add(tword, "fade", "with", delay=420, dur=400)
        for j, (mk, lt, ln) in enumerate(legend):
            for e in mk:
                m.add(e, "fade", "with", delay=500 + j * 90, dur=300)
            m.add(lt, "fade", "with", delay=500 + j * 90, dur=300)
            m.add(ln, "fade", "with", delay=540 + j * 90, dur=300)
        living.halo(c, m, track, pad=0.06, delay=1200, period=3600)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== criteria: gates
GATE_LADDER = ((20, 15), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13.5, 11.5), (13, 11), (12.5, 10.5),
               (12, 10.5))
GATE_NUM = 46


def _gates_plan(spec: dict):
    items = _criteria(spec)
    n = len(items)
    if not 3 <= n <= 10:
        return None
    lab = _labels(spec)
    tally, t = _shows_tally(spec), _tally(spec, items)
    groups = [(s, [it for it in items if it["state"] == s]) for s in STATES]
    if t["extra"]:                                                   # what `total` counts and the slide does not list
        groups[0] = ("met", groups[0][1] + [{"text": lab["unlisted"].replace("{n}", str(t["extra"])), "note": "",
                                             "state": "met", "rest": True}])
    groups = [(s, g) for s, g in groups if g]                        # a column for each state present
    if len(groups) < 2:
        return None                                                  # one state alone is a plain list
    room = _floor(spec) - TOP
    G = len(groups)
    gg, sg, pad = 0.3, 0.34, 0.26
    vh = _lh(1, "headline", GATE_NUM, 0.9) + 0.04 if tally else 0.0
    ph = 0.24 + 0.24 + (0.1 + vh + 0.18 if tally else 0.22)          # word line, count (`tally: false`: no count)
    by_size = sorted(range(G), key=lambda k: -len(groups[k][1]))
    for tp, np_ in GATE_LADDER:
        for split in (0, 1, 2):
            subs = [1] * G
            for k in by_size[:split]:
                if len(groups[k][1]) >= 4:
                    subs[k] = 2
            if split and sum(subs) - G < split:
                continue
            units = sum(subs)
            uw = (CW - gg * (G - 1) - sg * (units - G)) / units
            if uw < 2.0:
                continue
            gws = [uw * s_ + sg * (s_ - 1) for s_ in subs]
            ok, bodies, rows = True, [], []
            for k, (s, g) in enumerate(groups):
                if _w1(lab[s].upper(), "body_semibold", 11, 1.4) + 0.42 > gws[k] - 2 * pad:
                    ok = False
                per = -(-len(g) // subs[k])
                sw = (gws[k] - 2 * pad - (subs[k] - 1) * sg) / subs[k]
                hs = []
                for it in g:
                    role = "body" if it.get("rest") else "body_semibold"
                    tl = _nl(it["text"], role, tp, sw)
                    nl = _nl(it["note"], "body", np_, sw) if it["note"] else 0
                    ok = ok and tl <= 3 and nl <= 2
                    th, nh = _lh(tl, role, tp, 1.12), (_lh(nl, "body", np_) if nl else 0.0)
                    hs.append({"th": th, "nh": nh, "h": th + (0.04 + nh if nl else 0.0) + 0.24})
                colh = [sum(x["h"] for x in hs[j * per:(j + 1) * per]) for j in range(subs[k])]
                bodies.append(max(colh) + 0.24)
                rows.append(hs)
            need = ph + 0.18 + max(bodies)
            if ok and need <= room:
                # room to spare goes to the counts first, then to air between the items
                slack = room - need
                num, vh2, ph2 = GATE_NUM, vh, ph
                if tally:
                    num = min(66.0, GATE_NUM + slack * 10)
                    vh2 = _lh(1, "headline", num, 0.9) + 0.04
                    ph2 = ph - vh + vh2
                    slack = max(0.0, slack - (ph2 - ph))
                deep = max(-(-len(g) // subs[k]) for k, (_, g) in enumerate(groups))
                grow = min(0.14, slack * 0.5 / deep)
                body_h = max(bodies) + grow * deep
                return {"items": items, "lab": lab, "groups": groups, "subs": subs, "gws": gws, "gg": gg, "sg": sg,
                        "pad": pad, "ph": ph2, "vh": vh2, "num": num, "tp": tp, "np": np_, "rows": rows,
                        "grow": grow, "body_h": body_h, "total": ph2 + 0.18 + body_h, "room": room, "n": n,
                        "tally": tally, "t": t}
    return None


@form("criteria", "gates", original="ticks", fits=lambda s: _gates_plan(s) is not None)
def criteria_gates(spec: dict, ctx: Ctx):
    """The criteria grouped by state into columns, each under a plate whose count is set large; the met plate is the
    lit one. For "where do we stand" at a glance, when at least two states are present. With a `total` the counts
    read against it and the met column ends on a line for the ones not listed; `tally: false` drops the counts."""
    from .signature import feature_panel
    p = _gates_plan(spec)
    if p is None:
        return hand_back("criteria", spec, ctx, "criteria 'gates' needs 3-10 criteria in at least two states, with "
                         "lines short enough for their columns; drawn as ticks")
    rec, c, m = _open("criteria", spec, ctx, "gates")
    _criteria_warn(ctx, spec)
    lab, groups, gws, pad, ph, vh = p["lab"], p["groups"], p["gws"], p["pad"], p["ph"], p["vh"]
    y0 = TOP + max(0.0, (p["room"] - p["total"]) / 2 - 0.06)
    num_pt, grow = p["num"], p["grow"]
    by = y0 + ph + 0.18
    sheet = c.panel(L, by, CW, p["body_h"], name="Criteria Sheet")
    on = sheet.id
    x = L
    cols, dividers = [], []
    for k, (s, g) in enumerate(groups):
        gw = gws[k]
        hot = s == "met"
        nm = WORDS[s].replace("/", "")
        plate = feature_panel(c, x, y0, gw, ph, name=f"{nm} Plate") if hot else c.panel(x, y0, gw, ph, name=f"{nm} Plate")
        mk = _mark(c, s, x + pad + 0.12, y0 + 0.24 + 0.12, 0.24, name=f"{nm} Mark", container=plate.id, on_lit=hot)
        wd = _caps(c, x + pad + 0.38, y0 + 0.245, gw - 2 * pad - 0.38, lab[s], name=f"{nm} Word", pt=11, spacing=1.4,
                   color=WHITE if hot else c.s["text_secondary"], container=plate.id)
        num = of = None
        if p["tally"]:                                   # the count, against `total` when the slide gives one
            ny = y0 + 0.24 + 0.24 + 0.1
            cnt = str(p["t"]["count"][s])
            nw = _w1(cnt, "headline", num_pt) + 0.08
            num = c.text(x + pad, ny, nw + 0.1, vh, cnt, name=f"{nm} Count", size=num_pt, min_size=num_pt,
                         font_role="headline", color=WHITE if hot else c.s["text"], line_spacing=0.9, number=not hot,
                         max_lines=1, autofit=False, balance=False, container=plate.id)
            of = c.text(x + pad + nw + 0.12, ny + vh - 0.42, gw - 2 * pad - nw - 0.12, 0.3, f"of {p['t']['whole']}",
                        name=f"{nm} Of", size=15, min_size=15, color=WHITE if hot else c.s["text_secondary"],
                        max_lines=1, autofit=False, balance=False, container=plate.id)
        subs = p["subs"][k]
        per = -(-len(g) // subs)
        sw = (gw - 2 * pad - (subs - 1) * p["sg"]) / subs
        made = []
        for j in range(subs):
            sx = x + pad + j * (sw + p["sg"])
            yy = by + 0.12
            for q, it in enumerate(g[j * per:(j + 1) * per]):
                r = p["rows"][k][j * per + q]
                idx = j * per + q + 1
                rule = _hairline(c, sx, yy, sw, name=f"{nm} Item {idx} Rule", container=on) if q else None
                ty = yy + 0.12 + grow / 2
                rest = it.get("rest")                    # the met ones `total` counts and the slide does not list
                t = _t(c, sx, ty, sw, r["th"] + 0.05, it["text"], name=f"{nm} Unlisted Count" if rest else f"{nm} Item {idx}",
                       pt=p["tp"], role="body" if rest else "body_semibold", ls=1.12, container=on,
                       color=c.s["text"] if s != "na" and not rest else c.s["text_secondary"])
                nt = _t(c, sx, ty + r["th"] + 0.04, sw, r["nh"] + 0.05, it["note"], name=f"{nm} Item {idx} Note",
                        pt=p["np"], color=c.s["text_secondary"], container=on) if it["note"] else None
                made.append((rule, t, nt))
                yy += r["h"] + grow
        if subs == 2:
            dividers.append(_hairline(c, x + pad + sw + p["sg"] / 2, by + 0.18, 0, name=f"{nm} Divider", vertical=True,
                                      length=p["body_h"] - 0.36, container=on, alpha=35))
        if k < len(groups) - 1:
            dividers.append(_hairline(c, x + gw + p["gg"] / 2, by + 0.12, 0, name=f"{nm} Column Rule", vertical=True,
                                      length=p["body_h"] - 0.24, container=on))
        cols.append((plate, mk, wd, num, of, made, hot))
        x += gw + p["gg"]

    # ---- motion: the plates arrive left to right with their counts; then the sheet, and each column's items under them
    for k, (plate, mk, wd, num, of, made, hot) in enumerate(cols):
        dl = k * 160
        m.add(plate, "zoom_fade" if hot else "float_up", "after" if k == 0 else "with", delay=dl, dur=560, scale_from=0.94,
              offset=0.02, level="subtle")
        for e in mk:
            m.add(e, "zoom_fade", "with", delay=dl + 200, dur=360, scale_from=0.4)
        m.add(wd, "fade", "with", delay=dl + 200, dur=360)
        m.add(num, "zoom_fade", "with", delay=dl + 150, dur=520, scale_from=0.7, level="subtle")
        m.add(of, "fade", "with", delay=dl + 300, dur=360)
    m.add(sheet, "float_up", m.step, dur=520, offset=0.02, level="subtle")
    for d_ in dividers:
        m.add(d_, "wipe", "with", direction="top", delay=200, dur=480)
    for k, (plate, mk, wd, num, of, made, hot) in enumerate(cols):
        dl = 160 + k * 140
        for q, (rule, t, nt) in enumerate(made):
            m.add(rule, "wipe", "with", direction="left", delay=dl + q * 80, dur=380)
            m.add(t, "fade", "with", delay=dl + q * 80, dur=360, level="subtle")
            m.add(nt, "fade", "with", delay=dl + 60 + q * 80, dur=360)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== scope: fence (the kind's own layout)
def _scope_lists(spec: dict):
    def clean(v):
        return [str(x).strip() for x in v if str(x).strip()] if isinstance(v, (list, tuple)) else []
    return clean(spec.get("in_scope")), clean(spec.get("out_of_scope")), clean(spec.get("assumptions"))


FENCE = ((22, 18, 0.24), (20, 17, 0.23), (19, 16, 0.22), (18, 15, 0.21), (17, 14.5, 0.2), (16, 14, 0.19),
         (15, 13.5, 0.18), (14, 13, 0.17), (13, 12, 0.16), (12, 11.5, 0.15))
IN_W = 0.62                             # the enclosure's share of the width
IPAD, IHEAD = 0.28, 0.38                # the enclosure's padding; its label and the air under it


def _strip_plan(asm: list, cap: float, max_h: float, label: str = "We assume"):
    """The assumptions strip: its label at the left, the assumptions side by side after it (four of them in two rows
    of two when four across would wrap). The largest size whose strip is no taller than `max_h`."""
    if not asm:
        return None
    lab_w = _w1(label.upper(), "body_semibold", 11, 1.6) + 0.45
    k = len(asm)
    layouts = [k] + ([2] if k == 4 else [])
    sizes = [x for x in (16, 15, 14, 13.5, 13, 12.5, 12) if x <= cap] or [12]
    best = None
    for ap in sizes:
        for across in layouts:
            aw = (CW - 0.6 - lab_w - 0.45 * (across - 1)) / across
            if max(_nl(a, "body", ap, aw) for a in asm) > (3 if across == k else 2):
                continue
            hs = [_h(a, "body", ap, aw) for a in asm]
            rows = [max(hs[r * across:(r + 1) * across]) for r in range(-(-k // across))]
            h = max(sum(rows) + 0.08 * (len(rows) - 1), 0.26) + 0.32
            plan = {"lab_w": lab_w, "aw": aw, "ap": ap, "hs": hs, "rows": rows, "across": across, "h": h}
            best = best or plan
            if h <= max_h:
                return plan
    return {**best, "over": True} if best else None


def _fence_plan(spec: dict, force: bool = False):
    ins, outs, asm = _scope_lists(spec)
    if not ins or (not (2 <= len(ins) <= 7 and 1 <= len(outs) <= 6 and len(asm) <= 4) and not force):
        return None
    ins, outs, asm = ins[:7], outs[:6], asm[:4]
    room = _floor(spec) - TOP
    ew = CW * IN_W
    ox = L + ew + 0.3 + IPAD                    # what is out sits on a quiet card of its own beside the fence
    ow = R - IPAD - ox
    last = None
    for tp, op, d in FENCE:
        od = d * 0.85
        otw = ow - od - 0.18
        olines = [_nl(t, "body", op, otw) for t in outs]
        ohs = [max(od, _lh(k, "body", op)) for k in olines]
        out_need = 2 * IPAD + IHEAD + sum(ohs) + 0.1 * (len(outs) - 1)
        for icols in ((1,) if len(ins) <= 3 else (2, 1)):
            iw = (ew - 2 * IPAD - (icols - 1) * 0.45) / icols
            itw = iw - d - 0.18
            lines = [_nl(t, "body", tp, itw) for t in ins]
            ihs = [max(d, _lh(k, "body", tp)) for k in lines]
            per = -(-len(ins) // icols)
            colh = max(sum(ihs[k * per:(k + 1) * per]) + 0.1 * (len(ihs[k * per:(k + 1) * per]) - 1) for k in range(icols))
            enc_need = 2 * IPAD + IHEAD + colh
            strip = _strip_plan(asm, tp - 2, room - max(enc_need, out_need) - 0.2)
            sh = strip["h"] + 0.2 if strip else 0.0
            main = room - sh
            last = {"ins": ins, "outs": outs, "asm": asm, "strip": strip, "sh": sh, "ew": ew, "ox": ox, "ow": ow,
                    "icols": icols, "iw": iw, "itw": itw, "tp": tp, "op": op, "d": d, "od": od, "otw": otw, "ihs": ihs,
                    "ohs": ohs, "per": per, "enc_need": enc_need, "out_need": out_need, "main": main, "room": room}
            if (max(lines) <= 2 and max(olines) <= 3 and enc_need <= main and out_need <= main
                    and not (strip and strip.get("over"))):
                return _fence_finish(last)
    return _fence_finish(last) if force and last else None


def _fence_finish(p: dict) -> dict:
    """The enclosure is one large object: it takes most of the room left over, and its lines spread into it."""
    need = max(p["enc_need"], p["out_need"])
    p["enc_h"] = min(p["main"], need + max(0.0, p["main"] - need) * 0.6)
    p["ig"] = 0.1 + (min(0.36, (p["enc_h"] - p["enc_need"]) * 0.6 / (p["per"] - 1)) if p["per"] > 1 else 0.0)
    n_out = len(p["outs"])
    p["og"] = 0.1 + (min(0.3, (p["enc_h"] - p["out_need"]) * 0.5 / (n_out - 1)) if n_out > 1 else 0.0)
    p["og"] = min(p["og"], p["ig"] + 0.1)              # the list outside keeps the rhythm of the one inside
    total = p["enc_h"] + p["sh"]
    p["y0"] = TOP + max(0.0, (p["room"] - total) / 2 - 0.06)
    return p


def _rr_path(x: float, y: float, w: float, h: float, r: float) -> living.Path:
    """A closed rounded rectangle as one path, clockwise from the top left, so light can run round it."""
    k = living.K_ARC * r
    p = living.Path((x + r, y), closed=True)
    pts = [((x + w - r, y), None), ((x + w, y + r), ((x + w - r + k, y), (x + w, y + r - k))),
           ((x + w, y + h - r), None), ((x + w - r, y + h), ((x + w, y + h - r + k), (x + w - r + k, y + h))),
           ((x + r, y + h), None), ((x, y + h - r), ((x + r - k, y + h), (x, y + h - r + k))),
           ((x, y + r), None), ((x + r, y), ((x, y + r - k), (x + r - k, y)))]
    for end, ctrl in pts:
        if ctrl is None:
            p.segs += living.Path.line(p.end, end).segs
        else:
            p.segs.append((ctrl[0], ctrl[1], end))
    return p


@kind("scope", group="narrative",
      purpose="Draw the line around the work: what is in scope, what is left out, and what the plan takes as given.",
      use_when="A proposal, statement of work or pilot plan that has to be clear about its boundaries. 2-7 things in "
               "scope, 1-6 out of scope and up to 4 assumptions, each a short line.",
      required=["headline", "in_scope", "out_of_scope"], optional=["assumptions", "kicker", "source"],
      limits={"in_scope": [2, 7], "out_of_scope": [1, 6], "assumptions": [0, 4], "item_words": 9, "assumption_words": 8},
      motion="The enclosure rises and its boundary lights; what is in scope arrives inside it, what is out arrives "
             "on its card beside it, and the assumptions strip follows. Light rests on the boundary.",
      original="fence", fits=lambda s: _fence_plan(s) is not None, signature={"in_scope", "out_of_scope"},
      aliases=("in_out", "boundaries"))
def scope(spec: dict, ctx: Ctx):
    """One large enclosure with a lit boundary holds what is in scope; what is out sits outside it on a quieter card,
    under open Rings, and the assumptions run as a strip beneath."""
    rec, c, m = _open("scope", spec, ctx)
    ins, outs, asm = _scope_lists(spec)
    clamp_items(ins, 2, 7, ctx, "scope.in_scope")
    clamp_items(outs, 1, 6, ctx, "scope.out_of_scope")
    clamp_items(asm, 0, 4, ctx, "scope.assumptions")
    p = _fence_plan(spec, force=True)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    lit = _lit(c)
    y0, ew, eh, d = p["y0"], p["ew"], p["enc_h"], p["d"]
    enc = c.panel(L, y0, ew, eh, name="In Scope Area")
    path = _rr_path(L, y0, ew, eh, min(c.radius(), 0.45 * min(ew, eh)))
    fence = living.link(c, path, name="Scope Boundary", width=1.8)
    in_lab = _caps(c, L + IPAD, y0 + IPAD - 0.04, ew - 2 * IPAD, "In scope", name="In Scope Label", pt=11, spacing=1.6,
                   color=c.accent_text, container=enc.id)
    per, ig = p["per"], p["ig"]
    block = max(sum(p["ihs"][k * per:(k + 1) * per]) + ig * (len(p["ihs"][k * per:(k + 1) * per]) - 1)
                for k in range(p["icols"]))
    area = eh - 2 * IPAD - IHEAD
    iy0 = y0 + IPAD + IHEAD + max(0.0, (area - block) / 2)
    flh = _lh(1, "body", p["tp"])
    made_in = []
    for i, t in enumerate(p["ins"]):
        k, j = divmod(i, per)
        x = L + IPAD + k * (p["iw"] + 0.45)
        y = iy0 + sum(p["ihs"][k * per + q] + ig for q in range(j))
        mk = c.shape("ellipse", x, y + (flh - d) / 2, d, d, name=f"In Scope {i + 1} Mark", fill=lit, role="diagram",
                     overlap_ok=True, container=enc.id, effects_raw=_glow(c, lit))
        tx = _t(c, x + d + 0.18, y, p["itw"], p["ihs"][i] + 0.05, t, name=f"In Scope {i + 1}", pt=p["tp"],
                color=c.s["text"], container=enc.id)
        made_in.append((mk, tx))
    # what is out sits beside the fence on a quieter card, as tall as its list
    ox, od = p["ox"], p["od"]
    ocx = L + ew + 0.3
    oh = 2 * IPAD + IHEAD + sum(p["ohs"]) + p["og"] * (len(p["outs"]) - 1)
    out_card = c.panel(ocx, y0, R - ocx, oh, name="Out Of Scope Card")
    out_lab = _caps(c, ox, y0 + IPAD - 0.04, p["ow"], "Out of scope", name="Out Of Scope Label", pt=11, spacing=1.6,
                    color=c.s["text_secondary"], container=out_card.id)
    oflh = _lh(1, "body", p["op"])
    made_out, y = [], y0 + IPAD + IHEAD
    for i, t in enumerate(p["outs"]):
        mk = c.shape("donut", ox, y + (oflh - od) / 2, od, od, name=f"Out Of Scope {i + 1} Mark", fill=c.s["text_muted"],
                     adj={"adj": 12000}, role="diagram", overlap_ok=True, container=out_card.id)
        tx = _t(c, ox + od + 0.18, y, p["otw"], p["ohs"][i] + 0.05, t, name=f"Out Of Scope {i + 1}", pt=p["op"],
                color=c.s["text_secondary"], container=out_card.id)
        made_out.append((mk, tx))
        y += p["ohs"][i] + p["og"]
    strip = None
    if p["strip"]:
        st = p["strip"]
        sy = y0 + eh + 0.2
        panel = c.panel(L, sy, CW, st["h"], name="Assumptions Strip")
        slab = _caps(c, L + 0.3, sy + 0.16 + max(0.0, (_lh(1, "body", st["ap"]) - 0.2) / 2), st["lab_w"] - 0.3, "We assume",
                     name="Assumptions Label", pt=11, spacing=1.6, color=c.s["text_secondary"], container=panel.id)
        els = []
        for i, a in enumerate(p["asm"]):
            r_, k_ = divmod(i, st["across"])
            x = L + 0.3 + st["lab_w"] + k_ * (st["aw"] + 0.45)
            y_ = sy + 0.16 + sum(st["rows"][:r_]) + 0.08 * r_
            rule = _hairline(c, x - 0.225, sy + 0.12, 0, name=f"Assumption {i + 1} Rule", vertical=True,
                             length=st["h"] - 0.24, container=panel.id) if r_ == 0 else None
            t = _t(c, x, y_, st["aw"], st["hs"][i] + 0.05, a, name=f"Assumption {i + 1}", pt=st["ap"],
                   color=c.s["text_secondary"], container=panel.id)
            els.append((rule, t))
        strip = (panel, slab, els)

    # ---- motion: the fence, what it holds, what it leaves out, what it assumes; light keeps running round it
    m.add(enc, "float_up", "after", dur=560, offset=0.02, level="subtle")
    m.add(fence, "fade", "with", delay=260, dur=800, level="subtle")
    m.add(in_lab, "fade", "with", delay=200, dur=380)
    for i, (mk, tx) in enumerate(made_in):
        m.add(mk, "zoom_fade", "with", delay=420 + i * 110, dur=380, scale_from=0.4, level="subtle")
        m.add(tx, "fade", "with", delay=440 + i * 110, dur=380, level="subtle")
    m.add(out_card, "float_up", m.step, dur=480, offset=0.02, level="subtle")
    m.add(out_lab, "fade", "with", delay=120, dur=380, level="subtle")
    for i, (mk, tx) in enumerate(made_out):
        m.add(mk, "fade", "with", delay=120 + i * 100, dur=360)
        m.add(tx, "fade", "with", delay=140 + i * 100, dur=380, level="subtle")
    if strip is not None:
        panel, slab, els = strip
        m.add(panel, "float_up", "after", dur=500, offset=0.02, level="subtle")
        m.add(slab, "fade", "with", delay=150, dur=360)
        for i, (rule, t) in enumerate(els):
            m.add(rule, "wipe", "with", direction="top", delay=200 + i * 120, dur=400)
            m.add(t, "fade", "with", delay=220 + i * 120, dur=380, level="subtle")
    r_ = min(c.radius(), 0.45 * min(ew, eh))
    t_top = 0.62 * (ew - 2 * r_) / max(0.1, path.length())        # rests on the top edge, right of the label
    avoid = [(in_lab.x - 0.1, in_lab.y - 0.3, in_lab.x + 1.6, in_lab.y + 0.36)]
    living.packets(c, m, path, name="Boundary Light", size=0.12, speed=1.3, delay=1400, t0=t_top, tail=2, count=1,
                   avoid=avoid)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== scope: columns
COL_LADDER = ((22, 0.5), (20, 0.48), (18, 0.46), (17, 0.46), (16, 0.44), (15, 0.42), (14, 0.42), (13, 0.4),
              (12.5, 0.4), (12, 0.38))
COL_TITLES = {"in": "In scope", "out": "Out of scope", "assume": "We assume"}
COL_PAD = 0.32


def _columns_plan(spec: dict):
    ins, outs, asm = _scope_lists(spec)
    if not (2 <= len(ins) <= 7 and 1 <= len(outs) <= 6 and len(asm) <= 4):
        return None
    groups = [("in", ins), ("out", outs)] + ([("assume", asm)] if asm else [])
    k = len(groups)
    gap = 0.3
    cw = (CW - gap * (k - 1)) / k
    room = _floor(spec) - TOP
    tpt = 22 if k == 2 else 20
    tw = cw - 2 * COL_PAD
    for tp, d in COL_LADDER:
        if any(_w1(COL_TITLES[g], "headline", tpt) > tw - d - 0.2 for g, _ in groups):
            continue
        head = max(d, _lh(1, "headline", tpt, 1.0)) + 0.3
        rows, ok = [], True
        for g, xs in groups:
            hs = []
            for t in xs:
                ok = ok and _nl(t, "body", tp, tw) <= 3
                hs.append(_h(t, "body", tp, tw))
            rows.append(hs)
        needs = [2 * COL_PAD + head + sum(h + 0.24 for h in r) - 0.1 for r in rows]
        if ok and max(needs) <= room:
            # every column on one row pitch, its list from the top and any space left at the bottom (the 2.0 review:
            # each column spread its rows to fill the card, so a short list floated loose beside a packed one)
            big = max(needs)
            extra = min(0.16, (room - big) * 0.4 / (2 * max(len(r) for r in rows)))
            rp = 0.12 + extra
            H = max(nd + 2 * len(r) * extra for nd, r in zip(needs, rows))
            # a list filling less than a third of its card is a near-empty card: lopsided content goes to the fence
            area = H - 2 * COL_PAD - head + 0.12
            if any(sum(r) + 2 * len(r) * rp < area / 3 for r in rows):
                return None
            return {"groups": groups, "cw": cw, "gap": gap, "tp": tp, "d": d, "tpt": tpt, "head": head, "rows": rows,
                    "rps": [rp] * k, "H": H, "room": room, "tw": tw}
    return None


def _head_mark(c, g: str, cx: float, cy: float, d: float, *, name: str, container: int, on_lit: bool) -> list:
    """Three marks that differ in shape: a filled Ring (in), an open Ring (out), a dotted Ring (assumed)."""
    if g == "in":
        col = WHITE if on_lit else _lit(c)
        return [c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, fill=col, role="diagram", overlap_ok=True,
                        container=container, effects_raw=None if on_lit else _glow(c, col))]
    if g == "out":
        return [c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, fill=c.s["text_secondary"], adj={"adj": 13000},
                        role="diagram", overlap_ok=True, container=container)]
    col = c.s["text_secondary"]
    ln = (f'<a:ln w="{int(2.4 * 12700)}" cap="rnd"><a:solidFill>{fx.tint(col)}</a:solidFill>'
          f'<a:prstDash val="sysDot"/><a:round/></a:ln>')
    return [c.shape("ellipse", cx - d / 2 + 0.02, cy - d / 2 + 0.02, d - 0.04, d - 0.04, name=name, role="diagram",
                    overlap_ok=True, container=container, fill_raw="<a:noFill/>", line_raw=ln)]


@form("scope", "columns", original="fence", fits=lambda s: _columns_plan(s) is not None)
def scope_columns(spec: dict, ctx: Ctx):
    """In scope, out of scope and what we assume as two or three columns under a filled, an open and a dotted Ring;
    the in-scope column is the lit one. Every list starts at the top on one row pitch. Columns of about equal length
    only."""
    from .signature import feature_panel
    p = _columns_plan(spec)
    if p is None:
        return hand_back("scope", spec, ctx, "scope 'columns' holds 2-7 in scope, 1-6 out and up to 4 assumptions of "
                         "three lines at most, in columns of about equal length; drawn as the fence")
    rec, c, m = _open("scope", spec, ctx, "columns")
    cw, d, head, H = p["cw"], p["d"], p["head"], p["H"]
    y0 = TOP + max(0.0, (p["room"] - H) / 2 - 0.06)
    cols = []
    for k, (g, xs) in enumerate(p["groups"]):
        x = L + k * (cw + p["gap"])
        hot = g == "in"
        nm = COL_TITLES[g]
        card = feature_panel(c, x, y0, cw, H, name=f"{nm} Column") if hot else c.panel(x, y0, cw, H, name=f"{nm} Column")
        on = card.id
        mk = _head_mark(c, g, x + COL_PAD + d / 2, y0 + COL_PAD + d / 2, d, name=f"{nm} Mark", container=on, on_lit=hot)
        th = _lh(1, "headline", p["tpt"], 1.0)
        title = c.text(x + COL_PAD + d + 0.2, y0 + COL_PAD + (d - th) / 2, cw - 2 * COL_PAD - d - 0.2, th + 0.06, nm,
                       name=f"{nm} Title", size=p["tpt"], min_size=p["tpt"], font_role="headline",
                       color=WHITE if hot else c.s["text"], line_spacing=1.0, max_lines=1, balance=False, container=on)
        ink = WHITE if hot else _lit(c)
        rule0 = c.shape("rect", x + COL_PAD, y0 + COL_PAD + head - 0.14, cw - 2 * COL_PAD, 0.022, name=f"{nm} Head Rule",
                        role="decor", overlap_ok=True, container=on, line_raw=NOLINE,
                        fill_raw=fx.linear([(ink, 0, 85), (ink, 100, 0)], 0))
        y = y0 + COL_PAD + head - 0.12
        rp = p["rps"][k]
        items = []
        for i, t in enumerate(xs):
            rh = p["rows"][k][i]
            rule = _hairline(c, x + COL_PAD, y, cw - 2 * COL_PAD, name=f"{nm} Item {i + 1} Rule", container=on,
                             color=WHITE if hot else None, alpha=45 if hot else 60) if i else None
            tx = _t(c, x + COL_PAD, y + rp, p["tw"], rh + 0.05, t, name=f"{nm} Item {i + 1}", pt=p["tp"],
                    color=WHITE if hot else (c.s["text"] if g == "out" else c.s["text_secondary"]), container=on)
            items.append((rule, tx))
            y += rh + 2 * rp
        cols.append((card, mk, title, rule0, items, hot))
    for k, (card, mk, title, rule0, items, hot) in enumerate(cols):
        trig = "after" if k == 0 else m.step
        m.add(card, "zoom_fade" if hot else "float_up", trig, dur=560, scale_from=0.95, offset=0.02, level="subtle")
        for e in mk:
            m.add(e, "zoom_fade", "with", delay=180, dur=400, scale_from=0.4, level="subtle")
        m.add(title, "fade", "with", delay=160, dur=380, level="subtle")
        m.add(rule0, "wipe", "with", direction="left", delay=240, dur=420)
        for i, (rule, tx) in enumerate(items):
            m.add(rule, "wipe", "with", direction="left", delay=300 + i * 90, dur=380)
            m.add(tx, "fade", "with", delay=300 + i * 90, dur=380, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== risks: register (the kind's own layout)
_LEVEL = {"low": 1, "l": 1, "1": 1, "minor": 1, "unlikely": 1, "rare": 1,
          "medium": 2, "med": 2, "m": 2, "moderate": 2, "2": 2, "possible": 2,
          "high": 3, "h": 3, "3": 3, "major": 3, "severe": 3, "critical": 3, "likely": 3}
LEVEL_WORDS = {1: "Low", 2: "Medium", 3: "High"}
SEV_WORDS = {"high": "High", "medium": "Medium", "low": "Low"}
NO_MITIGATION = "Not agreed yet"
NO_OWNER = "To be named"


def _lvl(v) -> int:
    return _LEVEL.get(plain(str(v if v is not None else "")).strip().lower(), 2)


def _risks(spec: dict) -> list[dict]:
    out = []
    for r in spec.get("risks") or []:
        if not isinstance(r, dict) or not str(r.get("title", "")).strip():
            continue
        li, im = _lvl(r.get("likelihood")), _lvl(r.get("impact"))
        score = li * im
        out.append({"title": str(r["title"]).strip(), "li": li, "im": im, "score": score,
                    "sev": "high" if score >= 6 else "medium" if score >= 3 else "low",
                    "mitigation": str(r.get("mitigation") or "").strip(), "owner": str(r.get("owner") or "").strip()})
    return out


def _sev_mark(c, sev: str, cx: float, cy: float, d: float, *, name: str, container: int | None = None) -> list:
    """Severity as a shape: a filled Ring in the risk colour (high), a half-filled Ring (medium), an open Ring (low)."""
    kw = {"role": "diagram", "overlap_ok": True, "container": container}
    x, y = cx - d / 2, cy - d / 2
    if sev == "high":
        red = c.s["risk"]
        return [c.shape("ellipse", x, y, d, d, name=name, fill=red, effects_raw=_glow(c, red, 5, 34), **kw)]
    if sev == "medium":
        return _half(c, x, y, d, c.s["warning"], name=name, container=container)
    return [c.shape("donut", x, y, d, d, name=name, fill=c.s["text_secondary"], adj={"adj": 12000}, **kw)]


REG_LADDER = ((20, 16), (18, 15), (17, 14.5), (16, 14.5), (15, 14), (14, 13), (13.5, 12.5), (13, 12), (12.5, 11.5),
              (12, 11), (11.5, 10.5))
SEG_W, SEG_H, SEG_GAP = 0.2, 0.09, 0.05
MET_W = 1.9                                    # the two level meters: a letter, three steps and the level word; wide
                                               # enough that its column label ends a gutter short of RISK (2.0 review)
REG_HEAD = 0.28                                 # the column labels over the rows


def _register_plan(spec: dict, items: list | None = None, force: bool = False):
    rs = _risks(spec) if items is None else items
    n = len(rs)
    if not n or (not 3 <= n <= 6 and not force):
        return None
    has_mit = any(r["mitigation"] for r in rs)
    has_own = any(r["owner"] for r in rs)
    floor = _floor(spec)
    note = str(spec.get("note") or "").strip()
    pad, g, d = 0.26, 0.28, 0.3
    sev_w = d + 0.12 + max(_w1(SEV_WORDS[r["sev"]], "body_semibold", 13) for r in rs) + 0.04
    own_w = min(1.8, max(1.1, max(_w1(r["owner"] or NO_OWNER, "body", 13) for r in rs) + 0.08)) if has_own else 0.0
    ncol = 3 + has_mit + has_own
    rest = CW - 2 * pad - sev_w - MET_W - own_w - g * (ncol - 1)
    title_w = rest * 0.42 if has_mit else rest
    mit_w = rest - title_w if has_mit else 0.0
    note_h = (_h(note, "body", 13, CW) + 0.1) if note else 0.0
    last = None
    for tp, bp in REG_LADDER:
        ok, hs = True, []
        for r in rs:
            tl = _nl(r["title"], "body_semibold", tp, title_w)
            ml = _nl(r["mitigation"] or NO_MITIGATION, "body", bp, mit_w) if has_mit else 0
            ol = _nl(r["owner"] or NO_OWNER, "body", bp, own_w) if has_own else 0
            ok = ok and tl <= 3 and ml <= 3 and ol <= 2
            hs.append(max(_lh(tl, "body_semibold", tp, 1.12), _lh(ml, "body", bp) if ml else 0.0,
                          _lh(ol, "body", bp) if ol else 0.0, 0.4))
        rp, gap = 0.07, 0.05
        rows = sum(hs) + 2 * rp * n + gap * (n - 1)
        room = floor - TOP - REG_HEAD
        last = {"rs": rs, "has_mit": has_mit, "has_own": has_own, "pad": pad, "g": g, "d": d, "sev_w": sev_w,
                "own_w": own_w, "title_w": title_w, "mit_w": mit_w, "tp": tp, "bp": bp, "hs": hs, "rp": rp, "gap": gap,
                "rows": rows, "room": room, "note": note, "note_h": note_h, "n": n}
        if ok and rows <= room and TOP + REG_HEAD + rows + note_h <= TEXT_FLOOR:
            break
    else:
        if not force:
            return None
    p = last
    slack = max(0.0, min(p["room"] - p["rows"], TEXT_FLOOR - TOP - REG_HEAD - p["rows"] - p["note_h"]))
    p["rp"] += min(0.2, slack * 0.45 / (2 * n))
    p["gap"] += min(0.06, slack * 0.1 / max(1, n - 1))
    p["total"] = sum(p["hs"]) + 2 * p["rp"] * n + p["gap"] * (n - 1)
    spare = max(0.0, min(p["room"] - p["total"], TEXT_FLOOR - TOP - REG_HEAD - p["total"] - p["note_h"]))
    p["y0"] = TOP + REG_HEAD + max(0.0, spare / 2 - 0.06)
    return p


def _meter(c, x: float, cy: float, letter: str, level: int, *, name: str, container: int) -> list:
    """A level in three steps: its letter, three short bars lit up to the level, and the level's word. The bars take
    the level's colour as the risk cards do: Risk Red at high, amber at medium, grey at low (the 2.0 review: lit in
    Cato green, a high likelihood read as good news)."""
    lit = c.s["risk"] if level == 3 else c.s["warning"] if level == 2 else c.s["text_secondary"]
    els = [_caps(c, x, cy - 0.115, 0.22, letter, name=f"{name} Letter", color=c.s["text_secondary"], spacing=0,
                 container=container)]
    for k in range(3):
        on = k < level
        els.append(c.shape("roundRect", x + 0.22 + k * (SEG_W + SEG_GAP), cy - SEG_H / 2, SEG_W, SEG_H,
                           name=f"{name} Step {k + 1}", fill=lit if on else c.s["text_muted"], alpha=None if on else 32,
                           adj={"adj": 50000}, role="diagram", overlap_ok=True, container=container))
    wx = x + 0.22 + 3 * SEG_W + 2 * SEG_GAP + 0.1
    els.append(_t(c, wx, cy - 0.11, x + MET_W - wx, 0.22, LEVEL_WORDS[level], name=f"{name} Word", pt=CAP,
                  color=c.s["text_secondary"], container=container, max_lines=1, autofit=False))
    return els


@kind("risks", group="narrative",
      purpose="Name the risks, how likely and how costly each is, and what holds it down.",
      use_when="A proposal, plan or review that has to show its risks were thought about. 3-6 risks, each with a "
               "likelihood and an impact of low, medium or high, and an optional mitigation and owner.",
      required=["headline", "risks"], optional=["kicker", "note", "source"],
      limits={"risks": [3, 6], "title_words": 8, "mitigation_words": 14, "owner_words": 3, "note_words": 22,
              "levels": ["low", "medium", "high"]},
      motion="Rows rise one by one; each severity mark lands as its row does, and the level meters light step by step.",
      original="register", fits=lambda s: _register_plan(s) is not None, signature={"risks"},
      aliases=("risk_register", "raid"))
def risks(spec: dict, ctx: Ctx):
    """A register: a row per risk with a severity stamp and, beside it, the two level meters it is worked out from,
    then the risk, the mitigation and the owner; a missing mitigation or owner is said, never left blank."""
    rec, c, m = _open("risks", spec, ctx)
    rs = clamp_items(_risks(spec), 3, 6, ctx, "risks.risks")
    p = _register_plan(spec, rs, force=True)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    pad, g, d = p["pad"], p["g"], p["d"]
    widths = [p["sev_w"], MET_W, p["title_w"]] + ([p["mit_w"]] if p["has_mit"] else []) + \
        ([p["own_w"]] if p["has_own"] else [])
    xs = [L + pad]
    for w in widths[:-1]:
        xs.append(xs[-1] + w + g)
    names = ["Severity", "Likelihood · Impact", "Risk"] + (["Mitigation"] if p["has_mit"] else []) + \
        (["Owner"] if p["has_own"] else [])
    y0 = p["y0"]
    heads = [_caps(c, xs[k], y0 - REG_HEAD + 0.02, min(R - xs[k], widths[k] + g), nm,
                   name=f"Column {k + 1} Label", color=_caption(c)) for k, nm in enumerate(names)]
    made, y = [], y0
    for i, r in enumerate(rs):
        rh = p["hs"][i] + 2 * p["rp"]
        row = c.panel(L, y, CW, rh, name=f"Risk {i + 1} Row")
        on = row.id
        cy = y + rh / 2
        mk = _sev_mark(c, r["sev"], xs[0] + d / 2, cy, d, name=f"Risk {i + 1} Severity", container=on)
        sw = _t(c, xs[0] + d + 0.12, cy - 0.13, p["sev_w"] - d - 0.12, 0.27, SEV_WORDS[r["sev"]],
                name=f"Risk {i + 1} Severity Word", pt=13, role="body_semibold",
                color=c.s["text"] if r["sev"] == "high" else c.s["text_secondary"], container=on, max_lines=1,
                autofit=False)
        inner = rh - 0.1
        meters = _meter(c, xs[1], cy - 0.1, "L", r["li"], name=f"Risk {i + 1} Likelihood", container=on) + \
            _meter(c, xs[1], cy + 0.11, "I", r["im"], name=f"Risk {i + 1} Impact", container=on)
        title = _t(c, xs[2], y + 0.05, p["title_w"], inner, r["title"], name=f"Risk {i + 1} Title", pt=p["tp"],
                   role="body_semibold", ls=1.12, anchor="ctr", container=on)
        k = 3
        mit = own = None
        if p["has_mit"]:
            mit = _t(c, xs[k], y + 0.05, p["mit_w"], inner, r["mitigation"] or NO_MITIGATION,
                     name=f"Risk {i + 1} Mitigation", pt=p["bp"], anchor="ctr", container=on,
                     color=c.s["text_secondary"] if r["mitigation"] else _caption(c, row.fill))
            k += 1
        if p["has_own"]:
            own = _t(c, xs[k], y + 0.05, p["own_w"], inner, r["owner"] or NO_OWNER, name=f"Risk {i + 1} Owner",
                     pt=p["bp"], role="body_semibold" if r["owner"] else "body", anchor="ctr", container=on,
                     color=c.s["text"] if r["owner"] else _caption(c, row.fill))
        made.append((row, mk, sw, title, meters, mit, own))
        y += rh + p["gap"]
    note = None
    if p["note"]:
        note = _t(c, L, y - p["gap"] + 0.1, CW, p["note_h"] - 0.06, p["note"], name="Risks Note", pt=13,
                  color=c.s["text_secondary"], tabular=False)

    m.stagger(heads, "fade", first="after", gap=60, dur=340)
    for i, (row, mk, sw, title, meters, mit, own) in enumerate(made):
        trig = "after" if i == 0 else m.step
        m.add(row, "float_up", trig, dur=520, offset=0.02, level="subtle")
        for e in mk:
            m.add(e, "zoom_fade", "with", delay=220, dur=420, scale_from=0.4, level="subtle")
        m.add(sw, "fade", "with", delay=260, dur=360)
        m.add(title, "fade", "with", delay=140, dur=380, level="subtle")
        for j, e in enumerate(meters):
            m.add(e, "fade", "with", delay=300 + (j % 5) * 60, dur=300)
        m.add(mit, "fade", "with", delay=240, dur=380, level="subtle")
        m.add(own, "fade", "with", delay=300, dur=380)
    m.add(note, "fade", "after", dur=400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== risks: heat
HEAT_LADDER = ((20, 15), (18, 14), (17, 14), (16, 13.5), (15, 13), (14.5, 12.5), (14, 12), (13, 11.5), (12.5, 11),
               (12, 10.5), (11.5, 10.5))
HEAT_TOP, HEAT_FOOT = 0.36, 0.62         # the likelihood label above the grid; the impact labels and their name below
HEAT_PX, HEAT_PY = 0.3, 0.06             # the legend sheet's padding (its rows bring their own air)


def _heat_plan(spec: dict):
    rs = _risks(spec)
    if not 3 <= len(rs) <= 6:
        return None
    room = _floor(spec) - TOP
    note = str(spec.get("note") or "").strip()
    rlw = max(_w1(w, "body", 12.5) for w in LEVEL_WORDS.values()) + 0.24
    cs = min(1.22, (room - HEAT_TOP - HEAT_FOOT - 0.22) / 3)
    gx = L + 0.16 + rlw                                              # the grid sits on its own card ...
    mw = gx + 3 * cs + 0.24 - L
    card_h = 0.14 + HEAT_TOP + 3 * cs + HEAT_FOOT + 0.08
    sx = L + mw + 0.3                                                # ... and the legend on a sheet beside it
    lx = sx + HEAT_PX
    lw = R - HEAT_PX - lx
    d = 0.32
    has_mit = any(r["mitigation"] for r in rs)
    has_own = any(r["owner"] for r in rs)
    rw = max([_w1(SEV_WORDS[r["sev"]].upper(), "body_semibold", CAP, 1.2) + 0.3 for r in rs] +
             ([_w1(r["owner"] or NO_OWNER, "body", 12) + 0.06 for r in rs] if has_own else []))
    rw = min(1.8, max(1.05, rw))
    tw = lw - d - 0.2 - rw - 0.24
    note_h = (_h(note, "body", 13, lw) + 0.12) if note else 0.0
    for tp, mp, rp in ((tp_, mp_, rp_) for tp_, mp_ in HEAT_LADDER for rp_ in (0.22, 0.16, 0.12)):
        ok, hs = True, []
        flh = _lh(1, "body_semibold", tp, 1.12)
        for r in rs:
            tl = _nl(r["title"], "body_semibold", tp, tw)
            ml = _nl(r["mitigation"] or NO_MITIGATION, "body", mp, tw) if has_mit else 0
            ol = _nl(r["owner"] or NO_OWNER, "body", 12, rw) if has_own else 0
            ok = ok and tl <= 2 and ml <= 2 and ol <= 1
            th, mh = _lh(tl, "body_semibold", tp, 1.12), (_lh(ml, "body", mp) if ml else 0.0)
            # the row holds its text boxes whole (the rule under it never touches them), the marker centred on
            # the title's first line, and the severity word with the owner under it
            body = th + (0.03 + mh if ml else 0.0) + 0.05
            right = flh / 2 + (0.34 if has_own else 0.12)
            hs.append({"th": th, "mh": mh, "h": max(flh / 2 + d / 2, body, right) + rp})
        need = sum(x["h"] for x in hs) + note_h + 2 * HEAT_PY
        if ok and need <= room:
            grow = min(0.4, max(0.0, card_h - need) / len(rs))       # few risks: the rows take air, to the card's height
            for x in hs:
                x["h"] += grow
            need += grow * len(rs)
            return {"rs": rs, "rlw": rlw, "cs": cs, "gx": gx, "lx": lx, "lw": lw, "d": d, "rw": rw, "tw": tw, "tp": tp,
                    "mp": mp, "hs": hs, "need": need, "note": note, "note_h": note_h, "room": room, "mw": mw,
                    "card_h": card_h, "sx": sx, "has_mit": has_mit, "has_own": has_own, "grow": grow, "rp": rp}
    return None


@form("risks", "heat", original="register", fits=lambda s: _heat_plan(s) is not None)
def risks_heat(spec: dict, ctx: Ctx):
    """A 3 by 3 grid of likelihood against impact with a numbered marker for each risk in its cell, and a numbered
    legend beside it giving each risk's mitigation, severity and owner. For a risk slide where the pattern matters."""
    p = _heat_plan(spec)
    if p is None:
        return hand_back("risks", spec, ctx, "risks 'heat' holds 3-6 risks of two-line titles and mitigations beside "
                         "the grid; drawn as the register")
    rec, c, m = _open("risks", spec, ctx, "heat")
    rs, cs, gx, d = p["rs"], p["cs"], p["gx"], p["d"]
    mid = TOP + p["room"] / 2
    H = max(p["need"], p["card_h"])                       # the map card and the legend sheet stand the same height
    cy0 = max(TOP, min(mid - H / 2, _floor(spec) - H))
    card = c.panel(L, cy0, p["mw"], H, name="Risk Map")
    on = card.id
    gy = cy0 + (H - p["card_h"]) / 2 + 0.14 + HEAT_TOP
    lit, red = _lit(c), c.s["risk"]
    cap = c.s["text_secondary"]
    axis_l = _caps(c, gx, gy - HEAT_TOP + 0.04, 3 * cs, "Likelihood", name="Likelihood Label", color=cap, spacing=1.4,
                   container=on)
    rows_l, cols_l, cells = [], [], []
    tone = {"low": (c.s["text_muted"], 10, 16), "medium": (c.s["warning"], 14, 24), "high": (red, 22, 34)}
    for i in range(3):                                         # row 0 at the top is high likelihood
        li = 3 - i
        rows_l.append(_t(c, L + 0.12, gy + i * cs, p["rlw"] - 0.12, cs, LEVEL_WORDS[li], name=f"Likelihood {LEVEL_WORDS[li]}",
                         pt=12.5, color=c.s["text_secondary"], align="r", anchor="ctr", tabular=False, max_lines=1,
                         container=on))
        for j in range(3):
            im = j + 1
            score = li * im
            sev = "high" if score >= 6 else "medium" if score >= 3 else "low"
            col, a0, a1 = tone[sev]
            a = a0 + (a1 - a0) * (0 if score in (1, 3, 6) else 1)
            cells.append((score, c.shape("roundRect", gx + j * cs + 0.03, gy + i * cs + 0.03, cs - 0.06, cs - 0.06,
                                         name=f"Cell L{li} I{im}", role="decor", overlap_ok=True, container=on,
                                         adj={"adj": int(min(50000, c.radius(0.08) / (cs - 0.06) * 100000))},
                                         fill_raw=fx.linear([(col, 0, a * 1.15), (col, 100, a * 0.75)], 90),
                                         line_raw=f'<a:ln w="6350"><a:solidFill>{fx.tint(col, alpha=45)}</a:solidFill></a:ln>')))
    for j in range(3):
        cols_l.append(_t(c, gx + j * cs, gy + 3 * cs + 0.07, cs, 0.26, LEVEL_WORDS[j + 1], name=f"Impact {LEVEL_WORDS[j + 1]}",
                         pt=12.5, color=c.s["text_secondary"], align="ctr", tabular=False, max_lines=1, container=on))
    axis_i = _caps(c, gx, gy + 3 * cs + 0.38, 3 * cs, "Impact", name="Impact Label", color=cap, align="ctr", spacing=1.4,
                   container=on)
    # the markers, each in its cell
    by_cell: dict = {}
    for k, r in enumerate(rs):
        by_cell.setdefault((r["li"], r["im"]), []).append(k)
    marks = {}
    for (li, im), ks in by_cell.items():
        i, j = 3 - li, im - 1
        md = d if len(ks) <= 3 else 0.28
        per = min(3, len(ks))
        nrow = -(-len(ks) // per)
        gap = 0.07
        bh = nrow * md + (nrow - 1) * gap
        y0 = gy + i * cs + (cs - bh) / 2
        for q, k in enumerate(ks):
            rr, cc = divmod(q, per)
            in_row = min(per, len(ks) - rr * per)
            xx = gx + j * cs + (cs - (in_row * md + (in_row - 1) * gap)) / 2 + cc * (md + gap)
            yy = y0 + rr * (md + gap)
            disc = c.shape("ellipse", xx, yy, md, md, name=f"Risk {k + 1} Marker", fill=lit, role="diagram", overlap_ok=True,
                           effects_raw=_glow(c, lit, 4, 30), container=on)
            num = c.text(xx, yy, md, md, str(k + 1), name=f"Risk {k + 1} Marker Number", size=12, min_size=11,
                         font_role="body_bold", color=c.ink(lit), align="ctr", anchor="ctr", max_lines=1, autofit=False,
                         balance=False, container=disc.id)
            marks[k] = (disc, num)
    # the legend
    lx, lw, tw, rw = p["lx"], p["lw"], p["tw"], p["rw"]
    sheet = c.panel(p["sx"], cy0, R - p["sx"], H, name="Risk Legend")
    sid = sheet.id
    legend, y = [], cy0 + HEAT_PY + (H - p["need"]) / 2
    for k, r in enumerate(rs):
        hk = p["hs"][k]
        rule = _hairline(c, lx, y, lw, name=f"Legend {k + 1} Rule", container=sid) if k else None
        top = y + (p["rp"] + p["grow"]) / 2
        flh = _lh(1, "body_semibold", p["tp"], 1.12)
        ty = top
        dy = ty + flh / 2 - d / 2                          # the marker centres on the title's first line
        disc = c.shape("ellipse", lx, dy, d, d, name=f"Legend {k + 1} Marker", fill=lit, role="diagram", overlap_ok=True,
                       container=sid)
        num = c.text(lx, dy, d, d, str(k + 1), name=f"Legend {k + 1} Number", size=12, min_size=11, font_role="body_bold",
                     color=c.ink(lit), align="ctr", anchor="ctr", max_lines=1, autofit=False, balance=False,
                     container=disc.id)
        tx = lx + d + 0.2
        title = _t(c, tx, ty, tw, hk["th"] + 0.05, r["title"], name=f"Legend {k + 1} Title", pt=p["tp"],
                   role="body_semibold", ls=1.12, container=sid)
        mit = _t(c, tx, ty + hk["th"] + 0.03, tw, hk["mh"] + 0.05, r["mitigation"] or NO_MITIGATION,
                 name=f"Legend {k + 1} Mitigation", pt=p["mp"], color=c.s["text_secondary"], container=sid) \
            if p["has_mit"] else None
        rx = lx + lw - rw
        sm = _sev_mark(c, r["sev"], rx + 0.09, ty + flh / 2, 0.18, name=f"Legend {k + 1} Severity", container=sid)
        sw = _caps(c, rx + 0.28, ty + flh / 2 - 0.115, rw - 0.28, SEV_WORDS[r["sev"]], name=f"Legend {k + 1} Severity Word",
                   color=c.s["text"] if r["sev"] == "high" else c.s["text_secondary"], container=sid)
        own = _t(c, rx, ty + flh / 2 + 0.1, rw, 0.24, r["owner"] or NO_OWNER, name=f"Legend {k + 1} Owner", pt=12,
                 role="body_semibold" if r["owner"] else "body", color=c.s["text_secondary"], max_lines=1,
                 container=sid) if p["has_own"] else None
        legend.append((rule, disc, num, title, mit, sm, sw, own))
        y += hk["h"]
    note = _t(c, lx, y + 0.04, lw, p["note_h"] - 0.06, p["note"], name="Risks Note", pt=13, color=c.s["text_secondary"],
              tabular=False, container=sid) if p["note"] else None

    # ---- motion: the card and sheet rise, the grid warms in, then each risk lands in its cell as its legend line arrives
    m.add(card, "float_up", "after", dur=520, offset=0.02, level="subtle")
    m.add(sheet, "float_up", "with", delay=140, dur=520, offset=0.02, level="subtle")
    m.add(axis_l, "fade", "with", delay=200, dur=360)
    for e in rows_l + cols_l:
        m.add(e, "fade", "with", delay=280, dur=360)
    m.add(axis_i, "fade", "with", delay=320, dur=360)
    for q, (score, cell) in enumerate(sorted(cells, key=lambda sc: sc[0])):
        m.add(cell, "fade", "with", delay=350 + q * 55, dur=380)
    for k in range(len(rs)):
        rule, disc, num, title, mit, sm, sw, own = legend[k]
        mk_disc, mk_num = marks[k]
        m.add(mk_disc, "zoom_fade", "after" if k == 0 else m.step, dur=420, scale_from=0.3, level="subtle")
        m.add(mk_num, "fade", "with", delay=120, dur=300, level="subtle")
        m.add(rule, "wipe", "with", direction="left", dur=380)
        m.add(disc, "zoom_fade", "with", delay=60, dur=360, scale_from=0.4)
        m.add(num, "fade", "with", delay=120, dur=300)
        m.add(title, "fade", "with", delay=80, dur=380, level="subtle")
        m.add(mit, "fade", "with", delay=160, dur=380, level="subtle")
        for e in sm:
            m.add(e, "fade", "with", delay=160, dur=300)
        m.add(sw, "fade", "with", delay=160, dur=300)
        m.add(own, "fade", "with", delay=200, dur=300)
    m.add(note, "fade", "after", dur=400)
    worst = max(range(len(rs)), key=lambda k: (rs[k]["score"], -k))
    living.halo(c, m, marks[worst][0], color=red if rs[worst]["sev"] == "high" else None, pad=0.06, delay=600,
                period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== raci (the kind's only layout: grid)
RACI_WORDS = {"R": "Responsible", "A": "Accountable", "C": "Consulted", "I": "Informed"}
_RACI_FULL = {"responsible": "R", "accountable": "A", "consulted": "C", "informed": "I"}
RACI_LADDER = ((17, 0.44, 14), (16, 0.42, 13.5), (15, 0.4, 13), (14, 0.36, 12.5), (13.5, 0.34, 12), (13, 0.32, 12),
               (12.5, 0.3, 12), (12, 0.28, 12), (11.5, 0.26, 12))
RACI_HEAD, RACI_FOOT = 0.22, 0.46               # the sheet's padding round its header row; its legend footer


def _letters(v) -> list[str]:
    out = []
    for tok in re.findall(r"[A-Za-z]+", plain(str(v if v is not None else ""))):
        t = tok.lower()
        got = [_RACI_FULL[t]] if t in _RACI_FULL else (list(tok.upper()) if re.fullmatch(r"[RACIraci]{1,4}", tok) else [])
        for ch in got:
            if ch not in out:
                out.append(ch)
    return out[:2]


def _raci(spec: dict):
    roles = [str(r).strip() for r in spec.get("roles") or [] if str(r).strip()]
    tasks = []
    for t in spec.get("tasks") or []:
        if not isinstance(t, dict) or not str(t.get("title", "")).strip():
            continue
        rmap = t.get("roles") if isinstance(t.get("roles"), dict) else {}
        low = {plain(str(k)).strip().lower(): v for k, v in rmap.items()}
        tasks.append({"title": str(t["title"]).strip(), "cells": [_letters(low.get(r.lower())) for r in roles]})
    return roles, tasks


def _raci_plan(spec: dict, roles=None, tasks=None, force: bool = False):
    if roles is None:
        roles, tasks = _raci(spec)
    nr, nt = len(roles), len(tasks)
    if not nr or not nt or (not (2 <= nr <= 6 and 3 <= nt <= 8) and not force):
        return None
    floor = _floor(spec)
    rw = min(2.1, max(1.25, (CW - 4.3) / nr))
    tcw = CW - nr * rw
    pad = 0.3
    last = None
    longest = max((w for r in roles for w in plain(r).split()), key=lambda w: _w1(w, "body_semibold", 12))
    for tp, d, hp_cap in RACI_LADDER:
        # the role names: the largest size, no larger than the rows', at which no word breaks and none takes 3 lines
        hp = next((h for h in (14, 13.5, 13, 12.5, 12, 11.5, 11, 10.5) if h <= hp_cap
                   and _w1(longest, "body_semibold", h) <= rw - 0.36
                   and max(_nl(r, "body_semibold", h, rw - 0.3) for r in roles) <= 2), 10.5)
        hl = max(_nl(r, "body_semibold", hp, rw - 0.3) for r in roles)
        head_h = _lh(hl, "body_semibold", hp, 1.08)
        tl = [_nl(t["title"], "body_semibold", tp, tcw - pad - 0.2) for t in tasks]
        rows = [max(d + 0.12, _lh(k, "body_semibold", tp, 1.12) + 0.14) for k in tl]
        need = RACI_HEAD + head_h + sum(rows) + RACI_FOOT
        last = {"roles": roles, "tasks": tasks, "rw": rw, "tcw": tcw, "pad": pad, "tp": tp, "d": d, "hp": hp,
                "head_h": head_h, "rows": rows, "need": need, "floor": floor}
        if hl <= 2 and max(tl) <= 2 and TOP + need <= floor:
            break
    else:
        if not force:
            return None
    p = last
    room = floor - TOP
    slack = max(0.0, room - p["need"])
    grow = min(0.3, slack * 0.55 / nt)                 # few tasks: taller rows, so the grid fills the frame
    p["rows"] = [h + grow for h in p["rows"]]
    p["total"] = RACI_HEAD + p["head_h"] + sum(p["rows"]) + RACI_FOOT
    p["y0"] = TOP + max(0.0, (room - p["total"]) / 2 - 0.06)
    return p


def _chip(c, letter: str, cx: float, cy: float, d: float, *, name: str, container: int | None, pt: float) -> list:
    """A RACI letter on its chip. R and A carry weight: a filled disc (A also wears an outer Ring). C is an open
    Ring and I a faint disc, both quiet."""
    lit = _lit(c)
    kw = {"role": "diagram", "overlap_ok": True, "container": container}
    x, y = cx - d / 2, cy - d / 2
    els = []
    if letter in "RA":
        if letter == "A":
            o = d + 0.08
            els.append(c.shape("donut", cx - o / 2, cy - o / 2, o, o, name=f"{name} Ring", fill=lit, adj={"adj": 6500}, **kw))
        disc = c.shape("ellipse", x, y, d, d, name=name, fill=lit, effects_raw=_glow(c, lit, 4, 30), **kw)
        ink = c.ink(lit)
    elif letter == "C":
        disc = c.shape("donut", x, y, d, d, name=name, fill=c.s["text_secondary"], adj={"adj": 9000}, **kw)
        ink = c.s["text_secondary"]
    else:
        disc = c.shape("ellipse", x, y, d, d, name=name, fill=c.s["text_muted"], alpha=20, **kw)
        ink = c.s["text_secondary"]
    els.append(disc)
    els.append(c.text(x, y, d, d, letter, name=f"{name} Letter", size=pt, min_size=pt, font_role="body_bold", color=ink,
                      align="ctr", anchor="ctr", max_lines=1, autofit=False, balance=False, container=disc.id))
    return els


@kind("raci", group="narrative",
      purpose="Say who does what: for each task, who is responsible, who is accountable, who is consulted and who is told.",
      use_when="A proposal or delivery plan that has to agree roles between the customer, Cato and a partner. 2-6 roles "
               "across and 3-8 tasks down, each cell R, A, C or I (or empty).",
      required=["headline", "roles", "tasks"], optional=["kicker", "source"],
      limits={"roles": [2, 6], "tasks": [3, 8], "role_words": 3, "task_words": 8, "letters": ["R", "A", "C", "I"]},
      motion="The sheet rises and the role names arrive across its top; then each task's row arrives with its chips "
             "landing left to right, and the legend follows.",
      original="grid", signature={"roles", "tasks"}, aliases=("responsibilities",))
def raci(spec: dict, ctx: Ctx):
    """Tasks down, roles across, a lettered chip in each cell: R and A filled and lit (A also ringed), C an open Ring
    and I a faint disc, so who carries the work reads before any letter does."""
    rec, c, m = _open("raci", spec, ctx)
    roles, tasks = _raci(spec)
    roles = clamp_items(roles, 2, 6, ctx, "raci.roles")
    tasks = clamp_items(tasks, 3, 8, ctx, "raci.tasks")
    for t in tasks:
        t["cells"] = t["cells"][:len(roles)]
    p = _raci_plan(spec, roles, tasks, force=True)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    rw, tcw, pad, d = p["rw"], p["tcw"], p["pad"], p["d"]
    y0 = p["y0"]
    lp = round(max(10.5, min(14, d * 72 * 0.4)) * 2) / 2
    cxs = [L + tcw + rw * (k + 0.5) for k in range(len(roles))]
    sh = p["total"]
    sheet = c.panel(L, y0, CW, sh, name="RACI Sheet")       # one sheet: the role names, the grid and its legend
    on = sheet.id
    hy = y0 + 0.12
    heads = [c.text(cxs[k] - rw / 2 + 0.08, hy, rw - 0.16, p["head_h"] + 0.04, r, name=f"Role {k + 1}", size=p["hp"],
                    min_size=p["hp"], font_role="body_semibold", align="ctr", anchor="b", line_spacing=1.08,
                    max_lines=2, balance=False, container=on) for k, r in enumerate(roles)]
    task_lab = _caps(c, L + pad, hy + p["head_h"] - 0.2, tcw - pad, "Task", name="Task Label",
                     color=c.s["text_secondary"], container=on)
    gy0 = y0 + RACI_HEAD + p["head_h"]
    head_rule = _hairline(c, L + pad, gy0 - 0.03, CW - 2 * pad, name="Header Rule", container=on, alpha=90)
    gy1 = gy0 + sum(p["rows"])
    guides = [_hairline(c, L + tcw + rw * k, y0 + 0.14, 0, name=f"Role {k + 1} Guide", vertical=True,
                        length=gy1 - y0 - 0.14, container=on, alpha=30) for k in range(len(roles))]
    made, y = [], gy0
    used = set()
    for i, t in enumerate(tasks):
        rh = p["rows"][i]
        rule = _hairline(c, L + pad, y, CW - 2 * pad, name=f"Task {i + 1} Rule", container=on) if i else None
        title = _t(c, L + pad, y + 0.04, tcw - pad - 0.2, rh - 0.08, t["title"], name=f"Task {i + 1}", pt=p["tp"],
                   role="body_semibold", ls=1.12, anchor="ctr", container=on)
        chips = []
        cy = y + rh / 2
        for k, letters in enumerate(t["cells"]):
            if not letters:
                chips.append([c.shape("ellipse", cxs[k] - 0.035, cy - 0.035, 0.07, 0.07, name=f"Task {i + 1} Role {k + 1} None",
                                      fill=c.s["text_muted"], alpha=55, role="decor", overlap_ok=True, container=on)])
                continue
            dd = d if len(letters) == 1 else d * 0.86
            span = len(letters) * dd + (len(letters) - 1) * 0.12
            for q, ch in enumerate(letters):
                used.add(ch)
                chips.append(_chip(c, ch, cxs[k] - span / 2 + dd / 2 + q * (dd + 0.12), cy, dd,
                                   name=f"Task {i + 1} Role {k + 1} {ch}", container=on,
                                   pt=lp if len(letters) == 1 else max(10.5, lp - 1)))
        made.append((rule, title, chips))
        y += rh
    # the legend in the sheet's footer, one line: only the letters the grid uses
    foot_rule = _hairline(c, L + pad, gy1, CW - 2 * pad, name="Legend Rule", container=on)
    ly = gy1 + (RACI_FOOT - 0.3) / 2
    legend, lx = [[foot_rule]], L + pad
    for ch in "RACI":
        if ch not in used:
            continue
        ld = 0.26
        off = 0.06 if ch == "A" else 0.0
        legend.append(_chip(c, ch, lx + off + ld / 2, ly + 0.15, ld, name=f"Legend {ch}", container=on, pt=10.5))
        wx = lx + ld + 2 * off + 0.12
        ww = _w1(RACI_WORDS[ch], "body", 13) + 0.08
        legend.append([_t(c, wx, ly + 0.02, ww, 0.26, RACI_WORDS[ch], name=f"Legend {ch} Word", pt=13,
                          color=c.s["text_secondary"], tabular=False, max_lines=1, autofit=False, container=on)])
        lx = wx + ww + 0.4

    m.add(sheet, "float_up", "after", dur=520, offset=0.02, level="subtle")
    for k, e in enumerate([task_lab] + heads):
        m.add(e, "fade", "with", delay=160 + k * 70, dur=360)
    m.add(head_rule, "wipe", "with", direction="left", delay=220, dur=420)
    for k, gd in enumerate(guides):
        m.add(gd, "wipe", "with", direction="top", delay=300 + k * 50, dur=450)
    for i, (rule, title, chips) in enumerate(made):
        dl = 320 + i * 150
        m.add(rule, "wipe", "with", direction="left", delay=dl - 40, dur=400)
        m.add(title, "fade", "with", delay=dl, dur=380, level="subtle")
        for k, els in enumerate(chips):
            for e in els:
                m.add(e, "fade" if e.is_text_shape else "zoom_fade", "with", delay=dl + 80 + k * 50, dur=340,
                      scale_from=0.4, level="subtle")
    for j, els in enumerate(legend):
        for e in els:
            m.add(e, "wipe" if j == 0 else "fade", "after" if j == 0 else "with", direction="left",
                  delay=0 if j == 0 else 100 + j * 40, dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== faq (the kind's only layout: pairs)
FAQ_LADDER = ((28, 21, 0.56), (26, 20, 0.54), (24, 19, 0.52), (22, 18, 0.5), (20, 17, 0.48), (19, 16, 0.46),
              (18, 15, 0.44), (17, 14.5, 0.42), (16, 14, 0.42), (15, 13.5, 0.4), (14, 13, 0.38), (13, 12, 0.36),
              (12.5, 11.5, 0.34))
Q_SHARE = 0.42                          # the question column's share of the width
FAQ_PX = 0.34                           # the sheet's side padding


def _pairs(spec: dict) -> list[tuple[str, str]]:
    out = []
    for q in spec.get("questions") or []:
        if isinstance(q, dict) and str(q.get("q", "")).strip():
            out.append((str(q["q"]).strip(), str(q.get("a") or "").strip()))
    return out


def _faq_plan(spec: dict, qs: list | None = None, force: bool = False):
    qs = _pairs(spec) if qs is None else qs
    n = len(qs)
    if not n or (not 2 <= n <= 6 and not force):
        return None
    room = _floor(spec) - TOP
    qcol = (CW - 2 * FAQ_PX) * Q_SHARE
    ax = L + FAQ_PX + qcol + 0.5
    aw = R - FAQ_PX - ax
    cap_q = 28 if n <= 3 else 22 if n == 4 else 19
    last = None
    for qp, ap, d in FAQ_LADDER:
        if qp > cap_q:
            continue
        qtw = qcol - d - 0.28
        ok, rows = True, []
        for q, a in qs:
            ql, al = _nl(q, "body_semibold", qp, qtw), (_nl(a, "body", ap, aw) if a else 0)
            ok = ok and ql <= 3 and al <= 5
            qh, ah = _lh(ql, "body_semibold", qp, 1.1), (_lh(al, "body", ap, 1.2) if al else 0.0)
            rows.append({"qh": qh, "ah": ah, "h": max(d, qh, ah)})
        rp = 0.13
        need = sum(r["h"] for r in rows) + 2 * rp * n
        last = {"qs": qs, "qcol": qcol, "ax": ax, "aw": aw, "qp": qp, "ap": ap, "d": d, "qtw": qtw, "rows": rows,
                "rp": rp, "need": need, "room": room, "n": n}
        if ok and need <= room:
            break
    else:
        if not force:
            return None
    p = last
    slack = max(0.0, p["room"] - p["need"])
    p["rp"] += min(0.26, slack * 0.6 / (2 * n))
    p["total"] = sum(r["h"] for r in p["rows"]) + 2 * p["rp"] * n
    p["y0"] = TOP + max(0.0, (p["room"] - p["total"]) / 2 - 0.08)
    return p


@kind("faq", group="narrative",
      purpose="Answer the questions a buyer or a board will ask, one plain answer each.",
      use_when="The objections and clarifications slide of a proposal or RFP response, or a briefing's Q&A. 2-6 "
               "questions of a line or two, each with an answer of a few sentences at most.",
      required=["headline", "questions"], optional=["kicker", "source"],
      limits={"questions": [2, 6], "q_words": 14, "a_words": 34},
      motion="The sheet rises, then rows arrive one after another: the rule draws, the Q mark lands and the "
             "question appears, then its answer.",
      original="pairs", signature={"questions"}, aliases=("questions", "q_and_a"))
def faq(spec: dict, ctx: Ctx):
    """One sheet: each question at the left in semibold beside a lit Q mark, its answer at the right, rows parted by
    rules that fade at their ends; two or three questions are set large and spread to fill the frame."""
    rec, c, m = _open("faq", spec, ctx)
    qs = clamp_items(_pairs(spec), 2, 6, ctx, "faq.questions")
    p = _faq_plan(spec, qs, force=True)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    lit = _lit(c)
    d, rp = p["d"], p["rp"]
    qpt = round(max(11, min(16, d * 72 * 0.36)) * 2) / 2
    made, y = [], p["y0"]
    sheet = c.panel(L, y, CW, p["total"], name="Questions Sheet")
    on = sheet.id
    qx = L + FAQ_PX
    flh = _lh(1, "body_semibold", p["qp"], 1.1)
    for i, (q, a) in enumerate(qs):
        r = p["rows"][i]
        rule = _hairline(c, qx, y, CW - 2 * FAQ_PX, name=f"Question {i + 1} Rule", container=on) if i else None
        top = y + rp
        my = top + max(d, flh) / 2
        ring = c.ring(qx + d / 2, my, d, name=f"Question {i + 1} Mark", color=lit, thickness=0.13, role="diagram",
                      effects_raw=_glow(c, lit, 5, 32))[0]
        ring.container = on
        qm = c.text(qx, my - d / 2, d, d, "Q", name=f"Question {i + 1} Mark Letter", size=qpt, min_size=qpt,
                    font_role="body_bold", color=c.accent_text, align="ctr", anchor="ctr", max_lines=1, autofit=False,
                    balance=False, container=ring.id)
        qy = top + max(0.0, (d - flh) / 2)
        qt = _t(c, qx + d + 0.28, qy, p["qtw"], r["qh"] + 0.05, q, name=f"Question {i + 1}", pt=p["qp"],
                role="body_semibold", ls=1.1, container=on)
        at = _t(c, p["ax"], qy, p["aw"], r["ah"] + 0.05, a, name=f"Answer {i + 1}", pt=p["ap"], ls=1.2,
                color=c.s["text_secondary"], container=on) if a else None
        made.append((rule, ring, qm, qt, at))
        y += r["h"] + 2 * rp
    m.add(sheet, "float_up", "after", dur=520, offset=0.02, level="subtle")
    for i, (rule, ring, qm, qt, at) in enumerate(made):
        trig = "with" if i == 0 else m.step
        if rule is not None:
            m.add(rule, "wipe", trig, direction="left", dur=420)
            trig = "with"
        m.add(ring, "zoom_fade", trig, delay=60, dur=420, scale_from=0.4, level="subtle")
        m.add(qm, "fade", "with", delay=160, dur=300, level="subtle")
        m.add(qt, "fade", "with", delay=120, dur=400, level="subtle")
        m.add(at, "fade", "with", delay=280, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_CRIT_SHORT = {"headline": "The pilot met *two of its three* goals",
               "criteria": [{"text": "Every pilot site live on its planned night", "state": "met"},
                            {"text": "Remote staff off the old VPN", "state": "met"},
                            {"text": "Guest Wi-Fi on the new policy", "state": "partial"}]}
_CRIT_MID = {"headline": "Where the response stands on *security requirements*", "kicker": "RFP section 4",
             "criteria": [{"text": "Single policy for sites and remote users", "state": "met", "note": "One rule base"},
                          {"text": "Inline inspection of TLS traffic", "state": "met", "note": "Exceptions by category"},
                          {"text": "Data controls for the main SaaS apps", "state": "partial", "note": "Two apps in phase two"},
                          {"text": "Logs kept for twelve months", "state": "met"},
                          {"text": "Private access without a VPN client", "state": "met", "note": "Agent or browser"},
                          {"text": "On-premises log collector", "state": "open", "note": "Proposed as cloud export"},
                          {"text": "Support for the old proxy chain", "state": "na", "note": "Retired by the customer"}]}
_CRIT_LONG = {"headline": "Eight of ten requirements are *met on day one*", "kicker": "Compliance summary",
              "labels": {"met": "Compliant", "partial": "Partial", "open": "Roadmap"},
              "criteria": [{"text": "Every branch reaches its PoP over two links", "state": "met",
                            "note": "Fibre plus 5G at small stores"},
                           {"text": "One policy for users, sites and workloads", "state": "met",
                            "note": "Written once in the console"},
                           {"text": "Threat prevention on all traffic, east to west", "state": "met"},
                           {"text": "Remote users reach private apps, no VPN", "state": "met",
                            "note": "Client or clientless, by group"},
                           {"text": "Data controls for the six named SaaS apps", "state": "partial",
                            "note": "Four at go-live, two later"},
                           {"text": "Change windows cut to one a quarter", "state": "met"},
                           {"text": "Security events kept searchable for a year", "state": "met",
                            "note": "Exported nightly to your store"},
                           {"text": "A named engineer for the first ninety days", "state": "met"},
                           {"text": "Local breakout in two regulated countries", "state": "open",
                            "note": "Waiting on a legal decision"},
                           {"text": "Monthly report on blocked threats by site", "state": "met"}],
              "source": "Sample content for the form check"}
_GATES_LONG = {"headline": "Phase one exit gates: *five passed*, four to go", "kicker": "Exit criteria",
               "labels": {"met": "Passed", "partial": "In progress", "open": "Not started"},
               "criteria": [{"text": "All pilot sites on the backbone", "state": "met", "note": "Signed off in week six"},
                            {"text": "Old VPN switched off", "state": "met"},
                            {"text": "Policy reviewed by security", "state": "met", "note": "Two rules changed"},
                            {"text": "Service desk trained", "state": "met"},
                            {"text": "Runbook handed over", "state": "met", "note": "Stored with the IT wiki"},
                            {"text": "Data controls for SaaS apps", "state": "partial", "note": "Four of six live"},
                            {"text": "Monthly report agreed", "state": "partial"},
                            {"text": "Local breakout in two countries", "state": "open", "note": "Legal review first"},
                            {"text": "Warehouse sites planned", "state": "open"}],
               "source": "Sample content for the form check"}
# an RFP answer that lists only its exceptions: `total` makes every count read against the whole
_CRIT_TOTAL = {"headline": "We meet *42 of the 46* requirements in full, and these four in part or later",
               "kicker": "RFP compliance", "total": 46,
               "criteria": [{"text": "Data controls for the six named SaaS apps", "state": "partial",
                             "note": "Four at go-live, two later"},
                            {"text": "Logs held on site for seven years", "state": "partial",
                             "note": "Kept in a cloud archive"},
                            {"text": "Local breakout in two regulated countries", "state": "open",
                             "note": "Waiting on a legal decision"},
                            {"text": "Support for the old proxy chain", "state": "open", "note": "Planned for next year"}],
               "source": "Sample content for the form check"}

_SCOPE_SHORT = {"headline": "The pilot covers *two things*, and only two",
                "in_scope": ["Three branch sites move onto the new network", "Remote access for the finance team"],
                "out_of_scope": ["The data centres stay as they are"]}
_SCOPE_MID = {"headline": "What this proposal *covers*", "kicker": "Scope of work",
              "in_scope": ["Forty branch sites onto one network", "Remote access for 2,000 users",
                           "Firewall and web policy rebuilt in the console", "Training for the network team",
                           "Ninety days of hands-on support after cutover"],
              "out_of_scope": ["Replacing the store Wi-Fi", "The two warehouses in phase two", "Changes to the ERP system"],
              "assumptions": ["Circuits at every site are ordered by the customer",
                              "One change window a week is available"]}
_SCOPE_LONG = {"headline": "The boundaries of the first phase, *agreed before we start*", "kicker": "Statement of work",
               "in_scope": ["All 64 stores and both offices on one backbone",
                            "Remote access for head office and field sales",
                            "One firewall, web and threat policy for every site",
                            "Data controls for the four SaaS apps named",
                            "Monitoring of every last-mile link, alerts to the desk",
                            "Two training days for network and security teams",
                            "A named engineer for ninety days after cutover"],
               "out_of_scope": ["Store Wi-Fi and its access points", "The warehouse scanners and their network",
                                "Moving any application to the cloud", "Replacing the identity provider",
                                "Changes to the payment terminals", "Support for the old proxy after cutover"],
               "assumptions": ["A second circuit installed at every store",
                               "A two-hour window per store on weeknights",
                               "The identity provider reachable from the console",
                               "Store managers told a week ahead"],
               "source": "Sample content for the form check"}
_COLS_SHORT = {"headline": "The pilot covers *two things*, and leaves two for later",
               "in_scope": ["Three branch sites on the new network", "Remote access for the finance team"],
               "out_of_scope": ["The data centres, for now", "Guest Wi-Fi at the branches"]}
_COLS_LONG = {"headline": "What the first phase includes, and what it leaves for later", "kicker": "Statement of work",
              "in_scope": ["All 64 stores on one backbone", "Remote access for field sales", "One policy for every site",
                           "Data controls for four SaaS apps", "Two training days for IT"],
              "out_of_scope": ["Store Wi-Fi", "Warehouse scanners", "Moving apps to the cloud", "The payment terminals"],
              "assumptions": ["A second circuit at each store", "A two-hour window per store",
                              "Managers told a week ahead"],
              "source": "Sample content for the form check"}

_RISK_SHORT = {"headline": "Three things could *slow the rollout*",
               "risks": [{"title": "Circuits arrive late at rural stores", "likelihood": "high", "impact": "medium"},
                         {"title": "Store staff miss the cutover window", "likelihood": "medium", "impact": "low"},
                         {"title": "An old firewall rule hides a dependency", "likelihood": "low", "impact": "high"}]}
_RISK_MID = {"headline": "The risks we see, and *what holds each one down*", "kicker": "Delivery risks",
             "risks": [{"title": "Circuits arrive late at rural stores", "likelihood": "high", "impact": "medium",
                        "mitigation": "5G links carry those stores until the fibre is in", "owner": "Network team"},
                       {"title": "A legacy rule hides an app dependency", "likelihood": "medium", "impact": "high",
                        "mitigation": "Two weeks of traffic review before each wave", "owner": "Cato engineer"},
                       {"title": "Users ignore the new client prompt", "likelihood": "medium", "impact": "medium",
                        "mitigation": "Pushed by device management, no user step", "owner": "Desktop team"},
                       {"title": "Change freeze over the holidays", "likelihood": "high", "impact": "low",
                        "mitigation": "No waves planned in December", "owner": "Programme lead"},
                       {"title": "Logs needed in-country for audit", "likelihood": "low", "impact": "medium",
                        "mitigation": "Nightly export to the customer's own store", "owner": "Security team"}]}
_RISK_LONG = {"headline": "Six risks to the programme, and who holds each one", "kicker": "Risk register",
              "risks": [{"title": "Second circuits are late at rural stores", "likelihood": "high", "impact": "high",
                         "mitigation": "Stores go live on 5G and move to fibre when it lands",
                         "owner": "Network team"},
                        {"title": "A legacy firewall rule hides an app dependency", "likelihood": "medium",
                         "impact": "high", "mitigation": "Two weeks of traffic review before each wave, signed by "
                                                         "app owners", "owner": "Cato engineer"},
                        {"title": "Remote users ignore the new client prompt", "likelihood": "medium",
                         "impact": "medium", "mitigation": "The client is pushed by device management, with no user "
                                                           "step", "owner": "Desktop team"},
                        {"title": "The holiday change freeze moves wave four", "likelihood": "high", "impact": "low",
                         "mitigation": "No waves planned from mid-December to the new year", "owner": "Programme lead"},
                        {"title": "Auditors ask for logs held in-country", "likelihood": "low", "impact": "medium",
                         "mitigation": "A nightly export lands in your own storage in each region",
                         "owner": "Security team"},
                        {"title": "Key staff are pulled onto the ERP upgrade", "likelihood": "medium",
                         "impact": "medium"}],
              "note": "Scores are reviewed at every steering meeting, and anything rated high is reported the same week.",
              "source": "Sample content for the form check"}
_HEAT_LONG = {"headline": "Two of six risks sit in the *top corner*", "kicker": "Risk map",
              "risks": [{"title": "Second circuits are late at rural stores", "likelihood": "high", "impact": "high",
                         "mitigation": "Go live on 5G, move to fibre later", "owner": "Network team"},
                        {"title": "A legacy rule hides an app dependency", "likelihood": "medium", "impact": "high",
                         "mitigation": "Traffic review before each wave", "owner": "Cato engineer"},
                        {"title": "Users ignore the client prompt", "likelihood": "medium", "impact": "medium",
                         "mitigation": "Pushed by device management", "owner": "Desktop team"},
                        {"title": "Holiday freeze moves wave four", "likelihood": "high", "impact": "low",
                         "mitigation": "No waves planned in December", "owner": "Programme lead"},
                        {"title": "Auditors ask for in-country logs", "likelihood": "low", "impact": "medium",
                         "mitigation": "Nightly export to your own storage", "owner": "Security team"},
                        {"title": "Key staff pulled onto the ERP upgrade", "likelihood": "high", "impact": "high"}],
              "source": "Sample content for the form check"}

_RACI_SHORT = {"headline": "Who does what *in the pilot*", "roles": ["Customer", "Cato"],
               "tasks": [{"title": "Order the circuits", "roles": {"Customer": "A", "Cato": "C"}},
                         {"title": "Write the first policy", "roles": {"Customer": "A", "Cato": "R"}},
                         {"title": "Run the cutover nights", "roles": {"Customer": "I", "Cato": "R"}}]}
_RACI_MID = {"headline": "One owner for every task in the rollout", "kicker": "Roles and responsibilities",
             "roles": ["Customer IT", "Cato", "Partner", "Store managers"],
             "tasks": [{"title": "Order and install circuits", "roles": {"Customer IT": "A", "Partner": "R", "Cato": "I"}},
                       {"title": "Design the network and policy", "roles": {"Customer IT": "A", "Cato": "R", "Partner": "C"}},
                       {"title": "Ship and fit the sockets", "roles": {"Partner": "R", "Customer IT": "A", "Store managers": "I"}},
                       {"title": "Run each cutover night", "roles": {"Partner": "R", "Cato": "C", "Customer IT": "A",
                                                                     "Store managers": "I"}},
                       {"title": "Train the network team", "roles": {"Cato": "R", "Customer IT": "A"}},
                       {"title": "Sign off each wave", "roles": {"Customer IT": "A", "Cato": "C", "Partner": "C",
                                                                 "Store managers": "C"}}]}
_RACI_LONG = {"headline": "Roles for the full programme, *agreed at kickoff*", "kicker": "RACI",
              "roles": ["Customer network team", "Customer security team", "Cato delivery", "Cato support",
                        "Implementation partner", "Regional IT leads"],
              "tasks": [{"title": "Install a second circuit at every store",
                         "roles": {"Customer network team": "A", "Implementation partner": "R", "Regional IT leads": "C"}},
                        {"title": "Design the network and the first policy",
                         "roles": {"Customer network team": "A", "Customer security team": "C", "Cato delivery": "R"}},
                        {"title": "Review traffic before each wave",
                         "roles": {"Customer security team": "A", "Cato delivery": "R", "Regional IT leads": "I"}},
                        {"title": "Fit the sockets and run cutover nights",
                         "roles": {"Customer network team": "A", "Implementation partner": "R", "Cato support": "C",
                                   "Regional IT leads": "I"}},
                        {"title": "Push the client to every laptop",
                         "roles": {"Customer security team": "A/R", "Cato delivery": "C"}},
                        {"title": "Watch the links and raise faults",
                         "roles": {"Cato support": "R", "Customer network team": "A", "Regional IT leads": "I"}},
                        {"title": "Train the network and security teams",
                         "roles": {"Cato delivery": "R", "Customer network team": "A", "Customer security team": "C"}},
                        {"title": "Sign off each wave",
                         "roles": {"Customer network team": "A", "Customer security team": "C", "Cato delivery": "C",
                                   "Implementation partner": "I", "Regional IT leads": "C"}}],
              "source": "Sample content for the form check"}

_FAQ_SHORT = {"headline": "Two questions the board *always asks*",
              "questions": [{"q": "What happens if a PoP goes down?",
                             "a": "Each site holds tunnels to two PoPs. Traffic moves to the second in seconds, "
                                  "with no one at the site doing anything."},
                            {"q": "Do we have to replace our firewalls on day one?",
                             "a": "No. Sites move in waves, and each old firewall is switched off on the night its "
                                  "site goes live."}]}
_FAQ_MID = {"headline": "What buyers ask us *before they sign*", "kicker": "Questions and answers",
            "questions": [{"q": "How long does a site take to go live?",
                           "a": "Most sites are passing traffic within an hour of the socket being plugged in."},
                          {"q": "Where is our traffic inspected?",
                           "a": "At the nearest PoP. Every engine runs there, in one pass, for every flow."},
                          {"q": "Can we keep our current identity provider?",
                           "a": "Yes. Users sign in the way they do today, and groups come across as they are."},
                          {"q": "Who do we call when something breaks?",
                           "a": "Our support team, around the clock. Your named engineer stays with you for the "
                                "first ninety days."}]}
_FAQ_LONG = {"headline": "Six questions from the RFP, *answered plainly*", "kicker": "Clarifications",
             "questions": [{"q": "How many PoPs will our sites use?",
                            "a": "Each site connects to its nearest two. In your regions that means five PoPs in all."},
                           {"q": "What if a store loses its fibre?",
                            "a": "Traffic moves to the 5G link in seconds. The store keeps working and we raise the "
                                 "fault with the carrier for you."},
                           {"q": "Is TLS traffic inspected, and can we leave some sites alone?",
                            "a": "Yes, by category. Banking and health sites are left alone by default, and you can "
                                 "add your own exceptions."},
                           {"q": "Can our auditors get the logs?",
                            "a": "Yes. Logs are kept a year and exported nightly to your own storage."},
                           {"q": "Do remote staff need a VPN?",
                            "a": "No. A light client, or a browser for contractors, gives them only the apps they need."},
                           {"q": "What does the pilot cost?",
                            "a": "Nothing for the first sixty days at three sites. You keep the setup if you go ahead."}],
             "source": "Sample content for the form check"}

SAMPLES = {
    "criteria": [_CRIT_SHORT, {**_CRIT_MID, "tally": False}, _CRIT_LONG, _CRIT_TOTAL],
    ("criteria", "gates"): [_CRIT_SHORT, _CRIT_MID, _GATES_LONG, _CRIT_TOTAL, {**_GATES_LONG, "tally": False}],
    "scope": [_SCOPE_SHORT, _SCOPE_MID, _SCOPE_LONG],
    ("scope", "columns"): [_COLS_SHORT, _SCOPE_MID, _COLS_LONG],
    "risks": [_RISK_SHORT, _RISK_MID, _RISK_LONG],
    ("risks", "heat"): [{**_RISK_SHORT, "note": "Scores are reviewed at every steering meeting."}, _RISK_MID, _HEAT_LONG],
    "raci": [_RACI_SHORT, _RACI_MID, _RACI_LONG],
    "faq": [_FAQ_SHORT, _FAQ_MID, _FAQ_LONG],
}
