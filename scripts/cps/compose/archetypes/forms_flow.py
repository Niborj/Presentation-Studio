"""Plug-in forms for lists, tiles, sequences and time (1.26): eight more ways to set four archetypes.

ring_list  ladder     the points as rungs between two lit rails, a numbered Ring where each rung meets the left rail
           columns    the points in two balanced columns of slim cards, a numbered Ring on each
bento      strip      the feature tile a tall lit plate at the left, the other tiles a column of slim rows beside it
           crown      the feature tile a wide lit band across the top, the other tiles an even row beneath
process    chevrons   the steps as interlocking arrow plates in one band, numbers in Rings above, what happens below
           arc        the steps as lit nodes on one rising arc, each dropped to its words on a common line
timeline   stairs     the events as steps rising left to right: the date on the riser, the title on the tread
           ribbon     one folded ribbon across the slide, a dated flag standing off every fold, above and below in turn

Each form plans its layout with one function (`_*_plan`): `fits` asks whether a plan exists, the form draws it, and a
form asked for by name with content it cannot hold hands the slide back to the archetype's original layout.
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from ..glyphs import Pen, glyph, ramp, stroke
from .base import BOTTOM, CW, L, R, Ctx, Motion, diagram_headline, form, frame_motion, hand_back, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
ON_LIT = "FFFFFF"                   # words and marks on a lit feature panel, as the bento sets them
FLOOR = 6.32                        # diagrams end here (the source line is below)
SLIDE_W = 13.333


# ================================================================== shared pieces
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text, role: str, pt: float) -> float:
    return textfit.width_pt(plain(str(text)), role, pt) / 72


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


def _diagram_top(spec: dict) -> float:
    """Where a diagram may start under `diagram_headline`, known before the slide exists (a kicker is assumed)."""
    hl = plain(spec.get("headline") or "")
    one = textfit.fit(hl, "headline", CW * 72, 99 * 72, 30, 24, 1.0, max_lines=1) if hl else None
    return 1.58 if (one is None or (one.fits and len(one.lines) <= 1)) else 2.0


def _poly(pts: list, r: float = 0.05) -> Pen:
    """A closed polygon with softened corners (a plate cut by hand, not a preset)."""
    pen = Pen()
    n = len(pts)
    for i in range(n):
        a, b, d = pts[i - 1], pts[i], pts[(i + 1) % n]
        la = max(1e-6, ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5)
        ld = max(1e-6, ((d[0] - b[0]) ** 2 + (d[1] - b[1]) ** 2) ** 0.5)
        rr = min(r, la / 2.2, ld / 2.2)
        p_in = (b[0] + (a[0] - b[0]) * rr / la, b[1] + (a[1] - b[1]) * rr / la)
        p_out = (b[0] + (d[0] - b[0]) * rr / ld, b[1] + (d[1] - b[1]) * rr / ld)
        pen.move(p_in) if i == 0 else pen.line(p_in)
        pen.cubic((p_in[0] + (b[0] - p_in[0]) * 0.56, p_in[1] + (b[1] - p_in[1]) * 0.56),
                  (p_out[0] + (b[0] - p_out[0]) * 0.56, p_out[1] + (b[1] - p_out[1]) * 0.56), p_out)
    return pen.close()


def _lum(hex_: str) -> float:
    ch = [int(hex_[k:k + 2], 16) / 255 for k in (0, 2, 4)]
    r, g, b = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _tones(c, n: int, hl: int | None = None, rising: bool = False, flat: bool = False) -> list:
    """(fill, ink) for n plates: a green ramp (never a rainbow) with at most one lit. `rising` runs the ramp from
    deep to bright, `flat` keeps one green. On white the unlit plates deepen so the lit one still stands out."""
    if flat:
        cols = [c.s["brand"]] * n
    else:
        # three greens of the palette, Cato Green down to Dark Pine, and only those that stand off this surface. The
        # full ramp ran on to the near-black Forest (a muddy grey column on white) and began with a pale mint on the
        # charcoal and pine surfaces (two pastel plates beside four deep ones) (1.26)
        from ...core import contrast
        steps = [g for g in ("128461", "006F53", "005543") if contrast(g, c.bg_hex) >= 1.45] or ["128461"]
        cols = [steps[min(len(steps) - 1, round(i * (len(steps) - 1) / max(1, n - 1)))] for i in range(n)]
    if rising:
        cols = cols[::-1]
    if hl is not None and 0 <= hl < n:
        if not c.dark:
            cols = [c.accent_text if col == c.s["brand"] else col for col in cols]
        else:                                     # a pale plate (the charcoal ramp starts with one) would compete with the lit one
            cols = [c.s["brand"] if _lum(col) > 0.35 else col for col in cols]
        cols[hl] = _lit(c)
    return [(col, c.ink(col)) for col in cols]


def _plate(c, pen: Pen, *, name: str, color: str, lit: bool = False, fill_raw: str | None = None, lift: bool = True,
           bloom: float = 9):
    """A freeform plate with a shaded fill and a light-catching rim; the lit one glows (a bloom of its own green on
    white, where the surface accent is the brand green itself)."""
    eff = None
    if lit and not c.dark:
        eff = fx.effects(fx.glow(color, bloom, 38), fx.shadow("md", c.s["text"]))
    elif not lit and not lift:
        eff = ""
    return glyph(c, pen, name=name, color=color, cut=None, glow=lit, lift=lift, fill_raw=fill_raw,
                 line_raw=fx.rim_line(c.dark, 0.75), effects_raw=eff)


def _hairline(c, x: float, y: float, length: float, *, name: str, color: str | None = None, alpha: int = 60):
    """A vertical rule that fades out at both ends (never a flat line)."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 22, alpha), (col, 78, alpha), (col, 100, 0)]
    return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 90), line_raw=NOLINE)


def _click(ctx: Ctx) -> bool:
    return ctx.trigger == "click"


# ================================================================== ring_list: shared
def _points(spec: dict):
    items = spec.get("items")
    if not isinstance(items, list):
        return None
    out = []
    for it in items:
        if isinstance(it, str) and it.strip():
            out.append((it, None))
        elif isinstance(it, dict) and it.get("title"):
            out.append((str(it["title"]), str(it["text"]) if it.get("text") else None))
        else:
            return None
    return out


def _side_plan(spec: dict, w: float, room: float):
    """The lead and the callout card beside a list, sized for a column `w` wide; None when they do not fit `room`."""
    lead, callout = spec.get("lead"), spec.get("callout")
    out = {"lead_pt": None, "lead_h": 0.0, "card_h": 0.0, "body_pt": None, "body_h": 0.0, "h": 0.0}
    if callout:
        label = str(callout.get("title") or "")
        if label and textfit.width_pt(label.upper(), "body_semibold", 11, 1.4) / 72 > w - 0.6:
            return None
        for pt in (15, 14, 13, 12):
            body_h = _h(callout["text"], "body", pt, w - 0.6, 1.25)
            card_h = 0.28 + (0.4 if label else 0.0) + body_h + 0.3
            if card_h <= room - (0.95 if lead else 0.0):
                break
        else:
            return None
        out.update(card_h=card_h, body_pt=pt, body_h=body_h)
    if lead:
        left = room - (out["card_h"] + 0.34 if callout else 0.0)
        pt = _size([lead], "body", w, left, 18, 14, 1.3)
        if pt is None:
            return None
        out.update(lead_pt=pt, lead_h=_h(lead, "body", pt, w, 1.3))
    out["h"] = out["lead_h"] + (0.34 if lead and callout else 0.0) + out["card_h"]
    return out


def _draw_side(c, m, ctx: Ctx, spec: dict, sp: dict, x: float, y: float, w: float) -> None:
    lead, callout = spec.get("lead"), spec.get("callout")
    if lead:
        lt = c.text(x, y, w, sp["lead_h"] + 0.06, lead, name="Lead", size=sp["lead_pt"], min_size=sp["lead_pt"],
                    color=c.s["text_secondary"], line_spacing=1.3, balance=False)
        m.add(lt, "fade", "with", delay=300, dur=600, level="subtle")
        y += sp["lead_h"] + 0.34
    if callout:
        label = str(callout.get("title") or "")
        card = c.panel(x, y, w, sp["card_h"], name="Callout Card", radius=0.14)
        ct = c.text(x + 0.3, y + 0.28, w - 0.6, 0.24, label.upper(), name="Callout Title", size=11,
                    font_role="body_semibold", color=c.accent_text, spacing=1.4, max_lines=1, fit=False, autofit=False,
                    container=card.id) if label else None
        cb = c.text(x + 0.3, y + 0.28 + (0.4 if label else 0.0), w - 0.6, sp["body_h"] + 0.06, callout["text"],
                    name="Callout Text", size=sp["body_pt"], min_size=sp["body_pt"], color=c.s["text"], line_spacing=1.25,
                    container=card.id, balance=False)
        m.add(card, "float_up", m.step if _click(ctx) else "after", dur=550, offset=0.02, level="subtle")
        m.stagger([ct, cb], "fade", first="with", gap=100, dur=450, level="subtle")


def _list_ok(spec: dict):
    lead, callout = spec.get("lead"), spec.get("callout")
    if lead is not None and not (isinstance(lead, str) and lead.strip()):
        return False
    return callout is None or (isinstance(callout, dict) and bool(callout.get("text")))


# ================================================================== ring_list: ladder
def _ladder_plan(spec: dict):
    pts = _points(spec)
    if not pts or not 3 <= len(pts) <= 6 or not _list_ok(spec):
        return None
    n = len(pts)
    # A rung holds a point and its detail. Points with nothing under them left a narrow ladder in the middle of the
    # slide, its rungs running from the last word to an empty rail (the 2.0 review): such a list is a rail's.
    if any(not d for _, d in pts):
        return None
    side = bool(spec.get("lead") or spec.get("callout"))
    detail = True
    top = _diagram_top(spec) + 0.3
    room = FLOOR - top
    sizes = (26, 24, 22, 20, 18, 16) if n <= 4 else (21, 19, 17, 16)
    rings = (0.64, 0.56) if n <= 4 else ((0.56, 0.5) if n == 5 else (0.52, 0.48))
    for ring_d, hi in [(d_, h_) for d_ in rings for h_ in sizes]:       # the larger Ring first, then the smaller
        indent = ring_d / 2 + 0.3
        cap = ring_d / 2 + 0.07 + 0.2             # the rails run on past the first and last rung
        if not side:
            # with nothing beside it the ladder takes the whole width, from the headline's margin to the right one:
            # the point stands on its rung at the left and its detail stands on the same rung at the right
            inner = CW - ring_d / 2 - indent - 0.3
            tw = inner * 0.44
            dx, dw = tw + 0.45, inner - tw - 0.45
            t_pt = _size([t for t, _ in pts], "headline", tw, 1.0, hi, 16, 1.0, 1)
            for lines in (2, 1):                  # the larger detail on two lines where the list has the room for it
                d_pt = _size([d for _, d in pts], "body", dw, 0.62, 17, 12, 1.15, lines)
                if t_pt is None or d_pt is None:
                    continue
                above = max(max(_h(t, "headline", t_pt, tw, 1.0) for t, _ in pts),
                            max(_h(d, "body", d_pt, dw) for _, d in pts)) + 0.11
                up = max(above, ring_d + 0.2)     # the Ring stands on its rung too, the rails running on past it
                ends = up + cap
                pitch_min = max(ring_d + 0.16, above + 0.16)
                if ends + (n - 1) * pitch_min > room:
                    continue
                return {"pts": pts, "n": n, "ring_d": ring_d, "indent": indent, "tw": tw, "t_pt": t_pt, "d_pt": d_pt,
                        "above": above, "below": 0.0, "cap": cap, "up": up, "ends": ends, "width": CW, "top": top,
                        "side": None, "detail": True, "wide": (dx, dw),
                        "pitch": max(pitch_min, min(1.25 if n <= 4 else 1.0, (room - ends) / (n - 1)))}
            continue
        if side:
            tw = 5.5
        else:
            natural = max(_one_line(t, "headline", hi) for t, _ in pts)
            if detail:
                natural = max(natural, min(7.4, max(_one_line(d, "body", 14) for _, d in pts if d)))
            tw = min(9.0, max(5.6, natural + 0.2))
        t_pt = _size([t for t, _ in pts], "headline", tw, 1.0, hi, 16, 1.0, 1 if detail else 2)
        d_pt = _size([d for _, d in pts], "body", tw, 0.62, 14, 12, 1.15, 2)
        if t_pt is None or d_pt is None:
            continue
        above = max(_h(t, "headline", t_pt, tw, 1.0) for t, _ in pts) + 0.11
        below = (max(_h(d, "body", d_pt, tw) for _, d in pts if d) + 0.11) if detail else 0.0
        if not detail:
            # points with no detail stand level with their Ring, half above the rung's line and half below it
            above = below = (above - 0.11) / 2 + 0.06
        # with a detail under it the Ring stands on its rung beside its point (the 2.0 review: centred on the rung, it
        # read against the row below as much as its own); alone, both are centred on the rung
        up = max(above, ring_d + 0.2) if detail else max(above, cap)
        ends = up + max(below, cap)
        pitch_min = max(ring_d + 0.16, (max(above, ring_d + 0.04) if detail else above) + below + 0.14)
        if ends + (n - 1) * pitch_min > room:
            continue
        pitch = max(pitch_min, min(1.2 if n <= 4 else 0.95, (room - ends) / (n - 1)))
        width = ring_d / 2 + indent + tw + 0.3   # from the Ring's left edge to the right rail
        sp = None
        if side:
            sp = _side_plan(spec, R - (L + width + 0.55), room - 0.1)
            if sp is None:
                continue
        return {"pts": pts, "n": n, "ring_d": ring_d, "indent": indent, "tw": tw, "t_pt": t_pt, "d_pt": d_pt,
                "above": above, "below": below, "cap": cap, "up": up, "pitch": pitch, "ends": ends, "width": width,
                "top": top, "side": sp, "detail": detail}
    return None


@form("ring_list", "ladder", original="rail", fits=lambda s: _ladder_plan(s) is not None)
def ring_list_ladder(spec: dict, ctx: Ctx):
    """The points as the rungs of a ladder: two lit rails, a numbered Ring where each rung meets the left rail, the
    Ring and the point standing on their rung. With a lead or a callout card beside it the detail hangs under the rung; alone, the
    ladder takes the full width and the detail stands on the same rung at the right. Light climbs both rails. Every
    point carries a line of detail."""
    plan = _ladder_plan(spec)
    if plan is None:
        return hand_back("ring_list", spec, ctx, "ring_list 'ladder' holds 3-6 points, each with a line of detail and "
                         "short enough to stand on a rung; drawn as a rail")
    rec = ctx.deck.add("ring_list", "Title Only")
    rec.meta["variant"] = "ladder"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    pts, n, d, tw, pitch = (plan[k] for k in ("pts", "n", "ring_d", "tw", "pitch"))
    above, below, cap = plan["above"], plan["below"], plan["cap"]
    y_top = min(top + 0.3, plan["top"])
    total = plan["ends"] + (n - 1) * pitch
    y0 = y_top + (FLOOR - y_top - total) * 0.42
    up = plan["up"]
    ry = [y0 + up + i * pitch for i in range(n)]
    x_left = L                                    # the block starts where the headline does (the 2.0 review)
    wide = plan.get("wide")
    xl = x_left + d / 2
    tx = xl + plan["indent"]
    xr = R if wide else tx + tw + 0.3
    rail_top, rail_bot = ry[0] - up, ry[-1] + cap
    lit = c.s["accent"]
    stand = plan["detail"]                       # each Ring stands on its rung, its middle level with its point
    cys = [y - d / 2 if stand else y for y in ry]
    # the rails: the right one runs whole, the left one stops at every Ring (a Ring's hole stays clear for its number)
    reach = d / 2 + 0.07
    marks = [rail_bot] + [v for y, cy in zip(reversed(ry), reversed(cys)) for v in ((y if stand else cy + reach),
                                                                                      cy - reach)] + [rail_top]
    left = [living.Path.line((xl, marks[k]), (xl, marks[k + 1])) for k in range(0, len(marks), 2)]
    right = living.Path.line((xr, rail_bot), (xr, rail_top))
    right_el = living.link(c, right, name="Right Rail", color=lit, width=1.6)
    left_els = [living.link(c, p, name=f"Left Rail {k + 1}", color=lit, width=1.6) for k, p in enumerate(left)]
    # with a detail under it, a point stands on its rung. A point alone used to stand on the rung too, an inch above
    # its own Ring; now it sits level with the Ring and the rung runs on from its last word to the far rail (1.26)
    starts = [xl if plan["detail"] else
              tx + min(tw, _one_line(t_, "headline", plan["t_pt"])) + 0.22 for t_, _ in pts]
    rungs = [living.link(c, living.Path.line((starts[i], y), (xr, y)), name=f"Item {i + 1} Rung", color=c.s["brand"],
                         width=1.0, lit=False, alpha=80) if xr - starts[i] >= 0.35 else None for i, y in enumerate(ry)]
    rise = 260 + 170 * n
    m.add(right_el, "wipe", "after", direction="bottom", dur=rise)
    for k, el in enumerate(left_els):
        m.add(el, "wipe", "with", direction="bottom", delay=int(rise * k / len(left_els)), dur=max(160, rise // len(left_els)))
    for i, (title, detail) in enumerate(pts):
        y = ry[i]
        ring = c.ring(xl, cys[i], d, name=f"Item {i + 1} Ring", color=lit, thickness=0.15, role="diagram")[0]
        num = c.text(xl - d / 2, cys[i] - 0.17, d, 0.34, f"{i + 1:02d}", name=f"Point {i + 1} Number",
                     size=13 if d >= 0.6 else (12 if d >= 0.52 else 11),
                     font_role="body_bold", color=c.s["text"], align="ctr", anchor="ctr", fit=False, autofit=False,
                     container=ring.id)
        th = _h(title, "headline", plan["t_pt"], tw, 1.0)
        t = c.text(tx, (y - 0.11 - th - 0.02) if plan["detail"] else (y - th / 2 - 0.01), tw, th + 0.02, title,
                   name=f"Item {i + 1} Title", size=plan["t_pt"], min_size=plan["t_pt"], font_role="headline",
                   anchor="b" if plan["detail"] else "ctr", max_lines=1 if plan["detail"] else 2, line_spacing=1.0,
                   balance=False)
        if wide and detail:
            dh = _h(detail, "body", plan["d_pt"], wide[1])
            dt = c.text(tx + wide[0], y - 0.11 - dh - 0.03, wide[1], dh + 0.03, detail, name=f"Item {i + 1} Text",
                        size=plan["d_pt"], min_size=plan["d_pt"], color=c.s["text_secondary"], max_lines=2, anchor="b",
                        balance=False)
        else:
            dt = c.text(tx, y + 0.11, tw, _h(detail, "body", plan["d_pt"], tw) + 0.03, detail, name=f"Item {i + 1} Text",
                        size=plan["d_pt"], min_size=plan["d_pt"], color=c.s["text_secondary"], max_lines=2,
                        balance=False) if detail else None
        trig = m.step if (_click(ctx) and i) else "with"
        dl = 0 if trig != "with" else 200 + i * 320
        m.add(ring, "wheel", trig, delay=dl, dur=600, level="subtle")
        m.add(num, "fade", "with", delay=dl + 250, dur=300, level="subtle")
        m.add(rungs[i], "wipe", "with", direction="left", delay=dl + 120, dur=450)
        m.add(t, "rise_word" if m.on("standard") else "fade", "with", delay=dl + 200, dur=420, word_gap_pct=12, level="subtle")
        m.add(dt, "fade", "with", delay=dl + 380, dur=400)
    if plan["side"]:
        _draw_side(c, m, ctx, spec, plan["side"], x_left + plan["width"] + 0.55, ry[0] - max(above, cap) + 0.04,
                   R - (x_left + plan["width"] + 0.55))
    # light climbs: one run up the right rail, and a relay up the left one from Ring to Ring
    living.packets(c, m, right, name="Right Rail Light", size=0.11, tail=2, speed=1.5, rest=1500, t0=0.36, delay=500)
    hop, between = 900, left[1:-1]               # the stubs past the end Rings stay dark
    for k, p in enumerate(between):
        living.packets(c, m, p, name=f"Left Rail Light {k + 1}", delay=900 + hop * k, speed=p.length() / (hop / 1000),
                       rest=hop * (len(between) - 1) + 700, count=1, size=0.1, t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== ring_list: columns
def _columns_plan(spec: dict):
    pts = _points(spec)
    if not pts or not 4 <= len(pts) <= 6 or not _list_ok(spec) or spec.get("callout"):
        return None
    n = len(pts)
    lead = spec.get("lead")
    rows = (n + 1) // 2
    gap, gv = 0.22, 0.16
    cw = (CW - gap) / 2
    ring_d, pad = (0.6 if rows == 2 else 0.52), 0.28
    off = pad + ring_d + 0.26
    tw = cw - off - pad
    detail = any(d for _, d in pts)
    top = _diagram_top(spec) + 0.3
    room = FLOOR - top
    lead_pt = lead_h = None
    if lead:
        lead_pt = _size([lead], "body", 9.6, 0.85, 18, 14, 1.3, 2)
        if lead_pt is None:
            return None
        lead_h = _h(lead, "body", lead_pt, 9.6, 1.3)
        room -= lead_h + 0.3
    sizes = ((21, 14), (19, 13.5), (18, 13), (17, 12.5), (16, 12))
    for hi, d_hi in ((((24, 16), (22, 15)) if rows == 2 else ()) + sizes):
        t_pt = _size([t for t, _ in pts], "headline", tw, 0.9, hi, hi, 1.0, 1 if detail else 2)
        d_pt = _size([d for _, d in pts], "body", tw, 0.7, d_hi, d_hi, 1.15, 2)
        if t_pt is None or d_pt is None:
            continue
        blocks = [_h(t, "headline", t_pt, tw, 1.0) + ((0.06 + _h(d, "body", d_pt, tw)) if d else 0.0) for t, d in pts]
        ch = max(max(blocks) + 0.4, ring_d + 0.36, 0.92)
        if rows * ch + (rows - 1) * gv > room:
            continue
        ch = min(1.5 if rows == 2 else 1.3, (room - (rows - 1) * gv) / rows) if ch < 1.3 else ch
        ch = max(ch, max(blocks) + 0.4, ring_d + 0.36)
        return {"pts": pts, "n": n, "rows": rows, "gap": gap, "gv": gv, "cw": cw, "ring_d": ring_d, "pad": pad,
                "off": off, "tw": tw, "t_pt": t_pt, "d_pt": d_pt, "ch": ch, "blocks": blocks, "top": top,
                "lead_pt": lead_pt, "lead_h": lead_h, "detail": detail}
    return None


@form("ring_list", "columns", original="rail", fits=lambda s: _columns_plan(s) is not None)
def ring_list_columns(spec: dict, ctx: Ctx):
    """Four to six points in two balanced columns of slim cards, read down the first column and then the second. Each
    card carries a numbered Ring; with five points the second column's two cards sit half a row down, between the
    first column's three, so every card is the same size."""
    plan = _columns_plan(spec)
    if plan is None:
        return hand_back("ring_list", spec, ctx, "ring_list 'columns' holds 4-6 short points and no callout; drawn as a rail")
    rec = ctx.deck.add("ring_list", "Title Only")
    rec.meta["variant"] = "columns"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    pts, n, rows, cw, ch, gv = (plan[k] for k in ("pts", "n", "rows", "cw", "ch", "gv"))
    d, pad, off, tw = plan["ring_d"], plan["pad"], plan["off"], plan["tw"]
    y_top = min(top + 0.3, plan["top"])
    block = rows * ch + (rows - 1) * gv
    lead_block = (plan["lead_h"] + 0.3) if plan["lead_h"] else 0.0
    y0 = y_top + (FLOOR - y_top - block - lead_block) * 0.4
    lead = None
    if plan["lead_h"]:
        lead = c.text(L, y0, 9.6, plan["lead_h"] + 0.05, spec["lead"], name="Lead", size=plan["lead_pt"], min_size=plan["lead_pt"],
                      color=c.s["text_secondary"], line_spacing=1.3, max_lines=2, balance=False)
        y0 += lead_block
    m.add(lead, "fade", "after", dur=500, level="subtle")
    right_n = n - rows
    # every card is one size. The shorter column used to stretch its two cards to the height of the other three, which
    # read as two layouts side by side; now it stands half a row down, like bricks (1.26)
    drop = (block - (right_n * ch + (right_n - 1) * gv)) / 2
    lit = c.s["accent"]
    for k, (title, detail) in enumerate(pts):
        col, row = (0, k) if k < rows else (1, k - rows)
        h = ch
        x = L + col * (cw + plan["gap"])
        y = y0 + row * (h + gv) + (drop if col else 0.0)
        card = c.panel(x, y, cw, h, name=f"Item {k + 1} Card")
        cx, cy = x + pad + d / 2, y + h / 2
        ring = c.ring(cx, cy, d, name=f"Item {k + 1} Ring", color=lit, thickness=0.15, role="diagram")[0]
        ring.container = card.id
        num = c.text(cx - d / 2, cy - 0.16, d, 0.32, f"{k + 1:02d}", name=f"Point {k + 1} Number", size=13 if d >= 0.6 else 11.5,
                     font_role="body_bold", color=c.s["text"], align="ctr", anchor="ctr", fit=False, autofit=False,
                     container=card.id)
        th = _h(title, "headline", plan["t_pt"], tw, 1.0)
        by = y + (h - plan["blocks"][k]) / 2
        t = c.text(x + off, by, tw, th + 0.02, title, name=f"Item {k + 1} Title", size=plan["t_pt"], min_size=plan["t_pt"],
                   font_role="headline", max_lines=1 if plan["detail"] else 2, line_spacing=1.0, container=card.id,
                   balance=False)
        dt = c.text(x + off, by + th + 0.06, tw, _h(detail, "body", plan["d_pt"], tw) + 0.03, detail,
                    name=f"Item {k + 1} Text", size=plan["d_pt"], min_size=plan["d_pt"], color=c.s["text_secondary"],
                    max_lines=2, container=card.id, balance=False) if detail else None
        trig = "after" if k == 0 else (m.step if _click(ctx) else "with")
        dl = 0 if trig != "with" else k * 240
        m.add(card, "float_up", trig, delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(ring, "wheel", "with", delay=dl + 120, dur=600, level="subtle")
        m.add(num, "fade", "with", delay=dl + 320, dur=300, level="subtle")
        m.add(t, "rise_word" if m.on("standard") else "fade", "with", delay=dl + 200, dur=420, word_gap_pct=12, level="subtle")
        m.add(dt, "fade", "with", delay=dl + 360, dur=400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== bento: shared
B_TOP = 2.25


def _tiles(spec: dict, lo: int, hi: int):
    tiles = spec.get("tiles")
    if not isinstance(tiles, list) or not lo <= len(tiles) <= hi:
        return None
    if any(not isinstance(t, dict) or not t.get("title") for t in tiles):
        return None
    feat = next((i for i, t in enumerate(tiles) if t.get("feature")), 0)
    return [tiles[feat]] + [t for i, t in enumerate(tiles) if i != feat]      # the feature leads, as in the mosaic


def _val(t: dict) -> str | None:
    return str(t["value"]) if t.get("value") not in (None, "") else None


def _tile_ring(c, m, cx: float, cy: float, d: float, plate, delay: int):
    ring = c.ring(cx, cy, d, name="Tile Ring", color=c.s["accent"] if c.dark else ON_LIT, alpha=26, role="decor")[0]
    ring.container = plate.id
    m.add(ring, "wheel", "with", delay=delay, dur=1200)
    return ring


# ================================================================== bento: strip
def _strip_plan(spec: dict):
    tiles = _tiles(spec, 3, 6)
    if tiles is None:
        return None
    f, rest = tiles[0], tiles[1:]
    k = len(rest)
    H = BOTTOM - B_TOP
    fw, gap, pad_f = 4.25, 0.2, 0.34
    fiw = fw - 2 * pad_f
    # the lit plate: icon or number, title and words stacked from its foot
    f_icon = bool(f.get("icon")) and not _val(f)
    fv_pt = None
    if _val(f):
        fv_pt = _size([_val(f)], "headline", fiw, 1.5, 84, 44, 0.9, 1)
        if fv_pt is None:
            return None
    fplan = None
    for t_pt, b_pt in ((30, 17), (28, 16), (26, 15), (24, 14), (22, 13)):
        if _size([f["title"]], "headline", fiw, 1.7, t_pt, t_pt, 1.0, 3) is None:
            continue
        th = _h(f["title"], "headline", t_pt, fiw, 1.0)
        bh = _h(f["text"], "body", b_pt, fiw, 1.2) if f.get("text") else 0.0
        vh = fv_pt * 1.2 * 0.9 / 72 if fv_pt else 0.0
        stack = vh + (0.04 if vh else 0.0) + th + ((0.12 + bh) if bh else 0.0)
        if stack + (0.82 if f_icon else 0.0) <= H - 2 * pad_f:
            fplan = {"t_pt": t_pt, "b_pt": b_pt, "th": th, "bh": bh, "vh": vh, "v_pt": fv_pt, "stack": stack}
            break
    if fplan is None:
        return None
    # the rows: a number or an icon leads, the words beside it
    gv = 0.16 if k >= 4 else 0.2
    rh = (H - (k - 1) * gv) / k
    pad = 0.3
    rx = L + fw + gap
    vals = [_val(t) for t in rest if _val(t)]
    marks = any(t.get("icon") for t in rest)
    v_pt, zone = None, 0.0
    if vals:
        v_pt = _size(vals, "headline", 2.3, rh - 0.2, 54 if rh >= 1.7 else (44 if rh >= 1.3 else (36 if rh >= 0.9 else 28)),
                     22, 0.9, 1)
        if v_pt is None:
            return None
        zone = max(1.0, max(_one_line(v, "headline", v_pt) for v in vals) + 0.1)
    elif marks:
        zone = min(0.52, rh - 0.3)
    tx = rx + pad + zone + (0.3 if zone else 0.0)
    tw = R - pad - tx
    sizes = ((19, 14), (18, 13.5), (17, 13), (16, 12.5), (15, 12))
    if rh >= 1.7:
        sizes = ((24, 16), (22, 15), (20, 14.5)) + sizes
    elif rh >= 1.2:
        sizes = ((21, 15),) + sizes
    out = {"tiles": tiles, "k": k, "H": H, "fw": fw, "gap": gap, "pad_f": pad_f, "fiw": fiw, "f": fplan,
           "f_icon": f_icon, "gv": gv, "rh": rh, "pad": pad, "rx": rx, "v_pt": v_pt, "zone": zone, "tx": tx, "tw": tw}
    role = lambda t: "body_semibold" if _val(t) else "headline"  # noqa: E731
    for t_pt, b_pt in sizes:                      # the title over its words
        rows = []
        for t in rest:
            if _size([t["title"]], role(t), tw, rh, t_pt, t_pt, 1.05, 1 if t.get("text") else 2) is None:
                break
            th = _h(t["title"], role(t), t_pt, tw, 1.05)
            bh = _h(t["text"], "body", b_pt, tw, 1.2) if t.get("text") else 0.0
            if th + ((0.05 + bh) if bh else 0.0) > rh - 0.3:
                break
            rows.append((role(t), th, bh))
        if len(rows) == k:
            return {**out, "t_pt": t_pt, "b_pt": b_pt, "rows": rows, "tcol": 0.0}
    for t_pt, b_pt in sizes:                      # rows too slim to stack: the title and its words share one line
        tcol = max(_one_line(t["title"], role(t), t_pt) for t in rest if t.get("text")) + 0.34
        if tcol > tw * 0.46:
            continue
        rows = []
        for t in rest:
            w_t = (tcol - 0.3) if t.get("text") else tw
            if _size([t["title"]], role(t), w_t + 0.02, rh, t_pt, t_pt, 1.05, 1) is None or \
                    _size([t.get("text")], "body", tw - tcol, rh - 0.24, b_pt, b_pt, 1.2, 2) is None:
                break
            rows.append((role(t), _h(t["title"], role(t), t_pt, w_t + 0.02, 1.05),
                         _h(t["text"], "body", b_pt, tw - tcol, 1.2) if t.get("text") else 0.0))
        if len(rows) == k and all(th <= rh - 0.24 for _, th, _ in rows):
            return {**out, "t_pt": t_pt, "b_pt": b_pt, "rows": rows, "tcol": tcol}
    return None


def _feature_stack(c, m, f: dict, fp: dict, plate, x: float, w: float, foot: float, dl: int) -> float:
    """Words on the lit plate, stacked up from `foot`: body, title, number. Returns where the stack begins."""
    els = []
    y = foot
    if fp["bh"]:
        y -= fp["bh"]
        els.append(c.text(x, y, w, fp["bh"] + 0.03, f["text"], name="Tile 1 Text", size=fp["b_pt"], min_size=fp["b_pt"],
                          color=ON_LIT, line_spacing=1.2, container=plate.id, balance=False))
        y -= 0.12
    y -= fp["th"]
    els.append(c.text(x, y, w, fp["th"] + 0.03, f["title"], name="Tile 1 Title", size=fp["t_pt"], min_size=fp["t_pt"],
                      font_role="headline", color=ON_LIT, max_lines=3, line_spacing=1.0, accent=c.s["accent"] if c.dark else None,
                      container=plate.id, balance=False))
    if fp["vh"]:
        y -= 0.04 + fp["vh"]
        els.append(c.text(x, y, w, fp["vh"] + 0.02, _val(f), name="Tile 1 Value", size=fp["v_pt"], min_size=fp["v_pt"],
                          font_role="headline", color=ON_LIT, max_lines=1, autofit=False, line_spacing=0.9,
                          container=plate.id, balance=False))
    for j, e in enumerate(reversed(els)):
        m.add(e, "fade", "with", delay=dl + 200 + j * 70, dur=450, level="subtle")
    return y


@form("bento", "strip", original="mosaic", fits=lambda s: _strip_plan(s) is not None)
def bento_strip(spec: dict, ctx: Ctx):
    """The feature tile stands as one tall lit plate at the left; the other tiles run beside it as slim rows, each led
    by its number or icon. For an overview with one thing that matters most and two to five facts that back it."""
    from .diagrams import _icon_or_none
    from .signature import feature_panel
    plan = _strip_plan(spec)
    if plan is None:
        return hand_back("bento", spec, ctx, "bento 'strip' holds 3-6 tiles whose words fit a slim row; drawn as a mosaic")
    rec = ctx.deck.add("bento", "Title Only")
    rec.meta["variant"] = "strip"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    tiles, fp = plan["tiles"], plan["f"]
    f, rest = tiles[0], tiles[1:]
    H, fw, pad_f, fiw = plan["H"], plan["fw"], plan["pad_f"], plan["fiw"]
    plate = feature_panel(c, L, B_TOP, fw, H, name="Tile 1")
    m.add(plate, "zoom_fade", "after", dur=650, scale_from=0.94, level="subtle")
    if plan["f_icon"]:
        icon = _icon_or_none(c, f["icon"], L + pad_f, B_TOP + pad_f, 0.62, f["title"], "Tile 1 Icon", container=plate.id,
                             variant="green")
        m.add(icon, "fade", "with", delay=200, dur=450, level="subtle")
    stack_top = _feature_stack(c, m, f, fp, plate, L + pad_f, fiw, B_TOP + H - pad_f, 0)
    d = min(1.5, stack_top - (B_TOP + pad_f) - 0.14)
    if d >= 0.55:
        _tile_ring(c, m, L + fw - pad_f - d / 2, B_TOP + pad_f + d / 2, d, plate, 350)
    rh, gv, pad, rx, zone, tx, tw = (plan[k] for k in ("rh", "gv", "pad", "rx", "zone", "tx", "tw"))
    for j, (t, (role, th, bh)) in enumerate(zip(rest, plan["rows"])):
        i = j + 2
        y = B_TOP + j * (rh + gv)
        dl = (j + 1) * 110
        tile = c.panel(rx, y, R - rx, rh, name=f"Tile {i}")
        m.add(tile, "float_up", "with", delay=dl, dur=650, offset=0.02, level="subtle")
        els = []
        if _val(t):
            els.append(c.text(rx + pad, y + 0.1, zone, rh - 0.2, _val(t), name=f"Tile {i} Value", size=plan["v_pt"],
                              min_size=plan["v_pt"], font_role="headline", color=c.s["accent"], number=True, max_lines=1,
                              autofit=False, line_spacing=0.9, anchor="ctr", container=tile.id, balance=False))
        elif zone:
            s_ = min(0.5, zone, rh - 0.3)
            # beside rows that name an icon, a row that names none is given the one its title finds: a solid Ring
            # among icons read as a different kind of mark (the 2.0 review)
            q = t.get("icon") or (t["title"] if any(o.get("icon") for o in rest) else None)
            icon = _icon_or_none(c, q, rx + pad, y + (rh - s_) / 2, s_, t["title"], f"Tile {i} Icon", container=tile.id)
            if icon is None:                      # a row with neither keeps the column: a small Ring holds its place
                icon = c.ring(rx + pad + 0.17, y + rh / 2, 0.34, name=f"Tile {i} Ring", color=_lit(c), thickness=0.2,
                              role="decor")[0]
                icon.container = tile.id
            els.append(icon)
        if zone:
            rule = _hairline(c, tx - 0.15, y + 0.16, rh - 0.32, name=f"Tile {i} Rule")
            rule.container = tile.id
            m.add(rule, "fade", "with", delay=dl + 200, dur=400)
        tcol = plan["tcol"]
        if tcol:                                  # one line: the title, then its words
            els.append(c.text(tx, y + (rh - th) / 2, (tcol - 0.28) if bh else tw, th + 0.02, t["title"], name=f"Tile {i} Title",
                              size=plan["t_pt"], min_size=plan["t_pt"], font_role=role, max_lines=1, line_spacing=1.05,
                              container=tile.id, balance=False))
            if bh:
                els.append(c.text(tx + tcol, y + (rh - bh) / 2, tw - tcol, bh + 0.03, t["text"], name=f"Tile {i} Text",
                                  size=plan["b_pt"], min_size=plan["b_pt"], color=c.s["text_secondary"], line_spacing=1.2,
                                  max_lines=2, container=tile.id, balance=False))
        else:
            by = y + (rh - (th + ((0.05 + bh) if bh else 0.0))) / 2
            els.append(c.text(tx, by, tw, th + 0.02, t["title"], name=f"Tile {i} Title", size=plan["t_pt"],
                              min_size=plan["t_pt"], font_role=role, max_lines=2, line_spacing=1.05, container=tile.id,
                              balance=False))
            if bh:
                els.append(c.text(tx, by + th + 0.05, tw, bh + 0.03, t["text"], name=f"Tile {i} Text", size=plan["b_pt"],
                                  min_size=plan["b_pt"], color=c.s["text_secondary"], line_spacing=1.2, container=tile.id,
                                  balance=False))
        for q, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 200 + q * 70, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== bento: crown
def _crown_plan(spec: dict):
    tiles = _tiles(spec, 3, 6)
    if tiles is None:
        return None
    f, rest = tiles[0], tiles[1:]
    k = len(rest)
    H = BOTTOM - B_TOP
    gap, pad_f = 0.2, 0.36
    # the band: number (or icon) at the left, title over words beside it, the Ring at the far right
    fv_pt, lead = None, 0.0
    if _val(f):
        fv_pt = _size([_val(f)], "headline", 3.6, 1.3, 72, 44, 0.9, 1)
        if fv_pt is None:
            return None
        lead = _one_line(_val(f), "headline", fv_pt) + 0.5
    elif f.get("icon"):
        lead = 0.72 + 0.38
    fx0 = L + pad_f + lead
    ftw = min(7.4, R - pad_f - 1.5 - fx0)
    band = None
    for t_pt, b_pt in ((28, 16), (26, 15), (24, 14), (22, 13)):
        if _size([f["title"]], "headline", ftw, 1.2, t_pt, t_pt, 1.0, 2) is None:
            continue
        th = _h(f["title"], "headline", t_pt, ftw, 1.0)
        bh = _h(f["text"], "body", b_pt, ftw, 1.2) if f.get("text") else 0.0
        fh = max(1.5, th + ((0.1 + bh) if bh else 0.0) + 0.56)
        if fh <= 2.0:
            band = {"t_pt": t_pt, "b_pt": b_pt, "th": th, "bh": bh, "fh": fh, "v_pt": fv_pt, "lead": lead, "ftw": ftw}
            break
    if band is None:
        return None
    # the row beneath: number or icon top left, the words at the foot (the bento convention)
    th_ = H - band["fh"] - gap
    cw = (CW - (k - 1) * gap) / k
    pad = 0.26
    iw = cw - 2 * pad
    vals = [_val(t) for t in rest if _val(t)]
    v_pt = _size(vals, "headline", iw, 0.9, 54 if k <= 2 else (44 if k <= 3 else 36), 24, 0.9, 1) if vals else None
    if vals and v_pt is None:
        return None
    sizes = ((19, 14), (18, 13.5), (17, 13), (16, 12.5), (15, 12))
    sizes = (((24, 16), (22, 15), (20, 14.5)) if k <= 2 else (((21, 15),) if k == 3 else ())) + sizes
    marked = any(_val(t) or t.get("icon") for t in rest)
    for t_pt, b_pt in sizes:
        cells, ok = [], True
        for t in rest:
            role = "body_semibold" if _val(t) else "headline"
            if _size([t["title"]], role, iw, 1.0, t_pt, t_pt, 1.05, 2) is None:
                ok = False
                break
            th = _h(t["title"], role, t_pt, iw, 1.05)
            bh = _h(t["text"], "body", b_pt, iw, 1.2) if t.get("text") else 0.0
            # a tile with neither a number nor an icon, in a row where others have one, gets a small Ring (below)
            top_h = (v_pt * 1.2 * 0.9 / 72 + 0.1) if _val(t) else (0.6 if t.get("icon") or marked else 0.0)
            if 2 * pad + top_h + th + ((0.07 + bh) if bh else 0.0) > th_:
                ok = False
                break
            cells.append((role, th, bh))
        if ok:
            return {"tiles": tiles, "k": k, "H": H, "gap": gap, "pad_f": pad_f, "band": band, "th_": th_, "cw": cw,
                    "pad": pad, "iw": iw, "v_pt": v_pt, "t_pt": t_pt, "b_pt": b_pt, "cells": cells}
    return None


@form("bento", "crown", original="mosaic", fits=lambda s: _crown_plan(s) is not None)
def bento_crown(spec: dict, ctx: Ctx):
    """The feature tile runs as one wide lit band across the top, its number at the left and its words beside it; the
    other tiles stand in an even row beneath. For one headline fact with two to five supporting ones of equal weight."""
    from .diagrams import _icon_or_none
    from .signature import feature_panel
    plan = _crown_plan(spec)
    if plan is None:
        return hand_back("bento", spec, ctx, "bento 'crown' holds 3-6 tiles whose words fit an even row; drawn as a mosaic")
    rec = ctx.deck.add("bento", "Title Only")
    rec.meta["variant"] = "crown"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    tiles, bp = plan["tiles"], plan["band"]
    f, rest = tiles[0], tiles[1:]
    pad_f, fh = plan["pad_f"], bp["fh"]
    plate = feature_panel(c, L, B_TOP, CW, fh, name="Tile 1")
    m.add(plate, "zoom_fade", "after", dur=650, scale_from=0.96, level="subtle")
    els = []
    x = L + pad_f
    if bp["v_pt"]:
        vw = bp["lead"] - 0.5
        els.append(c.text(x, B_TOP + 0.1, vw + 0.06, fh - 0.2, _val(f), name="Tile 1 Value", size=bp["v_pt"], min_size=bp["v_pt"],
                          font_role="headline", color=ON_LIT, max_lines=1, autofit=False, line_spacing=0.9, anchor="ctr",
                          container=plate.id, balance=False))
    elif bp["lead"]:
        els.append(_icon_or_none(c, f["icon"], x, B_TOP + (fh - 0.72) / 2, 0.72, f["title"], "Tile 1 Icon",
                                 container=plate.id, variant="green"))
    if bp["lead"]:
        rule = _hairline(c, x + bp["lead"] - 0.2, B_TOP + 0.3, fh - 0.6, name="Tile 1 Rule", color=ON_LIT, alpha=55)
        rule.container = plate.id
        m.add(rule, "fade", "with", delay=250, dur=400)
    tx = x + bp["lead"]
    by = B_TOP + (fh - (bp["th"] + ((0.1 + bp["bh"]) if bp["bh"] else 0.0))) / 2
    els.append(c.text(tx, by, bp["ftw"], bp["th"] + 0.03, f["title"], name="Tile 1 Title", size=bp["t_pt"], min_size=bp["t_pt"],
                      font_role="headline", color=ON_LIT, max_lines=2, line_spacing=1.0, accent=c.s["accent"] if c.dark else None,
                      container=plate.id, balance=False))
    if bp["bh"]:
        els.append(c.text(tx, by + bp["th"] + 0.1, bp["ftw"], bp["bh"] + 0.03, f["text"], name="Tile 1 Text", size=bp["b_pt"],
                          min_size=bp["b_pt"], color=ON_LIT, line_spacing=1.2, container=plate.id, balance=False))
    for q, e in enumerate(els):
        m.add(e, "fade", "with", delay=200 + q * 70, dur=450, level="subtle")
    d = fh * 0.62
    _tile_ring(c, m, R - pad_f - d / 2, B_TOP + fh / 2, d, plate, 350)
    y = B_TOP + fh + plan["gap"]
    th_, cw, pad, iw = plan["th_"], plan["cw"], plan["pad"], plan["iw"]
    for j, (t, (role, th, bh)) in enumerate(zip(rest, plan["cells"])):
        i = j + 2
        x = L + j * (cw + plan["gap"])
        dl = (j + 1) * 110
        tile = c.panel(x, y, cw, th_, name=f"Tile {i}")
        m.add(tile, "float_up", "with", delay=dl, dur=650, offset=0.02, level="subtle")
        els = []
        if _val(t):
            vh = plan["v_pt"] * 1.2 * 0.9 / 72
            els.append(c.text(x + pad, y + pad - 0.04, iw, vh + 0.04, _val(t), name=f"Tile {i} Value", size=plan["v_pt"],
                              min_size=plan["v_pt"], font_role="headline", color=c.s["accent"], number=True, max_lines=1,
                              autofit=False, line_spacing=0.9, container=tile.id, balance=False))
        elif t.get("icon") or any(o.get("icon") for o in rest):
            # a tile that names no icon beside tiles that do is given the one its title finds (the 2.0 review)
            els.append(_icon_or_none(c, t.get("icon") or t["title"], x + pad, y + pad, 0.5, t["title"], f"Tile {i} Icon",
                                     container=tile.id))
        if not _val(t) and (not els or els[-1] is None) and any(_val(o) or o.get("icon") for o in rest):
            # beside tiles that carry a number or an icon, a bare tile looked unfinished: a small Ring holds the corner,
            # as it does in the strip (1.26)
            els = [e for e in els if e is not None]
            mark = c.ring(x + pad + 0.2, y + pad + 0.2, 0.4, name=f"Tile {i} Ring", color=_lit(c), thickness=0.2,
                          role="decor")[0]
            mark.container = tile.id
            els.append(mark)
        els = [e for e in els if e is not None]
        # every tile's title starts on one line, set by the tallest block of words in the row; each used to hang from
        # its own foot, so a tile with a line of detail carried its title higher than its neighbour's (1.26)
        ty = y + th_ - pad - max(a + ((0.07 + b) if b else 0.0) for _, a, b in plan["cells"])
        title = c.text(x + pad, ty, iw, th + 0.02, t["title"], name=f"Tile {i} Title", size=plan["t_pt"],
                       min_size=plan["t_pt"], font_role=role, max_lines=2, line_spacing=1.05, container=tile.id, balance=False)
        if bh:
            body = c.text(x + pad, ty + th + 0.07, iw, bh + 0.03, t["text"], name=f"Tile {i} Text", size=plan["b_pt"],
                          min_size=plan["b_pt"], color=c.s["text_secondary"], line_spacing=1.2, container=tile.id, balance=False)
        els += [title] + ([body] if bh else [])
        for q, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 200 + q * 70, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== process: shared
def _steps(spec: dict, lo: int, hi: int):
    steps = spec.get("steps")
    if not isinstance(steps, list) or not lo <= len(steps) <= hi:
        return None
    if any(not isinstance(s, dict) or not s.get("title") for s in steps):
        return None
    return steps


def _node(c, s: dict, i: int, cx: float, cy: float, d: float):
    """A step's Ring with its number (or icon) inside, as the row draws it: (ring, halo, mark)."""
    from .diagrams import _icon_or_none
    hl = bool(s.get("highlight"))
    node = c.ring(cx, cy, d, name=f"Step {i + 1} Ring", kind="disc" if hl else "foundational",
                  color=c.s["accent"] if hl else c.s["brand"], thickness=0.11, role="diagram", overlap_ok=False)[0]
    glow = living.halo(c, None, node, pad=0.07 if hl else 0.045, color=c.s["accent"] if hl else c.s["brand"])
    # on the lit disc the icon takes the ink that reads on its fill: dark on the bright accent, white on brand green
    mark = _icon_or_none(c, s.get("icon"), cx - d * 0.27, cy - d * 0.27, d * 0.54, s["title"], f"Step {i + 1} Icon",
                         container=node.id, variant=("light" if c.dark else "green") if hl else None)
    if mark is None:
        mark = c.text(cx - d / 2, cy - 0.2, d, 0.4, f"{i + 1:02d}", name=f"Step {i + 1} Number", size=max(12, round(d * 19)),
                      font_role="headline", align="ctr", anchor="ctr", color=c.ink() if hl else c.s["accent"],
                      fit=False, autofit=False, container=node.id)
    return node, glow, mark


# ================================================================== process: chevrons
def _chevrons_plan(spec: dict):
    steps = _steps(spec, 3, 6)
    if steps is None:
        return None
    n = len(steps)
    big = n <= 4
    top = _diagram_top(spec) + 0.34
    gap, stem = 0.07, 0.17
    for bh, ring_d, t_hi, d_hi in (((1.2, 0.78, 20, 16), (1.06, 0.7, 18, 15)) if big else
                                   ((1.0, 0.66, 16, 14), (0.94, 0.62, 15.5, 13.5))):
        nd = round(bh * 0.36, 3)                  # how far a plate's point reaches into the next
        pitch = (CW + gap - nd) / n
        zone = pitch - gap - nd - 0.26            # the words' room inside a plate
        w_txt = pitch - 0.3
        t_pt = _size([s["title"] for s in steps], "body_semibold", zone, bh - 0.22, t_hi, 12.5, 1.05, 2)
        d_pt = _size([s.get("text") for s in steps], "body", w_txt, 1.5, d_hi, 12, 1.2, 4)
        if t_pt is None or d_pt is None:
            continue
        dh = max([_h(s["text"], "body", d_pt, w_txt, 1.2) for s in steps if s.get("text")], default=0.0)
        block = ring_d + stem + bh + ((0.3 + dh) if dh else 0.0)
        if block + 0.12 > FLOOR - top:
            continue
        return {"steps": steps, "n": n, "bh": bh, "nd": nd, "gap": gap, "pitch": pitch, "zone": zone, "w_txt": w_txt,
                "t_pt": t_pt, "d_pt": d_pt, "dh": dh, "ring_d": ring_d, "stem": stem, "block": block, "top": top}
    return None


@form("process", "chevrons", fits=lambda s: _chevrons_plan(s) is not None)
def process_chevrons(spec: dict, ctx: Ctx):
    """The steps as interlocking arrow plates in one band across the slide, each pointing into the next. A numbered
    Ring is pinned above every plate, the step's title sits on it and what happens stands below. The highlighted step
    stands proud of the band, lit. Light sweeps the band from left to right."""
    plan = _chevrons_plan(spec)
    if plan is None:
        return hand_back("process", spec, ctx, "process 'chevrons' holds 3-6 steps whose titles fit an arrow plate; "
                         "drawn as a row")
    rec = ctx.deck.add("process", "Title Only")
    rec.meta["variant"] = "chevrons"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    steps, n, bh, nd, gap, pitch = (plan[k] for k in ("steps", "n", "bh", "nd", "gap", "pitch"))
    d, stem = plan["ring_d"], plan["stem"]
    y_top = min(top + 0.34, plan["top"])
    y_blk = y_top + (FLOOR - y_top - plan["block"]) * 0.42
    y0 = y_blk + d + stem
    y1, ym = y0 + bh, y0 + bh / 2
    hl = next((i for i, s in enumerate(steps) if s.get("highlight")), None)
    tones = _tones(c, n, hl, flat=True)               # one green for the band and one lit plate: a ramp read as arbitrary
    slope = nd / (bh / 2)
    plates = []
    for i in range(n):
        xa = L + i * pitch
        xb = xa + pitch - gap + nd
        e = 0.07 if i == hl else 0.0              # the lit plate stands proud of the band
        left = [(xa - slope * e, y1 + e), (xa + nd, ym), (xa - slope * e, y0 - e)] if i else [(xa, y1 + e), (xa, y0 - e)]
        pen = _poly(left[-1:] + [(xb - nd - slope * e, y0 - e), (xb, ym), (xb - nd - slope * e, y1 + e)] + left[:-1], 0.045)
        plates.append(_plate(c, pen, name=f"Step {i + 1} Plate", color=tones[i][0], lit=i == hl))
    # in a still the sweep rests on the middle of the lit plate (the first, when none is lit), where it reads as that
    # plate's own sheen: resting where two plates meet, it looked like a fault in the fill (1.26)
    # With no plate lit there is nowhere for it to rest: on the first plate it drew a bright stripe down a step that
    # was not special (the 2.0 review), so the band then keeps its breathing nodes and has no sweep.
    rest_x = L + (hl or 0) * pitch + (pitch - gap + nd) / 2
    sweep = living.beam(c, None, L, y0 - 0.02, CW, bh + 0.04, name="Band Light",
                        t0=max(0.0, min(1.0, (rest_x - 0.4 - L) / (CW - 0.8)))) if hl is not None else None
    for i, s in enumerate(steps):
        cx = L + i * pitch + (pitch - gap + nd) / 2
        e = 0.07 if i == hl else 0.0
        node, glow, mark = _node(c, s, i, cx, y0 - stem - d / 2, d)
        pin = living.link(c, living.Path.line((cx, y0 - stem + 0.035), (cx, y0 - e - 0.02)), name=f"Step {i + 1} Pin",
                          color=c.s["accent"] if i == hl else c.s["brand"], width=1.25, lit=i == hl)
        t = c.text(cx - plan["zone"] / 2, y0 + 0.09, plan["zone"], bh - 0.18, s["title"], name=f"Step {i + 1} Title",
                   size=plan["t_pt"], min_size=plan["t_pt"], font_role="body_semibold", color=tones[i][1], align="ctr",
                   anchor="ctr", max_lines=2, line_spacing=1.05, container=plates[i].id, balance=False)
        txt = c.text(cx - plan["w_txt"] / 2, y1 + 0.3, plan["w_txt"], plan["dh"] + 0.04, s["text"], name=f"Step {i + 1} Text",
                     size=plan["d_pt"], min_size=plan["d_pt"], color=c.s["text_secondary"], align="ctr", max_lines=4,
                     line_spacing=1.2) if s.get("text") else None
        trig = "after" if i == 0 else m.step
        m.add(plates[i], "wipe", trig, direction="left", dur=420, level="subtle")
        m.add(t, "fade", "with", delay=180, dur=350, level="subtle")
        m.add(node, "zoom_fade", "with", delay=120, dur=450, scale_from=0.6, level="subtle")
        living.animate_halo(m, glow, delay=320, period=2600 + 230 * i)
        m.add(mark, "fade", "with", delay=270, dur=350, level="subtle")
        m.add(pin, "wipe", "with", direction="top", delay=300, dur=220)
        m.add(txt, "fade", "with", delay=360, dur=450, level="subtle")
    living.animate_beam(m, sweep, L, CW, delay=500, run=3200, rest=2200)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== process: arc
def _arc_plan(spec: dict):
    steps = _steps(spec, 3, 6)
    if steps is None:
        return None
    n = len(steps)
    big = n <= 4
    slot = CW / n
    w_lab = min(2.7, slot - 0.26)
    t_pt = _size([s["title"] for s in steps], "body_semibold", w_lab, 0.72, 18 if big else 16, 13, 1.05, 2)
    d_pt = _size([s.get("text") for s in steps], "body", w_lab, 1.25, 14.5 if big else 13, 12, 1.2, 4)
    if t_pt is None or d_pt is None:
        return None
    ths = [_h(s["title"], "body_semibold", t_pt, w_lab, 1.05) for s in steps]
    dhs = [(_h(s["text"], "body", d_pt, w_lab, 1.2) if s.get("text") else 0.0) for s in steps]
    block = max(t + ((0.09 + dd) if dd else 0.0) for t, dd in zip(ths, dhs))
    node_d = 0.94 if big else 0.8
    top = _diagram_top(spec) + 0.3
    y_text = FLOOR - block
    y_lo = y_text - 0.36 - node_d / 2             # the first node, just above its words
    y_hi = top + 0.26 + node_d / 2                # the last, as high as the headline allows
    if y_lo - y_hi < 1.0:
        return None
    return {"steps": steps, "n": n, "slot": slot, "w_lab": w_lab, "t_pt": t_pt, "d_pt": d_pt, "ths": ths, "dhs": dhs,
            "block": block, "node_d": node_d, "top": top, "y_text": y_text, "y_lo": y_lo, "rise": min(2.5, y_lo - y_hi)}


@form("process", "arc", fits=lambda s: _arc_plan(s) is not None)
def process_arc(spec: dict, ctx: Ctx):
    """The steps as lit nodes on one rising arc that crosses the slide, the last the highest, with an arrow carrying
    on past it. Each node drops a dotted line to its title and words, which stand on one common line at the foot. Light
    relays up the arc from node to node."""
    plan = _arc_plan(spec)
    if plan is None:
        return hand_back("process", spec, ctx, "process 'arc' holds 3-6 steps with short words under each node; "
                         "drawn as a row")
    rec = ctx.deck.add("process", "Title Only")
    rec.meta["variant"] = "arc"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    steps, n, slot, w_lab, d = (plan[k] for k in ("steps", "n", "slot", "w_lab", "node_d"))
    y_text, y_lo, rise = plan["y_text"], plan["y_lo"], plan["rise"]
    r = d / 2
    xs = [L + slot * (i + 0.5) for i in range(n)]
    ys = [y_lo - rise * (i / (n - 1)) ** 1.6 for i in range(n)]
    nodes = list(zip(xs, ys))
    xo = min(R - 0.04, xs[-1] + r + 0.62)
    p_in = (L, ys[0] + 0.03)
    p_out = (xo, ys[-1] - (ys[-2] - ys[-1]) * (xo - xs[-1]) / slot * 1.1)
    spans = living.smooth([p_in] + nodes + [p_out])
    clear = r + 0.11
    run_in = spans[0].outside(nodes[0], clear, at_end=True)
    hops = [spans[i + 1].outside(nodes[i], clear, at_end=False).outside(nodes[i + 1], clear, at_end=True) for i in range(n - 1)]
    run_out = spans[n].outside(nodes[-1], clear, at_end=False)
    lit = c.s["accent"]
    # a wash of light under the curve, deepest under the last step and gone before it reaches the words
    y_base = y_text - 0.22
    rim = r + 0.03
    last = spans[n - 1].outside(nodes[-1], rim, at_end=True)
    pen = Pen().move((L, y_base)).line(p_in)
    for sp_ in spans[:n - 1] + [last]:
        for seg in sp_.segs:
            pen.cubic(*seg)
    a0 = math.atan2(last.end[1] - ys[-1], last.end[0] - xs[-1]) % (2 * math.pi)
    for k in range(1, 9):                         # round the last node's rim to the point under it
        a = a0 + (math.pi / 2 - a0) * k / 8
        pen.line((xs[-1] + rim * math.cos(a), ys[-1] + rim * math.sin(a)))
    wash = glyph(c, pen.line((xs[-1], y_base)).close(), name="Arc Wash", color=_lit(c), role="decor", cut=None, lift=False,
                 line_raw=NOLINE, effects_raw="",
                 fill_raw=fx.linear([(_lit(c), 0, 20 if c.dark else 13), (_lit(c), 100, 0)], 90))
    a, (c1, c2, b) = run_in.start, run_in.segs[0]
    lead_in = stroke(c, Pen().move(a).cubic(c1, c2, b), name="Arc Lead", color=lit, width=1.75,
                     gradient=[(lit, 0, 0), (lit, 100, 85)], angle=0, glow=3)
    m.add(lead_in, "wipe", "after", direction="left", dur=380, level="subtle")
    hop_run = 1100
    for i, s in enumerate(steps):
        cx, cy = nodes[i]
        node, glow, mark = _node(c, s, i, cx, cy, d)
        drop = None
        if y_text - 0.14 - (cy + r + 0.12) > 0.14:
            drop = living.link(c, living.Path.line((cx, cy + r + 0.12), (cx, y_text - 0.14)), name=f"Step {i + 1} Drop",
                               color=c.s["text_muted"], width=1.0, lit=False, dash="sysDot", alpha=85)
        t = c.text(cx - w_lab / 2, y_text, w_lab, plan["ths"][i] + 0.03, s["title"], name=f"Step {i + 1} Title",
                   size=plan["t_pt"], min_size=plan["t_pt"], font_role="body_semibold", align="ctr", max_lines=2,
                   line_spacing=1.05)
        txt = c.text(cx - w_lab / 2, y_text + plan["ths"][i] + 0.09, w_lab, plan["dhs"][i] + 0.04, s["text"],
                     name=f"Step {i + 1} Text", size=plan["d_pt"], min_size=plan["d_pt"], color=c.s["text_secondary"],
                     align="ctr", max_lines=4, line_spacing=1.2) if s.get("text") else None
        trig = "after" if i == 0 else m.step
        m.add(node, "zoom_fade", trig, dur=500, scale_from=0.6, level="subtle")
        living.animate_halo(m, glow, delay=200, period=2600 + 230 * i)
        m.add(mark, "fade", "with", delay=150, dur=400, level="subtle")
        m.add(drop, "wipe", "with", direction="top", delay=180, dur=320)
        m.add(t, "float_up", "with", delay=220, dur=500, level="subtle")
        m.add(txt, "fade", "with", delay=340, dur=500, level="subtle")
        path = hops[i] if i < n - 1 else run_out
        ln = living.link(c, path, name=f"Flow {i + 1}", color=lit, width=1.75, tail=None if i < n - 1 else "triangle")
        m.add(ln, "wipe", "after", direction="left", dur=420, level="subtle")
    m.add(wash, "fade", "after", dur=700)
    # the relay, once the arc is whole: each hop lights as the one before it lands, so one point of light climbs it
    for i, hop in enumerate(hops):
        living.packets(c, m, hop, name=f"Relay {i + 1}", trigger="after" if i == 0 else "with", delay=hop_run * i,
                       speed=hop.length() / (hop_run / 1000), rest=hop_run * (n - 2) + 600, count=1, t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== timeline: shared
def _events(spec: dict, lo: int, hi: int):
    ev = spec.get("events")
    if spec.get("span") or not isinstance(ev, list) or not lo <= len(ev) <= hi:
        return None                               # an exposure span belongs on the axis, which draws it
    if any(not isinstance(e, dict) or e.get("date") in (None, "") or not e.get("title") for e in ev):
        return None
    return ev


# ================================================================== timeline: stairs
def _stairs_plan(spec: dict):
    ev = _events(spec, 3, 7)
    if ev is None:
        return None
    n = len(ev)
    wide = n <= 5
    sw, g, pad = CW / n, 0.06, 0.16
    tw = sw - g - pad - 0.16
    date_pt = _size([e["date"] for e in ev], "headline", sw - g - 2 * pad, 0.6, 22 if wide else 18, 14, 1.0, 1)
    if date_pt is None:
        return None
    cap_h = round(date_pt * 1.2 / 72 + 0.3, 3)
    top = _diagram_top(spec) + 0.3
    h0 = cap_h + 0.3
    for t_pt, x_pt in ((16, 13), (15, 12.5), (14, 12), (13, 11.5), (12, 11)):
        if not wide and t_pt > 14:
            continue
        if _size([e["title"] for e in ev], "body_semibold", tw, 1.1, t_pt, t_pt, 1.1, 3) is None or \
                _size([e.get("text") for e in ev], "body", tw, 0.9, x_pt, x_pt, 1.15, 3) is None:
            continue
        ths = [_h(e["title"], "body_semibold", t_pt, tw, 1.1) for e in ev]
        xhs = [(_h(e["text"], "body", x_pt, tw) if e.get("text") else 0.0) for e in ev]
        blocks = [t + ((0.06 + x) if x else 0.0) for t, x in zip(ths, xhs)]
        y0 = FLOOR - h0
        if y0 - 0.17 - blocks[0] < top:
            continue
        dr = min([min(cap_h, 0.62)] + [(y0 - 0.17 - blocks[i] - top) / i for i in range(1, n)])
        if dr < 0.26:
            continue
        spare = min(y0 - i * dr - 0.17 - blocks[i] - top for i in range(n))
        return {"ev": ev, "n": n, "sw": sw, "g": g, "pad": pad, "tw": tw, "date_pt": date_pt, "cap_h": cap_h, "top": top,
                "t_pt": t_pt, "x_pt": x_pt, "ths": ths, "xhs": xhs, "blocks": blocks, "dr": dr,
                "y0": y0 - max(0.0, spare) * 0.55}
    return None


@form("timeline", "stairs", fits=lambda s: _stairs_plan(s) is not None)
def timeline_stairs(spec: dict, ctx: Ctx):
    """The events as a staircase rising from left to right: each step a column of light with the date on its riser and
    the title standing on its tread. A lit edge runs up the whole staircase and light climbs it. For a story that
    builds: every event stands on the one before."""
    plan = _stairs_plan(spec)
    if plan is None:
        return hand_back("timeline", spec, ctx, "timeline 'stairs' holds 3-7 events with short titles and no span; "
                         "drawn as an axis")
    rec = ctx.deck.add("timeline", "Title Only")
    rec.meta["variant"] = "stairs"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ev, n, sw, g, pad, tw, dr, cap_h = (plan[k] for k in ("ev", "n", "sw", "g", "pad", "tw", "dr", "cap_h"))
    hl = next((i for i, e in enumerate(ev) if e.get("highlight")), None)
    tones = _tones(c, n, hl, rising=True)
    xs = [L + i * sw for i in range(n)] + [R]
    ys = [plan["y0"] - i * dr for i in range(n)]
    lit = c.s["accent"]
    timed = not _click(ctx)
    made, avoid = [], []
    for i, e in enumerate(ev):
        x, y = xs[i], ys[i]
        w = (sw - g) if i < n - 1 else sw
        col, ink = tones[i]
        # one column of light per step: solid where the date sits, fading to nothing at the floor
        cap = min(90.0, cap_h / (FLOOR - y) * 100)
        # every column ends in the same faint foot (a deeper one on white, where a column that fades to nothing leaves
        # the stair with no base); the lit step used to keep a solid foot of its own and read as a slab (1.26)
        fill = fx.linear([(col, 0, None), (col, cap, None), (col, 100, 10 if c.dark else 30)], 90)
        step = glyph(c, _poly([(x, y), (x + w, y), (x + w, FLOOR), (x, FLOOR)], 0.05), name=f"Event {i + 1} Step", color=col,
                     fill_raw=fill, line_raw=fx.rim_line(c.dark, 0.75), effects_raw="")
        date = c.text(x + pad, y + 0.04, w - 2 * pad, cap_h - 0.08, str(e["date"]), name=f"Event {i + 1} Date",
                      size=plan["date_pt"], min_size=plan["date_pt"], font_role="headline", color=ink, max_lines=1,
                      anchor="ctr", autofit=False, container=step.id, balance=False)
        by = y - 0.17 - plan["blocks"][i]
        title = c.text(x + pad, by, tw, plan["ths"][i] + 0.03, e["title"], name=f"Event {i + 1} Title", size=plan["t_pt"],
                       min_size=plan["t_pt"], font_role="body_semibold", color=c.accent_text if i == hl else c.s["text"],
                       max_lines=3, line_spacing=1.1, anchor="b")
        text = c.text(x + pad, y - 0.17 - plan["xhs"][i], tw, plan["xhs"][i] + 0.03, e["text"], name=f"Event {i + 1} Text",
                      size=plan["x_pt"], min_size=plan["x_pt"], color=c.s["text_secondary"], max_lines=3,
                      balance=False) if e.get("text") else None
        # the lit edge of this step: up its riser, along its tread
        run = [(x, ys[i - 1]), (x, y), (xs[i + 1], y)] if i else [(x, y), (xs[1], y)]
        edge = living.link(c, living.fillet(run, 0.05), name=f"Event {i + 1} Edge", color=lit, width=1.6, reach=4)
        made.append((step, date, title, text, edge))
        used = max(_one_line(ln, role_, pt_) for ln, role_, pt_ in
                   ((e["title"], "body_semibold", plan["t_pt"]), (e.get("text") or "", "body", plan["x_pt"])))
        avoid += [(x, by - 0.05, x + pad + min(tw, used) + 0.12, y + 0.08), (x - 0.12, y - 0.04, x + w - pad, y + cap_h + 0.05)]
    for i, (step, date, title, text, edge) in enumerate(made):
        trig = "after" if i == 0 else (m.step if not timed else "with")
        at = i * 520 if (timed and i) else 0
        m.add(step, "wipe", trig, direction="bottom", delay=at, dur=480, level="subtle")
        m.add(edge, "wipe", "with", direction="left" if i == 0 else "bottom", delay=at + 160, dur=420, level="subtle")
        m.add(date, "fade", "with", delay=at + 220, dur=400, level="subtle")
        m.add(title, "float_up", "with", delay=at + 280, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=at + 360, dur=400)
    whole = living.fillet([(xs[0], ys[0])] + [p for i in range(1, n) for p in ((xs[i], ys[i - 1]), (xs[i], ys[i]))]
                          + [(R, ys[-1])], 0.05)
    living.packets(c, m, whole, name="Stair Light", size=0.12, tail=2, speed=2.0, rest=1000, t0=0.42, delay=600, avoid=avoid)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== timeline: ribbon
def _ribbon_plan(spec: dict):
    ev = _events(spec, 3, 7)
    if ev is None:
        return None
    n = len(ev)
    wide = n <= 5
    x0 = L + 0.32
    w = min(3.0, 2 * (R + 0.26 - x0) / (n + 1) - 0.42)        # a label runs to the next flag on its side of the ribbon
    pitch = (R - 0.16 - w - x0) / (n - 1)
    date_pt = _size([e["date"] for e in ev], "headline", w - 0.5, 0.5, 17 if wide else 15, 13, 1.0, 1)
    if date_pt is None:
        return None
    fh = round(date_pt * 1.2 / 72 + 0.13, 3)
    bw = 0.4
    top = _diagram_top(spec) + 0.28
    room = FLOOR - top
    for t_pt, x_pt in ((16, 13), (15, 12.5), (14, 12), (13, 11.5), (12.5, 11)):
        if _size([e["title"] for e in ev], "body_semibold", w, 1.0, t_pt, t_pt, 1.1, 3) is None or \
                _size([e.get("text") for e in ev], "body", w, 0.9, x_pt, x_pt, 1.15, 3) is None:
            continue
        ths = [_h(e["title"], "body_semibold", t_pt, w, 1.1) for e in ev]
        xhs = [(_h(e["text"], "body", x_pt, w) if e.get("text") else 0.0) for e in ev]
        blocks = [fh + 0.12 + t + ((0.05 + x) if x else 0.0) for t, x in zip(ths, xhs)]
        over, under = max(blocks[0::2]), max(blocks[1::2])
        for amp in (min(0.4, 0.2 + 0.05 * pitch), 0.2):
            need = over + 0.2 + 2 * amp + bw + 0.3 + under
            if need <= room:
                return {"ev": ev, "n": n, "x0": x0, "w": w, "pitch": pitch, "date_pt": date_pt, "fh": fh, "bw": bw, "top": top,
                        "t_pt": t_pt, "x_pt": x_pt, "ths": ths, "xhs": xhs, "over": over, "under": under, "amp": amp,
                        "need": need}
    return None


def _facet(col: str, up: bool, a0: float | None = None, a1: float | None = None) -> str:
    """One face of the folded ribbon, in tints of its own green: a face that climbs to a peak catches the light, a
    face that falls away from one is in shade, so every fold shows."""
    m0, m1 = (80, 100) if up else (64, 50)
    return (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint(col, m0, 0, a0)}</a:gs>'
            f'<a:gs pos="100000">{fx.tint(col, m1, 0, a1)}</a:gs></a:gsLst><a:lin ang="0" scaled="0"/></a:gradFill>')


@form("timeline", "ribbon", fits=lambda s: _ribbon_plan(s) is not None)
def timeline_ribbon(spec: dict, ctx: Ctx):
    """One folded ribbon crosses the slide from edge to edge, an event at every fold. Each event flies a small flag
    with its date: flags on the peaks stand above the ribbon, flags in the valleys hang below, so neighbours never
    collide and every label has room for a title and a line of detail. Light runs the ribbon."""
    plan = _ribbon_plan(spec)
    if plan is None:
        return hand_back("timeline", spec, ctx, "timeline 'ribbon' holds 3-7 events with short titles and no span; "
                         "drawn as an axis")
    rec = ctx.deck.add("timeline", "Title Only")
    rec.meta["variant"] = "ribbon"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ev, n, w, pitch, fh, bw, amp = (plan[k] for k in ("ev", "n", "w", "pitch", "fh", "bw", "amp"))
    y_top = min(top + 0.28, plan["top"])
    y_a = y_top + (FLOOR - y_top - plan["need"]) * 0.45       # the line the upper flags fly on
    y_peak = y_a + plan["over"] + 0.2 + bw / 2
    ym = y_peak + amp
    y_b = ym + amp + bw / 2 + 0.3                             # the line the lower flags hang on
    xs = [plan["x0"] + i * pitch for i in range(n)]
    fold = lambda k: ym - amp if k % 2 == 0 else ym + amp  # noqa: E731
    # the ribbon's folds: the events, then one more face that fades away. It used to fold on until it left the slide,
    # and with six or seven events the empty folds after the last one read as events that had gone missing (1.26)
    e0, e1 = -0.06, SLIDE_W + 0.06
    verts = [(e0, fold(0) + 2 * amp * min(1.0, (xs[0] - e0) / pitch))] + [(xs[i], fold(i)) for i in range(n)]
    xa, ya = verts[-1]
    xe = min(e1, xa + pitch)
    verts.append((xe, ya + (fold(n) - ya) * (xe - xa) / pitch))
    brand = c.s["brand"]
    faces = []
    for j, ((xa, ya), (xb, yb)) in enumerate(zip(verts, verts[1:])):
        first, last = j == 0, j == len(verts) - 2
        pen = Pen().poly([(xa, ya - bw / 2), (xb, yb - bw / 2), (xb, yb + bw / 2), (xa, ya + bw / 2)])
        face = glyph(c, pen, name=f"Ribbon Face {j + 1}", color=brand, cut=None, lift=False, line_raw=NOLINE, effects_raw="",
                     fill_raw=_facet(brand, yb < ya, 0 if first else None, 0 if last else None))
        faces.append((face, xa, xb))
    hl = next((i for i, e in enumerate(ev) if e.get("highlight")), None)
    tones = _tones(c, n, hl, flat=True)
    lit = c.s["accent"]
    made, dots = [], []
    for i, e in enumerate(ev):
        x, y = xs[i], fold(i)
        up = i % 2 == 0
        fy = y_a if up else y_b
        hot = i == hl
        dd = 0.3 if hot else 0.2
        # a white bead on the green ribbon in every look: on white the bead was the dark text colour, a hole in the ribbon
        dot = c.ring(x, y, dd, name=f"Event {i + 1} Dot", kind="disc", color=lit if (hot and c.dark) else "FFFFFF",
                     role="diagram", overlap_ok=False)[0]
        dots.append(dot)
        halo = living.halo(c, None, dot, pad=0.07) if hot else None
        pole = living.link(c, living.Path.line((x, y - bw / 2 - 0.03), (x, fy)) if up else
                           living.Path.line((x, y + bw / 2 + 0.03), (x, fy + fh)), name=f"Event {i + 1} Pole",
                           color=_lit(c) if hot else brand, width=1.5 if hot else 1.25, lit=False)
        dw = _one_line(str(e["date"]), "headline", plan["date_pt"])
        fw = dw + 0.42
        flag = _plate(c, _poly([(x, fy), (x + fw, fy), (x + fw - 0.13, fy + fh / 2), (x + fw, fy + fh), (x, fy + fh)], 0.03),
                      name=f"Event {i + 1} Flag", color=tones[i][0], lit=hot, bloom=4)
        date = c.text(x + 0.13, fy, dw + 0.06, fh, str(e["date"]), name=f"Event {i + 1} Date", size=plan["date_pt"],
                      min_size=plan["date_pt"], font_role="headline", color=tones[i][1], max_lines=1, anchor="ctr",
                      autofit=False, container=flag.id, balance=False)
        ty = fy + fh + 0.12
        title = c.text(x + 0.16, ty, w, plan["ths"][i] + 0.03, e["title"], name=f"Event {i + 1} Title", size=plan["t_pt"],
                       min_size=plan["t_pt"], font_role="body_semibold", color=c.accent_text if hot else c.s["text"],
                       max_lines=3, line_spacing=1.1)
        text = c.text(x + 0.16, ty + plan["ths"][i] + 0.05, w, plan["xhs"][i] + 0.03, e["text"], name=f"Event {i + 1} Text",
                      size=plan["x_pt"], min_size=plan["x_pt"], color=c.s["text_secondary"], max_lines=3,
                      balance=False) if e.get("text") else None
        made.append((dot, halo, pole, flag, date, title, text, up))
    # the ribbon unrolls from the left; in an auto build every event lands as the ribbon reaches it
    timed = not _click(ctx)
    run_ms = (700 + 300 * n) if timed else 900
    span = e1 - e0
    for j, (face, xa, xb) in enumerate(faces):
        m.add(face, "wipe", "after" if j == 0 else "with", direction="left", delay=int(run_ms * (xa - e0) / span),
              dur=max(140, int(run_ms * (xb - xa) / span)), level="subtle")
    x_end = min(SLIDE_W - 0.2, verts[-1][0] - 0.1)
    centre = [(0.2, _along(verts, 0.2))] + verts[1:-1] + [(x_end, _along(verts, x_end))]
    light = living.packets(c, m, living.Path.polyline(centre), name="Ribbon Light", color=lit if c.dark else ON_LIT,
                           size=0.13, tail=2, speed=2.2, rest=900, t0=0.2, delay=700)
    for p_ in light:
        c.place_before(p_, dots[0])
    for i, (dot, halo, pole, flag, date, title, text, up) in enumerate(made):
        if timed:
            at = int(run_ms * (xs[i] - e0) / span) - 60
            m.add(dot, "zoom_fade", "with", delay=at, dur=350, scale_from=0.2, level="subtle")
        else:
            at = 0
            m.add(dot, "zoom_fade", m.step if i else "after", dur=350, scale_from=0.2, level="subtle")
        living.animate_halo(m, halo, delay=at + 250, period=2600)
        m.add(pole, "wipe", "with", direction="bottom" if up else "top", delay=at + 80, dur=300)
        m.add(flag, "wipe", "with", direction="left", delay=at + 220, dur=320, level="subtle")
        m.add(date, "fade", "with", delay=at + 320, dur=350, level="subtle")
        m.add(title, "float_up", "with", delay=at + 380, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=at + 460, dur=400)
    source_line(rec, spec.get("source"))
    return rec


def _along(verts: list, x: float) -> float:
    """The ribbon's centre line at x."""
    for (xa, ya), (xb, yb) in zip(verts, verts[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
    return verts[-1][1]


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SRC = "Sample content for the form check"
_LIST_SHORT = {"headline": "What changes *on day one* for every site",
               "items": ["Every site runs the same policy", "Remote users skip the VPN", "One console replaces five",
                         "Support has one number to call"]}
_LIST_FULL = {"kicker": "What you get", "headline": "The first quarter, *rung by rung*",
              "items": [{"title": "Sites on one policy", "text": "Branch rules move to the cloud."},
                        {"title": "Users off the VPN", "text": "Access follows the person."},
                        {"title": "One place to look", "text": "Network and security events sit together."}],
              "lead": "Each step stands on the one before it.",
              "callout": {"title": "From the pilot", "text": "Rotterdam went live in an afternoon."}, "source": _SRC}
_LIST_LONG = {"headline": "The checks we run *before any cutover* starts",
              "items": ["Circuits tested at every site", "Firewall rules copied and reviewed",
                        "Remote users enrolled in pairs", "Help desk briefed on the change",
                        "Rollback plan signed by operations", "Old tunnels kept for one week"]}
_LADDER_WIDE = {"headline": "What changes *on day one* for every site",
                "items": [{"title": "One policy everywhere", "text": "The same rules reach a depot and head office."},
                          {"title": "No VPN for remote staff", "text": "Access follows the person from home to head office."},
                          {"title": "One console", "text": "Five admin screens become one."},
                          {"title": "One support line", "text": "Network and security faults go to the same desk."}]}
_LADDER_LONG = {"headline": "The checks we run *before any cutover* starts",
                "items": [{"title": "Circuits tested", "text": "Both links carry traffic for a day."},
                          {"title": "Rules copied", "text": "A second engineer reads every rule."},
                          {"title": "Users enrolled", "text": "Remote staff join in pairs."},
                          {"title": "Help desk briefed", "text": "They know what changes and when."},
                          {"title": "Rollback signed", "text": "Operations own the way back."},
                          {"title": "Old tunnels kept", "text": "They stay up for one week."}], "source": _SRC}
_LIST_CARDS = {"headline": "Jobs the team *stops doing* by hand",
               "items": [{"title": "Patching firewalls", "text": "Updates arrive from the cloud."},
                         {"title": "Chasing certificates", "text": "Renewals happen on their own."},
                         {"title": "Juggling consoles", "text": "Policy and logs live in one place."},
                         {"title": "Shipping boxes", "text": "A new site starts with one socket."}]}
_LIST_LEAD = {"kicker": "Pilot scope", "headline": "Questions the pilot *has to answer*",
              "lead": "We agreed these with the network team in March.",
              "items": ["Does video hold up at far sites", "Can a branch open in a day",
                        "Do contractors still need a VPN", "Is one policy enough everywhere",
                        "Will the help desk get fewer tickets", "What does the old kit cost"], "source": _SRC}
_LIST_FIVE = {"headline": "Habits the new console *makes easy*",
              "items": ["Review every rule each quarter", "Name an owner for each site", "Test changes on last week's traffic",
                        "Read the weekly threat digest", "Retire what nobody uses"]}
_TILES_NUM = {"headline": "The pilot, *measured* where it counts",          # made-up pilot numbers: samples, not claims
              "tiles": [{"feature": True, "value": "9 of 9", "title": "Pilot sites live on time",
                         "text": "Each site cut over on the night it was planned for."},
                        {"value": "42", "title": "Sites on the new network", "text": "Every one runs the same security stack."},
                        {"value": "11 min", "title": "To bring up a site", "text": "From plugging in the socket to passing traffic."},
                        {"value": "1", "title": "Console for all of it", "text": "Network, security and access in one view."}]}
_TILES_ICONS = {"kicker": "What you get", "headline": "A platform the *whole team* can run",
                "tiles": [{"feature": True, "icon": "unified-management", "title": "One console",
                           "text": "Network and security share a single policy and a single log."},
                          {"icon": "branch-hq", "title": "Sites", "text": "A socket at each branch."},
                          {"icon": "users", "title": "People", "text": "A client on each laptop."},
                          {"icon": "cloud", "title": "Clouds", "text": "A connector in each region."},
                          {"icon": "threat-prevention", "title": "Threats", "text": "Stopped at the nearest PoP."},
                          {"icon": "visibility", "title": "Evidence", "text": "A year of logs to search."}],
                "source": _SRC}
_TILES_MIX = {"headline": "The numbers behind *the pilot*",
              "tiles": [{"value": "38%", "title": "Less spent on circuits", "text": "Across the six pilot sites, year on year.",
                         "feature": True},
                        {"icon": "network", "title": "Two carriers at every site"},
                        {"title": "No change freeze needed", "text": "Cutovers ran inside normal hours."}]}
_STEPS_4 = {"headline": "A new site is live *before lunch*",
            "steps": [{"title": "Plug in", "text": "The socket finds the nearest PoP by itself."},
                      {"title": "Sign in", "text": "An admin claims the device in the console."},
                      {"title": "Apply policy", "text": "The site inherits the rules every other site has.", "highlight": True},
                      {"title": "Pass traffic", "text": "Users work as they did the day before."}]}
_STEPS_6 = {"headline": "How one rule change *reaches* every site",
            "steps": [{"title": "Draft", "text": "An engineer writes the rule once."},
                      {"title": "Review", "text": "A second person reads it."},
                      {"title": "Test", "text": "It runs against last week's traffic."},
                      {"title": "Approve", "text": "The owner signs it off."},
                      {"title": "Publish", "text": "Every PoP has it in seconds."},
                      {"title": "Watch", "text": "Dashboards show what it blocked."}]}
_STEPS_3 = {"kicker": "Onboarding", "headline": "Three moves take a user *off the VPN*",
            "steps": [{"title": "Install the client", "icon": "mobile-laptop", "text": "It arrives through device management."},
                      {"title": "Sign in once", "icon": "user", "text": "Your identity provider does the asking."},
                      {"title": "Open the app", "icon": "cloud-app", "highlight": True,
                       "text": "Access is checked on every request."}], "source": _SRC}
_EVENTS_4 = {"headline": "The rollout picked up *pace* each quarter",
             "events": [{"date": "Q1", "title": "Pilot at two sites", "text": "Rotterdam and Lyon go first."},
                        {"date": "Q2", "title": "Twelve branches live", "text": "One region at a time."},
                        {"date": "Q3", "title": "Remote users move over", "text": "The VPN is switched off.", "highlight": True},
                        {"date": "Q4", "title": "Old firewalls retired"}]}
_EVENTS_7 = {"headline": "How the network grew up *in seven years*",
             "events": [{"date": "2019", "title": "MPLS at every site"}, {"date": "2020", "title": "Everyone goes home"},
                        {"date": "2021", "title": "A VPN that cannot cope"}, {"date": "2022", "title": "First SD-WAN trial"},
                        {"date": "2023", "title": "Security moves to the cloud"}, {"date": "2024", "title": "One policy for all"},
                        {"date": "2025", "title": "The last box leaves", "highlight": True}]}
_EVENTS_3 = {"kicker": "Cutover plan", "headline": "Three weekends *move the whole estate*",
             "events": [{"date": "6 June", "title": "Head office and data centre", "text": "The largest change goes first."},
                        {"date": "20 June", "title": "European branches", "text": "Fourteen sites in one night."},
                        {"date": "4 July", "title": "Everyone else", "text": "Old circuits stay up for a week.",
                         "highlight": True}], "source": _SRC}
SAMPLES = {
    ("ring_list", "ladder"): [_LADDER_WIDE, _LIST_FULL, _LADDER_LONG],
    ("ring_list", "columns"): [_LIST_CARDS, _LIST_LEAD, _LIST_FIVE],
    ("bento", "strip"): [_TILES_NUM, _TILES_ICONS, _TILES_MIX],
    ("bento", "crown"): [{**_TILES_NUM, "headline": "Four numbers the board *asked to see*"},
                         {**_TILES_ICONS, "headline": "Every edge reports to *one place*"},
                         {**_TILES_MIX, "headline": "What the pilot *proved* in six sites"}],
    ("process", "chevrons"): [_STEPS_4, _STEPS_6, _STEPS_3],
    ("process", "arc"): [{**_STEPS_4, "headline": "From a box on the desk to *live traffic*"},
                         {**_STEPS_6, "headline": "A change is *checked five times* on its way out"},
                         {**_STEPS_3, "headline": "Getting a user *off the VPN* takes minutes"}],
    ("timeline", "stairs"): [_EVENTS_4, _EVENTS_7, _EVENTS_3],
    ("timeline", "ribbon"): [{**_EVENTS_4, "headline": "Each quarter *added* a piece"},
                             {**_EVENTS_7, "headline": "Seven years from MPLS *to one platform*"},
                             {**_EVENTS_3, "headline": "The estate moves over *three weekends*"}],
}
