"""Plug-in forms for five diagrams that had one layout each (2.0): a second composition for every one of them.

before_after  fold    one slide, read left to right: the old tools as separate small cards, a lit seam, one lit panel
flow          river   read top to bottom: sources along the top, the engine a full-width lit band, destinations below
venn          chain   the sets as Rings in a row, each name under its Ring, what they share lit where they overlap
funnel        steps   a staircase of equal steps, each set in by the same amount, the value inside, the stage beside it
dot_matrix    strip   a very large number over one band of dots that spans the slide, the counted share lit at its start

Each form plans its layout with one function (`_*_plan`): `fits` asks whether a plan exists, the form draws it, and a
form asked for by name with content it cannot hold hands the slide back to the archetype's original layout.
"""
from __future__ import annotations

import math

from ...core import emu
from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, diagram_headline, form, frame_motion, hand_back, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
ON_LIT = "FFFFFF"                   # words and marks on a lit feature panel
FLOOR = 6.3                         # diagrams end here (the source line is below)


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


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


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
    """A short label in a list of them (a tool's name, a stage): marked tabular, as a table's cells are."""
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


def _icon_names(items: list[dict], surface: str = "dark"):
    """The icon each item is drawn with, when every one of them has one (icons on every item or on none)."""
    from ..icons import find
    out = [find(str(it.get("icon") or it["title"]), surface) for it in items]
    return out if all(out) else None


# ================================================================== before_after: fold
def _fold_plan(spec: dict):
    b, a = spec.get("before"), spec.get("after")
    if not isinstance(b, dict) or not isinstance(a, dict) or not b.get("headline") or not a.get("headline"):
        return None
    items = [str(x) for x in (b.get("items") or [])]
    after = [str(x) for x in (a.get("items") or items)]
    n = len(items)
    if not 3 <= n <= 10 or len(after) != n:
        return None
    center = str(a.get("center") or "Cato SASE Platform")
    top = _diagram_top({"headline": a["headline"]}) + 0.16
    two = n > 5
    rows = math.ceil(n / 2) if two else n
    lw, gap, pad = 5.3, 1.5, 0.22
    rw = CW - lw - gap
    h_pt = _size([b["headline"]], "body_semibold", lw, 0.75, 18, 15, 1.1, 2)
    c_pt = _size([center], "headline", rw - 0.6 - 0.66, 0.5, 20, 15, 1.0, 1)
    if h_pt is None or c_pt is None:
        return None
    hh = _h(b["headline"], "body_semibold", h_pt, lw, 1.1)
    tag = 0.3 if b.get("kicker") else 0.0
    band = max(0.56, tag + hh) + 0.2
    caps = [b.get("caption"), a.get("caption")]
    cap_w = min(lw, rw - 0.6)
    cap_pt = _size(caps, "body", cap_w, 0.5, 13, 12, 1.15, 2)
    if cap_pt is None:
        return None
    cap_h = max([_h(t, "body", cap_pt, cap_w) for t in caps if t], default=0.0)
    foot = (cap_h + 0.18) if cap_h else 0.0
    room = FLOOR - top - 2 * pad - band - foot
    cap_rh, g = (0.8, 0.14) if rows <= 3 else (0.68, 0.12) if rows == 4 else (0.6, 0.1)
    rh = min(cap_rh, (room - g * (rows - 1)) / rows)
    if rh < 0.36:
        return None
    d = round(min(0.26, rh * 0.42), 3)
    lcw = (lw - 0.12) / 2 if two else lw
    rcw = (rw - 0.6 - (0.2 if two else 0.0)) / (2 if two else 1)
    hi = 17 if rh >= 0.7 else 16 if rh >= 0.56 else 14.5
    i_pt = _size(items + after, "body_semibold", min(lcw - 0.2 - d - 0.3, rcw - d - 0.16), rh - 0.08, hi, 12, 1.0, 1)
    if i_pt is None:
        return None
    block = 2 * pad + band + rows * rh + g * (rows - 1) + foot
    return {"items": items, "after": after, "center": center, "two": two, "rows": rows, "lw": lw, "gap": gap, "rw": rw,
            "pad": pad, "h_pt": h_pt, "hh": hh, "c_pt": c_pt, "tag": tag, "band": band, "cap_pt": cap_pt, "cap_h": cap_h,
            "rh": rh, "g": g, "d": d, "lcw": lcw, "rcw": rcw, "i_pt": i_pt, "block": block,
            "y0": top + max(0.0, (FLOOR - top - block) * 0.45)}


@form("before_after", "fold", original="classic", fits=lambda s: _fold_plan(s) is not None)
def before_after_fold(spec: dict, ctx: Ctx):
    """Before and after on one slide, read left to right: the old tools as separate small cards, a lit seam, and the
    same controls listed on one lit panel, with light crossing the seam on every row. For 3-10 short items."""
    from .signature import feature_panel
    plan = _fold_plan(spec)
    if plan is None:
        return hand_back("before_after", spec, ctx, "before_after 'fold' holds 3-10 short items, the same number on both "
                         "sides, and a platform name that fits one line; drawn as the pair of slides")
    b, a = spec["before"], spec["after"]
    rec = ctx.deck.add("before_after", "Title Only")
    rec.meta["variant"] = "fold"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, {"headline": a["headline"], **({"kicker": a["kicker"]} if a.get("kicker") else {})})
    frame_motion(m, kicker, head)
    items, after, two, rows = plan["items"], plan["after"], plan["two"], plan["rows"]
    lw, gap, rw, pad, band = plan["lw"], plan["gap"], plan["rw"], plan["pad"], plan["band"]
    rh, g, d, lcw, rcw, i_pt, block, y0 = (plan[k] for k in ("rh", "g", "d", "lcw", "rcw", "i_pt", "block", "y0"))
    n = len(items)
    xr, xs = L + lw + gap, L + lw + gap / 2
    lit = _lit(c)
    iy = y0 + pad
    ry0 = iy + band
    # ---- before: its own words, then one small card per tool
    by = iy + (band - 0.2 - plan["tag"] - plan["hh"]) / 2
    tag = c.text(L, by, lw, 0.24, plain(str(b["kicker"])).upper(), name="Before Tag", size=10.5, min_size=10.5,
                 font_role="body_semibold", color=_caption(c), spacing=1.2, max_lines=1, autofit=False,
                 balance=False) if b.get("kicker") else None
    bhead = c.text(L, by + plan["tag"], lw, plan["hh"] + 0.06, b["headline"], name="Before Heading", size=plan["h_pt"],
                   min_size=plan["h_pt"], font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=True)
    cards = []
    for i, label in enumerate(items):
        r_, k_ = divmod(i, 2) if two else (i, 0)
        w = lw if (two and i == n - 1 and n % 2) else lcw       # an odd last card runs the width, so every row ends at the seam
        x, y = L + k_ * (lcw + 0.12), ry0 + r_ * (rh + g)
        card = c.panel(x, y, w, rh, name=f"Before {i + 1}")
        mark = c.ring(x + 0.2 + d / 2, y + rh / 2, d, name=f"Before {i + 1} Mark", color=c.s["text_muted"], thickness=0.16,
                      role="diagram")[0]
        mark.container = card.id
        t = _cell(c, x + 0.2 + d + 0.14, y + 0.04, w - 0.2 - d - 0.14 - 0.16, rh - 0.08, label, name=f"Before {i + 1} Label",
                  size=i_pt, min_size=min(12, i_pt), color=c.s["text_secondary"], anchor="ctr", max_lines=1,
                  container=card.id, balance=False)
        cards.append((card, mark, t))
    cap_y = ry0 + rows * rh + g * (rows - 1) + 0.18
    bcap = c.text(L, cap_y, lw, plan["cap_h"] + 0.04, b["caption"], name="Before Caption", size=plan["cap_pt"],
                  min_size=plan["cap_pt"], color=_caption(c), max_lines=2, balance=True) if b.get("caption") else None
    # ---- the seam, and one link per row across it: quiet up to the seam, lit beyond it
    glow = fx.effects(fx.glow(lit, 7 * living.strength(c), 34)) if c.dark and living.strength(c) > 0 else ""
    seam = c.shape("rect", xs - 0.022, y0 - 0.04, 0.044, block + 0.08, name="Fold Seam", role="decor", overlap_ok=True,
                   fill_raw=fx.linear([(lit, 0, 0), (lit, 16, 92), (lit, 84, 92), (lit, 100, 0)], 90), line_raw=NOLINE,
                   effects_raw=glow)
    quiet, live, runs = [], [], []
    for r_ in range(rows):
        y = ry0 + r_ * (rh + g) + rh / 2
        p0, p1 = (L + lw + 0.07, y), (xr - 0.09, y)
        quiet.append(living.link(c, living.Path.line(p0, (xs - 0.06, y)), name=f"Row {r_ + 1} Before Link",
                                 color=c.s["text_muted"], width=1.0, dash="dash", lit=False, alpha=70))
        live.append(living.link(c, living.Path.line((xs + 0.06, y), p1), name=f"Row {r_ + 1} After Link", color=lit,
                                width=1.4, tail="triangle"))
        runs.append(living.Path.line(p0, (2 * xs - p0[0], y)))        # the seam is its midpoint: the light rests on it
    # ---- after: one lit panel that holds every control
    panel = feature_panel(c, xr, y0, rw, block, name="After Panel")
    rd = 0.46
    ring = c.ring(xr + 0.3 + rd / 2, iy + (band - 0.2) / 2, rd, name="Platform Ring", color=ON_LIT, thickness=0.17,
                  role="diagram")[0]
    ring.container = panel.id
    title = c.text(xr + 0.3 + rd + 0.2, iy, rw - 0.6 - rd - 0.2, band - 0.2, plan["center"], name="After Title",
                   size=plan["c_pt"], min_size=plan["c_pt"], font_role="headline", color=ON_LIT, anchor="ctr", max_lines=1,
                   container=panel.id, balance=False)
    rules = [_hairline(c, xr + 0.3, ry0 - 0.09, rw - 0.6, name="After Rule", color=ON_LIT, alpha=42)]
    entries = []
    for i, label in enumerate(after):
        r_, k_ = divmod(i, 2) if two else (i, 0)
        x, cy = xr + 0.3 + k_ * (rcw + 0.2), ry0 + r_ * (rh + g) + rh / 2
        dot = c.ring(x + d / 2, cy, d, name=f"After {i + 1} Mark", kind="disc", color=ON_LIT, role="diagram")[0]
        dot.container = panel.id
        t = _cell(c, x + d + 0.14, cy - rh / 2 + 0.04, rcw - d - 0.14, rh - 0.08, label, name=f"After {i + 1} Label",
                  size=i_pt, min_size=min(12, i_pt), font_role="body_semibold", color=ON_LIT, anchor="ctr", max_lines=1,
                  container=panel.id, balance=False)
        entries.append((dot, t))
    acap = c.text(xr + 0.3, cap_y, rw - 0.6, plan["cap_h"] + 0.04, a["caption"], name="After Caption", size=plan["cap_pt"],
                  min_size=plan["cap_pt"], color=ON_LIT, max_lines=2, container=panel.id,
                  balance=True) if a.get("caption") else None
    # ---- motion: the old state first, then the seam lights and the panel arrives through it
    m.add(tag, "fade", "after", dur=350)
    m.add(bhead, "fade", "with" if tag else "after", delay=60 if tag else 0, dur=420)
    for i, (card, mark, t) in enumerate(cards):
        m.add(card, "zoom_fade", "after" if i == 0 else "with", delay=i * 70, dur=380, scale_from=0.9)
        m.add(mark, "fade", "with", delay=i * 70 + 110, dur=300)
        m.add(t, "fade", "with", delay=i * 70 + 110, dur=300)
    m.add(bcap, "fade", "after", dur=400)
    m.add(seam, "wipe", m.step, direction="top", dur=600, level="subtle")
    for k, ln in enumerate(quiet):
        m.add(ln, "wipe", "with", direction="left", delay=150 + k * 60, dur=320)
    m.add(panel, "zoom_fade", "with", delay=380, dur=620, scale_from=0.94, level="subtle")
    halo = living.halo(c, None, panel, color=lit, prst="roundRect", pad=0.05, adj=_rr(c, rw + 0.1, block + 0.1))
    living.animate_halo(m, halo, delay=620, period=3400)
    m.add(ring, "zoom_fade", "with", delay=560, dur=500, scale_from=0.6, level="subtle")
    m.add(title, "fade", "with", delay=620, dur=420, level="subtle")
    m.add(rules[0], "wipe", "with", direction="left", delay=700, dur=420)
    for k, ln in enumerate(live):
        m.add(ln, "wipe", "with", direction="left", delay=640 + k * 60, dur=360)
    for i, (dot, t) in enumerate(entries):
        m.add(dot, "zoom_fade", "with", delay=760 + i * 60, dur=320, scale_from=0.4, level="subtle")
        m.add(t, "fade", "with", delay=780 + i * 60, dur=340, level="subtle")
    m.add(acap, "fade", "after", dur=400)
    for k, p in enumerate(runs):
        living.packets(c, m, p, name=f"Row {k + 1} Light", color=lit, count=1, speed=1.0, rest=900, delay=1500 + 240 * k,
                       t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== flow: river
def _ends(spec: dict, key: str):
    raw = spec.get(key)
    if not isinstance(raw, list) or not 1 <= len(raw) <= 5:
        return None
    out = [{"title": it} if isinstance(it, str) else it for it in raw]
    return out if all(isinstance(it, dict) and it.get("title") for it in out) else None


def _river_plan(spec: dict):
    srcs, dsts = _ends(spec, "sources"), _ends(spec, "destinations")
    core = spec.get("core") or {}
    if srcs is None or dsts is None or not isinstance(core, dict):
        return None
    title = str(core.get("title") or "Cato SASE Platform")
    stages = [str(x) for x in (core.get("items") or [])]
    raw = spec.get("labels") or []
    if len(stages) > 8 or not isinstance(raw, list) or len(raw) > 3:
        return None
    labels = [plain(str(x)) if x else "" for x in raw] + [""] * (3 - len(raw))
    gut = 1.9 if any(labels) else 0.0                 # row names stand in a gutter at the left margin
    for t in labels:                                  # set in spaced capitals, two lines at most
        ft = textfit.fit(t.upper(), "body_semibold", (gut - 0.34) * 72, 0.54 * 72, 10.5, 10.5, 1.1, max_lines=2, spacing_pt=1.2)
        if t and (not ft.fits or ft.broken_word):
            return None
    x0, w = L + gut, CW - gut
    icons = _icon_names(srcs + dsts) is not None
    if not icons and any(it.get("icon") for it in srcs + dsts):
        return None                                   # some icons, not all: the original draws the ones it finds
    top = _diagram_top(spec) + 0.2
    floor = FLOOR if spec.get("source") else 6.4
    ch = 0.66
    cw = lambda k: min(4.6, w) if k == 1 else (w - (k - 1) * 0.24) / k   # noqa: E731
    t_w = min(cw(len(srcs)), cw(len(dsts))) - 0.36 - (0.56 if icons else 0.0)
    titles = [it["title"] for it in srcs + dsts]
    t_pt = _size(titles, "body_semibold", t_w, ch - 0.14, 16, 12.5, 1.05, 1) or \
        _size(titles, "body_semibold", t_w, ch - 0.14, 15, 12, 1.05, 2)
    c_pt = _size([title], "headline", 3.6, 0.5, 21, 16, 1.0, 1)
    if t_pt is None or c_pt is None:
        return None
    tb = 0.3 + 0.5 + 0.18 + _one_line(title, "headline", c_pt) + 0.1      # the band's left edge to the end of its title
    pill = None
    if stages:
        area = w - tb - 0.4 - 0.3
        for rows in (1, 2):
            if rows == 2 and len(stages) < 4:
                break
            per = math.ceil(len(stages) / rows)
            pw = min(3.0, (area - (per - 1) * 0.1) / per)
            p_pt = _size(stages, "body_semibold", pw - 0.24, 0.3, 14, 12, 1.0, 1)
            if p_pt is not None:
                pill = {"rows": rows, "per": per, "pw": pw, "pt": p_pt, "area": area}
                break
        if pill is None:
            return None
    bh = 1.42 if pill and pill["rows"] == 2 else 1.0
    gap = min(1.15, (floor - top - 2 * ch - bh) / 2)
    if gap < 0.5:
        return None
    block = 2 * ch + bh + 2 * gap
    return {"srcs": srcs, "dsts": dsts, "title": title, "stages": stages, "labels": labels, "gut": gut, "x0": x0, "w": w,
            "icons": icons, "ch": ch, "cw": cw, "t_pt": t_pt, "c_pt": c_pt, "tb": tb, "pill": pill, "bh": bh, "gap": gap,
            "y0": top + (floor - top - block) / 2}


@form("flow", "river", original="classic", fits=lambda s: _river_plan(s) is not None)
def flow_river(spec: dict, ctx: Ctx):
    """The data path read top to bottom: sources along the top, the engine as one lit band across the slide with its
    stages inside, destinations along the bottom, and light running down every link. For 1-5 ends on each side."""
    from ..icons import find
    from .signature import feature_panel
    plan = _river_plan(spec)
    if plan is None:
        return hand_back("flow", spec, ctx, "flow 'river' holds 1-5 sources and destinations with short titles and up to 8 "
                         "short stages; drawn left to right")
    rec = ctx.deck.add("flow", "Title Only")
    rec.meta["variant"] = "river"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    srcs, dsts, x0, w, ch, bh, gap, t_pt = (plan[k] for k in ("srcs", "dsts", "x0", "w", "ch", "bh", "gap", "t_pt"))
    lit = _lit(c)
    sy = plan["y0"]
    by = sy + ch + gap
    dy = by + bh + gap
    names = [find(str(it.get("icon") or it["title"]), c.surface_name) for it in srcs + dsts] if plan["icons"] else []
    icons = bool(names) and all(names)

    def row(items, y, prefix, icon_names):
        k = len(items)
        cw = plan["cw"](k)
        xa = x0 + (w - (k * cw + (k - 1) * 0.24)) / 2
        out = []
        for i, it in enumerate(items):
            x = xa + i * (cw + 0.24)
            card = c.panel(x, y, cw, ch, name=f"{prefix} {i + 1}")
            room = cw - 0.36 - (0.56 if icons else 0.0)
            tw = min(room, textfit.measure(plain(str(it["title"])), "body_semibold", t_pt, room * 72, 1.05).width_pt / 72 + 0.1)
            gx = x + (cw - tw - (0.56 if icons else 0.0)) / 2
            ic = None
            if icons:
                on = card.fill if card.fill and len(card.fill) == 6 else None
                ic = c.icon(icon_names[i], gx, y + (ch - 0.42) / 2, 0.42, label=plain(str(it["title"])),
                            el_name=f"{prefix} {i + 1} Icon", on=on)
                ic.container = card.id
            tx = c.text(gx + (0.56 if icons else 0.0), y + 0.05, tw, ch - 0.1, it["title"], name=f"{prefix} {i + 1} Label",
                        size=t_pt, min_size=min(12, t_pt), font_role="body_semibold", anchor="ctr", line_spacing=1.05,
                        align="l" if icons else "ctr", max_lines=2, container=card.id, balance=False)
            out.append((card, ic, tx, x + cw / 2))
        return out

    top_row = row(srcs, sy, "Source", names[:len(srcs)])
    bot_row = row(dsts, dy, "Destination", names[len(srcs):])
    # ---- the engine: one lit band, its name at the left and its stages as wells inside it
    bandp = feature_panel(c, x0, by, w, bh, name="Engine Band")
    rd, pill = 0.5, plan["pill"]
    tw = _one_line(plan["title"], "headline", plan["c_pt"]) + 0.1
    gx = x0 + 0.3 if pill else x0 + (w - rd - 0.18 - tw) / 2
    ring = c.ring(gx + rd / 2, by + bh / 2, rd, name="Engine Ring", color=ON_LIT, thickness=0.17, role="diagram")[0]
    ring.container = bandp.id
    ct = c.text(gx + rd + 0.18, by + 0.1, tw, bh - 0.2, plan["title"], name="Core Title", size=plan["c_pt"],
                min_size=plan["c_pt"], font_role="headline", color=ON_LIT, anchor="ctr", max_lines=1, container=bandp.id,
                balance=False)
    wells, rule = [], None
    if pill:
        rule = _hairline(c, x0 + plan["tb"] + 0.2, by + 0.2, 0, name="Engine Rule", vertical=True, length=bh - 0.4,
                         color=ON_LIT, alpha=46)
        ax, per, pw, n_r = x0 + plan["tb"] + 0.4, pill["per"], pill["pw"], pill["rows"]
        ph = 0.44 if n_r == 1 else 0.4
        py = by + (bh - (n_r * ph + (n_r - 1) * 0.12)) / 2
        for j, name in enumerate(plan["stages"]):
            r_, k_ = divmod(j, per)
            in_row = per if r_ < n_r - 1 else len(plan["stages"]) - per * (n_r - 1)
            px = ax + (pill["area"] - (in_row * pw + (in_row - 1) * 0.1)) / 2 + k_ * (pw + 0.1)
            well = c.shape("roundRect", px, py + r_ * (ph + 0.12), pw, ph, name=f"Stage {j + 1}", role="panel",
                           adj=_rr(c, pw, ph, 0.08), container=bandp.id,
                           fill_raw=fx.linear([("002C28", 0, 48), ("002C28", 100, 30)], 90),
                           line_raw='<a:ln w="9525"><a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="30000"/></a:srgbClr>'
                                    '</a:solidFill></a:ln>', effects_raw="")
            well.fill = "003E34"
            t = _cell(c, px + 0.12, py + r_ * (ph + 0.12), pw - 0.24, ph, name, name=f"Stage {j + 1} Label", size=pill["pt"],
                      min_size=pill["pt"], font_role="body_semibold", color=ON_LIT, align="ctr", anchor="ctr", max_lines=1,
                      container=well.id, balance=False)
            wells.append((well, t))
    # ---- row names in the gutter, and the links: straight down into the band, straight down out of it
    labs = []
    for j, (lab, cy) in enumerate(zip(plan["labels"], (sy + ch / 2, by + bh / 2, dy + ch / 2))):
        if lab:
            labs.append(c.text(L, cy - 0.27, plan["gut"] - 0.34, 0.54, lab.upper(), name=f"Row {j + 1} Label", size=10.5,
                               min_size=10.5, font_role="body_semibold", color=c.accent_text if j == 1 else _caption(c),
                               spacing=1.2, line_spacing=1.1, anchor="ctr", max_lines=2, autofit=False, balance=False))
    ins = [living.Path.line((xc, sy + ch + 0.06), (xc, by - 0.08)) for _, _, _, xc in top_row]
    outs = [living.Path.line((xc, by + bh + 0.06), (xc, dy - 0.08)) for _, _, _, xc in bot_row]
    in_links = [living.link(c, p, name=f"Ingress {i + 1}", color=lit, width=1.4, tail="triangle") for i, p in enumerate(ins)]
    out_links = [living.link(c, p, name=f"Egress {i + 1}", color=lit, width=1.4, tail="triangle") for i, p in enumerate(outs)]
    # ---- motion: top row, down into the band, down to the bottom row
    m.stagger(labs, "fade", first="after", gap=120, dur=400, level="subtle")
    for k, (card, ic, tx, _) in enumerate(top_row):
        m.add(card, "float_up", "after" if (k == 0 and not labs) else "with", delay=k * 80, dur=420, offset=0.02, level="subtle")
        m.add(ic, "fade", "with", delay=k * 80 + 120, dur=320, level="subtle")
        m.add(tx, "fade", "with", delay=k * 80 + 120, dur=320, level="subtle")
    for k, ln in enumerate(in_links):
        m.add(ln, "wipe", "after" if k == 0 else "with", direction="top", delay=k * 60, dur=420)
    m.add(bandp, "zoom_fade", m.step, dur=620, scale_from=0.94, level="subtle")
    halo = living.halo(c, None, bandp, color=lit, prst="roundRect", pad=0.05, adj=_rr(c, w + 0.1, bh + 0.1))
    living.animate_halo(m, halo, delay=350, period=3400)
    m.add(ring, "zoom_fade", "with", delay=200, dur=520, scale_from=0.6, level="subtle")
    m.add(ct, "fade", "with", delay=280, dur=420, level="subtle")
    m.add(rule, "wipe", "with", direction="top", delay=340, dur=380)
    for j, (well, t) in enumerate(wells):
        m.add(well, "fade", "with", delay=400 + j * 70, dur=340)
        m.add(t, "fade", "with", delay=440 + j * 70, dur=340)
    for k, ln in enumerate(out_links):
        m.add(ln, "wipe", m.step if k == 0 else "with", direction="top", delay=k * 60, dur=420)
    for k, (card, ic, tx, _) in enumerate(bot_row):
        m.add(card, "float_up", "with", delay=200 + k * 80, dur=420, offset=0.02, level="subtle")
        m.add(ic, "fade", "with", delay=320 + k * 80, dur=320, level="subtle")
        m.add(tx, "fade", "with", delay=320 + k * 80, dur=320, level="subtle")
    if spec.get("packet", True) and gap >= 0.9:        # a shorter link has no room for a light at rest
        for k, p in enumerate(ins):
            living.packets(c, m, p, name=f"Ingress {k + 1} Traffic", color=lit, speed=0.9, rest=900, delay=600 + 260 * k,
                           t0=0.4 + 0.1 * (k % 3))
        for k, p in enumerate(outs):
            living.packets(c, m, p, name=f"Egress {k + 1} Traffic", color=lit, speed=0.9, rest=900, delay=900 + 260 * k,
                           t0=0.36 + 0.1 * ((k + 1) % 3))
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== venn: chain
def _chain_plan(spec: dict):
    raw = spec.get("sets")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 3:
        return None
    names = [str(s if isinstance(s, str) else ((s or {}).get("title") or "")) for s in raw]
    if not all(plain(n).strip() for n in names):
        return None
    k = len(names)
    center = str(spec.get("center") or "Cato")
    lead = spec.get("lead")
    top = _diagram_top(spec) + 0.24
    room = FLOOR - top
    # Two sets share one lens and its name sits inside it. Three sets in a row share two lenses: the name is set once
    # above the chain, with a lit bracket down into both lenses (printed in each lens it read as two different things).
    brk = k == 3
    ds = (3.6, 3.4, 3.2, 3.0) if lead else (3.9, 3.7, 3.5, 3.3, 3.1)
    if brk:
        ds += (2.8, 2.6)                              # the lenses carry no words, so smaller Rings still read
    for d in ds:
        s = 0.7 * d                                   # centre to centre: two neighbours share a lens 0.3 d wide
        l_pt = _size(names, "body_semibold", s - 0.3, 0.8, 20, 14, 1.05, 2)
        if l_pt is None:
            return None                               # a smaller Ring only has less room
        c_w, legs = 0.0, False
        if brk:
            # One line over the middle Ring. A short name sits between the two lens centres with an arm turning down
            # from each side of it; a long one spans past both centres and the arms drop straight from under it.
            # A name that ends close to a lens centre fits neither way at that size.
            c_pt = None
            for arm in (0.4, 0.3):                    # arms with a clear level run first, shorter ones if need be
                for pt in (20, 19, 18, 17, 16, 15, 14):
                    c_w = _one_line(plain(center), "body_bold", pt) + 0.1
                    legs = c_w / 2 >= s / 2 + 0.1
                    if c_w <= 2 * s - 0.3 and (legs or c_w / 2 + arm <= s / 2):
                        c_pt = pt
                        break
                if c_pt is not None:
                    break
            if c_pt is None:
                continue
        else:
            c_pt = _size([center], "body_bold", 0.3 * d - 0.3, d * 0.34, 20, 10.5, 1.0, 3)
            if c_pt is None:
                return None
        lab_h = max(_h(n, "body_semibold", l_pt, s - 0.3, 1.05) for n in names)
        c_h = textfit.text_height_pt(1, "body_bold", c_pt, 1.0) / 72 if brk else 0.0
        head = (c_h + 0.26) if brk else 0.0           # the shared name and its clearance above the Ring tops
        if head + d + 0.2 + lab_h > room:
            continue
        chain_w = d + (k - 1) * s
        lead_w, lead_pt = 0.0, 0
        if lead:
            lead_w = min(4.8, CW - chain_w - 0.7)
            lead_pt = _size([lead], "body", lead_w, d - 0.2, 19, 14, 1.25) if lead_w >= 3.0 else None
            if lead_pt is None:
                continue
        block = head + d + 0.2 + lab_h
        return {"names": names, "center": center, "d": d, "s": s, "l_pt": l_pt, "c_pt": c_pt, "lab_h": lab_h,
                "brk": brk, "c_h": c_h, "c_w": c_w, "legs": legs, "head": head, "chain_w": chain_w, "lead_w": lead_w,
                "lead_pt": lead_pt,
                "y0": top + (room - block) * 0.45}
    return None


def _lens_path(w: float, h: float, r: float, theta: float) -> str:
    """The almond two equal circles share, in the box of the shape: down the left circle's edge, back up the right one's."""
    e, sw = emu(r), int(2 * theta * 60000)
    return (f'<a:path w="{emu(w)}" h="{emu(h)}"><a:moveTo><a:pt x="{emu(w / 2)}" y="0"/></a:moveTo>'
            f'<a:arcTo wR="{e}" hR="{e}" stAng="{int((360 - theta) * 60000)}" swAng="{sw}"/>'
            f'<a:arcTo wR="{e}" hR="{e}" stAng="{int((180 - theta) * 60000)}" swAng="{sw}"/><a:close/></a:path>')


@form("venn", "chain", original="classic", fits=lambda s: _chain_plan(s) is not None)
def venn_chain(spec: dict, ctx: Ctx):
    """The sets as Rings linked in a row, each named under its Ring, and what they share lit where they overlap
    (with three sets, named once above the chain with a lit bracket into both overlaps). Suits two or three domains
    and a shared idea of a word or two."""
    plan = _chain_plan(spec)
    if plan is None:
        return hand_back("venn", spec, ctx, "venn 'chain' holds 2-3 sets with short names and a centre of a word or two; "
                         "drawn as the cluster")
    rec = ctx.deck.add("venn", "Title Only")
    rec.meta["variant"] = "chain"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    names, d, s = plan["names"], plan["d"], plan["s"]
    k, r = len(names), plan["d"] / 2
    lit = _lit(c)
    cy = plan["y0"] + plan["head"] + r
    if plan["lead_w"]:
        a0 = L + plan["lead_w"] + 0.7
        xa = a0 + (R - a0 - plan["chain_w"]) / 2
    else:
        xa = L + (CW - plan["chain_w"]) / 2
    xs = [xa + r + i * s for i in range(k)]
    lead = None
    if plan["lead_w"]:
        lh = _h(spec["lead"], "body", plan["lead_pt"], plan["lead_w"], 1.25)
        lead = c.text(L, cy - lh / 2, plan["lead_w"], lh + 0.06, spec["lead"], name="Venn Lead", size=plan["lead_pt"],
                      min_size=plan["lead_pt"], color=c.s["text_secondary"], line_spacing=1.25, balance=True)
    st = living.strength(c)
    rings, labs = [], []
    for i, (name, x) in enumerate(zip(names, xs)):
        rings.append(c.ring(x, cy, d, name=f"Set {i + 1} Ring", thickness=0.032, color=c.s["brand"], role="diagram",
                            effects_raw=fx.effects(fx.glow(c.s["accent"], 6 * st, 30 * st)) if c.dark and st > 0 else None)[0])
        labs.append(c.text(x - (s - 0.3) / 2, cy + r + 0.2, s - 0.3, plan["lab_h"] + 0.04, name, name=f"Set {i + 1} Label",
                           size=plan["l_pt"], min_size=plan["l_pt"], font_role="body_semibold", align="ctr", line_spacing=1.05,
                           max_lines=2, balance=True))
    # ---- what two neighbours share: the lens between them, lit
    hh = math.sqrt(r * r - (s / 2) ** 2)
    theta = math.degrees(math.atan2(hh, s / 2))
    lw = d - s
    lenses = []
    for j in range(k - 1):
        lx = xs[j] + s / 2 - lw / 2
        if c.dark:
            fill = fx.radial([("128461", 0, 96), ("005543", 100, 94)], cx=50, cy=38)
            line = (f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{c.s["accent"]}"><a:alpha val="60000"/></a:srgbClr>'
                    f'</a:solidFill></a:ln>')
            eff = fx.effects(fx.glow(c.s["accent"], 9 * st, 30 * st)) if st > 0 else ""
        else:
            fill, line = fx.linear([("128461", 0, None), ("006F53", 100, None)], 90), NOLINE
            eff = fx.effects(fx.shadow("md", "002C28"))
        lens = c.custom_shape(lx, cy - hh, lw, 2 * hh, _lens_path(lw, 2 * hh, r, theta), name=f"Shared {j + 1}", role="diagram",
                              fill_raw=fill, line_raw=line, effects_raw=eff, descr=f"What {plain(names[j])} and "
                              f"{plain(names[j + 1])} share: {plain(plan['center'])}")
        lens.fill = "005543" if c.dark else "006F53"
        t = None
        if not plan["brk"]:
            bh = d * 0.34
            t = c.text(lx + 0.15, cy - bh / 2, lw - 0.3, bh, plan["center"], name=f"Shared {j + 1} Label",
                       size=plan["c_pt"], min_size=min(10.5, plan["c_pt"]), font_role="body_bold", color=ON_LIT,
                       align="ctr", anchor="ctr", max_lines=3, line_spacing=1.0, container=lens.id, balance=False)
        lenses.append((lens, t))
    # ---- three sets: the shared name once, over the middle Ring, and a lit bracket from it down into both lenses.
    # Each arm drops through the notch where two Rings cross and lands on the lens's top point, touching no outline.
    shared, arms = None, []
    if plan["brk"]:
        c_w = plan["c_w"]
        yb = plan["y0"] + plan["c_h"] / 2
        shared = c.text(xs[1] - c_w / 2, plan["y0"], c_w, plan["c_h"] + 0.04, plan["center"], name="Shared Label",
                        size=plan["c_pt"], min_size=plan["c_pt"], font_role="body_bold", color=c.accent_text,
                        align="ctr", max_lines=1, line_spacing=1.0, autofit=False, balance=False)
        for j, side in ((0, -1), (1, 1)):
            lcx = xs[j] + s / 2
            if plan["legs"]:                          # the name spans this lens's centre: straight down from under it
                arm = living.Path.line((lcx, plan["y0"] + plan["c_h"] + 0.1), (lcx, cy - hh - 0.05))
            else:
                x_in = xs[1] + side * (c_w / 2 + 0.12)
                arm = living.fillet([(x_in, yb), (lcx, yb), (lcx, cy - hh - 0.05)], radius=0.16)
            arms.append(living.link(c, arm, name=f"Shared {j + 1} Bracket", color=lit, width=1.25, tail="triangle"))
    m.add(lead, "fade", "after", dur=500)
    for i, (ring, lab) in enumerate(zip(rings, labs)):
        m.add(ring, "zoom_fade", "after" if i == 0 else m.step, dur=600, scale_from=0.8, level="subtle")
        m.add(lab, "fade", "with", delay=200, dur=450, level="subtle")
    for j, (lens, t) in enumerate(lenses):
        m.add(lens, "zoom_fade", "after" if j == 0 else "with", delay=j * 220, dur=650, scale_from=0.5, level="subtle")
        m.add(t, "fade", "with", delay=j * 220 + 260, dur=400, level="subtle")
    m.add(shared, "fade", "after", dur=450, level="subtle")
    for j, arm in enumerate(arms):
        m.add(arm, "wipe", "with", direction="top", delay=200 + j * 120, dur=500)
    # a comet runs the outline of the whole chain: over every Ring, back along the bottom
    loop = living.arc(xs[0], cy, r, 180, 360 - theta)
    for i in range(1, k):
        loop.then(living.arc(xs[i], cy, r, 180 + theta, (360 - theta) if i < k - 1 else 360))
    for i in range(k - 1, -1, -1):
        loop.then(living.arc(xs[i], cy, r, 0 if i == k - 1 else theta, (180 - theta) if i else 180))
    loop.closed = True
    living.packets(c, m, loop, name="Chain Comet", color=lit, count=1, size=0.14, tail=3, speed=1.5, t0=0.07, delay=700)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== funnel: steps
def _steps_plan(spec: dict):
    st = spec.get("stages")
    if not isinstance(st, list) or not 3 <= len(st) <= 6 or any(not isinstance(x, dict) or not x.get("title") for x in st):
        return None
    n = len(st)
    top = _diagram_top(spec) + 0.2
    room = FLOOR - top
    side = [((x["title"] if x.get("value") else x.get("label")), x.get("text")) for x in st]
    has_side = any(a or b for a, b in side)
    # every step is the same width, each set in by the same amount: a staircase reads as order, never as size
    # (2.0 review: bars that shortened evenly read as a bar chart, 1.2M drawn 2.4 times the bar for 3)
    cap_bh, v_hi, t_hi, x_hi = {3: (1.08, 40, 19, 15.5), 4: (0.9, 34, 17.5, 14.5), 5: (0.74, 28, 16, 13.5),
                                6: (0.62, 24, 15, 12.5)}[n]
    if has_side:                                      # as wide as the widest value needs, the rest left to the words
        di = 0.5 if n <= 4 else 0.42
        need = max(_one_line(str(x["value"]), "headline", v_hi) if x.get("value") else
                   _one_line(x["title"], "body_semibold", round(v_hi * 0.7)) / 2 for x in st)
        wc = min(5.6, CW - (n - 1) * di - 0.36 - 4.4, max(3.4, need + 1.1))
    else:
        di = min(1.2, (CW - 7.4) / (n - 1))
        wc = 7.4
    x0 = L if has_side else L + (CW - (n - 1) * di - wc) / 2
    xs = [x0 + i * di for i in range(n)]
    ws = [wc] * n
    gap = 0.2 if n <= 4 else 0.16 if n == 5 else 0.13
    bh = min(cap_bh, (room - gap * (n - 1)) / n)
    if bh < 0.5:
        return None
    v_pt, n_pt = v_hi, round(v_hi * 0.7)
    for x, w in zip(st, ws):                          # one size for every value, set by the longest of them
        if x.get("value"):
            v_pt = _size([str(x["value"])], "headline", w - 0.64, bh - 0.06, v_pt, 18, 1.0, 1)
        else:
            n_pt = _size([x["title"]], "body_semibold", w - 0.64, bh - 0.1, n_pt, 12.5, 1.05, 2)
        if v_pt is None or n_pt is None:
            return None
    sw = R - (xs[-1] + wc + 0.36)                     # what a stage is, beside its step: as wide as the lowest one allows
    t_pt = x_pt = 0
    hs = [0.0] * n
    if has_side:
        t_pt = _size([a for a, _ in side], "body_semibold", sw, 0.42, t_hi, 13, 1.0, 1)
        if t_pt is None:
            return None
        for x_pt in (x_hi, x_hi - 1, 12.5, 12):
            hs = [(_h(a, "body_semibold", t_pt, sw, 1.0) if a else 0.0) + (_h(b, "body", x_pt, sw) if b else 0.0)
                  + (0.05 if a and b else 0.0) for a, b in side]
            if max(hs) <= bh + gap - 0.1:
                break
        else:
            return None
    block = n * bh + (n - 1) * gap
    return {"st": st, "side": side, "has_side": has_side, "xs": xs, "ws": ws, "bh": bh, "gap": gap, "v_pt": v_pt, "n_pt": n_pt,
            "t_pt": t_pt, "x_pt": x_pt, "hs": hs, "sw": sw, "y0": top + (room - block) * 0.45}


@form("funnel", "steps", original="classic", fits=lambda s: _steps_plan(s) is not None)
def funnel_steps(spec: dict, ctx: Ctx):
    """The stages as a staircase of equal steps, each set in from the one above by the same amount, the value inside
    each step and what the stage is right beside it; the stage that matters is the lit one. The steps never change
    length, so nothing reads as a bar drawn to scale. For 3-6 stages with a short value each."""
    from .signature import feature_panel
    plan = _steps_plan(spec)
    if plan is None:
        return hand_back("funnel", spec, ctx, "funnel 'steps' holds 3-6 stages with a short value and up to two lines of "
                         "text each; drawn as the funnel")
    rec = ctx.deck.add("funnel", "Title Only")
    rec.meta["variant"] = "steps"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    st, ws, bh, gap, sw = plan["st"], plan["ws"], plan["bh"], plan["gap"], plan["sw"]
    n = len(st)
    lit_i = next((i for i, x in enumerate(st) if x.get("highlight")), n - 1)
    made, lit_bar = [], None
    for i, x in enumerate(st):
        y, w, on, bx = plan["y0"] + i * (bh + gap), ws[i], i == lit_i, plan["xs"][i]
        bar = feature_panel(c, bx, y, w, bh, name=f"Stage {i + 1}") if on else c.panel(bx, y, w, bh, name=f"Stage {i + 1}")
        if on:
            lit_bar = bar
        if x.get("value"):
            val = c.text(bx + 0.32, y + 0.03, w - 0.64, bh - 0.06, str(x["value"]), name=f"Stage {i + 1} Value",
                         size=plan["v_pt"], min_size=plan["v_pt"], font_role="headline", color=ON_LIT if on else c.s["text"],
                         anchor="ctr", max_lines=1, line_spacing=1.0, container=bar.id, autofit=False, balance=False)
        else:
            val = c.text(bx + 0.32, y + 0.05, w - 0.64, bh - 0.1, x["title"], name=f"Stage {i + 1} Name", size=plan["n_pt"],
                         min_size=plan["n_pt"], font_role="body_semibold", color=ON_LIT if on else c.s["text"], anchor="ctr",
                         max_lines=2, line_spacing=1.05, container=bar.id, balance=True)
        a, b = plan["side"][i]
        sx, ty = bx + w + 0.36, y + bh / 2 - plan["hs"][i] / 2
        title = text = None
        if a:
            th = _h(a, "body_semibold", plan["t_pt"], sw, 1.0)
            title = c.text(sx, ty, sw, th + 0.04, a, name=f"Stage {i + 1} Title", size=plan["t_pt"], min_size=plan["t_pt"],
                           font_role="body_semibold", color=c.accent_text if on else c.s["text"], max_lines=1,
                           line_spacing=1.0, balance=False)
            ty += th + 0.05
        if b:
            text = c.text(sx, ty, sw, _h(b, "body", plan["x_pt"], sw) + 0.05, b, name=f"Stage {i + 1} Text",
                          size=plan["x_pt"], min_size=plan["x_pt"], color=c.s["text_secondary"], balance=True)
        made.append((bar, val, title, text))
    for i, (bar, val, title, text) in enumerate(made):
        m.add(bar, "wipe", "after" if i == 0 else "with", direction="left", delay=i * 240, dur=520, level="subtle")
        m.add(val, "fade", "with", delay=i * 240 + 240, dur=380, level="subtle")
        m.add(title, "fade", "with", delay=i * 240 + 320, dur=380)
        m.add(text, "fade", "with", delay=i * 240 + 380, dur=380)
    if lit_bar is not None:
        halo = living.halo(c, None, lit_bar, color=_lit(c), prst="roundRect", pad=0.05, adj=_rr(c, lit_bar.w + 0.1, bh + 0.1))
        living.animate_halo(m, halo, delay=240 * n + 200, period=3200)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== dot_matrix: strip
STRIP_MAX = 500                     # past this the band's dots blur into a halftone (2.0 review: 2,400 read as texture)


def _dots_path(xs: list, r: float, w: float, h: float) -> str:
    """One <a:path> drawing every dot as a closed circle (EMU of the shape box)."""
    re_ = emu(r)
    parts = []
    for x, y in xs:
        cx, cy = emu(x), emu(y)
        parts.append(f'<a:moveTo><a:pt x="{cx + re_}" y="{cy}"/></a:moveTo>'
                     f'<a:arcTo wR="{re_}" hR="{re_}" stAng="0" swAng="21600000"/><a:close/>')
    return f'<a:path w="{emu(w)}" h="{emu(h)}">{"".join(parts)}</a:path>'


def _strip_plan(spec: dict):
    try:
        total, count = int(spec["total"]), int(spec.get("count") or 0)
    except (KeyError, TypeError, ValueError):
        return None
    if not 10 <= total <= STRIP_MAX or not spec.get("value") or not spec.get("label"):
        return None
    count = max(0, min(count, total))
    top = _diagram_top(spec) + 0.18
    value = plain(str(spec["value"]))
    v_pt = _size([value], "headline", 6.0, 2.4, 132, 72, 0.9, 1)
    if v_pt is None:
        return None
    vw = _one_line(value, "headline", v_pt) + 0.12
    vh = textfit.text_height_pt(1, "headline", v_pt, 0.9) / 72
    tx = L + vw + 0.56
    tw = min(6.8, R - tx)
    l_pt = _size([spec["label"]], "body_semibold", tw, 1.4, 24, 16, 1.15, 3)
    c_pt = _size([spec.get("context")], "body", tw, 1.3, 16, 13, 1.25, 4)
    if l_pt is None or c_pt is None:
        return None
    lh = _h(spec["label"], "body_semibold", l_pt, tw)
    xh = _h(spec["context"], "body", c_pt, tw, 1.25) if spec.get("context") else 0.0
    words = lh + ((0.14 + xh) if xh else 0.0)
    zone = max(vh, words)
    cap = 0.36 if spec.get("caption") else 0.0
    hb = min(2.1, FLOOR - top - zone - 0.4 - cap)
    if hb < 0.45:
        return None
    # dots of radius 0.31 pitch: `cols` of them span (cols - 0.38) pitches, edge to edge
    tall = lambda r: (r - 0.38) * CW / (math.ceil(total / r) - 0.38)   # noqa: E731
    rows = 1                                          # the most rows whose band still spans the width inside its height
    while tall(rows + 1) <= hb:
        rows += 1
    rows = next((r for r in range(rows, max(1, int(rows * 0.6)) - 1, -1) if total % r == 0), rows)   # a full last column
    cols = math.ceil(total / rows)
    pitch = min(CW / (cols - 0.38), hb / (rows - 0.38))
    block = zone + 0.4 + (rows - 0.38) * pitch + cap
    return {"total": total, "count": count, "value": value, "v_pt": v_pt, "vw": vw, "vh": vh, "tx": tx, "tw": tw,
            "l_pt": l_pt, "c_pt": c_pt, "lh": lh, "xh": xh, "words": words, "zone": zone, "rows": rows, "cols": cols,
            "pitch": pitch, "y0": top + max(0.0, (FLOOR - top - block) * 0.45)}


@form("dot_matrix", "strip", original="classic", fits=lambda s: _strip_plan(s) is not None)
def dot_matrix_strip(spec: dict, ctx: Ctx):
    """A very large number with what it means beside it, over one band of dots that spans the slide: every dot is one
    unit, and the counted share is lit at the start of the band. Suits a share of a whole up to 500 units, where each
    dot can still be told from its neighbours; a larger total goes to the kind's other layouts."""
    plan = _strip_plan(spec)
    if plan is None:
        return hand_back("dot_matrix", spec, ctx, "dot_matrix 'strip' holds 10-500 dots, a short number and a label of "
                         "up to three lines; drawn as the grid")
    rec = ctx.deck.add("dot_matrix", "Title Only")
    rec.meta["variant"] = "strip"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    total, count, rows, cols, pitch = (plan[k] for k in ("total", "count", "rows", "cols", "pitch"))
    y0, zone, tx, tw = plan["y0"], plan["zone"], plan["tx"], plan["tw"]
    val = c.text(L, y0 + (zone - plan["vh"]) / 2, plan["vw"], plan["vh"] + 0.04, plan["value"], name="Hero Number",
                 role="title", number=True, size=plan["v_pt"], min_size=plan["v_pt"], font_role="headline",
                 color=c.s["accent"], max_lines=1, autofit=False, line_spacing=0.9, balance=False)
    rule = _hairline(c, L + plan["vw"] + 0.28, y0 + 0.08, 0, name="Number Rule", vertical=True, length=zone - 0.16)
    ty = y0 + (zone - plan["words"]) / 2
    lab = c.text(tx, ty, tw, plan["lh"] + 0.05, spec["label"], name="Number Label", size=plan["l_pt"], min_size=plan["l_pt"],
                 font_role="body_semibold", max_lines=3, balance=True)
    ctxt = c.text(tx, ty + plan["lh"] + 0.14, tw, plan["xh"] + 0.06, spec["context"], name="Context", size=plan["c_pt"],
                  min_size=plan["c_pt"], color=c.s["text_secondary"], line_spacing=1.25, max_lines=4,
                  balance=True) if spec.get("context") else None
    # ---- the band: dots fill column by column, so the counted share is a lit block at its start
    by = y0 + zone + 0.4
    rr = pitch * 0.31
    W, H = (cols - 1) * pitch + 2 * rr, (rows - 1) * pitch + 2 * rr
    pts = [((k // rows) * pitch + rr, (k % rows) * pitch + rr) for k in range(total)]
    lit_color = c.s["risk"] if spec.get("color", "risk") == "risk" else c.s["accent"]
    base = c.custom_shape(L, by, W, H, _dots_path(pts[count:], rr, W, H), name="Dot Band", role="diagram",
                          fill_raw=fx.shade_fill(c.s["text_muted"], 55), descr=f"{total} dots")
    lit = c.custom_shape(L, by, W, H, _dots_path(pts[:count], rr, W, H), name="Dot Band Lit", role="diagram",
                         fill_raw=fx.shade_fill(lit_color), effects_raw=fx.effects(fx.glow(lit_color, 3, 35)) if c.dark else "",
                         descr=f"{count} highlighted dots") if count else None
    if lit is not None:
        lit.container = base.id
    cap = c.text(L, by + H + 0.12, CW, 0.26, spec["caption"], name="Band Caption", size=12, min_size=12, color=_caption(c),
                 max_lines=1, balance=False) if spec.get("caption") else None
    m.add(val, "zoom_fade", "after", dur=800, scale_from=0.85, level="subtle")
    m.add(rule, "wipe", "with", direction="top", delay=200, dur=450)
    m.add(lab, "fade", "with", delay=250, dur=500, level="subtle")
    m.add(ctxt, "fade", "with", delay=420, dur=500)
    m.add(base, "wipe", "after", direction="left", dur=900)
    m.add(lit, "wipe", "after", direction="left", dur=1400, level="subtle")      # the share fills in, dot by dot
    m.add(cap, "fade", "with", delay=400, dur=500)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples for the form check
SAMPLES = {
    ("before_after", "fold"): [
        {"before": {"headline": "Today each site runs its own stack", "items": ["Firewall", "VPN", "Proxy"]},
         "after": {"headline": "One platform now carries *every site*"}},
        {"before": {"kicker": "Today", "headline": "Every new risk added *another tool*",
                    "items": ["SWG", "CASB", "Firewall", "SD-WAN", "ZTNA", "DLP"],
                    "caption": "Each product keeps its own policy and its own logs"},
         "after": {"kicker": "With Cato", "headline": "The same controls run on *one platform*",
                   "center": "Cato SASE Platform", "caption": "One policy and one data lake behind every control"}},
        {"before": {"kicker": "What the audit found", "headline": "Ten products, bought one at a time over *eight years*",
                    "items": ["Branch firewall", "Remote access VPN", "Secure web gateway", "CASB", "DLP", "IPS", "SD-WAN",
                              "MPLS circuits", "Sandbox", "Browser isolation"],
                    "caption": "Ten renewal dates and ten consoles. Nobody owns the gaps between them."},
         "after": {"kicker": "The proposal", "headline": "The whole stack folds into *one service*",
                   "center": "Cato SASE Platform",
                   "items": ["FWaaS", "ZTNA", "SWG", "CASB", "DLP", "IPS", "SD-WAN", "Global backbone", "Anti-malware", "RBI"],
                   "caption": "One contract and one console. Every control reads the same policy."},
         "source": "Illustrative tool inventory"},
    ],
    ("flow", "river"): [
        {"headline": "Remote users reach the internet *through Cato*",
         "sources": [{"title": "Remote user"}], "destinations": [{"title": "Internet"}]},
        {"headline": "Every flow is inspected *once* on its way through",
         "sources": [{"title": "Branch office", "icon": "branch"}, {"title": "Remote user", "icon": "mobile"},
                     {"title": "AI agent", "icon": "ai"}],
         "core": {"title": "Cato SPACE", "items": ["FWaaS", "SWG", "IPS", "CASB", "DLP", "ZTNA"]},
         "destinations": [{"title": "Internet", "icon": "internet"}, {"title": "SaaS apps", "icon": "saas"},
                          {"title": "Data center", "icon": "datacenter"}]},
        {"kicker": "Data path", "headline": "Whatever the edge, traffic takes *the same path* to every application",
         "labels": ["Where traffic starts", "One pass", "Where it lands"],
         "sources": [{"title": "Branch office", "icon": "branch"}, {"title": "Remote user", "icon": "mobile"},
                     {"title": "Data center", "icon": "datacenter"}, {"title": "Cloud workload", "icon": "cloud"},
                     {"title": "AI agent", "icon": "ai"}],
         "core": {"title": "Cato SPACE", "items": ["FWaaS", "SWG", "IPS", "CASB", "DLP", "ZTNA", "RBI", "Anti-malware"]},
         "destinations": [{"title": "Internet", "icon": "internet"}, {"title": "SaaS apps", "icon": "saas"},
                          {"title": "Private apps", "icon": "datacenter"}, {"title": "Public cloud", "icon": "cloud"},
                          {"title": "Partner sites", "icon": "branch"}],
         "packet": True, "source": "Illustrative data path"},
    ],
    ("venn", "chain"): [
        {"headline": "Network and security teams work from *one policy*", "sets": ["Networking", "Security"]},
        {"headline": "Networking, security and AI *become one system*",
         "lead": "Cato sits where the domains overlap: one engine and one policy for all of them.",
         "sets": ["Networking", "Security", "AI"], "center": "Cato"},
        {"kicker": "Operating model", "headline": "Each team keeps its domain and shares *the same policy*",
         "lead": "The network team owns the backbone, security owns prevention and the access team owns who gets in. "
                 "What joins them is a single policy that all three read and none of them has to copy.",
         "sets": [{"title": "Global private backbone"}, {"title": "Threat prevention"}, {"title": "Zero trust access"}],
         "center": "One policy", "source": "Illustrative operating model"},
    ],
    ("funnel", "steps"): [
        {"headline": "Most sites are already *off MPLS*",
         "stages": [{"title": "All sites in scope"}, {"title": "Sites on the new backbone"},
                    {"title": "Sites still on MPLS"}]},
        {"headline": "A day of events becomes *three decisions*",
         "stages": [{"value": "1.2M", "title": "Events", "text": "Everything the sensors see in a day"},
                    {"value": "3,400", "title": "Alerts", "text": "Events a rule thinks matter"},
                    {"value": "26", "title": "Stories", "text": "Alerts correlated into incidents with context"},
                    {"value": "3", "title": "Decisions", "text": "Stories an analyst acts on today", "highlight": True}]},
        {"kicker": "Pilot results", "headline": "The pilot cut a week of noise to *what needs a person*",
         "stages": [{"value": "9,400,000", "title": "Raw events", "text": "A week of flows and logins"},
                    {"value": "212,000", "title": "Policy matches", "text": "Events that hit a rule"},
                    {"value": "18,600", "title": "Blocked on the spot", "text": "Stopped with nothing left to do"},
                    {"value": "1,150", "title": "Alerts raised", "text": "Worth a second look"},
                    {"value": "64", "title": "Stories opened", "text": "Related alerts in one incident"},
                    {"value": "9", "title": "Escalated", "text": "A person had to decide"}],
         "source": "Sample content for the form check"},
    ],
    ("dot_matrix", "strip"): [
        {"headline": "One site in ten still *backhauls its traffic*", "total": 10, "count": 1, "value": "1 in 10",
         "label": "sites still send traffic through the old hub"},
        {"headline": "Most alerts are *false positives*", "total": 400, "count": 20, "value": "5%",
         "label": "of 400 daily alerts need a human", "caption": "Each dot is one alert",
         "source": "Sample content for the form check"},
        {"kicker": "Pilot results", "headline": "The policy covered most users *in the first month*", "total": 480,
         "count": 418, "value": "87%", "color": "accent",
         "label": "of the 480 users in the pilot were on the new access policy after four weeks",
         "context": "The rest sit in two plants that move in the second wave, once their change window opens in March.",
         "caption": "Each dot is one user. Lit dots are on the new policy.",
         "source": "Sample content for the form check"},
    ],
}
