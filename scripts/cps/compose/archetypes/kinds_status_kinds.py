"""Draft plug-in kinds for programme reporting (2.0): where each workstream stands, an objective and how far its key
results have come, a rollout told as waves, and how long is left before a date.

status     board    a row per workstream: its state as a mark and a word, the name and note, the owner, a progress track
           wells    the workstreams as tiles sunk in wells by state, each well headed by its count
okrs       tree     the objective on a lit plate at the left, light running out to a card per key result with its ring
           bars     the objective as a lit banner, the key results as bars rising toward it, a tick at each target
waves      bands    a band per wave on its own row, each starting before the last one ends, done solid and now lit
           stairs   a cumulative staircase: each wave a step, the running total standing on its tread
countdown  dial     the days left as a very large numeral in a Ring whose arc is the time already used
           strip    a run of ticks to the deadline, the things on the way flagged along it, the days left large at the end

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether a
plan exists and the layout draws the plan. A kind's own layout holds anything inside the kind's limits (and says so
in a composer note when the content is past what it sets comfortably); its second layout hands back what it cannot
hold. State is told by shape and word as well as colour: a filled disc (on track), a half Ring (at risk), an open
Ring in the risk red (off track), a Ring with a tick (done). The words a layout writes itself (On track, Objective,
days to go ...) are English by default and can be replaced through `labels`.
"""
from __future__ import annotations

import math
import re

from .. import fx, living, textfit
from ..canvas import plain
from ...core import emu
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words on the lit feature panel
TOP, FLOOR = 2.2, 6.45              # the content frame under a two-line headline; the source line sits below it
ROOM = FLOOR - TOP
LIFT = 0.42                         # a block shorter than the frame stands a little above its middle

WORDS = {"on_track": "On track", "at_risk": "At risk", "off_track": "Off track", "done": "Done",
         "status": "Status", "workstream": "Workstream", "owner": "Owner", "progress": "Progress",
         "objective": "Objective", "target": "Target",
         "wave_done": "Done", "now": "Now", "next": "Next", "total": "in all",
         "days": "days to go", "day": "day to go", "deadline": "Deadline", "until": "until", "gone": "days gone",
         "of": "of", "today": "Today"}


# ================================================================== shared pieces
def _label(spec: dict, key: str) -> str:
    """A word the layout writes itself: the spec's own (`labels: {on_track: "Green"}`) or the English default."""
    own = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    return str(own.get(key) or WORDS[key])


def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _n(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> int:
    """How many lines a text runs to; a word too long for the width counts as far too many."""
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return 99 if f.broken_word else len(f.lines)


def _w1(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _lh(lines: int, role: str, pt: float, ls: float = 1.15) -> float:
    return textfit.text_height_pt(lines, role, pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60,
              container=None):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        el = c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                     fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    else:
        el = c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                     fill_raw=fx.linear(stops, 0), line_raw=NOLINE)
    el.container = container
    return el


def _caps(c, x: float, y: float, w: float, text: str, *, name: str, color: str, size: float = 10.5, align: str = "l",
          h: float = 0.24, anchor: str = "ctr", spacing: float = 1.4, container=None):
    """A small label in tracked capitals, on one line."""
    return c.text(x, y, w, h, plain(text).upper(), name=name, size=size, font_role="body_semibold", color=color, spacing=spacing,
                  align=align, anchor=anchor, max_lines=1, fit=False, autofit=False, balance=False, container=container)


def _caps_w(text: str, size: float = 10.5, spacing: float = 1.4) -> float:
    return _w1(plain(text).upper(), "body_semibold", size, spacing) + 0.06


def _cell(c, *a, **kw):
    """A cell of a board set as text: marked tabular, so the density check treats it as it treats a table's cells."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _num(v) -> float | None:
    """The number a count or a day total carries: 24, "24", "1,200 users", "24 sites"."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    mt = re.match(r"^\s*(\d[\d,]*(?:\.\d+)?)", str(v))
    return float(mt.group(1).replace(",", "")) if mt else None


def _pct(v) -> float | None:
    """A progress figure as 0-100: 64, "64%", 0.64 is read as 0.64 percent (write 64)."""
    if v is None or isinstance(v, bool):
        return None
    try:
        return max(0.0, min(100.0, float(str(v).strip().rstrip("%").strip())))
    except ValueError:
        return None


def _fmt(v: float) -> str:
    return f"{int(round(v)):,}" if abs(v - round(v)) < 1e-6 or v >= 100 else f"{v:,.1f}"


def _pct_text(p: float) -> str:
    return f"{int(round(p))}%"


def _amber(c) -> str:
    """The warning yellow as a fill: lit from the top left like every Ring, and deepened on a white surface, where
    the yellow alone is too pale to read as a mark (a shade of the same palette colour)."""
    col = c.s["warning"]
    if c.dark:
        return fx.ring_fill(col)
    return ('<a:gradFill flip="none" rotWithShape="1"><a:gsLst>'
            f'<a:gs pos="0">{fx.tint(col, 88)}</a:gs><a:gs pos="100000">{fx.tint(col, 66)}</a:gs>'
            '</a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill>')


def _tick(c, cx: float, cy: float, s: float, *, name: str, color: str, container=None, width: float | None = None):
    """A tick drawn as one stroke (an editable freeform), centred on (cx, cy) in a box `s` wide."""
    W = H = emu(s)
    pts = [(0.1, 0.55), (0.4, 0.84), (0.92, 0.2)]
    body = (f'<a:moveTo><a:pt x="{int(W * pts[0][0])}" y="{int(H * pts[0][1])}"/></a:moveTo>'
            + "".join(f'<a:lnTo><a:pt x="{int(W * x)}" y="{int(H * y)}"/></a:lnTo>' for x, y in pts[1:]))
    wpt = width or max(1.4, s * 72 * 0.13)
    ln = (f'<a:ln w="{int(wpt * 12700)}" cap="rnd"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
          f'<a:round/></a:ln>')
    el = c.custom_shape(cx - s / 2, cy - s / 2, s, s, f'<a:path w="{W}" h="{H}" fill="none">{body}</a:path>', name=name,
                        role="diagram", fill_raw="<a:noFill/>", line_raw=ln)
    el.container = container
    return el


def _state_mark(c, cx: float, cy: float, d: float, state: str, *, name: str, word: str = "", container=None) -> list:
    """A workstream's state as a shape, one diameter for all four: a filled disc (on track), a half Ring (at risk),
    an open Ring in the risk red (off track), a Ring with a tick (done). Colour only repeats what shape and word say."""
    x, y = cx - d / 2, cy - d / 2
    kw = {"role": "diagram", "overlap_ok": True, "container": container, "descr": word}
    lit = _lit(c)
    if state == "on_track":
        return [c.shape("ellipse", x, y, d, d, name=name, fill=lit, **kw)]
    if state == "at_risk":
        col = c.s["warning"]
        ring = c.shape("donut", x, y, d, d, name=name, fill=col, fill_raw=_amber(c), adj={"adj": 12000}, **kw)
        inset = 0.17 * d
        half = c.shape("pie", x + inset, y + inset, d - 2 * inset, d - 2 * inset, name=f"{name} Half", role="diagram", fill=col,
                       fill_raw=_amber(c), adj={"adj1": 5400000, "adj2": 16200000}, overlap_ok=True, container=ring.id)
        return [ring, half]
    if state == "off_track":
        return [c.shape("donut", x, y, d, d, name=name, fill=c.s["risk"], adj={"adj": 12000}, **kw)]
    ring = c.shape("donut", x, y, d, d, name=name, fill=lit, adj={"adj": 11000}, **kw)
    return [ring, _tick(c, cx, cy + 0.01 * d, d * 0.52, name=f"{name} Tick", color=lit, container=ring.id)]


def _groove(c, x: float, y: float, w: float, h: float, *, name: str, container=None):
    """A progress track: sunk into the surface in Relief, elsewhere a shaded channel of the text colour."""
    adj = {"adj": 50000}
    if c.relief:
        el = c.pressed("roundRect", x, y, w, h, name=name, role="decor", adj=adj, overlap_ok=True, container=container)
        return el
    col = c.s["text_muted"] if c.dark else c.s["text"]
    a0, a1 = (30, 18) if c.dark else (14, 9)
    el = c.shape("roundRect", x, y, w, h, name=name, role="decor", overlap_ok=True, adj=adj,
                 fill_raw=fx.linear([(col, 0, a0), (col, 100, a1)], 0 if h > w else 90), line_raw=NOLINE)
    el.container = container
    return el


def _fillbar(c, x: float, y: float, w: float, h: float, *, name: str, container=None, vertical: bool = False):
    """The filled part of a track: Cato Green deepening along its length to the lit tip."""
    lit = _lit(c)
    stops = [(c.s["brand"], 0, 70 if c.dark else None), (lit if c.dark else c.s["brand"], 100, None)]
    if not c.dark:
        stops = [(c.s["brand"], 0, 72), (c.s["brand"], 100, None)]
    el = c.shape("roundRect", x, y, w, h, name=name, role="diagram", overlap_ok=True, adj={"adj": 50000},
                 fill_raw=fx.linear(stops, 270 if vertical else 0), line_raw=NOLINE,
                 effects_raw=fx.effects(fx.glow(lit, 3.5, 26)) if c.dark else fx.effects(fx.shadow("sm", "002C28")))
    el.container = container
    return el


def _well(c, x: float, y: float, w: float, h: float, *, name: str):
    """A well the tiles sit in: sunk into the surface in Relief, elsewhere a faint basin with a hairline rim."""
    r = c.radius()
    adj = {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))}
    if c.relief:
        return c.pressed("roundRect", x, y, w, h, name=name, role="decor", adj=adj, overlap_ok=True)
    col = c.s["text_muted"] if c.dark else c.s["text"]
    a0, a1 = (11, 5) if c.dark else (6, 3)
    line = (f'<a:ln w="9525"><a:gradFill><a:gsLst><a:gs pos="0">{fx.tint(col, alpha=38 if c.dark else 26)}</a:gs>'
            f'<a:gs pos="100000">{fx.tint(col, alpha=10)}</a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill></a:ln>')
    return c.shape("roundRect", x, y, w, h, name=name, role="decor", overlap_ok=True, adj=adj,
                   fill_raw=fx.linear([(col, 0, a0), (col, 100, a1)], 90), line_raw=line)


# ================================================================== status
STATES = ("off_track", "at_risk", "on_track", "done")      # the wells' order: trouble first, finished work last
_STATE_WORDS = {"on track": "on_track", "on_track": "on_track", "green": "on_track", "ok": "on_track", "good": "on_track",
                "at risk": "at_risk", "at_risk": "at_risk", "amber": "at_risk", "yellow": "at_risk", "watch": "at_risk",
                "off track": "off_track", "off_track": "off_track", "red": "off_track", "blocked": "off_track",
                "late": "off_track", "behind": "off_track",
                "done": "done", "complete": "done", "completed": "done", "finished": "done", "closed": "done"}


def _state(v) -> str | None:
    t = " ".join(str(v or "").strip().lower().replace("-", " ").replace("_", " ").split())
    return _STATE_WORDS.get(t)


def _workstreams(spec: dict) -> list[dict]:
    out = []
    for w in spec.get("workstreams") or []:
        if isinstance(w, str):
            w = {"name": w}
        if not isinstance(w, dict):
            continue
        name = str(w.get("name") or w.get("title") or "").strip()
        if not name:
            continue
        out.append({"name": name, "state": _state(w.get("state") or w.get("status")) or "on_track",
                    "note": str(w.get("note") or "").strip(), "owner": str(w.get("owner") or "").strip(),
                    "progress": _pct(w.get("progress"))})
    return out


def _state_warnings(spec: dict, ctx: Ctx) -> None:
    for k, w in enumerate(spec.get("workstreams") or []):
        if isinstance(w, dict) and _state(w.get("state") or w.get("status")) is None:
            got = w.get("state") or w.get("status")
            what = f"has state '{got}'" if got else "has no state"
            ctx.warnings.append(f"slide {ctx.slide_no}: workstream {k + 1} {what}; shown as on track "
                                "(use on_track, at_risk, off_track or done)")
        elif isinstance(w, str):
            ctx.warnings.append(f"slide {ctx.slide_no}: workstream {k + 1} has no state; shown as on track "
                                "(use on_track, at_risk, off_track or done)")


# ------------------------------------------------------------------ status: board
_BOARD_TIERS = ((22, 16), (21, 15.5), (20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12),
                (13, 11.5), (12.5, 11), (12, 10.5))                    # name, note
_BOARD_START = {1: 0, 2: 0, 3: 0, 4: 1, 5: 3, 6: 4, 7: 5}
_BOARD_LOW = {1: 1.1, 2: 1.1, 3: 1.05, 4: 0.9, 5: 0.76, 6: 0.64, 7: 0.56}  # a row is at least this tall: few rows still fill
HEAD = 0.44                                                             # the column labels over the rows


def _board_plan(ws: list[dict]):
    """Columns, type sizes and the row height, or None. Notes sit under their names while that fits; a board too full
    for it sets them in a column of their own. `tight` says the content is past what the rows hold at their smallest
    type (the kind's own layout still draws it, as small as it goes)."""
    n = len(ws)
    if not 1 <= n <= 7:
        return None
    pad = 0.3
    inner = CW - 2 * pad
    any_note = any(w["note"] for w in ws)
    any_owner = any(w["owner"] for w in ws)
    any_prog = any(w["progress"] is not None for w in ws)
    gap = 0.14 if n <= 4 else (0.1 if n <= 5 else 0.06)
    room = ROOM - HEAD
    d = 0.36 if n <= 4 else (0.3 if n <= 5 else 0.28)
    spt = 15 if n <= 4 else 13.5
    words = {s: WORDS[s] for s in STATES}
    plan = None
    for tpt, npt in _BOARD_TIERS[_BOARD_START[n]:]:
        sw = d + 0.14 + max(_w1(words[w["state"]], "body_semibold", spt) for w in ws) + 0.36
        ow = min(2.6, max(_w1(w["owner"], "body", npt) for w in ws if w["owner"]) + 0.36) if any_owner else 0.0
        tw = (2.5 if not any_owner else 2.1) if n <= 5 else 1.6
        vw = _w1("100%", "body_semibold", spt) + 0.04
        pw = tw + 0.18 + vw + 0.04 if any_prog else 0.0
        nw = inner - sw - ow - pw - (0.3 if any_prog else 0.0)
        vpad = 0.13 if n <= 4 else (0.08 if n <= 5 else 0.05)
        for mode in ("stack", "side") if any_note else ("stack",):
            if mode == "stack":
                name_w = note_w = nw
            else:
                name_w = min(nw * 0.42, max(_w1(w["name"], "body_semibold", tpt) for w in ws) + 0.1)
                note_w = nw - name_w - 0.3
            t_max, n_max = 2, (3 if n <= 4 and mode == "stack" else 2)
            ok = all(_n(w["name"], "body_semibold", tpt, name_w, 1.1) <= t_max for w in ws) and \
                all(_n(w["note"], "body", npt, note_w, 1.15) <= n_max for w in ws if w["note"]) and \
                all(_n(w["owner"], "body", npt, ow - 0.36, 1.1) <= 2 for w in ws if w["owner"])
            hs = []
            for w in ws:
                nh = _h(w["name"], "body_semibold", tpt, name_w, 1.1)
                oh = _h(w["note"], "body", npt, note_w, 1.15) if w["note"] else 0.0
                block = nh + 0.05 + oh if (mode == "stack" and oh) else max(nh, oh)
                block = max(block, _h(w["owner"], "body", npt, max(0.3, ow - 0.36), 1.1) if w["owner"] else 0.0)
                hs.append(max(block + 2 * vpad, d + 0.12))
            rh = max(max(hs), min(_BOARD_LOW[n], (room - gap * (n - 1)) / n))
            ok = ok and n * rh + gap * (n - 1) <= room + 1e-6
            rh = min(rh, (room - gap * (n - 1)) / n)          # never past the frame, even when tight
            plan = {"n": n, "pad": pad, "d": d, "spt": spt, "tpt": tpt, "npt": npt, "sw": sw, "ow": ow, "tw": tw, "vw": vw,
                    "pw": pw, "nw": nw, "name_w": name_w, "note_w": note_w, "mode": mode, "rh": rh, "gap": gap, "vpad": vpad,
                    "any_note": any_note, "any_owner": any_owner, "any_prog": any_prog, "t_max": t_max, "n_max": n_max,
                    "tight": not ok}
            if ok:
                return plan
    return plan


@kind("status", group="data",
      purpose="Where each workstream of a programme stands: on track, at risk, off track or done, with how far it has come "
              "and the one thing to know about it.",
      use_when="A programme or project status update, a steering-committee review, a rollout readout. 3-7 workstreams, "
               "each with a state and, when there is more to say, a short note, an owner and progress (0-100). "
               "`variant: wells` groups them by state with a count on each group.",
      required=["headline", "workstreams"], optional=["kicker", "source", "labels"],
      limits={"workstreams": [3, 7], "name_words": 5, "note_words": 10, "owner_words": 3},
      motion="The rows rise top to bottom, each state mark landing with its row; then the progress tracks fill as one "
             "beat (their own click in click mode). An off-track mark keeps breathing in the risk red.",
      signature={"workstreams"}, original="board", aliases=("rag", "programme_status", "project_status"))
def status(spec: dict, ctx: Ctx):
    """A status board: one row per workstream with its state as a mark and a word (a filled disc on track, a half
    Ring at risk, an open red Ring off track, a ticked Ring done), the name with its note, the owner, and a track
    filled to its progress. For a steering committee that wants every workstream on one page."""
    _state_warnings(spec, ctx)
    ws = clamp_items(_workstreams(spec), 3, 7, ctx, "status.workstreams")
    rec = ctx.deck.add("status", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _board_plan(ws)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these workstreams are longer than the board holds (names of 5 words, "
                            "notes of 10); they are set as small as they go - shorten them or split the slide")
    for key, what in (("note", "a note"), ("owner", "an owner")):
        have = [bool(w[key]) for w in ws]
        if any(have) and not all(have):
            ctx.warnings.append(f"slide {ctx.slide_no}: only some workstreams have {what}; give each one {what}, or none")
    prog = [w["progress"] is not None for w in ws]
    if any(prog) and not all(prog):
        ctx.warnings.append(f"slide {ctx.slide_no}: only some workstreams have progress; the others show an empty track "
                            "- give each one progress, or none")
    n, pad, d, rh, gap = p["n"], p["pad"], p["d"], p["rh"], p["gap"]
    total = HEAD + n * rh + gap * (n - 1)
    y0 = TOP + (ROOM - total) * LIFT + HEAD
    sx = L + pad
    nx = sx + p["sw"]
    ox = nx + p["nw"] + (0.3 if p["any_prog"] else 0.0)
    px = ox + p["ow"]
    if not p["any_owner"]:
        px = ox
    cap = _caption(c)
    heads = [_caps(c, sx, y0 - 0.38, p["sw"] - 0.1, _label(spec, "status"), name="Column Status Label", color=cap),
             _caps(c, nx, y0 - 0.38, min(p["nw"], 3.0), _label(spec, "workstream"), name="Column Workstream Label", color=cap)]
    if p["any_owner"]:
        heads.append(_caps(c, ox, y0 - 0.38, p["ow"] - 0.1, _label(spec, "owner"), name="Column Owner Label", color=cap))
    if p["any_prog"]:
        heads.append(_caps(c, px, y0 - 0.38, p["tw"], _label(spec, "progress"), name="Column Progress Label", color=cap))
    made = []
    slack = 1 if p["tight"] else 0
    for i, w in enumerate(ws):
        y = y0 + i * (rh + gap)
        card = c.panel(L, y, CW, rh, name=f"Workstream {i + 1}")
        on = {"container": card.id}
        cy = y + rh / 2
        word = _label(spec, w["state"])
        marks = _state_mark(c, sx + d / 2, cy, d, w["state"], name=f"Workstream {i + 1} Mark", word=word, **on)
        sword = _cell(c, sx + d + 0.14, cy - 0.2, p["sw"] - d - 0.2, 0.4, word, name=f"Workstream {i + 1} State",
                      size=p["spt"], min_size=10.5, font_role="body_semibold", anchor="ctr", max_lines=1, fit=False,
                      autofit=False, balance=False, **on)
        nh = _h(w["name"], "body_semibold", p["tpt"], p["name_w"], 1.1)
        oh = _h(w["note"], "body", p["npt"], p["note_w"], 1.15) if w["note"] else 0.0
        texts = []
        if p["mode"] == "stack":
            block = nh + (0.05 + oh if oh else 0.0)
            by = cy - block / 2
            texts.append(_cell(c, nx, by, p["name_w"], nh + 0.04, w["name"], name=f"Workstream {i + 1} Name", size=p["tpt"],
                               min_size=10.5, font_role="body_semibold", line_spacing=1.1, max_lines=p["t_max"] + slack,
                               balance=False, **on))
            if w["note"]:
                texts.append(_cell(c, nx, by + nh + 0.05, p["note_w"], oh + 0.04, w["note"], name=f"Workstream {i + 1} Note",
                                   size=p["npt"], min_size=10.5, color=c.s["text_secondary"], line_spacing=1.15,
                                   max_lines=p["n_max"] + slack, balance=False, **on))
        else:
            texts.append(_cell(c, nx, cy - nh / 2, p["name_w"], nh + 0.04, w["name"], name=f"Workstream {i + 1} Name",
                               size=p["tpt"], min_size=10.5, font_role="body_semibold", line_spacing=1.1,
                               max_lines=p["t_max"] + slack, balance=False, **on))
            if w["note"]:
                texts.append(_cell(c, nx + p["name_w"] + 0.3, cy - oh / 2, p["note_w"], oh + 0.04, w["note"],
                                   name=f"Workstream {i + 1} Note", size=p["npt"], min_size=10.5, color=c.s["text_secondary"],
                                   line_spacing=1.15, max_lines=p["n_max"] + slack, balance=False, **on))
        if w["owner"]:
            wh = _h(w["owner"], "body", p["npt"], p["ow"] - 0.36, 1.1)
            texts.append(_cell(c, ox, cy - wh / 2, p["ow"] - 0.36, wh + 0.04, w["owner"], name=f"Workstream {i + 1} Owner",
                               size=p["npt"], min_size=10.5, color=c.s["text_secondary"], line_spacing=1.1, max_lines=2 + slack,
                               balance=False, **on))
        track = fill = val = None
        if p["any_prog"]:
            th = 0.14 if n <= 4 else 0.12
            track = _groove(c, px, cy - th / 2, p["tw"], th, name=f"Workstream {i + 1} Track", **on)
            pr = w["progress"]
            if pr is not None and pr > 0:
                fw = max(th, p["tw"] * pr / 100)
                fill = _fillbar(c, px, cy - th / 2, fw, th, name=f"Workstream {i + 1} Progress", container=track.id)
            vt = _pct_text(pr) if pr is not None else ""
            if vt:
                val = _cell(c, px + p["tw"] + 0.18, cy - 0.2, p["vw"], 0.4, vt, name=f"Workstream {i + 1} Value",
                            size=p["spt"], min_size=10.5, font_role="body_semibold", anchor="ctr", max_lines=1, fit=False,
                            autofit=False, balance=False, **on)
        made.append((card, marks, sword, texts, track, fill, val, w["state"]))
    # ---- motion: the labels, the rows top to bottom with their marks, then the tracks fill as one beat
    m.stagger(heads, "fade", first="after", gap=60, dur=320)
    for i, (card, marks, sword, texts, track, fill, val, state) in enumerate(made):
        dl = i * 110
        m.add(card, "float_up", "after" if i == 0 else "with", delay=dl, dur=500, offset=0.02, level="subtle")
        for k in marks:
            m.add(k, "zoom_fade", "with", delay=dl + 150, dur=360, scale_from=0.4, level="subtle")
        m.add(sword, "fade", "with", delay=dl + 200, dur=320, level="subtle")
        for j, t in enumerate(texts):
            m.add(t, "fade", "with", delay=dl + 180 + 60 * j, dur=360, level="subtle")
        m.add(track, "fade", "with", delay=dl + 220, dur=320)
    fills = [(fill, val) for *_, fill, val, _s in made]
    first = True
    for j, (fill, val) in enumerate(fills):
        if fill is not None:
            m.add(fill, "wipe", m.step if first else "with", direction="left", delay=0 if first else j * 90, dur=700,
                  level="subtle")
            first = False
        m.add(val, "fade", "with", delay=j * 90 + 300, dur=320)
    for i, (card, marks, *_rest, state) in enumerate(made):
        if state == "off_track":
            living.halo(c, m, marks[0], color=c.s["risk"], pad=0.05, delay=600 + i * 110, period=3000)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ status: wells
_TILE_TIERS = ((20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13, 11.5), (12.5, 11),
               (12, 10.5))                                                # name, note
_BARE_TIERS = ((28, 0), (26, 0), (24, 0), (22, 0), (20, 0), (18, 0), (17, 0), (16, 0), (15, 0))   # a tile that is only a name
WELL_HEAD = {1: 1.1, 2: 0.74, 3: 0.74}      # a well's head: its mark, its word and its count (larger over one row of tiles)
WELL_PAD, WELL_GAP, TILE_GAP = 0.2, 0.26, 0.14


def _bare(ws: list[dict]) -> bool:
    return not any(w["note"] or w["owner"] or w["progress"] is not None for w in ws)


def _tile_need(ws: list[dict], tpt: float, npt: float, iw: float, rows: int):
    """The height the tallest tile needs at these sizes, or None when a name or a note runs too long."""
    t_max = 3 if rows == 1 else 2
    if _bare(ws):
        if any(_n(w["name"], "headline", tpt, iw, 1.05) > t_max for w in ws):
            return None
        return 0.26 + max(_h(w["name"], "headline", tpt, iw, 1.05) for w in ws) + 0.26
    # names are measured a little narrower than they are set: PowerPoint's metrics run a hair wider than ours, and a
    # name that only just fits breaks inside its last word ("connector / s") on top of the note below
    nw = iw - 0.1
    if any(_n(w["name"], "body_semibold", tpt, nw, 1.1) > t_max for w in ws):
        return None
    # a name that wraps differently at the two widths is too close to call: PowerPoint may set it a line shorter than
    # measured, leaving its note a line lower than its neighbours'; a size down settles it
    if any(_n(w["name"], "body_semibold", tpt, nw, 1.1) != _n(w["name"], "body_semibold", tpt, iw, 1.1) for w in ws):
        return None
    if any(w["note"] and _n(w["note"], "body", npt, iw, 1.15) > 3 for w in ws):
        return None
    vw = _w1("100%", "body_semibold", npt) + 0.1
    if any(w["owner"] and _caps_w(w["owner"], 10.5, 1.2) > iw - (vw if w["progress"] is not None else 0.0) for w in ws):
        return None
    tp = 0.2
    need = 0.0
    name_h = max(_h(w["name"], "body_semibold", tpt, nw, 1.1) for w in ws)      # every note starts on one line
    for w in ws:
        h = tp + name_h
        h += (0.06 + _h(w["note"], "body", npt, iw, 1.15)) if w["note"] else 0.0
        h += _tile_foot(w, npt)
        need = max(need, h + tp)
    return need


def _tile_foot(w: dict, npt: float) -> float:
    """The foot of a tile: its progress track over one line holding the owner (left) and the figure (right)."""
    if w["progress"] is not None:
        return 0.14 + 0.09 + 0.07 + _lh(1, "body_semibold", npt)
    return 0.14 + 0.22 if w["owner"] else 0.0


def _wells_plan(spec: dict):
    """The wells, the tile grid inside them and the type sizes, or None. Wells hold workstreams that all carry the same
    optional fields: a tile with a note beside one without reads as one that failed to load."""
    ws = _workstreams(spec)
    n = len(ws)
    if not 3 <= n <= 7 or n != len(spec.get("workstreams") or []):
        return None
    if any(_state((w or {}).get("state") if isinstance(w, dict) else None) is None for w in spec.get("workstreams") or []):
        return None
    for key in ("note", "owner"):
        have = [bool(w[key]) for w in ws]
        if any(have) and not all(have):
            return None
    have = [w["progress"] is not None for w in ws]
    if any(have) and not all(have):
        return None
    groups = [(s, [w for w in ws if w["state"] == s]) for s in STATES]
    groups = [g for g in groups if g[1]]
    k = len(groups)
    most = max(len(g[1]) for g in groups)
    best = None
    for rows in range(1, min(3, most) + 1):
        cols = [math.ceil(len(g[1]) / rows) for g in groups]
        C = sum(cols)
        tw = (CW - (k - 1) * WELL_GAP - k * 2 * WELL_PAD - (C - k) * TILE_GAP) / C
        if tw < 1.8:
            continue
        # a well one tile wide still holds its head: the mark, the longest state word and the count
        def head_fits(count_w: float, word_pt: float, md: float) -> bool:
            return all(c_ * tw + (c_ - 1) * TILE_GAP >= md + 0.12 + _w1(_label(spec, s), "body_semibold", word_pt) + count_w + 0.06
                       for (s, _), c_ in zip(groups, cols))
        if rows == 1 and head_fits(0.66, 17, 0.36):
            count = (54, 0.66, 17)                       # one row of tiles: the counts stand large, like a row of stats
        elif head_fits(0.48, 15, 0.3):
            count = (36, 0.48, 15)
        else:
            continue
        avail = (ROOM - WELL_HEAD[rows] - WELL_PAD - (rows - 1) * TILE_GAP) / rows
        empty = sum(c_ * rows - len(g[1]) for g, c_ in zip(groups, cols))
        for t, (tpt, npt) in enumerate(_BARE_TIERS if _bare(ws) else _TILE_TIERS):
            need = _tile_need(ws, tpt, npt, tw - 0.4, rows)
            if need is not None and need <= avail:
                score = (empty > 0, t, empty, abs(math.log(max(0.1, tw / max(need, 0.5)) / 2.2)))
                if best is None or score < best[0]:
                    best = (score, {"ws": ws, "groups": groups, "rows": rows, "cols": cols, "tw": tw, "tpt": tpt, "npt": npt,
                                    "need": need, "avail": avail, "count": count})
                break
    return best[1] if best else None


@form("status", "wells", original="board", fits=lambda s: _wells_plan(s) is not None)
def status_wells(spec: dict, ctx: Ctx):
    """The workstreams as tiles sunk into wells by state, trouble first and finished work last, each well headed by its
    mark, its word and how many it holds: the count reads before any name does. For a review that asks how many are
    in trouble before it asks which."""
    p = _wells_plan(spec)
    if p is None:
        return hand_back("status", spec, ctx, "status 'wells' needs 3-7 workstreams with a known state that all carry the "
                         "same optional fields (note, owner, progress); drawn as a board")
    rec = ctx.deck.add("status", "Title Only")
    rec.meta["variant"] = "wells"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    groups, rows, cols, tw = p["groups"], p["rows"], p["cols"], p["tw"]
    tpt, npt = p["tpt"], p["npt"]
    bare = _bare(p["ws"])
    hh = WELL_HEAD[rows]
    # a tile is as tall as its words need; a little more when the frame has room, never a tall card with nothing in it
    th = min(p["avail"], p["need"] + (0.12 if bare else 0.4))
    wh = hh + rows * th + (rows - 1) * TILE_GAP + WELL_PAD
    y0 = TOP + (ROOM - wh) * LIFT
    num_pt, cw_, wpt = p["count"]
    md = 0.36 if wpt > 15 else 0.3
    made = []
    x = L
    for gi, ((state, items), nc) in enumerate(zip(groups, cols)):
        ww = nc * tw + (nc - 1) * TILE_GAP + 2 * WELL_PAD
        well = _well(c, x, y0, ww, wh, name=f"Well {gi + 1}")
        word = _label(spec, state)
        hy = y0 + (hh - 0.08) / 2
        marks = _state_mark(c, x + WELL_PAD + md / 2, hy, md, state, name=f"Well {gi + 1} Mark", word=word)
        wtx = c.text(x + WELL_PAD + md + 0.12, hy - 0.2, ww - 2 * WELL_PAD - md - 0.12 - cw_ - 0.04, 0.4, word,
                     name=f"Well {gi + 1} State", size=wpt, min_size=12, font_role="body_semibold",
                     anchor="ctr", max_lines=1, autofit=False, balance=False)
        cnt = c.text(x + ww - WELL_PAD - cw_, hy - hh / 2 + 0.06, cw_, hh - 0.16, str(len(items)), name=f"Well {gi + 1} Count",
                     size=num_pt, min_size=num_pt, font_role="headline", align="r", anchor="ctr", number=True, max_lines=1,
                     line_spacing=0.9, fit=False, autofit=False, balance=False)
        tiles = []
        for j, w in enumerate(items):
            r_, k_ = divmod(j, nc)
            tx = x + WELL_PAD + k_ * (tw + TILE_GAP)
            ty = y0 + hh + r_ * (th + TILE_GAP)
            tile = c.panel(tx, ty, tw, th, name=f"Well {gi + 1} Tile {j + 1}")
            on = {"container": tile.id}
            iw = tw - 0.4
            els = []
            # the name and note stand at the top of the tile, the foot (track, owner, figure) on its floor; a tile that
            # is only a name sets it in Archivo on the middle of the tile
            yy = ty + 0.2
            if bare:
                nh = _h(w["name"], "headline", tpt, iw, 1.05)
                els.append(c.text(tx + 0.2, ty + (th - nh) / 2, iw, nh + 0.04, w["name"], name=f"Well {gi + 1} Tile {j + 1} Name",
                                  size=tpt, min_size=10.5, font_role="headline", line_spacing=1.05, max_lines=3, balance=False,
                                  **on))
            else:
                nh = _h(w["name"], "body_semibold", tpt, iw - 0.1, 1.1)    # as the plan measured it (_tile_need)
                els.append(c.text(tx + 0.2, yy, iw, nh + 0.04, w["name"], name=f"Well {gi + 1} Tile {j + 1} Name", size=tpt,
                                  min_size=10.5, font_role="body_semibold", line_spacing=1.1, max_lines=3, balance=False, **on))
                # every tile's note starts on the same line, under the tallest name
                nh = max(_h(v["name"], "body_semibold", tpt, iw - 0.1, 1.1) for v in p["ws"])
            yy += nh
            if w["note"]:
                oh = _h(w["note"], "body", npt, iw, 1.15)
                # a tile sits on a well, two layers up from the surface: on a dark surface the secondary grey loses
                # too much against them, so the note keeps the full ink and steps back by weight and size alone
                els.append(c.text(tx + 0.2, yy + 0.06, iw, oh + 0.04, w["note"], name=f"Well {gi + 1} Tile {j + 1} Note",
                                  size=npt, min_size=10.5, color=c.s["text"] if c.dark else c.s["text_secondary"],
                                  line_spacing=1.15, max_lines=3, balance=False, **on))
            bar = None
            lh = _lh(1, "body_semibold", npt)
            fy = ty + th - 0.2 - lh                                     # the foot's line of words
            vw = _w1("100%", "body_semibold", npt) + 0.04
            if w["owner"]:
                ow = iw - (vw + 0.1 if w["progress"] is not None else 0.0)
                els.append(_caps(c, tx + 0.2, fy + (lh - 0.22) / 2, ow, w["owner"], name=f"Well {gi + 1} Tile {j + 1} Owner",
                                 color=_caption(c, tile.fill), spacing=1.2, h=0.22, **on))
            if w["progress"] is not None:
                gy = fy - 0.07 - 0.09
                track = _groove(c, tx + 0.2, gy, iw, 0.09, name=f"Well {gi + 1} Tile {j + 1} Track", **on)
                fill = _fillbar(c, tx + 0.2, gy, max(0.09, iw * w["progress"] / 100), 0.09,
                                name=f"Well {gi + 1} Tile {j + 1} Progress", container=track.id) if w["progress"] > 0 else None
                val = c.text(tx + 0.2 + iw - vw, fy, vw, lh + 0.02, _pct_text(w["progress"]),
                             name=f"Well {gi + 1} Tile {j + 1} Value", size=npt, min_size=10.5, font_role="body_semibold",
                             align="r", max_lines=1, fit=False, autofit=False, balance=False, **on)
                bar = (track, fill, val)
            tiles.append((tile, els, bar))
        made.append((well, marks, wtx, cnt, tiles, state))
        x += ww + WELL_GAP
    # ---- motion: each well with its head and count, its tiles dropping in; the progress fills as one beat after
    t = 0
    for gi, (well, marks, wtx, cnt, tiles, state) in enumerate(made):
        dl = gi * 260
        m.add(well, "fade", "after" if gi == 0 else "with", delay=dl, dur=450)
        for k in marks:
            m.add(k, "zoom_fade", "with", delay=dl + 120, dur=360, scale_from=0.4, level="subtle")
        m.add(wtx, "fade", "with", delay=dl + 160, dur=320, level="subtle")
        m.add(cnt, "zoom_fade", "with", delay=dl + 200, dur=450, scale_from=0.6, level="subtle")
        for j, (tile, els, bar) in enumerate(tiles):
            m.add(tile, "float_up", "with", delay=dl + 260 + j * 90, dur=480, offset=0.02, level="subtle")
            for e in els:
                m.add(e, "fade", "with", delay=dl + 360 + j * 90, dur=340, level="subtle")
            if bar:
                m.add(bar[0], "fade", "with", delay=dl + 360 + j * 90, dur=300)
    first = True
    for gi, (well, marks, wtx, cnt, tiles, state) in enumerate(made):
        for tile, els, bar in tiles:
            if bar and bar[1] is not None:
                m.add(bar[1], "wipe", m.step if first else "with", direction="left", delay=0 if first else t * 70, dur=650,
                      level="subtle")
                first = False
            if bar:
                m.add(bar[2], "fade", "with", delay=t * 70 + 250, dur=300)
            t += 1
    for gi, (well, marks, *_rest, state) in enumerate(made):
        if state == "off_track":
            living.halo(c, m, marks[0], color=c.s["risk"], pad=0.05, delay=500, period=3000)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== okrs
def _krs(spec: dict) -> list[dict]:
    out = []
    for k in spec.get("key_results") or []:
        if isinstance(k, str):
            k = {"title": k}
        if not isinstance(k, dict):
            continue
        title = str(k.get("title") or k.get("name") or k.get("text") or "").strip()
        if not title:
            continue
        out.append({"title": title, "progress": _pct(k.get("progress")), "value": str(k.get("value") or "").strip(),
                    "target": _pct(k.get("target"))})
    return out


def _objective(spec: dict) -> str:
    o = spec.get("objective")
    if isinstance(o, dict):
        o = o.get("title") or o.get("text") or o.get("name")
    return str(o or "").strip()


def _progress_ring(c, cx: float, cy: float, d: float, p: float | None, *, name: str, pt: float, number: int,
                   container=None):
    """A key result's progress as a Ring: a quiet track, the lit arc drawn clockwise from the top to the figure, the
    figure inside. Without a figure the Ring carries the key result's number instead."""
    col = c.s["text_muted"] if c.dark else c.s["text"]
    t = 0.1
    if p is None:
        ring = c.ring(cx, cy, d, name=name, thickness=t)[0]
        ring.container = container
        txt = c.text(cx - d * 0.36, cy - d * 0.3, d * 0.72, d * 0.6, str(number), name=f"{name} Number", size=pt + 4,
                     min_size=pt + 4, font_role="headline", align="ctr", anchor="ctr", number=True, max_lines=1,
                     fit=False, autofit=False, balance=False, container=ring.id)
        return ring, None, txt
    track = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, role="decor", overlap_ok=True,
                    adj={"adj": int(t * 100000)}, fill_raw=fx.ring_fill(col, 22 if c.dark else 12), line_raw=NOLINE)
    track.container = container
    arc = None
    if p > 0:
        end = 269.9 if p >= 100 else (270 + 3.6 * p) % 360
        arc = c.arc(cx, cy, d, 270, end, name=f"{name} Arc", color=_lit(c), thickness=t,
                    effects_raw=fx.effects(fx.glow(_lit(c), 4, 30)) if c.dark else None)
        arc.container = track.id
    # the figure spans the Ring's opening (0.8 of its diameter): Inter Bold, the Hub's supporting weight, sets wider than
    # the SemiBold it replaced in 2.1
    txt = c.text(cx - d * 0.39, cy - d * 0.2, d * 0.78, d * 0.4, _pct_text(p), name=f"{name} Figure", size=pt, min_size=10.5,
                 font_role="body_semibold", align="ctr", anchor="ctr", number=True, max_lines=1, fit=False, autofit=False,
                 balance=False, container=track.id)
    return track, arc, txt


# ------------------------------------------------------------------ okrs: tree
_KR_TIERS = ((22, 16), (21, 15.5), (20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13, 11.5),
             (12.5, 11), (12, 10.5))                                   # key-result title, value
_KR_START = {1: 0, 2: 0, 3: 1, 4: 2, 5: 3}
_OBJ_TIERS = (34, 32, 30, 28, 26, 24, 22, 20, 18)
KR_RING = {1: 1.04, 2: 1.04, 3: 0.86, 4: 0.66, 5: 0.56}
KR_PCT = {1: 18, 2: 18, 3: 15, 4: 12, 5: 10.5}
KR_LOW = {1: 1.8, 2: 1.8, 3: 1.24, 4: 0.94, 5: 0.76}                    # a card is at least this tall: two still fill
PLATE_W, LINK_W = 4.0, 1.2


def _obj_fit(objective: str, w: float, room: float, tiers=_OBJ_TIERS, lines: int = 6):
    """The largest objective size that sets in `lines` lines and `room` height on the plate, with its height."""
    for opt in tiers:
        if _n(objective, "headline", opt, w, 1.08) <= lines and _h(objective, "headline", opt, w, 1.08) <= room:
            return opt, _h(objective, "headline", opt, w, 1.08)
    opt = tiers[-1]
    return None, _h(objective, "headline", opt, w, 1.08)


def _tree_plan(objective: str, krs: list[dict]):
    """Card size, type sizes and the plate, or None. `tight` says the key results are past what the cards hold at
    their smallest type (the kind's own layout still draws them, as small as they go)."""
    n = len(krs)
    if not objective or not 1 <= n <= 5:
        return None
    gap = 0.24 if n <= 3 else (0.16 if n == 4 else 0.12)
    cx0 = L + PLATE_W + LINK_W
    cw = R - cx0
    d = KR_RING[n]
    iw = cw - 0.32 - d - 0.3 - 0.32
    plan = None
    vpad = 0.36 if n <= 3 else 0.28
    any_value = any(k["value"] for k in krs)
    for tpt, vpt in _KR_TIERS[_KR_START[n]:]:
        # a value sits under its title while that fits; short cards set it at the right end of the card instead
        for mode in ("stack", "side") if any_value else ("stack",):
            if mode == "stack":
                tw_, vw_ = iw, iw
            else:
                vw_ = min(2.2, max(_w1(k["value"], "body", vpt) for k in krs if k["value"]) + 0.06)
                tw_ = iw - vw_ - 0.3
            ok = True
            hs = []
            for k in krs:
                ok = ok and _n(k["title"], "body_semibold", tpt, tw_, 1.1) <= (3 if mode == "stack" else 2)
                h = _h(k["title"], "body_semibold", tpt, tw_, 1.1)
                if k["value"]:
                    ok = ok and _n(k["value"], "body", vpt, vw_, 1.15) <= 2
                    vh = _h(k["value"], "body", vpt, vw_, 1.15)
                    h = h + 0.07 + vh if mode == "stack" else max(h, vh)
                hs.append(max(h + vpad, d + 0.14))
            ch = max(max(hs), min(KR_LOW[n], (ROOM - gap * (n - 1)) / n))
            ok = ok and n * ch + gap * (n - 1) <= ROOM + 1e-6
            plan = {"n": n, "gap": gap, "cx0": cx0, "cw": cw, "d": d, "iw": iw, "tw": tw_, "vw": vw_, "mode": mode,
                    "tpt": tpt, "vpt": vpt, "ch": min(ch, (ROOM - gap * (n - 1)) / n), "tight": not ok}
            if ok:
                break
        if not plan["tight"]:
            break
    stack = n * plan["ch"] + gap * (n - 1)
    ow = PLATE_W - 0.76
    opt, oh = _obj_fit(objective, ow, ROOM - 1.2)
    plan["opt"] = opt or _OBJ_TIERS[-1]
    plan["tight"] = plan["tight"] or opt is None
    need = 0.42 + 0.26 + 0.16 + oh + 0.46
    plan["ph"] = min(ROOM, max(need, min(stack, 2.9)))
    plan["stack"] = stack
    plan["oh"] = oh
    return plan


@kind("okrs", group="narrative",
      purpose="One objective and the key results that measure it, each with how far it has come: the goal first, then "
              "the evidence of progress toward it.",
      use_when="An OKR review, a quarterly plan, a programme's success measures. One objective in a sentence and 2-5 key "
               "results, each a short title with, when known, progress (0-100) and a value such as '38 of 60 sites'. "
               "`variant: bars` sets the objective as a banner over upright progress bars with a target tick.",
      required=["headline", "objective", "key_results"], optional=["kicker", "source", "labels"],
      limits={"key_results": [2, 5], "objective_words": 18, "title_words": 10, "value_words": 6},
      motion="The objective's plate lands first; light runs out along each link to its key result, whose Ring then draws "
             "its arc to the figure (the arcs are the build: their own click in click mode). Light keeps running out "
             "along the links.",
      signature={"objective", "key_results"}, original="tree", aliases=("okr", "objectives", "key_results"))
def okrs(spec: dict, ctx: Ctx):
    """The objective on a lit plate at the left, with light running out to a card per key result, each card carrying
    a Ring whose arc is drawn to the key result's progress. For an OKR review that starts from the goal."""
    krs = clamp_items(_krs(spec), 2, 5, ctx, "okrs.key_results")
    objective = _objective(spec)
    rec = ctx.deck.add("okrs", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if not objective:
        ctx.warnings.append(f"slide {ctx.slide_no}: okrs needs an objective; the plate is left out")
        objective = " "
    p = _tree_plan(objective, krs)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: this objective or these key results are longer than the slide holds "
                            "(an objective of 18 words, key results of 10); they are set as small as they go - shorten them")
    prog = [k["progress"] is not None for k in krs]
    if any(prog) and not all(prog):
        ctx.warnings.append(f"slide {ctx.slide_no}: only some key results have progress; the others carry their number "
                            "- give each one progress, or none")
    n, gap, ch, d = p["n"], p["gap"], p["ch"], p["d"]
    stack = p["stack"]
    y0 = TOP + (ROOM - stack) * LIFT
    mid = y0 + stack / 2
    ph = p["ph"]
    py = max(TOP, min(FLOOR - ph, mid - ph / 2))
    plate = feature_panel(c, L, py, PLATE_W, ph, name="Objective Plate")
    on = {"container": plate.id}
    oh = p["oh"]
    block = 0.26 + 0.16 + oh
    by = py + (ph - block) / 2
    cap = _caps(c, L + 0.38, by, PLATE_W - 0.76, _label(spec, "objective"), name="Objective Label", color=WHITE, **on)
    obj = c.text(L + 0.38, by + 0.26 + 0.16, PLATE_W - 0.76, oh + 0.08, objective, name="Objective", size=p["opt"],
                 min_size=min(p["opt"], 18), font_role="headline", color=WHITE, line_spacing=1.08, max_lines=7,
                 balance=True, **on)
    root = (L + PLATE_W, py + ph / 2)
    made = []
    any_prog = any(prog)
    for i, k in enumerate(krs):
        y = y0 + i * (ch + gap)
        card = c.panel(p["cx0"], y, p["cw"], ch, name=f"Key Result {i + 1}")
        con = {"container": card.id}
        rcx, rcy = p["cx0"] + 0.32 + d / 2, y + ch / 2
        ring = _progress_ring(c, rcx, rcy, d, k["progress"] if any_prog else None, name=f"Key Result {i + 1} Ring",
                              pt=KR_PCT[n], number=i + 1, container=card.id)
        tx = p["cx0"] + 0.32 + d + 0.3
        th_ = _h(k["title"], "body_semibold", p["tpt"], p["tw"], 1.1)
        vh = _h(k["value"], "body", p["vpt"], p["vw"], 1.15) if k["value"] else 0.0
        side = p["mode"] == "side"
        blk = th_ + (0.07 + vh if vh else 0.0) if not side else th_
        ty = rcy - blk / 2
        slack = 1 if p["tight"] else 0
        texts = [c.text(tx, ty, p["tw"], th_ + 0.04, k["title"], name=f"Key Result {i + 1} Title", size=p["tpt"],
                        min_size=10.5, font_role="body_semibold", line_spacing=1.1, max_lines=(2 if side else 3) + slack,
                        balance=False, **con)]
        if k["value"]:
            vx, vy = (p["cx0"] + p["cw"] - 0.32 - p["vw"], rcy - vh / 2) if side else (tx, ty + th_ + 0.07)
            texts.append(c.text(vx, vy, p["vw"], vh + 0.04, k["value"], name=f"Key Result {i + 1} Value",
                                size=p["vpt"], min_size=10.5, color=c.s["text_secondary"], line_spacing=1.15,
                                align="r" if side else "l", max_lines=2 + slack, balance=False, **con))
        path = living.s_curve(root, (p["cx0"], rcy), "h")
        link = living.link(c, path, name=f"Key Result {i + 1} Link", width=1.4, lit=True)
        made.append((card, ring, texts, link, path))
    # ---- motion: the plate and the objective; each link then its card; the arcs as one beat; the light keeps running
    m.add(plate, "zoom_fade", "after", dur=600, scale_from=0.92, level="subtle")
    m.add(cap, "fade", "with", delay=200, dur=360)
    m.add(obj, "fade", "with", delay=260, dur=500, level="subtle")
    for i, (card, ring, texts, link, path) in enumerate(made):
        dl = i * 130
        m.add(link, "wipe", "after" if i == 0 else "with", direction="left", delay=dl, dur=420, level="subtle")
        m.add(card, "float_up", "with", delay=dl + 220, dur=480, offset=0.02, level="subtle")
        m.add(ring[0], "fade", "with", delay=dl + 300, dur=360)
        for j, t in enumerate(texts):
            m.add(t, "fade", "with", delay=dl + 320 + 60 * j, dur=360, level="subtle")
        if not any_prog:
            m.add(ring[2], "fade", "with", delay=dl + 360, dur=360)
    first = True
    for i, (card, ring, *_r) in enumerate(made):
        if ring[1] is not None:
            m.add(ring[1], "wheel", m.step if first else "with", delay=0 if first else i * 120, dur=1100, level="subtle")
            first = False
        if any_prog:
            m.add(ring[2], "fade", "with", delay=i * 120 + 300, dur=360)
    for i, (*_r, link, path) in enumerate(made):
        living.packets(c, m, path, name=f"Key Result {i + 1}", t0=0.35 + 0.13 * i, delay=300 + 240 * i)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ okrs: bars
_BAR_TIERS = ((20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13, 11.5), (12.5, 11), (12, 10.5))
BAR_NUM = {2: 48, 3: 44, 4: 36, 5: 28}
BAR_W = {2: 0.5, 3: 0.46, 4: 0.4, 5: 0.3}           # five up, the tube narrows so the words keep their width


def _bars_plan(spec: dict):
    """The banner, the columns, the bars and the type sizes, or None: every key result needs its progress, and values
    come on all of them or on none."""
    objective = _objective(spec)
    krs = _krs(spec)
    n = len(krs)
    if not objective or not 2 <= n <= 5 or n != len(spec.get("key_results") or []):
        return None
    if any(k["progress"] is None for k in krs):
        return None
    vals = [bool(k["value"]) for k in krs]
    if any(vals) and not all(vals):
        return None
    ow = CW - 0.8
    # the banner keeps the objective on one line while it still reads large, else on two
    sizes = [(o, 1) for o in (28, 26, 24)] + [(o, 2) for o in (28, 26, 24, 22, 20)]
    opt = next((o for o, ln in sizes if _n(objective, "headline", o, ow, 1.08) <= ln), None)
    if opt is None:
        return None
    oh = _h(objective, "headline", opt, ow, 1.08)
    bh = 0.24 + 0.26 + 0.08 + oh + 0.28
    gap = 0.26 if n <= 3 else 0.2
    colw = (CW - (n - 1) * gap) / n
    gw = BAR_W[n]
    top = TOP + bh + 0.36                       # the legend for the target tick sits in this gap
    ch = FLOOR - top
    pad = 0.22 if n == 5 else 0.28              # the card's edge to the tube
    tx = pad + gw + (0.2 if n == 5 else 0.26)
    iw = colw - tx - (0.18 if n == 5 else 0.22)
    npt = BAR_NUM[n]
    if _w1("100%", "headline", npt) > iw:
        return None
    nh = _lh(1, "headline", npt, 0.95)
    first = None
    for tpt, vpt in _BAR_TIERS:
        if any(_n(k["title"], "body_semibold", tpt, iw, 1.1) > 4 for k in krs):
            continue
        if any(k["value"] and _n(k["value"], "body", vpt, iw, 1.15) > 2 for k in krs):
            continue
        need = 0.26 + nh + 0.12 + max(_h(k["title"], "body_semibold", tpt, iw, 1.1)
                                       + ((0.07 + _h(k["value"], "body", vpt, iw, 1.15)) if k["value"] else 0.0) for k in krs) + 0.26
        if need <= ch:
            plan = {"objective": objective, "krs": krs, "n": n, "opt": opt, "oh": oh, "bh": bh, "gap": gap, "colw": colw,
                    "gw": gw, "top": top, "ch": ch, "tx": tx, "iw": iw, "npt": npt, "nh": nh, "tpt": tpt, "vpt": vpt,
                    "pad": pad}
            # in narrow columns, the largest size (down to 14pt) at which no title takes more than two lines, so the
            # titles do not stand a word to a line; else the largest that fits
            if all(_n(k["title"], "body_semibold", tpt, iw, 1.1) <= 2 for k in krs) or tpt < 14:
                return first if tpt < 14 and first else plan
            first = first or plan
    return first


@form("okrs", "bars", original="tree", fits=lambda s: _bars_plan(s) is not None)
def okrs_bars(spec: dict, ctx: Ctx):
    """The objective as a lit banner across the top, the key results under it as upright bars filled to their
    progress, a tick on each at its target. For a quarterly review where the gap to target is the point."""
    p = _bars_plan(spec)
    if p is None:
        return hand_back("okrs", spec, ctx, "okrs 'bars' needs an objective of up to two lines and 2-5 key results that "
                         "all carry progress (and values on all or none); drawn as a tree")
    rec = ctx.deck.add("okrs", "Title Only")
    rec.meta["variant"] = "bars"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    krs = p["krs"]
    banner = feature_panel(c, L, TOP, CW, p["bh"], name="Objective Banner")
    on = {"container": banner.id}
    cap = _caps(c, L + 0.4, TOP + 0.24, 3.0, _label(spec, "objective"), name="Objective Label", color=WHITE, h=0.26, **on)
    obj = c.text(L + 0.4, TOP + 0.24 + 0.26 + 0.08, CW - 0.8, p["oh"] + 0.08, p["objective"], name="Objective", size=p["opt"],
                 min_size=p["opt"], font_role="headline", color=WHITE, line_spacing=1.08, max_lines=2, balance=True, **on)
    # the legend for the tick, right-aligned in the gap under the banner
    lw = _caps_w(_label(spec, "target"), 10.5, 1.4)
    ly = TOP + p["bh"] + 0.06
    leg_t = _caps(c, R - lw, ly, lw, _label(spec, "target"), name="Target Legend", color=_caption(c), h=0.24)
    leg_m = c.shape("roundRect", R - lw - 0.12 - 0.3, ly + 0.12 - 0.025, 0.3, 0.05, name="Target Legend Tick", role="diagram",
                    fill=c.s["text"], adj={"adj": 50000}, overlap_ok=True)
    made = []
    for i, k in enumerate(krs):
        x = L + i * (p["colw"] + p["gap"])
        card = c.panel(x, p["top"], p["colw"], p["ch"], name=f"Key Result {i + 1}")
        con = {"container": card.id}
        gx, gy, gh = x + p["pad"], p["top"] + 0.26, p["ch"] - 0.52
        track = _groove(c, gx, gy, p["gw"], gh, name=f"Key Result {i + 1} Track", **con)
        pr = k["progress"]
        fill = None
        fh = max(p["gw"], gh * pr / 100) if pr > 0 else 0.0
        if pr > 0:
            fill = _fillbar(c, gx, gy + gh - fh, p["gw"], fh, name=f"Key Result {i + 1} Progress", container=track.id,
                            vertical=True)
        tg = k["target"] if k["target"] is not None else 100.0
        ty_ = gy + gh * (1 - tg / 100)
        tick = c.shape("roundRect", gx - 0.1, ty_ - 0.025, p["gw"] + 0.2, 0.05, name=f"Key Result {i + 1} Target",
                       role="diagram", fill=c.s["text"], adj={"adj": 50000}, overlap_ok=True)
        tick.container = track.id
        tx = x + p["tx"]
        num = c.text(tx, gy - 0.04, p["iw"], p["nh"] + 0.06, _pct_text(pr), name=f"Key Result {i + 1} Figure", size=p["npt"],
                     min_size=p["npt"], font_role="headline", color=c.accent_text, number=True, line_spacing=0.95,
                     max_lines=1, fit=False, autofit=False, balance=False, **con)
        yy = gy + p["nh"] + 0.12
        th_ = _h(k["title"], "body_semibold", p["tpt"], p["iw"], 1.1)
        texts = [c.text(tx, yy, p["iw"], th_ + 0.04, k["title"], name=f"Key Result {i + 1} Title", size=p["tpt"],
                        min_size=10.5, font_role="body_semibold", line_spacing=1.1, max_lines=4, balance=False, **con)]
        if k["value"]:
            vh = _h(k["value"], "body", p["vpt"], p["iw"], 1.15)
            texts.append(c.text(tx, yy + th_ + 0.07, p["iw"], vh + 0.04, k["value"], name=f"Key Result {i + 1} Value",
                                size=p["vpt"], min_size=10.5, color=c.s["text_secondary"], line_spacing=1.15, max_lines=2,
                                balance=False, **con))
        rise = living.Path.line((gx + p["gw"] / 2, gy + gh - 0.06), (gx + p["gw"] / 2, gy + gh - fh + 0.06)) \
            if fh > 0.5 else None
        made.append((card, track, fill, tick, num, texts, rise))
    # ---- motion: the banner, the columns left to right, then the bars rise as one beat; light keeps climbing them
    m.add(banner, "wipe", "after", direction="left", dur=600, level="subtle")
    m.add(cap, "fade", "with", delay=250, dur=360)
    m.add(obj, "fade", "with", delay=300, dur=500, level="subtle")
    for i, (card, track, fill, tick, num, texts, rise) in enumerate(made):
        dl = i * 110
        m.add(card, "float_up", "after" if i == 0 else "with", delay=dl, dur=480, offset=0.02, level="subtle")
        m.add(track, "fade", "with", delay=dl + 160, dur=320)
        m.add(tick, "fade", "with", delay=dl + 220, dur=320)
        for j, t in enumerate(texts):
            m.add(t, "fade", "with", delay=dl + 240 + 60 * j, dur=360, level="subtle")
    m.add(leg_m, "fade", "with", delay=300, dur=320)
    m.add(leg_t, "fade", "with", delay=300, dur=320)
    first = True
    for i, (card, track, fill, tick, num, texts, rise) in enumerate(made):
        if fill is not None:
            m.add(fill, "wipe", m.step if first else "with", direction="bottom", delay=0 if first else i * 110, dur=800,
                  level="subtle")
            first = False
        m.add(num, "fade", "with", delay=i * 110 + 350, dur=360, level="subtle")
    for i, (*_r, rise) in enumerate(made):
        if rise is not None:
            living.packets(c, m, rise, name=f"Key Result {i + 1} Rise", t0=0.6, delay=500 + 300 * i, size=p["gw"] * 0.34,
                           speed=1.2)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== waves
_WAVE_STATES = {"done": "done", "complete": "done", "completed": "done", "finished": "done", "past": "done", "live": "done",
                "now": "now", "current": "now", "in progress": "now", "active": "now", "underway": "now",
                "next": "next", "planned": "next", "future": "next", "upcoming": "next", "later": "next"}
_COUNT = re.compile(r"^\s*(\d[\d,]*(?:\.\d+)?)\s*(.*)$")


def _wave_state(v) -> str | None:
    t = " ".join(str(v or "").strip().lower().replace("-", " ").replace("_", " ").split())
    return _WAVE_STATES.get(t)


def _waves(spec: dict) -> list[dict]:
    unit = str(spec.get("unit") or "").strip()
    out = []
    for w in spec.get("waves") or []:
        if isinstance(w, str):
            w = {"name": w}
        if not isinstance(w, dict):
            continue
        name = str(w.get("name") or w.get("title") or "").strip()
        if not name:
            continue
        items = w.get("items") or []
        if isinstance(items, str):
            items = [items]
        items = [str(x).strip() for x in items if str(x).strip()]
        raw = w.get("count")
        big = small = ""
        if raw not in (None, "") and not isinstance(raw, bool):
            if isinstance(raw, (int, float)):
                big, small = _fmt(float(raw)), unit
            else:
                mt = _COUNT.match(str(raw))
                big, small = (mt.group(1), mt.group(2).strip() or unit) if mt else ("", str(raw).strip())
        out.append({"name": name, "when": str(w.get("when") or w.get("date") or "").strip(), "big": big, "small": small,
                    "num": _num(raw) if big else None, "items": items,
                    "state": _wave_state(w.get("state") or w.get("status"))})
    return out


def _items_text(items: list[str]) -> str:
    return ", ".join(items)


def _wave_band(c, x: float, y: float, w: float, h: float, state: str | None, *, name: str):
    """A wave's band, its state told by its surface: finished work solid and quiet, the wave under way lit, the waves
    to come drawn as an outline only. Returns the band and the colours for its words."""
    adj = {"adj": int(min(50000, c.radius() / max(0.01, min(w, h)) * 100000))}
    if state == "now":
        band = feature_panel(c, x, y, w, h, name=name)
        return band, WHITE, WHITE
    if state == "done":
        col = c.s["text_muted"] if c.dark else c.s["text_secondary"]
        band = c.shape("roundRect", x, y, w, h, name=name, role="panel", fill=col, adj=adj)
        ink = c.ink(col)
        return band, ink, ink
    if state == "next":
        col = c.s["text_muted"] if c.dark else c.s["text_secondary"]
        line = (f'<a:ln w="15875"><a:solidFill>{fx.tint(col, alpha=80)}</a:solidFill><a:prstDash val="dash"/></a:ln>')
        band = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj=adj,
                       fill_raw=fx.linear([(col, 0, 7 if c.dark else 4), (col, 100, 3 if c.dark else 2)], 0), line_raw=line)
        band.fill = c.bg_hex
        return band, c.s["text"], c.s["text"]
    band = c.panel(x, y, w, h, name=name)
    return band, c.s["text"], c.s["text_secondary"]


# ------------------------------------------------------------------ waves: bands
BAND_W = {2: 0.6, 3: 0.5, 4: 0.44, 5: 0.4, 6: 0.37}            # a band's share of the width: each starts before the last ends
BAND_H = {2: 1.7, 3: 1.24, 4: 0.92, 5: 0.74, 6: 0.6}
BAND_GAP = {2: 0.2, 3: 0.16, 4: 0.12, 5: 0.1, 6: 0.09}
_BAND_TIERS = ((28, 52, 18), (26, 48, 17), (24, 44, 16), (22, 40, 15.5), (20, 36, 15), (18, 32, 14.5), (17, 30, 14), (16, 28, 13.5), (15, 26, 13),
               (14, 24, 12.5), (13, 22, 12), (12, 20, 11), (11.5, 18, 10.5))   # name, count, items


def _bands_plan(spec: dict, ws: list[dict]):
    """Rows, band widths, the side each wave's items stand on and the type sizes. `tight` says the content is past
    what the bands hold at their smallest type."""
    n = len(ws)
    if not 2 <= n <= 6:
        return None
    gap = BAND_GAP[n]
    rh = min(BAND_H[n], (ROOM - (n - 1) * gap) / n)
    any_items = any(w["items"] for w in ws)
    cap_h = 0.24 if rh >= 0.8 else 0.2
    vpad = 0.22 if rh >= 0.8 else 0.12
    plan = None
    for name_pt, cnt_pt, ipt in _BAND_TIERS:
        bw = CW * BAND_W[n]
        step = (CW - bw) / (n - 1)
        sides = []
        for i in range(n):
            x = L + i * step
            right, left = R - (x + bw), x - L
            sides.append(("r", right) if right >= left else ("l", left))
        if any_items:
            # every wave's items to the right of its band: the stair stops short of the right edge by the widest list
            # (up to 3.2in), so the items do not jump to the left side half way down; else the side with more room
            iw_r = min(3.2, max(_w1(_items_text(w["items"]), "body", ipt) for w in ws if w["items"]) + 0.06)
            bw_r = min(bw, CW - iw_r - 0.34 - 0.4 * (n - 1))
            step_r = (CW - iw_r - 0.34 - bw_r) / (n - 1)
            if bw_r >= 2.6 and step_r >= 0.4:
                bw, step = bw_r, step_r
                sides = [("r", R - (L + i * step + bw)) for i in range(n)]
        cnt_h = _lh(1, "headline", cnt_pt, 0.95)
        if cnt_h > rh - 0.12:
            continue
        unit_pt = max(11, min(16, cnt_pt * 0.34))
        uw = max([_w1(w["small"], "body_semibold", unit_pt) for w in ws if w["small"]] or [0.0])
        bigw = max([_w1(w["big"], "headline", cnt_pt) for w in ws if w["big"]] or [0.0])
        cw_ = bigw + (uw + 0.1 if uw and bigw else uw) + 0.08
        tw = bw - 0.32 - 0.26 - (cw_ + 0.24 if cw_ > 0.1 else 0.0)
        lines = 2 if rh >= cap_h + _lh(2, "body_semibold", name_pt, 1.05) + vpad else 1
        ok = tw > 0.8 and all(_n(w["name"], "body_semibold", name_pt, tw, 1.05) <= lines for w in ws)
        has_cap = any(w["when"] or w["state"] for w in ws)
        need = max((cap_h if has_cap else 0.0) + _h(w["name"], "body_semibold", name_pt, max(tw, 0.5), 1.05) for w in ws) + vpad
        ok = ok and need <= rh
        if any_items:
            for (_sd, free), w in zip(sides, ws):
                if w["items"]:
                    iw = min(4.6, free - 0.34)
                    ok = ok and iw > 1.2 and _n(_items_text(w["items"]), "body", ipt, iw, 1.15) <= (3 if rh >= 0.9 else 2) \
                        and _h(_items_text(w["items"]), "body", ipt, iw, 1.15) <= rh + 0.1
        plan = {"n": n, "gap": gap, "rh": rh, "bw": bw, "step": step, "sides": sides, "name_pt": name_pt, "cnt_pt": cnt_pt,
                "unit_pt": unit_pt, "uw": uw, "bigw": bigw, "ipt": ipt, "cw": cw_, "tw": max(tw, 0.5), "lines": lines, "cnt_h": cnt_h,
                "has_cap": has_cap, "cap_h": cap_h, "tight": not ok}
        if ok:
            break
    return plan


def _wave_cap(spec: dict, w: dict) -> str:
    word = {"done": _label(spec, "wave_done"), "now": _label(spec, "now"), "next": _label(spec, "next")}.get(w["state"] or "", "")
    return "   ".join(t for t in (word, w["when"]) if t)


@kind("waves", group="narrative",
      purpose="A rollout told as waves: which sites or teams went in each wave, when, how many, and which waves are "
              "finished, under way and still to come.",
      use_when="A migration or deployment plan in waves, a phased cutover, a rollout readout. 2-6 waves, each with a name "
               "and, when known, a date (`when`), a count (24 or '24 sites'), a short list of `items` and a `state` "
               "(done, now, next). `variant: stairs` stacks the counts into a running total.",
      required=["headline", "waves"], optional=["kicker", "source", "unit", "labels"],
      limits={"waves": [2, 6], "name_words": 4, "items": 4, "item_words": 3},
      motion="The bands sweep in from the left one after another, as the waves themselves did (the sweep is the build: "
             "its own click in click mode); each wave's items follow it. The wave under way keeps breathing.",
      signature={"waves"}, original="bands", aliases=("migration_waves", "wave_plan", "phased_rollout"))
def waves(spec: dict, ctx: Ctx):
    """A band per wave on its own row, each starting before the last one ends, so the rollout reads left to right as
    it ran: finished waves solid, the current one lit, the next ones in outline, each with its count and date. For a
    migration plan told in waves."""
    ws = clamp_items(_waves(spec), 2, 6, ctx, "waves.waves")
    rec = ctx.deck.add("waves", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _bands_plan(spec, ws)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these waves are longer than the bands hold (names of 4 words, up to "
                            "4 items of 3 words); they are set as small as they go - shorten them")
    for k, w in enumerate(spec.get("waves") or []):
        if isinstance(w, dict) and (w.get("state") or w.get("status")) and _wave_state(w.get("state") or w.get("status")) is None:
            ctx.warnings.append(f"slide {ctx.slide_no}: wave {k + 1} has state '{w.get('state')}'; drawn without one "
                                "(use done, now or next)")
    n, rh, gap, bw, step = p["n"], p["rh"], p["gap"], p["bw"], p["step"]
    total = n * rh + (n - 1) * gap
    y0 = TOP + (ROOM - total) * LIFT
    slack = 1 if p["tight"] else 0
    made = []
    for i, w in enumerate(ws):
        x, y = L + i * step, y0 + i * (rh + gap)
        band, ink, ink2 = _wave_band(c, x, y, bw, rh, w["state"], name=f"Wave {i + 1}")
        on = {"container": band.id}
        cap_t = _wave_cap(spec, w)
        nh = _h(w["name"], "body_semibold", p["name_pt"], p["tw"], 1.05)
        ch_ = p["cap_h"] if cap_t else 0.0
        blk = ch_ + nh
        by = y + (rh - blk) / 2
        els = []
        if cap_t:
            els.append(_caps(c, x + 0.32, by, p["tw"], cap_t, name=f"Wave {i + 1} When", color=ink2, h=ch_ - 0.02, **on))
        els.append(c.text(x + 0.32, by + ch_, p["tw"], nh + 0.04, w["name"], name=f"Wave {i + 1} Name",
                          size=p["name_pt"], min_size=10.5, font_role="body_semibold", color=ink, line_spacing=1.05,
                          max_lines=p["lines"] + slack, balance=False, **on))
        cnt = None
        if w["big"] or w["small"]:
            # the count at the band's right end, its unit beside it on the same baseline (both in the band's ink:
            # on the solid and the lit bands a gradient numeral would sink into the fill)
            right = x + bw - 0.26
            uh = _lh(1, "body_semibold", p["unit_pt"])
            cnt = []
            uw_ = _w1(w["small"], "body_semibold", p["unit_pt"]) + 0.04 if w["small"] else 0.0
            if w["big"]:
                ny_ = y + (rh - p["cnt_h"]) / 2
                bx_ = right - (uw_ + 0.08 if uw_ else 0.0)
                cnt.append(c.text(bx_ - p["bigw"] - 0.06, ny_ - 0.02, p["bigw"] + 0.06, p["cnt_h"] + 0.04, w["big"],
                                  name=f"Wave {i + 1} Count",
                                  size=p["cnt_pt"], min_size=p["cnt_pt"], font_role="headline", color=ink, align="r",
                                  line_spacing=0.95, max_lines=1, fit=False, autofit=False, balance=False, **on))
                uy_ = ny_ + p["cnt_h"] * 0.78 - uh
            else:
                uy_ = y + (rh - uh) / 2
            if w["small"]:
                cnt.append(c.text(right - uw_, uy_, uw_, uh + 0.02, w["small"], name=f"Wave {i + 1} Unit",
                                  size=p["unit_pt"], min_size=10.5, font_role="body_semibold", color=ink2, max_lines=1,
                                  fit=False, autofit=False, balance=False, **on))
        side = None
        if w["items"]:
            sd, free = p["sides"][i]
            iw = min(4.6, free - 0.34)
            t = _items_text(w["items"])
            ih = _h(t, "body", p["ipt"], iw, 1.15)
            ix = x + bw + 0.34 if sd == "r" else x - 0.34 - iw
            side = c.text(ix, y + (rh - ih) / 2, iw, ih + 0.04, t, name=f"Wave {i + 1} Items", size=p["ipt"], min_size=10.5,
                          color=c.s["text_secondary"], align="l" if sd == "r" else "r", line_spacing=1.15,
                          max_lines=3 + slack, balance=False)
        made.append((band, els, cnt, side, w["state"]))
    if any(w["state"] is None for w in ws) and any(w["state"] for w in ws):
        ctx.warnings.append(f"slide {ctx.slide_no}: only some waves have a state; give each one done, now or next, or none")
    # ---- motion: the bands sweep in from the left in order, their words and items after them; the current one breathes
    first = True
    for i, (band, els, cnt, side, state) in enumerate(made):
        dl = i * 180
        m.add(band, "wipe", m.step if first else "with", direction="left", delay=0 if first else dl, dur=600,
              level="subtle")
        first = False
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 300 + 60 * j, dur=360, level="subtle")
        for e in cnt or []:
            m.add(e, "fade", "with", delay=dl + 380, dur=360, level="subtle")
        m.add(side, "fade", "with", delay=dl + 460, dur=400)
    for i, (band, *_r, state) in enumerate(made):
        if state == "now":
            living.halo(c, m, band, prst="roundRect", adj={"adj": int(min(50000, c.radius() / min(bw, rh) * 100000))},
                        pad=0.06, delay=900 + i * 180, period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ waves: stairs
_STAIR_TIERS = ((18, 15), (17, 14.5), (16, 14), (15, 13), (14, 12.5), (13, 12), (12.5, 11.5), (12, 11), (11.5, 10.5))
STAIR_NUM = {2: 48, 3: 44, 4: 40, 5: 34, 6: 30}


def _stairs_plan(spec: dict):
    """Columns, the floor, the step heights and the type sizes, or None: every wave needs a count that is a number,
    and dates and items come on all waves or on none."""
    ws = _waves(spec)
    n = len(ws)
    if not 2 <= n <= 6 or n != len(spec.get("waves") or []):
        return None
    if any(w["num"] is None or w["num"] < 0 for w in ws):
        return None
    for key in ("when", "items"):
        have = [bool(w[key]) for w in ws]
        if any(have) and not all(have):
            return None
    total = sum(w["num"] for w in ws)
    if total <= 0:
        return None
    colw = CW / n
    lw = colw - 0.24
    npt = STAIR_NUM[n]
    if _w1(_fmt(total), "headline", npt) > colw - 0.24:
        return None
    nh = _lh(1, "headline", npt, 0.95)
    for tpt, ipt in _STAIR_TIERS:
        if any(_n(w["name"], "body_semibold", tpt, lw, 1.1) > 2 for w in ws):
            continue
        if any(w["items"] and _n(_items_text(w["items"]), "body", ipt, lw, 1.15) > 3 for w in ws):
            continue
        if any(_w1("+" + w["big"] + (" " + w["small"] if w["small"] else ""), "body_semibold", ipt + 1) > lw for w in ws):
            continue
        lab = max(_h(w["name"], "body_semibold", tpt, lw, 1.1) + (0.3 if w["when"] else 0.0)
                  + ((0.06 + _h(_items_text(w["items"]), "body", ipt, lw, 1.15)) if w["items"] else 0.0) for w in ws)
        floor = FLOOR - lab - 0.2
        hmax = floor - (TOP + 0.3 + nh + 0.12)
        if hmax < 1.6:
            continue
        cums, run = [], 0.0
        for w in ws:
            run += w["num"]
            cums.append(run)
        hs = [max(0.14, hmax * v / total) for v in cums]
        return {"ws": ws, "n": n, "colw": colw, "lw": lw, "npt": npt, "nh": nh, "tpt": tpt, "ipt": ipt, "lab": lab,
                "floor": floor, "hmax": hmax, "hs": hs, "cums": cums}
    return None


@form("waves", "stairs", original="bands", fits=lambda s: _stairs_plan(s) is not None)
def waves_stairs(spec: dict, ctx: Ctx):
    """A cumulative staircase: each wave a step whose height is the running total, the total written on its tread
    and what the wave added marked on its riser. For a rollout readout where the question is how far along we are."""
    p = _stairs_plan(spec)
    if p is None:
        return hand_back("waves", spec, ctx, "waves 'stairs' needs 2-6 waves that all carry a count that is a number "
                         "(and dates and items on all or none); drawn as bands")
    rec = ctx.deck.add("waves", "Title Only")
    rec.meta["variant"] = "stairs"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    ws, n, colw, floor = p["ws"], p["n"], p["colw"], p["floor"]
    cut = 0.06
    lit = _lit(c)
    made = []
    prev_h = 0.0
    tops = []
    for i, w in enumerate(ws):
        x = L + i * colw
        h = p["hs"][i]
        top = floor - h
        tops.append(top)
        bx, bww = x + cut / 2, colw - cut
        base = None
        if prev_h > 0.02:
            col = c.s["text_muted"] if c.dark else c.s["text"]
            base = c.shape("rect", bx, floor - prev_h, bww, prev_h, name=f"Wave {i + 1} Carried", role="diagram",
                           overlap_ok=True, fill_raw=fx.linear([(col, 0, 16 if c.dark else 8), (col, 100, 8 if c.dark else 4)], 90),
                           line_raw=NOLINE)
        add_h = h - prev_h
        state = w["state"]
        if state == "next":
            col = c.s["text_muted"] if c.dark else c.s["text_secondary"]
            step = c.shape("rect", bx, top, bww, add_h, name=f"Wave {i + 1} Step", role="diagram", overlap_ok=True,
                           fill_raw=fx.linear([(col, 0, 10 if c.dark else 6), (col, 100, 4)], 90),
                           line_raw=f'<a:ln w="12700"><a:solidFill>{fx.tint(col, alpha=80)}</a:solidFill><a:prstDash val="dash"/></a:ln>')
        else:
            stops = [(lit, 0, None), (c.s["brand"], 100, 80 if state == "now" else 60)] if c.dark else \
                [(c.s["brand"], 0, None), (c.s["brand"], 100, 72 if state == "now" else 55)]
            step = c.shape("rect", bx, top, bww, add_h, name=f"Wave {i + 1} Step", role="diagram", overlap_ok=True,
                           fill_raw=fx.linear(stops, 90), line_raw=NOLINE,
                           effects_raw=fx.effects(fx.glow(lit, 5, 30)) if (c.dark and state == "now") else "")
        # the running total on the tread, what the wave added written over it
        tot = c.text(x + 0.12, top - 0.1 - p["nh"], colw - 0.24, p["nh"] + 0.04, _fmt(p["cums"][i]), name=f"Wave {i + 1} Total",
                     size=p["npt"], min_size=p["npt"], font_role="headline",
                     color=c.accent_text if state == "now" else c.s["text"], number=True, line_spacing=0.95, max_lines=1,
                     fit=False, autofit=False, balance=False)
        inc_t = "+" + w["big"] + (f" {w['small']}" if w["small"] else "")
        inc = c.text(x + 0.12, tot.y - 0.3, colw - 0.24, 0.26, inc_t, name=f"Wave {i + 1} Added", size=p["ipt"] + 1,
                     min_size=10.5, font_role="body_semibold", color=c.s["text_secondary"] if state == "next" else c.accent_text,
                     max_lines=1, fit=False, autofit=False, balance=False)
        # the labels under the floor
        yy = floor + 0.2
        labels = []
        nh_ = _h(w["name"], "body_semibold", p["tpt"], p["lw"], 1.1)
        labels.append(c.text(x + 0.12, yy, p["lw"], nh_ + 0.04, w["name"], name=f"Wave {i + 1} Name", size=p["tpt"],
                             min_size=10.5, font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False))
        yy += nh_
        if w["when"]:
            labels.append(_caps(c, x + 0.12, yy + 0.04, p["lw"], w["when"], name=f"Wave {i + 1} When", color=c.s["text_secondary"],
                                h=0.22))
            yy += 0.3
        if w["items"]:
            t = _items_text(w["items"])
            ih = _h(t, "body", p["ipt"], p["lw"], 1.15)
            labels.append(c.text(x + 0.12, yy + 0.06, p["lw"], ih + 0.04, t, name=f"Wave {i + 1} Items", size=p["ipt"],
                                 min_size=10.5, color=c.s["text_secondary"], line_spacing=1.15, max_lines=3, balance=False))
        made.append((base, step, tot, inc, labels, state))
        prev_h = h
    floor_rule = _hairline(c, L, floor + 0.04, CW, name="Floor", alpha=80)
    # the lit profile of the stairs, with light climbing it
    pts = [(L + cut / 2, floor)]
    for i in range(n):
        x0, x1 = L + i * colw + cut / 2, L + (i + 1) * colw - cut / 2
        pts += [(x0, tops[i]), (x1, tops[i])]
    path = living.fillet(pts, 0.06)
    prof = living.link(c, path, name="Profile", width=1.6, lit=True)
    avoid = [(e.x, e.y, e.x + e.w, e.y + e.h) for _b, _s, tot, inc, *_r in made for e in (tot, inc) if e is not None]
    # ---- motion: the labels, then the steps rise in order with their totals (the build); the light keeps climbing
    m.add(floor_rule, "wipe", "after", direction="left", dur=500)
    for i, (base, step, tot, inc, labels, state) in enumerate(made):
        for j, e in enumerate(labels):
            m.add(e, "fade", "with", delay=150 + i * 90 + 50 * j, dur=360)
    first = True
    for i, (base, step, tot, inc, labels, state) in enumerate(made):
        dl = i * 260
        m.add(base, "fade", m.step if first else "with", delay=0 if first else dl, dur=300)
        m.add(step, "wipe", "with", direction="bottom", delay=dl, dur=520, level="subtle")
        first = False
        m.add(tot, "fade", "with", delay=dl + 300, dur=360, level="subtle")
        m.add(inc, "fade", "with", delay=dl + 360, dur=360)
    m.add(prof, "wipe", "with", direction="left", delay=n * 260, dur=700, level="subtle")
    living.packets(c, m, path, name="Profile", tail=2, avoid=avoid, delay=n * 260 + 700)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== countdown
def _marks(spec: dict) -> list[dict]:
    out = []
    for k in spec.get("marks") or []:
        if isinstance(k, str):
            k = {"label": k}
        if not isinstance(k, dict):
            continue
        label = str(k.get("label") or k.get("title") or k.get("text") or k.get("name") or "").strip()
        when = str(k.get("when") or k.get("date") or "").strip()
        if not label:
            continue
        done = k.get("done") is True or _wave_state(k.get("state") or k.get("status")) == "done"
        out.append({"label": label, "when": when, "done": done, "in_days": _num(k.get("in_days"))})
    return out


def _clock(spec: dict):
    """The days left and the days in all (None when not given, or when fewer than the days left)."""
    days = _num(spec.get("days"))
    of = _num(spec.get("of"))
    if days is not None:
        days = max(0.0, days)
    if of is not None and (days is None or of <= 0 or of < days):
        of = None
    return days, of


def _days_word(spec: dict, days: float) -> str:
    return _label(spec, "day") if abs(days - 1) < 1e-9 else _label(spec, "days")


def _deadline(spec: dict) -> str:
    return str(spec.get("deadline") or "").strip()


def _mark_dot(c, cx: float, cy: float, d: float, done: bool, *, name: str, container=None):
    """A dated thing on the way: a filled disc once it has happened, an open Ring while it is still to come."""
    lit = _lit(c)
    if done:
        el = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=lit, overlap_ok=True)
    else:
        el = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=lit, adj={"adj": 16000},
                     overlap_ok=True)
    el.container = container
    return el


# ------------------------------------------------------------------ countdown: dial
DIAL = 4.0
_MARK_TIERS = ((18, 17), (17, 16), (16, 15), (15, 14), (14, 13), (13, 12.5), (12.5, 12), (12, 11.5), (11, 10.5))
_DEADLINE_PT = (48, 44, 40, 36, 32, 28, 24)


def _dial_plan(spec: dict, deadline: str, marks: list[dict], days: float, of: float | None):
    """The numeral size, the right-hand column (deadline, days gone, marks) and its type sizes. `tight` says the
    column is past what the slide holds at its smallest type."""
    d = DIAL
    s = _fmt(days)
    npt = next((pt for pt in range(156, 47, -4) if _w1(s, "headline", pt) <= d * 0.6), 48)
    nh = _lh(1, "headline", npt, 0.9)
    rx = L + d + 0.85
    rw = R - rx
    gone = 0.14 + _lh(1, "body", 17) if of is not None else 0.0
    pad = 0.26 if len(marks) <= 3 else 0.2
    combos = [(dp, t) for dp in _DEADLINE_PT for t in _MARK_TIERS[:5]] + \
             [(_DEADLINE_PT[-1], t) for t in _MARK_TIERS[5:]]
    plan = None
    for dpt, (wpt, lpt) in combos:
        if _n(deadline, "headline", dpt, rw, 1.05) > 2 and dpt != _DEADLINE_PT[-1]:
            continue
        dh = _h(deadline, "headline", dpt, rw, 1.05)
        head = 0.26 + 0.08 + dh + gone
        ww = min(2.0, max([_w1(k["when"], "body_semibold", wpt) for k in marks if k["when"]] or [0.0]) + 0.08)
        lx = 0.46 + (ww + 0.22 if ww > 0.1 else 0.0)
        lw = rw - lx
        ok = all(_n(k["label"], "body", lpt, lw, 1.15) <= 2 for k in marks) and \
            all(_n(k["when"], "body_semibold", wpt, ww, 1.1) <= 1 for k in marks if k["when"])
        rows = [max(_h(k["label"], "body", lpt, lw, 1.15), _lh(1, "body_semibold", wpt)) + pad for k in marks]
        total = head + ((0.4 + sum(rows)) if marks else 0.0)
        ok = ok and total <= ROOM
        plan = {"npt": npt, "nh": nh, "num": s, "rx": rx, "rw": rw, "dpt": dpt, "dh": dh, "wpt": wpt, "lpt": lpt, "ww": ww,
                "lx": lx, "lw": lw, "rows": rows, "total": total, "head": head, "tight": not ok}
        if ok:
            break
    return plan


@kind("countdown", group="hero",
      purpose="How long is left before a date that matters: the days to go as one large number, the time already used, "
              "and the few dated things on the way.",
      use_when="A deadline the room must feel: an end of support, a contract renewal, a cutover weekend, a go-live. "
               "Give the deadline, the days left and, when known, `of` (the days in the whole period) and 2-5 `marks` "
               "(a label with its `when`, `done: true` once passed). `variant: strip` lays the days out as ticks to the "
               "deadline and places each mark by its date: a day and month in `when` (with the date in `deadline`) "
               "or `in_days` (days from today, negative once passed).",
      required=["headline", "deadline", "days"], optional=["kicker", "source", "of", "marks", "labels"],
      limits={"days": [0, 9999], "marks": [2, 5], "label_words": 8, "deadline_words": 6},
      motion="The Ring's arc draws round to the time already used while the number lands inside it (the build); the "
             "deadline and its marks follow. The tip of the arc keeps breathing.",
      signature={"deadline", "days"}, original="dial", aliases=("deadline", "days_left", "time_left"))
def countdown(spec: dict, ctx: Ctx):
    """The days left as a very large number inside a Ring, the Ring's arc drawn round to the time already used, the
    deadline and the dated things on the way listed beside it. For the one date a decision has to beat."""
    days, of = _clock(spec)
    if days is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: countdown needs days as a number; shown as 0")
        days = 0.0
    if spec.get("of") is not None and of is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: countdown 'of' ({spec.get('of')}) must be a number no smaller than "
                            "days; the Ring is drawn without the time used")
    deadline = _deadline(spec) or " "
    marks = clamp_items(_marks(spec), 0, 5, ctx, "countdown.marks")
    rec = ctx.deck.add("countdown", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _dial_plan(spec, deadline, marks, days, of)
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: the deadline or its marks are longer than the slide holds (marks of "
                            "8 words); they are set as small as they go - shorten them")
    d = DIAL
    cx, cy = L + d / 2, TOP + ROOM / 2
    lit = _lit(c)
    t = 0.085
    arc = tip = None
    if of is not None:
        col = c.s["text_muted"] if c.dark else c.s["text"]
        ring = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name="Countdown Track", role="ring", overlap_ok=True,
                       adj={"adj": int(t * 100000)}, fill_raw=fx.ring_fill(col, 22 if c.dark else 12), line_raw=NOLINE)
        frac = max(0.0, min(1.0, (of - days) / of))
        if frac > 0.002:
            end = 269.9 if frac >= 0.999 else (270 + 360 * frac) % 360
            arc = c.arc(cx, cy, d, 270, end, name="Countdown Used", color=lit, thickness=t,
                        effects_raw=fx.effects(fx.glow(lit, 6, 34)) if c.dark else fx.effects(fx.shadow("md", "002C28")))
            ang = math.radians(270 + 360 * frac)
            rr = d / 2 - t * d / 2
            td = t * d * 1.25
            fill, eff = living.dot_fill(c, c.s["accent"] if c.dark else lit)
            tip = c.shape("ellipse", cx + rr * math.cos(ang) - td / 2, cy + rr * math.sin(ang) - td / 2, td, td,
                          name="Countdown Now", role="decor", overlap_ok=True, fill_raw=fill, effects_raw=eff, line_raw=NOLINE)
            tip.meta["decor"] = "light"
    else:
        ring = c.ring(cx, cy, d, name="Countdown Ring", thickness=t)[0]
    dw = _days_word(spec, days)
    lh = _lh(1, "body_semibold", 20)
    blk = p["nh"] + 0.06 + lh
    ny = cy - blk / 2
    num = c.text(cx - d * 0.38, ny, d * 0.76, p["nh"] + 0.06, p["num"], name="Days Left", size=p["npt"], min_size=p["npt"],
                 font_role="headline", color=c.accent_text, align="ctr", number=True, line_spacing=0.9, max_lines=1,
                 fit=False, autofit=False, balance=False, container=ring.id)
    word = c.text(cx - d * 0.36, ny + p["nh"] + 0.06, d * 0.72, lh + 0.04, dw, name="Days Word", size=20, min_size=14,
                  font_role="body_semibold", color=c.s["text_secondary"], align="ctr", max_lines=1, balance=False,
                  container=ring.id)
    # ---- the column beside: the deadline, the days gone, the marks
    rx, rw = p["rx"], p["rw"]
    y = TOP + (ROOM - p["total"]) / 2
    cap = _caps(c, rx, y, rw, _label(spec, "deadline"), name="Deadline Label", color=_caption(c), h=0.26)
    dl = c.text(rx, y + 0.34, rw, p["dh"] + 0.06, deadline, name="Deadline", size=p["dpt"], min_size=20, font_role="headline",
                line_spacing=1.05, max_lines=2, balance=True)
    y += 0.34 + p["dh"]
    gone = None
    if of is not None:
        gtxt = f"{_fmt(of - days)} {_label(spec, 'of')} {_fmt(of)} {_label(spec, 'gone')}"
        gone = c.text(rx, y + 0.14, rw, _lh(1, "body", 17) + 0.04, gtxt, name="Days Gone", size=17, min_size=13,
                      color=c.s["text_secondary"], max_lines=1, balance=False)
        y += 0.14 + _lh(1, "body", 17)
    rows = []
    if marks:
        y += 0.4
        slack = 1 if p["tight"] else 0
        for i, k in enumerate(marks):
            rh = p["rows"][i]
            rule = _hairline(c, rx, y, rw, name=f"Mark {i + 1} Rule", alpha=70)
            my = y + rh / 2
            dot = _mark_dot(c, rx + 0.14, my, 0.24, k["done"], name=f"Mark {i + 1} Dot")
            els = [rule, dot]
            if k["when"]:
                els.append(c.text(rx + 0.46, my - _lh(1, "body_semibold", p["wpt"]) / 2, p["ww"],
                                  _lh(1, "body_semibold", p["wpt"]) + 0.04, k["when"], name=f"Mark {i + 1} When",
                                  size=p["wpt"], min_size=10.5, font_role="body_semibold", max_lines=1 + slack, balance=False))
            lh_ = _h(k["label"], "body", p["lpt"], p["lw"], 1.15)
            els.append(c.text(rx + p["lx"], my - lh_ / 2, p["lw"], lh_ + 0.04, k["label"], name=f"Mark {i + 1} Label",
                              size=p["lpt"], min_size=10.5, color=c.s["text_secondary"] if k["done"] else c.s["text"],
                              line_spacing=1.15, max_lines=2 + slack, balance=False))
            rows.append(els)
            y += rh
    # ---- motion: the Ring, its arc drawn round to the time used as the number lands (the build), then the column
    m.add(ring, "zoom_fade", "after", dur=600, scale_from=0.9, level="subtle")
    if arc is not None:
        m.add(arc, "wheel", m.step, dur=1400, level="subtle")
        m.add(num, "zoom_fade", "with", delay=200, dur=800, scale_from=0.8, level="subtle")
    else:
        m.add(num, "zoom_fade", m.step, dur=800, scale_from=0.8, level="subtle")
    m.add(word, "fade", "with", delay=500, dur=400)
    m.add(cap, "fade", "with", delay=700, dur=360)
    m.add(dl, "fade", "with", delay=760, dur=500, level="subtle")
    m.add(gone, "fade", "with", delay=900, dur=400)
    for i, els in enumerate(rows):
        for j, e in enumerate(els):
            m.add(e, "fade" if j != 1 else "zoom_fade", "with", delay=1000 + i * 120 + j * 40, dur=360,
                  **({"scale_from": 0.5} if j == 1 else {}))
    if tip is not None:
        m.add(tip, "zoom_fade", "with", delay=1300, dur=400, scale_from=0.3)
        living.halo(c, m, tip, pad=0.06, delay=1500, period=2800)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ countdown: strip
NUMBER_W = 3.0                                   # the days-left block at the right end of the strip
GUTTER = 0.45                                    # clear space between the flags' words and the days-left numeral
FLAG_GAP, ROW_GAP = 0.56, 0.14                   # strip to the nearest row of flag words; one row to the next
_FLAG_TIERS = ((17, 16), (16, 15), (15, 14), (14, 13), (13, 12.5), (12.5, 12), (12, 11.5), (11, 10.5))
_FLAG_CAPS = (2.4, 1.9, 1.5)                     # the widest a flag's words may run before they wrap
_MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
                "november", "december")
_ISO_DATE = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
_DAY_MONTH = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([A-Za-z]{3,9})\b\.?(?:,?\s+(\d{4})\b)?")
_MONTH_DAY = re.compile(r"\b([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(\d{4})\b)?")


def _month_no(word: str) -> int | None:
    w = word.lower()
    return next((k + 1 for k, nm in enumerate(_MONTH_NAMES) if nm.startswith(w)), None) if len(w) >= 3 else None


def _date(text: str):
    """The calendar date written in `text` ('9 Jan', '31 March', 'Mar 7', '2026-03-31', 'Old VPN off on 31 March')
    as (year or None, month, day); None when it names no day of a month ('Week 8', 'Nov', 'Q3')."""
    t = str(text or "")
    mt = _ISO_DATE.search(t)
    if mt:
        y, mo, d = int(mt.group(1)), int(mt.group(2)), int(mt.group(3))
        return (y, mo, d) if 1 <= mo <= 12 and 1 <= d <= 31 else None
    for rx, di, mi in ((_DAY_MONTH, 1, 2), (_MONTH_DAY, 2, 1)):
        for mt in rx.finditer(t):
            mo, d = _month_no(mt.group(mi)), int(mt.group(di))
            if mo and 1 <= d <= 31:
                return (int(mt.group(3)) if mt.group(3) else None, mo, d)
    return None


def _in_days(when: str, deadline: str, days: float, span: float) -> float | None:
    """Days from today to the date in `when`, counted back from the date in the deadline (today is `days` before
    it); None when either names no date or the date does not fall once, and only once, inside the period."""
    import datetime as dt
    a, b = _date(when), _date(deadline)
    if a is None or b is None:
        return None
    yb = b[0]
    if yb is None:                                     # the deadline's year: the one that puts it nearest `days` away
        due = dt.date.today() + dt.timedelta(days=days)
        cands = []
        for y in (due.year - 1, due.year, due.year + 1):
            try:
                cands.append((abs((dt.date(y, b[1], b[2]) - due).days), y))
            except ValueError:
                pass
        if not cands:
            return None
        yb = min(cands)[1]
    try:
        end = dt.date(yb, b[1], b[2])
    except ValueError:
        return None
    hits = []
    for y in ([a[0]] if a[0] else [yb - 1, yb, yb + 1]):
        try:
            d = (dt.date(y, a[1], a[2]) - end).days + days
        except ValueError:
            continue
        if -(span - days) <= d <= days:
            hits.append(float(d))
    return hits[0] if len(hits) == 1 else None


def _flag_slots(xs: list[float], ws: list[float], hs: list[float], xt: float, sy: float, lim_r: float):
    """Where each flag's words go, as (side, row, anchor) per mark, or None. A mark stays where its date puts it: the
    words run right of its stem (left of it where the right has no room), take the other side of the strip when
    they would meet a neighbour's, and a second row only when both sides are taken. The cheapest arrangement wins:
    first rows, words to the right, flags taking turns above and below."""
    M = len(xs)
    up_room, down_room = sy - TOP - FLAG_GAP, FLOOR - sy - FLAG_GAP
    best: list = [None, None]

    def heights(slots):
        h = {}
        for (side, row, _), hh in zip(slots, hs):
            h[(side, row)] = max(h.get((side, row), 0.0), hh)
        need = {s: h.get((s, 0), 0.0) + ((ROW_GAP + h[(s, 1)]) if (s, 1) in h else 0.0) for s in "ud"}
        return need["u"] <= up_room + 1e-6 and need["d"] <= down_room + 1e-6

    def walk(j, slots, boxes, cost):
        if best[0] is not None and cost >= best[0]:
            return
        if j == M:
            if heights(slots):
                best[0], best[1] = cost, list(slots)
            return
        x, w = xs[j], ws[j]
        pref = "u" if j % 2 == 0 else "d"
        for row in (0, 1):
            for side in (pref, "d" if pref == "u" else "u"):
                for anchor in ("r", "l"):
                    lo, hi = (x - 0.04, x + 0.12 + w) if anchor == "r" else (x - 0.12 - w, x + 0.04)
                    if lo < L - 1e-6 or hi > lim_r + 1e-6:
                        continue
                    if side == "d" and abs(x - xt) < 0.4:          # a stem down from here would cut through "Today"
                        continue
                    clash = False
                    for (s2, r2, lo2, hi2, x2) in boxes:
                        if s2 != side:
                            continue
                        if (r2 == row and lo < hi2 + 0.18 and lo2 < hi + 0.18) or \
                                (r2 < row and lo2 - 0.06 <= x <= hi2 + 0.06) or (r2 > row and lo - 0.06 <= x2 <= hi + 0.06):
                            clash = True                         # words meet, or a stem runs through words
                            break
                    if clash:
                        continue
                    walk(j + 1, slots + [(side, row, anchor)], boxes + [(side, row, lo, hi, x)],
                         cost + 10 * row + 3 * (anchor == "l") + (side != pref))
    walk(0, [], [], 0)
    return best[1]


def _strip_plan(spec: dict):
    """The ticks, today's place, where each mark sits by its date and where its words go, the numeral, or None: the
    strip needs the days left, a deadline and up to 5 marks it can place by date, each from its `in_days` or from
    a day and month in its `when` counted back from the date in the deadline. A mark it cannot date is never placed
    by guesswork: the dial lists it instead."""
    days, of = _clock(spec)
    deadline = _deadline(spec)
    raw = spec.get("marks") or []
    marks = _marks(spec)
    if days is None or not deadline or len(marks) != len(raw) or len(marks) > 5:
        return None
    span = of if of is not None else days
    if span <= 0:
        return None
    unit = next((u for u in (1, 7, 30.4375) if span / u <= 72), None)
    if unit is None:
        return None
    s = _fmt(days)
    npt = next((pt for pt in range(132, 59, -4) if _w1(s, "headline", pt) <= NUMBER_W - 0.1), None)
    if npt is None:
        return None
    x0, x1 = L + 0.1, R - NUMBER_W - 0.55
    per = (x1 - x0) / span                        # inches per day: the ticks, today, the marks and the end share it
    xt = x0 + (span - days) * per
    ds = []
    for k in marks:
        d = k["in_days"] if k["in_days"] is not None else _in_days(k["when"], deadline, days, span)
        if d is None or not -(span - days) <= d <= days:
            return None
        if (k["done"] and d > 0) or (not k["done"] and d < 0):
            return None                           # a passed mark is never drawn after today, nor one to come before it
        ds.append(d)
    if any(b < a for a, b in zip(ds, ds[1:])):
        return None                               # marks are listed in date order
    xs = [xt + d * per for d in ds]
    # dots never touch each other, today's disc or the deadline Ring
    if any(b - a < 0.26 for a, b in zip(xs, xs[1:])) or any(abs(x - xt) < 0.24 or x1 - x < 0.36 for x in xs):
        return None
    sy = TOP + ROOM / 2
    lim_r = R - NUMBER_W - GUTTER
    for wpt, lpt in _FLAG_TIERS:
        for cap in _FLAG_CAPS:
            ws = [min(cap, max(_w1(k["when"], "body_semibold", wpt) if k["when"] else 0.0,
                               _w1(k["label"], "body", lpt)) + 0.04) for k in marks]
            if not all(_n(k["label"], "body", lpt, w, 1.15) <= 3 and
                       (not k["when"] or _n(k["when"], "body_semibold", wpt, w, 1.1) <= 1) for k, w in zip(marks, ws)):
                continue
            hs = [(_lh(1, "body_semibold", wpt) + 0.04 if k["when"] else 0.0) + _h(k["label"], "body", lpt, w, 1.15)
                  for k, w in zip(marks, ws)]
            slots = _flag_slots(xs, ws, hs, xt, sy, lim_r)
            if slots is None:
                continue
            rows = {}
            for (side, row, _), h in zip(slots, hs):
                rows[(side, row)] = max(rows.get((side, row), 0.0), h)
            return {"days": days, "of": of, "deadline": deadline, "marks": marks, "span": span, "unit": unit,
                    "per": per, "num": s, "npt": npt, "nh": _lh(1, "headline", npt, 0.9), "x0": x0, "x1": x1, "xt": xt,
                    "xs": xs, "ds": ds, "sy": sy, "slots": slots, "rows": rows, "widths": ws, "wpt": wpt, "lpt": lpt,
                    "hs": hs}
    return None


def _ticks(c, xa: float, xb: float, xs: list[float], majors: list[bool], cy: float, *, name: str, color: str,
           width: float, glow: bool):
    """A run of ticks as one editable freeform: a short stroke at each x, a longer one at each major."""
    H = 0.4
    x, w = xa - 0.02, max(0.04, xb - xa + 0.04)
    W, Hh = emu(w), emu(H)
    body = []
    for tx, big in zip(xs, majors):
        hh = 0.4 if big else 0.22
        px = emu(tx - x)
        body.append(f'<a:moveTo><a:pt x="{px}" y="{emu((H - hh) / 2)}"/></a:moveTo>'
                    f'<a:lnTo><a:pt x="{px}" y="{emu((H + hh) / 2)}"/></a:lnTo>')
    ln = (f'<a:ln w="{int(width * 12700)}" cap="rnd"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln>')
    el = c.custom_shape(x, cy - H / 2, w, H, f'<a:path w="{W}" h="{Hh}" fill="none">{"".join(body)}</a:path>', name=name,
                        role="diagram", fill_raw="<a:noFill/>", line_raw=ln,
                        effects_raw=fx.effects(fx.glow(color, 3, 30)) if glow else "")
    return el


@form("countdown", "strip", original="dial", fits=lambda s: _strip_plan(s) is not None)
def countdown_strip(spec: dict, ctx: Ctx):
    """A strip of ticks running to the deadline, the days gone quiet and the days left lit, the dated things flagged
    along it and the days left written large at its end. For a plan where what happens on the way matters as much as
    the date."""
    p = _strip_plan(spec)
    if p is None:
        return hand_back("countdown", spec, ctx, "countdown 'strip' needs a deadline, the days left (and of), up to 5 "
                         "marks it can place by date (`in_days`, or a day and month in `when` with the deadline's "
                         "date) far enough apart; drawn as a dial")
    rec = ctx.deck.add("countdown", "Title Only")
    rec.meta["variant"] = "strip"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    x0, x1, xt, sy, per, unit = p["x0"], p["x1"], p["xt"], p["sy"], p["per"], p["unit"]
    lit = _lit(c)
    every = {1: 7, 7: 4}.get(unit, 3)
    # a tick every day, week or month counted back from the deadline on the marks' own scale, and one at the start
    marks_t = [(x1 - j * unit * per, j % every == 0) for j in range(1, int(p["span"] / unit + 1e-6) + 1)]
    if not marks_t or marks_t[-1][0] > x0 + 0.05:
        marks_t.append((x0, True))
    used_x, left_x, used_m, left_m = [], [], [], []
    for tx, big in marks_t:
        if tx > x1 - 0.3:                                   # the deadline Ring stands at the end
            continue
        if any(abs(tx - mx) < 0.15 for mx in p["xs"]):
            continue
        if tx < xt - 0.12:
            used_x.append(tx), used_m.append(big)
        elif tx > xt + 0.12:
            left_x.append(tx), left_m.append(big)
    quiet = c.s["text_muted"]
    used = _ticks(c, x0, xt, used_x, used_m, sy, name="Days Gone Ticks", color=quiet, width=1.1, glow=False) if used_x else None
    left = _ticks(c, xt, x1, left_x, left_m, sy, name="Days Left Ticks", color=lit, width=1.5, glow=c.dark) if left_x else None
    base = None
    if xt - x0 > 0.3:
        base = c.shape("rect", x0, sy - 0.008, xt - x0, 0.016, name="Days Gone Rail", role="decor", overlap_ok=True,
                       fill_raw=fx.linear([(quiet, 0, 0), (quiet, 30, 60), (quiet, 100, 70)], 0), line_raw=NOLINE)
    rail_path = living.Path.line((xt + 0.14, sy), (x1 - 0.24, sy))
    rail = living.link(c, rail_path, name="Days Left Rail", width=1.6, lit=True)
    end = c.ring(x1, sy, 0.44, name="Deadline Ring")[0]
    today = c.shape("ellipse", xt - 0.12, sy - 0.12, 0.24, 0.24, name="Today", role="diagram", fill=lit, overlap_ok=True)
    tl = _caps(c, xt - 0.6, sy + 0.27, 1.2, _label(spec, "today"), name="Today Label", color=_caption(c), align="ctr", h=0.22) \
        if p["of"] is not None and p["days"] < p["span"] else None
    # ---- the flags
    flags = []
    avoid = [(xt - 0.6, sy - 0.2, xt + 0.6, sy + 0.45)]
    rows = p["rows"]
    for j, k in enumerate(p["marks"]):
        x, w, h = p["xs"][j], p["widths"][j], p["hs"][j]
        side, row, anchor = p["slots"][j]
        up = side == "u"
        dot = _mark_dot(c, x, sy, 0.2, k["done"], name=f"Mark {j + 1} Dot")
        avoid.append((x - 0.2, sy - 0.2, x + 0.2, sy + 0.2))
        # the words in their row: the first row nearest the strip, the second beyond it
        near = FLAG_GAP + ((rows[(side, 0)] + ROW_GAP) if row else 0.0)
        ly = sy - near - h if up else sy + near
        stem_y0, stem_y1 = (ly + 0.04, sy - 0.14) if up else (sy + 0.14, ly + h - 0.04)
        stem = _hairline(c, x, stem_y0, 0, name=f"Mark {j + 1} Stem", vertical=True, length=stem_y1 - stem_y0, alpha=90)
        tx = x + 0.12 if anchor == "r" else x - 0.12 - w
        al = "l" if anchor == "r" else "r"
        els = []
        yy = ly
        if k["when"]:
            wh = _lh(1, "body_semibold", p["wpt"])
            els.append(c.text(tx, yy, w, wh + 0.04, k["when"], name=f"Mark {j + 1} When", size=p["wpt"], min_size=10.5,
                              font_role="body_semibold", color=c.accent_text, align=al, max_lines=1, balance=False))
            yy += wh + 0.04
        lh_ = _h(k["label"], "body", p["lpt"], w, 1.15)
        els.append(c.text(tx, yy, w, lh_ + 0.04, k["label"], name=f"Mark {j + 1} Label", size=p["lpt"], min_size=10.5,
                          color=c.s["text_secondary"] if k["done"] else c.s["text"], align=al, line_spacing=1.15,
                          max_lines=3, balance=False))
        flags.append((dot, stem, els, up))
    # ---- the days left, large at the end of the strip
    nx = R - NUMBER_W + 0.1
    dw = _days_word(spec, p["days"])
    until = f"{_label(spec, 'until')} {p['deadline']}"
    uh = _h(until, "body", 17, NUMBER_W - 0.1, 1.15)
    blk = p["nh"] + 0.04 + _lh(1, "body_semibold", 20) + 0.08 + uh
    ny = sy - blk / 2
    num = c.text(nx, ny, NUMBER_W - 0.1, p["nh"] + 0.04, p["num"], name="Days Left", size=p["npt"], min_size=p["npt"],
                 font_role="headline", color=c.accent_text, number=True, line_spacing=0.9, max_lines=1, fit=False,
                 autofit=False, balance=False)
    word = c.text(nx, ny + p["nh"] + 0.04, NUMBER_W - 0.1, _lh(1, "body_semibold", 20) + 0.04, dw, name="Days Word", size=20,
                  min_size=14, font_role="body_semibold", max_lines=1, balance=False)
    unt = c.text(nx, ny + p["nh"] + 0.04 + _lh(1, "body_semibold", 20) + 0.08, NUMBER_W - 0.1, uh + 0.04, until,
                 name="Until", size=17, min_size=13, color=c.s["text_secondary"], line_spacing=1.15, max_lines=3, balance=False)
    # ---- motion: the days gone, today, the days left sweeping to the deadline (the build), the number, the flags
    m.add(base, "wipe", "after", direction="left", dur=500)
    m.add(used, "wipe", "with", direction="left", dur=700)
    m.add(today, "zoom_fade", "with", delay=500, dur=400, scale_from=0.3)
    m.add(tl, "fade", "with", delay=600, dur=360)
    m.add(left, "wipe", m.step, direction="left", dur=900, level="subtle")
    m.add(rail, "wipe", "with", direction="left", dur=900, level="subtle")
    m.add(end, "zoom_fade", "with", delay=800, dur=420, scale_from=0.5, level="subtle")
    m.add(num, "zoom_fade", "with", delay=900, dur=700, scale_from=0.8, level="subtle")
    m.add(word, "fade", "with", delay=1200, dur=400)
    m.add(unt, "fade", "with", delay=1300, dur=400)
    for j, (dot, stem, els, up) in enumerate(flags):
        dl = 1400 + j * 160
        m.add(dot, "zoom_fade", "with", delay=dl, dur=320, scale_from=0.4)
        m.add(stem, "wipe", "with", direction="bottom" if up else "top", delay=dl + 100, dur=360)
        for i, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 220 + 60 * i, dur=360)
    living.halo(c, m, today, pad=0.06, delay=900, period=2800)
    living.packets(c, m, rail_path, name="Days Left", tail=2, avoid=avoid, delay=1600)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
SAMPLES = {
    ("status", "board"): [
        {"headline": "The rollout is on course everywhere but the data centre",
         "workstreams": [{"name": "Branch sites", "state": "on_track"}, {"name": "Remote users", "state": "done"},
                         {"name": "Data centre links", "state": "at_risk"}]},
        {"headline": "Two workstreams need a *decision* this month", "kicker": "Programme status",
         "workstreams": [
             {"name": "Branch cutover", "state": "on_track", "progress": 64, "note": "Wave 2 sites are booked for March"},
             {"name": "Remote access", "state": "done", "progress": 100, "note": "All 4,000 users are off the old VPN"},
             {"name": "Data centre links", "state": "at_risk", "progress": 40, "note": "The second circuit is three weeks late"},
             {"name": "Cloud connectors", "state": "on_track", "progress": 55, "note": "Two of four regions are live"},
             {"name": "Policy migration", "state": "off_track", "progress": 15,
              "note": "The rule review is waiting on the security team"}]},
        {"headline": "Where each workstream stands after *week twelve*", "kicker": "Steering committee",
         "workstreams": [
             {"name": "Branch cutover", "state": "on_track", "progress": 64, "owner": "Network team",
              "note": "Wave 2 booked for March"},
             {"name": "Remote access", "state": "done", "progress": 100, "owner": "End-user IT",
              "note": "Old VPN switched off"},
             {"name": "Data centre links", "state": "at_risk", "progress": 40, "owner": "Carrier desk",
              "note": "Second circuit is late"},
             {"name": "Cloud connectors", "state": "on_track", "progress": 55, "owner": "Cloud team",
              "note": "Two regions live"},
             {"name": "Policy migration", "state": "off_track", "progress": 15, "owner": "Security team",
              "note": "Waiting on the rule review"},
             {"name": "Mobile users", "state": "on_track", "progress": 30, "owner": "End-user IT",
              "note": "Pilot group signed up"},
             {"name": "Support handover", "state": "at_risk", "progress": 0, "owner": "Service desk",
              "note": "Runbooks not started"}],
         "source": "Sample content for the form check"},
    ],
    ("status", "wells"): [
        {"headline": "Most of the programme is moving, one part is stuck",
         "workstreams": [{"name": "Branch sites", "state": "on_track"}, {"name": "Remote users", "state": "done"},
                         {"name": "Policy migration", "state": "off_track"}]},
        {"headline": "Count the trouble first, then *read the names*", "kicker": "Programme status",
         "workstreams": [
             {"name": "Branch cutover", "state": "on_track", "note": "Wave 2 sites are booked for March"},
             {"name": "Remote access", "state": "done", "note": "All users are off the old VPN"},
             {"name": "Data centre links", "state": "at_risk", "note": "The second circuit is three weeks late"},
             {"name": "Cloud connectors", "state": "on_track", "note": "Two of four regions are live"},
             {"name": "Policy migration", "state": "off_track", "note": "Waiting on the security team"}]},
        {"headline": "Six workstreams, and only *one* is in real trouble",
         "workstreams": [
             {"name": "Branch cutover", "state": "on_track", "progress": 64, "owner": "Network team", "note": "Wave 2 in March"},
             {"name": "Remote access", "state": "done", "progress": 100, "owner": "End-user IT", "note": "Old VPN off"},
             {"name": "Data centre links", "state": "at_risk", "progress": 40, "owner": "Carrier desk",
              "note": "Circuit late"},
             {"name": "Cloud connectors", "state": "on_track", "progress": 55, "owner": "Cloud team",
              "note": "Two regions live"},
             {"name": "Policy migration", "state": "off_track", "progress": 15, "owner": "Security team",
              "note": "Review stalled"},
             {"name": "Support handover", "state": "at_risk", "progress": 0, "owner": "Service desk",
              "note": "No runbooks yet"}],
         },
    ],
    ("okrs", "tree"): [
        {"headline": "One goal for the year, measured *two ways*",
         "objective": "Every branch and remote user runs on one SASE platform",
         "key_results": [{"title": "Move all branch sites to Cato sockets"},
                         {"title": "Retire the legacy VPN concentrators"}]},
        {"headline": "Three measures tell us whether the move worked", "kicker": "Q3 objective",
         "objective": "Give every office the same secure path to the cloud",
         "key_results": [{"title": "Branch sites on Cato sockets", "progress": 64, "value": "38 of 60 sites"},
                         {"title": "Users on ZTNA instead of VPN", "progress": 82, "value": "4,100 of 5,000 users"},
                         {"title": "Median days to open a new site", "progress": 40, "value": "12 days, aiming for 5"}]},
        {"headline": "Two key results are done and one has not started",
         "kicker": "Programme objective",
         "objective": "Run the whole estate on one platform with one policy",
         "key_results": [{"title": "Branch sites on Cato sockets", "progress": 64, "value": "38 of 60"},
                         {"title": "Remote users off the old VPN", "progress": 100, "value": "5,000 users"},
                         {"title": "Firewall rules in one policy", "progress": 45, "value": "900 of 2,000"},
                         {"title": "Data centre circuits retired", "progress": 0, "value": "0 of 4"},
                         {"title": "Security tools consolidated", "progress": 100, "value": "6 down to 1"}],
         "source": "Sample data"},
    ],
    ("okrs", "bars"): [
        {"headline": "Both measures are moving, the second *faster*",
         "objective": "Every remote user reaches the cloud through one secure path",
         "key_results": [{"title": "Users on ZTNA", "progress": 58},
                         {"title": "VPN concentrators retired", "progress": 75}]},
        {"headline": "Remote access is ahead of plan while branch work trails", "kicker": "Q3 review",
         "objective": "Give every office the same secure path to the cloud",
         "key_results": [{"title": "Branch sites on Cato sockets", "progress": 64, "value": "38 of 60 sites", "target": 80},
                         {"title": "Users on ZTNA", "progress": 82, "value": "4,100 of 5,000", "target": 70},
                         {"title": "Days to open a new site", "progress": 40, "value": "12 days, aiming for 5", "target": 60}]},
        {"headline": "How each measure stands against its half-year target", "kicker": "Programme objective",
         "objective": "Run the whole estate on one platform and one policy",
         "key_results": [{"title": "Branch sites moved", "progress": 64, "value": "38 of 60", "target": 50},
                         {"title": "Users off the VPN", "progress": 100, "value": "5,000", "target": 50},
                         {"title": "Rules in one policy", "progress": 45, "value": "900 of 2,000", "target": 50},
                         {"title": "Circuits retired", "progress": 0, "value": "0 of 4", "target": 25},
                         {"title": "Tools merged", "progress": 100, "value": "6 to 1", "target": 50}],
         "source": "Sample content for the form check"},
    ],
    ("waves", "bands"): [
        {"headline": "The move runs in two waves, pilot sites first",
         "waves": [{"name": "Pilot sites"}, {"name": "Every other branch"}]},
        {"headline": "Wave two is under way and the largest group comes last", "kicker": "Migration plan",
         "waves": [{"name": "Pilot", "when": "Jan", "count": 4, "state": "done"},
                   {"name": "UK offices", "when": "Mar to Apr", "count": 18, "state": "now"},
                   {"name": "Europe", "when": "May to Jul", "count": 26, "state": "next"},
                   {"name": "Americas", "when": "Q4", "count": 31, "state": "next"}]},
        {"headline": "From pilot to every region in six steps", "kicker": "Rollout waves", "unit": "sites",
         "waves": [{"name": "Pilot", "when": "Jan", "count": 4, "items": ["Head office", "Lab"], "state": "done"},
                   {"name": "UK", "when": "Mar", "count": 18, "items": ["London", "Leeds"], "state": "done"},
                   {"name": "Benelux", "when": "May", "count": 12, "items": ["Utrecht", "Ghent"], "state": "now"},
                   {"name": "DACH", "when": "Jul", "count": 14, "items": ["Munich", "Zurich"], "state": "next"},
                   {"name": "Nordics", "when": "Sep", "count": 9, "items": ["Oslo", "Malmo"], "state": "next"},
                   {"name": "Americas", "when": "Nov", "count": 31, "items": ["Austin", "Toronto"], "state": "next"}],
         "source": "Sample data"},
    ],
    ("waves", "stairs"): [
        {"headline": "Two waves take us to every branch",
         "waves": [{"name": "Pilot sites", "count": 12}, {"name": "Every other branch", "count": 48}]},
        {"headline": "Each wave adds sites until the whole estate is on the platform", "kicker": "Migration plan",
         "waves": [{"name": "Pilot", "when": "Jan", "count": "4 sites", "state": "done"},
                   {"name": "UK offices", "when": "Mar to Apr", "count": "18 sites", "state": "now"},
                   {"name": "Europe", "when": "May to Jul", "count": "26 sites", "state": "next"},
                   {"name": "Americas", "when": "Q4", "count": "31 sites", "state": "next"}]},
        {"headline": "By November the running total reaches *every site*", "kicker": "Rollout waves", "unit": "sites",
         "waves": [{"name": "Pilot", "when": "Jan", "count": 4, "items": ["Head office", "Lab"], "state": "done"},
                   {"name": "UK", "when": "Mar", "count": 18, "items": ["London", "Leeds"], "state": "done"},
                   {"name": "Benelux", "when": "May", "count": 12, "items": ["Utrecht", "Ghent"], "state": "now"},
                   {"name": "DACH", "when": "Jul", "count": 14, "items": ["Munich", "Zurich"], "state": "next"},
                   {"name": "Nordics", "when": "Sep", "count": 9, "items": ["Oslo", "Malmo"], "state": "next"},
                   {"name": "Americas", "when": "Nov", "count": 31, "items": ["Austin", "Toronto"], "state": "next"}],
         "source": "Sample data"},
    ],
    ("countdown", "dial"): [
        {"headline": "Support for the old firewalls ends soon", "deadline": "30 June", "days": 84},
        {"headline": "The renewal window closes before the next board meeting", "kicker": "Contract renewal",
         "deadline": "Renewal on 1 October", "days": 47, "of": 120,
         "marks": [{"when": "12 Aug", "label": "Proposal to procurement", "done": True},
                   {"when": "2 Sep", "label": "Security review signed off"},
                   {"when": "20 Sep", "label": "Board approval"}]},
        {"headline": "Most of the runway is already behind us", "kicker": "End of support",
         "deadline": "Old VPN off on 31 March", "days": 38, "of": 180,
         "marks": [{"when": "Nov", "label": "Pilot users moved", "done": True},
                   {"when": "Jan", "label": "Head office moved", "done": True},
                   {"when": "2 Mar", "label": "Contractors move to ZTNA"},
                   {"when": "7 Mar", "label": "Final branch cutover weekend"},
                   {"when": "28 Mar", "label": "Concentrators powered down"}],
         "source": "Sample data"},
    ],
    ("countdown", "strip"): [
        {"headline": "Every day until go-live, and the days we have used", "deadline": "go-live", "days": 21, "of": 60},
        {"headline": "The cutover weekend is under seven weeks away", "kicker": "Cutover",
         "deadline": "the cutover weekend of 14 Nov", "days": 45, "of": 90,
         "marks": [{"when": "18 Sep", "label": "Test plan agreed", "done": True},
                   {"when": "9 Oct", "label": "Dry run in the lab"},
                   {"when": "30 Oct", "label": "Change freeze starts"}]},
        {"headline": "Five things stand between us and the end of support", "kicker": "End of support",
         "deadline": "31 March", "days": 38, "of": 90,
         "marks": [{"when": "9 Jan", "label": "Pilot users moved", "done": True},
                   {"when": "30 Jan", "label": "Head office moved", "done": True},
                   {"when": "2 Mar", "label": "Contractors on ZTNA"},
                   {"when": "7 Mar", "label": "Last branch cutover"},
                   {"when": "24 Mar", "label": "Old kit powered down"}],
         "source": "Sample data"},
        {"headline": "Three weeks of work stand before the switch-off", "kicker": "Go-live",
         "deadline": "go-live", "days": 30, "of": 60,
         "marks": [{"in_days": -20, "label": "Design signed off", "done": True},
                   {"in_days": 4, "label": "Pilot site live"},
                   {"in_days": 6, "label": "Second site live"},
                   {"in_days": 8, "label": "Third site live"}],
         "source": "Sample content for the form check"},
    ],
}
