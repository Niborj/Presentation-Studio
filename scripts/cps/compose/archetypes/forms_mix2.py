"""Draft plug-in forms (2.0, group mix2): one more composition for seven archetypes that already exist.

venn             petals   the sets as long petals meeting at a lit centre that names what they share
flow             rails    a rail per source merging into one line whose stations are the stages, then parting to the
                          destinations
acronym          tiles    each letter alone on a large square tile, the tiles joined by a hairline, its words beneath it
capability_grid  tiles    large tiles, each with its icon big and centred, the name under it and the detail at the foot
bento            rail     the feature tile a tall lit plate at the right; up to four others hang from a rail like tags
team             cards    a card per person: a Ring monogram (or their photo), name, role and contact
converge         braid    the inputs as strands that braid into one thick lit line ending in the result

Each form plans its layout with one function (`_*_plan`): `fits` asks whether a plan exists, the form draws it, and a
form asked for by name with content it cannot hold hands the slide back to the archetype's original layout
(`CPS_DRAFT_FORMS=draft_mix2 python -m cps.formcheck venn:petals flow:rails ...`).
"""
from __future__ import annotations

import math
from pathlib import Path as _FsPath

from .. import fx, living, textfit
from ..canvas import plain
from ..glyphs import Pen, smooth_path, stroke, to_living
from .base import BOTTOM, CW, L, R, Ctx, Motion, diagram_headline, form, frame_motion, hand_back, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
ON_LIT = "FFFFFF"                   # words and marks on a lit surface
TOP, FLOOR = 2.3, 6.3               # diagrams start and end here, clear of the headline and the source line
TOP_CARDS = 2.2                     # card layouts use the whole content band, down to BOTTOM


# ================================================================== shared pieces
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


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


def _narrowest(texts, role: str, pt: float, hi: float, lines: int, ls: float = 1.0) -> float | None:
    """The narrowest width (up to `hi`) at which every text sets at `pt` in at most `lines` lines; None if `hi` is
    too narrow."""
    if _size(texts, role, hi, 9, pt, pt, ls, lines) is None:
        return None
    lo_w, hi_w = 0.5, hi
    for _ in range(14):
        mid = (lo_w + hi_w) / 2
        if _size(texts, role, mid, 9, pt, pt, ls, lines) is None:
            lo_w = mid
        else:
            hi_w = mid
    return hi_w + 0.06


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60,
              color: str | None = None, container: int | None = None, weight: float = 0.016):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        el = c.shape("rect", x - weight / 2, y, weight, length, name=name, role="decor", overlap_ok=True,
                     fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    else:
        el = c.shape("rect", x, y - weight / 2, w, weight, name=name, role="decor", overlap_ok=True,
                     fill_raw=fx.linear(stops, 0), line_raw=NOLINE)
    el.container = container
    return el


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


def _find(query) -> str | None:
    """An icon for the query that exists on dark and light slides alike (the names differ by surface), or None."""
    from ..icons import find
    return (find(str(query), "dark") and find(str(query), "light")) if query else None


def _icon(c, query, x, y, size, label, name, container=None, variant=None):
    """An official icon in the deck's one ink, or None when nothing matches the query."""
    from ..icons import find
    if not query:
        return None
    n = find(str(query), variant or c.surface_name)
    if not n:
        return None
    on = next((e.fill for e in c.elements if e.id == container and e.fill and len(e.fill) == 6
               and e.meta.get("prst") not in ("donut", "blockArc")), None) if container else None
    el = c.icon(n, x, y, size, label=plain(str(label)), el_name=name, variant=variant, on=on)
    el.container = container
    return el


def _initials(name: str) -> str:
    return "".join(w[0] for w in plain(str(name)).split()[:2]).upper()


# ================================================================== venn: petals
def _sets(spec: dict):
    raw = spec.get("sets")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 3:
        return None
    names = [str(s if isinstance(s, str) else ((s or {}).get("title") or "")) for s in raw]
    return names if all(plain(n).strip() for n in names) else None


def _petals_plan(spec: dict):
    names = _sets(spec)
    if names is None:
        return None
    n = len(names)
    center = str(spec.get("center") or "Cato")
    lead = spec.get("lead")
    top = _diagram_top(spec) + 0.2
    side = bool(lead) and n == 3                     # beside a trefoil the lead takes a column; over a pair, a line
    lead_w = lead_pt = lead_h = 0.0
    area_top = top
    if lead:
        lead_w = 3.3 if side else min(CW, 10.4)
        lead_pt = _size([lead], "body", lead_w, 3.4 if side else 0.66, 19 if side else 18, 14, 1.25, None if side else 2)
        if lead_pt is None:
            return None
        lead_h = _h(lead, "body", lead_pt, lead_w, 1.25)
        if not side:
            area_top = top + lead_h + 0.3
    ax0 = L + lead_w + 0.55 if side else L
    aw = R - ax0
    room = FLOOR - area_top
    g = 0.24                                          # between a petal's outer end and its name
    if n == 2:
        lw_cap = 2.7
        l_pt = _size(names, "headline", lw_cap, 0.9, 28, 18, 1.0, 2)
        if l_pt is None:
            return None
        lw = _narrowest(names, "headline", l_pt, lw_cap, 1) or _narrowest(names, "headline", l_pt, lw_cap, 2) or lw_cap
        lab_h = max(_h(x, "headline", l_pt, lw, 1.0) for x in names)
        Lp = min(4.2, aw / 2 - lw - g)
        D = min(2.1, room * 0.55, Lp * 0.56)
        hw = min(0.82, D * 0.4)
        if Lp < 2.2 or D < 1.4:
            return None
        cy = area_top + max(D, lab_h, 2 * hw) / 2 + (room - max(D, lab_h, 2 * hw)) * 0.45
        ext = Lp
    else:
        lw_cap = 2.5
        l_pt = _size(names, "headline", lw_cap, 0.9, 24, 17, 1.0, 2)
        if l_pt is None:
            return None
        lw = _narrowest(names, "headline", l_pt, 1.9, 1) or _narrowest(names, "headline", l_pt, lw_cap, 2) or lw_cap
        lab_h = max(_h(x, "headline", l_pt, lw, 1.0) for x in names)
        Lp = min(2.6, (room - lab_h - 0.18) / 1.58)
        hw = Lp * 0.25
        D = min(1.7, Lp * 0.66)
        x0_, y0_, x1_, y1_ = _petal(0.0, 0.0, 30, D * 0.18, Lp, hw).bbox()
        ext, drop = x1_, y1_                         # how far a lower petal reaches sideways, and down
        if Lp < 1.6 or 2 * (ext + g + lw) > aw:
            return None
        need = lab_h + 0.18 + Lp + drop
        cy = area_top + lab_h + 0.18 + Lp + max(0.0, room - need) * 0.45
    c_pt = _size([center], "body_bold", D * 0.74, D * 0.6, 20, 12, 1.0, 3)
    if c_pt is None:
        return None
    return {"names": names, "n": n, "center": center, "side": side, "lead_w": lead_w, "lead_pt": lead_pt, "lead_h": lead_h,
            "top": top, "ax0": ax0, "aw": aw, "g": g, "l_pt": l_pt, "lw": lw, "lab_h": lab_h, "Lp": Lp, "hw": hw, "D": D,
            "ext": ext, "cy": cy, "cx": ax0 + aw / 2, "c_pt": c_pt}


def _petal(cx: float, cy: float, deg: float, ut: float, uo: float, hw: float) -> Pen:
    """A long petal on the axis `deg`: a point at `ut` from the centre, swelling to its widest (half-width `hw`) and
    closing in an oval end at `uo`."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return cx + u * ca - v * sa, cy + u * sa + v * ca
    uw = uo - 1.3 * hw                                  # the widest point; the end beyond it is an oval, not a disc
    k = 0.56
    pen = Pen().move(P(ut, 0))
    pen.cubic(P(ut + (uw - ut) * 0.25, hw * 0.55), P(uw - (uw - ut) * 0.4, hw), P(uw, hw))
    pen.cubic(P(uw + k * (uo - uw), hw), P(uo, k * hw), P(uo, 0))
    pen.cubic(P(uo, -k * hw), P(uw + k * (uo - uw), -hw), P(uw, -hw))
    return pen.cubic(P(uw - (uw - ut) * 0.4, -hw), P(ut + (uw - ut) * 0.25, -hw * 0.55), P(ut, 0)).close()


@form("venn", "petals", original="classic", fits=lambda s: _petals_plan(s) is not None)
def venn_petals(spec: dict, ctx: Ctx):
    """The sets as long petals of light that meet at a lit centre, where what they share is named; each set is named
    at its petal's outer end, and light runs down every petal into the centre. For two or three domains."""
    from .signature import feature_panel
    plan = _petals_plan(spec)
    if plan is None:
        return hand_back("venn", spec, ctx, "venn 'petals' holds 2-3 sets with short names and a centre of a few words; "
                         "drawn as the cluster")
    rec = ctx.deck.add("venn", "Title Only")
    rec.meta["variant"] = "petals"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    names, n, cx, cy, Lp, hw, D, g = (plan[k] for k in ("names", "n", "cx", "cy", "Lp", "hw", "D", "g"))
    lw, lab_h, l_pt = plan["lw"], plan["lab_h"], plan["l_pt"]
    lit = _lit(c)
    lead = None
    if spec.get("lead"):
        ly = (cy - plan["lead_h"] / 2) if plan["side"] else plan["top"]
        lead = c.text(L, ly, plan["lead_w"], plan["lead_h"] + 0.06, spec["lead"], name="Venn Lead", size=plan["lead_pt"],
                      min_size=plan["lead_pt"], color=c.s["text_secondary"], line_spacing=1.25, balance=False)
    angles = [180, 0] if n == 2 else [-90, 30, 150]
    disc_box = (cx - D / 2 - 0.05, cy - D / 2 - 0.05, cx + D / 2 + 0.05, cy + D / 2 + 0.05)
    petals = []
    for i, (name, deg) in enumerate(zip(names, angles)):
        pen = _petal(cx, cy, deg, D * 0.18, Lp, hw)
        x0, y0_, x1, y1 = pen.bbox()
        stops = [(c.s["brand"], 0, 74 if c.dark else 52), (c.s["brand"], 100, 18 if c.dark else 10)]
        ln, eff = living.neon_line(c, lit, 1.0, alpha=0.7 if c.dark else 0.55, reach=4)
        shape = c.custom_shape(x0, y0_, x1 - x0, y1 - y0_, pen.xml((x0, y0_, x1, y1)), name=f"Set {i + 1} Petal",
                               role="diagram", fill_raw=fx.linear(stops, deg % 360, rot_with_shape=False), line_raw=ln,
                               effects_raw=eff, descr=plain(name))
        shape.fill = c.s["brand"]
        a = math.radians(deg)
        out_pt = (cx + (Lp - 0.3) * math.cos(a), cy + (Lp - 0.3) * math.sin(a))
        in_pt = (cx + (D / 2 + 0.1) * math.cos(a), cy + (D / 2 + 0.1) * math.sin(a))
        spine_path = living.Path.line(out_pt, in_pt)               # light runs inward, to what the sets share
        spine = living.link(c, spine_path, name=f"Set {i + 1} Spine", color=lit, width=1.0, alpha=0.6, reach=4)
        # the name at the petal's outer end
        if n == 2:
            lx = cx - Lp - g - lw if deg == 180 else cx + Lp + g
            lab = c.text(lx, cy - lab_h / 2 - 0.02, lw, lab_h + 0.06, name, name=f"Set {i + 1} Label", size=l_pt, min_size=l_pt,
                         font_role="headline", align="r" if deg == 180 else "l", anchor="ctr", line_spacing=1.0, max_lines=2,
                         balance=False)
        elif deg == -90:
            tw = 3.4
            lab = c.text(cx - tw / 2, cy - Lp - 0.18 - lab_h, tw, lab_h + 0.04, name, name=f"Set {i + 1} Label", size=l_pt,
                         min_size=l_pt, font_role="headline", align="ctr", anchor="b", line_spacing=1.0, max_lines=2,
                         balance=False)
        else:
            hy = cy + (Lp - 0.9 * hw) * math.sin(a)
            right = math.cos(a) > 0
            lx = cx + plan["ext"] + g if right else cx - plan["ext"] - g - lw
            lab = c.text(lx, hy - lab_h / 2 - 0.02, lw, lab_h + 0.06, name, name=f"Set {i + 1} Label", size=l_pt,
                         min_size=l_pt, font_role="headline", align="l" if right else "r", anchor="ctr", line_spacing=1.0,
                         max_lines=2, balance=False)
        petals.append((shape, spine, spine_path, lab))
    disc = feature_panel(c, cx - D / 2, cy - D / 2, D, D, name="Shared Centre", radius=D, overlap_ok=True)
    ct = c.text(cx - D * 0.37, cy - D * 0.3, D * 0.74, D * 0.6, plan["center"], name="Shared Label", size=plan["c_pt"],
                min_size=plan["c_pt"], font_role="body_bold", color=ON_LIT, align="ctr", anchor="ctr", max_lines=3,
                line_spacing=1.0, container=disc.id, balance=False)
    m.add(lead, "fade", "after", dur=500)
    for i, (shape, spine, _, lab) in enumerate(petals):
        m.add(shape, "zoom_fade", "after" if i == 0 else m.step, dur=620, scale_from=0.7, level="subtle")
        m.add(spine, "fade", "with", delay=260, dur=420)
        m.add(lab, "fade", "with", delay=200, dur=450, level="subtle")
    m.add(disc, "zoom_fade", "after", dur=650, scale_from=0.4, level="subtle")
    m.add(ct, "fade", "with", delay=260, dur=400, level="subtle")
    m.add(disc, "pulse", "after", dur=700)
    halo = living.halo(c, None, disc, color=lit, pad=0.08)
    living.animate_halo(m, halo, delay=0, period=3000)
    for i, (_, _, path, _) in enumerate(petals):
        if path.length() >= 0.9:
            living.packets(c, m, path, name=f"Set {i + 1} Light", color=lit, count=1, size=0.11, speed=1.0, rest=1100,
                           delay=500 + 300 * i, t0=0.42, avoid=[disc_box])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== flow: rails
def _ends(spec: dict, key: str):
    raw = spec.get(key)
    if not isinstance(raw, list) or not 1 <= len(raw) <= 5:
        return None
    out = [{"title": it} if isinstance(it, str) else it for it in raw]
    return out if all(isinstance(it, dict) and it.get("title") for it in out) else None


def _levels(k: int) -> tuple[list[int], int]:
    """For k ends stacked about the trunk's axis: each end's merge level (0 on the axis, 1 the nearest pair, ...) and
    how many levels curve in."""
    offs = [abs(i - (k - 1) / 2) for i in range(k)]
    nz = sorted({o for o in offs if o > 0})
    return [nz.index(o) + 1 if o > 0 else 0 for o in offs], len(nz)


def _rails_plan(spec: dict):
    srcs, dsts = _ends(spec, "sources"), _ends(spec, "destinations")
    core = spec.get("core") or {}
    if srcs is None or dsts is None or not isinstance(core, dict):
        return None
    title = str(core.get("title") or "Cato SASE Platform")
    stages = [str(x) for x in (core.get("items") or [])]
    if not 2 <= len(stages) <= 8 or not all(plain(s).strip() for s in stages):
        return None                                   # the stages are the line's stations: a line needs two
    raw = spec.get("labels") or []
    if not isinstance(raw, list) or len(raw) > 3:
        return None
    labels = [plain(str(x)) if x else "" for x in raw] + [""] * (3 - len(raw))
    names = [_find(it.get("icon") or it["title"]) for it in srcs + dsts]
    icons = all(names)
    if not icons and any(it.get("icon") for it in srcs + dsts):
        return None                                   # some icons, not all: the original draws the ones it finds
    top = _diagram_top(spec) + 0.16
    eyebrow = 0.44 if any(labels) else 0.0
    titles = [it["title"] for it in srcs + dsts]
    ic = 0.5 if icons else 0.0
    few = max(len(srcs), len(dsts)) <= 3                 # few ends get bigger cards and type
    t_pt = _size(titles, "body_semibold", 2.3 - 0.36 - ic, 0.36, 17 if few else 15, 12.5, 1.05, 1)
    lines = 1
    if t_pt is None:
        t_pt, lines = _size(titles, "body_semibold", 2.3 - 0.36 - ic, 0.6, 14, 12, 1.05, 2), 2
        if t_pt is None:
            return None
    cw = min(2.3, max(1.7, max(min(_one_line(t, "body_semibold", t_pt), 2.3 - 0.36 - ic) for t in titles) + 0.38 + ic))
    k = max(len(srcs), len(dsts))
    lev_s, n_s = _levels(len(srcs))
    lev_d, n_d = _levels(len(dsts))
    span, stub = (0.82 if max(n_s, n_d) <= 1 else 0.62), 0.3      # each level of rails curves in over `span`
    x0 = L + cw + stub                                # where the sources' rails start to bend
    xr0 = R - cw - stub
    xa = x0 + max(1, n_s) * span + 0.3                # the stations' stretch of the trunk
    xb = xr0 - max(1, n_d) * span - 0.3
    n_st = len(stages)
    if xb - xa < 0.75 * n_st:
        return None
    pitch = (xb - xa) / n_st
    c_pt = _size([title], "headline", xb - xa - 0.5, 0.42, 20, 15, 1.0, 1)
    if c_pt is None:
        return None
    lab = None
    for alt, l_pt in ((False, 15), (False, 14), (False, 13), (True, 15), (True, 14), (True, 13), (True, 12)):
        w = (2 * pitch - 0.18) if alt else (pitch - 0.12)
        if alt and n_st < 3:
            continue
        hs = [_h(s, "body_semibold", l_pt, w, 1.05) for s in stages]
        if _size(stages, "body_semibold", w, 0.56, l_pt, l_pt, 1.05, 2) is not None:
            lab = {"alt": alt, "pt": l_pt, "w": w, "h": max(hs)}
            break
    if lab is None:
        return None
    sd = 0.3                                          # a station
    above = sd / 2 + 0.16 + (lab["h"] + 0.14 if lab["alt"] else 0.0) + 0.16 + 0.42
    below = sd / 2 + 0.16 + lab["h"]
    ch = {1: 0.9, 2: 0.86, 3: 0.8, 4: 0.66}.get(k, 0.6)
    gv = 0.3 if k <= 3 else 0.2
    stack = k * ch + (k - 1) * gv
    area0 = top + eyebrow
    room = FLOOR - area0
    if stack > room or above + below > room:
        return None
    half = max(stack / 2, 0.0)
    lo = area0 + max(above, half)                     # the trunk's height: as central as the parts above it allow
    hi = FLOOR - max(below, half)
    if lo > hi:
        return None
    cy = min(hi, max(lo, area0 + room / 2))
    return {"srcs": srcs, "dsts": dsts, "title": title, "stages": stages, "labels": labels, "names": names, "icons": icons,
            "t_pt": t_pt, "lines": lines, "cw": cw, "ch": ch, "gv": gv, "lev_s": lev_s, "lev_d": lev_d, "n_s": n_s,
            "n_d": n_d, "span": span, "x0": x0, "xr0": xr0, "xa": xa, "xb": xb, "pitch": pitch, "c_pt": c_pt, "lab": lab,
            "sd": sd, "cy": cy, "top": top, "eyebrow": eyebrow}


@form("flow", "rails", original="classic", fits=lambda s: _rails_plan(s) is not None)
def flow_rails(spec: dict, ctx: Ctx):
    """The data path as a railway: a rail from every source, light running along each, merging into one line whose
    stations are the stages the traffic passes, then parting again to every destination. For 1-5 sources and
    destinations with short names and two to eight stages."""
    plan = _rails_plan(spec)
    if plan is None:
        return hand_back("flow", spec, ctx, "flow 'rails' holds 1-5 sources and destinations with short names and 2-8 "
                         "short stages; drawn left to right as a fan")
    rec = ctx.deck.add("flow", "Title Only")
    rec.meta["variant"] = "rails"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    srcs, dsts, cw, ch, gv, cy, span = (plan[k] for k in ("srcs", "dsts", "cw", "ch", "gv", "cy", "span"))
    x0, xr0, xa, xb, pitch, sd, lab = (plan[k] for k in ("x0", "xr0", "xa", "xb", "pitch", "sd", "lab"))
    lit = _lit(c)

    def column(items, x, prefix):
        k = len(items)
        out = []
        for i, it in enumerate(items):
            y = cy + (i - (k - 1) / 2) * (ch + gv) - ch / 2
            card = c.panel(x, y, cw, ch, name=f"{prefix} {i + 1}")
            ico = _icon(c, it.get("icon") or it["title"], x + 0.18, y + (ch - 0.42) / 2, 0.42, it["title"],
                        f"{prefix} {i + 1} Icon", container=card.id) if plan["icons"] else None
            tx0 = x + 0.18 + (0.5 if plan["icons"] else 0.0)
            tx = _cell(c, tx0, y + 0.05, x + cw - 0.18 - tx0, ch - 0.1, it["title"], name=f"{prefix} {i + 1} Label",
                       size=plan["t_pt"], min_size=plan["t_pt"], font_role="body_semibold", anchor="ctr", line_spacing=1.05,
                       max_lines=plan["lines"], container=card.id, balance=False)
            out.append((card, ico, tx, y + ch / 2))
        return out

    left = column(srcs, L, "Source")
    right = column(dsts, R - cw, "Destination")
    # ---- the rails: each source runs level, then bends into the trunk; the nearer a rail, the sooner it joins
    ins, in_links = [], []
    for i, ((_, _, _, y), lv) in enumerate(zip(left, plan["lev_s"])):
        a = (L + cw + 0.06, y)
        if lv == 0:
            p = living.Path.line(a, (x0 + span, cy))
        else:
            p = living.Path.line(a, (x0, y)).then(living.s_curve((x0, y), (x0 + lv * span, cy), tension=0.55))
        ins.append(p)
        in_links.append(living.link(c, p, name=f"Source {i + 1} Rail", color=c.s["brand"], width=1.6))
    outs, out_links = [], []
    for i, ((_, _, _, y), lv) in enumerate(zip(right, plan["lev_d"])):
        b = (R - cw - 0.07, y)
        if lv == 0:
            p = living.Path.line((xr0 - span, cy), b)
        else:
            p = living.s_curve((xr0 - lv * span, cy), (xr0, y), tension=0.55).then(living.Path.line((xr0, y), b))
        outs.append(p)
        out_links.append(living.link(c, p, name=f"Destination {i + 1} Rail", color=c.s["brand"], width=1.6, tail="triangle"))
    trunk_path = living.Path.line((x0 + span, cy), (xr0 - span, cy))
    trunk = living.link(c, trunk_path, name="Trunk", color=lit, width=3.4)
    # ---- the stations on the trunk, their names below it (or above and below in turn)
    stations, st_boxes = [], []
    for j, name in enumerate(plan["stages"]):
        x = xa + pitch * (j + 0.5)
        dot = c.shape("ellipse", x - sd / 2, cy - sd / 2, sd, sd, name=f"Stage {j + 1}", role="diagram", overlap_ok=True,
                      fill=c.s["panel"] if c.dark else "FFFFFF", line=lit, line_w=1.75)
        st_boxes.append((x - sd / 2, cy - sd / 2, x + sd / 2, cy + sd / 2))
        up = lab["alt"] and j % 2 == 1
        ty = (cy - sd / 2 - 0.16 - lab["h"]) if up else (cy + sd / 2 + 0.16)
        t = _cell(c, x - lab["w"] / 2, ty, lab["w"], lab["h"] + 0.04, name, name=f"Stage {j + 1} Label", size=lab["pt"],
                  min_size=lab["pt"], font_role="body_semibold", align="ctr", anchor="b" if up else "t", line_spacing=1.05,
                  max_lines=2, balance=False)
        stations.append((dot, t, x))
    # ---- the line's name over its stations
    ty = cy - sd / 2 - 0.16 - ((lab["h"] + 0.14) if lab["alt"] else 0.0) - 0.16 - 0.42
    rd = 0.32
    ring = c.ring(xa + rd / 2, ty + 0.21, rd, name="Core Ring", color=lit, thickness=0.2, role="diagram")[0]
    ct = c.text(xa + rd + 0.16, ty, xb - xa - rd - 0.16, 0.42, plan["title"], name="Core Title", size=plan["c_pt"],
                min_size=plan["c_pt"], font_role="headline", anchor="ctr", max_lines=1, balance=False)
    # ---- column names
    labs = []
    ey = plan["top"]
    for j, (txt, x, w, al) in enumerate(zip(plan["labels"], (L, xa, R - cw), (cw, xb - xa, cw), ("l", "l", "r"))):
        if txt:
            labs.append(c.text(x, ey, w, 0.3, txt.upper(), name=f"Column {j + 1} Label", size=10.5, min_size=10.5,
                               font_role="body_semibold", color=c.accent_text if j == 1 else _caption(c), spacing=1.2,
                               align=al, anchor="t", max_lines=1, autofit=False, balance=False))
    # ---- motion: sources, their rails into the trunk, the stations in order, the rails out, the destinations
    m.stagger(labs, "fade", first="after", gap=120, dur=400, level="subtle")
    for i, (card, ico, tx, _) in enumerate(left):
        m.add(card, "float_up", "after" if (i == 0 and not labs) else "with", delay=i * 90, dur=420, offset=0.02, level="subtle")
        m.add(ico, "fade", "with", delay=i * 90 + 120, dur=320, level="subtle")
        m.add(tx, "fade", "with", delay=i * 90 + 120, dur=320, level="subtle")
    for i, ln in enumerate(in_links):
        m.add(ln, "wipe", "after" if i == 0 else "with", direction="left", delay=i * 70, dur=520, level="subtle")
    trunk_ms = 700 + 140 * len(stations)
    m.add(trunk, "wipe", m.step, direction="left", dur=trunk_ms, level="subtle")
    m.add(ring, "zoom_fade", "with", delay=100, dur=420, scale_from=0.5, level="subtle")
    m.add(ct, "fade", "with", delay=160, dur=420, level="subtle")
    x_from, x_to = x0 + span, xr0 - span
    for j, (dot, t, x) in enumerate(stations):
        at = int(trunk_ms * (x - x_from) / max(0.1, x_to - x_from)) - 60
        m.add(dot, "zoom_fade", "with", delay=max(0, at), dur=340, scale_from=0.3, level="subtle")
        m.add(t, "fade", "with", delay=max(0, at) + 120, dur=380, level="subtle")
    for i, ln in enumerate(out_links):
        m.add(ln, "wipe", "after" if i == 0 else "with", direction="left", delay=i * 70, dur=520, level="subtle")
    for i, (card, ico, tx, _) in enumerate(right):
        m.add(card, "float_up", "with", delay=200 + i * 90, dur=420, offset=0.02, level="subtle")
        m.add(ico, "fade", "with", delay=320 + i * 90, dur=320, level="subtle")
        m.add(tx, "fade", "with", delay=320 + i * 90, dur=320, level="subtle")
    if spec.get("packet", True):
        for i, p in enumerate(ins):
            if p.length() >= 1.0:
                living.packets(c, m, p, name=f"Source {i + 1} Traffic", color=lit, count=1, speed=1.2, rest=900,
                               delay=600 + 240 * i, t0=0.45 + 0.08 * (i % 3))
        living.packets(c, m, trunk_path, name="Trunk Traffic", color=lit, count=1, size=0.13, tail=2, speed=1.8, rest=700,
                       delay=900, t0=0.5, avoid=st_boxes)
        for i, p in enumerate(outs):
            if p.length() >= 1.0:
                living.packets(c, m, p, name=f"Destination {i + 1} Traffic", color=lit, count=1, speed=1.2, rest=900,
                               delay=1100 + 240 * i, t0=0.5 + 0.08 * (i % 3))
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== acronym: tiles
def _letters(spec: dict):
    raw = spec.get("letters")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 6:
        return None
    if any(not isinstance(it, dict) or not str(it.get("term") or "").strip() for it in raw):
        return None
    return raw


def _glyph(it: dict) -> str:
    return str(it.get("letter") or str(it["term"]).strip()[0]).upper()


def _tiles_plan(spec: dict):
    items = _letters(spec)
    if items is None:
        return None
    texts = [bool(str(it.get("text") or "").strip()) for it in items]
    if any(texts) and not all(texts):
        return None                                   # a line under some letters and not others leaves holes in the row
    n = len(items)
    top = _diagram_top(spec) + 0.26
    room = FLOOR - top
    gap = 0.34 if n >= 5 else 0.4
    colw = (CW - gap * (n - 1)) / n
    colw = min(colw, {2: 3.1, 3: 2.8}.get(n, 2.5))    # a column per letter; the row still runs margin to margin
    glyphs = [_glyph(it) for it in items]
    tiers = ((28, 18), (26, 17), (24, 16), (22, 15), (20, 14.5), (19, 14), (18, 13.5), (17, 13), (16, 12.5))
    # terms on one line where a size of 20pt or more allows it, else on two
    for lines, t_pt, x_pt in [(1, t, x) for t, x in tiers if t >= 20] + [(2, t, x) for t, x in tiers]:
        ths = [_h(it["term"], "headline", t_pt, colw - 0.06, 1.05) for it in items]
        if _size([it["term"] for it in items], "headline", colw - 0.06, 1.0, t_pt, t_pt, 1.05, lines) is None:
            continue
        xh = 0.0
        if all(texts):
            if _size([it["text"] for it in items], "body", colw - 0.06, 2.0, x_pt, x_pt, 1.2, 4) is None:
                continue
            xh = max(_h(it["text"], "body", x_pt, colw - 0.06, 1.2) for it in items)
        words = max(ths) + ((0.1 + xh) if xh else 0.0)
        s = min(colw, room - 0.3 - words)
        if s < 1.3:
            continue
        lsize = min(int(s * 60), min(textfit.fit(g, "headline", s * 0.78 * 72, s * 0.7 * 72, 150, 40, 0.85, max_lines=1).pt
                                     for g in glyphs))
        if lsize < 44:
            continue
        block = s + 0.3 + words
        return {"items": items, "n": n, "step": (CW - colw) / (n - 1), "colw": colw, "s": s, "lsize": lsize, "t_pt": t_pt,
                "x_pt": x_pt,
                "th": max(ths), "xh": xh, "glyphs": glyphs, "y0": top + max(0.0, (room - block) * 0.42)}
    return None


@form("acronym", "tiles", original="classic", fits=lambda s: _tiles_plan(s) is not None)
def acronym_tiles(spec: dict, ctx: Ctx):
    """Each letter alone on a large square tile, the tiles joined by a hairline so they read as one word, with the
    term under each tile and its line beneath (a `highlight` letter's tile is lit). For 2-6 letters with short lines."""
    from .signature import feature_panel
    plan = _tiles_plan(spec)
    if plan is None:
        return hand_back("acronym", spec, ctx, "acronym 'tiles' holds 2-6 letters with a short term each and a line under "
                         "all of them or none; drawn as cards")
    rec = ctx.deck.add("acronym", "Title Only")
    rec.meta["variant"] = "tiles"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    items, n, step, colw, s, y0 = (plan[k] for k in ("items", "n", "step", "colw", "s", "y0"))
    rec.meta["word"] = spec.get("word") or "".join(plan["glyphs"])
    lit = _lit(c)
    lit_i = next((i for i, it in enumerate(items) if it.get("highlight")), None)
    made, links = [], []
    for i, it in enumerate(items):
        x = L + i * step
        hot = i == lit_i
        tile = feature_panel(c, x, y0, s, s, name=f"Letter {i + 1} Tile") if hot else c.panel(x, y0, s, s, name=f"Letter {i + 1} Tile")
        let = c.text(x + 0.1, y0 + 0.1, s - 0.2, s - 0.2, plan["glyphs"][i], name=f"Letter {i + 1}", role="title",
                     size=plan["lsize"], min_size=plan["lsize"], font_role="headline", color=ON_LIT if hot else c.s["accent"],
                     align="ctr", anchor="ctr", line_spacing=0.85, max_lines=1, fit=False, autofit=False, container=tile.id,
                     balance=False)
        ty = y0 + s + 0.3
        term = c.text(x, ty, colw, plan["th"] + 0.06, it["term"], name=f"Letter {i + 1} Term", size=plan["t_pt"],
                      min_size=plan["t_pt"], font_role="headline", color=c.accent_text if hot else c.s["text"], max_lines=2,
                      line_spacing=1.05, balance=False)
        txt = c.text(x, ty + plan["th"] + 0.1, colw, plan["xh"] + 0.06, it["text"], name=f"Letter {i + 1} Text",
                     size=plan["x_pt"], min_size=plan["x_pt"], color=c.s["text_secondary"], max_lines=4, line_spacing=1.2,
                     balance=False) if plan["xh"] else None
        made.append((tile, let, term, txt, hot))
    # the hairline that joins each tile to the next, at the tiles' middle
    cy = y0 + s / 2
    paths = []
    for i in range(n - 1):
        a = (L + i * step + s + 0.05, cy)
        b = (L + (i + 1) * step - 0.05, cy)
        p = living.Path.line(a, b)
        paths.append(p)
        links.append(living.link(c, p, name=f"Join {i + 1}", color=c.s["brand"], width=1.1, alpha=0.85))
    # the letters land one beat apart and spell the word; the joins draw; then each letter's words follow
    for i, (tile, let, term, txt, hot) in enumerate(made):
        m.add(tile, "zoom_fade" if hot else "float_up", "after" if i == 0 else "with", delay=160 * i, dur=560,
              scale_from=0.92, offset=0.02, level="subtle")
        m.add(let, "zoom_fade", "with", delay=160 * i + 120, dur=520, scale_from=0.6, level="subtle")
    for i, ln in enumerate(links):
        m.add(ln, "wipe", "after" if i == 0 else "with", direction="left", delay=110 * i, dur=380)
    for i, (tile, let, term, txt, hot) in enumerate(made):
        m.add(term, "fade", "after" if i == 0 else "with", delay=120 * i, dur=420, level="subtle")
        m.add(txt, "fade", "with", delay=120 * i + 120, dur=420, level="subtle")
        if hot:
            halo = living.halo(c, None, tile, color=lit, prst="roundRect", pad=0.06, adj=_rr(c, s + 0.12, s + 0.12))
            living.animate_halo(m, halo, delay=120 * i + 300, period=3100)
    for i, p in enumerate(paths):
        if p.length() >= 1.2:                           # a short join has no room for a light at rest
            living.packets(c, m, p, name=f"Join {i + 1} Light", color=lit, count=1, size=0.11, tail=2, speed=1.0,
                           rest=1300, delay=900 + 300 * i, t0=0.55)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== capability_grid: tiles
def _caps(spec: dict):
    raw = spec.get("items")
    if not isinstance(raw, list) or not 3 <= len(raw) <= 8 or any(not isinstance(it, dict) or not it.get("title") for it in raw):
        return None
    return raw


def _cap_tiles_plan(spec: dict):
    items = _caps(spec)
    if items is None:
        return None
    if not all(_find(it.get("icon") or it["title"]) for it in items):
        return None                                   # the icon is the tile: every capability needs one
    texts = [bool(str(it.get("text") or "").strip()) for it in items]
    if any(texts) and not all(texts):
        return None                                   # a detail at the foot of some tiles and not others
    n = len(items)
    rows = [n] if n <= 5 else [3, 3] if n == 6 else [4, n - 4]
    cols = max(rows)
    gap = 0.26 if len(rows) == 1 else 0.22
    tw = (CW - gap * (cols - 1)) / cols
    avail = (BOTTOM - TOP_CARDS - gap * (len(rows) - 1)) / len(rows)
    roomy = avail > 2.6
    pad = 0.3 if roomy else 0.22
    g1, g2 = (0.22, 0.22) if roomy else (0.16, 0.12)     # icon to name, name to detail
    iw = tw - 2 * pad
    tiers = ((24, 16), (22, 15.5), (21, 15), (20, 14.5), (19, 14), (18, 13.5), (17, 13), (16, 12.5), (15, 12))
    for t_pt, d_pt in tiers:
        if _size([it["title"] for it in items], "headline", iw, 1.0, t_pt, t_pt, 1.05, 2) is None:
            continue
        th = max(_h(it["title"], "headline", t_pt, iw, 1.05) for it in items)
        dh = 0.0
        if all(texts):
            if _size([it["text"] for it in items], "body", iw, 1.5, d_pt, d_pt, 1.2, 4) is None:
                continue
            dh = max(_h(it["text"], "body", d_pt, iw, 1.2) for it in items)
        words = th + ((g2 + dh) if dh else 0.0)
        isz = min(1.3, tw * 0.4, avail - 2 * pad - g1 - words)
        if isz < 0.62:
            continue
        need = 2 * pad + isz + g1 + words
        h = min(avail, max(need, tw * 0.95))                # near square where the room allows
        isz = min(isz + (h - need) * 0.5, 1.45, tw * 0.42)  # a tile with air to spare gives it to the icon
        h = max(h, 2 * pad + isz + g1 + words)
        block = h * len(rows) + gap * (len(rows) - 1)
        return {"items": items, "rows": rows, "cols": cols, "gap": gap, "tw": tw, "h": h, "pad": pad, "iw": iw, "isz": isz,
                "g1": g1, "t_pt": t_pt, "d_pt": d_pt, "th": th, "dh": dh,
                "y0": TOP_CARDS + max(0.0, (BOTTOM - TOP_CARDS - block) * 0.42)}
    return None


@form("capability_grid", "tiles", original="grid", fits=lambda s: _cap_tiles_plan(s) is not None)
def capability_tiles(spec: dict, ctx: Ctx):
    """Large near-square tiles, one per capability: its icon big and centred, its name under it and its detail in
    smaller type at the foot. For three to eight capabilities that each have an icon; a highlighted one is lit."""
    from .signature import feature_panel
    plan = _cap_tiles_plan(spec)
    if plan is None:
        return hand_back("capability_grid", spec, ctx, "capability_grid 'tiles' holds 3-8 capabilities that each have an "
                                                       "icon, with short names and lines; drawn as the grid")
    rec = ctx.deck.add("capability_grid", "Title Only")
    rec.meta["variant"] = "tiles"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    items, rows, gap, tw, h, pad, iw, isz = (plan[k] for k in ("items", "rows", "gap", "tw", "h", "pad", "iw", "isz"))
    lit = _lit(c)
    made, i = [], 0
    for r_, k in enumerate(rows):
        xa = L + (CW - (k * tw + (k - 1) * gap)) / 2
        y = plan["y0"] + r_ * (h + gap)
        for j in range(k):
            it, x = items[i], xa + j * (tw + gap)
            hot = bool(it.get("highlight"))
            tile = feature_panel(c, x, y, tw, h, name=f"Capability {i + 1}") if hot else c.panel(x, y, tw, h, name=f"Capability {i + 1}")
            ink = ON_LIT if hot else None
            ico = _icon(c, it.get("icon") or it["title"], x + (tw - isz) / 2, y + pad, isz, it["title"],
                        f"Capability {i + 1} Icon", container=tile.id, variant="green" if hot else None)
            ty = y + pad + isz + plan["g1"]
            title = c.text(x + pad, ty, iw, plan["th"] + 0.06, it["title"], name=f"Capability {i + 1} Title", size=plan["t_pt"],
                           min_size=plan["t_pt"], font_role="headline", color=ink, align="ctr", max_lines=2, line_spacing=1.05,
                           container=tile.id, balance=False)
            text = c.text(x + pad, y + h - pad - plan["dh"] - 0.04, iw, plan["dh"] + 0.06, it["text"],
                          name=f"Capability {i + 1} Text", size=plan["d_pt"], min_size=plan["d_pt"],
                          color=ON_LIT if hot else c.s["text"], align="ctr", anchor="b", max_lines=4,
                          line_spacing=1.2, container=tile.id, balance=False) if plan["dh"] else None
            made.append((tile, ico, title, text, hot))
            i += 1
    for i, (tile, ico, title, text, hot) in enumerate(made):
        dl = i * 110
        m.add(tile, "zoom_fade" if hot else "float_up", "after" if i == 0 else "with", delay=dl, dur=520, scale_from=0.94,
              offset=0.02, level="subtle")
        m.add(ico, "zoom_fade", "with", delay=dl + 140, dur=460, scale_from=0.6, level="subtle")
        m.add(title, "fade", "with", delay=dl + 220, dur=400, level="subtle")
        m.add(text, "fade", "with", delay=dl + 300, dur=400, level="subtle")
        if hot:
            halo = living.halo(c, None, tile, color=lit, prst="roundRect", pad=0.06, adj=_rr(c, tw + 0.12, h + 0.12))
            living.animate_halo(m, halo, delay=dl + 500, period=3200)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== bento: rail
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


B_TOP = 2.25


def _rail_plan(spec: dict):
    tiles = _tiles(spec, 2, 5)                       # four tags at most: a fifth squeezes every tag to a word a line
    if tiles is None:
        return None
    f, rest = tiles[0], tiles[1:]
    k = len(rest)
    H = BOTTOM - B_TOP
    # the plate: its number (or icon) at the top, its words stacked at the foot; narrower as more tags share the row
    pw = {1: 4.4, 2: 4.4, 3: 4.1, 4: 3.7}.get(k, 3.4)
    pad_f = 0.36
    fiw = pw - 2 * pad_f
    f_icon = bool(f.get("icon")) and not _val(f) and _find(f["icon"]) is not None
    fv_pt = _size([_val(f)], "headline", fiw, 1.5, 84, 44, 0.9, 1) if _val(f) else None
    if _val(f) and fv_pt is None:
        return None
    fp = None
    for t_pt, b_pt in ((30, 17), (28, 16), (26, 15), (24, 14), (22, 13)):
        if _size([f["title"]], "headline", fiw, 1.7, t_pt, t_pt, 1.0, 3) is None:
            continue
        th = _h(f["title"], "headline", t_pt, fiw, 1.0)
        bh = _h(f["text"], "body", b_pt, fiw, 1.2) if f.get("text") else 0.0
        vh = fv_pt * 1.2 * 0.9 / 72 if fv_pt else 0.0
        stack = vh + (0.04 if vh else 0.0) + th + ((0.12 + bh) if bh else 0.0)
        if stack + (0.84 if f_icon else 0.0) <= H - 2 * pad_f:
            fp = {"t_pt": t_pt, "b_pt": b_pt, "th": th, "bh": bh, "vh": vh, "v_pt": fv_pt}
            break
    if fp is None:
        return None
    # the tags: each led by its number, its icon or a numbered Ring - the same kind of mark on every one
    vals = [_val(t) for t in rest]
    icons = [_find(t.get("icon")) if t.get("icon") else None for t in rest]
    if all(v or ic for v, ic in zip(vals, icons)):
        marks = ["value" if v else "icon" for v in vals]
    elif not any(vals):
        marks = ["ring"] * k
    else:
        return None                                   # numbers on some tags and nothing on the others
    rail_y = B_TOP + 0.3
    drop = 0.46
    ty0 = rail_y + drop
    gap = 0.24 if k <= 3 else 0.18
    area = CW - pw - 0.46
    tw = (area - (k - 1) * gap) / k
    th_avail = BOTTOM - ty0
    pad = 0.28 if k <= 3 else 0.2
    iw = tw - 2 * pad
    if iw < 1.0:
        return None
    sizes = ((24, 16, 60), (22, 15, 54), (20, 14.5, 48), (19, 14, 44), (18, 13.5, 40), (17, 13, 36), (16, 12.5, 32),
             (15, 12, 28))
    best = None
    for t_pt, b_pt, v_hi in sizes:
        v_pt = None
        if any(m_ == "value" for m_ in marks):
            v_pt = _size([v for v in vals if v], "headline", iw, 1.2, v_hi, v_hi, 0.9, 1)
            if v_pt is None:
                continue
        head_h = max((v_pt * 1.2 * 0.9 / 72) if m_ == "value" else (0.5 if m_ == "icon" else 0.4) for m_ in marks)
        role = "body_semibold" if v_pt else "headline"
        if _size([t["title"] for t in rest], role, iw - 0.08, 1.2, t_pt, t_pt, 1.05, 3) is None:
            continue
        if _size([t.get("text") for t in rest], "body", iw - 0.08, 2.0, b_pt, b_pt, 1.2, 5) is None:
            continue
        ths = [_h(t["title"], role, t_pt, iw - 0.08, 1.05) for t in rest]
        bhs = [_h(t["text"], "body", b_pt, iw - 0.08, 1.2) if t.get("text") else 0.0 for t in rest]
        need = 0.4 + head_h + 0.24 + max(ths) + ((0.08 + max(bhs)) if max(bhs) else 0.0) + pad
        if need <= th_avail:
            # the tags hang as deep as their words: the title under the mark, the text under the title
            plan = {"tiles": tiles, "k": k, "H": H, "pw": pw, "pad_f": pad_f, "fiw": fiw, "f_icon": f_icon, "f": fp,
                    "marks": marks, "icons": icons, "rail_y": rail_y, "ty0": ty0, "gap": gap, "tw": tw, "th": need,
                    "pad": pad, "iw": iw, "t_pt": t_pt, "b_pt": b_pt, "v_pt": v_pt, "role": role, "ths": ths, "bhs": bhs,
                    "head_h": head_h}
            # the largest size at which no title or text runs past two lines in a narrow tag; else the largest that fits
            if all(_nlines(t["title"], role, t_pt, iw - 0.08, 1.05) <= 2 and
                   (not t.get("text") or _nlines(t["text"], "body", b_pt, iw - 0.08, 1.2) <= 2) for t in rest):
                return plan
            best = best or plan
    return best


def _nlines(text, role: str, pt: float, w: float, ls: float) -> int:
    return len(textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).lines)


@form("bento", "rail", original="mosaic", fits=lambda s: _rail_plan(s) is not None)
def bento_rail(spec: dict, ctx: Ctx):
    """The feature tile stands as a tall lit plate at the right edge; the other tiles hang from one rail at the left
    like tags, each on a short drop and as deep as its words, and light runs along the rail into the plate. For one
    thing that matters most and one to four facts that lead to it."""
    from .signature import feature_panel
    plan = _rail_plan(spec)
    if plan is None:
        return hand_back("bento", spec, ctx, "bento 'rail' holds 2-5 tiles, the others all with a number or an icon (or "
                         "none), whose words fit a tag; drawn as a mosaic")
    rec = ctx.deck.add("bento", "Title Only")
    rec.meta["variant"] = "rail"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    tiles, fp, k = plan["tiles"], plan["f"], plan["k"]
    f, rest = tiles[0], tiles[1:]
    pw, pad_f, fiw, H = plan["pw"], plan["pad_f"], plan["fiw"], plan["H"]
    lit = _lit(c)
    px = R - pw
    # ---- the plate
    plate = feature_panel(c, px, B_TOP, pw, H, name="Tile 1")
    pels = []
    if plan["f_icon"]:
        pels.append(_icon(c, f["icon"], px + pad_f, B_TOP + pad_f, 0.62, f["title"], "Tile 1 Icon", container=plate.id,
                          variant="green"))
    y = B_TOP + H - pad_f
    stack = []
    if fp["bh"]:
        y -= fp["bh"]
        stack.append(c.text(px + pad_f, y, fiw, fp["bh"] + 0.03, f["text"], name="Tile 1 Text", size=fp["b_pt"],
                            min_size=fp["b_pt"], color=ON_LIT, line_spacing=1.2, container=plate.id, balance=False))
        y -= 0.12
    y -= fp["th"]
    stack.append(c.text(px + pad_f, y, fiw, fp["th"] + 0.03, f["title"], name="Tile 1 Title", size=fp["t_pt"],
                        min_size=fp["t_pt"], font_role="headline", color=ON_LIT, max_lines=3, line_spacing=1.0,
                        accent=c.s["accent"] if c.dark else None, container=plate.id, balance=False))
    if fp["vh"]:
        y -= 0.04 + fp["vh"]
        stack.append(c.text(px + pad_f, y, fiw, fp["vh"] + 0.02, _val(f), name="Tile 1 Value", size=fp["v_pt"],
                            min_size=fp["v_pt"], font_role="headline", color=ON_LIT, max_lines=1, autofit=False,
                            line_spacing=0.9, container=plate.id, balance=False))
    pels += list(reversed(stack))
    d = min(1.5, y - (B_TOP + pad_f) - 0.14, pw * 0.36)
    tring = None
    if d >= 0.55:
        tring = c.ring(px + pw - pad_f - d / 2, B_TOP + pad_f + d / 2, d, name="Tile Ring", color=c.s["accent"] if c.dark else ON_LIT,
                       alpha=26, role="decor")[0]
        tring.container = plate.id
    # ---- the rail, from the left margin into the plate, and the tags hung from it
    ry, ty0, tw, gap, th, pad, iw = (plan[x] for x in ("rail_y", "ty0", "tw", "gap", "th", "pad", "iw"))
    rail_path = living.Path.line((L, ry), (px - 0.02, ry))
    rail = living.link(c, rail_path, name="Tag Rail", color=lit, width=1.5)
    cap = c.ring(L + 0.06, ry, 0.12, name="Rail End", kind="disc", color=lit, role="diagram")[0]
    tags, nodes = [], []
    for j, t in enumerate(rest):
        i = j + 2
        x = L + j * (tw + gap)
        xc = x + tw / 2
        node = c.ring(xc, ry, 0.16, name=f"Tile {i} Hook", kind="disc", color=lit, role="diagram")[0]
        nodes.append((xc - 0.1, ry - 0.1, xc + 0.1, ry + 0.1))
        tag = c.panel(x, ty0, tw, th, name=f"Tile {i}")
        eye = c.ring(xc, ty0 + 0.2, 0.17, name=f"Tile {i} Eyelet", color=lit, thickness=0.24, role="diagram")[0]
        eye.container = tag.id
        dline = living.link(c, living.Path.line((xc, ry + 0.08), (xc, ty0 + 0.11)), name=f"Tile {i} Drop", color=lit, width=1.1,
                            alpha=0.8)
        els = []
        mk = plan["marks"][j]
        hy = ty0 + 0.4
        if mk == "value":
            vh = plan["v_pt"] * 1.2 * 0.9 / 72
            els.append(c.text(x + pad, hy, iw, vh + 0.02, _val(t), name=f"Tile {i} Value", size=plan["v_pt"],
                              min_size=plan["v_pt"], font_role="headline", color=c.s["accent"], number=True, max_lines=1,
                              autofit=False, line_spacing=0.9, container=tag.id, balance=False))
        elif mk == "icon":
            els.append(_icon(c, t["icon"], x + pad, hy, 0.5, t["title"], f"Tile {i} Icon", container=tag.id))
        else:
            rr = c.ring(x + pad + 0.2, hy + 0.2, 0.4, name=f"Tile {i} Ring", color=lit, thickness=0.12, role="diagram")[0]
            rr.container = tag.id
            els.append(rr)
            els.append(c.text(x + pad + 0.52, hy, 0.6, 0.4, f"{i - 1:02d}", name=f"Tile {i} Index", size=10.5,
                              font_role="body_semibold", color=_caption(c, tag.fill), spacing=1.6, anchor="ctr", fit=False,
                              autofit=False, container=tag.id, balance=False))
        # every tag's title starts on the same line under the marks, and every line of text under them on the same
        # line; both balanced, so no line ends on a lone word
        mth = max(plan["ths"])
        t_top = hy + plan["head_h"] + 0.24
        bh, tth = plan["bhs"][j], plan["ths"][j]
        els.append(c.text(x + pad, t_top, iw, tth + 0.03, t["title"], name=f"Tile {i} Title", size=plan["t_pt"],
                          min_size=plan["t_pt"], font_role=plan["role"], max_lines=3, line_spacing=1.05, container=tag.id))
        if bh:
            els.append(c.text(x + pad, t_top + mth + 0.08, iw, bh + 0.03, t["text"], name=f"Tile {i} Text", size=plan["b_pt"],
                              min_size=plan["b_pt"], color=c.s["text_secondary"], line_spacing=1.2, container=tag.id))
        tags.append((node, dline, tag, eye, els, xc))
    # ---- motion: the plate lands; the rail draws out to it, and each tag drops from the rail as it passes
    m.add(plate, "zoom_fade", "after", dur=650, scale_from=0.94, level="subtle")
    for j, e in enumerate(pels):
        m.add(e, "fade", "with", delay=200 + j * 70, dur=450, level="subtle")
    if tring is not None:
        m.add(tring, "wheel", "with", delay=350, dur=1200)
    rail_ms = 600 + 160 * k
    m.add(cap, "fade", "after", dur=200)
    m.add(rail, "wipe", "with", direction="left", dur=rail_ms, level="subtle")
    for j, (node, dline, tag, eye, els, xc) in enumerate(tags):
        at = int(rail_ms * (xc - L) / (px - L))
        m.add(node, "zoom_fade", "with", delay=at, dur=300, scale_from=0.3)
        m.add(dline, "wipe", "with", direction="top", delay=at + 120, dur=260)
        m.add(tag, "float_up", "with", delay=at + 220, dur=520, offset=0.02, level="subtle")
        m.add(eye, "fade", "with", delay=at + 320, dur=300)
        for q, e in enumerate(els):
            m.add(e, "fade", "with", delay=at + 380 + q * 70, dur=420, level="subtle")
    halo = living.halo(c, None, plate, color=lit, prst="roundRect", pad=0.05, adj=_rr(c, pw + 0.1, H + 0.1))
    living.animate_halo(m, halo, delay=0, period=3600, trigger="after")
    # the light rests mid-way along the widest run between two pins, where it cannot read as one more pin
    stops = [L + 0.06] + [xc for *_, xc in tags] + [px - 0.02]
    a_, b_ = max(zip(stops, stops[1:]), key=lambda s_: s_[1] - s_[0])
    living.packets(c, m, rail_path, name="Rail Light", color=lit, count=1, size=0.12, tail=2, speed=1.6, rest=1100,
                   delay=300, t0=((a_ + b_) / 2 + 0.08 - L) / (px - 0.02 - L))
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== team: cards
def _people(spec: dict):
    raw = spec.get("people")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 6:
        return None
    if any(not isinstance(p, dict) or not str(p.get("name") or "").strip() for p in raw):
        return None
    return raw


def _team_plan(spec: dict):
    people = _people(spec)
    if people is None:
        return None
    n = len(people)
    roles = [bool(p.get("role")) for p in people]
    mails = [bool(p.get("email")) for p in people]
    if (any(roles) and not all(roles)) or (any(mails) and not all(mails)):
        return None                                   # a line on some cards and not on their neighbours
    note = spec.get("note")
    if note is not None and (not isinstance(note, dict) or not (note.get("text") or note.get("title"))):
        return None
    rows = [n] if n <= 3 else [2, 2] if n == 4 else [3, n - 3]
    cols = max(rows)
    gap = 0.3 if len(rows) == 1 else 0.24
    cw = (CW - gap * (cols - 1)) / cols
    # the note: its label and one or two lines under a hairline, across the slide
    note_h, n_pt = 0.0, 15
    if note:
        n_pt = _size([note.get("text")], "body", CW, 0.56, 16, 13, 1.2, 2)
        if n_pt is None:
            return None
        note_h = 0.18 + (0.3 if note.get("title") else 0.0) + (_h(note.get("text"), "body", n_pt, CW, 1.2) if note.get("text") else 0.0)
    room = BOTTOM - TOP_CARDS - (note_h + 0.3 if note else 0.0)
    avail = (room - gap * (len(rows) - 1)) / len(rows)
    # (name, role, address pt, Ring): the words keep their size before the Ring gives up width to them
    tiers = ((26, 17, 14, 1.45), (24, 16, 13.5, 1.3), (22, 15, 13, 1.15), (22, 15, 13, 0.9), (20, 14.5, 12.5, 1.0),
             (20, 14.5, 12.5, 0.84), (19, 14, 12, 0.84), (18, 13.5, 11.5, 0.84), (17, 13, 11, 0.76))
    for n_pt_, r_pt, e_pt, d in tiers:
        pad = 0.3 if d >= 1.0 else 0.26 if d >= 0.8 else 0.2
        ww = cw - pad - d - 0.28 - pad
        if ww < 1.4:
            continue
        if _size([p["name"] for p in people], "headline", ww, 0.9, n_pt_, n_pt_, 1.0, 2) is None:
            continue
        nh = max(_h(p["name"], "headline", n_pt_, ww, 1.0) for p in people)
        rh = 0.0
        if all(roles):
            if _size([p["role"] for p in people], "body", ww, 0.9, r_pt, r_pt, 1.15, 2) is None:
                continue
            rh = max(_h(p["role"], "body", r_pt, ww, 1.15) for p in people)
        eh = 0.0
        if all(mails):                                # the address may set smaller than the role, never below 11pt
            e_pt = next((e for e in (e_pt, e_pt - 0.5, e_pt - 1, e_pt - 1.5, 11) if e >= 11
                         and all(_one_line(p["email"], "body", e) <= ww - 0.16 for p in people)), None)
            if e_pt is None:
                continue
            eh = e_pt * 1.2 / 72
        words = nh + ((0.08 + rh) if rh else 0.0) + ((0.26 + eh) if eh else 0.0)
        ch = max(d, words) + 2 * pad
        if ch > avail:
            continue
        ch = min(avail, ch + (0.3 if len(rows) == 1 else 0.12))
        block = ch * len(rows) + gap * (len(rows) - 1) + ((note_h + 0.3) if note else 0.0)
        return {"people": people, "rows": rows, "cols": cols, "gap": gap, "cw": cw, "ch": ch, "pad": pad, "d": d, "ww": ww,
                "n_pt": n_pt_, "r_pt": r_pt, "e_pt": e_pt, "nh": nh, "rh": rh, "eh": eh, "words": words, "note": note,
                "note_pt": n_pt, "note_h": note_h, "y0": TOP_CARDS + max(0.0, (BOTTOM - TOP_CARDS - block) * 0.42)}
    return None


@form("team", "cards", original="row", fits=lambda s: _team_plan(s) is not None)
def team_cards(spec: dict, ctx: Ctx):
    """A card for each person, like a business card: their monogram in a Cato Ring (or their photograph, when the spec
    gives one), the name, the role and how to reach them. For two to six people; a note on how the team works runs
    under the cards."""
    plan = _team_plan(spec)
    if plan is None:
        return hand_back("team", spec, ctx, "team 'cards' holds 2-6 people whose names, roles and addresses fit a card, "
                         "with a role (and an address) on every card or none; drawn as the row")
    rec = ctx.deck.add("team", "Title Only")
    rec.meta["variant"] = "cards"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    people, rows, gap, cw, ch, pad, d, ww = (plan[k] for k in ("people", "rows", "gap", "cw", "ch", "pad", "d", "ww"))
    lit = _lit(c)
    made, i = [], 0
    for r_, k in enumerate(rows):
        y = plan["y0"] + r_ * (ch + gap)
        for j in range(k):
            pp, x = people[i], L + j * (cw + gap)
            card = c.panel(x, y, cw, ch, name=f"Person {i + 1} Card")
            cx_, cy_ = x + pad + d / 2, y + ch / 2
            ring = c.ring(cx_, cy_, d, name=f"Person {i + 1} Ring", color=c.s["brand"], thickness=0.075, role="diagram")[0]
            ring.container = card.id
            src = _FsPath(pp["photo"]) if pp.get("photo") else None
            face = None
            if src is not None and src.exists():
                pd = d * 0.8
                face = c.image_cover(src, cx_ - pd / 2, cy_ - pd / 2, pd, pd, name=f"Person {i + 1} Photo", geometry="ellipse",
                                     descr=f"Portrait of {plain(pp['name'])}")
                face.container = ring.id
            else:
                ih = d * 0.5
                face = c.text(cx_ - d * 0.36, cy_ - ih / 2, d * 0.72, ih, _initials(pp["name"]), name=f"Person {i + 1} Initials",
                              size=max(14, round(d * 30)), min_size=12, font_role="headline", color=c.accent_text,
                              align="ctr", anchor="ctr", max_lines=1, container=card.id, balance=False)
            wx = x + pad + d + 0.28
            wy = y + (ch - plan["words"]) / 2
            name = c.text(wx, wy, ww, plan["nh"] + 0.04, pp["name"], name=f"Person {i + 1} Name", size=plan["n_pt"],
                          min_size=plan["n_pt"], font_role="headline", max_lines=2, line_spacing=1.0, container=card.id,
                          balance=False)
            wy += plan["nh"] + 0.08
            role = None
            if plan["rh"]:
                role = c.text(wx, wy, ww, plan["rh"] + 0.04, pp["role"], name=f"Person {i + 1} Role", size=plan["r_pt"],
                              min_size=plan["r_pt"], color=c.s["text_secondary"], max_lines=2, line_spacing=1.15,
                              container=card.id, balance=False)
                wy += plan["rh"]
            rule = mail = None
            if plan["eh"]:
                rule = c.shape("rect", wx, wy + 0.12, 0.42, 0.024, name=f"Person {i + 1} Rule", role="decor", overlap_ok=True,
                               line_raw=NOLINE, fill_raw=fx.linear([(lit, 0, None), (c.s["brand"], 100, 30)], 0))
                rule.container = card.id
                mail = c.text(wx, wy + 0.26, ww, plan["eh"] + 0.04, pp["email"], name=f"Person {i + 1} Email", size=plan["e_pt"],
                              min_size=plan["e_pt"], color=c.accent_text, max_lines=1, container=card.id, balance=False)
            made.append((card, ring, face, name, role, rule, mail))
            i += 1
    note = plan["note"]
    nels = []
    if note:
        ny = plan["y0"] + ch * len(rows) + gap * (len(rows) - 1) + 0.3
        nels.append(_hairline(c, L, ny, CW, name="Team Note Rule", alpha=55))
        yy = ny + 0.18
        if note.get("title"):
            nels.append(c.text(L, yy, CW, 0.24, plain(str(note["title"])).upper(), name="Team Note Title", size=10.5,
                               min_size=10.5, font_role="body_semibold", color=c.accent_text, spacing=1.4, max_lines=1,
                               autofit=False, balance=False))
            yy += 0.3
        if note.get("text"):
            nels.append(c.text(L, yy, CW, plan["note_h"] - (yy - ny) + 0.06, note["text"], name="Team Note Text",
                               size=plan["note_pt"], min_size=plan["note_pt"], color=c.s["text"], max_lines=2,
                               line_spacing=1.2, balance=False))
    for i, (card, ring, face, name, role, rule, mail) in enumerate(made):
        dl = i * 130
        m.add(card, "float_up", "after" if i == 0 else "with", delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(ring, "wheel", "with", delay=dl + 120, dur=700, level="subtle")
        m.add(face, "zoom_fade" if face.name.endswith("Photo") else "fade", "with", delay=dl + 300, dur=420, scale_from=0.8,
              level="subtle")
        m.add(name, "fade", "with", delay=dl + 220, dur=420, level="subtle")
        m.add(role, "fade", "with", delay=dl + 300, dur=420, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 380, dur=320)
        m.add(mail, "fade", "with", delay=dl + 420, dur=400)
    if nels:
        m.add(nels[0], "wipe", m.step if ctx.trigger == "click" else "after", direction="left", dur=500)
        m.stagger(nels[1:], "fade", first="with", gap=100, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== converge: braid
def _inputs(spec: dict):
    raw = spec.get("inputs") or spec.get("items")
    if not isinstance(raw, list):
        return None
    out = [{"title": it} if isinstance(it, str) else it for it in raw]
    return out if all(isinstance(it, dict) and it.get("title") for it in out) else None


def _braid_plan(spec: dict):
    ins = _inputs(spec)
    if ins is None or not 2 <= len(ins) <= 6:
        return None
    outs = spec.get("outputs") or []
    if not isinstance(outs, list) or len(outs) > 5:
        return None
    outs = [{"title": o} if isinstance(o, str) else o for o in outs]
    if not all(isinstance(o, dict) and o.get("title") for o in outs):
        return None
    hub = spec.get("hub") or {}
    hub = {"title": hub} if isinstance(hub, str) else hub
    if not isinstance(hub, dict):
        return None
    htitle, htext = str(hub.get("title") or "Cato SASE Platform"), hub.get("text")
    asked = [it.get("icon") for it in ins]
    icons = all(asked) and all(_find(q) for q in asked)
    if any(asked) and not icons:
        return None                                   # icons on some strands only
    n = len(ins)
    top = _diagram_top(spec) + 0.18
    lead = spec.get("lead")
    lead_pt = lead_h = 0.0
    if lead:
        lead_pt = _size([lead], "body", CW, 0.62, 18, 14, 1.2, 2)
        if lead_pt is None:
            return None
        lead_h = _h(lead, "body", lead_pt, CW, 1.2)
    area0 = top + ((lead_h + 0.3) if lead else 0.0)
    room = FLOOR - area0
    # the result plate: the platform's Ring and name, its line, then the outcomes
    rw = 3.7 if outs else 3.2
    pad = 0.32
    riw = rw - 2 * pad
    rp = None
    tiers = ((24, 15, 15), (22, 14.5, 14.5), (21, 14, 14), (20, 13.5, 13.5), (19, 13, 13), (18, 12.5, 12.5))
    for h_pt, x_pt, o_pt in (((28, 16, 16),) if not outs else ()) + tiers:
        if _size([htitle], "headline", riw - 0.62, 0.9, h_pt, h_pt, 1.0, 2) is None:
            continue
        hh = max(0.5, _h(htitle, "headline", h_pt, riw - 0.62, 1.0))
        xh = _h(htext, "body", x_pt, riw, 1.2) if htext else 0.0
        ohs = []
        for o in outs:
            oh = _h(o["title"], "body_semibold", o_pt, riw - 0.3, 1.1)
            if o.get("text"):
                oh += 0.03 + _h(o["text"], "body", o_pt - 2, riw - 0.3, 1.15)
            ohs.append(oh)
        if any(oh > 0.95 for oh in ohs):
            continue
        ph = pad + hh + ((0.12 + xh) if xh else 0.0) + ((0.3 + sum(ohs) + 0.12 * (len(ohs) - 1)) if outs else 0.0) + pad
        if ph <= room:
            rp = {"h_pt": h_pt, "x_pt": x_pt, "o_pt": o_pt, "hh": hh, "xh": xh, "ohs": ohs, "ph": min(room, max(ph, 2.0)),
                  "lift": max(0.0, min(room, max(ph, 2.0)) - ph) / 2}      # a plate taller than its words centres them
            break
    if rp is None:
        return None
    # the strands' names at their starts
    ic = 0.5 if icons else 0.0
    texts = [it.get("text") for it in ins]
    pitch = min({2: 1.5, 3: 1.3, 4: 1.15}.get(n, 1.0), room / n)     # few strands spread wider, with bigger names
    lab = None
    for t_pt, x_pt in ((22, 15), (20, 14.5), (18, 14))[(0 if n <= 3 else 1 if n == 4 else 3):] + ((17, 13.5), (16, 13), (15, 12.5),
                                                                                                  (14, 12)):
        tw = max(_one_line(it["title"], "body_semibold", t_pt) for it in ins) + 0.06
        lw = min(2.9, max(1.6, tw)) if not any(texts) else 2.7
        if _size([it["title"] for it in ins], "body_semibold", lw, 0.6, t_pt, t_pt, 1.05, 2) is None:
            continue
        hs = [_h(it["title"], "body_semibold", t_pt, lw, 1.05) + ((0.03 + _h(it["text"], "body", x_pt, lw, 1.15))
                                                                    if it.get("text") else 0.0) for it in ins]
        if any(t and _size([t], "body", lw, 0.7, x_pt, x_pt, 1.15, 2) is None for t in texts):
            continue
        if max(hs) <= pitch - 0.08:
            lab = {"t_pt": t_pt, "x_pt": x_pt, "lw": lw, "hs": hs}
            break
    if lab is None:
        return None
    x0 = L + ic + lab["lw"] + 0.32                    # where the strands start
    xr = R - rw
    xm = xr - 1.35                                    # where they become one
    if xm - x0 < 3.2:
        return None
    block = max(n * pitch, rp["ph"])
    cy = area0 + block / 2 + (room - block) * 0.45
    return {"ins": ins, "outs": outs, "htitle": htitle, "htext": htext, "icons": icons, "lead_pt": lead_pt, "lead_h": lead_h,
            "top": top, "rw": rw, "pad": pad, "riw": riw, "rp": rp, "lab": lab, "pitch": pitch, "x0": x0, "xr": xr, "xm": xm,
            "cy": cy, "ic": ic}


def _strand(x0: float, y0: float, xm: float, cy: float, amp: float, phi: float, turns: float = 1.25) -> list:
    """Points of one strand of the braid: it leaves (x0, y0), swings about the axis with the others, the swing
    narrowing to nothing at (xm, cy)."""
    pts = []
    for s in range(29):
        t = s / 28
        env = (1 - t) ** 1.6
        pts.append((x0 + (xm - x0) * t, cy + amp * env * math.cos(phi + 2 * math.pi * turns * t)))
    pts[0] = (x0, y0)
    return pts


@form("converge", "braid", original="bowtie", fits=lambda s: _braid_plan(s) is not None)
def converge_braid(spec: dict, ctx: Ctx):
    """Many become one, drawn as a braid: each input a strand named where it starts at the left, the strands crossing
    and narrowing until they run as one thick lit line into the result at the right. For two to six inputs; the
    result's outcomes are listed on it."""
    from .signature import feature_panel
    plan = _braid_plan(spec)
    if plan is None:
        return hand_back("converge", spec, ctx, "converge 'braid' holds 2-6 inputs with short names and up to five "
                         "outcomes; drawn as a bowtie")
    rec = ctx.deck.add("converge", "Title Only")
    rec.meta["variant"] = "braid"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ins, outs, lab, rp = plan["ins"], plan["outs"], plan["lab"], plan["rp"]
    x0, xr, xm, cy, pitch, rw, pad, riw = (plan[k] for k in ("x0", "xr", "xm", "cy", "pitch", "rw", "pad", "riw"))
    n = len(ins)
    lit = _lit(c)
    lead = c.text(L, plan["top"], CW, plan["lead_h"] + 0.06, spec["lead"], name="Lead", size=plan["lead_pt"],
                  min_size=plan["lead_pt"], color=c.s["text_secondary"], line_spacing=1.2, max_lines=2,
                  balance=False) if spec.get("lead") else None
    ys = [cy + (i - (n - 1) / 2) * pitch for i in range(n)]
    amp = max(0.3, max(abs(y - cy) for y in ys))
    hot = next((i for i, it in enumerate(ins) if it.get("highlight")), None)
    # ---- the names at the strands' starts
    heads, label_boxes = [], []
    for i, (it, y) in enumerate(zip(ins, ys)):
        hh = lab["hs"][i]
        ty = y - hh / 2
        ico = _icon(c, it["icon"], L, y - 0.21, 0.42, it["title"], f"Input {i + 1} Icon") if plan["icons"] else None
        tx = L + plan["ic"]
        th = _h(it["title"], "body_semibold", lab["t_pt"], lab["lw"], 1.05)
        t = c.text(tx, ty, lab["lw"], th + 0.04, it["title"], name=f"Input {i + 1} Title", size=lab["t_pt"],
                   min_size=lab["t_pt"], font_role="body_semibold", color=c.accent_text if i == hot else None, max_lines=2,
                   line_spacing=1.05, balance=False)
        x = c.text(tx, ty + th + 0.03, lab["lw"], hh - th - 0.03 + 0.04, it["text"], name=f"Input {i + 1} Text",
                   size=lab["x_pt"], min_size=lab["x_pt"], color=c.s["text_secondary"], max_lines=2, line_spacing=1.15,
                   balance=False) if it.get("text") else None
        dot = c.ring(x0 - 0.02, y, 0.16, name=f"Input {i + 1} Start", kind="disc", color=lit if i == hot else c.s["text_muted"],
                     role="diagram")[0]
        heads.append((ico, t, x, dot))
        label_boxes.append((L, ty, x0 - 0.12, ty + hh))
    # ---- the strands: each swings about the axis with the others and narrows into the one line
    strands, paths = [], []
    for i, y in enumerate(ys):
        phi = math.acos(max(-1.0, min(1.0, (y - cy) / amp)))
        pts = _strand(x0 + 0.08, y, xm, cy, amp, phi, 1.25 if n > 2 else 1.0)
        pen = smooth_path(pts, 0.5)
        paths.append(to_living(pen))
        on = i == hot
        top_col = lit if on else c.s["brand"]
        el = stroke(c, pen, name=f"Input {i + 1} Strand", color=top_col, width=3.0 if on else 2.25,
                    gradient=[(c.s["text_muted"], 0, None), (c.s["brand"], 40, None), (top_col, 85, None)], angle=0,
                    glow=3.5 * living.strength(c) if c.dark else 0.0)
        strands.append(el)
    rope_path = living.Path.line((xm, cy), (xr - 0.04, cy))
    rope = living.link(c, rope_path, name="Platform Line", color=lit, width=4.5)
    # ---- the result: one lit plate
    ph = rp["ph"]
    py = cy - ph / 2
    plate = feature_panel(c, xr, py, rw, ph, name="Result")
    py += rp["lift"]
    rd = 0.46
    blk = rp["hh"]
    ring = c.ring(xr + pad + rd / 2, py + pad + blk / 2, rd, name="Result Ring", color=ON_LIT, thickness=0.17, role="diagram")[0]
    ring.container = plate.id
    ht = c.text(xr + pad + 0.62, py + pad, riw - 0.62, blk, plan["htitle"], name="Result Title", size=rp["h_pt"],
                min_size=rp["h_pt"], font_role="headline", color=ON_LIT, anchor="ctr", max_lines=2, line_spacing=1.0,
                container=plate.id, balance=False)
    yy = py + pad + blk
    pels = [ring, ht]
    if plan["htext"]:
        yy += 0.12
        pels.append(c.text(xr + pad, yy, riw, rp["xh"] + 0.04, plan["htext"], name="Result Text", size=rp["x_pt"],
                           min_size=rp["x_pt"], color=ON_LIT, line_spacing=1.2, container=plate.id, balance=True))
        yy += rp["xh"]
    if outs:
        yy += 0.15
        pels.append(_hairline(c, xr + pad, yy, riw, name="Result Rule", color=ON_LIT, alpha=45, container=plate.id))
        yy += 0.15
        for j, (o, oh) in enumerate(zip(outs, rp["ohs"])):
            dd = 0.13
            dot = c.ring(xr + pad + dd / 2, yy + rp["o_pt"] * 0.62 / 72, dd, name=f"Outcome {j + 1} Mark", kind="disc",
                         color=ON_LIT, role="diagram")[0]
            dot.container = plate.id
            th = _h(o["title"], "body_semibold", rp["o_pt"], riw - 0.3, 1.1)
            ot = c.text(xr + pad + 0.3, yy, riw - 0.3, th + 0.04, o["title"], name=f"Outcome {j + 1} Title", size=rp["o_pt"],
                        min_size=rp["o_pt"], font_role="body_semibold", color=ON_LIT, line_spacing=1.1, max_lines=2,
                        container=plate.id, balance=False)
            ox = c.text(xr + pad + 0.3, yy + th + 0.03, riw - 0.3, oh - th + 0.02, o["text"], name=f"Outcome {j + 1} Text",
                        size=rp["o_pt"] - 2, min_size=rp["o_pt"] - 2, color=ON_LIT, line_spacing=1.15, max_lines=2,
                        container=plate.id, balance=False) if o.get("text") else None
            pels += [dot, ot, ox]
            yy += oh + 0.12
    # ---- motion: the names one beat apart, each strand drawing in; the line; the result; light keeps running
    m.add(lead, "fade", "after", dur=500)
    for i, (ico, t, x, dot) in enumerate(heads):
        trig = "after" if i == 0 else "with"
        m.add(ico, "fade", trig, delay=250 * i, dur=380, level="subtle")
        m.add(t, "fade", "with" if ico else trig, delay=250 * i, dur=400, level="subtle")
        m.add(x, "fade", "with", delay=250 * i + 80, dur=400)
        m.add(dot, "zoom_fade", "with", delay=250 * i + 120, dur=300, scale_from=0.3)
        m.add(strands[i], "wipe", "with", direction="left", delay=250 * i + 160, dur=1100, level="subtle")
    m.add(rope, "wipe", "after", direction="left", dur=500, level="subtle")
    m.add(plate, "zoom_fade", m.step, dur=640, scale_from=0.92, level="subtle")
    for j, e in enumerate(pels):
        if e is not None:
            m.add(e, "fade", "with", delay=220 + j * 60, dur=400, level="subtle")
    halo = living.halo(c, None, plate, color=lit, prst="roundRect", pad=0.05, adj=_rr(c, rw + 0.1, ph + 0.1))
    living.animate_halo(m, halo, delay=300, period=3400)
    for i, p in enumerate(paths):
        living.packets(c, m, p, name=f"Strand {i + 1} Light", color=lit, count=1, size=0.1, speed=1.5, rest=700 + 130 * i,
                       delay=1400 + 160 * i, t0=0.55 + 0.07 * (i % 3), avoid=label_boxes)
    living.packets(c, m, rope_path, name="Platform Light", color=lit, count=1, size=0.13, tail=2, speed=1.0, rest=900,
                   delay=1800, t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SRC = "Sample content for the form check"

_VENN_MIN = {"headline": "Where the network and *security* meet", "sets": ["Networking", "Security"], "center": "Cato SASE"}
_VENN_MID = {"headline": "Three disciplines, *one engine* under them", "kicker": "Convergence",
             "sets": ["Networking", "Security", "AI"], "center": "One platform", "source": _SRC}
_VENN_MAX = {"headline": "The teams that used to work apart now share *one platform*", "kicker": "Why it holds together",
             "sets": ["Network operations", "Security operations", "Remote access"],
             "center": "One policy and one console",
             "lead": "The incident review used to need three exports and a spreadsheet. Now the network, security and "
                     "access teams read the same events in the same place.",
             "source": _SRC}
_VENN_PAIR_LEAD = {"headline": "Access and inspection become *one decision*", "sets": ["Zero trust access", "Threat prevention"],
                   "center": "One policy", "lead": "Who may reach an app, and what is checked on the way, are now set "
                                                   "in the same rule."}

_FLOW_MIN = {"headline": "Branch traffic is inspected *on the way out*", "sources": [{"title": "Branch office"}],
             "destinations": [{"title": "Internet"}],
             "core": {"title": "Cato SASE Platform", "items": ["Firewall", "Web gateway"]}}
_FLOW_MID = {"headline": "Every flow passes the *same checks* in one pass", "kicker": "Single pass",
             "sources": [{"title": "Branch office"}, {"title": "Remote user"}, {"title": "AI agent"}],
             "destinations": [{"title": "Internet"}, {"title": "SaaS apps"}, {"title": "Data center"}],
             "core": {"title": "Cato SPACE", "items": ["Decrypt", "Firewall", "IPS", "Anti-malware", "DLP"]},
             "source": _SRC}
_FLOW_MAX = {"headline": "Four kinds of edge share *one inspection path* to every app", "kicker": "How traffic moves",
             "labels": ["Who connects", "What checks it", "Where it goes"],
             "sources": [{"title": "Branch offices"}, {"title": "Remote users"}, {"title": "Factories"},
                         {"title": "Cloud workloads"}],
             "destinations": [{"title": "Internet"}, {"title": "SaaS apps"}, {"title": "Data centers"}],
             "core": {"title": "Cato SASE Platform", "items": ["Decrypt", "Firewall", "IPS", "Anti-malware", "CASB", "DLP"]},
             "source": _SRC}

_ACR_MIN = {"headline": "Two letters, *two jobs*", "letters": [{"letter": "A", "term": "Access"}, {"letter": "I", "term": "Inspection"}]}
_ACR_MID = {"headline": "What SASE means, *letter by letter*", "kicker": "The acronym",
            "letters": [{"letter": "S", "term": "Secure", "text": "Every flow is inspected before it reaches the app."},
                        {"letter": "A", "term": "Access", "text": "Users, sites and agents reach only what they need."},
                        {"letter": "S", "term": "Service", "text": "Run from the cloud, with no boxes to patch."},
                        {"letter": "E", "term": "Edge", "text": "Enforced at the PoP nearest each user.", "highlight": True}],
            "source": _SRC}
_ACR_MAX = {"headline": "Our programme name is also *our checklist*", "kicker": "Project SECURE", "word": "SECURE",
            "letters": [{"letter": "S", "term": "Simple", "text": "One console for the whole estate."},
                        {"letter": "E", "term": "Every site", "text": "No branch left behind."},
                        {"letter": "C", "term": "Cloud first", "text": "Apps are reached through the nearest PoP."},
                        {"letter": "U", "term": "Unified", "text": "One policy for users and sites.", "highlight": True},
                        {"letter": "R", "term": "Resilient", "text": "Two links at each site."},
                        {"letter": "E", "term": "Encrypted", "text": "Traffic is protected end to end."}],
            "source": _SRC}

_CAP_MIN = {"headline": "Three engines check *every flow*",
            "items": [{"title": "Firewall", "text": "Rules by app and user for every site."},
                      {"title": "Secure web gateway", "text": "Risky sites are blocked before the page loads."},
                      {"title": "CASB", "text": "Control over every SaaS app in use."}]}
_CAP_MID = {"headline": "One platform, *five services* you no longer buy apart", "kicker": "What is included",
            "items": [{"title": "SD-WAN", "text": "The best path for every app."},
                      {"title": "Firewall", "text": "Rules by app and user."},
                      {"title": "ZTNA", "text": "Access to named apps only.", "highlight": True},
                      {"title": "CASB", "text": "Control over SaaS use."},
                      {"title": "DLP", "text": "Sensitive data stays put."}],
            "source": _SRC}
_CAP_MAX = {"headline": "Eight services share *one policy* and one console", "kicker": "The full platform",
            "items": [{"title": "SD-WAN", "text": "Best path per app"}, {"title": "Firewall", "text": "Rules by app and user"},
                      {"title": "Web gateway", "text": "Safe browsing"}, {"title": "IPS", "text": "Tuned for you"},
                      {"title": "CASB", "text": "SaaS under control"}, {"title": "DLP", "text": "Data stays put"},
                      {"title": "ZTNA", "text": "Named apps only", "highlight": True}, {"title": "XDR", "text": "Signals into stories"}],
            "source": _SRC}

_BENTO_MIN = {"headline": "The pilot in *one number*",
              "tiles": [{"feature": True, "value": "9 of 9", "title": "Pilot sites live on time",
                         "text": "Each site cut over on the night it was planned for."},
                        {"value": "11 min", "title": "To bring up a site", "text": "From plugging in the socket to passing traffic."}]}
_BENTO_MID = {"headline": "The numbers behind *the pilot*", "kicker": "Pilot readout",
              "tiles": [{"feature": True, "value": "38%", "title": "Less spent on circuits",
                         "text": "Across the six pilot sites, year on year."},
                        {"value": "42", "title": "Sites on the new network", "text": "Every one runs the same policy."},
                        {"value": "11 min", "title": "To bring up a site", "text": "From the socket to passing traffic."},
                        {"value": "1", "title": "Console for all of it", "text": "Network, security and access."}],
              "source": _SRC}
_BENTO_MAX = {"headline": "A platform the *whole team* can run", "kicker": "What you get",
              "tiles": [{"feature": True, "icon": "unified-management", "title": "One console for the whole estate",
                         "text": "Network and security share a single policy and a single log."},
                        {"icon": "branch-hq", "title": "Sites", "text": "A socket at each branch."},
                        {"icon": "users", "title": "People", "text": "A client on each laptop."},
                        {"icon": "cloud", "title": "Clouds", "text": "A connector in each region."},
                        {"icon": "threat-prevention", "title": "Threats", "text": "Stopped at the nearest PoP."}],
              "source": _SRC}

_BENTO_PLAIN = {"headline": "What changes for *the service desk*",
                "tiles": [{"feature": True, "title": "Tickets move to one queue",
                           "text": "Network and security issues land in the same place, with the same evidence."},
                          {"title": "No more VPN resets", "text": "Users sign in once and reach only their apps."},
                          {"title": "Fewer handoffs", "text": "One team reads one log from start to finish."}]}

_TEAM_MIN = {"headline": "Your pilot has *two owners*",
             "people": [{"name": "Dana Levi", "role": "Account Executive"}, {"name": "Marco Rossi", "role": "Sales Engineer"}]}
_TEAM_MID = {"headline": "The team behind *your account*", "kicker": "Who you will work with",
             "people": [{"name": "Dana Levi", "role": "Account Executive", "email": "dana.levi@example.com"},
                        {"name": "Marco Rossi", "role": "Sales Engineer", "email": "marco.rossi@example.com"},
                        {"name": "Aiko Tanaka", "role": "Customer Success Manager", "email": "aiko.tanaka@example.com"}],
             "note": {"title": "How we work", "text": "One weekly call, one shared plan, and a named person for every open item."},
             "source": _SRC}
_TEAM_MAX = {"headline": "The people who carry the rollout *to the last site*", "kicker": "Rollout team",
             "people": [{"name": "Dana Levi", "role": "Account Executive", "email": "dana.levi@example.com"},
                        {"name": "Marco Rossi", "role": "Sales Engineer", "email": "marco.rossi@example.com"},
                        {"name": "Aiko Tanaka", "role": "Customer Success Manager", "email": "aiko.tanaka@example.com"},
                        {"name": "Sam Okafor", "role": "Services lead", "email": "sam.okafor@example.com"},
                        {"name": "Lena Fischer", "role": "Security architect", "email": "lena.fischer@example.com"},
                        {"name": "Ravi Mehta", "role": "Support escalations", "email": "ravi.mehta@example.com"}],
             "note": {"title": "How we work", "text": "A weekly call, and a named owner for every open item."},
             "source": _SRC}

_BRAID_MIN = {"headline": "MPLS and the internet become *one network*", "inputs": [{"title": "MPLS"}, {"title": "Internet VPN"}],
              "hub": {"title": "Cato SASE Platform"}}
_BRAID_MID = {"headline": "Four tools become *one platform*", "kicker": "Convergence",
              "lead": "Each tool did its job, and each brought its own console and renewal.",
              "inputs": [{"title": "SD-WAN boxes", "icon": "socket"}, {"title": "Firewalls", "icon": "firewall"},
                         {"title": "VPN gateways", "icon": "work-from-anywhere"}, {"title": "Web proxy", "icon": "internet"}],
              "hub": {"title": "Cato SASE Platform", "text": "One policy for every site and user."},
              "outputs": [{"title": "One policy", "text": "Written once for every site"},
                          {"title": "One console", "text": "Every event in one place"}],
              "source": _SRC}
_BRAID_MAX = {"headline": "Point products braid into *one platform*", "kicker": "Why converge",
              "inputs": [{"title": "MPLS circuits", "text": "Slow to add sites"},
                         {"title": "SD-WAN appliances", "text": "A box per branch"},
                         {"title": "Branch firewalls", "text": "Patched one by one"},
                         {"title": "VPN concentrators", "text": "Full on Mondays", "highlight": True},
                         {"title": "Secure web gateway", "text": "Head office only"},
                         {"title": "CASB add-on", "text": "Its own console"}],
              "hub": {"title": "Cato SASE Platform", "text": "Networking and security as one service."},
              "outputs": [{"title": "Policy written once"}, {"title": "Events in one console"},
                          {"title": "A single renewal"}],
              "source": _SRC}

SAMPLES = {
    ("venn", "petals"): [_VENN_MIN, _VENN_MID, _VENN_MAX, _VENN_PAIR_LEAD],
    ("flow", "rails"): [_FLOW_MIN, _FLOW_MID, _FLOW_MAX],
    ("acronym", "tiles"): [_ACR_MIN, _ACR_MID, _ACR_MAX],
    ("capability_grid", "tiles"): [_CAP_MIN, _CAP_MID, _CAP_MAX],
    ("bento", "rail"): [_BENTO_MIN, _BENTO_MID, _BENTO_MAX, _BENTO_PLAIN],
    ("team", "cards"): [_TEAM_MIN, _TEAM_MID, _TEAM_MAX],
    ("converge", "braid"): [_BRAID_MIN, _BRAID_MID, _BRAID_MAX],
}
