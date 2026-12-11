"""Forms from the Neumorphic bundle (references/infographic-study.md, g4 N4, N5 and N8): parts moulded out of the
surface. They are drawn in the Relief material where the look has it (canvas.raised / canvas.pressed) and in the
panel colour everywhere else, so every look can use them; Relief chooses them on its own.

ring_stats  dial    - a native doughnut in a pressed dial set into a raised plate, a knob bead over the arc's start
ring_stats  faders  - pressed tracks with a lit capsule rising out of the floor to a dome cap (2-8 values)
range_bars  faders  - the same tracks, the lit capsule spanning each range
roadmap     groove  - the road pressed into the surface as a groove; milestones are dished buttons that light as
                      the light reaches them (variants.roadmap / variants.racetrack draw it with `groove()`)
"""
from __future__ import annotations

import math

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Emu

from ...core import emu
from .. import fx, glyphs, i18n, living, textfit
from ..canvas import PT_PER_IN, Element, plain
from ..glyphs import Pen
from .base import CW, L, R, Ctx, Motion, clamp_items, diagram_headline, frame_motion, source_line

BOTTOM = 6.32
NOLINE = "<a:ln><a:noFill/></a:ln>"


def _h(text: str | None, role: str, size: float, w: float) -> float:
    return textfit.measure(plain(text or ""), role, size, w * PT_PER_IN, 1.15).height_pt / PT_PER_IN if text else 0.0


def _lit(c) -> tuple[str, str]:
    """The lit gradient (top, foot): Highlight Green into Cato Green on dark, Cato Green into Moss on white."""
    return ("00FFCC", "128461") if c.dark else ("128461", "006F53")


# ------------------------------------------------------------------ material: plates, wells, domes, grooves
def plate(c, prst: str, x, y, w, h, *, name: str, role: str = "panel", adj: dict | None = None, face_raw: str | None = None,
          overlap_ok: bool = True, container=None) -> Element:
    """A raised part: Relief's twin-shadow plate, or a shaded panel-colour shape in any other look."""
    if c.relief:
        return c.raised(prst, x, y, w, h, name=name, role=role, adj=adj, face_raw=face_raw, overlap_ok=overlap_ok,
                        container=container)
    return c.shape(prst, x, y, w, h, name=name, role=role, fill=c.s["panel"], adj=adj, overlap_ok=overlap_ok,
                   container=container, fill_raw=face_raw)


def well(c, prst: str, x, y, w, h, *, name: str, role: str = "panel", adj: dict | None = None, size: float | None = None,
         overlap_ok: bool = True, container=None) -> Element:
    """A pressed part: sunk into Relief's surface, or into the panel colour in any other look."""
    base = c.bg_hex if c.relief else c.s["panel"]
    f, l, e = fx.pressed(base, c.dark, w, h, size)
    el = c.shape(prst, x, y, w, h, name=name, role=role, adj=adj, fill_raw=f, line_raw=l, effects_raw=e,
                 overlap_ok=overlap_ok, container=container)
    el.fill = base
    el.meta["material"] = "pressed"
    return el


def dome(c, x, y, d, *, name: str, container=None) -> Element:
    """A knob or bead: a small dome lifted off the surface."""
    if c.relief:
        return c.raised("ellipse", x, y, d, d, name=name, role="decor", face_raw=fx.dome(c.bg_hex), overlap_ok=True,
                        container=container)
    return c.shape("ellipse", x, y, d, d, name=name, role="decor", fill="FFFFFF" if c.dark else "F0F0F0",
                   overlap_ok=True, container=container)


def groove(c, pen: Pen, width: float, *, name: str) -> Element:
    """A track pressed into the surface along a path: the path's outline offset either side and closed with round
    ends, filled in the pressed material (a freeform, so it takes the inner shadow a stroke cannot)."""
    path = glyphs.to_living(pen)
    n = max(60, int(path.length() / 0.04))
    pts = [path.at(k / n) for k in range(n + 1)]
    hw = width / 2
    left, right = [], []
    for k, p in enumerate(pts):
        a, b = pts[max(0, k - 1)], pts[min(n, k + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        left.append((p[0] + nx * hw, p[1] + ny * hw))
        right.append((p[0] - nx * hw, p[1] - ny * hw))
    out = Pen().move(left[0])
    for q in left[1:]:
        out.line(q)
    ang = math.degrees(math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]))
    out.arc(pts[-1][0], pts[-1][1], hw, ang + 90, ang - 90)              # round end
    for q in reversed(right):
        out.line(q)
    ang0 = math.degrees(math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]))
    out.arc(pts[0][0], pts[0][1], hw, ang0 - 90, ang0 - 270)             # round start
    out.close()
    base = c.bg_hex if c.relief else c.s["panel"]
    x0, y0, x1, y1 = out.bbox()
    _, l, e = fx.pressed(base, c.dark, x1 - x0, y1 - y0, size=width)
    # an even channel along its whole length (a gradient across the box would light one end of a long groove)
    f = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint(base, 84 if c.dark else 94)}</a:gs>'
         f'<a:gs pos="100000">{fx.tint(base, 80 if c.dark else 92)}</a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/>'
         f'</a:gradFill>')
    el = c.custom_shape(x0, y0, x1 - x0, y1 - y0, out.xml((x0, y0, x1, y1)), name=name, role="decor", fill_raw=f,
                        line_raw=l, effects_raw=e)
    el.fill = base
    el.meta.update({"material": "pressed", "road": True})
    return el


def button(c, x, y, w, h, label: str, *, state: str, name: str) -> tuple:
    """A dished button on a groove: a raised pill with a pressed well; a reached milestone's well is lit
    (done in Moss, the current one in the lit gradient). Returns (button, well, face or None, label)."""
    b = plate(c, "roundRect", x - w / 2, y - h / 2, w, h, name=f"{name} Button", adj={"adj": 50000})
    iw, ih = w - 0.12, h - 0.12
    wl = well(c, "roundRect", x - iw / 2, y - ih / 2, iw, ih, name=f"{name} Well", adj={"adj": 50000}, container=b.id)
    face = None
    ink = c.s["text"]
    if state in ("done", "current"):
        top, foot = _lit(c)
        fill = fx.shade_fill(top if state == "current" else "006F53")   # a steep gradient under words reads as a line
        face = c.shape("roundRect", x - iw / 2, y - ih / 2, iw, ih, name=f"{name} Lit", role="panel", adj={"adj": 50000},
                       fill_raw=fill, line_raw=NOLINE, overlap_ok=True, container=wl.id,
                       effects_raw=fx.effects(fx.glow(top, 7 * living.strength(c), 34)) if state == "current" and c.dark else "")
        face.fill = top if state == "current" else "006F53"
        ink = c.ink(face.fill)
    lh = min(ih - 0.08, 0.28)
    lab = c.text(x - iw / 2 + 0.08, y - lh / 2, iw - 0.16, lh, label, name=f"{name} Label", size=12, min_size=10.5,
                 font_role="body_bold", color=ink, align="ctr", anchor="ctr", max_lines=1, container=(face or wl).id)
    return b, wl, face, lab


# ------------------------------------------------------------------ ring_stats: dial
def _dial_chart(c, x, y, d, pct: float, name: str) -> Element:
    """A native two-point doughnut (value, remainder) with a thin ring: the value stays editable in PowerPoint."""
    cd = CategoryChartData()
    cd.categories = ["Value", "Rest"]
    cd.add_series("Value", [pct, max(0.0, 100.0 - pct)])
    gf = c.slide.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Emu(emu(x)), Emu(emu(y)), Emu(emu(d)), Emu(emu(d)), cd)
    gf.name = name
    ch = gf.chart
    ch.has_title = False
    ch.has_legend = False
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    cs = ch._chartSpace
    top, foot = _lit(c)
    ser = cs.find(f".//{{{C}}}ser")
    fills = [fx.linear([(top, 0, None), (foot, 100, None)], 45), "<a:noFill/>"]
    anchor = ser.find(f"{{{C}}}tx")
    for i, f in enumerate(fills):
        dpt = etree.fromstring(f'<c:dPt xmlns:c="{C}" xmlns:a="{A}"><c:idx val="{i}"/><c:bubble3D val="0"/>'
                               f'<c:spPr>{f}<a:ln><a:noFill/></a:ln></c:spPr></c:dPt>')
        anchor.addnext(dpt) if i == 0 else ser.findall(f"{{{C}}}dPt")[-1].addnext(dpt)
    for tag, val in (("holeSize", "86"), ("firstSliceAng", "0")):
        el = cs.find(f".//{{{C}}}{tag}")
        if el is not None:
            el.set("val", val)
    pa = cs.find(f".//{{{C}}}plotArea")
    lay = pa.find(f"{{{C}}}layout")
    if lay is not None:
        pa.remove(lay)
    pa.insert(0, etree.fromstring(
        f'<c:layout xmlns:c="{C}"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>'
        f'<c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))
    for target in (cs, pa):
        sppr = target.find(f"{{{C}}}spPr")
        if sppr is None:
            sppr = etree.SubElement(target, f"{{{C}}}spPr")
            if target is cs and cs.find(f"{{{C}}}txPr") is not None:
                cs.remove(sppr)
                cs.find(f"{{{C}}}txPr").addprevious(sppr)
        for ch_ in list(sppr):
            sppr.remove(ch_)
        etree.SubElement(sppr, f"{{{A}}}noFill")
        etree.SubElement(etree.SubElement(sppr, f"{{{A}}}ln"), f"{{{A}}}noFill")
    return c.record(Element(gf.shape_id, name, "chart", x, y, d, d, is_text_shape=False, is_graphic=True,
                            meta={"type": "doughnut", "style": "dial", "categories": 2, "series": 1}))


def dial(spec: dict, ctx: Ctx):
    """Percentages as dials (Neumorphic v1 #18, #20, #28): a raised ring plate, a pressed dial, a native doughnut
    for the value, a knob bead over the arc's start and the value in the middle."""
    rec = ctx.deck.add("ring_stats", "Title Only")
    rec.meta["variant"] = "dial"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    stats = clamp_items(spec["stats"], 1, 4, ctx, "ring_stats.stats")
    n = len(stats)
    slot = CW / n
    lab_h = max(min(0.95, _h(s["label"], "body", 15, slot - 0.5)) for s in stats)
    D = min(2.75, slot - 0.55, BOTTOM - top - lab_h - 0.45)
    cy = top + 0.2 + D / 2 + max(0.0, (BOTTOM - top - D - lab_h - 0.45) / 2)
    made = []
    for i, s in enumerate(stats):
        cx = L + slot * (i + 0.5)
        pct = max(0.0, min(100.0, float(str(s.get("percent", s.get("value", 0))).rstrip("%"))))
        pl = plate(c, "ellipse", cx - D / 2, cy - D / 2, D, D, name=f"Dial {i + 1} Plate", role="diagram")
        db = 0.84 * D
        base = well(c, "ellipse", cx - db / 2, cy - db / 2, db, db, name=f"Dial {i + 1} Base", container=pl.id)
        cd = 0.72 * D
        chart = _dial_chart(c, cx - cd / 2, cy - cd / 2, cd, pct, f"Dial {i + 1} Chart")
        chart.container = base.id
        rm = cd / 2 * (1 + 0.86) / 2                      # the middle of the doughnut's ring
        kd = max(0.16, cd * 0.08)
        knob = dome(c, cx - kd / 2, cy - rm - kd / 2, kd, name=f"Dial {i + 1} Knob", container=chart.id)
        hole = cd * 0.86
        val = c.text(cx - hole * 0.42, cy - hole * 0.25, hole * 0.84, hole * 0.5, s.get("value", f"{pct:g}%"),
                     name=f"Dial {i + 1} Value", number=True, size=40, min_size=20, font_role="headline", align="ctr",
                     anchor="ctr", max_lines=1, autofit=False, container=chart.id,
                     color=c.s["accent"] if s.get("highlight") and c.dark else c.s["text"])
        lab = c.text(cx - slot / 2 + 0.25, cy + D / 2 + 0.25, slot - 0.5, lab_h + 0.05, s["label"], name=f"Dial {i + 1} Label",
                     size=15, min_size=11, align="ctr", max_lines=4, color=c.s["text_secondary"])
        made.append((pl, base, chart, knob, val, lab, cx, cy, rm, pct))
    for i, (pl, base, chart, knob, val, lab, cx, cy, rm, pct) in enumerate(made):
        dl = 250 * i
        m.add(pl, "zoom_fade", "after" if i == 0 else "with", delay=dl, dur=750, scale_from=0.85, level="subtle")
        m.add(base, "fade", "with", delay=dl + 150, dur=500, level="subtle")
        m.add(chart, "wheel", "with", delay=dl + 400, dur=1500, level="subtle")
        m.add(knob, "zoom_fade", "with", delay=dl + 400, dur=400, scale_from=0.3, level="subtle")
        m.add(val, "zoom_fade", "with", delay=dl + 600, dur=600, scale_from=0.8, level="subtle")
        m.add(lab, "fade", "with", delay=dl + 700, dur=500, level="subtle")
        if pct > 3:
            living.packets(c, m, living.arc(cx, cy, rm, -90, -90 + 3.6 * min(pct, 99.5)), name=f"Dial {i + 1} Light",
                           size=0.09, speed=1.2, rest=1500 + 200 * i, delay=2000 + dl, t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ faders (ring_stats values, range_bars ranges)
def _scale(vmin: float, vmax: float) -> tuple[float, list[float]]:
    """A scale that ends on a round number, with four or five round steps (0, 50, 100 ... rather than 71.5)."""
    raw = (vmax - vmin) / 4
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    step = next(k * mag for k in (1, 2, 2.5, 5, 10) if k * mag >= raw)
    top = vmin + step * math.ceil((vmax - vmin) / step - 1e-9)
    if top <= vmax:
        top += step
    return top, [vmin + step * i for i in range(int(round((top - vmin) / step)) + 1)]


def _fader_bank(c, m, items: list[dict], top: float, x0: float, x1: float, *, caps: bool) -> float:
    """Pressed tracks standing on a floor line, a lit level between lo and hi (fractions of the track) and, for
    values, a dome cap at the level (Neumorphic v1 #27, #33, #95). Returns the floor's y."""
    n = len(items)
    slot = (x1 - x0) / n
    tw = 0.28
    lab_h = max(min(0.7, _h(it["label"], "body", 13, min(2.2, slot - 0.15))) for it in items)
    floor = BOTTOM - lab_h - 0.62
    y_top = top + 0.3
    H = floor - 0.08 - y_top                       # the track, standing on the floor
    pad = 0.05
    made = []
    top_c, foot_c = _lit(c)
    for i, it in enumerate(items):
        cx = x0 + slot * (i + 0.5)
        track = well(c, "roundRect", cx - tw / 2, y_top, tw, H, name=f"Fader {i + 1} Track", role="diagram",
                     adj={"adj": 50000}, size=tw)
        lo, hi = max(0.0, min(1.0, it["lo"])), max(0.0, min(1.0, it["hi"]))
        cw_ = tw - 2 * pad
        inner = H - 2 * pad
        y_hi = y_top + pad + inner * (1 - hi)
        y_lo = y_top + pad + inner * (1 - lo)
        lit_ = None
        if y_lo - y_hi > cw_ * 0.5:
            hl = bool(it.get("highlight"))
            col, foot = (top_c, foot_c) if hl else (c.s["brand"], "006F53")
            lit_ = c.shape("roundRect", cx - cw_ / 2, y_hi, cw_, y_lo - y_hi, name=f"Fader {i + 1} Level", role="diagram",
                           adj={"adj": 50000}, fill_raw=fx.linear([(col, 0, None), (foot, 100, None)], 90), line_raw=NOLINE,
                           overlap_ok=True, container=track.id,
                           effects_raw=fx.effects(fx.glow(col, 6 * living.strength(c), 30)) if hl and c.dark else "")
            lit_.fill = col
        cap = None
        if caps:
            cap_w, cap_h = tw + 0.3, 0.24
            cap = plate(c, "roundRect", cx - cap_w / 2, y_hi - cap_h / 2, cap_w, cap_h, name=f"Fader {i + 1} Cap",
                        role="decor", adj={"adj": 50000}, container=track.id,
                        face_raw=fx.dome(c.bg_hex if c.relief else c.s["panel"]))
        made.append((track, lit_, cap, cx, y_hi, y_lo))
    rule = c.line(x0, floor, x1, floor, name="Fader Floor", color=c.s["rule"], width=0.75, role="decor")
    texts = []
    for i, it in enumerate(items):
        cx = made[i][3]
        w = min(2.2, slot - 0.15)
        hl = bool(it.get("highlight"))
        v = c.text(cx - w / 2, floor + 0.12, w, 0.42, it["value"], name=f"Fader {i + 1} Value", size=20, min_size=13,
                   font_role="headline", number=hl, align="ctr", max_lines=1, autofit=False,
                   color=(c.s["accent"] if c.dark else c.accent_text) if hl else c.s["text"])
        lb = c.text(cx - w / 2, floor + 0.56, w, lab_h + 0.04, it["label"], name=f"Fader {i + 1} Label", size=13,
                    min_size=10.5, align="ctr", max_lines=3, color=c.s["text_secondary"])
        texts.append((v, lb))
    m.add(rule, "wipe", "after", direction="left", dur=500, level="subtle")
    for i, ((track, lit_, cap, cx, y_hi, y_lo), (v, lb)) in enumerate(zip(made, texts)):
        dl = 150 * i
        m.add(track, "fade", "with", delay=dl, dur=400, level="subtle")
        m.add(lit_, "wipe", "with", delay=dl + 200, dur=750, direction="bottom", level="subtle")
        if cap is not None:
            m.add(cap, "glide", "with", delay=dl + 200, dur=750, dy=(y_lo - y_hi) / 7.5, level="subtle")
        m.add(v, "fade", "with", delay=dl + 700, dur=400, level="subtle")
        m.add(lb, "fade", "with", delay=dl + 750, dur=400)
    return floor


def faders(spec: dict, ctx: Ctx):
    """ring_stats as faders: 2-8 values, each a lit level rising out of the floor to its cap."""
    rec = ctx.deck.add("ring_stats", "Title Only")
    rec.meta["variant"] = "faders"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    stats = clamp_items(spec["stats"], 2, 8, ctx, "ring_stats.stats (faders)")
    items = []
    for s in stats:
        p = max(0.0, min(100.0, float(str(s.get("percent", s.get("value", 0))).rstrip("%"))))
        items.append({"label": s["label"], "value": s.get("value", f"{p:g}%"), "lo": 0.0, "hi": p / 100,
                      "highlight": s.get("highlight")})
    if not any(it["highlight"] for it in items):
        max(items, key=lambda it: it["hi"])["highlight"] = True
    w = min(CW, 2.6 * len(items))                      # a few values take generous slots rather than huddling
    _fader_bank(c, m, items, top, L + (CW - w) / 2, L + (CW + w) / 2, caps=True)
    source_line(rec, spec.get("source"))
    return rec


def range_faders(spec: dict, ctx: Ctx):
    """range_bars as faders: each range a lit span on its own pressed track, the scale beside them."""
    rec = ctx.deck.add("range_bars", "Title Only")
    rec.meta["variant"] = "faders"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    ranges = clamp_items(spec["ranges"], 2, 6, ctx, "range_bars.ranges")
    unit = spec.get("unit", "")
    vmin = float(spec.get("min", 0))
    vmax, ticks = _scale(vmin, float(spec.get("max") or max(float(r["max"]) for r in ranges)))
    ticks = spec.get("ticks") or ticks
    span = (vmax - vmin) or 1.0
    items = []
    for r in ranges:
        lo, hi = float(r["min"]), max(float(r["max"]), float(r["min"]) + span * 0.015)
        val = f'{r["min"]:g}-{r["max"]:g}{(" " + unit) if unit and len(unit) <= 3 else ""}' if r["min"] != r["max"] else f'{r["max"]:g}'
        items.append({"label": r["label"], "value": r.get("value", val), "lo": (lo - vmin) / span, "hi": (hi - vmin) / span,
                      "highlight": r.get("highlight")})
    x0 = L + 1.35
    w = min(R - x0, 3.0 * len(items))
    x0 += (R - x0 - w) / 2 * 0.5                       # the bank sits toward the scale, not stranded right of it
    # the scale and its faint gridlines first, so the tracks stand in front of them
    slot = w / len(items)
    lab_h = max(min(0.7, _h(it["label"], "body", 13, min(2.2, slot - 0.15))) for it in items)
    floor = BOTTOM - lab_h - 0.62
    y_top, pad = top + 0.3, 0.05
    inner = floor - 0.08 - y_top - 2 * pad
    for k, tv in enumerate(ticks):
        y = y_top + pad + inner * (1 - (float(tv) - vmin) / span)
        t = c.text(L, y - 0.13, 1.0, 0.26, f"{float(tv):g}", name=f"Tick {k + 1}", role="decor", size=11, align="r",
                   color=c.s["text_muted"], fit=False, autofit=False)
        g = c.line(x0 - 0.15, y, x0 + w, y, name=f"Grid {k + 1}", color=c.s["rule"], width=0.5, alpha=40, role="decor") \
            if float(tv) > vmin else None
        m.add(t, "fade", "with", delay=100 + 40 * k, dur=400)
        m.add(g, "fade", "with", delay=100 + 40 * k, dur=400)
    if unit:
        u = c.text(L, floor + 0.12, 1.05, 0.62, unit + (f" · {i18n.t('lower_better')}" if spec.get("lower_is_better") else ""),
                   name="Axis Unit", role="decor", size=11, align="r", color=c.s["text_muted"], max_lines=3, autofit=False)
        m.add(u, "fade", "with", delay=300, dur=400)
    _fader_bank(c, m, items, top, x0, x0 + w, caps=False)
    source_line(rec, spec.get("source"))
    return rec
