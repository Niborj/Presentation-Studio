"""Native, editable charts and tables in the Cato data-viz style:
one highlighted series/category in the accent colour, everything else quiet."""
from __future__ import annotations

import re

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.util import Emu, Pt

from ...core import emu, tokens, mix
from .. import fx, i18n
from ..canvas import Element
from .base import BOTTOM, CW, L, R, Ctx, Motion, frame_motion, headline_and_kicker, source_line

TYPES = {
    "column": XL_CHART_TYPE.COLUMN_CLUSTERED, "bar": XL_CHART_TYPE.BAR_CLUSTERED, "line": XL_CHART_TYPE.LINE_MARKERS,
    "stacked": XL_CHART_TYPE.COLUMN_STACKED, "doughnut": XL_CHART_TYPE.DOUGHNUT, "area": XL_CHART_TYPE.AREA,
    "butterfly": XL_CHART_TYPE.BAR_CLUSTERED,      # diverging bars: the first series mirrored to the left
}
STYLES = ("solid", "fade", "lollipop")


def _fade_series(cs, kind: str) -> None:
    """Fade-to-floor (references/infographic-study.md): each bar or area keeps its colour at the value end and
    dissolves toward the baseline, so a chart reads as light rising rather than bricks."""
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    ang = 0 if kind in ("bar", "butterfly") else 90
    for sp in cs.iter(f"{{{C}}}spPr"):
        if sp.getparent().tag not in (f"{{{C}}}ser", f"{{{C}}}dPt"):
            continue
        g = sp.find(f"{{{A}}}gradFill")
        clr = g.find(f".//{{{A}}}srgbClr") if g is not None else None
        if clr is None:
            continue
        val = clr.get("val")
        top, base = (100, 8) if kind != "area" else (70, 4)
        new = etree.fromstring(f'<r xmlns:a="{A}">{fx.linear([(val, 0, top), (val, 55, top * 0.7), (val, 100, base)], ang)}</r>')[0]
        if kind in ("bar", "butterfly"):
            new = etree.fromstring(f'<r xmlns:a="{A}">{fx.linear([(val, 0, base), (val, 45, top * 0.7), (val, 100, top)], 0)}</r>')[0]
        sp.replace(g, new)


def _lollipop(cs, colors: list[str], dark: bool, horizontal: bool | None = None) -> None:
    """Lollipops stay native and editable: each series' bars are invisible and a 100% minus error bar draws the
    stem from the baseline to the value, its oval head the dot on the value (the bundle's Excel construction)."""
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    for i, ser in enumerate(cs.iter(f"{{{C}}}ser")):
        sp = ser.find(f"{{{C}}}spPr")
        for ch_ in list(sp):
            if ch_.tag != f"{{{A}}}ln":
                sp.remove(ch_)
        sp.insert(0, etree.fromstring(f'<a:noFill xmlns:a="{A}"/>'))
        for dpt in ser.findall(f"{{{C}}}dPt"):
            ser.remove(dpt)
        col = colors[i % len(colors)]
        glow = fx.effects(fx.glow(col, 4, 34)) if dark else ""
        eb = etree.fromstring(
            f'<c:errBars xmlns:c="{C}" xmlns:a="{A}"><c:errBarType val="minus"/><c:errValType val="percentage"/>'
            f'<c:noEndCap val="1"/><c:val val="100"/><c:spPr><a:ln w="44450" cap="rnd"><a:solidFill><a:srgbClr val="{col}"/>'
            f'</a:solidFill><a:round/><a:headEnd type="oval" w="lg" len="lg"/></a:ln>{glow}</c:spPr></c:errBars>')
        cat = ser.find(f"{{{C}}}cat")
        (cat.addprevious if cat is not None else ser.append)(eb)
        # each value label sits clear of its dot: series-level labels with a per-point offset (as PowerPoint writes when
        # a label is dragged), formatted like the plot's own labels; they go before the error bars in schema order
        plot_dl = next(iter(cs.iter(f"{{{C}}}barChart")), None)
        plot_dl = plot_dl.find(f"{{{C}}}dLbls") if plot_dl is not None else None
        if plot_dl is not None and horizontal is not None:
            import copy
            n = len(ser.findall(f"{{{C}}}val//{{{C}}}pt"))
            dx, dy = (0.03, 0) if horizontal else (0, -0.05)
            pos = "outEnd"
            dls = etree.SubElement(ser, f"{{{C}}}dLbls")
            for k in range(n):
                dls.append(etree.fromstring(
                    f'<c:dLbl xmlns:c="{C}"><c:idx val="{k}"/><c:layout><c:manualLayout><c:x val="{dx}"/><c:y val="{dy}"/>'
                    f'</c:manualLayout></c:layout><c:dLblPos val="{pos}"/><c:showLegendKey val="0"/><c:showVal val="1"/>'
                    f'<c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbl>'))
            for child in plot_dl:
                if child.tag.split("}")[1] != "showLeaderLines":
                    dls.append(copy.deepcopy(child))
            eb.addprevious(dls)


def _rgb(h):
    return RGBColor.from_string(h)


def _style_text(tf_owner, size, color, bold=False):
    f = tf_owner.font
    f.size = Pt(size)
    f.color.rgb = _rgb(color)
    f.bold = bold
    f.name = "Inter"


def _dimensional_series(cs, kind: str, dark: bool, accent: str) -> None:
    """No flat bars or segments: every series / point fill becomes a shaded gradient of its own
    palette colour (lit toward the value end) and the highlighted accent glows on dark."""
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    ang = 180 if kind == "bar" else 90
    for sp in cs.iter(f"{{{C}}}spPr"):
        if sp.getparent().tag not in (f"{{{C}}}ser", f"{{{C}}}dPt", f"{{{C}}}marker"):
            continue
        sf = sp.find(f"{{{A}}}solidFill")
        clr = sf.find(f"{{{A}}}srgbClr") if sf is not None else None
        if clr is None:
            continue
        val = clr.get("val")
        grad = fx.ring_fill(val) if kind == "doughnut" else fx.shade_fill(val, angle=ang)
        new = etree.fromstring(f'<r xmlns:a="{A}">{grad}</r>')[0]
        sp.replace(sf, new)
        if dark and val.upper() == accent.upper() and sp.find(f"{{{A}}}effectLst") is None:
            eff = etree.fromstring(f'<r xmlns:a="{A}">{fx.effects(fx.glow(accent, 6, 30))}</r>')[0]
            ln = sp.find(f"{{{A}}}ln")
            (ln.addnext if ln is not None else new.addnext)(eff)


def add_chart(c, spec_chart: dict, x, y, w, h, name="Chart") -> tuple[Element, int]:
    kind = spec_chart.get("type", "column")
    cats = spec_chart["categories"]
    series = spec_chart["series"]
    cd = CategoryChartData()
    cd.categories = cats
    unit = spec_chart.get("unit", "")
    style = spec_chart.get("style", "solid")
    for k, s in enumerate(series):
        vals = [-abs(v) if (kind == "butterfly" and k == 0 and v is not None) else v for v in s["values"]]
        cd.add_series(s["name"], vals, number_format=spec_chart.get("number_format", 'General'))
    gf = c.slide.shapes.add_chart(TYPES[kind], Emu(emu(x)), Emu(emu(y)), Emu(emu(w)), Emu(emu(h)), cd)
    gf.name = name
    ch = gf.chart
    s = c.s
    pal = s["chart"]
    hl = spec_chart.get("highlight")              # category index (1-based) or series name
    muted = s["text_muted"] if c.surface_name != "light" else "C8C8C8"
    ch.font.name = "Inter"
    ch.font.size = Pt(12)
    ch.font.color.rgb = _rgb(s["text_secondary"])
    ch.has_title = False
    single = len(series) == 1
    ch.has_legend = not single and kind != "doughnut" or (kind == "doughnut")
    if ch.has_legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM if kind != "doughnut" else XL_LEGEND_POSITION.RIGHT
        ch.legend.include_in_layout = False
        _style_text(ch.legend, 12, s["text_secondary"])
    plot = ch.plots[0]
    if kind in ("column", "bar", "stacked", "butterfly"):
        plot.gap_width = spec_chart.get("gap_width", 70 if single else 90)
        if kind != "stacked":
            plot.overlap = -10 if not single else 0
        if kind == "butterfly":
            plot.gap_width, plot.overlap = spec_chart.get("gap_width", 45), 100
        if style == "lollipop":
            plot.gap_width = spec_chart.get("gap_width", 160)
    plot.has_data_labels = spec_chart.get("labels", True)
    if plot.has_data_labels:
        dl = plot.data_labels
        fmt = spec_chart.get("label_format", '0' if not unit else f'0"{unit}"')
        dl.number_format = f"{fmt};{fmt}" if kind == "butterfly" and ";" not in fmt else fmt   # mirrored values read unsigned
        dl.number_format_is_linked = False
        _style_text(dl, 12, s["text"])
        if kind in ("column", "bar", "butterfly"):
            dl.position = XL_LABEL_POSITION.OUTSIDE_END
        elif kind == "stacked":
            dl.position = XL_LABEL_POSITION.CENTER
        elif kind == "doughnut":
            dl.show_percentage = spec_chart.get("percent", False)
    for si, ser in enumerate(plot.series):
        color = series[si].get("color") or pal[si % len(pal)]
        if isinstance(hl, str):
            color = s["accent"] if ser.name == hl else muted
        if kind == "line":
            ser.format.line.color.rgb = _rgb(color)
            ser.format.line.width = Pt(2.75 if (not isinstance(hl, str) or ser.name == hl) else 1.75)
            ser.smooth = False
            ser.marker.format.fill.solid()
            ser.marker.format.fill.fore_color.rgb = _rgb(color)
            ser.marker.format.line.color.rgb = _rgb(color)
            ser.marker.size = 7
        elif kind == "doughnut":
            for pi in range(len(cats)):
                pt = ser.points[pi]
                pt.format.fill.solid()
                col = pal[pi % len(pal)] if not isinstance(hl, int) else (s["accent"] if pi + 1 == hl else
                                                                          [s["brand"], muted, s["panel_line"], s["text_muted"]][pi % 4])
                pt.format.fill.fore_color.rgb = _rgb(col)
                pt.format.line.color.rgb = _rgb(c.bg_hex)
        else:
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = _rgb(color if not isinstance(hl, int) else (s["brand"] if single else color))
            ser.format.line.fill.background()
            if isinstance(hl, int) and single:
                for pi in range(len(cats)):
                    pt = ser.points[pi]
                    pt.format.fill.solid()
                    # the quiet bars stay in the brand's own deep green on dark (grey bricks read as a spreadsheet)
                    pt.format.fill.fore_color.rgb = _rgb(s["accent"] if pi + 1 == hl else ("006F53" if c.dark else "7BCF91"))
    if kind == "doughnut":
        # hole size: echo the Cato Ring proportion (inner/outer = 0.56)
        hole = ch._chartSpace.xpath(".//c:holeSize")
        if hole:
            hole[0].set("val", "56")
    else:
        ca, va = ch.category_axis, ch.value_axis
        ca.format.line.color.rgb = _rgb(s["rule"])
        ca.has_major_gridlines = False
        _style_text(ca.tick_labels, 12, s["text_secondary"])
        ca.tick_labels.font.size = Pt(12)
        if kind == "butterfly":
            from pptx.enum.chart import XL_TICK_LABEL_POSITION
            ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW      # category names left of both wings
        if kind == "butterfly" or (kind == "bar" and style == "lollipop"):
            ca.reverse_order = True                                    # read top-down, in the order given
        va.has_major_gridlines = spec_chart.get("gridlines", False)
        if va.has_major_gridlines:
            va.major_gridlines.format.line.color.rgb = _rgb(s["rule"])
            va.major_gridlines.format.line.width = Pt(0.5)
        va.visible = spec_chart.get("value_axis", False)
        _style_text(va.tick_labels, 11, s["text_muted"])
        va.format.line.fill.background()
    # transparent chart area so the slide surface shows through
    cs = ch._chartSpace
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    keys = []
    _dimensional_series(cs, "bar" if kind == "butterfly" else kind, c.dark, s["accent"])
    if style == "fade" and kind in ("column", "bar", "area", "stacked", "butterfly"):
        _fade_series(cs, kind)
    elif style == "lollipop" and kind in ("column", "bar"):
        cols = [s["accent"] if (isinstance(hl, str) and sr["name"] == hl) or (not hl and k == 0) else
                (sr.get("color") or (muted if isinstance(hl, str) else pal[k % len(pal)])) for k, sr in enumerate(series)]
        _lollipop(cs, cols, c.dark, horizontal=kind == "bar")
        if len(series) > 1:
            # invisible bars leave invisible legend keys: a drawn legend of dots and names instead, in a strip the
            # chart gives up under its axis labels (drawn over them, the first key ran into the first category)
            ch.has_legend = False
            gf.height = Emu(emu(h - 0.34))
            lx = x + 0.6
            for k, (sr, col) in enumerate(zip(series, cols)):
                keys.append(c.shape("ellipse", lx, y + h - 0.22, 0.14, 0.14, name=f"{name} Key {k + 1}", role="diagram", fill=col,
                              overlap_ok=True))
                tw_ = 0.12 * len(sr["name"]) + 0.3
                keys.append(c.text(lx + 0.22, y + h - 0.3, tw_, 0.3, sr["name"], name=f"{name} Key {k + 1} Label", size=12,
                                   color=s["text_secondary"], anchor="ctr", max_lines=1, fit=False, autofit=False))
                lx += tw_ + 0.5
    elif style not in STYLES:
        pass
    if spec_chart.get("data_table") and kind != "doughnut":
        # PowerPoint's own data table under the plot: exact values stay native and editable,
        # its legend keys replace the legend and its header row replaces the category labels
        ch.has_legend = False
        pa = cs.find(f".//{{{C}}}plotArea")
        sz = int(round(float(spec_chart.get("data_table_size", 10.5)) * 100))
        dt = etree.fromstring(
            f'<c:dTable xmlns:c="{C}" xmlns:a="{A}"><c:showHorzBorder val="1"/><c:showVertBorder val="0"/>'
            f'<c:showOutline val="0"/><c:showKeys val="1"/>'
            f'<c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="{s["rule"]}"/></a:solidFill></a:ln></c:spPr>'
            f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="{sz}">'
            f'<a:solidFill><a:srgbClr val="{s["text_secondary"]}"/></a:solidFill><a:latin typeface="Inter"/></a:defRPr>'
            f'</a:pPr><a:endParaRPr lang="{i18n.lang()}"/></a:p></c:txPr></c:dTable>')
        after = [e for e in pa if e.tag.split("}")[1] in ("catAx", "valAx", "dateAx", "serAx")]
        (after[-1].addnext if after else pa.append)(dt)
    for tag in ("chartSpace", "plotArea"):
        target = cs if tag == "chartSpace" else cs.find(f".//{{{C}}}plotArea")
        sppr = target.find(f"{{{C}}}spPr")
        if sppr is None:
            sppr = etree.SubElement(target, f"{{{C}}}spPr")
            if tag == "chartSpace":  # schema order: spPr must precede txPr / externalData
                tx = cs.find(f"{{{C}}}txPr")
                if tx is not None:
                    cs.remove(sppr)
                    tx.addprevious(sppr)
        for ch_ in list(sppr):
            sppr.remove(ch_)
        etree.SubElement(sppr, f"{{{A}}}noFill")
        ln = etree.SubElement(sppr, f"{{{A}}}ln")
        etree.SubElement(ln, f"{{{A}}}noFill")
    el = c.record(Element(gf.shape_id, name, "chart", x, y, w, h, is_text_shape=False, is_graphic=True,
                          meta={"type": kind, "style": style, "categories": len(cats), "series": len(series)}))
    for k_ in keys:
        k_.container = el.id                   # the drawn legend belongs to the chart, as a native one would
    # build steps follow the build unit: series for lines and stacks (chart() builds those by series), else categories
    return el, len(series) if kind in ("line", "stacked") else len(cats)


def chart(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("chart", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    ins = spec.get("insight")
    if isinstance(ins, str):                            # a bare sentence is the insight's text
        ins = {"text": ins}
    cw = float(spec.get("chart_width", 7.7)) if ins else CW
    y0, ch_h = 2.2, 4.15
    if spec["chart"].get("data_table") and head is not None:
        y0 = max(1.8, head.y + head.text_h + 0.35)      # a data table needs the height
        ch_h = BOTTOM - y0
    # the deck's chart manner (base.DNA "chart"): bars as light (fade) or as lollipops, where the spec names no style
    dealt = (getattr(ctx.deck, "dna", None) or {}).get("chart", "solid")
    kind_ = spec["chart"].get("type", "column")
    one = len(spec["chart"].get("series") or []) == 1
    if "style" not in spec["chart"] and (
            (dealt == "fade" and (kind_ in ("column", "bar") or (kind_ == "area" and one)))
            or (dealt == "lollipop" and kind_ in ("column", "bar") and one)):      # lollipops compare one series
        spec = {**spec, "chart": {**spec["chart"], "style": dealt}}
    el, steps = add_chart(c, spec["chart"], L - 0.1, y0, cw, ch_h)
    frame_motion(m, kicker, head)
    kind = spec["chart"].get("type", "column")
    build = "series" if kind == "line" or (kind == "stacked") else "category"
    direction = {"bar": "left", "line": "left"}.get(kind, "bottom")
    if kind == "doughnut":
        m.add(el, "wheel", "after", dur=1200, level="subtle")
    elif kind == "butterfly":
        m.add(el, "fade", "after", dur=450, chart=build, chart_steps=steps, level="subtle")   # both wings at once
    else:
        m.add(el, "wipe", "after", direction=direction, dur=500, chart=build, chart_steps=steps, level="subtle")
    if ins:
        x = L + cw + 0.4
        w = R - x
        rule = c.line(x, 2.45, x, 6.2, name="Insight Rule", color=c.s["rule"], width=0.75)
        v = c.text(x + 0.35, 2.4, w - 0.35, 1.2, ins["value"], name="Insight Value", number=True, size=60, min_size=36, font_role="headline",
                   color=c.s["accent"], max_lines=1, anchor="b", autofit=False) if ins.get("value") else None
        t = c.text(x + 0.35, 3.75 if v else 2.45, w - 0.35, 2.4, ins["text"], name="Insight Text", size=17, min_size=13,
                   line_spacing=1.2)
        m.add(rule, "wipe", "after", direction="top", dur=400)
        m.add(v, "zoom_fade", "with", delay=150, dur=600, scale_from=0.85, level="subtle")
        m.add(t, "fade", "with", delay=300, dur=500, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def _cell_border(cell, color, width_pt=0.75, sides=("B",)):
    tcPr = cell._tc.get_or_add_tcPr()
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for side in ("L", "R", "T", "B"):
        tag = f"{{{A}}}ln{side}"
        for old in tcPr.findall(tag):
            tcPr.remove(old)
        ln = etree.SubElement(tcPr, tag, w=str(int(width_pt * 12700)) if side in sides else "0")
        if side in sides:
            sf = etree.SubElement(ln, f"{{{A}}}solidFill")
            etree.SubElement(sf, f"{{{A}}}srgbClr", val=color)
        else:
            etree.SubElement(ln, f"{{{A}}}noFill")
    # schema: borders come before fills inside tcPr
    for fill_tag in ("solidFill", "gradFill", "noFill"):
        f = tcPr.find(f"{{{A}}}{fill_tag}")
        if f is not None:
            tcPr.remove(f)
            tcPr.append(f)


def _cell_fill(cell, color: str | None, alpha: float | None = None) -> None:
    """Shaded cell (header, highlight column) or no fill, so the panel and atmosphere show through."""
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("solidFill", "gradFill", "noFill"):
        for old in tcPr.findall(f"{{{A}}}{tag}"):
            tcPr.remove(old)
    xml = fx.shade_fill(color, alpha) if color else "<a:noFill/>"
    tcPr.append(etree.fromstring(f'<r xmlns:a="{A}">{xml}</r>')[0])


def _cells(row) -> list:
    return row["cells"] if isinstance(row, dict) else row


def _is_dense(spec: dict) -> bool:
    rows = spec["rows"]
    return (spec.get("density") == "compact" or len(rows) > 7 or len(spec["columns"]) > 6
            or any(isinstance(r, dict) for r in rows))


_NUMERIC = re.compile(r"^[-−+]?\$?[\d.,]+\s?(%|[KkMmBx]|days?)?(\s*/\s*[\d.,]+)?$")
_EMPTY = {"", "n/a", "-", "—", "–", "0 / 0"}


def _para_style(cell, pt: float, font: str, color: str, align: str, bold: bool = False) -> None:
    """One run per line at an exact size; the end mark carries the same size so PowerPoint
    does not grow the row to its 18 pt default."""
    A = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for p in cell.text_frame.paragraphs:
        p.alignment = {"l": 1, "c": 2, "r": 3}[align]
        for run in p.runs:
            run.font.name = font
            run.font.bold = bold or None
            run.font.size = Pt(pt)
            run.font.color.rgb = _rgb(color)
            run._r.get_or_add_rPr().set("lang", i18n.lang())
        end = p._p.find(f"{{{A}}}endParaRPr")
        if end is None:
            end = etree.SubElement(p._p, f"{{{A}}}endParaRPr")
        end.set("sz", str(int(round(pt * 100))))
        end.set("lang", i18n.lang())


def dense_table(spec: dict, ctx: Ctx, rec=None):
    """A report table: up to 18 rows and 10 columns, sized with real font metrics so every
    value stays on one line. Rows may carry a hierarchy level - 0 total, 1 group, 2 sub-group
    (indented, quieter) - and `highlight: true`; numeric columns align right; 'n/a' recedes."""
    from .. import textfit
    from ..canvas import plain
    rec = rec or ctx.deck.add("table", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    cols = [str(h) for h in spec["columns"]]
    rows = list(spec["rows"])
    if len(rows) > 18:
        ctx.warnings.append(f"slide {ctx.slide_no}: table has {len(rows)} rows; showing 18 - split it across slides")
        rows = rows[:18]
    n_c = len(cols)
    body = [[str(v) if v is not None else "" for v in _cells(r)] + [""] * (n_c - len(_cells(r))) for r in rows]
    levels = [r.get("level") if isinstance(r, dict) else None for r in rows]
    lit = [bool(r.get("highlight")) if isinstance(r, dict) else False for r in rows]
    hier = any(lv is not None for lv in levels)
    hl = spec.get("highlight_column")
    align = spec.get("align") or ["l"] + [
        "r" if all(_NUMERIC.match(b[k].strip()) or b[k].strip().lower() in _EMPTY for b in body) else "l"
        for k in range(1, n_c)]
    indent = 0.24
    top = (head.y + head.text_h + 0.3) if head else 1.9
    top = max(top, 1.75)
    note_h, note_gap = (0.38, 0.2) if spec.get("note") else (0.0, 0.0)
    ask_h = 0.8 if spec.get("ask") else 0.0                         # room for table()'s lit next-step bar
    # the panel reaches 0.14in below the table, so a full table leaves 0.04in more for the source line (SRC_Y 6.56)
    avail_h = BOTTOM - top - note_h - note_gap - ask_h - 0.06
    mx = 0.1
    # cell padding tightens as rows grow, so 16 rows plus a note still sit above the source line
    my = 0.045 if len(rows) <= 10 else (0.03 if len(rows) <= 14 else 0.022)
    PT = 72.0

    def font(r, k):
        if r < 0:
            return "body_semibold"
        lv = levels[r]
        return "body_semibold" if (k == 0 and (lv is None or lv <= 1)) or lv == 0 else "body"

    def need_widths(pt):
        hpt = max(10.5, pt - 1)
        ws = []
        for k in range(n_c):
            w = 0.0
            for r, b in enumerate(body):
                extra = indent if (k == 0 and levels[r] == 2) else 0.0
                w = max(w, textfit.width_pt(b[k], font(r, k), pt) / PT + extra)
            # headers may wrap: each explicit line, else its longest word, must fit
            parts = cols[k].split("\n") if "\n" in cols[k] else cols[k].split()
            w = max(w, max((textfit.width_pt(p, "body_semibold", hpt) / PT for p in parts), default=0.0))  # blank header
            ws.append(w + 2 * mx + 0.04)
        return ws, hpt

    def fit_widths(pt):
        """Natural widths; when they overflow, the widest text columns wrap (sentence cells)."""
        ws, hpt = need_widths(pt)
        wrap_cols: set[int] = set()
        over = sum(ws) - CW
        for k in sorted((k for k in range(n_c) if align[k] == "l"), key=lambda k: -ws[k]):
            if over <= 0:
                break
            floor = max(1.6, max((textfit.width_pt(wd, font(r, k), pt) / PT for r, b in enumerate(body)
                                  for wd in b[k].split()), default=0) + 2 * mx + 0.05)
            cut = min(over, ws[k] - floor)
            if cut > 0:
                ws[k] -= cut
                over -= cut
                wrap_cols.add(k)
        return ws, hpt, wrap_cols

    def row_lines(ws, pt, wrap_cols):
        return [max([1] + [len(textfit.wrap(b[k], font(r, k), pt, (ws[k] - 2 * mx - (indent if k == 0 and levels[r] == 2 else 0)) * PT))
                           for k in wrap_cols]) for r, b in enumerate(body)]

    pt = float(spec.get("size", 15 if len(rows) <= 6 else (14 if len(rows) <= 9 else 13)))
    while True:
        ws, hpt, wrap_cols = fit_widths(pt)
        lh = textfit.line_height_pt("body", pt) / PT
        lines = row_lines(ws, pt, wrap_cols)
        row_need = lh + 2 * my
        if (sum(ws) <= CW + 0.01 and sum(lh * n + 2 * my for n in lines) + 2 * row_need <= avail_h) or pt <= 10.5:
            break
        pt = round(pt - 0.5, 1)
    if sum(ws) > CW + 0.01:
        ctx.warnings.append(f"slide {ctx.slide_no}: table needs {sum(ws):.1f}in at {pt}pt; shorten labels")
    extra = max(0.0, CW - sum(ws))
    if spec.get("widths"):
        tot = sum(spec["widths"])
        ws = [CW * wv / tot for wv in spec["widths"]]
        wrap_cols = {k for k in range(n_c) if align[k] == "l"}
    elif wrap_cols:
        ws = [w + (extra if k == max(wrap_cols, key=lambda j: ws[j]) else 0) for k, w in enumerate(ws)]
    else:
        ws = [w + extra / n_c for w in ws]
    lines = row_lines(ws, pt, wrap_cols)
    # header height: the wrapped header lines at the chosen widths
    h_lines = 1
    for k in range(n_c):
        if "\n" in cols[k]:
            h_lines = max(h_lines, cols[k].count("\n") + 1)
        else:
            h_lines = max(h_lines, len(textfit.wrap(cols[k], "body_semibold", hpt, (ws[k] - 2 * mx) * PT)))
    head_h = textfit.line_height_pt("body_semibold", hpt) / PT * h_lines + 2 * my + 0.04
    # spare height becomes breathing room in every row (capped), wrapped rows keep their lines
    natural = [lh * n + 2 * my for n in lines]
    cap = 0.62 if len(rows) <= 6 else 0.46                       # short tables breathe instead of floating high
    pad = max(0.0, min(cap - row_need, (avail_h - head_h - sum(natural)) / max(1, len(rows))))
    heights = [nh + pad for nh in natural]
    h = head_h + sum(heights)

    panel = c.panel(L - 0.18, top - 0.14, CW + 0.36, h + 0.28, name="Table Panel")
    gf = c.slide.shapes.add_table(len(rows) + 1, n_c, Emu(emu(L)), Emu(emu(top)), Emu(emu(CW)), Emu(emu(h)))
    gf.name = "Table"
    tbl = gf.table
    tbl.first_row = True
    tbl.horz_banding = False
    tbl._tbl.tblPr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}tableStyleId").text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for k, wv in enumerate(ws):
        tbl.columns[k].width = Emu(emu(wv))
    s = c.s
    tint = s["brand"]
    pairs = set()                                  # (text, fill) per cell kind, for contrast QA
    for r in range(len(rows) + 1):
        tbl.rows[r].height = Emu(emu(head_h if r == 0 else heights[r - 1]))
        for k in range(n_c):
            cell = tbl.cell(r, k)
            txt = cols[k] if r == 0 else body[r - 1][k]
            cell.text = txt
            lv = None if r == 0 else levels[r - 1]
            is_hl = hl is not None and k + 1 == hl
            row_lit = r > 0 and lit[r - 1]
            cell.margin_left = Emu(emu(mx + (indent if (r and k == 0 and lv == 2) else 0)))
            cell.margin_right = Emu(emu(mx))
            cell.margin_top = cell.margin_bottom = Emu(emu(my))
            cell.vertical_anchor = 3 if r else 4  # rows middle, header bottom
            if r == 0:
                fill, alpha = (s["brand"] if is_hl else s["panel_line"]), None
            elif lv == 0 or row_lit:
                fill, alpha = tint, 34 if row_lit else 24
            elif is_hl:
                fill, alpha = s["brand"], 18
            else:
                fill, alpha = None, None
            _cell_fill(cell, fill, alpha=alpha)
            empty = r and txt.strip().lower() in _EMPTY
            if r == 0:
                color = c.ink(fill) if is_hl else s["text_secondary"]      # never green on green, never grey on grey
            elif empty:
                color = s["text_muted"]
            elif row_lit and k == 0:
                color = s["accent"] if c.dark else c.accent_text
            elif lv == 2 and not is_hl:
                color = s["text_secondary"]
            elif k == 0 or lv in (0, 1) or is_hl:
                color = s["text"]
            else:
                color = s["text_secondary"]
            role = "body_semibold" if r == 0 else font(r - 1, k)
            _para_style(cell, hpt if r == 0 else pt, "Inter", color, align[k] if k < len(align) else "l",
                        bold=role in ("body_semibold", "body_bold"))      # Inter Bold: the Hub's subhead weight
            if not empty:
                back = c.bg_hex if fill is None else (fill if alpha is None else
                                                      mix(c.bg_hex if c.dark else "FFFFFF", fill, alpha / 100))
                pairs.add((color, back, hpt if r == 0 else pt, role == "body_semibold"))
            # a Cato Green hairline closes each group (the rule above the next group or total row);
            # sub-groups hang off quiet rules
            closes = hier and r < len(rows) and levels[r] in (0, 1)
            if r == 0:
                _cell_border(cell, s["text_muted"], 0.75)
            else:
                _cell_border(cell, s["brand"] if closes else s["rule"], 1.0 if closes else 0.5)
    el = c.record(Element(gf.shape_id, "Table", "table", L, top, CW, h, is_text_shape=False, is_graphic=True,
                          meta={"rows": len(rows) + 1, "cols": n_c, "size_pt": pt,
                                "cells": [{"color": a, "fill": b, "size_pt": z, "bold": bo} for a, b, z, bo in sorted(pairs)]}))
    el.container = panel.id
    frame_motion(m, kicker, head)
    m.add(panel, "float_up", "after", dur=550, offset=0.02, level="standard")
    m.add(el, "fade", "with", delay=150, dur=600, level="standard")
    if h > avail_h + 0.02:
        ctx.warnings.append(f"slide {ctx.slide_no}: table is {h:.2f}in tall for {avail_h:.2f}in - split it or drop the note")
    note = c.text(L, top + h + note_gap, CW, note_h, spec["note"], name="Table Note", size=10.5, min_size=10.5,
                  color=s["text_muted"], max_lines=2, line_spacing=1.05) if spec.get("note") else None
    m.add(note, "fade", "after", dur=400)
    if spec.get("ask"):
        ay = (top + h + note_gap + note.text_h if note is not None else top + h + 0.14) + 0.16
        size = 17.0
        while size > 13 and textfit.width_pt(plain(spec["ask"]), "body_semibold", size) / 72 + 0.9 > CW:
            size -= 0.5
        ask_w = min(CW, textfit.width_pt(plain(spec["ask"]), "body_semibold", size) / 72 + 0.9)
        ask = c.panel(L, ay, ask_w, 0.62, name="Ask", fill=s["accent"], radius=0.31,
                      text_xml=c.paragraphs_xml([spec["ask"]], size=size, color=c.ink(), font_role="body_semibold",
                                                align="ctr", line_spacing=1.0))
        ask.text, ask.size_pt, ask.color, ask.font_role = plain(spec["ask"]), size, c.ink(), "body_semibold"
        m.add(ask, "float_up", m.step, dur=600, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def _table_rows(cols: list, rows: list, widths: list[float], room: float) -> tuple[float, list[float]] | None:
    """Body size and row heights for the presentation table, measured with the brand fonts the way PowerPoint
    lays a cell out (wrapped lines x 1.2 x size, plus 0.06in margins): 16pt where it fits, down to 13pt.
    Short rows keep the even 0.68in rhythm; None when even 13pt would run past `room`."""
    from .. import textfit
    n_r = len(rows) + 1

    def need(txt, role, pt, w):
        n = len(textfit.wrap(str(txt), role, pt, (w - 0.24) * 72 - 1))      # cells show their text as written
        return textfit.text_height_pt(n, role, pt) / 72 + 0.12

    for pt in (16.0, 15.0, 14.0, 13.0):
        hs = [max(need(t, "body_semibold", 13, w) for t, w in zip(cols, widths))]
        hs += [max(need(r[k] if k < len(r) else "", "body_semibold" if k == 0 else "body", pt, w)
                   for k, w in enumerate(widths)) for r in rows]
        even = min(room, 0.68 * n_r) / n_r
        if max(hs) <= even:
            return pt, [even] * n_r
        if sum(hs) <= room:
            # rows keep their measured height and share the spare room as air (up to 0.2in each)
            return pt, [x + min(0.2, (room - sum(hs)) / n_r) for x in hs]
    return None


def table(spec: dict, ctx: Ctx):
    if _is_dense(spec):
        return dense_table(spec, ctx)
    cols, rows = spec["columns"], spec["rows"]
    if len(rows) > 7:
        ctx.warnings.append(f"slide {ctx.slide_no}: table has {len(rows)} rows; showing 7 - move detail to an appendix")
        rows = rows[:7]
    n_r, n_c = len(rows) + 1, len(cols)
    widths = spec.get("widths")
    ws = [CW * wv / sum(widths) for wv in widths] if widths else [CW / n_c] * n_c
    # a note and an ask each need their own room above the source line, and the panel's edge must end clear of
    # the source itself (a full seven-row table's frame ran along the source words)
    room = 4.1 - (0.7 if spec.get("note") else 0) - (0.9 if spec.get("ask") else 0) - (0.16 if spec.get("source") else 0)
    sized = _table_rows(cols, rows, ws, room)
    if sized is None:
        # sentences that will not fit at 13pt: the compact report table sizes itself down to 10.5pt, keeping these
        # column widths (its own fitting would squeeze one sentence column to its floor)
        ctx.warnings.append(f"slide {ctx.slide_no}: table text does not fit at 13pt; set as a compact table")
        return dense_table({**spec, "rows": rows, "density": "compact", "widths": ws}, ctx)
    body_pt, heights = sized
    h = sum(heights)
    rec = ctx.deck.add("table", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    # the table sits on a panel in the look's material (drawn first, so it is behind the grid)
    panel = c.panel(L - 0.18, 2.3 - 0.14, CW + 0.36, h + 0.28, name="Table Panel")
    gf = c.slide.shapes.add_table(n_r, n_c, Emu(emu(L)), Emu(emu(2.3)), Emu(emu(CW)), Emu(emu(h)))
    gf.name = "Table"
    tbl = gf.table
    tbl.first_row = True
    tbl.horz_banding = False
    tbl._tbl.tblPr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}tableStyleId").text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    hl = spec.get("highlight_column")
    pairs = set()                                  # (text, fill) per cell kind, for contrast QA (cells are not elements)
    for i, wv in enumerate(ws):
        tbl.columns[i].width = Emu(emu(wv))
    for r in range(n_r):
        tbl.rows[r].height = Emu(emu(heights[r]))
        for k in range(n_c):
            cell = tbl.cell(r, k)
            txt = cols[k] if r == 0 else str(rows[r - 1][k] if k < len(rows[r - 1]) else "")
            cell.text = txt
            cell.margin_left = cell.margin_right = Emu(emu(0.12))
            cell.margin_top = cell.margin_bottom = Emu(emu(0.06))
            is_hl = hl is not None and k + 1 == hl
            fill = c.s["brand"] if (is_hl and r == 0) else (c.s["panel_line"] if r == 0 else (c.s["brand"] if is_hl else None))
            alpha = None if r == 0 else 30
            _cell_fill(cell, fill, alpha=alpha)
            # the highlighted header takes the ink for its own green (Highlight Green on Cato Green fails, and on white
            # the deeper accent vanished into it); other headers in the secondary text colour (muted grey on the grey
            # header fell to 3.5:1)
            ink = c.ink(fill) if (r == 0 and is_hl) else (c.s["text_secondary"] if r == 0 else
                                                          (c.s["text"] if (k == 0 or is_hl) else c.s["text_secondary"]))
            # the end mark takes the run size too, or an empty cell grows its row to PowerPoint's 18pt default
            _para_style(cell, body_pt if r else 13, "Inter", ink, "l", bold=r == 0 or k == 0)   # Inter Bold: the Hub's subhead weight
            back = c.bg_hex if fill is None else (fill if alpha is None else mix(c.bg_hex if c.dark else "FFFFFF", fill, alpha / 100))
            pairs.add((ink, back, body_pt if r else 13, r == 0 or k == 0))
            cell.vertical_anchor = 3  # middle
            _cell_border(cell, c.s["rule"], 0.75)
    el = c.record(Element(gf.shape_id, "Table", "table", L, 2.3, CW, h, is_text_shape=False, is_graphic=True,
                          meta={"rows": n_r, "cols": n_c, "size_pt": body_pt,
                                "cells": [{"color": a, "fill": b, "size_pt": z, "bold": bo} for a, b, z, bo in sorted(pairs)]}))
    el.container = panel.id
    frame_motion(m, kicker, head)
    m.add(panel, "float_up", "after", dur=550, offset=0.02, level="standard")
    m.add(el, "fade", "with", delay=150, dur=600, level="standard")
    note = c.text(L, 2.3 + h + 0.22, CW, 0.6, spec["note"], name="Table Note", size=14, color=c.s["text_secondary"],
                  max_lines=2) if spec.get("note") else None
    m.add(note, "fade", "after", dur=400)
    if spec.get("ask"):
        # the next step as a lit bar under the table (cta's ask, sized to its sentence)
        from .. import textfit
        from ..canvas import plain
        ay = 2.3 + h + 0.28 + ((note.text_h + 0.2) if note is not None else 0) + 0.12
        size = 17.0
        while size > 13 and textfit.width_pt(plain(spec["ask"]), "body_semibold", size) / 72 + 0.9 > CW:
            size -= 0.5
        ask_w = min(CW, textfit.width_pt(plain(spec["ask"]), "body_semibold", size) / 72 + 0.9)
        ask = c.panel(L, ay, ask_w, 0.62, name="Ask", fill=c.s["accent"], radius=0.31,
                      text_xml=c.paragraphs_xml([spec["ask"]], size=size, color=c.ink(), font_role="body_semibold",
                                                align="ctr", line_spacing=1.0))
        ask.text, ask.size_pt, ask.color, ask.font_role = plain(spec["ask"]), size, c.ink(), "body_semibold"
        m.add(ask, "float_up", m.step, dur=600, level="subtle")
    source_line(rec, spec.get("source"))
    return rec
