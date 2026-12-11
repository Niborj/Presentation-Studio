"""Draft plug-in kinds for running a room (2.0): what is still open, who goes where, what was parked and how a choice
weighs up.

open_questions   wall       a card per question, a large question mark in its corner, owner and date on a foot strip
                 spotlight  the question that matters most set very large, the rest as a quiet numbered list under it
breakout_groups  tables     each group a round table seen from above, its name in the middle, its task and room beside it
                 cards      a card per group under a numbered tab, the task in headline type, people and room at its foot
parking_lot      board      the parked items as notes pinned to a board, a little askew, each with its next step on it
                 list       a ledger: the item, who raised it, and the next step on one lit plate down the right
pros_cons        split      two columns under the subject, a filled Ring for each pro and an open one for each con
                 scale      a balance beam tipped by the summed weights, the pros and cons stacked as chips in its pans

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether a
plan exists and the layout draws the plan. A kind's own layout holds anything inside the kind's limits (and says so in
a composer note when the content runs past them); its second layout hands back what it cannot hold. Where only some
items carry an optional field, a kind's own layout writes a quiet placeholder for the others ("No owner yet"), so
siblings line up; the second layouts turn such content away. The words a layout writes itself are English by
default and can be replaced through `labels`. Text on a tilted part (a pinned note, the beam) always stays level.
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words on the lit feature panel
TOP, FLOOR = 2.2, 6.35              # the content frame under a two-line headline; the source line sits below it
ROOM = FLOOR - TOP
LIFT = 0.42                         # a block shorter than the frame stands a little above its middle

WORDS = {"owner": "Owner", "by": "By", "by_inline": "by", "no_owner": "No owner yet", "no_date": "No date yet",
         "group": "Group", "room": "Room", "no_room": "No room yet", "people": "Who", "no_people": "Open to all",
         "raised_by": "Raised by", "in_room": "From the room", "next": "Next step", "no_next": "Next step to agree",
         "parked": "Parked", "pros": "Pros", "cons": "Cons", "verdict": "Verdict", "weight": "Weight", "level": "Level"}


# ================================================================== shared pieces
def _label(spec: dict, key: str) -> str:
    """A word the layout writes itself: the spec's own (`labels: {owner: "Lead"}`) or the English default."""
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


def _fl(pt: float, ls: float = 1.0) -> float:
    """The height of a text's first line: a mark centred on it reads as part of the row."""
    return textfit.first_line_pt(pt, ls) / 72


def _lh(n: int, pt: float, ls: float = 1.15) -> float:
    """The height of n lines of text."""
    return textfit.text_height_pt(n, "body", pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour,
    else the text colour itself."""
    from ...core import contrast
    on = fill or c.bg_hex
    if contrast(c.s["text_muted"], on) >= 4.6:
        return c.s["text_muted"]
    return c.s["text_secondary"] if contrast(c.s["text_secondary"], on) >= 4.6 else c.s["text"]


def _quiet(c, fill: str | None = None) -> str:
    """Secondary text where it reads on what it sits on, else the text colour."""
    from ...core import contrast
    return c.s["text_secondary"] if contrast(c.s["text_secondary"], fill or c.bg_hex) >= 4.6 else c.s["text"]


def _hairline(c, x: float, y: float, w: float, *, name: str, color: str | None = None, alpha: int = 60, container=None):
    """A rule that fades out at both ends (never a flat line)."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 12, alpha), (col, 88, alpha), (col, 100, 0)]
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True, container=container,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _caps(c, x: float, y: float, w: float, text: str, *, name: str, color: str, size: float = 10.5, align: str = "l",
          h: float = 0.24, anchor: str = "ctr", spacing: float = 1.4, container=None, role: str = "body_semibold"):
    """A small label in tracked capitals, on one line."""
    return c.text(x, y, w, h, plain(text).upper(), name=name, size=size, font_role=role, color=color, spacing=spacing,
                  align=align, anchor=anchor, max_lines=1, fit=False, autofit=False, balance=False, container=container)


def _caps_w(text: str, size: float = 10.5, spacing: float = 1.4) -> float:
    return _w1(plain(text).upper(), "body_semibold", size, spacing) + 0.06


def _numbered_ring(c, cx: float, cy: float, d: float, n: int, *, name: str, color: str | None = None,
                   ink: str | None = None, container=None, pt: float | None = None, backed: bool = False):
    """The default marker: a thin Ring with its number inside (on a disc of the panel colour when `backed`, so
    nothing behind the slide shows through the number)."""
    disc = None
    if backed:
        disc = c.shape("ellipse", cx - d / 2 + 0.02, cy - d / 2 + 0.02, d - 0.04, d - 0.04, name=f"{name} Disc",
                       role="decor", fill=c.s["panel"], overlap_ok=True, container=container)
    ring = c.ring(cx, cy, d, name=f"{name} Ring", kind="foundational", color=color or c.s["brand"], thickness=0.1,
                  role="diagram")[0]
    ring.container = container
    size = pt or (15 if d >= 0.5 else 12.5 if d >= 0.36 else 11)
    k = d * 0.72 if d < 0.5 else d                 # a small Ring's number keeps to its hole, clear of the stroke
    num = c.text(cx - k / 2, cy - k / 2, k, k, str(n), name=f"{name} Number", size=size, font_role="headline", align="ctr",
                 anchor="ctr", color=ink or c.accent_text, fit=False, autofit=False, balance=False, container=ring.id)
    num.meta["in_ring"] = True                     # its own Ring runs round it on purpose (render.text_crossing)
    if disc is not None:
        ring.meta["disc"] = disc
    return ring, num


def _arrow(c, x: float, y: float, *, name: str, color: str, length: float = 0.2):
    """The small arrow a next step stands behind."""
    return living.link(c, living.Path.line((x, y), (x + length, y)), name=name, color=color, width=1.5, tail="triangle")


def _present(items: list[dict], key: str) -> str:
    """'all', 'none' or 'some': how many of the items carry an optional field."""
    k = sum(1 for it in items if it.get(key))
    return "none" if k == 0 else "all" if k == len(items) else "some"


def _txt(v) -> str:
    return str(v).strip() if v is not None else ""


ARROW = 0.32                        # the arrow and the gap to the words behind it


# ================================================================== open_questions
def _questions(spec: dict) -> list[dict]:
    out = []
    for q in spec.get("unresolved") or []:
        if isinstance(q, str):
            q = {"question": q}
        if isinstance(q, dict) and _txt(q.get("question")):
            out.append({"question": _txt(q["question"]), "owner": _txt(q.get("owner")), "by": _txt(q.get("by")),
                        "lead": bool(q.get("lead"))})
    return out


def _lead(qs: list[dict]) -> int:
    """The question that matters most: the one marked `lead`, else the first."""
    return next((i for i, q in enumerate(qs) if q["lead"]), 0)


def _by(spec: dict, v: str) -> str:
    """A date as it is shown: as written, or behind the spec's own word (`labels: {by_inline: "by"}`)."""
    own = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    w = str(own.get("by_inline") or "").strip()
    return v if not w or v.lower().startswith(w.lower() + " ") else f"{w} {v}"


# ------------------------------------------------------------------ open_questions: wall
_WALL_START = {1: 32, 2: 30, 3: 26, 4: 24, 5: 22, 6: 20}
_WALL_GRID = {1: (1, 1), 2: (1, 2), 3: (1, 3), 4: (2, 2), 5: (2, 3), 6: (2, 3)}
STRIP_IN = 0.12                     # the foot strip is inset this far from the card's edges


def _strip_plan(qs: list[dict], sw: float, spec: dict):
    """The foot strip: the owner at the left, "by" and the date at the right, one line each at one size, or None
    when no question carries either. A question without one gets a quiet placeholder ("No owner yet")."""
    own, dat = _present(qs, "owner"), _present(qs, "by")
    if own == "none" and dat == "none":
        return None
    owners = [q["owner"] or _label(spec, "no_owner") for q in qs] if own != "none" else []
    dates = [_by(spec, q["by"]) if q["by"] else _label(spec, "no_date") for q in qs] if dat != "none" else []
    for pt in (14, 13, 12.5, 12, 11.5, 11, 10.5):
        dw = max((_w1(d, "body", pt) for d in dates), default=0.0)
        ow = sw - (dw + 0.25 if dates else 0.0)
        if (not owners or (ow >= 0.9 and all(_n(o, "body_semibold", pt, ow) == 1 for o in owners))) and dw <= sw:
            return {"owners": owners, "dates": dates, "ow": ow, "dw": dw, "pt": pt, "ok": True}
    return {"owners": owners, "dates": dates, "ow": sw * 0.6, "dw": sw * 0.4 - 0.25, "pt": 10.5, "ok": False}


def _qmark(c, x: float, y: float, gh: float, *, name: str, color: str, alpha: int, container,
           width: float | None = None):
    """The question mark: drawn in light (a stroke, no fill) at a size no text on the slide uses, its right edge at
    x and its top at y, `gh` tall. It is texture: the question itself is the text beside it."""
    gpt = gh * 72 / 0.73
    gw = textfit.advance_pt("?", "body_semibold", gpt) / 72 + 0.08
    el = c.outline_text(x - gw, y - gh * 0.1, gw, gh * 1.3, "?", name=name, size=gpt, color=color, alpha=alpha,
                        width_pt=width or (1.6 if gh >= 1.0 else 1.25), align="r", anchor="t",
                        font_role="body_semibold")
    el.container = container
    return el


def _glyph_w(gh: float) -> float:
    return textfit.advance_pt("?", "body_semibold", gh * 72 / 0.73) / 72 + 0.08


def _wall_plan(spec: dict):
    """Grid, card size, type size and strip for the wall. A wall of one row sets each card as a poster (the index and
    the question mark across its head, the question along its foot); a wall of two rows sets the question beside the
    mark. `tight` says the questions are past what the cards hold at a comfortable size (the kind's own layout still
    draws them, as small as they go)."""
    qs = _questions(spec)[:6]
    n = len(qs)
    if not n:
        return None
    rows, cols = _WALL_GRID[n]
    gap = 0.26 if rows == 1 else 0.22
    cw = (CW - gap * (cols - 1)) / cols
    pad = 0.34 if rows == 1 else 0.24
    iw = cw - 2 * pad
    strip = _strip_plan(qs, iw, spec)
    sh = 0.0 if strip is None else (0.48 if rows == 1 else 0.4)
    show_index = rows == 1 or strip is None
    compact = rows == 2
    gh_c = 0.92                                       # the mark beside the question on a compact card
    tw = iw - (_glyph_w(gh_c) + 0.12 if compact else 0.0)
    idx_h = 0.36 if show_index else 0.0
    foot = (0.16 + sh + STRIP_IN) if sh else pad
    room_row = (ROOM - gap * (rows - 1)) / rows
    cap_lines = 5 if rows == 1 else 3
    plan = None
    pt = _WALL_START[n]
    while pt >= 12:
        th = max(_h(q["question"], "headline", pt, tw, 1.05) for q in qs)
        lines = max(_n(q["question"], "headline", pt, tw, 1.05) for q in qs)
        need = pad + (idx_h + max(th, gh_c - 0.1) if compact else max(idx_h, 0.62) + 0.14 + th) + foot
        ok = lines <= cap_lines and need <= room_row and (strip is None or strip["ok"]) and pt >= 14
        plan = {"qs": qs, "n": n, "rows": rows, "cols": cols, "gap": gap, "cw": cw, "pad": pad, "iw": iw, "tw": tw,
                "pt": pt, "th": th, "need": need, "sh": sh, "strip": strip, "room_row": room_row, "tight": not ok,
                "lead": _lead(qs), "show_index": show_index, "compact": compact, "idx_h": idx_h, "foot": foot,
                "gh_c": gh_c}
        if ok:
            break
        pt -= 1
    return plan


def _wall_fit(spec: dict) -> bool:
    p = _wall_plan(spec) if 2 <= len(_questions(spec)) <= 6 else None
    return p is not None and not p["tight"]


def _wall_slots(p: dict, y0: float, ch: float) -> list[tuple[float, float, float, float]]:
    """(x, y, w, h) of each card in reading order. Five questions: the lead card stands two rows tall at the left
    and the other four sit two by two beside it."""
    n, cols, gap, cw = p["n"], p["cols"], p["gap"], p["cw"]
    if n == 5:
        out, k = [], 0
        for i in range(5):
            if i == p["lead"]:
                out.append((L, y0, cw, 2 * ch + gap))
            else:
                r, c_ = divmod(k, 2)
                out.append((L + (c_ + 1) * (cw + gap), y0 + r * (ch + gap), cw, ch))
                k += 1
        return out
    return [(L + (i % cols) * (cw + gap), y0 + (i // cols) * (ch + gap), cw, ch) for i in range(n)]


@kind("open_questions", group="narrative",
      purpose="What the room still has to find out: the questions nobody can answer yet, who is chasing each one and "
              "by when.",
      use_when="A workshop, review or proposal that ends with things still open. 2-6 questions of about ten words, "
               "with an `owner` and a `by` date where they are known; mark the one that matters most with "
               "`lead: true`. Use `faq` instead when the slide holds answers.",
      required=["headline", "unresolved"], optional=["kicker", "source", "labels"],
      limits={"unresolved": [2, 6], "question_words": 12, "owner_words": 3},
      motion="The cards rise in reading order, each question mark settling into its corner; the lit card for the "
             "question that matters most lands last.",
      original="wall", fits=_wall_fit, signature={"unresolved"}, aliases=("unknowns", "still_open"))
def open_questions(spec: dict, ctx: Ctx):
    """A wall of cards, one question each, with a large question mark drawn in light in the card's top corner and
    the owner and date on a strip along its foot. The question that matters most is the lit card. Suits two to six
    questions a room should leave with."""
    clamp_items(_questions(spec), 2, 6, ctx, "open_questions.unresolved")
    rec = ctx.deck.add("open_questions", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _wall_plan(spec)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these questions are longer than the cards hold (about 12 words "
                            "each, owners of three); they are set as small as they go - shorten them or split the slide")
    qs, n, rows, gap, pad, iw, pt = p["qs"], p["n"], p["rows"], p["gap"], p["pad"], p["iw"], p["pt"]
    sh, strip, foot = p["sh"], p["strip"], p["foot"]
    # a card is as tall as its words need; a wall of two or three stands taller, so its marks can be large
    ch = min(p["room_row"], p["need"] + (1.3 if rows == 1 else 0.0))
    total = rows * ch + gap * (rows - 1)
    y0 = TOP + (ROOM - total) * LIFT
    lit = _lit(c)
    slots = _wall_slots(p, y0, ch)
    made = []
    for i, q in enumerate(qs):
        x, y, w, h = slots[i]
        hot = i == p["lead"]
        poster = not p["compact"] or h > ch + 0.01
        card = feature_panel(c, x, y, w, h, name=f"Question {i + 1}") if hot else c.panel(x, y, w, h, name=f"Question {i + 1}")
        on = {"container": card.id}
        ink = WHITE if hot else c.s["text"]
        tone = WHITE if hot else lit
        alpha = 46 if hot else (50 if c.dark else 58)
        idx = _caps(c, x + pad, y + pad - 0.03, 1.2, f"{i + 1:02d}", name=f"Question {i + 1} Index", size=11,
                    color=WHITE if hot else c.accent_text, spacing=1.6, h=0.26, anchor="t", **on) if p["show_index"] else None
        if poster:
            # the index and the mark across the head, the question standing on the foot of the card
            ty = y + h - foot - p["th"]
            gh = max(0.6, min(2.0 if h > ch + 0.01 else 1.5, ty - 0.16 - (y + pad)))
            mark = _qmark(c, x + w - pad + 0.04, y + pad, gh, name=f"Question {i + 1} Mark", color=tone, alpha=alpha,
                          container=card.id)
            text = c.text(x + pad, ty, iw, p["th"] + 0.06, q["question"], name=f"Question {i + 1} Text", size=pt,
                          min_size=min(pt, 12), font_role="headline", color=ink, line_spacing=1.05, anchor="b", **on)
        else:
            # the question at the top of the card, the mark standing beside it in the corner
            ty = y + pad + p["idx_h"]
            gh = min(1.1, max(p["gh_c"], y + h - foot - (y + pad) - 0.04))
            mark = _qmark(c, x + w - pad + 0.04, y + pad, gh, name=f"Question {i + 1} Mark", color=tone, alpha=alpha,
                          container=card.id)
            text = c.text(x + pad, ty, p["tw"], p["th"] + 0.06, q["question"], name=f"Question {i + 1} Text", size=pt,
                          min_size=min(pt, 12), font_role="headline", color=ink, line_spacing=1.05, **on)
        parts = []
        if sh:
            sx, sy, sw = x + STRIP_IN, y + h - STRIP_IN - sh, w - 2 * STRIP_IN
            band = c.shape("roundRect", sx, sy, sw, sh, name=f"Question {i + 1} Strip", role="decor", overlap_ok=True,
                           adj={"adj": int(min(50000, c.radius() * 0.8 / sh * 100000))}, container=card.id,
                           fill_raw=fx.linear([(tone, 0, 16 if hot else (11 if c.dark else 10)),
                                               (tone, 100, 5 if hot else 3)], 0), line_raw=NOLINE)
            parts.append(band)
            ix, sp = x + pad, strip["pt"]
            cap = WHITE if hot else _quiet(c, card.fill)   # placeholders: the strip's tint costs muted type its contrast
            if strip["owners"]:
                parts.append(c.text(ix, sy, strip["ow"], sh, strip["owners"][i], name=f"Question {i + 1} Owner", size=sp,
                                    min_size=10.5, font_role="body_semibold", anchor="ctr", max_lines=1, balance=False,
                                    color=(ink if q["owner"] else cap), container=band.id))
            if strip["dates"]:
                vw = strip["dw"] + 0.04
                at = ix + iw - vw if strip["owners"] else ix
                parts.append(c.text(at, sy, vw, sh, strip["dates"][i], name=f"Question {i + 1} Date", size=sp,
                                    min_size=10.5, anchor="ctr", align="r" if strip["owners"] else "l", max_lines=1,
                                    balance=False, color=(WHITE if hot else c.s["text_secondary"]) if q["by"] else cap,
                                    container=band.id))
        made.append((hot, card, idx, mark, text, parts))
    # ---- motion: the quiet cards in reading order, then the lit one
    order = [k for k in range(n) if not made[k][0]] + [k for k in range(n) if made[k][0]]
    for j, k in enumerate(order):
        hot, card, idx, mark, text, parts = made[k]
        trig = (m.step if ctx.trigger == "click" else "after") if hot else ("after" if j == 0 else "with")
        d = 0 if trig != "with" else j * 120
        m.add(card, "zoom_fade" if hot else "float_up", trig, delay=d, dur=620 if hot else 520, scale_from=0.94,
              offset=0.02, level="subtle")
        m.add(idx, "fade", "with", delay=d + 140, dur=320)
        m.add(mark, "zoom_fade", "with", delay=d + 200, dur=520, scale_from=0.6)
        m.add(text, "fade", "with", delay=d + 180, dur=420, level="subtle")
        for e in parts:
            m.add(e, "fade", "with", delay=d + 300, dur=360)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ open_questions: spotlight
MK = 0.8                            # the marker column: the lit disc and the numbered Rings stand in it
GLYPH_W = 1.9                       # the question mark's column at the right of the lead question


def _spot_plan(spec: dict):
    """Sizes and heights for the spotlight, or None: the lead question runs to three lines at 28pt at most, the
    others to two lines at 14pt, and owners and dates are on every question or on none."""
    qs = _questions(spec)
    n = len(qs)
    if not 2 <= n <= 6 or n != len(spec.get("unresolved") or []):
        return None
    if _present(qs, "owner") == "some" or _present(qs, "by") == "some":
        return None
    li = _lead(qs)
    lead, rest = qs[li], [q for i, q in enumerate(qs) if i != li]
    meta = _present(qs, "owner") == "all" or _present(qs, "by") == "all"

    def line(q):
        bits = [q["owner"]] if q["owner"] else []
        return "  ·  ".join(bits + ([_by(spec, q["by"])] if q["by"] else []))
    lw = CW - MK - GLYPH_W - 0.25
    tiers = ((56, 24), (52, 22), (48, 20), (44, 19), (40, 18), (38, 17), (36, 17), (34, 16), (32, 16), (30, 15),
             (28, 14))
    # one or two others are set larger, with the lead: at the size of five they left the foot of the slide empty
    for lpt, rpt in tiers[{1: 0, 2: 1, 3: 3, 4: 4}.get(len(rest), 5):]:
        if _n(lead["question"], "headline", lpt, lw, 1.0) > 3:
            continue
        lh = _h(lead["question"], "headline", lpt, lw, 1.0)
        mh = 0.4 if meta else 0.0
        block = max(lh + mh, 0.95)
        mpt = min(15, rpt - 2)
        mw = max((_w1(line(q), "body", mpt) for q in rest), default=0.0) + 0.05 if meta else 0.0
        if mw > 3.6:
            continue
        qw = CW - MK - (mw + 0.35 if meta else 0.0)
        if any(_n(q["question"], "body", rpt, qw, 1.12) > 2 for q in rest):
            continue
        vp = 0.17 if len(rest) <= 2 else 0.13 if len(rest) <= 3 else 0.1
        rhs = [_h(q["question"], "body", rpt, qw, 1.12) + 2 * vp for q in rest]
        total = block + 0.5 + sum(rhs)
        if total <= ROOM:
            return {"qs": qs, "li": li, "lead": lead, "rest": rest, "lpt": lpt, "rpt": rpt, "lw": lw, "lh": lh, "mh": mh,
                    "block": block, "mw": mw, "mpt": mpt, "qw": qw, "vp": vp, "rhs": rhs, "total": total, "meta": meta, "line": line}
    return None


@form("open_questions", "spotlight", original="wall", fits=lambda s: _spot_plan(s) is not None)
def open_questions_spotlight(spec: dict, ctx: Ctx):
    """The question that matters most set very large across the slide, behind a lit marker, with a question mark
    drawn in light beside it; the others follow as a quiet numbered list under a rule. For a session that has one
    question it must not leave without."""
    p = _spot_plan(spec)
    if p is None:
        return hand_back("open_questions", spec, ctx, "open_questions 'spotlight' holds 2-6 questions (the lead in three "
                         "lines at 28pt, the rest in two), with owners and dates on all or none; drawn as the wall")
    rec = ctx.deck.add("open_questions", "Title Only")
    rec.meta["variant"] = "spotlight"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lead, rest, lpt, rpt = p["lead"], p["rest"], p["lpt"], p["rpt"]
    y0 = TOP + (ROOM - p["total"]) * LIFT
    lit = _lit(c)
    tx = L + MK
    # ---- the lead: a lit disc, the question very large, its owner and date, a question mark drawn in light
    d = 0.56
    fl = _fl(lpt, 1.0)
    disc = c.shape("ellipse", L, y0 + fl / 2 - d / 2 + 0.03, d, d, name="Lead Marker", role="diagram", fill=lit,
                   overlap_ok=True, effects_raw=fx.effects(fx.glow(lit, 6, 40)) if c.dark else None)
    num = c.text(L, disc.y, d, d, str(p["li"] + 1), name="Lead Number", size=18, font_role="headline", align="ctr",
                 anchor="ctr", color=c.ink(lit), fit=False, autofit=False, balance=False, container=disc.id)
    q = c.text(tx, y0, p["lw"], p["lh"] + 0.08, lead["question"], name="Lead Question", size=lpt, min_size=lpt,
               font_role="headline", line_spacing=1.0, max_lines=3)
    meta = None
    if p["meta"]:
        meta = c.text(tx, y0 + p["lh"] + 0.12, p["lw"], 0.3, p["line"](lead), name="Lead Owner", size=15, min_size=12,
                      font_role="body_semibold", color=c.accent_text, max_lines=1, balance=False)
    # on a light surface the stroke is darker and heavier (2.0 review: a pale hairline that all but vanished on white)
    mark = _qmark(c, R, y0 + 0.04, min(2.3, p["block"] - 0.04), name="Lead Mark", color=lit, alpha=50 if c.dark else 88,
                  container=None, width=None if c.dark else 2.6)
    # ---- the rest: a quiet numbered list under a rule
    ry = y0 + p["block"] + 0.3
    rule = _hairline(c, L, ry, CW, name="List Rule")
    y = ry + 0.2
    rows = []
    for k, (qq, rh) in enumerate(zip(rest, p["rhs"])):
        idx = p["qs"].index(qq) + 1
        sep = _hairline(c, L + MK, y, CW - MK, name=f"Question {idx} Rule", alpha=40) if k else None
        tfl = _fl(rpt, 1.12)
        ring, rnum = _numbered_ring(c, L + d / 2, y + p["vp"] + tfl / 2, 0.36, idx, name=f"Question {idx}",
                                    color=c.s["text_muted"], ink=c.s["text_secondary"], pt=12)
        tt = c.text(tx, y + p["vp"], p["qw"], rh - 2 * p["vp"] + 0.04, qq["question"], name=f"Question {idx} Text",
                    size=rpt, min_size=rpt, color=c.s["text_secondary"], line_spacing=1.12, max_lines=2)
        mt = None
        if p["meta"]:
            mt = c.text(R - p["mw"], y + p["vp"] + (tfl - _fl(p["mpt"], 1.1)) / 2, p["mw"], 0.32, p["line"](qq),
                        name=f"Question {idx} Owner", size=p["mpt"], min_size=p["mpt"], color=c.s["text_secondary"], align="r",
                        max_lines=1, balance=False)
        rows.append((sep, ring, rnum, tt, mt))
        y += rh
    # ---- motion: the lead lands and its light starts breathing; the list follows quietly
    m.add(disc, "zoom_fade", "after", dur=480, scale_from=0.4, level="subtle")
    m.add(num, "fade", "with", delay=160, dur=300, level="subtle")
    m.add(q, "fade", "with", delay=120, dur=620, level="subtle")
    m.add(mark, "zoom_fade", "with", delay=300, dur=900, scale_from=0.85)
    m.add(meta, "fade", "with", delay=420, dur=400)
    living.halo(c, m, disc, pad=0.07, delay=900, period=3400)
    m.add(rule, "wipe", m.step, direction="left", dur=500)
    for k, (sep, ring, rnum, tt, mt) in enumerate(rows):
        dl = 120 + k * 120
        m.add(sep, "wipe", "with", direction="left", delay=dl, dur=420)
        m.add(ring, "zoom_fade", "with", delay=dl, dur=360, scale_from=0.5)
        m.add(rnum, "fade", "with", delay=dl + 60, dur=300)
        m.add(tt, "fade", "with", delay=dl + 60, dur=380)
        m.add(mt, "fade", "with", delay=dl + 140, dur=360)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== breakout_groups
def _groups(spec: dict) -> list[dict]:
    out = []
    for g in spec.get("breakouts") or []:
        if isinstance(g, str):
            g = {"name": g}
        if isinstance(g, dict) and _txt(g.get("name")):
            out.append({"name": _txt(g["name"]), "task": _txt(g.get("task")), "people": _txt(g.get("people")),
                        "room": _txt(g.get("room"))})
    return out


# ------------------------------------------------------------------ breakout_groups: tables
_TABLE_GRID = {1: (1, 1), 2: (1, 2), 3: (1, 3), 4: (2, 2), 5: (2, 3), 6: (2, 3)}
_TABLE_D = {1: 2.6, 2: 2.5, 3: 1.45, 4: 1.75, 5: 1.3, 6: 1.3}
_TABLE_TIERS = ((24, 20, 15), (22, 19, 15), (20, 18, 14), (19, 17, 14), (18, 16, 13.5), (17, 15, 13), (16, 14.5, 13),
                (15, 14, 12.5), (14, 13.5, 12), (13, 13, 12), (13, 12, 11.5), (12, 11, 10.5))   # name, task, people
SEATS = 8


def _seat_geom(d: float) -> tuple[float, float, float]:
    """(seat diameter, radius of the seats' centres, outer radius of the table with its seats)."""
    ds = max(0.1, min(0.17, 0.085 * d))
    rs = d / 2 + 0.08 + ds / 2
    return ds, rs, rs + ds / 2


def _tables_plan(spec: dict):
    """The room's grid, the table size and the type sizes; `tight` says the content is past what the tables hold
    (the kind's own layout still draws it, as small as it goes)."""
    gs = _groups(spec)[:6]
    n = len(gs)
    if not n:
        return None
    rows, cols = _TABLE_GRID[n]
    gx, gy = (0.45, 0.32) if cols < 3 else (0.3, 0.32)
    uw = (CW - gx * (cols - 1)) / cols
    room_row = (ROOM - gy * (rows - 1)) / rows
    d = _TABLE_D[n]
    while _seat_geom(d)[2] * 2 > room_row and d > 1.0:
        d -= 0.05
    ds, rs, ro = _seat_geom(d)
    tw = uw - 2 * ro - (0.3 if cols < 3 else 0.22)
    inner = d * 0.74                                   # the words inside the table stay clear of its Ring
    has = {k: _present(gs, k) for k in ("people", "room")}
    plan = None
    start = {1: 0, 2: 0, 3: 3, 4: 2, 5: 4, 6: 4}[n]
    top_pt = _TABLE_TIERS[start][0]
    name_pt = next((pt for pt in (24, 22, 20, 19, 18, 17, 16, 15, 14, 13, 12) if pt <= top_pt
                    and all(_n(g["name"], "headline", pt, inner, 1.0) <= 2 for g in gs)
                    and max(_h(g["name"], "headline", pt, inner, 1.0) for g in gs) <= d * 0.62), 12)
    for npt, tpt, ppt in _TABLE_TIERS[start:]:
        npt = min(npt, name_pt)
        nl = max(_n(g["name"], "headline", npt, inner, 1.0) for g in gs)
        nh = max(_h(g["name"], "headline", npt, inner, 1.0) for g in gs)
        th = max((_h(g["task"], "body", tpt, tw, 1.15) for g in gs if g["task"]), default=0.0)
        tl = max((_n(g["task"], "body", tpt, tw, 1.15) for g in gs if g["task"]), default=0)
        people = [g["people"] or _label(spec, "no_people") for g in gs] if has["people"] != "none" else []
        ph = max((_h(t, "body", ppt, tw, 1.15) for t in people), default=0.0)
        pl = max((_n(t, "body", ppt, tw, 1.15) for t in people), default=0)
        rooms = [g["room"] or _label(spec, "no_room") for g in gs] if has["room"] != "none" else []
        rw = max((_caps_w(r, 11, 1.4) for r in rooms), default=0.0)
        block = (0.34 if rooms else 0.0) + th + (0.12 + ph if people else 0.0)
        uh = max(2 * ro, block)
        need = rows * uh + gy * (rows - 1)
        ok = (nl <= 3 and nh <= d * 0.62 and tl <= (4 if rows == 1 and n <= 2 else 5) and pl <= 2 and rw <= tw
              and need <= ROOM and tw >= 1.5)
        plan = {"gs": gs, "n": n, "rows": rows, "cols": cols, "gx": gx, "gy": gy, "uw": uw, "d": d, "ds": ds, "rs": rs,
                "ro": ro, "tw": tw, "inner": inner, "npt": npt, "tpt": tpt, "ppt": ppt, "th": th, "ph": ph, "block": block,
                "uh": uh, "need": need, "people": people, "rooms": rooms, "tight": not ok}
        if ok:
            break
    return plan


def _tables_fit(spec: dict) -> bool:
    p = _tables_plan(spec) if 2 <= len(_groups(spec)) <= 6 else None
    return p is not None and not p["tight"]


@kind("breakout_groups", group="narrative",
      purpose="Who goes where in a workshop and what each group does: the groups, their tasks, the people in them and "
              "the room each one uses.",
      use_when="A workshop or training day that splits the room. 2-6 groups, each with a short `name` and a `task` of "
               "about twelve words, and `people` (a short string) and a `room` where they are known.",
      required=["headline", "breakouts"], optional=["kicker", "source", "labels"],
      limits={"breakouts": [2, 6], "name_words": 3, "task_words": 14, "people_words": 6},
      motion="The tables arrive one by one in reading order, each Ring drawing round, its seats filling, then its "
             "task beside it.",
      original="tables", fits=_tables_fit, signature={"breakouts"}, aliases=("workshop_groups", "syndicates"))
def breakout_groups(spec: dict, ctx: Ctx):
    """Each group as a round table seen from above: a Ring with its seats around it and the group's name in the
    middle, its room, task and people beside it. Suits a workshop that splits into two to six groups."""
    clamp_items(_groups(spec), 2, 6, ctx, "breakout_groups.breakouts")
    rec = ctx.deck.add("breakout_groups", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _tables_plan(spec)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these groups carry more words than the tables hold (names of three "
                            "words, tasks of fourteen); they are set as small as they go - shorten them or split the slide")
    gs, n, rows, cols, gx, gy, uw = p["gs"], p["n"], p["rows"], p["cols"], p["gx"], p["gy"], p["uw"]
    d, ds, rs, ro, tw, uh = p["d"], p["ds"], p["rs"], p["ro"], p["tw"], p["uh"]
    # with room to spare the rows stand a little apart, so the tables read as a floor, not a list
    gy = min(0.7, gy + (ROOM - p["need"]) / max(1, rows + 1)) if rows > 1 else gy
    total = rows * uh + gy * (rows - 1)
    y0 = TOP + (ROOM - total) * 0.45
    seat_col = c.s["text_muted"]
    made = []
    for i, g in enumerate(gs):
        r, k = divmod(i, cols)
        in_row = cols if r < rows - 1 else n - cols * (rows - 1)
        x0 = L + (cols - in_row) * (uw + gx) / 2                 # a short last row sits staggered, as tables in a hall
        ux, uy = x0 + k * (uw + gx), y0 + r * (uh + gy)
        cx, cy = ux + ro, uy + uh / 2
        top = c.panel(cx - d / 2, cy - d / 2, d, d, name=f"Group {i + 1} Table", prst="ellipse")
        ring = c.ring(cx, cy, d, name=f"Group {i + 1} Ring", color=c.s["brand"], thickness=0.06, role="diagram")[0]
        ring.container = top.id
        seats = []
        for s in range(SEATS):
            a = math.radians(-90 + 360 * (s + 0.5) / SEATS)
            sx, sy = cx + rs * math.cos(a), cy + rs * math.sin(a)
            seats.append(c.shape("ellipse", sx - ds / 2, sy - ds / 2, ds, ds, name=f"Group {i + 1} Seat {s + 1}",
                                 role="decor", fill=seat_col, alpha=80, overlap_ok=True))
        name = c.text(cx - p["inner"] / 2, cy - d * 0.34, p["inner"], d * 0.68, g["name"], name=f"Group {i + 1} Name",
                      size=p["npt"], min_size=min(p["npt"], 12), font_role="headline", align="ctr", anchor="ctr",
                      line_spacing=1.0, max_lines=3, container=top.id)
        tx = ux + uw - tw
        by = cy - p["block"] / 2
        words = []
        if p["rooms"]:
            words.append(_caps(c, tx, by, tw, p["rooms"][i], name=f"Group {i + 1} Room", size=11,
                               color=c.accent_text if g["room"] else _caption(c), h=0.26, anchor="t"))
            by += 0.34
        if g["task"]:
            words.append(c.text(tx, by, tw, p["th"] + 0.05, g["task"], name=f"Group {i + 1} Task", size=p["tpt"],
                                min_size=min(p["tpt"], 10.5), line_spacing=1.15, max_lines=6))
        by += p["th"]
        if p["people"]:
            words.append(c.text(tx, by + 0.12, tw, p["ph"] + 0.05, p["people"][i], name=f"Group {i + 1} People",
                                size=p["ppt"], min_size=min(p["ppt"], 10.5), color=c.s["text_secondary"] if g["people"]
                                else _caption(c), line_spacing=1.15, max_lines=3))
        made.append((top, ring, seats, name, words))
    # ---- motion: table by table in reading order, the Ring drawing round and the seats filling
    for i, (top, ring, seats, name, words) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 280
        m.add(top, "zoom_fade", trig, delay=dl, dur=520, scale_from=0.8, level="subtle")
        m.add(ring, "wheel", "with", delay=dl + 120, dur=700)
        for s, e in enumerate(seats):
            m.add(e, "zoom_fade", "with", delay=dl + 300 + s * 45, dur=260, scale_from=0.3)
        m.add(name, "fade", "with", delay=dl + 220, dur=380, level="subtle")
        for j, e in enumerate(words):
            m.add(e, "fade", "with", delay=dl + 380 + j * 90, dur=380, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ breakout_groups: cards
TAB_H = 0.4
_CARD_START = {2: 32, 3: 28, 4: 24, 6: 22}


def _tab_w(i: int, name: str) -> float:
    return 0.2 + _w1(f"{i + 1:02d}", "body_bold", 13, 1.2) + 0.14 + _caps_w(name, 12, 1.4) + 0.18


def _gcards_plan(spec: dict):
    """Card sizes and type sizes, or None: two to four groups in a row or six in two rows; each name fits the tab
    beside its number; `people` and `room` on every group or on none."""
    gs = _groups(spec)
    n = len(gs)
    if n not in (2, 3, 4, 6) or n != len(spec.get("breakouts") or []) or any(not g["task"] for g in gs):
        return None
    if _present(gs, "people") == "some" or _present(gs, "room") == "some":
        return None
    rows, cols = (1, n) if n <= 4 else (2, 3)
    gap = 0.26 if rows == 1 else 0.24
    cw = (CW - gap * (cols - 1)) / cols
    pad = 0.3 if rows == 1 else 0.24
    iw = cw - 2 * pad
    if any(_tab_w(i, g["name"]) > cw - 0.3 for i, g in enumerate(gs)):
        return None
    ppl, rm = _present(gs, "people") == "all", _present(gs, "room") == "all"
    room_row = (ROOM - gap * (rows - 1)) / rows - TAB_H
    fpt = 14 if rows == 1 else 13
    rw = max((_w1(g["room"], "body_semibold", fpt) for g in gs), default=0.0) + 0.05 if rm else 0.0
    pw = iw - (rw + 0.25 if rm else 0.0)
    if rm and rw > iw * 0.5:
        return None
    ph = max((_h(g["people"], "body", fpt, pw, 1.15) for g in gs), default=0.0) if ppl else 0.0
    pl = max((_n(g["people"], "body", fpt, pw, 1.15) for g in gs), default=0) if ppl else 0
    fh = max(ph, _lh(1, fpt)) if (ppl or rm) else 0.0
    if pl > 2:
        return None
    pt = _CARD_START[n]
    while pt >= 17:
        th = max(_h(g["task"], "headline", pt, iw, 1.05) for g in gs)
        tl = max(_n(g["task"], "headline", pt, iw, 1.05) for g in gs)
        need = pad + th + (0.36 + fh if fh else 0.0) + pad
        if tl <= 4 and need <= room_row:
            return {"gs": gs, "n": n, "rows": rows, "cols": cols, "gap": gap, "cw": cw, "pad": pad, "iw": iw, "pt": pt,
                    "fpt": fpt, "th": th, "ph": ph, "fh": fh, "rw": rw, "pw": pw, "need": need, "ppl": ppl, "rm": rm,
                    "room_row": room_row}
        pt -= 1
    return None


@form("breakout_groups", "cards", original="tables", fits=lambda s: _gcards_plan(s) is not None)
def breakout_groups_cards(spec: dict, ctx: Ctx):
    """One card per group under a tab carrying its number and name, the task large in headline type and the people
    and the room on the card's foot. For two, three, four or six groups whose tasks are the point."""
    p = _gcards_plan(spec)
    if p is None:
        return hand_back("breakout_groups", spec, ctx, "breakout_groups 'cards' holds 2, 3, 4 or 6 groups with a task "
                         "each, names that fit a tab, and people and rooms on every group or none; drawn as tables")
    rec = ctx.deck.add("breakout_groups", "Title Only")
    rec.meta["variant"] = "cards"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    gs, rows, cols, gap, cw, pad, iw, pt = (p[k] for k in ("gs", "rows", "cols", "gap", "cw", "pad", "iw", "pt"))
    ch = min(p["room_row"], p["need"] + (0.5 if rows == 1 else 0.12))
    unit = TAB_H + ch
    total = rows * unit + gap * (rows - 1)
    y0 = TOP + (ROOM - total) * LIFT
    tab_ink = c.ink(c.s["brand"])
    made = []
    for i, g in enumerate(gs):
        r, k = divmod(i, cols)
        x, ty = L + k * (cw + gap), y0 + r * (unit + gap)
        y = ty + TAB_H
        tw = _tab_w(i, g["name"])
        tab = c.shape("round2SameRect", x, ty, tw, TAB_H + 0.06, name=f"Group {i + 1} Tab", role="diagram",
                      fill=c.s["brand"], overlap_ok=True,
                      adj={"adj1": int(min(50000, c.radius() / TAB_H * 100000)), "adj2": 0})
        nw = _w1(f"{i + 1:02d}", "body_bold", 13, 1.2) + 0.06
        num = c.text(x + 0.2, ty, nw, TAB_H, f"{i + 1:02d}", name=f"Group {i + 1} Number", size=13,
                     font_role="body_bold", anchor="ctr", color=tab_ink, spacing=1.2, max_lines=1, fit=False,
                     autofit=False, balance=False, container=tab.id)
        nm = _caps(c, x + 0.2 + nw + 0.08, ty, tw - nw - 0.4, g["name"], name=f"Group {i + 1} Name", size=12,
                   color=tab_ink, h=TAB_H, container=tab.id)
        card = c.panel(x, y, cw, ch, name=f"Group {i + 1}", overlap_ok=True)
        on = {"container": card.id}
        task = c.text(x + pad, y + pad, iw, p["th"] + 0.06, g["task"], name=f"Group {i + 1} Task", size=pt,
                      min_size=pt, font_role="headline", line_spacing=1.05, max_lines=4, **on)
        foot = []
        if p["fh"]:
            fy = y + ch - pad - p["fh"]
            foot.append(_hairline(c, x + pad, fy - 0.18, iw, name=f"Group {i + 1} Rule", container=card.id))
            if p["ppl"]:
                foot.append(c.text(x + pad, fy, p["pw"], p["fh"] + 0.04, g["people"], name=f"Group {i + 1} People",
                                   size=p["fpt"], min_size=p["fpt"], color=c.s["text_secondary"], max_lines=2, **on))
            if p["rm"]:
                foot.append(c.text(x + cw - pad - p["rw"] if p["ppl"] else x + pad, fy, p["rw"], _lh(1, p["fpt"]) + 0.04,
                                   g["room"], name=f"Group {i + 1} Room", size=p["fpt"], min_size=p["fpt"],
                                   font_role="body_semibold", color=c.accent_text, align="r" if p["ppl"] else "l",
                                   max_lines=1, balance=False, **on))
        made.append((tab, num, nm, card, task, foot))
    for i, (tab, num, nm, card, task, foot) in enumerate(made):
        dl = i * 130
        trig = "after" if i == 0 else "with"
        m.add(card, "float_up", trig, delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(tab, "wipe", "with", direction="bottom", delay=dl + 200, dur=380)
        m.add(num, "fade", "with", delay=dl + 320, dur=300)
        m.add(nm, "fade", "with", delay=dl + 360, dur=300)
        m.add(task, "fade", "with", delay=dl + 260, dur=420, level="subtle")
        for j, e in enumerate(foot):
            m.add(e, "fade", "with", delay=dl + 380 + j * 60, dur=360)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== parking_lot
def _parked(spec: dict) -> list[dict]:
    out = []
    for it in spec.get("parked") or []:
        if isinstance(it, str):
            it = {"title": it}
        if isinstance(it, dict):
            t = _txt(it.get("title") or it.get("item"))
            if t:
                out.append({"title": t, "raised_by": _txt(it.get("raised_by")), "next": _txt(it.get("next"))})
    return out


def _mix(a: str, b: str, t: float) -> str:
    """The colour a tint of `a` at strength t shows over `b` (for the contrast checks of words set on it)."""
    pa, pb = [int(a[i:i + 2], 16) for i in (0, 2, 4)], [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join(f"{round(x * t + y * (1 - t)):02X}" for x, y in zip(pa, pb))


# ------------------------------------------------------------------ parking_lot: board
_BOARD_ROWS = {1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [3, 2], 6: [3, 3], 7: [4, 3], 8: [4, 4], 9: [3, 3, 3]}
_NOTE_START = {1: 30, 2: 28, 3: 24, 4: 24, 5: 22, 6: 21, 7: 19, 8: 19, 9: 18}
_TILT = (-1.6, 1.2, -0.7, 1.7, -1.2, 0.9, -1.9, 1.4, -0.5)       # degrees: notes pinned by hand, never the words
_NUDGE = (0.03, -0.02, 0.01, -0.03, 0.02, -0.01, 0.03, -0.02, 0.0)
TILT_IN = 0.08                     # words keep this far inside a tilted note, clear of its turned edges


def _board_plan(spec: dict):
    """Rows of notes on a board and the type sizes; `tight` says the notes carry more than they hold (the kind's own
    layout still draws them, as small as they go)."""
    its = _parked(spec)[:9]
    n = len(its)
    if not n:
        return None
    rows = _BOARD_ROWS[n]
    nr = len(rows)
    bp = 0.3 if nr == 1 else 0.24 if nr == 2 else 0.18          # the board's margin round its notes
    gx, gy = (0.32, 0.26) if nr < 3 else (0.28, 0.32)
    avail = ROOM - 2 * bp
    row_h = (avail - gy * (nr - 1)) / nr
    cols = max(rows)                     # one grid: a short last row keeps the notes' width and sits centred
    widths = [(CW - 2 * bp - gx * (cols - 1)) / cols] * nr
    np_ = 0.24 if nr == 1 else 0.16 if nr == 2 else 0.14
    has_by = _present(its, "raised_by") != "none"
    has_next = _present(its, "next") != "none"
    byl = [it["raised_by"] or _label(spec, "in_room") for it in its] if has_by else []
    nxt = [it["next"] or _label(spec, "no_next") for it in its] if has_next else []
    plan = None
    tpt = _NOTE_START[n]
    while tpt >= 13:
        npt = max(12.0, min(16.0, round(tpt * 0.66 * 2) / 2))
        need, lines_ok, k = 0.0, True, 0
        for r, cnt in enumerate(rows):
            tw = widths[r] - 2 * (np_ + TILT_IN)
            for _ in range(cnt):
                it = its[k]
                th = _h(it["title"], "headline", tpt, tw, 1.05)
                lines_ok &= _n(it["title"], "headline", tpt, tw, 1.05) <= 3
                nh = 0.0
                if has_next:
                    nh = _h(nxt[k], "body", npt, tw - ARROW, 1.15)
                    lines_ok &= _n(nxt[k], "body", npt, tw - ARROW, 1.15) <= 2
                if has_by:
                    lines_ok &= _caps_w(byl[k], 11, 1.2) <= tw
                need = max(need, 2 * (np_ + 0.04) + (0.28 if has_by else 0.0) + th + (0.14 + nh if has_next else 0.0))
                k += 1
        ok = lines_ok and need <= row_h
        plan = {"its": its, "n": n, "rows": rows, "nr": nr, "bp": bp, "gx": gx, "gy": gy, "row_h": row_h,
                "widths": widths, "np": np_, "tpt": tpt, "npt": npt, "need": need, "byl": byl, "nxt": nxt,
                "tight": not ok, "cols": cols}
        if ok:
            break
        tpt -= 1
    return plan


def _board_fit(spec: dict) -> bool:
    p = _board_plan(spec) if 2 <= len(_parked(spec)) <= 9 else None
    return p is not None and not p["tight"]


@kind("parking_lot", group="narrative",
      purpose="What the room parked: the points raised that are worth keeping but not for today, who raised each one "
              "and what happens to it next.",
      use_when="A workshop, review or readout that set things aside. 2-9 parked items as short titles, with "
               "`raised_by` and a `next` step where they are known. Use `open_questions` when the items are questions "
               "with owners and dates.",
      required=["headline", "parked"], optional=["kicker", "source", "labels"],
      limits={"parked": [2, 9], "title_words": 8, "next_words": 8, "raised_by_words": 3},
      motion="The board settles, then the notes are pinned to it one at a time in reading order, each pin landing "
             "last.",
      original="board", fits=_board_fit, signature={"parked"}, aliases=("parked_items", "bike_rack"))
def parking_lot(spec: dict, ctx: Ctx):
    """The parked items as notes of lit Cato green pinned to a board in one grid, each a little askew, with who
    raised it at the top and its next step written under it. Suits two to nine items set aside in a session."""
    clamp_items(_parked(spec), 2, 9, ctx, "parking_lot.parked")
    rec = ctx.deck.add("parking_lot", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _board_plan(spec)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these notes carry more than they hold (titles of eight words, next "
                            "steps of eight); they are set as small as they go - shorten them or split the slide")
    its, rows, nr, bp, gx, gy, np_ = p["its"], p["rows"], p["nr"], p["bp"], p["gx"], p["gy"], p["np"]
    tpt, npt = p["tpt"], p["npt"]
    extra = {1: 0.6, 2: 0.3, 3: 0.15}[nr]             # a note is sized to its words, with a little room to spare
    nh_ = min(p["row_h"], p["need"] + extra)
    bh = 2 * bp + nr * nh_ + gy * (nr - 1)
    by0 = TOP + (ROOM - bh) * LIFT
    board = c.panel(L, by0, CW, bh, name="Board")
    base = board.fill or c.s["panel"]
    # a note is a sheet of Cato green that catches the light at its top-left: brand green on dark looks, the
    # brand's soft green on light ones; a light-catching inner edge and a soft lift (2.0 review: notes read flat)
    tone, lift, a = ((c.s["brand"], (20, 8, 0), (52, 47, 42)) if c.dark else (c.s["accent_soft"], (18, 7, 0), (74, 64, 56)))
    gs = "".join(f'<a:gs pos="{q}">{fx.tint(tone, 100, lo, al)}</a:gs>' for q, lo, al in zip((0, 45000, 100000), lift, a))
    note_fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
                 f'<a:lin ang="{70 * 60000}" scaled="0"/></a:gradFill>')
    note_fx = fx.effects(fx.inner_light("FFFFFF", 16 if c.dark else 55, 6),
                         fx.shadow("sm" if c.dark else "md", "000000" if c.dark else "002C28"))
    made, k = [], 0
    for r, cnt in enumerate(rows):
        w = p["widths"][r]
        x_r = L + bp + (p["cols"] - cnt) * (w + gx) / 2
        for j in range(cnt):
            it = its[k]
            x = x_r + j * (w + gx)
            y = by0 + bp + r * (nh_ + gy) + _NUDGE[k]
            note = c.shape("rect", x, y, w, nh_, name=f"Note {k + 1}", role="panel", rot=_TILT[k], container=board.id,
                           overlap_ok=True, fill_raw=note_fill, line_raw=fx.rim_line(c.dark, 0.75), effects_raw=note_fx)
            note.fill = _mix(tone, base, a[-1] / 100)
            on = {"container": note.id}
            ix, iw = x + np_ + TILT_IN, w - 2 * (np_ + TILT_IN)
            pin = c.shape("ellipse", x + w / 2 - 0.09, y - 0.05, 0.18, 0.18, name=f"Note {k + 1} Pin", role="decor",
                          fill=_lit(c), overlap_ok=True, effects_raw=fx.effects(fx.shadow("sm", "000000")))
            ty = y + np_ + 0.06
            words = []
            if p["byl"]:
                # at the note's lit top any grey sinks to 3:1 on dark looks (the secondary grey too): the text colour
                words.append(_caps(c, ix, ty, iw, p["byl"][k], name=f"Note {k + 1} Raised By", size=11, spacing=1.2,
                                   color=c.s["text"] if c.dark else _quiet(c, note.fill), h=0.24,
                                   anchor="t", **on))
                ty += 0.28
            th = _h(it["title"], "headline", tpt, iw, 1.05)
            title = c.text(ix, ty, iw, th + 0.06, it["title"], name=f"Note {k + 1} Title", size=tpt,
                           min_size=min(tpt, 12), font_role="headline", line_spacing=1.05, max_lines=4, **on)
            if p["nxt"]:
                nh = _h(p["nxt"][k], "body", npt, iw - ARROW, 1.15)
                ny = ty + th + 0.14                           # under the title, as a hand would write it
                words.append(_arrow(c, ix, ny + _fl(npt, 1.15) / 2 + 0.01, name=f"Note {k + 1} Arrow",
                                    color=c.accent_text))
                words.append(c.text(ix + ARROW, ny, iw - ARROW, nh + 0.05, p["nxt"][k], name=f"Note {k + 1} Next",
                                    size=npt, min_size=min(npt, 10.5), line_spacing=1.15, max_lines=3,
                                    color=c.s["text"] if it["next"] else _quiet(c, note.fill), **on))
            made.append((note, pin, title, words))
            k += 1
    m.add(board, "fade", "after", dur=420)
    for i, (note, pin, title, words) in enumerate(made):
        dl = 120 + i * 150
        m.add(note, "zoom_fade", "with", delay=dl, dur=460, scale_from=1.08, level="subtle")
        m.add(title, "fade", "with", delay=dl + 160, dur=380, level="subtle")
        for j, e in enumerate(words):
            m.add(e, "fade", "with", delay=dl + 220 + j * 60, dur=340)
        m.add(pin, "zoom_fade", "with", delay=dl + 300, dur=260, scale_from=1.6)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ parking_lot: list
def _ledger_plan(spec: dict):
    """Column widths, row heights and type sizes for the ledger, or None: two to nine items, each with a next step,
    `raised_by` on every item or none, items in two lines and next steps in two lines at the smallest size."""
    its = _parked(spec)
    n = len(its)
    if not 2 <= n <= 9 or n != len(spec.get("parked") or []) or _present(its, "next") != "all":
        return None
    who = _present(its, "raised_by")
    if who == "some":
        return None
    head = 0.42
    rd = 0.42 if n <= 5 else 0.36 if n <= 7 else 0.3
    for ipt, npt in ((22, 17), (20, 16), (19, 15), (18, 15), (17, 14), (16, 14), (15, 13), (14, 13), (14, 12.5)):
        ww = 0.0
        if who == "all":
            ww = max(_w1(it["raised_by"], "body", npt) for it in its) + 0.05
            if ww > 2.4:
                return None
            ww = max(ww, _caps_w(_label(spec, "raised_by"), 11, 1.4))
        nw = min(4.6, max(3.4, CW * 0.34))
        iw = CW - 0.62 - (ww + 0.4 if ww else 0.0) - nw - 0.3
        nt = nw - 0.5
        rows = []
        ok = True
        for it in its:
            ih = _h(it["title"], "headline", ipt, iw, 1.05)
            xh = _h(it["next"], "body", npt, nt, 1.15)
            ok &= _n(it["title"], "headline", ipt, iw, 1.05) <= 2 and _n(it["next"], "body", npt, nt, 1.15) <= 2
            rows.append(max(ih, xh, rd))
        vp = 0.2 if n <= 3 else 0.14 if n <= 5 else 0.08 if n <= 7 else 0.05
        total = head + sum(rows) + 2 * vp * n + 0.12
        if ok and total <= ROOM:
            return {"its": its, "n": n, "head": head, "rd": rd, "ipt": ipt, "npt": npt, "ww": ww, "nw": nw, "iw": iw,
                    "nt": nt, "rows": rows, "vp": vp, "total": total, "who": who == "all"}
    return None


@form("parking_lot", "list", original="board", fits=lambda s: _ledger_plan(s) is not None)
def parking_lot_list(spec: dict, ctx: Ctx):
    """A ledger of the parked items: the item at the left, who raised it in the middle and its next step on one lit
    plate down the right, a hairline between rows. For up to nine items that each have a next step."""
    p = _ledger_plan(spec)
    if p is None:
        return hand_back("parking_lot", spec, ctx, "parking_lot 'list' holds 2-9 items, each with a next step, "
                         "`raised_by` on every item or none, items and next steps in two lines; drawn as the board")
    rec = ctx.deck.add("parking_lot", "Title Only")
    rec.meta["variant"] = "list"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    its, n, vp, rd = p["its"], p["n"], p["vp"], p["rd"]
    # rows take the slack of a short list, up to a comfortable measure
    slack = ROOM - p["total"]
    vp = vp + max(0.0, min(slack / (2 * n), 0.3 - vp)) if slack > 0 else vp
    total = p["head"] + sum(p["rows"]) + 2 * vp * n + 0.12
    y0 = TOP + (ROOM - total) * LIFT
    ix = L + 0.62
    wx = ix + p["iw"] + 0.4
    px = R - p["nw"]
    cap = c.accent_text
    heads = [_caps(c, ix, y0, p["iw"], _label(spec, "parked"), name="Column Head Item", color=cap, size=11, h=0.3)]
    if p["who"]:
        heads.append(_caps(c, wx, y0, p["ww"] + 0.2, _label(spec, "raised_by"), name="Column Head Raised By",
                           color=cap, size=11, h=0.3))
    heads.append(_caps(c, px + 0.3, y0, p["nt"], _label(spec, "next"), name="Column Head Next", color=cap, size=11,
                       h=0.3))
    ty = y0 + p["head"]
    plate = feature_panel(c, px, ty - 0.06, p["nw"], total - p["head"] + 0.06, name="Next Steps")
    rows = []
    y = ty
    for i, it in enumerate(its):
        rh = p["rows"][i] + 2 * vp
        cy = y + rh / 2
        ring, num = _numbered_ring(c, L + rd / 2, cy, rd, i + 1, name=f"Item {i + 1}", backed=True)
        title = c.text(ix, y + vp, p["iw"], p["rows"][i] + 0.04, it["title"], name=f"Item {i + 1} Title",
                       size=p["ipt"], min_size=p["ipt"], font_role="headline", line_spacing=1.05, anchor="ctr",
                       max_lines=2)
        title.meta["tabular"] = True
        cells = [title]
        if p["who"]:
            wc = c.text(wx, y + vp, p["ww"], p["rows"][i] + 0.04, it["raised_by"], name=f"Item {i + 1} Raised By",
                        size=p["npt"], min_size=p["npt"], color=c.s["text_secondary"], anchor="ctr", max_lines=1,
                        balance=False)
            wc.meta["tabular"] = True
            cells.append(wc)
        nx = c.text(px + 0.3, y + vp, p["nt"], p["rows"][i] + 0.04, it["next"], name=f"Item {i + 1} Next",
                    size=p["npt"], min_size=p["npt"], color=WHITE, anchor="ctr", max_lines=2, line_spacing=1.15,
                    container=plate.id)
        nx.meta["tabular"] = True
        rules = []
        if i < n - 1:
            rules.append(_hairline(c, ix - 0.08, y + rh, px - 0.25 - ix + 0.08, name=f"Item {i + 1} Rule"))
            rules.append(_hairline(c, px + 0.3, y + rh, p["nt"], name=f"Item {i + 1} Plate Rule", color=WHITE,
                                   alpha=28, container=plate.id))
        rows.append((ring, num, cells, nx, rules[:1], rules[1:]))
        y += rh
    for e in heads:
        m.add(e, "fade", "after" if e is heads[0] else "with", dur=360)
    for i, (ring, num, cells, nx, rules, _) in enumerate(rows):
        dl = 120 + i * 110
        m.add(ring.meta.get("disc"), "zoom_fade", "with", delay=dl, dur=380, scale_from=0.6)
        m.add(ring, "zoom_fade", "with", delay=dl, dur=380, scale_from=0.6)
        m.add(num, "fade", "with", delay=dl + 80, dur=300)
        for j, e in enumerate(cells):
            m.add(e, "fade", "with", delay=dl + 60 + j * 80, dur=360, level="subtle" if j == 0 else "standard")
        for e in rules:
            m.add(e, "wipe", "with", direction="left", delay=dl + 120, dur=420)
    m.add(plate, "wipe", m.step if ctx.trigger == "click" else "after", direction="left", dur=620, level="subtle")
    for i, (_, _, _, nx, _, prules) in enumerate(rows):
        m.add(nx, "fade", "with", delay=260 + i * 90, dur=380)
        for e in prules:
            m.add(e, "fade", "with", delay=300 + i * 90, dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== pros_cons
def _side(spec: dict, key: str) -> list[dict]:
    out = []
    for it in spec.get(key) or []:
        if isinstance(it, str):
            it = {"text": it}
        if isinstance(it, dict):
            t = _txt(it.get("text") or it.get("point"))
            if t:
                try:
                    w = int(it.get("weight") or 0)
                except (TypeError, ValueError):
                    w = 0
                out.append({"text": t, "weight": max(0, min(3, w))})
    return out


def _weighed(pros: list[dict], cons: list[dict]) -> bool:
    """Whether the slide shows weights: as soon as any point carries one (the others then weigh 1)."""
    return any(it["weight"] for it in pros + cons)


def _sum(items: list[dict], weighed: bool) -> int:
    return sum((it["weight"] or 1) if weighed else 1 for it in items)


def _subject_h(spec: dict, pt: float = 20) -> float:
    s = _txt(spec.get("subject"))
    return _h(s, "headline", pt, CW, 1.05) if s else 0.0


def _subject(c, spec: dict, y: float, pt: float = 20):
    s = _txt(spec.get("subject"))
    if not s:
        return None
    return c.text(L, y, CW, _subject_h(spec, pt) + 0.06, s, name="Subject", size=pt, min_size=pt, font_role="headline",
                  color=c.accent_text, line_spacing=1.05, max_lines=2)


def _pips(c, x: float, cy: float, w: int, *, name: str, color: str, container=None) -> list:
    """Three small dots, as many filled as the point weighs."""
    out = []
    for j in range(3):
        if j < w:
            out += c.ring(x + j * 0.16 + 0.05, cy, 0.1, name=f"{name} Pip {j + 1}", kind="disc", color=color,
                          role="decor")
        else:
            out += c.ring(x + j * 0.16 + 0.05, cy, 0.1, name=f"{name} Pip {j + 1}", color=c.s["text_muted"],
                          thickness=0.16, role="decor")
    for e in out:
        e.container = container
        e.overlap_ok = True
    return out


PIPS_W = 0.48


def _mark(c, cx: float, cy: float, d: float, pro: bool, *, name: str, container=None):
    """A filled Ring for a pro, an open one for a con."""
    if pro:
        el = c.ring(cx, cy, d, name=name, kind="disc", color=_lit(c), role="diagram")[0]
    else:
        el = c.ring(cx, cy, d, name=name, color=c.s["text_secondary"], thickness=0.16, role="diagram")[0]
    el.container = container
    return el


# ------------------------------------------------------------------ pros_cons: split
def _verdict_plan(spec: dict, w: float, start: float = 20):
    v = _txt(spec.get("verdict"))
    if not v:
        return None
    for pt in (start, 19, 18, 17, 16, 15, 14):
        if _n(v, "headline", pt, w, 1.05) <= 2:
            return {"text": v, "pt": pt, "h": _h(v, "headline", pt, w, 1.05), "ok": True}
    return {"text": v, "pt": 14, "h": _h(v, "headline", 14, w, 1.05), "ok": False}


def _split_plan(spec: dict):
    pros, cons = _side(spec, "pros")[:5], _side(spec, "cons")[:5]
    if not pros or not cons:
        return None
    weighed = _weighed(pros, cons)
    sh = _subject_h(spec)
    vw = CW - 0.5 - 1.6
    ver = _verdict_plan(spec, vw)
    vh = (max(ver["h"], 0.3) + 0.32) if ver else 0.0
    colw = (CW - 0.3) / 2
    pad = 0.26
    tw = colw - 2 * pad - 0.48 - (PIPS_W + 0.2 if weighed else 0.0)
    head = 0.54
    avail = ROOM - (sh + 0.2 if sh else 0.0) - (vh + 0.2 if ver else 0.0)
    k = max(len(pros), len(cons))
    plan = None
    for pt in ((28, 26, 24) if k == 1 else (24, 22) if k == 2 else (22,) if k == 3 else ()) + (20, 19, 18, 17, 16,
                                                                                               15, 14, 13):
        hs = [max(_h(it["text"], "body", pt, tw, 1.15), 0.26) for it in pros + cons]
        lines = max(_n(it["text"], "body", pt, tw, 1.15) for it in pros + cons)
        vp = 0.16 if k <= 2 else 0.12 if k <= 3 else 0.09 if k <= 4 else 0.06
        ph = sum(hs[:len(pros)]) + 2 * vp * len(pros)
        ch = sum(hs[len(pros):]) + 2 * vp * len(cons)
        need = head + max(ph, ch) + pad
        ok = lines <= 2 and need <= avail and (ver is None or ver["ok"])
        if not ok and pt == 13:
            # past what the columns hold: the rows close up so the points still sit inside them
            vp = max(0.02, min(vp, (avail - head - pad - max(sum(hs[:len(pros)]), sum(hs[len(pros):]))) / (2 * k)))
            need = head + max(sum(hs[:len(pros)]), sum(hs[len(pros):])) + 2 * vp * k + pad
        plan = {"pros": pros, "cons": cons, "weighed": weighed, "sh": sh, "ver": ver, "vh": vh, "vw": vw, "colw": colw,
                "pad": pad, "tw": tw, "head": head, "avail": avail, "pt": pt, "hs": hs, "vp": vp, "need": need,
                "tight": not ok}
        if ok:
            break
    return plan


def _split_fit(spec: dict) -> bool:
    ok = 1 <= len(_side(spec, "pros")) <= 5 and 1 <= len(_side(spec, "cons")) <= 5
    p = _split_plan(spec) if ok else None
    return p is not None and not p["tight"]


@kind("pros_cons", group="narrative",
      purpose="The case for and against one choice, point by point, with how much each point weighs and where the "
              "room came down.",
      use_when="A decision slide in a proposal, review or workshop. 1-5 `pros` and 1-5 `cons` as short phrases, each "
               "with an optional `weight` of 1-3; an optional `subject` (the choice being weighed) and `verdict`.",
      required=["headline", "pros", "cons"], optional=["kicker", "subject", "verdict", "source", "labels"],
      limits={"pros": [1, 5], "cons": [1, 5], "point_words": 10, "weight": [1, 3], "verdict_words": 16},
      motion="The pros come in down their column, then the cons down theirs; the verdict lands last on its lit band.",
      original="split", fits=_split_fit, signature={"pros", "cons"}, aliases=("pros_and_cons", "trade_offs"))
def pros_cons(spec: dict, ctx: Ctx):
    """Two columns under the choice being weighed: the pros with a filled Ring, the cons with an open one, each
    point's weight in dots and the verdict on a lit band across the foot. Suits one to five points a side."""
    clamp_items(_side(spec, "pros"), 1, 5, ctx, "pros_cons.pros")
    clamp_items(_side(spec, "cons"), 1, 5, ctx, "pros_cons.cons")
    rec = ctx.deck.add("pros_cons", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _split_plan(spec)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these points run longer than the columns hold (about ten words "
                            "each, a verdict of two lines); they are set as small as they go - shorten them")
    pad, colw, tw, pt, vp, hs = p["pad"], p["colw"], p["tw"], p["pt"], p["vp"], p["hs"]
    y = TOP
    subj = _subject(c, spec, y)
    if subj is not None:
        y += p["sh"] + 0.2
    colh = min(p["avail"], p["need"] + max(0.2, min(0.6, (p["avail"] - p["need"]) * 0.25)))
    block = colh + ((p["vh"] + 0.2) if p["ver"] else 0.0)
    y += (TOP + ROOM - y - block) * LIFT if subj is None else 0.0
    sides = []
    for s, (key, items, pro) in enumerate((("pros", p["pros"], True), ("cons", p["cons"], False))):
        x = L + s * (colw + 0.3)
        col = c.panel(x, y, colw, colh, name=f"{key.title()} Column")
        on = {"container": col.id}
        hm = _mark(c, x + pad + 0.15, y + 0.28, 0.3, pro, name=f"{key.title()} Mark", container=col.id)
        ht = c.text(x + pad + 0.48, y + 0.06, 2.4, 0.44, _label(spec, key), name=f"{key.title()} Title", size=22,
                    min_size=22, font_role="headline", anchor="ctr", max_lines=1, balance=False, **on)
        parts = [hm, ht]
        if p["weighed"]:
            tot = _sum(items, True)
            parts.append(_caps(c, x + colw - pad - 2.2, y + 0.06, 2.2, f"{_label(spec, 'weight')} {tot}",
                               name=f"{key.title()} Weight", color=c.accent_text, size=11, h=0.44, align="r", **on))
        parts.append(_hairline(c, x + pad, y + p["head"], colw - 2 * pad, name=f"{key.title()} Rule",
                               container=col.id))
        rows = []
        ry = y + p["head"]
        off = 0 if pro else len(p["pros"])
        for i, it in enumerate(items):
            rh = hs[off + i] + 2 * vp
            fl = _fl(pt, 1.15)
            mk = _mark(c, x + pad + 0.15, ry + vp + fl / 2 + 0.02, 0.16, pro, name=f"{key.title()} {i + 1} Mark",
                       container=col.id)
            tx = c.text(x + pad + 0.48, ry + vp, tw, hs[off + i] + 0.04, it["text"], name=f"{key.title()} {i + 1}",
                        size=pt, min_size=pt, line_spacing=1.15, max_lines=3, **on)
            row = [mk, tx]
            if p["weighed"]:
                row += _pips(c, x + colw - pad - PIPS_W, ry + vp + fl / 2 + 0.02, it["weight"] or 1,
                             name=f"{key.title()} {i + 1}", color=_lit(c) if pro else c.s["text_secondary"],
                             container=col.id)
            rows.append(row)
            ry += rh
        sides.append((col, parts, rows))
    band = []
    if p["ver"]:
        v = p["ver"]
        by = y + colh + 0.2
        plate = feature_panel(c, L, by, CW, p["vh"], name="Verdict")
        band = [plate,
                _caps(c, L + 0.3, by, 1.5, _label(spec, "verdict"), name="Verdict Label", color=WHITE, size=11,
                      h=p["vh"], container=plate.id),
                c.text(L + 0.3 + 1.6, by + (p["vh"] - v["h"]) / 2 - 0.02, p["vw"], v["h"] + 0.06, v["text"],
                       name="Verdict Text", size=v["pt"], min_size=v["pt"], font_role="headline", color=WHITE,
                       line_spacing=1.05, max_lines=2, container=plate.id)]
    if subj is not None:
        m.add(subj, "fade", "after", dur=420, level="subtle")
    for s, (col, parts, rows) in enumerate(sides):
        trig = "after" if s == 0 and subj is None else ("with" if s == 0 else (m.step if ctx.trigger == "click" else "after"))
        m.add(col, "float_up", trig, dur=520, offset=0.02, level="subtle")
        for j, e in enumerate(parts):
            m.add(e, "fade", "with", delay=140 + j * 50, dur=340)
        for i, row in enumerate(rows):
            for j, e in enumerate(row):
                m.add(e, "fade" if j else "zoom_fade", "with", delay=260 + i * 120 + j * 40, dur=360,
                      level="subtle" if j == 1 else "standard", **({} if j else {"scale_from": 0.5}))
    if band:
        m.add(band[0], "zoom_fade", m.step if ctx.trigger == "click" else "after", dur=560, scale_from=0.96,
              level="subtle")
        m.add(band[1], "fade", "with", delay=160, dur=320)
        m.add(band[2], "fade", "with", delay=220, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ pros_cons: scale
TILT_PER = 18.0                    # degrees per unit of (P - C) / (P + C): the lean is in proportion to the gap,
MAX_TILT = 10.0                    # so 6 against 3 leans 6 degrees; never past 10, a lean and never a slam
PAN_H = 0.44
CHIP_GAP = 0.06


def _scale_plan(spec: dict):
    """The beam's tilt and the stacks' sizes, or None: one to five points a side, each on one line at 13.5pt or
    more, a verdict in four lines under the fulcrum."""
    pros, cons = _side(spec, "pros"), _side(spec, "cons")
    if not (1 <= len(pros) <= 5 and 1 <= len(cons) <= 5):
        return None
    if len(pros) != len(spec.get("pros") or []) or len(cons) != len(spec.get("cons") or []):
        return None
    weighed = _weighed(pros, cons)
    P, C = _sum(pros, weighed), _sum(cons, weighed)
    theta = max(-MAX_TILT, min(MAX_TILT, TILT_PER * (P - C) / (P + C)))
    sh = _subject_h(spec, 20)
    k = max(len(pros), len(cons))
    tw = 4.1
    half = (CW - tw) / 2
    drop = half * abs(math.sin(math.radians(theta)))
    # the light end rises `drop` above the pivot: under the subject line it must clear it, elsewhere only the headline
    s_txt = _txt(spec.get("subject"))
    s_w = max((_w1(ln, "headline", 20) for ln in textfit.measure(plain(s_txt), "headline", 20, CW * 72, 1.05).lines),
              default=0.0) if s_txt else 0.0
    t = abs(math.tan(math.radians(theta)))
    rise = 0.0 if not sh else drop if theta < 0 else min(drop, max(0.0, s_w + 0.15 - CW / 2) * t)
    v = _txt(spec.get("verdict"))
    vw = CW - 2 * tw - 0.7
    for pt, chh in ((19, 0.6), (18, 0.56), (17, 0.5), (16, 0.46), (15, 0.44), (14, 0.42), (13.5, 0.4), (13, 0.38)):
        cw_t = tw - 0.56 - (PIPS_W + 0.4 if weighed else 0.2)
        if any(_n(it["text"], "body", pt, cw_t, 1.1) > 1 for it in pros + cons):
            continue
        rod = 0.34
        stack = PAN_H + CHIP_GAP + k * (chh + CHIP_GAP)
        top = max(TOP + (sh + 0.2 if sh else 0.0) + 0.24 + rise, TOP + 0.24 + drop)                       # the pivot
        bottom = top + drop + rod + stack
        if bottom > FLOOR:
            continue
        vt = None
        if v:
            vt = next(((vpt, _h(v, "body", vpt, vw - 0.5, 1.15)) for vpt in (17, 16, 15, 14)
                       if _n(v, "body", vpt, vw - 0.5, 1.15) <= 4), None)
            if vt is None or top + 0.1 + 1.05 + 0.26 + vt[1] + 0.66 > FLOOR:
                return None
        return {"pros": pros, "cons": cons, "weighed": weighed, "P": P, "C": C, "theta": theta, "sh": sh, "tw": tw,
                "half": half, "drop": drop, "pt": pt, "chh": chh, "cw_t": cw_t, "rod": rod, "stack": stack,
                "top": top, "bottom": bottom, "verdict": v, "vt": vt, "vw": vw}
    return None


@form("pros_cons", "scale", original="split", fits=lambda s: _scale_plan(s) is not None)
def pros_cons_scale(spec: dict, ctx: Ctx):
    """A balance beam on a fulcrum, tipped toward the side whose points weigh more in sum, the pros and cons stacked
    as chips under its two pans and the verdict under the fulcrum. Level when the two sides weigh the same."""
    p = _scale_plan(spec)
    if p is None:
        return hand_back("pros_cons", spec, ctx, "pros_cons 'scale' holds 1-5 points a side, each on one line, and a "
                         "verdict of four lines; drawn as the split")
    rec = ctx.deck.add("pros_cons", "Title Only")
    rec.meta["variant"] = "scale"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    subj = _subject(c, spec, TOP, 20)
    # a light scale stands a little lower, so the frame is not left empty under it
    slack = max(0.0, FLOOR - p["bottom"])
    grow = min(0.9, slack * 0.45)                 # longer rods first, then the whole scale stands a little lower
    p["rod"] += grow
    yb = p["top"] + (slack - grow) * (LIFT if subj is None else 0.25)
    cx = L + CW / 2
    th = math.radians(p["theta"])                 # > 0: the pros (left) weigh more and their end sits lower
    half, tw, chh, pt = p["half"], p["tw"], p["chh"], p["pt"]
    ends = [(cx - half * math.cos(th), yb + half * math.sin(th)), (cx + half * math.cos(th), yb - half * math.sin(th))]
    lit = _lit(c)
    # the stand: a fulcrum under the pivot, the verdict under that
    fh = 1.05 if p["verdict"] else min(2.2, max(1.05, 1.05 + grow))
    if c.dark:                                    # glass all but vanishes on black: a lit green stand, its edges lit
        edge = (f'<a:ln w="12700"><a:gradFill><a:gsLst><a:gs pos="0">{fx.tint(lit, alpha=90)}</a:gs>'
                f'<a:gs pos="100000">{fx.tint(lit, alpha=25)}</a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/>'
                f'</a:gradFill></a:ln>')
        stand = c.shape("triangle", cx - 0.55, yb + 0.1, 1.1, fh, name="Fulcrum", role="diagram", overlap_ok=True,
                        fill_raw=fx.linear([(c.s["brand"], 0, 85), (c.s["brand"], 100, 22)], 90), line_raw=edge,
                        effects_raw=fx.effects(fx.glow(lit, 6, 22)))
    else:
        stand = c.panel(cx - 0.55, yb + 0.1, 1.1, fh, name="Fulcrum", prst="triangle")
    foot = c.shape("roundRect", cx - 0.8, yb + 0.1 + fh, 1.6, 0.08, name="Fulcrum Base", role="diagram",
                   fill=c.s["brand"], adj={"adj": 50000}, overlap_ok=True)
    beam = c.shape("roundRect", cx - half - 0.12, yb - 0.06, 2 * half + 0.24, 0.12, name="Beam", role="diagram",
                   fill=c.s["brand"], rot=-p["theta"], adj={"adj": 50000}, overlap_ok=True)
    pivot = c.ring(cx, yb, 0.34, name="Pivot", kind="disc", color=lit, role="diagram")[0]
    sides = []
    for s, (key, items, pro) in enumerate((("pros", p["pros"], True), ("cons", p["cons"], False))):
        ex, ey = ends[s]
        x0 = ex - tw / 2
        py = ey + p["rod"]
        rod = living.link(c, living.Path.line((ex, ey + 0.04), (ex, py)), name=f"{key.title()} Rod",
                          color=c.s["text_muted"], width=1.4, lit=False)
        pan = c.shape("roundRect", x0, py, tw, PAN_H, name=f"{key.title()} Pan", role="diagram", fill=c.s["brand"],
                      adj={"adj": 50000}, overlap_ok=True)
        ink = c.ink(c.s["brand"])
        lw = (tw - 0.52) / 2 - 0.05
        label = _caps(c, x0 + 0.26, py, lw, _label(spec, key), name=f"{key.title()} Label", color=ink, size=12,
                      h=PAN_H, container=pan.id)
        parts = [label]
        if p["weighed"]:
            parts.append(_caps(c, x0 + tw - 0.26 - lw, py, lw, f"{_label(spec, 'weight')} {p['P'] if pro else p['C']}",
                               name=f"{key.title()} Weight", color=ink, size=12, h=PAN_H, align="r", container=pan.id))
        chips = []
        y = py + PAN_H + CHIP_GAP
        for i, it in enumerate(items):
            chip = c.panel(x0, y, tw, chh, name=f"{key.title()} {i + 1}", radius=chh / 2)
            on = {"container": chip.id}
            mk = _mark(c, x0 + 0.3, y + chh / 2, 0.16, pro, name=f"{key.title()} {i + 1} Mark", container=chip.id)
            tx = c.text(x0 + 0.52, y, p["cw_t"], chh, it["text"], name=f"{key.title()} {i + 1} Text", size=pt,
                        min_size=pt, anchor="ctr", max_lines=1, balance=False, **on)
            row = [chip, mk, tx]
            if p["weighed"]:
                row += _pips(c, x0 + tw - 0.22 - PIPS_W, y + chh / 2, it["weight"] or 1, name=f"{key.title()} {i + 1}",
                             color=lit if pro else c.s["text_secondary"], container=chip.id)
            chips.append(row)
            y += chh + CHIP_GAP
        sides.append((rod, pan, parts, chips))
    ver = []
    if p["verdict"]:
        vpt, vh = p["vt"]
        vy = yb + 0.1 + fh + 0.26
        vbox = min(FLOOR - vy, vh + 0.66)
        plate = feature_panel(c, cx - p["vw"] / 2, vy, p["vw"], vbox, name="Verdict")
        ver = [plate,
               _caps(c, cx - p["vw"] / 2 + 0.25, vy + 0.16, p["vw"] - 0.5, _label(spec, "verdict"), name="Verdict Label",
                     color=WHITE, size=11, h=0.24, anchor="t", container=plate.id),
               c.text(cx - p["vw"] / 2 + 0.25, vy + 0.44, p["vw"] - 0.5, vh + 0.05, p["verdict"], name="Verdict Text",
                      size=vpt, min_size=vpt, color=WHITE, line_spacing=1.15, max_lines=4, container=plate.id)]
    # ---- motion: the stand, the beam settling on its pivot, each side's pan and chips, the verdict last
    if subj is not None:
        m.add(subj, "fade", "after", dur=400, level="subtle")
    m.add(stand, "float_up", "after", dur=480, offset=0.02)
    m.add(foot, "wipe", "with", direction="left", delay=120, dur=360)
    m.add(beam, "wipe", "with", direction="left", delay=180, dur=620, level="subtle")
    m.add(pivot, "zoom_fade", "with", delay=320, dur=420, scale_from=0.4)
    living.halo(c, m, pivot, delay=900)
    for s, (rod, pan, parts, chips) in enumerate(sides):
        base = 520 + s * 520
        m.add(rod, "wipe", "with", direction="top", delay=base, dur=300)
        m.add(pan, "zoom_fade", "with", delay=base + 160, dur=380, scale_from=0.9, level="subtle")
        for e in parts:
            m.add(e, "fade", "with", delay=base + 260, dur=300)
        for i, row in enumerate(chips):
            m.add(row[0], "float_up", "with", delay=base + 320 + i * 90, dur=420, offset=0.015, level="subtle")
            for e in row[1:]:
                m.add(e, "fade", "with", delay=base + 420 + i * 90, dur=300)
    if abs(p["theta"]) > 0.05:
        heavy = ends[0] if p["theta"] > 0 else ends[1]
        living.packets(c, m, living.Path.line((cx, yb), heavy), name="Lean", size=0.1, speed=1.6, rest=1400,
                       delay=1600, tail=2, avoid=[(cx - 0.3, yb - 0.3, cx + 0.3, yb + 0.3)])
    if ver:
        m.add(ver[0], "zoom_fade", m.step if ctx.trigger == "click" else "after", dur=560, scale_from=0.94,
              level="subtle")
        m.add(ver[1], "fade", "with", delay=160, dur=320)
        m.add(ver[2], "fade", "with", delay=220, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples
# open_questions
_OQ_LEAST = {"headline": "What we *still need to find out*",
             "unresolved": [{"question": "Which sites need a second circuit before cutover?"},
                            {"question": "Can the guest Wi-Fi move in the first wave?"}]}
_OQ_FIVE = {"headline": "*Five things* stay open as the room leaves", "kicker": "Open questions",
            "unresolved": [{"question": "Do branch firewalls stay until the pilot ends?", "owner": "Network team",
                            "by": "Week 2", "lead": True},
                           {"question": "Which users go first?", "owner": "HR and IT", "by": "Week 1"},
                           {"question": "Who staffs the help desk on cutover night?"},
                           {"question": "Is the old VPN switched off or left idle?", "owner": "Security lead"},
                           {"question": "When do we tell the regional teams?", "owner": "Comms", "by": "Friday"}]}
_OQ_FOUR = {"headline": "Everything waits on *the data centre answer*",
            "unresolved": [{"question": "Who signs off the policy for the call centre?", "owner": "Security lead",
                            "by": "Friday"},
                           {"question": "Do the data centres keep their own internet breakout?",
                            "owner": "Network team", "by": "Week 2", "lead": True},
                           {"question": "How many contractors need access on day one?", "owner": "HR and IT",
                            "by": "Week 2"},
                           {"question": "Do pilot sites keep the old firewalls as a fallback?",
                            "owner": "Project lead", "by": "Week 4"}],
            "source": "Sample content"}
_OQ_MOST = {"headline": "Before anyone signs, these *still need answers*",
            "unresolved": [{"question": "Which branches still send voice over MPLS?", "owner": "Voice team",
                            "by": "Tuesday"},
                           {"question": "Is every office within 30 ms of a PoP?", "owner": "Network team",
                            "by": "Friday", "lead": True},
                           {"question": "Who owns the exceptions list?", "owner": "SecOps", "by": "Friday"},
                           {"question": "Does finance need a fixed IP?", "owner": "Finance IT", "by": "Monday"},
                           {"question": "What about the warehouses on 4G?", "owner": "Logistics", "by": "Wednesday"},
                           {"question": "What does the help desk need first?", "owner": "Service desk",
                            "by": "Thursday"}]}

# breakout_groups
_BG_LEAST = {"headline": "The room splits *in two* after the break",
             "breakouts": [{"name": "Sites", "task": "Agree which branches move in the first wave"},
                           {"name": "Remote users", "task": "Choose the pilot group and how they get the client"}]}
_BG_FIVE = {"headline": "Each table owns *one piece* of the plan", "kicker": "Breakout groups",
            "breakouts": [{"name": "Sites", "task": "Agree the first wave of branches", "people": "Ana, Joe",
                           "room": "Hall A"},
                          {"name": "Users", "task": "Pick the pilot group", "people": "HR and IT", "room": "Hall A"},
                          {"name": "Policy", "task": "Draft the first ten rules", "people": "Sam, Priya"},
                          {"name": "Support", "task": "Plan cutover night", "room": "Hall B"},
                          {"name": "Budget", "task": "Map the contract renewals", "people": "Lee", "room": "Hall C"}]}
_BG_FOUR = {"headline": "Where everyone goes *at eleven*", "kicker": "Breakout groups",
            "breakouts": [{"name": "Network", "task": "Map every circuit that ends this year", "people": "Ana, Joe, Priya",
                           "room": "Lisbon"},
                          {"name": "Security", "task": "Write the first ten rules of the new policy",
                           "people": "Sam and the SOC", "room": "Porto"},
                          {"name": "Service desk", "task": "List what the help desk sees on cutover night",
                           "people": "Kim and two agents", "room": "Faro"},
                          {"name": "Finance", "task": "Line up the contracts that end before the pilot",
                           "people": "Lee", "room": "Braga"}]}
_BG_MOST = {"headline": "After lunch the room *splits six ways*",
            "breakouts": [{"name": "Branches", "task": "Rank sites by contract end", "people": "Network",
                           "room": "Lisbon"},
                          {"name": "Remote", "task": "Pick the first hundred users", "people": "IT support",
                           "room": "Porto"},
                          {"name": "Cloud apps", "task": "List apps that need data rules", "people": "App owners",
                           "room": "Faro"},
                          {"name": "Policy", "task": "Draft the starting rules", "people": "Security",
                           "room": "Braga"},
                          {"name": "Operations", "task": "Staff the first cutover night", "people": "NOC",
                           "room": "Evora"},
                          {"name": "Budget", "task": "Match contracts to renewals", "people": "Finance",
                           "room": "Sintra"}]}

# parking_lot
_PL_LEAST = {"headline": "*Parked* for another day",
             "parked": [{"title": "Moving guest Wi-Fi to the new policy", "raised_by": "Dana",
                         "next": "Raise it at the March review"},
                        {"title": "Single sign-on for contractors", "raised_by": "IT support",
                         "next": "Joe scopes it next week"}]}
_PL_FIVE = {"headline": "What we set aside *this morning*", "kicker": "Parking lot",
            "parked": [{"title": "Branch printers on the old VLAN", "raised_by": "Ana",
                        "next": "Check with the print vendor"},
                       {"title": "A second PoP for the Asia offices", "raised_by": "Network team",
                        "next": "Latency test in May"},
                       {"title": "Training for the help desk", "next": "Book after the pilot"},
                       {"title": "Who pays for the extra circuits", "raised_by": "Finance"},
                       {"title": "Logging to the current SIEM", "raised_by": "SecOps",
                        "next": "Demo the integration"}]}
_PL_LIST5 = {"headline": "*Who raised what*, and where it goes next",
             "parked": [{"title": "Branch printers on the old VLAN", "raised_by": "Ana",
                         "next": "Check with the print vendor"},
                        {"title": "A second PoP for the Asia offices", "raised_by": "Network team",
                         "next": "Latency test in May"},
                        {"title": "Training for the help desk", "raised_by": "Kim", "next": "Book after the pilot"},
                        {"title": "Who pays for the extra circuits", "raised_by": "Finance",
                         "next": "Add to the budget review"},
                        {"title": "Logging to the current SIEM", "raised_by": "SecOps",
                         "next": "Demo the integration"}]}
_PL_MOST = {"headline": "Good ideas *for a later session*",
            "parked": [{"title": "Guest Wi-Fi policy", "next": "March review"},
                       {"title": "Contractor sign-on", "next": "Joe to scope"},
                       {"title": "Printers on old VLAN", "next": "Ask the vendor"},
                       {"title": "Second Asia PoP", "next": "Test in May"},
                       {"title": "Help desk training", "next": "After the pilot"},
                       {"title": "Circuit costs", "next": "Budget review"},
                       {"title": "SIEM logging", "next": "Book a demo"},
                       {"title": "IoT at warehouses", "next": "Site survey"},
                       {"title": "Mobile app access", "next": "Phase two"}]}

# pros_cons
_PC_LEAST = {"headline": "Moving the branches first *has a cost*",
             "pros": ["Old circuits retire a year early"],
             "cons": ["The pilot waits for new hardware"]}
_PC_TYPICAL = {"headline": "*The pros* tip the scale", "kicker": "Pros and cons",
               "subject": "Putting remote users on the platform this quarter",
               "pros": [{"text": "One client replaces the VPN", "weight": 3},
                        {"text": "One policy, office or home", "weight": 2},
                        {"text": "Help desk sees every session", "weight": 1}],
               "cons": [{"text": "Laptops need a new client", "weight": 2},
                        {"text": "Training before rollout", "weight": 1}],
               "verdict": "Go ahead, starting with the sales team in May"}
_PC_MOST = {"headline": "Consolidation comes out *ahead*",
            "subject": "One platform for network and security",
            "pros": [{"text": "One policy engine", "weight": 3}, {"text": "One console", "weight": 2},
                     {"text": "Fewer contracts", "weight": 2}, {"text": "Faster rollout", "weight": 1},
                     {"text": "Simpler audits", "weight": 1}],
            "cons": [{"text": "One vendor to trust", "weight": 2}, {"text": "Retraining staff", "weight": 1},
                     {"text": "Contract overlap", "weight": 1}, {"text": "Migration effort", "weight": 2}],
            "verdict": "Consolidate, with a clear exit clause"}
_PC_EVEN = {"headline": "The scale sits *level* for now",
            "pros": [{"text": "Old circuits retire early", "weight": 2}],
            "cons": [{"text": "The pilot waits on hardware", "weight": 2}]}

SAMPLES = {
    ("open_questions", "wall"): [_OQ_LEAST, _OQ_FIVE, _OQ_MOST],
    ("open_questions", "spotlight"): [{**_OQ_LEAST, "headline": "The first wave hangs on *a second circuit*"},
                                      _OQ_FOUR,
                                      {**_OQ_MOST, "headline": "*Latency to the PoP* decides the design"}],
    ("breakout_groups", "tables"): [_BG_LEAST, _BG_FIVE, _BG_MOST],
    ("breakout_groups", "cards"): [{**_BG_LEAST, "headline": "Sites and remote users *work apart* this hour"},
                                   _BG_FOUR,
                                   {**_BG_MOST, "headline": "The afternoon in *six working groups*"}],
    ("parking_lot", "board"): [_PL_LEAST, _PL_FIVE, _PL_MOST],
    ("parking_lot", "list"): [{**_PL_LEAST, "headline": "Kept *for the March review*"},
                              _PL_LIST5,
                              {**_PL_MOST, "headline": "Every parked item *leaves with a next step*"}],
    ("pros_cons", "split"): [_PC_LEAST, _PC_TYPICAL, _PC_MOST],
    ("pros_cons", "scale"): [_PC_EVEN, {**_PC_TYPICAL, "headline": "Remote access *leans* toward yes"},
                             {**_PC_MOST, "headline": "On balance, *one platform* wins"}],
}
