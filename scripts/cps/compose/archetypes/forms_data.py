"""Plug-in forms for data slides (1.26): tables drawn as native shapes, so their rows can build and their marks can
light, and two more ways to set a row of numbers.

table      ledger     each row a slim card in the look's material; a highlighted column stands as one lit plate over them
           scorecard  yes / partial / no cells drawn as marks (a lit disc, a half disc, a hollow ring) with a legend
           records    each row a card: its first cell the name, the other columns labelled fields
           columns    each compared column a card, the highlighted one lifted and lit (a comparison table)
stat_row   band       the numbers on one wide plate, lit hairlines between them
           rows       each number on its own line, the label beside it, hairlines between

Every form is dealt only where it holds the content (`fits`), is drawn with shaded fills in the look's material and
passes the same QA as the original in all fourteen looks (`python -m cps.formcheck table stat_row`).
"""
from __future__ import annotations

from .. import fx, textfit
from ..canvas import plain
from .base import BOTTOM, CW, L, R, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
HEAD_Y, ROWS_Y = 2.2, 2.56          # column labels, first row
FLOOR = 6.3                         # rows end here (the source line is below)
CARDS_Y = 2.4                       # field cards start here


def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text: str, role: str, pt: float) -> float:
    return textfit.width_pt(plain(str(text)), role, pt) / 72


def _grid(spec: dict):
    cols = [str(x) for x in spec.get("columns") or []]
    rows = spec.get("rows") or []
    if not cols or not rows or any(not isinstance(r, (list, tuple)) for r in rows):
        return None
    return cols, [[("" if v is None else str(v)) for v in list(r)[:len(cols)]] + [""] * (len(cols) - len(r)) for r in rows]


def _plain_table(spec: dict) -> bool:
    return _grid(spec) is not None and spec.get("density") != "compact" and not spec.get("ask")


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _words(spec: dict) -> int:
    g = _grid(spec)
    return sum(len(plain(v).split()) for r in g[1] for v in r) if g else 0


def _cell(c, *a, **kw):
    """A table cell set as text: marked tabular, so the density check treats it as it treats a native table's cells."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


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


def _note(c, m, spec: dict, y: float, w: float = CW):
    if not spec.get("note"):
        return None
    note = c.text(L, y, w, 0.56, spec["note"], name="Table Note", size=14, min_size=12, color=c.s["text_secondary"], max_lines=2)
    m.add(note, "fade", "after", dur=400)
    return note


# ================================================================== table: ledger
def _ledger_plan(spec: dict):
    if not _plain_table(spec):
        return None
    cols, rows = _grid(spec)
    n_c, n_r = len(cols), len(rows)
    if not (2 <= n_c <= 5 and 2 <= n_r <= 6) or _words(spec) > 90:
        return None                                   # a wordy table stays a grid, which sets itself compact
    pad, gap = 0.3, 0.1
    inner = CW - 2 * pad
    widths = spec.get("widths") if isinstance(spec.get("widths"), list) and len(spec["widths"]) == n_c else None
    ws = [inner * w / sum(widths) for w in widths] if widths else \
        [inner * 1.3 / (n_c + 0.3)] + [inner / (n_c + 0.3)] * (n_c - 1)
    room = FLOOR - ROWS_Y - (0.66 if spec.get("note") else 0)
    # two or three rows are set larger, on taller cards: at the size of six they floated in the top of the slide (1.26)
    for pt, low in (((18, 0.86), (17, 0.8), (16, 0.72)) if n_r <= 3 else ()) + ((15, 0.58), (14, 0.58), (13, 0.58), (12, 0.58)):
        hs = []
        for r in rows:
            tall = max(_h(v, "body_semibold" if k == 0 else "body", pt if k == 0 else pt - 1, ws[k] - 0.22) for k, v in enumerate(r))
            hs.append(max(low, tall + 0.3))
        deep = max(_h(v, "body", pt - 1, ws[k] - 0.22) for r in rows for k, v in enumerate(r) if k)
        if low > 0.58:
            gap = 0.14
        else:
            gap = 0.1
        if sum(hs) + gap * (n_r - 1) <= room and deep <= 3.4 * (pt - 1) * 1.15 / 72:
            return {"cols": cols, "rows": rows, "ws": ws, "hs": hs, "pt": pt, "pad": pad, "gap": gap}
    return None


@form("table", "ledger", fits=lambda s: _ledger_plan(s) is not None)
def table_ledger(spec: dict, ctx: Ctx):
    """Each row a slim card in the look's material, the column labels small above them. A highlighted column stands
    as one lit plate over every row, taller than the rows, so the eye reads down it. Rows build one after another."""
    from .signature import feature_panel
    plan = _ledger_plan(spec)
    if plan is None:
        return hand_back("table", spec, ctx, "table 'ledger' holds 2-6 rows of short cells in 2-5 columns; drawn as a grid")
    rec = ctx.deck.add("table", "Title Only")
    rec.meta["variant"] = "ledger"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    cols, rows, ws, hs, pt, pad, gap = (plan[k] for k in ("cols", "rows", "ws", "hs", "pt", "pad", "gap"))
    n_c = len(cols)
    hl = spec.get("highlight_column")
    hl = hl - 1 if isinstance(hl, int) and 2 <= hl <= n_c else None
    xs = [L + pad + sum(ws[:k]) for k in range(n_c)]
    total = sum(hs) + gap * (len(rows) - 1)
    y0 = ROWS_Y + max(0.0, (FLOOR - (0.66 if spec.get("note") else 0) - ROWS_Y - total) / 2 - 0.25)
    labels = []
    for k, name in enumerate(cols):
        if k == hl:
            labels.append(None)
            continue
        labels.append(c.text(xs[k], y0 - 0.36, ws[k] - 0.2, 0.26, name.upper(), name=f"Column {k + 1} Label", size=10.5,
                             font_role="body_semibold", color=c.s["text_muted"] if k else c.accent_text, spacing=1.2,
                             max_lines=1, min_size=10.5, autofit=False, balance=False))
    made, y = [], y0
    for i, r in enumerate(rows):
        # under a highlighted column the rows are a layer the lit plate crosses on purpose
        card = c.panel(L, y, CW, hs[i], name=f"Row {i + 1}", **({"overlap_ok": True} if hl is not None else {}))
        cells = []
        for k, v in enumerate(r):
            if k == hl or not v:
                continue
            cells.append(_cell(c, xs[k], y + 0.06, ws[k] - 0.22, hs[i] - 0.12, v, name=f"Row {i + 1} Cell {k + 1}",
                                size=pt if k == 0 else pt - 1, min_size=10.5, font_role="body_semibold" if k == 0 else "body",
                                color=c.s["text"] if k == 0 else c.s["text_secondary"], anchor="ctr", container=card.id,
                                balance=False))
        made.append((card, cells))
        y += hs[i] + gap
    plate, plate_text = None, []
    if hl is not None:
        # the plate runs from its column's left gutter to the next column's (or to the rows' right edge, on the margin:
        # it used to run 0.07in past it, which read as a misalignment, not as a plate standing proud) (1.26)
        px = xs[hl] - 0.16
        pw = (xs[hl + 1] - 0.14 if hl + 1 < n_c else R) - px
        plate = feature_panel(c, px, y0 - 0.52, pw, total + 0.52 + 0.16, name="Highlight Column", overlap_ok=True)
        plate_text.append(c.text(px + 0.16, y0 - 0.38, pw - 0.32, 0.26, cols[hl].upper(), name=f"Column {hl + 1} Label", size=10.5,
                                 font_role="body_bold", color="FFFFFF", spacing=1.2, max_lines=1, min_size=10.5,
                                 autofit=False, balance=False, container=plate.id))
        y = y0
        for i, r in enumerate(rows):
            if r[hl]:
                plate_text.append(_cell(c, px + 0.16, y + 0.06, pw - 0.32, hs[i] - 0.12, r[hl], name=f"Row {i + 1} Cell {hl + 1}",
                                         size=pt, min_size=10.5, font_role="body_semibold", color="FFFFFF", anchor="ctr",
                                         container=plate.id, balance=False))
            y += hs[i] + gap
    m.stagger(labels, "fade", first="after", gap=60, dur=350)
    for i, (card, cells) in enumerate(made):
        m.add(card, "float_up", "after" if i == 0 else "with", delay=i * 110, dur=520, offset=0.02, level="subtle")
        for e in cells:
            m.add(e, "fade", "with", delay=i * 110 + 160, dur=380, level="subtle")
    if plate is not None:
        m.add(plate, "wipe", m.step, direction="top", dur=700, level="subtle")
        for j, e in enumerate(plate_text):
            m.add(e, "fade", "with", delay=250 + j * 70, dur=350, level="subtle")
    _note(c, m, spec, y0 + total + 0.24)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== table: scorecard
YES = {"yes", "y", "✓", "✔", "true", "full", "included", "●", "native", "built in", "built-in", "sim", "sí", "si", "oui", "ja"}
PART = {"partial", "partly", "limited", "some", "◐", "~", "add-on", "add on", "optional", "parcial", "partiel", "teilweise"}
NO = {"no", "n", "✗", "✕", "✘", "x", "none", "-", "–", "—", "false", "○", "não", "nao", "non", "nein"}


def _mark(v: str) -> str | None:
    t = plain(str(v)).strip().lower()
    return "yes" if t in YES else "part" if t in PART else "no" if t in NO else None


def _score_plan(spec: dict):
    if not _plain_table(spec):
        return None
    cols, rows = _grid(spec)
    n_c, n_r = len(cols), len(rows)
    if not (3 <= n_c <= 6 and 2 <= n_r <= 7):
        return None
    body = [v for r in rows for v in r[1:]]
    marks = sum(1 for v in body if _mark(v))
    if marks < 0.6 * len(body):
        return None
    lw = min(5.2, max(3.0, max(_one_line(r[0], "body_semibold", 15) for r in rows) + 0.3))
    cw = (CW - lw) / (n_c - 1)
    if any(_one_line(v, "body", 12) > cw - 0.2 for v in body if not _mark(v)):
        return None                                  # a cell that is a sentence, not a verdict
    if any(_h(r[0], "body_semibold", 15, lw - 0.2) > 2.1 * 15 * 1.15 / 72 for r in rows):
        return None
    return {"cols": cols, "rows": rows, "lw": lw, "cw": cw}


@form("table", "scorecard", fits=lambda s: _score_plan(s) is not None)
def table_scorecard(spec: dict, ctx: Ctx):
    """A table of verdicts: yes, partial and no are drawn as marks - a lit disc, a half disc, a hollow ring - so the
    pattern reads before a word does. A highlighted column gets a band of light; the legend uses the table's own words."""
    plan = _score_plan(spec)
    if plan is None:
        return hand_back("table", spec, ctx, "table 'scorecard' needs mostly yes / partial / no cells (2-7 rows, 3-6 columns); drawn as a grid")
    rec = ctx.deck.add("table", "Title Only")
    rec.meta["variant"] = "scorecard"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    cols, rows, lw, cw = plan["cols"], plan["rows"], plan["lw"], plan["cw"]
    n_c, n_r = len(cols), len(rows)
    hl = spec.get("highlight_column")
    hl = hl - 1 if isinstance(hl, int) and 2 <= hl <= n_c else None
    foot = 0.5                                           # the legend's line
    rh = min(0.74, max(0.5, (FLOOR - foot - ROWS_Y - 0.1) / n_r))
    y0 = ROWS_Y + 0.1 + max(0.0, (FLOOR - foot - ROWS_Y - 0.1 - rh * n_r) / 2 - 0.2)
    lit = _lit(c)
    cx = [L + lw + cw * (k - 0.5) for k in range(1, n_c)]
    band = None
    if hl is not None:
        band = c.shape("roundRect", cx[hl - 1] - cw / 2 + 0.06, y0 - 0.58, cw - 0.12, rh * n_r + 0.7, name="Highlight Column",
                       role="decor", overlap_ok=True, adj={"adj": int(min(50000, c.radius() / (cw - 0.12) * 100000))},
                       fill_raw=fx.linear([(c.s["brand"], 0, 46 if c.dark else 20), (c.s["brand"], 100, 16 if c.dark else 8)], 90),
                       line_raw=f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{lit}"><a:alpha val="45000"/></a:srgbClr></a:solidFill></a:ln>')
    heads = [c.text(L, y0 - 0.5, lw - 0.2, 0.42, cols[0].upper(), name="Column 1 Label", size=10.5, font_role="body_semibold",
                    color=c.s["text_muted"], spacing=1.2, max_lines=1, min_size=10.5, autofit=False, balance=False,
                    anchor="b")]
    for k in range(1, n_c):
        heads.append(c.text(cx[k - 1] - cw / 2 + 0.1, y0 - 0.5, cw - 0.2, 0.42, cols[k], name=f"Column {k + 1} Label",
                            size=13, min_size=10.5, font_role="body_semibold", align="ctr", anchor="b", max_lines=2,
                            color=c.accent_text if k == hl else c.s["text"], line_spacing=1.0, balance=False))
    d = min(0.3, rh * 0.48)
    seen: dict = {}
    made = []
    for i, r in enumerate(rows):
        y = y0 + i * rh
        rule = _hairline(c, L, y, CW, name=f"Row {i + 1} Rule") if i else None
        label = _cell(c, L, y + 0.04, lw - 0.2, rh - 0.08, r[0], name=f"Row {i + 1} Label", size=15, min_size=12,
                       font_role="body_semibold", anchor="ctr", max_lines=2, balance=False)
        marks = []
        for k in range(1, n_c):
            v, x, my = r[k], cx[k - 1], y + rh / 2
            kind = _mark(v)
            if kind:
                seen.setdefault(kind, plain(v).strip())
            alt = f"{plain(cols[k])}: {plain(v)}"
            if kind == "yes":
                marks.append(c.shape("ellipse", x - d / 2, my - d / 2, d, d, name=f"Row {i + 1} Mark {k + 1}", role="diagram",
                                     fill=lit, overlap_ok=True, descr=alt,
                                     effects_raw=fx.effects(fx.glow(lit, 5, 38)) if c.dark else None))
            elif kind == "part":
                ring = c.shape("donut", x - d / 2, my - d / 2, d, d, name=f"Row {i + 1} Mark {k + 1}", role="diagram", fill=lit,
                               adj={"adj": 9000}, overlap_ok=True, descr=alt)
                half = c.shape("pie", x - d / 2 + 0.035, my - d / 2 + 0.035, d - 0.07, d - 0.07, name=f"Row {i + 1} Half {k + 1}",
                               role="diagram", fill=lit, adj={"adj1": 5400000, "adj2": 16200000}, overlap_ok=True, container=ring.id)
                marks += [ring, half]
            elif kind == "no":
                marks.append(c.shape("donut", x - d / 2, my - d / 2, d, d, name=f"Row {i + 1} Mark {k + 1}", role="diagram",
                                     fill=c.s["text_muted"], alpha=70, adj={"adj": 9000}, overlap_ok=True, descr=alt))
            elif v:
                marks.append(_cell(c, x - cw / 2 + 0.1, y + 0.04, cw - 0.2, rh - 0.08, v, name=f"Row {i + 1} Cell {k + 1}", size=12,
                                    min_size=10.5, align="ctr", anchor="ctr", color=c.s["text_secondary"], max_lines=2,
                                    balance=False))
        made.append((rule, label, marks))
    # the legend, in the table's own words
    lx, ly, legend = L, y0 + rh * n_r + 0.2, []
    for kind in ("yes", "part", "no"):
        if kind not in seen:
            continue
        ld = 0.16
        if kind == "yes":
            legend.append(c.shape("ellipse", lx, ly + 0.04, ld, ld, name=f"Legend {kind}", role="decor", fill=lit, overlap_ok=True))
        else:
            legend.append(c.shape("donut", lx, ly + 0.04, ld, ld, name=f"Legend {kind}", role="decor", overlap_ok=True,
                                  fill=lit if kind == "part" else c.s["text_muted"], alpha=None if kind == "part" else 70,
                                  adj={"adj": 11000}))
            if kind == "part":
                legend.append(c.shape("pie", lx + 0.02, ly + 0.06, ld - 0.04, ld - 0.04, name="Legend part half", role="decor",
                                      fill=lit, adj={"adj1": 5400000, "adj2": 16200000}, overlap_ok=True))
        word = seen[kind] if len(seen[kind]) > 1 else {"yes": "Yes", "part": "Partial", "no": "No"}[kind]
        tw = _one_line(word, "body", 10.5) + 0.06
        legend.append(c.text(lx + ld + 0.08, ly, tw, 0.24, word, name=f"Legend {kind} Label", size=10.5, color=c.s["text_muted"],
                             fit=False, autofit=False, balance=False))
        lx += ld + 0.08 + tw + 0.3
    if spec.get("note"):
        nw = R - lx - 0.2
        if nw > 3.0:
            legend.append(c.text(lx + 0.2, ly, nw, 0.24, spec["note"], name="Table Note", size=10.5, min_size=10.5,
                                 color=c.s["text_secondary"], max_lines=1, align="r", balance=False))
    m.add(band, "wipe", "after", direction="top", dur=600)
    m.stagger(heads, "fade", first="after" if band is None else "with", gap=60, dur=350)
    for i, (rule, label, marks) in enumerate(made):
        m.add(rule, "wipe", "after" if i == 1 else "with", direction="left", delay=0 if i == 1 else i * 90, dur=450)
        m.add(label, "fade", "after" if i == 0 else "with", delay=i * 90, dur=380, level="subtle")
        for j, e in enumerate(marks):
            m.add(e, "zoom_fade" if not e.is_text_shape or e.role == "diagram" else "fade", "with", delay=i * 90 + 140 + j * 45,
                  dur=360, scale_from=0.4, level="subtle")
    m.stagger(legend, "fade", first="after", gap=40, dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== table: records and columns (field cards)
def _cards_plan(cards: list[dict], pt_title: float = 22):
    """The room a set of field cards needs. Fields are set inline (label left, value right, one line each) when every
    value is a word or two, else stacked (a small label over its value)."""
    n = len(cards)
    gap, pad = 0.26, 0.3
    cw = (CW - gap * (n - 1)) / n
    iw = cw - 2 * pad
    room = FLOOR - CARDS_Y
    th = max(_h(cd["title"], "headline", pt_title, iw, 1.0) for cd in cards)
    if th > 2.1 * pt_title / 72:
        return None
    k_max = max(len(cd["fields"]) for cd in cards)
    head = pad + 0.26 + th + 0.34                     # index, title, rule
    for pt in (15, 14, 13, 12):
        vals = [v or "-" for cd in cards for _, v in cd["fields"]]
        inline = all(_one_line(v, "body_semibold", pt) <= iw * 0.36 for v in vals)
        fh = []
        for j in range(k_max):
            col = [cd["fields"][j] for cd in cards if j < len(cd["fields"])]
            if inline:
                lab = max(_h(lb, "body", pt - 1, iw * 0.6) for lb, _ in col)
                if lab > 2.2 * (pt - 1) * 1.15 / 72:
                    fh = None
                    break
                fh.append(max(0.42, lab + 0.2))
            else:
                val = max(_h(v or "-", "body", pt, iw) for _, v in col)
                if val > 3.3 * pt * 1.15 / 72:
                    fh = None
                    break
                fh.append(0.23 + val + 0.13)
        if fh and head + sum(fh) + pad - 0.1 <= room:
            return {"cw": cw, "gap": gap, "pad": pad, "th": th, "fh": fh, "pt": pt, "inline": inline,
                    "ch": head + sum(fh) + pad - 0.1}
    return None


def _field_cards(rec, spec: dict, ctx: Ctx, cards: list[dict], plan: dict):
    from .signature import feature_panel
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    cw, gap, pad, th, fh, pt, inline, ch = (plan[k] for k in ("cw", "gap", "pad", "th", "fh", "pt", "inline", "ch"))
    top = CARDS_Y + max(0.0, (FLOOR - CARDS_Y - ch) / 2 - 0.2)
    iw = cw - 2 * pad
    made = []
    for i, cd in enumerate(cards):
        x = L + i * (cw + gap)
        lit = bool(cd.get("lit"))
        card = feature_panel(c, x, top - 0.16, cw, ch + 0.32, name=f"Card {i + 1}") if lit else \
            c.panel(x, top, cw, ch, name=f"Card {i + 1}")
        on = {"container": card.id}
        ink, sec, cap = ("FFFFFF", "FFFFFF", "FFFFFF") if lit else (c.s["text"], c.s["text_secondary"], _caption(c, card.fill))
        tone = "FFFFFF" if lit else _lit(c)
        els = [c.text(x + pad, top + pad - 0.04, iw, 0.24, f"{i + 1:02d}", name=f"Card {i + 1} Index", size=10.5,
                      font_role="body_semibold", color="FFFFFF" if lit else c.accent_text, spacing=1.6, fit=False,
                      autofit=False, **on)]
        els.append(c.text(x + pad, top + pad + 0.24, iw, th + 0.04, cd["title"], name=f"Card {i + 1} Title", size=22,
                          min_size=16, font_role="headline", color=ink, max_lines=2, line_spacing=1.0, balance=False, **on))
        ry = top + pad + 0.26 + th + 0.14
        rule = c.shape("rect", x + pad, ry, iw, 0.022, name=f"Card {i + 1} Rule", role="decor", overlap_ok=True,
                       fill_raw=fx.linear([(tone, 0, 90), (tone, 100, 0)], 0), line_raw=NOLINE, container=card.id)
        y = ry + 0.2
        ticks = []
        for j, (label, value) in enumerate(cd["fields"]):
            if inline:
                els.append(_cell(c, x + pad, y, iw * 0.6, fh[j] - 0.1, label, name=f"Card {i + 1} Field {j + 1} Label", size=pt - 1,
                                  min_size=10.5, color=ink if lit else sec, anchor="ctr", max_lines=2, balance=False, **on))
                els.append(_cell(c, x + pad + iw * 0.62, y, iw * 0.38, fh[j] - 0.1, value or "-", name=f"Card {i + 1} Field {j + 1}",
                                  size=pt, min_size=10.5, font_role="body_semibold", color=ink, align="r", anchor="ctr",
                                  max_lines=1, autofit=False, balance=False, **on))
                if j < len(cd["fields"]) - 1:
                    ticks.append(c.shape("rect", x + pad, y + fh[j] - 0.06, iw, 0.012, name=f"Card {i + 1} Field {j + 1} Rule",
                                         role="decor", overlap_ok=True, line_raw=NOLINE, container=card.id,
                                         fill_raw=fx.linear([(tone, 0, 30), (tone, 100, 8)], 0)))
            else:
                els.append(_cell(c, x + pad, y, iw, 0.22, plain(label).upper(), name=f"Card {i + 1} Field {j + 1} Label",
                                  size=10.5, font_role="body_semibold", color=cap, spacing=1.1, max_lines=1, min_size=10.5,
                                  autofit=False, balance=False, **on))
                els.append(_cell(c, x + pad, y + 0.23, iw, fh[j] - 0.23 - 0.09, value or "-", name=f"Card {i + 1} Field {j + 1}",
                                  size=pt, min_size=10.5, color=ink if lit else sec, balance=False, **on))
            y += fh[j]
        made.append((card, rule, els, ticks, lit))
    order = [k for k, x in enumerate(made) if not x[4]] + [k for k, x in enumerate(made) if x[4]]
    for n_, k in enumerate(order):
        card, rule, els, ticks, lit = made[k]
        trig = m.step if (lit and ctx.trigger == "click") else ("after" if n_ == 0 or lit else "with")
        dl = n_ * 130 if trig == "with" else 0
        m.add(card, "zoom_fade" if lit else "float_up", trig, delay=dl, dur=650 if lit else 520, scale_from=0.94, offset=0.025,
              level="subtle")
        m.add(rule, "wipe", "with", delay=dl + 240, dur=450, direction="left")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 160 + j * 45, dur=360, level="subtle")
        for j, e in enumerate(ticks):
            m.add(e, "fade", "with", delay=dl + 300 + j * 60, dur=300)
    source_line(rec, spec.get("source"))
    return rec


def _records(spec: dict):
    if not _plain_table(spec) or spec.get("highlight_column") or spec.get("note"):
        return None
    cols, rows = _grid(spec)
    if not (2 <= len(rows) <= 4 and 2 <= len(cols) <= 5):
        return None
    cards = [{"title": r[0], "fields": [(cols[k], r[k]) for k in range(1, len(cols))]} for r in rows]
    if any(not cd["title"] for cd in cards) or _words(spec) > 80:
        return None
    plan = _cards_plan(cards)
    return (cards, plan) if plan else None


@form("table", "records", fits=lambda s: _records(s) is not None)
def table_records(spec: dict, ctx: Ctx):
    """Each row a card: its first cell is the card's name and every other column a labelled field under it. For a
    table of two to four things with a few facts each - owners and dates, sites and links, phases and outcomes."""
    got = _records(spec)
    if got is None:
        return hand_back("table", spec, ctx, "table 'records' holds 2-4 rows of short cells; drawn as a grid")
    rec = ctx.deck.add("table", "Title Only")
    rec.meta["variant"] = "records"
    return _field_cards(rec, spec, ctx, *got)


def _columns(spec: dict):
    if not _plain_table(spec) or spec.get("note"):
        return None
    cols, rows = _grid(spec)
    hl = spec.get("highlight_column")
    if not (isinstance(hl, int) and 2 <= hl <= len(cols)) or not (3 <= len(cols) <= 5 and 2 <= len(rows) <= 5):
        return None
    cards = [{"title": cols[k], "lit": k + 1 == hl, "fields": [(r[0], r[k]) for r in rows]} for k in range(1, len(cols))]
    if _words(spec) > 70:
        return None
    plan = _cards_plan(cards)
    return (cards, plan) if plan else None


@form("table", "columns", fits=lambda s: _columns(s) is not None)
def table_columns(spec: dict, ctx: Ctx):
    """A comparison table turned on its side: each compared column a card, the rows its labelled fields, the
    highlighted column lifted and lit. The others arrive first; the highlighted one lands last."""
    got = _columns(spec)
    if got is None:
        return hand_back("table", spec, ctx, "table 'columns' needs a highlight_column, 2-4 compared columns and up to 5 rows of short cells; drawn as a grid")
    rec = ctx.deck.add("table", "Title Only")
    rec.meta["variant"] = "columns"
    return _field_cards(rec, spec, ctx, *got)


# ================================================================== stat_row: band and rows
def _stats(spec: dict) -> list[dict]:
    return [s for s in (spec.get("stats") or []) if isinstance(s, dict) and s.get("value") is not None][:4]


def _band_fits(spec: dict) -> bool:
    st = _stats(spec)
    if not 2 <= len(st) <= 4:
        return False
    cw = (CW - 0.6) / len(st)
    return all(textfit.fit(plain(str(s["value"])), "headline", (cw - 0.6) * 72, 1.4 * 72, 72, 34, 0.9, max_lines=1).fits and
               _h(s.get("label", ""), "body", 15, cw - 0.6) <= 3.2 * 15 * 1.15 / 72 for s in st)


@form("stat_row", "band", original="cards", fits=_band_fits)
def stat_row_band(spec: dict, ctx: Ctx):
    """The numbers on one wide plate in the look's material, hairlines of light between them: a set read as one line.
    A `highlight` stat is set in the accent over a lit bar. Values count in left to right."""
    rec = ctx.deck.add("stat_row", "Title Only")
    rec.meta["variant"] = "band"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    st = _stats(spec)
    n = len(st)
    pad = 0.3
    cw = (CW - 2 * pad) / n
    size = min(textfit.fit(plain(str(s["value"])), "headline", (cw - 0.6) * 72, 1.4 * 72, spec.get("size", 72), 34, 0.9,
                           max_lines=1).pt for s in st)
    vh = textfit.text_height_pt(1, "headline", size, 0.9) / 72 + 0.06
    lab_h = max(_h(s.get("label", ""), "body", 15, cw - 0.6) for s in st)
    notes = any(s.get("source") for s in st)
    ph = 0.5 + vh + 0.34 + lab_h + (0.42 if notes else 0) + 0.46
    top = 2.3 + max(0.0, (FLOOR - 2.3 - ph) / 2 - 0.15)
    plate = c.panel(L, top, CW, ph, name="Stat Band")
    lit = _lit(c)
    made = []
    for i, s in enumerate(st):
        x = L + pad + i * cw
        hot = bool(s.get("highlight"))
        div = _hairline(c, x, top + 0.4, 0, name=f"Stat {i + 1} Divider", vertical=True, length=ph - 0.8, alpha=70) if i else None
        if div is not None:
            div.container = plate.id
        v = c.text(x + 0.3, top + 0.5, cw - 0.6, vh, str(s["value"]), name=f"Stat {i + 1} Value", size=size, min_size=size,
                   font_role="headline", color=c.accent_text if hot else None, number=not hot, max_lines=1, line_spacing=0.9,
                   autofit=False, balance=False, container=plate.id)
        bar = c.shape("rect", x + 0.3, top + 0.5 + vh + 0.1, 0.9 if hot else 0.42, 0.045, name=f"Stat {i + 1} Bar", role="decor",
                      overlap_ok=True, container=plate.id, line_raw=NOLINE,
                      fill_raw=fx.linear([(lit, 0, None), (c.s["brand"], 100, 40)], 0),
                      effects_raw=fx.effects(fx.glow(lit, 4, 35)) if (hot and c.dark) else None)
        lab = c.text(x + 0.3, top + 0.5 + vh + 0.3, cw - 0.6, lab_h + 0.04, s.get("label", ""), name=f"Stat {i + 1} Label", size=15,
                     min_size=12, color=c.s["text_secondary"], balance=False, container=plate.id)
        # on a dark look the band is glass, and it renders lighter than the slide behind it: the muted grey of a small
        # source line fell to 4.0:1 on the pine surfaces (Contour, Relief) when PowerPoint drew it (1.26)
        src = c.text(x + 0.3, top + ph - 0.62, cw - 0.6, 0.24, s["source"], name=f"Stat {i + 1} Source", size=10.5, min_size=10.5,
                     color=c.s["text_secondary"] if c.dark else _caption(c, plate.fill), max_lines=1, autofit=False,
                     balance=False, container=plate.id) if s.get("source") else None
        made.append((div, v, bar, lab, src))
    m.add(plate, "float_up", "after", dur=600, offset=0.02, level="subtle")
    for i, (div, v, bar, lab, src) in enumerate(made):
        dl = 200 + i * 220
        m.add(div, "wipe", "with", direction="top", delay=dl - 80, dur=500)
        m.add(v, "zoom_fade", "with", delay=dl, dur=600, scale_from=0.85, level="subtle")
        m.add(bar, "wipe", "with", direction="left", delay=dl + 250, dur=450)
        m.add(lab, "fade", "with", delay=dl + 200, dur=420, level="subtle")
        m.add(src, "fade", "with", delay=dl + 320, dur=350)
    source_line(rec, spec.get("source"))
    return rec


def _rows_plan(spec: dict):
    """The rows' sizes, or None when a value or a label will not fit. Two numbers are set larger than three or four:
    at one size for all, a pair filled a third of the slide (1.26)."""
    st = _stats(spec)
    if not 2 <= len(st) <= 4:
        return None
    n = len(st)
    for rh_max, vw_max, v_hi, l_pt in (((1.7, 4.6, 84, 20), (1.5, 4.2, 72, 18)) if n == 2 else ()) + ((1.25, 3.5, 60, 17),):
        rh = min(rh_max, (FLOOR - 2.35) / n)
        fits = [textfit.fit(plain(str(s["value"])), "headline", vw_max * 72, (rh - 0.2) * 72, spec.get("size", v_hi), 30, 0.9,
                            max_lines=1) for s in st]
        if not all(f.fits for f in fits):
            continue
        size = min(f.pt for f in fits)
        # the value column is as wide as its widest number, so the numbers start at the margin, under the headline
        vw = min(vw_max, max(2.0, max(_one_line(str(s["value"]), "headline", size) for s in st) + 0.12))
        lw = CW - vw - 0.95
        lhs = [_h(s.get("label", ""), "body", l_pt, lw) for s in st]
        if all(lh <= min(rh - 0.2 - (0.3 if s.get("source") else 0.0), 2.2 * l_pt * 1.15 / 72) for lh, s in zip(lhs, st)):
            return {"st": st, "n": n, "rh": rh, "size": size, "vw": vw, "lw": lw, "l_pt": l_pt, "lhs": lhs}
    return None


def _rows_fits(spec: dict) -> bool:
    return _rows_plan(spec) is not None


@form("stat_row", "rows", original="cards", fits=_rows_fits)
def stat_row_rows(spec: dict, ctx: Ctx):
    """Each number on its own line: the value set large at the left, a small Ring between, the label beside it at
    reading size - for numbers whose labels are sentences. Hairlines part the rows; a `highlight` row is lit."""
    rec = ctx.deck.add("stat_row", "Title Only")
    rec.meta["variant"] = "rows"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    plan = _rows_plan(spec)
    st, n, rh, size, vw, lw, l_pt = (plan[k] for k in ("st", "n", "rh", "size", "vw", "lw", "l_pt"))
    top = 2.35 + max(0.0, (FLOOR - 2.35 - rh * n) / 2 - 0.15)
    lit = _lit(c)
    tx = L + vw + 0.95
    made = []
    for i, s in enumerate(st):
        y = top + i * rh
        hot = bool(s.get("highlight"))
        rule = _hairline(c, L, y, CW, name=f"Stat {i + 1} Rule") if i else None
        v = c.text(L, y + 0.1, vw, rh - 0.2, str(s["value"]), name=f"Stat {i + 1} Value", size=size, min_size=size,
                   font_role="headline", color=c.accent_text if hot else None, number=not hot, max_lines=1, line_spacing=0.9,
                   anchor="ctr", align="r", autofit=False, balance=False)
        ring = c.ring(L + vw + 0.45, y + rh / 2, 0.26, name=f"Stat {i + 1} Ring", color=lit if hot else c.s["brand"],
                      thickness=0.2, role="diagram",
                      effects_raw=fx.effects(fx.glow(lit, 6, 40)) if (hot and c.dark) else None)[0]
        has_src = bool(s.get("source"))
        # the label and its source stand as one block on the middle of the row, level with the number and the Ring;
        # the label used to sit on the foot of a shortened box and the pair dropped below the number's centre (1.26)
        lh = plan["lhs"][i]
        by = y + (rh - lh - (0.29 if has_src else 0.0)) / 2
        lab = c.text(tx, by, lw, lh + 0.04, s.get("label", ""), name=f"Stat {i + 1} Label", size=l_pt, min_size=l_pt,
                     color=c.s["text"] if hot else c.s["text_secondary"], max_lines=2, balance=False)
        src = c.text(tx, by + lh + 0.07, lw, 0.24, s["source"], name=f"Stat {i + 1} Source", size=10.5, min_size=10.5,
                     color=c.s["text_muted"], max_lines=1, autofit=False, balance=False) if has_src else None
        made.append((rule, v, ring, lab, src))
    for i, (rule, v, ring, lab, src) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 260
        m.add(v, "float_up", trig, delay=dl, dur=560, offset=0.02, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl, dur=500)
        m.add(ring, "zoom_fade", "with", delay=dl + 160, dur=420, scale_from=0.4)
        m.add(lab, "fade", "with", delay=dl + 220, dur=420, level="subtle")
        m.add(src, "fade", "with", delay=dl + 320, dur=350)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_COMPARE = {"headline": "One platform does what *three tools* did", "kicker": "How they compare",
            "columns": ["What you need", "Point products", "Cato"], "highlight_column": 3,
            "rows": [["Sites online in a day", "Weeks of shipping and staging", "A socket and a policy"],
                     ["One policy for users and sites", "Three consoles to keep in step", "One rule base"],
                     ["Threat prevention on every flow", "Only where the box sits", "At every PoP"],
                     ["A single bill", "Renewals on three calendars", "One subscription"]],
            "source": "Sample content for the form check"}
_SCORE = {"headline": "Where each option *covers* the requirement", "columns": ["Requirement", "Today", "Option A", "Cato"],
          "highlight_column": 4,
          "rows": [["Private access without a VPN", "No", "Yes", "Yes"], ["Inline DLP for SaaS", "Partial", "Partial", "Yes"],
                   ["Global private backbone", "No", "No", "Yes"], ["One management console", "No", "Partial", "Yes"],
                   ["Managed last-mile monitoring", "Partial", "No", "Yes"]]}
_RECORDS = {"headline": "Three sites go live *before the quarter ends*", "columns": ["Site", "Owner", "Cutover", "Link"],
            "rows": [["Rotterdam", "Network team", "Week 2", "Dual fibre, 1 Gbps"],
                     ["Lyon", "Regional IT", "Week 4", "Fibre and 5G backup"],
                     ["Austin", "Network team", "Week 6", "Fibre, 500 Mbps"]]}
_STATS = {"headline": "The pilot paid back *inside the quarter*",
          "stats": [{"value": "38%", "label": "less spent on circuits across the pilot sites"},
                    {"value": "11 min", "label": "to bring a new site online", "highlight": True},
                    {"value": "4", "label": "consoles retired"}]}
SAMPLES = {
    ("table", "ledger"): [_COMPARE, {**_RECORDS, "headline": "Who does what, *and when*"},
                          {"headline": "A short table with a *note*", "columns": ["Item", "Before", "After"],
                           "rows": [["Sites", "42", "42"], ["Vendors", "5", "1"]], "note": "Counts as of the last review."}],
    ("table", "scorecard"): [_SCORE, {**_SCORE, "highlight_column": None, "note": "Assessed against the published feature lists."}],
    ("table", "records"): [_RECORDS, {**_RECORDS, "rows": _RECORDS["rows"][:2]}],
    ("table", "columns"): [_COMPARE, {"headline": "Three ways to *cover it*", "columns": ["", "Today", "Option A", "Cato"],
                                      "highlight_column": 4, "rows": [["VPN-free access", "No", "Yes", "Yes"],
                                                                      ["Inline DLP", "Partial", "Partial", "Yes"],
                                                                      ["Private backbone", "No", "No", "Yes"],
                                                                      ["Consoles", "Five", "Two", "One"]]}],
    "stat_row": [_STATS, {"headline": "Two numbers the board *asked for*",
                          "stats": [{"value": "$1.2M", "label": "saved in year one", "source": "Finance model, FY26"},
                                    {"value": "9 of 9", "label": "pilot sites live on the planned night", "source": "Pilot report"}],
                          "source": "Sample content for the form check"}],
}
