"""Draft plug-in kinds (2.0) for stories, beliefs, knock-on effects and use cases.

storyboard    frames     numbered frames in a row (two rows for five and six): a framed scene, its caption beneath
              reel       one strip of film across the slide, sprockets top and bottom, the captions under it
principles    tablets    arch-topped tablets standing on one lit ledge: a Roman numeral in each arch, the words centred
              manifesto  a typographic page: numerals in a left column, each principle in headline type, hairlines
impact_chain  rings      Rings left to right, apart, each joined to the next by a lit link; light runs into the last, lit
              dominoes   plates leaning each on the next, pushed at the left; the business outcome on the last, lit
use_cases     cards      a card per case: who it is for, what happens, the result on a lit foot
              wheel      the cases as segments round a Ring that names the platform, labelled on both sides

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether a
plan exists and the layout draws it. A kind's own layout holds anything inside the kind's limits (it clamps longer
lists and sets the type smaller, with a composer note); its second layout hands back what it cannot hold.
"""
from __future__ import annotations

import math

from ...core import emu, mix
from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, diagram_headline, form, frame_motion, hand_back, \
    headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words on the lit feature panel
FLOOR = 6.35                        # content ends here; the source line sits below it
LIFT = 0.42                         # a block shorter than the frame stands a little above its middle
TOP = 2.25                          # under a two-line headline (layouts set with the full-size headline)


# ================================================================== shared pieces
def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _n(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> int:
    """How many lines a text runs to; a word too long for the width counts as far too many."""
    if not str(text).strip():
        return 0
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return 99 if f.broken_word else len(f.lines)


def _w1(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _fl(pt: float, ls: float = 1.0) -> float:
    return textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _cut(c) -> str:
    """The surface colour for cuts and holes, on the palette: a solid background as it is, a gradient's nearest stop."""
    from ...core import contrast
    if getattr(c, "relief", False):
        return c.bg_hex
    b = c.s["background"]
    if "solid" in b:
        return b["solid"]
    return min(b["gradient"], key=lambda s: contrast(s, c.bg_hex))


def _items(spec: dict, key: str, fields=("text",)) -> list[dict]:
    """A list field as dicts with a title and the named text fields (strings become titles); untitled items drop."""
    out = []
    for it in spec.get(key) or []:
        if isinstance(it, str):
            it = {"title": it}
        if isinstance(it, dict) and str(it.get("title") or "").strip():
            d = {"title": str(it["title"]).strip(), "hot": bool(it.get("highlight"))}
            for f in fields:
                d[f] = str(it.get(f) or "").strip()
            out.append(d)
    return out


def _icon_names(c, items: list[dict]) -> list[str] | None:
    """The icon of every item, when every item names one that exists; else None (the layout numbers them all)."""
    from ..icons import find
    if not items or not all(it.get("icon") for it in items):
        return None
    names = [find(it["icon"], c.surface_name) for it in items]
    return names if all(names) else None


def _some(items: list[dict], f: str) -> tuple[bool, bool]:
    """(any, all) items carry field f."""
    have = [bool(it.get(f)) for it in items]
    return any(have), bool(have) and all(have)


def _top_est(spec: dict) -> float:
    """Where a diagram may start under this headline, as `diagram_headline` will set it, judged without the deck: the
    narrower headline width and a kicker line are assumed, so a plan that fits here fits on the slide."""
    hl = plain(str(spec.get("headline") or ""))
    y = 0.86
    if not hl:
        return 1.5
    one = textfit.fit(hl, "headline", 11.0 * 72, 99 * 72, 30, 24, 1.0, max_lines=1)
    if one.fits and len(one.lines) <= 1:
        th = textfit.text_height_pt(1, "headline", one.pt, 0.95) / 72
    else:
        two = textfit.fit(hl, "headline", 11.0 * 72, 1.2 * 72, 28, 24, 0.95, max_lines=2)
        th = textfit.text_height_pt(max(1, len(two.lines)), "headline", two.pt, 0.95) / 72
    return max(y + th + 0.2, 1.5) + 0.12


def _top(head, kicker, top: float) -> float:
    return top + 0.12


def _numeral(c, x, y, w, h, n: int, *, name: str, size: float, color: str | None = None, container=None, align="ctr",
             number: bool = False):
    return c.text(x, y, w, h, str(n), name=name, size=size, font_role="headline", align=align, anchor="ctr", color=color,
                  fit=False, autofit=False, balance=False, container=container, number=number, line_spacing=0.9)


def _rrect(x: float, y: float, w: float, h: float, r: float, ox: float, oy: float) -> str:
    """One rounded rectangle as a closed subpath of a freeform whose box starts at (ox, oy)."""
    k = 0.5523 * r

    def P(a, b):
        return f'<a:pt x="{emu(a - ox)}" y="{emu(b - oy)}"/>'
    return (f"<a:moveTo>{P(x + r, y)}</a:moveTo><a:lnTo>{P(x + w - r, y)}</a:lnTo>"
            f"<a:cubicBezTo>{P(x + w - r + k, y)}{P(x + w, y + r - k)}{P(x + w, y + r)}</a:cubicBezTo>"
            f"<a:lnTo>{P(x + w, y + h - r)}</a:lnTo>"
            f"<a:cubicBezTo>{P(x + w, y + h - r + k)}{P(x + w - r + k, y + h)}{P(x + w - r, y + h)}</a:cubicBezTo>"
            f"<a:lnTo>{P(x + r, y + h)}</a:lnTo>"
            f"<a:cubicBezTo>{P(x + r - k, y + h)}{P(x, y + h - r + k)}{P(x, y + h - r)}</a:cubicBezTo>"
            f"<a:lnTo>{P(x, y + r)}</a:lnTo>"
            f"<a:cubicBezTo>{P(x, y + r - k)}{P(x + r - k, y)}{P(x + r, y)}</a:cubicBezTo><a:close/>")


# ================================================================== storyboard
def _frames(spec: dict) -> list[dict]:
    return _items(spec, "frames", ("text", "icon"))


def _lit_index(items: list[dict]) -> int | None:
    return next((i for i, it in enumerate(items) if it["hot"]), None)


_SB_TIERS = ((22, 16), (21, 15.5), (20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12),
             (13.5, 11.5), (13, 11), (12.5, 10.5), (12, 10.5))
_SB_START = {1: 0, 2: 0, 3: 0, 4: 2, 5: 4, 6: 4}


def _frames_plan(fs: list[dict], top: float):
    """Frame grid, type sizes and the frames' height. `tight` says the captions are longer than the frames hold even at
    their smallest type (the kind's own layout still draws them, as small as they go)."""
    n = len(fs)
    if not 1 <= n <= 6:
        return None
    rows = 1 if n <= 4 else 2
    cols = n if rows == 1 else 3
    gap = 0.3 if cols <= 3 else 0.26
    cw = (CW - gap * (cols - 1)) / cols
    room = FLOOR - top
    # two rows stand half an inch apart, on shorter tiles (the 2.0 review: the second row's frames started just under
    # the first row's captions)
    rowgap, capgap = (0.34 if rows == 1 else 0.52), 0.2
    any_text = any(f["text"] for f in fs)
    t_max, b_max = 2, 3
    plan = None
    for tpt, bpt in _SB_TIERS[_SB_START[n]:]:
        th = max(_h(f["title"], "body_semibold", tpt, cw, 1.1) for f in fs)
        bh = max((_h(f["text"], "body", bpt, cw, 1.2) for f in fs if f["text"]), default=0.0)
        cap = th + (0.07 + bh if any_text else 0.0)
        if rows == 1:
            fh = min(cw * 0.6, room - capgap - cap)
            low = max(1.35, cw * 0.42)
        else:
            fh = min(cw / 3.0, (room - rowgap - rows * (capgap + cap)) / rows)
            low = max(1.05, cw / 3.7)
        ok = (max(_n(f["title"], "body_semibold", tpt, cw, 1.1) for f in fs) <= t_max
              and all(_n(f["text"], "body", bpt, cw, 1.2) <= b_max for f in fs) and fh >= low)
        plan = {"n": n, "rows": rows, "cols": cols, "gap": gap, "cw": cw, "rowgap": rowgap, "capgap": capgap,
                "tpt": tpt, "bpt": bpt, "th": th, "bh": bh, "cap": cap, "fh": max(fh, 0.9), "any_text": any_text,
                "tight": not ok}
        if ok:
            break
    return plan


def _frames_fit(spec: dict) -> bool:
    fs = _frames(spec)
    p = _frames_plan(fs, _top_est(spec)) if 3 <= len(fs) <= 6 else None
    return p is not None and not p["tight"]


def _scene(c, i: int, f: dict, x: float, y: float, w: float, h: float, *, lit: bool, icon: str | None, numbered: bool,
           frame, fill: str):
    """What a frame holds: its icon (with the frame's number in the corner) or a Ring with the number inside."""
    on = {"container": frame.id}
    els = []
    if icon:
        els.append(c.text(x + 0.2, y + 0.16, 0.7, 0.24, f"{i + 1:02d}", name=f"Frame {i + 1} Index", size=11,
                          font_role="body_semibold", color=WHITE if lit else c.accent_text, spacing=1.4, fit=False,
                          autofit=False, balance=False, **on))
        s = max(0.5, min(h * 0.5, w * 0.3, 1.3))
        ic = c.icon(icon, x + (w - s) / 2, y + (h - s) / 2 + 0.04, s, label=plain(f["title"]), el_name=f"Frame {i + 1} Icon",
                    variant="green" if lit else None, on=fill)
        ic.container = frame.id
        els.append(ic)
        return els, ic
    d = max(0.6, min(h * 0.6, w * 0.36, 1.55))
    cx, cy = x + w / 2, y + h / 2
    ring = c.ring(cx, cy, d, name=f"Frame {i + 1} Ring", color=WHITE if lit else c.s["brand"], thickness=0.075,
                  role="diagram")[0]
    ring.container = frame.id
    num = _numeral(c, cx - d / 2, cy - d * 0.32, d, d * 0.64, i + 1, name=f"Frame {i + 1} Numeral", size=round(d * 24),
                   color=WHITE if lit else None, container=frame.id, number=not lit)
    els += [ring, num]
    return els, ring


@kind("storyboard", group="narrative",
      purpose="A short story told in pictures: a user's morning, an attack, a site going live, one frame per moment.",
      use_when="A sequence the room should watch happen. 3-6 frames, each a title and a line of text, with an `icon` on "
               "every frame or on none (then the frames are numbered). `highlight: true` on one frame lights it. "
               "`variant: reel` sets the frames on a strip of film.",
      required=["headline", "frames"], optional=["kicker", "source"],
      limits={"frames": [3, 6], "title_words": 5, "text_words": 14},
      motion="The frames cut in one after another in reading order, each caption arriving with its frame; a lit frame's "
             "picture keeps a breathing halo.",
      original="frames", fits=_frames_fit, signature={"frames"}, aliases=("story_frames", "scenes"))
def storyboard(spec: dict, ctx: Ctx):
    """Numbered frames in a row, or in two rows for five and six: each a framed scene holding a large icon, or a Ring
    with the frame's number, and its caption beneath. Suits a story told as moments: a user's morning, an attack
    played back, a site going live."""
    raw = _frames(spec)
    if 0 < sum(1 for f in raw if f["icon"]) < len(raw):
        ctx.warnings.append(f"slide {ctx.slide_no}: storyboard frames draw an icon on every frame or on none; "
                            f"{sum(1 for f in raw if f['icon'])} of {len(raw)} name one, so the frames are numbered")
    fs = clamp_items(raw, 3, 6, ctx, "storyboard.frames")
    rec = ctx.deck.add("storyboard", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    top = _top(head, kicker, top)
    p = _frames_plan(fs, top)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these frames' captions are longer than the frames hold (titles of 5 "
                            "words, text of 14); they are set as small as they go - shorten them or split the story")
    icons = _icon_names(c, fs)
    lit = _lit_index(fs)
    rows, cols, gap, cw, fh = p["rows"], p["cols"], p["gap"], p["cw"], p["fh"]
    cap, capgap, rowgap = p["cap"], p["capgap"], p["rowgap"]
    room = FLOOR - top
    total = rows * (fh + capgap + cap) + (rows - 1) * rowgap
    y0 = top + max(0.0, room - total) * LIFT
    slack = 1 if p["tight"] else 0
    made = []
    for i, f in enumerate(fs):
        r, k = divmod(i, cols)
        in_row = cols if r < rows - 1 else len(fs) - cols * (rows - 1)
        x0 = L + (CW - (in_row * cw + (in_row - 1) * gap)) / 2           # a short last row sits centred
        x, y = x0 + k * (cw + gap), y0 + r * (fh + capgap + cap + rowgap)
        hot = i == lit
        frame = feature_panel(c, x, y, cw, fh, name=f"Frame {i + 1}") if hot else c.panel(x, y, cw, fh, name=f"Frame {i + 1}")
        inner, mark = _scene(c, i, f, x, y, cw, fh, lit=hot, icon=icons[i] if icons else None, numbered=not icons,
                             frame=frame, fill=frame.fill)
        ty = y + fh + capgap
        title = c.text(x, ty, cw, p["th"] + 0.05, f["title"], name=f"Frame {i + 1} Title", size=p["tpt"],
                       min_size=min(p["tpt"], 12), font_role="body_semibold", line_spacing=1.1, max_lines=2 + slack,
                       balance=True)
        text = c.text(x, ty + p["th"] + 0.07, cw, p["bh"] + 0.05, f["text"], name=f"Frame {i + 1} Text", size=p["bpt"],
                      min_size=10.5, color=c.s["text_secondary"], line_spacing=1.2, max_lines=3 + slack,
                      balance=False) if f["text"] else None
        made.append((frame, inner, mark, title, text, hot))
    # ---- motion: each frame cuts in, its picture lands, its caption follows; the next frame comes on the beat after
    for i, (frame, inner, mark, title, text, hot) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        d = 0 if trig != "with" else i * 300
        m.add(frame, "zoom_fade", trig, delay=d, dur=520, scale_from=0.92, level="subtle")
        for j, e in enumerate(inner):
            m.add(e, "zoom_fade" if not e.is_text_shape or e.role == "diagram" else "fade", "with", delay=d + 180 + j * 60,
                  dur=420, scale_from=0.6)
        m.add(title, "fade", "with", delay=d + 220, dur=380, level="subtle")
        m.add(text, "fade", "with", delay=d + 300, dur=380)
        if hot:
            living.halo(c, m, mark, color=WHITE if not c.dark else c.s["accent"], pad=0.08, delay=d + 700, period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ storyboard: reel
_REEL_TIERS = ((20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13.5, 11.5), (13, 11),
               (12.5, 10.5))
_REEL_START = {1: 0, 2: 0, 3: 0, 4: 2, 5: 4, 6: 5}
SPROCKET = 0.34                     # the band of holes along each edge of the strip
SIDE = 0.26                         # the strip's end beyond its first and last frame


def _reel_plan(spec: dict, top: float | None = None):
    """The strip's frames and the captions under them, or None: the reel takes 3-6 frames, icons on all or none, and
    captions that fit under their frames."""
    fs = _frames(spec)
    n = len(fs)
    if not 3 <= n <= 6 or n != len(spec.get("frames") or []):
        return None
    if 0 < sum(1 for f in fs if f["icon"]) < n:
        return None
    top = _top_est(spec) if top is None else top
    room = FLOOR - top
    fg = 0.18
    fw = (CW - 2 * SIDE - fg * (n - 1)) / n
    any_text = any(f["text"] for f in fs)
    b_max = 3 if n <= 4 else 4
    for tpt, bpt in _REEL_TIERS[_REEL_START[n]:]:
        if any(_n(f["title"], "body_semibold", tpt, fw, 1.1) > 2 for f in fs):
            continue
        if any(_n(f["text"], "body", bpt, fw, 1.2) > b_max for f in fs):
            continue
        th = max(_h(f["title"], "body_semibold", tpt, fw, 1.1) for f in fs)
        bh = max((_h(f["text"], "body", bpt, fw, 1.2) for f in fs if f["text"]), default=0.0)
        cap = th + (0.07 + bh if any_text else 0.0)
        fh = min(fw * 0.62, room - 2 * SPROCKET - 0.26 - cap)
        if fh < max(1.0, fw * 0.44):
            continue
        return {"fs": fs, "n": n, "fg": fg, "fw": fw, "fh": fh, "tpt": tpt, "bpt": bpt, "th": th, "bh": bh, "cap": cap,
                "any_text": any_text}
    return None


def _holes(c, x: float, y: float, w: float, *, name: str):
    """A row of sprocket holes punched through the strip: one freeform, the surface showing through each hole."""
    hw, hh, pitch = 0.15, 0.11, 0.3
    k = int((w - 0.2) // pitch)
    x0 = x + (w - (k - 1) * pitch - hw) / 2
    box = (x0, y, x0 + (k - 1) * pitch + hw, y + hh)
    path = "".join(_rrect(x0 + j * pitch, y, hw, hh, 0.025, box[0], box[1]) for j in range(k))
    xml = f'<a:path w="{emu(box[2] - box[0])}" h="{emu(hh)}">{path}</a:path>'
    fill, line, eff = fx.pressed(_cut(c), c.dark, hw, hh, size=0.12)
    el = c.custom_shape(box[0], box[1], box[2] - box[0], hh, xml, name=name, role="decor", fill_raw=fill, line_raw=line,
                        effects_raw=eff)
    return el


@form("storyboard", "reel", original="frames", fits=lambda s: _reel_plan(s) is not None)
def storyboard_reel(spec: dict, ctx: Ctx):
    """One strip of film across the slide, sprocket holes along both edges and the frames inside it, the captions
    beneath. A lit frame is where the projector's light comes to rest. Suits a story of three to six moments read as
    one continuous take."""
    p = _reel_plan(spec)
    if p is None:
        return hand_back("storyboard", spec, ctx, "storyboard 'reel' holds 3-6 frames with an icon on all or none and "
                         "captions of a few lines; drawn as frames")
    rec = ctx.deck.add("storyboard", "Title Only")
    rec.meta["variant"] = "reel"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    top = _top(head, kicker, top)
    p = _reel_plan(spec, top) or p
    fs, n, fg, fw, fh = p["fs"], p["n"], p["fg"], p["fw"], p["fh"]
    icons = _icon_names(c, fs)
    lit = _lit_index(fs)
    sh = fh + 2 * SPROCKET
    total = sh + 0.26 + p["cap"]
    room = FLOOR - top
    sy = top + max(0.0, room - total) * LIFT
    # the strip: the look's own material on a dark slide; on a light one, a strip of Dark Pine film
    if c.dark:
        strip = c.panel(L, sy, CW, sh, name="Film Strip")
    else:
        strip = c.shape("roundRect", L, sy, CW, sh, name="Film Strip", role="panel", fill=c.s["text"],
                        adj={"adj": int(min(50000, c.radius() / sh * 100000))})
    holes = [_holes(c, L, sy + (SPROCKET - 0.11) / 2, CW, name="Sprockets Top"),
             _holes(c, L, sy + sh - SPROCKET + (SPROCKET - 0.11) / 2, CW, name="Sprockets Bottom")]
    for h_ in holes:
        h_.container = strip.id
    made = []
    for i, f in enumerate(fs):
        x, y = L + SIDE + i * (fw + fg), sy + SPROCKET
        hot = i == lit
        if hot:
            win = feature_panel(c, x, y, fw, fh, name=f"Frame {i + 1}", radius=0.05, container=strip.id)
        elif c.relief:
            win = c.pressed("roundRect", x, y, fw, fh, name=f"Frame {i + 1}", role="panel", container=strip.id,
                            adj={"adj": int(min(50000, 0.05 / min(fw, fh) * 100000))})
        elif c.dark:
            win = c.shape("roundRect", x, y, fw, fh, name=f"Frame {i + 1}", role="panel", container=strip.id,
                          adj={"adj": int(min(50000, 0.05 / min(fw, fh) * 100000))},
                          fill_raw=fx.linear([(c.s["brand"], 0, 30), (c.s["brand"], 100, 12)], 90),
                          line_raw=f'<a:ln w="6350"><a:solidFill>{fx.tint(c.s["brand"], alpha=55)}</a:solidFill></a:ln>')
            win.fill = mix(strip.fill or c.bg_hex, c.s["brand"], 0.22)
        else:
            win = c.shape("roundRect", x, y, fw, fh, name=f"Frame {i + 1}", role="panel", container=strip.id,
                          adj={"adj": int(min(50000, 0.05 / min(fw, fh) * 100000))},
                          fill_raw=fx.linear([(c.bg_hex, 0, None), (c.s["panel"], 100, None)], 90), line_raw=NOLINE)
            win.fill = c.bg_hex
        inner, mark = _scene(c, i, f, x, y, fw, fh, lit=hot, icon=icons[i] if icons else None, numbered=not icons,
                             frame=win, fill=win.fill)
        ty = sy + sh + 0.26
        title = c.text(x, ty, fw, p["th"] + 0.05, f["title"], name=f"Frame {i + 1} Title", size=p["tpt"], min_size=p["tpt"],
                       font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=True)
        text = c.text(x, ty + p["th"] + 0.07, fw, p["bh"] + 0.05, f["text"], name=f"Frame {i + 1} Text", size=p["bpt"],
                      min_size=p["bpt"], color=c.s["text_secondary"], line_spacing=1.2, max_lines=4,
                      balance=False) if f["text"] else None
        made.append((win, inner, mark, title, text, hot))
    # ---- motion: the film feeds in from the left, then the frames light one after another with their captions
    m.add(strip, "wipe", "after", direction="left", dur=700, level="subtle")
    for h_ in holes:
        m.add(h_, "wipe", "with", direction="left", dur=700)
    for i, (win, inner, mark, title, text, hot) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        d = 0 if trig != "with" else i * 260
        m.add(win, "fade", trig, delay=d, dur=420, level="subtle")
        for j, e in enumerate(inner):
            m.add(e, "zoom_fade" if not e.is_text_shape or e.role == "diagram" else "fade", "with", delay=d + 140 + j * 60,
                  dur=400, scale_from=0.6)
        m.add(title, "fade", "with", delay=d + 200, dur=380, level="subtle")
        m.add(text, "fade", "with", delay=d + 280, dur=380)
    if lit is not None:
        # the projector's light sweeps the strip and comes to rest on the lit frame
        bw = max(0.35, min(0.8, CW * 0.08))
        cxl = L + SIDE + lit * (fw + fg) + fw / 2
        t0 = max(0.0, min(1.0, (cxl - bw / 2 - L) / (CW - bw)))
        # its blade runs between the sprocket rows only (the 2.0 review: across the whole strip it lit the holes)
        living.beam(c, m, L, sy + SPROCKET, CW, fh, name="Projector Light", delay=600, t0=t0)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== principles
def _principles(spec: dict) -> list[dict]:
    return _items(spec, "principles", ("text",))


_TAB_TIERS = {3: ((30, 17), (28, 16.5), (26, 16), (24, 15.5), (22, 15), (20, 14.5), (19, 14), (18, 13.5), (17, 13), (16, 12.5)),
              4: ((26, 16), (24, 15.5), (22, 15), (21, 14.5), (20, 14), (19, 13.5), (18, 13), (17, 12.5), (16, 12), (15, 11.5)),
              5: ((22, 15), (21, 14.5), (20, 14), (19, 13.5), (18, 13), (17, 12.5), (16, 12), (15, 11.5), (14, 11), (13, 10.5)),
              6: ((20, 14), (19, 13.5), (18, 13), (17, 12.5), (16, 12), (15, 11.5), (14, 11), (13, 10.5), (12.5, 10.5))}
_TAB_NUM = {3: 60, 4: 54, 5: 46, 6: 40}
ARCH_MAX = 1.15                     # how high a tablet's arch rises at most (narrow tablets get a full half circle)
LEDGE = 0.12                        # the ledge the tablets stand on
_ROMAN = ("I", "II", "III", "IV", "V", "VI")


def _tablets_plan(ps: list[dict], top: float = TOP):
    """Tablet width, type sizes and the height the words need. `tight` says the principles are longer than the
    tablets hold even at their smallest type (the kind's own layout still draws them, as small as they go)."""
    n = len(ps)
    if not 1 <= n <= 6:
        return None
    k = max(3, n)
    gap = {3: 0.3, 4: 0.26, 5: 0.22, 6: 0.2}[k]
    pad = {3: 0.4, 4: 0.34, 5: 0.28, 6: 0.24}[k]
    tw = (CW - gap * (n - 1)) / n
    iw = tw - 2 * pad
    room = FLOOR - top - LEDGE
    npt = _TAB_NUM[k]
    nh = _fl(npt, 0.9) + 0.04
    arch = min(tw / 2, ARCH_MAX)
    crown = max(arch, 0.7 * pad + nh + 0.08)        # the arch, which holds the numeral, down to its springline
    s_max, b_max = (4, 5) if n <= 4 else (5, 7)
    any_text = any(p_["text"] for p_ in ps)
    plan = None
    for spt, bpt in _TAB_TIERS[k]:
        sh = max(_h(p_["title"], "headline", spt, iw, 1.05) for p_ in ps)
        bh = max((_h(p_["text"], "body", bpt, iw, 1.2) for p_ in ps if p_["text"]), default=0.0)
        need = crown + 0.26 + sh + (0.16 + bh if any_text else 0.0) + pad
        ok = (max(_n(p_["title"], "headline", spt, iw, 1.05) for p_ in ps) <= s_max
              and all(_n(p_["text"], "body", bpt, iw, 1.2) <= b_max for p_ in ps) and need <= room)
        plan = {"n": n, "gap": gap, "pad": pad, "tw": tw, "iw": iw, "npt": npt, "nh": nh, "arch": arch, "crown": crown,
                "spt": spt, "bpt": bpt, "sh": sh, "bh": bh, "need": need, "any_text": any_text, "s_max": s_max,
                "b_max": b_max, "tight": not ok}
        if ok:
            break
    return plan


def _tablets_fit(spec: dict) -> bool:
    ps = _principles(spec)
    p = _tablets_plan(ps) if 3 <= len(ps) <= 6 else None
    return p is not None and not p["tight"]


@kind("principles", group="narrative",
      purpose="What we hold to: design principles, rules of engagement, what a team believes, each stated as a line "
              "worth remembering.",
      use_when="3-6 principles, each a short statement and, when it needs one, a line of text on what it means in "
               "practice. `variant: manifesto` sets them as a typographic page.",
      required=["headline", "principles"], optional=["kicker", "source"],
      limits={"principles": [3, 6], "title_words": 10, "text_words": 20},
      motion="The ledge is drawn, then the tablets rise onto it one after another, each numeral landing before its "
             "statement.",
      original="tablets", fits=_tablets_fit, signature={"principles"}, aliases=("tenets", "beliefs"))
def principles(spec: dict, ctx: Ctx):
    """One arch-topped tablet per principle, the tablets standing side by side on one lit ledge: a Roman numeral in
    each arch, a hairline at its springline, the statement in headline type centred under it and its line of text
    beneath. Suits a few beliefs or rules, each important enough to stand on its own. (Its own form, never a card
    with a numeral and a rule: that is pillars' banner - the 2.0 review.)"""
    ps = clamp_items(_principles(spec), 3, 6, ctx, "principles.principles")
    rec = ctx.deck.add("principles", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _tablets_plan(ps)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these principles are longer than the tablets hold (statements of 10 "
                            "words, text of 20); they are set as small as they go - shorten them or split the slide")
    n, gap, pad, tw, iw = p["n"], p["gap"], p["pad"], p["tw"], p["iw"]
    arch, crown = p["arch"], p["crown"]
    room = FLOOR - TOP - LEDGE
    th_ = min(room, max(p["need"], 3.3 if p["any_text"] else 3.0))
    y0 = TOP + (room - th_) * LIFT
    lit = _lit(c)
    slack = 1 if p["tight"] else 0
    # the ledge the tablets stand on: a shaded shelf across the row, lit along its top edge
    ly = y0 + th_
    ledge = c.shape("rect", L - 0.08, ly, CW + 0.16, LEDGE, name="Ledge", role="decor", overlap_ok=True, line_raw=NOLINE,
                    fill_raw=fx.linear([(c.s["panel_line"], 0, 95), (c.s["panel"], 100, 70 if c.dark else 90)], 90),
                    effects_raw=fx.effects(fx.shadow("sm", "000000" if c.dark else "002C28")))
    ledge.fill = c.s["panel_line"]
    glow = fx.effects(fx.glow(lit, 4 * living.strength(c), 40)) if c.dark else ""
    edge = c.shape("rect", L - 0.08, ly - 0.012, CW + 0.16, 0.024, name="Ledge Light", role="decor", overlap_ok=True,
                   line_raw=NOLINE, effects_raw=glow,
                   fill_raw=fx.linear([(lit, 0, 0), (lit, 12, 85), (lit, 88, 85), (lit, 100, 0)], 0))
    made = []
    for i, pr in enumerate(ps):
        x = L + i * (tw + gap)
        tab = c.panel(x, y0, tw, th_, name=f"Tablet {i + 1}", prst="round2SameRect",
                      adj={"adj1": int(min(50000, arch / min(tw, th_) * 100000)), "adj2": 0})
        on = {"container": tab.id}
        # the numeral sits in the arch, a little below its middle (the arch narrows toward its top)
        ny = y0 + max(0.7 * pad, (crown - p["nh"]) / 2 + 0.06)
        num = c.text(x + pad, ny, iw, p["nh"], _ROMAN[i], name=f"Tablet {i + 1} Numeral", size=p["npt"],
                     font_role="headline", align="ctr", line_spacing=0.9, color=c.accent_text, fit=False, autofit=False,
                     balance=False, **on)
        spring = y0 + crown + 0.06
        rule = _hairline(c, x + pad, spring, iw, name=f"Tablet {i + 1} Rule", alpha=70)
        rule.container = tab.id
        ty = spring + 0.2
        stmt = c.text(x + pad, ty, iw, p["sh"] + 0.05, pr["title"], name=f"Tablet {i + 1} Statement", size=p["spt"],
                      min_size=min(p["spt"], 12), font_role="headline", align="ctr", line_spacing=1.05,
                      max_lines=p["s_max"] + slack, balance=True, **on)
        text = c.text(x + pad, ty + p["sh"] + 0.16, iw, p["bh"] + 0.05, pr["text"], name=f"Tablet {i + 1} Text",
                      size=p["bpt"], min_size=10.5, color=c.s["text_secondary"], align="ctr", line_spacing=1.2,
                      max_lines=p["b_max"] + slack, balance=True, **on) if pr["text"] else None
        made.append((tab, num, rule, stmt, text))
    m.add(ledge, "wipe", "after", direction="left", dur=520, level="subtle")
    m.add(edge, "wipe", "with", direction="left", delay=120, dur=520)
    for i, (tab, num, rule, stmt, text) in enumerate(made):
        d = 200 + i * 160
        m.add(tab, "float_up", "with", delay=d, dur=560, offset=0.03, level="subtle")
        m.add(num, "zoom_fade", "with", delay=d + 200, dur=480, scale_from=0.7, level="subtle")
        m.add(rule, "fade", "with", delay=d + 380, dur=400)
        m.add(stmt, "fade", "with", delay=d + 320, dur=420, level="subtle")
        m.add(text, "fade", "with", delay=d + 420, dur=420)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ principles: manifesto
_MAN_TIERS = ((32, 17), (30, 16.5), (28, 16), (26, 15.5), (24, 15), (22, 14.5), (21, 14), (20, 13.5), (19, 13), (18, 12.5),
              (17, 12))
_MAN_START = {3: 0, 4: 1, 5: 3, 6: 4}
_MAN_NUM = {3: 64, 4: 56, 5: 50, 6: 44}
_MAN_LOW = {3: 1.2, 4: 0.98, 5: 0.82, 6: 0.7}
_MAN_PAD = {3: 0.24, 4: 0.2, 5: 0.16, 6: 0.13}


def _manifesto_plan(spec: dict):
    """Columns, type sizes and row heights, or None: the manifesto takes 3-6 principles that all carry a line of text
    or none do (a text column with gaps in it reads as missing words)."""
    ps = _principles(spec)
    n = len(ps)
    if not 3 <= n <= 6 or n != len(spec.get("principles") or []):
        return None
    any_t, all_t = _some(ps, "text")
    if any_t and not all_t:
        return None
    room = FLOOR - TOP
    vpad = _MAN_PAD[n]
    nw = _w1("06", "headline", _MAN_NUM[n]) + 0.5
    if all_t:
        sw = (CW - nw) * 0.54
        tx = L + nw + sw + 0.42
        bw = R - tx
    else:
        sw, tx, bw = CW - nw, 0.0, 0.0
    for spt, bpt in _MAN_TIERS[_MAN_START[n]:]:
        if any(_n(p_["title"], "headline", spt, sw, 1.0) > 2 for p_ in ps):
            continue
        if all_t and any(_n(p_["text"], "body", bpt, bw, 1.2) > 3 for p_ in ps):
            continue
        lift_t = max(0.0, _cap_top("headline", spt, 1.0) - _cap_top("body", bpt, 1.2))
        hs = [max(_h(p_["title"], "headline", spt, sw, 1.0),
                  (lift_t + _h(p_["text"], "body", bpt, bw, 1.2)) if all_t else 0.0) + 2 * vpad for p_ in ps]
        if sum(hs) > room:
            continue
        tall = [max(h_, _MAN_LOW[n]) for h_ in hs]
        if sum(tall) <= room:
            hs = tall
        # the numerals: as large as the shallowest row lets them stand, their capitals level with the statement's
        npt = _MAN_NUM[n]
        while npt > 28 and vpad + _cap_top("headline", spt, 1.0) - _cap_top("headline", npt, 0.9) + 0.8 * _fl(npt, 0.9) \
                > min(hs) - vpad * 0.4:
            npt -= 2
        return {"ps": ps, "n": n, "npt": npt, "nw": nw, "sw": sw, "tx": tx, "bw": bw, "spt": spt, "bpt": bpt, "hs": hs,
                "text": all_t, "vpad": vpad}
    return None


def _cap_top(role: str, pt: float, ls: float) -> float:
    """How far below its box's top a line's capitals start (the baseline sits at about four fifths of the first line)."""
    return 0.8 * _fl(pt, ls) - textfit.cap_height_pt(role, pt) / 72


@form("principles", "manifesto", original="tablets", fits=lambda s: _manifesto_plan(s) is not None)
def principles_manifesto(spec: dict, ctx: Ctx):
    """A typographic page: large numerals in a left column, each principle set in headline type with its line of text
    beside it, hairlines between. Suits principles read as one declaration, top to bottom."""
    p = _manifesto_plan(spec)
    if p is None:
        return hand_back("principles", spec, ctx, "principles 'manifesto' holds 3-6 principles of two lines that all "
                         "carry a line of text or none do; drawn as tablets")
    rec = ctx.deck.add("principles", "Title Only")
    rec.meta["variant"] = "manifesto"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    ps, n, npt, nw, sw, tx, bw, spt, bpt, hs = (p[k] for k in ("ps", "n", "npt", "nw", "sw", "tx", "bw", "spt", "bpt", "hs"))
    VPAD = p["vpad"]
    room = FLOOR - TOP
    total = sum(hs)
    y = TOP + (room - total) * LIFT
    lift_n = _cap_top("headline", spt, 1.0) - _cap_top("headline", npt, 0.9)
    lift_t = _cap_top("headline", spt, 1.0) - _cap_top("body", bpt, 1.2)
    made = []
    for i, pr in enumerate(ps):
        rule = _hairline(c, L, y, CW, name=f"Principle {i + 1} Rule") if i else None
        num = c.text(L, y + VPAD + lift_n, nw - 0.3, _fl(npt, 0.9) + 0.04, f"{i + 1:02d}", name=f"Principle {i + 1} Numeral",
                     size=npt, font_role="headline", line_spacing=0.9, number=True, fit=False, autofit=False, balance=False)
        stmt = c.text(L + nw, y + VPAD, sw, hs[i] - 2 * VPAD + 0.04, pr["title"], name=f"Principle {i + 1} Statement",
                      size=spt, min_size=spt, font_role="headline", line_spacing=1.0, max_lines=2, balance=False)
        text = c.text(tx, y + VPAD + max(0.0, lift_t), bw, hs[i] - 2 * VPAD + 0.04, pr["text"], name=f"Principle {i + 1} Text",
                      size=bpt, min_size=bpt, color=c.s["text_secondary"], line_spacing=1.2, max_lines=3,
                      balance=True) if p["text"] else None
        made.append((rule, num, stmt, text))
        y += hs[i]
    for i, (rule, num, stmt, text) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        d = 0 if trig != "with" else i * 240
        m.add(rule, "wipe", trig if i == 0 else "with", direction="left", delay=d, dur=500)
        m.add(num, "zoom_fade", trig if rule is None else "with", delay=d, dur=480, scale_from=0.7, level="subtle")
        m.add(stmt, "fade", "with", delay=d + 140, dur=440, level="subtle")
        m.add(text, "fade", "with", delay=d + 260, dur=420)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== impact_chain
def _chain(spec: dict) -> list[dict]:
    return _items(spec, "chain", ("text",))


_RING_TIERS = ((20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13.5, 11.5), (13, 11),
               (12.5, 10.5), (12, 10.5))
_RING_START = {1: 0, 2: 0, 3: 0, 4: 1, 5: 3, 6: 4}
RING_GAP = 0.3                      # the least room between neighbouring Rings, for the link, as a share of a Ring
BAND = 0.11                         # a Ring's band, as a share of its diameter
D_MAX = 2.5                         # a Ring's diameter at most


def _rings_plan(ch: list[dict], top: float):
    """Ring size, label width and type sizes. `tight` says the labels are longer than the chain holds even at its
    smallest type (the kind's own layout still draws them, as small as they go)."""
    n = len(ch)
    if not 1 <= n <= 6:
        return None
    room = FLOOR - top
    any_text = any(x["text"] for x in ch)
    b_max = 3 if n <= 4 else 4
    # centre to centre: each consequence's words have their step's width, and the chain never spans more than the
    # slide (the outer labels reach past the outer Rings)
    pitch = min(4.2, (CW + 0.2) / n) if n > 1 else CW
    lw = min(3.3, pitch - 0.2)
    plan = None
    for tpt, bpt in _RING_TIERS[_RING_START[n]:]:
        th = max(_h(x["title"], "body_semibold", tpt, lw, 1.1) for x in ch)
        bh = max((_h(x["text"], "body", bpt, lw, 1.2) for x in ch if x["text"]), default=0.0)
        cap = th + (0.08 + bh if any_text else 0.0)
        d = min(D_MAX, pitch / (1 + RING_GAP), room - 0.3 - cap - 0.1)
        ok = (d >= (1.5 if n <= 4 else 1.25) and max(_n(x["title"], "body_semibold", tpt, lw, 1.1) for x in ch) <= 2
              and all(_n(x["text"], "body", bpt, lw, 1.2) <= b_max for x in ch))
        plan = {"n": n, "d": max(d, 1.0), "lw": lw, "pitch": pitch, "tpt": tpt, "bpt": bpt, "th": th, "bh": bh,
                "cap": cap, "any_text": any_text, "b_max": b_max, "tight": not ok}
        if ok:
            break
    return plan


def _rings_fit(spec: dict) -> bool:
    ch = _chain(spec)
    p = _rings_plan(ch, _top_est(spec)) if 3 <= len(ch) <= 6 else None
    return p is not None and not p["tight"]


def _quiet_ring(c, lit: str) -> str:
    """The green of the Rings before the lit one: the look's own Ring green where it stands apart from the lit green
    and from the slide, else the soft green. Never a grey: grey Rings in a row read as chrome (the 2.0 review)."""
    from ...core import contrast
    for col in (c.s["ring"], c.s["accent_soft"]):
        if col.upper() != lit.upper() and contrast(col, c.bg_hex) >= 1.6:
            return col
    return c.s["accent_soft"]


@kind("impact_chain", group="diagram",
      purpose="One thing leads to the next: a late circuit, a late store, lost trading days. Each consequence in order, "
              "ending in what it costs the business.",
      use_when="A knock-on effect told as a chain of 3-6 consequences, each a short title and, if needed, a line of "
               "text; the last is the business outcome. `variant: dominoes` sets them as plates falling into each other.",
      required=["headline", "chain"], optional=["kicker", "source"],
      limits={"chain": [3, 6], "title_words": 5, "text_words": 12},
      motion="The Rings come on one after another, each drawn from the last by its link (a click each in click "
             "mode); light then runs the chain, over each Ring and along each link, into the last Ring, which glows "
             "and breathes.",
      original="rings", fits=_rings_fit, signature={"chain"}, aliases=("knock_on", "domino_effect"))
def impact_chain(spec: dict, ctx: Ctx):
    """Rings left to right, set apart, each joined to the next by a lit link that points the way the effect runs; one
    consequence named under each, the last Ring lit, and light running the chain into it. Suits a knock-on effect
    whose last link is what it costs the business. (The Rings never touch: four equal Rings interlocked in a row
    read as a car maker's badge - the 2.0 review.)"""
    ch = clamp_items(_chain(spec), 3, 6, ctx, "impact_chain.chain")
    rec = ctx.deck.add("impact_chain", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    top = _top(head, kicker, top)
    p = _rings_plan(ch, top)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these consequences are longer than the chain holds (titles of 5 words, "
                            "text of 12); they are set as small as they go - shorten them or split the chain")
    n, d, lw, pitch = p["n"], p["d"], p["lw"], p["pitch"]
    band = BAND * d
    rc = d / 2 - band / 2
    width = d + (n - 1) * pitch
    room = FLOOR - top
    total = d + 0.3 + p["cap"]
    y0 = top + 0.05 + max(0.0, room - total - 0.05) * LIFT
    cy = y0 + d / 2
    x0 = L + (CW - width) / 2                     # one object: the chain stands centred
    cxs = [x0 + d / 2 + i * pitch for i in range(n)]
    lit = _lit(c)
    quiet = _quiet_ring(c, lit)                                    # the Rings before the last: the look's quieter green
    quiet_ink = c.s["text_muted"]                                  # their numerals, readable on the slide
    rings = []
    for i in range(n):
        hot = i == n - 1
        col = lit if hot else quiet
        eff = (fx.effects(fx.glow(lit, 8 * living.strength(c), 38)) if c.dark else fx.effects(fx.shadow("md", "002C28"))) \
            if hot else ""
        ring = c.shape("donut", cxs[i] - d / 2, cy - d / 2, d, d, name=f"Link {i + 1}", role="diagram",
                       adj={"adj": int(BAND * 100000)}, fill_raw=fx.ring_fill(col), line_raw=NOLINE, effects_raw=eff,
                       overlap_ok=True, descr=plain(ch[i]["title"]))      # its numeral sits in the hole
        ring.fill = col
        rings.append(ring)
    # cause -> effect: a lit link from each Ring to the next, its head at the effect
    gap = pitch - d
    inset = min(0.1, gap * 0.12)
    arrows = [living.link(c, living.Path.line((cxs[i] + d / 2 + inset, cy), (cxs[i + 1] - d / 2 - inset, cy)),
                          name=f"Link {i + 1} Arrow", color=lit, width=1.5, tail="triangle", reach=6)
              for i in range(n - 1)]
    # numerals in the links, the consequences under them
    nsz = max(26, min(48, round(d * 15)))
    made = []
    for i, x in enumerate(ch):
        hot = i == n - 1
        num = _numeral(c, cxs[i] - d * 0.3, cy - d * 0.22, d * 0.6, d * 0.44, i + 1, name=f"Link {i + 1} Numeral", size=nsz,
                       color=c.accent_text if hot else quiet_ink)
        ly = cy + d / 2 + 0.3
        title = c.text(cxs[i] - lw / 2, ly, lw, p["th"] + 0.05, x["title"], name=f"Link {i + 1} Title", size=p["tpt"],
                       min_size=min(p["tpt"], 12), font_role="body_semibold", align="ctr", line_spacing=1.1,
                       color=c.accent_text if hot else None, max_lines=2 + (1 if p["tight"] else 0), balance=False)
        text = c.text(cxs[i] - lw / 2, ly + p["th"] + 0.08, lw, p["bh"] + 0.05, x["text"], name=f"Link {i + 1} Text",
                      size=p["bpt"], min_size=10.5, align="ctr", color=c.s["text_secondary"], line_spacing=1.2,
                      max_lines=p["b_max"] + (1 if p["tight"] else 0), balance=False) if x["text"] else None
        made.append((num, title, text))
    # the light's way along the chain: over the top of each Ring, along its link to the next, round the last
    path = living.arc(cxs[0], cy, rc, 180, 360)
    for i in range(1, n):
        path.then(living.Path.line((cxs[i - 1] + rc, cy), (cxs[i] - rc, cy)))
        path.then(living.arc(cxs[i], cy, rc, 180, 540 if i == n - 1 else 360))
    # ---- motion: the Rings come on one by one, each drawn from the last by its link; then the light starts to run
    for i in range(n):
        if i:
            m.add(arrows[i - 1], "wipe", m.step, direction="left", dur=360, level="subtle")
        m.add(rings[i], "zoom_fade", "after" if i == 0 else "with", delay=0 if i == 0 else 220, dur=460, scale_from=0.55,
              level="subtle")
        num, title, text = made[i]
        m.add(num, "fade", "with", delay=160, dur=360)
        m.add(title, "fade", "with", delay=200, dur=380, level="subtle")
        m.add(text, "fade", "with", delay=280, dur=380)
    living.halo(c, m, rings[-1], color=lit, pad=0.07, delay=400, period=3600)
    boxes = [(e.x, e.y, e.x + e.w, e.y + e.h) for trio in made for e in trio if e is not None]
    heads = [(a.x + a.w - 0.25, cy - 0.2, a.x + a.w + 0.1, cy + 0.2) for a in arrows]     # never resting on an arrowhead
    # nor on the band of a Ring it has passed, where a point of light reads as a reading on a gauge: one light runs
    # the chain and rests where it has run to, just inside the last, lit Ring
    bands = [(r.x, r.y, r.x + r.w, r.y + r.h) for r in rings[:-1]]
    living.packets(c, m, path, name="Chain Light", count=1, tail=2, size=0.14, speed=2.6, delay=500,
                   avoid=boxes + heads + bands)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ impact_chain: dominoes
_DOM_TIERS = ((19, 14.5, 26), (18, 14, 24), (17, 13.5, 22), (16, 13, 21), (15, 12.5, 20), (14, 12, 19), (13.5, 11.5, 18),
              (13, 11, 17), (12.5, 10.5, 16), (12, 10.5, 15))      # title, text, the outcome's title
_DOM_START = {3: 0, 4: 1, 5: 3, 6: 4}
_DOM_TILT = {3: 10.0, 4: 10.0, 5: 9.0, 6: 8.0}
PUSH = 0.75                          # room at the left for the first push
PH_MAX = 3.5                         # a plate's height at most


def _tilts(n: int) -> list[float]:
    t = _DOM_TILT.get(n, 8.0)
    return [t * (n - 1 - i) / (n - 1) for i in range(n)] if n > 1 else [0.0]


def _pivots(n: int, pw: float, ph: float, tilts: list[float]) -> list[float]:
    """Each plate stands on its bottom-right corner; these are the distances from the first pivot to each, set so
    that each plate's top corner rests on the face of the next."""
    out, x = [0.0], 0.0
    for i in range(n - 1):
        a, b = math.radians(tilts[i]), math.radians(tilts[i + 1])
        x += ph * math.sin(a) + pw * math.cos(b) - (ph * math.cos(a) - pw * math.sin(b)) * math.tan(b)
        out.append(x)
    return out


def _rot(px: float, py: float, a: float) -> tuple[float, float]:
    """A point relative to a plate's centre, turned with the plate (clockwise by a degrees, y down)."""
    t = math.radians(a)
    return px * math.cos(t) - py * math.sin(t), px * math.sin(t) + py * math.cos(t)


def _dominoes_plan(spec: dict, top: float | None = None):
    """Plate size, positions and type sizes, or None: the dominoes take 3-6 consequences that all carry a line of text
    or none do, in words that fit level inside the leaning plates."""
    ch = _chain(spec)
    n = len(ch)
    if not 3 <= n <= 6 or n != len(spec.get("chain") or []):
        return None
    any_t, all_t = _some(ch, "text")
    if any_t and not all_t:
        return None
    top = _top_est(spec) if top is None else top
    room = FLOOR - top
    tilts = _tilts(n)
    a = [math.radians(t) for t in tilts]
    A = math.cos(a[0]) + sum(math.cos(a[i + 1]) + math.sin(a[i + 1]) * math.tan(a[i + 1]) for i in range(n - 1))
    B = sum(math.sin(a[i]) - math.cos(a[i]) * math.tan(a[i + 1]) for i in range(n - 1))
    H = room - 0.12
    ph = min(H, PH_MAX)
    for _ in range(6):
        pw = min((CW - PUSH - ph * B) / A, ph * 0.72)
        ph = min(PH_MAX, (H - pw * math.sin(a[0])) / math.cos(a[0]))
    pw = min((CW - PUSH - ph * B) / A, ph * 0.72)
    pad = 0.24 if n <= 4 else 0.18
    npt = max(32, min(64, round(pw * 24)))
    nh = _fl(npt, 0.9) + 0.04
    smax = math.sin(a[0])
    cmax = math.cos(a[0])
    for tpt, bpt, opt in _DOM_TIERS[_DOM_START[n]:]:
        # the words' block, level inside the most tilted plate: its width shrinks by the tilt and the block's height
        ow = pw - 2 * pad
        oth = max(_h(ch[-1]["title"], "headline", opt, ow, 1.05), 0.0)
        obh = _h(ch[-1]["text"], "body", bpt, ow, 1.2) if all_t else 0.0
        hs = []
        bw = pw - 2 * pad
        for _ in range(3):
            th = max(_h(x["title"], "body_semibold", tpt, bw, 1.1) for x in ch[:-1])
            bh = max((_h(x["text"], "body", bpt, bw, 1.2) for x in ch[:-1]), default=0.0) if all_t else 0.0
            blk = th + (0.1 + bh if all_t else 0.0)
            bw = (pw - 2 * pad - blk * smax) / cmax - 0.04
        hs = [th, bh, blk]
        if bw < 0.9:
            continue
        if any(_n(x["title"], "body_semibold", tpt, bw, 1.1) > 3 for x in ch[:-1]):
            continue
        if all_t and any(_n(x["text"], "body", bpt, bw, 1.2) > 5 for x in ch[:-1]):
            continue
        if _n(ch[-1]["title"], "headline", opt, ow, 1.05) > 3 or (all_t and _n(ch[-1]["text"], "body", bpt, ow, 1.2) > 5):
            continue
        need_plate = pad + nh + 0.3 + hs[2] + pad
        need_out = pad + nh + 0.3 + oth + (0.12 + obh if all_t else 0.0) + pad
        if max(need_plate / cmax, need_out) > ph:
            continue
        if n >= 5:
            # five or six narrow plates stand only as tall as their words need, so a number stays near its words (the
            # 2.0 review: at full height, an inch of empty plate parted them); shorter plates only narrow the row
            ph = min(ph, max(need_plate / cmax, need_out) + 0.2)
        return {"ch": ch, "n": n, "tilts": tilts, "pw": pw, "ph": ph, "pad": pad, "npt": npt, "nh": nh, "tpt": tpt,
                "bpt": bpt, "opt": opt, "bw": bw, "th": hs[0], "bh": hs[1], "blk": hs[2], "oth": oth, "obh": obh,
                "text": all_t}
    return None


def _plate_material(c, w: float, h: float):
    """(fill, line, effects, the colour words read against) for a plate in the look's material, drawn as one shape so
    it can lean (a frosted or moulded panel is a group and cannot turn)."""
    look = c.look
    mat = look.panel if look else "satin"
    if mat == "drafted" and c.dark:
        mat = "glass"
    if mat == "relief":
        mat = "glass" if c.dark else "lift"
    if mat == "glass" and c.dark:
        f, l_, e = fx.glass()
        return f, l_, e, mix(c.bg_hex, "FFFFFF", 0.06)
    if mat == "outline" and c.dark:
        f = fx.linear([(c.s["panel"], 0, 80), (c.s["panel"], 100, 62)], 90)
        l_ = f'<a:ln w="{int(0.9 * 12700)}"><a:solidFill>{fx.tint(c.s["brand"], alpha=70)}</a:solidFill></a:ln>'
        return f, l_, fx.effects(fx.glow(c.s["accent"], 5, 14)), mix(c.bg_hex, c.s["panel"], 0.72)
    if mat == "metal" and c.dark:
        f, l_, e = fx.metal()
        return f, l_, e, mix(c.bg_hex, "646464", 0.45)
    if mat == "drafted":
        f, l_, e = fx.drafted(c.s["brand"])
        return f, l_, e, "FFFFFF"
    if mat in ("glass", "outline", "metal", "lift"):
        base = "FFFFFF" if not c.dark else c.s["panel"]
        f, l_, e = fx.lift(base)
        return f, l_, e, base
    return fx.shade_fill(c.s["panel"]), fx.rim_line(c.dark), fx.depth(w, h, c.dark), c.s["panel"]


@form("impact_chain", "dominoes", original="rings", bold=True, fits=lambda s: _dominoes_plan(s) is not None)
def impact_chain_dominoes(spec: dict, ctx: Ctx):
    """Plates standing in a row, each leaning on the next, pushed over from the left: every consequence on its own
    plate in level words, and the business outcome on the last, upright and lit. Suits a chain of cause and effect
    the room should feel gathering weight."""
    p = _dominoes_plan(spec)
    if p is None:
        return hand_back("impact_chain", spec, ctx, "impact_chain 'dominoes' holds 3-6 consequences that all carry a line "
                         "of text or none do, short enough for the plates; drawn as rings")
    rec = ctx.deck.add("impact_chain", "Title Only")
    rec.meta["variant"] = "dominoes"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    top = _top(head, kicker, top)
    p = _dominoes_plan(spec, top) or p
    ch, n, tilts, pw, ph, pad = p["ch"], p["n"], p["tilts"], p["pw"], p["ph"], p["pad"]
    piv = _pivots(n, pw, ph, tilts)
    left = pw * math.cos(math.radians(tilts[0]))           # the first plate reaches this far left of its pivot
    width = PUSH + left + piv[-1]
    x0 = L + max(0.0, (CW - width) / 2) + PUSH + left      # the first pivot
    room = FLOOR - top
    ext = ph * math.cos(math.radians(tilts[0])) + pw * math.sin(math.radians(tilts[0]))   # the first plate's height
    floor_y = top + 0.05 + ext + max(0.0, room - ext - 0.12) * LIFT
    lit = _lit(c)
    f_, l_, e_, res = _plate_material(c, pw, ph)
    plates, words = [], []
    for i, x in enumerate(ch):
        last = i == n - 1
        a = tilts[i]
        px = x0 + piv[i]
        ox, oy = _rot(pw / 2, ph / 2, a)
        cx, cy = px - ox, floor_y - oy
        if last:
            plate = feature_panel(c, cx - pw / 2, cy - ph / 2, pw, ph, name="Outcome Plate")
        else:
            plate = c.shape("roundRect", cx - pw / 2, cy - ph / 2, pw, ph, name=f"Plate {i + 1}", role="panel", rot=a,
                            adj={"adj": int(min(50000, c.radius() / pw * 100000))}, fill_raw=f_, line_raw=l_,
                            effects_raw=e_, overlap_ok=True)
            plate.fill = res
        plate.meta["rot"] = a
        on = {"container": plate.id}
        ink = WHITE if last else None
        els = []

        def at(ly: float, bh: float, w: float):
            dx, dy = _rot(0.0, ly, a)
            return cx + dx - w / 2, cy + dy - bh / 2

        w = (pw - 2 * pad) if last else p["bw"]
        nx, ny = at(-ph / 2 + pad + p["nh"] / 2, p["nh"], w)
        els.append(c.text(nx, ny, w, p["nh"], f"{i + 1:02d}", name=f"Plate {i + 1} Numeral", size=p["npt"],
                          font_role="headline", line_spacing=0.9, color=ink, number=not last, fit=False, autofit=False,
                          balance=False, **on))
        if last:
            bh = p["obh"] if p["text"] else 0.0
            ty = ph / 2 - pad - (bh + 0.12 if p["text"] else 0.0) - p["oth"]
            tx_, ty_ = at(ty + p["oth"] / 2, p["oth"], w)
            els.append(c.text(tx_, ty_, w, p["oth"] + 0.05, x["title"], name="Outcome Title", size=p["opt"],
                              min_size=p["opt"], font_role="headline", color=WHITE, line_spacing=1.05, max_lines=3,
                              balance=False, **on))
            if p["text"]:
                bx, by = at(ph / 2 - pad - bh / 2, bh, w)
                els.append(c.text(bx, by, w, bh + 0.05, x["text"], name="Outcome Text", size=p["bpt"], min_size=p["bpt"],
                                  color=WHITE, line_spacing=1.2, max_lines=5, balance=False, **on))
        else:
            bh = p["bh"] if p["text"] else 0.0
            blk = p["th"] + (0.1 + bh if p["text"] else 0.0)
            bx, by = at(ph / 2 - pad - blk / 2, blk, w)            # the block's corner, level, centred where it sits
            els.append(c.text(bx, by, w, p["th"] + 0.05, x["title"], name=f"Plate {i + 1} Title", size=p["tpt"],
                              min_size=p["tpt"], font_role="body_semibold", line_spacing=1.1, max_lines=3, balance=False,
                              **on))
            if p["text"]:
                by += p["th"] + 0.1
                els.append(c.text(bx, by, w, bh + 0.05, x["text"], name=f"Plate {i + 1} Text", size=p["bpt"],
                                  min_size=p["bpt"], color=c.s["text_secondary"], line_spacing=1.2, max_lines=5,
                                  balance=False, **on))
        plates.append(plate)
        words.append(els)
    # the ground the plates stand on, from the first plate's foot to the last plate's
    gx0 = x0 - left
    ground = _hairline(c, gx0 - 0.15, floor_y + 0.04, piv[-1] + left + 0.3, name="Ground", alpha=70)
    # the first push: a lit arrow against the upper face of the first plate
    a0 = tilts[0]
    fx_, fy_ = _rot(-pw / 2, -ph * 0.22, a0)
    c0x, c0y = x0 - _rot(pw / 2, ph / 2, a0)[0], floor_y - _rot(pw / 2, ph / 2, a0)[1]
    tx, ty = c0x + fx_, c0y + fy_
    push = living.link(c, living.Path.line((max(L, tx - 0.75), ty), (tx - 0.08, ty)), name="First Push", color=lit, width=2.2,
                       tail="triangle")
    # ---- motion: the push, then the plates in quick succession, the outcome last on its own beat
    m.add(push, "wipe", "after", direction="left", dur=380, level="subtle")
    m.add(ground, "wipe", "with", direction="left", delay=100, dur=700)
    for i, (plate, els) in enumerate(zip(plates, words)):
        last = i == n - 1
        if last:
            m.add(plate, "zoom_fade", m.step, dur=620, scale_from=0.9, level="subtle")
            dl = 0
        else:
            dl = 160 + i * 170
            m.add(plate, "fade", "with", delay=dl, dur=360, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 120 + j * 60, dur=340, level="subtle" if j == 1 else "standard")
    living.halo(c, m, plates[-1], prst="roundRect", adj={"adj": int(min(50000, c.radius() / pw * 100000))}, color=lit,
                pad=0.06, delay=500, period=3600)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== use_cases
def _cases(spec: dict) -> list[dict]:
    return _items(spec, "cases", ("who", "text", "result"))


_UC_TIERS = ((28, 18), (26, 17.5), (24, 17), (22, 16), (21, 15.5), (20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13),
             (15, 12.5), (14, 12), (13.5, 11.5), (13, 11), (12.5, 10.5))
_UC_START = {1: 0, 2: 0, 3: 0, 4: 4, 5: 6, 6: 8}
CHIP = 0.3                          # the who chip's height


def _arrangements(n: int) -> list[tuple[int, int]]:
    return [(1, n)] if n <= 4 else [(1, 5), (2, 3)] if n == 5 else [(2, 3), (1, 6)]


def _uc_cards_plan(cs: list[dict], top: float):
    """Card grid, type sizes and the cards' height. `tight` says the cases are longer than the cards hold even at
    their smallest type (the kind's own layout still draws them, as small as they go)."""
    n = len(cs)
    if not 1 <= n <= 6:
        return None
    room = FLOOR - top
    any_who, any_text, any_res = (any(x[f] for x in cs) for f in ("who", "text", "result"))
    plan = None
    for rows, cols in _arrangements(n):
        gap = 0.26 if cols <= 3 else 0.2
        cw = (CW - gap * (cols - 1)) / cols
        pad = 0.3 if cols <= 3 else (0.24 if cols == 4 else 0.2)
        iw = cw - 2 * pad
        rowgap = 0.26
        cap = room if rows == 1 else (room - rowgap) / 2
        b_max = 4 if rows == 1 else 3
        tiers = list(_UC_TIERS[3 if rows == 2 else _UC_START[cols]:])
        one = [t for t in tiers if t[0] >= 20 and max(_n(x["title"], "headline", t[0], iw, 1.05) for x in cs) <= 1]
        for tpt, bpt in one[:1] + [t for t in tiers if t[0] < (one[0][0] if one else 99)]:
            if any_who and any(_w1(x["who"], "body_semibold", 11) + 0.3 > iw for x in cs):
                continue
            th = max(_h(x["title"], "headline", tpt, iw, 1.05) for x in cs)
            bh = max((_h(x["text"], "body", bpt, iw, 1.2) for x in cs if x["text"]), default=0.0)
            rh = max((_h(x["result"], "body_semibold", bpt, iw, 1.15) for x in cs if x["result"]), default=0.0)
            foot = rh + 0.28 if any_res else 0.0
            need = pad + (CHIP + 0.16 if any_who else 0.0) + th + (0.1 + bh if any_text else 0.0) + \
                (0.24 + foot if any_res else pad)
            ok = (max(_n(x["title"], "headline", tpt, iw, 1.05) for x in cs) <= 2
                  and all(_n(x["text"], "body", bpt, iw, 1.2) <= b_max for x in cs)
                  and all(_n(x["result"], "body_semibold", bpt, iw, 1.15) <= 2 for x in cs) and need <= cap)
            cand = {"n": n, "rows": rows, "cols": cols, "gap": gap, "cw": cw, "pad": pad, "iw": iw, "rowgap": rowgap,
                    "tpt": tpt, "bpt": bpt, "th": th, "bh": bh, "rh": rh, "foot": foot, "need": need, "cap": cap,
                    "who": any_who, "text": any_text, "res": any_res, "b_max": b_max, "tight": not ok}
            if ok:
                return cand
            if plan is None or need - cap < plan["need"] - plan["cap"]:
                plan = cand                     # nothing fits: the arrangement and size that overrun least
    return plan


def _uc_cards_fit(spec: dict) -> bool:
    cs = _cases(spec)
    p = _uc_cards_plan(cs, _top_est(spec)) if 3 <= len(cs) <= 6 else None
    return p is not None and not p["tight"]


def _chip(c, x: float, y: float, text: str, *, name: str, under: str | None, maxw: float, container=None):
    """Who a case is for: a small pill tinted with the brand, its words in the accent."""
    w = min(maxw, _w1(text, "body_semibold", 11) + 0.3)
    a0, a1 = (34, 20) if c.dark else (16, 9)
    pill = c.shape("roundRect", x, y, w, CHIP, name=name, role="decor", overlap_ok=True, container=container,
                   adj={"adj": 50000}, fill_raw=fx.linear([(c.s["brand"], 0, a0), (c.s["brand"], 100, a1)], 90),
                   line_raw=f'<a:ln w="6350"><a:solidFill>{fx.tint(c.s["brand"], alpha=55)}</a:solidFill></a:ln>')
    pill.fill = mix(under or c.bg_hex, c.s["brand"], (a0 + a1) / 200)
    word = c.text(x + 0.15, y, w - 0.3, CHIP, text, name=f"{name} Words", size=11, font_role="body_semibold",
                  color=c.accent_text, anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False,
                  container=pill.id)
    return pill, word


@kind("use_cases", group="narrative",
      purpose="What people do with it: each use case with who it is for, what happens and what it changed.",
      use_when="3-6 use cases, each a short title, a line on what happens and, when known, `who` it is for and the "
               "`result`. `variant: wheel` sets them round a Ring that names the platform (`center`).",
      required=["headline", "cases"], optional=["kicker", "center", "source"],
      limits={"cases": [3, 6], "title_words": 5, "who_words": 3, "text_words": 14, "result_words": 6},
      motion="The cards rise left to right; the results then light along their feet as one beat (their own click in "
             "click mode).",
      original="cards", fits=_uc_cards_fit, signature={"cases"}, aliases=("use_case", "ways_to_use"))
def use_cases(spec: dict, ctx: Ctx):
    """A card per use case: a chip naming who it is for, the case in headline type, what happens, and the result on a
    lit foot along the card's bottom edge. Suits a few concrete cases told side by side."""
    cs = clamp_items(_cases(spec), 3, 6, ctx, "use_cases.cases")
    for f in ("who", "result"):
        k = sum(1 for x in cs if x[f])
        if 0 < k < len(cs):
            ctx.warnings.append(f"slide {ctx.slide_no}: {k} of {len(cs)} use cases give a `{f}`; give every case one, or "
                                "none, so the cards read alike")
    rec = ctx.deck.add("use_cases", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    top = _top(head, kicker, top)
    p = _uc_cards_plan(cs, top)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these use cases are longer than the cards hold (titles of 5 words, "
                            "text of 14, results of 6); they are set as small as they go - shorten them or split the slide")
    rows, cols, gap, cw, pad, iw = p["rows"], p["cols"], p["gap"], p["cw"], p["pad"], p["iw"]
    ch = min(p["need"], p["cap"])                      # cards never leave the frame: an overrun shrinks the text
    bh_ = max(0.3, p["bh"] - max(0.0, p["need"] - p["cap"]))
    room = FLOOR - top
    total = rows * ch + (rows - 1) * p["rowgap"]
    y0 = top + max(0.0, room - total) * LIFT
    slack = 1 if p["tight"] else 0
    made = []
    for i, x in enumerate(cs):
        r, k = divmod(i, cols)
        in_row = cols if r < rows - 1 else len(cs) - cols * (rows - 1)
        xr = L + (CW - (in_row * cw + (in_row - 1) * gap)) / 2
        cx, cy = xr + k * (cw + gap), y0 + r * (ch + p["rowgap"])
        card = c.panel(cx, cy, cw, ch, name=f"Case {i + 1}")
        on = {"container": card.id}
        els = []
        y = cy + pad
        if p["who"]:
            if x["who"]:
                els += list(_chip(c, cx + pad, y, x["who"], name=f"Case {i + 1} Who", under=card.fill, maxw=iw, **on))
            y += CHIP + 0.16
        els.append(c.text(cx + pad, y, iw, p["th"] + 0.05, x["title"], name=f"Case {i + 1} Title", size=p["tpt"],
                          min_size=min(p["tpt"], 12), font_role="headline", line_spacing=1.05, max_lines=2 + slack,
                          balance=False, **on))
        y += p["th"] + 0.1
        if x["text"]:
            els.append(c.text(cx + pad, y, iw, bh_ + 0.05, x["text"], name=f"Case {i + 1} Text", size=p["bpt"],
                              min_size=10.5, color=c.s["text_secondary"], line_spacing=1.2, max_lines=p["b_max"] + slack,
                              balance=False, **on))
        foot = None
        if x["result"]:
            fy = cy + ch - p["foot"]
            r_ = min(50000, int(c.radius() / p["foot"] * 100000))
            band = c.shape("round2SameRect", cx, fy, cw, p["foot"], name=f"Case {i + 1} Result Band", role="panel",
                           fill=c.s["brand"], adj={"adj1": 0, "adj2": r_}, overlap_ok=True, container=card.id)
            words = c.text(cx + pad, fy, iw, p["foot"], x["result"], name=f"Case {i + 1} Result", size=p["bpt"],
                           min_size=10.5, font_role="body_semibold", color=c.ink(c.s["brand"]), anchor="ctr",
                           line_spacing=1.15, max_lines=2 + slack, balance=False, container=band.id)
            foot = (band, words)
        made.append((card, els, foot))
    for i, (card, els, foot) in enumerate(made):
        d = i * 130
        m.add(card, "float_up", "after" if i == 0 else "with", delay=d, dur=520, offset=0.02, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=d + 180 + j * 70, dur=380, level="subtle" if e.name.endswith("Title") else "standard")
    feet = [f for *_, f in made if f]
    for j, (band, words) in enumerate(feet):
        m.add(band, "wipe", m.step if j == 0 else "with", direction="left", delay=j * 120, dur=420, level="subtle")
        m.add(words, "fade", "with", delay=j * 120 + 220, dur=360, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ use_cases: wheel
_WH_TIERS = ((18, 14), (17, 13.5), (16, 13), (15, 12.5), (14.5, 12), (14, 11.5), (13.5, 11), (13, 10.5))
WH_GAP = 0.55                       # between the wheel and the labels on either side


def _wheel_angles(n: int) -> tuple[list[float], int]:
    """Each segment's middle angle (degrees clockwise from 3 o'clock), case by case clockwise from 12 o'clock: down
    the right side, then up the left (the 2.0 review: numbered column by column, the wheel read 1-4-5-6-3-2 round).
    Returns the angles and how many cases stand on the right."""
    s = 360.0 / n
    k = (n + 1) // 2
    over = (k * s - 180.0) / 2                     # how far the right side's segments reach past the vertical axis
    return [(270.0 - over + s * (j + 0.5)) % 360 for j in range(n)], k


def _wheel_plan(spec: dict, top: float | None = None):
    """Wheel size, label columns and type sizes, or None: the wheel takes 3-6 cases whose `who` and `result` are given
    for all or none, in labels that fit the columns beside it."""
    cs = _cases(spec)
    n = len(cs)
    if not 3 <= n <= 6 or n != len(spec.get("cases") or []):
        return None
    flags = {}
    for f in ("who", "text", "result"):
        a, b = _some(cs, f)
        if a and not b:
            return None
        flags[f] = b
    top = _top_est(spec) if top is None else top
    room = FLOOR - top
    ro = min(room / 2 - 0.08, 1.95)
    if ro < 1.45:
        return None
    lw = (CW - 2 * ro - 2 * WH_GAP) / 2
    _, k = _wheel_angles(n)                        # the first k cases stand on the right, the rest on the left
    for tpt, bpt in _WH_TIERS:
        hs = []
        ok = True
        for x in cs:
            if _n(x["title"], "body_semibold", tpt, lw, 1.1) > 2 or _n(x["text"], "body", bpt, lw, 1.2) > 3 or \
                    _n(x["result"], "body_semibold", bpt, lw, 1.15) > 2:
                ok = False
                break
            h_ = (0.26 if flags["who"] else 0.0) + _h(x["title"], "body_semibold", tpt, lw, 1.1)
            h_ += (0.06 + _h(x["text"], "body", bpt, lw, 1.2)) if flags["text"] else 0.0
            h_ += (0.08 + _h(x["result"], "body_semibold", bpt, lw, 1.15)) if flags["result"] else 0.0
            hs.append(h_)
        if not ok:
            continue
        cols = (hs[:k], hs[k:])
        if any(sum(col) + 0.28 * (len(col) - 1) > room for col in cols if col):
            continue
        return {"cs": cs, "n": n, "k": k, "ro": ro, "lw": lw, "tpt": tpt, "bpt": bpt, "hs": hs, **flags}
    return None


@form("use_cases", "wheel", original="cards", fits=lambda s: _wheel_plan(s) is not None)
def use_cases_wheel(spec: dict, ctx: Ctx):
    """The use cases as segments of one wheel round a central Ring that names the platform, numbered clockwise from
    12 o'clock, each labelled outside the wheel on its own side (down the right, then up the left): who, the case,
    what happens, the result. Suits cases that all run on one platform."""
    p = _wheel_plan(spec)
    if p is None:
        return hand_back("use_cases", spec, ctx, "use_cases 'wheel' holds 3-6 cases whose who and result are given for all "
                         "or none, in labels of a few lines; drawn as cards")
    rec = ctx.deck.add("use_cases", "Title Only")
    rec.meta["variant"] = "wheel"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    top = _top(head, kicker, top)
    p = _wheel_plan(spec, top) or p
    cs, n, k, ro, lw, tpt, bpt, hs = (p[x] for x in ("cs", "n", "k", "ro", "lw", "tpt", "bpt", "hs"))
    room = FLOOR - top
    cx, cy = L + CW / 2, top + room / 2
    band = 0.5
    ri = ro - band
    hub_d = 2 * (ri - 0.2)
    lit = _lit(c)
    angles, _ = _wheel_angles(n)
    s = 360.0 / n
    # the hub: the Ring itself, naming the platform
    hub = c.ring(cx, cy, hub_d, name="Platform Ring", thickness=0.1)[0]
    centre = str(spec.get("center") or "Cato SASE Platform")
    inner = hub_d * 0.8
    name_el = c.text(cx - inner * 0.42, cy - inner * 0.3, inner * 0.84, inner * 0.6, centre, name="Platform Name", size=22,
                     min_size=13, font_role="headline", align="ctr", anchor="ctr", line_spacing=1.0, max_lines=3,
                     balance=False, container=hub.id)
    segs, nums = [], []
    for i, a in enumerate(angles):
        seg = c.arc(cx, cy, 2 * ro, (a - s / 2 + 1.6) % 360, (a + s / 2 - 1.6) % 360, name=f"Case {i + 1} Segment",
                    color=c.s["brand"], thickness=band / (2 * ro))
        seg.fill = c.s["brand"]
        rm = ro - band / 2
        nx, ny = cx + rm * math.cos(math.radians(a)), cy + rm * math.sin(math.radians(a))
        nums.append(_numeral(c, nx - 0.25, ny - 0.2, 0.5, 0.4, i + 1, name=f"Case {i + 1} Numeral", size=20,
                             color=c.ink(c.s["brand"]), container=seg.id))
        segs.append(seg)
    # the labels beside their segments: the right column top to bottom, then the left bottom to top (clockwise)
    made = []
    for side, idx in (("r", list(range(k))), ("l", list(range(n - 1, k - 1, -1)))):
        if not idx:
            continue
        col_h = sum(hs[i] for i in idx)
        gapv = min(0.6, (room - col_h) / max(1, len(idx) - 1)) if len(idx) > 1 else 0.0
        y = top + (room - col_h - gapv * (len(idx) - 1)) / 2
        x = L if side == "l" else R - lw
        al = "r" if side == "l" else "l"
        for i in idx:
            x_ = cs[i]
            els = []
            yy = y
            if p["who"]:
                els.append(c.text(x, yy, lw, 0.22, plain(x_["who"]).upper(), name=f"Case {i + 1} Who", size=10.5,
                                  font_role="body_semibold", color=c.accent_text, spacing=1.2, align=al, max_lines=1,
                                  fit=False, autofit=False, balance=False))
                yy += 0.26
            th = _h(x_["title"], "body_semibold", tpt, lw, 1.1)
            title = c.text(x, yy, lw, th + 0.05, x_["title"], name=f"Case {i + 1} Title", size=tpt, min_size=tpt,
                           font_role="body_semibold", align=al, line_spacing=1.1, max_lines=2, balance=False)
            els.append(title)
            mid = yy + _fl(tpt, 1.1) / 2
            yy += th
            if p["text"]:
                bh = _h(x_["text"], "body", bpt, lw, 1.2)
                els.append(c.text(x, yy + 0.06, lw, bh + 0.05, x_["text"], name=f"Case {i + 1} Text", size=bpt, min_size=bpt,
                                  color=c.s["text_secondary"], align=al, line_spacing=1.2, max_lines=3, balance=True))
                yy += 0.06 + bh
            if p["result"]:
                rh = _h(x_["result"], "body_semibold", bpt, lw, 1.15)
                els.append(c.text(x, yy + 0.08, lw, rh + 0.05, x_["result"], name=f"Case {i + 1} Result", size=bpt,
                                  min_size=bpt, font_role="body_semibold", color=c.accent_text, align=al,
                                  line_spacing=1.15, max_lines=2, balance=False))
            # a leader from the label's edge to its segment
            a = math.radians(angles[i])
            sx, sy = cx + (ro + 0.06) * math.cos(a), cy + (ro + 0.06) * math.sin(a)
            ex = x + lw + 0.14 if side == "l" else x - 0.14
            leader = living.link(c, living.s_curve((ex, mid), (sx, sy), "h", 0.5), name=f"Case {i + 1} Leader",
                                 color=c.s["text_muted"], width=1.0, lit=False, alpha=70)
            dot = c.shape("ellipse", sx - 0.05, sy - 0.05, 0.1, 0.1, name=f"Case {i + 1} Anchor", role="decor",
                          overlap_ok=True, fill_raw=fx.light_point(lit) if c.dark else fx.shade_fill(lit),
                          line_raw=NOLINE)
            made.append((i, els, leader, dot))
            y += hs[i] + gapv
    made.sort(key=lambda t: t[0])
    # ---- motion: the Ring and its name, then each segment with its label; light keeps circling the platform
    m.add(hub, "zoom_fade", "after", dur=600, scale_from=0.6, level="subtle")
    m.add(name_el, "fade", "with", delay=200, dur=420, level="subtle")
    for j, (i, els, leader, dot) in enumerate(made):
        trig = "after" if j == 0 else (m.step if ctx.trigger == "click" else "with")
        d = 0 if trig != "with" else j * 220
        m.add(segs[i], "zoom_fade", trig, delay=d, dur=420, scale_from=0.85, level="subtle")
        m.add(nums[i], "fade", "with", delay=d + 120, dur=300)
        m.add(leader, "wipe", "with", direction="left" if i < k else "right", delay=d + 160, dur=380)
        m.add(dot, "fade", "with", delay=d + 160, dur=300)
        for q, e in enumerate(els):
            m.add(e, "fade", "with", delay=d + 220 + q * 60, dur=360, level="subtle" if e.name.endswith("Title") else "standard")
    living.packets(c, m, living.circle(cx, cy, ri - 0.1), name="Platform Light", count=2, tail=3, size=0.11, speed=1.4,
                   delay=800, loop=True)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SB_SHORT = {"headline": "A new store opens *before lunch*",
             "frames": [{"title": "The box arrives", "text": "A Socket comes in the same delivery as the tills."},
                        {"title": "Someone plugs it in", "text": "The manager connects power and both lines."},
                        {"title": "Trading starts", "text": "Policy comes down from the nearest PoP and the tills go live."}]}
_SB_TYPICAL = {"headline": "A remote engineer's Monday, *start to finish*",
               "frames": [{"title": "Opens the laptop", "text": "The client finds the nearest PoP before the kettle has boiled.",
                           "icon": "mobile-laptop"},
                          {"title": "Reaches the build server", "text": "Private access to the data centre, with no VPN to start first.",
                           "icon": "cloud-dc"},
                          {"title": "Uploads to a new app", "text": "The file is checked inline and held back until someone reviews it.",
                           "icon": "cloud-app"},
                          {"title": "Gets on with the day", "text": "Security can read the whole session later in one log.",
                           "icon": "visibility", "highlight": True}]}
_SB_LONG = {"headline": "One phishing link, stopped *on a Tuesday*", "kicker": "Incident replay",
            "frames": [{"title": "A link lands in an inbox", "text": "A parcel notice, apparently.", "icon": "users"},
                       {"title": "Someone clicks it", "text": "On a branch laptop.", "icon": "mobile-laptop"},
                       {"title": "The PoP reads the page", "text": "The domain is two days old.", "icon": "threat-prevention"},
                       {"title": "The download is held", "text": "Nothing reaches the laptop.", "icon": "firewall"},
                       {"title": "The analyst sees one story", "text": "Each step in order.",
                        "icon": "detection-and-response", "highlight": True},
                       {"title": "Every site learns it", "text": "Blocked everywhere in minutes.", "icon": "network"}],
            "source": "Sample content for the form check"}
_PR_SHORT = {"headline": "Three rules we *design every site* by",
             "principles": [{"title": "One policy, written once"}, {"title": "Every edge is a first-class site"},
                            {"title": "Nothing ships that we cannot see"}]}
_PR_TYPICAL = {"headline": "How we run the *security programme*",
               "principles": [{"title": "Inspect everything, everywhere",
                               "text": "Traffic from an office or a phone meets the same engine."},
                              {"title": "Least access by default",
                               "text": "People reach the apps their role needs and nothing else."},
                              {"title": "One place to look",
                               "text": "Network and security events share one log."},
                              {"title": "Change without a ticket queue",
                               "text": "A new site goes live from the console in minutes."}]}
_PR_LONG = {"headline": "Our *rules of engagement*", "kicker": "Programme charter",
            "principles": [{"title": "Start from the user", "text": "Every rule names who it protects."},
                           {"title": "Write policy once", "text": "Sites and remote users share it."},
                           {"title": "See before you block", "text": "Monitor for a week first."},
                           {"title": "Measure the experience", "text": "Latency is a security metric too."},
                           {"title": "Retire what we replace", "text": "No appliance outlives its project."},
                           {"title": "Tell people why", "text": "A block page explains itself."}],
            "source": "Sample content for the form check"}
_IC_SHORT = {"headline": "One late circuit, *three weeks of lost trading*",
             "chain": [{"title": "Circuit delivered late"}, {"title": "Store opens without a network"},
                       {"title": "Lost trading days"}]}
_IC_TYPICAL = {"headline": "How one unpatched VPN becomes *a board-level problem*",
               "chain": [{"title": "Patch slips a month", "text": "The appliance needs a maintenance window."},
                         {"title": "Attacker gets in", "text": "A known flaw opens the remote access gateway."},
                         {"title": "Ransomware spreads", "text": "Flat network, nothing in the way."},
                         {"title": "Operations stop", "text": "Plants and warehouses go offline for days."}]}
_IC_LONG = {"headline": "What a slow WAN *really costs*", "kicker": "Knock-on effects",
            "chain": [{"title": "Traffic hairpins", "text": "Cloud apps go via the data centre."},
                      {"title": "Calls break up", "text": "Voice and video lose packets."},
                      {"title": "People find workarounds", "text": "Personal hotspots and shadow IT."},
                      {"title": "Blind spots grow", "text": "Security cannot see that traffic."},
                      {"title": "An incident slips through", "text": "Nobody notices for weeks."},
                      {"title": "Customers notice", "text": "Revenue and trust take the hit."}],
            "source": "Sample content for the form check"}
_UC_SHORT = {"headline": "Three ways customers use the *same platform*",
             "cases": [{"title": "Branch networking", "text": "Sites join over any internet line with a Socket."},
                       {"title": "Remote access", "text": "People reach private apps without a VPN concentrator."},
                       {"title": "Cloud security", "text": "Web and SaaS traffic is inspected at the nearest PoP."}]}
_UC_TYPICAL = {"headline": "Where teams start with *Cato SASE*",
               "cases": [{"title": "Replace MPLS", "who": "Retail", "text": "Two hundred stores move to internet lines.",
                          "result": "WAN cost down by a third"},
                         {"title": "Retire the VPN", "who": "Finance", "text": "Advisers reach trading apps from anywhere.",
                          "result": "Logins in seconds"},
                         {"title": "Secure the plants", "who": "Manufacturing", "text": "OT networks sit behind one policy.",
                          "result": "Every device visible"},
                         {"title": "Merge two networks", "who": "Healthcare", "text": "An acquired group joins in weeks.",
                          "result": "Day one access for staff"}]}
_UC_LONG = {"headline": "Six use cases, *one platform*",
            "cases": [{"title": "Replace MPLS", "who": "Retail", "text": "Stores on broadband.", "result": "30% cheaper"},
                      {"title": "Retire the VPN", "who": "Finance", "text": "Private apps from anywhere.", "result": "Faster logins"},
                      {"title": "Secure plants", "who": "Industry", "text": "OT under one policy.", "result": "Devices seen"},
                      {"title": "Merge networks", "who": "Healthcare", "text": "Joined in weeks.", "result": "Day one access"},
                      {"title": "Control AI apps", "who": "Legal", "text": "Prompts checked.", "result": "Data stays put"},
                      {"title": "Open in Asia", "who": "Logistics", "text": "Hubs live in days.", "result": "On time"}],
            "source": "Sample content for the form check"}
SAMPLES = {
    "storyboard": [_SB_SHORT, _SB_TYPICAL, _SB_LONG],
    ("storyboard", "reel"): [_SB_SHORT, _SB_TYPICAL, _SB_LONG],
    "principles": [_PR_SHORT, _PR_TYPICAL, _PR_LONG],
    ("principles", "manifesto"): [_PR_SHORT, _PR_TYPICAL, _PR_LONG],
    "impact_chain": [_IC_SHORT, _IC_TYPICAL, _IC_LONG],
    ("impact_chain", "dominoes"): [_IC_SHORT, _IC_TYPICAL, _IC_LONG],
    "use_cases": [_UC_SHORT, _UC_TYPICAL, _UC_LONG],
    ("use_cases", "wheel"): [_UC_SHORT, _UC_TYPICAL, _UC_LONG],
}
