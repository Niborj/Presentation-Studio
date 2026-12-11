"""Draft plug-in kinds for the results readout (2.0): what a proof of concept, a pilot or an assessment found, how
serious it is and what to do about it.

findings        cards    a card per finding: a severity mark and its word, the finding, the evidence, the action at the foot
                ledger   the same findings as rows of one sheet under column heads
recommendation  brief    the recommendation on the lit panel, the reasons numbered beside it, what it takes beneath
                stamp    the recommendation centred on a lit stage and sealed by a Ring; the reasons in a row beneath
swot            cross    four fields round a centre mark: internal over external, helpful beside harmful
                bands    four bands, the letter at the left of each, its items in a row
gap             tracks   a track per dimension: a dot where it stands, a Ring at the target, light running between

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether
a plan exists and the layout draws it. A kind's own layout holds anything inside the kind's limits (and says so in a
composer note when the content is past them); its second layout hands back what it cannot hold. The words a layout
writes itself (High, Because, Strengths, Now ...) are English by default and can be replaced through `labels`.
Severity is told by shape and word as well as colour: a filled disc, a half Ring, an open Ring, a dotted ring.
The cells of the findings ledger are marked tabular, as the cells of a table are.
"""
from __future__ import annotations

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words on the lit feature panel
HILITE = "00FFCC"                   # an accented word on the lit feature panel (as the bento's feature tile sets it)
DEEP = "006F53"                     # the deep brand green (the accent text colour on white): a tag set on the lit panel
TOP, FLOOR = 2.3, 6.3               # the content frame under a two-line headline; the source line sits below it
ROOM = FLOOR - TOP
LIFT = 0.42                         # a block shorter than the frame stands a little above its middle

WORDS = {"high": "High", "medium": "Medium", "low": "Low", "info": "Info",
         "severity": "Severity", "finding": "Finding", "evidence": "Evidence", "action": "Action",
         "recommend": "We recommend", "because": "Because", "needs": "What it takes", "recommended": "Recommended", "by": "By",
         "strengths": "Strengths", "weaknesses": "Weaknesses", "opportunities": "Opportunities", "threats": "Threats",
         "internal": "Internal", "external": "External", "helpful": "Helpful", "harmful": "Harmful",
         "now": "Now", "target": "Target"}


# ================================================================== shared pieces
def _label(spec: dict, key: str) -> str:
    """A word the layout writes itself: the spec's own (`labels: {because: "Why"}`) or the English default."""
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


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _backdrop_ink(c) -> str:
    """The colour of a small label set straight on the slide (a scale word, an axis, a legend): the secondary text
    colour, which still reads where a look draws arcs or light behind the content (Pulse's arcs took the muted one
    below 3:1)."""
    return c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _fade(c, x: float, y: float, w: float, h: float, color: str, a0: float, a1: float, *, name: str, down: bool = False):
    """A thin bar of light that runs from one strength to another (left to right, or downward): never a flat line."""
    return c.shape("rect", x, y, w, h, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear([(color, 0, a0), (color, 100, a1)], 90 if down else 0), line_raw=NOLINE)


def _caps(c, x: float, y: float, w: float, text: str, *, name: str, color: str, size: float = 10.5, align: str = "l",
          h: float = 0.24, anchor: str = "ctr", spacing: float = 1.4, container=None):
    """A small label in tracked capitals, on one line."""
    return c.text(x, y, w, h, plain(text).upper(), name=name, size=size, font_role="body_semibold", color=color, spacing=spacing,
                  align=align, anchor=anchor, max_lines=1, fit=False, autofit=False, balance=False, container=container)


def _caps_w(text: str, size: float = 10.5, spacing: float = 1.4) -> float:
    return _w1(plain(text).upper(), "body_semibold", size, spacing) + 0.06


def _cell(c, *a, **kw):
    """A table cell set as text: marked tabular, so the density check treats it as it treats a native table's cells."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _numbered_ring(c, cx: float, cy: float, d: float, n: int, *, name: str, color: str | None = None, ink: str | None = None,
                   container=None):
    """The default marker: a thin Ring with its number inside."""
    ring = c.ring(cx, cy, d, name=f"{name} Ring", kind="foundational", color=color or c.s["brand"], thickness=0.1,
                  role="diagram")[0]
    ring.container = container
    num = c.text(cx - d / 2, cy - 0.17, d, 0.34, str(n), name=f"{name} Number", size=15 if d >= 0.5 else 13,
                 font_role="headline", align="ctr", anchor="ctr", color=ink or c.accent_text, fit=False, autofit=False,
                 balance=False, container=ring.id)
    return ring, num


def _arrow(c, x: float, y: float, *, name: str, color: str, length: float = 0.2):
    """The small arrow an action stands behind."""
    return living.link(c, living.Path.line((x, y), (x + length, y)), name=name, color=color, width=1.6, tail="triangle")


ARROW = 0.34                        # the arrow and the gap to the words behind it


# ================================================================== findings
SEVERITIES = ("high", "medium", "low", "info")
_SEV_OTHER = {"critical": "high", "severe": "high", "major": "high", "urgent": "high", "moderate": "medium", "med": "medium",
              "minor": "low", "note": "info", "informational": "info", "information": "info", "observation": "info"}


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
    """The warning yellow as a fill: lit from the top left like every Ring, and deepened on a white surface, where
    the yellow alone is too pale to read as a mark (a shade of the same palette colour)."""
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


def _sev_ink(c, level: str, fill: str | None) -> str:
    return c.s["text"] if level in ("high", "medium") else _caption(c, fill)


# ------------------------------------------------------------------ findings: cards
_CARD_TIERS = ((26, 17, 16), (24, 16, 15), (22, 15, 14), (20, 14, 13.5), (18, 13.5, 13), (17, 13, 12.5), (16, 12.5, 12),
               (15, 12, 11.5), (14, 11.5, 11), (13, 11, 10.5), (13, 10.5, 10.5))        # title, evidence, action
_CARD_START = {1: 0, 2: 0, 3: 2, 4: 4, 5: 6}
_BARE_TIERS = {1: (36, 32, 28, 24, 20), 2: (34, 30, 28, 26, 24, 22, 20, 18), 3: (28, 26, 24, 22, 20, 18, 16),
               4: (22, 20, 18, 17, 16, 15, 14), 5: (18, 17, 16, 15, 14, 13)}
FOOT = 0.4                          # the room an action's rule takes: the air over the hairline, and under it


def _cards_plan(fs: list[dict]):
    """Card width, type sizes and the height the tallest card needs. `tight` says the content is past what the cards
    hold even at their smallest type (the kind's own layout still draws it, as small as it goes)."""
    n = len(fs)
    if not 1 <= n <= 5:
        return None
    gap = 0.24 if n <= 3 else 0.2
    pad = {1: 0.4, 2: 0.38, 3: 0.32, 4: 0.26}.get(n, 0.22)
    cw = (CW - gap * (n - 1)) / n
    iw = cw - 2 * pad
    md = 0.3 if n <= 3 else 0.26                                   # the severity mark
    any_ev, any_ac = any(f["evidence"] for f in fs), any(f["action"] for f in fs)
    bare = not (any_ev or any_ac)                                  # findings alone are set larger: they are the whole card
    role, ls = ("headline", 1.05) if bare else ("body_semibold", 1.1)
    tiers = [(t, 0, 0) for t in _BARE_TIERS[n]] if bare else _CARD_TIERS[_CARD_START[n]:]
    t_max, e_max, a_max = (3 if bare or n >= 4 else 2), (5 if n <= 3 else 7), (2 if n <= 3 else 3)
    plan = None
    for tpt, bpt, apt in tiers:
        th = max(_h(f["title"], role, tpt, iw, ls) for f in fs)
        eh = max((_h(f["evidence"], "body", bpt, iw, 1.22) for f in fs if f["evidence"]), default=0.0)
        ah = max((_h(f["action"], "body_semibold", apt, iw - ARROW, 1.15) for f in fs if f["action"]), default=0.0)
        need = pad + md + (0.3 if bare else 0.22) + th + (0.14 + eh if any_ev else 0) + (FOOT + ah if any_ac else 0) + pad
        ok = (max(_n(f["title"], role, tpt, iw, ls) for f in fs) <= t_max
              and all(_n(f["evidence"], "body", bpt, iw, 1.22) <= e_max for f in fs if f["evidence"])
              and all(_n(f["action"], "body_semibold", apt, iw - ARROW, 1.15) <= a_max for f in fs if f["action"])
              and need <= ROOM)
        plan = {"n": n, "gap": gap, "pad": pad, "cw": cw, "iw": iw, "md": md, "bare": bare, "role": role, "ls": ls,
                "tpt": tpt, "bpt": bpt, "apt": apt, "th": th, "eh": eh, "ah": ah, "need": need, "any_ev": any_ev,
                "any_ac": any_ac, "t_max": t_max, "e_max": e_max, "a_max": a_max, "tight": not ok}
        if ok:
            break
    return plan


def _cards_fit(spec: dict) -> bool:
    fs = _findings(spec)
    p = _cards_plan(fs) if 2 <= len(fs) <= 5 else None
    return p is not None and not p["tight"]


@kind("findings", group="proof",
      purpose="What a proof of concept, a pilot or an assessment found: each finding with how serious it is, the evidence "
              "for it and the action it calls for.",
      use_when="A results readout. 2-5 findings, each with a severity (high, medium, low or info) and, when there is "
               "more to say, one line of evidence and one action. `variant: ledger` sets them as rows of one sheet.",
      required=["headline", "findings"], optional=["kicker", "source", "labels"],
      limits={"findings": [2, 5], "title_words": 6, "evidence_words": 16, "action_words": 8},
      motion="The cards rise left to right, each severity mark landing in its card; the actions then draw in along "
             "the foot of the cards as one beat (their own click in click mode). A high finding's mark keeps breathing.",
      original="cards", fits=_cards_fit, signature={"findings"}, aliases=("observations", "issues"))
def findings(spec: dict, ctx: Ctx):
    """A card for each finding: its severity as a mark and a word, the finding, the evidence under it and the action
    on its own line at the foot of the card, behind a small arrow. Suits two to five findings the room will go
    through one at a time."""
    raw = spec.get("findings") or []
    for k, f in enumerate(raw):
        if isinstance(f, dict) and f.get("severity") is not None and _sev(f.get("severity")) is None:
            ctx.warnings.append(f"slide {ctx.slide_no}: finding {k + 1} has severity '{f.get('severity')}'; shown as info "
                                "(use high, medium, low or info)")
    fs = clamp_items(_findings(spec), 2, 5, ctx, "findings.findings")
    rec = ctx.deck.add("findings", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _cards_plan(fs)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these findings are longer than the cards hold (titles of 6 words, "
                            "evidence of 16, actions of 8); they are set as small as they go - shorten them or split the slide")
    n, gap, pad, cw, iw, md = p["n"], p["gap"], p["pad"], p["cw"], p["iw"], p["md"]
    # a card is as tall as its words; a floor keeps few cards from turning into strips, lower for narrow cards, whose
    # short evidence would otherwise leave a band of air over the action
    ch = min(ROOM, max(p["need"], 2.5 if p["bare"] else 3.1 if n <= 3 else 2.75))
    y0 = TOP + (ROOM - ch) * LIFT
    lit = _lit(c)
    wpt = 11.5 if n <= 3 else 10.5
    slack = 1 if p["tight"] else 0
    made = []
    for i, f in enumerate(fs):
        x = L + i * (cw + gap)
        card = c.panel(x, y0, cw, ch, name=f"Finding {i + 1}")
        on = {"container": card.id}
        word = _label(spec, f["severity"])
        marks = _sev_mark(c, x + pad + md / 2, y0 + pad + md / 2, md, f["severity"], name=f"Finding {i + 1} Mark", word=word, **on)
        sev = _caps(c, x + pad + md + 0.12, y0 + pad, iw - md - 0.12, word, name=f"Finding {i + 1} Severity", size=wpt,
                    color=_sev_ink(c, f["severity"], card.fill), h=md, spacing=1.2, **on)
        ev = foot = None
        if p["bare"]:
            # the finding alone: the mark at the top of the card, the words standing on its foot
            title = c.text(x + pad, y0 + pad + md + 0.2, iw, ch - 2 * pad - md - 0.2, f["title"], name=f"Finding {i + 1} Title",
                           size=p["tpt"], min_size=min(p["tpt"], 13), font_role="headline", line_spacing=p["ls"], anchor="b",
                           max_lines=p["t_max"] + slack, **on)
        else:
            ty = y0 + pad + md + 0.22
            title = c.text(x + pad, ty, iw, p["th"] + 0.05, f["title"], name=f"Finding {i + 1} Title", size=p["tpt"],
                           min_size=min(p["tpt"], 12), font_role="body_semibold", line_spacing=p["ls"],
                           max_lines=p["t_max"] + slack, **on)
            if f["evidence"]:
                ev = c.text(x + pad, ty + p["th"] + 0.14, iw, p["eh"] + 0.05, f["evidence"], name=f"Finding {i + 1} Evidence",
                            size=p["bpt"], min_size=10.5, color=c.s["text_secondary"], line_spacing=1.22,
                            max_lines=p["e_max"] + slack, **on)
            if f["action"]:
                # every card's action starts on the same line: the rule hangs from the foot, not from the text above
                ay = y0 + ch - pad - p["ah"]
                rule = _hairline(c, x + pad, ay - 0.18, iw, name=f"Finding {i + 1} Rule")
                arrow = _arrow(c, x + pad, ay + 0.54 * _fl(p["apt"], 1.15), name=f"Finding {i + 1} Arrow", color=lit)
                act = c.text(x + pad + ARROW, ay, iw - ARROW, p["ah"] + 0.05, f["action"], name=f"Finding {i + 1} Action",
                             size=p["apt"], min_size=10.5, font_role="body_semibold", line_spacing=1.15,
                             max_lines=p["a_max"] + slack, **on)
                foot = (rule, arrow, act)
        made.append((card, marks, sev, title, ev, foot))
    # ---- motion: the cards left to right with their marks, then the actions as one beat along the foot
    for i, (card, marks, sev, title, ev, foot) in enumerate(made):
        d = i * 130
        m.add(card, "float_up", "after" if i == 0 else "with", delay=d, dur=520, offset=0.02)
        for k in marks:
            m.add(k, "zoom_fade", "with", delay=d + 160, dur=380, scale_from=0.4, level="subtle")
        m.add(sev, "fade", "with", delay=d + 220, dur=320)
        m.add(title, "fade", "with", delay=d + 260, dur=380)
        m.add(ev, "fade", "with", delay=d + 340, dur=380)
    feet = [foot for *_, foot in made if foot]
    for j, (rule, arrow, act) in enumerate(feet):
        m.add(rule, "wipe", m.step if j == 0 else "with", direction="left", delay=j * 110, dur=380)
        m.add(arrow, "wipe", "with", direction="left", delay=j * 110 + 150, dur=300)
        m.add(act, "fade", "with", delay=j * 110 + 200, dur=380)
    for i, (card, marks, *_rest) in enumerate(made):
        if fs[i]["severity"] == "high":
            living.halo(c, m, marks[0], color=c.s["risk"], pad=0.05, delay=700 + i * 130, period=3000)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ findings: ledger
_LEDGER_TIERS = ((22, 16, 0.24), (20, 15, 0.22), (18, 14, 0.2), (17, 13.5, 0.18), (16, 13, 0.17), (15, 12.5, 0.16),
                 (14, 12, 0.15), (13, 11.5, 0.14), (13, 11, 0.13), (12, 10.5, 0.12))    # finding, the other cells, row padding
_LEDGER_START = {2: 0, 3: 1, 4: 3, 5: 4}
_LEDGER_LOW = {2: 1.2, 3: 1.0, 4: 0.82, 5: 0.66}                    # a row is at least this tall: few rows still fill


def _ledger_plan(spec: dict):
    """The sheet's columns, type sizes and row heights, or None: the ledger holds findings that all carry the same
    optional fields (a column with gaps in it reads as missing data) and at least one of them."""
    fs = _findings(spec)
    n = len(fs)
    if not 2 <= n <= 5 or n != len(spec.get("findings") or []):
        return None
    ev, ac = [bool(f["evidence"]) for f in fs], [bool(f["action"]) for f in fs]
    if any(ev) != all(ev) or any(ac) != all(ac) or not (ev[0] or ac[0]):
        return None
    pad, colgap, head = 0.36, 0.34, 0.5
    sw = max(1.5, 0.26 + 0.12 + max(_caps_w(_label(spec, f["severity"]), 11, 1.2) for f in fs) + colgap)
    rest = CW - 2 * pad - sw
    share = {(True, True): (0.3, 0.41, 0.29), (True, False): (0.42, 0.58, 0.0), (False, True): (0.56, 0.0, 0.44)}[(ev[0], ac[0])]
    fw, ew, aw = (rest * s for s in share)
    # the last column runs to the sheet's edge; the others keep a gap to their neighbour
    f_w = fw - colgap
    e_w = (ew - colgap if ac[0] else ew) if ev[0] else 0.0
    a_w = aw - ARROW if ac[0] else 0.0
    for tpt, bpt, vp in _LEDGER_TIERS[_LEDGER_START[n]:]:
        hs, ok = [], True
        for f in fs:
            cells = [(f["title"], "body_semibold", tpt, f_w, 1.12, 3)]
            if ev[0]:
                cells.append((f["evidence"], "body", bpt, e_w, 1.2, 4))
            if ac[0]:
                cells.append((f["action"], "body_semibold", bpt, a_w, 1.2, 3))
            ok = ok and all(_n(t, r, pt, w, ls) <= cap for t, r, pt, w, ls, cap in cells)
            hs.append(max(_h(t, r, pt, w, ls) for t, r, pt, w, ls, _ in cells) + 2 * vp)
        if not ok or head + sum(hs) + 0.1 > ROOM:
            continue
        tall = [max(h, _LEDGER_LOW[n]) for h in hs]
        if head + sum(tall) + 0.1 <= ROOM:
            hs = tall
        return {"fs": fs, "ev": ev[0], "ac": ac[0], "pad": pad, "sw": sw, "fw": fw, "ew": ew, "f_w": f_w, "e_w": e_w,
                "a_w": a_w, "tpt": tpt, "bpt": bpt, "hs": hs, "head": head, "total": head + sum(hs) + 0.1}
    return None


@form("findings", "ledger", fits=lambda s: _ledger_plan(s) is not None, original="cards")
def findings_ledger(spec: dict, ctx: Ctx):
    """The findings as the rows of one sheet, under column heads: severity, finding, evidence, action, each in its own
    aligned column. Suits findings that all carry the same fields and are read across, like a register."""
    p = _ledger_plan(spec)
    if p is None:
        return hand_back("findings", spec, ctx, "findings 'ledger' holds 2-5 findings that all carry the same fields "
                         "(evidence, action or both) in cells of a few lines; drawn as cards")
    rec = ctx.deck.add("findings", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    fs, pad = p["fs"], p["pad"]
    y0 = TOP + (ROOM - p["total"]) * LIFT
    sheet = c.panel(L, y0, CW, p["total"], name="Findings Sheet")
    on = {"container": sheet.id}
    lit, quiet = _lit(c), _caption(c, sheet.fill)
    xs = L + pad
    xf = xs + p["sw"]
    xe = xf + p["fw"]
    xa = xe + p["ew"]
    heads = [_caps(c, xs, y0 + 0.14, p["sw"] - 0.2, _label(spec, "severity"), name="Column Severity", color=quiet, **on),
             _caps(c, xf, y0 + 0.14, p["f_w"], _label(spec, "finding"), name="Column Finding", color=quiet, **on)]
    if p["ev"]:
        heads.append(_caps(c, xe, y0 + 0.14, p["e_w"], _label(spec, "evidence"), name="Column Evidence", color=quiet, **on))
    if p["ac"]:
        heads.append(_caps(c, xa + ARROW, y0 + 0.14, p["a_w"], _label(spec, "action"), name="Column Action", color=quiet, **on))
    under = _fade(c, xs, y0 + p["head"] - 0.012, CW - 2 * pad, 0.024, lit, 85, 8, name="Column Rule")
    made = []
    y = y0 + p["head"]
    for i, f in enumerate(fs):
        h = p["hs"][i]
        rule = _hairline(c, xs, y, CW - 2 * pad, name=f"Row {i + 1} Rule") if i else None
        word = _label(spec, f["severity"])
        marks = _sev_mark(c, xs + 0.13, y + h / 2, 0.26, f["severity"], name=f"Row {i + 1} Mark", word=word, **on)
        sev = _caps(c, xs + 0.26 + 0.12, y + h / 2 - 0.13, p["sw"] - 0.38 - 0.1, word, name=f"Row {i + 1} Severity", size=11,
                    color=_sev_ink(c, f["severity"], sheet.fill), h=0.26, spacing=1.2, **on)
        sev.meta["tabular"] = True
        cells = [_cell(c, xf, y + 0.04, p["f_w"], h - 0.08, f["title"], name=f"Row {i + 1} Finding", size=p["tpt"],
                       min_size=p["tpt"], font_role="body_semibold", line_spacing=1.12, anchor="ctr", max_lines=3,
                       **on)]
        if p["ev"]:
            cells.append(_cell(c, xe, y + 0.04, p["e_w"], h - 0.08, f["evidence"], name=f"Row {i + 1} Evidence", size=p["bpt"],
                               min_size=p["bpt"], color=c.s["text_secondary"], line_spacing=1.2, anchor="ctr", max_lines=4,
                               **on))
        arrow = None
        if p["ac"]:
            arrow = _arrow(c, xa, y + h / 2, name=f"Row {i + 1} Arrow", color=lit)
            cells.append(_cell(c, xa + ARROW, y + 0.04, p["a_w"], h - 0.08, f["action"], name=f"Row {i + 1} Action",
                               size=p["bpt"], min_size=p["bpt"], font_role="body_semibold", line_spacing=1.2, anchor="ctr",
                               max_lines=3, **on))
        made.append((rule, marks, sev, cells, arrow))
        y += h
    # ---- motion: the sheet and its heads, then the rows top to bottom, each read left to right
    m.add(sheet, "fade", "after", dur=450)
    m.stagger(heads, "fade", first="with", gap=60, dur=320)
    m.add(under, "wipe", "with", direction="left", delay=200, dur=600)
    for i, (rule, marks, sev, cells, arrow) in enumerate(made):
        d = i * 120
        m.add(rule, "wipe", "with", direction="left", delay=d, dur=420)
        for k, mk in enumerate(marks):
            m.add(mk, "zoom_fade", "after" if i == 0 and k == 0 else "with", delay=d, dur=380, scale_from=0.4, level="subtle")
        m.add(sev, "fade", "with", delay=d + 60, dur=320)
        for k, cell in enumerate(cells):
            m.add(cell, "fade", "with", delay=d + 120 + 70 * k, dur=380)
        m.add(arrow, "wipe", "with", direction="left", delay=d + 240, dur=300)
    for i, (_rule, marks, *_rest) in enumerate(made):
        if fs[i]["severity"] == "high":
            living.halo(c, m, marks[0], color=c.s["risk"], pad=0.05, delay=600 + i * 120, period=3000)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== recommendation
_OWN_LEAD = {"by", "before", "until", "within", "in", "on", "from", "after", "as", "asap", "now", "today", "immediately",
             "no", "not", "this", "next", "at", "end-of", "early", "late", "mid"}


def _reco(spec: dict):
    def items(key):
        v = spec.get(key) or []
        return [str(x).strip() for x in ([v] if isinstance(v, str) else v) if str(x).strip()]
    return str(spec.get("recommend") or "").strip(), items("because"), items("needs"), str(spec.get("by") or "").strip()


def _by_text(spec: dict, by: str) -> str:
    """The date tag's words: '30 June' is set as 'By 30 June'; a `by` that opens with its own preposition ('Before
    the renewal', 'Within 90 days') stands as written, and `labels: {by: ""}` sets it bare."""
    if not by:
        return ""
    own = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    lead = str(own["by"]) if "by" in own and own["by"] is not None else WORDS["by"]
    first = plain(by).split()[0].lower().strip(",.:")
    return by if not lead or first in _OWN_LEAD or first == lead.lower() else f"{lead} {by}"


def _tag(c, x: float, y: float, w: float, text: str, *, name: str, on_lit: bool = False, container=None, h: float = 0.36):
    """The date tag: a pill in the brand's own fill with ink that reads on it; on the lit panel, a pill of the deep
    brand green under a fine white rim (a wash of white light there took white words below 4.5:1 in Brief)."""
    lit = _lit(c)
    if on_lit:
        pill = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj={"adj": 50000}, overlap_ok=True, container=container,
                       fill_raw=fx.linear([(DEEP, 0, 94), (DEEP, 100, 82)], 90),
                       line_raw=f'<a:ln w="9525"><a:solidFill>{fx.tint(WHITE, 100, 0, 70)}</a:solidFill></a:ln>', effects_raw="")
        ink = WHITE
    else:
        pill = c.shape("roundRect", x, y, w, h, name=name, role="panel", fill=lit, adj={"adj": 50000}, overlap_ok=True,
                       container=container)
        ink = c.ink(lit)
    word = c.text(x, y, w, h, text, name=f"{name} Label", size=12, font_role="body_bold", color=ink, align="ctr", anchor="ctr",
                  max_lines=1, fit=False, autofit=False, balance=False, container=pill.id)
    return pill, word


def _tag_w(text: str) -> float:
    return _w1(text, "body_bold", 12) + 0.5


# ------------------------------------------------------------------ recommendation: brief
FEATURE_W = 5.9                     # the lit panel that holds the recommendation
STRIP_GAP = 0.2
LIST_AT = 0.42 + 0.24 + 0.16        # the reasons start under their label: the panel's padding, the label, a little air


def _brief_plan(spec: dict):
    """Where the three parts sit and at what size: the sentence on the lit panel, the numbered reasons, the strip of
    what it takes. `tight` says the content is past what the layout holds at its smallest type."""
    text, because, needs, by = _reco(spec)
    because, needs = because[:4], needs[:4]
    nb = len(because)
    if not text or nb < 1:
        return None
    tight = False
    by_t = _by_text(spec, by)
    # ---- the strip beneath: what it takes, and the date tag
    strip = None
    if needs:
        lab_w = _caps_w(_label(spec, "needs"))
        tag_w = _tag_w(by_t) if by_t else 0.0
        ix0 = L + 0.36 + lab_w + 0.44
        ix1 = R - 0.36 - (tag_w + 0.3 if by_t else 0.0)
        col = (ix1 - ix0) / len(needs)
        tw = col - 0.26 - 0.22                                      # the marker, and the gap to the next item
        npt, ok = 11, False
        for npt in (15, 14, 13.5, 13, 12.5, 12, 11.5, 11):
            if all(_n(t, "body", npt, tw, 1.15) <= 2 for t in needs):
                ok = True
                break
        tight = tight or not ok
        nh = max(_h(t, "body", npt, tw, 1.15) for t in needs)
        strip = {"lab_w": lab_w, "tag_w": tag_w, "ix0": ix0, "col": col, "tw": tw, "npt": npt, "nh": nh,
                 "h": max(0.86, nh + 0.36)}
    top_h = ROOM - (strip["h"] + STRIP_GAP if strip else 0.0)
    # ---- the sentence, as large as the panel holds
    pad, lab = 0.42, 0.52
    box_w, box_h = FEATURE_W - 2 * pad, top_h - 2 * pad - lab
    f = textfit.fit(plain(text), "headline", box_w * 72, box_h * 72, 38 if not strip else 34, 18, 1.08, max_lines=7)
    tight = tight or not f.fits
    # ---- the reasons: one size for all, rows of one pitch filling the panel's height, under their label (which
    # stands level with the panel's own label)
    rx = L + FEATURE_W + 0.5
    rw = R - rx
    list_h = top_h - LIST_AT
    pitch = list_h / nb
    d = max(0.36, min(0.56, 0.62 * pitch))                         # the Ring keeps clear of the rules above and below
    tx = d + 0.24
    rpt, ok = 12.5, False
    for rpt in [s for s in (24, 22, 20, 19, 18, 17, 16, 15, 14, 13, 12.5) if s <= {1: 24, 2: 24, 3: 22}.get(nb, 20)]:
        if all(_n(t, "body", rpt, rw - tx, 1.2) <= 3 for t in because) and \
                max(_h(t, "body", rpt, rw - tx, 1.2) for t in because) <= pitch - 0.2:
            ok = True
            break
    tight = tight or not ok
    return {"text": text, "because": because, "needs": needs, "by": by_t, "strip": strip, "top_h": top_h, "pad": pad,
            "lab": lab, "box_w": box_w, "box_h": box_h, "spt": f.pt, "rx": rx, "rw": rw, "pitch": pitch, "d": d, "tx": tx,
            "rpt": rpt, "tight": tight}


def _brief_fit(spec: dict) -> bool:
    text, because, needs, _by = _reco(spec)
    if not (2 <= len(because) <= 4 and len(needs) <= 4):
        return False
    p = _brief_plan(spec)
    return p is not None and not p["tight"]


@kind("recommendation", group="narrative",
      purpose="The one thing we advise: the recommendation as a sentence, the reasons for it, what it takes and by when.",
      use_when="The slide a readout builds up to. One sentence of advice, 2-4 reasons, and optionally up to four things "
               "it needs and a date. `variant: stamp` centres a short recommendation and seals it with a Ring.",
      required=["headline", "recommend", "because"], optional=["needs", "by", "kicker", "source", "labels"],
      limits={"recommend_words": 24, "because": [2, 4], "because_words": 12, "needs": [0, 4], "need_words": 5, "by_words": 4},
      motion="The lit panel rises with the recommendation on it; the reasons then arrive one by one, each numbered Ring "
             "landing before its words; the strip of what it takes wipes in last (on its own click in click mode).",
      original="brief", fits=_brief_fit, signature={"recommend", "because"}, aliases=("recommend", "our_advice"))
def recommendation(spec: dict, ctx: Ctx):
    """The recommendation in large type on the lit panel at the left, the reasons numbered at the right under
    "Because", and what it needs as a strip beneath with the date as a tag. Suits advice that comes with its
    reasons and its conditions."""
    text, because, needs, _by = _reco(spec)
    spec = {**spec, "because": clamp_items(because, 2, 4, ctx, "recommendation.because"),
            "needs": clamp_items(needs, 0, 4, ctx, "recommendation.needs")}
    rec = ctx.deck.add("recommendation", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _brief_plan(spec)
    if p is None:
        if not text:
            ctx.warnings.append(f"slide {ctx.slide_no}: recommendation needs `recommend` (one sentence) and `because` (2-4 reasons)")
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: this recommendation is longer than the layout holds (a sentence of 24 "
                            "words, reasons of 12, needs of 5); it is set as small as it goes - shorten it")
    lit, pad, lab, top_h, strip = _lit(c), p["pad"], p["lab"], p["top_h"], p["strip"]
    # ---- the lit panel: a small label, and the sentence standing on the panel's foot
    plate = feature_panel(c, L, TOP, FEATURE_W, top_h, name="Recommendation Panel")
    on = {"container": plate.id}
    tag = None
    lab_w = FEATURE_W - 2 * pad
    if p["by"] and not strip:
        tw = min(_tag_w(p["by"]), 2.6)
        tag = _tag(c, L + FEATURE_W - pad - tw, TOP + pad - 0.06, tw, p["by"], name="By Tag", on_lit=True, **on)
        lab_w -= tw + 0.2
    plabel = _caps(c, L + pad, TOP + pad, lab_w, _label(spec, "recommend"), name="Recommendation Label", color=WHITE, size=11,
                   spacing=1.6, **on)
    ptick = _fade(c, L + pad, TOP + pad + 0.34, 0.62, 0.03, WHITE, 90, 20, name="Recommendation Tick")
    sentence = c.text(L + pad, TOP + pad + lab, p["box_w"], p["box_h"], p["text"], name="Recommendation", size=p["spt"],
                      min_size=min(p["spt"], 16), font_role="headline", color=WHITE, accent=HILITE, line_spacing=1.08,
                      anchor="b", max_lines=7, **on)
    # ---- the reasons, numbered, under their label
    rx, rw, pitch, d = p["rx"], p["rw"], p["pitch"], p["d"]
    blabel = _caps(c, rx, TOP + pad, rw, _label(spec, "because"), name="Because Label", color=c.accent_text, size=11,
                   spacing=1.6)
    rows = []
    for i, t in enumerate(p["because"]):
        y = TOP + LIST_AT + i * pitch
        rule = _hairline(c, rx, y, rw, name=f"Reason {i + 1} Rule")
        ring, num = _numbered_ring(c, rx + d / 2, y + pitch / 2, d, i + 1, name=f"Reason {i + 1}")
        words = c.text(rx + p["tx"], y + 0.08, rw - p["tx"], pitch - 0.16, t, name=f"Reason {i + 1} Text", size=p["rpt"],
                       min_size=min(p["rpt"], 12), line_spacing=1.2, anchor="ctr", max_lines=3)
        rows.append((rule, ring, num, words))
    # ---- what it takes, and by when
    made = []
    band = slabel = srule = stag = None
    if strip:
        sy, sh = FLOOR - strip["h"], strip["h"]
        band = c.panel(L, sy, CW, sh, name="Needs Strip")
        son = {"container": band.id}
        slabel = _caps(c, L + 0.36, sy, strip["lab_w"], _label(spec, "needs"), name="Needs Label", color=_caption(c, band.fill),
                       h=sh, **son)
        srule = _hairline(c, strip["ix0"] - 0.22, sy + 0.16, 0, name="Needs Rule", vertical=True, length=sh - 0.32)
        for k, t in enumerate(p["needs"]):
            x = strip["ix0"] + k * strip["col"]
            dot = c.ring(x + 0.08, sy + sh / 2, 0.16, name=f"Need {k + 1} Mark", color=lit, thickness=0.24, role="diagram")[0]
            dot.container = band.id
            words = c.text(x + 0.26, sy + 0.08, strip["tw"], sh - 0.16, t, name=f"Need {k + 1}", size=strip["npt"],
                           min_size=min(strip["npt"], 10.5), line_spacing=1.15, anchor="ctr", max_lines=3, **son)
            made.append((dot, words))
        if p["by"]:
            stag = _tag(c, R - 0.36 - strip["tag_w"], sy + (sh - 0.36) / 2, strip["tag_w"], p["by"], name="By Tag", **son)
    # ---- motion: the advice, then why (one reason at a time), then what it takes
    m.add(plate, "float_up", "after", dur=560, offset=0.02)
    m.add(plabel, "fade", "with", delay=180, dur=320)
    m.add(ptick, "wipe", "with", direction="left", delay=220, dur=350)
    m.add(sentence, "fade", "with", delay=260, dur=520)
    if tag:
        m.add(tag[0], "fade", "with", delay=420, dur=350)
        m.add(tag[1], "fade", "with", delay=480, dur=300)
    m.add(blabel, "fade", "after", dur=320)
    for i, (rule, ring, num, words) in enumerate(rows):
        dl = i * 160
        m.add(rule, "wipe", "with", direction="left", delay=dl, dur=400)
        m.add(ring, "zoom_fade", "with", delay=dl + 60, dur=400, scale_from=0.5, level="subtle")
        m.add(num, "fade", "with", delay=dl + 160, dur=300, level="subtle")
        m.add(words, "fade", "with", delay=dl + 180, dur=420, level="subtle")
    if band is not None:
        m.add(band, "wipe", m.step, direction="left", dur=550)
        m.add(slabel, "fade", "with", delay=200, dur=320)
        m.add(srule, "wipe", "with", direction="top", delay=240, dur=300)
        for k, (dot, words) in enumerate(made):
            m.add(dot, "zoom_fade", "with", delay=300 + k * 110, dur=340, scale_from=0.4)
            m.add(words, "fade", "with", delay=340 + k * 110, dur=360)
        if stag:
            m.add(stag[0], "zoom_fade", "with", delay=360 + len(made) * 110, dur=380, scale_from=0.7)
            m.add(stag[1], "fade", "with", delay=440 + len(made) * 110, dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ recommendation: stamp
SEAL = 2.05                         # the Ring that seals the recommendation
SEAL_TEXT = 1.36                    # the width the date has inside it


def _stamp_plan(spec: dict):
    """The stage, the sentence's size and the reasons' columns, or None: the stamp holds a short recommendation,
    reasons of a few words and nothing else (it has no place for `needs`)."""
    text, because, needs, by = _reco(spec)
    nb = len(because)
    if not text or not 2 <= nb <= 4 or needs or nb != len(spec.get("because") or []):
        return None
    if len(plain(text).split()) > 14 or any(len(plain(b).split()) > 6 for b in because):
        return None
    by_t = _by_text(spec, by)
    by_pt = 0.0
    if by_t:
        # the date on one line inside the Ring if it goes at 12pt or more, else on two
        by_pt = next((pt for lines in (1, 2) for pt in (15, 14, 13, 12) if _n(by_t, "body_bold", pt, SEAL_TEXT, 1.05) <= lines),
                     None)
        if by_pt is None:
            return None                                             # a date that does not fit inside the Ring
    gap = 0.36
    cw = (CW - gap * (nb - 1)) / nb
    d = 0.5
    tw = cw - d - 0.22
    # the reasons on one line each when they all go at 16pt or more (siblings read level), else on two or three
    rpt = next((pt for lines, sizes in ((1, (20, 19, 18, 17, 16)), (2 if nb <= 3 else 3, (20, 19, 18, 17, 16, 15)))
                for pt in sizes if all(_n(b, "body_semibold", pt, tw, 1.15) <= lines for b in because)), None)
    if rpt is None:
        return None
    rh = max(d, max(_h(b, "body_semibold", rpt, tw, 1.15) for b in because) + max(0.0, d / 2 - _fl(rpt, 1.15) / 2))
    stage_h = min(2.8, ROOM - 0.4 - rh)
    if stage_h < SEAL + 0.4:
        return None
    sx0 = L + 0.6
    sx1 = R - 0.5 - SEAL - 0.55
    f = textfit.fit(plain(text), "headline", (sx1 - sx0) * 72, (stage_h - 0.6) * 72, 46, 28, 1.05, max_lines=3)
    if not f.fits:
        return None
    return {"text": text, "because": because, "by": by_t, "by_pt": by_pt, "gap": gap, "cw": cw, "d": d, "tw": tw, "rpt": rpt,
            "rh": rh, "stage_h": stage_h, "sx0": sx0, "sx1": sx1, "spt": f.pt, "total": stage_h + 0.4 + rh}


@form("recommendation", "stamp", fits=lambda s: _stamp_plan(s) is not None, original="brief")
def recommendation_stamp(spec: dict, ctx: Ctx):
    """A short recommendation centred and large on a lit stage, sealed at the right by a Ring that carries
    "Recommended" and the date; the reasons stand beneath it as a row of short numbered columns. Suits advice
    that fits in a dozen words and reasons of a few words each."""
    p = _stamp_plan(spec)
    if p is None:
        return hand_back("recommendation", spec, ctx, "recommendation 'stamp' holds a recommendation of 14 words, 2-4 "
                         "reasons of 6 words and no `needs`; drawn as a brief")
    rec = ctx.deck.add("recommendation", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    y0 = TOP + (ROOM - p["total"]) * LIFT
    sh = p["stage_h"]
    stage = feature_panel(c, L, y0, CW, sh, name="Recommendation Stage")
    on = {"container": stage.id}
    sentence = c.text(p["sx0"], y0 + 0.3, p["sx1"] - p["sx0"], sh - 0.6, p["text"], name="Recommendation", size=p["spt"],
                      min_size=p["spt"], font_role="headline", color=WHITE, accent=HILITE, align="ctr", anchor="ctr",
                      line_spacing=1.05, max_lines=3, **on)
    # ---- the seal: a Ring, a dotted ring inside it, the word and the date on the stage's own light
    cx, cy = R - 0.5 - SEAL / 2, y0 + sh / 2
    ink = c.s["accent"] if c.dark else WHITE
    wash = c.shape("ellipse", cx - SEAL / 2 + 0.1, cy - SEAL / 2 + 0.1, SEAL - 0.2, SEAL - 0.2, name="Seal Light", role="decor",
                   overlap_ok=True, fill_raw=fx.radial([(WHITE, 0, 18), (WHITE, 100, 3)]), line_raw=NOLINE, effects_raw="", **on)
    ring = c.ring(cx, cy, SEAL, name="Seal Ring", kind="outline", color=ink, thickness=0.036, role="diagram",
                  effects_raw=fx.effects(fx.glow(ink, 6, 26)) if c.dark else "")[0]
    ring.container = stage.id
    inner = c.shape("ellipse", cx - SEAL / 2 + 0.15, cy - SEAL / 2 + 0.15, SEAL - 0.3, SEAL - 0.3, name="Seal Inner Ring",
                    role="decor", overlap_ok=True, fill_raw="<a:noFill/>", effects_raw="",
                    line_raw=f'<a:ln w="{int(0.9 * 12700)}"><a:solidFill>{fx.tint(ink, 100, 0, 75)}</a:solidFill>'
                             '<a:prstDash val="sysDot"/></a:ln>', **on)
    word = _label(spec, "recommended")
    wpt = 10.5
    ww = min(SEAL - 0.44, _caps_w(word, wpt, 1.2) + 0.04)
    if p["by"]:
        bh = _h(p["by"], "body_bold", p["by_pt"], SEAL_TEXT, 1.05)
        block = 0.24 + 0.1 + bh
        wy = cy - block / 2
        seal_word = _caps(c, cx - ww / 2, wy, ww, word, name="Seal Word", color=WHITE, size=wpt, align="ctr", spacing=1.2, **on)
        tick = _fade(c, cx - 0.2, wy + 0.24 + 0.04, 0.4, 0.016, ink, 90, 90, name="Seal Tick")
        seal_by = c.text(cx - SEAL_TEXT / 2, wy + 0.24 + 0.1, SEAL_TEXT, bh + 0.05, p["by"], name="Seal Date", size=p["by_pt"],
                         min_size=p["by_pt"], font_role="body_bold", color=WHITE, align="ctr", line_spacing=1.05,
                         max_lines=2, balance=False, **on)
    else:
        seal_word = _caps(c, cx - ww / 2, cy - 0.12, ww, word, name="Seal Word", color=WHITE, size=wpt, align="ctr",
                          spacing=1.2, **on)
        tick, seal_by = _fade(c, cx - 0.2, cy + 0.2, 0.4, 0.016, ink, 90, 90, name="Seal Tick"), None
    # ---- the reasons, a short numbered column each
    ry = y0 + sh + 0.4
    cols = []
    for i, b in enumerate(p["because"]):
        x = L + i * (p["cw"] + p["gap"])
        rg, num = _numbered_ring(c, x + p["d"] / 2, ry + p["d"] / 2, p["d"], i + 1, name=f"Reason {i + 1}")
        ty = ry + max(0.0, p["d"] / 2 - _fl(p["rpt"], 1.15) / 2)
        words = c.text(x + p["d"] + 0.22, ty, p["tw"], p["rh"] - (ty - ry) + 0.05, b, name=f"Reason {i + 1} Text", size=p["rpt"],
                       min_size=p["rpt"], font_role="body_semibold", line_spacing=1.15, max_lines=3)
        cols.append((rg, num, words))
    # ---- motion: the stage and its words, the seal pressed onto it, then the reasons left to right
    m.add(stage, "float_up", "after", dur=560, offset=0.02)
    m.add(sentence, "fade", "with", delay=240, dur=520)
    m.add(wash, "fade", "after", dur=300)
    m.add(ring, "zoom_fade", "with", dur=480, scale_from=1.5, level="subtle")
    m.add(inner, "zoom_fade", "with", delay=60, dur=480, scale_from=1.5, level="subtle")
    m.add(seal_word, "fade", "with", delay=300, dur=320, level="subtle")
    m.add(tick, "wipe", "with", direction="left", delay=360, dur=260)
    m.add(seal_by, "fade", "with", delay=400, dur=320, level="subtle")
    for i, (rg, num, words) in enumerate(cols):
        dl = i * 150
        m.add(rg, "zoom_fade", "after" if i == 0 else "with", delay=dl, dur=400, scale_from=0.5)
        m.add(num, "fade", "with", delay=dl + 120, dur=300)
        m.add(words, "fade", "with", delay=dl + 140, dur=420)
    living.halo(c, m, ring, color=ink, pad=0.07, delay=500, period=3600)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== swot
SWOT = ("strengths", "weaknesses", "opportunities", "threats")
HELPFUL = {"strengths", "opportunities"}


def _swot(spec: dict) -> dict:
    def items(key):
        v = spec.get(key) or []
        return [str(x).strip() for x in ([v] if isinstance(v, str) else v) if str(x).strip()]
    return {k: items(k) for k in SWOT}


def _swot_ink(c, key: str, fill: str | None = None) -> str:
    """Helpful fields carry the accent; harmful ones are set in the quiet text colour (never red: a weakness is a
    fact about today, not a failed check)."""
    return c.accent_text if key in HELPFUL else _caption(c, fill)


def _swot_mark(c, x: float, y: float, key: str, *, name: str, container=None):
    """An item's marker: a lit dot where the field helps, an open ring where it harms."""
    if key in HELPFUL:
        fill, eff = living.dot_fill(c, _lit(c))
        return c.shape("ellipse", x, y - 0.05, 0.1, 0.1, name=name, role="diagram", overlap_ok=True, fill_raw=fill,
                       line_raw=NOLINE, effects_raw=eff, container=container)
    el = c.ring(x + 0.055, y, 0.12, name=name, color=c.s["text_muted"], thickness=0.2, role="diagram")[0]
    el.container = container
    return el


# ------------------------------------------------------------------ swot: cross
CROSS_GUT, CROSS_HEAD, CROSS_GAP = 1.12, 0.32, 0.18


def _cross_plan(spec: dict):
    q = _swot(spec)
    q = {k: v[:4] for k, v in q.items()}
    if not all(q.values()):
        return None
    pw = (CW - CROSS_GUT - CROSS_GAP) / 2
    ph = (ROOM - CROSS_HEAD - CROSS_GAP) / 2
    pad = 0.3
    lw = max(1.1, max(_w1(_label(spec, k), "body_semibold", 12.5) for k in SWOT) + 0.08)   # the letter and its word
    ix = pad + lw + 0.3                                             # where the items start, from the panel's left
    iw = pw - ix - pad - 0.24                                       # after their marker
    plan = None
    for pt in (18, 17, 16, 15, 14, 13, 12.5, 12, 11.5, 11, 10.5):
        sp = 0.42 * pt / 72                                         # between two items
        hs = {k: [_h(t, "body", pt, iw, 1.15) for t in v] for k, v in q.items()}
        ok = all(_n(t, "body", pt, iw, 1.15) <= 2 for v in q.values() for t in v) and \
            all(sum(h) + sp * (len(h) - 1) <= ph - 0.36 for h in hs.values())
        plan = {"q": q, "pw": pw, "ph": ph, "pad": pad, "lw": lw, "ix": ix, "iw": iw, "pt": pt, "sp": sp, "hs": hs,
                "tight": not ok}
        if ok:
            break
    return plan


def _swot_ok(spec: dict) -> bool:
    return all(1 <= len(v) <= 4 for v in _swot(spec).values())


def _cross_fit(spec: dict) -> bool:
    p = _cross_plan(spec) if _swot_ok(spec) else None
    return p is not None and not p["tight"]


@kind("swot", group="narrative",
      purpose="Strengths, weaknesses, opportunities and threats as four fields: what is ours and what is outside us, "
              "what helps and what harms.",
      use_when="An assessment's summary view, or the case for change. 1-4 short items in each of the four lists. "
               "`variant: bands` sets them as four rows instead of a grid.",
      required=["headline", "strengths", "weaknesses", "opportunities", "threats"], optional=["kicker", "source", "labels"],
      limits={"strengths": [1, 4], "weaknesses": [1, 4], "opportunities": [1, 4], "threats": [1, 4], "item_words": 6,
              "item_chars": 40},
      motion="The axis words fade in and the centre mark lands; the four fields then rise in reading order, each letter "
             "arriving before its items. The centre mark keeps breathing.",
      original="cross", fits=_cross_fit, signature={"strengths", "weaknesses", "opportunities", "threats"})
def swot(spec: dict, ctx: Ctx):
    """Four fields round a centre mark, each with its letter, its word and its items: what is internal on top, what
    is external below, what helps at the left, what harms at the right, with the axis words small outside the grid.
    Suits a balanced assessment with a few short items in each field."""
    for k in SWOT:
        clamp_items(_swot(spec)[k], 1, 4, ctx, f"swot.{k}")
    rec = ctx.deck.add("swot", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _cross_plan(spec)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these SWOT items are longer than the fields hold (four items of 6 words "
                            "or 40 characters each); they are set as small as they go - shorten them")
    pw, ph, pad, lw, ix, iw, pt, sp = p["pw"], p["ph"], p["pad"], p["lw"], p["ix"], p["iw"], p["pt"], p["sp"]
    gx, gy = L + CROSS_GUT, TOP + CROSS_HEAD
    quiet = _backdrop_ink(c)
    # ---- the axes, small, outside the grid
    axes = [_caps(c, gx, TOP, pw, _label(spec, "helpful"), name="Axis Helpful", color=quiet, align="ctr", spacing=1.6),
            _caps(c, gx + pw + CROSS_GAP, TOP, pw, _label(spec, "harmful"), name="Axis Harmful", color=quiet, align="ctr",
                  spacing=1.6),
            _caps(c, L, gy + ph / 2 - 0.12, CROSS_GUT - 0.12, _label(spec, "internal"), name="Axis Internal", color=quiet,
                  spacing=1.6),
            _caps(c, L, gy + ph + CROSS_GAP + ph / 2 - 0.12, CROSS_GUT - 0.12, _label(spec, "external"), name="Axis External",
                  color=quiet, spacing=1.6)]
    made = []
    for j, key in enumerate(SWOT):
        x = gx + (j % 2) * (pw + CROSS_GAP)
        y = gy + (j // 2) * (ph + CROSS_GAP)
        card = c.panel(x, y, pw, ph, name=f"{key.capitalize()} Field")
        on = {"container": card.id}
        word = _label(spec, key)
        ink = _swot_ink(c, key, card.fill)
        # the letter and its word stand together in the middle of the field's left side
        lh = 46 * 1.2 / 72
        by = y + (ph - lh - 0.28) / 2
        letter = c.text(x + pad, by, lw, lh, plain(word)[:1].upper(), name=f"{key.capitalize()} Letter", size=46,
                        font_role="headline", color=ink if key in HELPFUL else c.s["text_secondary"], line_spacing=1.0,
                        fit=False, autofit=False, balance=False, **on)
        name = c.text(x + pad, by + lh + 0.02, lw, 0.26, word, name=f"{key.capitalize()} Word", size=12.5,
                      font_role="body_semibold", color=c.s["text"], max_lines=1, fit=False, autofit=False, balance=False, **on)
        rule = _hairline(c, x + pad + lw + 0.12, y + 0.24, 0, name=f"{key.capitalize()} Rule", vertical=True, length=ph - 0.48)
        hs = p["hs"][key]
        iy = y + (ph - (sum(hs) + sp * (len(hs) - 1))) / 2
        items = []
        for k, t in enumerate(p["q"][key]):
            mark = _swot_mark(c, x + ix, iy + 0.54 * _fl(pt, 1.15), key, name=f"{key.capitalize()} {k + 1} Mark", **on)
            words = c.text(x + ix + 0.24, iy, iw, hs[k] + 0.05, t, name=f"{key.capitalize()} {k + 1}", size=pt,
                           min_size=min(pt, 10.5), line_spacing=1.15, max_lines=3, **on)
            items.append((mark, words))
            iy += hs[k] + sp
        made.append((card, letter, name, rule, items))
    # ---- the centre mark: the Ring on a round plate of the look's own material, where the four fields meet
    hx, hy = gx + pw + CROSS_GAP / 2, gy + ph + CROSS_GAP / 2
    hub = c.panel(hx - 0.4, hy - 0.4, 0.8, 0.8, name="Centre Disc", prst="ellipse", overlap_ok=True)
    mark = c.ring(hx, hy, 0.5, name="Centre Ring", role="ring")[0]
    # ---- motion: the frame of the reading, then the fields in the order they are read
    m.stagger(axes, "fade", first="after", gap=70, dur=320)
    m.add(hub, "zoom_fade", "with", delay=200, dur=420, scale_from=0.5)
    m.add(mark, "zoom_fade", "with", delay=260, dur=420, scale_from=0.5)
    for j, (card, letter, name, rule, items) in enumerate(made):
        dl = j * 170
        m.add(card, "float_up", "after" if j == 0 else "with", delay=dl, dur=520, offset=0.02)
        m.add(letter, "zoom_fade", "with", delay=dl + 140, dur=420, scale_from=0.6, level="subtle")
        m.add(name, "fade", "with", delay=dl + 220, dur=320)
        m.add(rule, "wipe", "with", direction="top", delay=dl + 240, dur=320)
        for k, (mk, words) in enumerate(items):
            m.add(mk, "zoom_fade", "with", delay=dl + 300 + k * 70, dur=300, scale_from=0.4)
            m.add(words, "fade", "with", delay=dl + 320 + k * 70, dur=360)
    living.halo(c, m, mark, color=_lit(c), pad=0.06, delay=600, period=3600)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ swot: bands
BAND_GAP = 0.14
BAND_LETTER = 46                    # the letter at the head of each band: as large as the band holds comfortably


def _bands_plan(spec: dict):
    """The bands' lead width and the one type size every item takes, or None when an item needs more than its share
    of a band."""
    q = _swot(spec)
    if not _swot_ok(spec) or any(len(v) != len([x for x in ([spec[k]] if isinstance(spec[k], str) else spec[k]) if str(x).strip()])
                                for k, v in q.items()):
        return None
    bh = (ROOM - 3 * BAND_GAP) / 4
    ww = max(_w1(_label(spec, k), "body_semibold", 14) for k in SWOT) + 0.08
    lw = max(_w1(plain(_label(spec, k))[:1].upper(), "headline", BAND_LETTER) for k in SWOT) + 0.1
    lead = 0.36 + lw + 0.16 + ww                                     # the pad, the letter, the gap, the word
    ix0 = L + lead + 0.5
    iw = R - 0.36 - ix0
    # one column grid for all four bands, as many columns as the longest list, so the items stand in columns down
    # the slide (each band cut to its own count set them in a zigzag); the last item of a shorter band runs on to the
    # band's end. One size for every item; short lists are set larger
    cols = max(len(v) for v in q.values())
    col = iw / cols
    for pt in (20, 19, 18, 17, 16, 15, 14, 13.5, 13, 12.5, 12):
        ok = True
        for v in q.values():
            for k, t in enumerate(v):
                tw = (col if k < len(v) - 1 else iw - k * col) - 0.24 - 0.26
                ok = ok and _n(t, "body", pt, tw, 1.12) <= (3 if pt <= 13 else 2) and _h(t, "body", pt, tw, 1.12) <= bh - 0.16
        if ok:
            return {"q": q, "bh": bh, "ww": ww, "lw": lw, "lead": lead, "ix0": ix0, "iw": iw, "pt": pt, "col": col}
    return None


@form("swot", "bands", fits=lambda s: _bands_plan(s) is not None, original="cross")
def swot_bands(spec: dict, ctx: Ctx):
    """Four bands across the slide, one for each list: the letter large at the left with its word, the items in a
    row to the right, on one column grid down all four bands. Suits lists read one after another, top to bottom,
    with items short enough to share a row."""
    p = _bands_plan(spec)
    if p is None:
        return hand_back("swot", spec, ctx, "swot 'bands' holds 1-4 items in each list, each short enough to share a row; "
                         "drawn as a cross")
    rec = ctx.deck.add("swot", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    bh, pt = p["bh"], p["pt"]
    made = []
    for j, key in enumerate(SWOT):
        y = TOP + j * (bh + BAND_GAP)
        band = c.panel(L, y, CW, bh, name=f"{key.capitalize()} Band")
        on = {"container": band.id}
        word = _label(spec, key)
        letter = c.text(L + 0.36, y, p["lw"], bh, plain(word)[:1].upper(), name=f"{key.capitalize()} Letter", size=BAND_LETTER,
                        font_role="headline", color=_swot_ink(c, key, band.fill) if key in HELPFUL else c.s["text_secondary"],
                        anchor="ctr", line_spacing=1.0, fit=False, autofit=False, balance=False, **on)
        name = c.text(L + 0.36 + p["lw"] + 0.16, y, p["ww"], bh, word, name=f"{key.capitalize()} Word", size=14,
                      font_role="body_semibold", color=c.s["text"], anchor="ctr", max_lines=1, fit=False, autofit=False,
                      balance=False, **on)
        rule = _hairline(c, L + p["lead"] + 0.25, y + 0.16, 0, name=f"{key.capitalize()} Rule", vertical=True, length=bh - 0.32)
        v = p["q"][key]
        col = p["col"]
        items = []
        for k, t in enumerate(v):
            x = p["ix0"] + k * col
            cw_ = col if k < len(v) - 1 else p["iw"] - k * col
            mark = _swot_mark(c, x, y + bh / 2, key, name=f"{key.capitalize()} {k + 1} Mark", **on)
            words = c.text(x + 0.24, y + 0.06, cw_ - 0.24 - 0.26, bh - 0.12, t, name=f"{key.capitalize()} {k + 1}", size=pt,
                           min_size=pt, line_spacing=1.12, anchor="ctr", max_lines=3, **on)
            items.append((mark, words))
        made.append((band, letter, name, rule, items))
    # ---- motion: the bands top to bottom, each letter landing before its items run out to the right
    for j, (band, letter, name, rule, items) in enumerate(made):
        dl = j * 170
        m.add(band, "wipe", "after" if j == 0 else "with", direction="left", delay=dl, dur=520)
        m.add(letter, "zoom_fade", "with", delay=dl + 140, dur=420, scale_from=0.6, level="subtle")
        m.add(name, "fade", "with", delay=dl + 220, dur=320)
        m.add(rule, "wipe", "with", direction="top", delay=dl + 240, dur=300)
        for k, (mk, words) in enumerate(items):
            m.add(mk, "zoom_fade", "with", delay=dl + 300 + k * 90, dur=300, scale_from=0.4)
            m.add(words, "fade", "with", delay=dl + 320 + k * 90, dur=360)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== gap
def _num(v):
    try:
        return min(5.0, max(0.0, float(v)))
    except (TypeError, ValueError):
        return None


def _gaps(spec: dict) -> list[dict]:
    out = []
    for g in spec.get("gaps") or []:
        if not isinstance(g, dict) or not str(g.get("label") or "").strip():
            continue
        now = _num(g.get("now"))
        tgt = _num(g.get("target"))
        if now is None:
            continue
        out.append({"label": str(g["label"]).strip(), "now": now, "target": now if tgt is None else tgt,
                    "note": str(g.get("note") or "").strip()})
    return out


def _scale(spec: dict) -> list[str]:
    v = spec.get("scale") or []
    return [str(x).strip() for x in ([v] if isinstance(v, str) else v) if str(x).strip()][:6]


def _legend(c, spec: dict, x: float, y: float):
    """Now and target, said once: the two marks the tracks use, each with its word."""
    lit, quiet = _lit(c), _backdrop_ink(c)
    out = []
    for key in ("now", "target"):
        word = _label(spec, key)
        if key == "now":
            fill, eff = living.dot_fill(c, lit)
            out.append(c.shape("ellipse", x, y - 0.08, 0.16, 0.16, name="Legend Now", role="decor", overlap_ok=True,
                               fill_raw=fill, line_raw=NOLINE, effects_raw=eff))
            mw = 0.16
        else:
            out.append(c.ring(x + 0.1, y, 0.2, name="Legend Target", kind="outline", color=lit, thickness=0.14, role="decor")[0])
            mw = 0.2
        tw = _w1(word, "body", 11) + 0.08
        out.append(c.text(x + mw + 0.09, y - 0.12, tw, 0.24, word, name=f"Legend {key.capitalize()} Label", size=11, color=quiet,
                          anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False))
        x += mw + 0.09 + tw + 0.32
    return out


# ------------------------------------------------------------------ gap: tracks
_TRACK_TIERS = ((20, 14), (18, 13.5), (17, 13), (16, 12.5), (15, 12), (14, 11.5), (13, 11), (13, 10.5), (12, 10.5))
_TRACK_START = {1: 0, 2: 0, 3: 1, 4: 2, 5: 4, 6: 5}


def _tracks_plan(gs: list[dict], scale: list[str]):
    """The label column, the track's ends, the row pitch and the type sizes. `tight` says the labels are past what
    a row holds at the smallest type."""
    n = len(gs)
    if not 1 <= n <= 6:
        return None
    notes = any(g["note"] for g in gs)
    stepwise = len(scale) in (5, 6)
    x1 = R - (0.76 if stepwise else 0.28)
    plan = None
    for lpt, npt in _TRACK_TIERS[_TRACK_START[n]:]:
        lw = max(_w1(g["label"], "body_semibold", lpt) for g in gs)
        if notes:
            lw = max(lw, min(3.2, max(_w1(g["note"], "body", npt) for g in gs if g["note"])))
        lw = min(3.9, max(2.3, lw + 0.12))
        x0 = L + lw + 0.62
        step = (x1 - x0) / 5
        if stepwise:
            s_lines = max(_n(s, "body_semibold", 11, step - 0.14, 1.05) for s in scale)
        elif len(scale) >= 2:
            s_lines = max(_n(s, "body_semibold", 11, (x1 - x0) / len(scale) - 0.2, 1.05) for s in scale)
        else:
            s_lines = 1
        head = 0.5 if s_lines <= 1 else 0.7
        pitch = min(1.45, (ROOM - head) / n)
        lh = max(_h(g["label"], "body_semibold", lpt, lw, 1.1) for g in gs)
        nh = max((_h(g["note"], "body", npt, lw, 1.18) for g in gs if g["note"]), default=0.0)
        block = lh + (0.03 + nh if notes else 0.0)
        ok = (max(_n(g["label"], "body_semibold", lpt, lw, 1.1) for g in gs) <= 2
              and all(_n(g["note"], "body", npt, lw, 1.18) <= 2 for g in gs if g["note"])
              and s_lines <= 2 and block <= pitch - 0.12)
        plan = {"n": n, "lw": lw, "x0": x0, "x1": x1, "step": step, "head": head, "pitch": pitch, "lpt": lpt, "npt": npt,
                "lh": lh, "nh": nh, "block": block, "notes": notes, "stepwise": stepwise, "tight": not ok,
                "total": head + n * pitch}
        if ok:
            break
    return plan


def _tracks_fit(spec: dict) -> bool:
    gs = _gaps(spec)
    p = _tracks_plan(gs, _scale(spec)) if 2 <= len(gs) <= 6 else None
    return p is not None and not p["tight"]


def _scale_labels(c, scale: list[str], p: dict, y: float, h: float) -> list:
    """The scale, said once above the tracks: a word for every step, a word for each end, or the steps' numbers."""
    x0, x1, step = p["x0"], p["x1"], p["step"]
    quiet = _backdrop_ink(c)
    kw = {"size": 11, "min_size": 10.5, "font_role": "body_semibold", "color": quiet, "anchor": "b", "line_spacing": 1.05,
          "max_lines": 2, "balance": False}
    if p["stepwise"]:
        first = 6 - len(scale)                                      # five words name steps 1 to 5; six name 0 to 5
        return [c.text(x0 + (first + j) * step - step / 2 + 0.07, y, step - 0.14, h, s, name=f"Scale Step {first + j}",
                       align="ctr", **kw) for j, s in enumerate(scale)]
    if len(scale) >= 2:
        k = len(scale)
        w = (x1 - x0) / k - 0.2
        out = []
        for j, s in enumerate(scale):
            at = x0 + (x1 - x0) * j / (k - 1)
            bx, al = (at, "l") if j == 0 else (at - w, "r") if j == k - 1 else (at - w / 2, "ctr")
            out.append(c.text(bx, y, w, h, s, name=f"Scale Label {j + 1}", align=al, **kw))
        return out
    if scale:
        return [c.text(x1 - 3.0, y, 3.0, h, scale[0], name="Scale Label 1", align="r", **kw)]
    return [c.text(x0 + v * step - 0.2, y, 0.4, h, str(v), name=f"Scale {v} Number", size=11, font_role="body_semibold",
                   color=quiet, align="ctr", anchor="b", max_lines=1, fit=False, autofit=False, balance=False)
            for v in range(6)]


@kind("gap", group="data",
      purpose="Where each dimension stands today against where it should be, on one scale of 0 to 5.",
      use_when="A maturity or capability assessment: 2-6 dimensions, each with a score for now and a target. `scale` "
               "names the ends of the scale or every step.",
      required=["headline", "gaps"], optional=["scale", "kicker", "source", "labels"],
      limits={"gaps": [2, 6], "now": [0, 5], "target": [0, 5], "label_words": 4, "note_words": 8, "scale": [0, 6],
              "scale_words": 2},
      motion="The scale and its guides draw in; each row then arrives top to bottom: the dot for today lands, the lit "
             "stretch runs from it to the target and the Ring closes it. Light keeps running from now to target.",
      original="tracks", fits=_tracks_fit, signature={"gaps"}, aliases=("gap_analysis", "now_target"))
def gap(spec: dict, ctx: Ctx):
    """One track for each dimension on a shared scale of 0 to 5: a filled dot where it stands now, a Ring at the
    target and the stretch between them lit, with light running from now to target. The scale is labelled once,
    above the tracks. Suits an assessment where the distance still to go is the message."""
    gs = clamp_items(_gaps(spec), 2, 6, ctx, "gap.gaps")
    scale = _scale(spec)
    rec = ctx.deck.add("gap", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _tracks_plan(gs, scale)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these gap labels are longer than a row holds (labels of 4 words, notes "
                            "of 8, scale words of 2); they are set as small as they go - shorten them")
    n, lw, x0, x1, step, pitch = p["n"], p["lw"], p["x0"], p["x1"], p["step"], p["pitch"]
    lit, quiet = _lit(c), c.s["text_muted"]
    y0 = TOP + (ROOM - p["total"]) * LIFT
    ry = y0 + p["head"]                                             # where the first row begins
    k = min(1.3, max(0.9, pitch / 0.8))                             # few rows: larger marks
    dd, rd = 0.26 * k, 0.4 * k
    rim = rd / 2 + 0.04
    # ---- the scale, once: the legend at the left, the words (or numbers) over the steps, a guide down each step
    legend = _legend(c, spec, L, y0 + p["head"] - 0.32)
    words = _scale_labels(c, scale, p, y0, p["head"] - 0.2)
    g0, g1 = ry - 0.12, ry + n * pitch - max(0.0, pitch / 2 - 0.26)
    guides = [_hairline(c, x0 + v * step, g0, 0, name=f"Scale Guide {v}", vertical=True, length=g1 - g0, alpha=34)
              for v in range(6)]
    made = []
    for i, g in enumerate(gs):
        cy = ry + (i + 0.5) * pitch
        xn, xt = x0 + g["now"] / 5 * (x1 - x0), x0 + g["target"] / 5 * (x1 - x0)
        by = cy - (p["block"] if g["note"] else p["lh"]) / 2           # a row without a note centres its label on the track
        label = c.text(L, by, lw, p["lh"] + 0.05, g["label"], name=f"Gap {i + 1} Label", size=p["lpt"],
                       min_size=min(p["lpt"], 12), font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False)
        note = c.text(L, by + p["lh"] + 0.03, lw, p["nh"] + 0.05, g["note"], name=f"Gap {i + 1} Note", size=p["npt"],
                      min_size=10.5, color=c.s["text_secondary"], line_spacing=1.18, max_lines=2, balance=False) \
            if g["note"] else None
        # the track is dashed and quiet from end to end; it stops at the rim of the target's Ring, never crossing it
        spans = [(x0, xt - rim), (xt + rim, x1)]
        base = [living.link(c, living.Path.line((a, cy), (b, cy)), name=f"Gap {i + 1} Track" + ("" if j == 0 else " End"),
                            color=quiet, width=1.1, dash="dash", alpha=70, lit=False, role="diagram")
                for j, (a, b) in enumerate(spans) if b - a > 0.1]
        ahead = xt >= xn
        a, b = (xn + dd / 2, xt - rim) if ahead else (xn - dd / 2, xt + rim)
        path = living.Path.line((a, cy), (b, cy)) if abs(b - a) > 0.12 and (b > a) == ahead else None
        run = living.link(c, path, name=f"Gap {i + 1} Stretch", color=lit, width=2.4 * k, role="diagram") if path else None
        ring = c.ring(xt, cy, rd, name=f"Gap {i + 1} Target", kind="outline", color=lit, thickness=0.14, role="diagram")[0]
        ring.meta["descr"] = f"{g['label']}: target {g['target']:g}"
        fill, eff = living.dot_fill(c, lit)
        dot = c.shape("ellipse", xn - dd / 2, cy - dd / 2, dd, dd, name=f"Gap {i + 1} Now", role="diagram", overlap_ok=True,
                      fill_raw=fill, line_raw=NOLINE, effects_raw=eff,
                      descr=f"{plain(g['label'])}: now {g['now']:g}, target {g['target']:g}")
        made.append((label, note, base, dot, run, ring, path, ahead))
    # ---- motion: the scale, then each row: where it stands, the stretch to cover, the target
    m.stagger(legend + words, "fade", first="after", gap=40, dur=320)
    for v, gd in enumerate(guides):
        m.add(gd, "wipe", "with", direction="top", delay=120 + v * 40, dur=450)
    for i, (label, note, base, dot, run, ring, path, ahead) in enumerate(made):
        dl = i * 150
        m.add(label, "fade", "after" if i == 0 else "with", delay=dl, dur=360)
        m.add(note, "fade", "with", delay=dl + 80, dur=360)
        for j, tr in enumerate(base):
            m.add(tr, "wipe", "with", direction="left", delay=dl + 60 + j * 200, dur=450)
        m.add(dot, "zoom_fade", "with", delay=dl + 220, dur=380, scale_from=0.4, level="subtle")
        m.add(run, "wipe", "with", direction="left" if ahead else "right", delay=dl + 420, dur=560, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl + 760, dur=400, scale_from=0.5, level="subtle")
    for i, (_label_, _note, _base, _dot, _run, ring, path, _ahead) in enumerate(made):
        if path is not None and path.length() >= 1.0:
            living.packets(c, m, path, name=f"Gap {i + 1} Light", size=0.1, tail=2, speed=1.1, rest=1100,
                           delay=1500 + i * 260, count=1, t0=0.5)
        elif path is None:
            living.halo(c, m, ring, color=lit, pad=0.05, delay=1200 + i * 150, period=3400)    # already at its target
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples (python -m cps.formcheck findings recommendation swot gap)
_SWOT_SHORT = {"strengths": ["A network team that knows every site"], "weaknesses": ["Five consoles for one policy"],
               "opportunities": ["Three contracts end this year"], "threats": ["Appliances near end of support"]}
_SWOT_MID = {"strengths": ["Strong network team", "Clean address plan", "Budget already approved"],
             "weaknesses": ["Five consoles for one policy", "VPN for every remote user"],
             "opportunities": ["Three contracts end this year", "Store refresh is planned", "New sites need no hardware"],
             "threats": ["Appliances leave support in 2027", "A second acquisition is likely"]}
_SWOT_FULL = {"strengths": ["Experienced team", "Budget approved", "Clean address plan", "Board sponsor"],
              "weaknesses": ["Five policy consoles", "Slow change process", "Ageing firewalls", "No inline DLP"],
              "opportunities": ["Contracts ending", "Store refresh planned", "Cloud move started", "Two new regions"],
              "threats": ["End of support", "Skills hard to hire", "Another acquisition", "Stricter audits"]}

SAMPLES = {
    ("findings", "cards"): [
        {"headline": "The pilot found two things worth fixing",
         "findings": [{"title": "Guest Wi-Fi can reach the store tills", "severity": "high"},
                      {"title": "A few laptops still use the old VPN client", "severity": "low"}]},
        {"headline": "What four weeks of pilot traffic *showed*", "kicker": "Pilot readout",
         "findings": [{"title": "Guest Wi-Fi can reach the tills", "severity": "high",
                       "evidence": "Nine of twelve stores had no rule between the networks.",
                       "action": "Segment the tills this month"},
                      {"title": "Files leave through personal accounts", "severity": "medium",
                       "evidence": "Forty uploads a day went to storage nobody approved.",
                       "action": "Switch on the upload policy"},
                      {"title": "Old VPN client on finance laptops", "severity": "low",
                       "evidence": "Fourteen devices, all due for replacement.",
                       "action": "Swap them next quarter"}]},
        {"headline": "Five findings, and the first *cannot wait*", "kicker": "Assessment results",
         "source": "Assessment workshop",
         "findings": [{"title": "Flat store network", "severity": "high", "evidence": "Tills and guests share one segment.",
                       "action": "Segment now"},
                      {"title": "Unmanaged file sharing", "severity": "high", "evidence": "Forty uploads a day.",
                       "action": "Enforce the policy"},
                      {"title": "Slow SaaS at two sites", "severity": "medium", "evidence": "Traffic hairpins through head office.",
                       "action": "Break out locally"},
                      {"title": "Legacy VPN client", "severity": "low", "evidence": "Fourteen laptops.", "action": "Retire it"},
                      {"title": "Logs kept 30 days", "severity": "info", "evidence": "Policy asks for ninety.",
                       "action": "Extend retention"}]},
    ],
    ("findings", "ledger"): [
        {"headline": "Most of the risk sits in two findings",
         "findings": [{"title": "Guest Wi-Fi can reach the store tills", "severity": "high",
                       "action": "Segment the tills before peak season"},
                      {"title": "Files leave through personal cloud accounts", "severity": "medium",
                       "action": "Switch on the upload policy for all users"}]},
        {"headline": "Each finding, with its evidence and *the fix*", "kicker": "Security assessment",
         "findings": [{"title": "Flat network in the stores", "severity": "high",
                       "evidence": "Tills and guest Wi-Fi share one segment in 9 of 12 stores.",
                       "action": "Segment by device type"},
                      {"title": "File sharing nobody approved", "severity": "medium",
                       "evidence": "About 40 uploads a day to personal storage accounts.",
                       "action": "Apply the upload policy"},
                      {"title": "SaaS traffic takes the long way", "severity": "medium",
                       "evidence": "Two regions reach their SaaS apps through head office.",
                       "action": "Break out at the nearest PoP"},
                      {"title": "Old VPN client", "severity": "low", "evidence": "Fourteen laptops in the finance team.",
                       "action": "Replace in the next wave"}]},
        {"headline": "The assessment in one table, worst first", "kicker": "Results", "source": "Assessment workshop, sample data",
         "findings": [{"title": "Guest Wi-Fi can reach the payment network", "severity": "high",
                       "evidence": "No rule separates guests from the tills in nine of the twelve stores we tested.",
                       "action": "Segment the tills and cameras before the peak trading weeks"},
                      {"title": "Administrator accounts without a second factor", "severity": "high",
                       "evidence": "Six shared admin logins on the firewalls, none behind single sign-on.",
                       "action": "Move admin access behind the identity provider"},
                      {"title": "Files leave through personal cloud storage", "severity": "medium",
                       "evidence": "Around forty uploads a day to accounts the company does not control.",
                       "action": "Turn on the upload policy for every user"},
                      {"title": "Branch traffic hairpins through head office", "severity": "low",
                       "evidence": "Two regions add about 80 ms to every SaaS session.",
                       "action": "Break out at the nearest PoP"},
                      {"title": "Firewall logs are kept for thirty days", "severity": "info",
                       "evidence": "The retention policy asks for ninety.",
                       "action": "Extend retention in the data lake"}]},
    ],
    ("recommendation", "brief"): [
        {"headline": "Our advice after the pilot",
         "recommend": "Move the remaining stores to Cato before the leases renew.",
         "because": ["Every pilot store went live on the planned night", "The incumbent's contract ends in the autumn"]},
        {"headline": "We would start with *the stores*", "kicker": "Recommendation",
         "recommend": "Roll out to all 140 stores in three waves, starting with the north.",
         "because": ["Pilot stores cut help desk calls by a third", "Store hardware is due for refresh anyway",
                     "The data centres can follow once stores are stable"], "by": "30 June"},
        {"headline": "Start in spring, while the contracts allow it", "kicker": "Our advice", "source": "Pilot report",
         "recommend": "Replace the branch firewalls and the VPN with one Cato service, one region at a time.",
         "because": ["Nine pilot sites, no outages", "Three renewals due this year", "One policy replaces four",
                     "The team knows the console"],
         "needs": ["April budget approval", "A project lead", "May carrier notice", "Two part-time engineers"],
         "by": "end of Q3"},
    ],
    ("recommendation", "stamp"): [
        {"headline": "The short version of our advice", "recommend": "Go ahead with *Cato* for every store.",
         "because": ["The pilot held up", "The timing suits the contracts"]},
        {"headline": "If you take one thing from *this readout*",
         "recommend": "Extend the pilot to the whole northern region.", "by": "March",
         "because": ["No outages in 30 days", "Half the help desk calls", "Hardware refresh is due"]},
        {"headline": "What we would do in your place", "kicker": "Recommendation", "source": "Pilot report",
         "recommend": "Sign for three years and start with the *stores*.", "by": "end of Q2",
         "because": ["Pilot met every target", "Renewals fall this year", "One console to learn", "Costs known up front"]},
    ],
    ("swot", "cross"): [
        {"headline": "An honest look at the network today", **_SWOT_SHORT},
        {"headline": "Why this is *the year* to change", "kicker": "Where we stand", **_SWOT_MID},
        {"headline": "More going for the programme than against it", "kicker": "Assessment", "source": "Workshop notes",
         **_SWOT_FULL},
    ],
    ("swot", "bands"): [
        {"headline": "Four things to know before the workshop", **_SWOT_SHORT},
        {"headline": "The case for change, read top to bottom", "kicker": "Where we stand", **_SWOT_MID},
        {"headline": "Everything the assessment heard, on *one page*", "kicker": "Assessment", "source": "Workshop notes",
         **_SWOT_FULL},
    ],
    ("gap", "tracks"): [
        {"headline": "Remote access has the furthest to go",
         "gaps": [{"label": "Remote access", "now": 1, "target": 4}, {"label": "Site connectivity", "now": 3, "target": 4}]},
        {"headline": "One step up on *every measure* by year end", "kicker": "Maturity assessment",
         "scale": ["Ad hoc", "Automated"],
         "gaps": [{"label": "Site connectivity", "now": 3, "target": 4, "note": "MPLS at nine sites"},
                  {"label": "Remote access", "now": 1.5, "target": 4, "note": "VPN for everyone"},
                  {"label": "Threat prevention", "now": 2, "target": 3.5, "note": "Tuned per appliance"},
                  {"label": "Visibility", "now": 2.5, "target": 4, "note": "Three consoles"}]},
        {"headline": "The gap is widest where the appliances are oldest", "kicker": "Assessment results",
         "source": "Assessment workshop, sample data",
         "scale": ["Ad hoc", "Repeatable", "Defined", "Managed", "Optimised"],
         "gaps": [{"label": "Site connectivity", "now": 3, "target": 4, "note": "MPLS and broadband mixed"},
                  {"label": "Remote access", "now": 1, "target": 4, "note": "One VPN concentrator"},
                  {"label": "Threat prevention", "now": 2, "target": 4, "note": "Signatures updated by hand"},
                  {"label": "Data protection", "now": 1, "target": 3, "note": "No inline DLP today"},
                  {"label": "Visibility", "now": 2, "target": 5, "note": "Logs in three places"},
                  {"label": "Operations", "now": 3, "target": 3, "note": "Change windows work well"}]},
    ],
}
