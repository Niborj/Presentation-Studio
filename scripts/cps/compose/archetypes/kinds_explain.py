"""Draft plug-in kinds for explaining (2.0): what a thing is made of, what adds up to what, what people get wrong
about it and what its words mean.

anatomy   callouts  the subject named inside a large Ring, numbered markers on its band, callouts on leader lines
                    at the left and the right
          exploded  the subject as a disc cut into slices and pulled apart, a bracket spanning the whole, each slice
                    labelled at the side
equation  sum       the terms as plates joined by plus signs, an equals sign, the lit result plate
          blocks    the terms stacked as blocks, a plus sign before each, beside a lit result block of the same height
myths     cards     a column per myth: the myth on a quiet dashed card, the fact under it on a card with a lit edge
          split     a page in two: the myths down the left, the facts on one lit page at the right, a numbered link
                    across the seam for each pair
glossary  cards     a card per term in a grid: the term large, a short lit rule, its meaning under it
          list      a dictionary page: terms in a column at the left, meanings at the right, hairlines between entries

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether a
plan exists and the layout draws it. A kind's own layout holds anything inside the kind's limits (and says so in a
composer note when the content runs past what it can set at reading size); its second layout hands back what it
cannot hold. The operators of an equation are type, never drawn shapes. The words a layout writes itself (Myth,
Fact) are English by default and can be replaced through `labels`.
"""
from __future__ import annotations

import math

from .. import fx, glyphs, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words on the lit feature panel
TOP, FLOOR = 2.3, 6.35              # the content frame under a two-line headline; the source line sits below it
ROOM = FLOOR - TOP
LIFT = 0.42                         # a block shorter than the frame stands a little above its middle
SAFE = 0.04                         # text is measured this much narrower than its box
TLS, XLS = 1.0, 1.2                 # line spacing of a title (Archivo) and of body text

WORDS = {"myth": "Myth", "fact": "Fact"}


# ================================================================== shared pieces
def _label(spec: dict, key: str) -> str:
    """A word the layout writes itself: the spec's own (`labels: {myth: "What we hear"}`) or the English default."""
    own = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    return str(own.get(key) or WORDS[key])


def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w - SAFE) * 72, ls).height_pt / 72


def _n(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> int:
    """How many lines a text runs to; a word too long for the width counts as far too many."""
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w - SAFE) * 72, ls)
    return 99 if f.broken_word else len(f.lines)


def _tn(text: str, pt: float, w: float) -> int:
    """How many lines a title runs to. Set large (24pt and up), a title that would stand a word to a line counts as
    far too many: big words stacked one on another read as a pile of labels, so the size steps down instead."""
    n = _n(text, "headline", pt, w, TLS)
    return n if pt < 24 or n <= max(1, math.ceil(len(plain(str(text)).split()) / 2)) else 99


def _w1(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _wide(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    """The width of a text's longest line once it wraps at w."""
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w - SAFE) * 72, ls).width_pt / 72


def _fl(pt: float, ls: float = 1.0) -> float:
    """The height of a text's first line: a leader or a mark centred on it reads as part of the line."""
    return textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60,
              color: str | None = None, container=None):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = color or c.s["text_muted"]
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


def _marker(c, cx: float, cy: float, d: float, num: int, *, name: str, hot: bool = False, container=None,
            extra: list | None = None):
    """A numbered marker pinned on a part: a disc in the surface's own colour with a lit rim and its number, so it
    reads on a green band as well as on the slide; the one lit part's marker is filled with the light instead."""
    lit = _lit(c)
    if hot and not c.dark:
        # on a light look the band is the brand green itself, so a disc filled with it, or a green glow, vanished
        # into it (2.0 review): the lit marker stays a light disc and wears a glowing white ring a little out from
        # it, across the green band. The ring goes into `extra`, to arrive with the disc.
        disc = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=glyphs.cut_color(c),
                       overlap_ok=True, effects_raw=fx.effects(fx.shadow("sm", "002C28")))
        ring = c.shape("ellipse", cx - d / 2 - 0.08, cy - d / 2 - 0.08, d + 0.16, d + 0.16, name=f"{name} Ring",
                       role="decor", overlap_ok=True, fill_raw="<a:noFill/>",
                       line_raw='<a:ln w="25400"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln>',
                       effects_raw=fx.effects(fx.glow("FFFFFF", 5, 55)))
        ring.container = container
        if extra is not None:
            extra.append(ring)
        ink = c.accent_text
    elif hot:
        disc = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=lit, overlap_ok=True,
                       effects_raw=None)
        ink = c.ink(lit)
    else:
        base = glyphs.cut_color(c)
        disc = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=base, overlap_ok=True,
                       line_raw=f'<a:ln w="15875"><a:solidFill><a:srgbClr val="{lit}"/></a:solidFill></a:ln>',
                       effects_raw="" if c.dark else fx.effects(fx.shadow("sm", "002C28")))
        ink = c.accent_text
    disc.container = container
    num_el = c.text(cx - d / 2, cy - d / 2, d, d, str(num), name=f"{name} Number", size=15 if d >= 0.46 else 13,
                    font_role="headline", align="ctr", anchor="ctr", color=ink, fit=False, autofit=False, balance=False,
                    container=disc.id)
    return disc, num_el


def _leader(a: tuple, b: tuple) -> living.Path:
    """A leader line: straight when its ends are level, else an S that leaves and arrives level."""
    if abs(a[1] - b[1]) < 0.03:
        return living.Path.line(a, (b[0], a[1]))
    return living.s_curve(a, b, "h", 0.5)


def _settle(want: list, hs: list, gap: float, lo: float, hi: float):
    """Tops for blocks of heights hs as near their wanted tops as they can stand: in order, at least `gap` apart,
    inside lo..hi. None when they do not fit."""
    tops = list(want)
    for i in range(1, len(tops)):
        tops[i] = max(tops[i], tops[i - 1] + hs[i - 1] + gap)
    over = tops[-1] + hs[-1] - hi
    if over > 0:
        tops[-1] -= over
        for i in range(len(tops) - 2, -1, -1):
            tops[i] = min(tops[i], tops[i + 1] - hs[i] - gap)
    if tops[0] < lo - 1e-6:
        return None
    if any(abs(t - w) > 0.02 for t, w in zip(tops, want)) and len(tops) > 1:
        # some had to move: set them all on one pitch, centred on where they wanted to be, so the rhythm stays one
        # rhythm (2.0 review: even gaps after blocks of unequal height left one pitch two thirds of the others)
        pitch = max(h + gap for h in hs[:-1])
        run = pitch * (len(hs) - 1) + hs[-1]
        if run <= hi - lo:
            a = min(max(lo, (want[0] + want[-1] + hs[-1]) / 2 - run / 2), hi - run)
            tops = [a + i * pitch for i in range(len(hs))]
    return tops


# ================================================================== anatomy
RING_T = 0.219                      # the official Ring: its band is 21.9% of its diameter
LEAD = 0.72                         # from the Ring's rim to a column of callouts
MARK = 0.48                         # a numbered marker on the band


def _parts(spec: dict) -> list[dict]:
    out = []
    for p in spec.get("parts") or []:
        if isinstance(p, str):
            p = {"title": p}
        if isinstance(p, dict) and str(p.get("title") or "").strip():
            out.append({"title": str(p["title"]).strip(), "text": str(p.get("text") or "").strip(),
                        "hot": bool(p.get("highlight"))})
    seen = False
    for p in out:                                     # one part may be lit, the first that asks
        p["hot"], seen = p["hot"] and not seen, seen or p["hot"]
    return out


def _blocks(parts: list[dict], tpt: float, xpt: float, w: float, t_max: int = 2, x_max: int = 4) -> list[dict]:
    """The height each label needs at these sizes: its title, and its text under it."""
    out = []
    for p in parts:
        th = _h(p["title"], "headline", tpt, w, TLS)
        xh = _h(p["text"], "body", xpt, w, XLS) if p["text"] else 0.0
        ok = _tn(p["title"], tpt, w) <= t_max and (not p["text"] or _n(p["text"], "body", xpt, w, XLS) <= x_max)
        out.append({"th": th, "xh": xh, "h": th + (0.08 + xh if p["text"] else 0.0), "ok": ok})
    return out


# ------------------------------------------------------------------ anatomy: callouts
_CO_TIERS = ((24, 16), (22, 15.5), (21, 15), (20, 14.5), (19, 14), (18, 13.5), (17, 13), (16, 12.5), (15, 12))
_CO_SMALL = ((14, 11.5), (13, 11), (12, 10.5))                    # title, text: past reading size, with a warning
_CO_START = {1: 0, 2: 0, 3: 0, 4: 1, 5: 2, 6: 3}
CO_GAP = 0.3                        # between two callouts on one side, at the least


def _callouts_plan(parts: list[dict], subject: str):
    """The Ring's size, the callouts' column and type sizes. `tight` says the content is past what the layout sets
    at reading size (the kind's own layout still draws it, as small as it goes)."""
    n = len(parts)
    if not 1 <= n <= 6:
        return None
    k = (n + 1) // 2
    sides = [parts[:k], parts[k:]]
    last = None
    for tiers, d in [(_CO_TIERS[_CO_START[n]:], d) for d in (3.8, 3.5, 3.2)] + [(_CO_SMALL, 3.2)]:
        cw = (CW - d - 2 * LEAD) / 2
        hole = d * (1 - 2 * RING_T)
        sf = textfit.fit(plain(subject or "-"), "headline", hole * 0.82 * 72, hole * 0.66 * 72, 30, 14, 1.0, max_lines=3)
        for tpt, xpt in tiers:
            blocks = [_blocks(s, tpt, xpt, cw) for s in sides]
            ok = sf.fits and all(b["ok"] for bs in blocks for b in bs)
            tall = all(sum(b["h"] for b in bs) + CO_GAP * (len(bs) - 1) <= ROOM for bs in blocks)
            last = {"d": d, "cw": cw, "hole": hole, "spt": sf.pt, "tpt": tpt, "xpt": xpt, "k": k, "sides": sides,
                    "blocks": blocks, "tight": not (ok and tall) or (tpt, xpt) in _CO_SMALL}
            if ok and tall:
                return last
    return last


def _callouts_fit(spec: dict) -> bool:
    parts = _parts(spec)
    if not 3 <= len(parts) <= 6 or not str(spec.get("subject") or "").strip():
        return False
    p = _callouts_plan(parts, str(spec["subject"]).strip())
    return p is not None and not p["tight"]


@kind("anatomy", group="diagram",
      purpose="Show what one thing is made of: name the subject and point out its parts, each with a line on what it does.",
      use_when="Explaining a product, a site, a service or a stack by its parts: a Socket, a PoP, the platform. 3-6 "
               "parts, each a short title and, when there is more to say, one line. `variant: exploded` cuts the "
               "subject into slices pulled apart, for parts that sit in layers.",
      required=["headline", "subject", "parts"], optional=["kicker", "source"],
      limits={"parts": [3, 6], "subject_words": 4, "title_words": 5, "text_words": 16},
      motion="The Ring lands with the subject's name in it; the numbered markers then pop onto its band one by one, "
             "each leader drawing out to its callout (a click each in click mode). Light runs out along the leaders and "
             "a halo breathes around the Ring.",
      original="callouts", fits=_callouts_fit, signature={"subject", "parts"},
      aliases=("cutaway", "exploded_view", "labelled_diagram"))
def anatomy(spec: dict, ctx: Ctx):
    """The subject named inside a large Ring, numbered markers on its band and a callout for each part on a leader
    line, half at the left and half at the right. Suits a thing with three to six parts worth pointing at."""
    parts = clamp_items(_parts(spec), 3, 6, ctx, "anatomy.parts")
    subject = str(spec.get("subject") or "").strip()
    rec = ctx.deck.add("anatomy", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _callouts_plan(parts, subject)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these parts are longer than the callouts hold (titles of 5 words, "
                            "text of 16); they are set as small as they go - shorten them or split the slide")
    d, cw, tpt, xpt = p["d"], p["cw"], p["tpt"], p["xpt"]
    cx, cy = L + CW / 2, TOP + ROOM / 2
    rb = d / 2 * (1 - RING_T)                                       # the middle of the band
    lit = _lit(c)
    ring = c.ring(cx, cy, d, name="Subject Ring", role="ring", thickness=RING_T)[0]
    hole = p["hole"]
    subj = c.text(cx - hole * 0.41, cy - hole * 0.33, hole * 0.82, hole * 0.66, subject, name="Subject", size=p["spt"],
                  min_size=p["spt"] if not p["tight"] else 12, font_role="headline", line_spacing=TLS, align="ctr",
                  anchor="ctr", max_lines=3, container=ring.id)
    made, num = [], 0

    def rows(hs: list, texty: bool) -> list:
        k_ = len(hs)
        tot = sum(hs)
        gap = CO_GAP if k_ == 1 else min(0.62 if texty else 0.95, max(CO_GAP, (ROOM * 0.86 - tot) / (k_ - 1)))
        y, out = cy - (tot + gap * (k_ - 1)) / 2, []
        for h in hs:
            out.append(y)
            y += h + gap
        return out
    # two columns of as many callouts share one set of rows, so the markers on the right mirror those on the left
    # (2.0 review: each column was centred on its own heights and the right markers sat higher than the left)
    shared = None
    if len(p["sides"][1]) == len(p["sides"][0]):
        hs = [max(a_["h"], b_["h"]) for a_, b_ in zip(*p["blocks"])]
        if sum(hs) + CO_GAP * (len(hs) - 1) <= ROOM:
            shared = rows(hs, any(x["text"] for side in p["sides"] for x in side))
    for s, (side, blocks) in enumerate(zip(p["sides"], p["blocks"])):
        k = len(side)
        if not k:
            continue
        tops = shared or rows([b["h"] for b in blocks], any(x["text"] for x in side))
        anchors = [t + _fl(tpt, TLS) / 2 for t in tops]
        # each marker stands as level with its callout as the band allows; markers that would crowd spread evenly
        lim = math.sin(math.radians(52))
        want = [max(-lim, min(lim, (a - cy) / rb)) for a in anchors]
        sx = -1 if s == 0 else 1
        pts = [(cx + sx * rb * math.sqrt(1 - w * w), cy + rb * w) for w in want]
        if any(math.dist(pts[j], pts[j + 1]) < MARK * 1.5 for j in range(k - 1)):
            spread = {2: 26, 3: 44}[k]
            angs = [math.radians(-spread + j * 2 * spread / (k - 1)) for j in range(k)]
            pts = [(cx + sx * rb * math.cos(a), cy + rb * math.sin(a)) for a in angs]
        x = L if s == 0 else R - cw
        al = "r" if s == 0 else "l"
        for j, (part, b) in enumerate(zip(side, blocks)):
            num += 1
            mx, my = pts[j]
            rings = []
            disc, label = _marker(c, mx, my, MARK, num, name=f"Part {num} Marker", hot=part["hot"], extra=rings)
            start = (mx + sx * (MARK / 2 + 0.02), my)
            end = (x + cw + 0.14, anchors[j]) if s == 0 else (x - 0.14, anchors[j])
            path = _leader(start, end)
            leader = living.link(c, path, name=f"Part {num} Leader", color=lit, width=1.25)
            title = c.text(x, tops[j], cw, b["th"] + 0.05, part["title"], name=f"Part {num} Title", size=tpt,
                           min_size=tpt if not p["tight"] else 10.5, font_role="headline", line_spacing=TLS, align=al,
                           max_lines=2, color=c.accent_text if part["hot"] else c.s["text"])
            text = None
            if part["text"]:
                text = c.text(x, tops[j] + b["th"] + 0.08, cw, b["xh"] + 0.05, part["text"], name=f"Part {num} Text",
                              size=xpt, min_size=xpt if not p["tight"] else 10.5, line_spacing=XLS, align=al, max_lines=4,
                              color=c.s["text_secondary"])
            made.append((disc, label, leader, path, title, text, rings))
    # ---- motion: the Ring and its name, then the parts in reading order, each marker pointing out its callout
    m.add(ring, "zoom_fade", "after", dur=700, scale_from=0.8, level="subtle")
    m.add(subj, "fade", "with", delay=250, dur=450, level="subtle")
    for i, (disc, label, leader, path, title, text, rings) in enumerate(made):
        trig = m.step if ctx.trigger == "click" else ("after" if i == 0 else "with")
        dl = i * 200 if trig == "with" else 0
        m.add(disc, "zoom_fade", trig, delay=dl, dur=380, scale_from=0.4, level="subtle")
        for rg in rings:
            m.add(rg, "zoom_fade", "with", delay=dl + 200, dur=420, scale_from=0.7, level="subtle")
        m.add(label, "fade", "with", delay=dl + 120, dur=300, level="subtle")
        m.add(leader, "wipe", "with", delay=dl + 150, dur=420, direction=leader.meta["direction"])
        m.add(title, "fade", "with", delay=dl + 320, dur=380)
        m.add(text, "fade", "with", delay=dl + 400, dur=380)
    living.halo(c, m, ring, pad=0.08, period=4200, delay=200)
    for i, (disc, label, leader, path, title, text, _rings) in enumerate(made):
        if path.length() >= 1.0:
            boxes = [e.box for e in (disc, title, text) if e is not None]
            living.packets(c, m, path, name=f"Part {i + 1} Light", size=0.1, t0=0.55, delay=600 + 300 * i, avoid=boxes)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ anatomy: exploded
_EX_GAP = {3: 0.3, 4: 0.25, 5: 0.2, 6: 0.17}                       # the air between two slices
_EX_TIERS = ((22, 15.5), (21, 15), (20, 14.5), (19, 14), (18, 13.5), (17, 13), (16, 12.5))
_EX_START = {3: 0, 4: 1, 5: 2, 6: 3}
EX_LAB_GAP = 0.16                   # between two labels, at the least
EX_COL = 0.28                       # between a title and its text, side by side


def _exploded_plan(spec: dict):
    parts = _parts(spec)
    n = len(parts)
    subject = str(spec.get("subject") or "").strip()
    if not 3 <= n <= 6 or n != len(spec.get("parts") or []) or not subject:
        return None
    sf = textfit.fit(plain(subject), "headline", 2.7 * 72, 2.6 * 72, 30, 20, TLS, max_lines=4)
    if not sf.fits:
        return None
    sw = min(2.7, max(1.5, max(_w1(ln, "headline", sf.pt) for ln in sf.lines) + 0.12))
    g = _EX_GAP[n]
    bx = L + sw + 0.38                                              # the bracket that spans the whole
    dia = min(3.5, ROOM - g * (n - 1))
    cx = bx + 0.42 + dia / 2
    lx = cx + dia / 2 + 0.85
    lw = R - lx
    H = dia + g * (n - 1)
    y_top = TOP + (ROOM - H) / 2
    hb = dia / n
    mids = [y_top + i * (hb + g) + hb / 2 for i in range(n)]
    # first the sizes at which every label stands level with its own slice; then any that settles on one pitch
    for level, mode, (tpt, xpt) in [(lv, md, t) for lv in (True, False) for md in ("stack", "inline")
                                    for t in _EX_TIERS[_EX_START[n]:]]:
        if mode == "stack":
            blocks, tw = _blocks(parts, tpt, xpt, lw, 2, 3), lw
            off = 0.0
        else:
            # the title in a column of its own and the text beside it, first lines level: one line a part
            tw = min(lw * 0.42, max(_w1(x["title"], "headline", tpt) for x in parts) + 0.1)
            xw = lw - tw - EX_COL
            off = max(0.0, (_fl(tpt, TLS) - _fl(xpt, XLS)) / 2)
            blocks = []
            for x in parts:
                th = _h(x["title"], "headline", tpt, tw, TLS)
                xh = _h(x["text"], "body", xpt, xw, XLS) if x["text"] else 0.0
                ok = _tn(x["title"], tpt, tw) <= 2 and (not x["text"] or _n(x["text"], "body", xpt, xw, XLS) <= 2)
                blocks.append({"th": th, "xh": xh, "h": max(th, off + xh), "ok": ok})
        if not all(b["ok"] for b in blocks):
            continue
        want = [y - _fl(tpt, TLS) / 2 for y in mids]
        tops = _settle(want, [b["h"] for b in blocks], EX_LAB_GAP, TOP - 0.05, FLOOR)
        if tops is None or (level and any(abs(t - w) > 0.02 for t, w in zip(tops, want))):
            continue
        # short labels leave the right of the slide empty: the leaders run longer and the labels move out to R
        if mode == "stack":
            need = max(max(_wide(x["title"], "headline", tpt, lw, TLS),
                           _wide(x["text"], "body", xpt, lw, XLS) if x["text"] else 0.0) for x in parts)
        else:
            need = tw + EX_COL + max((_wide(x["text"], "body", xpt, lw - tw - EX_COL, XLS) for x in parts if x["text"]),
                                     default=0.0)
        shift = min(max(0.0, lw - need - 0.1), 2.4) * 0.75
        return {"parts": parts, "subject": subject, "spt": sf.pt, "sh": sf.height_pt / 72, "sw": sw, "g": g, "bx": bx,
                "dia": dia, "cx": cx, "lx": lx + shift, "lw": lw - shift, "H": H, "y_top": y_top, "hb": hb,
                "mids": mids, "tpt": tpt, "xpt": xpt, "blocks": blocks, "tops": tops, "mode": mode,
                "tw": tw - shift if mode == "stack" else tw, "off": off}
    return None


def _slice_pen(cx: float, cyc: float, r: float, y0: float, y1: float) -> glyphs.Pen:
    """The band of a circle (centre cx, cyc; radius r) between the heights y0 and y1: a slice of a disc."""
    def ang(y):
        return math.degrees(math.asin(max(-1.0, min(1.0, (y - cyc) / r))))
    a0, a1 = ang(y0), ang(y1)
    pen = glyphs.Pen().arc(cx, cyc, r, a0, a1)                     # down the right side
    pen.arc(cx, cyc, r, 180 - a1, 180 - a0)                          # along the lower cut, then up the left side
    return pen.close()


@form("anatomy", "exploded", original="callouts", fits=lambda s: _exploded_plan(s) is not None)
def anatomy_exploded(spec: dict, ctx: Ctx):
    """The subject as a disc cut into slices and pulled apart, top to bottom, a bracket spanning the whole and its name
    beside it; each slice is labelled at the right on a leader. Suits parts that sit in layers, one on another."""
    p = _exploded_plan(spec)
    if p is None:
        return hand_back("anatomy", spec, ctx, "anatomy 'exploded' holds a subject of a few words and 3-6 parts with a "
                         "line of text each; drawn as callouts")
    rec = ctx.deck.add("anatomy", "Title Only")
    rec.meta["variant"] = "exploded"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    parts, n = p["parts"], len(p["parts"])
    dia, cx, g, hb, y_top, H = p["dia"], p["cx"], p["g"], p["hb"], p["y_top"], p["H"]
    r = dia / 2
    lit = _lit(c)
    hot = next((i for i, x in enumerate(parts) if x["hot"]), None)
    colours, alphas = glyphs.ramp(c, n, lit=hot), [None] * n
    if hot is not None and not c.dark:
        # on a light surface the ramp's own greens are as deep as the light: the others step back to graded tints of
        # the brand green, palest at the top, so the lit slice still leads and none reads as a dead grey
        colours = [c.s["brand"]] * n
        alphas = [None if i == hot else round(28 + 34 * i / max(1, n - 1)) for i in range(n)]
    mid_y = y_top + H / 2
    subj = c.text(L, mid_y - p["sh"] / 2 - 0.04, p["sw"], p["sh"] + 0.1, p["subject"], name="Subject", size=p["spt"],
                  min_size=p["spt"], font_role="headline", line_spacing=TLS, anchor="ctr", max_lines=4)
    bx = p["bx"]
    brace = living.fillet([(bx + 0.2, y_top + 0.02), (bx, y_top + 0.02), (bx, y_top + H - 0.02), (bx + 0.2, y_top + H - 0.02)], 0.12)
    bracket = living.link(c, brace, name="Subject Bracket", color=lit, width=1.25)
    slices = []
    for i in range(n):
        cyc = y_top + r + i * g                                     # the disc this slice was cut from, moved down with it
        y0 = y_top + i * (hb + g)
        pen = _slice_pen(cx, cyc, r, y0, y0 + hb)
        slices.append(glyphs.glyph(c, pen, name=f"Slice {i + 1}", color=colours[i], alpha=alphas[i], cut=2.0, glow=(i == hot),
                                  lift=True))
    made = []
    for i, (part, b) in enumerate(zip(parts, p["blocks"])):
        dy = -r + (i + 0.5) * hb
        ex = cx + math.sqrt(max(0.0, r * r - dy * dy))              # the slice's right edge at its middle
        ym, top = p["mids"][i], p["tops"][i]
        ay = top + _fl(p["tpt"], TLS) / 2
        pin = c.shape("ellipse", ex - 0.055, ym - 0.055, 0.11, 0.11, name=f"Slice {i + 1} Pin", role="diagram", overlap_ok=True,
                      fill_raw=living.dot_fill(c, lit)[0], line_raw=NOLINE, effects_raw=living.dot_fill(c, lit)[1])
        path = _leader((ex + 0.07, ym), (p["lx"] - 0.14, ay))
        leader = living.link(c, path, name=f"Slice {i + 1} Leader", color=lit, width=1.1)
        title = c.text(p["lx"], top, p["tw"], b["th"] + 0.05, part["title"], name=f"Slice {i + 1} Title", size=p["tpt"],
                       min_size=p["tpt"], font_role="headline", line_spacing=TLS, max_lines=2, balance=False,
                       color=c.accent_text if part["hot"] else c.s["text"])
        if p["mode"] == "stack":
            tx, ty, tw = p["lx"], top + b["th"] + 0.08, p["lw"]
        else:
            tx, ty, tw = p["lx"] + p["tw"] + EX_COL, top + p["off"], p["lw"] - p["tw"] - EX_COL
        text = c.text(tx, ty, tw, b["xh"] + 0.05, part["text"], name=f"Slice {i + 1} Text", size=p["xpt"],
                      min_size=p["xpt"], line_spacing=XLS, max_lines=3 if p["mode"] == "stack" else 2,
                      color=c.s["text_secondary"]) if part["text"] else None
        made.append((pin, leader, title, text))
    # ---- motion: the name and the bracket, the disc opens into its slices, then each slice's label in turn
    m.add(subj, "fade", "after", dur=450, level="subtle")
    m.add(bracket, "wipe", "with", direction="top", delay=150, dur=600)
    for i, sl in enumerate(slices):
        moved = i * g - (n - 1) * g / 2                             # how far the slice stands from the closed disc
        m.add(sl, "glide", "after" if i == 0 else "with", delay=i * 40, dur=900, dy=round(-moved / 7.5, 4), level="subtle")
    for i, (pin, leader, title, text) in enumerate(made):
        trig = m.step if ctx.trigger == "click" else ("after" if i == 0 else "with")
        dl = i * 170 if trig == "with" else 0
        m.add(pin, "zoom_fade", trig, delay=dl, dur=320, scale_from=0.3)
        m.add(leader, "wipe", "with", delay=dl + 80, dur=420, direction="left")
        m.add(title, "fade", "with", delay=dl + 260, dur=380, level="subtle")
        m.add(text, "fade", "with", delay=dl + 340, dur=380)
    living.packets(c, m, brace, name="Bracket Light", size=0.1, tail=2, t0=0.5, delay=500)
    for i, (pin, leader, title, text) in enumerate(made):
        if leader.path.length() >= 1.4:
            living.packets(c, m, leader.path, name=f"Slice {i + 1} Light", size=0.09, t0=0.55, delay=700 + 240 * i,
                           avoid=[e.box for e in (pin, title, text) if e is not None])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== equation
def _terms(spec: dict) -> list[dict]:
    out = []
    for t in spec.get("terms") or []:
        if isinstance(t, str):
            t = {"title": t}
        if isinstance(t, dict) and str(t.get("title") or "").strip():
            out.append({"title": str(t["title"]).strip(), "text": str(t.get("text") or "").strip()})
    return out


def _result(spec: dict) -> dict:
    r = spec.get("result")
    if isinstance(r, str):
        r = {"title": r}
    r = r if isinstance(r, dict) else {}
    return {"title": str(r.get("title") or "").strip(), "text": str(r.get("text") or "").strip()}


def _op(c, x: float, cy: float, w: float, sym: str, pt: float, *, name: str, color: str):
    """An operator set as type, centred on the row it joins."""
    return c.text(x, cy - pt / 72 * 0.75, w, pt / 72 * 1.5, sym, name=name, size=pt, font_role="headline", align="ctr",
                  anchor="ctr", color=color, fit=False, autofit=False, balance=False)


def _result_halo(c, m, plate, delay: int):
    adj = {"adj": int(min(50000, c.radius() / max(0.01, min(plate.w, plate.h) + 0.16) * 100000))}
    return living.halo(c, m, plate, prst="roundRect", adj=adj, pad=0.08, period=4400, delay=delay)


# ------------------------------------------------------------------ equation: sum
_SUM_TERM = ((40, 20), (36, 19), (32, 18), (30, 17), (28, 16.5), (26, 16), (24, 15.5), (22, 15), (21, 14.5), (20, 14),
             (19, 13.5), (18, 13), (17, 12.5), (16, 12), (15, 11.5), (14, 11), (13, 10.5))     # term title, term text
_SUM_RES = ((48, 20), (44, 19), (40, 18), (36, 17), (32, 16.5), (30, 16), (28, 15.5), (26, 15), (24, 14.5), (22, 14),
            (21, 13.5), (20, 13), (19, 12.5), (18, 12), (17, 11.5), (16, 11), (14, 10.5))      # result title, result text
SUM_MIN = 13                        # below this the terms' text is past reading size: the kind's own layout warns
_SUM_OP = {2: 0.82, 3: 0.66, 4: 0.52}                               # the operator's column
_SUM_OP_PT = {2: 54, 3: 48, 4: 40}
_SUM_WIDE = {2: 1.3, 3: 1.32, 4: 1.24}                              # the result plate, in term widths
_SUM_LOW = {2: 3.0, 3: 2.9, 4: 2.8}                                 # a plate is at least this tall


def _sum_plan(terms: list[dict], result: dict):
    """One row: the term plates, an operator column after each, the result plate. The terms share one size; the
    result takes the largest size that fits its plate and is never set smaller than the terms' titles."""
    n = len(terms)
    if not 2 <= n <= 4 or not result["title"]:
        return None
    ow = _SUM_OP[n]
    tw = (CW - n * ow) / (n + _SUM_WIDE[n])
    rw = CW - n * ow - n * tw
    pad = 0.32 if n <= 3 else 0.24
    iw, riw = tw - 2 * pad, rw - 2 * pad
    any_t = any(t["text"] for t in terms)
    last = None
    for tpt, xpt in _SUM_TERM:
        if not (max(_tn(t["title"], tpt, iw) for t in terms) <= 3
                and all(_n(t["text"], "body", xpt, iw, XLS) <= 7 for t in terms if t["text"])):
            continue
        th = max(_h(t["title"], "headline", tpt, iw, TLS) for t in terms)
        xh = max((_h(t["text"], "body", xpt, iw, XLS) for t in terms if t["text"]), default=0.0)
        need_t = th + (0.16 + xh if any_t else 0.0)                 # every term keeps the same room for its title
        for rpt, rxpt in _SUM_RES:
            rxpt = max(rxpt, xpt)                                   # the result's text is never smaller than a term's
            if rpt < tpt:
                break
            if _tn(result["title"], rpt, riw) > 3 or (
                    result["text"] and _n(result["text"], "body", rxpt, riw, XLS) > 6):
                continue
            rth = _h(result["title"], "headline", rpt, riw, TLS)
            rxh = _h(result["text"], "body", rxpt, riw, XLS) if result["text"] else 0.0
            need_r = rth + (0.18 + rxh if result["text"] else 0.0)
            ph = max(_SUM_LOW[n], max(need_t, need_r) + 2 * pad + 0.06)
            last = {"n": n, "ow": ow, "tw": tw, "rw": rw, "pad": pad, "iw": iw, "riw": riw, "any_t": any_t, "tpt": tpt,
                    "xpt": xpt, "rpt": rpt, "rxpt": rxpt, "th": th, "xh": xh, "rth": rth, "rxh": rxh, "need_t": need_t,
                    "need_r": need_r, "ph": min(ph, ROOM),
                    "tight": ph > ROOM or (any_t and xpt < SUM_MIN) or tpt < 16}
            if ph <= ROOM:
                return last
    if last is None:                                                # past every size: set as small as it goes
        (tpt, xpt), (rpt, rxpt) = _SUM_TERM[-1], _SUM_RES[-1]
        th = max(_h(t["title"], "headline", tpt, iw, TLS) for t in terms)
        xh = max((_h(t["text"], "body", xpt, iw, XLS) for t in terms if t["text"]), default=0.0)
        rth = _h(result["title"], "headline", rpt, riw, TLS)
        rxh = _h(result["text"], "body", rxpt, riw, XLS) if result["text"] else 0.0
        last = {"n": n, "ow": ow, "tw": tw, "rw": rw, "pad": pad, "iw": iw, "riw": riw, "any_t": any_t, "tpt": tpt,
                "xpt": xpt, "rpt": rpt, "rxpt": rxpt, "th": th, "xh": xh, "rth": rth, "rxh": rxh,
                "need_t": th + (0.16 + xh if any_t else 0.0), "need_r": rth + (0.18 + rxh if result["text"] else 0.0),
                "ph": ROOM, "tight": True}
    return last


def _sum_fit(spec: dict) -> bool:
    terms, res = _terms(spec), _result(spec)
    if not 2 <= len(terms) <= 4:
        return False
    p = _sum_plan(terms, res)
    return p is not None and not p["tight"]


@kind("equation", group="narrative",
      purpose="Show that a few things together make one result: this plus this gives that.",
      use_when="A proposal, a launch or a pitch where the value is a combination: two to four parts that add up to an "
               "outcome. Each term and the result a short title and, when there is more to say, one line. "
               "`variant: blocks` stacks the terms beside a result block of the same height.",
      required=["headline", "terms", "result"], optional=["kicker", "source"],
      limits={"terms": [2, 4], "title_words": 5, "text_words": 12, "result_title_words": 7, "result_text_words": 16},
      motion="The terms rise left to right with a plus sign landing between each; then the equals sign and the lit "
             "result arrive as one beat (a click in click mode), and a halo breathes around the result.",
      original="sum", fits=_sum_fit, signature={"terms", "result"}, aliases=("formula", "adds_up"))
def equation(spec: dict, ctx: Ctx):
    """The terms as plates in a row joined by plus signs set as type, then an equals sign and the result on the lit
    plate at the right. Suits two to four things whose combination is the point."""
    terms = clamp_items(_terms(spec), 2, 4, ctx, "equation.terms")
    res = _result(spec)
    rec = ctx.deck.add("equation", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if not res["title"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: an equation needs a `result` with a title; none is shown")
        res = {"title": "", "text": ""}
    p = _sum_plan(terms, res if res["title"] else {"title": "-", "text": ""})
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these terms are longer than the plates hold (titles of 5 words, text "
                            "of 12); they are set as small as they go - shorten them")
    n, ow, tw, rw, pad, ph = p["n"], p["ow"], p["tw"], p["rw"], p["pad"], p["ph"]
    lo = 10.5 if p["tight"] else None
    y0 = TOP + (ROOM - ph) * 0.45
    mid = y0 + ph / 2
    terms_made, ops = [], []
    x = L
    for i, t in enumerate(terms):
        plate = c.panel(x, y0, tw, ph, name=f"Term {i + 1}")
        on = {"container": plate.id}
        by = y0 + max(pad, (ph - p["need_t"]) / 2)
        els = [c.text(x + pad, by, p["iw"], p["th"] + 0.05, t["title"], name=f"Term {i + 1} Title", size=p["tpt"],
                      min_size=lo or p["tpt"], font_role="headline", line_spacing=TLS, max_lines=3, **on)]
        if t["text"]:
            els.append(c.text(x + pad, by + p["th"] + 0.16, p["iw"], p["xh"] + 0.05, t["text"], name=f"Term {i + 1} Text",
                              size=p["xpt"], min_size=lo or p["xpt"], line_spacing=XLS, color=c.s["text_secondary"],
                              max_lines=7, **on))
        terms_made.append((plate, els))
        x += tw
        last = i == n - 1
        # the result wears a halo (0.08 out from its plate): the equals sign stands in the middle of the gap left
        ops.append(_op(c, x, mid, ow - (0.1 if last else 0.0), "=" if last else "+", _SUM_OP_PT[n],
                       name="Equals" if last else f"Plus {i + 1}", color=c.accent_text if last else c.s["text_secondary"]))
        x += ow
    plate = feature_panel(c, x, y0, rw, ph, name="Result")
    on = {"container": plate.id}
    by = y0 + max(pad, (ph - p["need_r"]) / 2)
    r_els = [c.text(x + pad, by, p["riw"], p["rth"] + 0.05, res["title"], name="Result Title", size=p["rpt"],
                    min_size=lo or p["rpt"], font_role="headline", line_spacing=TLS, color=WHITE, max_lines=3, **on)]
    if res["text"]:
        r_els.append(c.text(x + pad, by + p["rth"] + 0.18, p["riw"], p["rxh"] + 0.05, res["text"], name="Result Text",
                            size=p["rxpt"], min_size=lo or p["rxpt"], line_spacing=XLS, color=WHITE, max_lines=6, **on))
    # ---- motion: the terms left to right, a plus sign after each; then the equals sign and the result as one beat
    for i, (pl, els) in enumerate(terms_made):
        dl = i * 200
        m.add(pl, "float_up", "after" if i == 0 else "with", delay=dl, dur=520, offset=0.02, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 160 + 60 * j, dur=380)
        if i < n - 1:
            m.add(ops[i], "zoom_fade", "with", delay=dl + 280, dur=380, scale_from=0.5)
    m.add(ops[-1], "zoom_fade", m.step, dur=380, scale_from=0.5, level="subtle")
    m.add(plate, "zoom_fade", "with", delay=180, dur=650, scale_from=0.92, level="subtle")
    for j, e in enumerate(r_els):
        m.add(e, "fade", "with", delay=420 + 80 * j, dur=420, level="subtle")
    _result_halo(c, m, plate, 900)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ equation: blocks
_BLK_TIERS = ((32, 18, 40, 19), (30, 17, 38, 18), (28, 16.5, 36, 17), (26, 16, 34, 16.5), (24, 15, 32, 16),
              (22, 14.5, 30, 15), (21, 14, 28, 14.5), (20, 13.5, 26, 14), (19, 13, 25, 13.5), (18, 12.5, 24, 13))
PLUS_W, EQ_W = 0.62, 1.0            # the plus signs' column; the equals sign's
_BLK_H = {2: 3.6, 3: 3.9, 4: 4.05}                                  # the stack, and the result beside it
BLK_GAP = 0.14


def _blocks_plan(spec: dict):
    terms, res = _terms(spec), _result(spec)
    n = len(terms)
    if not 2 <= n <= 4 or n != len(spec.get("terms") or []) or not res["title"]:
        return None
    sw = (CW - EQ_W) * 0.56
    bw = sw - PLUS_W
    rw = CW - EQ_W - sw
    H = _BLK_H[n]
    hb = (H - BLK_GAP * (n - 1)) / n
    px, py = 0.36, 0.18
    biw, riw = bw - 2 * px, rw - 0.84
    any_t = any(t["text"] for t in terms)
    for tpt, xpt, rpt0, rxpt0 in _BLK_TIERS:
        # the result takes the largest size its block holds, never smaller than this tier gives it
        best = None
        for rpt, rxpt in _SUM_RES:
            if rpt < rpt0 or (res["text"] and rxpt < rxpt0):
                break
            rth = _h(res["title"], "headline", rpt, riw, TLS)
            rxh = _h(res["text"], "body", rxpt, riw, XLS) if res["text"] else 0.0
            need_r = rth + (0.2 + rxh if res["text"] else 0.0)
            if (_tn(res["title"], rpt, riw) <= 4 and not (res["text"] and _n(res["text"], "body", rxpt, riw, XLS) > 8)
                    and need_r <= H - 0.84):
                best = (rpt, rxpt, rth, rxh, need_r)
                break
        if best is None:
            continue
        rpt, rxpt, rth, rxh, need_r = best
        for mode in (("stack", "inline") if any_t else ("stack",)):
            if mode == "stack":
                tws = (biw, biw)
                ok = all(_tn(t["title"], tpt, biw) <= 2 and
                         (not t["text"] or _n(t["text"], "body", xpt, biw, XLS) <= 3) for t in terms)
                needs = [_h(t["title"], "headline", tpt, biw, TLS) + (0.1 + _h(t["text"], "body", xpt, biw, XLS) if t["text"] else 0.0)
                         for t in terms]
            else:
                tws = (biw * 0.36, biw * 0.64 - 0.3)               # the title at the left, its text beside it
                ok = all(_tn(t["title"], tpt, tws[0]) <= 3 and
                         (not t["text"] or _n(t["text"], "body", xpt, tws[1], XLS) <= 4) for t in terms)
                needs = [max(_h(t["title"], "headline", tpt, tws[0], TLS), _h(t["text"], "body", xpt, tws[1], XLS)) for t in terms]
            if ok and max(needs) <= hb - 2 * py:
                return {"terms": terms, "res": res, "n": n, "sw": sw, "bw": bw, "rw": rw, "H": H, "hb": hb, "px": px,
                        "py": py, "biw": biw, "riw": riw, "mode": mode, "tws": tws, "tpt": tpt, "xpt": xpt, "rpt": rpt,
                        "rxpt": rxpt, "rth": rth, "rxh": rxh, "need_r": need_r}
    return None


@form("equation", "blocks", original="sum", fits=lambda s: _blocks_plan(s) is not None)
def equation_blocks(spec: dict, ctx: Ctx):
    """The terms stacked as blocks on top of one another, a plus sign before each after the first, like a sum written
    in a column; an equals sign, and beside them the result as one lit block of the same total height."""
    p = _blocks_plan(spec)
    if p is None:
        return hand_back("equation", spec, ctx, "equation 'blocks' holds 2-4 terms of a short title and a line or two each; "
                         "drawn as a sum")
    rec = ctx.deck.add("equation", "Title Only")
    rec.meta["variant"] = "blocks"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    n, H, hb, px, py = p["n"], p["H"], p["hb"], p["px"], p["py"]
    y0 = TOP + (ROOM - H) * 0.45
    bx = L + PLUS_W
    made = []
    for i, t in enumerate(p["terms"]):
        y = y0 + i * (hb + BLK_GAP)
        block = c.panel(bx, y, p["bw"], hb, name=f"Term {i + 1}")
        on = {"container": block.id}
        if p["mode"] == "stack":
            th = _h(t["title"], "headline", p["tpt"], p["biw"], TLS)
            xh = _h(t["text"], "body", p["xpt"], p["biw"], XLS) if t["text"] else 0.0
            need = th + (0.1 + xh if t["text"] else 0.0)
            ty = y + (hb - need) / 2
            els = [c.text(bx + px, ty, p["biw"], th + 0.05, t["title"], name=f"Term {i + 1} Title", size=p["tpt"],
                          min_size=p["tpt"], font_role="headline", line_spacing=TLS, max_lines=2, **on)]
            if t["text"]:
                els.append(c.text(bx + px, ty + th + 0.1, p["biw"], xh + 0.05, t["text"], name=f"Term {i + 1} Text",
                                  size=p["xpt"], min_size=p["xpt"], line_spacing=XLS, color=c.s["text_secondary"], max_lines=3, **on))
        else:
            w0, w1 = p["tws"]
            els = [c.text(bx + px, y + py, w0, hb - 2 * py, t["title"], name=f"Term {i + 1} Title", size=p["tpt"],
                          min_size=p["tpt"], font_role="headline", line_spacing=TLS, anchor="ctr", max_lines=3, **on)]
            if t["text"]:
                els.append(c.text(bx + px + w0 + 0.3, y + py, w1, hb - 2 * py, t["text"], name=f"Term {i + 1} Text",
                                  size=p["xpt"], min_size=p["xpt"], line_spacing=XLS, color=c.s["text_secondary"],
                                  anchor="ctr", max_lines=4, **on))
        plus = _op(c, L, y + hb / 2, PLUS_W, "+", 44, name=f"Plus {i}", color=c.s["text_secondary"]) if i else None
        made.append((block, els, plus))
    eq = _op(c, L + p["sw"], y0 + H / 2, EQ_W, "=", 54, name="Equals", color=c.accent_text)
    rx = L + p["sw"] + EQ_W
    plate = feature_panel(c, rx, y0, p["rw"], H, name="Result")
    on = {"container": plate.id}
    ry = y0 + (H - p["need_r"]) / 2
    r_els = [c.text(rx + 0.42, ry, p["riw"], p["rth"] + 0.05, p["res"]["title"], name="Result Title", size=p["rpt"],
                    min_size=p["rpt"], font_role="headline", line_spacing=TLS, color=WHITE, max_lines=4, **on)]
    if p["res"]["text"]:
        r_els.append(c.text(rx + 0.42, ry + p["rth"] + 0.2, p["riw"], p["rxh"] + 0.05, p["res"]["text"], name="Result Text",
                            size=p["rxpt"], min_size=p["rxpt"], line_spacing=XLS, color=WHITE, max_lines=8, **on))
    # ---- motion: the blocks settle onto the stack one after another, each with its plus sign; then the result fills
    for i, (block, els, plus) in enumerate(made):
        dl = i * 220
        m.add(block, "glide", "after" if i == 0 else "with", delay=dl, dur=560, dy=-0.03, level="subtle")
        m.add(plus, "zoom_fade", "with", delay=dl + 200, dur=360, scale_from=0.5)
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 180 + 60 * j, dur=380)
    m.add(eq, "zoom_fade", m.step, dur=380, scale_from=0.5, level="subtle")
    m.add(plate, "wipe", "with", delay=150, direction="bottom", dur=750, level="subtle")
    for j, e in enumerate(r_els):
        m.add(e, "fade", "with", delay=600 + 80 * j, dur=420, level="subtle")
    _result_halo(c, m, plate, 1100)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== myths
def _myths(spec: dict) -> list[dict]:
    out = []
    for x in spec.get("myths") or []:
        if isinstance(x, dict) and str(x.get("myth") or "").strip() and str(x.get("fact") or "").strip():
            out.append({"myth": str(x["myth"]).strip(), "fact": str(x["fact"]).strip()})
    return out


def _quoted(t: str) -> str:
    """A myth is something people say: it is set in quotation marks."""
    t = t.strip().strip('"“”')
    return f"“{t}”"


def _mark(c, x: float, cy: float, *, name: str, which: str, on_lit: bool = False, container=None, d: float = 0.2):
    """The label's mark: an open Ring for a myth, a filled disc of light for a fact."""
    lit = WHITE if on_lit else _lit(c)
    if which == "myth":
        el = c.shape("donut", x, cy - d / 2, d, d, name=name, role="diagram", fill=c.s["text_muted"], adj={"adj": 16000},
                     overlap_ok=True)
    else:
        el = c.shape("ellipse", x, cy - d / 2, d, d, name=name, role="diagram", fill=lit, overlap_ok=True,
                     effects_raw="")
    el.container = container
    return el


def _ghost(c, x: float, y: float, w: float, h: float, *, name: str):
    """A quiet card: the faintest tint of grey inside a dashed outline, for what is said and not so."""
    col = c.s["text_muted"]
    adj = {"adj": int(min(50000, c.radius() / max(0.01, min(w, h)) * 100000))}
    el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj=adj,
                 fill_raw=fx.linear([(col, 0, 12 if c.dark else 9), (col, 100, 5 if c.dark else 4)], 90),
                 line_raw=f'<a:ln w="12700"><a:solidFill>{fx.tint(col, 100, 0, 75)}</a:solidFill><a:prstDash val="dash"/></a:ln>',
                 effects_raw="")
    from ...core import mix
    el.fill = mix(c.bg_hex, col, 0.09 if c.dark else 0.07)
    return el


# ------------------------------------------------------------------ myths: cards
_MC_TIERS = ((24, 26), (22, 24), (20, 22), (19, 21), (18, 20), (17, 19), (16, 18), (15, 17), (14, 16), (13.5, 15),
             (13, 14), (12.5, 13.5), (12, 13))                    # myth, fact; past the last the layout warns
_MC_SMALL = ((11.5, 12.5), (11, 12), (10.5, 11.5), (10.5, 11), (10.5, 10.5))
_MC_START = {2: 0, 3: 2, 4: 4}
_MC_LINK = {2: 0.6, 3: 0.56, 4: 0.46}                               # the arrow from a myth down to its fact
_MC_PAD = {2: 0.36, 3: 0.3, 4: 0.22}
LAB = 0.26                          # a label's row: its mark and its word


def _mcards_plan(ms: list[dict]):
    """A column per pair: the myth's card, the arrow, the fact's card. Every myth card is as tall as the tallest, and
    every fact card too, so the row of myths and the row of facts each read as one line."""
    n = len(ms)
    if not 1 <= n <= 4:
        return None
    gap = 0.3 if n <= 3 else 0.22
    pad, link = _MC_PAD.get(n, 0.36), _MC_LINK.get(n, 0.6)
    cw = (CW - gap * (n - 1)) / n
    iw = cw - 2 * pad
    last = None
    for k, (mpt, fpt) in enumerate(_MC_TIERS[_MC_START.get(n, 0):] + _MC_SMALL):
        mh = max(_h(_quoted(x["myth"]), "body", mpt, iw, XLS) for x in ms)
        fh = max(_h(x["fact"], "body_semibold", fpt, iw, XLS) for x in ms)
        mch = 2 * pad + LAB + 0.14 + mh
        fch = 2 * pad + LAB + 0.14 + fh
        total = mch + link + fch
        ok = (all(_n(_quoted(x["myth"]), "body", mpt, iw, XLS) <= 5 for x in ms)
              and all(_n(x["fact"], "body_semibold", fpt, iw, XLS) <= 8 for x in ms) and total <= ROOM)
        last = {"n": n, "gap": gap, "pad": pad, "link": link, "cw": cw, "iw": iw, "mpt": mpt, "fpt": fpt, "mh": mh,
                "fh": fh, "mch": mch, "fch": fch, "total": min(total, ROOM), "tight": not ok or (mpt, fpt) in _MC_SMALL}
        if ok:
            return last
    return last


def _mcards_fit(spec: dict) -> bool:
    ms = _myths(spec)
    if not 2 <= len(ms) <= 4:
        return False
    p = _mcards_plan(ms)
    return p is not None and not p["tight"]


@kind("myths", group="narrative",
      purpose="Set straight what people believe about a subject: each myth beside the fact that answers it.",
      use_when="Training, enablement or an early meeting where a room holds a few wrong ideas (it is slow, it means a "
               "rip and replace, it is only for big companies). 2-4 pairs, the myth a sentence as people say it, the "
               "fact a sentence or two. `variant: split` sets them as a page in two.",
      required=["headline", "myths"], optional=["kicker", "source", "labels"],
      limits={"myths": [2, 4], "myth_words": 12, "fact_words": 16},
      motion="The myths arrive first on their quiet cards; then, as one beat (a click in click mode), an arrow draws down "
             "from each and its fact rises on a lit card beneath.",
      original="cards", fits=_mcards_fit, signature={"myths"}, aliases=("myth_busting", "misconceptions", "myths_facts"))
def myths(spec: dict, ctx: Ctx):
    """A column per myth: the myth in quotation marks on a quiet dashed card under an open Ring and its label, an arrow
    down, and the fact under it on a card with a lit edge and a filled mark. Suits two to four myths the room should
    see answered side by side."""
    ms = clamp_items(_myths(spec), 2, 4, ctx, "myths.myths")
    rec = ctx.deck.add("myths", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _mcards_plan(ms)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these myths and facts are longer than the cards hold (myths of 12 "
                            "words, facts of 16); they are set as small as they go - shorten them or split the slide")
    n, gap, pad, cw, iw = p["n"], p["gap"], p["pad"], p["cw"], p["iw"]
    lo = 10.5 if p["tight"] else None
    y0 = TOP + (ROOM - p["total"]) * LIFT
    yf = y0 + p["mch"] + p["link"]
    lit = _lit(c)
    wm, wf = _label(spec, "myth"), _label(spec, "fact")
    mys, facts = [], []
    for i, x in enumerate(ms):
        cx0 = L + i * (cw + gap)
        card = _ghost(c, cx0, y0, cw, p["mch"], name=f"Myth {i + 1} Card")
        on = {"container": card.id}
        mk = _mark(c, cx0 + pad, y0 + pad + LAB / 2, name=f"Myth {i + 1} Mark", which="myth", **on)
        lab = _caps(c, cx0 + pad + 0.32, y0 + pad, iw - 0.32, wm, name=f"Myth {i + 1} Label", color=_caption(c, card.fill),
                    h=LAB, **on)
        said = c.text(cx0 + pad, y0 + pad + LAB + 0.14, iw, p["mh"] + 0.05, _quoted(x["myth"]), name=f"Myth {i + 1}",
                      size=p["mpt"], min_size=lo or p["mpt"], line_spacing=XLS, color=c.s["text_secondary"], max_lines=5, **on)
        mys.append((card, mk, lab, said))
        ax = cx0 + cw / 2
        arrow = living.link(c, living.Path.line((ax, y0 + p["mch"] + 0.08), (ax, yf - 0.1)), name=f"Myth {i + 1} Arrow",
                            color=lit, width=1.5, tail="triangle")
        fcard = c.panel(cx0, yf, cw, p["fch"], name=f"Fact {i + 1} Card")
        on = {"container": fcard.id}
        rr = c.radius()
        lip = c.shape("rect", cx0 + rr, yf - 0.012, cw - 2 * rr, 0.05, name=f"Fact {i + 1} Light", role="decor", overlap_ok=True,
                      fill_raw=fx.linear([(lit, 0, 0), (lit, 22, 95), (lit, 78, 95), (lit, 100, 0)], 0), line_raw=NOLINE,
                      effects_raw="", **on)
        fmk = _mark(c, cx0 + pad, yf + pad + LAB / 2, name=f"Fact {i + 1} Mark", which="fact", **on)
        flab = _caps(c, cx0 + pad + 0.32, yf + pad, iw - 0.32, wf, name=f"Fact {i + 1} Label", color=c.accent_text, h=LAB, **on)
        fact = c.text(cx0 + pad, yf + pad + LAB + 0.14, iw, p["fh"] + 0.05, x["fact"], name=f"Fact {i + 1}", size=p["fpt"],
                      min_size=lo or p["fpt"], font_role="body_semibold", line_spacing=XLS, max_lines=7, **on)
        facts.append((arrow, fcard, lip, fmk, flab, fact))
    # ---- motion: the myths as they are said, then every fact answers its myth in one beat
    for i, (card, mk, lab, said) in enumerate(mys):
        dl = i * 130
        m.add(card, "float_up", "after" if i == 0 else "with", delay=dl, dur=500, offset=0.02, level="subtle")
        m.add(mk, "zoom_fade", "with", delay=dl + 150, dur=320, scale_from=0.4)
        m.add(lab, "fade", "with", delay=dl + 180, dur=320)
        m.add(said, "fade", "with", delay=dl + 220, dur=380, level="subtle")
    for i, (arrow, fcard, lip, fmk, flab, fact) in enumerate(facts):
        dl = i * 150
        m.add(arrow, "wipe", m.step if i == 0 else "with", delay=dl, dur=380, direction="top", level="subtle")
        m.add(fcard, "float_up", "with", delay=dl + 200, dur=520, offset=0.02, level="subtle")
        m.add(lip, "wipe", "with", delay=dl + 420, dur=450, direction="left")
        m.add(fmk, "zoom_fade", "with", delay=dl + 380, dur=320, scale_from=0.4)
        m.add(flab, "fade", "with", delay=dl + 400, dur=320)
        m.add(fact, "fade", "with", delay=dl + 440, dur=400, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ myths: split
_MS_TIERS = ((21, 23), (20, 22), (19, 21), (18, 20), (17, 19), (16, 18), (15, 17), (14, 16), (13.5, 15), (13, 14),
             (12.5, 13.5), (12, 13))
_MS_START = {2: 0, 3: 2, 4: 4}
MS_MW = 4.0                         # the myths' column
MS_RUN = 1.3                       # from the myths' column to the seam: the run of each pair's link
NODE = 0.44                         # the numbered marker on the seam
MS_HEAD = 0.52                      # the two column heads
_MS_LOW = {2: 1.25, 3: 1.0, 4: 0.82}


def _split_plan(spec: dict):
    ms = _myths(spec)
    n = len(ms)
    if not 2 <= n <= 4 or n != len(spec.get("myths") or []):
        return None
    xs = L + MS_MW + MS_RUN
    fx0 = xs + NODE / 2 + 0.36
    fw = R - 0.36 - fx0
    vp = {2: 0.24, 3: 0.2}.get(n, 0.15)
    for mpt, fpt in _MS_TIERS[_MS_START[n]:]:
        if not (all(_n(_quoted(x["myth"]), "body", mpt, MS_MW, XLS) <= 4 for x in ms)
                and all(_n(x["fact"], "body", fpt, fw, XLS) <= 5 for x in ms)):
            continue
        rows = [max(_MS_LOW[n], max(_h(_quoted(x["myth"]), "body", mpt, MS_MW, XLS), _h(x["fact"], "body", fpt, fw, XLS)) + 2 * vp)
                for x in ms]
        total = MS_HEAD + sum(rows) + 0.16
        if total <= ROOM:
            return {"ms": ms, "n": n, "xs": xs, "fx0": fx0, "fw": fw, "mpt": mpt, "fpt": fpt, "rows": rows, "total": total}
    return None


@form("myths", "split", original="cards", fits=lambda s: _split_plan(s) is not None)
def myths_split(spec: dict, ctx: Ctx):
    """A page in two: the myths down the left in quotation marks, the facts on one lit page at the right, and each pair
    joined across the seam by a link with a numbered marker where it lands. Suits myths read one by one, in order."""
    p = _split_plan(spec)
    if p is None:
        return hand_back("myths", spec, ctx, "myths 'split' holds 2-4 pairs of a myth of up to four lines and a fact of "
                         "up to five; drawn as cards")
    rec = ctx.deck.add("myths", "Title Only")
    rec.meta["variant"] = "split"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    xs, fx0, fw, total = p["xs"], p["fx0"], p["fw"], p["total"]
    y0 = TOP + (ROOM - total) * LIFT
    lit = _lit(c)
    page = feature_panel(c, xs, y0, R - xs, total, name="Facts Page")
    on = {"container": page.id}
    hy = y0 + 0.16
    heads_l = [_mark(c, L, hy + LAB / 2, name="Myths Mark", which="myth"),
               _caps(c, L + 0.32, hy, MS_MW - 0.32, _label(spec, "myth"), name="Myths Label", color=_caption(c), h=LAB)]
    heads_r = [_mark(c, fx0, hy + LAB / 2, name="Facts Mark", which="fact", on_lit=True, **on),
               _caps(c, fx0 + 0.32, hy, fw - 0.32, _label(spec, "fact"), name="Facts Label", color=WHITE, h=LAB, **on)]
    under_l = _hairline(c, L, y0 + MS_HEAD, MS_MW, name="Myths Rule", alpha=70)
    under_r = _hairline(c, fx0, y0 + MS_HEAD, fw, name="Facts Rule", alpha=55, color=WHITE, container=page.id)
    rows, y = [], y0 + MS_HEAD
    for i, (x, rh) in enumerate(zip(p["ms"], p["rows"])):
        rule_l = _hairline(c, L, y, MS_MW, name=f"Row {i + 1} Myth Rule") if i else None
        rule_r = _hairline(c, fx0, y, fw, name=f"Row {i + 1} Fact Rule", alpha=40, color=WHITE, container=page.id) if i else None
        said = c.text(L, y + 0.05, MS_MW, rh - 0.1, _quoted(x["myth"]), name=f"Myth {i + 1}", size=p["mpt"], min_size=p["mpt"],
                      line_spacing=XLS, color=c.s["text_secondary"], anchor="ctr", max_lines=4)
        fact = c.text(fx0, y + 0.05, fw, rh - 0.1, x["fact"], name=f"Fact {i + 1}", size=p["fpt"], min_size=p["fpt"],
                      line_spacing=XLS, color=WHITE, anchor="ctr", max_lines=5, **on)
        ym = y + rh / 2
        path = living.Path.line((L + MS_MW + 0.14, ym), (xs - NODE / 2 - 0.04, ym))
        link = living.link(c, path, name=f"Pair {i + 1} Link", color=lit, width=1.4)
        node, num = _marker(c, xs, ym, NODE, i + 1, name=f"Pair {i + 1} Marker", container=page.id)
        rows.append((rule_l, rule_r, said, fact, path, link, node, num))
        y += rh
    # ---- motion: the myths down the left; then the lit page opens and each pair is joined in turn
    m.stagger(heads_l, "fade", first="after", gap=60, dur=320)
    m.add(under_l, "wipe", "with", direction="left", delay=120, dur=500)
    for i, (rule_l, _rr, said, *_rest) in enumerate(rows):
        m.add(rule_l, "wipe", "with", direction="left", delay=200 + i * 120, dur=420)
        m.add(said, "fade", "with", delay=240 + i * 120, dur=400, level="subtle")
    m.add(page, "wipe", m.step, direction="left", dur=700, level="subtle")
    m.stagger(heads_r + [under_r], "fade", first="with", gap=60, dur=320)
    for i, (_rl, rule_r, said, fact, path, link, node, num) in enumerate(rows):
        dl = 350 + i * 260
        m.add(rule_r, "fade", "with", delay=dl - 60, dur=320)
        m.add(link, "wipe", "with", delay=dl, dur=420, direction="left")
        m.add(node, "zoom_fade", "with", delay=dl + 300, dur=340, scale_from=0.4, level="subtle")
        m.add(num, "fade", "with", delay=dl + 380, dur=260, level="subtle")
        m.add(fact, "fade", "with", delay=dl + 420, dur=420, level="subtle")
    for i, (_rl, _rr, said, fact, path, link, node, num) in enumerate(rows):
        living.packets(c, m, path, name=f"Pair {i + 1} Light", size=0.1, t0=0.5, delay=900 + 260 * i, avoid=[node.box])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== glossary
def _defs(spec: dict) -> list[dict]:
    out = []
    for d in spec.get("definitions") or []:
        if isinstance(d, dict) and str(d.get("term") or "").strip() and str(d.get("meaning") or "").strip():
            out.append({"term": str(d["term"]).strip(), "meaning": str(d["meaning"]).strip()})
    return out


# ------------------------------------------------------------------ glossary: cards
_GRID = {3: (3,), 4: (2, 2), 5: (3, 2), 6: (3, 3), 7: (4, 3), 8: (4, 4)}
_TERM_PT = (36, 34, 32, 30, 28, 26, 24, 22, 21, 20, 19, 18, 17, 16)
_MEAN_PT = (19, 18, 17.5, 17, 16.5, 16, 15.5, 15, 14.5, 14, 13.5, 13, 12.5, 12)       # past the last the layout warns
_MEAN_SMALL = (11.5, 11, 10.5)
GC_RULE = 0.26                      # from the term to its meaning: the lit rule sits in this gap


def _gcards_plan(ds: list[dict]):
    """The grid's rows and the two sizes: the largest meaning size that fits, then the largest term size beside it
    (at least 1.35 times the meaning, so the term always leads). Every card is as tall as the tallest."""
    n = len(ds)
    if not 1 <= n <= 8:
        return None
    grid = _GRID.get(n, (n,))
    gap = 0.24 if n <= 4 else 0.2
    pad = 0.3 if n <= 4 else 0.24
    ws = []
    for cols in grid:
        ws += [(CW - gap * (cols - 1)) / cols - 2 * pad] * cols
    m_max = 6 if n <= 4 else 5
    last = None
    for mpt in _MEAN_PT + _MEAN_SMALL:
        if not all(_n(d["meaning"], "body", mpt, w, XLS) <= m_max for d, w in zip(ds, ws)):
            continue
        mh = max(_h(d["meaning"], "body", mpt, w, XLS) for d, w in zip(ds, ws))
        for tpt in _TERM_PT:
            if tpt > 2 * mpt or not all(_tn(d["term"], tpt, w) <= 2 for d, w in zip(ds, ws)):
                continue
            if tpt < 1.35 * mpt:
                break
            th = max(_h(d["term"], "headline", tpt, w, TLS) for d, w in zip(ds, ws))
            need = th + GC_RULE + mh
            ch = need + 2 * pad
            total = len(grid) * ch + gap * (len(grid) - 1)
            last = {"n": n, "grid": grid, "gap": gap, "pad": pad, "tpt": tpt, "mpt": mpt, "th": th, "mh": mh,
                    "need": need, "ch": ch, "total": total, "tight": mpt in _MEAN_SMALL}
            if total <= ROOM:
                # a few short entries: the cards grow to a sensible height and their words stand in the middle
                low = {1: 2.8, 2: 1.9}.get(len(grid), 1.2)
                if ch < low:
                    last["ch"] = low
                    last["total"] = len(grid) * low + gap * (len(grid) - 1)
                return last
    if last is not None:
        last["tight"] = True
        last["ch"] = min(last["ch"], (ROOM - last["gap"] * (len(grid) - 1)) / len(grid))
        last["total"] = min(last["total"], ROOM)
    return last


def _gcards_fit(spec: dict) -> bool:
    ds = _defs(spec)
    if not 3 <= len(ds) <= 8:
        return False
    p = _gcards_plan(ds)
    return p is not None and not p["tight"]


@kind("glossary", group="narrative",
      purpose="Say what the words mean: a few terms the room will hear, each with a plain meaning.",
      use_when="Training, onboarding or the opening of a technical session: 3-8 terms (acronyms, product names, "
               "jargon) with a sentence each. `variant: list` sets them as a dictionary page. One acronym spelled "
               "out letter by letter is `acronym`.",
      required=["headline", "definitions"], optional=["kicker", "source"],
      limits={"definitions": [3, 8], "term_words": 3, "meaning_words": 14},
      motion="The cards rise row by row, left to right; each term's lit rule draws out under it as its meaning fades in.",
      original="cards", fits=_gcards_fit, signature={"definitions"}, aliases=("jargon", "terminology", "dictionary"))
def glossary(spec: dict, ctx: Ctx):
    """A card per term in a grid that spans the slide: the term set large, a short lit rule, its meaning beneath at
    reading size. Suits three to eight terms an audience should be able to look up at a glance."""
    ds = clamp_items(_defs(spec), 3, 8, ctx, "glossary.definitions")
    rec = ctx.deck.add("glossary", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _gcards_plan(ds)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these definitions are longer than the cards hold (terms of 3 words, "
                            "meanings of 14); they are set as small as they go - shorten them or split the slide")
    lo = 10.5 if p["tight"] else None
    gap, pad, ch = p["gap"], p["pad"], p["ch"]
    y0 = TOP + (ROOM - p["total"]) * LIFT
    lit = _lit(c)
    made, k = [], 0
    for row, cols in enumerate(p["grid"]):
        cw = (CW - gap * (cols - 1)) / cols
        y = y0 + row * (ch + gap)
        for j in range(cols):
            if k >= len(ds):
                break
            d = ds[k]
            x = L + j * (cw + gap)
            card = c.panel(x, y, cw, ch, name=f"Term {k + 1} Card")
            on = {"container": card.id}
            ty = y + (ch - p["need"]) / 2
            term = c.text(x + pad, ty, cw - 2 * pad, p["th"] + 0.05, d["term"], name=f"Term {k + 1}", size=p["tpt"],
                          min_size=lo or p["tpt"], font_role="headline", line_spacing=TLS, max_lines=2, **on)
            rule = c.shape("rect", x + pad, ty + p["th"] + 0.11, min(0.9, cw - 2 * pad), 0.04, name=f"Term {k + 1} Rule",
                           role="decor", overlap_ok=True, line_raw=NOLINE,
                           fill_raw=fx.linear([(lit, 0, None), (c.s["brand"], 100, 0)], 0), **on)
            mean = c.text(x + pad, ty + p["th"] + GC_RULE, cw - 2 * pad, p["mh"] + 0.05, d["meaning"], name=f"Term {k + 1} Meaning",
                          size=p["mpt"], min_size=lo or p["mpt"], line_spacing=XLS, color=c.s["text_secondary"],
                          max_lines=6 if p["n"] <= 4 else 5, **on)
            made.append((card, term, rule, mean))
            k += 1
    # ---- motion: row by row, left to right; each rule draws out as its meaning arrives
    for i, (card, term, rule, mean) in enumerate(made):
        dl = i * 110
        m.add(card, "float_up", "after" if i == 0 else "with", delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(term, "fade", "with", delay=dl + 160, dur=380, level="subtle")
        m.add(rule, "wipe", "with", delay=dl + 260, dur=420, direction="left")
        m.add(mean, "fade", "with", delay=dl + 320, dur=400)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ glossary: list
_GL_VP = {3: 0.28, 4: 0.24, 5: 0.17, 6: 0.14, 7: 0.12, 8: 0.1}     # a row's padding above and below
GL_PAD = 0.42                       # the page's margins
GL_GUT = 0.5                        # the gutter between terms and meanings
GL_EDGE = 0.15                      # the page's own margin above the first entry and below the last


def _glist_plan(spec: dict):
    """The term column's width (the widest term), the two sizes and each entry's height. Entries grow to share the
    frame when they are short, so three entries fill the page as eight do."""
    ds = _defs(spec)
    n = len(ds)
    if not 3 <= n <= 8 or n != len(spec.get("definitions") or []):
        return None
    low = min(1.15, (ROOM - 2 * GL_EDGE) / n * 0.9)
    for mpt in _MEAN_PT:
        for tpt in _TERM_PT:
            if tpt > 1.8 * mpt:
                continue
            if tpt < 1.1 * mpt:
                break
            tw = min(4.2, max(1.6, max(_w1(d["term"], "headline", tpt) for d in ds) + 0.1))
            mx = L + GL_PAD + tw + GL_GUT
            mw = R - GL_PAD - mx
            if not (all(_tn(d["term"], tpt, tw) <= 2 for d in ds)
                    and all(_n(d["meaning"], "body", mpt, mw, XLS) <= 3 for d in ds)):
                continue
            rows = [max(low, max(_h(d["term"], "headline", tpt, tw, TLS), _h(d["meaning"], "body", mpt, mw, XLS))
                        + 2 * _GL_VP[n]) for d in ds]
            total = sum(rows) + 2 * GL_EDGE
            if total <= ROOM:
                return {"ds": ds, "n": n, "tpt": tpt, "mpt": mpt, "tw": tw, "mx": mx, "mw": mw, "rows": rows,
                        "total": total}
    return None


@form("glossary", "list", original="cards", fits=lambda s: _glist_plan(s) is not None)
def glossary_list(spec: dict, ctx: Ctx):
    """A dictionary page: one sheet across the slide, the terms in a column at the left set large, their meanings at
    the right, a lit gutter between and hairlines between the entries. Suits terms read in order, top to bottom."""
    p = _glist_plan(spec)
    if p is None:
        return hand_back("glossary", spec, ctx, "glossary 'list' holds 3-8 terms with meanings that fit their rows "
                         "(about a line each from six terms); drawn as cards")
    rec = ctx.deck.add("glossary", "Title Only")
    rec.meta["variant"] = "list"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    total = p["total"]
    y0 = TOP + (ROOM - total) * LIFT
    lit = _lit(c)
    sheet = c.panel(L, y0, CW, total, name="Glossary Page")
    on = {"container": sheet.id}
    gx = L + GL_PAD + p["tw"] + GL_GUT / 2
    gutter = c.shape("rect", gx - 0.012, y0 + 0.2, 0.024, total - 0.4, name="Gutter", role="decor", overlap_ok=True,
                     line_raw=NOLINE, fill_raw=fx.linear([(lit, 0, 0), (lit, 15, 80), (lit, 85, 80), (lit, 100, 0)], 90), **on)
    made, y = [], y0 + GL_EDGE
    for i, (d, rh) in enumerate(zip(p["ds"], p["rows"])):
        rule = _hairline(c, L + GL_PAD, y, CW - 2 * GL_PAD, name=f"Entry {i + 1} Rule", container=sheet.id) if i else None
        # the term's first line and the meaning's stand level, and the pair sits in the middle of its row
        th = _h(d["term"], "headline", p["tpt"], p["tw"], TLS)
        mh = _h(d["meaning"], "body", p["mpt"], p["mw"], XLS)
        lean = _fl(p["tpt"], TLS) - _fl(p["mpt"], XLS)
        t_off, m_off = max(0.0, -lean) / 2, max(0.0, lean) / 2
        top = y + (rh - max(t_off + th, m_off + mh)) / 2
        term = c.text(L + GL_PAD, top + t_off, p["tw"], th + 0.04, d["term"], name=f"Term {i + 1}", size=p["tpt"],
                      min_size=p["tpt"], font_role="headline", line_spacing=TLS, max_lines=2, balance=False, **on)
        mean = c.text(p["mx"], top + m_off, p["mw"], mh + 0.04, d["meaning"], name=f"Meaning {i + 1}", size=p["mpt"],
                      min_size=p["mpt"], line_spacing=XLS, color=c.s["text_secondary"], max_lines=3, balance=False, **on)
        made.append((rule, term, mean))
        y += rh
    # ---- motion: the page, its gutter drawing down, then the entries top to bottom
    m.add(sheet, "fade", "after", dur=450)
    m.add(gutter, "wipe", "with", direction="top", delay=150, dur=800)
    for i, (rule, term, mean) in enumerate(made):
        dl = 200 + i * 120
        m.add(rule, "wipe", "with", direction="left", delay=dl - 60, dur=420)
        m.add(term, "fade", "with", delay=dl, dur=380, level="subtle")
        m.add(mean, "fade", "with", delay=dl + 90, dur=380)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
# Each layout runs least, typical, most: the most carries every optional field and as many items as the kind allows,
# its text as long as a pitch slide's word budget lets it run (the limits themselves are checked on their own).
_CO_LEAST = {"headline": "Every *Socket* does three jobs", "subject": "Cato Socket",
             "parts": [{"title": "WAN ports"}, {"title": "Tunnel to the PoP"}, {"title": "Local breakout"}]}
_CO_TYPICAL = {"headline": "What sits inside a *Cato PoP*", "kicker": "Under the hood", "subject": "Cato PoP",
               "parts": [{"title": "Routing", "text": "Picks the best path across the backbone."},
                         {"title": "Security engines", "text": "Firewall and IPS look at traffic in one pass."},
                         {"title": "Policy", "text": "The same rules for every site and user."},
                         {"title": "Logging", "text": "Every flow lands in one data lake."}]}
_CO_MOST = {"headline": "*One small box* holds a whole branch network", "kicker": "Site anatomy",
            "subject": "The Cato Socket",
            "parts": [{"title": "Two uplinks", "text": "Fibre and broadband share the load."},
                      {"title": "5G backup", "text": "Takes over if both wired links drop."},
                      {"title": "Encrypted tunnels", "text": "One per uplink to the nearest PoP."},
                      {"title": "Zero-touch setup", "text": "Plug it in and it pulls its policy.", "highlight": True},
                      {"title": "LAN segments", "text": "Guest wifi and tills stay apart."},
                      {"title": "High availability", "text": "A standby Socket takes over in seconds."}],
            "source": "Socket data sheet"}

_EX_LEAST = {"headline": "The platform stacks up in *three layers*", "subject": "Cato SASE Platform",
             "parts": [{"title": "Management"}, {"title": "Security"}, {"title": "Network"}]}
_EX_TYPICAL = {"headline": "Peel back the platform and *four layers* show", "subject": "Cato SASE Platform",
               "parts": [{"title": "One console", "text": "Policy, events and reports in one place."},
                         {"title": "Security engines", "text": "Every engine runs in a single pass."},
                         {"title": "Global backbone", "text": "PoPs joined by a private network."},
                         {"title": "Edges", "text": "Sockets at sites, clients on laptops."}]}
_EX_MOST = {"headline": "Each request passes *six checks* on its way in", "kicker": "Inside the platform",
            "subject": "A single request",
            "parts": [{"title": "Identity", "text": "User and device are checked first."},
                      {"title": "Decryption", "text": "TLS opens once for every engine."},
                      {"title": "Threat prevention", "text": "IPS and anti-malware look for attacks.", "highlight": True},
                      {"title": "Data protection", "text": "DLP decides what may leave."},
                      {"title": "Routing", "text": "The backbone picks the fastest path."},
                      {"title": "Logging", "text": "One record lands in the data lake."}],
            "source": "Platform guide, sample flow"}

_SUM_LEAST = {"headline": "Sites plus users make *one network*",
              "terms": [{"title": "Sites on Sockets"}, {"title": "Users on the Client"}],
              "result": {"title": "One network for everyone"}}
_SUM_TYPICAL = {"headline": "What the pilot *added up to* by week six", "kicker": "The pilot",
                "terms": [{"title": "Nine sites", "text": "Moved onto Sockets over three weekends."},
                          {"title": "400 users", "text": "Swapped the old VPN for the Client."},
                          {"title": "One policy", "text": "Written once and applied everywhere."}],
                "result": {"title": "Everything runs from one console", "text": "Three tools retired by the end of the quarter."}}
_SUM_MOST = {"headline": "The board's asks add up to *a smaller bill*", "kicker": "The business case",
             "terms": [{"title": "Fewer circuits", "text": "Broadband replaces the costly MPLS lines."},
                       {"title": "No more boxes", "text": "Branch firewalls retire at refresh."},
                       {"title": "One contract", "text": "A single subscription replaces five."},
                       {"title": "Less firefighting", "text": "Nobody patches hardware overnight."}],
             "result": {"title": "A network that costs less each year", "text": "Spend falls in year two and stays flat."},
             "source": "Cost model, sample figures"}

_BLK_LEAST = {"headline": "Sockets and the Client build *one network*",
              "terms": [{"title": "Sockets at the sites"}, {"title": "The Client on laptops"}],
              "result": {"title": "One network"}}
_BLK_TYPICAL = {"headline": "Stack the pilot's results and *the case* makes itself", "kicker": "Pilot results",
                "terms": [{"title": "Nine sites live", "text": "Cut over on three quiet weekends."},
                          {"title": "400 remote users", "text": "Off the old VPN within a month."},
                          {"title": "One rulebook", "text": "Written once for sites and users."}],
                "result": {"title": "The remaining sites go next", "text": "The team plans their cutover for next quarter."}}
_BLK_MOST = {"headline": "Every line of the business case points *one way*", "kicker": "The sum",
             "terms": [{"title": "Circuits", "text": "Broadband in place of MPLS at small sites."},
                       {"title": "Hardware", "text": "Forty branch firewalls retire at refresh."},
                       {"title": "Contracts", "text": "Five renewals become one subscription."},
                       {"title": "Overtime", "text": "No more weekend patching."}],
             "result": {"title": "Lower spend from year two", "text": "The model shows it falling, then holding flat."},
             "source": "Cost model, sample figures"}

_MC_LEAST = {"headline": "What people *get wrong* about SASE",
             "myths": [{"myth": "Cloud security slows everything down.",
                        "fact": "Traffic rides a shorter path, so most apps get faster."},
                       {"myth": "We rip out the firewalls on day one.",
                        "fact": "Sites move one at a time, on your schedule."}]}
_MC_TYPICAL = {"headline": "Most rooms hold the same *three beliefs*", "kicker": "Clearing the air",
               "myths": [{"myth": "It only suits big companies.",
                          "fact": "A retailer with twelve stores went live in a week."},
                         {"myth": "Remote users still need a VPN.",
                          "fact": "The Client links them to the nearest PoP."},
                         {"myth": "We lose control of our policy.",
                          "fact": "Your team writes every rule in one console."}]}
_MC_MOST = {"headline": "Heard in *every first meeting*", "kicker": "Myths and facts",
            "labels": {"myth": "Belief", "fact": "Reality"},
            "myths": [{"myth": "Cutover means a risky weekend.", "fact": "Sites move one by one and can roll back."},
                      {"myth": "Traffic will crawl through the cloud.", "fact": "Each site uses the nearest PoP."},
                      {"myth": "Auditors will never sign off.", "fact": "Every flow stays searchable for a year."},
                      {"myth": "The team needs new skills.", "fact": "Rules read like users, sites and apps."}],
            "source": "Field notes"}

_MS_LEAST = {"headline": "Cloud security has *two myths* attached",
             "myths": [{"myth": "It slows everything down.", "fact": "Most apps get faster on the backbone."},
                       {"myth": "It means one big cutover.", "fact": "Sites move one at a time."}]}
_MS_TYPICAL = {"headline": "Set the record straight, *one claim at a time*", "kicker": "Myths",
               "myths": [{"myth": "SASE only suits big companies.",
                          "fact": "A retailer with twelve stores went live in a week."},
                         {"myth": "Remote users still need a VPN.",
                          "fact": "The Client links each one to the nearest PoP."},
                         {"myth": "We hand over control of our policy.",
                          "fact": "Your team writes every rule in one console."}]}
_MS_MOST = {"headline": "Each myth has a fact that *answers it*", "kicker": "First meetings",
            "labels": {"myth": "What we hear", "fact": "What happens"},
            "myths": [{"myth": "Cutover means a risky weekend.", "fact": "Sites move one by one and can roll back."},
                      {"myth": "Traffic will crawl through the cloud.", "fact": "Each site connects to the nearest PoP."},
                      {"myth": "Auditors will never sign off.", "fact": "Every flow stays searchable for a year."},
                      {"myth": "The team needs new skills.", "fact": "Rules read the way they think already."}],
            "source": "Field notes"}

_GC_LEAST = {"headline": "Three words you will hear *all morning*",
             "definitions": [{"term": "PoP", "meaning": "One of the sites where the service runs."},
                             {"term": "Socket", "meaning": "The box that links a branch to a PoP."},
                             {"term": "Client", "meaning": "The app that does the same for one laptop."}]}
_GC_TYPICAL = {"headline": "*The architecture* rests on five words", "kicker": "Glossary",
               "definitions": [{"term": "SASE", "meaning": "Networking and security sold as one cloud service."},
                               {"term": "ZTNA", "meaning": "Access to one app at a time, checked on every request."},
                               {"term": "SWG", "meaning": "The gateway that filters web traffic for every user."},
                               {"term": "CASB", "meaning": "Controls that see which cloud apps people use."},
                               {"term": "DLP", "meaning": "Rules that keep sensitive data where it belongs."}]}
_GC_MOST = {"headline": "Today's session *in plain words*", "kicker": "Reference",
            "definitions": [{"term": "PoP", "meaning": "A data centre running the service."},
                            {"term": "Socket", "meaning": "A branch's link to the nearest PoP."},
                            {"term": "Backbone", "meaning": "The private network joining the PoPs."},
                            {"term": "Single pass", "meaning": "Every engine checks a flow once."},
                            {"term": "ZTNA", "meaning": "Access to one app at a time."},
                            {"term": "SWG", "meaning": "The gateway that filters web traffic."},
                            {"term": "DLP", "meaning": "Rules that keep sensitive data inside."},
                            {"term": "XDR", "meaning": "Detection joined across network and endpoint."}],
            "source": "Session notes"}

_GL_LEAST = {"headline": "Know these *three words* and the rest follows",
             "definitions": [{"term": "PoP", "meaning": "A data centre that runs the service for nearby sites."},
                             {"term": "Socket", "meaning": "The small box that joins a branch to the nearest PoP."},
                             {"term": "Backbone", "meaning": "The private network that carries traffic between PoPs."}]}
_GL_TYPICAL = {"headline": "The acronyms on *every SASE slide*", "kicker": "Glossary",
               "definitions": [{"term": "SASE", "meaning": "Networking and security delivered as one cloud service."},
                               {"term": "ZTNA", "meaning": "Access to one app at a time, checked on every request."},
                               {"term": "SWG", "meaning": "The gateway that filters web traffic for every user."},
                               {"term": "CASB", "meaning": "Controls that see which cloud apps people use."},
                               {"term": "DLP", "meaning": "Rules that keep sensitive data where it belongs."}]}
_GL_MOST = {"headline": "Eight terms, *defined once* for today", "kicker": "Reference",
            "definitions": [{"term": "PoP", "meaning": "A data centre running the service."},
                            {"term": "Socket", "meaning": "A branch's link to the nearest PoP."},
                            {"term": "Backbone", "meaning": "The private network joining the PoPs."},
                            {"term": "Single pass", "meaning": "Every engine checks a flow once."},
                            {"term": "ZTNA", "meaning": "Access to one app at a time."},
                            {"term": "SWG", "meaning": "The gateway that filters web traffic."},
                            {"term": "DLP", "meaning": "Rules that keep sensitive data inside."},
                            {"term": "XDR", "meaning": "Detection joined across network and endpoint."}],
            "source": "Session notes"}

SAMPLES = {
    ("anatomy", "callouts"): [_CO_LEAST, _CO_TYPICAL, _CO_MOST],
    ("anatomy", "exploded"): [_EX_LEAST, _EX_TYPICAL, _EX_MOST],
    ("equation", "sum"): [_SUM_LEAST, _SUM_TYPICAL, _SUM_MOST],
    ("equation", "blocks"): [_BLK_LEAST, _BLK_TYPICAL, _BLK_MOST],
    ("myths", "cards"): [_MC_LEAST, _MC_TYPICAL, _MC_MOST],
    ("myths", "split"): [_MS_LEAST, _MS_TYPICAL, _MS_MOST],
    ("glossary", "cards"): [_GC_LEAST, _GC_TYPICAL, _GC_MOST],
    ("glossary", "list"): [_GL_LEAST, _GL_TYPICAL, _GL_MOST],
}
