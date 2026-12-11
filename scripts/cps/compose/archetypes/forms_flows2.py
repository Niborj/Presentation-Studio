"""Plug-in forms for flows, stacks and hierarchies (group flows2): eight more ways to draw what moves and what holds.

sequence     steps      the exchange as numbered cards laid between the participants' columns, each pointing to its receiver
single_pass  pipeline   the engines as stations on one long pipe the traffic enters once and leaves once
layers       slices     layers standing side by side like books on a shelf, the foundation at the left
             terraces   layers as terraces stepping back and up, the foundation widest at the front
switchboard  panel      one control plate, a row per control, a slide switch and its state at the right of each row
tree         shelves    the root as a banner, each branch a shelf holding its children as chips, elbows down the left
orbit        arcs       the platform as a half Ring at the left edge, satellites on concentric arcs sweeping right
zoom_focus   callout    the whole small at the left, a cone of light opening from the focused part to its detail plate

Every form is dealt only where it holds the content (`fits`) and draws every field it is dealt
(`CPS_DRAFT_FORMS=draft_flows2 python -m cps.formcheck sequence:steps ...`).
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from ..glyphs import Pen, glyph
from .base import CW, L, R, Ctx, Motion, diagram_headline, form, frame_motion, hand_back, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
ON_LIT = "FFFFFF"                   # words and marks on a lit feature panel
FLOOR = 6.3                         # diagrams end here (the source line is below)
SMALL_ICON_AVOID = {"sandbox-security-research", "global-distribution"}   # unreadable below 0.7in


# ================================================================== shared pieces
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text, role: str, pt: float) -> float:
    return textfit.width_pt(plain(str(text)), role, pt) / 72


def _n_lines(text, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72))


def _fits(text, role: str, pt: float, w: float, lines: int) -> bool:
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, 1.1)
    return len(m.lines) <= lines and not m.broken_word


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


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    # with a margin: a lit gradient or a glass plate behind it renders a little lower than its fill says
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 5.2 else c.s["text_secondary"]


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
    """A short label in a set of them (a part's name, a state): marked tabular, as a table's cells are."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _diagram_top(spec: dict) -> float:
    """Where a diagram may start under `diagram_headline`, known before the slide exists. Measured at the narrower
    headline width of the looks that set a page number top right, so no look draws the headline deeper than this."""
    hl = plain(spec.get("headline") or "")
    one = textfit.fit(hl, "headline", 11.0 * 72, 99 * 72, 30, 24, 1.0, max_lines=1) if hl else None
    return 1.58 if (one is None or (one.fits and len(one.lines) <= 1)) else 2.0


def _rr(c, w: float, h: float, radius: float | None = None) -> dict:
    return {"adj": int(min(50000, c.radius(radius) / max(0.01, min(w, h)) * 100000))}


def _icon_names(names: list[str], size: float, surface: str = "dark"):
    """The icon each item is drawn with, when every one of them has one that reads at this size (on every item or
    on none)."""
    from ..icons import find
    out = [find(str(n), surface) for n in names]
    if not all(out) or len(set(out)) < len(out) or (size < 0.7 and any(o in SMALL_ICON_AVOID for o in out)):
        return None                                   # one icon standing for two things says nothing: numbers then
    return out


def _icon(c, name: str, x: float, y: float, size: float, label: str, el_name: str, container):
    on = container.fill if container is not None and container.fill and len(container.fill) == 6 else None
    el = c.icon(name, x, y, size, label=label, el_name=el_name, on=on)
    el.container = container.id if container is not None else None
    return el


def _box(el, pad: float = 0.0) -> tuple[float, float, float, float]:
    return el.x - pad, el.y - pad, el.x + el.w + pad, el.y + el.h + pad


# ================================================================== sequence: steps
SEQ_ROWS = 8          # rows (messages and notes) the cards hold
ARROW = 0.26          # the pointer from a card's end to its receiver's lifeline


def _steps_plan(spec: dict):
    if any(spec.get(k) for k in ("outcomes", "band", "fragment")):
        return None
    parts = spec.get("participants") or []
    if not 2 <= len(parts) <= 7 or any(not isinstance(p, dict) or p.get("id") is None or not p.get("title") for p in parts):
        return None
    ids = [str(p["id"]) for p in parts]
    if len(set(ids)) != len(ids):
        return None
    rows = spec.get("messages") or []
    if not 1 <= len(rows) <= SEQ_ROWS or any(not isinstance(it, dict) or "loop" in it for it in rows):
        return None
    for it in rows:
        if "note" in it:
            if str(it.get("at")) not in ids or not str(it["note"]).strip():
                return None
        elif str(it.get("from")) not in ids or str(it.get("to")) not in ids or str(it["from"]) == str(it["to"]) \
                or not str(it.get("text") or "").strip():
            return None
    n_p, n = len(parts), len(rows)
    pitch = CW / n_p
    xs = {pid: L + pitch * (i + 0.5) for i, pid in enumerate(ids)}
    hw = min(2.5, pitch - 0.22)
    subs = [p.get("subtitle") for p in parts if p.get("subtitle")]
    top = _diagram_top(spec) + 0.06
    legend = spec.get("legend") is not None
    y_end = FLOOR - (0.38 if legend else 0.0)
    # the lanes' headers as large as the rows below them allow: roomy rows first, else the largest that still fit
    heads = []
    for t_hi, s_hi in ((19, 14), (17, 13), (16, 12), (14, 11.5), (12, 11)):
        t_pt = _size([p["title"] for p in parts], "body_semibold", hw - 0.28, 99, t_hi, 12, 1.05, 1 if subs else 2)
        s_pt = _size(subs, "body", hw - 0.28, 99, s_hi, 11, 1.05, 2) if subs else 12
        if t_pt is None or s_pt is None:
            return None
        th = max(_h(p["title"], "body_semibold", t_pt, hw - 0.28, 1.05) for p in parts)
        sh = max((_h(s, "body", s_pt, hw - 0.28, 1.05) for s in subs), default=0.0)
        hh = th + (sh + 0.05 if subs else 0.0) + 0.26
        y0 = top + hh + 0.24
        pr = min(1.7, (y_end - y0) / n)               # the rows share the height down to the floor
        if pr >= 0.46:
            heads.append((t_pt, s_pt, th, sh, hh, y0, pr))
    if not heads:
        return None
    t_pt, s_pt, th, sh, hh, y0, pr = next((h_ for h_ in heads if h_[-1] >= 0.5), heads[0])
    ch = min(0.95, pr * 0.8)
    d = min(0.48, ch - 0.08)
    nh = min(ch - 0.06, 0.58)                         # a note's pill
    # the room each row's words have: a message between its ring and its pointer, a note inside its pill
    rooms = []
    for it in rows:
        if "note" in it:
            rooms.append(min(2.6, pitch - 0.16) - 0.3)
        else:
            span = abs(xs[str(it["to"])] - xs[str(it["from"])])
            rooms.append(span - ARROW + d / 2 + 0.1 - (0.12 + d + 0.12) - 0.16)
    for pt in [x for x in (20, 19, 18, 17, 16, 15, 14, 13, 12) if x <= max(15, t_pt + 1)]:
        ok = True
        for it, w in zip(rows, rooms):
            t = it.get("note") or it["text"]
            room_h = nh - 0.06 if "note" in it else ch - 0.1
            if not _fits(t, "body_medium", pt, w, 1 if "note" in it else 2) or _h(t, "body_medium", pt, w, 1.05) > room_h:
                ok = False
                break
        if ok:
            break
    else:
        return None
    return {"parts": parts, "ids": ids, "rows": rows, "xs": xs, "pitch": pitch, "hw": hw, "hh": hh, "th": th, "sh": sh,
            "t_pt": t_pt, "s_pt": s_pt, "top": top, "y0": y0, "pr": pr, "ch": ch, "d": d, "nh": nh, "pt": pt,
            "rooms": rooms, "legend": legend}


@form("sequence", "steps", original="classic", fits=lambda s: _steps_plan(s) is not None)
def sequence_steps(spec: dict, ctx: Ctx):
    """The exchange as numbered step cards laid between the participants' columns, read top to bottom: each card
    starts with its number on the sender's lifeline and points into the receiver's. Cato lanes are lit and light
    runs down them."""
    from ...core import contrast
    from .signature import feature_panel
    plan = _steps_plan(spec)
    if plan is None:
        return hand_back("sequence", spec, ctx, "sequence 'steps' holds 2-7 participants and up to 8 rows with no "
                         "outcomes, band or fragment, each label short enough for its card; drawn as the classic diagram")
    rec = ctx.deck.add("sequence", "Title Only")
    rec.meta["variant"] = "steps"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    parts, rows, xs, hw, hh, top = (plan[k] for k in ("parts", "rows", "xs", "hw", "hh", "top"))
    y0, pr, ch, d, pt = (plan[k] for k in ("y0", "pr", "ch", "d", "pt"))
    lit = _lit(c)
    cato = {str(p["id"]): bool(p.get("cato")) for p in parts}

    # ---- the participants, each heading its column
    heads = []
    for p in parts:
        pid = str(p["id"])
        x = xs[pid] - hw / 2
        box = feature_panel(c, x, top, hw, hh, name=f"Lane {pid}") if cato[pid] else c.panel(x, top, hw, hh, name=f"Lane {pid}")
        block = plan["th"] + (plan["sh"] + 0.05 if p.get("subtitle") else 0.0)
        ty = top + (hh - block) / 2
        t = c.text(x + 0.14, ty, hw - 0.28, plan["th"] + 0.03, p["title"], name=f"Lane {pid} Title", size=plan["t_pt"],
                   min_size=plan["t_pt"], font_role="body_semibold", color=ON_LIT if cato[pid] else c.s["text"], align="ctr",
                   line_spacing=1.05, max_lines=2, container=box.id, balance=False)
        s = c.text(x + 0.14, ty + plan["th"] + 0.05, hw - 0.28, plan["sh"] + 0.03, p["subtitle"], name=f"Lane {pid} Role",
                   size=plan["s_pt"], min_size=plan["s_pt"], color=ON_LIT if cato[pid] else c.s["text_secondary"],
                   align="ctr", line_spacing=1.05, max_lines=2, container=box.id) if p.get("subtitle") else None
        glow = living.halo(c, None, box, prst="roundRect", pad=0.05, adj=_rr(c, hw + 0.1, hh + 0.1)) if cato[pid] else None
        heads.append((box, t, s, glow))

    # ---- the rows' boxes first: a lifeline stops where a card or a note lies over it, so glass never shows it
    spans = []
    for k, it in enumerate(rows):
        y = y0 + k * pr + (pr - ch) / 2
        if "note" in it:
            at = str(it["at"])
            wn = min(min(2.6, plan["pitch"] - 0.16), _one_line(it["note"], "body_medium", pt) + 0.42)
            spans.append((xs[at] - wn / 2, xs[at] + wn / 2, y + ch / 2 - plan["nh"] / 2, y + ch / 2 + plan["nh"] / 2))
        else:
            a, b = str(it["from"]), str(it["to"])
            x0, x1 = (xs[a] - d / 2 - 0.1, xs[b] - ARROW) if xs[b] > xs[a] else (xs[b] + ARROW, xs[a] + d / 2 + 0.1)
            spans.append((x0, x1, y, y + ch))
    y_ll0 = top + hh + 0.05
    y_ll1 = y0 + (len(rows) - 1) * pr + (pr - ch) / 2 + ch + 0.1
    lifelines = {}
    for p in parts:
        pid = str(p["id"])
        path = living.Path.line((xs[pid], y_ll0), (xs[pid], y_ll1))
        cuts = sorted((sy0 - 0.03, sy1 + 0.03) for sx0, sx1, sy0, sy1 in spans if sx0 - 0.02 <= xs[pid] <= sx1 + 0.02)
        segs, ya = [], y_ll0
        for c0, c1 in cuts:
            if c0 - ya > 0.12:                        # no stubs: a sliver of line between two cards says nothing
                segs.append((ya, c0))
            ya = max(ya, c1)
        if y_ll1 - ya > 0.12:
            segs.append((ya, y_ll1))
        lines = [living.link(c, living.Path.line((xs[pid], a_), (xs[pid], b_)), name=f"Lifeline {pid} Part {j + 1}",
                             color=lit if cato[pid] else c.s["rule"], width=1.1 if cato[pid] else 0.9, lit=cato[pid],
                             dash="dash", role="decor") for j, (a_, b_) in enumerate(segs)]
        lifelines[pid] = (lines, path)

    # ---- the rows: a card per message, a pill per note
    made, cards, n_msg = [], [], 0
    for k, it in enumerate(rows):
        y = y0 + k * pr + (pr - ch) / 2
        cy = y + ch / 2
        if "note" in it:
            at = str(it["at"])
            wn = min(min(2.6, plan["pitch"] - 0.16), _one_line(it["note"], "body_medium", pt) + 0.42)
            nh = plan["nh"]
            box = c.panel(xs[at] - wn / 2, cy - nh / 2, wn, nh, name=f"Row {k + 1} Note")
            nth = _h(it["note"], "body_medium", pt, wn - 0.3, 1.05)
            t = c.text(xs[at] - wn / 2 + 0.15, cy - nth / 2 - 0.02, wn - 0.3, nth + 0.04, it["note"], name=f"Row {k + 1} Note Text",
                       size=pt, min_size=pt, font_role="body_medium", color=c.accent_text if cato[at] else c.s["text_secondary"],
                       align="ctr", anchor="ctr", line_spacing=1.05, max_lines=1, container=box.id, balance=False)
            made.append(("note", box, t, None, None, None, None))
            cards.append(box)
            continue
        n_msg += 1
        a, b = str(it["from"]), str(it["to"])
        right = xs[b] > xs[a]
        ret, risk = bool(it.get("return")), bool(it.get("risk"))
        x0, x1 = (xs[a] - d / 2 - 0.1, xs[b] - ARROW) if right else (xs[b] + ARROW, xs[a] + d / 2 + 0.1)
        card = c.panel(x0, y, x1 - x0, ch, name=f"Row {k + 1} Card")
        cards.append(card)
        tone = c.s["risk"] if risk else (c.s["text_muted"] if ret else lit)
        ring = c.ring(xs[a], cy, d, name=f"Row {k + 1} Ring", color=tone, thickness=0.13 if d >= 0.4 else 0.1,
                      role="diagram")[0]
        ring.container = card.id
        nbh = max(0.16, 0.74 * d - 0.12)              # inside the band, so the ring never reads as behind the digit
        num = c.text(xs[a] - d / 2, cy - nbh / 2, d, nbh, str(n_msg), name=f"Row {k + 1} Number", size=13 if d >= 0.42 else 11,
                     font_role="body_bold", color=c.s["text"], align="ctr", anchor="ctr", fit=False, autofit=False,
                     container=card.id)
        tx = xs[a] + d / 2 + 0.12 if right else x0 + 0.16
        tw = (x1 - 0.16 - tx) if right else (xs[a] - d / 2 - 0.12 - tx)
        # a blocked step says so with its red ring, its red line and the bar it stops at; its words stay readable
        col = c.s["text_secondary"] if ret and not risk else c.s["text"]
        lh = _h(it["text"], "body_medium", pt, tw, 1.05)
        lab = c.text(tx, cy - lh / 2 - 0.02, tw, lh + 0.04, it["text"], name=f"Row {k + 1} Label", size=pt, min_size=pt,
                     font_role="body_medium", color=col, align="l" if right else "r", anchor="ctr", line_spacing=1.05,
                     max_lines=2, container=card.id, balance=False)
        sx = x1 + 0.03 if right else x0 - 0.03
        sgn = 1 if right else -1
        stop = None
        if risk:
            # a blocked request never reaches its receiver: the line stops short against a bar
            arrow = living.link(c, living.Path.line((sx, cy), (xs[b] - sgn * 0.13, cy)), name=f"Row {k + 1} Pointer",
                                color=tone, width=1.6, lit=True)
            stop = living.link(c, living.Path.line((xs[b] - sgn * 0.1, cy - 0.13), (xs[b] - sgn * 0.1, cy + 0.13)),
                               name=f"Row {k + 1} Stop", color=tone, width=2.2, lit=True)
        else:
            arrow = living.link(c, living.Path.line((sx, cy), (xs[b] - sgn * 0.02, cy)), name=f"Row {k + 1} Pointer",
                                color=tone, width=1.6, lit=not ret, dash="dash" if ret else None, tail="triangle")
        made.append(("msg", card, lab, ring, num, arrow, stop, right))

    # ---- legend, when the slide asks for one
    legend = []
    if plan["legend"]:
        lg = spec.get("legend") or {}
        ly = FLOOR - 0.14
        entries = []
        if any(cato.values()):
            entries.append(("lit", lg.get("cato", "Cato Networks")))
        entries.append(("plain", lg.get("other", "Other parties")))
        if any(it.get("return") for it in rows):
            entries.append(("return", lg.get("return", "Response")))
        if any(it.get("risk") for it in rows):
            entries.append(("risk", lg.get("risk", "Blocked")))
        lx = L
        for kind, label in entries:
            if not str(label).strip():
                continue
            if kind == "lit":
                sw = feature_panel(c, lx, ly - 0.09, 0.32, 0.18, name="Legend Cato Swatch", radius=0.04)
            elif kind == "plain":
                sw = c.panel(lx, ly - 0.09, 0.32, 0.18, name="Legend Other Swatch", radius=0.04)
            else:
                sw = living.link(c, living.Path.line((lx, ly), (lx + 0.32, ly)), name=f"Legend {kind.title()} Line",
                                 color=c.s["risk"] if kind == "risk" else c.s["text_muted"], width=1.4,
                                 lit=kind == "risk", dash="dash" if kind == "return" else None, role="decor")
            tw_ = _one_line(label, "body", 11) + 0.08
            legend += [sw, c.text(lx + 0.42, ly - 0.11, tw_, 0.22, label, name=f"Legend {kind.title()} Text", size=11,
                                  min_size=11, color=_caption(c), max_lines=1, fit=False, autofit=False)]
            lx += 0.42 + tw_ + 0.38

    # ---- motion: the lanes, their lifelines, light down the Cato lanes, then the exchange row by row
    for i, (box, t, s, glow) in enumerate(heads):
        m.add(box, "zoom_fade", "after" if i == 0 else "with", delay=i * 70, dur=450, scale_from=0.9, level="subtle")
        living.animate_halo(m, glow, delay=i * 70 + 300, period=3000 + 200 * i)
        m.add(t, "fade", "with", delay=i * 70 + 120, dur=350, level="subtle")
        m.add(s, "fade", "with", delay=i * 70 + 160, dur=350, level="subtle")
    for i, (lines, _) in enumerate(lifelines.values()):
        for j, ln in enumerate(lines):
            m.add(ln, "wipe", "with", delay=250 + i * 50 + int(150 * (ln.y - y_ll0)), dur=300, direction="top",
                  level="subtle")
    m.stagger(legend, "fade", first="with", gap=0, dur=400)
    for j, (pid, (_, path)) in enumerate(lifelines.items()):
        if not cato[pid]:
            continue
        avoid = [_box(e, 0.02) for e in cards if e.x - 0.05 < xs[pid] < e.x + e.w + 0.05]
        for dot in living.packets(c, m, path, name=f"Lane {pid} Light", size=0.11, speed=1.1, rest=1500, delay=900 + 400 * j,
                                  t0=0.35 + 0.2 * (j % 3), tail=2, avoid=avoid):
            c.place_before(dot, cards[0])
    for k, row in enumerate(made):
        trig = m.step if k == 0 else "after"
        if row[0] == "note":
            _, box, t = row[:3]
            m.add(box, "zoom_fade", trig, dur=320, scale_from=0.85, level="subtle")
            m.add(t, "fade", "with", delay=80, dur=280, level="subtle")
            continue
        _, card, lab, ring, num, arrow, stop, right = row
        m.add(ring, "zoom_fade", trig, dur=300, scale_from=0.5, level="subtle")
        m.add(num, "fade", "with", delay=60, dur=250, level="subtle")
        m.add(card, "wipe", "with", delay=80, dur=420, direction="left" if right else "right", level="subtle")
        m.add(lab, "fade", "with", delay=220, dur=300, level="subtle")
        m.add(arrow, "wipe", "with", delay=380, dur=260, direction="left" if right else "right", level="subtle")
        m.add(stop, "fade", "with", delay=600, dur=200, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== single_pass: pipeline
def _ends_label(v, default: str) -> str:
    if isinstance(v, dict):
        return str(v.get("label") or default)
    return str(v or default)


def _pipe_plan(spec: dict):
    steps = spec.get("steps") or []
    if not 3 <= len(steps) <= 6 or any(not isinstance(s, dict) or not s.get("title") for s in steps):
        return None
    n = len(steps)
    top = _diagram_top(spec) + 0.08
    sp = (CW - 0.5) / n                      # station pitch along the pipe (a quarter inch of mouth at each end)
    tw = min(sp - 0.26, 3.0)
    has_text = any(s.get("text") for s in steps)
    d = min(1.12 if has_text else 1.5, sp * 0.6)
    ph = 0.58 if has_text else 0.72
    inp = _ends_label(spec.get("input"), "Traffic in")
    out = _ends_label(spec.get("output"), "Clean traffic")
    if _one_line(inp, "body_semibold", 13) + _one_line(out, "body_semibold", 13) > CW - 1.0:
        return None
    texts = [s.get("text") for s in steps]
    avail = FLOOR - top
    sizes = ((18, 15), (17, 14), (16, 13.5), (15, 13), (14, 12.5), (13, 12))
    for t_pt, x_pt in (((22, 15), (20, 15)) + sizes if not has_text else sizes):
        if any(not _fits(s["title"], "body_semibold", t_pt, tw, 2) for s in steps):
            continue
        if has_text and any(t and not _fits(t, "body", x_pt, tw, 6) for t in texts):
            continue
        th = max(_h(s["title"], "body_semibold", t_pt, tw, 1.05) for s in steps)
        xh = max((_h(t, "body", x_pt, tw, 1.15) for t in texts if t), default=0.0)
        block = 0.3 + 0.2 + d + 0.26 + th + (0.1 + xh if has_text else 0.0)
        if block <= avail:
            break
    else:
        return None
    y_lab = top + (avail - block) * 0.42
    y_c = y_lab + 0.3 + 0.2 + d / 2
    icons = _icon_names([s.get("icon") or s["title"] for s in steps], d * 0.48)
    return {"steps": steps, "n": n, "sp": sp, "tw": tw, "d": d, "ph": ph, "inp": inp, "out": out, "t_pt": t_pt,
            "x_pt": x_pt, "th": th, "xh": xh, "y_lab": y_lab, "y_c": y_c, "icons": icons}


@form("single_pass", "pipeline", original="classic", fits=lambda s: _pipe_plan(s) is not None)
def single_pass_pipeline(spec: dict, ctx: Ctx):
    """The inspection engines as stations on one long pipe: the traffic enters at the left once, passes through
    every station and leaves at the right once, light running through it the whole time. Each engine is named
    under its station; a highlighted one is ringed and breathes."""
    plan = _pipe_plan(spec)
    if plan is None:
        return hand_back("single_pass", spec, ctx, "single_pass 'pipeline' holds 3-6 engines with short titles and "
                         "text; drawn as the classic loops")
    rec = ctx.deck.add("single_pass", "Title Only")
    rec.meta["variant"] = "pipeline"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    steps, n, sp, tw, d, ph, y_c = (plan[k] for k in ("steps", "n", "sp", "tw", "d", "ph", "y_c"))
    lit = _lit(c)
    hl = next((i for i, s in enumerate(steps) if s.get("highlight")), None)
    # ---- the pipe, its core of light, and where the traffic comes in and goes out
    pipe = c.panel(L, y_c - ph / 2, CW, ph, name="Pipe", prst="roundRect", adj={"adj": 50000})
    core_path = living.Path.line((L + 0.14, y_c), (R - 0.1, y_c))
    core = living.link(c, core_path, name="Pipe Core", color=lit, width=1.8, lit=True, tail="triangle")
    ends = [c.text(L + 0.1, plan["y_lab"], 4.5, 0.3, plan["inp"], name="Source Label", size=13, min_size=13,
                   font_role="body_semibold", color=c.s["text_secondary"], anchor="b", max_lines=1, balance=False),
            c.text(R - 4.6, plan["y_lab"], 4.5, 0.3, plan["out"], name="Destination Label", size=13, min_size=13,
                   font_role="body_semibold", color=c.s["text_secondary"], align="r", anchor="b", max_lines=1, balance=False)]
    # ---- the stations: a disc collared on the pipe, the engine's name and text under it
    stations, boxes = [], []
    y_t = y_c + d / 2 + 0.26
    for i, st in enumerate(steps):
        x = L + 0.25 + sp * (i + 0.5)
        on = i == hl
        disc = c.panel(x - d / 2, y_c - d / 2, d, d, name=f"Engine {i + 1}", prst="ellipse")
        disc.container = pipe.id
        collar = c.ring(x, y_c, d + 0.14, name=f"Engine {i + 1} Collar", color=c.s["ring"] if on else c.s["brand"],
                        thickness=0.12 if on else 0.045, role="diagram")[0]
        if plan["icons"]:
            s_ = d * 0.48
            mark = _icon(c, plan["icons"][i], x - s_ / 2, y_c - s_ / 2, s_, plain(st["title"]), f"Engine {i + 1} Icon", disc)
        else:
            mark = c.text(x - d / 2, y_c - 0.2, d, 0.4, f"{i + 1:02d}", name=f"Engine {i + 1} Number", size=16,
                          font_role="body_bold", color=c.accent_text if on else c.s["text"], align="ctr", anchor="ctr",
                          fit=False, autofit=False, container=disc.id)
        title = c.text(x - tw / 2, y_t, tw, plan["th"] + 0.04, st["title"], name=f"Engine {i + 1} Title",
                       size=plan["t_pt"], min_size=plan["t_pt"], font_role="body_semibold",
                       color=c.accent_text if on else c.s["text"], align="ctr", line_spacing=1.05, max_lines=2)
        body = c.text(x - tw / 2, y_t + plan["th"] + 0.1, tw, plan["xh"] + 0.04, st["text"], name=f"Engine {i + 1} Text",
                      size=plan["x_pt"], min_size=plan["x_pt"], color=c.s["text_secondary"], align="ctr",
                      max_lines=6) if st.get("text") else None
        stations.append((x, disc, collar, mark, title, body, on))
        boxes.append((x - d / 2 - 0.08, y_c - d / 2, x + d / 2 + 0.08, y_c + d / 2))
    # ---- motion: the pipe lays in from the left, each station lands as the light reaches it
    m.add(pipe, "wipe", "after", dur=1400, direction="left", level="subtle")
    m.add(core, "wipe", "with", delay=200, dur=1600, direction="left", level="subtle")
    m.add(ends[0], "fade", "with", delay=100, dur=400)
    for i, (x, disc, collar, mark, title, body, on) in enumerate(stations):
        t = 300 + int(1500 * (x - L) / CW)
        m.add(disc, "zoom_fade", "with", delay=t, dur=450, scale_from=0.6, level="subtle")
        m.add(collar, "zoom_fade", "with", delay=t, dur=450, scale_from=0.6, level="subtle")
        m.add(mark, "fade", "with", delay=t + 120, dur=350, level="subtle")
        m.add(title, "fade", "with", delay=t + 160, dur=400, level="subtle")
        m.add(body, "fade", "with", delay=t + 240, dur=400)
        if on:
            living.halo(c, m, collar, delay=t + 500)
    m.add(ends[1], "fade", "with", delay=1800, dur=400)
    for dot in living.packets(c, m, core_path, name="Pipe Light", size=0.13, speed=1.6, rest=600, delay=2000, t0=0.3,
                              count=2, tail=2, avoid=boxes):
        c.place_before(dot, stations[0][1])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== layers: shared
def _layer_list(spec: dict):
    ls = spec.get("layers") or []
    if spec.get("explode") or not 2 <= len(ls) <= 6:
        return None
    for ly in ls:
        if not isinstance(ly, dict) or not ly.get("title"):
            return None
        items = ly.get("items")
        if not isinstance(items, list) or not 1 <= len(items) <= 6 or any(not str(x).strip() for x in items):
            return None
    return ls


# ================================================================== layers: slices
def _slices_plan(spec: dict):
    ls = _layer_list(spec)
    if ls is None:
        return None
    order = list(reversed(ls))                       # the foundation stands at the left
    n = len(order)
    gap = 0.2
    sw = (CW - gap * (n - 1)) / n
    top = _diagram_top(spec) + 0.1
    lit_i = next((i for i, ly in enumerate(order) if ly.get("highlight")), None)
    lift = 0.2 if lit_i is not None else 0.0
    tbw = sw - min(0.55, sw * 0.24)                  # the tab: a folder tab, narrower than the face
    pad = 0.24
    cols = 2 if sw >= 3.8 and max(len(ly["items"]) for ly in ls) > 3 else 1
    colw = (sw - 2 * pad - 0.3 * (cols - 1)) / cols
    n_pt = _size([ly["title"] for ly in ls], "headline", tbw - 0.34, 99, 19, 13, 1.0, 2)
    if n_pt is None:
        return None
    tab_h = max(_h(ly["title"], "headline", n_pt, tbw - 0.34, 1.0) for ly in ls) + 0.28
    num_pt = 48 if sw >= 3.5 else (36 if sw >= 2.5 else 26)     # the volume number at each book's foot
    numeral = _h("01", "headline", num_pt, 3.0, 1.0) + 0.1
    face = FLOOR - top - lift - tab_h
    for i_pt in (20, 19, 18, 17, 16, 15, 14, 13, 12):
        if any(not _fits(x, "body", i_pt, colw, 2) for ly in ls for x in ly["items"]):
            continue
        need = 0.0
        for ly in ls:
            per = math.ceil(len(ly["items"]) / cols)
            hs = [_h(x, "body", i_pt, colw, 1.1) for x in ly["items"]]
            col_h = [sum(hs[j * per:(j + 1) * per]) + 0.2 * (len(hs[j * per:(j + 1) * per]) - 1) for j in range(cols)]
            need = max(need, max(col_h))
        if need + 2 * pad + numeral <= face:
            break
    else:
        return None
    # the books stand on the shelf at the floor, as tall as their parts need and never squat: a sparse stack leaves
    # air above the books, not an empty face
    fh = min(face, max(face * 0.62, need + 2 * pad + numeral + 0.6))
    return {"order": order, "n": n, "gap": gap, "sw": sw, "top": top, "lit_i": lit_i, "lift": lift, "tbw": tbw,
            "pad": pad, "cols": cols, "colw": colw, "n_pt": n_pt, "tab_h": tab_h, "i_pt": i_pt, "num_pt": num_pt,
            "fh": fh}


@form("layers", "slices", original="bars", fits=lambda s: _slices_plan(s) is not None)
def layers_slices(spec: dict, ctx: Ctx):
    """Layers standing side by side like books on a shelf, the foundation at the left: each slice carries its name
    on a tab at the top, its parts on the face and its number at the foot. The highlighted layer stands a little
    taller and lit; light runs along the shelf from the foundation up."""
    from .signature import feature_panel
    plan = _slices_plan(spec)
    if plan is None:
        return hand_back("layers", spec, ctx, "layers 'slices' holds 2-6 layers of 1-6 short items each; drawn as bars")
    rec = ctx.deck.add("layers", "Title Only")
    rec.meta["variant"] = "slices"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    order, n, gap, sw, top, lit_i, lift, tbw, pad = (plan[k] for k in ("order", "n", "gap", "sw", "top", "lit_i", "lift",
                                                                       "tbw", "pad"))
    cols, colw, n_pt, tab_h, i_pt = (plan[k] for k in ("cols", "colw", "n_pt", "tab_h", "i_pt"))
    lit = _lit(c)
    books = []
    for i, ly in enumerate(order):
        on = i == lit_i
        x = L + i * (sw + gap)
        fy = FLOOR - plan["fh"] - (lift if on else 0.0)
        ty = fy - tab_h
        fh = FLOOR - fy
        tab = feature_panel(c, x, ty, tbw, tab_h + 0.12, name=f"Layer {i + 1} Tab") if on else \
            c.panel(x, ty, tbw, tab_h + 0.12, name=f"Layer {i + 1} Tab")
        face = feature_panel(c, x, fy, sw, fh, name=f"Layer {i + 1} Face") if on else c.panel(x, fy, sw, fh, name=f"Layer {i + 1} Face")
        name = c.text(x + 0.17, ty + 0.14, tbw - 0.34, tab_h - 0.2, ly["title"], name=f"Layer {i + 1} Name", size=n_pt,
                      min_size=n_pt, font_role="headline", color=ON_LIT if on else c.s["text"], line_spacing=1.0,
                      max_lines=2, container=tab.id, balance=False)
        per = math.ceil(len(ly["items"]) / cols)
        parts = []
        for j, it in enumerate(ly["items"]):
            col, row = divmod(j, per)
            ix = x + pad + col * (colw + 0.3)
            above = ly["items"][col * per:j]
            iy = fy + pad + sum(_h(a, "body", i_pt, colw, 1.1) for a in above) + 0.2 * len(above)
            ih = _h(it, "body", i_pt, colw, 1.1)
            if row:
                parts.append(_hairline(c, ix, iy - 0.1, colw, name=f"Layer {i + 1} Rule {j}",
                                       color=ON_LIT if on else None, alpha=40 if on else 55))
            parts.append(_cell(c, ix, iy, colw, ih + 0.04, it, name=f"Layer {i + 1} Part {j + 1}", size=i_pt,
                               min_size=i_pt, color=ON_LIT if on else c.s["text_secondary"], line_spacing=1.1, max_lines=2,
                               container=face.id, balance=False))
        nh = _h("01", "headline", plan["num_pt"], 3.0, 1.0) + 0.04
        num = c.text(x + pad, FLOOR - pad + 0.06 - nh, plan["num_pt"] / 72 * 1.6, nh, f"{i + 1:02d}",
                     name=f"Layer {i + 1} Number", size=plan["num_pt"], min_size=plan["num_pt"], font_role="headline",
                     color=ON_LIT if on else c.accent_text, anchor="b", line_spacing=1.0, max_lines=1, fit=False,
                     autofit=False, container=face.id)
        glow = living.halo(c, None, face, prst="roundRect", pad=0.05, adj=_rr(c, sw + 0.1, fh + 0.1)) if on else None
        books.append((tab, face, name, parts, num, glow))
    shelf_y = FLOOR + 0.07
    shelf = _hairline(c, L, shelf_y, CW, name="Shelf", color=lit, alpha=80)
    # ---- motion: the shelf, then the books stand up one after another from the foundation
    m.add(shelf, "wipe", "after", dur=600, direction="left")
    for i, (tab, face, name, parts, num, glow) in enumerate(books):
        trig = m.step if i == 0 else "after"
        m.add(face, "float_up", trig, dur=520, offset=0.03, level="subtle")
        m.add(tab, "float_up", "with", delay=60, dur=520, offset=0.03, level="subtle")
        m.add(name, "fade", "with", delay=200, dur=380, level="subtle")
        m.add(num, "fade", "with", delay=240, dur=380, level="subtle")
        m.stagger(parts, "fade", first="with", gap=50, dur=300, level="subtle")
        living.animate_halo(m, glow, delay=400, period=3200)
    living.packets(c, m, living.Path.line((L + 0.1, shelf_y), (R - 0.1, shelf_y)), name="Shelf Light", size=0.11,
                   speed=1.4, rest=1200, delay=600, t0=0.5, tail=2)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== layers: terraces
SEP = "  ·  "


def _pack(items, pt: float, room: float):
    """A terrace's parts as lines, each part whole on one line and the separators only between parts on a line."""
    lines, cur = [], ""
    for it in (str(x) for x in items):
        if _one_line(it, "body", pt) > room:
            return None
        nxt = cur + SEP + it if cur else it
        if cur and _one_line(nxt, "body", pt) > room:
            lines.append(cur)
            cur = it
        else:
            cur = nxt
    return "\n".join(lines + [cur])


def _terraces_plan(spec: dict):
    ls = _layer_list(spec)
    if ls is None:
        return None
    order = list(reversed(ls))                       # the foundation is the front terrace
    n = len(order)
    top = _diagram_top(spec) + 0.12
    td = 0.2 if n <= 4 else 0.13                     # how much of each terrace's top shows
    avail = FLOOR - top
    fh = min(1.05 if n > 3 else 1.45, (avail - td * n) / n)
    if fh < 0.5:
        return None
    base_inset = min(0.75, (CW - 6.2) / (2 * max(1, n - 1)))
    for n_pt, i_pt in ((26, 19), (24, 18), (22, 17), (20, 16), (19, 15), (18, 15), (17, 14), (16, 13.5), (15, 13),
                       (14, 12)):
        if n_pt / 72 > fh * 0.38:                    # a name never outweighs its terrace
            continue
        nw = max(_one_line(ly["title"], "headline", n_pt) for ly in ls)
        if nw > 3.2:
            if any(not _fits(ly["title"], "headline", n_pt, 3.2, 2) for ly in ls):
                continue
            nw = 3.2
        lines = max(1, min(3, int((fh - 0.16) / (i_pt * 1.15 / 72))))
        nh = max(_h(ly["title"], "headline", n_pt, nw + 0.02, 1.0) for ly in ls)
        if nh > fh - 0.12:
            continue
        # the upper terraces are the narrowest and often carry the longest lists: rather than wrap there while the
        # wide ones below have room, every terrace steps back less (to a third of an inch at least) so each keeps its
        # parts on one line
        inset = base_inset
        need = [0.36 + nw + 0.4 + 0.36 + 0.06 + _one_line(SEP.join(str(x) for x in ly["items"]), "body", i_pt)
                for ly in order]
        if n > 1 and need[0] <= CW:
            one = min((CW - need[i]) / (2 * i) for i in range(1, n))
            if one >= 0.3:
                inset = min(base_inset, one)
        ws = [CW - 2 * inset * i for i in range(n)]
        ok = True
        for i, ly in enumerate(order):
            room = ws[i] - 0.36 - nw - 0.4 - 0.36
            packed = _pack(ly["items"], i_pt, room - 0.05)
            if packed is None or packed.count("\n") + 1 > lines:
                ok = False
                break
        if ok:
            break
    else:
        return None
    block = n * (fh + td)
    y_base = FLOOR - (avail - block) * 0.45          # the front face's foot
    return {"order": order, "n": n, "td": td, "fh": fh, "inset": inset, "ws": ws, "n_pt": n_pt, "i_pt": i_pt, "nw": nw,
            "lines": lines, "y_base": y_base}


@form("layers", "terraces", original="bars", fits=lambda s: _terraces_plan(s) is not None)
def layers_terraces(spec: dict, ctx: Ctx):
    """Layers as terraces stepping back and up from the front, the foundation widest, each carrying its name and
    its parts on its front face. They rise from the foundation; the highlighted one is lit, light running along its lip."""
    from .signature import feature_panel
    plan = _terraces_plan(spec)
    if plan is None:
        return hand_back("layers", spec, ctx, "layers 'terraces' holds 2-6 layers whose names and parts fit their "
                         "terrace; drawn as bars")
    rec = ctx.deck.add("layers", "Title Only")
    rec.meta["variant"] = "terraces"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    order, n, td, fh, inset, ws, nw = (plan[k] for k in ("order", "n", "td", "fh", "inset", "ws", "nw"))
    lit = _lit(c)
    made = []
    for i, ly in enumerate(order):
        on = bool(ly.get("highlight")) and not any(o.get("highlight") for o in order[:i])
        w = ws[i]
        x = L + inset * i
        y = plan["y_base"] - (i + 1) * fh - i * td
        # the strip of top surface behind the face: light falls on its front edge
        k = inset * 0.55
        pen = Pen().poly([(x, y), (x + w, y), (x + w - k, y - td), (x + k, y - td)])
        a_front, a_back = (34, 6) if on else ((20, 4) if c.dark else (16, 3))
        tread = glyph(c, pen, name=f"Terrace {i + 1} Top", color=lit, role="decor", cut=None, lift=False,
                      fill_raw=fx.linear([(lit, 0, a_back), (lit, 100, a_front)], 90), line_raw=NOLINE, effects_raw="")
        face = feature_panel(c, x, y, w, fh, name=f"Terrace {i + 1}") if on else c.panel(x, y, w, fh, name=f"Terrace {i + 1}")
        nh = _h(ly["title"], "headline", plan["n_pt"], nw + 0.02, 1.0)
        name = c.text(x + 0.36, y + (fh - nh) / 2, nw + 0.02, nh + 0.03, ly["title"], name=f"Terrace {i + 1} Name",
                      size=plan["n_pt"], min_size=plan["n_pt"], font_role="headline", color=ON_LIT if on else c.s["text"],
                      line_spacing=1.0, max_lines=2, container=face.id, balance=False)
        rule = _hairline(c, x + 0.36 + nw + 0.2, y + 0.16, 0, name=f"Terrace {i + 1} Rule", vertical=True,
                         length=fh - 0.32, color=ON_LIT if on else None, alpha=40 if on else 55)
        iw = w - 0.36 - nw - 0.4 - 0.36
        text = _pack(ly["items"], plan["i_pt"], iw - 0.05)
        ih = _h(text, "body", plan["i_pt"], iw, 1.15)
        items = _cell(c, x + 0.36 + nw + 0.4, y + (fh - ih) / 2, iw, ih + 0.04, text, name=f"Terrace {i + 1} Parts",
                      size=plan["i_pt"], min_size=plan["i_pt"], color=ON_LIT if on else c.s["text_secondary"],
                      max_lines=plan["lines"], container=face.id, balance=False)
        made.append((tread, face, name, rule, items, on, x, y, w))
    # ---- motion: the foundation lands, each terrace rises on the one below
    for i, (tread, face, name, rule, items, on, x, y, w) in enumerate(made):
        trig = m.step if i else "after"
        m.add(face, "float_up", trig, dur=560, offset=0.03, level="subtle")
        m.add(tread, "fade", "with", delay=200, dur=400, level="subtle")
        m.add(name, "fade", "with", delay=180, dur=380, level="subtle")
        m.add(rule, "wipe", "with", delay=240, dur=300, direction="top")
        m.add(items, "fade", "with", delay=300, dur=400, level="subtle")
        if on:
            living.halo(c, m, face, prst="roundRect", pad=0.05, adj=_rr(c, w + 0.1, fh + 0.1), delay=500, period=3400)
            # light runs along the lit terrace's lip, where its top meets its face
            living.packets(c, m, living.Path.line((x + 0.3, y), (x + w - 0.3, y)), name=f"Terrace {i + 1} Light",
                           size=0.1, speed=1.3, rest=1400, delay=900, t0=0.3, tail=2)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== switchboard: panel
ON_WORDS = {"on", "true", "1", "yes"}
OFF_WORDS = {"off", "false", "0", "no"}


def _state(it: dict) -> tuple[bool, str]:
    s = str(it.get("state", "on")).strip()
    on = s.lower() in ON_WORDS
    word = "On" if on else ("Off" if s.lower() in OFF_WORDS else s[:1].upper() + s[1:])
    return on, word


def _part(it: dict) -> bool:
    """A state that is neither on nor off ("pilot", "partial", "phase two"): its switch is drawn half way."""
    s = str(it.get("state", "on")).strip().lower()
    return s not in ON_WORDS and s not in OFF_WORDS


def _panel_plan(spec: dict):
    items = spec.get("items") or []
    if not 3 <= len(items) <= 9 or any(not isinstance(it, dict) or not it.get("title") for it in items):
        return None
    n = len(items)
    top = _diagram_top(spec) + 0.04
    avail = FLOOR - top
    words = [_state(it)[1] for it in items]
    has_text = any(it.get("text") for it in items)
    pad_x, pad_y = 0.42, 0.12
    for t_pt, x_pt, sw_h in ((22, 17, 0.5), (21, 16.5, 0.47), (20, 16, 0.44), (19, 15, 0.42), (18, 15, 0.4),
                             (17, 14, 0.38), (16, 13.5, 0.36),
                             (15, 13, 0.34), (14, 13, 0.32)):
        ww = max(_one_line(w, "body_semibold", x_pt) for w in words) + 0.06
        zone = ww + 0.2 + sw_h * 2.1                 # the state word and the switch, at the right of every row
        tcw = min(4.4 if has_text else CW - 2 * pad_x - zone - 0.4, max(_one_line(it["title"], "body_semibold", t_pt)
                                                                         for it in items) + 0.1)
        if not has_text and any(not _fits(it["title"], "body_semibold", t_pt, tcw, 1) for it in items):
            continue
        if has_text and any(not _fits(it["title"], "body_semibold", t_pt, tcw, 2) for it in items):
            continue
        xw = CW - 2 * pad_x - tcw - 0.4 - zone - 0.4
        if has_text and (xw < 2.5 or any(it.get("text") and not _fits(it["text"], "body", x_pt, xw, 2) for it in items)):
            continue
        rh_need = max(max(_h(it["title"], "body_semibold", t_pt, tcw, 1.05) for it in items),
                      max((_h(it["text"], "body", x_pt, xw, 1.15) for it in items if it.get("text")), default=0.0),
                      sw_h) + 0.16
        if n * rh_need + 2 * pad_y <= avail:
            break
    else:
        return None
    full = (avail - 2 * pad_y) / n
    rh = min(max(rh_need + 0.36, full * 0.8), full)  # a short panel still fills the frame
    ph = n * rh + 2 * pad_y
    y = top + (avail - ph) * 0.3
    return {"items": items, "n": n, "t_pt": t_pt, "x_pt": x_pt, "sw_h": sw_h, "ww": ww, "tcw": tcw, "xw": xw,
            "has_text": has_text, "rh": rh, "ph": ph, "y": y, "pad_x": pad_x, "pad_y": pad_y}


@form("switchboard", "panel", original="toggles", fits=lambda s: _panel_plan(s) is not None)
def switchboard_panel(spec: dict, ctx: Ctx):
    """One control panel plate with a row per control: its name and what it does at the left, and at the right a
    slide switch with its state written beside it. On sits right and lit, off sits left and quiet, and a state that
    is neither ("pilot") sits half way in an outlined track; the switches that are on slide home one after another."""
    plan = _panel_plan(spec)
    if plan is None:
        return hand_back("switchboard", spec, ctx, "switchboard 'panel' holds 3-9 controls with short names and "
                         "one-line text; drawn as toggles")
    rec = ctx.deck.add("switchboard", "Title Only")
    rec.meta["variant"] = "panel"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    items, n, rh, ph, y0, pad_x, pad_y = (plan[k] for k in ("items", "n", "rh", "ph", "y", "pad_x", "pad_y"))
    sw_h, ww = plan["sw_h"], plan["ww"]
    sw_w = sw_h * 2.1
    lit = _lit(c)
    plate = c.panel(L, y0, CW, ph, name="Control Plate")
    rows = []
    for i, it in enumerate(items):
        on, word = _state(it)
        part = _part(it)
        y = y0 + pad_y + i * rh
        cy = y + rh / 2
        rule = _hairline(c, L + pad_x, y, CW - 2 * pad_x, name=f"Control {i + 1} Rule") if i else None
        th = _h(it["title"], "body_semibold", plan["t_pt"], plan["tcw"], 1.05)
        title = c.text(L + pad_x, cy - th / 2, plan["tcw"], th + 0.03, it["title"], name=f"Control {i + 1} Title",
                       size=plan["t_pt"], min_size=plan["t_pt"], font_role="body_semibold",
                       color=c.s["text"] if (on or part) else c.s["text_secondary"], line_spacing=1.05, max_lines=2,
                       container=plate.id, balance=False)
        text = None
        if it.get("text"):
            xh = _h(it["text"], "body", plan["x_pt"], plan["xw"], 1.15)
            text = c.text(L + pad_x + plan["tcw"] + 0.4, cy - xh / 2, plan["xw"], xh + 0.03, it["text"],
                          name=f"Control {i + 1} Text", size=plan["x_pt"], min_size=plan["x_pt"], color=c.s["text_secondary"],
                          max_lines=2, container=plate.id, balance=False)
        sx = R - pad_x - sw_w
        sy = cy - sw_h / 2
        if on:
            track = c.shape("roundRect", sx, sy, sw_w, sw_h, name=f"Control {i + 1} Switch", role="panel", fill=lit,
                            adj={"adj": 50000}, container=plate.id,
                            effects_raw=fx.effects(fx.glow(lit, 6 * living.strength(c), 30)) if c.dark else None)
        elif part:
            # neither on nor off: a track outlined in the lit colour, faintly filled, its knob half way
            track = c.shape("roundRect", sx, sy, sw_w, sw_h, name=f"Control {i + 1} Switch", role="panel",
                            adj={"adj": 50000}, container=plate.id, effects_raw="",
                            fill_raw=fx.linear([(lit, 0, 22 if c.dark else 16), (lit, 100, 10 if c.dark else 6)], 90),
                            line_raw=c.line_xml(lit, 1.5))
        elif c.relief:
            track = c.pressed("roundRect", sx, sy, sw_w, sw_h, name=f"Control {i + 1} Switch", adj={"adj": 50000},
                              container=plate.id)
        else:
            track = c.shape("roundRect", sx, sy, sw_w, sw_h, name=f"Control {i + 1} Switch", role="panel",
                            fill=c.s["panel"], line=c.s["panel_line"] if c.dark else c.s["rule"], adj={"adj": 50000},
                            container=plate.id)
        kd = sw_h - 0.1
        kx = sx + sw_w - kd - 0.05 if on else (sx + (sw_w - kd) / 2 if part else sx + 0.05)
        if part:
            knob = c.shape("ellipse", kx, sy + 0.05, kd, kd, name=f"Control {i + 1} Knob", role="decor", overlap_ok=True,
                           fill_raw=fx.shade_fill(lit), line_raw="<a:ln><a:noFill/></a:ln>", container=track.id)
        elif c.relief and not on:
            knob = c.raised("ellipse", kx, sy + 0.05, kd, kd, name=f"Control {i + 1} Knob", role="decor", overlap_ok=True,
                            container=track.id)
        else:
            knob = c.shape("ellipse", kx, sy + 0.05, kd, kd, name=f"Control {i + 1} Knob", role="decor", overlap_ok=True,
                           fill=c.s["text_muted"] if not on and c.dark else ("FFFFFF" if on else c.s["rule"]),
                           container=track.id)
        state = _cell(c, sx - 0.2 - ww, cy - 0.17, ww, 0.34, word, name=f"Control {i + 1} State", size=plan["x_pt"],
                      min_size=plan["x_pt"], font_role="body_semibold" if (on or part) else "body",
                      color=c.accent_text if (on or part) else _caption(c, plate.fill), align="r", anchor="ctr", max_lines=1,
                      container=plate.id, balance=False)
        rows.append((on, rule, title, text, track, knob, state))
    # ---- motion: the plate, its rows, then each switch that is on slides home and lights
    m.add(plate, "float_up", "after", dur=520, offset=0.02, level="subtle")
    for i, (on, rule, title, text, track, knob, state) in enumerate(rows):
        m.add(rule, "wipe", "with", delay=120 + i * 70, dur=350, direction="left")
        m.add(title, "fade", "with", delay=160 + i * 70, dur=350, level="subtle")
        m.add(text, "fade", "with", delay=220 + i * 70, dur=350)
        m.add(track, "fade", "with", delay=200 + i * 70, dur=350, level="subtle")
        m.add(state, "fade", "with", delay=260 + i * 70, dur=300)
        if not on:
            m.add(knob, "fade", "with", delay=260 + i * 70, dur=300)
    k = 0
    for on, rule, title, text, track, knob, state in rows:
        if on:
            m.add(knob, "glide", m.step if k == 0 else "with", delay=0 if k == 0 else 260 * k, dur=450,
                  dx=-(track.w - knob.w - 0.1) / 13.333, level="subtle")
            living.halo(c, m, track, prst="roundRect", adj={"adj": 50000}, delay=260 * k + 450, period=3600 + 300 * k)
            k += 1
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== tree: shelves
def _tree_root(spec: dict):
    if isinstance(spec.get("root"), dict):
        return spec["root"]
    flat = spec.get("nodes") or []
    if not flat or any(not isinstance(d, dict) for d in flat):
        return None
    by_id = {str(d.get("id", d.get("title"))): dict(d, children=[]) for d in flat}
    roots = []
    for d in by_id.values():
        p = d.get("parent")
        if p is not None and str(p) in by_id:
            by_id[str(p)]["children"].append(d)
        else:
            roots.append(d)
    return roots[0] if len(roots) == 1 else None


def _title(d: dict) -> str:
    return str(d.get("title") or d.get("name") or "")


def _role(d: dict):
    return d.get("subtitle") or d.get("role")


def _shelves_plan(spec: dict):
    if spec.get("direction") or spec.get("variant") in ("down", "right", "bilateral"):
        return None                                   # the classic tree's own layouts, asked for by name
    root = _tree_root(spec)
    if root is None or not _title(root):
        return None
    branches = root.get("children") or []
    if not 2 <= len(branches) <= 5:
        return None
    for b in branches:
        kids = b.get("children") or []
        if not _title(b) or not 1 <= len(kids) <= 6 or any(not _title(k) or k.get("children") for k in kids):
            return None
    if 1 + sum(1 + len(b["children"]) for b in branches) > 24:
        return None
    want = spec.get("highlight")
    path = []
    for b in branches:
        for k in b["children"]:
            if k.get("highlight") or (want and want in (_title(k), k.get("id"))):
                path = [b, k]
        if not path and (b.get("highlight") or (want and want in (_title(b), b.get("id")))):
            path = [b]
    top = _diagram_top(spec) + 0.06
    nb = len(branches)
    kmax = max(len(b["children"]) for b in branches)
    sub = _role(root)
    bh = 0.7
    room_ = CW - 0.8 - (_one_line(sub, "body", 15) + 0.4 if sub else 0)
    r_pt = next((p_ for p_ in (26, 24, 22) if _fits(_title(root), "headline", p_, room_, 1)), None)
    if r_pt is None:
        return None
    sx = L + 0.78                                     # the shelves are indented: the elbows run down the left edge
    sw = R - sx
    gap = 0.16
    ys0 = top + bh + 0.26
    pitch = (FLOOR - ys0 + gap) / nb
    sh = min(1.3 if nb > 2 else 1.55, pitch - gap)
    if sh < 0.6:
        return None
    b_subs = any(_role(b) for b in branches)
    k_subs = any(_role(k) for b in branches for k in b["children"])
    for b_pt, c_pt, cs_pt in ((21, 18, 14), (20, 17, 13.5), (19, 16, 13), (18, 15, 12.5), (17, 14, 12),
                              (16, 13.5, 11.5), (15, 13, 11), (14, 12, 11)):
        if c_pt / 72 * 2.2 > sh * 0.6:               # chips stay in proportion to their shelf
            continue
        lz = min(3.2, max(2.0, max(_one_line(_title(b), "body_semibold", b_pt) for b in branches) + 0.5))
        if any(not _fits(_title(b), "body_semibold", b_pt, lz - 0.5, 2) for b in branches):
            continue
        bt = max(_h(_title(b), "body_semibold", b_pt, lz - 0.5, 1.05) for b in branches)
        bs = max((_h(_role(b), "body", cs_pt, lz - 0.5, 1.05) for b in branches if _role(b)), default=0.0)
        if bt + (bs + 0.04 if b_subs else 0) > sh - 0.2:
            continue
        zone = sw - lz - 0.1 - 0.22
        cw = min(2.3 if kmax > 2 else 3.0, (zone - 0.14 * (kmax - 1)) / kmax)   # one chip size on every shelf
        if cw < 1.0:
            continue
        kids = [k for b in branches for k in b["children"]]
        if any(not _fits(_title(k), "body_semibold", c_pt, cw - 0.24, 2) for k in kids):
            continue
        if k_subs and any(_role(k) and not _fits(_role(k), "body", cs_pt, cw - 0.24, 2) for k in kids):
            continue
        ct = max(_h(_title(k), "body_semibold", c_pt, cw - 0.24, 1.05) for k in kids)
        cs = max((_h(_role(k), "body", cs_pt, cw - 0.24, 1.05) for k in kids if _role(k)), default=0.0)
        chh = ct + (cs + 0.04 if k_subs else 0) + 0.16
        if chh <= sh - 0.14:
            chh = min(sh - 0.3, max(chh, sh * 0.55))      # a chip with room around its words
            break
    else:
        return None
    return {"root": root, "branches": branches, "path": path, "top": top, "bh": bh, "r_pt": r_pt, "sx": sx, "sw": sw,
            "gap": gap, "ys0": ys0, "pitch": pitch, "sh": sh, "lz": lz, "b_pt": b_pt, "c_pt": c_pt, "cs_pt": cs_pt,
            "bt": bt, "bs": bs, "cw": cw, "ct": ct, "cs": cs, "chh": chh}


@form("tree", "shelves", original="down", fits=lambda s: _shelves_plan(s) is not None)
def tree_shelves(spec: dict, ctx: Ctx):
    """A three-level hierarchy as indented shelves: the root is a banner across the top, each branch a shelf that
    holds its children as chips, joined to the banner by elbow links down the left edge. The path to the
    highlighted node is lit and light runs down it."""
    from .signature import feature_panel
    plan = _shelves_plan(spec)
    if plan is None:
        return hand_back("tree", spec, ctx, "tree 'shelves' holds a root with 2-5 branches of 1-6 children each "
                         "(three levels); drawn as the classic tree")
    rec = ctx.deck.add("tree", "Title Only")
    rec.meta["variant"] = "shelves"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    root, branches, path, top, bh, sx, sw, sh = (plan[k] for k in ("root", "branches", "path", "top", "bh", "sx", "sw", "sh"))
    lz, cw = plan["lz"], plan["cw"]
    lit = _lit(c)
    target = path[-1] if path else None
    # ---- the banner
    banner = c.panel(L, top, CW, bh, name="Root Banner")
    rtw = _one_line(_title(root), "headline", plan["r_pt"]) + 0.1
    rt = c.text(L + 0.4, top + 0.08, rtw, bh - 0.16, _title(root), name="Root Title", size=plan["r_pt"],
                min_size=plan["r_pt"], font_role="headline", color=c.s["text"], anchor="ctr", max_lines=1,
                container=banner.id, balance=False)
    rs = None
    if _role(root):
        tw_ = rtw + 0.2
        rs = c.text(L + 0.4 + tw_, top + 0.08, CW - 0.8 - tw_, bh - 0.16, _role(root), name="Root Role", size=15,
                    min_size=15, color=c.s["text_secondary"], anchor="ctr", max_lines=1, container=banner.id, balance=False)
    # ---- the elbows: quiet ones first, the lit path over them (they share the trunk)
    tx = L + 0.34
    shelves_y = [plan["ys0"] + i * plan["pitch"] for i in range(len(branches))]
    elbows = {}
    order_ = sorted(range(len(branches)), key=lambda i: bool(path) and branches[i] is path[0])
    for i in order_:
        b = branches[i]
        on = bool(path) and b is path[0]
        cy = shelves_y[i] + sh / 2
        p = living.fillet([(tx, top + bh + 0.02), (tx, cy), (sx - 0.02, cy)], 0.2)
        elbows[i] = (living.link(c, p, name=f"Branch {i + 1} Link", color=lit if on else c.s["rule"],
                                 width=1.7 if on else 1.1, lit=on), p, on)
    # ---- the shelves and their chips
    made = []
    for i, b in enumerate(branches):
        y = shelves_y[i]
        on_shelf = target is b
        swi = lz + 0.1 + len(b["children"]) * (cw + 0.14) - 0.14 + 0.22
        shelf = feature_panel(c, sx, y, swi, sh, name=f"Branch {i + 1} Shelf") if on_shelf else \
            c.panel(sx, y, swi, sh, name=f"Branch {i + 1} Shelf")
        # each shelf's words are measured and centred on their own (a one-line name in a box sized for two sat high)
        b_th = _h(_title(b), "body_semibold", plan["b_pt"], lz - 0.5, 1.05)
        b_sh = _h(_role(b), "body", plan["cs_pt"], lz - 0.5, 1.05) if _role(b) else 0.0
        block = b_th + (b_sh + 0.04 if _role(b) else 0.0)
        by = y + (sh - block) / 2
        bt = c.text(sx + 0.25, by, lz - 0.5, b_th + 0.03, _title(b), name=f"Branch {i + 1} Title", size=plan["b_pt"],
                    min_size=plan["b_pt"], font_role="body_semibold", color=ON_LIT if on_shelf else c.s["text"],
                    line_spacing=1.05, max_lines=2, container=shelf.id, balance=False)
        bs = c.text(sx + 0.25, by + b_th + 0.04, lz - 0.5, b_sh + 0.03, _role(b), name=f"Branch {i + 1} Role",
                    size=plan["cs_pt"], min_size=plan["cs_pt"], color=ON_LIT if on_shelf else c.s["text_secondary"],
                    line_spacing=1.05, max_lines=2, container=shelf.id) if _role(b) else None
        rule = _hairline(c, sx + lz - 0.1, y + 0.14, 0, name=f"Branch {i + 1} Rule", vertical=True, length=sh - 0.28,
                         color=ON_LIT if on_shelf else None, alpha=40 if on_shelf else 55)
        chips = []
        cx0 = sx + lz + 0.1
        chh = plan["chh"]
        for j, k in enumerate(b["children"]):
            x = cx0 + j * (cw + 0.14)
            cy_ = y + (sh - chh) / 2
            on = target is k
            chip = feature_panel(c, x, cy_, cw, chh, name=f"Branch {i + 1} Chip {j + 1}") if on else \
                c.panel(x, cy_, cw, chh, name=f"Branch {i + 1} Chip {j + 1}")
            chip.container = shelf.id
            k_th = _h(_title(k), "body_semibold", plan["c_pt"], cw - 0.24, 1.05)
            k_sh = _h(_role(k), "body", plan["cs_pt"], cw - 0.24, 1.05) if _role(k) else 0.0
            blk = k_th + (k_sh + 0.04 if _role(k) else 0.0)
            ky = cy_ + (chh - blk) / 2
            kt = _cell(c, x + 0.12, ky, cw - 0.24, k_th + 0.03, _title(k), name=f"Branch {i + 1} Chip {j + 1} Title",
                       size=plan["c_pt"], min_size=plan["c_pt"], font_role="body_semibold",
                       color=ON_LIT if on else c.s["text"], align="ctr", line_spacing=1.05, max_lines=2, container=chip.id)
            ks = _cell(c, x + 0.12, ky + k_th + 0.04, cw - 0.24, k_sh + 0.03, _role(k),
                       name=f"Branch {i + 1} Chip {j + 1} Role", size=plan["cs_pt"], min_size=plan["cs_pt"],
                       color=ON_LIT if on else c.s["text_secondary"], align="ctr", line_spacing=1.05, max_lines=2,
                       container=chip.id) if _role(k) else None
            glow = living.halo(c, None, chip, prst="roundRect", pad=0.05, adj=_rr(c, cw + 0.1, chh + 0.1)) if on else None
            chips.append((chip, kt, ks, glow))
        glow = living.halo(c, None, shelf, prst="roundRect", pad=0.05, adj=_rr(c, swi + 0.1, sh + 0.1)) if on_shelf else None
        made.append((shelf, bt, bs, rule, chips, glow))
    # ---- motion: the banner, then shelf by shelf its elbow draws down and its chips land
    m.add(banner, "float_up", "after", dur=500, offset=0.02, level="subtle")
    m.add(rt, "fade", "with", delay=150, dur=400, level="subtle")
    m.add(rs, "fade", "with", delay=250, dur=400)
    for i, (shelf, bt, bs, rule, chips, glow) in enumerate(made):
        trig = m.step if i == 0 else "after"
        m.add(elbows[i][0], "wipe", trig, dur=450, direction="top", level="subtle")
        m.add(shelf, "float_up", "with", delay=250, dur=480, offset=0.02, level="subtle")
        living.animate_halo(m, glow, delay=600, period=3300)
        m.add(bt, "fade", "with", delay=350, dur=350, level="subtle")
        m.add(bs, "fade", "with", delay=400, dur=350)
        m.add(rule, "wipe", "with", delay=420, dur=300, direction="top")
        for j, (chip, kt, ks, g) in enumerate(chips):
            m.add(chip, "zoom_fade", "with", delay=450 + j * 80, dur=380, scale_from=0.9, level="subtle")
            m.add(kt, "fade", "with", delay=520 + j * 80, dur=300, level="subtle")
            m.add(ks, "fade", "with", delay=560 + j * 80, dur=300)
            living.animate_halo(m, g, delay=900, period=3100)
    lit_i = next((i for i, (_, _, on) in elbows.items() if on), None)
    run = elbows[lit_i][1] if lit_i is not None else elbows[len(branches) - 1][1]
    living.packets(c, m, run, name="Branch Light", size=0.12, speed=1.2, rest=1100, delay=400, t0=0.3, tail=2)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== orbit: arcs
def _arcs_plan(spec: dict):
    items = spec.get("items") or []
    if not 3 <= len(items) <= 8 or any(not isinstance(it, dict) or not it.get("label") or it.get("text") for it in items):
        return None
    n = len(items)
    lead = spec.get("lead") or spec.get("text")
    top = _diagram_top(spec) + 0.1
    cy = (top + FLOOR) / 2
    half = (FLOOR - top) / 2
    hub_r = min(2.05, half - 0.02)
    cx = L                                            # the half Ring stands on the left edge of the content
    hole = hub_r * (1 - 0.26)                         # its band is 0.13 of the diameter, as a hero Ring's outline
    hub_label = str(spec.get("center") or spec.get("hub") or "Cato SASE Platform")
    lab_w = hole - 0.3
    h_pt = _size([hub_label], "headline", lab_w, 1.8, 24, 14, 1.0, 3)
    if h_pt is None:
        return None
    # three or four satellites each get an arc of their own (a stair down and out to the right); more share two
    # or three arcs, alternating, so labels on one arc never stand on top of each other
    m_ = 2 if lead else (n if n <= 4 else 3)
    right_edge = R - (3.6 if lead else 0.0)
    nd = 0.62                                         # a satellite
    slots = [top + 0.3 + (FLOOR - top - 0.6) * (i + 0.5) / n for i in range(n)]
    arc_of = [i % m_ for i in range(n)]                # the arc each slot (top to bottom) stands on
    # the items go down each arc in turn, the inner arc first, so the numbers read down one arc and then the next
    # (numbered slot by slot they zigzagged: 01/03/05 on one arc, 02/04/06 on the other)
    slot_of = [s for k in range(m_) for s in range(n) if arc_of[s] == k]
    r1 = hub_r + 1.0
    for l_pt in (17, 16, 15, 14, 13):
        lw = max(min(2.6, _one_line(it["label"], "body_semibold", l_pt) + 0.1) for it in items)
        r_last = right_edge - cx - nd / 2 - 0.16 - lw
        if r_last <= r1 + 0.3 * (m_ - 1):
            continue
        rs = [r1 + (r_last - r1) * k / (m_ - 1) for k in range(m_)]
        ok = True
        pos = []
        for i, it in enumerate(items):
            s = slot_of[i]
            r = rs[arc_of[s]]
            dy = slots[s] - cy
            if abs(dy) > r - 0.2:
                ok = False
                break
            x = cx + math.sqrt(r * r - dy * dy)
            # the label runs from beside the satellite to just short of the next arc (or the edge) at that height
            if arc_of[s] + 1 < m_:
                rn = rs[arc_of[s] + 1]
                x_next = cx + math.sqrt(max(0.0, rn * rn - (abs(dy) + 0.35) ** 2)) - 0.22
            else:
                x_next = right_edge
            room = x_next - (x + nd / 2 + 0.16)
            if room < 1.0 or not _fits(it["label"], "body_semibold", l_pt, room, 2):
                ok = False
                break
            pos.append((x, slots[s], room))
        if ok:
            break
    else:
        return None
    lead_pt = _size([lead], "body", 3.4, FLOOR - top - 0.4, 18, 14, 1.3) if lead else None
    if lead and lead_pt is None:
        return None
    icons = _icon_names([it.get("icon") or it["label"] for it in items], 0.42)
    return {"items": items, "n": n, "lead": lead, "lead_pt": lead_pt, "top": top, "cx": cx, "cy": cy, "hub_r": hub_r,
            "hole": hole, "hub_label": hub_label, "lab_w": lab_w, "h_pt": h_pt, "m": m_, "rs": rs, "arc_of": arc_of,
            "pos": pos, "nd": nd, "l_pt": l_pt, "icons": icons}


@form("orbit", "arcs", original="ring", fits=lambda s: _arcs_plan(s) is not None)
def orbit_arcs(spec: dict, ctx: Ctx):
    """The platform as a half Ring rising from the left edge, everything it reaches set on concentric arcs that
    sweep to the right, each satellite labelled beside it. Light runs down every arc, forever."""
    plan = _arcs_plan(spec)
    if plan is None:
        return hand_back("orbit", spec, ctx, "orbit 'arcs' holds 3-8 short labels without text; drawn as the ring")
    rec = ctx.deck.add("orbit", "Title Only")
    rec.meta["variant"] = "arcs"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    items, cx, cy, hub_r, rs, pos, nd, top = (plan[k] for k in ("items", "cx", "cy", "hub_r", "rs", "pos", "nd", "top"))
    lit = _lit(c)
    # the half Ring: one freeform, so it weighs what it draws (a block arc's box is the whole circle)
    pen = Pen().arc(cx, cy, hub_r, -90, 90).arc(cx, cy, plan["hole"], 90, -90).close()
    if c.relief:
        eff = fx.relief(2 * hub_r, 2 * hub_r, c.dark)[0]
    elif c.dark:
        eff = fx.effects(fx.glow(c.s["accent"], 10, 24))
    else:
        eff = fx.effects(fx.shadow("lg", c.s["text"]))
    hub = glyph(c, pen, name="Hub Ring", color=c.s["ring"], role="ring", cut=None, lift=False,
                fill_raw=fx.ring_fill(c.s["ring"]), line_raw=NOLINE, effects_raw=eff)
    hub.fill = None                                   # its words sit in the hole, on the slide itself
    hl = _h(plan["hub_label"], "headline", plan["h_pt"], plan["lab_w"], 1.0)
    label = c.text(cx + 0.14, cy - hl / 2, plan["lab_w"], hl + 0.04, plan["hub_label"], name="Hub Label", size=plan["h_pt"],
                   min_size=plan["h_pt"], font_role="headline", color=c.s["text"], line_spacing=1.0, max_lines=3,
                   balance=True)
    # ---- the arcs: each from the top of the diagram to its foot
    arcs = []
    for k, r in enumerate(rs):
        span = math.degrees(math.asin(min(0.97, (FLOOR - cy) / r)))
        p = living.arc(cx, cy, r, -span, span)
        # a hairline vanished on white: on paper the arcs are drawn heavier and at full strength
        arcs.append((living.link(c, p, name=f"Arc {k + 1}", color=c.s["brand"], width=1.1 if c.dark else 1.6, lit=False,
                                 alpha=70 if c.dark else 100, role="decor"), p))
    # ---- the satellites
    sats, boxes = [], []
    for i, (it, (x, y, room)) in enumerate(zip(items, pos)):
        disc = c.panel(x - nd / 2, y - nd / 2, nd, nd, name=f"Node {i + 1}", prst="ellipse")
        ring = c.ring(x, y, nd + 0.1, name=f"Node {i + 1} Ring", color=lit, thickness=0.06, role="diagram")[0]
        if plan["icons"]:
            mark = _icon(c, plan["icons"][i], x - 0.21, y - 0.21, 0.42, plain(it["label"]), f"Node {i + 1} Icon", disc)
        else:
            mark = c.text(x - nd / 2, y - 0.17, nd, 0.34, f"{i + 1:02d}", name=f"Node {i + 1} Number", size=13,
                          font_role="body_bold", color=c.s["text"], align="ctr", anchor="ctr", fit=False, autofit=False,
                          container=disc.id)
        lh = _h(it["label"], "body_semibold", plan["l_pt"], room, 1.05)
        lab = c.text(x + nd / 2 + 0.16, y - lh / 2, room, lh + 0.04, it["label"], name=f"Node {i + 1} Label",
                     size=plan["l_pt"], min_size=plan["l_pt"], font_role="body_semibold", color=c.s["text"],
                     line_spacing=1.05, max_lines=2, balance=False)
        lw_ = min(room, _one_line(it["label"], "body_semibold", plan["l_pt"]) + 0.05)
        sats.append((disc, ring, mark, lab))
        boxes.append((x - nd / 2 - 0.08, y - nd / 2 - 0.08, x + nd / 2 + 0.16 + lw_, y + nd / 2 + 0.08))
    body = None
    if plan["lead"]:
        lx = R - 3.4
        bh_ = _h(plan["lead"], "body", plan["lead_pt"], 3.4, 1.3)
        body = c.text(lx, cy - bh_ / 2, 3.4, bh_ + 0.06, plan["lead"], name="Lead", size=plan["lead_pt"],
                      min_size=plan["lead_pt"], color=c.s["text_secondary"], line_spacing=1.3)
    # ---- motion: the Ring rises, the arcs sweep down, the satellites land in reading order; light runs every arc
    m.add(hub, "zoom_fade", "after", dur=700, scale_from=0.7, level="subtle")
    m.add(label, "fade", "with", delay=250, dur=450, level="subtle")
    m.add(body, "fade", "with", delay=300, dur=600, level="subtle")
    for k, (ln, _) in enumerate(arcs):
        m.add(ln, "wipe", "with", delay=400 + k * 150, dur=700, direction="top")
    for i, (disc, ring, mark, lab) in enumerate(sats):
        trig = m.step if (ctx.trigger == "click" and i) else "with"
        dl = 700 + i * 130 if trig == "with" else 0
        m.add(disc, "zoom_fade", trig, delay=dl, dur=420, scale_from=0.5, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl, dur=420, scale_from=0.5, level="subtle")
        m.add(mark, "fade", "with", delay=dl + 120, dur=300, level="subtle")
        m.add(lab, "fade", "with", delay=dl + 160, dur=380, level="subtle")
    for k, (ln, p) in enumerate(arcs):
        for dot in living.packets(c, m, p, name=f"Arc {k + 1} Light", size=0.12, speed=1.0, rest=900 + 300 * k,
                                  delay=1600 + 350 * k, t0=0.2 + 0.25 * k, tail=2, avoid=boxes):
            c.place_before(dot, sats[0][0])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== zoom_focus: callout
def _callout_plan(spec: dict):
    items = spec.get("items") or []
    d = spec.get("detail")
    if not 3 <= len(items) <= 6 or any(not isinstance(it, dict) or not it.get("title") or it.get("text") for it in items):
        return None
    if not isinstance(d, dict) or not str(d.get("text") or "").strip():
        return None
    pts = [str(p) for p in d.get("points") or []]
    if len(pts) > 5:
        return None
    n = len(items)
    f = spec.get("focus", 0)
    f = f if isinstance(f, int) and 0 <= f < n else 0
    heading = d.get("headline") or items[f]["title"]
    # the overview and the close-up share one slide: what the classic spreads over two must read on one
    said = [spec.get("headline"), spec.get("kicker"), heading, d["text"], *pts, *(it["title"] for it in items)]
    if sum(len(plain(str(t)).split()) for t in said if t) > 68:
        return None
    top = _diagram_top(spec) + 0.1
    avail = FLOOR - top
    colw = 3.2
    cone = 1.1
    px = L + colw + cone
    pw = R - px
    pad = 0.42
    gap = 0.14
    th = min(1.0, (avail - gap * (n - 1)) / n)
    icons = _icon_names([it.get("icon") or it["title"] for it in items], 0.42)
    tw = colw - 0.5 - (0.6 if icons else 0.0)
    t_pt = _size([it["title"] for it in items], "body_semibold", tw, th - 0.16, 19, 13, 1.05, 1)
    if t_pt is None:
        return None
    iw = pw - 2 * pad
    hd_pt = _size([heading], "headline", iw, 1.4, 28, 20, 1.0, 2)
    if hd_pt is None:
        return None
    hd_h = _h(heading, "headline", hd_pt, iw, 1.0)
    tw_txt = iw * 0.52 if pts else min(iw, 6.6)
    pw_pts = iw - tw_txt - 0.4 if pts else 0.0
    room = avail - 2 * pad - hd_h - 0.26
    for b_pt, p_pt in ((20, 17), (19, 16.5), (18, 16), (17, 15), (16, 14), (15, 13.5), (14, 13)):
        bh = _h(d["text"], "body", b_pt, tw_txt, 1.25)
        ph_ = sum(_h(p, "body", p_pt, pw_pts - 0.3, 1.15) for p in pts) + 0.12 * max(0, len(pts) - 1) if pts else 0.0
        if max(bh, ph_) <= room:
            break
    else:
        return None
    col_h = n * th + gap * (n - 1)
    plate_h = max(1.8, 2 * pad + hd_h + 0.26 + max(bh, ph_), min(avail, col_h * 0.78))
    mid = top + avail / 2
    return {"items": items, "n": n, "f": f, "pts": pts, "detail": d, "heading": heading, "top": top, "colw": colw,
            "px": px, "pw": pw, "pad": pad, "gap": gap, "th": th, "icons": icons, "tw": tw, "t_pt": t_pt, "hd_pt": hd_pt,
            "hd_h": hd_h, "tw_txt": tw_txt, "pw_pts": pw_pts, "b_pt": b_pt, "p_pt": p_pt, "bh": bh, "ph": ph_,
            "plate_h": plate_h, "plate_y": mid - plate_h / 2, "col_y": mid - col_h / 2}


@form("zoom_focus", "callout", original="classic", fits=lambda s: _callout_plan(s) is not None)
def zoom_focus_callout(spec: dict, ctx: Ctx):
    """The whole at the left, small, its focused part lit; a cone of light opens from that part to a large detail
    plate at the right that holds the detail's headline, text and points. Overview and close-up share one slide."""
    from .signature import feature_panel
    plan = _callout_plan(spec)
    if plan is None:
        return hand_back("zoom_focus", spec, ctx, "zoom_focus 'callout' holds 3-6 parts named without text and a detail "
                         "of up to 5 points; drawn as the overview and close-up pair")
    rec = ctx.deck.add("zoom_focus", "Title Only")
    rec.meta["variant"] = "callout"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    items, n, f, pts, d = (plan[k] for k in ("items", "n", "f", "pts", "detail"))
    colw, px, pw, pad, gap, th = (plan[k] for k in ("colw", "px", "pw", "pad", "gap", "th"))
    lit = _lit(c)
    # ---- the cone first, so the tile and the plate sit over its ends
    fy = plan["col_y"] + f * (th + gap)
    py, ph = plan["plate_y"], plan["plate_h"]
    x0 = L + colw
    pen = Pen().poly([(x0, fy + 0.04), (px, py), (px, py + ph), (x0, fy + th - 0.04)])
    cone = glyph(c, pen, name="Focus Cone", color=lit, role="decor", cut=None, lift=False,
                 fill_raw=fx.linear([(lit, 0, 34 if c.dark else 26), (lit, 100, 5)], 0), line_raw=NOLINE, effects_raw="")
    edges = [living.link(c, living.Path.line((x0, fy + 0.04), (px, py)), name="Focus Cone Top", color=lit, width=0.9,
                         lit=True, alpha=60, role="decor"),
             living.link(c, living.Path.line((x0, fy + th - 0.04), (px, py + ph)), name="Focus Cone Foot", color=lit,
                         width=0.9, lit=True, alpha=60, role="decor")]
    # ---- the whole, small
    tiles = []
    for i, it in enumerate(items):
        y = plan["col_y"] + i * (th + gap)
        on = i == f
        tile = feature_panel(c, L, y, colw, th, name=f"Part {i + 1}") if on else c.panel(L, y, colw, th, name=f"Part {i + 1}")
        tx = L + 0.25
        ic = None
        if plan["icons"]:
            ic = c.icon(plan["icons"][i], tx, y + (th - 0.42) / 2, 0.42, label=plain(it["title"]), el_name=f"Part {i + 1} Icon",
                        variant="green" if on else None, on=tile.fill if tile.fill and len(tile.fill) == 6 else None)
            ic.container = tile.id
            tx += 0.6
        t = c.text(tx, y + 0.06, plan["tw"], th - 0.12, it["title"], name=f"Part {i + 1} Title", size=plan["t_pt"],
                   min_size=plan["t_pt"], font_role="body_semibold", color=ON_LIT if on else c.s["text"], anchor="ctr",
                   max_lines=1, container=tile.id, balance=False)
        glow = living.halo(c, None, tile, prst="roundRect", pad=0.05, adj=_rr(c, colw + 0.1, th + 0.1)) if on else None
        tiles.append((tile, ic, t, glow))
    # ---- the detail plate
    plate = c.panel(px, py, pw, ph, name="Detail Plate")
    iw = pw - 2 * pad
    hd = c.text(px + pad, py + pad, iw, plan["hd_h"] + 0.04, plan["heading"], name="Detail Headline", role="title",
                size=plan["hd_pt"], min_size=plan["hd_pt"], font_role="headline", color=c.s["text"], accent=c.accent_text,
                line_spacing=1.0, max_lines=2, container=plate.id, balance=False)
    by = py + pad + plan["hd_h"] + 0.26
    body = c.text(px + pad, by, plan["tw_txt"], plan["bh"] + 0.06, d["text"], name="Detail Text", size=plan["b_pt"],
                  min_size=plan["b_pt"], color=c.s["text_secondary"], line_spacing=1.25, container=plate.id)
    plist = []
    if pts:
        qx = px + pad + plan["tw_txt"] + 0.4
        rule = _hairline(c, qx - 0.2, by, 0, name="Detail Rule", vertical=True, length=max(plan["bh"], plan["ph"]))
        plist.append(rule)
        qy = by
        for j, p in enumerate(pts):
            h_ = _h(p, "body", plan["p_pt"], plan["pw_pts"] - 0.3, 1.15)
            dot = c.ring(qx + 0.08, qy + plan["p_pt"] * 0.6 / 72 + 0.02, 0.16, name=f"Detail Point {j + 1} Mark", color=lit,
                         thickness=0.2, role="decor")[0]
            pt_ = c.text(qx + 0.3, qy, plan["pw_pts"] - 0.3, h_ + 0.04, p, name=f"Detail Point {j + 1}", size=plan["p_pt"],
                         min_size=plan["p_pt"], color=c.s["text"], line_spacing=1.15, container=plate.id, balance=False)
            plist += [dot, pt_]
            qy += h_ + 0.12
    # ---- motion: the whole lands, the focus lights, the cone opens and the detail arrives
    for i, (tile, ic, t, glow) in enumerate(tiles):
        m.add(tile, "float_up", "after" if i == 0 else "with", delay=i * 90, dur=450, offset=0.02, level="subtle")
        m.add(ic, "fade", "with", delay=i * 90 + 120, dur=300)
        m.add(t, "fade", "with", delay=i * 90 + 140, dur=300, level="subtle")
    focus = tiles[f]
    living.animate_halo(m, focus[3], delay=200, period=3200)
    m.add(cone, "wipe", m.step, dur=650, direction="left", level="subtle")
    for e in edges:
        m.add(e, "wipe", "with", dur=650, direction="left", level="subtle")
    m.add(plate, "zoom_fade", "with", delay=350, dur=600, scale_from=0.92, level="subtle")
    m.add(hd, "fade", "with", delay=650, dur=450, level="subtle")
    m.add(body, "fade", "with", delay=800, dur=450, level="subtle")
    m.stagger(plist, "fade", first="with", gap=60, dur=350, level="subtle")
    mid0 = (x0 + 0.05, fy + th / 2)
    living.packets(c, m, living.Path.line(mid0, (px - 0.05, py + ph / 2)), name="Focus Light", size=0.12, speed=0.8,
                   rest=900, delay=1400, t0=0.5, tail=2)
    source_line(rec, d.get("source") or spec.get("source"))
    return rec


# ================================================================== samples for the form check
_SEQ_LEAST = {
    "headline": "An agent asks, *the gateway answers*",
    "participants": [{"id": "agent", "title": "AI agent"}, {"id": "gw", "title": "Cato AI Gateway", "cato": True}],
    "messages": [{"from": "agent", "to": "gw", "text": "Tool call with token"},
                 {"from": "gw", "to": "agent", "text": "Allowed and logged", "return": True}],
}
_SEQ_TYPICAL = {
    "headline": "How a login *reaches the app*",
    "participants": [{"id": "user", "title": "Remote user"}, {"id": "pop", "title": "Cato PoP", "cato": True},
                     {"id": "idp", "title": "Identity provider"}, {"id": "app", "title": "Private app"}],
    "messages": [{"from": "user", "to": "pop", "text": "Opens the app"},
                 {"from": "pop", "to": "idp", "text": "Checks the session"},
                 {"from": "idp", "to": "pop", "text": "Session valid", "return": True},
                 {"note": "Device posture checked", "at": "pop"},
                 {"from": "pop", "to": "app", "text": "Forwards the request"},
                 {"from": "app", "to": "user", "text": "Page loads", "return": True}],
}
_SEQ_MOST = {
    "kicker": "Inline AI security",
    "headline": "One prompt, *inspected on the way out*",
    "participants": [{"id": "user", "title": "Analyst", "subtitle": "Finance team"},
                     {"id": "sock", "title": "Socket", "subtitle": "Branch edge", "cato": True},
                     {"id": "pop", "title": "Cato PoP", "subtitle": "Inline inspection", "cato": True},
                     {"id": "dlp", "title": "DLP engine", "subtitle": "Data rules"},
                     {"id": "llm", "title": "AI app", "subtitle": "Public model"}],
    "messages": [{"from": "user", "to": "sock", "text": "Sends a prompt"},
                 {"from": "sock", "to": "pop", "text": "Tunnel to PoP"},
                 {"from": "pop", "to": "dlp", "text": "Scan the prompt"},
                 {"note": "Card number found", "at": "dlp"},
                 {"from": "dlp", "to": "pop", "text": "Mask and allow", "return": True},
                 {"from": "pop", "to": "llm", "text": "Masked prompt"},
                 {"from": "pop", "to": "llm", "text": "Ledger upload stopped", "risk": True}],
    "legend": {"cato": "Cato Networks", "other": "Customer and AI app", "risk": "Blocked"},
    "source": "Sample flow for the form check",
}

_PIPE_LEAST = {
    "headline": "Three engines, *one pass*",
    "steps": [{"title": "Firewall"}, {"title": "Threat prevention"}, {"title": "Data protection", "icon": "data"}],
}
_PIPE_TYPICAL = {
    "headline": "Every packet goes *through every engine once*",
    "steps": [{"title": "Firewall", "text": "Policy by user, app and site."},
              {"title": "SWG", "icon": "internet", "text": "Web categories and safe search."},
              {"title": "IPS", "text": "Known exploits stopped inline.", "highlight": True},
              {"title": "CASB", "text": "Sanctioned apps, the right tenants."},
              {"title": "DLP", "text": "Sensitive data stays where it belongs."}],
    "input": {"label": "Users, sites and agents"},
    "output": {"label": "Clean traffic"},
}
_PIPE_MOST = {
    "kicker": "Single-pass inspection",
    "headline": "Decrypt once, *inspect everything*, send it on",
    "steps": [{"title": "Firewall", "text": "One rule base for every site and user."},
              {"title": "Secure web gateway", "text": "Web categories and file controls."},
              {"title": "IPS", "text": "Known exploits stopped before they land.", "highlight": True},
              {"title": "CASB", "text": "Apps kept to the right tenant."},
              {"title": "DLP", "text": "Card numbers stay inside, even in prompts."},
              {"title": "Policy", "icon": "policy", "text": "Every verdict in one log."}],
    "input": {"label": "Users, sites and agents"},
    "output": {"label": "Internet and SaaS"},
    "source": "Sample content for the form check",
}

_LAYERS_LEAST = {
    "headline": "Two layers do *all the work*",
    "layers": [{"title": "Security", "items": ["Threat prevention", "Data protection"]},
               {"title": "Network", "items": ["Global backbone"]}],
}
_LAYERS_TYPICAL = {
    "headline": "The platform, *from the edge up*",
    "layers": [{"title": "Management", "items": ["Management console", "Policy engine", "Data lake"]},
               {"title": "Security", "items": ["SWG", "CASB", "DLP", "ZTNA"], "highlight": True},
               {"title": "Network", "items": ["SD-WAN", "Global backbone", "Optimization"]},
               {"title": "Edges", "items": ["Sites", "Users", "Clouds"]}],
}
_LAYERS_MOST = {
    "kicker": "Architecture",
    "headline": "One platform, *six layers* deep",
    "layers": [{"title": "Experience", "items": ["Digital experience", "Service desk", "Reports"]},
               {"title": "Operations", "items": ["Console", "Policy engine", "Data lake", "Audit trail", "APIs",
                                                 "Alerts"]},
               {"title": "AI security", "items": ["Shadow AI", "Prompt controls", "Agent access"], "highlight": True},
               {"title": "Security", "items": ["SWG", "CASB", "DLP", "ZTNA", "IPS", "Sandbox"]},
               {"title": "Network", "items": ["SD-WAN", "Backbone", "Optimization", "Failover"]},
               {"title": "Edges", "items": ["Sites", "Users", "Clouds", "Agents"]}],
    "source": "Sample content for the form check",
}

_SWITCH_LEAST = {
    "headline": "What we switch on *in phase one*",
    "items": [{"title": "Firewall as a service", "state": "on"}, {"title": "Secure web gateway", "state": "on"},
              {"title": "Inline DLP", "state": "off"}],
}
_SWITCH_TYPICAL = {
    "headline": "Phase one turns on *the controls that matter first*",
    "items": [{"title": "Firewall as a service", "text": "One rule base for every site.", "state": "on"},
              {"title": "Secure web gateway", "text": "Web categories and safe search.", "state": "on"},
              {"title": "Threat prevention", "text": "IPS and anti-malware inline.", "state": "on"},
              {"title": "CASB", "text": "Tenant controls for the main apps.", "state": "on"},
              {"title": "Inline DLP", "text": "Waits for the data owners to sign off.", "state": "off"},
              {"title": "Remote browser isolation", "text": "Planned for the contractor pool.", "state": "off"}],
}
_SWITCH_MOST = {
    "kicker": "Policy rollout",
    "headline": "Eight controls, *five on from day one*",
    "items": [{"title": "Firewall", "text": "Site and user rules.", "state": "on"},
              {"title": "Web gateway", "text": "Categories and safe search.", "state": "on"},
              {"title": "IPS", "state": "on"},
              {"title": "CASB", "text": "Main SaaS tenants.", "state": "on"},
              {"title": "ZTNA", "state": "on"},
              {"title": "Inline DLP", "text": "After data owner review.", "state": "off"},
              {"title": "Browser isolation", "state": "off"},
              {"title": "Shadow AI controls", "text": "Pilot group first.", "state": "pilot"}],
    "source": "Sample content for the form check",
}

_TREE_LEAST = {
    "headline": "Who to call, *and when*",
    "root": {"title": "Account team",
             "children": [{"title": "Sales", "children": [{"title": "Account manager"}]},
                          {"title": "Support", "children": [{"title": "Support desk"}, {"title": "Escalation lead"}]}]},
}
_TREE_TYPICAL = {
    "headline": "How the programme *is run*",
    "highlight": "Cutover lead",
    "root": {"title": "Steering group",
             "children": [{"title": "Architecture", "children": [{"title": "Network design"}, {"title": "Security design"},
                                                                 {"title": "Cloud design"}]},
                          {"title": "Delivery", "children": [{"title": "Site rollout"}, {"title": "Cutover lead"},
                                                             {"title": "Testing"}, {"title": "Training"}]},
                          {"title": "Operations", "children": [{"title": "Service desk"}, {"title": "Monitoring"}]}]},
}
_TREE_MOST = {
    "kicker": "Governance",
    "headline": "One programme, *four workstreams*",
    "root": {"title": "Steering group", "subtitle": "Meets every month",
             "children": [
                 {"title": "Architecture", "subtitle": "Design authority",
                  "children": [{"title": "Network", "subtitle": "Two leads"}, {"title": "Security", "subtitle": "One lead"},
                               {"title": "Cloud", "subtitle": "Shared"}]},
                 {"title": "Delivery", "subtitle": "Weekly review",
                  "children": [{"title": "Site rollout", "subtitle": "40 sites"},
                               {"title": "Cutover", "subtitle": "Owns the plan", "highlight": True},
                               {"title": "Testing", "subtitle": "Per wave"}, {"title": "Training", "subtitle": "IT first"},
                               {"title": "Comms", "subtitle": "Every wave"}, {"title": "Vendors", "subtitle": "Circuits"}]},
                 {"title": "Operations", "subtitle": "Run the service",
                  "children": [{"title": "Service desk", "subtitle": "First line"}, {"title": "Monitoring", "subtitle": "Always on"},
                               {"title": "Changes", "subtitle": "Weekly board"}]},
                 {"title": "Security", "subtitle": "Policy owner",
                  "children": [{"title": "Policy", "subtitle": "Rule reviews"}, {"title": "Audit", "subtitle": "Quarterly"},
                               {"title": "Response", "subtitle": "With the SOC"}]}]},
    "source": "Sample content for the form check",
}

_ORBIT_LEAST = {
    "headline": "Everything the platform *reaches*",
    "items": [{"label": "Branches"}, {"label": "Remote users"}, {"label": "Cloud apps"}],
}
_ORBIT_TYPICAL = {
    "headline": "One platform, *every edge connected*",
    "center": "Cato SASE Platform",
    "items": [{"label": "Branches", "icon": "branch"}, {"label": "Remote users", "icon": "remote"},
              {"label": "Data centers", "icon": "datacenter"}, {"label": "Cloud apps", "icon": "saas"},
              {"label": "IoT and OT", "icon": "iot"}, {"label": "AI agents", "icon": "ai"}],
}
_ORBIT_MOST = {
    "kicker": "Coverage",
    "headline": "Eight edges, *one policy*",
    "center": "Cato SASE Platform",
    "lead": "Every site, user and workload connects to the nearest PoP and gets the same inspection, wherever it sits.",
    "items": [{"label": "Branches"}, {"label": "Remote users"}, {"label": "Data centers"}, {"label": "Public cloud"},
              {"label": "SaaS apps"}, {"label": "IoT and OT"}, {"label": "Partners"}, {"label": "AI agents"}],
    "source": "Sample content for the form check",
}

_ZOOM_LEAST = {
    "headline": "Three pillars, *one platform*",
    "items": [{"title": "Visibility"}, {"title": "Context"}, {"title": "Control"}],
    "focus": 1,
    "detail": {"text": "Context is shared across users, apps, data and AI, so the team can tell which signals to act on."},
}
_ZOOM_TYPICAL = {
    "headline": "Zooming in on *context*",
    "items": [{"title": "Visibility", "icon": "visibility"}, {"title": "Context", "icon": "analytics"},
              {"title": "Control", "icon": "policy"}, {"title": "Networking", "icon": "network"},
              {"title": "Security", "icon": "security"}, {"title": "AI", "icon": "ai"}],
    "focus": 1,
    "detail": {"headline": "Context: *know which risks matter*",
               "text": "Every engine writes to one data lake, so a signal from the firewall and one from DLP are read "
                       "together.",
               "points": ["One data lake for every engine", "Risk ranked by business impact", "Action from the same console"]},
}
_ZOOM_MOST = {
    "kicker": "Platform tour",
    "headline": "Where the *AI controls* sit",
    "items": [{"title": "Networking"}, {"title": "Threat prevention"}, {"title": "Data protection"},
              {"title": "Access"}, {"title": "AI security"}, {"title": "Operations"}],
    "focus": 4,
    "detail": {"headline": "AI security: *see it, then govern it*",
               "text": "The engines that inspect web traffic also read prompts and agent calls, so shadow AI shows up "
                       "in the first week.",
               "points": ["Shadow AI found by app", "Prompts checked for data", "Agent calls governed",
                          "One log for AI events", "Same console"],
               "source": "Sample content for the form check"},
}

SAMPLES = {
    ("sequence", "steps"): [_SEQ_LEAST, _SEQ_TYPICAL, _SEQ_MOST],
    ("single_pass", "pipeline"): [_PIPE_LEAST, _PIPE_TYPICAL, _PIPE_MOST],
    ("layers", "slices"): [_LAYERS_LEAST, _LAYERS_TYPICAL, _LAYERS_MOST],
    ("layers", "terraces"): [_LAYERS_LEAST, _LAYERS_TYPICAL, _LAYERS_MOST],
    ("switchboard", "panel"): [_SWITCH_LEAST, _SWITCH_TYPICAL, _SWITCH_MOST],
    ("tree", "shelves"): [_TREE_LEAST, _TREE_TYPICAL, _TREE_MOST],
    ("orbit", "arcs"): [_ORBIT_LEAST, _ORBIT_TYPICAL, _ORBIT_MOST],
    ("zoom_focus", "callout"): [_ZOOM_LEAST, _ZOOM_TYPICAL, _ZOOM_MOST],
}
