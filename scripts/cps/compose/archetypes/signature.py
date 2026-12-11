"""Signature compositions drawn from the reference study (references/reference-study.md).

bento        mixed-size tiles in the look's material, one glowing feature tile
orbit        capabilities orbiting the Cato Ring, with a satellite on a looping motion path
globe        the global network: dotted globe, lit PoPs with radar ripples, arcs that draw in
options      2-4 option cards; the recommended one is raised and lit
device       a screenshot on a native laptop / phone / browser mockup with screen glare
photo_split  a photograph with a glass card over it (Ken Burns pull-back)
zoom_focus   two slides: an overview, then Morph pushes the camera into one tile

Everything stays native and editable; plates (globe) are generated brand imagery.
"""
from __future__ import annotations

import math
from pathlib import Path

from lxml import etree

from ...animate.engine import Effect
from ...core import tokens
from .. import fx, i18n, living, textfit
from ..canvas import plain
from ..looks import PLATES
from .base import CW, L, R, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line
from .diagrams import _icon_or_none

TOP, BOT = 2.2, 6.45


# ------------------------------------------------------------------ shared pieces
def _adj(c, w, h, radius=None):
    r = c.radius(radius)
    return {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))}


def feature_panel(c, x, y, w, h, *, name: str, radius: float | None = None, **kw):
    """The one emphasised surface on a slide: brand-green light inside the panel, a lit rim
    and elevation. Text on it is white (AA on the darkest stop it sits over)."""
    look = c.look
    if look is not None and look.strict:
        # Cato Official: the emphasised panel is flat Cato Green, with no lit rim, glow or shadow; its text turns
        # white where the caller set it for the dark-mode gradient (canvas.text)
        el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj=_adj(c, w, h, radius), fill="128461",
                     line_raw="<a:ln><a:noFill/></a:ln>", **kw)
        el.fill = "128461"
        el.meta["material"] = "feature"
        return el
    if c.dark:
        fill = fx.radial([("128461", 0, 95), ("005543", 52, 92), ("003E34", 100, 90)], cx=90, cy=95)
        line = ('<a:ln w="9525"><a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="00FFCC"><a:alpha val="70000"/></a:srgbClr></a:gs>'
                '<a:gs pos="100000"><a:srgbClr val="128461"><a:alpha val="20000"/></a:srgbClr></a:gs></a:gsLst>'
                '<a:lin ang="2700000" scaled="0"/></a:gradFill></a:ln>')
        eff = fx.effects(fx.glow("00FFCC", 9, 16) if look and look.node_glow else "", fx.shadow("lg"))
        resolved = "005543"
    else:
        fill = fx.linear([("128461", 0, None), ("006F53", 100, None)], 45)
        line = "<a:ln><a:noFill/></a:ln>"
        eff = fx.effects(fx.shadow("lg", "002C28"))
        resolved = "006F53"
    el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj=_adj(c, w, h, radius), fill_raw=fill, line_raw=line,
                 effects_raw=eff, **kw)
    el.fill = resolved
    el.meta["material"] = "feature"
    return el


def _pulse(rec, el, delay):
    rec.plan.add(Effect(el.id, "ripple", "with", delay_ms=delay, dur_ms=2400, repeat=-1, ambient=True,
                        is_text_shape=el.is_text_shape))


def _pop(c, px, py, j, *, size=0.12):
    pulse = c.shape("donut", px - 0.21, py - 0.21, 0.42, 0.42, name=f"PoP Pulse {j + 1}", role="decor", overlap_ok=True,
                    adj={"adj": 7000}, fill_raw=fx.ring_fill(c.s["accent"], 70), line_raw="<a:ln><a:noFill/></a:ln>")
    dot = c.shape("ellipse", px - size / 2, py - size / 2, size, size, name=f"PoP {j + 1}", role="decor", overlap_ok=True,
                  fill_raw=fx.light_point(c.s["accent"]), line_raw="<a:ln><a:noFill/></a:ln>",
                  effects_raw=fx.effects(fx.glow(c.s["accent"], 7, 45)))
    return dot, pulse


def _arc(c, p1, p2, *, lift: float, name: str, color: str, width: float = 1.25):
    """A great-circle style arc between two points: the 'arc' preset, rotated onto the chord.
    Returns the shape and the same curve as a Path, for the light that travels it."""
    (x1, y1), (x2, y2) = sorted([p1, p2])
    dist = math.hypot(x2 - x1, y2 - y1)
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    ln, eff = living.neon_line(c, color, width, alpha=85)
    el = c.shape("arc", mx - dist / 2, my - lift, dist, 2 * lift, name=name, role="decor", overlap_ok=True, rot=ang,
                 adj={"adj1": 10800000, "adj2": 0}, fill_raw="<a:noFill/>", line_raw=ln, effects_raw=eff)
    a, rx = math.radians(ang), dist / 2
    path = living.arc(0, 0, 1, 180, 360).transformed(
        lambda p: (mx + p[0] * rx * math.cos(a) - p[1] * lift * math.sin(a), my + p[0] * rx * math.sin(a) + p[1] * lift * math.cos(a)))
    return el, path


# ------------------------------------------------------------------ bento
BENTO = {  # (col, row, col span, row span) on a 3 x 2 grid (4 x 2 for six tiles)
    2: [(0, 0, 2, 2), (2, 0, 1, 2)],
    3: [(0, 0, 2, 2), (2, 0, 1, 1), (2, 1, 1, 1)],
    4: [(0, 0, 1, 2), (1, 0, 2, 1), (1, 1, 1, 1), (2, 1, 1, 1)],
    5: [(0, 0, 1, 2), (1, 0, 1, 1), (2, 0, 1, 1), (1, 1, 1, 1), (2, 1, 1, 1)],
    6: [(0, 0, 2, 1), (2, 0, 1, 1), (3, 0, 1, 1), (0, 1, 1, 1), (1, 1, 1, 1), (2, 1, 2, 1)],
}


def bento(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("bento", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    tiles = clamp_items(spec["tiles"], 2, 6, ctx, "bento.tiles")
    feat = next((i for i, t in enumerate(tiles) if t.get("feature")), 0)
    tiles = [tiles[feat]] + [t for i, t in enumerate(tiles) if i != feat]   # the feature takes the largest slot
    n = len(tiles)
    cols = 4 if n == 6 else 3
    gap = 0.2
    top = TOP + 0.05
    cw = (CW - (cols - 1) * gap) / cols
    rh = (BOT - top - gap) / 2
    frame_motion(m, kicker, head)
    for i, (t, (col, row, cs, rs)) in enumerate(zip(tiles, BENTO[n])):
        x, y = L + col * (cw + gap), top + row * (rh + gap)
        w, h = cs * cw + (cs - 1) * gap, rs * rh + (rs - 1) * gap
        feature = i == 0
        tile = feature_panel(c, x, y, w, h, name=f"Tile {i + 1}") if feature else c.panel(x, y, w, h, name=f"Tile {i + 1}")
        dl = i * 110
        m.add(tile, "zoom_fade" if feature else "float_up", "after" if i == 0 else "with", delay=dl, dur=650,
              scale_from=0.94, offset=0.02, level="subtle")
        on_tile = {"container": tile.id}
        txt_col = "FFFFFF" if feature else None
        # on the lit feature tile the body is white too: Light Grey on the green fell to 4.4:1 where the light peaks
        sec_col = "FFFFFF" if feature else c.s["text_secondary"]
        small = not feature and h < 2.6
        pad = 0.24 if small else 0.34
        ix, iw = x + pad, w - 2 * pad
        region_top = y + pad
        els = []
        # icon top-left; the words sit at the foot of the tile (bento convention)
        if t.get("icon") and not t.get("value"):
            s_ = 0.62 if feature else (0.42 if small else 0.5)
            beside_icon = feature and w > 2.2 * h         # the wide, short feature tile of six: no room to stack
            icon = _icon_or_none(c, t["icon"], ix, y + (h - s_) / 2 if beside_icon else y + pad, s_, t["title"],
                                 f"Tile {i + 1} Icon", container=tile.id, variant="green" if feature else None)
            if icon is not None:
                els.append(icon)
                if beside_icon:                           # the icon stands at the left, the words beside it
                    ix, iw = ix + s_ + 0.24, iw - s_ - 0.24
                else:
                    region_top = y + pad + s_ + 0.12
        ring = None
        val_w = iw
        if feature and min(w, h) >= 1.8:
            if w > 2.2 * h:                       # wide and short: ring at the right, words beside it
                d = h * 0.62
                ring = c.ring(x + w - pad - d / 2, y + h / 2, d, name="Tile Ring", color="00FFCC" if c.dark else "FFFFFF",
                              alpha=26, role="decor")[0]
                iw -= d + pad
            else:                                 # ring top-right, words below it
                d = min(w, h) * 0.42
                ring = c.ring(x + w - pad - d / 2, y + pad + d / 2, d, name="Tile Ring", color="00FFCC" if c.dark else "FFFFFF",
                              alpha=26, role="decor")[0]
                beside = iw - d - 0.15
                if t.get("value") and textfit.measure(plain(t["value"]), "headline", 42, 99 * 72, 0.9).width_pt / 72 \
                        <= beside:                # the number sits beside the ring, the words below
                    val_w = beside
                else:                             # a long number (0.057%) drops below the ring, never breaking
                    region_top = max(region_top, y + pad + d + 0.12)
            ring.container = tile.id
            val_w = min(val_w, iw)
        foot = y + h - pad
        room = foot - region_top
        body = None
        ts = 30 if feature else (20 if not small else 18)
        t_role = "headline" if feature or not t.get("value") else "body_semibold"
        if t.get("text"):
            bs = 17 if feature else 14
            # the body keeps clear of the title's real need: a title that wraps holds two lines at its floor size
            # (a bank deck rebuild: a 17pt body took all but one line, and "Patented agentic protection" overflowed at 21pt)
            one = len(textfit.wrap(plain(t["title"]), t_role, ts, iw * 72)) == 1
            t_need = (ts * 1.2 if one else textfit.text_height_pt(2, t_role, ts * 0.7, 1.0)) / 72
            bh = max(0.3, room - t_need - 0.1 - (0.75 if t.get("value") else 0))
            body = c.text(ix, foot - bh, iw, bh, t["text"], name=f"Tile {i + 1} Text", size=bs, min_size=12,
                          color=sec_col, line_spacing=1.2, anchor="b", **on_tile)
            foot = foot - body.text_h - 0.1
        title = c.text(ix, region_top, iw, max(0.3, foot - region_top), t["title"], name=f"Tile {i + 1} Title", size=ts,
                       min_size=ts * 0.7, font_role=t_role,
                       color=txt_col, max_lines=2, line_spacing=1.0, anchor="b", accent="00FFCC" if feature else None, **on_tile)
        foot = foot - title.text_h - 0.1
        if t.get("value"):
            vs = 84 if feature else (56 if h > 1.8 else 40)
            val = c.text(ix, region_top, val_w, max(0.3, foot - region_top), t["value"], name=f"Tile {i + 1} Value", size=vs,
                         min_size=vs * 0.5, font_role="headline", color=txt_col or c.s["accent"], number=not feature, max_lines=1,
                         autofit=False, line_spacing=0.9, anchor="b", **on_tile)
            els.append(val)
        els += [title] + ([body] if body else [])
        if ring is not None:
            m.add(ring, "wheel", "with", delay=dl + 350, dur=1200)
        for k, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 200 + k * 70, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ orbit
def _orbit_iso(spec: dict, ctx: Ctx):
    """The orbit laid on the ground (Isometric #36-#38, g3 I-3): the platform a flat disc with the Ring lying on it,
    the orbit an isometric ellipse - lit in a green ramp where the items sit, dotted behind - with a node for each
    item, and each item a numbered satellite that drops onto a translucent pad whose tail points back at its node.
    The satellites fan out to the lower right with their words beside them; light runs the lit arc."""
    from .variants import ISO, _lit as lit_of
    from ..glyphs import Pen, glyph, ramp, stroke, to_living
    rec = ctx.deck.add("orbit", "Title Only")
    rec.meta["variant"] = "iso"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    items = clamp_items(spec["items"], 3, 6, ctx, "orbit.items")
    n = len(items)
    lit = lit_of(c)
    lead = spec.get("lead") or spec.get("text")
    shift = 1.9 if lead else 0.0
    cx, cy = 3.6 + shift, 4.15
    hw = 2.2 if lead else 3.0
    hh = hw * ISO
    rx, ry = hw / 2 * 1.55, hh / 2 * 1.55
    # the lead ends short of the orbit's dotted left edge, so the words never sit on the ring
    body = c.text(L, 2.3, min(3.4, cx - rx - 0.25 - L), 3.8, lead, name="Lead", size=17, min_size=13,
                  color=c.s["text_secondary"], line_spacing=1.3) if lead else None
    # the satellites fan down a gentle arc to the right; each node sits on the orbit on its satellite's bearing
    ys = [2.6 + (BOT - 0.55 - 2.6) * i / max(1, n - 1) for i in range(n)]
    xs = [cx + rx + (1.3 if lead else 1.9) + 0.8 * math.sin(math.pi * i / max(1, n - 1)) for i in range(n)]
    angs = [math.atan2((y - cy) / ry, (x - cx) / rx) for x, y in zip(xs, ys)]
    cols = ramp(c, n, next((i for i, it in enumerate(items) if it.get("highlight")), None))
    # the ground: a soft shadow, the dotted orbit behind, the hub disc
    shadow = c.shape("ellipse", cx - hw * 0.5, cy - hh * 0.5 + 0.18, hw, hh, name="Hub Shadow", role="decor",
                     overlap_ok=True, fill_raw=fx.radial([("000000" if c.dark else "002C28", 0, 55 if c.dark else 18),
                                                          ("000000" if c.dark else "002C28", 100, 0)]), line_raw=NOFILL)
    step = (angs[-1] - angs[0]) / max(1, n - 1)
    a_lo, a_hi = angs[0] - step / 2, angs[-1] + step / 2
    back = Pen()
    gap = math.radians(16)                               # the back arc breaks under the hub's name
    for t0, t1 in ((a_hi, 3 * math.pi / 2 - gap), (3 * math.pi / 2 + gap, a_lo + 2 * math.pi)):
        back.arc(cx, cy, rx, math.degrees(t0), math.degrees(t1), ry=ry)
        back.cur = None
    behind = stroke(c, back, name="Orbit Back", color=lit, width=2.0, alpha=30, dash="sysDot", role="decor")
    hub_fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint("128461", 80, 20)}</a:gs>'
                f'<a:gs pos="60000">{fx.tint("128461")}</a:gs><a:gs pos="100000">{fx.tint("003E34")}</a:gs></a:gsLst>'
                f'<a:path path="circle"><a:fillToRect l="40000" t="30000" r="60000" b="70000"/></a:path>'
                f'<a:tileRect/></a:gradFill>')
    hub = c.shape("ellipse", cx - hw / 2, cy - hh / 2, hw, hh, name="Hub", role="panel", fill_raw=hub_fill,
                  line_raw=c.line_xml(lit, 1.0, alpha=40), overlap_ok=True,
                  effects_raw=fx.effects(fx.glow(lit, 8 * living.strength(c), 30)) if c.dark else "")
    hub.fill = "128461"
    groove = c.shape("ellipse", cx - hw * 0.425, cy - hh * 0.425, hw * 0.85, hh * 0.85, name="Hub Groove", role="decor",
                     overlap_ok=True, fill_raw="<a:noFill/>", line_raw=c.line_xml("002C28", 1.0, alpha=60))
    ring = c.ring(cx, cy, hw * 0.55, name="Hub Ring", role="ring", color=lit if c.dark else "FFFFFF")
    _perspective(c, ring, "flat")
    stake = c.line(cx, cy - hh / 2 - 0.05, cx, cy - ry - 0.18, name="Hub Stake", color=lit, width=0.75, alpha=60,
                   role="decor")
    name = c.text(cx - 1.35, cy - ry - 0.62, 2.7, 0.42, spec.get("center", spec.get("hub", "Cato SASE Platform")),
                  name="Hub Label", size=15, min_size=11, font_role="body_semibold", align="ctr", anchor="b", max_lines=1)
    # the lit arc: one segment per item, stepping through the ramp
    segs, nodes, sats = [], [], []
    for i in range(n):
        t0 = angs[i] - step / 2 + 0.02
        t1 = angs[i] + step / 2 - 0.02
        segs.append(stroke(c, Pen().arc(cx, cy, rx, math.degrees(t0), math.degrees(t1), ry=ry), name=f"Orbit {i + 1}",
                           color=cols[i], width=3.0, role="decor", glow=4 if c.dark else 0))
    for i, (it, a) in enumerate(zip(items, angs)):
        nx, ny = cx + rx * math.cos(a), cy + ry * math.sin(a)
        outer = c.shape("ellipse", nx - 0.15, ny - 0.09, 0.3, 0.18, name=f"Node {i + 1}", role="decor", overlap_ok=True,
                        fill_raw="<a:noFill/>", line_raw=c.line_xml(cols[i], 1.5))
        dot = c.shape("ellipse", nx - 0.05, ny - 0.03, 0.1, 0.06, name=f"Node {i + 1} Dot", role="decor", overlap_ok=True,
                      fill_raw=fx.radial([(cols[i], 0, None), (cols[i], 100, 80)]), line_raw=NOFILL)
        # the satellite: out along the same bearing, on a pad whose tail points back at the node
        sx, sy = xs[i], ys[i]
        pw_, ph_ = 1.25, 0.72
        to = math.atan2(ny - sy, nx - sx)
        pts = []
        for k in range(48):
            t = 2 * math.pi * k / 48
            d = abs((t - to + math.pi) % (2 * math.pi) - math.pi)
            if d < math.radians(14):
                if not any(q == "tip" for q in pts):
                    pts.append("tip")
                continue
            pts.append((sx + pw_ / 2 * math.cos(t), sy + ph_ / 2 * math.sin(t)))
        tip = (sx + (pw_ / 2 + 0.18) * math.cos(to), sy + (ph_ / 2 + 0.18) * math.sin(to))
        pts = [tip if q == "tip" else q for q in pts]
        pad = glyph(c, Pen().poly(pts), name=f"Satellite {i + 1} Pad", color="002C28", role="decor", cut=None, lift=False,
                    fill_raw=fx.linear([("002C28" if c.dark else "128461", 0, 60 if c.dark else 16),
                                        ("002C28" if c.dark else "128461", 100, 45 if c.dark else 10)], 90),
                    line_raw=c.line_xml(lit, 0.75, alpha=35))
        pad.fill = None
        path_ = c.line(nx + 0.16 * math.cos(to + math.pi), ny + 0.1 * math.sin(to + math.pi), tip[0], tip[1],
                       name=f"Satellite {i + 1} Path", color=lit, width=0.75, dash="sysDot", alpha=45, role="decor")
        c.behind_content(path_)
        dw, dh = 0.9, 0.52
        disc_fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint(cols[i], 80, 20)}</a:gs>'
                     f'<a:gs pos="60000">{fx.tint(cols[i])}</a:gs><a:gs pos="100000">{fx.tint(cols[i], 72)}</a:gs></a:gsLst>'
                     f'<a:path path="circle"><a:fillToRect l="40000" t="30000" r="60000" b="70000"/></a:path>'
                     f'<a:tileRect/></a:gradFill>')
        disc = c.shape("ellipse", sx - dw / 2, sy - dh / 2 - 0.08, dw, dh, name=f"Satellite {i + 1}", role="diagram",
                       fill_raw=disc_fill, line_raw=fx.rim_line(c.dark, 0.75), overlap_ok=True,
                       effects_raw=fx.effects(fx.shadow("md", "000000" if c.dark else "002C28")))
        disc.fill = cols[i]
        num = c.text(sx - 0.4, sy - 0.08 - 0.22, 0.8, 0.44, f"{i + 1:02d}", name=f"Satellite {i + 1} Number", size=20,
                     font_role="headline", color=c.ink(cols[i]), align="ctr", anchor="ctr", fit=False, autofit=False,
                     container=disc.id)
        _perspective(c, [num], "flat")
        lx = sx + pw_ / 2 + 0.22
        lw = min(2.9, R - lx)
        th = 0.36
        tx_h = _h_sig(it.get("text"), "body", 12, lw) + 0.04 if it.get("text") else 0
        t1 = c.text(lx, sy - (th + tx_h) / 2, lw, th, it["label"], name=f"Satellite {i + 1} Label", size=15, min_size=12,
                    font_role="body_semibold", max_lines=1, anchor="ctr")
        t2 = c.text(lx, sy - (th + tx_h) / 2 + th, lw, tx_h, it["text"], name=f"Satellite {i + 1} Text", size=12,
                    min_size=10.5, color=c.s["text_secondary"], max_lines=2, line_spacing=1.1) if it.get("text") else None
        nodes.append((outer, dot, path_))
        sats.append((pad, disc, num, t1, t2))
    # motion: the hub settles, the lit arc wipes round, nodes pop, satellites drop onto their pads
    m.add(body, "fade", "after", dur=500, level="subtle")
    m.add(shadow, "fade", "after" if body is None else "with", dur=600, level="subtle")
    m.add(hub, "zoom_fade", "with", dur=700, scale_from=0.7, level="subtle")
    m.add(groove, "fade", "with", delay=300, dur=500, level="subtle")
    for e in ring:
        m.add(e, "zoom_fade", "with", delay=400, dur=600, scale_from=0.6, level="subtle")
    m.add(behind, "fade", "with", delay=500, dur=700, level="subtle")
    m.add(stake, "wipe", "with", delay=700, dur=300, direction="bottom")
    m.add(name, "fade", "with", delay=800, dur=400, level="subtle")
    for k, sg in enumerate(segs):
        m.add(sg, "wipe", "with", delay=900 + 160 * k, dur=300, direction="left", level="subtle")
    calm = living.calm(c)
    for i, ((outer, dot, path_), (pad, disc, num, t1, t2)) in enumerate(zip(nodes, sats)):
        d0 = 1000 + 160 * n + 200 * i
        m.add(outer, "zoom_fade", "with", delay=d0, dur=300, scale_from=0.3, level="subtle")
        m.add(path_, "wipe", "with", delay=d0 + 100, dur=400, direction="left")
        m.add(dot, "fade", "with", delay=d0, dur=300, level="subtle")
        m.add(pad, "fade", "with", delay=d0 + 150, dur=400, level="subtle")
        m.add(disc, "glide", "with", delay=d0 + 250, dur=500, dy=-0.033, bounce=0 if calm else 25, level="subtle")
        m.add(num, "fade", "with", delay=d0 + 650, dur=300, level="subtle")
        m.add(t1, "fade", "with", delay=d0 + 500, dur=400, level="subtle")
        m.add(t2, "fade", "with", delay=d0 + 580, dur=400)
    lit_arc = to_living(Pen().arc(cx, cy, rx, math.degrees(a_lo), math.degrees(a_hi), ry=ry))
    living.packets(c, m, lit_arc, name="Orbit Light", size=0.12, tail=3, speed=1.1, rest=900, t0=0.3,
                   delay=1600 + 360 * n)
    source_line(rec, spec.get("source"))
    return rec


def orbit(spec: dict, ctx: Ctx):
    if ctx.variant("orbit", spec) == "iso":
        return _orbit_iso(spec, ctx)
    rec = ctx.deck.add("orbit", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    items = clamp_items(spec["items"], 3, 8, ctx, "orbit.items")
    n = len(items)
    lead = spec.get("lead") or spec.get("text")
    body = None
    if lead:
        cx, cy, R0, lw = 8.6, 4.35, 1.75, 1.75
        body = c.text(L, 2.5, 3.8, 3.7, lead, name="Lead", size=18, min_size=14, color=c.s["text_secondary"], line_spacing=1.3)
    else:
        cx, cy, R0, lw = 6.667, 4.35, 1.75, 2.1
    frame_motion(m, kicker, head)
    outer = c.shape("ellipse", cx - R0 - 0.45, cy - R0 - 0.45, 2 * R0 + 0.9, 2 * R0 + 0.9, name="Orbit Outer", role="decor",
                    overlap_ok=True, line_raw=c.line_xml(c.s["accent"], 1.0, dash="sysDot", alpha=45))
    track = c.ring(cx, cy, 2 * R0, name="Orbit Track", thickness=0.007, color=c.s["brand"], alpha=75, role="decor")[0]
    # the label lives in the Ring's hole: a Ring large enough that "Cato SASE Platform" sits clear of the band
    hub_d = 1.8
    hole = hub_d * (1 - 2 * 0.2194) * 0.9
    hub = c.ring(cx, cy, hub_d, name="!!Ring Hero", color=c.s["ring"], role="ring")[0]
    hub_label = c.text(cx - hole / 2, cy - 0.32, hole, 0.64, spec.get("center", spec.get("hub", "Cato SASE Platform")),
                       name="Hub Label", size=12, min_size=10.5, font_role="body_semibold", align="ctr", anchor="ctr",
                       max_lines=3, line_spacing=1.0, container=hub.id)
    m.add(outer, "fade", "after", dur=700)
    m.add(track, "wheel", "with", dur=1100)
    m.add(hub, "zoom_fade", "with", delay=150, dur=800, scale_from=0.6, level="subtle")
    m.add(hub_label, "fade", "with", delay=450, dur=450, level="subtle")
    off = math.pi / n
    discs = []
    for i, it in enumerate(items):
        a = -math.pi / 2 + off + 2 * math.pi * i / n
        px, py = cx + R0 * math.cos(a), cy + R0 * math.sin(a)
        disc = c.shape("ellipse", px - 0.4, py - 0.4, 0.8, 0.8, name=f"Node {i + 1} Disc", role="decor", overlap_ok=True,
                       fill=c.s["panel"], line=None)
        discs.append(disc)
        chip = c.ring(px, py, 0.8, name=f"Node {i + 1}", color=c.s["brand"], thickness=0.07, role="diagram", overlap_ok=False)[0]
        glow = living.halo(c, None, chip, pad=0.05)
        icon = _icon_or_none(c, it.get("icon") or it["label"], px - 0.23, py - 0.23, 0.46, it["label"], f"Node {i + 1} Icon",
                             container=chip.id)
        right = math.cos(a) >= -0.05
        lx = px + 0.52 if right else px - 0.52 - lw
        lab = c.text(lx, py - 0.32, lw, 0.64, it["label"], name=f"Node {i + 1} Label", size=14, min_size=11,
                     font_role="body_semibold", align="l" if right else "r", anchor="ctr", max_lines=2, line_spacing=1.05)
        trig = m.step if (ctx.trigger == "click" and i) else "with"
        dl = 700 + i * 130 if trig == "with" else 0
        m.add(disc, "zoom_fade", trig, delay=dl, dur=450, scale_from=0.4)
        m.add(chip, "zoom_fade", "with", delay=dl, dur=450, scale_from=0.4)
        living.animate_halo(m, glow, delay=dl + 250, period=2900 + 170 * i)
        m.add(icon, "fade", "with", delay=dl + 120, dur=350)
        m.add(lab, "fade", "with", delay=dl + 160, dur=400, level="subtle")
    m.add(body, "fade", "with", delay=300, dur=600, level="subtle")
    # a comet runs the track (under the nodes), a radar sweeps the hub and the outer orbit turns: always on
    sat = living.packets(c, m, living.circle(cx, cy, R0, start_deg=-90), name="Satellite", size=0.17, tail=3, speed=1.25,
                         t0=0.0, trigger="after", count=2 if m.on("cinematic") else 1)
    for dot in sat:
        c.place_before(dot, discs[0])
    sweep = living.radar(c, None, cx, cy, 2 * R0 - 0.2, name="Hub Radar")
    c.behind_content(sweep)
    # comet arcs turn round the hub between it and the track, at their own paces (g8 idea 5)
    tails = living.comets(c, m, cx, cy, [hub_d / 2 + 0.2, hub_d / 2 + 0.38, hub_d / 2 + 0.56], name="Hub Comet", delay=900)
    for t_ in tails:
        c.place_before(t_, hub)
    if living.alive(m):
        m.add(outer, "spin_slow", "with", dur=36000, repeat=-1, ambient=True, level="subtle")
        if sweep is not None:
            m.add(sweep, "fade", "with", delay=200, dur=900, level="subtle", ambient=True)
            m.add(sweep, "spin_slow", "with", delay=200, dur=7000, repeat=-1, ambient=True, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ globe
GLOBE_POPS = [(-0.62, -0.42), (-0.24, -0.72), (0.16, -0.30), (-0.48, 0.16), (0.46, -0.62), (-0.06, 0.28), (0.30, 0.08),
              (0.62, -0.10)]
GLOBE_ARCS = [(0, 2), (1, 4), (3, 5), (2, 6), (5, 7)]


def globe(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("globe", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=6.0, max_lines=3)
    gd = 6.0
    gx, gy = 6.75, 0.8
    cx, cy, rad = gx + gd / 2, gy + gd / 2, gd * 0.46
    gp = PLATES / "globe-dots.png"
    g = None
    if gp.exists():
        g = c.picture(gp, gx, gy, gd, gd, name="Globe", role="backdrop", overlap_ok=True, alpha=95,
                      descr="Global network globe (generated brand plate)")
        g.meta.update({"plate": "globe-dots.png", "alpha": 95})
        c.behind_content(g)
    halo = c.shape("ellipse", cx - rad * 1.35, cy - rad * 1.35, rad * 2.7, rad * 2.7, name="Globe Halo", role="backdrop",
                   overlap_ok=True, fill_raw=fx.radial([("128461", 0, 0), ("128461", 62, 0), ("128461", 74, 22), ("128461", 100, 0)]),
                   line_raw="<a:ln><a:noFill/></a:ln>") if c.dark else None
    c.behind_content(halo, g)
    pops = [(cx + ox * rad, cy + oy * rad) for ox, oy in GLOBE_POPS]
    arcs = []
    for k, (a, b) in enumerate(GLOBE_ARCS):
        d = math.dist(pops[a], pops[b])
        arcs.append(_arc(c, pops[a], pops[b], lift=max(0.16, d * 0.17), name=f"Route {k + 1}", color=c.s["accent"], width=1.3))
    dots = [_pop(c, px, py, j) for j, (px, py) in enumerate(pops)]
    labels = []
    for j, name in enumerate(spec.get("pops", [])[:len(pops)]):
        px, py = pops[j]
        labels.append(c.text(px + 0.16, py - 0.12, 1.6, 0.24, name, name=f"PoP {j + 1} Label", role="text", size=11,
                             font_role="body_semibold", color=c.s["text"], max_lines=1, fit=False, autofit=False))
    frame_motion(m, kicker, head)
    m.add(halo, "fade", "after", dur=900)
    m.add(g, "zoom_fade", "with", dur=1600, scale_from=0.9, level="subtle")
    for j, (dot, pulse) in enumerate(dots):
        m.add(dot, "zoom_fade", "with", delay=700 + j * 110, dur=450, scale_from=0.2)
        m.add(pulse, "fade", "with", delay=700 + j * 110, dur=300)
        if m.on("standard"):
            _pulse(rec, pulse, 1400 + j * 330)
    for k, (a, route) in enumerate(arcs):
        m.add(a, "wipe", "with", delay=1200 + k * 220, dur=900, direction="left")
        # traffic on the backbone: light crosses every route, some east, some west
        living.packets(c, m, route if k % 2 == 0 else route.reversed(), name=f"Route {k + 1} Traffic", size=0.1,
                       speed=1.5, rest=500 + 260 * k, delay=2100 + k * 300, t0=0.35 + 0.12 * k)
    for j, lb in enumerate(labels):
        m.add(lb, "fade", "with", delay=900 + j * 110, dur=400)
    # the evidence column: sourced stats, or a short lead
    y = max(2.35, head.y + head.text_h + 0.4) if head is not None else 1.4
    stats = spec.get("stats", [])[:3]
    for i, s in enumerate(stats):
        v = c.text(L, y, 5.6, 0.85, s["value"], name=f"Stat {i + 1} Value", size=48, min_size=32, font_role="headline",
                   color=c.s["accent"], number=True, max_lines=1, autofit=False, line_spacing=0.9)
        lb = c.text(L, y + v.text_h + 0.08, 5.4, 0.5, s["label"], name=f"Stat {i + 1} Label", size=15, min_size=12,
                    color=c.s["text_secondary"], max_lines=2)
        m.stagger([v, lb], "float_up", first="after" if i == 0 else "with", gap=120, dur=550, level="subtle")
        y += v.text_h + lb.text_h + 0.42
    if spec.get("text") and y < 5.6:
        t = c.text(L, y, 5.4, 6.3 - y, spec["text"], name="Lead", size=17, min_size=13, color=c.s["text_secondary"],
                   line_spacing=1.25)
        m.add(t, "fade", "after" if not stats else "with", dur=600, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ options
def options(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("options", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    opts = clamp_items(spec["options"], 2, 4, ctx, "options.options")
    n = len(opts)
    rec_i = next((i for i, o in enumerate(opts) if o.get("recommended")), None)
    gap = 0.3
    cw = (CW - (n - 1) * gap) / n
    frame_motion(m, kicker, head)
    order = [i for i in range(n) if i != rec_i] + ([rec_i] if rec_i is not None else [])
    from ..textfit import measure
    pad = 0.32

    def need(o):          # measured content height of a card (so every card fits the longest)
        h = pad + measure(o["name"], "headline", 26, (cw - 2 * pad) * 72, 1.0).height_pt / 72 + 0.1
        if o.get("tagline"):
            h += measure(o["tagline"], "body", 14, (cw - 2 * pad) * 72, 1.15).height_pt / 72 + 0.18
        h += 0.22
        for pt_ in o.get("points", [])[:5]:
            h += measure(pt_, "body", 14, (cw - 2 * pad - 0.28) * 72, 1.15).height_pt / 72 + 6 / 72
        if o.get("value"):
            h += 0.7
        return h + pad + 0.15

    top = 2.5
    bot = min(6.35, max(top + 2.6, top + max(need(o) for o in opts)))
    made = {}
    for i, o in enumerate(opts):
        x = L + i * (cw + gap)
        lifted = i == rec_i
        y0 = top - (0.28 if lifted else 0)
        card = feature_panel(c, x, y0, cw, bot - y0, name=f"Option {i + 1}") if lifted else c.panel(x, top, cw, bot - top,
                                                                                                    name=f"Option {i + 1}")
        on = {"container": card.id}
        fg = "FFFFFF" if lifted else None
        sec = ("FFFFFF" if not c.dark else "C8C8C8") if lifted else c.s["text_secondary"]
        yy = y0 + pad + (0.2 if lifted else 0)
        els = []
        badge = None
        if lifted:
            label = o.get("badge", i18n.t("recommended")).upper()
            bw = min(cw - 0.6, 0.11 * len(label) + 0.5)
            badge = c.shape("roundRect", x + cw / 2 - bw / 2, y0 - 0.17, bw, 0.34, name="Recommended Pill", role="panel",
                            fill=c.s["accent"] if c.dark else "FFFFFF", adj={"adj": 50000}, container=card.id,
                            effects_raw=fx.effects(fx.glow(c.s["accent"], 8, 35)) if c.dark else fx.effects(fx.shadow("sm", "002C28")))
            bt = c.text(x + cw / 2 - bw / 2, y0 - 0.17, bw, 0.34, label, name="Recommended Label", size=10.5, font_role="body_bold",
                        color="000000" if c.dark else "006F53", align="ctr", anchor="ctr", spacing=1.2, fit=False, autofit=False,
                        container=badge.id)
            badge.meta["label"] = bt.id
        nm = c.text(x + pad, yy, cw - 2 * pad, 0.62, o["name"], name=f"Option {i + 1} Name", size=26, min_size=18,
                    font_role="headline", color=fg, max_lines=2, line_spacing=1.0, accent="00FFCC" if lifted else None, **on)
        els.append(nm)
        yy += nm.text_h + 0.1
        if o.get("tagline"):
            tg = c.text(x + pad, yy, cw - 2 * pad, 0.6, o["tagline"], name=f"Option {i + 1} Tagline", size=14, min_size=11,
                        color=sec, max_lines=2, **on)
            els.append(tg)
            yy += tg.text_h + 0.18
        rule = c.line(x + pad, yy, x + cw - pad, yy, name=f"Option {i + 1} Rule", color="FFFFFF" if lifted else c.s["rule"],
                      width=0.75, role="decor", alpha=40 if lifted else None)
        yy += 0.22
        foot_h = 0.62 if o.get("value") else 0.0
        pts = o.get("points", [])[:5]
        if pts:
            pt = c.text(x + pad, yy, cw - 2 * pad, bot - pad - foot_h - yy, pts, name=f"Option {i + 1} Points", size=14,
                        min_size=11, color=fg or c.s["text"], bullet="•", accent="FFFFFF" if lifted else None,
                        space_after_pt=6, line_spacing=1.15, **on)
            els.append(pt)
        if o.get("value"):
            v = c.text(x + pad, bot - pad - 0.5, cw - 2 * pad, 0.5, o["value"], name=f"Option {i + 1} Value", size=26,
                       min_size=18, font_role="headline", color=fg or c.s["accent"], number=not lifted, max_lines=1,
                       autofit=False, **on)
            els.append(v)
        made[i] = (card, rule, els, badge)
    for k, i in enumerate(order):
        card, rule, els, badge = made[i]
        lifted = i == rec_i
        trig = m.step if (ctx.trigger == "click" and lifted) else ("after" if k == 0 or lifted else "with")
        dl = 0 if trig != "with" else k * 140
        m.add(card, "zoom_fade" if lifted else "float_up", trig, delay=dl, dur=700 if lifted else 550, scale_from=0.92,
              offset=0.025, level="subtle")
        m.add(rule, "wipe", "with", delay=dl + 250, dur=450, direction="left")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 180 + j * 80, dur=420, level="subtle")
        if badge is not None:
            m.add(badge, "zoom_fade", "with", delay=dl + 450, dur=450, scale_from=0.5)
            lab = next(e for e in c.elements if e.id == badge.meta["label"])
            m.add(lab, "fade", "with", delay=dl + 550, dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ device
def _screen(c, ctx, spec, x, y, w, h, frame, name: str = "Screen"):
    shot = spec.get("image") or spec.get("screenshot")
    if shot and Path(shot).exists():
        pic = c.image_cover(Path(shot), x, y, w, h, name=name, role="image", descr=spec.get("alt", "Product screenshot"))
        pic.container = frame.id
        return pic, False
    ctx.warnings.append(f"slide {ctx.slide_no}: device has no screenshot - a labelled brand placeholder was used "
                        "(never mock up product UI)")
    scr = c.shape("rect", x, y, w, h, name=name, role="decor", overlap_ok=True,
                  fill_raw=fx.radial([("128461", 0, None), ("003E34", 60, None), ("002C28", 100, None)], cx=70, cy=30),
                  line_raw="<a:ln><a:noFill/></a:ln>")
    d = min(w, h) * 0.42
    c.ring(x + w / 2, y + h / 2 - (0.1 if w >= 2.0 else 0), d, name=f"{name} Ring", color="00FFCC", alpha=60, role="decor")
    if w >= 2.0:                    # a small screen (a tablet or phone in an ecosystem) keeps the ring alone
        lbl = c.text(x, y + h / 2 + d / 2 + 0.02, w, 0.3, "Screenshot to come", name=f"{name} Placeholder", role="decor",
                     size=12, color="C8C8C8", align="ctr", fit=False, autofit=False)
        lbl.overlap_ok = True
    return scr, True


A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
# camera turns for a flat plane in perspective (lat, lon, rev in degrees) - no depth, no bevel, no extrusion
DEVICE_ANGLES = {"three_quarter_left": (8, 30, 0), "three_quarter_right": (8, 330, 0), "tilt": (10, 0, 14), "flat": None}
DEVICE_W = {"laptop": 7.0, "browser": 7.0, "monitor": 5.8, "tablet": 3.1, "phone": 2.45}
NOFILL = "<a:ln><a:noFill/></a:ln>"


def _perspective(c, els, angle: str | None) -> None:
    """Turn a device's registered parts (one centre) with one camera, so they stay together in perspective."""
    if not angle or angle == "front":
        return
    rot = DEVICE_ANGLES[angle]
    cam = ('<a:camera prst="isometricTopUp"/>' if rot is None else
           f'<a:camera prst="perspectiveRelaxedModerately"><a:rot lat="{rot[0] * 60000}" lon="{rot[1] * 60000}" '
           f'rev="{rot[2] * 60000}"/></a:camera>')
    for el in els:
        if el.meta.get("ring") == "brand":
            continue                    # 2.1: the Cato Ring is never laid in perspective (Brand Hub: no 3D treatments)
        sppr = c._find(el.id).find("{http://schemas.openxmlformats.org/presentationml/2006/main}spPr")
        node = etree.fromstring(f'<a:scene3d xmlns:a="{A_NS}">{cam}<a:lightRig rig="threePt" dir="t"/></a:scene3d>')
        after = None
        for tag in ("effectLst", "ln", "solidFill", "gradFill", "noFill", "blipFill", "prstGeom", "custGeom", "xfrm"):
            after = sppr.find(f"{{{A_NS}}}{tag}")
            if after is not None:
                break
        (after.addnext(node) if after is not None else sppr.insert(0, node))
        el.meta["angle"] = angle


def _turn(c, el, pivot, deg: float) -> None:
    """Rotate a part about a pivot (PowerPoint turns shapes about their own centres, so the centre moves too)."""
    if el is None:
        return
    r = math.radians(deg)
    cx, cy = el.x + el.w / 2 - pivot[0], el.y + el.h / 2 - pivot[1]
    nx, ny = pivot[0] + cx * math.cos(r) - cy * math.sin(r), pivot[1] + cx * math.sin(r) + cy * math.cos(r)
    el.x, el.y = nx - el.w / 2, ny - el.h / 2
    xf = c._find(el.id).find(f".//{{{A_NS}}}xfrm")
    xf.set("rot", str(int(deg * 60000) % 21600000))
    off = xf.find(f"{{{A_NS}}}off")
    off.set("x", str(int(el.x * 914400)))
    off.set("y", str(int(el.y * 914400)))
    el.meta["rot"] = deg


def _bezel(c) -> tuple[str, str]:
    """The device's colourway follows the canvas (Mockups D-10): green clay on Dark Pine and green surfaces, porcelain on
    white, the Brand Hub neutral gradient on black and charcoal - device, canvas and shadow share one hue."""
    if not c.dark:
        return fx.linear([("FFFFFF", 0, None), ("F0F0F0", 100, None)], 90), c.line_xml("C8C8C8", 0.75)
    if c.surface_name in ("pine", "green"):
        return fx.linear([("005543", 0, None), ("003E34", 100, None)], 90), c.line_xml("006F53", 0.75)
    return fx.linear([("474747", 0, None), ("000000", 100, None)], 90), c.line_xml("646464", 0.75)


def _contact_shadow(c, x0, x1, ground, *, lift: float = 0.0, name: str = "Device") -> list:
    """The height cue under a floating object (Mockups #3, #16, #18, #35): a wide soft ambient pool and a tight core,
    tinted with the canvas hue; the higher the object floats, the smaller and fainter the core and the farther down."""
    col = "002C28" if c.dark else "128461"
    fp, cx, k = x1 - x0, (x0 + x1) / 2, max(0.5, 1 - 0.25 * lift)
    amb = c.shape("ellipse", cx - fp * 0.55, ground - 0.14, fp * 1.1, 0.34, name=f"{name} Ambient Shadow", role="decor",
                  overlap_ok=True, fill_raw=fx.radial([(col, 0, 42 if c.dark else 24), (col, 100, 0)]), line_raw=NOFILL)
    core = c.shape("ellipse", cx - fp * 0.4 * k + 0.08, ground - 0.07, fp * 0.8 * k, 0.15, name=f"{name} Contact Shadow",
                   role="decor", overlap_ok=True, fill_raw=fx.radial([(col, 0, int((70 if c.dark else 40) * k)), (col, 100, 0)]),
                   line_raw=NOFILL)
    return [amb, core]


def _shell(c, ctx, kind: str, x: float, y: float, w: float, *, image=None, alt: str = "", name: str = "Device",
           angle: str | None = None, shadow: bool = True, lift: float = 0.3, overlap_ok: bool = False) -> dict:
    """One device whose body's top-left is (x, y) and width w: the bezel, the screen, the glare and the details of its
    kind; a contact shadow on the ground beneath (laptops and monitors stand on it, phones, tablets and windows float
    `lift` above it). Returns its parts in order and its footprint."""
    bezel_fill, rim = _bezel(c)
    turned = angle not in (None, "front") and kind in ("phone", "tablet")
    if angle not in (None, "front") and not turned:
        ctx.warnings.append(f"slide {ctx.slide_no}: device angle '{angle}' is for phones and tablets - "
                            f"the {kind} stays frontal")
    if kind == "phone":
        h, b, adj = w * 1.735, w * 0.041, 16000
    elif kind == "tablet":
        h, b, adj = w * 4 / 3, 0.12, 7000
    elif kind == "monitor":
        b, chin = 0.08, 0.22
        h, adj = (w - 2 * b) * 10 / 16 + b + chin, 1800
    elif kind == "browser":
        h, adj = w * 0.6, 2600
    else:
        h, adj = w * 4 / 7, 2600
    # ground and footprint first: shadows sit beneath everything else
    if kind == "laptop":
        foot, ground = (x - 0.45 * w / 7, x + w + 0.45 * w / 7), y + h + 0.24
    elif kind == "monitor":
        foot, ground = (x + w * 0.32, x + w * 0.68), y + h + 0.5
    else:
        k = 0.82 if turned else 1.0
        foot, ground = (x + w * (1 - k) / 2, x + w * (1 + k) / 2), y + h + lift
    shadows = _contact_shadow(c, *foot, ground, lift=0 if kind in ("laptop", "monitor") else lift, name=name) \
        if shadow and angle != "flat" else []
    under = []
    if kind == "monitor":
        nw = w * 0.13
        neck = c.shape("trapezoid", x + w / 2 - nw / 2, y + h - 0.02, nw, 0.44, name=f"{name} Stand", role="decor",
                       overlap_ok=True, adj={"adj": 12000},
                       fill_raw=fx.linear([("646464", 0, None), ("000000", 100, None)], 0), line_raw=NOFILL)
        base = c.shape("ellipse", x + w * 0.32, y + h + 0.38, w * 0.36, 0.13, name=f"{name} Foot", role="decor",
                       overlap_ok=True, fill_raw=fx.linear([("646464", 0, None), ("000000", 100, None)], 90), line_raw=NOFILL)
        under = [neck, base]
    body = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj={"adj": adj}, fill_raw=bezel_fill, line_raw=rim,
                   effects_raw=fx.effects(fx.shadow("lg")), overlap_ok=overlap_ok)
    body.fill = "000000"
    extras = []
    if kind == "browser":
        bar = 0.36 * w / 7
        extras = [c.shape("ellipse", x + 0.2 + j * 0.19, y + 0.12, 0.11, 0.11, name=f"{name} Window Dot {j + 1}",
                          role="decor", overlap_ok=True, fill=["FF3749", "FFC820", "7BCF91"][j]) for j in range(3)]
        extras.append(c.shape("roundRect", x + 1.0, y + bar * 0.22, w - 2.0, bar * 0.56, name=f"{name} Address Bar",
                              role="decor", overlap_ok=True, fill="464646", adj={"adj": 50000}))
        sx, sy, sw, sh = x + 0.06, y + bar, w - 0.12, h - bar - 0.06
    elif kind == "laptop":
        sx, sy, sw, sh = x + 0.16, y + 0.18, w - 0.32, h - 0.32
        extras = [c.shape("ellipse", x + w / 2 - 0.03, y + 0.06, 0.06, 0.06, name=f"{name} Camera", role="decor",
                          overlap_ok=True, fill="464646"),
                  c.shape("trapezoid", x - 0.45 * w / 7, y + h, w + 0.9 * w / 7, 0.24, name=f"{name} Base", role="decor",
                          overlap_ok=True, adj={"adj": 9000}, fill_raw=fx.linear([("646464", 0, None), ("000000", 100, None)], 90),
                          line_raw=NOFILL, effects_raw=fx.effects(fx.shadow("lg")), flip_h=False),
                  c.shape("roundRect", x + w / 2 - 0.6, y + h, 1.2, 0.07, name=f"{name} Lip", role="decor", overlap_ok=True,
                          fill="000000", adj={"adj": 50000})]
    elif kind == "monitor":
        sx, sy, sw, sh = x + b, y + b, w - 2 * b, h - b - chin
        extras = [c.shape("ellipse", x + w / 2 - 0.035, y + h - chin / 2 - 0.035, 0.07, 0.07, name=f"{name} Light",
                          role="decor", overlap_ok=True, fill="646464")]
    else:
        sx, sy, sw, sh = x + b, y + b, w - 2 * b, h - 2 * b
        if kind == "phone" and not turned:
            extras = [c.shape("roundRect", x + w / 2 - w * 0.147, y + b + w * 0.025, w * 0.294, w * 0.065,
                              name=f"{name} Notch", role="decor", overlap_ok=True, fill="000000", adj={"adj": 50000})]
    scr, placeholder = _screen(c, ctx, {"image": image, "alt": alt}, sx, sy, sw, sh, body,
                               name="Screen" if name == "Device" else f"{name} Screen")
    scr.overlap_ok = scr.overlap_ok or overlap_ok          # an ecosystem or fan layers its screens on purpose
    if kind in ("phone", "tablet"):
        # the screen follows the bezel's rounded corners
        r_ = min(w, h) * adj / 100000 - b
        node = c._find(scr.id).find(f".//{{{A_NS}}}prstGeom")
        if node is not None and r_ > 0:
            node.set("prst", "roundRect")
            av = node.find(f"{{{A_NS}}}avLst")
            for g in list(av):
                av.remove(g)
            av.append(etree.fromstring(f'<a:gd xmlns:a="{A_NS}" name="adj" fmla="val {int(r_ / min(sw, sh) * 100000)}"/>'))
    glare = c.shape("roundRect" if kind in ("phone", "tablet") else "rect", sx, sy, sw, sh, name=f"{name} Glare",
                    role="decor", overlap_ok=True,
                    adj={"adj": int(max(0.0, min(w, h) * adj / 100000 - b) / min(sw, sh) * 100000)} if kind in ("phone", "tablet") else None,
                    fill_raw=fx.linear([("FFFFFF", 0, 13), ("FFFFFF", 38, 3), ("FFFFFF", 39, 0), ("FFFFFF", 100, 0)], 35),
                    line_raw=NOFILL)
    if turned:
        _perspective(c, [body, scr, glare], angle)
    return {"shadows": shadows, "under": under, "body": body, "extras": extras, "screen": scr, "glare": glare,
            "x0": min(foot[0], x), "x1": max(foot[1], x + w), "top": y, "ground": ground, "screen_box": (sx, sy, sw, sh),
            "placeholder": placeholder}


def _shell_parts(d: dict) -> list:
    return d["shadows"] + d["under"] + [d["body"]] + d["extras"] + [d["screen"], d["glare"]]


def _arrive(m, d: dict, delay: int, *, glide: bool = False, calm: bool = False, trigger: str = "with") -> None:
    """A device arrives as one object: its parts share one move, the shadow gathers under it, then the glare settles."""
    for k, e in enumerate([d["body"]] + d["under"] + d["extras"] + [d["screen"]]):
        t = trigger if k == 0 else "with"
        if glide:
            m.add(e, "glide", t, delay=delay, dur=700, dx=0.08, bounce=0 if calm else 30, level="subtle")
        else:
            m.add(e, "float_up", t, delay=delay, dur=900, offset=0.03, level="subtle")
    for e in d["shadows"]:
        m.add(e, "fade", "with", delay=delay + 200, dur=700, level="subtle")
    m.add(d["glare"], "fade", "with", delay=delay + 600, dur=900)


def device(spec: dict, ctx: Ctx):
    """A real product screenshot on a native device, and the story beside it. One device (laptop, browser, monitor,
    tablet or phone; phones and tablets may turn three-quarter, tilt or lie flat), an ecosystem of two or three
    (`devices`), or a fan of screens (`layout: fan`) - always on a contact shadow, so they stand in the room."""
    rec = ctx.deck.add("device", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=11.0)
    frame_motion(m, kicker, head)
    calm = living.calm(c)
    devs = spec.get("devices")
    if spec.get("layout") == "fan":
        rec.meta["variant"] = "fan"
        left = _device_fan(c, ctx, m, spec, calm)
    elif spec.get("layout") == "layers":
        rec.meta["variant"] = "layers"
        left = _device_layers(c, ctx, m, spec, calm)
    elif devs:
        rec.meta["variant"] = "ecosystem"
        left = _device_ecosystem(c, ctx, m, devs, calm)
    else:
        kind = spec.get("device", "laptop")
        w = DEVICE_W.get(kind, 7.0)
        x = {"phone": 8.6, "tablet": R - w - 0.5}.get(kind, R - w)
        y = {"laptop": 2.05, "browser": 2.0}.get(kind, 1.95)
        crop = spec.get("crop") == "right" and kind in ("laptop", "browser", "monitor", "tablet")
        if spec.get("crop") and not crop:
            ctx.warnings.append(f"slide {ctx.slide_no}: device crop is 'right' for a laptop, browser, monitor or tablet")
        if crop:
            # bigger than the half it sits in, bleeding off the right edge: the screen gets real size (Mockups #20, #46)
            tall = {"laptop": 4 / 7, "browser": 0.6, "monitor": 0.625, "tablet": 4 / 3}[kind]
            room = 6.62 - 1.85 - (0.24 if kind == "laptop" else 0.5 if kind == "monitor" else 0.25)
            w = min(w * 1.35, room / tall - (0.3 if kind == "monitor" else 0))
            x = R - w * (0.72 if kind in ("laptop", "browser") else 0.82)
            y = 1.85
        d = _shell(c, ctx, kind, x, y, w, image=spec.get("image") or spec.get("screenshot"), alt=spec.get("alt", ""),
                   angle=None if crop else spec.get("angle"), shadow=not crop, overlap_ok=crop)
        rec.meta["variant"] = "crop" if crop else (spec.get("angle") or "front")
        _arrive(m, d, 0, trigger="after")
        left = d["x0"]
    _device_points(c, ctx, m, spec, left)
    source_line(rec, spec.get("source"))
    return rec


def _device_ecosystem(c, ctx, m, devs, calm) -> float:
    """Two or three devices bottom-aligned on one ground line, back to front (Mockups #54, #58, #55): one Cato
    experience across form factors."""
    devs = clamp_items(devs, 1, 3, ctx, "device.devices")
    size = {"monitor": 5.4, "laptop": 5.0, "browser": 5.0, "tablet": 2.0, "phone": 1.05}
    ratio = {"monitor": None, "laptop": 4 / 7, "browser": 0.6, "tablet": 4 / 3, "phone": 1.735}
    ground = BOT - 0.12
    ws = [size.get(d.get("kind", "laptop"), 2.0) for d in devs]
    xs, x = [], 0.0
    for i, w in enumerate(ws):
        if i:
            x = xs[-1] + ws[i - 1] - w * 0.35
        xs.append(x)
    shift = R - (xs[-1] + ws[-1])
    out = []
    for i, (d, w) in enumerate(zip(devs, ws)):
        kind = d.get("kind", "laptop")
        if kind == "monitor":
            h, drop = (w - 0.16) * 10 / 16 + 0.3, 0.5
        elif kind == "laptop":
            h, drop = w * ratio[kind], 0.24
        else:
            h, drop = w * ratio.get(kind, 1.0), 0.0
        sh = _shell(c, ctx, kind, xs[i] + shift, ground - drop - h, w, image=d.get("image"), alt=d.get("alt", ""),
                    name=f"Device {i + 1}", lift=0.0, overlap_ok=True)
        out.append(sh)
    for i, sh in enumerate(out):
        _arrive(m, sh, 200 * i, glide=i > 0, calm=calm)
    return min(sh["x0"] for sh in out)


def _device_fan(c, ctx, m, spec, calm) -> float:
    """Two to four screens fanned like cards (Mockups #8, #17, #38, #67): each copy behind is shifted up and right and
    turned a few degrees about its lower-left corner, and dimmed; numbered chips tie them to the points."""
    shots = spec.get("images") or [d.get("image") for d in spec.get("devices", [])] or [spec.get("image")]
    shots = clamp_items(shots, 1, 4, ctx, "device.images")
    n, kind = len(shots), spec.get("device", "browser")
    w = {"phone": 1.9, "tablet": 2.6}.get(kind, 5.2 if n <= 3 else 4.8)
    ratio = {"phone": 1.735, "tablet": 4 / 3}.get(kind, 0.6)
    h = w * ratio
    step, turn = (0.42, -0.3), -4.0 if n <= 3 else -3.0
    avail = BOT - 0.2 - 2.0
    rise = h + (n - 1) * abs(step[1]) + math.sin(math.radians(abs(turn) * (n - 1))) * w
    if rise > avail:
        k = avail / rise
        w, h = w * k, h * k
    x0 = R - w - (n - 1) * step[0] - 0.1
    yb = BOT - 0.25                               # the front card's lower-left corner
    cards = []
    for j in reversed(range(n)):                  # the back card is drawn first
        px, py = x0 + j * step[0], yb + j * step[1]
        d = _shell(c, ctx, kind, px, py - h, w, image=shots[j], name=f"Card {j + 1}", shadow=j == 0, lift=0.25,
                   overlap_ok=True)
        for e in [d["body"]] + d["extras"] + [d["screen"], d["glare"]]:
            _turn(c, e, (px, py), turn * j)
        dim = None
        if j:
            sx, sy, sw, sh_ = d["screen_box"]
            dim = c.shape("rect", sx, sy, sw, sh_, name=f"Card {j + 1} Shade", role="decor", overlap_ok=True,
                          fill="000000", alpha=35 if j == n - 1 and n > 2 else 22)
            _turn(c, dim, (px, py), turn * j)
        # the card's top-right corner, where the fan opens: its number chip goes there, above every card
        r_ = math.radians(turn * j)
        cx_, cy_ = px + w * math.cos(r_) + h * math.sin(r_), py - h * math.cos(r_) + w * math.sin(r_)
        cards.append([j, d, dim, (cx_, cy_), None, None])
    for row in cards:
        j, (cx_, cy_) = row[0], row[3]
        chip = c.shape("ellipse", cx_ - 0.24, cy_ - 0.2, 0.4, 0.4, name=f"Card {j + 1} Chip", role="panel",
                       fill=_lit(c) if j == 0 else c.s["panel"], line=c.s["panel_line"], line_w=0.75, overlap_ok=True)
        lab = c.text(chip.x, chip.y, 0.4, 0.4, f"{j + 1:02d}", name=f"Card {j + 1} Number", size=10.5, font_role="body_bold",
                     color=c.ink(_lit(c)) if j == 0 else c.s["text"], align="ctr", anchor="ctr", fit=False, autofit=False,
                     container=chip.id)
        row[3:] = [chip, lab]
    for k, (j, d, dim, chip, lab) in enumerate(cards):
        _arrive(m, d, 220 * k, glide=True, calm=calm)
        m.add(dim, "fade", "with", delay=220 * k, dur=700, level="subtle")
        m.add(chip, "zoom_fade", "with", delay=220 * k + 600, dur=350, scale_from=0.5, level="subtle")
        m.add(lab, "fade", "with", delay=220 * k + 700, dur=250, level="subtle")
    return x0 - 0.3


def _device_layers(c, ctx, m, spec, calm) -> float:
    """What sits under the screen (Mockups #10, #17; g3 D-5): the device lies flat on the ground plane and two to four
    translucent layers float above it at even gaps - the console, the data lake, the engine - each named on a leader to
    the right. Every layer is the same flat plane as the device, seen through the same isometric camera, so the stack
    stays registered. The layers lift off the device one by one."""
    layers = clamp_items(spec.get("layers", []), 2, 4, ctx, "device.layers")
    n, kind = len(layers), spec.get("device", "phone")
    ratio = 4 / 3 if kind == "tablet" else 1.735
    lit = _lit(c)
    # the isometric camera turns a w x h plane into a rhombus (w + h) * 0.866 wide and (w + h) * 0.5 tall
    gap = 0.62
    avail = BOT - 0.15 - 2.05
    w = 2.0 if kind == "phone" else 2.6
    while w > 1.0 and (w + w * ratio) * 0.5 + n * gap > avail:
        w -= 0.05
    h = w * ratio
    half_w, half_h = (w + h) * 0.866 / 2, (w + h) * 0.5 / 2
    cx = 6.2
    cy0 = BOT - 0.15 - half_h                        # the device's centre on the ground
    d = _shell(c, ctx, kind if kind in ("phone", "tablet") else "phone", cx - w / 2, cy0 - h / 2, w,
               image=spec.get("image"), alt=spec.get("alt", ""), angle="flat", shadow=False, overlap_ok=True)
    k = 1.0 if c.dark else 0.8                       # on white a wide pool reads as a disc: keep it tight and faint
    pool = c.shape("ellipse", cx - half_w * 1.05 * k, cy0 - half_h * 0.9 * k + 0.12, half_w * 2.1 * k, half_h * 1.8 * k,
                   name="Device Ground Shadow", role="decor", overlap_ok=True,
                   fill_raw=fx.radial([("002C28" if c.dark else "128461", 0, 55 if c.dark else 16),
                                       ("002C28" if c.dark else "128461", 100, 0)]), line_raw=NOFILL)
    c.place_before(pool, d["body"])
    plates, notes = [], []
    for k in range(n):                                # bottom layer first; the spec lists them top down
        lay = layers[n - 1 - k]
        pcy = cy0 - gap * (k + 1)
        x, y = cx - w / 2, pcy - h / 2
        pic = None
        if lay.get("image") and Path(lay["image"]).exists():
            pic = c.image_cover(Path(lay["image"]), x, y, w, h, name=f"Layer {n - k} Screen", role="image", alpha=70,
                                descr=lay.get("alt", lay["title"]), overlap_ok=True)
        plate = c.shape("roundRect", x, y, w, h, name=f"Layer {n - k}", role="decor", overlap_ok=True,
                        adj={"adj": 9000},
                        fill_raw=fx.linear([(lit, 0, 34 if c.dark else 26), (lit, 100, 10 if c.dark else 8)], 45)
                        if pic is None else fx.linear([("FFFFFF", 0, 14), ("FFFFFF", 100, 0)], 45),
                        line_raw=c.line_xml(lit, 0.75, alpha=60))
        _perspective(c, [e for e in (pic, plate) if e is not None], "flat")
        # the layer's name on a leader from its right-hand corner
        lx0 = cx + half_w + 0.05
        lead = c.line(lx0, pcy, lx0 + 0.55, pcy, name=f"Layer {n - k} Leader", color=lit, width=0.75, alpha=70,
                      role="decor")
        tx = lx0 + 0.7
        tw_ = R - tx
        th = 0.36
        bh = _h_sig(lay.get("text"), "body", 12.5, tw_) + 0.04 if lay.get("text") else 0
        t1 = c.text(tx, pcy - (th + bh) / 2, tw_, th, lay["title"], name=f"Layer {n - k} Title", size=17, min_size=13,
                    font_role="body_semibold", max_lines=1, anchor="ctr")
        t2 = c.text(tx, pcy - (th + bh) / 2 + th, tw_, bh, lay["text"], name=f"Layer {n - k} Text", size=12.5,
                    min_size=10.5, color=c.s["text_secondary"], max_lines=2, line_spacing=1.1) if lay.get("text") else None
        plates.append([e for e in (pic, plate) if e is not None])
        notes.append((lead, t1, t2))
    _arrive(m, d, 0, trigger="after")
    m.add(pool, "fade", "with", delay=200, dur=700, level="subtle")
    for k, (parts, (lead, t1, t2)) in enumerate(zip(plates, notes)):
        dl = 700 + 250 * k
        for e in parts:
            m.add(e, "glide", "with", delay=dl, dur=800, dy=0.06, bounce=0 if calm else 25, level="subtle")
        m.add(lead, "wipe", "with", delay=dl + 500, dur=350, direction="left", level="subtle")
        m.stagger([t1, t2], "fade", first="with", gap=90, dur=400, level="subtle")
    return cx - half_w - 0.2


def _h_sig(text, role, size, w, spacing=1.1):
    return textfit.measure(plain(text or ""), role, size, w * 72, spacing).height_pt / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _device_points(c, ctx, m, spec, left: float) -> None:
    """The story beside the device(s): a lead, then numbered points."""
    pts = clamp_items(spec.get("points", []), 0, 4, ctx, "device.points")
    lx, lw = L, left - 0.5 - L
    y = 2.45
    if spec.get("text"):
        t = c.text(lx, y, lw, 1.6, spec["text"], name="Lead", size=18, min_size=14, color=c.s["text_secondary"],
                   line_spacing=1.25, max_lines=5)
        m.add(t, "fade", "after", dur=500, level="subtle")
        y += t.text_h + 0.35
    for i, p_ in enumerate(pts):
        mark = c.ring(lx + 0.21, y + 0.21, 0.42, name=f"Point {i + 1} Marker", color=c.s["brand"], thickness=0.1, role="diagram")[0]
        num = c.text(lx, y + 0.06, 0.42, 0.3, str(i + 1), name=f"Point {i + 1} Number", size=12, font_role="body_semibold",
                     color=c.s["accent"], align="ctr", anchor="ctr", fit=False, autofit=False, container=mark.id)
        tt = c.text(lx + 0.62, y, lw - 0.62, 0.42, p_["title"], name=f"Point {i + 1} Title", size=17, min_size=13,
                    font_role="body_semibold", max_lines=1, anchor="ctr")
        tx = c.text(lx + 0.62, y + 0.44, lw - 0.62, 0.7, p_.get("text", ""), name=f"Point {i + 1} Text", size=13, min_size=11,
                    color=c.s["text_secondary"], max_lines=3) if p_.get("text") else None
        trig = m.step if ctx.trigger == "click" else "after"
        m.add(mark, "zoom_fade", trig, dur=400, scale_from=0.4, level="subtle")
        m.add(num, "fade", "with", delay=100, dur=300, level="subtle")
        m.stagger([tt, tx], "float_up", first="with", gap=90, dur=450, level="subtle")
        y += 0.5 + (tx.text_h + 0.32 if tx else 0.25)


# ------------------------------------------------------------------ photo split
def photo_split(spec: dict, ctx: Ctx):
    """A photograph with a glass card over it - the reference decks' signature editorial move.
    Photos come from the user (never stock or generated); without one, a brand plate stands in."""
    rec = ctx.deck.add("photo_split", "Blank", surface="dark")
    c, m = rec.canvas, Motion(rec, ctx)
    img = spec.get("image")
    side = spec.get("side", "left")              # where the card sits
    if img and Path(img).exists():
        pic = c.image_cover(Path(img), 0, 0, 13.333, 7.5, name="Photo", role="image", overlap_ok=True,
                            descr=spec.get("alt", "Photograph"))
    else:
        if img:
            ctx.warnings.append(f"slide {ctx.slide_no}: photo not found: {img} - a brand plate stands in")
        pic = c.image_cover(PLATES / "aurora-dark-2.jpg", 0, 0, 13.333, 7.5, name="Photo", role="backdrop", overlap_ok=True,
                            descr="Brand light field (placeholder for a photograph)")
    c.behind_content(pic)
    # a scrim on the card side keeps text legible on any photograph
    ang = 0 if side == "left" else 180
    scrim = c.shape("rect", 0, 0, 13.333, 7.5, name="Photo Scrim", role="backdrop", overlap_ok=True,
                    fill_raw=fx.linear([("000000", 0, 78), ("000000", 45, 40), ("000000", 100, 0)], ang),
                    line_raw="<a:ln><a:noFill/></a:ln>")
    cw_, ch_ = 5.7, 4.75
    cx_ = L if side == "left" else R - cw_
    cy_ = 1.25
    card = c.shape("roundRect", cx_, cy_, cw_, ch_, name="Glass Card", role="panel",
                   adj=_adj(c, cw_, ch_), fill_raw=fx.linear([("000000", 0, 62), ("002C28", 100, 58)], 90),
                   line_raw=('<a:ln w="9525"><a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="FFFFFF"><a:alpha val="40000"/>'
                             '</a:srgbClr></a:gs><a:gs pos="100000"><a:srgbClr val="FFFFFF"><a:alpha val="8000"/></a:srgbClr>'
                             '</a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill></a:ln>'),
                   effects_raw=fx.effects(fx.shadow("xl")))
    card.fill = "000000"
    pad = 0.42
    on = {"container": card.id}
    y = cy_ + pad
    kicker = None
    if spec.get("kicker"):
        kicker = c.text(cx_ + pad, y, cw_ - 2 * pad, 0.24, spec["kicker"].upper(), name="Kicker", size=11, font_role="body_semibold",
                        color=c.s["accent"], spacing=1.6, fit=False, autofit=False, **on)
        y += 0.42
    head = c.text(cx_ + pad, y, cw_ - 2 * pad, 1.75, spec["headline"], name="Headline", role="title", size=32, min_size=24,
                  font_role="headline", max_lines=3, line_spacing=1.02, **on)
    y += head.text_h + 0.28
    body = None
    if spec.get("text"):
        body = c.text(cx_ + pad, y, cw_ - 2 * pad, cy_ + ch_ - pad - y, spec["text"], name="Body", size=16, min_size=12,
                      color="C8C8C8", line_spacing=1.28, **on)
    credit = None
    if spec.get("credit"):
        credit = c.text(R - 4.5 if side == "left" else L, 6.55, 4.5, 0.22, spec["credit"], name="Source (photo credit)", size=9,
                        color="C8C8C8", align="r" if side == "left" else "l", max_lines=1, fit=False, autofit=False)
    if not any(e.name == "Footer Logo (slide)" for e in c.elements):
        c.footer_overlay()
    m.add(pic, "zoom_fade", "after", dur=2600, scale_from=1.06, level="subtle")       # Ken Burns pull-back
    m.add(scrim, "fade", "with", delay=300, dur=1200)
    m.add(card, "float_up", "with", delay=700, dur=800, offset=0.03, level="subtle")
    m.add(kicker, "fade", "with", delay=1000, dur=400, level="subtle")
    m.add(head, "fade", "with", delay=1050, dur=600, level="subtle")
    m.add(body, "fade", "with", delay=1250, dur=600, level="subtle")
    m.add(credit, "fade", "with", delay=1400, dur=400)
    rec.transition = "fade"
    return rec


# ------------------------------------------------------------------ zoom focus (2 slides)
def zoom_focus(spec: dict, ctx: Ctx):
    """Overview, then Morph flies the camera into one tile (reference: Prezi-style zoom built
    natively from Morph - same-named tiles scale up and the others rush out of frame)."""
    items = clamp_items(spec["items"], 3, 6, ctx, "zoom_focus.items")
    n = len(items)
    f = min(max(int(spec.get("focus", 0)), 0), n - 1)
    cols = 3
    rows = math.ceil(n / cols)
    gap = 0.3
    cw = (CW - (cols - 1) * gap) / cols
    top = 2.35
    ch = (6.35 - top - (rows - 1) * gap) / rows

    def tile_box(i):
        r_, k_ = divmod(i, cols)
        return L + k_ * (cw + gap), top + r_ * (ch + gap), cw, ch

    # ---- slide A: the overview
    recA = ctx.deck.add("zoom_focus:overview", "Title Only")
    c, m = recA.canvas, Motion(recA, ctx)
    kicker, head = headline_and_kicker(recA, spec)
    frame_motion(m, kicker, head)
    for i, it in enumerate(items):
        x, y, w, h = tile_box(i)
        lit = i == f
        tile = feature_panel(c, x, y, w, h, name=f"!!Focus Tile {i + 1}") if lit else c.panel(x, y, w, h, name=f"!!Focus Tile {i + 1}")
        ic = _icon_or_none(c, it.get("icon") or it["title"], x + 0.3, y + 0.3, 0.6, it["title"], f"!!Focus Icon {i + 1}",
                           container=tile.id, variant="green" if lit else None)
        # the words sit at the tile's foot (an editorial card: mark above, name below), the focus tile carries the Ring
        ring = None
        if lit and min(w, h) >= 1.8:
            rd = min(w, h) * 0.4
            ring = c.ring(x + w - 0.3 - rd / 2, y + 0.3 + rd / 2, rd, name="Focus Ring", color="00FFCC" if c.dark else "FFFFFF",
                          alpha=26, role="decor")[0]
            ring.container = tile.id
        body = it.get("text")
        bh = min(0.9, textfit.measure(plain(body), "body", 14, (w - 0.6) * 72, 1.2).height_pt / 72 + 0.04) if body else 0
        tx = c.text(x + 0.3, y + h - 0.3 - bh, w - 0.6, bh, body, name=f"Focus Text {i + 1}", size=14, min_size=11,
                    color="FFFFFF" if lit else c.s["text_secondary"], max_lines=4, container=tile.id) if body else None
        th = min(1.0, h - 1.3 - bh)
        t = c.text(x + 0.3, y + h - 0.3 - bh - (0.12 if body else 0) - th, w - 0.6, th, it["title"], name=f"!!Focus Title {i + 1}",
                   size=26 if rows == 1 else 20, min_size=14, font_role="headline", color="FFFFFF" if lit else None, max_lines=2,
                   anchor="b", container=tile.id)
        dl = i * 250
        m.add(tile, "zoom_fade" if lit else "float_up", "after" if i == 0 else "with", delay=dl, dur=600, offset=0.02,
              scale_from=0.92, level="subtle")
        m.add(ring, "wheel", "with", delay=dl + 200, dur=900)
        m.add(ic, "fade", "with", delay=dl + 150, dur=400)
        m.add(t, "fade", "with", delay=dl + 200, dur=400, level="subtle")
        m.add(tx, "fade", "with", delay=dl + 300, dur=400)
    source_line(recA, spec.get("source"))

    # ---- slide B: the camera has pushed into tile f
    d = spec.get("detail", {})
    pts = d.get("points", [])[:5]
    recB = ctx.deck.add("zoom_focus:detail", "Blank")
    c, m = recB.canvas, Motion(recB, ctx)
    fx0, fy0, fw, fh = tile_box(f)
    BX, BY, BW, BH = L, 0.55, CW, 5.95
    sx, sy = BW / fw, BH / fh
    for i, it in enumerate(items):
        if i == f:
            continue
        x, y, w, h = tile_box(i)
        # every other tile keeps its place relative to the focus tile, scaled with the camera
        nx = BX + (x - fx0) * sx
        ny = BY + (y - fy0) * sy
        tile = c.panel(nx, ny, w * sx, h * sy, name=f"!!Focus Tile {i + 1}")
        tile.role, tile.overlap_ok = "decor", True
        t = c.text(nx + 0.3 * sx, ny + 0.95 * sy, (w - 0.6) * sx, 1.0 * sy, it["title"], name=f"!!Focus Title {i + 1}",
                   role="decor", size=20 * min(sx, sy), font_role="headline", fit=False, autofit=False)
        t.overlap_ok = True
    big = feature_panel(c, BX, BY, BW, BH, name=f"!!Focus Tile {f + 1}", radius=0.18)
    it = items[f]
    # the icon, the headline and the text stand as one block a little above the tile's middle: hung from the top,
    # a short text left the lower third of the tile empty (1.26)
    from ..icons import find as _find_icon
    has_ic = bool(_find_icon(it.get("icon") or it["title"], "green"))
    head_w = 6.9 if pts else 9.5
    th_ = textfit.fit(plain(d.get("headline", it["title"])), "headline", head_w * 72, 1.6 * 72, 40, 28, 1.0, max_lines=2).height_pt / 72
    bh_ = textfit.fit(plain(d["text"]), "body", 6.9 * 72, 3.0 * 72, 18, 13, 1.28).height_pt / 72 if d.get("text") else 0.0
    block = (1.2 if has_ic else 0.0) + th_ + (0.35 + bh_ if bh_ else 0.0)
    dy = max(0.0, min(1.1, (BH - 1.1 - block) / 2 * 0.8))
    ic = _icon_or_none(c, it.get("icon") or it["title"], BX + 0.55, BY + 0.55 + dy, 0.9, it["title"], f"!!Focus Icon {f + 1}",
                       container=big.id, variant="green")
    tt = c.text(BX + 0.55, BY + dy + (1.75 if ic else 0.55), head_w, 1.6, d.get("headline", it["title"]), name=f"!!Focus Title {f + 1}",
                role="title", size=40, min_size=28, font_role="headline", color="FFFFFF", max_lines=2, line_spacing=1.0,
                accent="00FFCC", container=big.id)
    y = BY + dy + (1.75 if ic else 0.55) + tt.text_h + 0.35
    body = c.text(BX + 0.55, y, 6.9, BY + BH - 0.5 - y, d["text"], name="Focus Text", size=18, min_size=13,
                  color="FFFFFF", line_spacing=1.28, container=big.id) if d.get("text") else None   # white on the green tile
    ptx = c.text(BX + 7.9, BY + dy + 1.75, BW - 8.4, BH - 2.3 - dy, pts, name="Focus Points", size=16, min_size=12, color="FFFFFF",
                 bullet="•", accent="00FFCC" if c.dark else "FFFFFF", space_after_pt=8, line_spacing=1.2,
                 container=big.id) if pts else None
    ring = c.ring(BX + BW - 1.25, BY + BH - 1.25, 1.6, name="Focus Ring", color="00FFCC" if c.dark else "FFFFFF", alpha=26,
                  role="decor")[0] if not pts else None
    if ring is not None:
        ring.container = big.id
    m.add(body, "fade", "after", delay=100, dur=600, level="subtle")
    m.add(ptx, "fade", "with" if body else "after", delay=250, dur=600, level="subtle")
    m.add(ring, "wheel", "with", delay=300, dur=1200)
    src = spec.get("detail", {}).get("source") or spec.get("source")
    source_line(recB, src)
    recB.transition = "morph" if m.on("subtle") else "fade"
    recB.transition_ms = 1500
    recB.meta["transition_fixed"] = True
    return [recA, recB]
