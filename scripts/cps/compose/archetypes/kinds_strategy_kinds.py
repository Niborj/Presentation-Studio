"""Draft plug-in kinds for strategy slides (2.0): the goal a plan serves, who a change touches, which standards a
design helps meet, and what each audience gains.

north_star     star      the goal on a lit plate under a four-point star; the measures as cards along the foot, each
                         tied up to the goal by a fine link with light climbing it
               compass   a compass rose from a Ring and four thin points; the goal beside it, the measures as
                         numbered bearings under the goal
change_impact  grid      a row per group of people: who, what changes, a three-step level meter, the support offered
               rings     the change at the centre, each group a marker on one of three rings by level, its words outside
standards      badges    each framework a round badge broken by its state mark: a filled disc, a half Ring, an open Ring
               grid      a matrix: frameworks down, the three states across with their counts, the note at the right
benefits       roles     a column per audience: a Ring holding the role's icon or monogram, the benefit as its headline
               ladder    the audiences as treads rising left to right, light climbing from the desk to the board

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether
a plan exists and the layout draws it. A kind's own layout holds anything inside the kind's limits (and says so in a
composer note when the content is past them); its second layout hands back what it cannot hold. The words a layout
writes itself (Supported, High, How we will know ...) are English by default and can be replaced through `labels`.
States and levels are told by shape and word as well as colour.
"""
from __future__ import annotations

import math
import re

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words on the lit feature panel
HILITE = "00FFCC"                   # an accented word on the lit feature panel
TOP, FLOOR = 2.28, 6.32             # the content frame under a two-line headline; the source line sits below it
ROOM = FLOOR - TOP
LIFT = 0.42                         # a block shorter than the frame stands a little above its middle

WORDS = {"measures": "How we will know",
         "change": "The change", "who": "Who", "what": "What changes", "level": "Impact", "support": "Support",
         "1": "Low", "2": "Medium", "3": "High", "unrated": "Not rated",
         "covered": "Supported", "partial": "Partly supported", "roadmap": "On the roadmap",
         "covered_short": "Supported", "partial_short": "Partly", "roadmap_short": "Roadmap", "framework": "Framework",
         "note": "Note"}


# ================================================================== shared pieces
def _label(spec: dict, key: str) -> str:
    """A word the layout writes itself: the spec's own (`labels: {measures: "Signs of progress"}`) or the default."""
    own = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    return str(own.get(key) or WORDS[key])


def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    if not str(text or "").strip():
        return 0.0
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _n(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> int:
    """How many lines a text runs to; a word too long for the width counts as far too many."""
    if not str(text or "").strip():
        return 0
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return 99 if f.broken_word else len(f.lines)


def _w1(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _fl(pt: float, ls: float = 1.0) -> float:
    """The height of a text's first line: a mark centred on it reads as part of the row."""
    return textfit.first_line_pt(pt, ls) / 72


def _lh(pt: float, role: str = "headline", ls: float = 1.0) -> float:
    return textfit.text_height_pt(1, role, pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on the card it sits on, else the secondary text
    colour. Straight on the slide it is always the secondary colour: a look's own art can pass behind it there."""
    from ...core import contrast
    if fill is None:
        return c.s["text_secondary"]
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill) >= 4.6 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60,
              container=None):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE, container=container)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE, container=container)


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
                   container=None, size: float | None = None):
    """The default marker: a thin Ring with its number inside."""
    ring = c.ring(cx, cy, d, name=f"{name} Ring", kind="foundational", color=color or c.s["brand"], thickness=0.1,
                  role="diagram")[0]
    ring.container = container
    pt = size or (15 if d >= 0.5 else 13 if d >= 0.4 else 11)
    num = c.text(cx - d / 2, cy - d / 2, d, d, f"{n:02d}" if d >= 0.42 else str(n), name=f"{name} Number", size=pt,
                 font_role="headline", align="ctr", anchor="ctr", color=ink or c.accent_text, fit=False, autofit=False,
                 balance=False, container=ring.id)
    return ring, num


def _calm(c) -> bool:
    return living.calm(c)


def _breathe(m, c, el, *, delay: int = 0, period: int = 3600, scale: float = 1.05) -> None:
    """Let a lit part swell and settle for as long as the slide is up (still in a calm look)."""
    if el is None or _calm(c) or not m.on("subtle"):
        return
    m.add(el, "breathe", "with", delay=delay, dur=period, repeat=-1, ambient=True, scale_by=scale, depth=0.6, level="subtle")


# ================================================================== north_star
def _measures(spec: dict) -> list[dict]:
    out = []
    for x in spec.get("measures") or []:
        if isinstance(x, str):
            x = {"title": x}
        if isinstance(x, dict) and str(x.get("title") or "").strip():
            v = x.get("value")
            out.append({"title": str(x["title"]).strip(), "value": "" if v is None else str(v).strip(),
                        "text": str(x.get("text") or "").strip()})
    return out


def _goal(spec: dict) -> str:
    return str(spec.get("goal") or "").strip()


# ------------------------------------------------------------------ north_star: star
STAR_D = 0.5                        # the four-point star: it stands on the plate's top edge, a crest
STAR_TOP = 2.2
LINK_MIN = 1.0                      # the links are long enough to carry light
LINK_MAX = 1.7
_GOAL_TIERS = ((34, 2), (32, 2), (30, 2), (28, 2), (26, 2), (24, 2), (22, 3), (20, 3))
_SIDE_TIERS = ((44, 20, 16), (40, 19, 15.5), (36, 18, 15), (34, 17, 14.5), (32, 16, 14), (30, 15, 13.5), (28, 14.5, 13),
               (26, 14, 12.5), (24, 13.5, 12), (22, 13, 11.5), (20, 12, 11), (18, 11.5, 10.5))   # value, title, text
_STACK_TIERS = ((36, 18, 15), (32, 17, 14.5), (30, 16, 14), (28, 15, 13.5), (26, 14.5, 13), (24, 14, 12.5), (22, 13.5, 12),
                (20, 13, 11.5), (19, 12.5, 11), (18, 12, 11), (18, 11.5, 10.5))
_PLAIN_TIERS = ((0, 22, 17), (0, 20, 16), (0, 19, 15), (0, 18, 14.5), (0, 17, 14), (0, 16, 13.5), (0, 15, 13), (0, 14, 12.5),
                (0, 13.5, 12), (0, 13, 11.5), (0, 12, 11), (0, 11.5, 10.5))
_STAR_START = {1: 0, 2: 0, 3: 1, 4: 2, 5: 3}


def _inline(ms: list[dict]) -> bool:
    vals = [bool(x["value"]) for x in ms]
    return any(vals) and not all(vals)


def _star_text(x: dict, inline: bool) -> str:
    """The words under a measure's title. When only some measures carry a value, the value leads this line in bold:
    a value row with holes in it would read as missing numbers."""
    if inline and x["value"]:
        return f"**{x['value']}**" + (f"  ·  {x['text']}" if x["text"] else "")
    return x["text"]


def _star_cards(ms: list[dict], texts: list[str], n: int, iw: float, big: bool):
    """Each tier of type the measure cards can take, with the height the tallest card needs at it. Two or three
    measures with values set the value at the left of a wide card with the title beside it and the words beneath,
    across the card; four or five stack value, title and words."""
    side = big and n <= 3
    tiers = _SIDE_TIERS if side else _STACK_TIERS if big else _PLAIN_TIERS
    pad = 0.3 if n <= 3 else 0.22
    out = []
    for ci, (vpt, tpt, bpt) in enumerate(tiers[_STAR_START[n]:]):
        vw = (max(_w1(x["value"], "headline", vpt) for x in ms) + 0.1) if big else 0.0
        ww = iw - (vw + 0.25 if side else 0.0)          # the title's width
        bw = iw                                          # the words' width
        if (big and vw > (iw * 0.5 if side else iw)) or ww < 1.2:
            continue
        ok = all(_n(x["title"], "body_semibold", tpt, ww, 1.1) <= 2 for x in ms) and \
            all(_n(t, "body", bpt, bw, 1.2) <= (3 if n <= 3 else 4) for t in texts if t)
        th = max(_h(x["title"], "body_semibold", tpt, ww, 1.1) for x in ms)
        bh = max((_h(t, "body", bpt, bw, 1.2) for t in texts if t), default=0.0)
        vh = _lh(vpt, "headline", 0.95) if big else 0.0
        head = max(vh, th) if side else (vh + 0.1 if big else 0.0) + th
        need = 2 * pad + head + (0.12 + bh if bh else 0.0)
        out.append(dict(ci=ci, vpt=vpt, tpt=tpt, bpt=bpt, vw=vw, ww=ww, bw=bw, th=th, bh=bh, vh=vh, head=head, ch=need,
                        ok=ok, side=side, pad=pad))
    return out


def _star_plan(spec: dict):
    goal, ms = _goal(spec), _measures(spec)[:5]
    n = len(ms)
    if not goal or not 1 <= n <= 5:
        return None
    big = all(x["value"] for x in ms)
    inline = _inline(ms)
    texts = [_star_text(x, inline) for x in ms]
    gap = 0.3 if n <= 3 else 0.22
    cw = (CW - gap * (n - 1)) / n
    pad = 0.3 if n <= 3 else 0.22
    iw = cw - 2 * pad
    gw = CW - 1.2
    py = STAR_TOP + STAR_D / 2
    goals = []
    for gi, (gpt, gl) in enumerate(_GOAL_TIERS):
        g = textfit.measure(plain(goal), "headline", gpt, gw * 72, 1.0)
        if not g.broken_word and len(g.lines) <= gl:
            # a goal that wraps costs a step: one line of 26pt reads better than two of 30
            goals.append((gi + (1 if len(g.lines) > 1 else 0), gpt, gl, g.height_pt / 72, g.width_pt / 72))
    cards = _star_cards(ms, texts, n, iw, big)
    best = None
    for link_min, strict in ((LINK_MIN, True), (0.7, False)):
        for gs, gpt, gl, gh, gwid in goals:
            ph = STAR_D / 2 + 0.16 + gh + 0.34
            for cd in cards:
                if not cd["ok"] and strict:
                    continue
                link = FLOOR - cd["ch"] - (py + ph)
                score = gs + cd["ci"]
                if link >= link_min and (best is None or score < best[0]):
                    best = (score, dict(cd, gpt=gpt, gl=gl, gh=gh, gwid=gwid, ph=ph, link=link, tight=not strict))
        if best:
            break
    if best is None:
        if not goals or not cards:
            return None
        gs, gpt, gl, gh, gwid = goals[-1]
        ph = STAR_D / 2 + 0.16 + gh + 0.34
        best = (0, dict(cards[-1], gpt=gpt, gl=gl, gh=gh, gwid=gwid, ph=ph, link=FLOOR - cards[-1]["ch"] - (py + ph), tight=True))
    p = best[1]
    p.update(ms=ms, n=n, big=big, inline=inline, texts=texts, gap=gap, cw=cw, iw=iw, py=py)
    return p


def _star_fit(spec: dict) -> bool:
    p = _star_plan(spec) if 2 <= len(_measures(spec)) <= 5 else None
    return p is not None and not p["tight"]


def _star4(c, cx: float, cy: float, d: float, *, name: str):
    """A small four-point star from one native shape, lit from the top left, edged by a cut in the surface colour so
    it reads where it stands on the lit plate; on dark it gives off its own light."""
    lit = _lit(c)
    if c.dark:
        fill = fx.radial([(lit, 0, None), (lit, 100, None)]).replace(
            f'<a:gs pos="0"><a:srgbClr val="{lit}"></a:srgbClr></a:gs>', f'<a:gs pos="0">{fx.tint(lit, 60, 40)}</a:gs>', 1)
        eff = fx.effects(fx.glow(lit, 9, 45))
    else:
        fill = fx.linear([(lit, 0, None), ("006F53", 100, None)], 45)
        eff = fx.effects(fx.shadow("sm", "002C28"))
    # the cut is the slide's own colour; on a gradient surface (no single colour to cut with) the star stands on light alone
    solid = c.s["background"].get("solid")
    cut = f'<a:ln w="{int(2.25 * 12700)}"><a:solidFill><a:srgbClr val="{solid}"/></a:solidFill><a:round/></a:ln>' \
        if solid else NOLINE
    return c.shape("star4", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", overlap_ok=True, adj={"adj": 15500},
                   fill_raw=fill, line_raw=cut, effects_raw=eff)


@kind("north_star", group="narrative",
      purpose="The one goal everything in the plan serves, and the measures that show we are getting there.",
      use_when="A strategy, a programme or a kick-off that should open on its aim. One goal of a sentence and 2-5 "
               "measures, each a short title with an optional value (on every measure or none) and a short line. "
               "`variant: compass` sets the goal beside a compass rose with the measures as numbered bearings.",
      required=["headline", "goal", "measures"], optional=["kicker", "source", "labels"],
      limits={"measures": [2, 5], "goal_words": 16, "title_words": 5, "value_chars": 9, "text_words": 10},
      motion="The star lights on the goal's plate, then the measures land left to right and their links draw up into "
             "the plate. Light keeps climbing each link and the star breathes.",
      original="star", fits=_star_fit, signature={"goal", "measures"}, aliases=("true_north", "goal_and_measures"))
def north_star(spec: dict, ctx: Ctx):
    """The goal on a lit plate high on the slide under a small four-point star, and the measures as cards along the
    foot, each tied up to the goal by a fine link with light climbing it. Suits a plan that opens on its one aim."""
    ms = clamp_items(_measures(spec), 2, 5, ctx, "north_star.measures")
    rec = ctx.deck.add("north_star", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _star_plan({**spec, "measures": ms})
    if p is None:
        if not _goal(spec):
            ctx.warnings.append(f"slide {ctx.slide_no}: north_star needs a `goal`")
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: this goal and these measures are longer than the slide holds (a goal "
                            "of 16 words, titles of 5, lines of 10); they are set as small as they go")
    n, gap, pad, cw, iw = p["n"], p["gap"], p["pad"], p["cw"], p["iw"]
    lit = _lit(c)
    # a short slide spends its spare height on longer links, then stands the whole group on the frame's middle
    link = min(p["link"], LINK_MAX)
    shift = max(0.0, (p["link"] - link) * 0.5)
    py = p["py"] + shift
    ph = p["ph"]
    cy0 = py + ph + link
    mid = L + CW / 2
    pw = min(CW, max(6.6, p["gwid"] + 1.3))
    px = mid - pw / 2

    bloom = c.shape("ellipse", mid - 0.8, py - 0.8, 1.6, 1.6, name="North Star Light", role="decor",
                    overlap_ok=True, fill_raw=fx.bloom(lit, 26 if c.dark else 12), line_raw=NOLINE)
    bloom.meta["decor"] = "light"
    plate = feature_panel(c, px, py, pw, ph, name="Goal Plate")
    gy = py + STAR_D / 2 + 0.16
    goal = c.text(px + 0.5, gy, pw - 1.0, p["gh"] + 0.06, _goal(spec), name="Goal", size=p["gpt"], min_size=p["gpt"],
                  font_role="headline", color=WHITE, accent=HILITE, align="ctr", anchor="ctr", line_spacing=1.0,
                  max_lines=p["gl"] + (1 if p["tight"] else 0), container=plate.id)
    star = _star4(c, mid, py, STAR_D, name="North Star")

    made = []
    spread = 0.0 if n == 1 else min((pw - 1.4) / (n - 1), (cw + gap) * 0.62)
    for i, x in enumerate(ms):
        cx = L + i * (cw + gap)
        card = c.panel(cx, cy0, cw, p["ch"], name=f"Measure {i + 1}")
        on = {"container": card.id}
        y, tx = cy0 + pad, cx + pad
        val = None
        if p["big"]:
            vy = y + (max(0.0, p["head"] - p["vh"]) / 2 if p["side"] else 0.0)
            val = c.text(cx + pad, vy, p["vw"] if p["side"] else iw, p["vh"] + 0.04, x["value"], name=f"Measure {i + 1} Value",
                         size=p["vpt"], min_size=p["vpt"], font_role="headline", number=True, line_spacing=0.95, max_lines=1,
                         align="r" if p["side"] else "l", autofit=False, balance=False, **on)
        if p["side"]:
            tx = cx + pad + p["vw"] + 0.25
            ty = y + (p["head"] - p["th"]) / 2
        else:
            ty = y + (p["vh"] + 0.1 if p["big"] else 0.0)
        title = c.text(tx, ty, p["ww"], p["th"] + 0.05, x["title"], name=f"Measure {i + 1} Title", size=p["tpt"],
                       min_size=min(p["tpt"], 11), font_role="body_semibold", line_spacing=1.1, max_lines=2 + p["tight"],
                       anchor="ctr" if p["side"] else "t", **on)
        body = None
        if p["texts"][i]:
            body = c.text(cx + pad, y + p["head"] + 0.12, p["bw"], p["bh"] + 0.05, p["texts"][i], name=f"Measure {i + 1} Text",
                          size=p["bpt"], min_size=min(p["bpt"], 10.5), color=c.s["text_secondary"], line_spacing=1.2,
                          max_lines=(3 if n <= 3 else 4) + p["tight"], **on)
        # the link leaves the card's top edge at a lit port and climbs into the plate
        port_x = cx + cw / 2
        ax = mid + (i - (n - 1) / 2) * spread
        dot_f, dot_e = living.dot_fill(c, lit)
        port = c.shape("ellipse", port_x - 0.06, cy0 - 0.06, 0.12, 0.12, name=f"Measure {i + 1} Port", role="decor",
                       overlap_ok=True, fill_raw=dot_f, line_raw=NOLINE, effects_raw=dot_e)
        path = living.s_curve((port_x, cy0 - 0.06), (ax, py + ph + 0.01), axis="v", tension=0.6)
        ln = living.link(c, path, name=f"Measure {i + 1} Link", width=1.2)
        made.append((card, val, title, body, port, ln, path))

    # ---- motion: the goal and its star, then the measures and their links
    m.add(plate, "zoom_fade", "after", dur=600, scale_from=0.94, level="subtle")
    m.add(goal, "fade", "with", delay=180, dur=500, level="subtle")
    m.add(bloom, "fade", "with", delay=300, dur=900)
    m.add(star, "zoom_fade", "with", delay=350, dur=650, scale_from=0.2)
    for i, (card, val, title, body, port, ln, path) in enumerate(made):
        d = i * 140
        m.add(card, "float_up", m.step if i == 0 else "with", delay=d, dur=520, offset=0.02)
        for k, e in enumerate((val, title, body)):
            m.add(e, "fade", "with", delay=d + 150 + k * 70, dur=380)
        m.add(port, "zoom_fade", "with", delay=d + 300, dur=300, scale_from=0.3)
        m.add(ln, "wipe", "with", direction="bottom", delay=d + 360, dur=520)
    for i, (*_r, path) in enumerate(made):
        living.packets(c, m, path, name=f"Measure {i + 1} Light", size=0.1, speed=0.9, rest=1100 + 170 * i,
                       delay=1100 + 260 * i, t0=(0.38, 0.6, 0.47, 0.68, 0.42)[i % 5])
    _breathe(m, c, star, delay=900, period=4200, scale=1.08)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ north_star: compass
_COMPASS_GOAL = (40, 38, 36, 34, 32, 30, 28, 26, 24)
_BEARING_TIERS = ((21, 16.5, 30), (20, 16, 28), (19, 15, 26), (18, 14.5, 24), (17, 14, 22), (16, 13.5, 21), (15, 13, 20),
                  (14, 12.5, 19), (13.5, 12, 18), (13, 11.5, 17))            # title, text, value
_BEARING_START = {2: 0, 3: 1, 4: 2, 5: 3}
TIP_N, TIP = 0.44, 0.26             # how far the north point and the other three reach past the Ring


def _compass_plan(spec: dict):
    """Where the rose, the goal and the bearings go. A bearing sets its line under its title, or beside it in a
    second column when that keeps five bearings and a two-line goal inside the frame."""
    goal, ms = _goal(spec), _measures(spec)
    n = len(ms)
    if not goal or not 2 <= n <= 5 or n != len(spec.get("measures") or []):
        return None
    vals = [bool(x["value"]) for x in ms]
    if any(vals) != all(vals):
        return None                                     # a value column with gaps in it reads as missing numbers
    big = vals[0]
    d = {2: 3.0, 3: 2.9, 4: 2.75, 5: 2.6}[n]
    ccx = L + d / 2 + TIP + 0.04
    x0 = ccx + d / 2 + TIP + 0.7
    tw = R - x0
    rd = {2: 0.46, 3: 0.46, 4: 0.4, 5: 0.36}[n]       # the bearing's numbered Ring
    rpad = {2: 0.34, 3: 0.3, 4: 0.2, 5: 0.18}[n]      # the air in a bearing's row
    tx = x0 + rd + 0.24
    label_h = 0.26
    best = None
    for gi, gpt in enumerate(_COMPASS_GOAL):
        g = textfit.measure(plain(goal), "headline", gpt, tw * 72, 1.0)
        if g.broken_word or len(g.lines) > 3:
            continue
        gh = g.height_pt / 72
        for ci, (tpt, bpt, vpt) in enumerate(_BEARING_TIERS[_BEARING_START[n]:]):
            vw = (max(_w1(x["value"], "headline", vpt) for x in ms) + 0.08) if big else 0.0
            if vw > 2.4:
                continue
            ww = tw - (tx - x0) - (vw + 0.3 if big else 0.0)
            vh = _lh(vpt, "headline", 0.95) if big else 0.0
            for split in (False, True):
                if split:
                    if not any(x["text"] for x in ms):
                        continue
                    t_w = min(ww * 0.42, max(_w1(x["title"], "body_semibold", tpt) for x in ms) + 0.12)
                    b_w = ww - t_w - 0.3
                else:
                    t_w = b_w = ww
                if t_w < 1.6 or b_w < 2.0:
                    continue
                if not all(_n(x["title"], "body_semibold", tpt, t_w, 1.1) <= 2 and _n(x["text"], "body", bpt, b_w, 1.2) <= 2
                           for x in ms):
                    continue
                rows = []
                for x in ms:
                    th = _h(x["title"], "body_semibold", tpt, t_w, 1.1)
                    bh = _h(x["text"], "body", bpt, b_w, 1.2)
                    words = max(th, bh) if split else th + (0.06 + bh if bh else 0.0)
                    rows.append((th, bh, max(rd, words, vh) + rpad))
                block = gh + 0.34 + label_h + 0.08 + sum(r[2] for r in rows)
                score = gi + ci + (1 if len(g.lines) > 2 else 0) + (0.5 if split else 0)
                if block <= ROOM and (best is None or score < best[0]):
                    best = (score, dict(gpt=gpt, gh=gh, glines=len(g.lines), tpt=tpt, bpt=bpt, vpt=vpt, vw=vw, vh=vh, t_w=t_w,
                                        b_w=b_w, split=split, rows=rows, block=block))
    if best is None:
        return None
    p = best[1]
    p.update(ms=ms, n=n, big=big, d=d, ccx=ccx, x0=x0, tw=tw, rd=rd, tx=tx, label_h=label_h)
    return p


def _point(c, cx: float, cy: float, length: float, width: float, deg: int, *, name: str, lit: bool):
    """One thin point of the compass: a slender triangle whose base sits on the centre and whose tip reaches out.
    `deg` is where it points (0 north, 90 east)."""
    rad = math.radians(deg)
    mx, my = cx + math.sin(rad) * length / 2, cy - math.cos(rad) * length / 2
    col = _lit(c) if lit else c.s["text_muted"]
    if lit:
        fill = fx.linear([(col, 0, None), (c.s["brand"], 100, None)], 90)
        eff = fx.effects(fx.glow(col, 6, 40)) if c.dark else fx.effects(fx.shadow("sm", "002C28"))
    else:
        fill = fx.linear([(col, 0, 85), (col, 100, 55)], 90)
        eff = ""
    return c.shape("triangle", mx - width / 2, my - length / 2, width, length, name=name, role="diagram", rot=deg,
                   overlap_ok=True, fill_raw=fill, line_raw=NOLINE, effects_raw=eff)


@form("north_star", "compass", original="star", fits=lambda s: _compass_plan(s) is not None)
def north_star_compass(spec: dict, ctx: Ctx):
    """A compass rose at the left, built from a Ring and four thin points with the north one lit; the goal set beside
    it in headline type and the measures listed under it as numbered bearings. Suits a goal that reads as a
    direction, with measures that have a sentence each."""
    p = _compass_plan(spec)
    if p is None:
        return hand_back("north_star", spec, ctx, "north_star 'compass' holds 2-5 measures that all carry a value or none, "
                         "with titles and lines of two lines at most; drawn as the star")
    rec = ctx.deck.add("north_star", "Title Only")
    rec.meta["variant"] = "compass"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    ms, n, d, x0, tw, rd, tx = p["ms"], p["n"], p["d"], p["x0"], p["tw"], p["rd"], p["tx"]
    lit = _lit(c)
    y0 = TOP + (ROOM - p["block"]) * LIFT
    # the rose stands on the middle of the words beside it, and inside the frame
    reach_up, reach_dn = d / 2 + TIP_N, d / 2 + TIP
    ccy = min(max(y0 + p["block"] / 2, TOP + reach_up - 0.1), FLOOR - reach_dn)
    ccx = p["ccx"]

    ring = c.ring(ccx, ccy, d, name="Compass Ring", role="ring", thickness=0.1)[0]
    orbit = living.orbit(c, None, ccx, ccy, d + 0.3, name="Compass Card", alpha=45, width=0.9, period=42000)
    points = [_point(c, ccx, ccy, d / 2 + TIP, 0.2, deg, name=f"Compass Point {w}", lit=False)
              for deg, w in ((90, "East"), (180, "South"), (270, "West"))]
    north = _point(c, ccx, ccy, d / 2 + TIP_N, 0.26, 0, name="Compass Point North", lit=True)
    hub = c.shape("ellipse", ccx - 0.13, ccy - 0.13, 0.26, 0.26, name="Compass Hub", role="diagram", overlap_ok=True,
                  fill_raw=living.dot_fill(c, lit)[0], line_raw=NOLINE, effects_raw=living.dot_fill(c, lit)[1])

    goal = c.text(x0, y0, tw, p["gh"] + 0.06, _goal(spec), name="Goal", size=p["gpt"], min_size=p["gpt"], font_role="headline",
                  line_spacing=1.0, max_lines=3)
    ly = y0 + p["gh"] + 0.34
    label = _caps(c, x0, ly, tw, _label(spec, "measures"), name="Measures Label", color=c.accent_text, size=11, h=p["label_h"])
    y = ly + p["label_h"] + 0.08
    rows = []
    for i, x in enumerate(ms):
        th, bh, rh = p["rows"][i]
        rule = _hairline(c, x0, y, tw, name=f"Bearing {i + 1} Rule")
        top = y + (rh - (max(rd, th + (0.06 + bh if bh and not p["split"] else 0.0), max(th, bh) if p["split"] else 0.0, p["vh"]))) / 2
        fl = _fl(p["tpt"], 1.1)
        ring_i, num = _numbered_ring(c, x0 + rd / 2, top + max(rd, fl) / 2, rd, i + 1, name=f"Bearing {i + 1}")
        ty = top + max(0.0, (rd - fl) / 2)
        title = c.text(p["tx"], ty, p["t_w"], th + 0.05, x["title"], name=f"Bearing {i + 1} Title", size=p["tpt"],
                       min_size=p["tpt"], font_role="body_semibold", line_spacing=1.1, max_lines=2)
        body = None
        if x["text"]:
            bx, by = (p["tx"] + p["t_w"] + 0.3, ty + (fl - _fl(p["bpt"], 1.2)) * 0.6) if p["split"] else (p["tx"], ty + th + 0.06)
            body = c.text(bx, by, p["b_w"], bh + 0.05, x["text"], name=f"Bearing {i + 1} Text", size=p["bpt"],
                          min_size=p["bpt"], color=c.s["text_secondary"], line_spacing=1.2, max_lines=2)
        val = None
        if p["big"]:
            vy = ty + fl / 2 - p["vh"] * 0.56
            val = c.text(R - p["vw"], vy, p["vw"], p["vh"] + 0.04, x["value"], name=f"Bearing {i + 1} Value",
                         size=p["vpt"], min_size=p["vpt"], font_role="headline", number=True, align="r", line_spacing=0.95,
                         max_lines=1, autofit=False, balance=False)
        rows.append((rule, ring_i, num, title, body, val))
        y += rh

    # ---- motion: the goal first, the rose with it, then the bearings one by one
    m.add(goal, "fade", "after", dur=550, level="subtle")
    m.add(ring, "wheel", "with", delay=120, dur=1100)
    for k, pt in enumerate(points):
        m.add(pt, "zoom_fade", "with", delay=520 + 80 * k, dur=420, scale_from=0.3)
    m.add(north, "zoom_fade", "with", delay=820, dur=520, scale_from=0.2, level="subtle")
    m.add(hub, "zoom_fade", "with", delay=900, dur=300, scale_from=0.3)
    if orbit is not None and living.alive(m):
        m.add(orbit, "fade", "with", delay=1000, dur=800, level="subtle", ambient=True)
        m.add(orbit, "spin_slow", "with", delay=1000, dur=42000, repeat=-1, ambient=True, turn=360, level="subtle")
    m.add(label, "fade", "after", dur=350)
    for i, (rule, ring_i, num, title, body, val) in enumerate(rows):
        trig = m.step if i == 0 else "with"
        dl = 0 if i == 0 else i * 170
        m.add(rule, "wipe", trig, direction="left", delay=dl, dur=450)
        m.add(ring_i, "zoom_fade", "with", delay=dl + 100, dur=380, scale_from=0.4)
        m.add(num, "fade", "with", delay=dl + 160, dur=300)
        m.add(title, "fade", "with", delay=dl + 180, dur=380)
        m.add(body, "fade", "with", delay=dl + 240, dur=380)
        m.add(val, "zoom_fade", "with", delay=dl + 260, dur=420, scale_from=0.85)
    living.halo(c, m, hub, pad=0.06, delay=1100, period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== change_impact
_LEVEL_WORDS = {"low": 1, "light": 1, "minor": 1, "medium": 2, "moderate": 2, "med": 2, "high": 3, "major": 3, "heavy": 3}


def _level(v) -> int | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)) and 1 <= int(v) <= 3:
        return int(v)
    t = str(v or "").strip().lower()
    if t.isdigit() and 1 <= int(t) <= 3:
        return int(t)
    return _LEVEL_WORDS.get(t)


def _impacts(spec: dict) -> list[dict]:
    out = []
    for x in spec.get("impacts") or []:
        if isinstance(x, dict) and str(x.get("who") or "").strip():
            out.append({"who": str(x["who"]).strip(), "what": str(x.get("what_changes") or "").strip(),
                        "level": _level(x.get("level")), "support": str(x.get("support") or "").strip()})
    return out


def _change(spec: dict) -> str:
    return str(spec.get("change") or "").strip()


def _meter(c, x: float, base: float, level: int | None, *, name: str, container=None) -> list:
    """A three-step level meter: bars rising left to right, lit up to the level, the rest drawn as empty outlines.
    The height of the lit run tells the level before its colour or the word beside it does."""
    lit = _lit(c)
    out = []
    for k in range(3):
        h = METER_H[k]
        bx, by = x + k * (METER_BW + METER_GAP), base - h
        on = level is not None and k < level
        if on:
            hot = level == 3 and c.dark
            el = c.shape("roundRect", bx, by, METER_BW, h, name=f"{name} Bar {k + 1}", role="diagram", fill=lit,
                         adj={"adj": 22000}, overlap_ok=True, container=container,
                         effects_raw=fx.effects(fx.glow(lit, 4, 32)) if hot else None)
        else:
            el = c.shape("roundRect", bx + 0.006, by + 0.006, METER_BW - 0.012, h - 0.012, name=f"{name} Bar {k + 1}",
                         role="diagram", adj={"adj": 22000}, overlap_ok=True, container=container, fill_raw="<a:noFill/>",
                         line_raw=c.line_xml(c.s["text_secondary"], 1.0, alpha=85), effects_raw="")
        out.append(el)
    return out


METER_BW, METER_GAP = 0.15, 0.07
METER_W = 3 * METER_BW + 2 * METER_GAP


# ------------------------------------------------------------------ change_impact: grid
_GRID_TIERS = ((24, 20), (22, 18.5), (20, 17), (19, 16), (18, 15), (17, 14.5), (16, 14), (15, 13.5), (14, 13), (13.5, 12.5), (13, 12), (12.5, 11.5),
               (12, 11), (11.5, 10.5), (11, 10.5))
_GRID_START = {1: 0, 2: 0, 3: 3, 4: 4, 5: 5, 6: 6}
_GRID_LOW = {1: 1.4, 2: 1.4, 3: 1.05, 4: 0.86, 5: 0.7, 6: 0.6}      # a row is at least this tall: few rows still fill
METER_H = (0.12, 0.18, 0.24)


def _grid_plan(spec: dict):
    """The grid's columns, type sizes and row heights. The who column takes what its longest name needs; what changes
    and support share the rest. `tight` says the words are past what the rows hold at their smallest type (the kind's
    own layout still draws them, as small as they go)."""
    im = _impacts(spec)[:6]
    n = len(im)
    if not 1 <= n <= 6:
        return None
    has_lv, has_sup = any(x["level"] for x in im), any(x["support"] for x in im)
    pad, colgap = 0.3, 0.34
    head = 0.36
    inner = CW - 2 * pad
    word_w = max(_caps_w(_label(spec, k), 11, 1.2) for k in ("1", "2", "3", "unrated")) + 0.04 if has_lv else 0.0
    lv_w = (METER_W + 0.16 + word_w + colgap) if has_lv else 0.0
    rest = inner - lv_w
    ch_h = 0.52 if _change(spec) else 0.0
    gap = {1: 0.12, 2: 0.12, 3: 0.1, 4: 0.1, 5: 0.08, 6: 0.07}[n]
    vpad = {1: 0.2, 2: 0.2, 3: 0.18, 4: 0.14, 5: 0.11, 6: 0.1}[n]
    plan, best = None, None
    for ti, (tpt, bpt) in enumerate(_GRID_TIERS[_GRID_START[n]:]):
        who_w = min(rest * 0.3, max(1.5, max(_w1(x["who"], "body_semibold", tpt) for x in im) + 0.12))
        left = rest - who_w - colgap
        what_w = (left * 0.58 - colgap) if has_sup else left
        sup_w = left * 0.42 if has_sup else 0.0
        ok = all(_n(x["who"], "body_semibold", tpt, who_w, 1.1) <= 2 and _n(x["what"], "body", bpt, what_w, 1.2) <= 3 and
                 _n(x["support"], "body", bpt, sup_w, 1.2) <= 3 for x in im)
        hs = [max(_h(x["who"], "body_semibold", tpt, who_w, 1.1), _h(x["what"], "body", bpt, what_w, 1.2),
                  _h(x["support"], "body", bpt, sup_w, 1.2) if has_sup else 0.0, METER_H[2] if has_lv else 0.0) + 2 * vpad
              for x in im]
        fixed = ch_h + head + gap * (n - 1)
        plan = dict(im=im, n=n, has_lv=has_lv, has_sup=has_sup, pad=pad, colgap=colgap, head=head, word_w=word_w, lv_w=lv_w,
                    who_w=who_w, what_w=what_w, sup_w=sup_w, ch_h=ch_h, gap=gap, tpt=tpt, bpt=bpt, hs=hs,
                    total=fixed + sum(hs), tight=not (ok and fixed + sum(hs) <= ROOM))
        if plan["tight"]:
            continue
        # rows of one height read as a register; a tier or two smaller is worth it, more is not
        even = [max(max(hs), _GRID_LOW[n])] * n
        if fixed + sum(even) <= ROOM:
            cand = (ti, dict(plan, hs=even, total=fixed + sum(even)))
        else:
            low = [max(h, _GRID_LOW[n]) for h in hs]
            cand = (ti + 2.5, dict(plan, hs=low, total=fixed + sum(low)) if fixed + sum(low) <= ROOM else plan)
        if best is None or cand[0] < best[0]:
            best = cand
        if fixed + sum(even) <= ROOM:
            break
    if best is not None:
        return best[1]
    if plan["tight"] and plan["total"] > ROOM:
        # the kind's own layout: squeeze the rows to the room there is; the words shrink inside them
        spare = ROOM - ch_h - head - gap * (n - 1)
        k = spare / sum(plan["hs"])
        plan.update(hs=[h * k for h in plan["hs"]], total=ROOM)
    return plan


def _even(items: list[dict], key: str) -> bool:
    have = [bool(x[key]) for x in items]
    return all(have) or not any(have)


def _grid_fit(spec: dict) -> bool:
    im = _impacts(spec)
    if not 2 <= len(im) <= 6 or not _even(im, "level") or not _even(im, "support"):
        return False
    p = _grid_plan(spec)
    return p is not None and not p["tight"]


def _change_tag(c, spec: dict, y: float, w: float):
    """The change itself, when the spec names it: a lit tag and the words beside it, over the grid."""
    word = _label(spec, "change")
    tw = _caps_w(word, 11, 1.4) + 0.36
    fill = c.s["brand"]
    tag = c.shape("roundRect", L, y + 0.04, tw, 0.34, name="Change Tag", role="diagram", fill=fill, adj={"adj": 50000})
    lab = _caps(c, L, y + 0.04, tw, word, name="Change Tag Label", color=c.ink(fill), size=11, align="ctr", h=0.34,
                container=tag.id)
    text = c.text(L + tw + 0.2, y, w - tw - 0.2, 0.42, _change(spec), name="Change", size=17, min_size=13,
                  font_role="body_semibold", anchor="ctr", max_lines=1, balance=False)
    return [tag, lab, text]


@kind("change_impact", group="narrative",
      purpose="Who a change touches and how much: each group of people, what changes for them and the support they get.",
      use_when="A rollout, a migration or a reorganisation that must show it thought about people. 2-6 groups, each "
               "with what changes for them and, on every group or none, a level from 1 (light) to 3 (most affected) "
               "and the support offered. `change` names the change itself. `variant: rings` sets the groups on three "
               "rings round the change, the most affected closest.",
      required=["headline", "impacts"], optional=["kicker", "change", "source", "labels"],
      limits={"impacts": [2, 6], "who_words": 4, "what_changes_words": 14, "support_words": 8, "change_words": 8},
      motion="The rows rise one by one; each level meter fills bar by bar as its row lands.",
      original="grid", fits=_grid_fit, signature={"impacts"}, aliases=("stakeholder_impact", "impact_map"))
def change_impact(spec: dict, ctx: Ctx):
    """One row per group of people: who at the left, what changes for them in the middle, a three-step level meter and
    the support they are offered at the right. Suits a rollout read row by row, like a register."""
    im = clamp_items(_impacts(spec), 2, 6, ctx, "change_impact.impacts")
    rec = ctx.deck.add("change_impact", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _grid_plan({**spec, "impacts": im})
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these groups carry more words than the rows hold (who in 4 words, "
                            "what changes in 14, support in 8); they are set as small as they go")
    for key, what in (("level", "a level"), ("support", "a support line")):
        if not _even(im, key):
            ctx.warnings.append(f"slide {ctx.slide_no}: only some groups have {what}; give every group one, or none")
    n, pad, colgap = p["n"], p["pad"], p["colgap"]
    total = min(p["total"], ROOM)
    y0 = TOP + (ROOM - total) * LIFT
    quiet = _caption(c)
    change = _change_tag(c, spec, y0, CW) if _change(spec) else []
    hy = y0 + p["ch_h"]
    xw = L + pad
    xt = xw + p["who_w"] + colgap
    xl = xt + p["what_w"] + colgap
    xs = xl + p["lv_w"]
    heads = [_caps(c, xw, hy, p["who_w"], _label(spec, "who"), name="Column Who", color=quiet),
             _caps(c, xt, hy, p["what_w"], _label(spec, "what"), name="Column What", color=quiet)]
    if p["has_lv"]:
        heads.append(_caps(c, xl, hy, p["lv_w"] - colgap, _label(spec, "level"), name="Column Level", color=quiet))
    if p["has_sup"]:
        heads.append(_caps(c, xs, hy, p["sup_w"], _label(spec, "support"), name="Column Support", color=quiet))
    slack = 1 if p["tight"] else 0
    y = hy + p["head"]
    made = []
    for i, x in enumerate(im):
        h = p["hs"][i]
        row = c.panel(L, y, CW, h, name=f"Group {i + 1}")
        on = {"container": row.id}
        cells = [_cell(c, xw, y + 0.06, p["who_w"], h - 0.12, x["who"], name=f"Group {i + 1} Who", size=p["tpt"],
                       min_size=min(p["tpt"], 10.5), font_role="body_semibold", line_spacing=1.1, anchor="ctr",
                       max_lines=2 + slack, balance=False, **on)]
        if x["what"]:
            cells.append(_cell(c, xt, y + 0.06, p["what_w"], h - 0.12, x["what"], name=f"Group {i + 1} What", size=p["bpt"],
                               min_size=min(p["bpt"], 10.5), line_spacing=1.2, anchor="ctr", max_lines=3 + slack,
                               balance=False, **on))
        bars, word = [], None
        if p["has_lv"]:
            base = y + h / 2 + METER_H[2] / 2
            bars = _meter(c, xl, base, x["level"], name=f"Group {i + 1} Level", container=row.id)
            lw = _label(spec, str(x["level"])) if x["level"] else _label(spec, "unrated")
            word = _caps(c, xl + METER_W + 0.16, y + h / 2 - 0.13, p["word_w"], lw, name=f"Group {i + 1} Level Word",
                         size=11, spacing=1.2, h=0.26, color=c.s["text"] if x["level"] == 3 else c.s["text_secondary"], **on)
            word.meta["tabular"] = True
        if p["has_sup"] and x["support"]:
            cells.append(_cell(c, xs, y + 0.06, p["sup_w"], h - 0.12, x["support"], name=f"Group {i + 1} Support",
                               size=p["bpt"], min_size=min(p["bpt"], 10.5), color=c.s["text_secondary"], line_spacing=1.2,
                               anchor="ctr", max_lines=3 + slack, balance=False, **on))
        made.append((row, cells, bars, word))
        y += h + p["gap"]

    # ---- motion: the change, the heads, then the rows with their meters filling
    m.stagger(change, "fade", first="after", gap=90, dur=380)
    m.stagger(heads, "fade", first="after", gap=60, dur=320)
    for i, (row, cells, bars, word) in enumerate(made):
        d = i * 120
        m.add(row, "float_up", "after" if i == 0 else "with", delay=d, dur=520, offset=0.02)
        for k, e in enumerate(cells):
            m.add(e, "fade", "with", delay=d + 140 + k * 60, dur=380)
        for k, b in enumerate(bars):
            m.add(b, "wipe", "with", direction="bottom", delay=d + 300 + k * 110, dur=280, level="subtle")
        m.add(word, "fade", "with", delay=d + 520, dur=300, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ change_impact: rings
RING_R = (0.94, 1.44, 1.94)         # the rings for levels 3, 2 and 1: the most affected sit closest to the change
DISC_R = 0.62
_RINGS_TIERS = ((18, 15), (17, 14.5), (16, 14), (15, 13.5), (14.5, 13), (14, 12.5), (13.5, 12), (13, 11.5), (12.5, 11))
_RINGS_START = {2: 0, 3: 0, 4: 1, 5: 2, 6: 3}


def _rings_words(spec: dict) -> int:
    im = _impacts(spec)
    from .base import words as _wc
    own = sum(_wc(x) for x in (spec.get("headline") or "", spec.get("kicker") or "", _change(spec) or _label(spec, "change"),
                                spec.get("source") or ""))
    return own + 3 + sum(_wc(x["who"]) + _wc(x["what"]) + _wc(x["support"]) for x in im) + (1 if spec.get("source") else 0)


def _rings_plan(spec: dict):
    im = _impacts(spec)
    n = len(im)
    if not 2 <= n <= 6 or n != len(spec.get("impacts") or []):
        return None
    if not all(x["level"] for x in im) or not _even(im, "support"):
        return None                                     # every group needs its ring; a support line on all or none
    if _rings_words(spec) > 70:
        return None                                     # the words would crowd the rings: the grid holds more
    ch = _change(spec) or _label(spec, "change")
    cx, cy = L + CW / 2, TOP + ROOM / 2
    cw_ = cx - RING_R[2] - 0.42 - L                     # each column of labels
    inner = 2 * DISC_R * 0.74
    cpt = next((pt for pt in (17, 16, 15, 14, 13) if _n(ch, "body_semibold", pt, inner, 1.05) <= 3 and
                _h(ch, "body_semibold", pt, inner, 1.05) <= 2 * DISC_R * 0.7), None)
    if cpt is None:
        return None
    left = list(range((n + 1) // 2))
    right = list(range((n + 1) // 2, n))
    has_sup = bool(im[0]["support"])
    for tpt, bpt in _RINGS_TIERS[_RINGS_START[n]:]:
        spt = max(10.5, bpt - 1)
        sw = cw_ - ARROW
        ok = all(_n(x["who"], "body_semibold", tpt, cw_, 1.1) <= 2 and _n(x["what"], "body", bpt, cw_, 1.2) <= 3 and
                 (not has_sup or _n(x["support"], "body_semibold", spt, sw, 1.1) <= 1) for x in im)
        if not ok:
            continue
        blocks = []
        for x in im:
            th = _h(x["who"], "body_semibold", tpt, cw_, 1.1)
            bh = _h(x["what"], "body", bpt, cw_, 1.2)
            sh = _lh(spt, "body_semibold", 1.1) if has_sup else 0.0
            blocks.append((th, bh, sh, th + (0.05 + bh if bh else 0.0) + (0.1 + sh if sh else 0.0)))
        gap = 0.34
        cols = [sum(blocks[i][3] for i in side) + gap * (len(side) - 1) for side in (left, right) if side]
        if max(cols) <= ROOM:
            return dict(im=im, n=n, cx=cx, cy=cy, cw=cw_, cpt=cpt, ch=ch, tpt=tpt, bpt=bpt, spt=spt, blocks=blocks, gap=gap,
                        left=left, right=right, has_sup=has_sup, cols=cols)
    return None


ARROW = 0.32                        # the small arrow a support line stands behind, and the gap to its words


def _arrow(c, x: float, y: float, *, name: str, color: str, length: float = 0.2, back: bool = False):
    a, b = ((x + length, y), (x, y)) if back else ((x, y), (x + length, y))
    return living.link(c, living.Path.line(a, b), name=name, color=color, width=1.5, tail="triangle")


@form("change_impact", "rings", original="grid", fits=lambda s: _rings_plan(s) is not None)
def change_impact_rings(spec: dict, ctx: Ctx):
    """The change at the centre and each group as a marker on one of three rings by how much it touches them, the most
    affected closest, with its words outside the rings. Suits a few groups where the picture of near and far says it."""
    p = _rings_plan(spec)
    if p is None:
        return hand_back("change_impact", spec, ctx, "change_impact 'rings' needs a level on every group, a support line on "
                         "all or none and about 50 words in all; drawn as the grid")
    rec = ctx.deck.add("change_impact", "Title Only")
    rec.meta["variant"] = "rings"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    im, cx, cy, cw_ = p["im"], p["cx"], p["cy"], p["cw"]
    lit = _lit(c)
    # ---- the rings, each broken at its foot by the word for its level
    rings, words = [], []
    for lv, r in zip((3, 2, 1), RING_R):
        word = _label(spec, str(lv))
        ww = _caps_w(word, 10.5, 1.4)
        half = math.degrees(math.asin(min(0.95, (ww / 2 + 0.08) / r)))
        col = lit if lv == 3 else c.s["brand"] if lv == 2 else c.s["text_muted"]
        el = c.arc(cx, cy, 2 * r, 90 + half, 90 - half, name=f"Ring {word}", color=col, thickness=0.028 / r,
                   alpha=None if lv == 3 else 85 if lv == 2 else 70, role="diagram",
                   effects_raw=fx.effects(fx.glow(lit, 4, 30)) if (lv == 3 and c.dark) else "")
        el.overlap_ok = True
        rings.append(el)
        words.append(_caps(c, cx - ww / 2 - 0.1, cy + r - 0.12, ww + 0.2, word, name=f"Ring {word} Label", size=10.5,
                           align="ctr", color=c.s["text"] if lv == 3 else _caption(c)))
    # ---- the change at the centre, on a lit disc
    d = 2 * DISC_R
    if c.dark:
        dfill = fx.radial([("128461", 0, 95), ("005543", 60, 94), ("003E34", 100, 92)], cx=35, cy=30)
        deff = fx.effects(fx.glow(HILITE, 8, 22), fx.shadow("lg"))
        res = "005543"
    else:
        dfill = fx.linear([("128461", 0, None), ("006F53", 100, None)], 45)
        deff = fx.effects(fx.shadow("lg", "002C28"))
        res = "006F53"
    disc = c.shape("ellipse", cx - DISC_R, cy - DISC_R, d, d, name="The Change", role="diagram", fill_raw=dfill,
                   line_raw=NOLINE, effects_raw=deff, overlap_ok=True)
    disc.fill = res
    inner = d * 0.74
    ctext = c.text(cx - inner / 2, cy - DISC_R * 0.7, inner, DISC_R * 1.4, p["ch"], name="The Change Text", size=p["cpt"],
                   min_size=p["cpt"], font_role="body_semibold", color=WHITE, align="ctr", anchor="ctr", line_spacing=1.05,
                   max_lines=3, container=disc.id)
    ripple = None
    if not _calm(c):
        ripple = c.shape("donut", cx - DISC_R, cy - DISC_R, d, d, name="Change Ripple", role="decor", overlap_ok=True,
                         adj={"adj": 3000}, fill_raw=fx.ring_fill(lit, 70), line_raw=NOLINE)
        ripple.meta["decor"] = "light"
        c.place_before(ripple, disc)
    # ---- the groups: words outside the rings, a marker on the ring for their level, a quiet leader between
    made = []
    for side, idx in (("l", p["left"]), ("r", p["right"])):
        if not idx:
            continue
        col_h = sum(p["blocks"][i][3] for i in idx) + p["gap"] * (len(idx) - 1)
        y = cy - col_h / 2
        tx = L if side == "l" else R - cw_
        al = "r" if side == "l" else "l"
        for i in idx:
            x = im[i]
            th, bh, sh, bk = p["blocks"][i]
            who = c.text(tx, y, cw_, th + 0.05, x["who"], name=f"Group {i + 1} Who", size=p["tpt"], min_size=p["tpt"],
                         font_role="body_semibold", line_spacing=1.1, align=al, max_lines=2)
            what = c.text(tx, y + th + 0.05, cw_, bh + 0.05, x["what"], name=f"Group {i + 1} What", size=p["bpt"],
                          min_size=p["bpt"], color=c.s["text_secondary"], line_spacing=1.2, align=al, max_lines=3) \
                if x["what"] else None
            sup = arrow = None
            if x["support"]:
                sy = y + th + (0.05 + bh if bh else 0.0) + 0.1
                sw = _w1(x["support"], "body_semibold", p["spt"]) + 0.04
                sx = tx + cw_ - sw if side == "l" else tx + ARROW
                sup = c.text(sx, sy, sw + 0.02, sh + 0.05, x["support"], name=f"Group {i + 1} Support", size=p["spt"],
                             min_size=p["spt"], font_role="body_semibold", color=c.accent_text, line_spacing=1.1,
                             max_lines=1, autofit=False, balance=False)
                arrow = _arrow(c, sx - ARROW, sy + 0.55 * _fl(p["spt"], 1.1), name=f"Group {i + 1} Arrow", color=lit)
            # the marker sits on its ring level with the group's name, as near as the ring allows
            r = RING_R[3 - x["level"]]
            ay = y + _fl(p["tpt"], 1.1) / 2
            dy = max(-0.8 * r, min(0.8 * r, ay - cy))
            mx = cx - math.sqrt(r * r - dy * dy) if side == "l" else cx + math.sqrt(r * r - dy * dy)
            my = cy + dy
            mk = c.shape("ellipse", mx - 0.13, my - 0.13, 0.26, 0.26, name=f"Group {i + 1} Marker", role="diagram",
                         fill=lit, overlap_ok=True)
            end = (tx + cw_ + 0.12, ay) if side == "l" else (tx - 0.12, ay)
            start = (mx - 0.15, my) if side == "l" else (mx + 0.15, my)
            leader = living.link(c, living.Path.line(start, end), name=f"Group {i + 1} Leader", lit=False,
                                 color=c.s["text_muted"], width=0.9, alpha=70)
            made.append((who, what, sup, arrow, mk, leader))
            y += bk + p["gap"]
    # ---- motion: the change, the rings outward, then each group: its marker, its leader, its words
    m.add(disc, "zoom_fade", "after", dur=600, scale_from=0.6, level="subtle")
    m.add(ctext, "fade", "with", delay=200, dur=400, level="subtle")
    for k, (el, w) in enumerate(zip(rings, words)):
        m.add(el, "zoom_fade", "with", delay=300 + k * 160, dur=600, scale_from=0.7)
        m.add(w, "fade", "with", delay=500 + k * 160, dur=300)
    for i, (who, what, sup, arrow, mk, leader) in enumerate(made):
        trig = m.step if i == 0 else "with"
        dl = 0 if i == 0 else i * 200
        m.add(mk, "zoom_fade", trig, delay=dl, dur=360, scale_from=0.3, level="subtle")
        m.add(leader, "wipe", "with", direction=leader.meta["direction"], delay=dl + 120, dur=380)
        m.add(who, "fade", "with", delay=dl + 220, dur=380, level="subtle")
        m.add(what, "fade", "with", delay=dl + 280, dur=380)
        m.add(arrow, "wipe", "with", direction="left", delay=dl + 340, dur=260)
        m.add(sup, "fade", "with", delay=dl + 360, dur=320)
    if ripple is not None and living.alive(m):
        m.add(ripple, "ripple", "with", delay=900, dur=3600, repeat=-1, ambient=True, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== standards
_STATE_WORDS = {"covered": "covered", "supported": "covered", "support": "covered", "yes": "covered", "full": "covered",
                "met": "covered", "partial": "partial", "partly": "partial", "partly_supported": "partial", "some": "partial",
                "in_part": "partial", "roadmap": "roadmap", "on_the_roadmap": "roadmap", "planned": "roadmap",
                "future": "roadmap", "next": "roadmap", "later": "roadmap"}
STATES = ("covered", "partial", "roadmap")


def _state(v) -> str | None:
    return _STATE_WORDS.get(str(v or "").strip().lower().replace(" ", "_").replace("-", "_"))


def _frameworks(spec: dict) -> list[dict]:
    out = []
    for x in spec.get("frameworks") or []:
        if isinstance(x, str):
            x = {"name": x}
        if isinstance(x, dict) and str(x.get("name") or "").strip():
            out.append({"name": str(x["name"]).strip(), "state": _state(x.get("state")), "note": str(x.get("note") or "").strip()})
    return out


def _state_color(c, state: str | None) -> str:
    return _lit(c) if state == "covered" else c.s["brand"] if state == "partial" else c.s["text_muted"]


def _state_ink(c, state: str | None, fill: str | None = None) -> str:
    """The colour of a state's word: lit for supported, plain for partly, quiet for the roadmap."""
    return c.accent_text if state == "covered" else c.s["text"] if state == "partial" else c.s["text_secondary"]


def _state_mark(c, cx: float, cy: float, d: float, state: str | None, *, name: str, container=None) -> list:
    """A state told by shape as well as colour: a full disc (supported), a half-filled ring (partly), an open ring
    (on the roadmap). The first element is the mark; the rest belong to it."""
    col = _state_color(c, state)
    x, y = cx - d / 2, cy - d / 2
    if state == "covered":
        el = c.shape("ellipse", x, y, d, d, name=f"{name} Mark", role="diagram", fill=col, overlap_ok=True, container=container,
                     effects_raw=fx.effects(fx.glow(col, 5, 40)) if c.dark else None)
        return [el]
    ring = c.shape("donut", x, y, d, d, name=f"{name} Mark", role="diagram", fill=col, overlap_ok=True, container=container,
                   adj={"adj": 11000 if state == "partial" else 9000})
    if state != "partial":
        return [ring]
    i = d * 0.2
    half = c.shape("pie", x + i, y + i, d - 2 * i, d - 2 * i, name=f"{name} Mark Half", role="diagram", fill=col,
                   overlap_ok=True, container=container, adj={"adj1": 16200000, "adj2": 5400000})
    return [ring, half]


# ------------------------------------------------------------------ standards: badges
_BADGE_NAME = (30, 28, 26, 24, 22, 20, 19, 18, 17, 16, 15, 14, 13)
MARK_DEG = -45                      # where the state mark breaks the rim: upper right


def _badge_inner(d: float) -> float:
    return d * 0.66


def _badges_plan(spec: dict, *, strict: bool = True):
    """The badge size, arrangement (caption beside or beneath) and type sizes, the largest badge that holds every name
    and caption. With `strict` off it returns the smallest arrangement even when the words overrun it."""
    fw = _frameworks(spec)[:8]
    n = len(fw)
    if not 1 <= n <= 8:
        return None
    rows = 1 if n <= 4 else 2
    cols = n if rows == 1 else (n + 1) // 2
    cgap = 0.34 if cols <= 3 else 0.26
    rgap = 0.24
    cell = (CW - (cols - 1) * cgap) / cols
    row_h = (ROOM - (rows - 1) * rgap) / rows
    wpt = 20 if n <= 2 else 16 if n <= 3 else 15 if n <= 4 else 13.5
    npt_note = 16 if n <= 2 else 14 if n <= 3 else 13 if n <= 4 else 12
    fallback = None
    d = min(2.9 if n <= 2 else 2.5, row_h, cell - 0.3)
    while d >= 0.95:
        for side in (True, False):
            cap_w = cell - d - 0.3 if side else cell
            if cap_w < (2.2 if side else 1.4):
                continue
            words = [_label(spec, x["state"]) if x["state"] else "" for x in fw]
            if not all(_n(w, "body_semibold", wpt, cap_w, 1.1) <= 1 for w in words if w):
                continue
            notes_ok = all(_n(x["note"], "body", npt_note, cap_w, 1.2) <= (3 if side else 2) for x in fw)
            nh = max((_h(x["note"], "body", npt_note, cap_w, 1.2) for x in fw), default=0.0)
            wh = _lh(wpt, "body_semibold", 1.1)
            cap_h = wh + (0.06 + nh if nh else 0.0)
            need = max(d, cap_h) if side else d + 0.18 + cap_h
            inner = _badge_inner(d)
            npt = next((pt for pt in _BADGE_NAME if pt <= d * 16 and
                        all(_n(x["name"], "headline", pt, inner, 1.0) <= 2 for x in fw) and
                        max(_h(x["name"], "headline", pt, inner, 1.0) for x in fw) <= d * 0.56), None)
            plan = dict(fw=fw, n=n, rows=rows, cols=cols, cgap=cgap, rgap=rgap, cell=cell, row_h=row_h, d=d, side=side,
                        cap_w=cap_w, wpt=wpt, npt_note=npt_note, npt=npt or _BADGE_NAME[-1], wh=wh, nh=nh, cap_h=cap_h,
                        need=need, words=words, tight=False)
            if need <= row_h and npt is not None and notes_ok:
                return plan
            fallback = fallback or None
            if d <= 1.0:
                fallback = dict(plan, tight=True)
        d = round(d - 0.05, 3)
    return None if strict else fallback


def _badges_fit(spec: dict) -> bool:
    fw = _frameworks(spec)
    return 2 <= len(fw) <= 8 and len(fw) == len(spec.get("frameworks") or []) and \
        all(x["state"] for x in fw) and _badges_plan(spec) is not None


@kind("standards", group="proof",
      purpose="Which frameworks and regulations the design supports, in part or on the roadmap.",
      use_when="A proposal or review where the buyer reports against named standards (ISO 27001, NIS2, PCI DSS). 2-8 "
               "frameworks, each with a state: covered (the design supports it), partial or roadmap, and an optional short "
               "note. Say what the design supports, never that Cato holds a certificate, and keep a source line that names "
               "who confirmed it. `variant: grid` sets them as a matrix with a column per state.",
      required=["headline", "frameworks"], optional=["kicker", "source", "labels"],
      limits={"frameworks": [2, 8], "name_chars": 14, "note_words": 9},
      motion="Each badge lands in reading order; its rim fills to its state and the state mark settles on it.",
      original="badges", fits=_badges_fit, signature={"frameworks"}, aliases=("regulations", "standards_map"))
def standards(spec: dict, ctx: Ctx):
    """Each framework as a round badge built from a Ring with its name inside; the rim fills to the state and a mark on
    the rim (full, half or open) says it again, with the word beneath. Suits a handful of standards at a glance."""
    fw = clamp_items(_frameworks(spec), 2, 8, ctx, "standards.frameworks")
    rec = ctx.deck.add("standards", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    sp = {**spec, "frameworks": [{"name": x["name"], "state": x["state"], "note": x["note"]} for x in fw]}
    p = _badges_plan(sp) or _badges_plan(sp, strict=False)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these frameworks carry more words than the badges hold (names of "
                            "14 characters, notes of 9 words); they are set as small as they go")
    if any(not x["state"] for x in fw):
        ctx.warnings.append(f"slide {ctx.slide_no}: a framework has no state the badge can show; use covered, partial "
                            "or roadmap")
    n, d, rows, cols = p["n"], p["d"], p["rows"], p["cols"]
    block = rows * p["need"] + (rows - 1) * p["rgap"]
    y0 = TOP + (ROOM - block) * LIFT
    lit = _lit(c)
    dm = max(0.3, min(0.46, d * 0.2))
    thick = max(0.05, min(0.09, d * 0.035))
    made = []
    for i, x in enumerate(fw):
        r_, k = divmod(i, cols)
        in_row = cols if r_ < rows - 1 or n % cols == 0 else n % cols
        row_w = in_row * p["cell"] + (in_row - 1) * p["cgap"]
        x0 = L + (CW - row_w) / 2 + k * (p["cell"] + p["cgap"])
        y = y0 + r_ * (p["need"] + p["rgap"])
        if p["side"]:
            bx, by = x0, y + (p["need"] - d) / 2
        else:
            bx, by = x0 + (p["cell"] - d) / 2, y
        cx, cy = bx + d / 2, by + d / 2
        # the badge: a disc in the look's material inside a Ring whose lit run is the state
        inset = thick + 0.07
        disc = c.panel(bx + inset, by + inset, d - 2 * inset, d - 2 * inset, name=f"Framework {i + 1}", prst="ellipse")
        rr = d / 2 - thick / 2
        gap = math.degrees(math.asin(min(0.9, (dm / 2 + 0.05) / rr)))
        a0, a1 = (MARK_DEG + gap) % 360, (MARK_DEG - gap) % 360      # PowerPoint keeps arc angles in 0-360
        track = c.arc(cx, cy, d, a0, a1, name=f"Framework {i + 1} Rim", color=c.s["text_muted"], thickness=thick / d,
                      alpha=40 if x["state"] != "roadmap" else 70)
        run = None
        if x["state"] in ("covered", "partial"):
            end = a1 if x["state"] == "covered" else (a0 + (360 - 2 * gap) * 0.5) % 360
            run = c.arc(cx, cy, d, a0, end, name=f"Framework {i + 1} Rim Lit", color=_state_color(c, x["state"]),
                        thickness=thick / d, effects_raw=fx.effects(fx.glow(lit, 4, 30)) if c.dark and x["state"] == "covered" else None)
        mx = cx + rr * math.cos(math.radians(MARK_DEG))
        my = cy + rr * math.sin(math.radians(MARK_DEG))
        mark = _state_mark(c, mx, my, dm, x["state"], name=f"Framework {i + 1}") if x["state"] else []
        inner = _badge_inner(d)
        name = c.text(cx - inner / 2, cy - d * 0.3, inner, d * 0.6, x["name"], name=f"Framework {i + 1} Name", size=p["npt"],
                      min_size=min(p["npt"], 12), font_role="headline", align="ctr", anchor="ctr", line_spacing=1.0,
                      max_lines=2 + (1 if p["tight"] else 0), container=disc.id)
        # the words: the state, then the note
        if p["side"]:
            tx, ty, al = bx + d + 0.3, y + (p["need"] - p["cap_h"]) / 2, "l"
        else:
            tx, ty, al = x0, by + d + 0.18, "ctr"
        word = None
        if p["words"][i]:
            word = c.text(tx, ty, p["cap_w"], p["wh"] + 0.04, p["words"][i], name=f"Framework {i + 1} State",
                          size=p["wpt"], min_size=p["wpt"], font_role="body_semibold", color=_state_ink(c, x["state"]),
                          align=al, line_spacing=1.1, max_lines=1, balance=False)
        note = None
        if x["note"]:
            note = c.text(tx, ty + p["wh"] + 0.06, p["cap_w"], p["nh"] + 0.05, x["note"], name=f"Framework {i + 1} Note",
                          size=p["npt_note"], min_size=min(p["npt_note"], 10.5), color=c.s["text_secondary"], align=al,
                          line_spacing=1.2, max_lines=(3 if p["side"] else 2) + (1 if p["tight"] else 0))
        made.append((disc, track, run, mark, name, word, note, x["state"]))

    # ---- motion: badge by badge in reading order; the rim runs to its state, then the mark settles
    for i, (disc, track, run, mark, name, word, note, state) in enumerate(made):
        trig = "after" if i == 0 else "with"
        dl = i * 160
        m.add(disc, "zoom_fade", trig, delay=dl, dur=520, scale_from=0.8)
        m.add(track, "fade", "with", delay=dl + 120, dur=400)
        m.add(name, "fade", "with", delay=dl + 200, dur=400)
        m.add(run, "wheel", "with", delay=dl + 300, dur=700, level="subtle")
        for k, e in enumerate(mark):
            m.add(e, "zoom_fade", "with", delay=dl + 820 + k * 80, dur=320, scale_from=0.3, level="subtle")
        m.add(word, "fade", "with", delay=dl + 860, dur=320)
        m.add(note, "fade", "with", delay=dl + 920, dur=320)
    for i, (disc, track, run, mark, name, word, note, state) in enumerate(made):
        if state == "covered" and mark and living.alive(m):
            living.halo(c, m, mark[0], color=lit, pad=0.05, delay=1400 + i * 300, period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ standards: grid
_SGRID_TIERS = ((20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13.5, 11.5), (13, 11), (12.5, 10.5))
_SGRID_START = {2: 0, 3: 0, 4: 1, 5: 2, 6: 3, 7: 4, 8: 4}
SMARK = 0.26                        # a state mark in the matrix


def _sgrid_plan(spec: dict):
    fw = _frameworks(spec)
    n = len(fw)
    if not 2 <= n <= 8 or n != len(spec.get("frameworks") or []) or any(not x["state"] for x in fw):
        return None
    if not _even(fw, "note"):
        return None                                     # a note column with gaps reads as missing answers
    has_note = bool(fw[0]["note"])
    head_h = 0.96 if n <= 5 else 0.88                   # the count, the column word and a breath
    vpad = {2: 0.3, 3: 0.26, 4: 0.2, 5: 0.16, 6: 0.12, 7: 0.1, 8: 0.08}[n]
    low = min({2: 1.1, 3: 0.95, 4: 0.8, 5: 0.66, 6: 0.56, 7: 0.48, 8: 0.42}[n], (ROOM - head_h) / n)
    sc = 1.5 if has_note else 2.1                       # each state column
    best = None
    for ti, (tpt, bpt) in enumerate(_SGRID_TIERS[_SGRID_START[n]:]):
        name_w = max(2.2, min(3.6, max(_w1(x["name"], "body_semibold", tpt) for x in fw) + 0.3)) if has_note else \
            CW - 3 * sc - 0.3
        note_x = name_w + 3 * sc + 0.3
        note_w = CW - note_x
        if has_note and note_w < 2.8:
            continue
        if not all(_n(x["name"], "body_semibold", tpt, name_w - 0.3, 1.1) <= 2 and
                   _n(x["note"], "body", bpt, note_w, 1.2) <= 2 for x in fw):
            continue
        rh = max(max(_h(x["name"], "body_semibold", tpt, name_w - 0.3, 1.1), _h(x["note"], "body", bpt, note_w, 1.2), SMARK * 0.75)
                 for x in fw) + 2 * vpad
        rh = max(rh, low)
        if head_h + n * rh <= ROOM + 0.001:
            best = dict(fw=fw, n=n, has_note=has_note, head_h=head_h, sc=sc, name_w=name_w, note_x=note_x, note_w=note_w,
                        tpt=tpt, bpt=bpt, rh=rh, numpt=30 if n <= 5 else 26)
            break
    return best


@form("standards", "grid", original="badges", fits=lambda s: _sgrid_plan(s) is not None)
def standards_grid(spec: dict, ctx: Ctx):
    """A matrix with a row per framework and a column per state: the mark sits in the column that applies, the count of
    each state heads its column and the note runs at the right. Suits a longer list read row by row."""
    p = _sgrid_plan(spec)
    if p is None:
        return hand_back("standards", spec, ctx, "standards 'grid' holds 2-8 frameworks, each with a state of covered, "
                         "partial or roadmap and a note on all or none; drawn as badges")
    rec = ctx.deck.add("standards", "Title Only")
    rec.meta["variant"] = "grid"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    fw, n, sc = p["fw"], p["n"], p["sc"]
    block = p["head_h"] + n * p["rh"]
    y0 = TOP + (ROOM - block) * LIFT
    quiet = _caption(c)
    lit = _lit(c)
    xs = [L + p["name_w"] + k * sc for k in range(3)]   # left edge of each state column
    # ---- the heads: a count per state, its word and its mark
    heads = []
    band = c.shape("roundRect", xs[0] + 0.12, y0 - 0.06, sc - 0.24, block + 0.12, name="Supported Band", role="decor",
                   overlap_ok=True, adj={"adj": 8000}, line_raw=NOLINE,
                   fill_raw=fx.linear([(lit, 0, 14 if c.dark else 9), (lit, 100, 2)], 90))
    band.meta["decor"] = "light"
    for k, st in enumerate(STATES):
        cnt = sum(1 for x in fw if x["state"] == st)
        ccx = xs[k] + sc / 2
        num = c.text(xs[k], y0, sc, 0.5, str(cnt), name=f"Column {st.title()} Numeral", size=p["numpt"], min_size=p["numpt"],
                     font_role="headline", number=True, align="ctr", line_spacing=0.95, max_lines=1, autofit=False,
                     balance=False, color=c.accent_text if st == "covered" else c.s["text"])
        ly = y0 + p["head_h"] - 0.44
        mk = _state_mark(c, ccx - _caps_w(_label(spec, f"{st}_short"), 10.5) / 2 - 0.17, ly + 0.12, 0.16, st,
                         name=f"Column {st.title()}")
        wd = _caps(c, xs[k], ly, sc, _label(spec, f"{st}_short"), name=f"Column {st.title()} Label",
                   color=quiet, align="ctr")
        heads.append((num, mk, wd))
    ly = y0 + p["head_h"] - 0.44
    fhead = _caps(c, L, ly, p["name_w"] - 0.3, _label(spec, "framework"), name="Column Framework", color=quiet)
    nhead = _caps(c, L + p["note_x"], ly, p["note_w"], _label(spec, "note"), name="Column Note", color=quiet) \
        if p["has_note"] else None
    top_rule = _hairline(c, L, y0 + p["head_h"] - 0.02, CW, name="Head Rule", alpha=80)
    rows = []
    y = y0 + p["head_h"]
    for i, x in enumerate(fw):
        rh = p["rh"]
        fl = _fl(p["tpt"], 1.1)
        th = _h(x["name"], "body_semibold", p["tpt"], p["name_w"] - 0.3, 1.1)
        ty = y + (rh - th) / 2
        name = _cell(c, L, ty, p["name_w"] - 0.3, th + 0.05, x["name"], name=f"Framework {i + 1} Name", size=p["tpt"],
                     min_size=p["tpt"], font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False)
        k = STATES.index(x["state"])
        mark = _state_mark(c, xs[k] + sc / 2, ty + fl / 2, SMARK, x["state"], name=f"Framework {i + 1}")
        note = None
        if x["note"]:
            nh = _h(x["note"], "body", p["bpt"], p["note_w"], 1.2)
            note = _cell(c, L + p["note_x"], y + (rh - nh) / 2, p["note_w"], nh + 0.05, x["note"],
                         name=f"Framework {i + 1} Note", size=p["bpt"], min_size=p["bpt"], color=c.s["text_secondary"],
                         line_spacing=1.2, max_lines=2, balance=False)
        rule = _hairline(c, L, y + rh, CW, name=f"Framework {i + 1} Rule") if i < n - 1 else None
        rows.append((name, mark, note, rule, x["state"]))
        y += rh

    # ---- motion: the heads and their counts, then row by row with its mark landing in its column
    m.add(band, "fade", "after", dur=500)
    for k, (num, mk, wd) in enumerate(heads):
        m.add(num, "float_up", "with", delay=k * 120, dur=420, offset=0.02)
        m.add(wd, "fade", "with", delay=k * 120 + 100, dur=320)
        for e in mk:
            m.add(e, "zoom_fade", "with", delay=k * 120 + 140, dur=300, scale_from=0.4)
    m.add(fhead, "fade", "with", delay=60, dur=320)
    m.add(nhead, "fade", "with", delay=420, dur=320)
    m.add(top_rule, "wipe", "with", direction="left", delay=200, dur=500)
    for i, (name, mark, note, rule, state) in enumerate(rows):
        trig = m.step if i == 0 else "with"
        dl = 0 if i == 0 else i * 140
        m.add(name, "fade", trig, delay=dl, dur=380)
        for e in mark:
            m.add(e, "zoom_fade", "with", delay=dl + 160, dur=320, scale_from=0.3, level="subtle")
        m.add(note, "fade", "with", delay=dl + 240, dur=380)
        m.add(rule, "wipe", "with", direction="left", delay=dl + 120, dur=420)
    if living.alive(m):
        firsts = [mark[0] for (_n_, mark, _no, _r, st) in rows if st == "covered"][:1]
        for mk in firsts:
            living.halo(c, m, mk, color=lit, pad=0.05, delay=1600, period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== benefits
_STOP = {"the", "of", "and", "for", "a", "an", "our", "your", "their", "to", "in", "on", "at", "&", "with", "who", "all"}


def _initials(who: str) -> str:
    """Two letters for a Ring monogram: an acronym kept whole (CIO, CISO), else the first letters of the first two
    words that carry meaning ("Network engineers" -> NE, "The board" -> B)."""
    words = [w for w in re.findall(r"[A-Za-z0-9]+", who or "")]
    keep = [w for w in words if w.lower() not in _STOP] or words
    if not keep:
        return "?"
    if keep[0].isupper() and 2 <= len(keep[0]) <= 4:
        return keep[0]
    return "".join(w[0] for w in keep[:2]).upper()


def _benefits(spec: dict) -> list[dict]:
    out = []
    for x in spec.get("benefits") or []:
        if isinstance(x, dict) and str(x.get("for") or "").strip() and str(x.get("title") or "").strip():
            who = str(x["for"]).strip()
            out.append({"for": who, "title": str(x["title"]).strip(), "text": str(x.get("text") or "").strip(),
                        "initials": str(x.get("initials") or "").strip()[:4] or _initials(who),
                        "own": bool(str(x.get("initials") or "").strip())})
    return out


# who gains -> the icon that says it (2.0 review: monograms like U and NT meant nothing). First match wins.
_ROLE_ICONS = ((r"\b(ciso|security|soc|secops)\b", "threat-prevention"),
               (r"\b(network|networking|netops|wan)\b", "network"),
               (r"\b(service desk|help ?desk|support)\b", "product-support"),
               (r"\b(cfo|finance|financial|procurement|budget holders?)\b", "business-value"),
               (r"\b(board|ceo|coo|executives?|leadership|owners?)\b", "insights"),
               (r"\b(cio|cto|it|it team|it leadership|operations)\b", "unified-management"),
               (r"\b(remote|hybrid|home|mobile) (users?|workers?|staff|employees)\b", "work-from-anywhere"),
               (r"\b(users?|employees|staff|workforce|people)\b", "users"),
               (r"\b(developers?|engineering|devops|app teams?)\b", "application"),
               (r"\b(compliance|audit|auditors?|risk)\b", "visibility"))


def _role_marks(bs: list[dict]) -> list[str | None]:
    """What stands in each role's Ring: the icon its name points to (each icon once on a slide), else None for the
    monogram. Initials the writer set are kept; a role with no icon and no acronym of its own gets the person icon,
    so no Ring holds a letter that means nothing."""
    used, out = set(), []
    for x in bs:
        name = None
        if not x.get("own"):
            who = plain(x["for"]).lower()
            name = next((ic for pat, ic in _ROLE_ICONS if re.search(pat, who) and ic not in used), None)
            if name is None and x["initials"] != plain(x["for"]).upper() and "user" not in used:
                name = "user"
        if name:
            used.add(name)
        out.append(name)
    return out


# ------------------------------------------------------------------ benefits: roles
_ROLE_TIERS = ((32, 18), (30, 17.5), (28, 17), (26, 16.5), (24, 16), (22, 15.5), (21, 15), (20, 14.5), (19, 14), (18, 13.5),
               (17, 13), (16, 12.5), (15, 12), (14, 11.5))
_ROLE_START = {1: 0, 2: 0, 3: 2, 4: 4, 5: 6}
MONO = {1: 1.4, 2: 1.4, 3: 1.25, 4: 1.1, 5: 0.96}


def _roles_plan(spec: dict, *, strict: bool = True):
    """Column width, monogram size and one type size per role for every column; the largest that holds every column.
    With `strict` off it falls back to the smallest even when the words run past it."""
    bs = _benefits(spec)[:5]
    n = len(bs)
    if not 1 <= n <= 5:
        return None
    sep = 0.56 if n <= 3 else 0.44
    cw_ = (CW - (n - 1) * sep) / n
    d = MONO[n]
    lpt = 11 if n <= 4 else 10.5
    if not all(_caps_w(x["for"], lpt, 1.3) <= cw_ for x in bs):
        if strict:
            return None
    ipt = next((pt for pt in (30, 28, 26, 24, 22, 20, 18, 16, 14) if
                all(_w1(x["initials"], "headline", pt) <= d * 0.56 for x in bs)), 14)
    fallback = None
    for tpt, bpt in _ROLE_TIERS[_ROLE_START[n]:]:
        ok = all(_n(x["title"], "headline", tpt, cw_, 1.0) <= 3 and _n(x["text"], "body", bpt, cw_, 1.25) <= 5 for x in bs)
        th = max(_h(x["title"], "headline", tpt, cw_, 1.0) for x in bs)
        bh = max(_h(x["text"], "body", bpt, cw_, 1.25) for x in bs)
        block = d + 0.3 + 0.26 + 0.12 + th + (0.18 + bh if bh else 0.0)
        plan = dict(bs=bs, n=n, sep=sep, cw=cw_, d=d, lpt=lpt, ipt=ipt, tpt=tpt, bpt=bpt, th=th, bh=bh, block=block, tight=False)
        if ok and block <= ROOM:
            return plan
        fallback = dict(plan, tight=True)
    return None if strict else fallback


def _roles_fit(spec: dict) -> bool:
    bs = _benefits(spec)
    return 2 <= len(bs) <= 5 and len(bs) == len(spec.get("benefits") or []) and _even(bs, "text") and \
        _roles_plan(spec) is not None


@kind("benefits", group="narrative",
      purpose="What each audience gains: one benefit per role, in that person's own terms.",
      use_when="A proposal, pitch or launch that must land with several people at once (the CIO, the network team, "
               "the board). 2-5 benefits, each with `for` (who gains), a `title` (what they gain) and an optional `text`; "
               "a role's Ring holds its icon when the role names one (security, network, finance, users ...), else a "
               "monogram; `initials` sets the monogram. `variant: ladder` sets the audiences as rungs rising from the "
               "desk to the board.",
      required=["headline", "benefits"], optional=["kicker", "source", "labels"],
      limits={"benefits": [2, 5], "for_words": 3, "title_words": 8, "text_words": 22},
      motion="Column by column: the monogram's Ring turns in, then who it is for, the benefit and its words.",
      original="roles", fits=_roles_fit, signature={"benefits"}, aliases=("value_by_role", "who_gains"))
def benefits(spec: dict, ctx: Ctx):
    """One column per audience with a Ring holding the role's icon (or a monogram of its initials when no icon says
    who it is), the benefit as the column's headline and the words beneath. Suits a proposal that must answer what is
    in it for each person in the room."""
    bs = clamp_items(_benefits(spec), 2, 5, ctx, "benefits.benefits")
    rec = ctx.deck.add("benefits", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    sp = {**spec, "benefits": [{"for": x["for"], "title": x["title"], "text": x["text"], "initials": x["initials"]} for x in bs]}
    p = _roles_plan(sp) or _roles_plan(sp, strict=False)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these benefits carry more words than the columns hold (a title of "
                            "8 words, text of 22); they are set as small as they go")
    if not _even(bs, "text"):
        ctx.warnings.append(f"slide {ctx.slide_no}: only some benefits have text; give each one a line, or none")
    n, cw_, d, sep = p["n"], p["cw"], p["d"], p["sep"]
    block = min(p["block"], ROOM)
    y0 = TOP + (ROOM - block) * LIFT
    slack = 1 if p["tight"] else 0
    marks = _role_marks(bs)
    cols, rules = [], []
    for i, x in enumerate(bs):
        x0 = L + i * (cw_ + sep)
        ring = c.ring(x0 + d / 2, y0 + d / 2, d, name=f"Role {i + 1} Ring", kind="foundational", color=c.s["brand"],
                      role="diagram", thickness=0.09)[0]
        if marks[i]:
            isz = d * 0.5
            mono = c.icon(marks[i], x0 + (d - isz) / 2, y0 + (d - isz) / 2, isz, label=plain(x["for"]),
                          el_name=f"Role {i + 1} Icon")
        else:
            mono = c.text(x0, y0, d, d, x["initials"], name=f"Role {i + 1} Monogram", size=p["ipt"], min_size=p["ipt"],
                          font_role="headline", align="ctr", anchor="ctr", color=c.accent_text, max_lines=1, fit=False,
                          autofit=False, balance=False, container=ring.id)
        ly = y0 + d + 0.3
        # the role's name under its Ring, unless the monogram already says it (CIO over CIO); the row keeps its place
        lab = None if (not marks[i] and plain(x["initials"]).upper() == plain(x["for"]).upper()) else \
            _caps(c, x0, ly, cw_, x["for"], name=f"Role {i + 1} For", color=c.accent_text, size=p["lpt"], spacing=1.3,
                  h=0.26)
        ty = ly + 0.26 + 0.12
        title = c.text(x0, ty, cw_, p["th"] + 0.05, x["title"], name=f"Role {i + 1} Benefit", size=p["tpt"],
                       min_size=min(p["tpt"], 14), font_role="headline", line_spacing=1.0, max_lines=3 + slack)
        text = None
        if x["text"]:
            text = c.text(x0, ty + p["th"] + 0.18, cw_, p["bh"] + 0.05, x["text"], name=f"Role {i + 1} Text", size=p["bpt"],
                          min_size=min(p["bpt"], 10.5), color=c.s["text_secondary"], line_spacing=1.25, max_lines=5 + slack)
        cols.append((ring, mono, lab, title, text))
        if i:
            rules.append(_hairline(c, x0 - sep / 2, y0, 0, name=f"Role {i + 1} Divider", vertical=True, length=block, alpha=55))

    # ---- motion: the dividers draw down, then column by column
    m.stagger(rules, "wipe", first="after", gap=80, dur=500, direction="top")
    for i, (ring, mono, lab, title, text) in enumerate(cols):
        trig = "with" if (i or rules) else "after"
        dl = i * 240
        m.add(ring, "zoom_fade", trig, delay=dl, dur=560, scale_from=0.6, level="subtle")
        m.add(mono, "fade", "with", delay=dl + 200, dur=400, level="subtle")
        m.add(lab, "fade", "with", delay=dl + 260, dur=360)
        m.add(title, "float_up", "with", delay=dl + 320, dur=520, offset=0.02)
        m.add(text, "fade", "with", delay=dl + 440, dur=420)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ benefits: ladder
_LADDER_TIERS = ((30, 17), (28, 16.5), (26, 16), (24, 15), (22, 14.5), (21, 14), (20, 13.5), (19, 13), (18, 12.5), (17, 12), (16, 11.5), (15, 11))
LADDER_BASE, LADDER_FOOT = FLOOR, 0.42        # the floor of the stair, the height of its first tread above it
LADDER_GAP = 0.26


def _ladder_plan(spec: dict):
    bs = _benefits(spec)
    n = len(bs)
    if not 2 <= n <= 5 or n != len(spec.get("benefits") or []) or not _even(bs, "text"):
        return None
    cw_ = (CW - (n - 1) * LADDER_GAP) / n
    # the words may run on over the gap to the next step: the riser stands at the gap's far side (2.0 review: copy
    # wrapped though the step was wide); the top step's words stop at the margin
    tws = [cw_ + LADDER_GAP - 0.12] * (n - 1) + [cw_ - 0.04]
    tw = min(tws)
    lpt = 11 if n <= 4 else 10.5
    if not all(_caps_w(x["for"], lpt, 1.3) <= tw for x in bs):
        return None
    for tpt, bpt in _LADDER_TIERS[{2: 0, 3: 1, 4: 3, 5: 3}[n]:]:
        if not all(_n(x["title"], "headline", tpt, w, 1.0) <= 3 and _n(x["text"], "body", bpt, w, 1.2) <= 4
                   for x, w in zip(bs, tws)):
            continue
        th = max(_h(x["title"], "headline", tpt, w, 1.0) for x, w in zip(bs, tws))
        bh = max(_h(x["text"], "body", bpt, w, 1.2) for x, w in zip(bs, tws))
        tb = 0.26 + 0.08 + th + (0.1 + bh if bh else 0.0)
        room = LADDER_BASE - LADDER_FOOT - 0.18 - tb - TOP
        rise = min({2: 1.5, 3: 1.2, 4: 0.95, 5: 0.8}[n], room / (n - 1))
        if rise >= 0.34:
            return dict(bs=bs, n=n, cw=cw_, tw=tw, tws=tws, lpt=lpt, tpt=tpt, bpt=bpt, th=th, bh=bh, tb=tb, rise=rise)
    return None


@form("benefits", "ladder", original="roles", fits=lambda s: _ladder_plan(s) is not None)
def benefits_ladder(spec: dict, ctx: Ctx):
    """The audiences as treads of a stair rising left to right, from the desk to the board, each naming what that person
    gains; a light climbs the stair. Suits benefits that grow in reach as they go up the organisation."""
    p = _ladder_plan(spec)
    if p is None:
        return hand_back("benefits", spec, ctx, "benefits 'ladder' needs 2-5 benefits with text on all or none, short "
                         "enough to stand on its tread; drawn as columns by role")
    rec = ctx.deck.add("benefits", "Title Only")
    rec.meta["variant"] = "ladder"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    bs, n, cw_, rise = p["bs"], p["n"], p["cw"], p["rise"]
    lit = _lit(c)
    treads, blocks, boxes, pts = [], [], [], []
    for i, x in enumerate(bs):
        x0 = L + i * (cw_ + LADDER_GAP)
        ty = LADDER_BASE - LADDER_FOOT - i * rise          # the tread's top edge
        top = i == n - 1
        rank = (i + 1) / n                                  # the greens strengthen as the stair climbs
        tw_i = p["tws"][i]
        # the riser beneath the tread: a soft green falling away to the floor (2.0 review: white on white in Daylight)
        a0 = round((10 + 14 * rank) if c.dark else (10 + 18 * rank))
        step = c.shape("rect", x0, ty + 0.05, cw_, LADDER_BASE - ty - 0.05, name=f"Rung {i + 1} Step", role="decor",
                       overlap_ok=True, line_raw=NOLINE, fill_raw=fx.linear([(lit, 0, a0), (lit, 100, 2)], 90))
        step.meta["decor"] = "light"
        if top:
            tread = c.shape("roundRect", x0, ty - 0.05, cw_, 0.1, name=f"Rung {i + 1} Tread", role="diagram", fill=lit,
                            adj={"adj": 50000}, overlap_ok=True,
                            effects_raw=fx.effects(fx.glow(lit, 6, 45)) if c.dark else None)
        else:                                               # a green tread with a lit edge, never a grey dash
            ta = round(38 + 40 * rank)
            tread = c.shape("roundRect", x0, ty - 0.04, cw_, 0.08, name=f"Rung {i + 1} Tread", role="diagram", overlap_ok=True,
                            adj={"adj": 50000},
                            line_raw=f'<a:ln w="6350"><a:solidFill>{fx.tint(lit, alpha=min(100, ta + 20))}</a:solidFill></a:ln>',
                            fill_raw=fx.linear([(lit, 0, ta), (lit, 100, max(20, ta - 18))], 0))
        # the words stand on the tread: who, what they gain, how
        th_i = _h(x["title"], "headline", p["tpt"], tw_i, 1.0)
        bh_i = _h(x["text"], "body", p["bpt"], tw_i, 1.2)
        tb_i = 0.26 + 0.08 + th_i + (0.1 + bh_i if bh_i else 0.0)
        y = ty - 0.18 - tb_i
        lab = _caps(c, x0, y, tw_i, x["for"], name=f"Rung {i + 1} For", color=c.accent_text if top else _caption(c),
                    size=p["lpt"], spacing=1.3, h=0.26)
        title = c.text(x0, y + 0.34, tw_i, th_i + 0.05, x["title"], name=f"Rung {i + 1} Benefit", size=p["tpt"],
                       min_size=p["tpt"], font_role="headline", line_spacing=1.0, max_lines=3)
        text = None
        if x["text"]:
            text = c.text(x0, y + 0.34 + th_i + 0.1, tw_i, bh_i + 0.05, x["text"], name=f"Rung {i + 1} Text",
                          size=p["bpt"], min_size=p["bpt"], color=c.s["text_secondary"], line_spacing=1.2, max_lines=4)
        treads.append((step, tread))
        blocks.append((lab, title, text))
        boxes.append((x0 - 0.04, y - 0.04, x0 + tw_i + 0.04, ty - 0.1))
        # the stair line: along the tread, then up the riser to the next (at the gap's far side, under the next tread)
        if i == 0:
            pts.append((x0 + 0.04, ty))
        if i < n - 1:
            rx = x0 + cw_ + LADDER_GAP - 0.03
            pts += [(rx, ty), (rx, ty - rise)]
        else:
            pts.append((x0 + cw_ - 0.1, ty))
    path = living.fillet(pts, radius=min(0.12, rise / 3))
    stair = living.link(c, path, name="Stair Line", width=1.3, lit=True, color=lit)       # over the quiet treads

    # ---- motion: the stair draws in from the floor up, each rung's words as it lands, then the light climbs
    m.add(stair, "wipe", "after", direction="left", dur=900, level="subtle")
    for i, ((step, tread), (lab, title, text)) in enumerate(zip(treads, blocks)):
        dl = 150 + i * 220
        m.add(step, "wipe", "with", direction="top", delay=dl, dur=500)
        m.add(tread, "wipe", "with", direction="left", delay=dl, dur=360, level="subtle")
        m.add(lab, "fade", "with", delay=dl + 160, dur=360)
        m.add(title, "float_up", "with", delay=dl + 220, dur=480, offset=0.02)
        m.add(text, "fade", "with", delay=dl + 320, dur=400)
    living.packets(c, m, path, name="Stair Light", size=0.11, speed=1.1, rest=900, delay=1400 + n * 220, tail=2,
                   avoid=boxes)
    _breathe(m, c, treads[-1][1], delay=1600 + n * 220, period=4000, scale=1.04)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples for `python -m cps.formcheck`
_STAR_LEAST = {"headline": "Everything this year serves *one goal*",
               "goal": "Every branch and every remote user on one policy by December",
               "measures": [{"title": "Branches moved onto the platform"}, {"title": "Remote users off the old VPN"}]}
_STAR_TYPICAL = {"headline": "The network plan has *one aim* this year",
                 "goal": "Any office can open in a day and run the same rules as head office",
                 "measures": [{"title": "Days to open a site", "value": "1", "text": "From signed lease to the first user online."},
                              {"title": "Sites on one policy", "value": "140", "text": "Every branch, warehouse and shop."},
                              {"title": "Firewalls left to patch", "value": "0", "text": "The last ones go when leases end."}],
                 "source": "Network plan, sample"}
_STAR_MOST = {"headline": "Five numbers say the *plan* works", "kicker": "Programme goal",
              "goal": "Every site, user and cloud app on one network by December",
              "measures": [{"title": "Sites on the platform", "value": "140 of 140", "text": "Counted as circuits close."},
                           {"title": "Users off the VPN", "value": "6,200", "text": "Every laptop runs the client."},
                           {"title": "Rules in the policy", "value": "310", "text": "Down from four rule sets."},
                           {"title": "Hours per new site", "value": "4", "text": "Order to first packet."},
                           {"title": "Access tickets", "value": "-40%", "text": "Against last year."}],
              "source": "Programme plan, sample"}
_COMPASS_LEAST = {"headline": "One direction for the *whole team*",
                  "goal": "Every user reaches every app through one network",
                  "measures": [{"title": "The VPN is switched off for good"}, {"title": "Branches stop buying boxes"}]}
_COMPASS_TYPICAL = {"headline": "Where the security programme is *heading*",
                    "goal": "Any user on any device gets the same protection, wherever they work",
                    "measures": [{"title": "Laptops with the client", "value": "92%", "text": "The rest are kiosks we retire in spring."},
                                 {"title": "Apps behind one policy", "value": "48", "text": "Private and SaaS, written once."},
                                 {"title": "Hours to onboard a site", "value": "4", "text": "From the order to the first user."}],
                    "source": "Security plan, sample"}
_COMPASS_MOST = {"headline": "The bearings that keep us *on course*", "kicker": "Programme goal",
                 "goal": "Every site and every user on one rule base",
                 "measures": [{"title": "Sites on the platform", "value": "140", "text": "Counted as circuits close."},
                              {"title": "Users off the VPN", "value": "6,200", "text": "Every laptop runs the client."},
                              {"title": "Rules in the policy", "value": "310", "text": "Down from four rule sets."},
                              {"title": "Hours to add a site", "value": "4", "text": "Order to first packet."},
                              {"title": "Access tickets", "value": "-40%", "text": "Against last year."}],
                 "source": "Programme plan, sample"}

_CI_LEAST = {"headline": "Two teams feel the *move to the client*",
             "impacts": [{"who": "Remote staff", "what_changes": "Sign in once and the old VPN app goes away."},
                         {"who": "Service desk", "what_changes": "Fewer password resets and one console to check."}]}
_CI_TYPICAL = {"headline": "Who the branch cutover touches, and *how much*",
               "change": "Moving 40 branches onto Cato",
               "impacts": [{"who": "Branch managers", "what_changes": "One night of downtime per site, booked a month ahead.",
                            "level": 2, "support": "A cutover calendar and a named contact"},
                           {"who": "Network team", "what_changes": "Rules move from forty boxes to one console.",
                            "level": 3, "support": "Two weeks of hands-on training"},
                           {"who": "Store staff", "what_changes": "Nothing visible, apart from a faster till.",
                            "level": 1, "support": "A note from the regional lead"},
                           {"who": "Finance", "what_changes": "Circuit contracts end over two quarters.",
                            "level": 1, "support": "A schedule of exit dates"}],
               "source": "Rollout plan, sample"}
_CI_MOST = {"headline": "Six groups feel the rollout, and each gets *its own help*", "kicker": "Change impact",
            "change": "Every user onto the Cato Client by March",
            "impacts": [{"who": "Remote sales staff", "what_changes": "The client replaces the VPN on every laptop.",
                         "level": 3, "support": "Drop-in clinics for two weeks"},
                        {"who": "Service desk", "what_changes": "New scripts for access tickets, one console.",
                         "level": 3, "support": "A runbook and shadowing"},
                        {"who": "Contractors", "what_changes": "Two apps only, in the browser, no install.",
                         "level": 2, "support": "A one-page guide"},
                        {"who": "Security team", "what_changes": "Users and sites share one rule base.",
                         "level": 2, "support": "A policy workshop"},
                        {"who": "Office staff", "what_changes": "The client starts with the laptop.",
                         "level": 1, "support": "A short intranet video"},
                        {"who": "Executives", "what_changes": "Their devices move first, as a pilot.",
                         "level": 1, "support": "Setup at their desk"}],
            "source": "Rollout plan, sample"}
_RINGS_LEAST = {"headline": "The change lands hardest on *the help desk*",
                "impacts": [{"who": "Help desk", "what_changes": "New scripts for every access ticket.", "level": 3},
                            {"who": "Office staff", "what_changes": "The client starts with the laptop.", "level": 1}]}
_RINGS_TYPICAL = {"headline": "Who the client rollout *touches first*", "change": "Cato Client rollout",
                  "impacts": [{"who": "Remote staff", "what_changes": "No more VPN app.", "level": 3, "support": "Drop-in clinics"},
                              {"who": "Service desk", "what_changes": "One console for access.", "level": 2, "support": "A runbook"},
                              {"who": "Office staff", "what_changes": "Starts with the laptop.", "level": 1, "support": "A short video"},
                              {"who": "Contractors", "what_changes": "Two apps, in the browser.", "level": 2, "support": "A one-page guide"}],
                  "source": "Rollout plan, sample"}
_RINGS_MOST = {"headline": "Six groups, three distances from the change", "kicker": "Change impact",
               "change": "Cato Client for all",
               "impacts": [{"who": "Remote staff", "what_changes": "The VPN app goes away.", "level": 3, "support": "Drop-in clinics"},
                           {"who": "Service desk", "what_changes": "New access scripts.", "level": 3, "support": "A runbook"},
                           {"who": "Contractors", "what_changes": "Two apps, in a browser.", "level": 2, "support": "A short guide"},
                           {"who": "Security team", "what_changes": "One rule base.", "level": 2, "support": "A workshop"},
                           {"who": "Office staff", "what_changes": "Starts with the laptop.", "level": 1, "support": "A video"},
                           {"who": "Executives", "what_changes": "Move first, as a pilot.", "level": 1, "support": "Desk setup"}],
               "source": "Rollout plan, sample"}

_PLACEHOLDER = "Placeholder: confirm with the compliance team"
_STD_LEAST = {"headline": "The design already supports *two of your frameworks*",
              "frameworks": [{"name": "ISO 27001", "state": "covered"}, {"name": "GDPR", "state": "partial"}],
              "source": _PLACEHOLDER}
_STD_TYPICAL = {"headline": "The design covers most of the *standards you report on*",
                "frameworks": [{"name": "ISO 27001", "state": "covered", "note": "Controls mapped in the design pack."},
                               {"name": "NIS2", "state": "covered", "note": "Logging and incident reports in scope."},
                               {"name": "PCI DSS", "state": "partial", "note": "Card zones need a segment review."},
                               {"name": "SOC 2", "state": "roadmap", "note": "Evidence pack planned for next year."}],
                "source": _PLACEHOLDER}
_STD_MOST = {"headline": "Eight frameworks, and where the design stands on each", "kicker": "Standards",
             "frameworks": [{"name": "ISO 27001", "state": "covered"}, {"name": "NIS2", "state": "covered"},
                            {"name": "GDPR", "state": "covered"}, {"name": "PCI DSS", "state": "partial"},
                            {"name": "DORA", "state": "partial"}, {"name": "HIPAA", "state": "partial"},
                            {"name": "SOC 2", "state": "roadmap"}, {"name": "NIST CSF", "state": "roadmap"}],
             "source": _PLACEHOLDER}
_SGRID_LEAST = {"headline": "Two frameworks, *one supported today*",
                "frameworks": [{"name": "ISO 27001", "state": "covered"}, {"name": "SOC 2", "state": "roadmap"}],
                "source": _PLACEHOLDER}
_SGRID_TYPICAL = {"headline": "How the design lines up with *five frameworks*",
                  "frameworks": [{"name": "ISO 27001", "state": "covered", "note": "Controls mapped in the design pack"},
                                 {"name": "NIS2", "state": "covered", "note": "Logging and incident reports in scope"},
                                 {"name": "GDPR", "state": "covered", "note": "Data stays in the chosen regions"},
                                 {"name": "PCI DSS", "state": "partial", "note": "Card zones need a segment review"},
                                 {"name": "SOC 2", "state": "roadmap", "note": "Evidence pack planned for next year"}],
                  "source": _PLACEHOLDER}
_SGRID_MOST = {"headline": "Eight frameworks, *row by row*", "kicker": "Standards",
               "frameworks": [{"name": "ISO 27001", "state": "covered", "note": "Controls mapped in the design pack"},
                              {"name": "NIS2", "state": "covered", "note": "Logging and incident reports in scope"},
                              {"name": "GDPR", "state": "covered", "note": "Data stays in the chosen regions"},
                              {"name": "PCI DSS", "state": "partial", "note": "Card zones need a segment review"},
                              {"name": "DORA", "state": "partial", "note": "Third-party register still to map"},
                              {"name": "HIPAA", "state": "partial", "note": "Two clinics sit outside the design"},
                              {"name": "SOC 2", "state": "roadmap", "note": "Evidence pack planned for next year"},
                              {"name": "NIST CSF", "state": "roadmap", "note": "Mapping starts after the pilot"}],
               "source": _PLACEHOLDER}

_BEN_LEAST = {"headline": "Two people, two *different wins*",
              "benefits": [{"for": "Network team", "title": "One console for every site and user"},
                           {"for": "Finance", "title": "One contract in place of eleven"}]}
_BEN_TYPICAL = {"headline": "What each person in the room *gets from it*",
                "benefits": [{"for": "CIO", "title": "A network that keeps pace with the business",
                              "text": "New sites open in days, and every office runs the same rules."},
                             {"for": "Security team", "title": "One policy, seen in one place",
                              "text": "Every flow is inspected once and logged in one place."},
                             {"for": "Service desk", "title": "Fewer tickets about access",
                              "text": "Users sign in once, and the VPN calls stop."}],
                "source": "Discovery notes, sample"}
_BEN_MOST = {"headline": "Five roles, five *reasons to say yes*", "kicker": "Who gains",
             "benefits": [{"for": "CFO", "title": "One bill that shrinks", "text": "Eleven contracts fold into one."},
                          {"for": "CIO", "title": "Sites live in days", "text": "No boxes to ship to a new office."},
                          {"for": "CISO", "title": "One policy everywhere", "text": "Users, sites and cloud apps alike."},
                          {"for": "Network team", "title": "Nights back", "text": "Changes go out from one console."},
                          {"for": "Users", "title": "Apps that just open", "text": "No VPN to start."}],
             "source": "Discovery notes, sample"}
_LADDER_LEAST = {"headline": "The gain grows *as it goes up*",
                 "benefits": [{"for": "Network team", "title": "One console in place of forty boxes"},
                              {"for": "The board", "title": "A risk they can see on one page"}]}
_LADDER_TYPICAL = {"headline": "From the desk to the board, *everyone gains*",
                   "benefits": [{"for": "Service desk", "title": "Fewer access tickets", "text": "Users sign in once."},
                                {"for": "Network team", "title": "Changes from one console", "text": "No more truck rolls."},
                                {"for": "CISO", "title": "One policy to defend", "text": "Every flow inspected once."},
                                {"for": "The board", "title": "Risk on one page", "text": "A clear answer to the auditor."}],
                   "source": "Discovery notes, sample"}
_LADDER_MOST = {"headline": "Each step up, *a bigger win*", "kicker": "Who gains",
                "benefits": [{"for": "Users", "title": "Apps that open", "text": "No VPN in the morning."},
                             {"for": "Service desk", "title": "Fewer tickets", "text": "Sign in once, done."},
                             {"for": "Network team", "title": "Nights back", "text": "One console for changes."},
                             {"for": "CISO", "title": "One policy", "text": "Every flow seen once."},
                             {"for": "The board", "title": "Risk on a page", "text": "An answer for the auditor."}],
                "source": "Discovery notes, sample"}

SAMPLES = {
    ("north_star", "star"): [_STAR_LEAST, _STAR_TYPICAL, _STAR_MOST],
    ("north_star", "compass"): [_COMPASS_LEAST, _COMPASS_TYPICAL, _COMPASS_MOST],
    ("change_impact", "grid"): [_CI_LEAST, _CI_TYPICAL, _CI_MOST],
    ("change_impact", "rings"): [_RINGS_LEAST, _RINGS_TYPICAL, _RINGS_MOST],
    ("standards", "badges"): [_STD_LEAST, _STD_TYPICAL, _STD_MOST],
    ("standards", "grid"): [_SGRID_LEAST, _SGRID_TYPICAL, _SGRID_MOST],
    ("benefits", "roles"): [_BEN_LEAST, _BEN_TYPICAL, _BEN_MOST],
    ("benefits", "ladder"): [_LADDER_LEAST, _LADDER_TYPICAL, _LADDER_MOST],
}
