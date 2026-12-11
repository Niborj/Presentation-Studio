"""The climb: `cta` with `variant: climb`.

The next steps are plates in the look's own material rising left to right like a staircase, each with its number,
name, owner and date, and the ask waits at the top as a lit destination - a disc with the decision in it. A lit edge
runs along every tread and up into the disc; light climbs it, step by step, to the decision. 1-4 steps and an `ask`.
"""
from __future__ import annotations

import math

from ...core import mix
from .. import fx, living, textfit
from ..canvas import PT_PER_IN, plain
from .base import L, R, Ctx, frame_motion, source_line

FLOOR = 6.3                     # the first tread's foot
TOP_TREAD = 3.55                # the last tread's top: low enough that the disc above it clears the headline
DISCS = (2.5, 2.9)              # the destination grows for a long ask rather than letting it spill


def _ask_parts(ask: str) -> tuple[str | None, str]:
    """'Decision today: approve the pilot' -> ('Decision today', 'Approve the pilot')."""
    head, sep, rest = ask.partition(":")
    if sep and rest.strip() and len(head.split()) <= 4:
        rest = rest.strip()
        return head.strip(), rest[:1].upper() + rest[1:]
    return None, ask


def _disc_for(ask: str) -> float | None:
    """The smallest destination disc whose inner square holds the ask (four lines at 13pt at most)."""
    _, a_txt = _ask_parts(ask)
    for d in DISCS:
        if textfit.fit(plain(a_txt), "headline", d * 0.72 * PT_PER_IN, 1.3 * PT_PER_IN, 24, 13, 1.0, max_lines=4).fits:
            return d
    return None


def ask_fits(spec: dict) -> bool:
    return bool(spec.get("ask")) and _disc_for(spec["ask"]) is not None


def cta_climb(spec: dict, ctx: Ctx, rec, c, m, steps, kicker, head):
    rec.meta["variant"] = "climb"
    frame_motion(m, kicker, head)
    n = len(steps)
    lit = c.s["accent"] if c.dark else c.s["brand"]
    gap = 0.14
    dd = _disc_for(spec["ask"])
    if dd is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: cta climb ask is too long for the destination - shorten it")
        dd = DISCS[-1]
    disc_x = R - dd                                  # the destination's left edge
    sw = min(3.4, (disc_x - 0.45 - L - (n - 1) * gap) / n)
    pad = 0.22
    # one tread height for all: the tallest step's number, name, owner and line
    def _h(text, role, size, w, ls=1.15):
        return textfit.measure(plain(text), role, size, w * PT_PER_IN, ls).height_pt / PT_PER_IN
    iw = sw - 2 * pad
    t_pt = min(textfit.fit(plain(s["title"]), "body_semibold", iw * PT_PER_IN, 0.62 * PT_PER_IN, 18, 13, 1.1,
                           max_lines=2).pt for s in steps)
    # owner and date on one line, or - when that would wrap mid-phrase - a line each
    metas = []
    for s in steps:
        parts = [v for v in (s.get("owner"), s.get("when")) if v]
        one = " · ".join(parts)
        lines = [one] if not one or len(parts) < 2 \
            or textfit.width_pt(plain(one), "body_semibold", 12) / PT_PER_IN <= iw else parts
        # a part that still wraps is evened out, never leaving one word on its own line (a pitch rebuild, 1.24.1)
        metas.append([ln for part in lines for ln in
                      (textfit.balanced_lines(plain(part), "body_semibold", 12, iw * PT_PER_IN) if part else [part])])
    meta_h = [(sum(_h(part, "body_semibold", 12, iw, 1.1) for part in mt_) + 0.06) if mt_ and mt_[0] else 0
              for mt_ in metas]
    body = [_h(s["title"], "body_semibold", t_pt, iw, 1.1) + meta_h[i]
            + (_h(s["text"], "body", 12, iw, 1.2) + 0.08 if s.get("text") else 0) for i, s in enumerate(steps)]
    th = min(FLOOR - TOP_TREAD, 2 * pad + 0.34 + max(body))
    first_top = FLOOR - th
    rise = (first_top - TOP_TREAD) / (n - 1) if n > 1 else 0.0
    plates, words, treads = [], [], []
    for i, s in enumerate(steps):
        x, y = L + i * (sw + gap), (first_top - rise * i) if n > 1 else TOP_TREAD + 0.6
        plate = c.panel(x, y, sw, th, name=f"Step {i + 1}", radius=0.14)
        num = c.text(x + pad, y + pad - 0.02, 0.6, 0.26, f"{i + 1:02d}", name=f"Step {i + 1} Number", size=12,
                     font_role="body_semibold", color=c.accent_text, spacing=1.6, fit=False, autofit=False,
                     container=plate.id)
        ty = y + pad + 0.34
        t = c.text(x + pad, ty, iw, _h(s["title"], "body_semibold", t_pt, iw, 1.1) + 0.04, s["title"],
                   name=f"Step {i + 1} Title", size=t_pt, min_size=t_pt, font_role="body_semibold", max_lines=3,
                   line_spacing=1.1, container=plate.id)
        ty += t.text_h + 0.08
        meta = metas[i] if metas[i] and metas[i][0] else None
        mt = c.text(x + pad, ty, iw, max(0.24, meta_h[i]), meta if len(meta or []) > 1 else (meta or [""])[0],
                    name=f"Step {i + 1} Owner", size=12, min_size=10.5, font_role="body_semibold",
                    color=c.accent_text, max_lines=4, line_spacing=1.1, container=plate.id) if meta else None
        ty += meta_h[i]
        tx = c.text(x + pad, ty, iw, max(0.25, y + th - pad - ty), s["text"], name=f"Step {i + 1} Text", size=12,
                    min_size=10.5, color=c.s["text_secondary"], line_spacing=1.2, container=plate.id) \
            if s.get("text") else None
        plates.append(plate)
        words.append((num, t, mt, tx))
        treads.append((x, y))

    # the destination: the ask in a lit disc at the top of the climb
    cy = TOP_TREAD - 0.15
    cx = disc_x + dd / 2
    disc = c.shape("ellipse", disc_x, cy - dd / 2, dd, dd, name="Ask", role="panel",
                   fill_raw=('<a:gradFill flip="none" rotWithShape="1"><a:gsLst>'
                             f'<a:gs pos="0">{fx.tint(lit, 55)}</a:gs><a:gs pos="100000">{fx.tint(lit, 28)}</a:gs>'
                             '</a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill>') if c.dark
                   else fx.linear([(lit, 0, None), (lit, 100, 80)], 45),
                   line_raw=c.line_xml(lit, 1.5, alpha=90),
                   effects_raw=fx.effects(fx.glow(lit, 12 * living.strength(c), 40)) if c.dark
                   else fx.effects(fx.shadow("lg", "002C28")))
    disc.fill = mix(lit, "000000", 0.55) if c.dark else lit
    k_txt, a_txt = _ask_parts(spec["ask"])
    iw_d = dd * 0.72
    a_pt = textfit.fit(plain(a_txt), "headline", iw_d * PT_PER_IN, 1.3 * PT_PER_IN, 24, 13, 1.0, max_lines=4).pt
    a_h = _h(a_txt, "headline", a_pt, iw_d, 1.0)
    # the kicker is tracked capitals: "YOUR DECISION TODAY" runs 2.2in at 11pt, past a 2.5in disc's 1.8in inner
    # width, so a long one sets on two lines at 10.5pt (the type floor) and the ask moves down under it (a pitch rebuild, 1.24.1)
    k_up = k_txt.upper() if k_txt else ""
    k_pt = 11 if k_txt and textfit.width_pt(k_up, "body_semibold", 11, 1.6) <= iw_d * PT_PER_IN else 10.5
    k_lines = min(2, len(textfit.wrap(k_up, "body_semibold", k_pt, iw_d * PT_PER_IN, 1.6))) if k_txt else 0
    k_box = textfit.text_height_pt(k_lines, "body_semibold", k_pt, 1.05) / PT_PER_IN if k_txt else 0
    k_h = k_box + 0.08 if k_txt else 0
    ky = cy - (k_h + a_h) / 2
    ask_k = c.text(cx - iw_d / 2, ky, iw_d, k_box + 0.02, k_up, name="Ask Kicker", size=k_pt, min_size=10.5,
                   font_role="body_semibold", color="FFFFFF", align="ctr", spacing=1.6, max_lines=2,
                   line_spacing=1.05, autofit=False, container=disc.id) if k_txt else None
    ask_t = c.text(cx - iw_d / 2, ky + k_h, iw_d, a_h + 0.06, a_txt, name="Ask Text", size=a_pt, min_size=a_pt,
                   font_role="headline", color="FFFFFF", align="ctr", max_lines=4, line_spacing=1.0,
                   container=disc.id)

    # the lit edge: along every tread, up each riser, and into the disc
    pts = []
    for x, y in treads:
        pts += [(x + 0.16, y), (x + sw - 0.16, y)]
    ang = math.atan2(cy - pts[-1][1], cx - pts[-1][0])
    pts.append((cx - (dd / 2 + 0.06) * math.cos(ang), cy - (dd / 2 + 0.06) * math.sin(ang)))
    path = living.Path.polyline(pts)
    edge = living.link(c, path, name="Climb Edge", color=lit, width=1.6)
    c.behind_content(edge)
    # motion: each step rises on the beat, the edge draws up the stairs, the decision lands at the top
    for i, (plate, (num, t, mt, tx)) in enumerate(zip(plates, words)):
        m.add(plate, "float_up", "after" if i == 0 else "with", delay=i * 220, dur=520, offset=0.04, level="subtle")
        m.stagger([num, t, mt, tx], "fade", first="with", gap=70, dur=380, level="subtle")
    settle = n * 220 + 300
    m.add(edge, "wipe", "with", delay=settle, dur=700 + 250 * n, direction="left", level="subtle")
    m.add(disc, "zoom_fade", "with", delay=settle + 600 + 250 * n, dur=650, scale_from=0.6)
    m.add(ask_k, "fade", "with", delay=settle + 900 + 250 * n, dur=400)
    m.add(ask_t, "fade", "with", delay=settle + 1000 + 250 * n, dur=450)
    living.halo(c, m, disc, pad=0.12, delay=settle + 1300 + 250 * n)
    living.packets(c, m, path, name="Climb Light", size=0.12, tail=2, speed=2.0, rest=1600, t0=0.3,
                   delay=settle + 1500 + 250 * n)
    source_line(rec, spec.get("source"))
    return rec
