"""Draft kinds for competitive briefs (2.0): how to position against an alternative, fairly and from evidence.

battlecard   zones    three zones of different weight: Win the lit panel and the largest, Watch and Ask quieter beside it
             duel     two facing columns either side of a lit spine, the questions as a strip the spine runs into
harvey       grid     a matrix of Harvey balls (a Ring filled by quarters), our column on a lit plate, a legend
             columns  each vendor a column card listing the capabilities with a ball beside each; ours is lit
objections   bubbles  speech bubbles in the look's material, theirs quiet and ours lit: as rows, or exchanges side by side
             cards    rows of paired cards joined by a link with light running from what they say to what you say, and
                      a proof column at the right end of each reply
landscape    map      a positioning plot on one plate: shaded quadrants, each player a Ring, ours lit with a halo; names
                      placed where they cross nothing (notes dropped, then a numbered key, when players crowd)

Every layout plans from the measured words (`fits` asks whether a plan exists, the layout draws the plan), is drawn
with shaded fills in the look's material, and is built in all fourteen looks by
`CPS_DRAFT_FORMS=draft_competitive python -m cps.formcheck battlecard harvey objections landscape`.

The cells of these slides (a battlecard's lines, a matrix's labels, the two sides of an objection, a plot's names)
are marked tabular, as the table forms mark theirs: the density check counts the prose around them.
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words and marks on a lit panel
TOP = 2.2                           # content starts here under a headline of up to two lines
FLOOR = 6.3                         # and ends here when a source line follows
GAP = 0.24                          # between sibling cards


# ------------------------------------------------------------------ measuring and small parts
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _fit(text, role: str, pt: float, w: float, lines: int, ls: float = 1.15) -> float | None:
    """The height of a text set at `pt` in a box `w` wide, or None when it runs past `lines` lines or breaks a word."""
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return None if len(m.lines) > lines or m.broken_word else m.height_pt / 72


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _lines(text, role: str, pt: float, w: float, spacing: float = 0.0) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72, spacing))


def _mid(pt: float, ls: float = 1.15) -> float:
    """How far under the top of a text box the middle of its first line's letters sits (where a marker goes)."""
    return 0.56 * textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _floor(spec: dict) -> float:
    return FLOOR if spec.get("source") else 6.38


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


def _rule(c, x: float, y: float, length: float, *, name: str, vertical: bool = False, color: str | None = None,
          alpha: int = 60, container: int | None = None):
    """A hairline that fades out at both ends (never a flat line): from (x, y) rightwards, or downwards if `vertical`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    box = (x - 0.008, y, 0.016, length) if vertical else (x, y - 0.008, length, 0.016)
    el = c.shape("rect", *box, name=name, role="decor", overlap_ok=True, fill_raw=fx.linear(stops, 90 if vertical else 0),
                 line_raw=NOLINE)
    el.container = container
    return el


def _dot(c, cx: float, cy: float, d: float, *, name: str, color: str, container: int | None = None, solid: bool = False,
         thickness: float = 0.22, alpha: int | None = None):
    """An item's mark: a small Ring, or a filled disc where the item is ours."""
    el = c.ring(cx, cy, d, name=name, kind="disc" if solid else "foundational", color=color, thickness=thickness,
                alpha=alpha, role="diagram")[0]
    el.container = container
    return el


def _numbered(c, cx: float, cy: float, d: float, n: int, *, name: str, color: str, ink: str, container: int | None = None):
    """The default marker: a Ring with the item's number in it."""
    ring = c.ring(cx, cy, d, name=f"{name} Ring", color=color, thickness=0.1, role="diagram")[0]
    ring.container = container
    num = c.text(cx - d / 2, cy - d / 2, d, d, str(n), name=f"{name} Number", size=10.5, font_role="body_bold", align="ctr",
                 anchor="ctr", color=ink, fit=False, autofit=False, balance=False, container=ring.id)
    return ring, num


def _tints(stops: list[tuple[str, float]], angle: float | None = None, cx: float = 50, cy: float = 50) -> str:
    """A gradient of tints of one palette colour: stops are (fx.tint(...), position 0-100); linear at `angle`,
    else radial about (cx, cy)."""
    gs = "".join(f'<a:gs pos="{int(p * 1000)}">{t}</a:gs>' for t, p in stops)
    if angle is not None:
        return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
                f'<a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>')
    l, t = int(cx * 1000), int(cy * 1000)
    return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst>{gs}</a:gsLst><a:path path="circle">'
            f'<a:fillToRect l="{l}" t="{t}" r="{100000 - l}" b="{100000 - t}"/></a:path><a:tileRect/></a:gradFill>')


# ================================================================== battlecard: zones and duel
PW, PS = 0.3, 0.26                  # a zone's inner margin: the Win panel, the quieter zones
HEAD = 0.5                          # a zone's label (one line), its rule, and the air under it
LAB = 0.19                          # what a second line of a zone's label adds
MW = 0.38                           # the marker column beside a zone's lines
_W_TIERS = (26, 24, 22, 20, 19, 18, 17, 16, 15, 14, 13, 12)
_S_TIERS = (18, 17, 16, 15, 14, 13, 12.5, 12, 11.5, 11)
_BATTLE = {"against": "Against", "win": "Where we win", "watch": "Where they push back",
           "ask": "Questions to ask", "proof": "Proof"}
_DUEL_W = {**_BATTLE, "win": "We win on", "watch": "They will say", "ask": "Ask them", "us": "Cato", "vs": "VS"}


def _battle(spec: dict) -> dict:
    return {"against": plain(str(spec.get("against") or "")).strip(), "win": _strs(spec.get("win")),
            "watch": _strs(spec.get("watch")), "ask": _strs(spec.get("ask")),
            "proof": str(spec.get("proof") or "").strip(), "lab": _labels(spec)}


def _word(b: dict, key: str, defaults: dict = _BATTLE) -> str:
    return plain(str(b["lab"].get(key) or defaults[key]))


def _zone_rows(items: list[str], role: str, pt: float, tw: float, air: float, lines: int = 3):
    out = []
    for t in items:
        h = _fit(t, role, pt, tw, lines)
        if h is None:
            return None
        out.append(h + air)
    return out


def _win_air(pt: float) -> float:
    return 0.16 + max(0.0, pt - 14) * 0.008


def _side_air(pt: float) -> float:
    return 0.16 if pt >= 13 else 0.13


def _proof_w(b: dict, defaults: dict = _BATTLE) -> float:
    return _one_line(_word(b, "proof", defaults).upper(), "body_bold", 10.5, 1.4) + 0.26     # tracked caps set wider


def _label_lines(b: dict, keys, w: float) -> int:
    """How many lines the widest of these zone labels takes at a zone's width (one or two)."""
    return max(min(2, _lines(_word(b, k).upper(), "body_semibold", 11, w, 1.4)) for k in keys)


def _zones_mode(b: dict, room: float, mode: str, frac: float, force: bool = False):
    """One arrangement of the three zones: `stack` sets Watch over Ask beside the Win panel, `columns` stands the
    three side by side (for long lists); `frac` is the Win panel's share of the width. Type sizes are the largest
    that hold every line; None when none does."""
    ww = round(CW * frac, 3)
    sw = CW - ww - GAP if mode == "stack" else (CW - ww - 2 * GAP) / 2
    if mode == "stack":
        head = HEAD + LAB * (max(_label_lines(b, ("win",), ww - 2 * PW), _label_lines(b, ("watch", "ask"), sw - 2 * PS)) - 1)
    else:
        head = HEAD + LAB * (max(_label_lines(b, ("win",), ww - 2 * PW), _label_lines(b, ("watch", "ask"), sw - 2 * PS)) - 1)
    n_w = len(b["win"])
    most = 99 if force else 3
    win = None
    for wp in ((12, 11) if force else _W_TIERS):
        if wp > {2: 26, 3: 24}.get(n_w, 22):
            continue
        air = 0.1 if force else _win_air(wp)
        rows = _zone_rows(b["win"], "body_semibold", wp, ww - 2 * PW - MW, air, most)
        if rows is None:
            continue
        pp = 14 if wp >= 18 else 13 if wp >= 15 else 12 if wp >= 12 else 11
        ph = 0.0
        if b["proof"]:
            got = _fit(b["proof"], "body", pp, ww - 2 * PW - _proof_w(b), 99 if force else 2)
            if got is None:
                continue
            ph = 0.32 + got
        need = PW + head + sum(rows) + ph + PW - 0.1
        if need <= room or force:
            win = {"wp": wp, "pp": pp, "win": rows, "ph": ph, "need_win": need, "wair": air}
            break
    if win is None:
        return None
    cap = max(win["wp"] - 3, min(win["wp"], 13))
    for sp in ((11, 10.5) if force else _S_TIERS):
        if sp > cap and not force:
            continue
        air = 0.1 if force else _side_air(sp)
        wa = _zone_rows(b["watch"], "body", sp, sw - 2 * PS - MW, air, most)
        ak = _zone_rows(b["ask"], "body", sp, sw - 2 * PS - MW, air, most)
        if wa is None or ak is None:
            continue
        nw_, na_ = (PS + head + sum(r) + PS - 0.08 for r in (wa, ak))
        side = nw_ + GAP + na_ if mode == "stack" else max(nw_, na_)
        if side <= room or force:
            return {"mode": mode, "ww": ww, "sw": sw, "head": head, **win, "sp": sp, "sair": air, "watch": wa, "ask": ak,
                    "need_watch": nw_, "need_ask": na_, "H": min(room, max(win["need_win"], side)), "tight": force}
    return None


def _zones_plan(b: dict, room: float) -> dict:
    """The arrangement that sets the words largest: the side zones' type counts most (it is the smaller), then the
    Win panel's; stacking wins a tie, as the calmer of the two."""
    best, key = None, None
    for mode, frac in (("stack", 0.56), ("stack", 0.52), ("columns", 0.42), ("columns", 0.46), ("columns", 0.5)):
        p = _zones_mode(b, room, mode, frac)
        if p is None:
            continue
        k = (min(p["sp"], 16) + 0.5 * min(p["wp"], p["sp"] + 6) + (0.6 if mode == "stack" else 0.0), -abs(frac - 0.5))
        if key is None or k > key:
            best, key = p, k
    return best or _zones_mode(b, room, "columns", 0.46, force=True)


def _against_tag(c, b: dict, kicker, head, fits=None) -> tuple[list, float, object]:
    """The alternative, named in a tag by the headline: a brand pill and the name beside it, on its own row under the
    headline. Under a two-line headline the row is a little smaller; only when the zones would then lose the room
    their words need does it move up onto the kicker's line (the kicker's box narrowed to its words). `fits(top)`
    says whether the zones hold their words from `top` down. Returns the parts, where the content may start, and
    the kicker."""
    label = _word(b, "against").upper()
    lw = _one_line(label, "body_bold", 10.5, 1.2) + 0.4
    hb = (head.y + head.text_h) if head is not None else 1.0
    if hb + 0.14 + 0.3 + 0.26 > TOP + 0.001:
        # 2.0 review: on the kicker's line the pill crammed the top strip; it keeps a row of its own when it can
        y = hb + 0.12
        start = max(TOP, y + 0.27 + 0.2)
        if kicker is None or fits is None or fits(start):
            return _tag_parts(c, b, label, lw, L, y, 0.27, 13), start, kicker
    if hb + 0.14 + 0.3 + 0.26 > TOP + 0.001 and kicker is not None:
        x = kicker.x + float(kicker.meta.get("text_w") or _one_line(kicker.text, "body_semibold", 11, 1.6)) + 0.36
        size = 13
        if x + lw + 0.14 + _one_line(b["against"], "body_semibold", size) + 0.1 <= R:
            k2 = c.text(kicker.x, kicker.y, x - 0.3 - kicker.x, kicker.h, kicker.text, name=kicker.name,
                        size=kicker.size_pt or 11, font_role="body_semibold", color=kicker.color, spacing=1.6, fit=False,
                        autofit=False, balance=False)
            c.remove(kicker)
            y, h = k2.y + 0.12 - 0.135, 0.27
            return _tag_parts(c, b, label, lw, x, y, h, size), TOP, k2
    y = hb + 0.14
    return _tag_parts(c, b, label, lw, L, y, 0.3, 16), max(TOP, y + 0.3 + 0.26), kicker


def _tag_parts(c, b: dict, label: str, lw: float, x: float, y: float, h: float, size: float) -> list:
    pill = c.shape("roundRect", x, y, lw, h, name="Against Pill", role="panel", adj={"adj": 50000}, fill=c.s["brand"])
    lab = c.text(x, y, lw, h, label, name="Against Label", size=10.5, font_role="body_bold", align="ctr", anchor="ctr",
                 color=c.ink(c.s["brand"]), spacing=1.2, fit=False, autofit=False, balance=False, container=pill.id)
    nx = x + lw + 0.14
    name = c.text(nx, y - 0.04, R - nx, h + 0.08, b["against"], name="Against Name", size=size, min_size=min(size, 12),
                  font_role="body_semibold", anchor="ctr", max_lines=1, balance=False)
    return [pill, lab, name]


def _zone_lines(c, items: list[str], rows: list[float], add: float, x: float, y: float, w: float, *, key: str, pt: float,
                role: str, ink: str, air: float, container: int, mark, right: bool = False) -> list:
    """A zone's lines from `y` down, each with its mark level with the first line of its words. `mark(i, cx, cy)`
    draws the mark; `right` sets the marks at the right edge and ranges the words to them (a column facing left)."""
    made = []
    for i, (t, h) in enumerate(zip(items, rows)):
        ty = y + (air + add) / 2
        marks = mark(i, x + w - 0.12 if right else x + 0.12, ty + _mid(pt))
        txt = _cell(c, x if right else x + MW, ty, w - MW, h - air + 0.05, t, name=f"{key} {i + 1}", size=pt, min_size=10.5,
                    font_role=role, color=ink, align="r" if right else "l", container=container)
        made.append((marks, txt))
        y += h + add
    return made


def _proof_line(c, b: dict, x: float, y: float, w: float, pp: float, ph: float, *, container: int,
                defaults: dict = _BATTLE, right: bool = False) -> list:
    """The evidence at the foot of the Win panel: a rule, a small label and the line itself."""
    lw = _proof_w(b, defaults)
    fl = textfit.first_line_pt(pp, 1.15) / 72
    rule = _rule(c, x, y + 0.14, w, name="Proof Rule", color=WHITE, alpha=45, container=container)
    lab = c.text(x + w - lw + 0.16 if right else x, y + 0.32, lw - 0.16, fl, _word(b, "proof", defaults).upper(),
                 name="Proof Label", size=10.5, font_role="body_bold", color=WHITE, spacing=1.4, anchor="ctr",
                 align="r" if right else "l", fit=False, autofit=False, balance=False, max_lines=1, container=container)
    txt = c.text(x if right else x + lw, y + 0.32, w - lw, ph - 0.32 + 0.05, b["proof"], name="Proof", size=pp, min_size=10.5,
                 color=WHITE, align="r" if right else "l", max_lines=2, container=container)
    return [rule, lab, txt]


@kind("battlecard", group="narrative",
      purpose="Position against one alternative on a single card: where we win, where they push back, what to ask.",
      use_when="An internal competitive brief or deal review that arms a seller against one named alternative. "
               "2-4 wins, 1-4 pushbacks and 1-4 questions, each a short line.",
      required=["headline", "against", "win", "watch", "ask"], optional=["proof", "labels", "kicker", "source"],
      limits={"win": [2, 4], "watch": [1, 4], "ask": [1, 4], "line_words": 12, "against_words": 8, "proof_words": 16},
      motion="The Win panel lands first and its lines rise in order; Watch and Ask follow, one click each in click mode.",
      original="zones", signature={"against", "win"}, aliases=("battle_card",))
def battlecard(spec: dict, ctx: Ctx):
    """Three zones of different weight: where we win is the lit panel and the largest, where they push back and
    what to ask sit quieter beside it, and the alternative is named in a tag by the headline. Short lists stack
    Watch over Ask; long ones stand the three side by side."""
    from .signature import feature_panel
    b = _battle(spec)
    b["win"] = clamp_items(b["win"], 2, 4, ctx, "battlecard.win")
    b["watch"] = clamp_items(b["watch"], 1, 4, ctx, "battlecard.watch")
    b["ask"] = clamp_items(b["ask"], 1, 4, ctx, "battlecard.ask")
    rec = ctx.deck.add("battlecard", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    floor = _floor(spec)
    tag, top, kicker = _against_tag(c, b, kicker, head, fits=lambda t: not _zones_plan(b, floor - t)["tight"]) \
        if b["against"] else ([], TOP, kicker)
    frame_motion(m, kicker, head)
    room = floor - top
    p = _zones_plan(b, room)
    stack = p["mode"] == "stack"
    n_side = len(b["watch"]) + len(b["ask"]) if stack else max(len(b["watch"]), len(b["ask"]))
    H = p["H"] if p["tight"] else min(room, p["H"] + min(0.3 * max(len(b["win"]), n_side), 0.9))
    y0 = top + max(0.0, (room - H) / 2 - 0.05)
    ww, sw, hd, lit_c = p["ww"], p["sw"], p["head"], _lit(c)

    # ---- where we win: the lit panel
    win = feature_panel(c, L, y0, ww, H, name="Win Zone")
    wlab = c.text(L + PW, y0 + PW, ww - 2 * PW, hd - 0.3, _word(b, "win").upper(), name="Win Label", size=11,
                  font_role="body_semibold", color=WHITE, spacing=1.4, fit=False, autofit=False, container=win.id)
    wrule = _rule(c, L + PW, y0 + PW + hd - 0.18, ww - 2 * PW, name="Win Rule", color=WHITE, alpha=45, container=win.id)
    body = H - PW - hd - p["ph"] - (PW - 0.1)
    spare = max(0.0, body - sum(p["win"]))
    add = min(0.4, spare / len(b["win"]))
    wy = y0 + PW + hd + (spare - add * len(b["win"])) / 2
    wrows = _zone_lines(c, b["win"], p["win"], add, L + PW, wy, ww - 2 * PW, key="Win", pt=p["wp"], role="body_semibold",
                        ink=WHITE, air=p["wair"], container=win.id,
                        mark=lambda i, cx, cy: [_dot(c, cx, cy, 0.2, name=f"Win {i + 1} Mark", color=WHITE, solid=True,
                                                     container=win.id)])
    proof = _proof_line(c, b, L + PW, y0 + H - (PW - 0.1) - p["ph"], ww - 2 * PW, p["pp"], p["ph"], container=win.id) \
        if b["proof"] else []

    # ---- where they push back, and what to ask: two quieter zones
    sx = L + ww + GAP
    if stack:
        left = H - GAP - p["need_watch"] - p["need_ask"]
        share = left * len(b["watch"]) / (len(b["watch"]) + len(b["ask"]))
        hw = p["need_watch"] + share
        rects = {"watch": (sx, y0, sw, hw), "ask": (sx, y0 + hw + GAP, sw, H - GAP - hw)}
    else:
        rects = {"watch": (sx, y0, sw, H), "ask": (sx + sw + GAP, y0, sw, H)}
    sides = []
    for key in ("watch", "ask"):
        x, y, w, h = rects[key]
        items, rows = b[key], p[key]
        card = c.panel(x, y, w, h, name=f"{key.title()} Zone")
        lab = c.text(x + PS, y + PS, w - 2 * PS, hd - 0.3, _word(b, key).upper(), name=f"{key.title()} Label", size=11,
                     font_role="body_semibold", color=c.accent_text, spacing=1.4, fit=False, autofit=False, max_lines=2,
                     container=card.id)
        rule = _rule(c, x + PS, y + PS + hd - 0.18, w - 2 * PS, name=f"{key.title()} Rule", alpha=55, container=card.id)
        room_s = h - PS - hd - (PS - 0.08)
        add_s = min(0.32, max(0.0, room_s - sum(rows)) / len(items))
        ys = y + PS + hd + max(0.0, room_s - sum(rows) - add_s * len(items)) / 2
        if key == "watch":
            mark = lambda i, cx, cy, card=card: [_dot(c, cx, cy, 0.2, name=f"Watch {i + 1} Mark", color=c.s["text_muted"],  # noqa: E731
                                                      container=card.id)]
        else:
            mark = lambda i, cx, cy, card=card: list(_numbered(c, cx + 0.03, cy, 0.3, i + 1, name=f"Ask {i + 1}",  # noqa: E731
                                                               color=lit_c, ink=c.s["text"], container=card.id))
        lines = _zone_lines(c, items, rows, add_s, x + PS, ys, w - 2 * PS, key=key.title(), pt=p["sp"],
                            role="body", ink=c.s["text"], air=p["sair"], container=card.id, mark=mark)
        sides.append((card, lab, rule, lines))

    # ---- motion: the tag with the headline, the Win panel and its lines, then the two quieter zones
    m.stagger(tag, "fade", first="after", gap=70, dur=350)
    m.add(win, "zoom_fade", "after", dur=620, scale_from=0.96, level="subtle")
    m.add(wlab, "fade", "with", delay=180, dur=380)
    m.add(wrule, "wipe", "with", direction="left", delay=220, dur=450)
    for i, (marks, txt) in enumerate(wrows):
        for e in marks:
            m.add(e, "zoom_fade", "with", delay=300 + i * 140, dur=360, scale_from=0.3, level="subtle")
        m.add(txt, "float_up", "with", delay=300 + i * 140, dur=480, offset=0.02, level="subtle")
    for j, e in enumerate(proof):
        m.add(e, "wipe" if j == 0 else "fade", "with", delay=420 + len(wrows) * 140 + j * 80, dur=420,
              **({"direction": "left"} if j == 0 else {}))
    for k, (card, lab, rule, lines) in enumerate(sides):
        trig = m.step if (ctx.trigger == "click" or k == 0) else "with"
        dl = 0 if trig != "with" else 260
        m.add(card, "float_up", trig, delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(lab, "fade", "with", delay=dl + 140, dur=360)
        m.add(rule, "wipe", "with", direction="left", delay=dl + 180, dur=420)
        for i, (marks, txt) in enumerate(lines):
            for e in marks:
                m.add(e, "fade", "with", delay=dl + 240 + i * 110, dur=340, level="subtle")
            m.add(txt, "fade", "with", delay=dl + 240 + i * 110, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


MIDW = 0.86                         # the gap the spine stands in
DPAD = 0.28                         # a duel column's inner margin


def _duel_plan(spec: dict):
    b = _battle(spec)
    raw = [len(_strs(spec.get(k))) for k in ("win", "watch", "ask")]
    if not (2 <= raw[0] <= 4 and 1 <= raw[1] <= 4 and 1 <= raw[2] <= 4) or abs(raw[0] - raw[1]) > 2 or not b["against"]:
        return None                                   # a duel is two ranks of about the same strength
    cw, pad = (CW - MIDW) / 2, DPAD
    iw = cw - 2 * pad
    tags = (_word(b, "us", _DUEL_W).upper(), b["against"].upper())
    if any(_one_line(t, "body_semibold", 11, 1.4) > iw for t in tags):
        return None
    titles = (_word(b, "win", _DUEL_W), _word(b, "watch", _DUEL_W))
    floor = _floor(spec)
    # the strip of questions under the two ranks
    ask_l = _word(b, "ask", _DUEL_W).upper()
    alw = _one_line(ask_l, "body_semibold", 11, 1.4) + 0.06
    if alw > 1.6:
        return None
    n_a = len(b["ask"])
    col = (CW - 2 * 0.28 - alw - 0.4) / n_a
    atw = col - 0.44 - 0.2
    asks = []
    for ap in (16, 15, 14, 13, 12):
        hs = [_fit(t, "body", ap, atw, 2 if ap >= 14 else 3) for t in b["ask"]]
        if None not in hs:
            asks.append((ap, max(0.78, max(hs) + 0.36)))
    tw = iw - MW
    wins = {wp: _zone_rows(b["win"], "body_semibold", wp, tw, _win_air(wp) - 0.02, 2) for wp in range(13, 21)}
    theirs = {sp: _zone_rows(b["watch"], "body", sp, tw, _win_air(sp) - 0.02, 2) for sp in range(12, 20)}
    proofs = {}
    for pp in (13, 12):
        got = _fit(b["proof"], "body", pp, iw - _proof_w(b), 2) if b["proof"] else 0.0
        proofs[pp] = None if got is None else (0.28 + got if b["proof"] else 0.0)
    best, key = None, None
    for tp in (22, 20, 18):
        if not all(_one_line(t, "headline", tp) <= iw for t in titles):
            continue
        # the tag stands at the far end of the title's own line when both fit on it, else on a line above
        inline = all(_one_line(titles[k], "headline", tp) + 0.4 + _one_line(tags[k], "body_semibold", 11, 1.4) <= iw
                     for k in (0, 1))
        head = pad + 1.15 * tp / 72 + 0.14 + 0.18 + (0.0 if inline else 0.26)
        for ap, sh in asks:
            room = floor - TOP - sh - GAP
            for wp, rw in wins.items():
                if rw is None or wp > {2: 20, 3: 19}.get(len(b["win"]), 18) or wp > tp - 2 or ap > wp:
                    continue
                pp = 13 if wp >= 16 else 12
                ph = proofs[pp] if proofs[pp] is not None else proofs[12]
                if ph is None:
                    continue
                for sp, rt in theirs.items():
                    if rt is None or sp > wp or sp < wp - 3:
                        continue
                    body = max(sum(rw) + ph, sum(rt))
                    if head + body + pad - 0.1 > room:
                        continue
                    k = (min(wp, sp + 2) + sp + 0.6 * ap + 0.2 * tp, wp)
                    if key is None or k > key:
                        best, key = {"b": b, "cw": cw, "pad": pad, "iw": iw, "tags": tags, "titles": titles, "tp": tp,
                                     "inline": inline, "head": head, "ask_l": ask_l, "alw": alw, "col": col, "atw": atw,
                                     "ap": ap, "sh": sh, "wp": wp, "sp": sp, "pp": 13 if proofs[pp] is not None else 12,
                                     "ph": ph, "rw": rw, "rt": rt, "body": body,
                                     "spare": room - (head + body + pad - 0.1)}, k
    return best


@form("battlecard", "duel", original="zones", fits=lambda s: _duel_plan(s) is not None)
def battlecard_duel(spec: dict, ctx: Ctx):
    """Two ranks facing each other across a lit spine: what we win on at the left, lit, and what they will say at
    the right, each line ranged toward the middle. The spine runs down into a strip of the questions to ask. For a
    card whose two lists are short lines of about the same length."""
    from .signature import feature_panel
    p = _duel_plan(spec)
    if p is None:
        return hand_back("battlecard", spec, ctx, "battlecard 'duel' holds two lists within two lines of each other in "
                         "length, short lines and questions, and a one-line name for the alternative; drawn as zones")
    rec = ctx.deck.add("battlecard", "Title Only")
    rec.meta["variant"] = "duel"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    b, cw, pad, iw, tp = p["b"], p["cw"], p["pad"], p["iw"], p["tp"]
    rows = max(len(b["win"]), len(b["watch"]))
    body = p["body"] + min(0.3 * rows, p["spare"] * 0.8)
    Hc = p["head"] + body + pad - 0.1
    floor = _floor(spec)
    total = Hc + GAP + p["sh"]
    y0 = TOP + max(0.0, (floor - TOP - total) / 2 - 0.05)
    lit_c = _lit(c)
    lx, rx = L, R - cw
    ours = feature_panel(c, lx, y0, cw, Hc, name="Win Column")
    theirs = c.panel(rx, y0, cw, Hc, name="Watch Column")
    th = 1.15 * tp / 72
    ty = y0 + pad + (0.0 if p["inline"] else 0.26)
    heads = []
    for k, (x, card, ink, cap, align) in enumerate(((lx, ours, WHITE, WHITE, "r"),
                                                    (rx, theirs, c.s["text"], c.accent_text, "l"))):
        key = "Win" if k == 0 else "Watch"
        if p["inline"]:                                 # the tag at the outer end of the title's line
            gw = _one_line(p["tags"][k], "body_semibold", 11, 1.4) + 0.04
            tag_box = (x + pad if k == 0 else x + pad + iw - gw, ty + th * 0.52 - 0.1, gw, "l" if k == 0 else "r")
            title_box = (x + pad + gw + 0.3 if k == 0 else x + pad, iw - gw - 0.3)
        else:
            tag_box, title_box = (x + pad, y0 + pad, iw, align), (x + pad, iw)
        heads.append([
            c.text(tag_box[0], tag_box[1], tag_box[2], 0.2, p["tags"][k], name=f"{key} Tag", size=11, font_role="body_semibold",
                   color=cap, spacing=1.4, align=tag_box[3], anchor="ctr", fit=False, autofit=False, max_lines=1,
                   balance=False, container=card.id),
            c.text(title_box[0], ty, title_box[1], th + 0.04, p["titles"][k], name=f"{key} Title", size=tp, min_size=tp,
                   font_role="headline", color=ink, align=align, max_lines=1, line_spacing=1.0, balance=False,
                   container=card.id),
            _rule(c, x + pad, ty + th + 0.14, iw, name=f"{key} Rule", color=WHITE if k == 0 else None, alpha=45,
                  container=card.id)])
    by = y0 + p["head"]

    def spread(own: list[float], room_: float) -> float:
        return min(0.36, max(0.0, room_ - sum(own)) / len(own))

    def start(own: list[float], room_: float, add: float) -> float:
        return by + max(0.0, room_ - sum(own) - add * len(own)) / 2

    wb = body - p["ph"]
    wa_, ta_ = spread(p["rw"], wb), spread(p["rt"], body)
    wrows = _zone_lines(c, b["win"], p["rw"], wa_, lx + pad, start(p["rw"], wb, wa_), iw, key="Win", pt=p["wp"],
                        role="body_semibold", ink=WHITE, air=_win_air(p["wp"]) - 0.02, container=ours.id, right=True,
                        mark=lambda i, cx, cy: [_dot(c, cx, cy, 0.2, name=f"Win {i + 1} Mark", color=WHITE, solid=True,
                                                     container=ours.id)])
    trows = _zone_lines(c, b["watch"], p["rt"], ta_, rx + pad, start(p["rt"], body, ta_), iw, key="Watch", pt=p["sp"],
                        role="body", ink=c.s["text"], air=_win_air(p["sp"]) - 0.02, container=theirs.id,
                        mark=lambda i, cx, cy: [_dot(c, cx, cy, 0.2, name=f"Watch {i + 1} Mark", color=c.s["text_muted"],
                                                     container=theirs.id)])
    proof = _proof_line(c, b, lx + pad, y0 + Hc - (pad - 0.1) - p["ph"], iw, p["pp"], p["ph"], container=ours.id,
                        right=True) if b["proof"] else []

    # ---- the strip of questions, and the spine that runs into it
    sy = y0 + Hc + GAP
    strip = c.panel(L, sy, CW, p["sh"], name="Ask Strip")
    slab = c.text(L + 0.28, sy + 0.1, p["alw"], p["sh"] - 0.2, p["ask_l"], name="Ask Label", size=11, font_role="body_semibold",
                  color=c.accent_text, spacing=1.4, anchor="ctr", fit=False, autofit=False, max_lines=1, balance=False,
                  container=strip.id)
    srule = _rule(c, L + 0.28 + p["alw"] + 0.2, sy + 0.16, p["sh"] - 0.32, name="Ask Rule", vertical=True, alpha=55,
                  container=strip.id)
    asks = []
    ax = L + 0.28 + p["alw"] + 0.4
    ah = max(_h(t, "body", p["ap"], p["atw"]) for t in b["ask"])
    for i, t in enumerate(b["ask"]):
        x = ax + i * p["col"]
        ty_ = sy + (p["sh"] - ah) / 2
        ring, num = _numbered(c, x + 0.16, ty_ + _mid(p["ap"]), 0.3, i + 1, name=f"Ask {i + 1}", color=lit_c,
                              ink=c.s["text"], container=strip.id)
        txt = _cell(c, x + 0.44, ty_, p["atw"], ah + 0.05, t, name=f"Ask {i + 1}", size=p["ap"], min_size=10.5,
                    color=c.s["text"], container=strip.id)
        asks.append((ring, num, txt))
    cx, d = L + cw + MIDW / 2, 0.58
    cy = ty + th / 2
    ring = c.ring(cx, cy, d, name="Versus Ring")[0]
    vs = c.text(cx - d / 2, cy - d / 2, d, d, _word(b, "vs", _DUEL_W).upper(), name="Versus Mark", size=10.5,
                font_role="body_bold", align="ctr", anchor="ctr", color=c.s["text"], fit=False, autofit=False, balance=False,
                container=ring.id)
    path = living.Path.line((cx, cy + d / 2 + 0.08), (cx, sy - 0.06))
    spine = living.link(c, path, name="Spine", color=lit_c, width=1.5, tail="triangle")

    # ---- motion: our rank, the ring, their rank, then the spine carries both down to the questions
    m.add(ours, "zoom_fade", "after", dur=620, scale_from=0.96, level="subtle")
    for j, e in enumerate(heads[0]):
        m.add(e, "wipe" if j == 2 else "fade", "with", delay=160 + j * 70, dur=400, **({"direction": "right"} if j == 2 else {}))
    for i, (marks, txt) in enumerate(wrows):
        m.add(marks[0], "zoom_fade", "with", delay=320 + i * 130, dur=360, scale_from=0.3, level="subtle")
        m.add(txt, "float_up", "with", delay=320 + i * 130, dur=460, offset=0.02, level="subtle")
    for j, e in enumerate(proof):
        m.add(e, "fade", "with", delay=420 + len(wrows) * 130 + j * 70, dur=400)
    m.add(ring, "zoom_fade", "after", dur=480, scale_from=0.5, level="subtle")
    m.add(vs, "fade", "with", delay=160, dur=320, level="subtle")
    m.add(theirs, "fade", m.step, dur=480, level="subtle")
    for j, e in enumerate(heads[1]):
        m.add(e, "wipe" if j == 2 else "fade", "with", delay=140 + j * 70, dur=400, **({"direction": "left"} if j == 2 else {}))
    for i, (marks, txt) in enumerate(trows):
        m.add(marks[0], "fade", "with", delay=280 + i * 120, dur=340, level="subtle")
        m.add(txt, "fade", "with", delay=280 + i * 120, dur=420, level="subtle")
    m.add(spine, "wipe", m.step, direction="top", dur=520, level="subtle")
    m.add(strip, "float_up", "with", delay=260, dur=520, offset=0.02, level="subtle")
    m.add(slab, "fade", "with", delay=420, dur=360)
    m.add(srule, "wipe", "with", direction="top", delay=440, dur=380)
    for i, (rg, num, txt) in enumerate(asks):
        m.add(rg, "zoom_fade", "with", delay=520 + i * 120, dur=340, scale_from=0.4, level="subtle")
        m.add(num, "fade", "with", delay=560 + i * 120, dur=300, level="subtle")
        m.add(txt, "fade", "with", delay=560 + i * 120, dur=420, level="subtle")
    if path.length() >= 1.0:
        living.packets(c, m, path, name="Spine Light", color=lit_c, size=0.1, speed=0.9, rest=1500, delay=900, t0=0.56, tail=2)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== harvey: grid and columns
_SWEEP = {1: 0, 2: 5400000, 3: 10800000}            # where a ball's fill ends: it starts at twelve o'clock, clockwise
_SCALE = {"none": "None", "full": "Full"}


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
                                                                      for k in range(len(vendors))],
                         "given": len(sc)})
    hl = spec.get("highlight")
    hl = hl - 1 if isinstance(hl, int) and not isinstance(hl, bool) and 1 <= hl <= len(vendors) else None
    return vendors, caps, hl


def _ball(c, cx: float, cy: float, d: float, score: int, *, name: str, color: str, container: int | None = None,
          alt: str = "", role: str = "diagram") -> list:
    """A Harvey ball from native shapes: a thin Ring, and inside it a quarter, a half, three quarters or all of a
    disc. Empty is the Ring alone, so the five states differ by shape before colour."""
    t = max(0.014, d * 0.085)
    ring = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, role=role, fill=color, adj={"adj": int(t / d * 100000)},
                   overlap_ok=True, descr=alt, container=container)
    out = [ring]
    di = d - 2 * (t + d * 0.065)
    if score >= 4:
        out.append(c.shape("ellipse", cx - di / 2, cy - di / 2, di, di, name=f"{name} Fill", role=role, fill=color,
                           overlap_ok=True, container=ring.id))
    elif score > 0:
        out.append(c.shape("pie", cx - di / 2, cy - di / 2, di, di, name=f"{name} Fill", role=role, fill=color,
                           adj={"adj1": 16200000, "adj2": _SWEEP[score]}, overlap_ok=True, container=ring.id))
    return out


def _legend(c, x: float, y: float, spec: dict, color: str) -> list:
    """The scale, read left to right: the word for nothing, the five balls, the word for all of it."""
    lab = _labels(spec)
    words = [plain(str(lab.get(k) or _SCALE[k])) for k in ("none", "full")]
    out, d = [], 0.18
    w0 = _one_line(words[0], "body", 10.5) + 0.06
    out.append(c.text(x, y, w0, 0.24, words[0], name="Legend None", size=10.5, color=c.s["text_secondary"], anchor="ctr",
                      fit=False, autofit=False, balance=False))
    bx = x + w0 + 0.1
    for s in range(5):
        out += _ball(c, bx + d / 2 + s * 0.3, y + 0.12, d, s, name=f"Legend Ball {s}", color=color, role="decor")
    tx = bx + 4 * 0.3 + d + 0.1
    out.append(c.text(tx, y, _one_line(words[1], "body", 10.5) + 0.06, 0.24, words[1], name="Legend Full", size=10.5,
                      color=c.s["text_secondary"], anchor="ctr", fit=False, autofit=False, balance=False))
    return out


def _grid_plan(spec: dict, floor: float):
    vendors, caps, hl = _harvey(spec)
    n_v, n_r = len(vendors), len(caps)
    if n_v < 1 or n_r < 1:
        return None
    legend = spec.get("legend", True) is not False
    plate = 0.16 if hl is not None else 0.0            # the lit plate stands this far above and below the rows
    foot = (0.44 if legend else 0.0) + plate
    room = floor - TOP - plate - foot
    for pt, low in ((18, 0.78), (17, 0.7), (16, 0.62), (15, 0.54), (14, 0.48), (13, 0.43), (12, 0.38), (12, 0.34)):
        if pt > {3: 18, 4: 17, 5: 16}.get(n_r, 15):
            continue
        need = max(_one_line(cp["label"], "body_semibold", pt) for cp in caps) + 0.4
        lw = min(max(3.0, need), CW - n_v * 1.3, 5.6)
        cw = min(3.0, (CW - lw) / n_v)
        lw = CW - n_v * cw                              # the label column takes what the ball columns leave
        vp = next((v for v in (15, 14, 13, 12, 11) if v <= pt and all(_fit(x, "body_semibold", v, cw - 0.24, 2, 1.0) is not None
                                                                      for x in vendors)), None)
        if vp is None:
            continue
        hh = max(_h(x, "body_semibold", vp, cw - 0.24, 1.0) for x in vendors) + 0.2
        tall = max(_h(cp["label"], "body_semibold", pt, lw - 0.4) for cp in caps)
        rh = min(0.9, (room - hh) / n_r)
        if rh >= max(low, tall + 0.12) and all(_fit(cp["label"], "body_semibold", pt, lw - 0.4, 2) is not None for cp in caps):
            return {"vendors": vendors, "caps": caps, "hl": hl, "legend": legend, "plate": plate, "foot": foot, "pt": pt,
                    "vp": vp, "lw": lw, "cw": cw, "hh": hh, "rh": rh, "tight": False}
    # more than the grid holds at reading size: the smallest type, rows as tall as the room allows
    pt, vp = 12, 11
    lw = min(5.6, CW - n_v * 1.3)
    cw = (CW - lw) / n_v
    hh = 0.5
    return {"vendors": vendors, "caps": caps, "hl": hl, "legend": legend, "plate": plate, "foot": foot, "pt": pt, "vp": vp,
            "lw": lw, "cw": cw, "hh": hh, "rh": max(0.3, (room - hh) / n_r), "tight": True}


@kind("harvey", group="data",
      purpose="Score several options against the same capabilities with Harvey balls, from none to full.",
      use_when="A side-by-side coverage comparison where the answer is a degree, and the pattern should read before "
               "the words. 2-5 options across, 3-8 capabilities down, scores 0-4.",
      required=["headline", "vendors", "capabilities"], optional=["highlight", "legend", "labels", "kicker", "source"],
      limits={"vendors": [2, 5], "capabilities": [3, 8], "scores": [0, 4], "label_words": 6, "vendor_words": 3},
      motion="The lit plate wipes down our column, then each row arrives with its balls popping in left to right.",
      original="grid", signature={"vendors", "capabilities"}, aliases=("harvey_balls", "coverage_matrix"))
def harvey(spec: dict, ctx: Ctx):
    """A matrix of Harvey balls: capabilities down the left, an option per column, each score a Ring filled by
    quarters. Our column stands on one lit plate and the rest stay unlit, so the eye reads down it first; a legend
    runs from none to full."""
    from .signature import feature_panel
    vendors, caps, _ = _harvey(spec)
    lost = [cp["label"] for cp in caps if cp["given"] != len(vendors)]
    if lost:
        ctx.warnings.append(f"slide {ctx.slide_no}: harvey needs one score per vendor; '{lost[0]}' has "
                            f"{caps[[cp['label'] for cp in caps].index(lost[0])]['given']} for {len(vendors)} (missing scores are drawn empty)")
    spec = {**spec, "vendors": clamp_items(vendors, 2, 5, ctx, "harvey.vendors"),
            "capabilities": clamp_items([{"label": cp["label"], "scores": cp["scores"]} for cp in caps], 3, 8, ctx,
                                        "harvey.capabilities")}
    rec = ctx.deck.add("harvey", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    floor = _floor(spec)
    p = _grid_plan(spec, floor)
    vendors, caps, hl = p["vendors"], p["caps"], p["hl"]
    n_v, n_r, lw, cw, hh, rh = len(vendors), len(caps), p["lw"], p["cw"], p["hh"], p["rh"]
    total = p["plate"] + hh + rh * n_r + p["foot"]
    y0 = TOP + p["plate"] + max(0.0, (floor - TOP - total) / 2 - 0.05)
    ry = y0 + hh                                        # the first row's top
    lit_c = _lit(c)
    quiet = c.s["text_secondary"] if hl is not None else lit_c       # what is not ours stays unlit
    cx = [L + lw + cw * (k + 0.5) for k in range(n_v)]
    rules = [_rule(c, L, ry + i * rh, CW, name=f"Row {i + 1} Rule", alpha=55) for i in range(n_r)]
    plate = None
    if hl is not None:
        pw = min(cw - 0.14, 2.3)
        plate = feature_panel(c, cx[hl] - pw / 2, y0 - 0.16, pw, hh + rh * n_r + 0.32, name="Our Column", overlap_ok=True)
    heads = []
    for k, v in enumerate(vendors):
        ours = k == hl
        heads.append(_cell(c, cx[k] - cw / 2 + 0.12, y0, cw - 0.24, hh - 0.14, v, name=f"Vendor {k + 1}", size=p["vp"],
                           min_size=10.5, font_role="body_semibold", align="ctr", anchor="b", max_lines=2, line_spacing=1.0,
                           color=WHITE if ours else c.s["text"], balance=False, **({"container": plate.id} if ours else {})))
    d = max(0.22, min(0.46, rh * 0.56, cw * 0.4))
    made = []
    for i, cp in enumerate(caps):
        y = ry + i * rh
        label = _cell(c, L, y + 0.04, lw - 0.4, rh - 0.08, cp["label"], name=f"Capability {i + 1}", size=p["pt"], min_size=10.5,
                      font_role="body_semibold", anchor="ctr", max_lines=2, balance=False)
        balls = []
        for k in range(n_v):
            ours = k == hl
            balls.append(_ball(c, cx[k], y + rh / 2, d, cp["scores"][k], name=f"Row {i + 1} Ball {k + 1}",
                               color=WHITE if ours else quiet, container=plate.id if ours else None,
                               alt=f"{vendors[k]}: {cp['scores'][k]} of 4"))
        made.append((label, balls))
    legend = _legend(c, L, ry + n_r * rh + p["plate"] + 0.18, spec, quiet) if p["legend"] else []

    m.add(plate, "wipe", "after", direction="top", dur=650, level="subtle")
    m.stagger(heads, "fade", first="after" if plate is None else "with", gap=60, dur=350)
    for i, (label, balls) in enumerate(made):
        dl = i * 90
        m.add(rules[i], "wipe", "after" if i == 0 else "with", direction="left", delay=dl, dur=450)
        m.add(label, "fade", "with", delay=dl + 60, dur=380, level="subtle")
        for k, parts in enumerate(balls):
            for e in parts:
                m.add(e, "zoom_fade", "with", delay=dl + 160 + k * 55, dur=360, scale_from=0.4, level="subtle")
    m.stagger(legend, "fade", first="after", gap=30, dur=280)
    source_line(rec, spec.get("source"))
    return rec


def _hcols_plan(spec: dict):
    vendors, caps, hl = _harvey(spec)
    n_v, n_r = len(vendors), len(caps)
    if not (2 <= n_v <= 4 and 3 <= n_r <= 5) or len(spec.get("vendors") or []) != n_v \
            or len(spec.get("capabilities") or []) != n_r or any(cp["given"] != n_v for cp in caps):
        return None
    legend = spec.get("legend", True) is not False
    lift = 0.12 if hl is not None else 0.0              # the lit card stands this far proud of the others
    room = _floor(spec) - TOP - 2 * lift - (0.4 if legend else 0.0)
    cw = (CW - GAP * (n_v - 1)) / n_v
    pad = 0.26
    iw = cw - 2 * pad
    best, key = None, None
    for pt in (18, 17, 16, 15, 14, 13, 12):
        if pt > {3: 18, 4: 17}.get(n_r, 16):
            continue
        bd = 0.34 if pt >= 16 else 0.3 if pt >= 14 else 0.27
        hs = [_fit(cp["label"], "body", pt, iw - bd - 0.16, 2) for cp in caps]
        if None in hs:
            continue
        rows = [max(h, bd) + (0.18 if pt >= 16 else 0.15 if pt >= 14 else 0.13) for h in hs]
        for tp in (24, 22, 20, 18, 16):
            if tp < pt + 3 or not all(_one_line(v, "headline", tp) <= iw for v in vendors):
                continue
            head = pad + 1.15 * tp / 72 + 0.12 + 0.14
            ch = head + sum(rows) + pad - 0.1
            if ch <= room:
                k = pt + 0.25 * tp
                if key is None or k > key:
                    best, key = {"vendors": vendors, "caps": caps, "hl": hl, "legend": legend, "lift": lift, "cw": cw,
                                 "pad": pad, "iw": iw, "tp": tp, "head": head, "pt": pt, "bd": bd, "rows": rows, "ch": ch,
                                 "spare": room - ch}, k
                break
    return best


@form("harvey", "columns", original="grid", fits=lambda s: _hcols_plan(s) is not None)
def harvey_columns(spec: dict, ctx: Ctx):
    """Each option a column card: its name at the top and every capability listed under it with a small Harvey ball
    beside it. Ours is the lit card, standing a little proud, and lands last. For two to four options and up to five
    capabilities with short names."""
    from .signature import feature_panel
    p = _hcols_plan(spec)
    if p is None:
        return hand_back("harvey", spec, ctx, "harvey 'columns' holds 2-4 options and 3-5 capabilities whose names fit two "
                         "lines beside a ball; drawn as the grid")
    rec = ctx.deck.add("harvey", "Title Only")
    rec.meta["variant"] = "columns"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    vendors, caps, hl, cw, pad, iw, tp, pt, bd = (p[k] for k in ("vendors", "caps", "hl", "cw", "pad", "iw", "tp", "pt", "bd"))
    n_r = len(caps)
    add = min(0.26, p["spare"] / n_r)
    rows = [h + add for h in p["rows"]]
    ch = p["ch"] + add * n_r
    floor = _floor(spec)
    total = ch + 2 * p["lift"] + (0.4 if p["legend"] else 0.0)
    y0 = TOP + p["lift"] + max(0.0, (floor - TOP - total) / 2 - 0.05)
    lit_c = _lit(c)
    quiet = c.s["text_secondary"] if hl is not None else lit_c
    th = 1.15 * tp / 72
    made = []
    for k, v in enumerate(vendors):
        x = L + k * (cw + GAP)
        ours = k == hl
        card = feature_panel(c, x, y0 - p["lift"], cw, ch + 2 * p["lift"], name=f"Vendor {k + 1} Card") if ours else \
            c.panel(x, y0, cw, ch, name=f"Vendor {k + 1} Card")
        on = {"container": card.id}
        ink = WHITE if ours else c.s["text"]
        title = _cell(c, x + pad, y0 + pad, iw, th + 0.04, v, name=f"Vendor {k + 1}", size=tp, min_size=tp,
                      font_role="headline", color=ink, max_lines=1, line_spacing=1.0, balance=False, **on)
        tone = WHITE if ours else lit_c
        rule = c.shape("rect", x + pad, y0 + pad + th + 0.11, iw, 0.022, name=f"Vendor {k + 1} Rule", role="decor",
                       overlap_ok=True, line_raw=NOLINE, container=card.id,
                       fill_raw=fx.linear([(tone, 0, 90), (tone, 100, 0)], 0))
        y = y0 + p["head"]
        lines = []
        for i, cp in enumerate(caps):
            parts = _ball(c, x + pad + bd / 2, y + rows[i] / 2, bd, cp["scores"][k], name=f"Vendor {k + 1} Ball {i + 1}",
                          color=WHITE if ours else quiet, container=card.id, alt=f"{cp['label']}: {cp['scores'][k]} of 4")
            txt = _cell(c, x + pad + bd + 0.16, y + 0.04, iw - bd - 0.16, rows[i] - 0.08, cp["label"],
                        name=f"Vendor {k + 1} Capability {i + 1}", size=pt, min_size=10.5, anchor="ctr", max_lines=2,
                        color=ink if ours else c.s["text_secondary"], balance=True, **on)
            lines.append((parts, txt))
            y += rows[i]
        made.append((card, title, rule, lines, ours))
    legend = _legend(c, L, y0 + ch + p["lift"] + 0.18, spec, quiet) if p["legend"] else []

    order = [k for k, x in enumerate(made) if not x[4]] + [k for k, x in enumerate(made) if x[4]]
    for n_, k in enumerate(order):
        card, title, rule, lines, ours = made[k]
        trig = m.step if (ours and ctx.trigger == "click") else ("after" if n_ == 0 or ours else "with")
        dl = n_ * 130 if trig == "with" else 0
        m.add(card, "zoom_fade" if ours else "float_up", trig, delay=dl, dur=650 if ours else 520, scale_from=0.95,
              offset=0.025, level="subtle")
        m.add(title, "fade", "with", delay=dl + 160, dur=380, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 220, dur=450)
        for i, (parts, txt) in enumerate(lines):
            for e in parts:
                m.add(e, "zoom_fade", "with", delay=dl + 300 + i * 70, dur=340, scale_from=0.4, level="subtle")
            m.add(txt, "fade", "with", delay=dl + 300 + i * 70, dur=380, level="subtle")
    m.stagger(legend, "fade", first="after", gap=30, dur=280)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== objections: bubbles and cards
_SAY = {"they": "They say", "you": "You say"}
TAIL = 0.15                         # how far a bubble's tail stands out from its side


def _objections(spec: dict) -> list[dict]:
    out = []
    for o in spec.get("objections") or []:
        if isinstance(o, dict) and str(o.get("they") or "").strip() and str(o.get("you") or "").strip():
            out.append({"they": str(o["they"]).strip(), "you": str(o["you"]).strip(),
                        "proof": str(o.get("proof") or "").strip()})
    return out


def _proof_pt(pt: float) -> float:
    return 13 if pt >= 17 else 12 if pt >= 14 else 11


def _lit_skin(c) -> tuple[str, str, str]:
    """The lit material for a shape `feature_panel` cannot draw (a bubble with a tail): brand green lit from inside,
    falling to its own deeper tints, with a lit rim on dark and a soft lift on light."""
    g = c.s["brand"]
    if c.dark:
        fill = _tints([(fx.tint(g, alpha=95), 0), (fx.tint(g, 62, 0, 92), 52), (fx.tint(g, 44, 0, 90), 100)], cx=90, cy=95)
        line = (f'<a:ln w="9525"><a:gradFill><a:gsLst><a:gs pos="0">{fx.tint(c.s["accent"], alpha=70)}</a:gs>'
                f'<a:gs pos="100000">{fx.tint(g, alpha=20)}</a:gs></a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill></a:ln>')
        return fill, line, fx.effects(fx.shadow("md"))
    return _tints([(fx.tint(g), 0), (fx.tint(g, 80), 100)], angle=45), NOLINE, fx.effects(fx.shadow("md", c.s["text"]))


def _bubble(c, x: float, y: float, w: float, h: float, *, side: str, name: str, lit: bool = False):
    """A speech bubble as one native shape: a rounded card whose tail leaves low on its left or right side. The quiet
    one is a panel in the look's material; the lit one carries the feature panel's light."""
    r = min(c.radius(), 0.15 * h)
    dx = (0.5 + TAIL / w) * 100000
    adj = {"adj1": int(-dx if side == "l" else dx), "adj2": 41000, "adj3": int(min(50000, r / min(w, h) * 100000))}
    prst = "wedgeRoundRectCallout"
    if lit:
        fill, line, eff = _lit_skin(c)
        el = c.shape(prst, x, y, w, h, name=name, role="panel", adj=adj, fill_raw=fill, line_raw=line, effects_raw=eff)
        el.fill = c.s["brand"]
        el.meta["material"] = "feature"
        return el
    el = c.panel(x, y, w, h, name=name, prst=prst, adj=adj)
    if "material" not in el.meta:
        # a look whose panels are satin: shape() shades only the outlines it knows, so the bubble is shaded here
        c.remove(el)
        el = c.shape(prst, x, y, w, h, name=name, role="panel", adj=adj, fill_raw=fx.shade_fill(c.s["panel"]),
                     line_raw=fx.rim_line(c.dark, 0.75), effects_raw=fx.depth(w, h, c.dark))
        el.fill = c.s["panel"]
    return el


def _captions(c, x1: float, x2: float, y: float, spec: dict, w: float = 3.0) -> list:
    lab = _labels(spec)
    return [c.text(x, y, w, 0.24, plain(str(lab.get(k) or _SAY[k])).upper(), name=f"{k.title()} Caption", size=11,
                   font_role="body_semibold", color=col, spacing=1.4, fit=False, autofit=False, max_lines=1)
            for k, x, col in (("they", x1, c.s["text_secondary"]), ("you", x2, c.accent_text))]


_B_TIERS = (20, 19, 18, 17, 16, 15, 14, 13, 12, 11.5, 11)
BCAP = 0.34                         # the two captions over the first pair of a conversation set as rows
PROOF_GAP = 0.26                    # a reply's proof: the air above its rule, and from the rule to its words


def _said(objs: list[dict], pt: float, w1: float, w2: float, px: float, py: float, most: tuple[int, int]):
    """Each pair's bubble heights at `pt`: (theirs, ours, their words, our words, the proof's words); None when a
    text runs past its lines."""
    pp = _proof_pt(pt)
    out = []
    for o in objs:
        th = _fit(o["they"], "body", pt, w1 - 2 * px, most[0])
        yh = _fit(o["you"], "body_semibold", pt, w2 - 2 * px, most[1])
        ph = _fit(o["proof"], "body", pp, w2 - 2 * px - 0.24, 2 if most[1] < 99 else 99) if o["proof"] else 0.0
        if None in (th, yh, ph):
            return None
        tw = textfit.measure(plain(o["they"]), "body", pt, (w1 - 2 * px) * 72, 1.15).width_pt / 72
        out.append((th + 2 * py, yh + 2 * py + (PROOF_GAP + ph if o["proof"] else 0.0), th, yh, ph,
                    min(w1, max(1.8, tw + 2 * px + 0.06))))
    return out


def _bubbles_rows(objs: list[dict], room: float, ncol: int = 1, force: bool = False):
    """The conversation as rows: theirs at the left, ours beside it at the right, dropped a little like a reply.
    Four pairs may run in two columns of rows."""
    n = len(objs)
    cgap = 0.5                                       # between two columns of rows: room for two tails
    hw = (CW - cgap * (ncol - 1)) / ncol
    bg = 0.33 if ncol == 1 else 0.22                 # between a pair's two bubbles
    w1 = round((hw - 2 * TAIL - bg) * (0.426 if ncol == 1 else 0.42), 3)
    w2 = round(hw - 2 * TAIL - bg - w1, 3)
    px = 0.26 if ncol == 1 else 0.22
    nrow = math.ceil(n / ncol)
    for pt in ((11, 10.5) if force else _B_TIERS):
        if pt > {2: 20, 3: 18}.get(n, 17) and not force:
            continue
        py = 0.2 if pt >= 16 else 0.16 if pt >= 13 else 0.14
        cells = _said(objs, pt, w1, w2, px, py, (99, 99) if force else (3, 3) if ncol == 1 else (4, 4))
        if cells is None:
            continue
        gap = 0.22 if nrow < 4 else 0.16
        for drop in ((0.08,) if force else (0.34, 0.24, 0.16, 0.08)):
            rows = [max(max(h1, drop + h2) for h1, h2, *_ in cells[r * ncol:(r + 1) * ncol]) for r in range(nrow)]
            total = sum(rows) + gap * (nrow - 1)
            if total <= room or force:
                return {"mode": "rows", "ncol": ncol, "hw": hw, "cgap": cgap, "pt": pt, "pp": _proof_pt(pt), "w1": w1,
                        "w2": w2, "px": px, "py": py, "cells": cells, "drop": drop, "rows": rows, "gap": gap,
                        "total": total}
    return None


def _bubbles_cells(objs: list[dict], room: float, force: bool = False):
    """The conversation as exchanges side by side (three across, or two by two): in each, theirs on top at the
    left and ours under it, set to the right. Bubbles of one row of exchanges share their heights."""
    n = len(objs)
    ncol = n if n <= 3 else 2
    nrow = math.ceil(n / ncol)
    cg, rg, mid, px = 0.3, 0.22, 0.08, 0.24
    cwid = (CW - cg * (ncol - 1)) / ncol
    a, b = (0.84, 0.9) if ncol == 3 else (0.8, 0.86)
    w1, w2 = round(cwid * a - TAIL, 3), round(cwid * b - TAIL, 3)
    for pt in ((11, 10.5) if force else _B_TIERS):
        if pt > {2: 20, 3: 18}.get(n, 17) and not force:
            continue
        py = 0.18 if pt >= 16 else 0.15 if pt >= 13 else 0.13
        cells = _said(objs, pt, w1, w2, px, py, (99, 99) if force else (3, 4))
        if cells is None:
            continue
        rows = []
        for r in range(nrow):
            grp = cells[r * ncol:(r + 1) * ncol]
            rows.append((max(x[0] for x in grp), max(x[1] for x in grp)))
        total = sum(t + mid + o for t, o in rows) + rg * (nrow - 1)
        if total <= room or force:
            return {"mode": "cells", "pt": pt, "pp": _proof_pt(pt), "w1": w1, "w2": w2, "px": px, "py": py, "cells": cells,
                    "ncol": ncol, "nrow": nrow, "cg": cg, "rg": rg, "mid": mid, "cwid": cwid, "rows": rows, "total": total}
    return None


def _bubbles_plan(objs: list[dict], floor: float) -> dict:
    """Rows when they set the words as large as exchanges would (rows read as one conversation); exchanges when
    the replies are long or there are four."""
    r = _bubbles_rows(objs, floor - TOP - BCAP)
    k = _bubbles_cells(objs, floor - TOP)
    if r and (k is None or r["pt"] >= k["pt"] - (0 if len(objs) >= 3 else 2)):
        return r
    return k or _bubbles_cells(objs, floor - TOP, force=True)


def _reply_parts(c, o: dict, p: dict, x: float, y: float, w: float, h: float, i: int, container: int) -> tuple:
    """Our words in a lit bubble, the block centred in it, with the proof under a rule at its foot."""
    yh, ph = p["cells"][i][3], p["cells"][i][4]
    block = yh + (PROOF_GAP + ph if o["proof"] else 0.0)
    ty = y + (h - block) / 2
    reply = _cell(c, x + p["px"], ty, w - 2 * p["px"], yh + 0.05, o["you"], name=f"Reply {i + 1}", size=p["pt"],
                  min_size=10.5, font_role="body_semibold", color=WHITE, container=container)
    proof = []
    if o["proof"]:
        fy = ty + yh + 0.1
        pp = p["pp"]
        proof = [_rule(c, x + p["px"], fy, w - 2 * p["px"], name=f"Reply {i + 1} Proof Rule", color=WHITE, alpha=40,
                       container=container),
                 _dot(c, x + p["px"] + 0.07, fy + PROOF_GAP - 0.1 + _mid(pp), 0.14, name=f"Reply {i + 1} Proof Mark",
                      color=WHITE, container=container),
                 c.text(x + p["px"] + 0.24, fy + PROOF_GAP - 0.1, w - 2 * p["px"] - 0.24, ph + 0.05, o["proof"],
                        name=f"Reply {i + 1} Proof", size=pp, min_size=10.5, color=WHITE, max_lines=2, container=container)]
    return reply, proof


@kind("objections", group="narrative",
      purpose="Answer the objections a buyer raises, each beside the reply and the proof behind it.",
      use_when="Preparing a seller for the pushback they will hear: what the other side says, what to say back, and "
               "the evidence. 2-4 objections, one short sentence each, a reply of one or two.",
      required=["headline", "objections"], optional=["labels", "kicker", "source"],
      limits={"objections": [2, 4], "they_words": 10, "you_words": 14, "proof_words": 8},
      motion="Each objection pops in and its reply lands beside or beneath it a beat later; one pair a click in click mode.",
      original="bubbles", signature={"objections"}, aliases=("objection_handling", "they_say"))
def objections(spec: dict, ctx: Ctx):
    """A conversation in speech bubbles: each objection a quiet bubble at the left, the reply a lit bubble at the
    right with its proof on a small line inside. Short exchanges run as rows, the reply set a little lower like an
    answer; long ones, or four, stand side by side as separate exchanges, the reply under the objection."""
    objs = clamp_items(_objections(spec), 2, 4, ctx, "objections.objections")
    rec = ctx.deck.add("objections", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    floor = _floor(spec)
    p = _bubbles_plan(objs, floor)
    n, pt, py, px, w1, w2 = len(objs), p["pt"], p["py"], p["px"], p["w1"], p["w2"]
    made, caps = [], []
    if p["mode"] == "rows":
        room, ncol, nrow = floor - TOP - BCAP, p["ncol"], len(p["rows"])
        gap = p["gap"] + (min(0.3, max(0.0, room - p["total"]) / nrow) if nrow > 1 else 0.0)
        total = sum(p["rows"]) + gap * (nrow - 1)
        y0 = TOP + BCAP + max(0.0, (room - total) / 2 - 0.05)
        tops = [y0 + sum(p["rows"][:r]) + gap * r for r in range(nrow)]
        for k in range(ncol):
            hx = L + k * (p["hw"] + p["cgap"])
            caps += _captions(c, hx + TAIL + px, hx + p["hw"] - TAIL - w2 + px, y0 - BCAP + 0.04, spec,
                              w=min(3.0, w1 - 2 * px))
        if ncol > 1:
            for k, e in enumerate(caps):
                c.rename(e, f"{e.name} {k // 2 + 1}")
        for i, (o, (h1, h2, th, *_)) in enumerate(zip(objs, p["cells"])):
            r, k = divmod(i, ncol)
            hx, y, row = L + k * (p["hw"] + p["cgap"]), tops[r], p["rows"][r]
            x1, x2 = hx + TAIL, hx + p["hw"] - TAIL - w2
            bw = p["cells"][i][5]                       # a speech bubble hugs its words
            theirs = _bubble(c, x1, y, bw, h1, side="l", name=f"Objection {i + 1} Bubble")
            said = _cell(c, x1 + px, y + py, bw - 2 * px, th + 0.05, o["they"], name=f"Objection {i + 1}", size=pt,
                         min_size=10.5, color=c.s["text_secondary"], container=theirs.id)
            oy = y + min(p["drop"], max(0.0, row - h2))
            ours = _bubble(c, x2, oy, w2, h2, side="r", name=f"Reply {i + 1} Bubble", lit=True)
            reply, proof = _reply_parts(c, o, p, x2, oy, w2, h2, i, ours.id)
            made.append((theirs, said, ours, reply, proof))
    else:
        ncol, cwid, cg, mid = p["ncol"], p["cwid"], p["cg"], p["mid"]
        room = floor - TOP
        rg = p["rg"] + min(0.4, max(0.0, room - p["total"]) / max(1, p["nrow"] - 1)) if p["nrow"] > 1 else p["rg"]
        total = sum(t + mid + o_ for t, o_ in p["rows"]) + rg * (p["nrow"] - 1)
        y0 = TOP + max(0.0, (room - total) / 2 - 0.05)
        tops = [y0 + sum(t + mid + o_ + rg for t, o_ in p["rows"][:r]) for r in range(p["nrow"])]
        for i, o in enumerate(objs):
            r, k = divmod(i, ncol)
            cx, y = L + k * (cwid + cg), tops[r]
            t_h, o_h = p["rows"][r]
            bw = p["cells"][i][5]                       # a speech bubble hugs its words
            theirs = _bubble(c, cx + TAIL, y, bw, t_h, side="l", name=f"Objection {i + 1} Bubble")
            said = _cell(c, cx + TAIL + px, y + (t_h - p["cells"][i][2]) / 2, bw - 2 * px, p["cells"][i][2] + 0.05,
                         o["they"], name=f"Objection {i + 1}", size=pt, min_size=10.5, color=c.s["text_secondary"],
                         container=theirs.id)
            ox = cx + cwid - TAIL - w2
            ours = _bubble(c, ox, y + t_h + mid, w2, o_h, side="r", name=f"Reply {i + 1} Bubble", lit=True)
            reply, proof = _reply_parts(c, o, p, ox, y + t_h + mid, w2, o_h, i, ours.id)
            made.append((theirs, said, ours, reply, proof))

    m.stagger(caps, "fade", first="after", gap=80, dur=350)
    for i, (theirs, said, ours, reply, proof) in enumerate(made):
        trig = m.step if (ctx.trigger == "click" and i) else "after"
        m.add(theirs, "zoom_fade", trig, dur=420, scale_from=0.9, level="subtle")
        m.add(said, "fade", "with", delay=140, dur=360, level="subtle")
        m.add(ours, "zoom_fade", "with", delay=420, dur=480, scale_from=0.9, level="subtle")
        m.add(reply, "fade", "with", delay=580, dur=380, level="subtle")
        for j, e in enumerate(proof):
            m.add(e, "fade", "with", delay=720 + j * 60, dur=340)
    source_line(rec, spec.get("source"))
    return rec


LINK = 1.24                         # the gap a pair's link crosses: long enough for light to run it
PCOL = 1.86                         # the proof column at the right end of a reply card


def _pairs_plan(spec: dict):
    objs = _objections(spec)
    n = len(objs)
    if not 2 <= n <= 4 or n != len(spec.get("objections") or []):
        return None
    has = [bool(o["proof"]) for o in objs]
    if any(has) and not all(has):
        return None                                   # a proof column empty on some rows reads as a hole
    proof = all(has)
    w1 = 4.1
    w2 = CW - w1 - LINK
    px, ind = 0.28, 0.5                               # a card's side margin; the number's column in the left card
    tw1 = w1 - 2 * px - ind
    tw2 = w2 - 2 * px - 0.1 - (PCOL + 0.36 if proof else 0.0)
    room = _floor(spec) - TOP - BCAP
    gap = 0.2 if n < 4 else 0.15
    for pt in (19, 18, 17, 16, 15, 14, 13):
        if pt > {2: 19, 3: 17}.get(n, 16):
            continue
        pp = 13 if pt >= 17 else 12 if pt >= 14 else 11
        py = 0.2 if pt >= 16 else 0.16
        cells = []
        for o in objs:
            th = _fit(o["they"], "body", pt, tw1, 3)
            yh = _fit(o["you"], "body_semibold", pt, tw2, 3)
            ph = _fit(o["proof"], "body", pp, PCOL - 0.24, 3) if proof else 0.0
            if None in (th, yh, ph):
                cells = None
                break
            cells.append((th, yh, ph, max(0.78, th + 2 * py, yh + 2 * py, ph + 2 * py)))
        if cells and sum(x[3] for x in cells) + gap * (n - 1) <= room:
            total = sum(x[3] for x in cells) + gap * (n - 1)
            return {"objs": objs, "proof": proof, "pt": pt, "pp": pp, "w1": w1, "w2": w2, "px": px, "py": py, "ind": ind,
                    "tw1": tw1, "tw2": tw2, "gap": gap, "cells": cells, "spare": room - total}
    return None


@form("objections", "cards", original="bubbles", fits=lambda s: _pairs_plan(s) is not None)
def objections_cards(spec: dict, ctx: Ctx):
    """Rows of three parts: what they say on a numbered card at the left, a link with light running to what you
    say on a card with a lit edge, and the proof in its own column at the right end of that card. Calmer than the
    bubbles; for replies of up to three lines, every one with a proof or none."""
    p = _pairs_plan(spec)
    if p is None:
        return hand_back("objections", spec, ctx, "objections 'cards' holds 2-4 pairs of up to three lines each, every "
                         "pair with a proof or none; drawn as bubbles")
    rec = ctx.deck.add("objections", "Title Only")
    rec.meta["variant"] = "cards"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    objs, pt, pp, w1, w2, px, py, ind = (p[k] for k in ("objs", "pt", "pp", "w1", "w2", "px", "py", "ind"))
    n = len(objs)
    add = min(0.34, p["spare"] / n)
    hs = [x[3] + add for x in p["cells"]]
    total = sum(hs) + p["gap"] * (n - 1)
    floor = _floor(spec)
    y0 = TOP + BCAP + max(0.0, (floor - TOP - BCAP - total) / 2 - 0.05)
    lit_c = _lit(c)
    x2 = R - w2
    px_ = x2 + w2 - px - PCOL                         # where the proof column starts
    caps = _captions(c, L + px + ind, x2 + px + 0.1, y0 - BCAP + 0.04, spec)
    if p["proof"]:
        lab = _labels(spec)
        caps.append(c.text(px_, y0 - BCAP + 0.04, PCOL, 0.24, plain(str(lab.get("proof") or "Proof")).upper(),
                           name="Proof Caption", size=11, font_role="body_semibold", color=c.s["text_secondary"],
                           spacing=1.4, fit=False, autofit=False, max_lines=1))
    made, y = [], y0
    for i, (o, (th, yh, ph, _), h) in enumerate(zip(objs, p["cells"], hs)):
        left = c.panel(L, y, w1, h, name=f"Objection {i + 1} Card")
        ring, num = _numbered(c, L + px + 0.16, y + h / 2, 0.32, i + 1, name=f"Objection {i + 1}", color=c.s["text_muted"],
                              ink=c.s["text_secondary"], container=left.id)
        said = _cell(c, L + px + ind, y + (h - th) / 2, p["tw1"], th + 0.05, o["they"], name=f"Objection {i + 1}", size=pt,
                     min_size=10.5, color=c.s["text_secondary"], container=left.id)
        right = c.panel(x2, y, w2, h, name=f"Reply {i + 1} Card")
        edge = c.shape("rect", x2 + 0.014, y + 0.14, 0.05, h - 0.28, name=f"Reply {i + 1} Edge", role="decor", overlap_ok=True,
                       container=right.id, line_raw=NOLINE,
                       fill_raw=fx.linear([(lit_c, 0, 0), (lit_c, 22, 95), (lit_c, 78, 95), (lit_c, 100, 0)], 90),
                       effects_raw=fx.effects(fx.glow(lit_c, 5, 35)) if c.dark else None)
        reply = _cell(c, x2 + px + 0.1, y + (h - yh) / 2, p["tw2"], yh + 0.05, o["you"], name=f"Reply {i + 1}", size=pt,
                      min_size=10.5, font_role="body_semibold", color=c.s["text"], container=right.id)
        proof = []
        if p["proof"]:
            proof = [_rule(c, px_ - 0.18, y + 0.16, h - 0.32, name=f"Reply {i + 1} Proof Rule", vertical=True, alpha=55,
                           container=right.id),
                     _dot(c, px_ + 0.07, y + (h - ph) / 2 + _mid(pp), 0.14, name=f"Reply {i + 1} Proof Mark", color=lit_c,
                          container=right.id),
                     c.text(px_ + 0.24, y + (h - ph) / 2, PCOL - 0.24, ph + 0.05, o["proof"], name=f"Reply {i + 1} Proof",
                            size=pp, min_size=10.5, color=c.s["text_secondary"], max_lines=3, container=right.id)]
        path = living.Path.line((L + w1 + 0.1, y + h / 2), (x2 - 0.1, y + h / 2))
        link = living.link(c, path, name=f"Pair {i + 1} Link", color=lit_c, width=1.5, tail="triangle")
        made.append((left, ring, num, said, right, edge, reply, proof, link, path))
        y += h + p["gap"]

    m.stagger(caps, "fade", first="after", gap=80, dur=350)
    for i, (left, ring, num, said, right, edge, reply, proof, link, path) in enumerate(made):
        trig = m.step if (ctx.trigger == "click" and i) else "after"
        m.add(left, "float_up", trig, dur=460, offset=0.02, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=120, dur=320, scale_from=0.4)
        m.add(num, "fade", "with", delay=160, dur=300)
        m.add(said, "fade", "with", delay=140, dur=360, level="subtle")
        m.add(link, "wipe", "with", direction="left", delay=320, dur=380, level="subtle")
        m.add(right, "float_up", "with", delay=520, dur=480, offset=0.02, level="subtle")
        m.add(edge, "wipe", "with", direction="top", delay=700, dur=420)
        m.add(reply, "fade", "with", delay=680, dur=380, level="subtle")
        for j, e in enumerate(proof):
            m.add(e, "fade", "with", delay=820 + j * 60, dur=340)
    for i, x in enumerate(made):
        living.packets(c, m, x[9], name=f"Pair {i + 1} Light", color=lit_c, size=0.1, speed=0.8, rest=1700,
                       delay=1100 + i * 500, t0=0.46)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== landscape: map
def _axis(a) -> dict:
    d = a if isinstance(a, dict) else {}
    return {k: plain(str(d.get(k) or "")).strip() for k in ("low", "high", "label")}


def _players(spec: dict) -> list[dict]:
    out = []
    for q in spec.get("players") or []:
        if not isinstance(q, dict) or not str(q.get("name") or "").strip():
            continue
        try:
            x, y = float(q.get("x", 50)), float(q.get("y", 50))
        except (TypeError, ValueError):
            x = y = 50.0
        out.append({"name": plain(str(q["name"])).strip(), "x": min(100.0, max(0.0, x)), "y": min(100.0, max(0.0, y)),
                    "us": bool(q.get("us")) and not any(o["us"] for o in out), "note": str(q.get("note") or "").strip()})
    return out


def _hit(a, b) -> float:
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


_SPOTS = ("e", "w", "n", "s", "ne", "se", "nw", "sw", "eu", "ed", "wu", "wd")


def _spot(cx: float, cy: float, r: float, w: float, h: float, where: str) -> tuple[float, float, str]:
    """Where a label of w x h sits about a Ring of radius r: its top-left corner and how its words are ranged.
    `eu`/`ed` (and `wu`/`wd`) sit beside the Ring with the name's first line level with it, rising or falling."""
    g, k = 0.1, 0.72 * r
    if where == "e":
        return cx + r + g, cy - h / 2, "l"
    if where == "w":
        return cx - r - g - w, cy - h / 2, "r"
    if where in ("eu", "wu", "ed", "wd"):
        x = cx + r + g if where[0] == "e" else cx - r - g - w
        y = cy - h + 0.12 if where[1] == "u" else cy - 0.12
        return x, y, "l" if where[0] == "e" else "r"
    if where == "n":
        return cx - w / 2, cy - r - 0.06 - h, "ctr"
    if where == "s":
        return cx - w / 2, cy + r + 0.06, "ctr"
    x = cx + k + 0.06 if "e" in where else cx - k - 0.06 - w
    y = cy - k - 0.03 - h if "n" in where else cy + k + 0.03
    return x, y, "l" if "e" in where else "r"


def _place(nodes: list[dict], plot: tuple[float, float, float, float]) -> tuple[list, float, float]:
    """A place for every label where it crosses no Ring, no other label and no edge of the plot. Each order of
    visiting the players is tried greedily, taking for each the clear spot it prefers; the first order that leaves
    nothing overlapping wins, else the one that overlaps least. Returns the places, their cost (how far from each
    label's preferred spot) and what still overlaps (0 when every label is clear)."""
    import random
    x0, y0, x1, y1 = plot
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    rings = [(n_["cx"] - n_["rl"] - 0.04, n_["cy"] - n_["rl"] - 0.04, n_["cx"] + n_["rl"] + 0.04, n_["cy"] + n_["rl"] + 0.04)
             for n_ in nodes]                                  # ours is measured to the edge of its halo
    idx = list(range(len(nodes)))
    us = [i for i in idx if nodes[i]["us"]]
    crowd = sorted(idx, key=lambda i: sum(math.dist((nodes[i]["cx"], nodes[i]["cy"]), (nodes[j]["cx"], nodes[j]["cy"]))
                                          for j in idx))
    orders = [crowd, sorted(idx, key=lambda i: nodes[i]["cx"]), sorted(idx, key=lambda i: -nodes[i]["cx"]),
              sorted(idx, key=lambda i: nodes[i]["cy"]), sorted(idx, key=lambda i: -nodes[i]["cy"]), crowd[::-1]]
    rng = random.Random(len(nodes))                          # a fixed seed: the same content always lands the same
    for _ in range(40):
        o = idx[:]
        rng.shuffle(o)
        orders.append(o)
    best = None
    for order in orders:
        order = us + [i for i in order if i not in us]          # ours takes its place first
        placed: dict = {}
        cost = bad = 0.0
        for i in order:
            n_ = nodes[i]
            pick = None
            for rank, where in enumerate(_SPOTS):
                x, y, align = _spot(n_["cx"], n_["cy"], n_["rl"], n_["w"], n_["h"], where)
                box = (x, y, x + n_["w"], y + n_["h"])
                out = max(0.0, x0 + 0.06 - box[0]) + max(0.0, box[2] - (x1 - 0.06)) + max(0.0, y0 + 0.05 - box[1]) + \
                    max(0.0, box[3] - (y1 - 0.05))
                over = sum(_hit(box, rg) for j, rg in enumerate(rings) if j != i) + \
                    sum(_hit(box, (q[0] - 0.06, q[1] - 0.04, q[2] + 0.06, q[3] + 0.04)) for q, _ in placed.values())
                # a label stays inside one quadrant: one that straddles a divider costs more than any spot further
                # down the list (2.0 review: a note sat on the divider)
                cut = 6.0 * ((box[0] < mx + 0.05 and box[2] > mx - 0.05) + (box[1] < my + 0.05 and box[3] > my - 0.05))
                score = 1000 * (out + over) + rank * 0.5 + cut
                if pick is None or score < pick[0]:
                    pick = (score, box, align, out + over)
            placed[i] = (pick[1], pick[2])
            cost += pick[0]
            bad += pick[3]
        if best is None or (bad, cost) < (best[2], best[0]):
            best = (cost, placed, bad)
        if bad == 0 and cost < 8:
            break
    return [best[1][i] for i in idx], best[0], best[2]


def _map_nodes(ps: list[dict], plot, name_pt: float, note_pt: float) -> list[dict]:
    x0, y0, x1, y1 = plot
    mx, my = 0.36, 0.34
    nodes = []
    for q in ps:
        r = 0.2 if q["us"] else 0.15
        nw = min(2.3, _one_line(q["name"], "body_bold" if q["us"] else "body_semibold", name_pt) + 0.12)
        nh = _h(q["name"], "body_semibold", name_pt, nw, 1.0)
        tw = _one_line(q["note"], "body", note_pt) + 0.12 if q["note"] else 0.0
        if tw > 2.3:                                      # two even lines, never a word left alone on the second
            tw = next((w / 100 for w in range(int(tw * 50) + 10, 231, 4) if _fit(q["note"], "body", note_pt, w / 100, 2, 1.05)),
                      2.3)
        th = _h(q["note"], "body", note_pt, tw, 1.05) + 0.02 if q["note"] else 0.0
        nodes.append({**q, "r": r, "rl": r + 0.17 if q["us"] else r, "cx": x0 + mx + q["x"] / 100 * (x1 - x0 - 2 * mx), "cy": y1 - my - q["y"] / 100 * (y1 - y0 - 2 * my),
                      "w": max(nw, tw), "nh": nh, "th": th, "h": nh + th})
    for _ in range(120):                                  # two players on one point are set a Ring's width apart
        moved = False
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                need = a["r"] + b["r"] + 2 * min(a["r"], b["r"])    # the air between them as wide as a Ring (2.0 review)
                dx, dy = b["cx"] - a["cx"], b["cy"] - a["cy"]
                dist = math.hypot(dx, dy)
                if dist < need:
                    ux, uy = (dx / dist, dy / dist) if dist > 1e-4 else (1.0, 0.0)
                    push = (need - dist) / 2 + 0.002
                    a["cx"], a["cy"], b["cx"], b["cy"] = a["cx"] - ux * push, a["cy"] - uy * push, b["cx"] + ux * push, b["cy"] + uy * push
                    moved = True
        for n_ in nodes:
            n_["cx"] = min(x1 - n_["r"] - 0.08, max(x0 + n_["r"] + 0.08, n_["cx"]))
            n_["cy"] = min(y1 - n_["r"] - 0.08, max(y0 + n_["r"] + 0.08, n_["cy"]))
        if not moved:
            break
    return nodes


KEYW = 2.6                          # the key beside a plot too crowded for names beside its Rings


def _map_place(ps: list[dict], plot):
    """Names (and notes) beside the Rings, as large as they place without crossing anything; then names alone.
    Returns (nodes, spots, name_pt, note_pt, notes kept) or None when even bare names cannot clear each other."""
    sizes = ((14, 11), (13, 10.5), (12, 10.5)) if len(ps) <= 5 else ((13, 10.5), (12, 10.5))
    bare = [{**q, "note": ""} for q in ps]
    for name_pt, note_pt, qs in [(a, b, ps) for a, b in sizes] + [(13, 10.5, bare), (12, 10.5, bare), (11, 10.5, bare)]:
        nodes = _map_nodes(qs, plot, name_pt, note_pt)
        spots, _, bad = _place(nodes, plot)
        if bad == 0:
            return nodes, spots, name_pt, note_pt, qs is ps
    return None


def _map_key(ps: list[dict], w: float, room: float) -> dict:
    """The key for a crowded plot: each player's number, name and note in a column; notes left off when the
    column cannot hold them."""
    tw = w - 0.42
    for pt, npt, notes in ((12, 10.5, True), (12, 10.5, False), (11, 10.5, False), (10.5, 10.5, False)):
        rows = []
        for q in ps:
            nh = _h(q["name"], "body_semibold", pt, tw, 1.0)
            oh = (_fit(q["note"], "body", npt, tw, 2, 1.05) if (notes and q["note"]) else 0.0)
            if oh is None:
                rows = None
                break
            rows.append((nh, oh, max(0.3, nh + oh) + 0.1))
        if rows and sum(r[2] for r in rows) <= room:
            break
    return {"pt": pt, "npt": npt, "notes": notes, "rows": rows, "tw": tw}


def _map_frame(ax: dict, ay: dict, x0: float, x1: float) -> dict:
    """The plot's gutters on its plate, from the measured words: the y axis's ends (two lines each at most) and its
    name set the left gutter's width; the x axis's ends stand at either end of a row under the plot, its name
    between them when it clears both, else on a row of its own."""
    ys = [t for t in (ay["high"], ay["low"]) if t]
    gw, ypt = 2.2, 11.0
    for pt in (13, 12, 11):
        w = next((w / 100 for w in range(100, 225, 5) if all(_fit(t, "body_semibold", pt, w / 100, 2, 1.05) for t in ys)),
                 None)
        if w is not None:
            gw, ypt = w, pt
            break
    if ay["label"]:
        gw = max(gw, min(2.2, _one_line(max(ay["label"].upper().split(), key=len), "body_semibold", 10.5, 1.2) + 0.1))
    gut = gw + 0.24 + 0.3
    width = x1 - (x0 + gut)
    xpt = next((pt for pt in (13, 12, 11) if _one_line(ax["low"], "body", pt) + _one_line(ax["high"], "body_semibold", pt)
                + 0.5 <= width), 11)
    lw, hw = _one_line(ax["low"], "body", xpt) + 0.08, _one_line(ax["high"], "body_semibold", xpt) + 0.08
    nw = _one_line(ax["label"].upper(), "body_semibold", 10.5, 1.2) + 0.08 if ax["label"] else 0.0
    mid = x0 + gut + width / 2
    inline = not ax["label"] or (mid - nw / 2 >= x0 + gut + lw + 0.3 and mid + nw / 2 <= x1 - hw - 0.3)
    return {"gw": gw, "ypt": ypt, "gut": gut, "xpt": xpt, "lw": lw, "hw": hw, "nw": nw, "inline": inline,
            "foot": 0.56 if inline else 0.82}


@kind("landscape", group="data",
      purpose="Place the players in a market on two axes, and show where we stand among them.",
      use_when="A positioning or market map: two dimensions that matter to the buyer, three to eight players, ours "
               "among them. Each axis names its two ends.",
      required=["headline", "x_axis", "y_axis", "players"], optional=["labels", "kicker", "source"],
      limits={"players": [3, 8], "x": [0, 100], "y": [0, 100], "axis_end_words": 4, "name_words": 3, "note_words": 6},
      motion="The plate and its quadrants settle, the axes draw, then the players land left to right; ours lands last "
             "and its halo keeps breathing.",
      original="map", signature={"x_axis", "y_axis", "players"}, aliases=("positioning_map", "market_map"))
def landscape(spec: dict, ctx: Ctx):
    """A positioning plot on one plate in the look's material: both axes labelled at their ends, four lightly
    shaded quadrants with the strongest corner brightest, and each player a Ring with its name beside it where it
    crosses nothing. Ours is lit, larger, and haloed. Players too close for their notes keep their names alone;
    players too close even for names are numbered, with a key beside the plot."""
    ax, ay = _axis(spec.get("x_axis")), _axis(spec.get("y_axis"))
    ps = clamp_items(_players(spec), 3, 8, ctx, "landscape.players")
    rec = ctx.deck.add("landscape", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    floor = _floor(spec)
    y0, H = TOP - 0.05, floor - TOP + 0.05
    fr = _map_frame(ax, ay, L, R - 0.22)
    plot = (L + fr["gut"], y0 + 0.22, R - 0.22, y0 + H - fr["foot"])
    placed, key = _map_place(ps, plot), None
    if placed is None:                                # too crowded for any name beside its Ring: number them, add a key
        x1 = R - 0.22 - KEYW - 0.3
        fr = _map_frame(ax, ay, L, x1)
        plot = (L + fr["gut"], y0 + 0.22, x1, y0 + H - fr["foot"])
        nodes = _map_nodes([{**q, "note": ""} for q in ps], plot, 12, 10.5)
        key = _map_key(ps, KEYW, plot[3] - plot[1])
        ctx.warnings.append(f"slide {ctx.slide_no}: landscape players stand too close for names beside them; they are "
                            "numbered, with a key beside the plot")
    else:
        nodes, spots, name_pt, note_pt, kept = placed
        if not kept and any(q["note"] for q in ps):
            ctx.warnings.append(f"slide {ctx.slide_no}: landscape players stand too close for their notes to sit beside "
                                "them without crossing; the notes were left off the map")
    plate = c.panel(L, y0, CW, H, name="Plot")
    on = {"container": plate.id}
    px0, py0, px1, py1 = plot
    lit_c, brand = _lit(c), c.s["brand"]
    # ---- four quadrants, parted by a cut in the plate: the corner where both axes run high is the brightest
    cut = 0.035
    qw, qh = (px1 - px0 - cut) / 2, (py1 - py0 - cut) / 2
    k = 1.0 if c.dark else 0.5
    quads = []
    for row in range(2):
        for col in range(2):
            a = (34 if (row, col) == (0, 1) else 9 if (row, col) == (1, 0) else 18) * k
            quads.append(c.shape("rect", px0 + col * (qw + cut), py0 + row * (qh + cut), qw, qh, name=f"Quadrant {row * 2 + col + 1}",
                                 role="decor", overlap_ok=True, container=plate.id, line_raw=NOLINE,
                                 fill_raw=fx.linear([(brand, 0, a), (brand, 100, a * 0.45)], 315 if col else 225)))
    # ---- the axes, each named at both ends
    axes = [living.link(c, living.Path.line((px0 - 0.14, py1), (px0 - 0.14, py0 + 0.04)), name="Y Axis", color=c.s["text_muted"],
                        width=1.0, lit=False, tail="triangle"),
            living.link(c, living.Path.line((px0, py1 + 0.14), (px1 - 0.04, py1 + 0.14)), name="X Axis", color=c.s["text_muted"],
                        width=1.0, lit=False, tail="triangle")]
    gx, gw, ypt, xpt = L + 0.24, fr["gw"], fr["ypt"], fr["xpt"]
    yh = 2 * textfit.line_height_pt("body_semibold", ypt, 1.05) / 72 + 0.04
    xh = textfit.first_line_pt(xpt, 1.15) / 72 + 0.06
    ends = [c.text(gx, py0, gw, yh, ay["high"], name="Y High", size=ypt, min_size=ypt, font_role="body_semibold", align="r",
                   max_lines=2, line_spacing=1.05, **on) if ay["high"] else None,
            c.text(gx, py1 - yh, gw, yh, ay["low"], name="Y Low", size=ypt, min_size=ypt, color=c.s["text_secondary"],
                   align="r", anchor="b", max_lines=2, line_spacing=1.05, **on) if ay["low"] else None,
            c.text(px0, py1 + 0.24, fr["lw"], xh, ax["low"], name="X Low", size=xpt, min_size=xpt, color=c.s["text_secondary"],
                   max_lines=1, balance=False, **on) if ax["low"] else None,
            c.text(px1 - fr["hw"], py1 + 0.24, fr["hw"], xh, ax["high"], name="X High", size=xpt, min_size=xpt,
                   font_role="body_semibold", align="r", max_lines=1, balance=False, **on) if ax["high"] else None]
    ny = py1 + 0.24 + (xh - 0.2) / 2 if fr["inline"] else py1 + 0.24 + xh + 0.08
    room_y = (py1 - py0) - 2 * yh - 0.2
    names = [c.text(gx, (py0 + py1) / 2 - min(0.6, room_y) / 2, gw, min(0.6, room_y), ay["label"].upper(), name="Y Label",
                    size=10.5, min_size=10.5, font_role="body_semibold", color=c.accent_text, spacing=1.2, align="r",
                    anchor="ctr", max_lines=3, line_spacing=1.1, **on) if ay["label"] else None,
             c.text((px0 + px1) / 2 - fr["nw"] / 2, ny, fr["nw"], 0.2, ax["label"].upper(), name="X Label", size=10.5,
                    min_size=10.5, font_role="body_semibold", color=c.accent_text, spacing=1.2, align="ctr", max_lines=1,
                    balance=False, **on) if ax["label"] else None]
    # ---- the players: a Ring each, its name where it crosses nothing
    made = []
    for i, n_ in enumerate(nodes):
        us = n_["us"]
        ring = c.ring(n_["cx"], n_["cy"], 2 * n_["r"], name=f"Player {i + 1}", color=lit_c if us else c.s["text_secondary"],
                      thickness=0.2194 if us else 0.18, role="diagram",
                      effects_raw=fx.effects(fx.glow(lit_c, 7, 40)) if (us and c.dark) else None)[0]
        ring.container = plate.id
        ring.meta["descr"] = f"{n_['name']}: {n_['x']:.0f}, {n_['y']:.0f}"
        if key:                                       # the number sits in the square inside its Ring
            k = 0.7 * n_["r"]
            made.append((n_, ring, c.text(n_["cx"] - k, n_["cy"] - k, 2 * k, 2 * k, str(i + 1), name=f"Player {i + 1} Number",
                                          size=10.5, font_role="body_bold", align="ctr", anchor="ctr",
                                          color=c.accent_text if us else c.s["text"], fit=False, autofit=False,
                                          balance=False, container=ring.id), None))
            continue
        box, align = spots[i]
        label = _cell(c, box[0], box[1], n_["w"], n_["nh"] + 0.02, n_["name"], name=f"Player {i + 1} Name", size=name_pt,
                      min_size=name_pt, font_role="body_bold" if us else "body_semibold", color=c.accent_text if us else c.s["text"],
                      align=align, line_spacing=1.0, fit=False, autofit=False, balance=False, **on)
        note = _cell(c, box[0], box[1] + n_["nh"], n_["w"], n_["th"], n_["note"], name=f"Player {i + 1} Note", size=note_pt,
                     min_size=note_pt, color=c.s["text_secondary"], align=align, line_spacing=1.05, fit=False, autofit=False,
                     balance=False, **on) if n_["note"] else None
        made.append((n_, ring, label, note))
    keyed = []
    if key:
        kx = R - 0.22 - KEYW
        ky = py0 + max(0.0, (py1 - py0 - sum(r[2] for r in key["rows"])) / 2)
        for i, (q, (nh, oh, rh)) in enumerate(zip(ps, key["rows"])):
            us = q["us"]
            mark, num = _numbered(c, kx + 0.14, ky + _mid(key["pt"], 1.0), 0.26, i + 1, name=f"Key {i + 1}",
                                  color=_lit(c) if us else c.s["text_muted"], ink=c.accent_text if us else c.s["text"],
                                  container=plate.id)
            nm = c.text(kx + 0.42, ky, key["tw"], nh + 0.02, q["name"], name=f"Key {i + 1} Name", size=key["pt"],
                        min_size=key["pt"], font_role="body_bold" if us else "body_semibold",
                        color=c.accent_text if us else c.s["text"], line_spacing=1.0, fit=False, autofit=False, **on)
            nt = c.text(kx + 0.42, ky + nh, key["tw"], oh + 0.02, q["note"], name=f"Key {i + 1} Note", size=key["npt"],
                        min_size=key["npt"], color=c.s["text_secondary"], line_spacing=1.05, max_lines=2, fit=False,
                        autofit=False, **on) if (key["notes"] and q["note"]) else None
            keyed.append([e for e in (mark, num, nm, nt) if e is not None])
            ky += rh

    m.add(plate, "fade", "after", dur=450, level="subtle")
    for j, q in enumerate(quads):
        m.add(q, "fade", "with", delay=120 + j * 70, dur=420)
    m.add(axes[0], "wipe", "after", direction="bottom", dur=450)
    m.add(axes[1], "wipe", "with", direction="left", delay=80, dur=520)
    m.stagger([e for e in ends + names if e is not None], "fade", first="with", gap=50, dur=340, level="subtle")
    order = sorted(range(len(made)), key=lambda i: (made[i][0]["us"], made[i][0]["cx"]))
    for n_i, i in enumerate(order):
        n_, ring, label, note = made[i]
        trig = m.step if (n_["us"] and ctx.trigger == "click") else ("after" if n_i == 0 or n_["us"] else "with")
        dl = n_i * 120 if trig == "with" else 0
        m.add(ring, "zoom_fade", trig, delay=dl, dur=520 if n_["us"] else 400, scale_from=0.3, level="subtle")
        m.add(label, "fade", "with", delay=dl + 140, dur=360, level="subtle")
        m.add(note, "fade", "with", delay=dl + 200, dur=340, level="subtle")
        if n_["us"]:
            living.halo(c, m, ring, color=lit_c, pad=0.08, delay=dl + 300)
    for j, row in enumerate(keyed):
        for e in row:
            m.add(e, "fade", "after" if (j == 0 and e is row[0]) else "with", delay=0 if e is row[0] and j == 0 else j * 90,
                  dur=320, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SRC = "Sample content for the form check"
_CARD_MIN = {"headline": "Against a firewall refresh, lead with *the calendar*",
             "against": "A firewall refresh",
             "win": ["No hardware to ship or stage", "One policy for every site"],
             "watch": ["The boxes are already paid for"],
             "ask": ["How long does a new site take today?"]}
_CARD = {"headline": "Where we beat the incumbent *after day one*", "kicker": "Competitive brief",
         "against": "The incumbent SD-WAN vendor",
         "win": ["A new site is live in a day, with the security already on it",
                 "Remote users get the same policy as the offices",
                 "Upgrades happen in the cloud, during the working week"],
         "watch": ["Their appliances are already on the floor", "The network team knows their console"],
         "ask": ["Who patches the firewalls, and how often?", "What does a remote user connect to?",
                 "How many consoles show one incident?"],
         "proof": "Nine pilot sites went live in three weeks, with no change freeze."}
_CARD_MAX = {"headline": "Vendor A sells a refresh, and we sell *the last one* they plan",
             "kicker": "Deal review", "against": "Vendor A's bundled firewall and SD-WAN renewal",
             "win": ["Every site and remote user sits behind one policy and one log",
                     "A new branch goes live the day its circuit arrives",
                     "Threat prevention runs in the PoP, with no box to upgrade",
                     "The renewal turns into one subscription on one date"],
             "watch": ["Two years are left on the hardware lease",
                       "Their engineers hold certifications on the current platform",
                       "A bundle discount lands in the last week of the quarter",
                       "The security team has never run a cloud service"],
             "ask": ["How many change windows did the last firmware upgrade take?",
                     "Which sites would wait if you opened ten next month?",
                     "Where is a home worker's traffic inspected today?",
                     "Who owns an incident that crosses network and security?"],
             "proof": "The pilot moved nine branches in three weeks and retired four consoles.",
             "source": _SRC}
_DUEL_MIN = {"headline": "The refresh buys time, and the platform *buys it back*",
             "against": "A like-for-like refresh",
             "win": ["Nothing to rack at the branch", "One rule base for sites and users"],
             "watch": ["The quote in hand is cheaper this year"],
             "ask": ["What does year three of that quote cost?"]}
_DUEL = {"headline": "Meet their strongest three points with *ours*", "kicker": "Competitive brief",
         "against": "The incumbent firewall vendor",
         "win": ["One service for branch, user and cloud",
                 "Sites move one at a time",
                 "Every flow inspected at the nearest PoP"],
         "watch": ["Your team already knows our console",
                   "The cloud puts your traffic out of reach",
                   "The renewal comes with free hardware"],
         "ask": ["How long did the last branch take to open?", "Who gets paged when the VPN fills up?",
                 "Which console shows a phished user?"],
         "proof": "Nine of nine pilot sites cut over on the planned night."}
_DUEL_MAX = {"headline": "What Vendor A will say in the room, and the answers that *hold up*",
             "kicker": "Deal review", "against": "Vendor A's renewal bundle",
             "win": ["One policy for every user, at a desk or at home",
                     "A branch is live the day its circuit lands",
                     "Updates arrive without a maintenance window",
                     "One bill and one end date for the estate"],
             "watch": ["Your engineers already hold our certifications",
                       "The cloud will slow the factories down",
                       "We will match any price signed this quarter",
                       "Nobody else supports the boxes you own"],
             "ask": ["How long did the last upgrade take?", "What happens when the VPN is full?",
                     "Who owns an incident across teams?", "How many renewal dates are there?"],
             "proof": "The pilot retired four consoles in three weeks.",
             "source": _SRC}
_CAPS = [{"label": "Private access without a VPN", "scores": [1, 3, 2, 4]},
         {"label": "Threat prevention on every flow", "scores": [2, 3, 3, 4]},
         {"label": "One policy for sites and users", "scores": [0, 2, 1, 4]},
         {"label": "Firewall inside the data centre", "scores": [3, 4, 2, 2]},
         {"label": "A new site live in a day", "scores": [0, 1, 3, 4]}]
_HARVEY = {"headline": "How far each option *covers* the five things the customer asked for",
           "vendors": ["Today", "Vendor A", "Vendor B", "Cato"], "highlight": 4, "capabilities": _CAPS}
_HARVEY_MIN = {"headline": "Two ways to cover *three needs*", "vendors": ["A firewall refresh", "One cloud service"],
               "capabilities": [{"label": "Remote users", "scores": [1, 4]}, {"label": "New sites", "scores": [2, 4]},
                                {"label": "Data centre firewall", "scores": [4, 2]}]}
_HARVEY_MAX = {"headline": "Scored against the requirements list, the single service *leads on six* of eight lines",
               "kicker": "Coverage, option by option",
               "vendors": ["Today", "The incumbent", "Vendor A", "Vendor B", "Cato"], "highlight": 5,
               "capabilities": _CAPS + [{"label": "Inline data protection for SaaS", "scores": [0, 2, 3, 3]},
                                        {"label": "A single management console", "scores": [0, 1, 2, 4]},
                                        {"label": "Hardware the customer already owns", "scores": [4, 4, 1, 1]}],
               "source": _SRC}
_HARVEY_MAX["capabilities"] = [{"label": cp["label"], "scores": ([cp["scores"][0], max(0, cp["scores"][1] - 1)] + cp["scores"][1:])
                                if len(cp["scores"]) == 4 else cp["scores"]} for cp in _HARVEY_MAX["capabilities"]]
_SHORT = [{"label": "Private access, no VPN", "scores": [3, 2, 4]},
          {"label": "Inline threat prevention", "scores": [3, 3, 4]},
          {"label": "One policy for all", "scores": [2, 1, 4]},
          {"label": "Data centre firewall", "scores": [4, 2, 2]},
          {"label": "A new site in a day", "scores": [1, 3, 4]}]
_HCOLS = {"headline": "Three options, read *one column at a time*",
          "vendors": ["Vendor A", "Vendor B", "Cato"], "highlight": 3, "capabilities": _SHORT}
_HCOLS_MAX = {"headline": "Each option on its own card, so *the gaps* are plain to see",
              "kicker": "Coverage, option by option", "vendors": ["Today", "Vendor A", "Vendor B", "Cato"], "highlight": 4,
              "capabilities": [{"label": cp["label"], "scores": [max(0, cp["scores"][0] - 2)] + cp["scores"]} for cp in _SHORT],
              "source": _SRC}
_TALK_MIN = {"headline": "Two objections you will hear in *the first meeting*",
             "objections": [{"they": "We already own the firewalls.",
                             "you": "Keep them where they earn their place. The branches are the part that renews every year."},
                            {"they": "Our team knows the current console.",
                             "you": "They keep that knowledge and lose the upgrade weekends."}]}
_TALK = {"headline": "What the room will say, and *what to say back*", "kicker": "Objection handling",
         "objections": [{"they": "A cloud service adds latency.",
                         "you": "Traffic joins the backbone at the nearest PoP, a few milliseconds from the user.",
                         "proof": "Pilot latency report, week three"},
                        {"they": "We signed a three-year hardware deal.",
                         "you": "Run the service beside it. Each site moves when its contract line ends.",
                         "proof": "Co-existence design in the rollout plan"},
                        {"they": "Security belongs with the security vendor.",
                         "you": "The same engines inspect every flow, and one team writes the policy.",
                         "proof": "Single-pass architecture brief"}]}
_TALK_MAX = {"headline": "Four things Vendor A's champion will raise, each with *an answer you can prove*",
             "kicker": "Objection handling",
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
                             "proof": "Backbone latency by region"}],
             "source": _SRC}
_X = {"low": "A box at each site", "high": "One cloud service"}
_Y = {"low": "Network only", "high": "Network and security"}
_MAP_MIN = {"headline": "Only one option is *both* a service and a full security stack", "x_axis": _X, "y_axis": _Y,
            "players": [{"name": "Cato", "x": 86, "y": 84, "us": True}, {"name": "The incumbent", "x": 20, "y": 70},
                        {"name": "Vendor A", "x": 72, "y": 26}]}
_MAP = {"headline": "The market splits on *how it is delivered*, and we sit where the two meet",
        "kicker": "Positioning",
        "x_axis": {**_X, "label": "How it is delivered"}, "y_axis": {**_Y, "label": "What it covers"},
        "players": [{"name": "Cato", "x": 88, "y": 86, "us": True, "note": "One service, one policy"},
                    {"name": "The incumbent", "x": 16, "y": 78, "note": "Strong firewall, box by box"},
                    {"name": "Vendor A", "x": 38, "y": 58, "note": "Appliances with a cloud console"},
                    {"name": "Vendor B", "x": 78, "y": 30, "note": "Cloud network, security bolted on"},
                    {"name": "Carrier MPLS", "x": 30, "y": 12, "note": "A managed circuit"}]}
_MAP_MAX = {"headline": "The customer's shortlist, placed by *what they would actually run* day to day",
            "kicker": "Positioning",
            "x_axis": {"low": "Hardware at every site", "high": "Delivered as one service", "label": "How it is delivered"},
            "y_axis": {"low": "Connectivity only", "high": "Network and security together", "label": "What it covers"},
            "players": [{"name": "Cato", "x": 90, "y": 90, "us": True, "note": "One service, one policy"},
                        {"name": "The incumbent", "x": 12, "y": 82, "note": "Strong firewall, box by box"},
                        {"name": "Vendor A", "x": 34, "y": 66, "note": "Appliances with a cloud console"},
                        {"name": "Vendor B", "x": 80, "y": 34, "note": "Cloud network, security bolted on"},
                        {"name": "Vendor C", "x": 62, "y": 62, "note": "Two products, one contract"},
                        {"name": "Vendor D", "x": 66, "y": 54, "note": "Security service, no backbone"},
                        {"name": "Carrier MPLS", "x": 22, "y": 10, "note": "A managed circuit"},
                        {"name": "Regional integrator", "x": 44, "y": 30, "note": "Someone else's boxes, managed"}],
            "source": _SRC}
SAMPLES = {
    ("battlecard", "zones"): [_CARD_MIN, _CARD, _CARD_MAX],
    ("battlecard", "duel"): [_DUEL_MIN, _DUEL, _DUEL_MAX],
    ("harvey", "grid"): [_HARVEY_MIN, _HARVEY, _HARVEY_MAX],
    ("harvey", "columns"): [{**_HARVEY_MIN, "headline": "A refresh and a service, *card by card*", "legend": False},
                            _HCOLS, _HCOLS_MAX],
    ("objections", "bubbles"): [_TALK_MIN, _TALK, _TALK_MAX],
    ("objections", "cards"): [{**_TALK_MIN, "headline": "The first meeting brings *two* objections"},
                              {**_TALK, "headline": "Each objection has an answer *and a proof*"},
                              {**_TALK_MAX, "headline": "Vendor A's champion will raise four things, and each has *a proof* behind the answer"}],
    ("landscape", "map"): [_MAP_MIN, _MAP, _MAP_MAX],
}
