"""Draft plug-in kinds about people (2.0): who decides and where they stand, what a customer goes through, what people
said in their own words, and whom to call.

stakeholders      map      a two-axis field: influence rising, support running left to right; each person a marked
                           Ring with their name, quadrant captions in the corners, the stance told by the mark's shape
                  rings    the decision on a lit panel at the foot, people on concentric arcs around it, the most
                           influential closest; sceptics to the left, champions to the right
customer_journey  curve    stages across the slide, a mood line rising and falling through a dot at each stage, what
                           the person does above it and what we fix hanging under the low points
                  stages   a card per stage with a small mood meter, the fixes on a lit strip along the foot
voices            wall     a masonry wall of quote cards of differing heights, one lit
                  strip    a row of speech cards whose tails point down to the speakers' names along a lit line
contacts          cards    a card per person with a Ring monogram of their initials, what to ask them, how to reach them
                  list     a directory: name and role at the left, what to ask them in the middle, details at the right

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether a
plan exists and the layout draws it. A kind's own layout holds anything inside the kind's limits; its second layout
hands back what it cannot hold. Words a layout writes itself (Champion, Win them over, Ask about...) are English by
default and can be replaced through `labels`. Stance is told by shape and word as well as colour: a filled disc, a
half Ring, an open Ring, a broken Ring. Names, roles, quotes and contact details are marked tabular, as the cells of a
table are: the density check counts the prose around them.
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words and marks on a lit panel
TOP = 2.3                           # content starts here under a headline of up to two lines
CX = (L + R) / 2

WORDS = {"sceptic": "Sceptic", "neutral": "Neutral", "supporter": "Supporter", "champion": "Champion",
         "top_left": "Win them over", "top_right": "Lean on them", "bottom_left": "Keep informed",
         "bottom_right": "Keep them close", "influence": "Influence", "support": "Support", "high": "High",
         "medium": "Medium", "low": "Low", "decision": "The decision",
         "closer": "Closer to the decision, more influence",
         "fix": "What we fix",
         "m-2": "Frustrated", "m-1": "Uneasy", "m0": "Neutral", "m1": "Content", "m2": "Delighted",
         "for": "Ask about", "email": "Email", "phone": "Phone", "name": "Who", "contact": "How to reach them"}


# ------------------------------------------------------------------ measuring and small parts
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _fit(text, role: str, pt: float, w: float, lines: int, ls: float = 1.15) -> float | None:
    """The height of a text set at `pt` in a box `w` wide, or None when it runs past `lines` lines or breaks a word."""
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return None if len(m.lines) > lines or m.broken_word else m.height_pt / 72


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _mid(pt: float, ls: float = 1.15) -> float:
    """How far under the top of a text box the middle of its first line's letters sits (where a marker goes)."""
    return 0.56 * textfit.first_line_pt(pt, ls) / 72


def _line(pt: float, ls: float = 1.15) -> float:
    return textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _floor(spec: dict) -> float:
    return 6.3 if spec.get("source") else 6.38


def _str(v) -> str:
    return str(v).strip() if isinstance(v, (str, int, float)) and str(v).strip() else ""


def _labels(spec: dict) -> dict:
    return spec["labels"] if isinstance(spec.get("labels"), dict) else {}


def _word(spec: dict, key: str) -> str:
    return plain(str(_labels(spec).get(key) or WORDS[key]))


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _deep(c, *fills, shade: bool = False) -> str:
    """The accent for small words: on a light page where it does not reach 4.6:1 against what it sits on, or where it
    sits in a panel's shadow (which greys a white page to about C8D2D2), the Brand Hub's darker green 005543."""
    from ...core import contrast
    col = c.accent_text
    if c.dark:
        return col
    if shade:
        return "005543"
    return col if all(contrast(col, f) >= 4.6 for f in ([f for f in fills if f] or [c.bg_hex])) else "005543"


def _cell(c, *a, **kw):
    """A name, a role, a quote or a detail set as text: marked tabular, as the table forms mark their cells."""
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


def _hit(a, b) -> float:
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def _initials(name: str) -> str:
    parts = [p for p in plain(name).replace("-", " ").split() if p[:1].isalpha()]
    return "".join(p[0] for p in parts[:2]).upper() or plain(name)[:1].upper()


def _pill(c, x: float, y: float, text: str, *, name: str) -> tuple:
    """A small tag: a brand pill with its word in the ink that reads on it."""
    lw = _one_line(text.upper(), "body_bold", 10.5, 1.2) + 0.4
    pill = c.shape("roundRect", x, y, lw, 0.3, name=f"{name} Pill", role="panel", adj={"adj": 50000}, fill=c.s["brand"])
    lab = c.text(x, y, lw, 0.3, text.upper(), name=f"{name} Label", size=10.5, font_role="body_bold", align="ctr",
                 anchor="ctr", color=c.ink(c.s["brand"]), spacing=1.2, fit=False, autofit=False, balance=False,
                 container=pill.id)
    return pill, lab, lw


# ================================================================== stakeholders
STANCES = ("sceptic", "neutral", "supporter", "champion")          # support, left to right
_STANCE = {"skeptic": "sceptic", "sceptical": "sceptic", "skeptical": "sceptic", "blocker": "sceptic",
           "detractor": "sceptic", "opponent": "sceptic", "against": "sceptic", "undecided": "neutral",
           "unknown": "neutral", "supportive": "supporter", "ally": "supporter", "positive": "supporter",
           "sponsor": "champion", "advocate": "champion", "coach": "champion"}
_INFLUENCE = {"high": 3, "medium": 2, "med": 2, "mid": 2, "low": 1}


def _stakeholders(spec: dict) -> list[dict]:
    out = []
    for p in spec.get("stakeholders") or []:
        if not isinstance(p, dict) or not _str(p.get("name")):
            continue
        st = plain(_str(p.get("stance"))).lower()
        st = _STANCE.get(st, st if st in STANCES else "neutral")
        inf = p.get("influence", 2)
        if isinstance(inf, str):
            inf = _INFLUENCE.get(inf.strip().lower(), inf)
        try:
            inf = int(round(float(inf)))
        except (TypeError, ValueError):
            inf = 2
        out.append({"name": _str(p["name"]), "role": _str(p.get("role")), "stance": st, "influence": min(3, max(1, inf))})
    return out


def _mark(c, cx: float, cy: float, d: float, stance: str, *, name: str, container: int | None = None,
          on_lit: bool = False) -> list:
    """A person's stance as a mark: a filled disc (champion), a half-filled Ring (supporter), an open Ring (neutral),
    a broken Ring (sceptic). Shape, not colour alone, tells them apart; the word sits beside it on the axis or key."""
    lit = WHITE if on_lit else _lit(c)
    quiet = WHITE if on_lit else c.s["text_secondary"]
    box = (cx - d / 2, cy - d / 2, d, d)
    word = WORDS[stance]
    if stance == "champion":
        els = [c.shape("ellipse", *box, name=name, role="diagram", fill=lit, overlap_ok=True, descr=word,
                       effects_raw=fx.effects(fx.glow(lit, 5, 38)) if (c.dark and not on_lit) else None)]
    elif stance == "supporter":
        ring = c.shape("donut", *box, name=name, role="diagram", fill=lit, adj={"adj": 11000}, overlap_ok=True, descr=word)
        half = c.shape("pie", cx - d / 2 + 0.045, cy - d / 2 + 0.045, d - 0.09, d - 0.09, name=f"{name} Half", role="diagram",
                       fill=lit, adj={"adj1": 5400000, "adj2": 16200000}, overlap_ok=True, container=ring.id)
        els = [ring, half]
    elif stance == "neutral":
        els = [c.shape("donut", *box, name=name, role="diagram", fill=quiet, adj={"adj": 11000}, overlap_ok=True, descr=word)]
    else:
        ln = f'<a:ln w="{int(max(1.5, d * 5.2) * 12700)}" cap="rnd"><a:solidFill>{fx.tint(quiet)}</a:solidFill>' \
             f'<a:prstDash val="sysDash"/><a:round/></a:ln>'
        w = d - max(1.5, d * 5.2) / 72
        els = [c.shape("ellipse", cx - w / 2, cy - w / 2, w, w, name=name, role="diagram", fill_raw="<a:noFill/>",
                       line_raw=ln, overlap_ok=True, descr=word)]
    for e in els:
        if e.container is None:
            e.container = container
    return els


def _key(c, x: float, y: float, spec: dict, *, pt: float = 12, d: float = 0.24, across: bool = True, gap: float = 0.42,
         container: int | None = None, only=None) -> tuple[list, float, float]:
    """The four marks with their words, in a row (`across`) or a column. Returns the parts, the width and height."""
    out, cx, cy = [], x, y
    w = h = 0.0
    for st in STANCES:
        if only is not None and st not in only:
            continue
        word = _word(spec, st)
        tw = _one_line(word, "body", pt) + 0.06
        lh = max(d, _line(pt))
        out += _mark(c, cx + d / 2, cy + lh / 2, d, st, name=f"Key {word}", container=container)
        out.append(c.text(cx + d + 0.1, cy + lh / 2 - _line(pt) / 2, tw, _line(pt) + 0.02, word, name=f"Key {word} Word",
                          size=pt, color=c.s["text_secondary"], fit=False, autofit=False, balance=False, max_lines=1,
                          container=container))
        if across:
            cx += d + 0.1 + tw + gap
            w, h = cx - gap - x, lh
        else:
            cy += lh + 0.12
            w, h = max(w, d + 0.1 + tw), cy - 0.12 - y
    return out, w, h


def _decision_tag(c, spec: dict, y: float) -> list:
    """The decision these people make, named in a tag under the headline."""
    pill, lab, lw = _pill(c, L, y, _word(spec, "decision"), name="Decision")
    x = L + lw + 0.16
    txt = c.text(x, y - 0.03, R - x, 0.36, _str(spec.get("decision")), name="Decision", size=16, min_size=12,
                 font_role="body_semibold", anchor="ctr", max_lines=1, balance=False)
    return [pill, lab, txt]


# ------------------------------------------------------------------ stakeholders: map
GUT = 1.32                          # the plate's left gutter (at least): the influence axis and its words
FOOT = 0.64                         # the plate's foot: the support axis and the four stances
CAPH = 0.34                         # the room a corner caption keeps clear in its cell
PADX = 0.2                          # a cell's inner margin
_MAP_TIERS = ((17, 13.5, 0.42), (16, 13, 0.4), (15, 12.5, 0.38), (14, 12, 0.36), (13, 11.5, 0.34), (12.5, 11, 0.32),
              (12, 10.5, 0.3), (11.5, 10.5, 0.28))


def _corner(s: int, r: int) -> str | None:
    """Which quadrant caption sits in this cell of the field, if any."""
    return {(0, 0): "top_left", (3, 0): "top_right", (0, 2): "bottom_left", (3, 2): "bottom_right"}.get((s, r))


def _gutter(spec: dict) -> float:
    """The plate's left gutter: wide enough for the longer axis word and the row words beside the influence axis."""
    w = max(_one_line(_word(spec, "influence").upper(), "body_semibold", 10.5, 1.2),
            _one_line(_word(spec, "support").upper(), "body_semibold", 10.5, 1.2),
            *(_one_line(_word(spec, k), "body", 13) for k in ("high", "medium", "low")))
    return min(2.2, max(GUT, w + 0.62))


def _map_cells(people: list[dict]) -> dict:
    cells = {(s, r): [] for s in range(4) for r in range(3)}         # stance column, row (0 = most influence)
    for k, p in enumerate(people):
        cells[(STANCES.index(p["stance"]), 3 - p["influence"])].append(k)
    return cells


def _map_try(people, cells, widths, subs, tier, room, gapy, name_lines=2):
    """Lay every cell out at one type size and column arrangement; None when a name or role will not fit."""
    npt, rpt, d = tier
    lay, dem = {}, [0.0, 0.0, 0.0]
    for (s, r), ks in cells.items():
        if not ks:
            continue
        sub = max(1, min(subs[s], len(ks)))
        bw = (widths[s] - 2 * PADX - (sub - 1) * 0.16) / sub
        tw = bw - d - 0.12
        if tw < 0.95:
            return None
        hs = []
        for k in ks:
            p = people[k]
            nh = _fit(p["name"], "body_semibold", npt, tw, name_lines, 1.05)
            rh = _fit(p["role"], "body", rpt, tw, 2, 1.05) if p["role"] else 0.0
            if nh is None or rh is None:
                return None
            lead = max(0.0, d / 2 - _mid(npt, 1.05))
            hs.append((lead, nh, rh, max(d, lead + nh + (0.03 + rh if p["role"] else 0.0))))
        rows = math.ceil(len(ks) / sub)
        lines = [max(hs[j][3] for j in range(len(ks)) if j // sub == q) for q in range(rows)]
        stack = sum(lines) + gapy * (rows - 1)
        lay[(s, r)] = {"sub": sub, "bw": bw, "tw": tw, "hs": hs, "lines": lines, "stack": stack}
        # a corner cell leaves its caption clear: the stack keeps to the side of the row away from the corner
        dem[r] = max(dem[r], stack + (CAPH if _corner(s, r) else 0.0))
    if sum(dem) + 2 * 0.1 > room:
        return None
    return {"tier": tier, "widths": widths, "lay": lay, "dem": dem, "gapy": gapy}


def _map_plan(people: list[dict], w: float, room: float) -> dict:
    """The type size, the column widths and each cell's stack: the largest type at which everyone fits with the four
    stance columns even; then crowded columns widen (two people side by side in a cell) and empty ones narrow."""
    cells = _map_cells(people)
    even = [w / 4] * 4
    for tier in _MAP_TIERS[:4]:                       # a name kept on one line while the type can give way
        got = _map_try(people, cells, even, [1] * 4, tier, room, 0.14, name_lines=1)
        if got:
            return got
    for tier in _MAP_TIERS:
        got = _map_try(people, cells, even, [1] * 4, tier, room, 0.14)
        if got:
            return got
    most = [max(len(cells[(s, r)]) for r in range(3)) for s in range(4)]
    for cap in (2, 3):
        subs = [1 if m_ <= 2 else min(cap, math.ceil(m_ / 2)) for m_ in most]
        units = [max(0.62, float(u)) if most[s] else 0.62 for s, u in enumerate(subs)]
        widths = [w * u / sum(units) for u in units]
        for tier in _MAP_TIERS[3:]:
            got = _map_try(people, cells, widths, subs, tier, room, 0.1)
            if got:
                return got
    # past what the field can hold: the smallest type, cells as tight as they go (the composer note says so)
    subs = [1 if m_ <= 2 else 3 for m_ in most]
    units = [float(u) if most[s] else 0.62 for s, u in enumerate(subs)]
    widths = [w * u / sum(units) for u in units]
    got = _map_try(people, cells, widths, subs, _MAP_TIERS[-1], 99.0, 0.04)
    return got or _map_try(people, cells, even, [1] * 4, _MAP_TIERS[-1], 99.0, 0.04) or \
        {"tier": _MAP_TIERS[-1], "widths": even, "lay": {}, "dem": [0.0] * 3, "gapy": 0.04}


@kind("stakeholders", group="narrative",
      purpose="Show who has a say in a decision, how much, and whether they are for it or against it.",
      use_when="An account plan, deal review or proposal that maps the people around a decision: 3-8 people, each "
               "with a stance (champion, supporter, neutral, sceptic) and an influence from 1 to 3.",
      required=["headline", "stakeholders"], optional=["decision", "labels", "kicker", "source"],
      limits={"stakeholders": [3, 8], "influence": [1, 3], "name_words": 4, "role_words": 6, "decision_words": 12},
      motion="The field settles and its axes draw; the people land column by column from the sceptics to the "
             "champions, and the most influential champion's halo keeps breathing.",
      original="map", signature={"stakeholders"}, aliases=("stakeholder_map", "power_map", "influence_map"))
def stakeholders(spec: dict, ctx: Ctx):
    """A two-axis field on one plate: influence rising up the side, support running left to right from sceptic to
    champion, each person a marked Ring with their name and role. Stance is told by the mark's shape (a filled disc,
    a half Ring, an open Ring, a broken Ring) and named along the foot; the corners say what to do with each quarter."""
    people = clamp_items(_stakeholders(spec), 3, 8, ctx, "stakeholders.stakeholders")
    rec = ctx.deck.add("stakeholders", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    floor = _floor(spec)
    tag = []
    top = TOP - 0.05
    if _str(spec.get("decision")):
        ty = (head.y + head.text_h + 0.17) if head is not None else 1.3
        tag = _decision_tag(c, spec, ty)
        top = max(top, ty + 0.5)
    plate = c.panel(L, top, CW, floor - top, name="Stakeholder Field")
    on = {"container": plate.id}
    gut = _gutter(spec)
    px0, px1, py0, py1 = L + gut, R - 0.2, top + 0.16, floor - FOOT
    ry0, ry1 = py0, py1
    p = _map_plan(people, px1 - px0, ry1 - ry0)
    if not p["lay"] and people:
        ctx.warnings.append(f"slide {ctx.slide_no}: stakeholders: too many people share one place on the map to set "
                            "them all clearly; spread them across stances or split the slide")
    npt, rpt, d = p["tier"]
    widths = p["widths"]
    xs = [px0 + sum(widths[:s]) for s in range(4)]
    split = xs[2]                                       # support: the sceptics and the neutral left of it
    lit_c, brand = _lit(c), c.s["brand"]
    # ---- four corners of light: the quarter where influence and support both run high is the brightest
    my = (py0 + py1) / 2
    k_ = 1.0 if c.dark else 0.6
    glows = []
    for qi, (x0, y0, x1, y1, fx_, fy_, a) in enumerate((
            (px0, py0, split, my, 0, 0, 16), (split, py0, px1, my, 100, 0, 34),
            (px0, my, split, py1, 0, 100, 9), (split, my, px1, py1, 100, 100, 16))):
        glows.append(c.shape("rect", x0, y0, x1 - x0, y1 - y0, name=f"Quarter {qi + 1}", role="decor", overlap_ok=True,
                             line_raw=NOLINE, fill_raw=fx.radial([(brand, 0, a * k_), (brand, 40, a * k_ * 0.3),
                                                                  (brand, 72, 0), (brand, 100, 0)], fx_, fy_), **on))
    split_rule = _rule(c, split, py0 + 0.1, py1 - py0 - 0.2, name="Support Split", vertical=True, alpha=45,
                       container=plate.id)
    # ---- the axes, each named, the rows and the stances along them
    cap_c = _caption(c, plate.fill)
    axes = [living.link(c, living.Path.line((px0 - 0.14, py1 - 0.04), (px0 - 0.14, py0 + 0.06)), name="Influence Axis",
                        color=c.s["text_muted"], width=1.0, lit=False, tail="triangle"),
            living.link(c, living.Path.line((px0 + 0.04, py1 + 0.12), (px1 - 0.04, py1 + 0.12)), name="Support Axis",
                        color=c.s["text_muted"], width=1.0, lit=False, tail="triangle")]
    gx, gw = L + 0.2, gut - 0.2 - 0.36
    words = [c.text(gx, py0 + 0.02, gw, 0.24, _word(spec, "influence").upper(), name="Influence Label", size=10.5,
                    font_role="body_semibold", color=c.accent_text, spacing=1.2, align="r", max_lines=1, fit=False,
                    autofit=False, balance=False, **on),
             c.text(gx, py1 + 0.24, gw, 0.24, _word(spec, "support").upper(), name="Support Label", size=10.5,
                    font_role="body_semibold", color=c.accent_text, spacing=1.2, align="r", max_lines=1, fit=False,
                    autofit=False, balance=False, **on)]
    # rows: equal while the people allow, else each as tall as its stack
    dem, room = p["dem"], ry1 - ry0
    if 3 * max(dem) + 0.2 <= room:
        rh = [(room - 0.2) / 3] * 3
    else:
        spare = max(0.0, room - 0.2 - sum(dem))
        rh = [x + spare / 3 for x in dem]
    rys = [ry0, ry0 + rh[0] + 0.1, ry0 + rh[0] + rh[1] + 0.2]
    for r, key in enumerate(("high", "medium", "low")):
        words.append(c.text(gx, rys[r] + rh[r] / 2 - 0.15, gw, 0.3, _word(spec, key), name=f"Row {r + 1} Label", size=13,
                            min_size=10.5, color=c.s["text_secondary"], align="r", anchor="ctr", max_lines=1,
                            balance=False, **on))
    stance_marks = []
    for s, st in enumerate(STANCES):
        word = _word(spec, st)
        tw = min(widths[s] - 0.5, _one_line(word, "body_semibold", 13) + 0.04)
        gw_ = 0.24 + 0.1 + tw
        sx = xs[s] + (widths[s] - gw_) / 2
        cy = py1 + 0.24 + 0.14
        stance_marks.append(_mark(c, sx + 0.12, cy, 0.24, st, name=f"Stance {s + 1} Mark", container=plate.id) +
                            [c.text(sx + 0.34, cy - 0.15, tw, 0.3, word, name=f"Stance {s + 1}", size=13, min_size=10.5,
                                    font_role="body_semibold", anchor="ctr", max_lines=1, balance=False, **on)])
    corners = []
    for key in ("top_left", "top_right", "bottom_left", "bottom_right"):
        hot = key == "top_right"
        cw_ = _one_line(_word(spec, key).upper(), "body_bold" if hot else "body_semibold", 10.5, 1.2) + 0.06
        al = "r" if key.endswith("right") else "l"
        x = px1 - 0.16 - cw_ if al == "r" else px0 + 0.16
        y = py0 + 0.06 if key.startswith("top") else py1 - 0.32
        corners.append(c.text(x, y, cw_, 0.26, _word(spec, key).upper(), name=f"Corner {key.replace('_', ' ').title()}",
                              size=10.5, font_role="body_bold" if hot else "body_semibold",
                              color=c.accent_text if hot else cap_c, spacing=1.2, align=al, max_lines=1, fit=False,
                              autofit=False, balance=False, **on))
    # ---- the people, stacked in their cell on the row's middle
    made = []
    for (s, r), lay in p["lay"].items():
        ks = _map_cells(people)[(s, r)]
        sub, bw = lay["sub"], lay["bw"]
        y_top = rys[r] + (rh[r] - lay["stack"]) / 2
        if _corner(s, r) and r == 0:                   # clear of the corner's caption, moved no further than that
            y_top = max(y_top, rys[r] + CAPH)
        elif _corner(s, r):
            y_top = min(y_top, rys[r] + rh[r] - CAPH - lay["stack"])
        for j, k in enumerate(ks):
            q, col = divmod(j, sub)
            x = xs[s] + PADX + col * (bw + 0.16)
            y = y_top + sum(lay["lines"][:q]) + p["gapy"] * q
            lead, nh, rh_, _ = lay["hs"][j]
            pp = people[k]
            ny = y + lead
            marks = _mark(c, x + d / 2, ny + _mid(npt, 1.05), d, pp["stance"], name=f"Person {k + 1} Mark",
                          container=plate.id)
            nm = _cell(c, x + d + 0.12, ny, lay["tw"], nh + 0.03, pp["name"], name=f"Person {k + 1} Name", size=npt,
                       min_size=npt, font_role="body_semibold", line_spacing=1.05, fit=False, autofit=False,
                       balance=False, **on)
            ro = _cell(c, x + d + 0.12, ny + nh + 0.03, lay["tw"], rh_ + 0.03, pp["role"], name=f"Person {k + 1} Role",
                       size=rpt, min_size=rpt, color=c.s["text_secondary"], line_spacing=1.05, fit=False, autofit=False,
                       balance=False, **on) if pp["role"] else None
            made.append((k, s, marks, nm, ro))
    # ---- motion: the field, its axes and words; then the people from the sceptics to the champions
    m.stagger(tag, "fade", first="after", gap=70, dur=350)
    m.add(plate, "fade", "after", dur=450, level="subtle")
    for j, g in enumerate(glows):
        m.add(g, "fade", "with", delay=120 + j * 70, dur=500)
    m.add(split_rule, "wipe", "with", direction="top", delay=200, dur=500)
    m.add(axes[0], "wipe", "after", direction="bottom", dur=450)
    m.add(axes[1], "wipe", "with", direction="left", delay=80, dur=520)
    m.stagger(words + corners, "fade", first="with", gap=40, dur=320, level="subtle")
    for j, els in enumerate(stance_marks):
        for e in els:
            m.add(e, "fade", "with", delay=200 + j * 90, dur=340, level="subtle")
    made.sort(key=lambda x: (x[1], x[0]))
    hero = max((x for x in made if people[x[0]]["stance"] == "champion"), key=lambda x: (people[x[0]]["influence"], -x[0]),
               default=None)
    first = True
    for j, (k, s, marks, nm, ro) in enumerate(made):
        trig = "after" if first else "with"
        dl = 0 if first else j * 110
        first = False
        for e in marks:
            m.add(e, "zoom_fade", trig, delay=dl, dur=420, scale_from=0.3, level="subtle")
            trig, dl = "with", dl
        m.add(nm, "fade", "with", delay=dl + 120, dur=360, level="subtle")
        m.add(ro, "fade", "with", delay=dl + 180, dur=340)
    if hero is not None:
        living.halo(c, m, hero[2][0], color=lit_c, pad=0.07, delay=400 + len(made) * 110)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ stakeholders: rings
_SECTOR = {"sceptic": 202.5, "neutral": 247.5, "supporter": 292.5, "champion": 337.5}
_RING_TIERS = ((15, 12.5, 0.32), (14, 12, 0.3), (13, 11.5, 0.28), (12.5, 11, 0.28), (12, 10.5, 0.26))


def _ellipse_arc(cx: float, cy: float, rx: float, ry: float, a0: float, a1: float):
    """An elliptical arc from angle a0 to a1 (degrees, clockwise from 3 o'clock), in <= 45 degree cubic pieces."""
    n = max(1, math.ceil(abs(a1 - a0) / 45))
    step = math.radians((a1 - a0) / n)
    k = 4 / 3 * math.tan(step / 4)
    pt = lambda a: (cx + rx * math.cos(a), cy + ry * math.sin(a))      # noqa: E731
    dv = lambda a: (-rx * math.sin(a), ry * math.cos(a))               # noqa: E731
    a = math.radians(a0)
    path = living.Path(pt(a), kind="arc")
    for _ in range(n):
        b = a + step
        p0, p1, d0, d1 = pt(a), pt(b), dv(a), dv(b)
        path.segs.append(((p0[0] + k * d0[0], p0[1] + k * d0[1]), (p1[0] - k * d1[0], p1[1] - k * d1[1]), p1))
        a = b
    return path


def _on_band(c, boxes, margin: float = 0.12) -> bool:
    """Whether any box sits on the band of a look's backdrop ring (the bands are at most 11% of the ring's width
    across). Glass over a lit band lifts what is behind small grey words past what they can read on."""
    rings = [e for e in c.elements if e.role == "backdrop" and e.meta.get("prst") == "donut"]
    for e in rings:
        cx, cy, ro = e.x + e.w / 2, e.y + e.h / 2, min(e.w, e.h) / 2
        ri = ro - 0.12 * 2 * ro
        for x0, y0, x1, y1 in boxes:
            for k in range(9):
                for j in range(5):
                    x, y = x0 + (x1 - x0) * k / 8, y0 + (y1 - y0) * j / 4
                    if ri - margin <= math.hypot(x - cx, y - cy) <= ro + margin:
                        return True
    return False


def _arc_runs(cx: float, cy: float, rx: float, ry: float, boxes, pad: float = 0.05) -> list[tuple[float, float]]:
    """The stretches (degrees, 180..360) of an elliptical arc that run clear of every box, so a tag sits on its arc
    the way a bead sits on a string and never has the line showing through its words."""
    step, runs, start = 0.5, [], None
    n = int(180 / step)
    for k in range(n + 1):
        a = 180 + k * step
        x, y = cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))
        hit = any(b[0] - pad <= x <= b[2] + pad and b[1] - pad <= y <= b[3] + pad for b in boxes)
        if not hit and start is None:
            start = a
        if (hit or k == n) and start is not None:
            end = a if not hit else a - step
            pt = lambda t: (rx * math.cos(math.radians(t)), ry * math.sin(math.radians(t)))   # noqa: E731
            (ax, ay), (bx, by) = pt(start), pt(end)
            if math.hypot(bx - ax, by - ay) >= 0.15:     # even a short run between two tags shows the arc goes on
                runs.append((start, end))
            start = None
    return runs


def _chip_size(pp: dict, npt: float, rpt: float, d: float) -> tuple[float, float]:
    tw = max(_one_line(pp["name"], "body_semibold", npt), _one_line(pp["role"], "body", rpt) if pp["role"] else 0.0)
    h = 0.1 + _line(npt, 1.05) + (0.02 + _line(rpt, 1.05) if pp["role"] else 0.0) + 0.1
    return 0.14 + d + 0.12 + tw + 0.18, max(h, d + 0.2)


def _rings_plan(spec: dict):
    people = _stakeholders(spec)
    dec = _str(spec.get("decision"))
    if not dec or not 3 <= len(people) <= 8 or len(people) != len(spec.get("stakeholders") or []):
        return None
    floor = _floor(spec)
    # the decision: a lit panel at the foot of the arcs, its words on up to two lines
    dw = None
    for dp in (18, 17, 16, 15, 14):
        for w_ in (3.2, 3.6, 4.0, 4.4):
            got = _fit(dec, "body_semibold", dp, w_ - 0.5, 2, 1.1)
            if got is not None:
                dw, dh = w_, got
                break
        if dw:
            break
    if dw is None:
        return None
    lab = _word(spec, "decision").upper()
    ph = 0.2 + 0.24 + 0.08 + dh + 0.22
    oy = floor - ph / 2
    key_h = 4 * 0.3 + 3 * 0.12 + 0.2 + 0.45
    for npt, rpt, d in _RING_TIERS:
        sizes = [_chip_size(pp, npt, rpt, d) for pp in people]
        cw_max, ch = max(s[0] for s in sizes), max(s[1] for s in sizes)
        if cw_max > 3.1:
            continue
        ry3 = oy - (TOP + ch / 2)
        rx3 = min(4.8, (R - L) / 2 - 1.25)
        ry1 = max(ph / 2 + 0.55, ry3 * 0.34)
        rx1 = max(dw / 2 + 0.75, rx3 * 0.46)
        if ry3 - ry1 < 2 * (ch + 0.06):
            continue
        # an arc only for an influence someone has, the most influential closest, spread over the room there is
        levels = sorted({pp["influence"] for pp in people}, reverse=True)
        k = len(levels)
        at = [0.5] if k == 1 else [j / (k - 1) for j in range(k)]
        radii = {lv: (rx1 + (rx3 - rx1) * f, ry1 + (ry3 - ry1) * f) for lv, f in zip(levels, at)}
        # where nothing may sit: the decision, the key (top left), the influence words under the arcs' right ends
        block = [(CX - dw / 2 - 0.08, floor - ph - 0.08, CX + dw / 2 + 0.08, floor + 0.05),
                 (L - 0.02, TOP - 0.05, L + 1.95, TOP + key_h + 0.1)]
        ends = []
        for lv in levels:
            rx, ry = radii[lv]
            word = _word(spec, {3: "high", 2: "medium", 1: "low"}[lv])
            ew = _one_line(word, "body", 11) + 0.1
            ends.append((CX + rx - ew / 2, oy + 0.1, ew, word))
            block.append((CX + rx - ew / 2 - 0.05, oy + 0.06, CX + rx + ew / 2 + 0.05, oy + 0.42))
            # the end of every arc stays in sight, its word under it (the 2.0 review: tags hid the ends, so the words
            # sat under no arc at all)
            block.append((CX + rx - 0.16, oy - 0.42, CX + rx + 0.16, oy + 0.06))
        # the people, the most influential first: each to the free place on its arc nearest its stance
        idx = sorted(range(len(people)), key=lambda i: (3 - people[i]["influence"], _SECTOR[people[i]["stance"]]))
        slots: dict = {}
        for i in idx:
            slots.setdefault((people[i]["influence"], people[i]["stance"]), []).append(i)
        want = {}
        for (inf, st), ks in slots.items():
            for j, i in enumerate(ks):
                want[i] = _SECTOR[st] - 22.5 + (j + 0.5) * 45 / len(ks)
        best = None
        for order in (idx, sorted(idx, key=lambda i: (3 - people[i]["influence"], -want[i])),
                      sorted(idx, key=lambda i: abs(want[i] - 270)), sorted(idx, key=lambda i: -abs(want[i] - 270))):
            placed, cost = {}, 0.0
            for i in order:
                rx, ry = radii[people[i]["influence"]]
                w_, h_ = sizes[i]
                pick = None
                inset = 0.14 + d / 2                      # from a tag's end to its mark, which sits on the arc
                for a in range(182, 359, 2):
                    px, py = CX + rx * math.cos(math.radians(a)), oy + ry * math.sin(math.radians(a))
                    # a tag sits centred on its arc, the line running into it and out of it on its own level, so it
                    # is plain which arc it is on; set to one side only where centred it would collide
                    natural = "c"
                    for anchor in ("c", "l", "r"):
                        x0 = px - w_ / 2 if anchor == "c" else px - inset if anchor == "r" else px + inset - w_
                        box = (x0, py - h_ / 2, x0 + w_, py + h_ / 2)
                        out = max(0.0, L - box[0]) + max(0.0, box[2] - R) + max(0.0, TOP - 0.06 - box[1]) + \
                            max(0.0, box[3] - floor)
                        over = sum(_hit(box, (b[0] - 0.08, b[1] - 0.06, b[2] + 0.08, b[3] + 0.06))
                                   for b, _, _ in placed.values()) + sum(_hit(box, b) for b in block)
                        score = 1000 * (out + over) + abs(a - want[i]) / 30 + (0 if anchor == natural else 0.8)
                        if pick is None or score < pick[0]:
                            pick = (score, box, a, anchor)
                placed[i] = (pick[1], pick[2], pick[3])
                cost += pick[0]
            if best is None or cost < best[0]:
                best = (cost, placed)
            if cost < 100:
                break
        if best[0] < 100:
            return {"people": people, "dec": dec, "dw": dw, "dh": dh, "dp": dp, "ph": ph, "oy": oy, "lab": lab,
                    "tier": (npt, rpt, d), "sizes": sizes, "ch": ch, "radii": radii, "ends": ends,
                    "placed": best[1], "floor": floor}
    return None


@form("stakeholders", "rings", original="map", fits=lambda s: _rings_plan(s) is not None)
def stakeholders_rings(spec: dict, ctx: Ctx):
    """The decision on a lit panel at the foot of the slide and the people on concentric arcs around it, the most
    influential on the arc closest to it, each tag centred on its arc; sceptics sit to the left, champions to the
    right, and every arc's right end in sight with its influence word under it. For a slide about one decision and who
    will make it."""
    p = _rings_plan(spec)
    if p is None:
        return hand_back("stakeholders", spec, ctx, "stakeholders 'rings' needs a `decision` and 3-8 people whose names "
                         "fit a tag on the arcs; drawn as the map")
    rec = ctx.deck.add("stakeholders", "Title Only")
    rec.meta["variant"] = "rings"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    people, npt, rpt, d = p["people"], *p["tier"]
    oy, floor, dw, ph = p["oy"], p["floor"], p["dw"], p["ph"]
    lit_c = _lit(c)
    # ---- the arcs, drawn quiet, each with a light running round it
    # an arc breaks where a tag sits on it, so no line ever shows through a tag's words
    tags = [p["placed"][i][0] for i in range(len(people))]
    arcs = []
    for j, (rx, ry) in enumerate(p["radii"].values()):
        path = _ellipse_arc(CX, oy, rx, ry, 180, 360)
        runs = _arc_runs(CX, oy, rx, ry, tags) or [(180, 360)]
        pieces = [living.link(c, _ellipse_arc(CX, oy, rx, ry, a0, a1),
                              name=f"Arc {j + 1}" + (f" Part {k + 1}" if k else ""), color=c.s["text_muted"],
                              width=1.0, lit=False, alpha=70) for k, (a0, a1) in enumerate(runs)]
        arcs.append((pieces, path))
    ends = [c.text(x, y, w, 0.24, word, name=f"Arc {j + 1} Label", size=11, min_size=10.5, color=c.s["text_secondary"],
                   align="ctr", max_lines=1, fit=False, autofit=False, balance=False)
            for j, (x, y, w, word) in enumerate(p["ends"])]
    key, _, kh = _key(c, L, TOP, spec, pt=12, d=0.24, across=False)
    key.append(c.text(L, TOP + kh + 0.2, 1.9, 0.5, _word(spec, "closer"), name="Influence Note", size=12, min_size=10.5,
                      color=c.s["text_secondary"], max_lines=2, line_spacing=1.1))
    # ---- the decision
    panel = feature_panel(c, CX - dw / 2, floor - ph, dw, ph, name="Decision Panel")
    dlab = c.text(CX - dw / 2 + 0.25, floor - ph + 0.2, dw - 0.5, 0.24, p["lab"], name="Decision Label", size=10.5,
                  font_role="body_bold", color=WHITE, spacing=1.4, align="ctr", max_lines=1, fit=False, autofit=False,
                  balance=False, container=panel.id)
    dtxt = c.text(CX - dw / 2 + 0.25, floor - ph + 0.52, dw - 0.5, p["dh"] + 0.04, p["dec"], name="Decision", size=p["dp"],
                  min_size=p["dp"], font_role="body_semibold", color=WHITE, align="ctr", line_spacing=1.1, max_lines=2,
                  container=panel.id)
    # ---- the people, each a tag on its arc (roles in full text colour on every tag when any sits on a ring band)
    role_c = c.s["text"] if _on_band(c, tags) else c.s["text_secondary"]
    chips = []
    for i, pp in enumerate(people):
        (x0, y0, x1, y1), a, anchor = p["placed"][i]
        w_, h_ = x1 - x0, y1 - y0
        chip = c.panel(x0, y0, w_, h_, name=f"Person {i + 1}", radius=min(h_ / 2, 0.3))
        on = {"container": chip.id}
        body = _line(npt, 1.05) + (0.02 + _line(rpt, 1.05) if pp["role"] else 0.0)
        ty = y0 + (h_ - body) / 2
        # a tag left of the middle reads toward the decision: its mark at its right end, its words ranged to it
        flip = anchor == "l"
        mx = x1 - 0.14 - d / 2 if flip else x0 + 0.14 + d / 2
        marks = _mark(c, mx, y0 + h_ / 2, d, pp["stance"], name=f"Person {i + 1} Mark", container=chip.id)
        tx, tw = (x0 + 0.16, w_ - 0.16 - 0.14 - d - 0.12) if flip else (x0 + 0.14 + d + 0.12, x1 - 0.14 - (x0 + 0.14 + d + 0.12) - 0.02)
        al = "r" if flip else "l"
        nm = _cell(c, tx, ty, tw, _line(npt, 1.05) + 0.03, pp["name"], name=f"Person {i + 1} Name", size=npt,
                   min_size=npt, font_role="body_semibold", line_spacing=1.05, max_lines=1, fit=False, autofit=False,
                   balance=False, align=al, **on)
        ro = _cell(c, tx, ty + _line(npt, 1.05) + 0.02, tw, _line(rpt, 1.05) + 0.03, pp["role"],
                   name=f"Person {i + 1} Role", size=rpt, min_size=rpt, color=role_c, line_spacing=1.05,
                   max_lines=1, fit=False, autofit=False, balance=False, align=al, **on) if pp["role"] else None
        chips.append((i, a, chip, marks, nm, ro))
    # ---- motion: the arcs draw out from the decision, then the people land from the inside out
    m.add(panel, "zoom_fade", "after", dur=560, scale_from=0.9, level="subtle")
    m.add(dlab, "fade", "with", delay=180, dur=340)
    m.add(dtxt, "fade", "with", delay=220, dur=400, level="subtle")
    for j, (pieces, _) in enumerate(arcs):
        for k, ln in enumerate(pieces):
            m.add(ln, "wipe", "with" if j or k else "after", direction="bottom", delay=j * 160, dur=600)
    m.stagger(ends + key, "fade", first="with", gap=30, dur=300)
    order = sorted(chips, key=lambda x: (3 - people[x[0]]["influence"], x[1]))
    for n_, (i, a, chip, marks, nm, ro) in enumerate(order):
        trig = "after" if n_ == 0 else "with"
        dl = 0 if n_ == 0 else n_ * 120
        m.add(chip, "zoom_fade", trig, delay=dl, dur=420, scale_from=0.85, level="subtle")
        for e in marks:
            m.add(e, "zoom_fade", "with", delay=dl + 120, dur=340, scale_from=0.3)
        m.add(nm, "fade", "with", delay=dl + 140, dur=340, level="subtle")
        m.add(ro, "fade", "with", delay=dl + 200, dur=320)
    boxes = [(x[2].x - 0.06, x[2].y - 0.06, x[2].x + x[2].w + 0.06, x[2].y + x[2].h + 0.06) for x in chips]
    for j, (_, path) in enumerate(arcs):
        living.packets(c, m, path, name=f"Arc {j + 1} Light", color=lit_c, size=0.1, speed=0.9, rest=1600, tail=2,
                       delay=1200 + j * 600, t0=(0.62, 0.38, 0.55)[j], avoid=boxes)
    living.halo(c, m, panel, color=lit_c, prst="roundRect", pad=0.08, delay=900,
                adj={"adj": int(min(50000, c.radius() / max(0.01, min(dw, ph)) * 100000))})
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== customer_journey
_MOOD = {"frustrated": -2, "angry": -2, "awful": -2, "bad": -1, "uneasy": -1, "annoyed": -1, "negative": -1, "low": -1,
         "neutral": 0, "ok": 0, "okay": 0, "fine": 0, "mixed": 0, "content": 1, "good": 1, "positive": 1, "happy": 1,
         "high": 1, "delighted": 2, "great": 2, "excellent": 2}


def _journey(spec: dict) -> list[dict]:
    out = []
    for st in spec.get("journey") or []:
        if isinstance(st, str):
            st = {"stage": st}
        if not isinstance(st, dict):
            continue
        name = _str(st.get("stage") or st.get("name") or st.get("title"))
        if not name:
            continue
        f = st.get("feeling", st.get("mood"))
        if isinstance(f, str):
            f = _MOOD.get(f.strip().lower(), f)
        try:
            f = None if f is None or f == "" else max(-2.0, min(2.0, float(f)))
        except (TypeError, ValueError):
            f = None
        out.append({"stage": name, "doing": _str(st.get("doing") or st.get("does") or st.get("action") or st.get("text")),
                    "feeling": f, "fix": _str(st.get("fix") or st.get("fixes"))})
    return out


def _mood_word(spec: dict, f: float) -> str:
    return _word(spec, f"m{int(round(f))}")


def _no(i: int) -> str:
    return f"{i + 1:02d}"


# ------------------------------------------------------------------ customer_journey: curve
_CJ_TIERS = ((20, 16, 15), (19, 15.5, 14.5), (18, 15, 14), (17, 14.5, 14), (16, 14, 13.5), (15, 13.5, 13), (15, 13, 13))
NUMW = 0.46                         # the stage number hung left of its name
CJ_GAP = 0.24                       # between stage columns
MOOD_H = 0.3                        # a mood word set under its stage when the line has no room for it
FIXGAP = 0.36                       # from the mood field to the fixes: the drops, and the fixes' caption
CJ_UNDER = 0.16                     # from the stages' words to the mood field


def _cj_spans(n: int, fixes: list[int], cw: float) -> dict:
    """Where each fix card sits: under its stage, reaching into a neighbour's room when that stage has no fix."""
    xs = [L + i * (cw + CJ_GAP) for i in range(n)]
    out = {}
    for i in fixes:
        x0, x1 = xs[i], xs[i] + cw
        if i > 0 and (i - 1) not in fixes:
            x0 = max(L, x0 - 0.4 * (cw + CJ_GAP))
        if i < n - 1 and (i + 1) not in fixes:
            x1 = min(R, x1 + 0.4 * (cw + CJ_GAP))
        out[i] = (x0, x1)
    return out


def _sample(path, k: int = 24) -> list:
    return [path.at(j / k) for j in range(k + 1)]


def _cj_geom(spec: dict, stages: list[dict], xs: list[float], cw: float, py0: float, py1: float, fy0: float | None,
             fixes: list[int], words: bool, inset: float | None = None) -> dict | None:
    """The dots, the line through them and (`words`) each dot's mood word placed clear of the line, the other words
    and the drops to the fixes; None when a word finds no clear place."""
    n = len(stages)
    has = [st["feeling"] is not None for st in stages]
    d = 0.26
    inset = (0.26 if words else 0.22) if inset is None else inset
    yt, yb = py0 + inset, py1 - inset
    ys = [yb - ((st["feeling"] if has[i] else 0.0) + 2) / 4 * (yb - yt) for i, st in enumerate(stages)]
    if not any(has):
        ys = [(yt + yb) / 2] * n
    pts = [(xs[i] + cw / 2, ys[i]) for i in range(n)]
    spans = living.smooth(pts, 0.55)
    line_pts = [q for sp in spans for q in _sample(sp)]
    drops = [(pts[i][0], y) for i in fixes for y in
             [pts[i][1] + d / 2 + 0.05 + k * 0.07 for k in range(max(0, int(((fy0 or py1) - pts[i][1]) / 0.07)))]]
    boxes = [(x - d / 2 - 0.04, y - d / 2 - 0.04, x + d / 2 + 0.04, y + d / 2 + 0.04) for x, y in pts]
    labels = [None] * n
    if words:
        inside = (L + 0.12, py0 + 0.05, R - 0.12, py1 - 0.05)
        for i, (x, y) in enumerate(pts):
            if not has[i]:
                continue
            word = _mood_word(spec, stages[i]["feeling"])
            w_, h_ = _one_line(word, "body_semibold", 12) + 0.08, _line(12) + 0.04
            r = d / 2
            cands = [(x - w_ / 2, y - r - 0.08 - h_), (x - w_ / 2, y + r + 0.08), (x + r + 0.08, y - r - 0.02 - h_ * 0.7),
                     (x - r - 0.08 - w_, y - r - 0.02 - h_ * 0.7), (x + r + 0.08, y + r * 0.2),
                     (x - r - 0.08 - w_, y + r * 0.2), (x + r + 0.1, y - h_ / 2), (x - r - 0.1 - w_, y - h_ / 2),
                     (x - w_ / 2, y - r - 0.16 - h_), (x - w_ / 2, y + r + 0.16), (x + r + 0.12, y - r - 0.1 - h_),
                     (x - r - 0.12 - w_, y - r - 0.1 - h_), (x + r + 0.12, y + r + 0.06), (x - r - 0.12 - w_, y + r + 0.06),
                     # under or over the dot, leaning away from a steep line (a high last stage met by a steep climb)
                     (x - r, y + r + 0.08), (x + r - w_, y + r + 0.08), (x - r, y - r - 0.08 - h_),
                     (x + r - w_, y - r - 0.08 - h_)]
            ok = None
            for a, b in cands:
                bx = (a, b, a + w_, b + h_)
                if bx[0] < inside[0] or bx[2] > inside[2] or bx[1] < inside[1] or bx[3] > inside[3]:
                    continue
                if any(bx[0] - 0.08 < px < bx[2] + 0.08 and bx[1] - 0.07 < py < bx[3] + 0.07 for px, py in line_pts + drops):
                    continue
                if any(_hit(bx, o) for o in boxes):
                    continue
                ok = bx
                break
            if ok is None:
                return None
            labels[i] = (ok, word)
            boxes.append(ok)
    return {"pts": pts, "curve": spans, "labels": labels, "boxes": boxes, "has": has, "d": d}


def _cj_plan(spec: dict, force: bool = False) -> dict | None:
    """The type, the bands and the line: mood words beside their dots where the line has room for them, else under
    each stage's words; the largest type at which the line keeps a band worth reading."""
    stages = _journey(spec)[:6]
    n = len(stages)
    if n < 2:
        return None
    floor, top = _floor(spec), TOP - 0.05
    cw = (CW - (n - 1) * CJ_GAP) / n
    xs = [L + i * (cw + CJ_GAP) for i in range(n)]
    fixes = [i for i, st in enumerate(stages) if st["fix"]]
    spans = _cj_spans(n, fixes, cw)
    anyf = any(st["feeling"] is not None for st in stages)
    tiers = []
    for npt, dpt, fpt in _CJ_TIERS:
        nhs = [_fit(st["stage"], "body_semibold", npt, cw - NUMW, 2, 1.05) for st in stages]
        dhs = [_fit(st["doing"], "body", dpt, cw - 0.04, 6) if st["doing"] else 0.0 for st in stages]
        fhs = [_fit(stages[i]["fix"], "body", fpt, spans[i][1] - spans[i][0] - 0.36, 6, 1.12) for i in fixes]
        if None in nhs or None in dhs or None in fhs:
            continue
        nh, dh = max(nhs), max(dhs)
        h3 = (0.15 + max(fhs) + 0.15) if fixes else 0.0
        tiers.append(((npt, dpt, fpt), nh, dh, h3))
    # a band too shallow squashes the moods together (the 2.0 review: Frustrated, Uneasy and Neutral 8pt apart), so a
    # band that keeps the moods apart wins over a larger type, and the moods span as much of it as their words allow
    for words, least in ((True, 1.3), (True, 1.1), (False, 1.05), (True, 0.95), (False, 0.8)):
        if words and not anyf:
            continue
        for tier, nh, dh, h3 in tiers:
            h1 = nh + (0.1 + dh if dh else 0.0) + (MOOD_H if (anyf and not words) else 0.0)
            mb = floor - top - h1 - CJ_UNDER - (h3 + FIXGAP if fixes else 0.0)
            if mb < least:
                continue
            py0 = top + h1 + CJ_UNDER
            py1 = py0 + mb
            fy0 = py1 + FIXGAP if fixes else None
            for ins in ((0.2, 0.26) if words else (0.18, 0.22)):
                g = _cj_geom(spec, stages, xs, cw, py0, py1, fy0, fixes, words, ins)
                if g is not None:
                    break
            if g is None:
                continue
            return {"tier": tier, "nh": nh, "dh": dh, "h1": h1, "h3": h3, "mb": mb, "py0": py0, "py1": py1, "fy0": fy0,
                    "words": words, "stages": stages, "n": n, "cw": cw, "xs": xs, "fixes": fixes, "spans": spans,
                    "top": top, "floor": floor, **g}
    if not force or not tiers:
        return None
    tier, nh, dh, h3 = tiers[-1]
    h1 = nh + (0.1 + dh if dh else 0.0) + (MOOD_H if anyf else 0.0)
    mb = max(0.7, floor - top - h1 - CJ_UNDER - (h3 + FIXGAP if fixes else 0.0))
    py0 = top + h1 + CJ_UNDER
    fy0 = py0 + mb + FIXGAP if fixes else None
    return {"tier": tier, "nh": nh, "dh": dh, "h1": h1, "h3": h3, "mb": mb, "py0": py0, "py1": py0 + mb, "fy0": fy0,
            "words": False, "stages": stages, "n": n, "cw": cw, "xs": xs, "fixes": fixes, "spans": spans, "top": top,
            "floor": floor, "tight": True, **_cj_geom(spec, stages, xs, cw, py0, py0 + mb, fy0, fixes, False)}


@kind("customer_journey", group="narrative",
      purpose="What a customer goes through stage by stage, how each stage feels to them and what we fix where it "
              "hurts: a mood line rising and falling across the stages.",
      use_when="Showing a customer's or user's experience as stages with their highs and lows (onboarding, a support "
               "case, buying, the first ninety days), and where we step in.",
      required=["headline", "journey"], optional=["labels", "kicker", "source"],
      limits={"journey": [3, 6], "stage_words": 3, "doing_words": 10, "fix_words": 10, "feeling": [-2, 2]},
      motion="The stages read in left to right; the mood line draws through them and each stage's dot lands as the "
             "line reaches it; the fixes drop in under the low points and a light keeps running the line.",
      original="curve", signature={"journey"}, aliases=("experience_map", "journey_map", "user_journey"))
def customer_journey(spec: dict, ctx: Ctx):
    """Stages across the slide, each named with what the person does there; under them a mood line that rises and
    falls through a dot per stage, each dot with its word (Frustrated to Delighted); what we fix hangs under its
    stage, the fix at the lowest point lit."""
    clamp_items(spec.get("journey") or [], 3, 6, ctx, "customer_journey.journey")
    p = _cj_plan(spec, force=True)
    rec = ctx.deck.add("customer_journey", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if p is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: customer_journey: give three to six stages")
        source_line(rec, spec.get("source"))
        return rec
    if p.get("tight"):
        ctx.warnings.append(f"slide {ctx.slide_no}: customer_journey: the stages say too much for the mood line to "
                            "have room; shorten what each stage does or what we fix")
    stages, n, cw, xs, top = p["stages"], p["n"], p["cw"], p["xs"], p["top"]
    npt, dpt, fpt = p["tier"]
    pts, has, d = p["pts"], p["has"], p["d"]
    lit_c = _lit(c)
    lowest = min(range(n), key=lambda i: (stages[i]["feeling"], i)) if any(has) and all(has) else \
        (min((i for i in range(n) if has[i]), key=lambda i: (stages[i]["feeling"], i)) if any(has) else None)
    # ---- the stages: a number, the stage, what the person does there (and how it feels, when the line has no room)
    heads = []
    for i, st in enumerate(stages):
        x = xs[i]
        no = c.text(x, top + _mid(npt, 1.05) - _line(12) / 2 - 0.01, NUMW - 0.06, _line(12) + 0.04, _no(i),
                    name=f"Stage {i + 1} Number", size=12, font_role="body_bold", color=c.accent_text, spacing=0.6,
                    max_lines=1, fit=False, autofit=False, balance=False)
        nm = _cell(c, x + NUMW, top, cw - NUMW, p["nh"] + 0.03, st["stage"], name=f"Stage {i + 1}", size=npt,
                   min_size=npt, font_role="body_semibold", line_spacing=1.05, max_lines=2, fit=False, autofit=False)
        dg = _cell(c, x, top + p["nh"] + 0.1, cw, p["dh"] + 0.05, st["doing"], name=f"Stage {i + 1} Doing", size=dpt,
                   min_size=dpt, color=c.s["text_secondary"], max_lines=6, fit=False, autofit=False) if st["doing"] else None
        mw = None
        if not p["words"] and has[i]:
            mw = c.text(x, top + p["h1"] - MOOD_H + 0.04, cw, _line(12) + 0.04, _mood_word(spec, st["feeling"]),
                        name=f"Stage {i + 1} Mood", size=12, font_role="body_semibold",
                        color=_deep(c) if i == lowest else c.s["text_secondary"], max_lines=1, fit=False,
                        autofit=False, balance=False)
        heads.append((no, nm, dg, mw))
    seps = [_rule(c, xs[i] - CJ_GAP / 2, top, p["h1"], name=f"Stage Rule {i}", vertical=True, alpha=40)
            for i in range(1, n)]
    # ---- the mood field and the line through the stages
    py0, py1 = p["py0"], p["py1"]
    plate = c.panel(L, py0, CW, py1 - py0, name="Mood Field")
    on = {"container": plate.id}
    glow = c.shape("rect", L, py0, CW, (py1 - py0) * 0.55, name="Mood Light", role="decor", overlap_ok=True,
                   line_raw=NOLINE, fill_raw=fx.linear([(c.s["brand"], 0, 16 if c.dark else 9), (c.s["brand"], 100, 0)], 90),
                   **on)
    # the neutral line breaks round any mood word set across it
    ym, gaps = (py0 + py1) / 2, []
    for lab in p["labels"]:
        if lab is not None and lab[0][1] - 0.06 <= ym <= lab[0][3] + 0.06:
            gaps.append((lab[0][0] - 0.1, lab[0][2] + 0.1))
    runs, x = [], L + 0.2
    for g0, g1 in sorted(gaps) + [(R - 0.2, R - 0.2)]:
        if g0 - x >= 0.3:
            runs.append((x, g0))
        x = max(x, g1)
    mid = [_rule(c, a, ym, b - a, name="Mood Neutral" + (f" Part {k + 1}" if k else ""), alpha=38, container=plate.id)
           for k, (a, b) in enumerate(runs)]
    path = living.Path(p["curve"][0].start, list(p["curve"][0].segs))
    for sp in p["curve"][1:]:
        path = path.then(sp)
    line_el = living.link(c, path, name="Mood Line", color=lit_c, width=2.25, lit=True)
    dots = []
    for i, (x, y) in enumerate(pts):
        dot = c.shape("ellipse", x - d / 2, y - d / 2, d, d, name=f"Stage {i + 1} Dot", role="diagram", overlap_ok=True,
                      fill=c.s["panel"], line_raw=f'<a:ln w="{int(2.25 * 12700)}"><a:solidFill>{fx.tint(lit_c)}'
                                                  f'</a:solidFill></a:ln>',
                      descr=_mood_word(spec, stages[i]["feeling"]) if has[i] else "", **on)
        core = c.shape("ellipse", x - 0.055, y - 0.055, 0.11, 0.11, name=f"Stage {i + 1} Dot Core", role="diagram",
                       overlap_ok=True, fill=lit_c, container=dot.id)
        dots.append((dot, core))
    labels = []
    for i, lab in enumerate(p["labels"]):
        if lab is None:
            labels.append(None)
            continue
        (x0, y0, x1, y1), word = lab
        labels.append(c.text(x0, y0, x1 - x0, y1 - y0, word, name=f"Stage {i + 1} Mood", size=12,
                             font_role="body_semibold",
                             color=_deep(c, plate.fill, c.bg_hex) if i == lowest else c.s["text_secondary"],
                             align="ctr", max_lines=1, fit=False, autofit=False, balance=False, **on))
    # ---- what we fix, hung under its stage; the fix at the lowest point lit
    cards, fixes, fy0 = [], p["fixes"], p["fy0"]
    hot_i = None
    if fixes:
        hot_i = lowest if lowest in fixes else max(fixes, key=lambda k: (pts[k][1], -k))
    for i in fixes:
        x0, x1 = p["spans"][i]
        hot = i == hot_i
        card = feature_panel(c, x0, fy0, x1 - x0, p["h3"], name=f"Fix {i + 1}") if hot else \
            c.panel(x0, fy0, x1 - x0, p["h3"], name=f"Fix {i + 1}")
        txt = _cell(c, x0 + 0.18, fy0 + 0.15, x1 - x0 - 0.36, p["h3"] - 0.3, stages[i]["fix"], name=f"Fix {i + 1} Text",
                    size=fpt, min_size=fpt, line_spacing=1.12, color=WHITE if hot else c.s["text"], anchor="ctr",
                    fit=False, autofit=False, container=card.id)
        ln = living.link(c, living.Path.line((pts[i][0], pts[i][1] + d / 2 + 0.05), (pts[i][0], fy0 - 0.04)),
                         name=f"Fix {i + 1} Drop", color=c.s["text_muted"], width=1.0, lit=False, dash="sysDot")
        cards.append((i, card, txt, ln))
    cap = None
    if fixes:                                          # one caption names the row, beside the first drop
        cw_ = _one_line(_word(spec, "fix").upper(), "body_bold", 10.5, 1.2) + 0.06
        cap = c.text(pts[fixes[0]][0] + 0.1, py1 + (FIXGAP - 0.22) / 2, cw_, 0.22, _word(spec, "fix").upper(),
                     name="Fix Caption", size=10.5, font_role="body_bold", color=_deep(c, shade=True), spacing=1.2, max_lines=1,
                     fit=False, autofit=False, balance=False)
    # ---- motion: the stages in reading order, the line drawn through its dots, then the fixes
    for i, (no, nm, dg, mw) in enumerate(heads):
        m.add(no, "fade", "after" if i == 0 else "with", delay=0 if i == 0 else i * 110, dur=300)
        m.add(nm, "float_up", "with", delay=i * 110, dur=420, level="subtle")
        m.add(dg, "fade", "with", delay=i * 110 + 120, dur=420)
    for j, sr in enumerate(seps):
        m.add(sr, "fade", "with", delay=200 + j * 110, dur=400)
    m.add(plate, "fade", "after", dur=420)
    m.add(glow, "fade", "with", delay=100, dur=500)
    for k, piece in enumerate(mid):
        m.add(piece, "wipe", "with", direction="left", delay=120 + k * 60, dur=500)
    run = 300 * n + 300
    m.add(line_el, "wipe", "after", direction="left", dur=run, level="subtle")
    for i, (dot, core) in enumerate(dots):
        at = int(run * (pts[i][0] - L) / CW)
        m.add(dot, "zoom_fade", "with", delay=max(0, at - 120), dur=320, scale_from=0.3, level="subtle")
        m.add(core, "zoom_fade", "with", delay=max(0, at - 60), dur=280, scale_from=0.3)
        m.add(labels[i] or heads[i][3], "fade", "with", delay=at + 80, dur=320)
    for j, (i, card, txt, ln) in enumerate(cards):
        m.add(ln, "wipe", "after" if j == 0 else "with", direction="top", delay=0 if j == 0 else j * 140, dur=300)
        if j == 0:
            m.add(cap, "fade", "with", delay=160, dur=300)
        m.add(card, "float_up", "with", delay=j * 140 + 160, dur=420, level="subtle")
        m.add(txt, "fade", "with", delay=j * 140 + 280, dur=360)
    living.packets(c, m, path, name="Mood Run", color=lit_c, size=0.1, speed=1.4, rest=1500, tail=2, delay=600, t0=0.42,
                   avoid=p["boxes"])
    if lowest is not None:
        living.halo(c, m, dots[lowest][0], color=lit_c, pad=0.07, delay=400)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ customer_journey: stages
_CS_TIERS = ((20, 16, 16), (19, 15.5, 15), (18, 15, 14.5), (17, 14.5, 14), (16, 14, 13.5), (15, 13.5, 13), (15, 13, 13))
CS_GAP = 0.2
CS_PAD = 0.18
RING_D = 0.38
MSP = 0.17                          # between the five marks of a mood meter
MD = 0.14                           # each mark, the lit one too: a five-point scale, not a knob on a track (2.0 review)
FIX_LABW = 1.55                     # the strip's label column


def _meter_inline(spec: dict, tw: float) -> bool:
    """Whether every mood word fits beside its meter (else each sits under it)."""
    widest = max(_one_line(_word(spec, f"m{k}"), "body_semibold", 12.5) for k in range(-2, 3))
    return 4 * MSP + MD + 0.12 + widest + 0.04 <= tw


def _meter_h(meter: bool, inline: bool = True) -> float:
    return 0.0 if not meter else (0.26 if inline else 0.26 + 0.06 + _line(12.5) + 0.02)


def _cs_plan(spec: dict) -> dict | None:
    stages = _journey(spec)
    n = len(stages)
    if not 3 <= n <= 6:
        return None
    has = [st["feeling"] is not None for st in stages]
    if any(has) and not all(has):
        return None                                   # a meter on some cards and not others reads as missing data
    meter = all(has)
    fixes = [i for i, st in enumerate(stages) if st["fix"]]
    floor, top = _floor(spec), TOP - 0.05
    cw = (CW - (n - 1) * CS_GAP) / n
    tw = cw - 2 * CS_PAD
    nf = len(fixes)
    fw = (CW - 0.5 - FIX_LABW - (nf - 1) * 0.36) / nf if nf else 0.0
    inline = _meter_inline(spec, tw)
    for npt, dpt, fpt in _CS_TIERS:
        nhs = [_fit(st["stage"], "body_semibold", npt, tw, 2, 1.05) for st in stages]
        dhs = [_fit(st["doing"], "body", dpt, tw, 7) if st["doing"] else 0.0 for st in stages]
        fhs = [_fit(stages[i]["fix"], "body", fpt, fw - 0.34 - 0.14, 4, 1.12) for i in fixes]
        if None in nhs or None in dhs or None in fhs:
            continue
        nh, dh = max(nhs), max(dhs)
        need = CS_PAD + RING_D + 0.12 + nh + (0.1 + dh if dh else 0.0) + (0.14 + _meter_h(meter, inline) if meter else 0.0) \
            + CS_PAD
        sh = (0.2 + max(max(fhs), 0.34) + 0.2) if fixes else 0.0
        ch = floor - top - (sh + 0.2 if fixes else 0.0)
        if need <= ch:
            return {"stages": stages, "n": n, "cw": cw, "tw": tw, "tier": (npt, dpt, fpt), "nh": nh, "dh": dh, "ch": ch,
                    "sh": sh, "fixes": fixes, "fw": fw, "meter": meter, "inline": inline, "top": top, "floor": floor}
    return None


@form("customer_journey", "stages", original="curve", fits=lambda s: _cs_plan(s) is not None)
def customer_journey_stages(spec: dict, ctx: Ctx):
    """A card per stage, numbered, with what the person does there and a small mood meter at its foot (five marks
    from Frustrated to Delighted, theirs lit and named); what we fix runs along a lit strip at the foot, each fix
    tagged with its stage's number. For a slide where the stages carry more words than the mood line can."""
    p = _cs_plan(spec)
    if p is None:
        return hand_back("customer_journey", spec, ctx, "customer_journey 'stages' needs three to six stages whose "
                         "words fit a card, and a feeling on every stage or on none; drawn as the curve")
    rec = ctx.deck.add("customer_journey", "Title Only")
    rec.meta["variant"] = "stages"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    stages, n, cw, tw, top, ch = p["stages"], p["n"], p["cw"], p["tw"], p["top"], p["ch"]
    npt, dpt, fpt = p["tier"]
    lit_c = _lit(c)
    lowest = min(range(n), key=lambda i: (stages[i]["feeling"], i)) if p["meter"] else None
    cards = []
    for i, st in enumerate(stages):
        x = L + i * (cw + CS_GAP)
        card = c.panel(x, top, cw, ch, name=f"Stage {i + 1}")
        on = {"container": card.id}
        tx, y = x + CS_PAD, top + CS_PAD
        ring = [c.shape("donut", tx, y, RING_D, RING_D, name=f"Stage {i + 1} Ring", role="diagram", fill=lit_c,
                        adj={"adj": 8000}, overlap_ok=True, container=card.id)]
        num = c.text(tx, y, RING_D, RING_D, str(i + 1), name=f"Stage {i + 1} Number", size=13, font_role="body_bold",
                     color=c.accent_text, align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False,
                     balance=False, **on)
        y += RING_D + 0.12
        nm = _cell(c, tx, y, tw, p["nh"] + 0.03, st["stage"], name=f"Stage {i + 1} Name", size=npt, min_size=npt,
                   font_role="body_semibold", line_spacing=1.05, max_lines=2, fit=False, autofit=False, **on)
        y += p["nh"] + 0.1
        dg = _cell(c, tx, y, tw, p["dh"] + 0.05, st["doing"], name=f"Stage {i + 1} Doing", size=dpt, min_size=dpt,
                   color=c.s["text_secondary"], max_lines=7, fit=False, autofit=False, **on) if st["doing"] else None
        meter = []
        if p["meter"]:
            my = top + ch - CS_PAD - _meter_h(True, p["inline"])
            sp = MSP
            f = int(round(stages[i]["feeling"]))
            cy = my + 0.13
            track = _rule(c, tx + MD / 2, cy, 4 * sp, name=f"Stage {i + 1} Mood Track", alpha=40, container=card.id)
            meter.append(track)
            for k in range(5):
                mx = tx + MD / 2 + k * sp
                if k - 2 == f:
                    meter.append(c.shape("ellipse", mx - MD / 2, cy - MD / 2, MD, MD, name=f"Stage {i + 1} Mood Mark",
                                         role="diagram", fill=lit_c, overlap_ok=True, descr=_mood_word(spec, f),
                                         effects_raw=fx.effects(fx.glow(lit_c, 4, 35)) if c.dark else None, **on))
                else:
                    meter.append(c.shape("donut", mx - MD / 2, cy - MD / 2, MD, MD, name=f"Stage {i + 1} Mood {k + 1}",
                                         role="diagram", fill=c.s["text_muted"], adj={"adj": 14000}, overlap_ok=True, **on))
            wx = tx + 4 * sp + MD + 0.12 if p["inline"] else tx
            wy = cy - _line(12.5) / 2 - 0.02 if p["inline"] else my + 0.32
            meter.append(c.text(wx, wy, tx + tw - wx, _line(12.5) + 0.04, _mood_word(spec, f), name=f"Stage {i + 1} Mood",
                                size=12.5, font_role="body_semibold",
                                color=c.accent_text if i == lowest else c.s["text_secondary"], max_lines=1, fit=False,
                                autofit=False, balance=False, **on))
        cards.append((card, ring, num, nm, dg, meter))
    # ---- what we fix: one lit strip along the foot, each fix tagged with its stage
    strip, items = None, []
    if p["fixes"]:
        sy = top + ch + 0.2
        strip = feature_panel(c, L, sy, CW, p["sh"], name="Fixes")
        on = {"container": strip.id}
        lab = c.text(L + 0.25, sy + 0.2, FIX_LABW - 0.2, 0.44, _word(spec, "fix").upper(), name="Fixes Label",
                     size=10.5, font_role="body_bold", color=WHITE, spacing=1.4, max_lines=2, fit=False, autofit=False,
                     balance=False, **on)
        items.append([lab])
        for j, i in enumerate(p["fixes"]):
            fx0 = L + 0.25 + FIX_LABW + j * (p["fw"] + 0.36)
            fy = sy + 0.2
            tag = c.shape("donut", fx0, fy, 0.34, 0.34, name=f"Fix {j + 1} Tag", role="diagram", fill=WHITE,
                          adj={"adj": 9000}, overlap_ok=True, **on)
            tno = c.text(fx0, fy, 0.34, 0.34, str(i + 1), name=f"Fix {j + 1} Stage", size=11, font_role="body_bold",
                         color=WHITE, align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False, **on)
            txt = _cell(c, fx0 + 0.34 + 0.14, fy + 0.17 - _mid(fpt, 1.12), p["fw"] - 0.48, p["sh"] - (fy - sy) - 0.14,
                        stages[i]["fix"], name=f"Fix {j + 1}", size=fpt, min_size=fpt, color=WHITE, line_spacing=1.12,
                        max_lines=4, fit=False, autofit=False, **on)
            items.append([tag, tno, txt])
    # ---- motion: the cards left to right, their meters settling, then the strip and its fixes
    for i, (card, ring, num, nm, dg, meter) in enumerate(cards):
        m.add(card, "float_up", "after" if i == 0 else "with", delay=0 if i == 0 else i * 120, dur=420, level="subtle")
        for e in ring:
            m.add(e, "zoom_fade", "with", delay=i * 120 + 120, dur=340, scale_from=0.5)
        m.add(num, "fade", "with", delay=i * 120 + 160, dur=300)
        m.add(nm, "fade", "with", delay=i * 120 + 180, dur=360, level="subtle")
        m.add(dg, "fade", "with", delay=i * 120 + 240, dur=380)
    for i, (*_, meter) in enumerate(cards):
        for k, e in enumerate(meter):
            m.add(e, "wipe" if k == 0 else "fade", "after" if (i == 0 and k == 0) else "with", direction="left",
                  delay=i * 90 + (0 if k == 0 else 100 + k * 25), dur=320)
    if strip is not None:
        m.add(strip, "float_up", "after", dur=460, level="subtle")
        for j, els in enumerate(items):
            for e in els:
                m.add(e, "fade", "with", delay=120 + j * 140, dur=340, level="subtle" if e.name.startswith("Fix") else "standard")
    if lowest is not None:
        mk = next(e for e in cards[lowest][5] if e.name.endswith("Mood Mark"))
        living.halo(c, m, mk, color=lit_c, pad=0.06, delay=300)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== voices
_QUOTES = "\"'“”‘’«» "


def _voices(spec: dict) -> list[dict]:
    out = []
    for v in spec.get("voices") or []:
        if isinstance(v, str):
            v = {"quote": v}
        if not isinstance(v, dict):
            continue
        q = _str(v.get("quote") or v.get("text") or v.get("said")).strip(_QUOTES)
        if not q:
            continue
        out.append({"quote": q, "name": _str(v.get("name") or v.get("who")), "role": _str(v.get("role") or v.get("title")),
                    "highlight": bool(v.get("highlight") or v.get("lit") or v.get("primary"))})
    return out


def _lit_index(items: list[dict]) -> int:
    return next((i for i, v in enumerate(items) if v.get("highlight") or v.get("primary")), 0)


def _attr_h(v: dict, npt: float, rpt: float, w: float) -> float | None:
    nh = _fit(v["name"], "body_semibold", npt, w, 2, 1.05) if v["name"] else 0.0
    rh = _fit(v["role"], "body", rpt, w, 2, 1.05) if v["role"] else 0.0
    if nh is None or rh is None:
        return None
    return nh + (0.03 + rh if v["role"] else 0.0)


# ------------------------------------------------------------------ voices: wall
_VW_TIERS = (22, 20, 18, 17, 16, 15, 14, 13)


def _foot(v: dict, npt: float, rpt: float, w: float) -> dict | None:
    """Who said it: name and role on one line when both fit, else the role under the name."""
    if not (v["name"] or v["role"]):
        return {"inline": False, "nh": 0.0, "rh": 0.0, "h": 0.0, "nw": 0.0}
    nw = _one_line(v["name"], "body_semibold", npt) + 0.04 if v["name"] else 0.0
    if v["name"] and v["role"] and nw + 0.16 + _one_line(v["role"], "body", rpt) + 0.04 <= w:
        return {"inline": True, "nh": _line(npt, 1.05), "rh": _line(rpt, 1.05), "h": _line(npt, 1.05), "nw": nw}
    nh = _fit(v["name"], "body_semibold", npt, w, 2, 1.05) if v["name"] else 0.0
    rh = _fit(v["role"], "body", rpt, w, 2, 1.05) if v["role"] else 0.0
    if nh is None or rh is None:
        return None
    return {"inline": False, "nh": nh, "rh": rh, "h": nh + (0.03 + rh if v["role"] and v["name"] else rh), "nw": nw}
VW_GAP = 0.2
VW_PAD = 0.26


def _vw_columns(n: int, lit: int) -> tuple[list[list[int]], list[float]]:
    """Which voice goes in which column, top to bottom, and the columns' widths in parts: the lit voice takes the
    first or the middle column, every other column holds one or two."""
    rest = [i for i in range(n) if i != lit]
    if n == 2:
        return [[lit], rest], [1.25, 1.0]
    if n == 3:
        return [[lit], rest], [1.15, 1.0]
    if n == 4:
        return [[lit, rest[0]], rest[1:]], [1.0, 1.0]
    if n == 5:
        return [rest[:2], [lit], rest[2:]], [1.0, 1.12, 1.0]
    return [rest[:2], [lit, rest[2]], rest[3:]], [1.0, 1.08, 1.0]


def _vw_card(v: dict, pt: float, lit: bool, w: float, boost: float = 4) -> dict | None:
    """One quote card's measure at `pt`: the hung quote mark, the quote, the speaker at the foot."""
    qpt = pt + (boost if lit else 0)
    mw = 0.5 if lit else 0.42
    qw = w - 2 * VW_PAD - mw
    qh = _fit(v["quote"], "body", qpt, qw, 12, 1.18)
    ft = _foot(v, 15 if lit else 14, 13 if lit else 12.5, qw)
    if qh is None or ft is None:
        return None
    foot = (0.2 + ft["h"]) if ft["h"] else 0.0
    return {"qpt": qpt, "mw": mw, "qw": qw, "qh": qh, "ah": ft["h"], "ft": ft, "need": VW_PAD + qh + foot + VW_PAD}


def _vw_plan(spec: dict, force: bool = False) -> dict | None:
    voices = _voices(spec)[:6]
    n = len(voices)
    if n < 2:
        return None
    lit = _lit_index(voices)
    cols, parts = _vw_columns(n, lit)
    floor, top = _floor(spec), TOP - 0.05
    H = floor - top
    unit = (CW - (len(cols) - 1) * VW_GAP) / sum(parts)
    widths = [unit * p_ for p_ in parts]
    for pt, boost in [(t, 4 if n <= 4 else 2) for t in _VW_TIERS] + ([(12.5, 2), (12, 2), (12, 0)] if force else []):
        meas, ok = {}, True
        for ci, col in enumerate(cols):
            for i in col:
                meas[i] = _vw_card(voices[i], pt, i == lit, widths[ci], boost)
                if meas[i] is None:
                    ok = False
            if ok and sum(meas[i]["need"] for i in col) + VW_GAP * (len(col) - 1) > H:
                ok = False
            if not ok:
                break
        if not ok:
            continue
        # heights: each column fills the wall; where a column holds two, the break moves off its neighbours' breaks
        boxes, breaks = {}, []
        x = L
        for ci, col in enumerate(cols):
            w = widths[ci]
            if len(col) == 1:
                off = 0.5 if (n == 2 and ci == 1) else 0.0     # two voices: the second card set lower, so they stagger
                boxes[col[0]] = (x, top + off, w, H - off)
                breaks.append(None)
            else:
                a, b = col
                ha, hb = meas[a]["need"], meas[b]["need"]
                extra = max(0.0, H - VW_GAP - ha - hb)
                cut = ha + extra * ha / (ha + hb)
                near = [bk for bk in breaks[-1:] if bk is not None]
                for bk in near:
                    if abs(cut - bk) < 0.55:
                        up, down = cut - ha, (H - VW_GAP - hb) - cut     # how far it can move each way
                        want = 0.55 - abs(cut - bk)
                        if (cut >= bk and down >= want) or up < want:
                            cut += min(down, want)
                        else:
                            cut -= min(up, want)
                boxes[a] = (x, top, w, cut)
                boxes[b] = (x, top + cut + VW_GAP, w, H - cut - VW_GAP)
                breaks.append(cut)
            x += w + VW_GAP
        return {"voices": voices, "lit": lit, "pt": pt, "meas": meas, "boxes": boxes, "cols": cols}
    return None


def _say_who(c, v: dict, ft: dict, x: float, y: float, w: float, pts: tuple, hot: bool, label: str, container,
             align: str = "l") -> list:
    """The speaker's name and role as `_foot` measured them: side by side, or the role under the name."""
    npt, rpt = pts
    out = []
    col, sec = (WHITE, WHITE) if hot else (c.s["text"], c.s["text_secondary"])
    if ft["inline"]:
        rw = _one_line(v["role"], "body", rpt) + 0.04
        x0 = x if align == "l" else x + (w - ft["nw"] - 0.16 - rw) / 2
        out.append(_cell(c, x0, y, ft["nw"], ft["nh"] + 0.03, v["name"], name=f"{label} Name", size=npt, min_size=npt,
                         font_role="body_semibold", line_spacing=1.05, color=col, max_lines=1, fit=False, autofit=False,
                         balance=False, container=container))
        out.append(_cell(c, x0 + ft["nw"] + 0.16, y + _line(npt, 1.05) - _line(rpt, 1.05), rw, ft["rh"] + 0.03, v["role"],
                         name=f"{label} Role", size=rpt, min_size=rpt, line_spacing=1.05, color=sec, max_lines=1,
                         fit=False, autofit=False, balance=False, container=container))
        return out
    if v["name"]:
        out.append(_cell(c, x, y, w, ft["nh"] + 0.03, v["name"], name=f"{label} Name", size=npt, min_size=npt,
                         font_role="body_semibold", line_spacing=1.05, color=col, align=align, fit=False, autofit=False,
                         container=container))
    if v["role"]:
        out.append(_cell(c, x, y + (ft["nh"] + 0.03 if v["name"] else 0.0), w, ft["rh"] + 0.03, v["role"],
                         name=f"{label} Role", size=rpt, min_size=rpt, line_spacing=1.05, color=sec, align=align,
                         fit=False, autofit=False, container=container))
    return out


@kind("voices", group="proof",
      purpose="What people said in their own words: a few short quotes from customers, users or the team, each with "
              "who said it, one of them lit.",
      use_when="Letting customers, users, analysts or the team speak for a point: interview findings, pilot feedback, "
               "what the help desk heard after the change.",
      required=["headline", "voices"], optional=["kicker", "source"],
      limits={"voices": [2, 6], "quote_words": 18, "name_words": 4, "role_words": 6},
      motion="The lit quote lands first, then the others settle into the wall around it, column by column.",
      original="wall", signature={"voices"}, aliases=("quotes", "testimonials", "quote_wall", "what_they_said"))
def voices(spec: dict, ctx: Ctx):
    """A masonry wall of quote cards of differing heights: every card a quote under a hung quote mark with its
    speaker at the foot; the highlighted voice (or the first) on the lit card in larger type."""
    clamp_items(spec.get("voices") or [], 2, 6, ctx, "voices.voices")
    p = _vw_plan(spec) or _vw_plan(spec, force=True)
    rec = ctx.deck.add("voices", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if p is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: voices: give two to six quotes")
        source_line(rec, spec.get("source"))
        return rec
    if p["pt"] < 12.5:
        ctx.warnings.append(f"slide {ctx.slide_no}: voices: the quotes are too long for the wall; cut them to the "
                            "sentence that matters")
    vs, lit = p["voices"], p["lit"]
    made = {}
    for i, v in enumerate(vs):
        x, y, w, h = p["boxes"][i]
        me = p["meas"][i]
        hot = i == lit
        card = feature_panel(c, x, y, w, h, name=f"Voice {i + 1}") if hot else c.panel(x, y, w, h, name=f"Voice {i + 1}")
        on = {"container": card.id}
        mark = c.text(x + VW_PAD - 0.05, y + VW_PAD - 0.12, me["mw"], 0.66 if hot else 0.56, "“",
                      name=f"Voice {i + 1} Mark", size=44 if hot else 36, font_role="headline",
                      color=WHITE if hot else c.accent_text, max_lines=1, fit=False, autofit=False, balance=False,
                      line_spacing=0.9, **on)
        qx = x + VW_PAD + me["mw"]
        quote = _cell(c, qx, y + VW_PAD, me["qw"], me["qh"] + 0.05, v["quote"], name=f"Voice {i + 1} Quote",
                      size=me["qpt"], min_size=me["qpt"], line_spacing=1.18, color=WHITE if hot else c.s["text"],
                      fit=False, autofit=False, **on)
        foot = _say_who(c, v, me["ft"], qx, y + h - VW_PAD - me["ah"], me["qw"], (15, 13) if hot else (14, 12.5),
                        hot, f"Voice {i + 1}", card.id)
        made[i] = (card, mark, quote, foot)
    # ---- motion: the lit voice first, then the wall column by column
    order = [lit] + [i for col in p["cols"] for i in col if i != lit]
    for j, i in enumerate(order):
        card, mark, quote, foot = made[i]
        dl = 0 if j == 0 else (j - 1) * 150
        trig = "after" if j <= 1 else "with"
        if j == 0:
            m.add(card, "zoom_fade", "after", dur=520, scale_from=0.94, level="subtle")
        else:
            m.add(card, "float_up", trig, delay=0 if j == 1 else dl, dur=440, level="subtle")
        m.add(mark, "zoom_fade", "with", delay=(0 if j <= 1 else dl) + 140, dur=360, scale_from=0.4)
        m.add(quote, "fade", "with", delay=(0 if j <= 1 else dl) + 200, dur=460, level="subtle")
        for e in foot:
            m.add(e, "fade", "with", delay=(0 if j <= 1 else dl) + 320, dur=360)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ voices: strip
_VS_TIERS = (24, 22, 20, 19, 18, 17, 16, 15, 14, 13)
VS_GAP = 0.24
TAILH = 0.42                       # from a bubble's foot to the line its tail points at


def _vs_plan(spec: dict) -> dict | None:
    vs = _voices(spec)
    n = len(vs)
    if not 2 <= n <= 6:
        return None
    floor, top = _floor(spec), TOP - 0.05
    cw = (CW - (n - 1) * VS_GAP) / n
    pad = 0.24 if n <= 4 else 0.18
    qw = cw - 2 * pad
    ahs = [_attr_h(v, 15, 13, cw - 0.1) for v in vs]
    if None in ahs:
        return None
    ah = max(ahs)
    if not ah:
        return None                                   # names along the line are the point of this layout
    line_y = floor - ah - 0.3
    room = line_y - 0.1 - TAILH - top
    for pt in _VS_TIERS:
        qhs = [_fit(v["quote"], "body", pt, qw, 12, 1.18) for v in vs]
        if None in qhs:
            continue
        mh = 0.4 if pt >= 18 else 0.34 if pt >= 15 else 0.3
        hs = [pad + mh + qh + pad for qh in qhs]
        if max(hs) <= room:
            return {"voices": vs, "n": n, "cw": cw, "qw": qw, "pad": pad, "pt": pt, "mh": mh, "hs": hs, "qhs": qhs,
                    "line_y": line_y, "ah": ah, "lit": _lit_index(vs), "top": top}
    return None


def _speech(c, x: float, y: float, w: float, h: float, tip: tuple[float, float], *, name: str, lit: bool):
    """A speech card as one native shape whose tail runs down to `tip`; the lit one carries the feature light."""
    r = min(c.radius(), 0.15 * h)
    adj = {"adj1": int((tip[0] - (x + w / 2)) / w * 100000), "adj2": int((tip[1] - (y + h / 2)) / h * 100000),
           "adj3": int(min(50000, r / min(w, h) * 100000))}
    prst = "wedgeRoundRectCallout"
    if lit:
        g = c.s["brand"]
        if c.dark:
            fill = fx.radial([(g, 0, 95), ("005543", 52, 92), ("003E34", 100, 90)], 90, 95)
            line = (f'<a:ln w="9525"><a:gradFill><a:gsLst><a:gs pos="0">{fx.tint(c.s["accent"], alpha=70)}</a:gs>'
                    f'<a:gs pos="100000">{fx.tint(g, alpha=20)}</a:gs></a:gsLst><a:lin ang="2700000" scaled="0"/>'
                    f'</a:gradFill></a:ln>')
            eff = fx.effects(fx.shadow("md"))
        else:
            fill, line, eff = fx.linear([("128461", 0, None), ("006F53", 100, None)], 45), NOLINE, \
                fx.effects(fx.shadow("md", "002C28"))
        el = c.shape(prst, x, y, w, h, name=name, role="panel", adj=adj, fill_raw=fill, line_raw=line, effects_raw=eff)
        el.fill = "005543" if c.dark else "006F53"
        el.meta["material"] = "feature"
        return el
    el = c.panel(x, y, w, h, name=name, prst=prst, adj=adj)
    if "material" not in el.meta:
        c.remove(el)
        el = c.shape(prst, x, y, w, h, name=name, role="panel", adj=adj, fill_raw=fx.shade_fill(c.s["panel"]),
                     line_raw=fx.rim_line(c.dark, 0.75), effects_raw=fx.depth(w, h, c.dark))
        el.fill = c.s["panel"]
    return el


@form("voices", "strip", original="wall", fits=lambda s: _vs_plan(s) is not None)
def voices_strip(spec: dict, ctx: Ctx):
    """A row of speech cards of one height standing on a lit line, each tail pointing down to its speaker's name
    under the line; the highlighted voice (or the first) lit. For a few short quotes heard side by side."""
    p = _vs_plan(spec)
    if p is None:
        return hand_back("voices", spec, ctx, "voices 'strip' needs two to six quotes short enough for a row, each "
                         "with who said it; drawn as the wall")
    rec = ctx.deck.add("voices", "Title Only")
    rec.meta["variant"] = "strip"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    vs, n, cw, pad, ly = p["voices"], p["n"], p["cw"], p["pad"], p["line_y"]
    lit_c = _lit(c)
    xs = [L + i * (cw + VS_GAP) for i in range(n)]
    cxs = [x + cw / 2 for x in xs]
    # ---- the line the voices stand on, a marker under each speaker
    line_el = living.link(c, living.Path.line((cxs[0], ly), (cxs[-1], ly)), name="Voices Line", color=lit_c, width=1.6,
                          lit=True)
    marks, names, bubbles = [], [], []
    for i, v in enumerate(vs):
        marks.append(c.shape("donut", cxs[i] - 0.11, ly - 0.11, 0.22, 0.22, name=f"Voice {i + 1} Marker", role="diagram",
                             fill=lit_c, adj={"adj": 24000}, overlap_ok=True))
        foot = []
        nh = _fit(v["name"], "body_semibold", 15, cw - 0.1, 2, 1.05) if v["name"] else 0.0
        if v["name"]:
            foot.append(_cell(c, xs[i] + 0.05, ly + 0.24, cw - 0.1, nh + 0.03, v["name"], name=f"Voice {i + 1} Name",
                              size=15, min_size=15, font_role="body_semibold", align="ctr", line_spacing=1.05, fit=False,
                              autofit=False))
        if v["role"]:
            rh = _fit(v["role"], "body", 13, cw - 0.1, 2, 1.05)
            foot.append(_cell(c, xs[i] + 0.05, ly + 0.24 + (nh + 0.03 if v["name"] else 0.0), cw - 0.1, rh + 0.03,
                              v["role"], name=f"Voice {i + 1} Role", size=13, min_size=13, align="ctr",
                              color=c.s["text_secondary"], line_spacing=1.05, fit=False, autofit=False))
        names.append(foot)
    h = max(p["hs"])                  # one height for every card (the 2.0 review: tops that stepped with the length
    for i, v in enumerate(vs):        # of each quote made a skyline that looked accidental)
        hot = i == p["lit"]
        y = ly - TAILH - h
        b = _speech(c, xs[i], y, cw, h, (cxs[i], ly - 0.14), name=f"Voice {i + 1}", lit=hot)
        on = {"container": b.id}
        mk = c.text(xs[i] + pad - 0.03, y + pad - 0.1, 0.5, p["mh"] + 0.06, "“", name=f"Voice {i + 1} Mark",
                    size=30 if p["mh"] > 0.36 else 26 if p["mh"] > 0.32 else 22, font_role="headline", color=WHITE if hot else c.accent_text,
                    max_lines=1, fit=False, autofit=False, balance=False, line_spacing=0.9, **on)
        q = _cell(c, xs[i] + pad, y + pad + p["mh"], p["qw"], p["qhs"][i] + 0.05, v["quote"], name=f"Voice {i + 1} Quote",
                  size=p["pt"], min_size=p["pt"], line_spacing=1.18, color=WHITE if hot else c.s["text"], fit=False,
                  autofit=False, **on)
        bubbles.append((b, mk, q))
    # ---- motion: the line draws, each speaker lands on it, then what they said rises over them
    m.add(line_el, "wipe", "after", direction="left", dur=600 + 120 * n, level="subtle")
    for i in range(n):
        m.add(marks[i], "zoom_fade", "with", delay=int((600 + 120 * n) * i / max(1, n - 1)) - 80 if i else 0, dur=300,
              scale_from=0.3)
        for e in names[i]:
            m.add(e, "fade", "with", delay=(int((600 + 120 * n) * i / max(1, n - 1)) if i else 0) + 60, dur=340)
    for i, (b, mk, q) in enumerate(bubbles):
        m.add(b, "float_up", "after" if i == 0 else "with", delay=0 if i == 0 else i * 170, dur=440, level="subtle")
        m.add(mk, "fade", "with", delay=i * 170 + 140, dur=300)
        m.add(q, "fade", "with", delay=i * 170 + 200, dur=420, level="subtle")
    avoid = [(mk_.x - 0.05, mk_.y - 0.05, mk_.x + mk_.w + 0.05, mk_.y + mk_.h + 0.05) for mk_ in marks]
    if cxs[-1] - cxs[0] > 1.2:
        living.packets(c, m, living.Path.line((cxs[0], ly), (cxs[-1], ly)), name="Voices Run", color=lit_c, size=0.1,
                       speed=1.6, rest=1500, tail=2, delay=500, t0=0.5, avoid=avoid)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== contacts
def _contacts(spec: dict) -> list[dict]:
    out = []
    for p in spec.get("contacts") or []:
        if not isinstance(p, dict) or not _str(p.get("name")):
            continue
        out.append({"name": _str(p["name"]), "role": _str(p.get("role") or p.get("title")),
                    "for": _str(p.get("for") or p.get("ask_about") or p.get("about")),
                    "email": _str(p.get("email")), "phone": _str(p.get("phone")),
                    "primary": bool(p.get("primary") or p.get("highlight") or p.get("lit"))})
    return out


def _details(p: dict) -> list[str]:
    return [v for v in (p["email"], p["phone"]) if v]


def _monogram(c, cx: float, cy: float, d: float, name: str, *, label: str, container: int | None, lit: bool) -> list:
    """A Ring around a person's initials: the brand mark standing in for a portrait we do not have."""
    col = WHITE if lit else _lit(c)
    t = 0.07 if d >= 1.0 else 0.1
    ring = c.ring(cx, cy, d, name=f"{label} Ring", kind="foundational", color=col, role="diagram", thickness=t)
    for e in ring:
        e.container = container
    pt = max(10.5, min(44.0, 30 * d * (1 - 2 * t)))
    ini = c.text(cx - d / 2, cy - d / 2, d, d, _initials(name), name=f"{label} Initials", size=pt, font_role="headline",
                 color=WHITE if lit else c.accent_text, align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False,
                 balance=False, spacing=0.4, container=container)
    return ring + [ini]


# ------------------------------------------------------------------ contacts: cards
_CC_TIERS = ((24, 16, 15), (22, 15.5, 15), (20, 15, 14.5), (19, 14.5, 14), (18, 14, 14), (17, 13.5, 13.5), (16, 13, 13),
             (15, 13, 13))
CC_GAP = 0.22
CC_PAD = 0.26
CC_SPAD = 0.22                      # a card's side margin on the two-row wall, where the width is shared by three
CC_SD = 0.46                        # the Ring beside a name on the two-row wall


def _detail_pt(p: dict, dpt: float, w: float) -> float | None:
    """The largest size, from the tier's down to 12pt, at which each detail (an address, a number) keeps one line."""
    for pt in sorted({dpt, *[q / 2 for q in range(24, int(dpt * 2))]}, reverse=True):
        if all(_fit(v, "body", pt, w, 1) is not None for v in _details(p)):
            return pt
    return None


def _cc_text(p: dict, tier, w: float, spec: dict, lead: float = 0.0) -> dict | None:
    """One contact's words at a type size, `w` wide: name, role, what to ask them about, how to reach them."""
    npt, bpt, dpt = tier
    dpt = _detail_pt(p, dpt, w)
    if dpt is None:
        return None
    nh = _fit(p["name"], "body_semibold", npt, w, 2, 1.05)
    rh = _fit(p["role"], "body", bpt, w, 2, 1.1) if p["role"] else 0.0
    fh = _fit(p["for"], "body", bpt, w, 4, 1.12) if p["for"] else 0.0
    dh = [_fit(v, "body", dpt, w, 1) for v in _details(p)]
    if nh is None or rh is None or fh is None or None in dh:
        return None
    top_h = nh + (0.04 + rh if p["role"] else 0.0) + ((0.18 + 0.22 + 0.04 + fh) if p["for"] else 0.0)
    det_h = sum(dh) + 0.05 * max(0, len(dh) - 1)
    return {"nh": nh, "rh": rh, "fh": fh, "dh": dh, "top_h": top_h, "det_h": det_h, "dpt": dpt, "lines": _details(p),
            "need": top_h + ((0.26 + det_h) if dh else 0.0)}


def _cc_side(p: dict, tier, w: float, spec: dict) -> dict | None:
    """A contact on a card of the two-row wall: the Ring and the name and role side by side, then what to ask them
    about (the label set in its line), then how to reach them, the address and the number each on its own line on
    every card (an address that fitted beside its number on one card and not on the next read as a slip)."""
    npt, bpt, dpt = tier
    d = CC_SD
    hw = w - 2 * CC_SPAD - d - 0.14
    bw = w - 2 * CC_SPAD
    nh = _fit(p["name"], "body_semibold", npt, hw, 1, 1.05)
    rh = _fit(p["role"], "body", bpt, hw, 2, 1.05) if p["role"] else 0.0
    fh = _fit(f"{_word(spec, 'for')}: {p['for']}", "body", bpt, bw, 3, 1.12) if p["for"] else 0.0
    if nh is None or rh is None or fh is None:
        return None
    lines, dp = _details(p), _detail_pt(p, dpt, bw)
    if dp is None:
        return None
    dh = [_fit(v, "body", dp, bw, 1) for v in lines]
    nb = nh + (0.03 + rh if p["role"] else 0.0)
    hh = max(d, nb)
    det_h = sum(dh) + 0.03 * max(0, len(dh) - 1)
    return {"d": d, "hw": hw, "nh": nh, "rh": rh, "nb": nb, "fh": fh, "dh": dh, "hh": hh, "det_h": det_h, "dpt": dp,
            "lines": lines, "need": hh + ((0.08 + fh) if p["for"] else 0.0) + ((0.12 + det_h) if dh else 0.0)}


def _cc_grid(out: list[dict], people: list[dict], cells, shape: str) -> dict | None:
    """The lines every card shares, so names, 'Ask about' and the details sit level across a row whatever each
    card holds (the 2.0 review: cards centred on their own content set them on different baselines). None when the
    cards cannot all take the shared lines."""
    if shape == "wide":
        return {}
    h = cells[0][3]
    roles, asks = any(p_["role"] for p_ in people), any(p_["for"] for p_ in people)
    dets = any(o["dh"] for o in out)
    if shape == "tall":
        g = {"nh": max(o["nh"] for o in out), "rh": max(o["rh"] for o in out), "fh": max(o["fh"] for o in out),
             "det_h": max(o["det_h"] for o in out)}
        need = g["nh"] + (0.04 + g["rh"] if roles else 0.0) + ((0.18 + 0.22 + 0.04 + g["fh"]) if asks else 0.0) + \
            ((0.26 + g["det_h"]) if dets else 0.0)
        return g if CC_PAD + out[0]["d"] + 0.2 + need + CC_PAD <= h else None
    rows = []
    for r in range(0, len(out), 3):
        row = out[r:r + 3]
        g = {"hh": max(o["hh"] for o in row), "nb": max(o["nb"] for o in row), "fh": max(o["fh"] for o in row),
             "det_h": max(o["det_h"] for o in row)}
        g["need"] = g["hh"] + ((0.08 + g["fh"]) if asks else 0.0) + ((0.12 + g["det_h"]) if dets else 0.0)
        if 2 * 0.12 + g["need"] > h:
            return None
        rows.append(g)
    most = max(g["need"] for g in rows)
    return {"rows": rows, "pad": CC_PAD if h - most >= 2 * CC_PAD else (h - most) / 2}


def _cc_plan(spec: dict, force: bool = False) -> dict | None:
    people = _contacts(spec)[:6]
    n = len(people)
    if n < 1:
        return None
    floor, top = _floor(spec), TOP - 0.05
    H = floor - top
    lit = _lit_index(people)
    if n == 1:
        cells, shape = [(L, top, CW, H)], "wide"
    elif n <= 5:
        cw = (CW - (n - 1) * CC_GAP) / n
        cells, shape = [(L + i * (cw + CC_GAP), top, cw, H) for i in range(n)], "tall"
    else:
        cw, ch = (CW - 2 * CC_GAP) / 3, (H - CC_GAP) / 2
        cells, shape = [(L + (i % 3) * (cw + CC_GAP), top + (i // 3) * (ch + CC_GAP), cw, ch) for i in range(n)], "side"
    tiers = (((32, 22, 20), (28, 20, 18), (26, 18, 17)) if shape == "wide" else ()) + _CC_TIERS + \
        (((15, 12.5, 12.5), (14, 12.5, 12), (14, 12, 12)) if force or shape == "side" else ())
    def measure(tier):
        out = []
        for p, (x, y, w, h) in zip(people, cells):
            if shape == "side":
                t = _cc_side(p, tier, w, spec)
                ok = t is not None and 2 * 0.12 + t["need"] <= h
                if not ok:
                    return None
                out.append(t)
                continue
            if shape == "tall":
                d = min(1.0, w - 2 * CC_PAD, h * 0.22)
                t = _cc_text(p, tier, w - 2 * CC_PAD, spec)
                ok = t is not None and CC_PAD + d + 0.2 + t["need"] + CC_PAD <= h
            else:
                d = min(1.9, h - 2 * CC_PAD, w * 0.3) if shape == "wide" else min(0.95, h - 2 * CC_PAD, w * 0.3)
                t = _cc_text(p, tier, w - 2 * CC_PAD - d - 0.3, spec)
                ok = t is not None and CC_PAD + t["need"] + CC_PAD <= h
            if not ok:
                return None
            out.append({"d": d, **t})
        return out

    for tier in tiers:
        out = measure(tier)
        if out is None:
            continue
        # every card reaches its people at one size, the smallest any of them needs, so the rows line up
        shared = min(o["dpt"] for o in out)
        if any(o["dpt"] != shared for o in out):
            tier = (tier[0], tier[1], shared)
            out = measure(tier)
            if out is None:
                continue
        grid = _cc_grid(out, people, cells, shape)
        if grid is None:
            continue
        return {"people": people, "cells": cells, "shape": shape, "tier": tier, "meas": out, "lit": lit, "n": n,
                "grid": grid}
    return None


def _cc_draw_side(c, spec: dict, pp: dict, me: dict, box, tier, i: int, hot: bool, card, grid: dict) -> tuple:
    x, y, w, h = box
    npt, bpt, dpt = tier
    on = {"container": card.id}
    col, sec = (WHITE, WHITE) if hot else (c.s["text"], c.s["text_secondary"])
    g, pad = grid["rows"][i // 3], grid["pad"]          # the lines this card's row shares
    d = me["d"]
    ty = y + pad
    mono = _monogram(c, x + CC_SPAD + d / 2, ty + g["hh"] / 2, d, pp["name"], label=f"Contact {i + 1}",
                     container=card.id, lit=hot)
    hx = x + CC_SPAD + d + 0.14
    ny = ty + (g["hh"] - g["nb"]) / 2
    words = [_cell(c, hx, ny, me["hw"], me["nh"] + 0.03, pp["name"], name=f"Contact {i + 1} Name", size=npt,
                   min_size=npt, font_role="body_semibold", line_spacing=1.05, color=col, max_lines=1, fit=False,
                   autofit=False, balance=False, **on)]
    if pp["role"]:
        words.append(_cell(c, hx, ny + me["nh"] + 0.03, me["hw"], me["rh"] + 0.03, pp["role"], name=f"Contact {i + 1} Role",
                           size=bpt, min_size=bpt, line_spacing=1.05, color=sec, fit=False, autofit=False, **on))
    yy = ty + g["hh"]
    bw = w - 2 * CC_SPAD
    if pp["for"]:
        yy += 0.08
        words.append(_cell(c, x + CC_SPAD, yy, bw, me["fh"] + 0.04, f"**{_word(spec, 'for')}:** {pp['for']}",
                           name=f"Contact {i + 1} Ask", size=bpt, min_size=bpt, line_spacing=1.12, color=col,
                           bold_role="body_semibold", fit=False, autofit=False, **on))
        yy += me["fh"]
    det = []
    if me["dh"]:
        dy = y + h - pad - g["det_h"]
        det.append(_rule(c, x + CC_SPAD, dy - 0.07, min(bw, 2.4), name=f"Contact {i + 1} Rule", alpha=50,
                         color=WHITE if hot else None, container=card.id))
        for k, v in enumerate(me["lines"]):
            det.append(_cell(c, x + CC_SPAD, dy, bw, me["dh"][k] + 0.03, v, name=f"Contact {i + 1} Detail {k + 1}",
                             size=me["dpt"], min_size=me["dpt"], color=col, max_lines=1, fit=False, autofit=False,
                             balance=False, **on))
            dy += me["dh"][k] + 0.03
    return card, mono, words, det


@kind("contacts", group="narrative",
      purpose="Whom to call: the people on our side (or theirs) with their role, what to ask each of them about and "
              "how to reach them.",
      use_when="Closing a proposal or a kickoff with the team the customer will deal with, an escalation path, or the "
               "named contacts for a project.",
      required=["headline", "contacts"], optional=["labels", "kicker", "source"],
      limits={"contacts": [1, 6], "name_words": 4, "role_words": 6, "for_words": 10},
      motion="The cards rise left to right, each monogram drawing in before its name; the lit card's Ring keeps a "
             "slow halo.",
      original="cards", signature={"contacts"}, aliases=("contact_cards", "who_to_call", "key_contacts"))
def contacts(spec: dict, ctx: Ctx):
    """A card per person with a Ring around their initials, their name and role, what to ask them about and how to
    reach them; one person alone gets a wide card, six sit in two rows. The primary contact (or the first) is lit."""
    clamp_items(spec.get("contacts") or [], 1, 6, ctx, "contacts.contacts")
    p = _cc_plan(spec) or _cc_plan(spec, force=True)
    rec = ctx.deck.add("contacts", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if p is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: contacts: the names and details are too long for the cards; "
                            "shorten what to ask each person about")
        source_line(rec, spec.get("source"))
        return rec
    npt, bpt, dpt = p["tier"]
    made = []
    for i, (pp, (x, y, w, h), me) in enumerate(zip(p["people"], p["cells"], p["meas"])):
        hot = i == p["lit"]
        card = feature_panel(c, x, y, w, h, name=f"Contact {i + 1}") if hot else c.panel(x, y, w, h, name=f"Contact {i + 1}")
        on = {"container": card.id}
        d = me["d"]
        col, sec = (WHITE, WHITE) if hot else (c.s["text"], c.s["text_secondary"])
        if p["shape"] == "side":
            made.append(_cc_draw_side(c, spec, pp, me, (x, y, w, h), p["tier"], i, hot, card, p["grid"]))
            continue
        if p["shape"] == "tall":
            mono = _monogram(c, x + CC_PAD + d / 2, y + CC_PAD + d / 2, d, pp["name"], label=f"Contact {i + 1}",
                             container=card.id, lit=hot)
            tx, ty, tw = x + CC_PAD, y + CC_PAD + d + 0.2, w - 2 * CC_PAD
        else:
            mono = _monogram(c, x + CC_PAD + d / 2, y + (h / 2 if p["shape"] == "side" else CC_PAD + d / 2), d,
                             pp["name"], label=f"Contact {i + 1}", container=card.id, lit=hot)
            tx, ty, tw = x + CC_PAD + d + 0.3, y + CC_PAD, w - 2 * CC_PAD - d - 0.3
            if p["shape"] == "side":
                ty = y + max(CC_PAD, (h - me["need"]) / 2)
        col, sec = (WHITE, WHITE) if hot else (c.s["text"], c.s["text_secondary"])
        g = p["grid"] if p["shape"] == "tall" else {"nh": me["nh"], "rh": me["rh"]}   # a row of cards shares its lines
        words = [_cell(c, tx, ty, tw, me["nh"] + 0.03, pp["name"], name=f"Contact {i + 1} Name", size=npt, min_size=npt,
                       font_role="body_semibold", line_spacing=1.05, color=col, fit=False, autofit=False, **on)]
        yy = ty + g["nh"] + 0.04
        if pp["role"]:
            words.append(_cell(c, tx, yy, tw, me["rh"] + 0.03, pp["role"], name=f"Contact {i + 1} Role", size=bpt,
                               min_size=bpt, line_spacing=1.1, color=sec, fit=False, autofit=False, **on))
        if any(q["role"] for q in p["people"]):
            yy += g["rh"]
        if pp["for"]:
            yy += 0.18
            words.append(c.text(tx, yy, tw, 0.22, _word(spec, "for").upper(), name=f"Contact {i + 1} Ask Label",
                                size=10.5, font_role="body_bold", color=WHITE if hot else c.accent_text, spacing=1.2,
                                max_lines=1, fit=False, autofit=False, balance=False, **on))
            words.append(_cell(c, tx, yy + 0.26, tw, me["fh"] + 0.04, pp["for"], name=f"Contact {i + 1} Ask", size=bpt,
                               min_size=bpt, line_spacing=1.12, color=col, fit=False, autofit=False, **on))
        det = []
        if me["dh"]:
            dy = y + h - CC_PAD - me["det_h"]
            det.append(_rule(c, tx, dy - 0.13, min(tw, 2.4), name=f"Contact {i + 1} Rule", alpha=50,
                             color=WHITE if hot else None, container=card.id))
            for k, v in enumerate(me["lines"]):
                det.append(_cell(c, tx, dy, tw, me["dh"][k] + 0.03, v, name=f"Contact {i + 1} Detail {k + 1}",
                                 size=me["dpt"], min_size=me["dpt"], color=col, max_lines=1, fit=False, autofit=False,
                                 balance=False, **on))
                dy += me["dh"][k] + 0.05
        made.append((card, mono, words, det))
    # ---- motion: the cards in reading order, each Ring drawing in before its name
    for i, (card, mono, words, det) in enumerate(made):
        dl = i * 140
        m.add(card, "float_up", "after" if i == 0 else "with", delay=0 if i == 0 else dl, dur=440, level="subtle")
        for k, e in enumerate(mono):
            m.add(e, "zoom_fade", "with", delay=dl + 120 + k * 60, dur=380, scale_from=0.5)
        for k, e in enumerate(words):
            m.add(e, "fade", "with", delay=dl + 220 + k * 50, dur=360, level="subtle" if k == 0 else "standard")
        for e in det:
            m.add(e, "fade", "with", delay=dl + 380, dur=360)
    hot_ring = made[p["lit"]][1][0]
    living.halo(c, m, hot_ring, color=WHITE, pad=0.08, delay=500)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ contacts: list
CL_HEAD = 0.36                      # the column captions over the rows
CL_INSET = 0.03                     # the lit row's band inside its row
CL_PAD = 0.075                      # with the lines' own leading, 6-7pt between a row's words and its band's edge


def _cl_plan(spec: dict) -> dict | None:
    people = _contacts(spec)
    n = len(people)
    if not 2 <= n <= 6:
        return None
    hasf = [bool(p_["for"]) for p_ in people]
    hasd = [bool(_details(p_)) for p_ in people]
    if (any(hasf) and not all(hasf)) or (any(hasd) and not all(hasd)):
        return None                                   # a column empty on some rows reads as missing data
    floor, top = _floor(spec), TOP - 0.05
    rows_h = floor - top - CL_HEAD
    rh = rows_h / n
    cols = {"who": 4.3 if all(hasf) else (6.6 if all(hasd) else CW)}
    if all(hasd):
        dw = max(_one_line(v, "body", 15) for p_ in people for v in _details(p_)) + 0.1
        cols["det"] = min(4.2, max(2.6, dw))
    if all(hasf):
        cols["for"] = CW - cols["who"] - cols.get("det", 0.0) - (0.4 if all(hasd) else 0.0) - 0.3
    for npt, bpt, dpt, md in ((20, 15, 15, 0.62), (19, 14.5, 14.5, 0.58), (18, 14, 14, 0.54), (17, 13.5, 13.5, 0.5),
                              (16, 13, 13, 0.46), (15, 13, 13, 0.44), (15, 12.5, 12.5, 0.42)):
        d = min(md, rh - 0.16)
        ww = cols["who"] - d - 0.24 - 0.2
        ok, meas = True, []
        for p_ in people:
            nh = _fit(p_["name"], "body_semibold", npt, ww, 1)
            rlh = _fit(p_["role"], "body", bpt, ww, 1) if p_["role"] else 0.0
            fh = _fit(p_["for"], "body", bpt, cols["for"], 2, 1.12) if all(hasf) else 0.0
            dh = [_fit(v, "body", dpt, cols.get("det", 1.0), 1) for v in _details(p_)]
            if None in (nh, rlh, fh) or None in dh:
                ok = False
                break
            tall = max(nh + (0.03 + rlh if p_["role"] else 0.0), fh, sum(dh) + 0.04 * max(0, len(dh) - 1), d)
            if tall + 2 * (CL_INSET + CL_PAD) > rh:
                ok = False
                break
            meas.append({"nh": nh, "rlh": rlh, "fh": fh, "dh": dh})
        if ok:
            return {"people": people, "n": n, "rh": rh, "cols": cols, "tier": (npt, bpt, dpt), "d": d, "meas": meas,
                    "top": top, "floor": floor, "lit": _lit_index(people) if any(p_["primary"] for p_ in people) else None}
    return None


@form("contacts", "list", original="cards", fits=lambda s: _cl_plan(s) is not None)
def contacts_list(spec: dict, ctx: Ctx):
    """A directory: a row per person with a small Ring monogram, name and role at the left, what to ask them about in
    the middle and how to reach them ranged right; the primary contact's row lit. For a longer team or an escalation
    path where the cards would crowd."""
    p = _cl_plan(spec)
    if p is None:
        return hand_back("contacts", spec, ctx, "contacts 'list' needs two to six people with what to ask them and "
                         "their details given for everyone or no one, in rows with room to breathe (five at most "
                         "when each row runs to two lines); drawn as cards")
    rec = ctx.deck.add("contacts", "Title Only")
    rec.meta["variant"] = "list"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    people, n, rh, cols, top, d = p["people"], p["n"], p["rh"], p["cols"], p["top"], p["d"]
    npt, bpt, dpt = p["tier"]
    xw = L + 0.2
    xf = L + cols["who"] + 0.3 if "for" in cols else None
    xd = R - 0.2 - cols["det"] if "det" in cols else None
    cap_c = c.s["text_secondary"]      # over the bare slide, where a look's own light can sit behind it
    heads = [c.text(xw, top + 0.04, 3.0, 0.24, _word(spec, "name").upper(), name="Column Who", size=10.5,
                    font_role="body_semibold", color=cap_c, spacing=1.2, max_lines=1, fit=False, autofit=False,
                    balance=False)]
    if xf is not None:
        heads.append(c.text(xf, top + 0.04, cols["for"], 0.24, _word(spec, "for").upper(), name="Column Ask", size=10.5,
                            font_role="body_semibold", color=cap_c, spacing=1.2, max_lines=1, fit=False, autofit=False,
                            balance=False))
    if xd is not None:
        heads.append(c.text(xd, top + 0.04, cols["det"], 0.24, _word(spec, "contact").upper(), name="Column Reach",
                            size=10.5, font_role="body_semibold", color=cap_c, spacing=1.2, align="r", max_lines=1,
                            fit=False, autofit=False, balance=False))
    rules = [_rule(c, L, top + CL_HEAD - 0.04, CW, name="Rule 0", alpha=70)]
    rows = []
    y = top + CL_HEAD
    for i, (pp, me) in enumerate(zip(people, p["meas"])):
        hot = i == p["lit"]
        back = feature_panel(c, L, y + CL_INSET, CW, rh - 2 * CL_INSET, name=f"Row {i + 1}") if hot else None
        on = {"container": back.id} if back is not None else {}
        col, sec = (WHITE, WHITE) if hot else (c.s["text"], c.s["text_secondary"])
        cy = y + rh / 2
        mono = _monogram(c, xw + d / 2, cy, d, pp["name"], label=f"Row {i + 1}", container=back.id if back else None,
                         lit=hot)
        tx = xw + d + 0.24
        ww = cols["who"] - d - 0.24 - 0.2
        bh = me["nh"] + (0.03 + me["rlh"] if pp["role"] else 0.0)
        ws = [_cell(c, tx, cy - bh / 2, ww, me["nh"] + 0.03, pp["name"], name=f"Row {i + 1} Name", size=npt, min_size=npt,
                    font_role="body_semibold", color=col, max_lines=1, fit=False, autofit=False, balance=False, **on)]
        if pp["role"]:
            ws.append(_cell(c, tx, cy - bh / 2 + me["nh"] + 0.03, ww, me["rlh"] + 0.03, pp["role"],
                            name=f"Row {i + 1} Role", size=bpt, min_size=bpt, color=sec, max_lines=1, fit=False,
                            autofit=False, balance=False, **on))
        if xf is not None:
            ws.append(_cell(c, xf, cy - me["fh"] / 2, cols["for"], me["fh"] + 0.04, pp["for"], name=f"Row {i + 1} Ask",
                            size=bpt, min_size=bpt, color=col, line_spacing=1.12, max_lines=2, fit=False, autofit=False,
                            **on))
        if xd is not None:
            dh = sum(me["dh"]) + 0.04 * max(0, len(me["dh"]) - 1)
            yy = cy - dh / 2
            for k, v in enumerate(_details(pp)):
                ws.append(_cell(c, xd, yy, cols["det"], me["dh"][k] + 0.03, v, name=f"Row {i + 1} Detail {k + 1}",
                                size=dpt, min_size=dpt, color=col if k == 0 else sec, align="r", max_lines=1, fit=False,
                                autofit=False, balance=False, **on))
                yy += me["dh"][k] + 0.04
        y += rh
        if i < n - 1:
            rules.append(_rule(c, L, y, CW, name=f"Rule {i + 1}", alpha=45))
        rows.append((back, mono, ws))
    # ---- motion: the captions and rules, then the rows top to bottom
    m.stagger(heads, "fade", first="after", gap=60, dur=300)
    for j, r_ in enumerate(rules):
        m.add(r_, "wipe", "with", direction="left", delay=j * 70, dur=420)
    for i, (back, mono, ws) in enumerate(rows):
        dl = i * 130
        m.add(back, "fade", "after" if i == 0 else "with", delay=0 if i == 0 else dl, dur=420, level="subtle")
        for k, e in enumerate(mono):
            m.add(e, "zoom_fade", "after" if (i == 0 and back is None and k == 0) else "with", delay=dl + k * 50, dur=340,
                  scale_from=0.5)
        for k, e in enumerate(ws):
            m.add(e, "fade", "with", delay=dl + 120 + k * 40, dur=340, level="subtle" if k == 0 else "standard")
    if p["lit"] is not None:
        living.halo(c, m, rows[p["lit"]][1][0], color=WHITE, pad=0.06, delay=400)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SRC = "Sample content for the form check"
_SH_MIN = {"headline": "The network refresh comes down to three people, and *two* are with us",
           "stakeholders": [{"name": "Sample Name", "role": "CIO", "stance": "champion", "influence": 3},
                            {"name": "Alex Sample", "role": "Head of Network", "stance": "supporter", "influence": 2},
                            {"name": "Sam Example", "role": "CFO", "stance": "sceptic", "influence": 3}]}
_SH = {"headline": "The CFO is the one *to win over* before the board meets", "kicker": "Account plan",
       "decision": "Move the branch network to SASE this year",
       "stakeholders": [{"name": "Sample Name", "role": "CIO", "stance": "champion", "influence": 3},
                        {"name": "Alex Sample", "role": "Head of Network", "stance": "champion", "influence": 2},
                        {"name": "Sam Example", "role": "CFO", "stance": "sceptic", "influence": 3},
                        {"name": "Jo Placeholder", "role": "CISO", "stance": "neutral", "influence": 3},
                        {"name": "Kim Sample", "role": "Procurement lead", "stance": "neutral", "influence": 1},
                        {"name": "Lee Example", "role": "Regional IT manager", "stance": "supporter", "influence": 1}]}
_SH_MAX = {"headline": "Our strongest sceptics sit *in finance and security*",
           "kicker": "Deal review", "decision": "Replace the MPLS contract and the branch firewalls with one service by Q3",
           "stakeholders": [{"name": "Sample Name", "role": "Chief Information Officer", "stance": "champion", "influence": 3},
                            {"name": "Alex Sample", "role": "Head of Network Engineering", "stance": "champion", "influence": 2},
                            {"name": "Sam Example", "role": "Chief Financial Officer", "stance": "sceptic", "influence": 3},
                            {"name": "Jo Placeholder", "role": "Chief Information Security Officer", "stance": "sceptic",
                             "influence": 3},
                            {"name": "Kim Sample", "role": "Procurement lead", "stance": "neutral", "influence": 2},
                            {"name": "Lee Example", "role": "Regional IT manager, EMEA", "stance": "supporter", "influence": 1},
                            {"name": "Robin Sample", "role": "Service desk manager", "stance": "neutral", "influence": 1},
                            {"name": "Dana Example", "role": "Head of Infrastructure", "stance": "supporter", "influence": 2}],
           "source": _SRC}
_RG_MIN = {**_SH_MIN, "headline": "The pilot is *their call*", "decision": "Sign the pilot"}
_CJ_MIN = {"headline": "Onboarding is easy until the *first site* goes live",
           "journey": [{"stage": "Sign", "doing": "Signs the order and meets the team", "feeling": 1},
                       {"stage": "Plan", "doing": "Maps the sites and agrees the order of moves", "feeling": 0},
                       {"stage": "First site", "doing": "Waits on a circuit that slips by two weeks", "feeling": -2}]}
_CJ = {"headline": "The low point is the *first support call*, and we can fix it", "kicker": "Customer experience",
       "journey": [{"stage": "Evaluate", "doing": "Reads the docs and runs a short trial", "feeling": 1},
                   {"stage": "Buy", "doing": "Waits for legal to clear the order form", "feeling": -1,
                    "fix": "A standard order form legal has already seen"},
                   {"stage": "Deploy", "doing": "Moves the first sites over a weekend", "feeling": 1},
                   {"stage": "First call", "doing": "Repeats the problem to three different people", "feeling": -2,
                    "fix": "One named engineer who owns the case to the end"},
                   {"stage": "Renew", "doing": "Reviews a year of uptime with the account team", "feeling": 2}]}
_CJ_MAX = {"headline": "Both painful stages have a *fix we can name*",
           "kicker": "Service review",
           "journey": [{"stage": "Discover", "doing": "Hears about us from a peer and books a call",
                        "feeling": 1},
                       {"stage": "Evaluate", "doing": "Runs a two week trial on three branch sites",
                        "feeling": 1, "fix": "A trial plan with success criteria agreed on day one"},
                       {"stage": "Contract", "doing": "Waits six weeks for legal and procurement to agree",
                        "feeling": -2, "fix": "Standard terms sent with the quote so legal starts sooner"},
                       {"stage": "Deploy", "doing": "Moves forty sites in waves, two regions at a time",
                        "feeling": 0},
                       {"stage": "Support", "doing": "Explains the network again to each new engineer",
                        "feeling": -1, "fix": "A named engineer who knows the sites and owns cases"},
                       {"stage": "Renew", "doing": "Reviews the year and plans the next sites with us",
                        "feeling": 2}],
           "source": _SRC}
_VO_MIN = {"headline": "Branch managers said the same thing *in the first week*",
           "voices": [{"quote": "The video calls stopped freezing on the first morning, and nobody had to ring the help desk.",
                       "name": "Sample Name", "role": "Branch manager, Leeds"},
                      {"quote": "I only noticed because nothing went wrong all week.", "name": "Alex Sample",
                       "role": "Branch manager, Bristol"}]}
_VO = {"headline": "What the pilot users told us *after a month*", "kicker": "Pilot feedback",
       "voices": [{"quote": "Remote access used to take three clicks and a prayer. Now it is just there.",
                   "name": "Sam Example", "role": "Field engineer"},
                  {"quote": "I can see every site on one screen and answer the board in a sentence.",
                   "name": "Jo Placeholder", "role": "Head of IT", "highlight": True},
                  {"quote": "Tickets about the VPN dropped to almost none in the second week.", "name": "Kim Sample",
                   "role": "Service desk lead"},
                  {"quote": "We moved a site on a Friday afternoon and nobody noticed on Monday.", "name": "Lee Example",
                   "role": "Network engineer"}]}
_VO_MAX = {"headline": "People at every site said *the same thing*", "kicker": "Interview findings",
           "voices": [{"quote": "The change window used to be a whole weekend. This time it took ninety minutes on a "
                                "Tuesday.",
                       "name": "Sample Name", "role": "Network operations manager, EMEA"},
                      {"quote": "I stopped carrying a second laptop for the plant floor.", "name": "Alex Sample",
                       "role": "Plant IT lead"},
                      {"quote": "Our auditors asked for the access logs and we sent them the same afternoon.",
                       "name": "Sam Example", "role": "Head of Information Security", "highlight": True},
                      {"quote": "Calls to the help desk about slow apps have mostly stopped.", "name": "Kim Sample",
                       "role": "Service desk lead"},
                      {"quote": "New sites now go live in days. We used to plan for a quarter and still slip.",
                       "name": "Lee Example", "role": "Regional IT manager, APAC"},
                      {"quote": "One policy for the office and the road means one place to look when something breaks.",
                       "name": "Robin Sample", "role": "Security engineer"}],
           "source": _SRC}
_CO_MIN = {"headline": "Call this person for *anything in the rollout*",
           "contacts": [{"name": "Sample Name", "role": "Customer success manager",
                         "for": "Dates, plans and anything that is stuck",
                         "email": "sample.name@example.com", "phone": "+1 555 0100"}]}
_CO = {"headline": "Your team at Cato, and *what to ask each of us*", "kicker": "Kickoff",
       "contacts": [{"name": "Sample Name", "role": "Customer success manager", "for": "The plan, the dates, escalations",
                     "email": "sample.name@example.com", "phone": "+1 555 0100", "primary": True},
                    {"name": "Alex Sample", "role": "Sales engineer", "for": "Design questions and the site survey",
                     "email": "alex.sample@example.com", "phone": "+1 555 0101"},
                    {"name": "Sam Example", "role": "Professional services lead", "for": "Cutover windows and runbooks",
                     "email": "sam.example@example.com", "phone": "+1 555 0102"},
                    {"name": "Jo Placeholder", "role": "Account executive", "for": "Licences, orders and renewals",
                     "email": "jo.placeholder@example.com", "phone": "+1 555 0103"}]}
_CO_MAX = {"headline": "Every question has a name, from *design to support*", "kicker": "Project contacts",
           "contacts": [{"name": "Sample Name", "role": "Customer success manager, EMEA",
                         "for": "The project plan, the dates and anything that needs escalating",
                         "email": "sample.name@example.com", "phone": "+1 555 0100", "primary": True},
                        {"name": "Alex Sample", "role": "Senior sales engineer",
                         "for": "Network design, the site survey and sizing for new sites",
                         "email": "alex.sample@example.com", "phone": "+1 555 0101"},
                        {"name": "Sam Example", "role": "Professional services lead",
                         "for": "Cutover windows, runbooks and the order of site moves",
                         "email": "sam.example@example.com", "phone": "+1 555 0102"},
                        {"name": "Jo Placeholder", "role": "Account executive",
                         "for": "Licences, orders, renewals and the commercial terms",
                         "email": "jo.placeholder@example.com", "phone": "+1 555 0103"},
                        {"name": "Kim Sample", "role": "Support engineering manager",
                         "for": "Open cases, outages and how a ticket is handled",
                         "email": "kim.sample@example.com", "phone": "+1 555 0104"},
                        {"name": "Lee Example", "role": "Security architect",
                         "for": "Policy design, threat prevention and the audit evidence",
                         "email": "lee.example@example.com", "phone": "+1 555 0105"}],
           "source": _SRC}
SAMPLES = {
    ("stakeholders", "map"): [_SH_MIN, _SH, _SH_MAX],
    ("stakeholders", "rings"): [_RG_MIN, {**_SH, "headline": "Who sits *closest to* the network decision"},
                                {**_SH_MAX, "headline": "Around the decision, *closest first*"}],
    ("customer_journey", "curve"): [_CJ_MIN, _CJ, _CJ_MAX],
    ("customer_journey", "stages"): [{**_CJ_MIN, "headline": "Going live at the first site *is where it hurts*"},
                                     {**_CJ, "headline": "Where the buying and support stages *let them down*"}, _CJ_MAX],
    ("voices", "wall"): [_VO_MIN, _VO, _VO_MAX],
    ("voices", "strip"): [_VO_MIN, {**_VO, "headline": "The pilot users, *in their own words*"},
                          {**_VO_MAX, "headline": "What they said *after the move*"}],
    ("contacts", "cards"): [_CO_MIN, _CO, _CO_MAX],
    ("contacts", "list"): [{**_CO, "contacts": _CO["contacts"][:2], "headline": "Your project has *two owners*"},
                           {**_CO, "headline": "Who to call, and *what about*"},
                           {**_CO_MAX, "contacts": _CO_MAX["contacts"][:5]}],
}
