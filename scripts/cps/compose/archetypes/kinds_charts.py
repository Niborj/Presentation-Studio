"""Draft plug-in kinds for data slides drawn from native shapes (2.0): every mark is a freeform, a rectangle or a
Ring, so each part can build, light and be edited on its own. No PowerPoint chart objects.

radar      web       a spider chart: the web in hairline polygons, each series a shaded polygon with points on the
                     axes, light running round the lit one; axis names and the lit series' values round the outside
           petals    one petal per axis, its length the value (a rose), for a single series
treemap    blocks    a squarified treemap of panels, the largest lit; a block too small for its words is named
                     outside it on a leader
           strip     one bar across the slide cut in proportion, the parts named above and below it in turn
trend      line      one large line with light running along it, the last value called out large, marked points
                     annotated
           area      the area under the line, the target as a dashed rule and the gap to it shaded and named
pictogram  figures   rows of person figures (a head and a body), the counted ones lit; one figure may stand for many
           bars      each count as a bar of pips with the number large beside it

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether
a plan exists and the layout draws it. A kind's own layout holds anything inside the kind's limits; its second
layout hands back what it cannot hold. Geometry comes from the data: equal values, zero and the full scale are
drawn as what they are. Numbers are set as written (`1,240`, `99.2%`); labels sit on their marks, with no gridlines
beyond the faint web or guide that the chart cannot be read without.
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from ..glyphs import Pen, cut_color, glyph, polar, ramp
from ...core import contrast
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"
TOP, FLOOR = 2.3, 6.35              # the content frame under a two-line headline; the source line sits below it


# ================================================================== shared pieces
def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _lines(text: str, role: str, pt: float, w: float) -> int:
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, 1.15)
    return 99 if f.broken_word else len(f.lines)


def _w1(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _tw(text: str, role: str, pt: float, w: float) -> float:
    """The width of the widest line a text sets in a box `w` wide."""
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, 1.15)
    return max((textfit.width_pt(x, role, pt) for x in f.lines), default=0.0) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _num(v) -> float:
    """A number from a value as a person writes it: 42, "42", "1,240", "$1.2M", "38%". Anything else is 0."""
    if isinstance(v, bool):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else 0.0
    import re
    t = str(v or "").strip().replace(",", "").replace("−", "-")
    mt = re.search(r"-?\d+(?:\.\d+)?", t)
    if not mt:
        return 0.0
    x = float(mt.group(0))
    tail = t[mt.end():].strip()[:1]
    return x * {"k": 1e3, "K": 1e3, "m": 1e6, "M": 1e6, "B": 1e9, "b": 1e9}.get(tail, 1.0)


def _fmt(v: float, unit: str = "") -> str:
    """A number as a person writes it: 1,240 / 99.2 / 0.5, with its unit where it belongs (38%, $40, 42 ms)."""
    a = abs(v)
    if a >= 1e5 or float(v).is_integer():
        s = f"{v:,.0f}"
    elif a >= 100:
        s = f"{v:,.1f}".rstrip("0").rstrip(".")
    else:
        s = f"{v:.2f}".rstrip("0").rstrip(".")
    unit = str(unit or "").strip()
    if not unit:
        return s
    sign = "-" if s.startswith("-") else ""
    if unit[0] in "$€£" and (len(unit) == 1 or unit[1:] in ("k", "K", "M", "m", "bn", "B")):
        return sign + unit[0] + s.lstrip("-") + unit[1:]           # $940k, €1.2M
    if unit in ("k", "K", "M", "bn", "B") or (unit[0] in "%°x" and len(unit) <= 2):
        return s + unit
    return f"{s} {unit}"


def _key_line(c, x: float, y: float, w: float, *, name: str, color: str, lit: bool, dash: str | None, width: float = 1.75):
    """A legend key: a short stroke drawn as the series it names is drawn (lit, dashed or dotted)."""
    ln, eff = living.neon_line(c, color, width, lit=lit, dash=dash)
    path = f'<a:path w="{int(w * 914400)}" h="1" fill="none"><a:moveTo><a:pt x="0" y="0"/></a:moveTo>' \
           f'<a:lnTo><a:pt x="{int(w * 914400)}" y="0"/></a:lnTo></a:path>'
    el = c.custom_shape(x, y, w, 0.001, path, name=name, role="decor", fill_raw="<a:noFill/>", line_raw=ln,
                        effects_raw=eff)
    return el


def _stroke_shape(c, pen: Pen, *, name: str, line_raw: str, effects_raw: str = "", role: str = "decor"):
    """An open or closed outline with no fill (web rings, spokes, guides)."""
    x0, y0, x1, y1 = pen.bbox()
    w, h = max(x1 - x0, 0.01), max(y1 - y0, 0.01)
    return c.custom_shape(x0, y0, w, h, pen.xml((x0, y0, x0 + w, y0 + h), fill=False), name=name, role=role,
                          fill_raw="<a:noFill/>", line_raw=line_raw, effects_raw=effects_raw)


def _fill_shape(c, pen: Pen, *, name: str, fill_raw: str, line_raw: str = NOLINE, effects_raw: str = "",
                role: str = "diagram", descr: str = ""):
    x0, y0, x1, y1 = pen.bbox()
    w, h = max(x1 - x0, 0.01), max(y1 - y0, 0.01)
    return c.custom_shape(x0, y0, w, h, pen.xml((x0, y0, x0 + w, y0 + h)), name=name, role=role, fill_raw=fill_raw,
                          line_raw=line_raw, effects_raw=effects_raw, descr=descr)


def _thin(c, color: str, alpha: float, width: float = 0.75, dash: str | None = None) -> str:
    d = f'<a:prstDash val="{dash}"/>' if dash else ""
    return (f'<a:ln w="{int(width * 12700)}" cap="rnd"><a:solidFill>{fx.tint(color, alpha=alpha)}</a:solidFill>{d}'
            f'<a:round/></a:ln>')


def _overlap(a, b, pad: float = 0.0) -> bool:
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


def _inside(a, box) -> bool:
    return a[0] >= box[0] - 1e-6 and a[1] >= box[1] - 1e-6 and a[2] <= box[2] + 1e-6 and a[3] <= box[3] + 1e-6


# ================================================================== radar
def _radar_data(spec: dict):
    axes = [plain(str(a)) for a in (spec.get("axes") or [])]
    series = []
    for s in spec.get("series") or []:
        if not isinstance(s, dict):
            continue
        raw = list(s.get("values") or [])[:len(axes)]
        vals = [max(0.0, min(100.0, _num(v))) for v in raw] + [0.0] * (len(axes) - len(raw))
        series.append({"name": plain(str(s.get("name", ""))), "values": vals, "highlight": bool(s.get("highlight"))})
    return axes, series


def _lead(series: list[dict]) -> int:
    """The lit series: the one marked `highlight`, else the first."""
    return next((i for i, s in enumerate(series) if s["highlight"]), 0)


def _angles(n: int, start: float = -90) -> list[float]:
    return [start + 360 * i / n for i in range(n)]


RTOP, RFLOOR = 2.22, 6.42           # a diagram may use the frame to its edges


def _axis_text(name: str, val: str, ca: float, sa: float, pt: float, max_w: float):
    """(markup, plain) of one axis label: the score on the side that faces the web, so it sits next to its point."""
    one = f"{name}  {val}"
    if ca > 0.3:
        return f"*{val}*  {name}", f"{val}  {name}"
    if ca < -0.3:
        return f"{name}  *{val}*", one
    if _lines(one, "body_semibold", pt, max_w) <= 1:
        return f"{name}  *{val}*", one
    return (f"{name}\n*{val}*", f"{name}\n{val}") if sa < 0 else (f"*{val}*\n{name}", f"{val}\n{name}")


def _ring_label_boxes(n: int, rad: float, names: list[str], vals: list[str], pt: float, max_w: float, start: float = -90):
    """Where each axis label stands round a circle of radius `rad` (relative to the centre): left of the axes that
    point left, right of those that point right, above the top and below the bottom. None when a label needs more
    than two lines or two labels touch."""
    out = []
    for a, nm, v in zip(_angles(n, start), names, vals):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        mw = max_w * 1.4 if abs(ca) <= 0.3 else max_w          # above and below the web a name may run wider
        text, flat = _axis_text(nm, v, ca, sa, pt, mw)
        if _lines(flat, "body_semibold", pt, mw) > (3 if "\n" in flat else 2):
            return None
        w = min(mw, _tw(flat, "body_semibold", pt, mw) + 0.05)
        h = _h(flat, "body_semibold", pt, w, 1.05)
        px, py = rad * ca, rad * sa
        if ca > 0.3:
            x0, align = px, "l"
        elif ca < -0.3:
            x0, align = px - w, "r"
        else:
            x0, align = px - w / 2, "ctr"
        if sa < -0.3:
            y0, anchor = py - h, "b"
        elif sa > 0.3:
            y0, anchor = py, "t"
        else:
            y0, anchor = py - h / 2, "ctr"
        out.append({"box": (x0, y0, x0 + w, y0 + h), "align": align, "anchor": anchor, "text": text})
    for i in range(n):
        for j in range(i + 1, n):
            if _overlap(out[i]["box"], out[j]["box"], 0.06):
                return None
    return out


COL_W = 3.0                          # the column of keys, names and note left of the web
KEY_W = 0.46                         # a key's stroke


def _column_plan(entries: list[str], note: str | None, one: bool):
    """The left column: a key and a name for each series, and the note under them."""
    for name_pt, note_pt in ((24, 17), (22, 16), (20, 15), (18, 15), (17, 14), (16, 13)) if one else \
            ((19, 16), (18, 15), (17, 15), (16, 14), (15, 13)):
        role = "headline" if one else "body_semibold"
        nw = COL_W - KEY_W - 0.2
        if any(_lines(e, role, name_pt, nw) > (3 if one else 2) for e in entries):
            continue
        if note and _lines(note, "body", note_pt, COL_W) > (6 if note_pt > 14 else 8):
            continue
        hs = [_h(e, role, name_pt, nw, 1.05) for e in entries]
        nh = _h(note, "body", note_pt, COL_W, 1.2) if note else 0.0
        gap = 0.26
        total = sum(hs) + gap * (len(hs) - 1) + ((0.36 + nh) if note else 0.0)
        if total <= RFLOOR - RTOP:
            return {"mode": "column", "name_pt": name_pt, "note_pt": note_pt, "role": role, "hs": hs, "nh": nh, "gap": gap,
                    "h": total, "nw": nw}
    return None


def _row_plan(entries: list[str]):
    """The key as one row under the headline: a stroke and a name for each series."""
    pt = 16
    ws = [_w1(e, "body_semibold", pt) + 0.04 for e in entries]
    total = sum(KEY_W + 0.14 + w for w in ws) + 0.44 * (len(ws) - 1)
    if total > 7.6:
        return None
    return {"mode": "row", "name_pt": pt, "ws": ws, "w": total, "h": textfit.first_line_pt(pt, 1.0) / 72 + 0.04}


def _web_fit(n: int, names, vals, room_w: float, room_h: float, petals: bool, legend_box=None, frame=None):
    """The largest web (and label size) whose labels fit the room; with `legend_box`, placed so it stays clear of it.
    A web of six or eight axes may turn half a step (no axis straight up or down) when that buys a web clearly
    larger: its labels then stand beside it instead of above and below."""
    out = _web_fit_at(n, names, vals, room_w, room_h, petals, legend_box, frame, -90)
    if n in (6, 8) and not petals:                 # a turned four-axis web is a square box, no longer a radar
        alt = _web_fit_at(n, names, vals, room_w, room_h, petals, legend_box, frame, -90 + 180 / n)
        if alt is not None and (out is None or alt["r"] >= out["r"] + 0.2):
            out = alt
    return out


def _web_fit_at(n, names, vals, room_w, room_h, petals, legend_box, frame, start):
    best = None
    gap = 0.24 if petals else 0.17
    for pt in (15, 14, 13, 12):
        for r10 in range(205, 115, -5):
            r = r10 / 100
            boxes = _ring_label_boxes(n, r + gap, names, vals, pt, 2.4, start)
            if boxes is None:
                continue
            xs = [b["box"][0] for b in boxes] + [b["box"][2] for b in boxes] + [-r, r]
            ys = [b["box"][1] for b in boxes] + [b["box"][3] for b in boxes] + [-r, r]
            ext = (min(xs), min(ys), max(xs), max(ys))
            if ext[2] - ext[0] > room_w or ext[3] - ext[1] > room_h:
                continue
            fx0, fy0, fx1, fy1 = frame
            cy = fy0 + (fy1 - fy0 - (ext[3] - ext[1])) / 2 - ext[1]
            cx = (fx0 + fx1) / 2 - (ext[0] + ext[2]) / 2
            if legend_box is not None:
                # slide the web right, as far as the margin allows, until no label or the web itself meets the key
                ok = False
                while cx + ext[2] <= fx1 + 1e-6:
                    parts = [(cx + b["box"][0], cy + b["box"][1], cx + b["box"][2], cy + b["box"][3]) for b in boxes]
                    parts.append((cx - r, cy - r, cx + r, cy + r))
                    if not any(_overlap(p, legend_box, 0.12) for p in parts):
                        ok = True
                        break
                    cx += 0.1
                if not ok:
                    continue
            cand = {"pt": pt, "r": r, "boxes": boxes, "cx": cx, "cy": cy, "start": start}
            if best is None or r > best["r"] + 0.25:
                best = cand
            break
        if best is not None and best["r"] >= 1.6:
            break
    return best


def _radar_plan(spec: dict, petals: bool = False):
    axes, series = _radar_data(spec)
    n, k = len(axes), len(series)
    if not (3 <= n <= 8 and 1 <= k <= 3):
        return None
    lead = _lead(series)
    vals = [_fmt(v) for v in series[lead]["values"]]
    names = [s["name"] for s in series]
    note = spec.get("note")
    if not note:
        # the key in one row under the headline and the web centred in the frame: a hero web, not a web beside an island
        row = _row_plan(names)
        if row is not None:
            box = (L, RTOP, L + row["w"], RTOP + row["h"])
            web = _web_fit(n, axes, vals, CW, RFLOOR - RTOP, petals, legend_box=box, frame=(L, RTOP, R, RFLOOR))
            if web is not None:
                return {"axes": axes, "series": series, "lead": lead, "leg": row, **web}
    col = _column_plan(names, note, k == 1)
    if col is None:
        return None
    wx0 = L + COL_W + 0.5                     # the web's own area: from the column's gutter to the right margin
    web = _web_fit(n, axes, vals, R - wx0, RFLOOR - RTOP, petals, frame=(wx0, RTOP, R, RFLOOR))
    if web is None:
        return None
    return {"axes": axes, "series": series, "lead": lead, "leg": col, **web}


def _radar_key(c, plan: dict, keys: list[tuple[str, bool, str | None]], swatch=None):
    """Draw the key: one row under the headline, or a column of keys and names (and the note) left of the web.
    `swatch(x, mid, i)` draws a series' key mark in place of the stroke and its point (the petals' petal)."""
    leg, series = plan["leg"], plan["series"]
    made = []
    if leg["mode"] == "row":
        x, y = L, RTOP
        mid = y + leg["h"] / 2 - 0.02
        for i, s in enumerate(series):
            color, lit, dash = keys[i]
            if swatch is not None:
                key, dot = swatch(x, mid, i), None
            else:
                key = _key_line(c, x, mid, KEY_W, name=f"Series {i + 1} Key", color=color, lit=lit, dash=dash)
                dot = c.shape("ellipse", x + KEY_W / 2 - 0.06, mid - 0.06, 0.12, 0.12, name=f"Series {i + 1} Key Point",
                              role="decor", fill=color, overlap_ok=True)
            name = c.text(x + KEY_W + 0.14, y, leg["ws"][i], leg["h"], s["name"], name=f"Series {i + 1} Name",
                          size=leg["name_pt"], min_size=leg["name_pt"], font_role="body_semibold", max_lines=1,
                          color=c.s["text"] if lit else c.s["text_secondary"], balance=False, autofit=False)
            made.append((key, dot, name))
            x += KEY_W + 0.14 + leg["ws"][i] + 0.44
        return made, None
    y = plan["cy"] - leg["h"] / 2
    y = max(RTOP, min(RFLOOR - leg["h"], y))
    for i, s in enumerate(series):
        color, lit, dash = keys[i]
        h = leg["hs"][i]
        mid = y + textfit.first_line_pt(leg["name_pt"], 1.05) / 72 / 2 + 0.02
        if swatch is not None:
            key, dot = swatch(L, mid, i), None
        else:
            key = _key_line(c, L, mid, KEY_W, name=f"Series {i + 1} Key", color=color, lit=lit, dash=dash)
            dot = c.shape("ellipse", L + KEY_W / 2 - 0.065, mid - 0.065, 0.13, 0.13, name=f"Series {i + 1} Key Point",
                          role="decor", fill=color, overlap_ok=True)
        name = c.text(L + KEY_W + 0.2, y, leg["nw"], h + 0.04, s["name"], name=f"Series {i + 1} Name", size=leg["name_pt"],
                      min_size=leg["name_pt"], font_role=leg["role"], line_spacing=1.05,
                      color=c.s["text"] if lit else c.s["text_secondary"], balance=False)
        made.append((key, dot, name))
        y += h + leg["gap"]
    return made, y


def _radar_note(c, spec: dict, plan: dict, y: float | None):
    leg = plan["leg"]
    if not spec.get("note") or leg["mode"] != "column" or y is None:
        return None
    y += 0.36 - leg["gap"]
    return c.text(L, y, COL_W, leg["nh"] + 0.06, spec["note"], name="Chart Note", size=leg["note_pt"],
                  min_size=leg["note_pt"], color=c.s["text_secondary"], line_spacing=1.2, balance=False)


def _radar_labels(c, plan: dict):
    out = []
    for i, b in enumerate(plan["boxes"]):
        x0, y0, x1, y1 = b["box"]
        out.append(c.text(plan["cx"] + x0, plan["cy"] + y0, x1 - x0 + 0.02, y1 - y0 + 0.04, b["text"], name=f"Axis {i + 1} Label",
                          size=plan["pt"], min_size=plan["pt"], font_role="body_semibold", align=b["align"],
                          anchor=b["anchor"], line_spacing=1.05, accent=c.accent_text, max_lines=3, balance=False))
    return out


def _series_styles(c, k: int, lead: int):
    """(colour, lit, dash) per series: the lit series in the surface's light, the others quiet, dashed and dotted, so
    they part by line as well as by colour."""
    quiet = [(c.s["text_secondary"], False, "dash"), (c.s["text_muted"], False, "sysDot")]
    out, q = [], 0
    for i in range(k):
        if i == lead:
            out.append((_lit(c), True, None))
        else:
            out.append(quiet[min(q, 1)])
            q += 1
    return out


@kind("radar", group="data",
      purpose="Several qualities scored on one scale of 0 to 100 and read as a shape: where something is strong, where "
              "it is thin, and how two or three things compare.",
      use_when="A maturity, readiness or fit assessment: 4-8 short axis names and 1-3 series, each a name and one score "
               "per axis (0-100). The first series is lit unless another has `highlight: true`. `note` adds a line under "
               "the key. `variant: petals` draws a single series as a rose of petals.",
      required=["headline", "axes", "series"], optional=["note", "kicker", "source"],
      limits={"axes": [4, 8], "series": [1, 3], "values": [0, 100], "axis_words": 3, "name_words": 4, "note_words": 20},
      motion="The web and the key fade in; the quiet series open out from the centre, then the lit one, its points "
             "landing on the axes; the axis names follow round the clock. Light keeps running round the lit shape.",
      original="web", signature={"axes", "series"}, aliases=("spider", "spider_chart"))
def radar(spec: dict, ctx: Ctx):
    """A spider chart: hairline web, each series a shaded polygon with a point on every axis, the lit one in light
    with a comet running round it, and the axis names with the lit series' scores round the outside. Suits a profile
    of four to eight qualities, alone or set against one or two others."""
    axes, series = _radar_data(spec)
    axes = clamp_items(axes, 4, 8, ctx, "radar.axes")
    series = clamp_items(series, 1, 3, ctx, "radar.series")
    spec = {**spec, "axes": axes[:8], "series": [{**s, "values": s["values"][:8]} for s in series[:3]]}
    plan = _radar_plan(spec)
    if plan is None:                          # words too long for the frame: shorter axis names in the same layout
        spec = {**spec, "axes": [a if len(a) <= 18 else a[:17].rstrip() + "." for a in spec["axes"]],
                "note": (spec.get("note") or "")[:160] or None}
        plan = _radar_plan(spec)
        ctx.warnings.append(f"slide {ctx.slide_no}: radar axis names or series names are too long for the web; shortened")
    rec = ctx.deck.add("radar", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if plan is None:
        source_line(rec, spec.get("source"))
        return rec
    axes, series, lead, cx, cy, r = (plan[x] for x in ("axes", "series", "lead", "cx", "cy", "r"))
    n = len(axes)
    ang = _angles(n, plan["start"])
    styles = _series_styles(c, len(series), lead)
    # ---- the web: a faint field, four hairline polygons, the spokes
    outer = [polar(cx, cy, r, a) for a in ang]
    field = _fill_shape(c, Pen().poly(outer), name="Web Field", role="decor",
                        fill_raw=fx.radial([(c.s["brand"], 0, 4 if not c.dark else 6), (c.s["brand"], 100, 14 if c.dark else 9)]))
    rings = []
    for q in (1, 2, 3, 4):
        pts = [polar(cx, cy, r * q / 4, a) for a in ang]
        rings.append(_stroke_shape(c, Pen().poly(pts), name=f"Web Ring {q * 25}",
                                   line_raw=_thin(c, c.s["text_muted"], 70 if q == 4 else 38, 0.9 if q == 4 else 0.6)))
    sp = Pen()
    for p in outer:
        sp.move((cx, cy)).line(p)
    spokes = _stroke_shape(c, sp, name="Web Spokes", line_raw=_thin(c, c.s["text_muted"], 38, 0.6))
    # ---- the series: quiet ones first, the lit one on top
    order = [i for i in range(len(series)) if i != lead] + [lead]
    shapes = {}
    for i in order:
        color, lit, dash = styles[i]
        pts = [polar(cx, cy, r * v / 100, a) for v, a in zip(series[i]["values"], ang)]
        if lit:
            ln, eff = living.neon_line(c, color, 2.25, lit=True)
            fill = fx.linear([(color, 0, 40 if c.dark else 30), (color, 100, 14 if c.dark else 10)], 90)
        else:
            ln, eff = _thin(c, color, 90, 1.6, dash), ""
            fill = fx.linear([(color, 0, 14 if dash == "dash" else 6), (color, 100, 5 if dash == "dash" else 2)], 90)
        poly = _fill_shape(c, Pen().poly(pts), name=f"Series {i + 1} Shape", fill_raw=fill, line_raw=ln, effects_raw=eff,
                           descr=f"{series[i]['name']}: " + ", ".join(f"{a} {_fmt(v)}" for a, v in zip(axes, series[i]["values"])))
        d = 0.15 if lit else 0.1
        dots = [c.shape("ellipse", x - d / 2, y - d / 2, d, d, name=f"Series {i + 1} Point {j + 1}", role="decor", fill=color,
                        overlap_ok=True) for j, (x, y) in enumerate(pts)]
        shapes[i] = (poly, dots, pts)
    labels = _radar_labels(c, plan)
    column, y_end = _radar_key(c, plan, styles)
    note = _radar_note(c, spec, plan, y_end)
    # ---- motion: key and web, then the shapes from the centre, then the names round the clock
    for j, (key, dot, name) in enumerate(column):
        m.add(key, "wipe", "after" if j == 0 else "with", direction="left", delay=j * 120, dur=400)
        m.add(dot, "fade", "with", delay=j * 120 + 150, dur=300)
        m.add(name, "fade", "with", delay=j * 120 + 80, dur=400, level="subtle")
    m.add(note, "fade", "with", delay=300, dur=450)
    m.add(field, "fade", "with", delay=100, dur=600)
    m.stagger(rings, "fade", first="with", gap=90, dur=450)
    m.add(spokes, "fade", "with", delay=200, dur=500)
    for i in order:
        poly, dots, _ = shapes[i]
        lit = i == lead
        m.add(poly, "zoom_fade", (m.step if lit else "after"), dur=700 if lit else 550, scale_from=0.25, level="subtle")
        for j, d_ in enumerate(dots):
            m.add(d_, "fade", "with", delay=250 + j * 40, dur=300, level="subtle" if lit else "standard")
    m.stagger(labels, "fade", first="after", gap=70, dur=350)
    poly, dots, pts = shapes[lead]
    loop = living.Path.polyline(pts + [pts[0]])
    loop.closed = True
    if loop.length() > 2.0:
        living.packets(c, m, loop, name="Lit Series Light", color=_lit(c), size=0.11, tail=2, speed=1.6,
                       avoid=[(x - 0.12, y - 0.12, x + 0.12, y + 0.12) for x, y in pts], trigger="after")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ radar: petals
def _petal(cx: float, cy: float, r0: float, r1: float, a: float, hr: float) -> Pen:
    """A teardrop on the axis `a`: a point at r0 swelling to a round head whose outer edge is at r1."""
    tip = polar(cx, cy, r0, a)
    dh = r1 - hr
    hc = polar(cx, cy, dh, a)
    right, left = polar(hc[0], hc[1], hr, a + 90), polar(hc[0], hc[1], hr, a - 90)
    k = max(0.01, dh - r0)
    mid = polar(cx, cy, r0 + k * 0.5, a)
    c1r, c1l = polar(mid[0], mid[1], hr * 0.95, a + 90), polar(mid[0], mid[1], hr * 0.95, a - 90)
    p = Pen().move(tip).cubic(polar(tip[0], tip[1], hr * 0.5, a + 90), c1r, right)
    p.arc(hc[0], hc[1], hr, a + 90, a - 90)
    return p.cubic(c1l, polar(tip[0], tip[1], hr * 0.5, a - 90), tip).close()


def _petals_fits(spec: dict) -> bool:
    _, series = _radar_data(spec)
    return len(series) == 1 and 4 <= len(spec.get("axes") or []) <= 8 and _radar_plan(spec, petals=True) is not None


@form("radar", "petals", original="web", fits=_petals_fits)
def radar_petals(spec: dict, ctx: Ctx):
    """A rose for a single series: one petal on each axis, its length the score, the longest lit and the rest
    stepping down one green round a small Ring, inside a slowly turning dotted full-score guide. Suits one profile
    where the eye should find the strongest and the thinnest quality first."""
    plan = _radar_plan(spec, petals=True) if _petals_fits(spec) else None
    if plan is None:
        return hand_back("radar", spec, ctx, "radar 'petals' draws one series of 4-8 axes with short names; drawn as a web")
    rec = ctx.deck.add("radar", "Title Only")
    rec.meta["variant"] = "petals"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    axes, series, cx, cy, r = (plan[x] for x in ("axes", "series", "cx", "cy", "r"))
    vals = series[0]["values"]
    n = len(axes)
    ang = _angles(n, plan["start"])
    r0 = 0.27
    rank = sorted(range(n), key=lambda i: (-vals[i], i))
    top = rank[0]
    # the longest in the surface's light; the rest step down from Cato Green, never through a paler green that would
    # read as a second light (some surfaces' ramps open with one)
    lum = lambda t: contrast(t, "000000")
    deep = [t for t in dict.fromkeys(ramp(c, 8)) if lum(t) <= lum("128461") + 1e-6] or ramp(c, 2)[1:]
    ramp_c = ramp(c, n, 0)[:1] + [deep[round(k * (len(deep) - 1) / max(1, n - 2))] for k in range(n - 1)]
    colors = [ramp_c[rank.index(i)] for i in range(n)]
    lit = _lit(c)
    # ---- the guide: spokes and the full-score circle (turning slowly where the look allows)
    sp = Pen()
    for a in ang:
        sp.move(polar(cx, cy, r0 + 0.04, a)).line(polar(cx, cy, r, a))
    spokes = _stroke_shape(c, sp, name="Petal Spokes", line_raw=_thin(c, c.s["text_muted"], 34, 0.6))
    guide = c.shape("ellipse", cx - r, cy - r, 2 * r, 2 * r, name="Full Score Guide", role="decor", overlap_ok=True,
                    fill_raw="<a:noFill/>", line_raw=_thin(c, c.s["text_muted"], 70, 1.1, "sysDot"))
    hub = c.ring(cx, cy, 2 * r0 - 0.06, name="Hub Ring", color=c.s["brand"], thickness=0.24, role="diagram")[0]
    # ---- the petals: the longest lit, the others on the ramp
    petals = []
    for i in rank[::-1]:
        v, a = vals[i], ang[i]
        r1 = r0 + (r - r0) * v / 100
        if r1 - r0 < 0.07:
            petals.append((i, None))
            continue
        room = (r1 * 0.72) * math.sin(math.pi / n) * 0.92           # half the space between neighbours at the head
        hr = max(0.03, min(room, 0.34 * (r1 - r0), 0.36))
        pen = _petal(cx, cy, r0, r1, a, hr)
        el = glyph(c, pen, name=f"Petal {i + 1}", color=colors[i], glow=(i == top), cut=2.0)
        petals.append((i, el))
    labels = _radar_labels(c, plan)

    def swatch(x, mid, i):                             # the key is a small lit petal, drawn as the chart is drawn
        return glyph(c, _petal(x, mid, 0.0, KEY_W, 0.0, 0.11), name=f"Series {i + 1} Key", color=colors[top],
                     glow=True, cut=None, role="decor")
    column, y_end = _radar_key(c, plan, [(lit, True, None)], swatch=swatch)
    note = _radar_note(c, spec, plan, y_end)
    for j, (key, dot, name) in enumerate(column):
        m.add(key, "wipe", "after", direction="left", dur=400)
        m.add(dot, "fade", "with", delay=150, dur=300)
        m.add(name, "fade", "with", delay=80, dur=400, level="subtle")
    m.add(note, "fade", "with", delay=300, dur=450)
    m.add(guide, "fade", "with", delay=100, dur=700)
    m.add(spokes, "fade", "with", delay=150, dur=500)
    m.add(hub, "zoom_fade", "with", delay=200, dur=500, scale_from=0.5)
    by_axis = {i: el for i, el in petals}
    for j, i in enumerate(range(n)):
        el = by_axis.get(i)
        m.add(el, "zoom_fade", "after" if j == 0 else "with", delay=j * 110, dur=550, scale_from=0.2, level="subtle")
        m.add(labels[i], "fade", "with", delay=j * 110 + 250, dur=350)
    if living.alive(m) and not living.calm(c):            # the full-score guide turns slowly while the slide is up
        m.add(guide, "spin_slow", "with", delay=0, dur=90000, repeat=-1, ambient=True, turn=360, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== treemap
GAP = 0.12                          # between blocks
GUTTER = 2.7                        # the column of names for blocks too small to hold them


def _parts(spec: dict) -> list[dict]:
    out = []
    for p in spec.get("parts") or []:
        if not isinstance(p, dict):
            continue
        v = max(0.0, _num(p.get("value")))
        out.append({"label": plain(str(p.get("label", ""))), "v": v, "raw": p.get("value"),
                    "note": plain(str(p["note"])) if p.get("note") else ""})
    return out


def _shares(parts: list[dict]) -> list[str]:
    total = sum(p["v"] for p in parts) or 1.0
    out = []
    for p in parts:
        s = 100 * p["v"] / total
        out.append("0%" if p["v"] <= 0 else ("<1%" if s < 1 else f"{s:.0f}%"))
    return out


def _details(spec: dict, parts: list[dict]) -> list[str]:
    """The line under each part's name: its value as written (with the spec's `unit`) and its note. Values are shown
    for every part or for none: when a `unit` is given, or when any value is written with more than digits."""
    unit = str(spec.get("unit") or "").strip()
    show = bool(unit) or any(isinstance(p["raw"], str) and not p["raw"].replace(",", "").replace(".", "").strip().isdigit()
                             for p in parts)
    out = []
    for p in parts:
        val = (str(p["raw"]) if isinstance(p["raw"], str) and not unit else _fmt(p["v"], unit)) if show else ""
        out.append(SEP.join(x for x in (val, p["note"]) if x))
    return out


def _squarify(areas: list[float], x: float, y: float, w: float, h: float) -> list[tuple]:
    """Bruls' squarified treemap: a rectangle (x, y, w, h) for each area (largest first), in the same order. Each row
    is laid along the shorter side of what is left, so the blocks stay as square as the areas allow."""
    def worst(row, side):
        s = sum(row)
        if s <= 0 or min(row) <= 0:
            return float("inf")
        return max(side * side * max(row) / (s * s), (s * s) / (side * side * min(row)))
    rects, i = [], 0
    rx, ry, rw, rh = x, y, w, h
    while i < len(areas):
        side = min(rw, rh)
        row, j = [areas[i]], i + 1
        while j < len(areas) and worst(row + [areas[j]], side) <= worst(row, side):
            row.append(areas[j])
            j += 1
        s = sum(row)
        if rw >= rh:
            cw = s / rh if rh > 0 else 0
            yy = ry
            for a in row:
                hh = a / cw if cw > 0 else 0
                rects.append((rx, yy, cw, hh))
                yy += hh
            rx, rw = rx + cw, rw - cw
        else:
            ch = s / rw if rw > 0 else 0
            xx = rx
            for a in row:
                ww = a / ch if ch > 0 else 0
                rects.append((xx, ry, ww, ch))
                xx += ww
            ry, rh = ry + ch, rh - ch
        i = j
    return rects


def _tiles(values: list[float], tail: int, x: float, y: float, w: float, h: float) -> list[tuple]:
    """The blocks for values sorted largest first: the last `tail` of them stacked in one column at the right edge
    (each touching the gutter where its name stands), the rest squarified in the room left of that column."""
    total = sum(values)
    if total <= 0:
        return [(x, y, 0, 0)] * len(values)
    big, small = values[:len(values) - tail], values[len(values) - tail:]
    X, Y, W, H = x - GAP / 2, y - GAP / 2, w + GAP, h + GAP          # outer blocks end on the box, inner gaps stay GAP
    scale = W * H / total
    col = sum(small) * scale / H if small else 0.0
    rects = _squarify([v * scale for v in big], X, Y, W - col, H) if big else []
    yy = Y
    for v in small:
        hh = v * scale / col if col > 0 else 0
        rects.append((X + W - col, yy, col, hh))
        yy += hh
    return [(rx + GAP / 2, ry + GAP / 2, max(0.0, rw - GAP), max(0.0, rh - GAP)) for rx, ry, rw, rh in rects]


SEP = "  ·  "                       # between a part's value and its note on one line


def _dfit(d: str, pt: float, w: float) -> str:
    """A value-and-note line as it sets in a box `w` wide: on one line when it fits, else the value over the note (a
    dot left at the end of a line reads as a stray mark)."""
    if d and SEP in d and _lines(d, "body", pt, w) > 1:
        return d.replace(SEP, "\n")
    return d


def _block_words(bw: float, bh: float, share: str, label: str, detail: str, sp: float, lp: float, dp: float, pad: float):
    """How a block's words stand in it: stacked (share over name over detail), or in a line (share at the left, name
    and detail beside it) when the block is wide and low. None when they do not fit."""
    iw, ih = bw - 2 * pad, bh - 2 * pad
    if iw < 0.6 or ih < 0.3:
        return None
    sw = _w1(share, "headline", sp)
    sh = textfit.first_line_pt(sp, 0.9) / 72
    d1 = _dfit(detail, dp, iw)
    if sw <= iw and _lines(label, "body_semibold", lp, iw) <= 3 and (not d1 or _lines(d1, "body", dp, iw) <= 3):
        lh = _h(label, "body_semibold", lp, iw, 1.05)
        dh = _h(d1, "body", dp, iw, 1.15) if d1 else 0.0
        need = sh + 0.1 + lh + ((0.06 + dh) if d1 else 0.0)
        if need <= ih:
            return {"how": "stack", "sh": sh, "lh": lh, "dh": dh, "need": need, "detail": d1}
    tx = sw + 0.24
    tw = iw - tx
    d2 = _dfit(detail, dp, tw)
    if tw >= 1.3 and _lines(label, "body_semibold", lp, tw) <= 2 and (not d2 or _lines(d2, "body", dp, tw) <= 2):
        lh = _h(label, "body_semibold", lp, tw, 1.05)
        dh = _h(d2, "body", dp, tw, 1.15) if d2 else 0.0
        need = max(sh, lh + ((0.04 + dh) if d2 else 0.0))
        if need <= ih:
            return {"how": "line", "sh": sh, "lh": lh, "dh": dh, "need": need, "tx": tx, "tw": tw, "detail": d2}
    return None


def _gutter_entries(items: list[dict], lp: float, dp: float, x: float, w: float, y0: float, y1: float):
    """Stack the outside names in the gutter (share, then name over detail beside it), each as near its block's
    middle as the others allow."""
    sw = max(_w1(it["share"], "headline", lp + 2) for it in items) + 0.16
    tw = w - 0.32 - sw
    if tw < 1.2:
        return None
    for it in items:
        it["detail"] = _dfit(it["detail"], dp, tw)
        if _lines(it["label"], "body_semibold", lp, tw) > 3 or (it["detail"] and _lines(it["detail"], "body", dp, tw) > 3):
            return None
        it["lh"] = _h(it["label"], "body_semibold", lp, tw, 1.05)
        it["dh"] = _h(it["detail"], "body", dp, tw, 1.15) if it["detail"] else 0.0
        it["h"] = max(textfit.first_line_pt(lp + 2, 0.9) / 72, it["lh"] + ((0.04 + it["dh"]) if it["detail"] else 0.0))
        it["sw"], it["tw"] = sw, tw
    gap = 0.18
    if sum(it["h"] for it in items) + gap * (len(items) - 1) > y1 - y0:
        gap = 0.08
        if sum(it["h"] for it in items) + gap * (len(items) - 1) > y1 - y0:
            return None
    ys = []
    for it in items:                                   # downward: as near the block as the one above allows
        want = it["want"] - it["h"] / 2
        ys.append(max(want, (ys[-1] + items[len(ys) - 1]["h"] + gap) if ys else y0))
    over = ys[-1] + items[-1]["h"] - y1                # then back up from the floor
    if over > 0:
        ys[-1] -= over
        for k in range(len(ys) - 2, -1, -1):
            ys[k] = min(ys[k], ys[k + 1] - gap - items[k]["h"])
    for it, yy in zip(items, ys):
        it["y"] = yy
    return items


TREE_TIERS = ((54, 30, 17, 14), (48, 28, 16, 14), (44, 26, 15, 13), (40, 24, 15, 13), (36, 22, 14, 12), (32, 20, 13, 12), (28, 18, 12, 11))


def _blocks_plan(spec: dict):
    parts = _parts(spec)
    n = len(parts)
    if not 2 <= n <= 10:
        return None
    order = sorted(range(n), key=lambda i: (-parts[i]["v"], i))
    shares, details = _shares(parts), _details(spec, parts)
    drawn = [i for i in order if parts[i]["v"] > 0]          # a part of nothing has no block: it is named in the gutter
    empty = [i for i in order if parts[i]["v"] <= 0]
    vals = [parts[i]["v"] for i in drawn]
    pad = 0.2
    for tail, gw in [(t, g) for g in (GUTTER, 3.4) for t in range(0, len(drawn))]:
        gutter = bool(tail or empty)
        if not gutter and gw != GUTTER:
            continue
        mw = CW - (gw + 0.45 if gutter else 0.0)
        rects = _tiles(vals, tail, L, TOP, mw, FLOOR - TOP)
        for big, sp, lp, dp in TREE_TIERS:
            fit, ok = {}, True
            for k, i in enumerate(drawn[:len(drawn) - tail]):
                bx, by, bw, bh = rects[k]
                got = _block_words(bw, bh, shares[i], parts[i]["label"], details[i], big if k == 0 else sp, lp, dp, pad)
                if got is None:
                    ok = False
                    break
                fit[i] = got
            if not ok:
                continue
            outs = []
            for k in range(len(drawn) - tail, len(drawn)):
                i = drawn[k]
                bx, by, bw, bh = rects[k]
                outs.append({"i": i, "want": by + bh / 2, "label": parts[i]["label"], "detail": details[i], "rect": rects[k],
                             "share": shares[i]})
            for i in empty:
                outs.append({"i": i, "want": FLOOR, "label": parts[i]["label"], "detail": details[i], "rect": None,
                             "share": shares[i]})
            gx = L + mw + 0.45
            if outs and _gutter_entries(outs, lp, dp, gx, gw, TOP, FLOOR) is None:
                continue
            return {"parts": parts, "drawn": drawn, "rects": {drawn[k]: rects[k] for k in range(len(drawn))}, "fit": fit,
                    "outs": outs, "shares": shares, "details": details, "pt": (big, sp, lp, dp), "pad": pad, "gx": gx}
    return None


def _block_text(c, plan: dict, i: int, panel, lit: bool, names: str):
    """The words on one block: its share large, its name, its detail; stacked or in a line, as planned."""
    big, sp, lp, dp = plan["pt"]
    pad, got = plan["pad"], plan["fit"][i]
    bx, by, bw, bh = plan["rects"][i]
    p = plan["parts"][i]
    ink, sec = (WHITE, WHITE) if lit else (c.s["text"], c.s["text_secondary"])
    on = {"container": panel.id}
    size = big if lit else sp
    iw = bw - 2 * pad
    out = []
    if got["how"] == "stack":
        y = by + bh - pad - got["need"]                     # every block sets its words at its foot, the way a tile does
        out.append(c.text(bx + pad, y, iw, got["sh"] + 0.04, plan["shares"][i], name=f"{names} Share", size=size,
                          min_size=size, font_role="headline", color=ink if lit else None, number=not lit, max_lines=1,
                          line_spacing=0.9, autofit=False, balance=False, **on))
        y += got["sh"] + 0.1
        out.append(c.text(bx + pad, y, iw, got["lh"] + 0.04, p["label"], name=f"{names} Label", size=lp, min_size=lp,
                          font_role="body_semibold", color=ink, line_spacing=1.05, max_lines=2, balance=False, **on))
        y += got["lh"] + 0.06
        if got["detail"]:
            out.append(c.text(bx + pad, y, iw, got["dh"] + 0.04, got["detail"], name=f"{names} Detail", size=dp,
                              min_size=dp, color=sec, max_lines=3, balance=False, **on))
    else:
        cy = by + bh / 2
        out.append(c.text(bx + pad, cy - got["sh"] / 2 - 0.02, got["tx"], got["sh"] + 0.04, plan["shares"][i],
                          name=f"{names} Share", size=size, min_size=size, font_role="headline", color=ink if lit else None,
                          number=not lit, max_lines=1, line_spacing=0.9, autofit=False, balance=False, **on))
        th = got["lh"] + ((0.04 + got["dh"]) if got["detail"] else 0.0)
        y = cy - th / 2
        out.append(c.text(bx + pad + got["tx"], y, got["tw"], got["lh"] + 0.04, p["label"], name=f"{names} Label", size=lp,
                          min_size=lp, font_role="body_semibold", color=ink, line_spacing=1.05, max_lines=2, balance=False, **on))
        if got["detail"]:
            out.append(c.text(bx + pad + got["tx"], y + got["lh"] + 0.04, got["tw"], got["dh"] + 0.04, got["detail"],
                              name=f"{names} Detail", size=dp, min_size=dp, color=sec, max_lines=2, balance=False, **on))
    return out


@kind("treemap", group="data",
      purpose="How one whole divides into its parts, each drawn with an area in proportion to its share.",
      use_when="A budget, a traffic mix, where the time or the risk goes: 3-8 parts, each a `label` and a `value` "
               "(a number, or written with its unit such as \"$1.2M\"), with an optional short `note`. `unit` sets the "
               "unit for plain numbers. The largest part is lit. `variant: strip` cuts one bar across the slide instead.",
      required=["headline", "parts"], optional=["unit", "kicker", "source"],
      limits={"parts": [3, 8], "label_words": 4, "note_words": 5},
      motion="The blocks land largest first, the lit one on its own beat; the names on the small blocks then draw in "
             "along their leaders. A soft light breathes in the lit block's top corner.",
      original="blocks", signature={"parts"}, aliases=("share_map", "breakdown"))
def treemap(spec: dict, ctx: Ctx):
    """A squarified treemap of panels, each block's area its share with the share set large on it, the largest the
    one lit panel, and a block too small for its words named beside the map on a short leader. Suits a whole that
    splits into a few big parts and a tail."""
    keep = clamp_items(list(spec.get("parts") or []), 3, 8, ctx, "treemap.parts")
    spec = {**spec, "parts": keep}
    plan = _blocks_plan(spec)
    if plan is None and len(keep) >= 2:             # long words: cut the notes, then the values, before giving up
        spec = {**spec, "parts": [{**p, "note": None} for p in keep if isinstance(p, dict)]}
        plan = _blocks_plan(spec)
        if plan is None:
            spec = {**spec, "unit": None, "parts": [{**p, "value": _num(p.get("value"))} for p in spec["parts"]]}
            plan = _blocks_plan(spec)
        if plan is not None:
            ctx.warnings.append(f"slide {ctx.slide_no}: treemap words do not fit the blocks; shown with shares only")
    rec = ctx.deck.add("treemap", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if plan is None:
        source_line(rec, spec.get("source"))
        return rec
    big, sp, lp, dp = plan["pt"]
    lead = plan["drawn"][0]
    # the lit block glows softly in its top corner, clear of its words at the foot; the other blocks catch a faint
    # green light at their top-left (2.0 review: a sweeping blade at rest read as a seam, the others as flat charcoal)
    blocks, glow = [], None
    for k, i in enumerate(plan["drawn"]):
        bx, by, bw, bh = plan["rects"][i]
        lit = i == lead
        nm = f"Part {i + 1}"
        if lit:
            panel = feature_panel(c, bx, by, bw, bh, name=nm)
            d = min(bw, bh) * 0.8
            gc = c.s["accent"] if c.dark else WHITE
            glow = c.shape("ellipse", bx + bw - d - 0.06, by + 0.06, d, d, name="Lead Part Glow", role="decor",
                           overlap_ok=True, line_raw=NOLINE,
                           # spent by 68%: a circle gradient reaches 100 only at the box's corners, so a stop
                           # left above zero there draws the disc's rim
                           fill_raw=fx.radial([(gc, 0, 26 if c.dark else 20), (gc, 32, 10 if c.dark else 8),
                                               (gc, 68, 0), (gc, 100, 0)]))
            glow.container = panel.id
            glow.meta["decor"] = "light"
            extra = [glow]
        else:
            panel = c.panel(bx, by, bw, bh, name=nm)
            sheen = c.shape("roundRect", bx, by, bw, bh, name=f"{nm} Sheen", role="decor", overlap_ok=True,
                            adj={"adj": int(min(50000, c.radius() / max(0.01, min(bw, bh)) * 100000))}, line_raw=NOLINE,
                            fill_raw=fx.linear([(c.s["brand"], 0, 22 if c.dark else 9), (c.s["brand"], 100, 0)], 45))
            sheen.container = panel.id
            extra = [sheen]
        words = _block_text(c, plan, i, panel, lit, nm) if i in plan["fit"] else []
        blocks.append((i, panel, extra + words, lit))
    # ---- the names of the small blocks, in the gutter on leaders
    gx = plan["gx"]
    lead_els = []
    for it in plan["outs"]:
        i = it["i"]
        nm = f"Part {i + 1}"
        y = it["y"]
        first = textfit.first_line_pt(lp + 2, 0.9) / 72
        share = c.text(gx + 0.32, y, it["sw"] - 0.06, first + 0.04, plan["shares"][i], name=f"{nm} Share", size=lp + 2,
                       min_size=lp + 2, font_role="headline", number=True, max_lines=1, line_spacing=0.9, autofit=False,
                       balance=False)
        tx = gx + 0.32 + it["sw"]
        ly = y + max(0.0, first - textfit.first_line_pt(lp, 1.05) / 72) * 0.7
        lab = c.text(tx, ly, it["tw"], it["lh"] + 0.04, it["label"], name=f"{nm} Label", size=lp, min_size=lp,
                     font_role="body_semibold", line_spacing=1.05, max_lines=3, balance=False)
        det = None
        if it["detail"]:
            det = c.text(tx, ly + it["lh"] + 0.04, it["tw"], it["dh"] + 0.04, it["detail"], name=f"{nm} Detail", size=dp,
                         min_size=dp, color=c.s["text_secondary"], max_lines=3, balance=False)
        ty = y + first / 2 + 0.02
        if it["rect"] is not None:
            bx, by, bw, bh = it["rect"]
            sy = by + bh / 2
            path = living.s_curve((bx + bw - 0.08, sy), (gx + 0.18, ty)) if abs(ty - sy) > 0.03 else \
                living.Path.line((bx + bw - 0.08, sy), (gx + 0.18, ty))
            ln = living.link(c, path, name=f"{nm} Leader", color=c.s["text_muted"], width=1.0, lit=False)
            dot = c.shape("ellipse", bx + bw - 0.08 - 0.05, sy - 0.05, 0.1, 0.1, name=f"{nm} Leader Point", role="decor",
                          fill=_lit(c), overlap_ok=True)
            end = c.shape("ellipse", gx + 0.18 - 0.04, ty - 0.04, 0.08, 0.08, name=f"{nm} Leader End", role="decor",
                          fill=c.s["text_muted"], overlap_ok=True)
        else:                                         # a part of nothing: an open Ring says there is no block for it
            ln, dot = None, None
            end = c.ring(gx + 0.18, ty, 0.16, name=f"{nm} Empty Mark", color=c.s["text_muted"], thickness=0.18, role="decor")[0]
        lead_els.append((ln, dot, end, [share, lab, det]))
    # ---- motion: largest first, the lit block on its own beat, then the gutter
    for k, (i, panel, words, lit) in enumerate(blocks):
        if lit:
            m.add(panel, "zoom_fade", m.step, dur=650, scale_from=0.92, level="subtle")
            dl = 0
        else:
            dl = (k - 1) * 90
            m.add(panel, "zoom_fade", "after" if k == 1 else "with", delay=dl, dur=500, scale_from=0.9, level="subtle")
        for j, e in enumerate(words):
            if e is glow:
                living.animate_halo(m, glow, delay=dl + 400)
                continue
            m.add(e, "fade", "with", delay=dl + 200 + j * 60, dur=380, level="subtle" if j < 2 else "standard")
    for j, (ln, dot, end, texts) in enumerate(lead_els):
        trig = "after" if j == 0 else "with"
        m.add(dot, "zoom_fade", trig, delay=j * 120, dur=300, scale_from=0.4)
        m.add(ln, "wipe", "with" if dot is not None else trig, delay=j * 120 + 100, dur=450, direction="left")
        m.add(end, "fade", "with", delay=j * 120 + 400, dur=250)
        for t_ in texts:
            m.add(t_, "fade", "with", delay=j * 120 + 450, dur=350, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ treemap: strip
def _tones(c, n: int, lit: int) -> list[tuple[str, str]]:
    """(fill, colour) for n marks on one green: the lit one in the surface's light, the others the same green
    thinned step by step, so the lit one always reads first and none sinks into the surface."""
    out = []
    quiet = [k for k in range(n) if k != lit]
    for k in range(n):
        if k == lit:
            col = _lit(c)
            out.append((fx.shade_fill(col), col))
            continue
        f = quiet.index(k) / max(1, len(quiet) - 1)
        b = c.s["brand"] if c.s["brand"] != c.s["accent"] else "128461"
        if c.dark:                              # the surface's light, thinned: a deep green would sink into a green surface
            b = c.s["accent"]
            a = 46 - 26 * f
            t0, t1 = fx.tint(b, alpha=a), fx.tint(b, 85, alpha=a * 0.85)
        else:                                   # on a light surface: the same green, thinner, so it greys toward sage
            a = 56 - 30 * f
            t0, t1 = fx.tint(b, alpha=a), fx.tint(b, 90, alpha=a * 0.92)
        out.append((f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{t0}</a:gs><a:gs pos="100000">{t1}</a:gs>'
                    f'</a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>', b))
    return out


def _seg_pen(x: float, y: float, w: float, h: float, rl: float, rr: float) -> Pen:
    """A bar segment: a rectangle whose left and right ends may be rounded (the bar's own ends)."""
    p = Pen()
    rl, rr = min(rl, w / 2, h / 2), min(rr, w / 2, h / 2)
    p.move((x + rl, y)).line((x + w - rr, y))
    if rr:
        p.arc(x + w - rr, y + rr, rr, -90, 0)
    p.line((x + w, y + h - rr))
    if rr:
        p.arc(x + w - rr, y + h - rr, rr, 0, 90)
    p.line((x + rl, y + h))
    if rl:
        p.arc(x + rl, y + h - rl, rl, 90, 180)
    p.line((x, y + rl))
    if rl:
        p.arc(x + rl, y + rl, rl, 180, 270)
    return p.close()


POLE = 0.14                          # from a leader to the words it carries


def _flags(cxs: list[float], ws: list[float], sides: list[int]):
    """Place each name beside its leader (to the right, or to the left near the right margin) so that no two on one
    side touch; None when they cannot be placed."""
    spans = []
    for x, w in zip(cxs, ws):
        right = x + POLE + w <= R + 1e-6
        spans.append({"flip": not right, "span": (x + POLE, x + POLE + w) if right else (x - POLE - w, x - POLE)})
    for side in (0, 1):
        idx = [k for k in range(len(cxs)) if sides[k] == side]
        for a, b in zip(idx, idx[1:]):
            if spans[a]["span"][1] + 0.3 > spans[b]["span"][0]:
                # the earlier one turns to its left if that clears it from the one before
                x, w = cxs[a], ws[a]
                alt = (x - POLE - w, x - POLE)
                prev = [k for k in idx if k < a]
                if alt[0] >= L - 1e-6 and (not prev or spans[prev[-1]]["span"][1] + 0.3 <= alt[0]) and alt[1] + 0.3 <= spans[b]["span"][0]:
                    spans[a] = {"flip": True, "span": alt}
                else:
                    return None
    return spans


STRIP_TIERS = ((40, 18, 15, 3.0), (36, 17, 14, 2.8), (32, 16, 14, 2.6), (30, 15, 13, 2.4), (28, 15, 13, 2.2), (26, 14, 12, 2.0), (24, 14, 12, 1.8), (22, 13, 12, 1.6))


def _strip_plan(spec: dict):
    parts = _parts(spec)
    n = len(parts)
    if not 3 <= n <= 8 or any(p["v"] <= 0 for p in parts):
        return None
    total = sum(p["v"] for p in parts)
    shares, details = _shares(parts), _details(spec, parts)
    bh = {3: 1.3, 4: 1.15, 5: 1.0}.get(n, 0.9)
    ws_bar = [CW * p["v"] / total for p in parts]
    xs = [L + sum(ws_bar[:k]) for k in range(n)]
    cxs = [x + w / 2 for x, w in zip(xs, ws_bar)]
    lead = max(range(n), key=lambda i: (parts[i]["v"], -i))
    raw_details = details
    for sp, lp, dp, wmax in STRIP_TIERS:
        details = [_dfit(d, dp, wmax) for d in raw_details]
        if any(_lines(p["label"], "body_semibold", lp, wmax) > 2 for p in parts) or \
                any(d and _lines(d, "body", dp, wmax) > 3 for d in details):
            continue
        ws = [max(_w1(s, "headline", sp), _tw(p["label"], "body_semibold", lp, wmax), _tw(d, "body", dp, wmax) if d else 0) + 0.06
              for s, p, d in zip(shares, parts, details)]
        ws = [min(wmax, w) for w in ws]
        for sides in ([k % 2 for k in range(n)], None):
            if sides is None:                          # each name on the side whose last name ends further left
                sides, ends = [], [-9.0, -9.0]
                for k in range(n):
                    s = 0 if ends[0] <= ends[1] else 1
                    sides.append(s)
                    ends[s] = cxs[k] + POLE + ws[k]
            spans = _flags(cxs, ws, sides)
            if spans is None:
                continue
            hs = []
            for k in range(n):
                w = ws[k]
                h = textfit.first_line_pt(sp, 0.9) / 72 + 0.08 + _h(parts[k]["label"], "body_semibold", lp, w, 1.05)
                if details[k]:
                    h += 0.05 + _h(details[k], "body", dp, w, 1.15)
                hs.append(h)
            up = max([hs[k] for k in range(n) if sides[k] == 0] or [0])
            down = max([hs[k] for k in range(n) if sides[k] == 1] or [0])
            stem = 0.34
            total_h = up + stem + bh + stem + down
            if total_h <= FLOOR - TOP:
                return {"parts": parts, "shares": shares, "details": details, "bh": bh, "xs": xs, "ws_bar": ws_bar, "cxs": cxs,
                        "lead": lead, "pt": (sp, lp, dp), "ws": ws, "hs": hs, "sides": sides, "spans": spans, "up": up,
                        "down": down, "stem": stem, "h": total_h}
    return None


@form("treemap", "strip", original="blocks", fits=lambda s: _strip_plan(s) is not None)
def treemap_strip(spec: dict, ctx: Ctx):
    """One bar across the slide cut into its parts in proportion, the largest lit and each part named with its share
    on a short leader, above and below the bar in turn. Suits a whole of three to eight parts where none is a sliver."""
    plan = _strip_plan(spec)
    if plan is None:
        return hand_back("treemap", spec, ctx, "treemap 'strip' holds 3-8 parts, none of them zero, whose names fit beside "
                                               "their segments; drawn as blocks")
    rec = ctx.deck.add("treemap", "Title Only")
    rec.meta["variant"] = "strip"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    parts, n = plan["parts"], len(plan["parts"])
    sp, lp, dp = plan["pt"]
    top = TOP + (FLOOR - TOP - plan["h"]) / 2
    by = top + plan["up"] + plan["stem"]
    bh = plan["bh"]
    tones = _tones(c, n, plan["lead"])
    rad = c.radius(0.16)
    segs = []
    for k in range(n):
        x, w = plan["xs"][k], plan["ws_bar"][k]
        pen = _seg_pen(x, by, w, bh, rad if k == 0 else 0, rad if k == n - 1 else 0)
        fill, col = tones[k]
        el = glyph(c, pen, name=f"Part {k + 1} Segment", color=col, fill_raw=fill, cut=2.5, glow=(k == plan["lead"]))
        segs.append(el)
    beam = living.beam(c, None, L, by, CW, bh, name="Strip Light",
                       t0=max(0.0, min(1.0, (plan["cxs"][plan["lead"]] - L - 0.3) / max(0.1, CW - 0.6))))
    flags = []
    for k in range(n):
        up = plan["sides"][k] == 0
        x0, x1 = plan["spans"][k]["span"]
        flip = plan["spans"][k]["flip"]
        h = plan["hs"][k]
        ty = by - plan["stem"] - h if up else by + bh + plan["stem"]
        cx = plan["cxs"][k]
        y_bar = by - 0.02 if up else by + bh + 0.02
        y_far = ty if up else ty + h
        pole = living.link(c, living.Path.line((cx, y_bar), (cx, y_far)), name=f"Part {k + 1} Leader",
                           color=c.s["text_muted"], width=1.0, lit=False)
        knob = c.shape("ellipse", cx - 0.045, y_bar - 0.045, 0.09, 0.09, name=f"Part {k + 1} Leader Point", role="decor",
                       fill=c.s["text_muted"], overlap_ok=True)
        al = "r" if flip else "l"
        w = x1 - x0
        sh = textfit.first_line_pt(sp, 0.9) / 72
        hot = k == plan["lead"]
        share = c.text(x0, ty, w, sh + 0.04, plan["shares"][k], name=f"Part {k + 1} Share", size=sp, min_size=sp,
                       font_role="headline", color=c.accent_text if hot else None, number=not hot, max_lines=1,
                       line_spacing=0.9, align=al, autofit=False, balance=False)
        lh = _h(parts[k]["label"], "body_semibold", lp, w, 1.05)
        lab = c.text(x0, ty + sh + 0.08, w, lh + 0.04, parts[k]["label"], name=f"Part {k + 1} Label", size=lp, min_size=lp,
                     font_role="body_semibold", line_spacing=1.05, max_lines=2, align=al, balance=False)
        det = None
        if plan["details"][k]:
            det = c.text(x0, ty + sh + 0.08 + lh + 0.05, w, _h(plan["details"][k], "body", dp, w) + 0.04, plan["details"][k],
                         name=f"Part {k + 1} Detail", size=dp, min_size=dp, color=c.s["text_secondary"], max_lines=3,
                         align=al, balance=False)
        flags.append((pole, knob, [share, lab, det], up))
    # ---- motion: the bar wipes in left to right, segment by segment; each name follows its segment
    for k, el in enumerate(segs):
        m.add(el, "wipe", "after" if k == 0 else "with", direction="left", delay=k * 160, dur=420, level="subtle")
    for k, (pole, knob, texts, up) in enumerate(flags):
        dl = 300 + k * 160
        m.add(knob, "fade", "with", delay=dl, dur=250)
        m.add(pole, "wipe", "with", delay=dl + 60, dur=380, direction="bottom" if up else "top")
        for j, t_ in enumerate(texts):
            m.add(t_, "fade", "with", delay=dl + 260 + j * 60, dur=350, level="subtle")
    if beam is not None:
        living.animate_beam(m, beam, L, CW, delay=600, run=3600, rest=2400, trigger="after")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== trend
def _trend_data(spec: dict):
    raw = [v for v in (spec.get("trend") or []) if v is not None and not isinstance(v, (dict, list))]
    vals = [_num(v) for v in raw]
    n = len(vals)
    unit = str(spec.get("unit") or "").strip()
    if not unit and raw and isinstance(raw[-1], str):          # "38%" or "$40" written in the numbers themselves
        t = raw[-1].strip()
        unit = "%" if t.endswith("%") else (t[0] if t[:1] in ("$", "€", "£") else "")
    labels = [plain(str(x)) for x in (spec.get("labels") or []) if x is not None]
    if n and len(labels) == n:
        per = labels
    elif n >= 2 and len(labels) >= 2:
        per = [labels[0]] + [""] * (n - 2) + [labels[-1]]
    else:
        per = [""] * n
    marks = {}
    for mk in spec.get("marks") or []:
        if not isinstance(mk, dict) or not mk.get("note"):
            continue
        at = mk.get("at", mk.get("index"))
        if isinstance(at, str) and not at.strip().lstrip("-").isdigit():
            at = next((i for i, lb in enumerate(per) if lb and lb.lower() == at.strip().lower()), None)
        try:
            at = int(at)
        except (TypeError, ValueError):
            continue
        at = at + n if at < 0 else at
        if 0 <= at < n:
            marks[at] = plain(str(mk["note"]))
    marks = [{"at": k, "note": marks[k]} for k in sorted(marks)][:3]
    target = None
    if spec.get("target") not in (None, "") and not isinstance(spec.get("target"), (dict, list)):
        target = _num(spec["target"])
    return vals, per, unit, marks, target


def _delta(vals: list[float], per: list[str], unit: str) -> str:
    """How far the measure moved from its first point to its last, in words."""
    first, last = vals[0], vals[-1]
    since = f"since {per[0]}" if per and per[0] else "since the first reading"
    d = last - first
    if abs(d) < 1e-9:
        return f"No change {since}"
    word = "Up" if d > 0 else "Down"
    if unit == "%":
        pts = _fmt(abs(d))
        return f"{word} {pts} point{'' if pts == '1' else 's'} {since}"
    if abs(first) < 1e-9:
        return f"{word} {_fmt(abs(d), unit)} {since}"
    if first > 0 and last / first >= 3:
        return f"{word} {_fmt(round(last / first, 1))}x {since}"
    pct = abs(d) / abs(first) * 100
    return f"{word} {_fmt(round(pct))}% {since}" if pct >= 1 else f"{word} {pct:.1f}% {since}"


def _gap_txt(gap: float, unit: str) -> str:
    if unit == "%":
        g = _fmt(abs(gap))
        return f"{g} point{'' if g == '1' else 's'}"
    return _fmt(abs(gap), unit)


def _monotone(pts: list[tuple[float, float]]) -> "living.Path":
    """A smooth line through every point that never swings past them (Fritsch-Carlson): a dip stays a dip and a
    flat run stays flat, so the curve says nothing the numbers do not."""
    n = len(pts)
    if n == 2:
        return living.Path.line(pts[0], pts[1])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    dx = [xs[i + 1] - xs[i] for i in range(n - 1)]
    sl = [(ys[i + 1] - ys[i]) / dx[i] if dx[i] else 0.0 for i in range(n - 1)]
    m = [sl[0]] + [0.0] * (n - 2) + [sl[-1]]
    for i in range(1, n - 1):
        m[i] = 0.0 if sl[i - 1] * sl[i] <= 0 else (sl[i - 1] + sl[i]) / 2
    for i in range(n - 1):
        if sl[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / sl[i], m[i + 1] / sl[i]
        s = a * a + b * b
        if s > 9:
            t = 3 / math.sqrt(s)
            m[i], m[i + 1] = t * a * sl[i], t * b * sl[i]
    path = living.Path(pts[0], [])
    for i in range(n - 1):
        h = dx[i] / 3
        path.segs.append(((xs[i] + h, ys[i] + m[i] * h), (xs[i + 1] - h, ys[i + 1] - m[i + 1] * h), pts[i + 1]))
    return path


def _sample(path, per: int = 10) -> list[tuple[float, float]]:
    out, p0 = [path.start], path.start
    for c1, c2, p1 in path.segs:
        for k in range(1, per + 1):
            t = k / per
            u = 1 - t
            out.append((u ** 3 * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * p1[0],
                        u ** 3 * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * p1[1]))
        p0 = p1
    return out


def _hits_line(box, samples, pad: float = 0.08) -> bool:
    return any(box[0] - pad <= x <= box[2] + pad and box[1] - pad <= y <= box[3] + pad for x, y in samples)


def _yscale(vals: list[float], target, top: float, bot: float):
    lo, hi = min(vals), max(vals)
    if target is not None:
        lo, hi = min(lo, target), max(hi, target)
    if hi - lo < 1e-9:
        span = abs(hi) * 0.5 or 1.0
        lo, hi = lo - span, hi + span
    return lambda v: bot - (v - lo) / (hi - lo) * (bot - top)


XL_PT = 13                           # names of points under the line


def _xlabels(xs: list[float], per: list[str], keep: list[int], x0: float, x1: float):
    """Which point names to show under the line, and where: the first and last always, the marked ones, then every
    k-th point with the smallest k at which no two names touch."""
    n = len(xs)
    have = [i for i in range(n) if per[i]]
    if not have:
        return []

    def box(i):
        w = _w1(per[i], "body", XL_PT) + 0.04
        if i == 0:
            return (xs[i] - 0.02, xs[i] - 0.02 + w, "l")
        if i == n - 1:
            return (xs[i] + 0.02 - w, xs[i] + 0.02, "r")
        return (xs[i] - w / 2, xs[i] + w / 2, "ctr")

    def clear(idx):
        bs = sorted(box(i)[:2] for i in idx)
        return all(a[1] + 0.22 <= b[0] for a, b in zip(bs, bs[1:]))

    base = sorted({i for i in [0, n - 1] + keep if per[i]})
    if not clear(base):
        base = [i for i in (0, n - 1) if per[i]]
        if not clear(base):
            base = [n - 1] if per[n - 1] else []
    best = base
    for k in range(1, n):
        idx = sorted(set(base) | {i for i in range(0, n, k) if per[i]})
        if clear(idx):
            best = idx
            break
    return [(i, *box(i)) for i in best]


def _notes_band(xs, marks, vals, unit, x_lo, x_hi):
    """Lay the notes of the marked points in one band above the line: each centred over its point where it can
    be, pushed aside where two meet. None when they do not fit."""
    if not marks:
        return {"h": 0.0, "notes": []}
    k = len(marks)
    for nw, vpt, npt in ((2.6, 17, 15), (2.4, 16, 14), (2.2, 16, 14), (2.0, 15, 13), (1.8, 15, 13)):
        if k * nw + (k - 1) * 0.3 > x_hi - x_lo:
            continue
        notes, ok = [], True
        for mk in marks:
            if _lines(mk["note"], "body", npt, nw) > 3:
                ok = False
                break
            val = _fmt(vals[mk["at"]], unit)
            w = max(_w1(val, "body_semibold", vpt), _tw(mk["note"], "body", npt, nw)) + 0.06
            h = textfit.first_line_pt(vpt, 1.05) / 72 + 0.03 + _h(mk["note"], "body", npt, w, 1.15)
            notes.append({"at": mk["at"], "val": val, "note": mk["note"], "w": w, "h": h, "vpt": vpt, "npt": npt})
        if not ok:
            continue
        x = x_lo
        for nt in notes:                               # left to right: centred on the point, never before the last
            want = xs[nt["at"]] - nt["w"] / 2
            nt["x"] = max(x, min(x_hi - nt["w"], max(x_lo, want)))
            x = nt["x"] + nt["w"] + 0.3
        if notes[-1]["x"] + notes[-1]["w"] > x_hi + 1e-6:
            continue
        for j in range(len(notes) - 2, -1, -1):        # back from the right if the last one was pushed off
            notes[j]["x"] = min(notes[j]["x"], notes[j + 1]["x"] - 0.3 - notes[j]["w"])
        if notes[0]["x"] < x_lo - 1e-6:
            continue
        return {"h": max(nt["h"] for nt in notes), "notes": notes}
    return None


def _trend_plan(spec: dict, area: bool = False, with_marks: bool = True):
    vals, per, unit, marks, target = _trend_data(spec)
    n = len(vals)
    if n < 2:
        return None
    if not with_marks:
        marks = []
    last_txt, first_txt = _fmt(vals[-1], unit), _fmt(vals[0], unit)
    delta = _delta(vals, per, unit)
    xl_h = 0.36 if any(per) else 0.0
    plan = {"vals": vals, "per": per, "unit": unit, "marks": marks, "target": target, "last_txt": last_txt,
            "first_txt": first_txt, "delta": delta, "xl_h": xl_h}
    if not area:
        big = next(b for b in (88, 78, 68, 60, 52, 46, 40) if _w1(last_txt, "headline", b) <= 2.75 or b == 40)
        sub = [t for t in (per[-1], delta) if t]
        cw = max([_w1(last_txt, "headline", big)] + [min(2.9, _w1(t, "body", 16)) for t in sub])
        col_w = min(3.0, max(1.5, cw + 0.15))
        x1 = R - col_w - 0.5
        sw = _w1(first_txt, "body_semibold", 16) + 0.06
        x0 = L + sw + 0.22
        band = _notes_band([x0 + (x1 - x0) * i / max(1, n - 1) for i in range(n)], marks, vals, unit, L, x1)
        if band is None:
            return None
        top = TOP + (band["h"] + 0.42 if marks else 0.12)
        bot = FLOOR - xl_h - 0.16
        if bot - top < 1.6:
            return None
        lh = _h(per[-1], "body_semibold", 17, col_w, 1.1) if per[-1] else 0.0
        dh = _h(delta, "body", 15, col_w, 1.15)
        bh = textfit.first_line_pt(big, 0.9) / 72
        plan.update({"big": big, "col_w": col_w, "x0": x0, "x1": x1, "sw": sw, "band": band, "top": top, "bot": bot,
                     "lh": lh, "dh": dh, "bh": bh, "call_h": bh + 0.1 + (lh + 0.04 if lh else 0.0) + dh})
    else:
        if target is None or marks:
            return None
        gap = vals[-1] - target
        tgt = _fmt(target, unit)
        line1 = f"On the {tgt} target" if abs(gap) < 1e-9 else \
            f"{_gap_txt(gap, unit)} {'below' if gap < 0 else 'above'} the {tgt} target"
        big = next(b for b in (72, 64, 56, 48) if _w1(last_txt, "headline", b) <= 3.6 or b == 48)
        bw = _w1(last_txt, "headline", big)
        tw = CW - bw - 0.45
        if _lines(line1, "body_semibold", 22, tw) > 2 or _lines(delta, "body", 16, tw) > 2:
            return None
        bh = textfit.first_line_pt(big, 0.9) / 72
        top = TOP + bh + 0.42
        bot = FLOOR - xl_h - 0.12
        if bot - top < 1.5:
            return None
        plan.update({"big": big, "bw": bw, "bh": bh, "tw": tw, "line1": line1, "gap": gap, "tgt": tgt,
                     "x0": L + 0.02, "x1": R - 0.32, "top": top, "bot": bot, "band": {"h": 0.0, "notes": []}})
    x0, x1 = plan["x0"], plan["x1"]
    ys = _yscale(vals, target, plan["top"], plan["bot"] - 0.24)     # the lowest point and its light clear the axis names
    plan["pts"] = [(x0 + (x1 - x0) * i / max(1, n - 1), ys(v)) for i, v in enumerate(vals)]
    plan["yt"] = ys(target) if target is not None else None
    plan["xl"] = _xlabels([p[0] for p in plan["pts"]], per, [mk["at"] for mk in marks], x0, x1)
    return plan


def _trend_target(c, plan: dict, samples, avoid, side_pref=("l", "r")):
    """The target as a dashed rule across the chart, named at whichever end leaves the line clear."""
    x0, x1, yt = plan["x0"], plan["x1"], plan["yt"]
    path = living.Path.line((x0, yt), (x1, yt))
    gx, gy, gw, gh, xml = path.custgeom()
    rule = c.custom_shape(gx, gy, gw, gh, xml, name="Target Rule", role="decor", fill_raw="<a:noFill/>",
                          line_raw=_thin(c, c.s["text_secondary"], 85, 1.4, "dash"))
    txt = f"Target {_fmt(plan['target'], plan['unit'])}"
    w, h = _w1(txt, "body_semibold", 14) + 0.06, textfit.first_line_pt(14, 1.05) / 72 + 0.04
    spots = []
    for up in (True, False):
        for side in side_pref:
            bx = x0 if side == "l" else x1 - w
            by = yt - h - 0.06 if up else yt + 0.06
            spots.append((bx, by, side))
    for bx, by, side in spots:
        box = (bx, by, bx + w, by + h)
        if box[1] < TOP - 0.05 or box[3] > FLOOR:
            continue
        if not _hits_line(box, samples) and not any(_overlap(box, a, 0.06) for a in avoid):
            lab = c.text(bx, by, w, h, txt, name="Target Label", size=14, min_size=14, font_role="body_semibold",
                         color=c.s["text_secondary"], max_lines=1, align="l" if side == "l" else "r", autofit=False,
                         balance=False)
            return rule, lab
    return rule, None


def _trend_axis(c, plan: dict, y: float | None = None):
    """The baseline under the chart (at `y`, or just under it), a tick on it for each named point and the names under
    it."""
    x0, x1 = plan["x0"], plan["x1"]
    y = plan["bot"] + 0.1 if y is None else y
    base = _hairline(c, x0 - 0.1, y, x1 - x0 + 0.2, name="Baseline", alpha=55)
    ticks, names = [], []
    col = c.s["text_secondary"]                 # the look's glow may pool under the axis: muted grey can sink into it
    for i, a, b, al in plan["xl"]:
        px = plan["pts"][i][0]
        ticks.append(c.shape("ellipse", px - 0.035, y - 0.035, 0.07, 0.07, name=f"Point {i + 1} Tick", role="decor",
                             fill=c.s["text_muted"], overlap_ok=True))
        names.append(c.text(a, y + 0.1, b - a + 0.02, 0.26, plan["per"][i], name=f"Point {i + 1} Name", size=XL_PT,
                            min_size=XL_PT, color=col, align=al, max_lines=1, autofit=False, balance=False))
    return base, ticks, names


@kind("trend", group="data",
      purpose="One measure over time as a single large line, with the latest value called out large.",
      use_when="A KPI, an adoption curve, incidents by month: 4-24 numbers in `trend`, in order. `labels` names the "
               "points (the first and last, or one per point); `unit` (\"%\", \"ms\", \"$\") is set with the numbers; "
               "up to three `marks`, each `at` (a point's position counted from 0, or its label) and a short `note`, "
               "annotate moments on the line; `target` draws the goal as a dashed rule. `variant: area` fills under "
               "the line and names the gap to the target.",
      required=["headline", "trend"], optional=["labels", "unit", "marks", "target", "kicker", "source"],
      limits={"trend": [4, 24], "marks": [0, 3], "note_words": 10, "label_words": 3},
      motion="The line draws in from the left on one beat and the latest value lands; then each marked moment in "
             "order. A light keeps running along the line.",
      original="line", signature={"trend"}, aliases=("trend_line", "time_series"))
def trend(spec: dict, ctx: Ctx):
    """One large line through every point with light running along it, the latest value set large beside its end
    and marked moments noted above it on dotted leaders. Suits a single measure whose direction is the message."""
    spec = {**spec, "trend": clamp_items(list(spec.get("trend") or []), 4, 24, ctx, "trend.trend")}
    plan = _trend_plan(spec)
    if plan is None and spec.get("marks"):
        plan = _trend_plan(spec, with_marks=False)
        if plan is not None:
            ctx.warnings.append(f"slide {ctx.slide_no}: trend marks do not fit above the line; shown without them")
    rec = ctx.deck.add("trend", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if plan is None:
        source_line(rec, spec.get("source"))
        return rec
    lit = _lit(c)
    pts, n = plan["pts"], len(plan["pts"])
    path = _monotone(pts)
    samples = _sample(path)
    base, ticks, names = _trend_axis(c, plan)
    # ---- the marked moments: a ring on the point, a dotted leader up to its note
    mk_els, avoid = [], []
    band_y = TOP
    for nt in plan["band"]["notes"]:
        px, py = pts[nt["at"]]
        val = c.text(nt["x"], band_y + plan["band"]["h"] - nt["h"], nt["w"], textfit.first_line_pt(nt["vpt"], 1.05) / 72 + 0.04,
                     nt["val"], name=f"Mark {nt['at'] + 1} Value", size=nt["vpt"], min_size=nt["vpt"],
                     font_role="body_semibold", max_lines=1, autofit=False, balance=False)
        note = c.text(nt["x"], val.y + textfit.first_line_pt(nt["vpt"], 1.05) / 72 + 0.03, nt["w"],
                      _h(nt["note"], "body", nt["npt"], nt["w"]) + 0.04, nt["note"], name=f"Mark {nt['at'] + 1} Note",
                      size=nt["npt"], min_size=nt["npt"], color=c.s["text_secondary"], max_lines=3, balance=False)
        lx = max(nt["x"] + 0.08, min(nt["x"] + nt["w"] - 0.08, px))
        ly0 = band_y + plan["band"]["h"] + 0.1
        leader = c.custom_shape(*_seg_xml(lx, ly0, px, py - 0.13), name=f"Mark {nt['at'] + 1} Leader", role="decor",
                                fill_raw="<a:noFill/>", line_raw=_thin(c, c.s["text_muted"], 90, 1.1, "sysDot"))
        ring = c.shape("ellipse", px - 0.09, py - 0.09, 0.18, 0.18, name=f"Mark {nt['at'] + 1} Point", role="decor",
                       fill_raw=fx.shade_fill(cut_color(c)), line_raw=f'<a:ln w="{int(2.0 * 12700)}"><a:solidFill>'
                       f'<a:srgbClr val="{lit}"/></a:solidFill></a:ln>', overlap_ok=True)
        mk_els.append((ring, leader, [val, note]))
        avoid.append((px - 0.15, py - 0.15, px + 0.15, py + 0.15))
    # ---- target
    rule, tlab = (None, None)
    if plan["target"] is not None:
        rule, tlab = _trend_target(c, plan, samples, [(a, plan["bot"], b, plan["bot"] + 0.5) for _, a, b, _ in plan["xl"]])
    # ---- the line, its first and last points, and the latest value set large
    line = living.link(c, path, name="Trend Line", color=lit, width=3.0, lit=True)
    x0p, y0p = pts[0]
    first = c.shape("ellipse", x0p - 0.06, y0p - 0.06, 0.12, 0.12, name="First Point", role="decor",
                    fill=c.s["text_secondary"], overlap_ok=True)
    fh = textfit.first_line_pt(16, 1.05) / 72 + 0.04
    flab = c.text(L, y0p - fh / 2, plan["sw"], fh, plan["first_txt"], name="First Value", size=16, min_size=16,
                  font_role="body_semibold", color=c.s["text_secondary"], align="r", max_lines=1, autofit=False,
                  balance=False)
    xl, yl = pts[-1]
    fill, eff = living.dot_fill(c, lit)
    last = c.shape("ellipse", xl - 0.1, yl - 0.1, 0.2, 0.2, name="Latest Point", role="decor", fill_raw=fill,
                   effects_raw=eff, line_raw=NOLINE, overlap_ok=True)
    cx = plan["x1"] + 0.5
    cy = max(TOP, min(FLOOR - plan["call_h"], yl - plan["bh"] / 2 - 0.04))
    num = c.text(cx, cy, plan["col_w"], plan["bh"] + 0.08, plan["last_txt"], name="Latest Value", size=plan["big"],
                 min_size=plan["big"], font_role="headline", color=c.accent_text, line_spacing=0.9, max_lines=1,
                 autofit=False, balance=False)
    y = cy + plan["bh"] + 0.1
    llab = None
    if plan["per"][-1]:
        llab = c.text(cx, y, plan["col_w"], plan["lh"] + 0.04, plan["per"][-1], name="Latest Label", size=17, min_size=17,
                      font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False)
        y += plan["lh"] + 0.04
    dl = c.text(cx, y, plan["col_w"], plan["dh"] + 0.04, plan["delta"], name="Change", size=15, min_size=15,
                color=c.s["text_secondary"], max_lines=3, balance=False)
    # ---- motion: the axis, then the line on its own beat, the latest value, then each marked moment in order
    m.add(base, "wipe", "after", direction="left", dur=500)
    m.stagger(ticks + names, "fade", first="with", gap=40, dur=300)
    m.add(rule, "wipe", "with", direction="left", delay=200, dur=600)
    m.add(tlab, "fade", "with", delay=500, dur=350)
    m.add(first, "zoom_fade", "after", dur=300, scale_from=0.3)
    m.add(flab, "fade", "with", dur=350)
    m.add(line, "wipe", m.step, direction="left", dur=1400, level="subtle")
    m.add(last, "zoom_fade", "after", dur=350, scale_from=0.3, level="subtle")
    halo = living.halo(c, m, last, color=lit, pad=0.08, delay=300)
    m.add(num, "zoom_fade", "with", delay=100, dur=500, scale_from=0.85, level="subtle")
    m.add(llab, "fade", "with", delay=300, dur=400)
    m.add(dl, "fade", "with", delay=420, dur=400)
    for j, (ring, leader, texts) in enumerate(mk_els):
        trig = "after" if j == 0 else "with"
        m.add(ring, "zoom_fade", trig, delay=j * 350, dur=300, scale_from=0.3)
        m.add(leader, "wipe", "with", delay=j * 350 + 150, dur=350, direction="bottom")
        for k, t_ in enumerate(texts):
            m.add(t_, "fade", "with", delay=j * 350 + 350 + k * 80, dur=350, level="subtle")
    if path.length() > 2.0:
        boxes = avoid + [(x0p - 0.2, y0p - 0.2, x0p + 0.2, y0p + 0.2), (xl - 0.3, yl - 0.3, xl + 0.3, yl + 0.3)]
        living.packets(c, m, path, name="Trend Light", color=lit, size=0.11, tail=2, speed=1.8, avoid=boxes,
                       trigger="after")
    del halo
    source_line(rec, spec.get("source"))
    return rec


def _seg_xml(x0: float, y0: float, x1: float, y1: float):
    """(x, y, w, h, path xml) of a straight stroke from (x0, y0) to (x1, y1), for c.custom_shape."""
    path = living.Path.line((x0, y0), (x1, y1))
    return path.custgeom()


# ------------------------------------------------------------------ trend: area
@form("trend", "area", original="line", fits=lambda s: _trend_plan(s, area=True) is not None)
def trend_area(spec: dict, ctx: Ctx):
    """The area under the line filled with light, the target a dashed rule across it and the gap to it shaded and
    named, with the latest value large above. Suits a measure with a goal and no moments to annotate."""
    plan = _trend_plan(spec, area=True)
    if plan is None:
        return hand_back("trend", spec, ctx, "trend 'area' needs a `target` and no `marks`; drawn as a line")
    rec = ctx.deck.add("trend", "Title Only")
    rec.meta["variant"] = "area"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    pts, n = plan["pts"], len(plan["pts"])
    path = _monotone(pts)
    samples = _sample(path)
    x0, x1, top, bot, yt = plan["x0"], plan["x1"], plan["top"], plan["bot"], plan["yt"]
    # ---- the latest value large, and the gap to the target in words beside it
    num = c.text(L, TOP, plan["bw"] + 0.1, plan["bh"] + 0.08, plan["last_txt"], name="Latest Value", size=plan["big"],
                 min_size=plan["big"], font_role="headline", color=c.accent_text, line_spacing=0.9, max_lines=1,
                 autofit=False, balance=False)
    tx = L + plan["bw"] + 0.45
    h1 = _h(plan["line1"], "body_semibold", 22, plan["tw"], 1.1)
    h2 = _h(plan["delta"], "body", 16, plan["tw"])
    ty = TOP + max(0.0, (plan["bh"] - h1 - 0.08 - h2) / 2)
    gap_t = c.text(tx, ty, plan["tw"], h1 + 0.04, plan["line1"], name="Gap", size=22, min_size=22, font_role="body_semibold",
                   line_spacing=1.1, max_lines=2, balance=False)
    chg = c.text(tx, ty + h1 + 0.08, plan["tw"], h2 + 0.04, plan["delta"], name="Change", size=16, min_size=16,
                 color=c.s["text_secondary"], max_lines=2, balance=False)
    # ---- the area under the line, fading toward the floor
    pen = Pen().move((x0, bot)).line(pts[0])
    for c1, c2, p in path.segs:
        pen.cubic(c1, c2, p)
    pen.line((x1, bot)).close()
    area = _fill_shape(c, pen, name="Trend Area", fill_raw=fx.linear([(lit, 0, 42 if c.dark else 34), (lit, 100, 3)], 90))
    # ---- the gap between the line and the target, on the side where the latest value sits
    gap_el, bracket, glab = None, None, None
    if abs(plan["gap"]) > 1e-9:
        below = plan["gap"] < 0                      # the line under the rule: the gap lies between them, below it
        edge = [(x, max(y, yt) if below else min(y, yt)) for x, y in samples]
        span = sum(abs(y - yt) for _, y in edge) / max(1, len(edge))
        if span > 0.02:
            gpen = Pen().move((x0, yt)).line((x1, yt))
            for p in reversed(edge):
                gpen.line(p)
            gap_el = _fill_shape(c, gpen.close(), name="Gap To Target",       # strongest where the gap stands now
                                 fill_raw=fx.linear([(c.s["text_secondary"], 0, 0), (c.s["text_secondary"], 55, 8),
                                                     (c.s["text_secondary"], 100, 30 if c.dark else 24)], 0))
        xl, yl = pts[-1]
        bx = x1 + 0.16
        lo, hi = min(yl, yt), max(yl, yt)
        if hi - lo > 0.12:
            bpen = Pen().move((bx - 0.07, lo)).line((bx, lo)).line((bx, hi)).line((bx - 0.07, hi))
            ln, eff = living.neon_line(c, lit, 1.6, lit=True)
            bracket = _stroke_shape(c, bpen, name="Gap Bracket", line_raw=ln, effects_raw=eff)
        # the gap named on one line, clear of the latest point's light: between the rule and the point when there
        # is room, else across the rule from the line, else on the far side of the point
        gtext = f"Gap of {_gap_txt(plan['gap'], plan['unit'])}"
        gw, gh = _w1(gtext, "body_semibold", 16) + 0.06, textfit.first_line_pt(16, 1.05) / 72 + 0.04
        gx = x1 - 0.34 - gw
        spots = []
        if hi - lo >= gh + 0.12:
            spots.append((lo + hi) / 2 - gh / 2)
        spots.append(yt - gh - 0.08 if below else yt + 0.08)
        spots.append(yl + 0.3 if yl >= yt else yl - 0.3 - gh)
        for gy in spots:
            box = (gx, gy, gx + gw, gy + gh)
            if gy < TOP + plan["bh"] + 0.08 or gy + gh > bot or _hits_line(box, samples, 0.06):
                continue
            glab = c.text(gx, gy, gw, gh, gtext, name="Gap Label", size=16, min_size=16, font_role="body_semibold",
                          align="r", max_lines=1, color=c.s["text"], autofit=False, balance=False)
            break
    # ---- the line and its ends
    line = living.link(c, path, name="Trend Line", color=lit, width=2.6, lit=True)
    xl, yl = pts[-1]
    fill, eff = living.dot_fill(c, lit)
    last = c.shape("ellipse", xl - 0.09, yl - 0.09, 0.18, 0.18, name="Latest Point", role="decor", fill_raw=fill,
                   effects_raw=eff, line_raw=NOLINE, overlap_ok=True)
    x0p, y0p = pts[0]
    flab = None
    fw, fh = _w1(plan["first_txt"], "body_semibold", 15) + 0.06, textfit.first_line_pt(15, 1.05) / 72 + 0.04
    for fy in (y0p - fh - 0.12, y0p + 0.14):
        fbox = (x0p + 0.04, fy, x0p + 0.04 + fw, fy + fh)
        if fy >= top - 0.35 and fy + fh <= bot and not _hits_line(fbox, samples, 0.05) and \
                not (glab is not None and _overlap(fbox, (glab.x, glab.y, glab.x + glab.w, glab.y + glab.h), 0.06)):
            flab = c.text(fbox[0], fy, fw, fh, plan["first_txt"], name="First Value", size=15, min_size=15,
                          font_role="body_semibold", color=c.s["text_secondary"], max_lines=1, autofit=False, balance=False)
            break
    avoid = [(a, bot, b, bot + 0.5) for _, a, b, _ in plan["xl"]]
    if glab is not None:
        avoid.append((glab.x, glab.y, glab.x + glab.w, glab.y + glab.h))
    if flab is not None:
        avoid.append((flab.x, flab.y, flab.x + flab.w, flab.y + flab.h))
    rule, tlab = _trend_target(c, plan, samples, avoid, side_pref=("r", "l"))
    base, ticks, names = _trend_axis(c, plan, y=bot)             # the area stands on the baseline
    # ---- motion: the axis and target, then the line with its area on one beat, then the gap is named
    m.add(num, "zoom_fade", "after", dur=500, scale_from=0.85, level="subtle")
    m.add(gap_t, "fade", "with", delay=200, dur=400, level="subtle")
    m.add(chg, "fade", "with", delay=320, dur=400)
    m.add(base, "wipe", "after", direction="left", dur=500)
    m.stagger(ticks + names, "fade", first="with", gap=40, dur=300)
    m.add(rule, "wipe", "with", direction="left", delay=200, dur=600)
    m.add(tlab, "fade", "with", delay=500, dur=350)
    m.add(line, "wipe", m.step, direction="left", dur=1400, level="subtle")
    m.add(area, "wipe", "with", direction="left", dur=1400, level="subtle")
    m.add(flab, "fade", "with", delay=200, dur=350)
    m.add(last, "zoom_fade", "after", dur=350, scale_from=0.3)
    living.halo(c, m, last, color=lit, pad=0.08, delay=300)
    m.add(gap_el, "fade", "after", dur=600, level="subtle")
    m.add(bracket, "wipe", "with", direction="bottom" if plan["gap"] < 0 else "top", delay=150, dur=450)
    m.add(glab, "fade", "with", delay=350, dur=400, level="subtle")
    if path.length() > 2.0:
        boxes = avoid + [(xl - 0.3, yl - 0.3, xl + 0.3, yl + 0.3)]
        living.packets(c, m, path, name="Trend Light", color=lit, size=0.11, tail=2, speed=1.8, avoid=boxes,
                       trigger="after")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== pictogram
def _counts(spec: dict) -> list[dict]:
    out = []
    for k in spec.get("counts") or []:
        if not isinstance(k, dict):
            continue
        v, of = max(0.0, _num(k.get("value"))), max(0.0, _num(k.get("of")))
        of = of or max(v, 1.0)
        out.append({"label": plain(str(k.get("label", ""))), "v": min(v, of), "of": of, "hi": bool(k.get("highlight"))})
    return out


def _units():
    u = 1
    while u <= 1e9:
        for f in (1, 2, 2.5, 5):
            x = u * f
            if x == int(x):
                yield int(x)
        u *= 10


def _per(spec: dict, n: int) -> tuple[str, str]:
    """(singular, plural) of what the counts count: `unit` as given (\"users\"), or nothing."""
    unit = plain(str(spec.get("unit") or "")).strip()
    if not unit:
        return "", ""
    one = unit[:-3] + "y" if unit.endswith("ies") else (unit[:-1] if unit.endswith("s") and not unit.endswith("ss") else unit)
    return one, unit


def _legend_text(u: int, spec: dict, mark: str, cs: list[dict] | None = None) -> str | None:
    """What one mark stands for. Each count's marks share out its own total, so where a total is not a whole number
    of marks the line says 'about'."""
    one, many = _per(spec, u)
    if u == 1:
        return f"Each {mark} is one {one}" if one else None
    about = "about " if any(abs(k["of"] / u - round(k["of"] / u)) > 1e-9 for k in (cs or [])) else ""
    return f"Each {mark} stands for {about}{_fmt(u)} {many}".rstrip()


def _person(pen: Pen, x: float, y: float, fw: float, fh: float) -> Pen:
    """A person in two shapes: a round head over rounded shoulders, filling a box fw x fh."""
    r = fw * 0.25
    cx = x + fw / 2
    pen.move((cx + r, y + r)).arc(cx, y + r, r, 0, 360).close()
    bw, top = fw * 0.88, y + 2 * r + fw * 0.08
    bx, bh = cx - bw / 2, y + fh - top
    rt, rb = min(bw * 0.42, bh / 2), min(bw * 0.12, bh / 4)
    pen.move((bx + rt, top)).line((bx + bw - rt, top)).arc(bx + bw - rt, top + rt, rt, -90, 0)
    pen.line((bx + bw, top + bh - rb)).arc(bx + bw - rb, top + bh - rb, rb, 0, 90)
    pen.line((bx + rb, top + bh)).arc(bx + rb, top + bh - rb, rb, 90, 180)
    pen.line((bx, top + rt)).arc(bx + rt, top + rt, rt, 180, 270)
    return pen.close()


def _pill(pen: Pen, x: float, y: float, w: float, h: float) -> Pen:
    r = min(w, h) / 2
    pen.move((x + r, y)).line((x + w - r, y)).arc(x + w - r, y + r, r, -90, 0).line((x + w, y + h - r))
    pen.arc(x + w - r, y + h - r, r, 0, 90).line((x + r, y + h)).arc(x + r, y + h - r, r, 90, 180)
    pen.line((x, y + r)).arc(x + r, y + r, r, 180, 270)
    return pen.close()


def _lead_count(cs: list[dict]) -> int:
    return next((i for i, k in enumerate(cs) if k["hi"]), 0)


def _count_marks(c, cs, boxes, draw, lead: int, name: str):
    """Draw the marks of every count: the uncounted ones quiet, the counted ones in the count's green (the lead
    count lit), a mark counted in part filled to its share. `boxes[i]` lists (x, y, w, h) per mark of count i."""
    other = ramp(c, 1)[0]
    cols = [_lit(c) if i == lead else other for i in range(len(cs))]
    quiet = c.s["text_muted"]
    out = []
    for i, (k, bs) in enumerate(zip(cs, boxes)):
        frac = k["v"] / k["of"] * len(bs) if k["of"] else 0.0
        whole = int(frac + 1e-9)
        part = frac - whole if whole < len(bs) else 0.0
        on, off, mid = Pen(), Pen(), None
        for j, b in enumerate(bs):
            if j < whole:
                draw(on, *b)
            elif j == whole and part > 0.02:
                mid = draw(Pen(), *b)
            else:
                draw(off, *b)
        nm = f"{name} {i + 1}"
        els = {"off": None, "on": None, "mid": None}
        if off.cmds:
            els["off"] = glyph(c, off, name=f"{nm} Rest", color=quiet, alpha=34 if c.dark else 30, cut=None, lift=False)
        if on.cmds:
            # small marks glow; large ones keep the look's lift, or seven bright slabs drown the slide in light
            els["on"] = glyph(c, on, name=f"{nm} Counted", color=cols[i], cut=None, glow=(i == lead and bs[0][2] < 0.6))
        if mid is not None:
            p = part * 100
            fill = fx.linear([(cols[i], 0, None), (cols[i], p, None), (quiet, p, 34 if c.dark else 30),
                              (quiet, 100, 34 if c.dark else 30)], 0)
            els["mid"] = glyph(c, mid, name=f"{nm} Part", color=cols[i], cut=None, fill_raw=fill, lift=False)
        out.append(els)
    return out


FIG_GAP, FIG_ROW = 0.28, 0.32          # between figures and between rows, as a share of a figure's width
ROWS_MAX = {1: 5, 2: 3, 3: 2}


def _num_block(k: dict, big: float, w: float, lpt: float = 17):
    """The words beside a count: its value large with 'of N' beside it, and its label beneath."""
    vt, ot = _fmt(k["v"]), f"of {_fmt(k['of'])}"
    vw = _w1(vt, "headline", big) + 0.06
    ow = _w1(ot, "body_semibold", 18) + 0.06
    if vw + 0.14 + ow > w:
        return None
    lab = k["label"]
    if _lines(lab, "body", lpt, w) > 3:
        return None
    nh = textfit.first_line_pt(big, 0.9) / 72
    lh = _h(lab, "body", lpt, w, 1.15)
    return {"vt": vt, "ot": ot, "vw": vw, "ow": ow, "nh": nh, "lh": lh, "lpt": lpt, "h": nh + 0.1 + lh}


def _figures_plan(spec: dict):
    cs = _counts(spec)
    k = len(cs)
    if not 1 <= k <= 3:
        return None
    rows_max = ROWS_MAX[k]
    u = next(u for u in _units() if all(math.ceil(x["of"] / u - 1e-9) <= 20 * rows_max for x in cs))
    gs = [max(1, round(x["of"] / u)) for x in cs]
    legend = _legend_text(u, spec, "figure", cs)
    leg_h = 0.42 if legend else 0.0
    tiers = [(b, 17, 0.42) for b in ((96, 84, 72, 64) if k == 1 else (72, 64, 56, 48) if k == 2 else (60, 54, 48))] + \
        [(b, lp, g) for b in ((48, 44, 40) if k > 1 else (60,)) for lp, g in ((16, 0.32), (15, 0.24))] + \
        [(36, 14, 0.2), (32, 13, 0.16)]
    for big, lpt, gap_k, col_w in [(b, lp, g, w) for b, lp, g in tiers for w in (3.1, 3.5, 3.9)]:
        blocks = [_num_block(x, big, col_w, lpt) for x in cs]
        if any(b is None for b in blocks):
            continue
        fx0 = L + col_w + 0.5
        aw, ah = R - fx0, FLOOR - TOP - leg_h
        best = None
        for cols in range(min(20, max(gs)), 0, -1):
            rows = [math.ceil(g / cols) for g in gs]
            if max(rows) > rows_max:
                break
            fw = aw / (cols + (cols - 1) * FIG_GAP)
            fw = min(fw, 1.0)
            # the height each count takes at this size: its rows, or its words if they are taller
            def total(f):
                return sum(max(r * 2.1 * f + (r - 1) * FIG_ROW * f, b["h"]) for r, b in zip(rows, blocks)) + gap_k * (k - 1)
            while fw > 0.12 and total(fw) > ah:
                fw -= 0.01
            if fw <= 0.12 or total(fw) > ah:
                continue
            used = (cols * fw + (cols - 1) * FIG_GAP * fw) / aw
            score = fw * (0.6 + 0.4 * used)
            if best is None or score > best["score"] + 1e-6:
                best = {"cols": cols, "rows": rows, "fw": fw, "score": score}
        if best is None:
            continue
        fw = best["fw"]
        hs = [max(r * 2.1 * fw + (r - 1) * FIG_ROW * fw, b["h"]) for r, b in zip(best["rows"], blocks)]
        top = TOP + (ah - sum(hs) - gap_k * (k - 1)) / 2
        return {"counts": cs, "u": u, "gs": gs, "legend": legend, "big": big, "col_w": col_w, "blocks": blocks,
                "fx0": fx0, "fw": fw, "cols": best["cols"], "rows": best["rows"], "hs": hs, "top": top, "gap_k": gap_k}
    return None


def _num_words(c, k: dict, b: dict, x: float, y: float, w: float, big: float, lead: bool, nm: str):
    """Draw the value large, 'of N' on its baseline, and the label under them."""
    num = c.text(x, y, b["vw"], b["nh"] + 0.06, b["vt"], name=f"{nm} Value", size=big, min_size=big, font_role="headline",
                 color=c.accent_text if lead else c.s["text"], line_spacing=0.9, max_lines=1, autofit=False, balance=False)
    oh = textfit.first_line_pt(18, 1.0) / 72
    sink = 0.2 * (big - 18) / 72                     # the big figures' descent: set 'of N' on their baseline
    of = c.text(x + b["vw"] + 0.14, y + b["nh"] - oh - sink - 0.03, b["ow"], oh + 0.04, b["ot"], name=f"{nm} Of",
                size=18, min_size=18, font_role="body_semibold", color=c.s["text_secondary"], line_spacing=1.0,
                max_lines=1, autofit=False, balance=False)
    lab = c.text(x, y + b["nh"] + 0.1, w, b["lh"] + 0.04, k["label"], name=f"{nm} Label", size=b["lpt"],
                 min_size=b["lpt"], max_lines=3, balance=False)
    return num, of, lab


def _legend(c, text: str, x: float, y: float, draw, mark_w: float, mark_h: float):
    pen = draw(Pen(), x, y + (0.3 - mark_h) / 2, mark_w, mark_h)
    icon = glyph(c, pen, name="Key Mark", color=c.s["text_muted"], cut=None, lift=False)
    t = c.text(x + mark_w + 0.14, y, _w1(text, "body", 14) + 0.1, 0.3, text, name="Key", size=14, min_size=14,
               color=c.s["text_secondary"], max_lines=1, anchor="ctr", autofit=False, balance=False)
    return icon, t


@kind("pictogram", group="data",
      purpose="A count made human: how many out of how many, drawn as rows of people with the counted ones lit.",
      use_when="Adoption, coverage, a survey result: 1-3 counts, each a `label`, a `value` and the `of` it is out of "
               "(\"38 of 50 sites\"). Large totals are scaled so one figure stands for several, and the slide says "
               "how many; `unit` names what is counted (\"users\") for that line. `variant: bars` sets each count as "
               "a bar of pips instead.",
      required=["headline", "counts"], optional=["unit", "kicker", "source"],
      limits={"counts": [1, 3], "label_words": 6},
      motion="The rows of figures fade in quiet, then the counted ones light from the left, the lead count on its "
             "own beat; a soft light keeps passing over the lead count's figures.",
      original="figures", signature={"counts"}, aliases=("isotype", "people_count"))
def pictogram(spec: dict, ctx: Ctx):
    """Rows of person figures (a head and a body each), the counted ones in green and the lead count lit, with each
    value large beside its rows and a line saying what one figure stands for. Suits one to three counts where the
    people are the point."""
    spec = {**spec, "counts": clamp_items(list(spec.get("counts") or []), 1, 3, ctx, "pictogram.counts")}
    plan = _figures_plan(spec)
    rec = ctx.deck.add("pictogram", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    if plan is None:
        source_line(rec, spec.get("source"))
        return rec
    cs, fw = plan["counts"], plan["fw"]
    fh, g, rg = 2.1 * fw, FIG_GAP * fw, FIG_ROW * fw
    lead = _lead_count(cs)
    boxes, words = [], []
    y = plan["top"]
    for i, (k, b, rows, hb) in enumerate(zip(cs, plan["blocks"], plan["rows"], plan["hs"])):
        fig_h = rows * fh + (rows - 1) * rg
        fy = y + (hb - fig_h) / 2
        bs = []
        for j in range(plan["gs"][i]):
            r, col = divmod(j, plan["cols"])
            bs.append((plan["fx0"] + col * (fw + g), fy + r * (fh + rg), fw, fh))
        boxes.append(bs)
        words.append(_num_words(c, k, b, L, y + (hb - b["h"]) / 2, plan["col_w"], plan["big"], i == lead, f"Count {i + 1}"))
        y += hb + plan["gap_k"]
    marks = _count_marks(c, cs, boxes, _person, lead, "Count")
    # a soft light reads along the row where the lead count stops, resting on its last counted figure
    beam, k0 = None, cs[lead]
    lm = k0["v"] / k0["of"] * plan["gs"][lead] if k0["of"] else 0.0
    if lm > 0:
        r = min(plan["rows"][lead] - 1, int((lm - 1e-9) // plan["cols"]))
        n_row = min(plan["cols"], plan["gs"][lead] - r * plan["cols"])
        fx_, fy_ = boxes[lead][r * plan["cols"]][:2]
        fw_ = n_row * (fw + g) - g + 0.1
        if fw_ > 1.2:
            j = min(n_row, math.ceil(lm - r * plan["cols"] - 1e-9)) - 1
            blade = max(0.35, min(0.8, fw_ * 0.08))
            t0 = (j * (fw + g) + fw / 2 + 0.05 - blade / 2) / max(0.01, fw_ - blade)
            fx_ -= 0.05
            if not living.calm(c):                     # a soft oval of light, no edges (2.0 review: the beam's
                t0 = max(0.0, min(1.0, t0))            # rectangle showed as a square round the last lit figure)
                tone, a = c.s["accent"], 24 if c.dark else 16
                bx_ = fx_ + (fw_ - blade) * t0 - 0.12
                beam = c.shape("ellipse", bx_, fy_ - 0.22, blade + 0.24, fh + 0.44, name=living._tag(c, "Count Light"),
                               role="decor", overlap_ok=True, line_raw=NOLINE,
                               fill_raw=fx.radial([(tone, 0, a), (tone, 38, round(a * 0.55)), (tone, 68, 0),
                                                   (tone, 100, 0)]))
                beam.meta["decor"] = "light"
    key = None
    if plan["legend"]:
        key = _legend(c, plan["legend"], plan["fx0"], FLOOR - 0.3, _person, 0.13, 0.27)
    # ---- motion: each count's words, its figures quiet, then the counted ones light from the left
    for i, ((num, of, lab), els) in enumerate(zip(words, marks)):
        trig = "after" if i == 0 else "with"
        dl = i * 250
        m.add(num, "zoom_fade", trig, delay=dl, dur=450, scale_from=0.85, level="subtle")
        m.add(of, "fade", "with", delay=dl + 150, dur=350)
        m.add(lab, "fade", "with", delay=dl + 220, dur=400, level="subtle")
        m.add(els["off"], "fade", "with", delay=dl + 100, dur=500)
    for i, els in enumerate(marks):
        trig = m.step if i == lead else "after"
        m.add(els["on"], "wipe", trig, direction="left", dur=900, level="subtle")
        m.add(els["mid"], "wipe", "after" if els["on"] is None and i != lead else ("with" if els["on"] else trig),
              direction="left", delay=600 if els["on"] else 0, dur=400, level="subtle")
    if key is not None:
        m.add(key[0], "fade", "after", dur=300)
        m.add(key[1], "fade", "with", delay=100, dur=350)
    if beam is not None:
        living.animate_beam(m, beam, fx_, fw_, delay=500, run=3400, rest=2600, trigger="after")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ pictogram: bars
def _bars_plan(spec: dict):
    cs = _counts(spec)
    k = len(cs)
    if not 2 <= k <= 3:
        return None
    u = next(u for u in _units() if all(math.ceil(x["of"] / u - 1e-9) <= 50 for x in cs))
    ps = [max(1, round(x["of"] / u)) for x in cs]
    legend = _legend_text(u, spec, "pip", cs)
    leg_h = 0.42 if legend else 0.0
    room = FLOOR - TOP - leg_h
    for big, lpt in (((80, 19), (72, 18), (64, 18), (56, 17), (48, 17)) if k == 2 else
                     ((64, 18), (58, 18), (52, 17), (46, 17), (40, 16))):
        nw = max(_w1(_fmt(x["v"]), "headline", big) for x in cs) + 0.1
        if nw > 3.2:
            continue
        ots = [f"of {_fmt(x['of'])}" for x in cs]
        ow = max(_w1(t, "body_semibold", lpt) for t in ots) + 0.08
        bx = L + nw + 0.4
        bw = R - bx - ow - 0.22                       # every bar ends in 'of N', the longest at the right margin
        P = max(ps)
        pw = bw / (P + (P - 1) * 0.4)
        if any(_lines(x["label"], "body_semibold", lpt, bw) > 2 for x in cs):
            continue
        lhs = [_h(x["label"], "body_semibold", lpt, bw, 1.1) for x in cs]
        nh = textfit.first_line_pt(big, 0.9) / 72
        for ph in (0.72, 0.62, 0.54, 0.46, 0.4, 0.34):
            ph = max(0.3, min(ph, pw * 2.6))
            rows = [{"lh": lh, "nh": nh, "h": max(nh, lh + 0.14 + ph), "ot": ot} for lh, ot in zip(lhs, ots)]
            used = sum(r["h"] for r in rows)
            if used + 0.42 * (k - 1) <= room:
                gap = min(0.9, (room - used) / (k - 1) * 0.6)
                top = TOP + (room - used - gap * (k - 1)) / 2
                return {"counts": cs, "u": u, "ps": ps, "legend": legend, "big": big, "lpt": lpt, "nw": nw, "bx": bx,
                        "bw": bw, "ow": ow, "pw": pw, "ph": ph, "rows": rows, "gap": gap, "top": top}
    return None


@form("pictogram", "bars", original="figures", fits=lambda s: _bars_plan(s) is not None)
def pictogram_bars(spec: dict, ctx: Ctx):
    """Each count as one bar of pips on a shared scale, the counted pips in green and the lead count lit, with the
    value large beside its bar and the total at the bar's end. Suits two or three counts compared on one scale."""
    plan = _bars_plan(spec)
    if plan is None:
        return hand_back("pictogram", spec, ctx, "pictogram 'bars' holds 2-3 counts whose names fit above their bars; "
                                                 "drawn as figures")
    rec = ctx.deck.add("pictogram", "Title Only")
    rec.meta["variant"] = "bars"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    cs, pw, ph = plan["counts"], plan["pw"], plan["ph"]
    lead = _lead_count(cs)
    lpt = plan["lpt"]
    y = plan["top"]
    boxes, texts, bars = [], [], []
    for i, (k, r) in enumerate(zip(cs, plan["rows"])):
        by = y + r["h"] - ph if r["h"] > r["lh"] + 0.14 + ph else y + r["lh"] + 0.14
        ly = by - 0.14 - r["lh"]
        boxes.append([(plan["bx"] + j * pw * 1.4, by, pw, ph) for j in range(plan["ps"][i])])
        bars.append((plan["bx"], by, plan["ps"][i] * pw * 1.4 - 0.4 * pw, ph))
        cy = (ly + by + ph) / 2
        num = c.text(L, cy - r["nh"] / 2 - 0.02, plan["nw"], r["nh"] + 0.06, _fmt(k["v"]), name=f"Count {i + 1} Value",
                     size=plan["big"], min_size=plan["big"], font_role="headline", align="r",
                     color=c.accent_text if i == lead else c.s["text"], line_spacing=0.9, max_lines=1, autofit=False,
                     balance=False)
        lab = c.text(plan["bx"], ly, plan["bw"], r["lh"] + 0.04, k["label"], name=f"Count {i + 1} Label", size=lpt,
                     min_size=lpt, font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False)
        oh = textfit.first_line_pt(lpt, 1.1) / 72 + 0.04
        end = bars[-1][0] + bars[-1][2]
        of = c.text(end + 0.2, by + ph / 2 - oh / 2, plan["ow"], oh, r["ot"], name=f"Count {i + 1} Of", size=lpt,
                    min_size=lpt, font_role="body_semibold", color=c.s["text_secondary"], max_lines=1, autofit=False,
                    balance=False)
        texts.append((num, lab, of))
        y += r["h"] + plan["gap"]
    marks = _count_marks(c, cs, boxes, _pill, lead, "Count")
    bx_, by_, bw_, bh_ = bars[lead]
    lit_w = cs[lead]["v"] / cs[lead]["of"] * bw_ if cs[lead]["of"] else 0
    beam = living.beam(c, None, bx_ - 0.04, by_ - 0.06, bw_ + 0.08, bh_ + 0.12, name="Count Light",
                       t0=max(0.0, min(1.0, (lit_w - 0.4) / max(0.1, bw_)))) if bw_ > 1.5 else None
    key = None
    if plan["legend"]:
        key = _legend(c, plan["legend"], plan["bx"], FLOOR - 0.3, _pill, 0.11, 0.24)
    # ---- motion: each bar quiet, then its counted pips run in from the left with the number; the lead on its beat
    for i, ((num, lab, of), els) in enumerate(zip(texts, marks)):
        dl = i * 200
        m.add(lab, "fade", "after" if i == 0 else "with", delay=dl, dur=400, level="subtle")
        m.add(els["off"], "fade", "with", delay=dl + 100, dur=450)
        m.add(of, "fade", "with", delay=dl + 250, dur=350)
    for i, ((num, lab, of), els) in enumerate(zip(texts, marks)):
        trig = m.step if i == lead else "after"
        m.add(els["on"], "wipe", trig, direction="left", dur=800, level="subtle")
        m.add(els["mid"], "wipe", "with" if els["on"] else trig, direction="left", delay=550 if els["on"] else 0, dur=300,
              level="subtle")
        m.add(num, "zoom_fade", "with", delay=150, dur=450, scale_from=0.85, level="subtle")
    if key is not None:
        m.add(key[0], "fade", "after", dur=300)
        m.add(key[1], "fade", "with", delay=100, dur=350)
    if beam is not None:
        living.animate_beam(m, beam, bx_ - 0.04, bw_ + 0.08, delay=500, run=3000, rest=2600, trigger="after")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples for `python -m cps.formcheck`
_RADAR_MIN = {"headline": "The pilot sites are *strong on access*, thin on logging",
              "axes": ["Access", "Inspection", "Logging", "Response"],
              "series": [{"name": "Pilot sites", "values": [86, 70, 0, 100]}]}
_RADAR_MID = {"headline": "After the pilot the gaps *close on every axis*", "kicker": "Readiness review",
              "axes": ["Remote access", "Branch security", "Cloud apps", "Data protection", "Visibility", "Operations"],
              "series": [{"name": "After the pilot", "values": [88, 76, 72, 64, 90, 70]},
                         {"name": "Today", "values": [52, 48, 30, 26, 35, 55]}]}
_RADAR_MAX = {"headline": "Two options against the incumbent on *the eight things the board scored*", "kicker": "Option review",
              "axes": ["Remote access", "Branch security", "Cloud app control", "Data protection", "Threat prevention",
                       "Visibility", "Day-two operations", "Cost to run"],
              "series": [{"name": "The incumbent as it runs today", "values": [55, 60, 40, 35, 58, 30, 45, 50]},
                         {"name": "Vendor A with add-ons", "values": [70, 62, 66, 60, 64, 58, 50, 45]},
                         {"name": "Cato SASE Platform", "values": [90, 85, 82, 78, 88, 92, 80, 76], "highlight": True}],
              "note": "Scored out of 100 at the joint workshop with the network and security leads.",
              "source": "Option review workshop"}
_PETALS_MIN = {"headline": "Access is where the rollout *is furthest along*",
               "axes": ["Access", "Inspection", "Logging", "Response"],
               "series": [{"name": "Rollout so far", "values": [100, 64, 0, 40]}]}
_PETALS_MID = {"headline": "Remote access leads, *data protection lags*", "kicker": "Readiness",
               "axes": ["Remote access", "Branch security", "Cloud apps", "Data protection", "Visibility", "Operations"],
               "series": [{"name": "Score after the pilot", "values": [92, 74, 70, 38, 80, 66]}]}
_PETALS_MAX = {"headline": "Eight scores from the workshop, *one clear weak spot*", "kicker": "Readiness review",
               "axes": ["Remote access", "Branch security", "Cloud app control", "Data protection", "Threat prevention",
                        "Visibility", "Day-two operations", "Cost to run"],
               "series": [{"name": "Where the retail estate stands after the pilot", "values": [92, 80, 72, 34, 86, 88, 70, 70]}],
               "note": "Each axis is scored out of 100 by the network and security leads together.",
               "source": "Readiness workshop"}

_TREE_MIN = {"headline": "Circuits are *most of the bill*",
             "parts": [{"label": "Branch circuits", "value": 62}, {"label": "Firewalls", "value": 24},
                       {"label": "Remote access", "value": 14}]}
_TREE_MID = {"headline": "Where the network budget goes *each year*", "kicker": "Current spend", "unit": "$k",
             "parts": [{"label": "MPLS circuits", "value": 940}, {"label": "Branch firewalls", "value": 410},
                       {"label": "VPN concentrators", "value": 220}, {"label": "Web proxy", "value": 150},
                       {"label": "Support contracts", "value": 120}]}
_TREE_MAX = {"headline": "Eight renewal lines, and *one* carries most of the cost", "kicker": "Renewal review",
             "parts": [{"label": "MPLS circuits", "value": "$940k", "note": "Three carriers"},
                       {"label": "Branch firewalls", "value": "$410k", "note": "Refresh due"},
                       {"label": "VPN concentrators", "value": "$220k", "note": "Near capacity"},
                       {"label": "Web proxy", "value": "$150k", "note": "Yearly term"},
                       {"label": "SD-WAN licences", "value": "$120k", "note": "Six-site pilot"},
                       {"label": "Log storage", "value": "$45k", "note": "Ninety days"},
                       {"label": "Sandbox", "value": "$30k", "note": "Firewall add-on"},
                       {"label": "Training", "value": "$12k", "note": "Two courses"}],
             "source": "Renewal list"}
_STRIP_MIN = {"headline": "Most traffic already *leaves for the cloud*",
              "parts": [{"label": "SaaS and internet", "value": 58}, {"label": "Data centre", "value": 30},
                        {"label": "Site to site", "value": 12}]}
_STRIP_MID = {"headline": "Where a branch's traffic goes on *a normal day*", "kicker": "Traffic mix",
              "parts": [{"label": "SaaS apps", "value": 38}, {"label": "Internet", "value": 26},
                        {"label": "Data centre", "value": 18}, {"label": "Voice and video", "value": 12},
                        {"label": "Site to site", "value": 6}]}
_STRIP_MAX = {"headline": "*Two kinds* of traffic carry most of the load", "kicker": "Traffic mix",
              "unit": "TB",
              "parts": [{"label": "SaaS apps", "value": 410, "note": "Office and CRM"},
                        {"label": "Web browsing", "value": 260, "note": "News and search"},
                        {"label": "Data centre apps", "value": 190, "note": "ERP and files"},
                        {"label": "Voice and video", "value": 150, "note": "Store calls"},
                        {"label": "Backups", "value": 120, "note": "Nightly"},
                        {"label": "Site to site", "value": 90, "note": "Stores to depots"}],
              "source": "30-day traffic report"}
_TREND_MIN = {"headline": "Tickets per site have *halved* since the move",
              "trend": [40, 34, 26, 20]}
_TREND_MID = {"headline": "Sites on the new network, *month by month*", "kicker": "Rollout",
              "trend": [4, 9, 15, 15, 22, 31, 38, 44, 52, 60, 66, 72],
              "labels": ["Jan", "Dec"],
              "marks": [{"at": 3, "note": "Holiday freeze, no cutovers"}]}
_TREND_MAX = {"headline": "Median app response time fell as the *last sites moved over*", "kicker": "Performance",
              "trend": [182, 180, 181, 176, 170, 158, 151, 149, 138, 126, 118, 117, 112, 104, 98, 97, 96, 91, 88, 84,
                        83, 82, 80, 80],
              "labels": [f"W{i}" for i in range(1, 25)], "unit": "ms", "target": 90,
              "marks": [{"at": 4, "note": "First region cut over"}, {"at": 12, "note": "Data centre links moved"},
                        {"at": 19, "note": "Last stores live"}],
              "source": "Synthetic tests, weekly median"}
_AREA_MIN = {"headline": "Coverage is close to the goal", "trend": [52, 61, 70, 74], "target": 80, "unit": "%"}
_AREA_MID = {"headline": "Users signing in through ZTNA, *quarter by quarter*", "kicker": "Adoption",
             "trend": [1200, 2600, 4100, 5300, 6200, 6900], "labels": ["Q1 2025", "Q2 2026"], "target": 8000}
_AREA_MAX = {"headline": "Phishing clicks are down, and *past the goal* for two months", "kicker": "Awareness",
             "trend": [9.1, 8.4, 8.8, 7.2, 6.5, 6.0, 5.1, 4.6, 4.4, 3.9, 3.2, 2.8], "unit": "%", "target": 4,
             "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
             "source": "Monthly phishing simulation"}
_PICTO_MIN = {"headline": "Seven in ten staff *already sign in* through the new client",
              "counts": [{"label": "Staff on the Cato Client", "value": 7, "of": 10}]}
_PICTO_MID = {"headline": "Most stores are live, *the depots come next*", "kicker": "Rollout",
              "counts": [{"label": "Stores on the new network", "value": 38, "of": 50},
                         {"label": "Depots on the new network", "value": 0, "of": 12}]}
_PICTO_MAX = {"headline": "Head office has *all but finished* the security training", "kicker": "Awareness", "unit": "people",
              "counts": [{"label": "Head office staff", "value": 1180, "of": 1200, "highlight": True},
                         {"label": "Store managers", "value": 315, "of": 400},
                         {"label": "Contractors with network access", "value": 90, "of": 90}],
              "source": "Learning system export"}
_BARS_MIN = {"headline": "Both regions are *more than half* done",
             "counts": [{"label": "North region sites", "value": 18, "of": 30},
                        {"label": "South region sites", "value": 11, "of": 20}]}
_BARS_MID = {"headline": "Branch cutovers by wave, *wave two is close*", "kicker": "Cutover",
             "counts": [{"label": "Wave one", "value": 24, "of": 24}, {"label": "Wave two", "value": 17, "of": 20},
                        {"label": "Wave three", "value": 0, "of": 16}]}
_BARS_MAX = {"headline": "Remote users moved off the old VPN, *by team*", "kicker": "Migration", "unit": "users",
             "counts": [{"label": "Engineering and product", "value": 640, "of": 700},
                        {"label": "Sales and support", "value": 410, "of": 900, "highlight": True},
                        {"label": "Finance and legal", "value": 120, "of": 120}],
             "source": "Cato Management Application, user report"}

SAMPLES = {
    ("radar", "web"): [_RADAR_MIN, _RADAR_MID, _RADAR_MAX],
    ("radar", "petals"): [_PETALS_MIN, _PETALS_MID, _PETALS_MAX],
    ("treemap", "blocks"): [_TREE_MIN, _TREE_MID, _TREE_MAX],
    ("treemap", "strip"): [_STRIP_MIN, _STRIP_MID, _STRIP_MAX],
    ("trend", "line"): [_TREND_MIN, _TREND_MID, _TREND_MAX],
    ("trend", "area"): [_AREA_MIN, _AREA_MID, _AREA_MAX],
    ("pictogram", "figures"): [_PICTO_MIN, _PICTO_MID, _PICTO_MAX],
    ("pictogram", "bars"): [_BARS_MIN, _BARS_MID, _BARS_MAX],
}
