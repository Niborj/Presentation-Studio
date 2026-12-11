"""Plug-in forms for proof slides (2.0, group proof2): the customer's words, the customer's story and the numbers.

quote       bubble     the words in one large speech bubble, its tail pointing down to the speaker beside a Ring
            margin     the speaker in a wide left margin behind a hairline, the words set large to the right of it
case_study  metrics    the outcomes lead: two to four numbers large on one lit band, the challenge and the approach
                       as two open columns under it
            dossier    the story as a case file: a tabbed folder with the sector on its tab, challenge and approach as
                       ruled sections inside and the outcome lit at its foot
stat_row    tower      each number stands on a column as tall as the number (one unit, rising), the last one lit
            spotlight  one number very large on a lit plate at the left, the others a quiet column at the right
big_number  meter      the number above a track that shows it on its scale (percentages and "9 of 10" values only)
            frame      the number inside an open frame of four corner brackets, the claim under it, the context beside

Every form is dealt only where it holds the content (`fits`), and each plan function is shared by `fits` and the
drawing, so the two cannot disagree (`python -m cps.formcheck quote:bubble case_study:metrics ...`).
"""
from __future__ import annotations

import math
import re

from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
FLOOR = 6.3                         # content ends here (the source line is below)
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


# ================================================================== small helpers (copied from forms_data / forms_story)
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text, role: str, pt: float) -> float:
    return textfit.width_pt(plain(str(text)), role, pt) / 72


def _nlines(text, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72))


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0,
              alpha: int = 60, color: str | None = None):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _bar(c, x: float, y: float, w: float, h: float, *, name: str, color: str, a0=None, a1=40, glow: bool = False,
         container=None):
    """A short bar of light that runs from full strength to faint, left to right."""
    return c.shape("rect", x, y, w, h, name=name, role="decor", overlap_ok=True, line_raw=NOLINE, container=container,
                   fill_raw=fx.linear([(color, 0, a0), (color, 100, a1)], 0),
                   effects_raw=fx.effects(fx.glow(color, 4, 35)) if (glow and c.dark) else None)


def _head_end(spec: dict) -> float:
    """Where the headline ends at the latest, measured as headline_and_kicker sets it (a chapter eyebrow can add the
    kicker's line, so plans always allow for one)."""
    from ...core import tokens
    hl = plain(str(spec.get("headline") or ""))
    if not hl:
        return 0.86
    t = tokens()["typography"]
    f = textfit.fit(hl, "headline", 11.0 * 72, 1.2 * 72, t["scale_pt"]["h1"], 26, t["line_spacing"]["headline"], max_lines=2)
    return 0.86 + f.height_pt / 72


def _top(head, spec: dict, gap: float = 0.35, low: float = 2.2) -> float:
    """Where content may start under the headline as drawn (never above what the plan allowed for)."""
    planned = max(low, _head_end(spec) + gap)
    drawn = (head.y + head.text_h + gap) if head is not None else planned
    return max(planned, drawn) if head is not None else planned


# ================================================================== freeform outlines on the look's own material
class _Outline:
    """A closed outline in slide inches (lines, cubic curves and circular arcs), written as DrawingML geometry."""

    def __init__(self) -> None:
        self.cmds: list[tuple] = []
        self.cur = None

    def move(self, p):
        self.cmds.append(("M", p))
        self.cur = p
        return self

    def line(self, p):
        self.cmds.append(("L", p))
        self.cur = p
        return self

    def cubic(self, c1, c2, p):
        self.cmds.append(("C", c1, c2, p))
        self.cur = p
        return self

    def arc(self, cx: float, cy: float, r: float, a0: float, a1: float):
        """A circular arc from a0 to a1 degrees (screen sense: 90 is straight down), joined to the current point."""
        p0 = (cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
        if self.cur is None:
            self.move(p0)
        elif math.dist(self.cur, p0) > 1e-6:
            self.line(p0)
        n = max(1, math.ceil(abs(a1 - a0) / 90))
        step = (a1 - a0) / n
        k = 4 / 3 * math.tan(math.radians(step) / 4)
        for i in range(n):
            t0, t1 = math.radians(a0 + i * step), math.radians(a0 + (i + 1) * step)
            q0 = (cx + r * math.cos(t0), cy + r * math.sin(t0))
            q1 = (cx + r * math.cos(t1), cy + r * math.sin(t1))
            self.cubic((q0[0] - k * r * math.sin(t0), q0[1] + k * r * math.cos(t0)),
                       (q1[0] + k * r * math.sin(t1), q1[1] - k * r * math.cos(t1)), q1)
        return self

    def close(self):
        self.cmds.append(("Z",))
        return self

    def bbox(self):
        pts = [p for cmd in self.cmds for p in cmd[1:]]
        return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)

    def geometry(self, box) -> str:
        x0, y0, x1, y1 = box
        emu = lambda v: int(round(v * 914400))  # noqa: E731

        def pt(p):
            return f'<a:pt x="{emu(p[0] - x0)}" y="{emu(p[1] - y0)}"/>'
        out = []
        for cmd in self.cmds:
            if cmd[0] == "M":
                out.append(f"<a:moveTo>{pt(cmd[1])}</a:moveTo>")
            elif cmd[0] == "L":
                out.append(f"<a:lnTo>{pt(cmd[1])}</a:lnTo>")
            elif cmd[0] == "C":
                out.append(f"<a:cubicBezTo>{pt(cmd[1])}{pt(cmd[2])}{pt(cmd[3])}</a:cubicBezTo>")
            else:
                out.append("<a:close/>")
        return (f'<a:custGeom xmlns:a="{A_NS}"><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
                f'<a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{max(1, emu(x1 - x0))}" h="{max(1, emu(y1 - y0))}">'
                f'{"".join(out)}</a:path></a:pathLst></a:custGeom>')


def _shaped_panel(c, outline: _Outline, *, name: str):
    """A card in the look's material (glass with its frost, lift, outline, metal, drafted, relief's two copies) cut
    to a freeform outline: drawn by c.panel on the outline's box, then every part of it given the outline."""
    from lxml import etree
    x0, y0, x1, y1 = outline.bbox()
    el = c.panel(x0, y0, x1 - x0, y1 - y0, name=name, prst="rect")
    node = next((cnv.getparent().getparent() for cnv in c.tree.iter(f"{{{P_NS}}}cNvPr") if cnv.get("id") == str(el.id)),
                None)
    if node is not None:
        geo = outline.geometry((el.x, el.y, el.x + el.w, el.y + el.h))
        for old in list(node.iter(f"{{{A_NS}}}prstGeom")):
            old.getparent().replace(old, etree.fromstring(geo))
        el.meta["prst"] = "custom"
    return el


def _fit1(text, role: str, w: float, hi: float, lo: float, ls: float = 1.0):
    """The largest size in [lo, hi] at which text sits on one line of width w, or None."""
    f = textfit.fit(plain(str(text)), role, w * 72, 99 * 72, hi, lo, ls, max_lines=1)
    return f.pt if f.fits else None


# ================================================================== quote: shared (as forms_story sets a quote)
def _quote_ok(spec: dict) -> bool:
    return bool(str(spec.get("quote") or "").strip()) and bool(str(spec.get("name") or "").strip())


def _quote_size(spec: dict, steps: tuple, lo: float, hi: float) -> float:
    """The size the words start at: the spec's `size`, else by how many words there are (a short line is set big)."""
    try:
        asked = float(spec.get("size")) if spec.get("size") else None
    except (TypeError, ValueError):
        asked = None
    if asked is None:
        words = len(plain(str(spec["quote"])).split())
        asked = next((pt for limit, pt in steps if words <= limit), steps[-1][1])
    return max(lo, min(hi, asked))


def _quote_slide(spec: dict, ctx: Ctx):
    """The slide a quote stands on: the look's hero surface for it (green unless the look or the spec says otherwise)."""
    from ..looks import hero_surface
    surface = spec.get("surface") or hero_surface(ctx.deck.look, "quote", ctx.deck.theme) or "green"
    return ctx.deck.add("quote", "Blank Green" if surface == "green" else "Blank",
                        surface=None if surface in ("green", ctx.theme) else surface)


def _byline(spec: dict) -> str:
    return " · ".join(str(x) for x in (spec.get("role"), spec.get("company")) if x)


# ================================================================== quote: bubble
QTOP = 0.9                          # a quote slide has no headline: its block may start here
BUB_PX, BUB_PY = 0.62, 0.5          # the words' inset in the bubble
TAIL_H, TAIL_X0, TAIL_X1 = 0.5, 0.62, 1.66
SPK_D = 0.74                        # the speaker's Ring


def _bubble_plan(spec: dict):
    if not _quote_ok(spec):
        return None
    q = plain(str(spec["quote"]))
    tw_max = CW - 2 * BUB_PX
    start = _quote_size(spec, ((8, 58), (14, 50), (22, 44), (30, 38), (999, 34)), 26, 60)
    f = textfit.fit(q, "headline", tw_max * 72, 3.3 * 72, start, 26, 1.05, max_lines=6)
    if not f.fits or f.broken_word:
        return None
    # the bubble wraps its words: a short quote gets a shorter bubble, its lines evened out
    bw = textfit.balance(q, "headline", f.pt, tw_max * 72)
    lines = textfit.wrap(q, "headline", f.pt, bw)
    tw = min(tw_max, max(textfit.width_pt(ln, "headline", f.pt) for ln in lines) / 72 + 0.05)
    qh = textfit.text_height_pt(len(lines), "headline", f.pt, 1.05) / 72
    w = min(CW, max(6.4, tw + 2 * BUB_PX))
    h = 2 * BUB_PY + qh
    nx = L + SPK_D + 0.3
    nw = R - nx
    name_pt = _fit1(spec["name"], "body_semibold", nw, 22, 17)
    by = _byline(spec)
    bf = textfit.fit(plain(by), "body", nw * 72, 0.66 * 72, 16, 13, 1.15, max_lines=2) if by else None
    if name_pt is None or (bf is not None and (not bf.fits or bf.broken_word)):
        return None
    name_h = textfit.text_height_pt(1, "body_semibold", name_pt, 1.0) / 72
    by_h = bf.height_pt / 72 if bf else 0.0
    spk_h = max(SPK_D, name_h + (0.08 + by_h if bf else 0.0))
    block = h + TAIL_H + 0.18 + spk_h
    if block > FLOOR - QTOP:
        return None
    return {"pt": f.pt, "tw": tw, "qh": qh, "w": w, "h": h, "nx": nx, "nw": nw, "name_pt": name_pt, "name_h": name_h,
            "by": by, "by_pt": bf.pt if bf else None, "by_h": by_h, "spk_h": spk_h, "block": block}


def _bubble_outline(x0: float, y0: float, w: float, h: float, r: float) -> _Outline:
    """A rounded plate whose tail leaves the foot near its left end and curls down toward the speaker."""
    x1, y1 = x0 + w, y0 + h
    b0, b1 = x0 + TAIL_X0, x0 + TAIL_X1                    # where the tail meets the plate
    tip = (x0 + SPK_D * 0.5 + 0.02, y1 + TAIL_H)           # just above the speaker's Ring
    o = _Outline().move((x0, y0 + r))
    o.arc(x0 + r, y0 + r, r, 180, 270).line((x1 - r, y0)).arc(x1 - r, y0 + r, r, 270, 360)
    o.line((x1, y1 - r)).arc(x1 - r, y1 - r, r, 0, 90).line((b1, y1))
    o.cubic((b1 - 0.12, y1 + 0.22), (tip[0] + 0.42, tip[1] - 0.04), tip)      # the tail's long outer edge
    o.cubic((tip[0] + 0.1, tip[1] - 0.14), (b0 + 0.02, y1 + 0.16), (b0, y1))   # and its short inner edge
    o.line((x0 + r, y1)).arc(x0 + r, y1 - r, r, 90, 180).close()
    return o


@form("quote", "bubble", original="left", fits=lambda s: _bubble_plan(s) is not None)
def quote_bubble(spec: dict, ctx: Ctx):
    """The words in one large speech bubble in the look's material, cut to their length, its tail pointing down to
    the speaker's Ring with the name and role beside it. For a quote of up to six lines that sounds like someone
    talking."""
    p = _bubble_plan(spec)
    if p is None:
        return hand_back("quote", spec, ctx, "quote 'bubble' holds a quote of six lines at most and a byline of two "
                         "lines; drawn left-aligned")
    rec = _quote_slide(spec, ctx)
    rec.meta["variant"] = "bubble"
    c, m = rec.canvas, Motion(rec, ctx)
    lit = _lit(c)
    y0 = max(QTOP, QTOP + (FLOOR - QTOP - p["block"]) / 2 - 0.08)
    w, h = p["w"], p["h"]
    r = min(0.34, c.radius(0.3))
    bubble = _shaped_panel(c, _bubble_outline(L, y0, w, h, r), name="Quote Bubble")
    q = c.text(L + BUB_PX, y0 + BUB_PY, p["tw"], p["qh"] + 0.12, spec["quote"], name="Quote", size=p["pt"],
               min_size=p["pt"], font_role="headline", line_spacing=1.05, max_lines=6, container=bubble.id, balance=False)
    # the speaker, under the tail's tip
    sy = y0 + h + TAIL_H + 0.18
    cy = sy + p["spk_h"] / 2
    ring = c.ring(L + SPK_D / 2, cy, SPK_D, name="Quote Ring", color=lit, role="diagram")[0]
    by0 = cy - (p["name_h"] + (0.08 + p["by_h"] if p["by"] else 0.0)) / 2
    name = c.text(p["nx"], by0, p["nw"], p["name_h"] + 0.04, spec["name"], name="Quote Name", size=p["name_pt"],
                  min_size=p["name_pt"], font_role="body_semibold", max_lines=1, autofit=False, balance=False)
    who = c.text(p["nx"], by0 + p["name_h"] + 0.08, p["nw"], p["by_h"] + 0.06, p["by"], name="Quote Role",
                 size=p["by_pt"], min_size=p["by_pt"], color=c.s["text_secondary"], line_spacing=1.15, max_lines=2,
                 balance=False) if p["by"] else None
    src = source_line(rec, spec.get("source"))
    # motion: the bubble opens, the words arrive in it, then the speaker
    m.add(bubble, "zoom_fade", "after", dur=650, scale_from=0.92, level="subtle")
    m.add(q, "kinetic_word" if m.on("cinematic") else "fade", "with", delay=260, dur=450 if m.on("cinematic") else 700,
          level="subtle", word_gap_pct=10)
    m.add(ring, "zoom_fade", "after", dur=450, scale_from=0.5)
    m.add(name, "fade", "with", delay=150, dur=450)
    m.add(who, "fade", "with", delay=260, dur=450)
    m.add(src, "fade", "with", delay=400, dur=400)
    living.halo(c, m, ring, pad=0.07, delay=700, period=3600)
    return rec


# ================================================================== quote: margin
MG_W = 3.05                         # the margin column
MG_RULE = L + MG_W + 0.32           # the hairline between the margin and the words
MG_QX = MG_RULE + 0.5
MG_QW = R - MG_QX
MG_D = 0.84                         # the speaker's Ring


def _margin_plan(spec: dict):
    if not _quote_ok(spec):
        return None
    q = plain(str(spec["quote"]))
    start = _quote_size(spec, ((8, 60), (14, 54), (22, 46), (30, 40), (999, 34)), 28, 64)
    f = textfit.fit(q, "headline", MG_QW * 72, (FLOOR - QTOP - 0.2) * 72, start, 28, 1.05, max_lines=8)
    if not f.fits or f.broken_word:
        return None
    parts = []
    for key, role, hi, lo, gap in (("name", "headline", 24, 18, 0.3), ("role", "body", 16, 13, 0.1),
                                   ("company", "body_semibold", 15, 13, 0.06)):
        if not spec.get(key):
            continue
        pf = textfit.fit(plain(str(spec[key])), role, MG_W * 72, 0.8 * 72, hi, lo, 1.1, max_lines=2)
        if not pf.fits or pf.broken_word:
            return None
        parts.append((key, role, pf.pt, pf.height_pt / 72, gap))
    qh = f.height_pt / 72
    col_h = MG_D + sum(gap + hh for _, _, _, hh, gap in parts)
    block = max(qh, col_h)
    if block > FLOOR - QTOP:
        return None
    return {"pt": f.pt, "qh": qh, "parts": parts, "col_h": col_h, "block": block}


@form("quote", "margin", original="left", fits=lambda s: _margin_plan(s) is not None)
def quote_margin(spec: dict, ctx: Ctx):
    """The speaker stands in a wide left margin (a Ring, the name, the role and the company) behind a hairline, and
    the words are set large to the right of it, ranged left, with the marked words in the accent colour. For a quote
    of up to eight lines whose speaker's title matters."""
    p = _margin_plan(spec)
    if p is None:
        return hand_back("quote", spec, ctx, "quote 'margin' holds a quote of eight lines at most at 28pt and a name, "
                         "role and company of two lines each; drawn left-aligned")
    rec = _quote_slide(spec, ctx)
    rec.meta["variant"] = "margin"
    c, m = rec.canvas, Motion(rec, ctx)
    lit = _lit(c)
    y0 = max(QTOP, QTOP + (FLOOR - QTOP - p["block"]) / 2 - 0.1)
    qy = y0 + max(0.0, (p["col_h"] - p["qh"]) / 2) if p["col_h"] > p["qh"] else y0
    q = c.text(MG_QX, qy, MG_QW, p["qh"] + 0.12, spec["quote"], name="Quote", size=p["pt"], min_size=p["pt"],
               font_role="headline", line_spacing=1.05, max_lines=8)
    # the margin: the Ring level with the words' first line, the speaker under it
    cap = textfit.first_line_pt(p["pt"], 1.05) / 72
    ry = qy + max(0.0, (cap - MG_D) / 2) if p["col_h"] <= p["qh"] else y0
    ring = c.ring(L + MG_D / 2, ry + MG_D / 2, MG_D, name="Quote Ring", color=lit, role="diagram")[0]
    y = ry + MG_D
    made = []
    for key, role, pt, hh, gap in p["parts"]:
        y += gap
        made.append(c.text(L, y, MG_W, hh + 0.06, spec[key], name=f"Quote {key.title()}", size=pt, min_size=pt,
                           font_role=role, line_spacing=1.1, max_lines=2, balance=False,
                           color={"name": c.s["text"], "role": c.s["text_secondary"], "company": c.accent_text}[key]))
        y += hh
    span = max(p["qh"], y - ry)
    rule = _hairline(c, MG_RULE, min(qy, ry), 0, name="Quote Margin Rule", vertical=True, length=span, alpha=70)
    src = source_line(rec, spec.get("source"))
    m.add(rule, "wipe", "after", direction="top", dur=500)
    m.add(ring, "zoom_fade", "with", delay=100, dur=500, scale_from=0.6)
    for j, e in enumerate(made):
        m.add(e, "fade", "with", delay=200 + j * 110, dur=450)
    m.add(q, "kinetic_word" if m.on("cinematic") else "fade", "with", delay=250, dur=450 if m.on("cinematic") else 700,
          level="subtle", word_gap_pct=10)
    m.add(src, "fade", "with", delay=600, dur=400)
    return rec


# ================================================================== case_study: shared
def _outcomes(spec: dict) -> list[dict]:
    return [o for o in (spec.get("outcomes") or []) if isinstance(o, dict) and str(o.get("value", "")).strip()]


def _story_ok(spec: dict) -> bool:
    return bool(str(spec.get("challenge") or "").strip()) and bool(str(spec.get("solution") or "").strip())


def _story_kicker(spec: dict) -> str:
    return spec.get("kicker") or " · ".join(x for x in (spec.get("customer"), spec.get("industry")) if x)


# ================================================================== case_study: metrics
MX_PAD, MX_GAP = 0.42, 0.5          # inside the band; between its numbers
MX_MID = 0.9                        # between the two columns under the band
MX_BAND_GAP = 0.4                   # between the band and the columns


def _metrics_plan(spec: dict):
    outs = _outcomes(spec)
    n = len(outs)
    if not (2 <= n <= 4) or n != len(spec.get("outcomes") or []) or not _story_ok(spec):
        return None
    top = max(2.25, _head_end({**spec, "kicker": _story_kicker(spec)}) + 0.35)
    floor = FLOOR
    ow = (CW - 2 * MX_PAD - MX_GAP * (n - 1)) / n
    cw = (CW - MX_MID) / 2
    texts = (spec["challenge"], spec["solution"])
    cap = {2: 96, 3: 80, 4: 66}[n]
    for body_lo in (15, 14):
        for vpt in [v for v in (96, 88, 80, 72, 66, 60, 54, 48, 44) if v <= cap]:
            if any(_one_line(o["value"], "headline", vpt) > ow - 0.05 for o in outs):
                continue
            vh = textfit.text_height_pt(1, "headline", vpt, 0.9) / 72
            for lpt in (18, 17, 16, 15):
                lab_h = max(_h(o.get("label", ""), "body", lpt, ow) for o in outs)
                if max(_nlines(o.get("label", ""), "body", lpt, ow) for o in outs) > 2:
                    continue
                bh = 0.32 + vh + 0.18 + 0.18 + lab_h + 0.32
                for bpt in (18, 17, 16, 15, 14):
                    if bpt < body_lo:
                        break
                    text_h = max(_h(t, "body", bpt, cw, 1.25) for t in texts)
                    col_h = 0.4 + text_h
                    need = bh + MX_BAND_GAP + col_h
                    if need <= floor - top:
                        return {"outs": outs, "n": n, "top": top, "floor": floor, "ow": ow, "cw": cw, "vpt": vpt,
                                "vh": vh, "lpt": lpt, "lab_h": lab_h, "bh": bh, "bpt": bpt, "text_h": text_h,
                                "col_h": col_h, "need": need}
    return None


@form("case_study", "metrics", original="story", fits=lambda s: _metrics_plan(s) is not None)
def case_study_metrics(spec: dict, ctx: Ctx):
    """The outcomes lead: two to four result numbers set large across one lit band, a lit rule under them like a
    scoreboard's, and the challenge and the approach as two open columns beneath. For a story whose numbers are the
    reason it is being told."""
    from .signature import feature_panel
    p = _metrics_plan(spec)
    if p is None:
        return hand_back("case_study", spec, ctx, "case_study 'metrics' holds 2-4 outcomes with one-line values and "
                         "two-line labels, and a challenge and approach of about 45 words each; drawn as the story")
    rec = ctx.deck.add("case_study", "Title Only")
    rec.meta["variant"] = "metrics"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {**spec, "kicker": _story_kicker(spec)})
    frame_motion(m, kicker, head)
    top = _top(head, {**spec, "kicker": _story_kicker(spec)})
    n, ow, cw, bh = p["n"], p["ow"], p["cw"], p["bh"]
    y0 = top + max(0.0, (p["floor"] - top - p["need"]) / 2 - 0.08)

    # ---- the band: numbers over one rule of light, what they measure under it
    band = feature_panel(c, L, y0, CW, bh, name="Outcome Band")
    vy = y0 + 0.32
    ry = vy + p["vh"] + 0.18
    rule = c.shape("rect", L + MX_PAD, ry - 0.01, CW - 2 * MX_PAD, 0.02, name="Outcome Rule", role="decor",
                   overlap_ok=True, container=band.id, line_raw=NOLINE,
                   fill_raw=fx.linear([("FFFFFF", 0, 55), ("FFFFFF", 70, 30), ("FFFFFF", 100, 0)], 0))
    results = []
    for i, o in enumerate(p["outs"]):
        x = L + MX_PAD + i * (ow + MX_GAP)
        v = c.text(x, vy, ow, p["vh"], str(o["value"]), name=f"Outcome {i + 1} Value", size=p["vpt"], min_size=p["vpt"],
                   font_role="headline", color="FFFFFF", max_lines=1, line_spacing=0.9, autofit=False, balance=False,
                   container=band.id)
        tick = c.shape("rect", x, ry - 0.025, min(0.9, ow * 0.4), 0.05, name=f"Outcome {i + 1} Tick", role="decor",
                       overlap_ok=True, container=band.id, line_raw=NOLINE,
                       fill_raw=fx.linear([("FFFFFF", 0, None), ("FFFFFF", 100, 35)], 0))
        lab = c.text(x, ry + 0.18, ow, p["lab_h"] + 0.06, o.get("label", ""), name=f"Outcome {i + 1} Label",
                     size=p["lpt"], min_size=p["lpt"], color="FFFFFF", max_lines=2, balance=False, container=band.id)
        results.append((v, tick, lab))

    # ---- how it happened: two open columns under the band
    y1 = y0 + bh + MX_BAND_GAP
    cols = []
    for i, (key, body) in enumerate((("challenge", spec["challenge"]), ("approach", spec["solution"]))):
        x = L + i * (cw + MX_MID)
        bar = _bar(c, x, y1 + 0.1, 0.3, 0.04, name=f"{key.title()} Mark", color=_lit(c), a1=50)
        tag = c.text(x + 0.44, y1, cw - 0.44, 0.26, i18n.t(key).upper(), name=f"{key.title()} Tag", size=11,
                     font_role="body_semibold", color=c.accent_text, spacing=1.6, fit=False, autofit=False)
        txt = c.text(x, y1 + 0.4, cw, p["text_h"] + 0.08, body, name=f"{key.title()} Text", size=p["bpt"],
                     min_size=p["bpt"], color=c.s["text_secondary"], line_spacing=1.25, balance=False)
        cols.append((bar, tag, txt))
    div = _hairline(c, L + cw + MX_MID / 2, y1, 0, name="Story Divider", vertical=True, length=p["col_h"])

    # ---- motion: the result first, then how
    m.add(band, "zoom_fade", "after", dur=650, scale_from=0.96, level="subtle")
    m.add(rule, "wipe", "with", direction="left", delay=250, dur=600)
    for i, (v, tick, lab) in enumerate(results):
        d = 300 + i * 220
        m.add(v, "zoom_fade", "with", delay=d, dur=600, scale_from=0.85, level="subtle")
        m.add(tick, "wipe", "with", direction="left", delay=d + 150, dur=400)
        m.add(lab, "fade", "with", delay=d + 200, dur=420, level="subtle")
    click = ctx.trigger == "click"
    for i, (bar, tag, txt) in enumerate(cols):
        trig = m.step if (click or i == 0) else "with"
        d = 0 if trig != "with" else 240
        m.add(bar, "wipe", trig, direction="left", delay=d, dur=400)
        m.add(tag, "fade", "with", delay=d + 100, dur=400)
        m.add(txt, "fade", "with", delay=d + 200, dur=500, level="subtle")
        if i == 0:
            m.add(div, "wipe", "with", direction="top", delay=300, dur=500)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== case_study: dossier
DS_TAB_H = 0.44                     # the folder's tab
DS_PAD = 0.36                       # inside the folder
DS_LW = 2.3                         # the section labels' column
DS_SEC = 0.16                       # above and below a section's words


def _dossier_tab(spec: dict) -> str | None:
    t = spec.get("industry") or spec.get("customer")
    return str(t) if t else None


def _dossier_plan(spec: dict):
    outs = _outcomes(spec)
    n = len(outs)
    tab = _dossier_tab(spec)
    if not (1 <= n <= 3) or n != len(spec.get("outcomes") or []) or not _story_ok(spec) or not tab:
        return None
    kk = spec.get("kicker") or (spec.get("customer") if spec.get("industry") else None)
    top = max(2.2, _head_end({**spec, "kicker": kk}) + 0.3)
    tab_w = min(4.6, max(2.3, _one_line(tab.upper(), "body_semibold", 11.5) + 0.03 * len(tab) + 0.95))
    if _one_line(tab.upper(), "body_semibold", 11.5) + 0.02 * 1.6 * len(tab) > tab_w - 0.7:
        return None
    tw = CW - 2 * DS_PAD - DS_LW                       # the words' measure
    room = FLOOR - top - DS_TAB_H
    texts = (spec["challenge"], spec["solution"])
    # the outcome keeps its size before the words give up theirs: 40pt and up with words at 15pt, then smaller
    tries = [(b, v) for v in (48, 44, 40) for b in (17, 16, 15)] + [(b, v) for v in (36, 32) for b in (15, 14)]
    for bpt, vpt in tries:
        sec_h = [max(0.34, _h(t, "body", bpt, tw, 1.22)) + 2 * DS_SEC for t in texts]
        if n == 1:
            vw = _one_line(outs[0]["value"], "headline", vpt) + 0.1
            if vw > tw * 0.5:
                continue
            lab_w = tw - vw - 0.4
            lab_h = _h(outs[0].get("label", ""), "body", 15, lab_w)
            if _nlines(outs[0].get("label", ""), "body", 15, lab_w) > 2:
                continue
            vh = textfit.text_height_pt(1, "headline", vpt, 0.9) / 72
            oh = 0.3 + max(vh, lab_h) + 0.3
        else:
            ow = (tw - 0.4 * (n - 1)) / n
            if any(_one_line(o["value"], "headline", vpt) > ow - 0.05 for o in outs):
                continue
            if max(_nlines(o.get("label", ""), "body", 15, ow) for o in outs) > 2:
                continue
            lab_w = ow
            lab_h = max(_h(o.get("label", ""), "body", 15, ow) for o in outs)
            vh = textfit.text_height_pt(1, "headline", vpt, 0.9) / 72
            oh = 0.24 + vh + 0.08 + lab_h + 0.24
        body = 0.14 + sum(sec_h) + 0.16 + oh + 0.2
        if body <= room:
            return {"outs": outs, "n": n, "tab": tab, "kk": kk, "tab_w": tab_w, "top": top, "tw": tw, "bpt": bpt,
                    "sec_h": sec_h, "vpt": vpt, "vh": vh, "oh": oh, "lab_h": lab_h, "lab_w": lab_w, "body": body,
                    "room": room}
    return None


def _folder_outline(x0: float, yt: float, x1: float, y1: float, tab_w: float, r: float) -> _Outline:
    """A folder: a card with a tab rising from the left of its top edge, the tab's shoulder easing down to the card."""
    yb = yt + DS_TAB_H
    rt = min(r, 0.16)
    sx = x0 + tab_w                                     # where the shoulder reaches the card's edge
    o = _Outline().move((x0, y1 - r))
    o.line((x0, yt + rt)).arc(x0 + rt, yt + rt, rt, 180, 270)
    o.line((sx - 0.42, yt))
    o.cubic((sx - 0.2, yt), (sx - 0.22, yb), (sx, yb))
    o.line((x1 - r, yb)).arc(x1 - r, yb + r, r, 270, 360)
    o.line((x1, y1 - r)).arc(x1 - r, y1 - r, r, 0, 90)
    o.line((x0 + r, y1)).arc(x0 + r, y1 - r, r, 90, 180).close()
    return o


@form("case_study", "dossier", original="story", fits=lambda s: _dossier_plan(s) is not None)
def case_study_dossier(spec: dict, ctx: Ctx):
    """The story as a case file: one folder card in the look's material with the customer's sector on its tab, the
    challenge and the approach as ruled sections inside it, each labelled in a margin, and the outcome lit at the
    foot of the file. For a story told as evidence: read top to bottom, the result last."""
    from .signature import feature_panel
    p = _dossier_plan(spec)
    if p is None:
        return hand_back("case_study", spec, ctx, "case_study 'dossier' needs an industry or customer for its tab, 1-3 "
                         "outcomes and a challenge and approach of about 45 words each; drawn as the story")
    rec = ctx.deck.add("case_study", "Title Only")
    rec.meta["variant"] = "dossier"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, {**spec, "kicker": p["kk"]})
    frame_motion(m, kicker, head)
    top = _top(head, {**spec, "kicker": p["kk"]}, gap=0.3)
    room = FLOOR - top - DS_TAB_H
    body = min(room, p["body"] + min(0.5, max(0.0, room - p["body"]) * 0.5))   # a little air when there is room
    yt = top + max(0.0, (room - body) / 2 - 0.05)
    yb = yt + DS_TAB_H
    y1 = yb + body
    folder = _shaped_panel(c, _folder_outline(L, yt, R, y1, p["tab_w"], c.radius()), name="Case File")
    tab = c.text(L + 0.34, yt + (DS_TAB_H - 0.26) / 2 + 0.02, p["tab_w"] - 0.7, 0.26, p["tab"].upper(), name="Case File Tab",
                 size=11.5, font_role="body_semibold", color=c.accent_text, spacing=1.6, fit=False, autofit=False,
                 container=folder.id, balance=False)
    # the ruled sections
    extra = (body - p["body"]) / 3
    xl, xt = L + DS_PAD, L + DS_PAD + DS_LW
    y = yb + 0.14
    secs = []
    for i, (key, text) in enumerate((("challenge", spec["challenge"]), ("approach", spec["solution"]))):
        sh = p["sec_h"][i] + extra
        rule = _hairline(c, xl, y, CW - 2 * DS_PAD, name=f"{key.title()} Rule", alpha=55) if i else None
        if rule is not None:
            rule.container = folder.id
        lab = c.text(xl, y + DS_SEC + 0.04, DS_LW - 0.3, 0.26, f"{i + 1:02d}  ·  {i18n.t(key).upper()}",
                     name=f"{key.title()} Tag", size=11, font_role="body_semibold", color=_caption(c, folder.fill),
                     spacing=1.4, fit=False, autofit=False, container=folder.id, balance=False)
        txt = c.text(xt, y + DS_SEC, p["tw"], sh - 2 * DS_SEC + 0.04, text, name=f"{key.title()} Text", size=p["bpt"],
                     min_size=p["bpt"], color=c.s["text"], line_spacing=1.22, container=folder.id, balance=False)
        secs.append((rule, lab, txt))
        y += sh
    # the outcome, lit at the foot of the file
    oy = y + 0.16 + extra * 0.5
    oh = p["oh"]
    plate = feature_panel(c, L + 0.18, oy, CW - 0.36, oh, name="Outcome Plate", container=folder.id)
    otag = c.text(xl, oy + (oh - 0.26) / 2, DS_LW - 0.3, 0.26, f"03  ·  {i18n.t('outcome').upper()}", name="Outcome Tag",
                  size=11, font_role="body_semibold", color="FFFFFF", spacing=1.4, fit=False, autofit=False,
                  container=plate.id, balance=False)
    results = []
    if p["n"] == 1:
        o = p["outs"][0]
        vw = _one_line(o["value"], "headline", p["vpt"]) + 0.1
        v = c.text(xt, oy + (oh - p["vh"]) / 2, vw, p["vh"], str(o["value"]), name="Outcome 1 Value", size=p["vpt"],
                   min_size=p["vpt"], font_role="headline", color="FFFFFF", max_lines=1, line_spacing=0.9,
                   autofit=False, balance=False, container=plate.id)
        lab = c.text(xt + vw + 0.4, oy + (oh - p["lab_h"]) / 2, p["lab_w"], p["lab_h"] + 0.06, o.get("label", ""),
                     name="Outcome 1 Label", size=15, min_size=15, color="FFFFFF", max_lines=2, balance=False,
                     container=plate.id)
        results.append((v, lab))
    else:
        ow = p["lab_w"]
        for i, o in enumerate(p["outs"]):
            x = xt + i * (ow + 0.4)
            v = c.text(x, oy + 0.24, ow, p["vh"], str(o["value"]), name=f"Outcome {i + 1} Value", size=p["vpt"],
                       min_size=p["vpt"], font_role="headline", color="FFFFFF", max_lines=1, line_spacing=0.9,
                       autofit=False, balance=False, container=plate.id)
            lab = c.text(x, oy + 0.24 + p["vh"] + 0.08, ow, p["lab_h"] + 0.06, o.get("label", ""),
                         name=f"Outcome {i + 1} Label", size=15, min_size=15, color="FFFFFF", max_lines=2,
                         balance=False, container=plate.id)
            results.append((v, lab))
    # motion: the file lands, its sections are read in turn, the outcome is lit last
    m.add(folder, "float_up", "after", dur=600, offset=0.02, level="subtle")
    m.add(tab, "fade", "with", delay=200, dur=400)
    for i, (rule, lab, txt) in enumerate(secs):
        d = 300 + i * 300
        m.add(rule, "wipe", "with", direction="left", delay=d - 100, dur=500)
        m.add(lab, "fade", "with", delay=d, dur=400)
        m.add(txt, "fade", "with", delay=d + 80, dur=500, level="subtle")
    m.add(plate, "wipe", m.step, direction="left", dur=600, level="subtle")
    m.add(otag, "fade", "with", delay=200, dur=400)
    for i, (v, lab) in enumerate(results):
        m.add(v, "zoom_fade", "with", delay=300 + i * 200, dur=550, scale_from=0.85, level="subtle")
        m.add(lab, "fade", "with", delay=420 + i * 200, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== stat_row: shared
def _stats(spec: dict) -> list[dict]:
    return [s for s in (spec.get("stats") or []) if isinstance(s, dict) and s.get("value") is not None
            and str(s.get("value")).strip()]


def _stats_ok(spec: dict):
    st = _stats(spec)
    return st if 2 <= len(st) <= 4 and len(st) == len(spec.get("stats") or []) else None


# ================================================================== stat_row: tower
TW_GAP = {2: 0.6, 3: 0.42, 4: 0.34}
TW_MIN = 0.08                       # the shortest a column is drawn, so a small number still stands on something
_TW_NUM = re.compile(r"^([$€£¥]?)\s*(\d[\d,]*(?:\.\d+)?|\.\d+)\s*(.*?)\s*$")
_TW_MULT = {"k": 1e3, "m": 1e6, "b": 1e9, "bn": 1e9}


def _tower_values(st: list[dict]) -> list[float] | None:
    """The numbers the columns stand for, or None when they cannot be drawn as heights: each value one number in the
    same unit as the others ('9', '41', '120'; '$140K' and '$1.2M'), none below zero, rising to the last. '38%',
    '11 min' and '4' in one row are three units, and no column height can compare them (the 2.0 review)."""
    out, units = [], set()
    for s in st:
        mt = _TW_NUM.match(plain(str(s["value"])).strip().replace("\u00a0", " "))
        if not mt:
            return None
        x = float(mt.group(2).replace(",", ""))
        suf = mt.group(3).strip().lower()
        if suf in _TW_MULT:
            x, suf = x * _TW_MULT[suf], ""
        units.add((mt.group(1), suf))
        out.append(x)
    if len(units) != 1 or out[-1] <= 0 or any(b < a for a, b in zip(out, out[1:])):
        return None
    return out


def _tower_plan(spec: dict):
    st = _stats_ok(spec)
    if st is None:
        return None
    n = len(st)
    hot = [i for i, s in enumerate(st) if s.get("highlight")]
    if hot and hot != [n - 1]:
        return None                                      # the tallest column is the lit one: only the last can be
    vals = _tower_values(st)
    if vals is None:
        return None                                      # heights are the numbers: one unit, rising to the last
    gap = TW_GAP[n]
    cw = (CW - gap * (n - 1)) / n
    top = max(2.25, _head_end(spec) + 0.32)
    srcs = any(s.get("source") for s in st)
    for vmax, lpt in (((88, 18), (76, 17)) if n == 2 else ((72, 17), (64, 16)) if n == 3 else ((60, 16), (54, 15))) + \
            ((48, 15), (40, 15)):
        sizes = [_fit1(s["value"], "headline", cw - 0.1, vmax, vmax) for s in st]
        if any(x is None for x in sizes):
            continue
        vh = textfit.text_height_pt(1, "headline", vmax, 0.9) / 72
        if max(_nlines(s.get("label", ""), "body", lpt, cw - 0.1) for s in st) > 3:
            continue
        lab_h = max(_h(s.get("label", ""), "body", lpt, cw - 0.1) for s in st)
        foot = 0.2 + lab_h + (0.34 if srcs else 0.0)
        base = FLOOR - foot
        hmax = base - (top + vh + 0.14)
        if hmax < 1.5:
            continue
        hmax = min(hmax, 3.0)
        return {"st": st, "n": n, "gap": gap, "cw": cw, "vpt": vmax, "vh": vh, "lpt": lpt, "lab_h": lab_h,
                "srcs": srcs, "base": base, "hmax": hmax, "top": top, "vals": vals}
    return None


def _pillar(c, x: float, y: float, w: float, h: float, *, name: str, step: float):
    """A quiet column: brand light that is strongest at its top edge and fades toward the baseline, a lit cap on
    top. Later columns in the order glow a little stronger, so the row brightens toward the lit one."""
    col = c.s["brand"]
    a_top = (38 if c.dark else 22) + int(18 * step)
    body = c.shape("round2SameRect", x, y, w, h, name=name, role="diagram", overlap_ok=True, line_raw=NOLINE,
                   adj={"adj1": int(min(0.12, c.radius(0.12)) / min(w, h) * 100000), "adj2": 0},
                   fill_raw=fx.linear([(col, 0, a_top), (col, 100, 4 if c.dark else 3)], 90))
    cap = c.shape("rect", x + 0.02, y, w - 0.04, 0.035, name=f"{name} Cap", role="decor", overlap_ok=True,
                  line_raw=NOLINE,
                  fill_raw=fx.linear([(_lit(c), 0, 20), (_lit(c), 30, 85), (_lit(c), 70, 85), (_lit(c), 100, 20)], 0))
    return body, cap


@form("stat_row", "tower", original="cards", fits=lambda s: _tower_plan(s) is not None)
def stat_row_tower(spec: dict, ctx: Ctx):
    """Each number stands on a column as tall as the number, the columns rising in the order given to the last and
    tallest, which is lit, with the labels under them. For two to four numbers in one unit that build toward the one
    that matters most; numbers in different units, or that do not rise, are dealt another layout."""
    from .signature import feature_panel
    p = _tower_plan(spec)
    if p is None:
        return hand_back("stat_row", spec, ctx, "stat_row 'tower' holds 2-4 numbers in one unit that rise to the last, "
                         "a highlight only on the last, and labels of three lines; drawn as cards")
    rec = ctx.deck.add("stat_row", "Title Only")
    rec.meta["variant"] = "tower"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    st, n, cw, gap, base = p["st"], p["n"], p["cw"], p["gap"], p["base"]
    # the tower stands on the floor of the content area; with room to spare the columns grow (to a cap), they do not
    # float
    shift = max(0.0, (_top(head, spec, gap=0.32) - p["top"]))
    hmax = max(1.5, p["hmax"] - shift)
    top_v = p["vals"][-1]
    baseline = _hairline(c, L, base, CW, name="Tower Baseline", alpha=70)
    made = []
    for i, s in enumerate(st):
        x = L + i * (cw + gap)
        hh = max(TW_MIN, hmax * p["vals"][i] / top_v)          # the column's height is its number, on one scale
        last = i == n - 1
        col, cap = (feature_panel(c, x, base - hh, cw, hh, name=f"Stat {i + 1} Column"), None) if last else \
            _pillar(c, x, base - hh, cw, hh, name=f"Stat {i + 1} Column", step=(i + 1) / n)
        v = c.text(x + 0.04, base - hh - 0.12 - p["vh"], cw - 0.08, p["vh"], str(s["value"]), name=f"Stat {i + 1} Value",
                   size=p["vpt"], min_size=p["vpt"], font_role="headline", color=c.accent_text if last else c.s["text"],
                   number=last, max_lines=1, line_spacing=0.9, anchor="b", autofit=False, balance=False)
        lab = c.text(x + 0.04, base + 0.2, cw - 0.08, p["lab_h"] + 0.06, s.get("label", ""), name=f"Stat {i + 1} Label",
                     size=p["lpt"], min_size=p["lpt"], color=c.s["text"] if last else c.s["text_secondary"], max_lines=3,
                     balance=False)
        src = c.text(x + 0.04, base + 0.2 + p["lab_h"] + 0.1, cw - 0.08, 0.24, s["source"], name=f"Stat {i + 1} Source",
                     size=10.5, min_size=10.5, color=c.s["text_secondary"], max_lines=1, autofit=False,
                     balance=False) if s.get("source") else None
        made.append((col, cap, v, lab, src, last))
    m.add(baseline, "wipe", "after", direction="left", dur=500)
    for i, (col, cap, v, lab, src, last) in enumerate(made):
        trig = m.step if (last and ctx.trigger == "click") else "with"
        d = 0 if trig != "with" else 200 + i * 320
        m.add(col, "wipe", trig, direction="bottom", delay=d, dur=650 if last else 550, level="subtle")
        m.add(cap, "fade", "with", delay=d + 450, dur=300)
        m.add(v, "zoom_fade", "with", delay=d + 380, dur=550, scale_from=0.85, level="subtle")
        m.add(lab, "fade", "with", delay=d + 250, dur=450, level="subtle")
        m.add(src, "fade", "with", delay=d + 350, dur=350)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== stat_row: spotlight
SP_W = 6.85                         # the lit plate
SP_GAP = 0.6                        # between the plate and the quiet column
SP_PAD = 0.46


def _spot_plan(spec: dict):
    st = _stats_ok(spec)
    if st is None:
        return None
    hot = [i for i, s in enumerate(st) if s.get("highlight")]
    if len(hot) > 1:
        return None                                      # one spotlight: a second highlight would go unlit
    star = hot[0] if hot else 0
    rest = [s for i, s in enumerate(st) if i != star]
    k = len(rest)
    top = max(2.25, _head_end(spec) + 0.32)
    H = FLOOR - top
    iw = SP_W - 2 * SP_PAD
    rx = L + SP_W + SP_GAP
    rw = R - rx
    s0 = st[star]
    hi = _fit1(s0["value"], "headline", iw, 160, 84)
    if hi is None:
        return None
    lf = textfit.fit(plain(str(s0.get("label", ""))), "body", iw * 72, 1.15 * 72, 22, 16, 1.15, max_lines=3)
    if not lf.fits or lf.broken_word:
        return None
    lh = lf.height_pt / 72
    vpt = None
    for pt in range(int(hi), 83, -4):                    # as large as the plate's height allows
        vh = textfit.text_height_pt(1, "headline", pt, 0.9) / 72
        need = SP_PAD + vh + 0.22 + 0.05 + 0.22 + lh + (0.36 if s0.get("source") else 0.0) + SP_PAD
        if need <= H:
            vpt = pt
            break
    if vpt is None:
        return None
    row_h = H / k
    rsrc = any(s.get("source") for s in rest)
    # each quiet number over its label; where three rows have no room for that, the label stands beside the number
    for inline in (False, True):
        for qpt, qlpt in (((72, 18), (64, 17)) if k == 1 else ((56, 17), (50, 16)) if k == 2 else ((46, 16), (42, 15))) + \
                ((38, 15), (34, 15)):
            if any(_fit1(s["value"], "headline", rw, qpt, qpt) is None for s in rest):
                continue
            qvh = textfit.text_height_pt(1, "headline", qpt, 0.9) / 72
            qvw = max(_one_line(s["value"], "headline", qpt) for s in rest) + 0.3 if inline else 0.0
            lw = rw - qvw
            if lw < 2.2 or max(_nlines(s.get("label", ""), "body", qlpt, lw) for s in rest) > 3:
                continue
            qlh = max(_h(s.get("label", ""), "body", qlpt, lw) for s in rest)
            words = qlh + (0.3 if rsrc else 0.0)
            rneed = max(qvh, words) if inline else qvh + 0.12 + words
            if rneed <= row_h - 0.24:
                return {"st": st, "star": star, "rest": rest, "k": k, "top": top, "H": H, "iw": iw, "rx": rx,
                        "rw": rw, "vpt": vpt, "vh": vh, "lpt": lf.pt, "lh": lh, "need": need, "qpt": qpt, "qvh": qvh,
                        "qlpt": qlpt, "qlh": qlh, "rneed": rneed, "row_h": row_h, "inline": inline, "qvw": qvw,
                        "lw": lw, "rsrc": rsrc}
    return None


@form("stat_row", "spotlight", original="cards", fits=lambda s: _spot_plan(s) is not None)
def stat_row_spotlight(spec: dict, ctx: Ctx):
    """One number in the spotlight: the highlighted stat (or the first) set very large on a lit plate at the left,
    what it measures under it; the others stacked as a quiet column at the right, parted by hairlines. For a set of
    numbers where one carries the claim and the rest support it."""
    from .signature import feature_panel
    p = _spot_plan(spec)
    if p is None:
        return hand_back("stat_row", spec, ctx, "stat_row 'spotlight' holds 2-4 numbers with at most one highlight, the "
                         "spotlit value at 84pt or more; drawn as cards")
    rec = ctx.deck.add("stat_row", "Title Only")
    rec.meta["variant"] = "spotlight"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    top = _top(head, spec, gap=0.32)
    H = FLOOR - top
    s0 = p["st"][p["star"]]
    # the plate is as tall as the content area; its words sit on its optical centre
    plate = feature_panel(c, L, top, SP_W, H, name="Spotlight Plate")
    x = L + SP_PAD
    yv = top + max(SP_PAD, (H - p["need"]) / 2 + SP_PAD - 0.05)
    v = c.text(x, yv, p["iw"], p["vh"], str(s0["value"]), name="Spotlight Value", size=p["vpt"], min_size=p["vpt"],
               font_role="headline", color="FFFFFF", max_lines=1, line_spacing=0.9, autofit=False, balance=False,
               container=plate.id)
    rule = c.shape("rect", x, yv + p["vh"] + 0.22, 1.1, 0.05, name="Spotlight Rule", role="decor", overlap_ok=True,
                   container=plate.id, line_raw=NOLINE, fill_raw=fx.linear([("FFFFFF", 0, None), ("FFFFFF", 100, 30)], 0))
    ly = yv + p["vh"] + 0.22 + 0.05 + 0.22
    lab = c.text(x, ly, p["iw"], p["lh"] + 0.06, s0.get("label", ""), name="Spotlight Label", size=p["lpt"],
                 min_size=p["lpt"], color="FFFFFF", line_spacing=1.15, max_lines=3, balance=False, container=plate.id)
    src0 = c.text(x, ly + p["lh"] + 0.14, p["iw"], 0.24, s0["source"], name="Spotlight Source", size=11, min_size=10.5,
                  color="FFFFFF", max_lines=1, autofit=False, balance=False,
                  container=plate.id) if s0.get("source") else None
    # the quiet column
    rows = []
    for j, s in enumerate(p["rest"]):
        ry = top + j * p["row_h"]
        rule_j = _hairline(c, p["rx"], ry, p["rw"], name=f"Stat {j + 2} Rule") if j else None
        y = ry + (p["row_h"] - p["rneed"]) / 2
        lh = _h(s.get("label", ""), "body", p["qlpt"], p["lw"])          # this row's own label
        words = lh + (0.3 if s.get("source") else 0.0)
        if p["inline"]:                                   # the words centred on the number beside them
            vy = y + (p["rneed"] - p["qvh"]) / 2
            lx, ly = p["rx"] + p["qvw"], vy + (p["qvh"] - words) / 2
        else:
            vy, lx, ly = y, p["rx"], y + p["qvh"] + 0.12
        qv = c.text(p["rx"], vy, p["rw"] if not p["inline"] else p["qvw"], p["qvh"], str(s["value"]),
                    name=f"Stat {j + 2} Value", size=p["qpt"], min_size=p["qpt"], font_role="headline", max_lines=1,
                    line_spacing=0.9, autofit=False, balance=False)
        ql = c.text(lx, ly, p["lw"], lh + 0.06, s.get("label", ""), name=f"Stat {j + 2} Label",
                    size=p["qlpt"], min_size=p["qlpt"], color=c.s["text_secondary"], max_lines=3, balance=False)
        qs = c.text(lx, ly + lh + 0.06, p["lw"], 0.24, s["source"], name=f"Stat {j + 2} Source",
                    size=10.5, min_size=10.5, color=c.s["text_secondary"], max_lines=1, autofit=False,
                    balance=False) if s.get("source") else None
        rows.append((rule_j, qv, ql, qs))
    m.add(plate, "zoom_fade", "after", dur=650, scale_from=0.94, level="subtle")
    m.add(v, "zoom_fade", "with", delay=250, dur=700, scale_from=0.8, level="subtle")
    m.add(rule, "wipe", "with", direction="left", delay=550, dur=450)
    m.add(lab, "fade", "with", delay=600, dur=450, level="subtle")
    m.add(src0, "fade", "with", delay=700, dur=350)
    for j, (rule_j, qv, ql, qs) in enumerate(rows):
        trig = "after" if j == 0 else "with"
        d = 0 if j == 0 else j * 200
        m.add(rule_j, "wipe", trig, direction="left", delay=d, dur=450)
        m.add(qv, "float_up", trig if rule_j is None else "with", delay=d, dur=500, offset=0.02, level="subtle")
        m.add(ql, "fade", "with", delay=d + 150, dur=420)
        m.add(qs, "fade", "with", delay=d + 250, dur=350)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== big_number: shared
def _bn_top(spec: dict) -> float:
    """Where a big number's content may start: under its headline, or near the top when it has none."""
    if spec.get("headline"):
        return max(2.15, _head_end(spec) + 0.35)
    return 1.35 if spec.get("kicker") else 1.15


def _bn_ok(spec: dict) -> bool:
    return bool(str(spec.get("value") or "").strip()) and bool(str(spec.get("label") or "").strip())


def _no(why: list | None, cause: str):
    """A plan that cannot be made: note the cause it failed on (for the hand-back note) and return None."""
    if why is not None:
        why.append(cause)
    return None


def _one_line_fits(text, pt: float, w: float) -> bool:
    """Whether a value sits on one line of width w at pt by PowerPoint's measure: its advances, the margin that keeps
    it off PowerPoint's breaking point, and a little more. A single word is not wrapped by the fitter, so without
    this a value can measure as fitting with nothing to spare and break in PowerPoint ("99.99" / "%", 2.0)."""
    return _one_line(text, "headline", pt) + 0.05 <= w


# ================================================================== big_number: meter
def _scale(value):
    """The scale a value claims for itself: a percentage (0-100%) or a count of a whole ("9 of 10", "3 in 4", "7/8").
    Returns (fraction, low label, high label, divisions) or None for a value with no scale of its own."""
    v = plain(str(value)).strip()
    mt = re.match(r"^(\d+(?:[.,]\d+)?)\s*%$", v)
    if mt:
        p = float(mt.group(1).replace(",", "."))
        return (p / 100, "0%", "100%", 10) if 0 < p <= 100 else None
    mt = re.match(r"^(\d+)\s*(?:of|in|out of|/)\s*(\d+)$", v, re.I)
    if mt:
        a, b = int(mt.group(1)), int(mt.group(2))
        if 0 < a <= b <= 1000 and b >= 2:
            return a / b, "0", str(b), b if b <= 12 else 10
    return None


MT_TRACK = 0.34                     # the track's height
MT_D = 0.62                         # the Ring that marks the value


def _meter_plan(spec: dict, why: list | None = None):
    if not _bn_ok(spec):
        return _no(why, "it needs a `value` and a `label`")
    sc = _scale(spec["value"])
    if sc is None:
        return _no(why, f"the value '{plain(str(spec['value']))}' is not a percentage or a count of a whole ('9 of 10')")
    top = _bn_top(spec)
    hi = _fit1(spec["value"], "headline", 6.9, 170, 84)
    if hi is None:
        return _no(why, "the value is too wide to set large on one line")
    ctx = []                                           # the context's sizes, largest first: (pt, height)
    if spec.get("context"):
        for cpt_ in (18, 17, 16, 15, 14):
            cf = textfit.fit(plain(str(spec["context"])), "body", 9.4 * 72, 1.05 * 72, cpt_, cpt_, 1.25, max_lines=3)
            if cf.fits and not cf.broken_word:
                ctx.append((cf.pt, cf.height_pt / 72))
        if not ctx:
            return _no(why, "the `context` runs past three lines under the track")
    scale_h = MT_TRACK + 0.12 + 0.12 + 0.3            # track, ticks, scale labels
    room, least, label_short, wide = FLOOR - top, None, False, False
    # the number as large as the room under the headline allows; when even 96pt does not leave room, the stack
    # shortens itself before it gives up: tighter gaps first, then the context a size down, then a smaller number
    tries = [(0.5, 0.45, ctx[:1], 96), (0.35, 0.3, ctx[:1], 96), (0.35, 0.3, ctx[-1:], 96), (0.35, 0.3, ctx[-1:], 84)]
    for gap, cgap, cset, floor_pt in tries:
        cpt, ctx_h = cset[0] if cset else (None, 0.0)
        for vpt in range(int(hi), floor_pt - 1, -6):
            vw = _one_line(spec["value"], "headline", vpt) + 0.1
            vh = textfit.text_height_pt(1, "headline", vpt, 0.9) / 72
            need = vh + gap + scale_h + (cgap + ctx_h if ctx_h else 0.0)
            if need > room:
                least = need if least is None else min(least, need)
                continue
            lx = L + vw + 0.55
            lw = R - lx
            if lw < 3.4:
                wide = True
                continue
            lf = textfit.fit(plain(str(spec["label"])), "headline", lw * 72, min(vh, 1.6) * 72, 30, 20, 1.05,
                             max_lines=3)
            if not lf.fits or lf.broken_word:
                label_short = True
                continue
            return {"sc": sc, "top": top, "vpt": vpt, "vw": vw, "vh": vh, "lx": lx, "lw": lw, "lpt": lf.pt,
                    "lh": lf.height_pt / 72, "ctx_h": ctx_h, "cpt": cpt, "need": need, "gap": gap, "cgap": cgap}
    if label_short:
        return _no(why, "the `label` runs past three lines beside the number")
    if wide:
        return _no(why, "the value is too wide to leave room for the label beside it")
    return _no(why, f"the number, its track{' and the `context`' if ctx else ''} need {least:.2f}in under the headline "
               f"and {room:.2f}in is free: shorten the {'context or the ' if ctx else ''}headline")


@form("big_number", "meter", original="split", fits=lambda s: _meter_plan(s) is not None)
def big_number_meter(spec: dict, ctx: Ctx):
    """The number set large with its supporting line beside it, above a track that shows it against its scale: the
    track fills to the value, a Ring marks where it stops, and the scale's ends are labelled. Dealt only a value
    that carries its own scale, a percentage or a count of a whole ("9 of 10")."""
    why: list = []
    p = _meter_plan(spec, why)
    if p is None:
        return hand_back("big_number", spec, ctx, f"big_number 'meter' cannot hold this slide: {why[0]}; drawn as the "
                         "split layout")
    rec = ctx.deck.add("big_number", "Title Only")
    rec.meta["variant"] = "meter"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    top = max(p["top"], (head.y + head.text_h + 0.35) if head is not None else p["top"])
    lit = _lit(c)
    frac, lo, hi, div = p["sc"]
    y0 = top + max(0.0, (FLOOR - top - p["need"]) / 2 - 0.1)
    val = c.text(L, y0, p["vw"], p["vh"], str(spec["value"]), name="Hero Number", role="title", number=True,
                 size=p["vpt"], min_size=p["vpt"], font_role="headline", color=c.s["accent"], anchor="b",
                 line_spacing=0.9, max_lines=1, autofit=False, balance=False)
    # the supporting line beside the number, its last line on the number's baseline
    base = y0 + p["vh"] * 0.86
    label = c.text(p["lx"], base - p["lh"], p["lw"], p["lh"] + 0.04, spec["label"], name="Number Label", size=p["lpt"],
                   min_size=p["lpt"], font_role="headline", line_spacing=1.05, max_lines=3, anchor="b", balance=False)
    # the track: a groove the length of the scale, filled to the value
    ty = y0 + p["vh"] + p["gap"]
    x0, x1 = L + MT_D / 2, R - MT_D / 2                # the scale runs between the Ring's two extreme positions
    if c.relief:
        track = c.pressed("roundRect", L, ty, CW, MT_TRACK, name="Meter Track", adj={"adj": 50000})
    else:
        track = c.panel(L, ty, CW, MT_TRACK, name="Meter Track", radius=MT_TRACK / 2)
    xv = x0 + frac * (x1 - x0)
    fh = MT_TRACK - 0.12
    fill = c.shape("roundRect", L + 0.06, ty + 0.06, max(fh, xv - MT_D * 0.38 - L - 0.06), fh, name="Meter Fill",
                   role="diagram",
                   overlap_ok=True, adj={"adj": 50000}, line_raw=NOLINE,
                   fill_raw=fx.linear([(c.s["brand"], 0, 70 if c.dark else None), (lit, 100, None)], 0),
                   effects_raw=fx.effects(fx.glow(lit, 6, 30)) if c.dark else fx.effects(fx.shadow("sm", "002C28")))
    ring = c.ring(xv, ty + MT_TRACK / 2, MT_D, name="Meter Mark", color=lit, thickness=0.26, role="diagram")[0]
    # the scale: a tick per division under the track, its two ends named
    ticks = []
    for k in range(div + 1):
        tx = x0 + (x1 - x0) * k / div
        major = k in (0, div) or (div % 2 == 0 and k == div // 2)
        ticks.append(c.shape("rect", tx - 0.008, ty + MT_TRACK + 0.08, 0.016, 0.16 if major else 0.1,
                             name=f"Meter Tick {k}", role="decor", overlap_ok=True, line_raw=NOLINE,
                             fill_raw=fx.linear([(c.s["text_muted"], 0, 80 if major else 55),
                                                 (c.s["text_muted"], 100, 20)], 90)))
    sy = ty + MT_TRACK + 0.3
    cap = c.s["text_secondary"]
    half = MT_D / 2                                    # a scale label is centred on its tick, inside the margins
    lo_t = c.text(x0 - half, sy, 2 * half, 0.26, lo, name="Meter Low", size=12, min_size=12, color=cap, align="ctr",
                  max_lines=1, fit=False, autofit=False, balance=False)
    hi_t = c.text(x1 - half, sy, 2 * half, 0.26, hi, name="Meter High", size=12, min_size=12, color=cap, align="ctr",
                  max_lines=1, fit=False, autofit=False, balance=False)
    ctx_txt = None
    if spec.get("context"):
        ctx_txt = c.text(L, sy + 0.26 + p["cgap"], 9.4, p["ctx_h"] + 0.08, spec["context"], name="Context", size=p["cpt"],
                         min_size=p["cpt"], color=c.s["text_secondary"], line_spacing=1.25, max_lines=3, balance=False)
    src = source_line(rec, spec.get("source"))
    m.add(val, "zoom_fade", "after", dur=850, scale_from=0.85, level="subtle")
    m.add(label, "fade", "with", delay=350, dur=500, level="subtle")
    m.add(track, "fade", "after", dur=400)
    m.stagger(ticks, "fade", first="with", gap=25, dur=250)
    m.add(lo_t, "fade", "with", delay=150, dur=350)
    m.add(hi_t, "fade", "with", delay=200, dur=350)
    m.add(fill, "wipe", "after", direction="left", dur=int(500 + 900 * frac), level="subtle")
    m.add(ring, "zoom_fade", "after", dur=420, scale_from=0.4, level="subtle")
    living.halo(c, m, ring, pad=0.06, delay=300, period=3400)
    m.add(ctx_txt, "fade", "with", delay=250, dur=550)
    m.add(src, "fade", "with", delay=350, dur=400)
    return rec


# ================================================================== big_number: frame
FR_W = 7.3                          # the frame's width when context stands beside it
FR_GAP = 0.6


def _frame_plan(spec: dict, why: list | None = None):
    if not _bn_ok(spec):
        return _no(why, "it needs a `value` and a `label`")
    top = _bn_top(spec)
    side = bool(spec.get("context"))
    fw = FR_W if side else CW
    iw = fw - 1.1
    hi = _fit1(spec["value"], "headline", iw, 180 if side else 200, 96)
    # the whole value, suffix included, on one line by PowerPoint's measure (2.0: "99.99%" measured as fitting a
    # 6.2in frame at 126pt with nothing to spare, and PowerPoint set the "%" on a second line over the headline)
    sizes = [pt for pt in range(int(hi), 95, -6) if _one_line_fits(spec["value"], pt, iw)] if hi is not None else []
    if not sizes:
        return _no(why, f"the value '{plain(str(spec['value']))}' is too wide to sit on one line in the frame at 96pt"
                   + (": shorten it, or leave out the `context` to give the frame the full width" if side else ""))
    lf = textfit.fit(plain(str(spec["label"])), "headline", min(iw, 8.6) * 72, 1.3 * 72, 28 if side else 30, 20, 1.08,
                     max_lines=2)
    if not lf.fits or lf.broken_word:
        return _no(why, "the `label` runs past two lines under the number")
    lh = lf.height_pt / 72
    room = FLOOR - top
    vpt = vh = fh = None
    for pt in sizes:                                   # the number as large as the frame's height allows
        vh = textfit.text_height_pt(1, "headline", pt, 0.9) / 72
        fh = 0.5 + vh + 0.18 + lh + 0.55
        if fh <= room:
            vpt = pt
            break
    if vpt is None:
        return _no(why, f"the frame needs {fh:.2f}in under the headline and {room:.2f}in is free: shorten the headline "
                   "or the label")
    cpt = ch = None
    cw = R - (L + fw + FR_GAP)
    if side:
        cf = textfit.fit(plain(str(spec["context"])), "body", cw * 72, min(fh, room) * 72 - 0.5 * 72, 19, 14, 1.25,
                         max_lines=9)
        if not cf.fits or cf.broken_word:
            return _no(why, "the `context` is too long to stand beside the frame")
        cpt, ch = cf.pt, cf.height_pt / 72
    return {"top": top, "side": side, "fw": fw, "iw": iw, "vpt": vpt, "vh": vh, "lpt": lf.pt, "lh": lh, "fh": fh,
            "cpt": cpt, "ch": ch, "cw": cw}


@form("big_number", "frame", original="split", fits=lambda s: _frame_plan(s) is not None)
def big_number_frame(spec: dict, ctx: Ctx):
    """The number inside a large open frame drawn by four lit corner brackets, as a viewfinder frames what it is
    focused on; the claim sits under the number inside the frame and the supporting text stands at the right. The
    brackets close in on the number as it arrives."""
    why: list = []
    p = _frame_plan(spec, why)
    if p is None:
        return hand_back("big_number", spec, ctx, f"big_number 'frame' cannot hold this slide: {why[0]}; drawn as the "
                         "split layout")
    rec = ctx.deck.add("big_number", "Title Only")
    rec.meta["variant"] = "frame"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    top = max(p["top"], (head.y + head.text_h + 0.35) if head is not None else p["top"])
    room = FLOOR - top
    # the frame takes a little more air than its words need, up to the room there is
    fh = min(room, p["fh"] + min(0.6, max(0.0, room - p["fh"]) * 0.5))
    fy = top + max(0.0, (room - fh) / 2 - 0.05)
    fx0, fx1, fy1 = L, L + p["fw"], fy + fh
    lit = _lit(c)
    arm = min(0.72, fh * 0.2, p["fw"] * 0.1)
    corners = []
    for name, (cx, cy, sx, sy) in (("Top Left", (fx0, fy, 1, 1)), ("Top Right", (fx1, fy, -1, 1)),
                                   ("Bottom Right", (fx1, fy1, -1, -1)), ("Bottom Left", (fx0, fy1, 1, -1))):
        path = living.fillet([(cx, cy + sy * arm), (cx, cy), (cx + sx * arm, cy)], radius=0.1)
        el = living.link(c, path, name=f"Frame {name}", color=lit, width=2.4, reach=5, role="decor")
        corners.append((el, sx, sy))
    inner = fh - 0.5 - 0.55
    vy = fy + 0.5 + max(0.0, (inner - (p["vh"] + 0.18 + p["lh"])) / 2)
    val = c.text(fx0 + 0.55, vy, p["iw"], p["vh"], str(spec["value"]), name="Hero Number", role="title", number=True,
                 size=p["vpt"], min_size=p["vpt"], font_role="headline", color=c.s["accent"], align="ctr", anchor="b",
                 line_spacing=0.9, max_lines=1, autofit=False, balance=False)
    lw = min(p["iw"], 8.6)
    label = c.text(fx0 + (p["fw"] - lw) / 2, vy + p["vh"] + 0.18, lw, p["lh"] + 0.06, spec["label"], name="Number Label",
                   size=p["lpt"], min_size=p["lpt"], font_role="headline", line_spacing=1.08, align="ctr", max_lines=2)
    ctx_txt = rule = None
    if p["side"]:
        cx = fx1 + FR_GAP
        cy = fy + (fh - (p["ch"] + 0.34)) / 2
        rule = _bar(c, cx, cy, 0.9, 0.045, name="Context Rule", color=lit, a1=40)
        ctx_txt = c.text(cx, cy + 0.34, p["cw"], p["ch"] + 0.1, spec["context"], name="Context", size=p["cpt"],
                         min_size=p["cpt"], color=c.s["text_secondary"], line_spacing=1.25, max_lines=9, balance=False)
    src = source_line(rec, spec.get("source"))
    # motion: the brackets close in from outside, the number lands inside them, then the claim and the context
    for j, (el, sx, sy) in enumerate(corners):
        m.add(el, "glide", "after" if j == 0 else "with", dur=700, dx=-sx * 0.3 / 13.333, dy=-sy * 0.3 / 7.5,
              level="subtle")
    m.add(val, "zoom_fade", "with", delay=350, dur=850, scale_from=0.85, level="subtle")
    m.add(label, "fade", "with", delay=750, dur=500, level="subtle")
    m.add(rule, "wipe", "after", direction="left", dur=450)
    m.add(ctx_txt, "fade", "with", delay=150, dur=600)
    m.add(src, "fade", "with", delay=300, dur=400)
    return rec


# ================================================================== samples for the form check
_SRC = "Sample content for the form check"
_LONG_QUOTE = ("I expected the migration to take a year. We moved forty sites in eleven weeks, mostly at lunchtime, and "
               "the only calls we had were from people asking why the video meetings had stopped freezing.")

SAMPLES = {
    ("quote", "bubble"): [
        {"quote": "Nobody in the business noticed the move.", "name": "Sample Speaker"},
        {"quote": "The first week, my team stopped asking which box a rule lived on. *There was one place to look.*",
         "name": "Example Speaker", "role": "Network Operations Lead", "company": "Example Logistics"},
        {"quote": _LONG_QUOTE, "name": "Placeholder Name",
         "role": "Chief Information Officer and Head of Shared Services", "company": "Example Retail Group",
         "source": _SRC},
    ],
    ("quote", "margin"): [
        {"quote": "We switched off the last VPN box on a Tuesday.", "name": "Sample Speaker"},
        {"quote": "Remote staff used to ring us about the VPN every Monday morning. *Those calls have stopped.*",
         "name": "Example Speaker", "role": "Service Desk Manager", "company": "Example Insurance"},
        {"quote": _LONG_QUOTE, "name": "Placeholder Name",
         "role": "Chief Information Officer and Head of Shared Services", "company": "Example Retail Group",
         "source": _SRC},
    ],
    ("case_study", "metrics"): [
        {"headline": "Two numbers the retail team asked about",
         "challenge": "Store firewalls were changed by hand, one region a night.",
         "solution": "One policy now reaches every store when it is saved.",
         "outcomes": [{"value": "40 to 1", "label": "change windows a quarter"},
                      {"value": "2 days", "label": "to open a new store"}]},
        {"headline": "A logistics group put 180 depots on one policy",
         "customer": "Example customer", "industry": "Logistics",
         "challenge": "Each depot had its own firewall and rule set. A change took a fortnight to reach them all.",
         "solution": "Ten depots a week moved onto the platform. The policy was written once, and each old "
                     "appliance was switched off on the day it moved.",
         "outcomes": [{"value": "180", "label": "depots on one rule base"},
                      {"value": "1 day", "label": "for a change to reach every depot"},
                      {"value": "0", "label": "appliances left to patch"}],
         "source": _SRC},
        {"headline": "The security team got its weekends back after the move to one platform",
         "kicker": "Example customer · Healthcare",
         "challenge": "Three consoles showed three partial pictures of each incident.",
         "solution": "Events now arrive as one story per incident, with users and sites attached.",
         "outcomes": [{"value": "3 to 1", "label": "consoles watched by the on-call analyst"},
                      {"value": "12 min", "label": "median time to understand an alert"},
                      {"value": "64%", "label": "fewer night escalations"},
                      {"value": "9 of 9", "label": "hospitals on the same policy"}],
         "source": _SRC},
    ],
    ("case_study", "dossier"): [
        {"headline": "One change window replaced forty", "industry": "Retail",
         "challenge": "Store firewalls were updated by hand, one region at a time, at night.",
         "solution": "A single policy now reaches every store when it is saved.",
         "outcomes": [{"value": "40 to 1", "label": "change windows each quarter"}]},
        {"headline": "A logistics group put 180 depots on one policy",
         "customer": "Example customer", "industry": "Logistics",
         "challenge": "Each depot had its own firewall and rule set. A change took a fortnight to reach them all.",
         "solution": "Ten depots a week moved onto the platform. The policy was written once, and each old "
                     "appliance was switched off on the day it moved.",
         "outcomes": [{"value": "180", "label": "depots on one rule base"},
                      {"value": "1 day", "label": "for a change to reach every depot"}],
         "source": _SRC},
        {"headline": "The security team got its weekends back after the move to one platform",
         "customer": "Example customer", "industry": "Healthcare and life sciences", "kicker": "Customer story",
         "challenge": "Three consoles showed three partial pictures of one incident. Analysts lost the first hour "
                      "of every alert.",
         "solution": "Events now arrive as one story per incident. The on-call analyst reads one page and closes most "
                     "alerts.",
         "outcomes": [{"value": "3 to 1", "label": "consoles to watch"},
                      {"value": "12 min", "label": "to understand an alert"},
                      {"value": "64%", "label": "fewer night escalations"}],
         "source": _SRC},
    ],
    ("stat_row", "tower"): [
        {"headline": "The pilot grew *month by month*",
         "stats": [{"value": "3", "label": "sites in the first month"},
                   {"value": "9", "label": "sites by the end of the pilot"}]},
        {"headline": "From pilot to every branch *in two quarters*", "kicker": "Rollout",
         "stats": [{"value": "9", "label": "pilot sites live in March"},
                   {"value": "41", "label": "branches moved by June"},
                   {"value": "120", "label": "sites and 4,000 users on one policy by September", "highlight": True}],
         "source": _SRC},
        {"headline": "What the first year added up to for the network team",
         "stats": [{"value": "$140K", "label": "saved in the first quarter, most of it on two circuits that ended early",
                    "source": "Finance model, FY26"},
                   {"value": "$410K", "label": "saved by the half year, as the regional firewalls left support",
                    "source": "Finance model, FY26"},
                   {"value": "$760K", "label": "saved by the third quarter, with the old consoles and their training gone",
                    "source": "Finance model, FY26"},
                   {"value": "$1.2M", "label": "saved in year one, before the second wave of sites",
                    "source": "Finance model, FY26", "highlight": True}],
         "source": _SRC},
    ],
    ("stat_row", "spotlight"): [
        {"headline": "The number the board *asked for*",
         "stats": [{"value": "$1.2M", "label": "saved in year one"},
                   {"value": "9 of 9", "label": "pilot sites live on the planned night"}]},
        {"headline": "The pilot paid back *inside the quarter*",
         "stats": [{"value": "38%", "label": "less spent on circuits across the pilot sites"},
                   {"value": "11 min", "label": "to bring a new site online", "highlight": True},
                   {"value": "4", "label": "consoles retired"}]},
        {"headline": "What the first year added up to for the network and security teams", "kicker": "Year one",
         "stats": [{"value": "$1.2M", "label": "saved in year one, before the second wave of sites",
                    "source": "Finance model, FY26", "highlight": True},
                   {"value": "38%", "label": "less spent on circuits across the pilot sites",
                    "source": "Finance model, FY26"},
                   {"value": "11 min", "label": "to bring a new site online, down from three weeks",
                    "source": "Change log"},
                   {"value": "4", "label": "consoles retired", "source": "IT asset register"}],
         "source": _SRC},
    ],
    ("big_number", "meter"): [
        {"headline": "Most traffic *never needed* the data centre", "value": "73%",
         "label": "of traffic already goes to the cloud"},
        {"headline": "Most remote staff are *already on the client*", "value": "9 of 10",
         "label": "remote staff connect through the Cato Client",
         "context": "The last group moves when their laptops are replaced in the spring."},
        {"kicker": "Coverage", "headline": "Most of the estate is behind one policy before the summer",
         "value": "86%", "label": "of sites and users covered by the end of the second wave",
         "context": "The remaining sites are the two data centres and the warehouse in the north. They move in the "
                    "third wave, after the circuit contracts end in August.",
         "source": _SRC},
        # 2.0 trial: a kicker, a three-line context and a count of a whole; the stack shortens itself to hold it
        {"kicker": "The verdict", "headline": "Nothing the team set out to prove *failed*", "value": "5 of 6",
         "label": "success criteria passed",
         "context": "The sixth, the failover test, did not run because its test circuit arrived late. It stays open "
                    "until it runs in a change window with the network lead next month."},
    ],
    ("big_number", "frame"): [
        {"headline": "A new site is *live before lunch*", "value": "11 min", "label": "to bring a new site online"},
        {"headline": "Opening a site *is no longer a project*", "value": "1 day",
         "label": "from delivery to a live branch",
         "context": "The socket arrives configured. Someone on site plugs it in and the policy follows."},
        {"kicker": "Change management", "headline": "A firewall change now reaches every site before lunch",
         "value": "$1.2M", "label": "saved on circuits and renewals in the first year",
         "context": "Most of the saving came from retiring the regional firewalls and the MPLS lines behind them. "
                    "The rest came from the support contracts that ended with them, and from fewer weekend "
                    "change windows for the network team.",
         "source": _SRC},
        # 2.0 trial: a value with its suffix, sized so PowerPoint keeps "99.99%" on one line beside the context
        {"headline": "Downtime stayed at a *tenth* of what the target allows", "value": "99.99%",
         "label": "availability this quarter, against a 99.9% target",
         "context": "Over a quarter, 99.9% leaves room for a little over two hours of downtime. At 99.99% it comes to "
                    "about 13 minutes.", "source": _SRC},
    ],
}
