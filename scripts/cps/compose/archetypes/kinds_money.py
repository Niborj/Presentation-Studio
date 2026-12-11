"""Plug-in kinds for the money slides (2.0): what a customer can buy, what it costs in total, what is in the order and
what is promised.

plans        columns  plan columns on one sheet, a price plate at the head of each and the included lines ticked
                      beneath; the recommended plan stands proud of the sheet, lit
             ladder   plans that build on each other as rising steps: each plan a card with its price and what it
                      adds, standing on a band that says "everything in" the plan below and runs on under every higher one
tco          stacks   a stacked column per scenario with its parts labelled beside it; the gap between the totals
                      rises as a dashed step beside the cheaper column and is named
             bars     a horizontal stacked bar per scenario on one scale, a shared legend, the saving drawn as a ghost
                      and called out at the right
bom          receipt  an itemised receipt on one paper-like card: items and their notes, dotted leaders to the
                      quantities on a perforated stub, the total at the foot
             shelf    the items as tiles standing on shelves, a quantity badge on each
commitments  seals    each commitment a medallion built from the Ring, pinned to the top edge of the plate that carries
                      the promises
             rows     a ledger: the number large at the left, the promise beside it, what happens if it is missed on a
                      panel at the right

Every layout plans before it draws: one function measures the content and returns the geometry, `fits` asks whether
a plan exists, and the layout draws the plan. A kind's own layout (columns, stacks, receipt, seals) holds anything
inside the kind's limits; its second layout hands back what it cannot hold.

Prices, included lines, receipt lines and chart labels are marked tabular, as the cells of a table drawn in shapes
are (`forms_data._cell`): the density check counts the prose around them, not the figures.
"""
from __future__ import annotations

from .. import fx, living, textfit
from ..canvas import plain
from ..glyphs import Pen, stroke
from .base import BOTTOM, CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"
TOP = 2.2                            # content starts here, under a headline of up to two lines


# ================================================================== shared pieces
def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _n_lines(text: str, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72))


def _broken(text: str, role: str, pt: float, w: float) -> bool:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72).broken_word


def _lh(n: int, role: str, pt: float, ls: float = 1.15) -> float:
    return textfit.text_height_pt(n, role, pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _floor(spec: dict) -> float:
    """Where content ends: a little higher when a source line sits under it."""
    return 6.3 if spec.get("source") else BOTTOM - 0.05


def _cell(c, *a, **kw):
    """A figure or label set as text: marked tabular, as a native table's cells are."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _edge(color: str, alpha: int = 55, width_pt: float = 0.75) -> str:
    """A hairline outline in a shape's own colour, so a faint fill still has an edge."""
    return (f'<a:ln w="{int(width_pt * 12700)}"><a:solidFill><a:srgbClr val="{color}"><a:alpha val="{alpha * 1000}"/>'
            f'</a:srgbClr></a:solidFill></a:ln>')


def _round(w: float, h: float, r: float = 0.06) -> dict:
    return {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))}


def _hairline(c, x: float, y: float, length: float, *, name: str, vertical: bool = False, alpha: int = 60,
              color: str | None = None, container: int | None = None):
    """A rule that fades out at both ends (never a flat line): from (x, y) rightwards, or downwards if `vertical`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    box = (x - 0.008, y, 0.016, length) if vertical else (x, y - 0.008, length, 0.016)
    el = c.shape("rect", *box, name=name, role="decor", overlap_ok=True, fill_raw=fx.linear(stops, 90 if vertical else 0),
                 line_raw=NOLINE)
    el.container = container
    return el


def _open(name: str, spec: dict, ctx: Ctx, variant: str | None = None):
    rec = ctx.deck.add(name, "Title Only")
    if variant:
        rec.meta["variant"] = variant
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    return rec, c, m


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v).replace(",", "").replace("−", "-").strip()
    try:
        return float(t)
    except ValueError:
        return None


def _caption(c, fill: str | None = None) -> str:
    """A small label's colour: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 5.6 else c.s["text_secondary"]


def _tick(c, cx: float, cy: float, d: float, *, name: str, color: str, container: int | None = None) -> list:
    """An included line's mark: a check drawn in one stroke inside a soft disc of its own colour."""
    disc = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", overlap_ok=True,
                   fill_raw=fx.radial([(color, 0, 34), (color, 100, 16)]), line_raw=_edge(color, 60, 0.75), effects_raw="")
    disc.container = container
    pen = Pen().move((cx - 0.25 * d, cy + 0.01 * d)).line((cx - 0.07 * d, cy + 0.19 * d)).line((cx + 0.26 * d, cy - 0.18 * d))
    chk = stroke(c, pen, name=f"{name} Check", color=color, width=max(1.3, d * 7.2), role="diagram")
    chk.container = disc.id
    return [disc, chk]


def _plus(c, cx: float, cy: float, d: float, *, name: str, color: str, container: int | None = None) -> list:
    """'Everything before, plus': an open Ring with a plus drawn inside it."""
    ring = c.ring(cx, cy, d, name=name, color=color, thickness=0.13, role="diagram")[0]
    ring.container = container
    a = d * 0.24
    pen = Pen().move((cx - a, cy)).line((cx + a, cy)).move((cx, cy - a)).line((cx, cy + a))
    mark = stroke(c, pen, name=f"{name} Plus", color=color, width=max(1.2, d * 6.0), role="diagram")
    mark.container = ring.id
    return [ring, mark]


def _lit_disc(c, cx: float, cy: float, d: float, *, name: str):
    """The lit seal: the feature surface (`signature.feature_panel`) as a true circle."""
    return _lit_shape(c, "ellipse", cx - d / 2, cy - d / 2, d, d, name=name)


def _lit_shape(c, prst: str, x: float, y: float, w: float, h: float, *, name: str, adj: dict | None = None,
               drop: bool = True):
    """The feature surface of `signature.feature_panel` in any outline; `drop=False` leaves out its drop shadow on
    white looks (where the shadow would fall across a label just below)."""
    if c.dark:
        fill = fx.radial([("128461", 0, 95), ("005543", 52, 92), ("003E34", 100, 90)], cx=90, cy=95)
        line = ('<a:ln w="9525"><a:gradFill><a:gsLst><a:gs pos="0"><a:srgbClr val="00FFCC"><a:alpha val="70000"/>'
                '</a:srgbClr></a:gs><a:gs pos="100000"><a:srgbClr val="128461"><a:alpha val="20000"/></a:srgbClr></a:gs>'
                '</a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill></a:ln>')
        eff = fx.effects(fx.glow("00FFCC", 9, 16) if c.look and c.look.node_glow else "", fx.shadow("lg"))
        resolved = "005543"
    else:
        fill = fx.linear([("128461", 0, None), ("006F53", 100, None)], 45)
        line = NOLINE
        eff = fx.effects(fx.shadow("lg", "002C28")) if drop else ""
        resolved = "006F53"
    el = c.shape(prst, x, y, w, h, name=name, role="panel", overlap_ok=True, fill_raw=fill, line_raw=line,
                 effects_raw=eff, **({"adj": adj} if adj else {}))
    el.fill = resolved
    el.meta["material"] = "feature"
    return el


def _words(spec: dict, key: str, default: str) -> str:
    w = spec.get("words") if isinstance(spec.get("words"), dict) else {}
    return str(w.get(key) or default)


# ================================================================== plans
def _plans(spec: dict) -> list[dict]:
    out = []
    for p in spec.get("plans") or []:
        if not isinstance(p, dict):
            continue
        inc = [str(x).strip() for x in (p.get("includes") or []) if str(x or "").strip()]
        price = p.get("price")
        out.append({"name": str(p.get("name") or "").strip(), "price": "" if price is None else str(price).strip(),
                    "for": str(p.get("for") or "").strip(), "includes": inc, "rec": bool(p.get("recommended"))})
    seen = False
    for p in out:                                       # one recommended plan at most: the first one flagged
        p["rec"], seen = p["rec"] and not seen, seen or p["rec"]
    return out


def _plus_text(spec: dict, prev: str) -> str:
    return _words(spec, "plus", "Everything in {name}, plus").replace("{name}", prev)


# (name, price, per, for, included line, gap between lines) in points and inches, tried in order until the plan holds
# the content; the last steps also close up the sheet's own spacing
_COL_SIZES = {
    2: ((22, 64, 14, 18, 19, 0.16), (21, 58, 14, 17, 18, 0.15), (20, 52, 13, 16, 17, 0.14), (19, 46, 13, 15, 16, 0.14),
        (18, 42, 12, 14, 15, 0.12), (16, 36, 12, 13, 14, 0.1), (15, 32, 11, 12.5, 13, 0.08)),
    3: ((19, 50, 13, 16, 16, 0.14), (18, 44, 13, 15, 15, 0.13), (17, 40, 12, 14, 14.5, 0.12), (16, 36, 12, 13.5, 14, 0.1),
        (15, 32, 11, 13, 13, 0.08), (14, 28, 11, 12, 12.5, 0.07)),
    4: ((17, 42, 12, 14.5, 15, 0.13), (16, 38, 12, 14, 14, 0.12), (15, 34, 11.5, 13, 13.5, 0.1), (14, 30, 11, 12.5, 13, 0.08),
        (13, 26, 10.5, 12, 12, 0.07), (12.5, 24, 10.5, 11.5, 11.5, 0.06), (12, 22, 10.5, 11, 11, 0.05)),
}
RISE, DROP = 0.38, 0.1              # how far the recommended plan stands above and below the sheet
TICK_W = 0.36                       # a tick and its gap before the words


def _list_rows(items: list[str], pt: float, w: float) -> list[float]:
    return [_lh(_n_lines(t, "body", pt, w), "body", pt, 1.1) for t in items]


def _cols_plan(spec: dict, plans: list[dict] | None = None):
    """Sheet geometry and type sizes for the plan columns: the largest sizes at which every column holds its parts.
    Past the smallest size the columns show fewer included lines (`cap`; the slide warns). The kind's own layout has
    nowhere to hand a slide, so this always returns a plan for 2-4 plans."""
    plans = _plans(spec) if plans is None else plans
    n = len(plans)
    if not 2 <= n <= 4:
        return None
    cum = bool(spec.get("cumulative"))
    per = str(spec.get("per") or "").strip()
    has_price = any(p["price"] for p in plans)
    has_for = any(p["for"] for p in plans)
    rec = next((i for i, p in enumerate(plans) if p["rec"]), None)
    cw = CW / n
    pad = 0.3 if n <= 3 else 0.24
    iw = cw - 2 * pad
    most = max(len(p["includes"]) for p in plans)
    plan = None
    for cap in range(most, 0, -1):
        for name_pt, price_pt, per_pt, for_pt, inc_pt, rgap in _COL_SIZES[n]:
            tight = rgap < 0.1
            rise, drop = ((0.34, 0.08) if tight else (RISE, DROP)) if rec is not None else (0.0, 0.0)
            avail = _floor(spec) - TOP - rise - drop
            name_n = max(_n_lines(p["name"] or " ", "body_semibold", name_pt, iw) for p in plans)
            price_ok = all(_one_line(p["price"], "headline", price_pt) <= iw for p in plans if p["price"])
            per_ok = not per or _one_line(per, "body", per_pt) <= iw
            h_name = _lh(name_n, "body_semibold", name_pt, 1.05)
            h_price = _lh(1, "headline", price_pt, 0.9) + 0.04 if has_price else 0.0
            h_per = _lh(1, "body", per_pt) if (per and has_price) else 0.0
            ppad = 0.11 if tight else 0.15
            plate_h = ppad + h_name + (0.08 + h_price if has_price else 0.0) + (0.04 + h_per if h_per else 0.0) + ppad
            for_n = max((_n_lines(p["for"], "body", for_pt, iw) for p in plans if p["for"]), default=0)
            h_for = _lh(for_n, "body", for_pt, 1.15) if for_n else 0.0
            # the included lines: two short columns side by side when a plan has half the slide and four or more lines
            lists, broken, deep = [], False, 0
            for i, p in enumerate(plans):
                inc = p["includes"][:cap]
                k = 2 if (n == 2 and len(inc) >= 4) else 1
                sw = (iw - 0.3 * (k - 1)) / k
                items = ([_plus_text(spec, plans[i - 1]["name"])] if (cum and i) else []) + inc
                rows = _list_rows(items, inc_pt, sw - TICK_W)
                deep = max(deep, max((_n_lines(t, "body", inc_pt, sw - TICK_W) for t in items), default=0))
                broken = broken or any(_broken(t, "body", inc_pt, sw - TICK_W) for t in items)
                per_col = -(-len(rows) // k)
                cols = [rows[j * per_col:(j + 1) * per_col] for j in range(k)]
                lists.append({"k": k, "sw": sw, "items": items, "rows": rows, "per_col": per_col,
                              "h": max(sum(cl) + rgap * max(0, len(cl) - 1) for cl in cols if cl)})
            list_h = max(x["h"] for x in lists)
            gaps = (0.2, 0.14, 0.12, 0.14, 0.2) if tight else (0.24, 0.18, 0.14, 0.17, 0.26)
            sheet_h = gaps[0] + plate_h + gaps[1] + (h_for + gaps[2] if h_for else 0.0) + gaps[3] + list_h + gaps[4]
            ok = (name_n <= 2 and price_ok and per_ok and for_n <= 3 and deep <= 3 and not broken and sheet_h <= avail + 1e-6)
            plan = {"plans": plans, "n": n, "cw": cw, "pad": pad, "iw": iw, "rec": rec, "cum": cum, "per": per,
                    "has_price": has_price, "has_for": has_for, "name_pt": name_pt, "price_pt": price_pt, "per_pt": per_pt,
                    "for_pt": for_pt, "inc_pt": inc_pt, "rgap": rgap, "gaps": gaps, "ppad": ppad, "h_name": h_name,
                    "h_price": h_price, "h_per": h_per, "plate_h": plate_h, "h_for": h_for, "lists": lists,
                    "list_h": list_h, "sheet_h": sheet_h, "avail": avail, "cap": cap, "most": most, "ok": ok,
                    "rise": rise, "drop": drop}
            if ok:
                return plan
    return plan


def _tag_text(spec: dict) -> str:
    return _words(spec, "recommended", "Recommended")


@kind("plans", group="narrative",
      purpose="Lay out the plans or editions a customer can choose from: what each costs, who it suits and what it includes.",
      use_when="A proposal or pitch that ends on a choice of packages. 2-4 plans, each a name, an optional price and "
               "'for' line, and 2-6 short included lines; one may be `recommended`. Set `cumulative: true` when each "
               "plan includes everything in the one before (it then lists only what it adds), and `per` for the "
               "price's unit (\"per site per month\").",
      required=["headline", "plans"], optional=["per", "cumulative", "words", "kicker", "source"],
      limits={"plans": [2, 4], "includes": [2, 6], "name_words": 3, "include_words": 7, "for_words": 10, "price_chars": 9},
      motion="The sheet settles; each column's price plate lands and its lines tick in from the top; the recommended plan "
             "rises last, lit.",
      original="columns", signature={"plans"}, aliases=("pricing", "price_plans"))
def plans(spec: dict, ctx: Ctx):
    """Plan columns on one sheet: a price plate at the head of each (the plan's name, its price large, the unit under
    it), who it suits, then the included lines, each with a tick. The recommended plan stands proud of the sheet as one
    lit column. For the choice of packages at the end of a proposal; plans that build on each other say so in a line."""
    rec_, c, m = _open("plans", spec, ctx)
    items = clamp_items(_plans(spec), 2, 4, ctx, "plans.plans")
    for p in items:
        p["includes"] = clamp_items(p["includes"], 1, 6, ctx, "plans.includes")
    if len(items) < 2:
        source_line(rec_, spec.get("source"))
        return rec_
    p = _cols_plan(spec, items)
    if p["cap"] < p["most"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: plans has more included lines than the slide holds; showing the first "
                            f"{p['cap']} of each plan (cut the lines, or split the plans over two slides)")
    return _draw_columns(rec_, c, m, spec, ctx, p)


def _draw_columns(rec_, c, m, spec: dict, ctx: Ctx, p: dict):
    from .signature import feature_panel
    plans_, n, cw, pad, iw, rec = p["plans"], p["n"], p["cw"], p["pad"], p["iw"], p["rec"]
    rise, drop = p["rise"], p["drop"]
    block = rise + p["sheet_h"] + drop
    y0 = TOP + rise + max(0.0, (_floor(spec) - TOP - block) / 2 - 0.06)
    sh = p["sheet_h"]
    sheet = c.panel(L, y0, CW, sh, name="Plan Sheet", **({"overlap_ok": True} if rec is not None else {}))
    lit_c = _lit(c)
    divs = []
    for i in range(1, n):
        if rec is not None and i in (rec, rec + 1):
            continue                                   # the lit column's own edges part it from its neighbours
        divs.append(_hairline(c, L + i * cw, y0 + 0.3, sh - 0.6, name=f"Plan Divider {i}", vertical=True, alpha=55,
                              container=sheet.id))
    cols = []
    for i, pl in enumerate(plans_):
        x = L + i * cw
        lit = i == rec
        host = sheet
        tag = []
        if lit:
            host = feature_panel(c, x + 0.05, y0 - rise, cw - 0.1, sh + rise + drop, name=f"Plan {i + 1} Card", overlap_ok=True)
            tw = _one_line(_tag_text(spec).upper(), "body_bold", 10.5, 1.6) + 0.06
            ty = y0 - rise + (rise - 0.26) / 2 - 0.02
            dot = c.shape("ellipse", x + pad, ty + 0.06, 0.13, 0.13, name=f"Plan {i + 1} Tag Mark", role="diagram",
                          overlap_ok=True, fill=WHITE, line_raw=NOLINE, effects_raw="")
            dot.container = host.id
            tag = [dot, c.text(x + pad + 0.22, ty, min(tw, iw - 0.22), 0.26, _tag_text(spec).upper(), name=f"Plan {i + 1} Tag",
                               size=10.5, min_size=10.5, font_role="body_bold", color=WHITE, spacing=1.6, max_lines=1,
                               fit=False, autofit=False, balance=False, container=host.id)]
        on = {"container": host.id}
        ink = WHITE if lit else c.s["text"]
        sec = WHITE if lit else c.s["text_secondary"]
        # the price plate: a lit well at the head of the column
        gaps = p["gaps"]
        py = y0 + gaps[0]
        tone = WHITE if lit else lit_c
        well = (WHITE if c.dark else "002C28") if lit else lit_c      # on white looks the lit well darkens
        plate = c.shape("roundRect", x + pad - 0.14, py, iw + 0.28, p["plate_h"], name=f"Plan {i + 1} Price Plate",
                        role="diagram", overlap_ok=True, adj=_round(iw + 0.28, p["plate_h"], 0.08),
                        fill_raw=fx.linear([(well, 0, (16 if c.dark else 22) if lit else (14 if c.dark else 9)),
                                            (well, 100, (5 if c.dark else 10) if lit else (4 if c.dark else 3))], 90),
                        line_raw=_edge(tone, 40 if lit else 30), effects_raw="", **on)
        yy = py + p["ppad"]
        name = c.text(x + pad, yy, iw, p["h_name"] + 0.04, pl["name"], name=f"Plan {i + 1} Name", size=p["name_pt"],
                      min_size=12, font_role="body_semibold", color=WHITE if lit else c.accent_text, line_spacing=1.05,
                      max_lines=2, balance=False, container=plate.id)
        yy += p["h_name"] + 0.08
        price = per = None
        if p["has_price"]:
            if pl["price"]:
                price = _cell(c, x + pad, yy, iw, p["h_price"], pl["price"], name=f"Plan {i + 1} Price", size=p["price_pt"],
                              min_size=20, font_role="headline", color=WHITE if lit else None, number=not lit, max_lines=1,
                              line_spacing=0.9, autofit=False, balance=False, container=plate.id)
            yy += p["h_price"] + 0.04
            if p["h_per"]:
                per = c.text(x + pad, yy, iw, p["h_per"] + 0.02, p["per"], name=f"Plan {i + 1} Unit", size=p["per_pt"],
                             min_size=10.5, color=WHITE if lit else c.s["text_secondary"], max_lines=1,
                             autofit=False, balance=False, container=plate.id)
        yy = py + p["plate_h"] + gaps[1]
        who = None
        if p["h_for"]:
            if pl["for"]:
                who = c.text(x + pad, yy, iw, p["h_for"] + 0.04, pl["for"], name=f"Plan {i + 1} For", size=p["for_pt"],
                             min_size=11, color=sec, max_lines=3, balance=False, **on)
            yy += p["h_for"] + gaps[2]
        rule = c.shape("rect", x + pad, yy, iw, 0.02, name=f"Plan {i + 1} Rule", role="decor", overlap_ok=True,
                       fill_raw=fx.linear([(tone, 0, 80), (tone, 100, 0)], 0), line_raw=NOLINE, **on)
        yy += gaps[3]
        lst = p["lists"][i]
        rows = []
        for j, (t, rh) in enumerate(zip(lst["items"], lst["rows"])):
            col, row = divmod(j, lst["per_col"])
            sx = x + pad + col * (lst["sw"] + 0.3)
            sy = yy + sum(lst["rows"][col * lst["per_col"]:j]) + p["rgap"] * row
            plus = p["cum"] and i and j == 0
            d = 0.22
            cy = sy + _lh(1, "body", p["inc_pt"], 1.1) / 2
            mk = _plus(c, sx + d / 2, cy, d, name=f"Plan {i + 1} Plus", color=tone, container=host.id) if plus else \
                _tick(c, sx + d / 2, cy, d, name=f"Plan {i + 1} Tick {j + 1}", color=tone, container=host.id)
            txt = _cell(c, sx + TICK_W, sy, lst["sw"] - TICK_W, rh + 0.04, t, name=f"Plan {i + 1} Line {j + 1}",
                        size=p["inc_pt"], min_size=10.5, font_role="body_semibold" if plus else "body",
                        color=(WHITE if lit else c.accent_text) if plus else ink, line_spacing=1.1, max_lines=3,
                        balance=False, **on)
            rows.append((mk, txt))
        cols.append({"lit": lit, "host": host if lit else None, "tag": tag, "plate": plate, "name": name, "price": price,
                     "per": per, "who": who, "rule": rule, "rows": rows})

    # motion: the sheet, then each plain column top to bottom, the recommended one rising last
    m.add(sheet, "float_up", "after", dur=560, offset=0.02, level="subtle")
    for e in divs:
        m.add(e, "fade", "with", delay=200, dur=400)
    order = [k for k, col in enumerate(cols) if not col["lit"]] + [k for k, col in enumerate(cols) if col["lit"]]
    for q, k in enumerate(order):
        col = cols[k]
        if col["lit"]:
            trig = m.step if ctx.trigger == "click" else "after"
            m.add(col["host"], "zoom_fade", trig, dur=650, scale_from=0.94, level="subtle")
            dl = 200
            for e in col["tag"]:
                m.add(e, "fade", "with", delay=dl + 150, dur=350)
        else:
            trig, dl = "with", 260 + q * 160
        m.add(col["plate"], "zoom_fade", trig if not col["lit"] else "with", delay=dl, dur=480, scale_from=0.9, level="subtle")
        m.add(col["name"], "fade", "with", delay=dl + 120, dur=380, level="subtle")
        m.add(col["price"], "zoom_fade", "with", delay=dl + 200, dur=480, scale_from=0.85, level="subtle")
        m.add(col["per"], "fade", "with", delay=dl + 280, dur=360)
        m.add(col["who"], "fade", "with", delay=dl + 320, dur=380, level="subtle")
        m.add(col["rule"], "wipe", "with", direction="left", delay=dl + 360, dur=420)
        for j, (mk, txt) in enumerate(col["rows"]):
            for e in mk:
                m.add(e, "zoom_fade", "with", delay=dl + 440 + j * 80, dur=300, scale_from=0.4)
            m.add(txt, "fade", "with", delay=dl + 460 + j * 80, dur=340, level="subtle")
    source_line(rec_, spec.get("source"))
    return rec_


# ------------------------------------------------------------------ plans: ladder
# (name, price, per, for, included line, band label) in points
_LADDER_SIZES = {
    2: ((22, 56, 14, 17, 18, 15), (21, 50, 13, 16, 17, 14), (20, 44, 13, 15, 16, 14), (18, 40, 12, 14, 15, 13),
        (17, 36, 12, 13.5, 14, 13), (16, 32, 11, 13, 13, 12)),
    3: ((19, 44, 13, 15, 16, 14), (18, 40, 12, 14, 15, 13), (17, 36, 12, 13.5, 14, 13), (16, 32, 11, 13, 13.5, 12.5),
        (15, 28, 11, 12.5, 13, 12)),
    4: ((16, 36, 12, 14, 14.5, 13), (15, 32, 11.5, 13, 13.5, 12.5), (14, 28, 11, 12.5, 13, 12), (13.5, 26, 10.5, 12, 12.5, 11.5)),
}
SEAM = 0.07                         # between a card and the band it stands on, and between stacked bands


def _ladder_plan(spec: dict):
    """The staircase, or None. It needs plans that build on each other (`cumulative`), every plan priced or none and
    every plan with a 'for' line or none, and steps that rise far enough for a band to carry its label while the
    highest card still clears the headline."""
    plans_ = _plans(spec)
    n = len(plans_)
    if not spec.get("cumulative") or not 2 <= n <= 4 or n != len(spec.get("plans") or []):
        return None
    if any(not p["name"] or not 1 <= len(p["includes"]) <= 6 for p in plans_):
        return None
    prices, fors = [bool(p["price"]) for p in plans_], [bool(p["for"]) for p in plans_]
    if any(prices) != all(prices) or any(fors) != all(fors):
        return None                                   # every field or none: a step without a price beside one with
    has_price, has_for = all(prices), all(fors)
    per = str(spec.get("per") or "").strip()
    g = 0.2
    w = (CW - g * (n - 1)) / n
    pad = 0.28 if n <= 3 else 0.22
    iw = w - 2 * pad
    room = _floor(spec) - TOP
    for name_pt, price_pt, per_pt, for_pt, inc_pt, lab_pt in _LADDER_SIZES[n]:
        if any(_n_lines(p["name"], "body_semibold", name_pt, iw) > 1 for p in plans_):
            continue
        if has_price and (any(_one_line(p["price"], "headline", price_pt) > iw for p in plans_)
                          or (per and _one_line(per, "body", per_pt) > iw)):
            continue
        # a band runs from the column of the plan above it to the right margin; the narrowest is one column wide
        labels = [_words(spec, "band", "Everything in {name}").replace("{name}", p["name"]) for p in plans_[:-1]]
        if any(_one_line(t, "body_semibold", lab_pt) > w - 0.3 - 0.36 for t in labels):
            continue
        h_name = _lh(1, "body_semibold", name_pt, 1.05)
        h_price = _lh(1, "headline", price_pt, 0.9) + 0.04 if has_price else 0.0
        h_per = _lh(1, "body", per_pt) if (per and has_price) else 0.0
        head = 0.2 + h_name + (0.05 + h_price if has_price else 0.0) + (0.02 + h_per if h_per else 0.0)
        cards, bad = [], False
        for pl in plans_:
            rows = _list_rows(pl["includes"], inc_pt, iw - TICK_W)
            if any(_n_lines(t, "body", inc_pt, iw - TICK_W) > 2 or _broken(t, "body", inc_pt, iw - TICK_W)
                   for t in pl["includes"]):
                bad = True
                break
            for_n = _n_lines(pl["for"], "body", for_pt, iw) if has_for else 0
            if for_n > 3:
                bad = True
                break
            h_for = _lh(for_n, "body", for_pt) if for_n else 0.0
            hh = head + 0.12 + (h_for + 0.12 if h_for else 0.0) + 0.02 + 0.16 + sum(rows) + 0.1 * (len(rows) - 1) + 0.22
            cards.append({"rows": rows, "h_for": h_for, "h": hh})
        if bad or cards[0]["h"] + SEAM > room:
            continue
        lab_h = _lh(1, "body_semibold", lab_pt, 1.0)
        r_lo = max(0.36, lab_h + 0.16)
        r_hi = min((room - SEAM - cards[k]["h"]) / k for k in range(1, n))
        if r_hi < r_lo:
            continue
        r = min(r_hi, {2: 0.85, 3: 0.75, 4: 0.62}[n])
        block = max(k * r + SEAM + cards[k]["h"] for k in range(n))
        return {"block": block, "plans": plans_, "n": n, "g": g, "w": w, "pad": pad, "iw": iw, "per": per, "has_price": has_price,
                "has_for": has_for, "name_pt": name_pt, "price_pt": price_pt, "per_pt": per_pt, "for_pt": for_pt,
                "inc_pt": inc_pt, "lab_pt": lab_pt, "lab_h": lab_h, "labels": labels, "h_name": h_name,
                "h_price": h_price, "h_per": h_per, "head": head, "r": r, "cards": cards, "room": room,
                "rec": next((i for i, p in enumerate(plans_) if p["rec"]), None)}
    return None


@form("plans", "ladder", fits=lambda s: _ladder_plan(s) is not None)
def plans_ladder(spec: dict, ctx: Ctx):
    """Plans that build on each other as a staircase: a card per plan (its name, its price, what it adds), each
    standing on a band that says "everything in" the plan below and runs on under every higher plan, so the top plan
    visibly stands on all the others. The recommended card is lit. Dealt only when the spec says `cumulative`."""
    p = _ladder_plan(spec)
    if p is None:
        return hand_back("plans", spec, ctx, "plans 'ladder' needs `cumulative: true`, 2-4 plans priced alike and short "
                         "lines that fit their step; drawn as columns")
    rec_, c, m = _open("plans", spec, ctx, "ladder")
    plans_, n, w, g, pad, iw, rec, r = p["plans"], p["n"], p["w"], p["g"], p["pad"], p["iw"], p["rec"], p["r"]
    floor = TOP + p["room"] - max(0.0, (p["room"] - p["block"]) / 2 - 0.05)
    lit_c = _lit(c)
    bands = []
    for k in range(n - 1):
        bx = L + (k + 1) * (w + g)
        top, bot = floor - (k + 1) * r, floor - k * r - SEAM
        bw = R - bx
        band = c.shape("roundRect", bx, top, bw, bot - top, name=f"Band {k + 1}", role="diagram", overlap_ok=True,
                       adj=_round(bw, bot - top, c.radius()),
                       fill_raw=fx.linear([(c.s["brand"], 0, 34 if c.dark else 20), (c.s["brand"], 100, 14 if c.dark else 8)], 0),
                       line_raw=_edge(lit_c, 45 if c.dark else 35), effects_raw="")
        from ...core import mix
        band.fill = mix(c.bg_hex, c.s["brand"], 0.3 if c.dark else 0.17)
        cy = (top + bot) / 2
        mk = _plus(c, bx + 0.3 + 0.11, cy, 0.22, name=f"Band {k + 1} Plus", color=lit_c, container=band.id)
        lab = _cell(c, bx + 0.3 + 0.36, cy - p["lab_h"] / 2 - 0.01, bw - 0.66 - 0.2, p["lab_h"] + 0.04, p["labels"][k],
                    name=f"Band {k + 1} Label", size=p["lab_pt"], min_size=10.5, font_role="body_semibold",
                    color=c.accent_text if not c.dark else c.s["text"], max_lines=1, autofit=False, balance=False,
                    container=band.id)
        bands.append((band, mk, lab))
    cards = []
    for i, pl in enumerate(plans_):
        x = L + i * (w + g)
        cd = p["cards"][i]
        bot = floor - i * r - SEAM
        y0 = bot - cd["h"]
        lit = i == rec
        card = _lit_shape(c, "roundRect", x, y0, w, cd["h"], name=f"Plan {i + 1} Card", drop=False,
                          adj=_round(w, cd["h"], c.radius())) if lit else \
            c.panel(x, y0, w, cd["h"], name=f"Plan {i + 1} Card")
        on = {"container": card.id}
        ink = WHITE if lit else c.s["text"]
        tone = WHITE if lit else lit_c
        yy = y0 + 0.2
        name = c.text(x + pad, yy, iw, p["h_name"] + 0.04, pl["name"], name=f"Plan {i + 1} Name", size=p["name_pt"],
                      min_size=12, font_role="body_semibold", color=WHITE if lit else c.accent_text, line_spacing=1.05,
                      max_lines=1, balance=False, **on)
        yy += p["h_name"] + 0.05
        price = per = None
        if p["has_price"]:
            price = _cell(c, x + pad, yy, iw, p["h_price"], pl["price"], name=f"Plan {i + 1} Price", size=p["price_pt"],
                          min_size=20, font_role="headline", color=WHITE if lit else None, number=not lit, max_lines=1,
                          line_spacing=0.9, autofit=False, balance=False, **on)
            yy += p["h_price"] + 0.02
            if p["h_per"]:
                per = c.text(x + pad, yy, iw, p["h_per"] + 0.02, p["per"], name=f"Plan {i + 1} Unit", size=p["per_pt"],
                             min_size=10.5, color=WHITE if lit else c.s["text_secondary"], max_lines=1, autofit=False,
                             balance=False, **on)
        yy = y0 + p["head"] + 0.12
        who = None
        if cd["h_for"]:
            who = c.text(x + pad, yy, iw, cd["h_for"] + 0.04, pl["for"], name=f"Plan {i + 1} For", size=p["for_pt"],
                         min_size=11, color=WHITE if lit else c.s["text_secondary"], max_lines=3, balance=False, **on)
            yy += cd["h_for"] + 0.12
        rule = c.shape("rect", x + pad, yy, iw, 0.02, name=f"Plan {i + 1} Rule", role="decor", overlap_ok=True,
                       fill_raw=fx.linear([(tone, 0, 80), (tone, 100, 0)], 0), line_raw=NOLINE, **on)
        yy += 0.18
        rows = []
        for j, (t, rh) in enumerate(zip(pl["includes"], cd["rows"])):
            d = 0.22
            mcy = yy + _lh(1, "body", p["inc_pt"], 1.1) / 2
            mk = _tick(c, x + pad + d / 2, mcy, d, name=f"Plan {i + 1} Tick {j + 1}", color=tone, container=card.id)
            txt = _cell(c, x + pad + TICK_W, yy, iw - TICK_W, rh + 0.04, t, name=f"Plan {i + 1} Line {j + 1}",
                        size=p["inc_pt"], min_size=10.5, color=ink, line_spacing=1.1, max_lines=2, balance=False, **on)
            rows.append((mk, txt))
            yy += rh + 0.1
        cards.append({"lit": lit, "card": card, "name": name, "price": price, "per": per, "who": who, "rule": rule,
                      "rows": rows})
    # motion: the staircase builds from the bottom step: each card lands, then the band it leaves behind runs out
    # under the plans above it; the recommended card keeps a soft halo
    for i, s_ in enumerate(cards):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "after")
        m.add(s_["card"], "zoom_fade" if s_["lit"] else "float_up", trig, dur=560, scale_from=0.94, offset=0.03, level="subtle")
        m.add(s_["name"], "fade", "with", delay=160, dur=360, level="subtle")
        m.add(s_["price"], "zoom_fade", "with", delay=220, dur=460, scale_from=0.85, level="subtle")
        m.add(s_["per"], "fade", "with", delay=300, dur=340)
        m.add(s_["who"], "fade", "with", delay=340, dur=360, level="subtle")
        m.add(s_["rule"], "wipe", "with", direction="left", delay=360, dur=400)
        for j, (mk, txt) in enumerate(s_["rows"]):
            for e in mk:
                m.add(e, "zoom_fade", "with", delay=420 + j * 80, dur=300, scale_from=0.4)
            m.add(txt, "fade", "with", delay=440 + j * 80, dur=340, level="subtle")
        if i < len(bands):
            band, mk, lab = bands[i]
            m.add(band, "wipe", "after", direction="left", dur=520, level="subtle")
            for e in mk:
                m.add(e, "zoom_fade", "with", delay=260, dur=300, scale_from=0.4)
            m.add(lab, "fade", "with", delay=300, dur=360, level="subtle")
    source_line(rec_, spec.get("source"))
    return rec_


# ================================================================== tco
def _unit(spec: dict) -> dict:
    u = spec.get("unit")
    if isinstance(u, dict):
        return {"prefix": str(u.get("prefix") or ""), "suffix": str(u.get("suffix") or ""), "label": str(u.get("label") or "")}
    return {"prefix": "", "suffix": "", "label": str(u or "").strip()}


def _fmt(v: float, unit: dict) -> str:
    v = abs(v)
    s = f"{v:,.0f}" if (v >= 100 or float(v).is_integer()) else f"{v:,.1f}".rstrip("0").rstrip(".")
    return f"{unit['prefix']}{s}{unit['suffix']}"


def _parts(raw) -> list[tuple[str, float]]:
    if isinstance(raw, dict):
        raw = [{"label": k, "value": v} for k, v in raw.items()]
    out = []
    for p in raw or []:
        if isinstance(p, dict):
            lab, val = p.get("label") or p.get("name") or p.get("item"), p.get("value")
        elif isinstance(p, (list, tuple)) and len(p) >= 2:
            lab, val = p[0], p[1]
        else:
            continue
        v = _num(val)
        if lab and v is not None and v >= 0:
            out.append((str(lab).strip(), v))
    return out


def _costs(spec: dict) -> list[dict]:
    out = []
    for sc in spec.get("costs") or []:
        if not isinstance(sc, dict):
            continue
        parts = _parts(sc.get("parts"))
        out.append({"name": str(sc.get("name") or "").strip(), "parts": parts, "total": sum(v for _, v in parts),
                    "hl": bool(sc.get("highlight") or sc.get("recommended")), "ref": bool(sc.get("reference"))})
    return out


def _pair(costs: list[dict]) -> tuple[int, int]:
    """(highlighted, reference): the flagged scenario or the last; the flagged reference or the first other one."""
    n = len(costs)
    hl = next((i for i, s in enumerate(costs) if s["hl"]), n - 1)
    ref = next((i for i, s in enumerate(costs) if s["ref"] and i != hl), next(i for i in range(n) if i != hl))
    return hl, ref


def _delta(spec: dict, costs: list[dict], unit: dict) -> dict:
    hl, ref = _pair(costs)
    lo, hi = (hl, ref) if costs[hl]["total"] <= costs[ref]["total"] else (ref, hl)
    diff = costs[hi]["total"] - costs[lo]["total"]
    pct = round(100 * diff / costs[hi]["total"]) if costs[hi]["total"] else 0
    words = _words(spec, "delta", "{pct} less than {name}")
    return {"hl": hl, "ref": ref, "lo": lo, "hi": hi, "diff": diff, "value": _fmt(diff, unit),
            "line": words.replace("{pct}", f"{pct}%").replace("{name}", costs[hi]["name"]).replace("{value}", _fmt(diff, unit))}


def _greys(c, k: int) -> list[tuple[str, int]]:
    """A neutral ramp for the scenarios that are not the point: one grey at falling strength, bottom part darkest."""
    col = c.s["text_muted"]
    hi, lo = (62, 22) if c.dark else (70, 26)
    return [(col, round(hi - (hi - lo) * j / max(1, k - 1))) for j in range(k)]


def _greens(c, k: int) -> list[tuple[str, int]]:
    """The brand ramp for the highlighted scenario: Cato Green at falling strength."""
    col = c.s["brand"]
    hi, lo = (100, 52) if c.dark else (100, 50)                  # the top parts must still read as green, not mint
    return [(col, round(hi - (hi - lo) * j / max(1, k - 1))) for j in range(k)]


def _block(c, x, y, w, h, tone: tuple[str, int], *, name: str, horizontal: bool = False, container=None):
    """One stacked segment: a native shape lit from one side, its own colour falling off a little across it."""
    from ...core import mix
    col, a = tone
    el = c.shape("rect", x, y, w, h, name=name, role="diagram", overlap_ok=True,
                 fill_raw=fx.linear([(col, 0, a), (col, 100, max(8, round(a * 0.8)))], 90 if horizontal else 0),
                 line_raw=_edge(col, min(100, a + 20), 0.5), effects_raw="")
    el.fill = mix(c.bg_hex, col, a / 100)
    el.container = container
    return el


def _dashed(color: str, alpha: int = 80, width_pt: float = 1.0) -> str:
    return (f'<a:ln w="{int(width_pt * 12700)}"><a:solidFill><a:srgbClr val="{color}"><a:alpha val="{alpha * 1000}"/>'
            f'</a:srgbClr></a:solidFill><a:prstDash val="dash"/></a:ln>')


def _spread(want: list[float], hs: list[float], lo: float, hi: float, gap: float = 0.06) -> list[float]:
    """Label centres near `want` (sorted top to bottom), at least their half-heights plus `gap` apart, inside lo..hi."""
    ys = list(want)
    for i in range(len(ys)):                          # top down: push each below the one above
        top = lo + hs[i] / 2 if i == 0 else ys[i - 1] + (hs[i - 1] + hs[i]) / 2 + gap
        ys[i] = max(ys[i], top)
    for i in range(len(ys) - 1, -1, -1):              # bottom up: pull back inside the floor
        bot = hi - hs[i] / 2 if i == len(ys) - 1 else ys[i + 1] - (hs[i + 1] + hs[i]) / 2 - gap
        ys[i] = min(ys[i], bot)
    return ys


# the saving drawn as a dashed step beside the cheaper column: its gap from the column, its width, the room after it
GHOST_GAP, GHOST_W, GHOST_PAD = 0.18, 0.4, 0.2


def _bare(costs: list[dict]) -> list[bool]:
    """Which columns print their figures only: those whose parts repeat the column to their left, label for label.
    The names then stand once at the left, and a short column's figures stay near its own height (2.0: five two-line
    labels beside a short column fanned out over the whole chart on long, steep leaders)."""
    return [i > 0 and [lab for lab, _ in s["parts"]] == [lab for lab, _ in costs[i - 1]["parts"]]
            for i, s in enumerate(costs)]


# (total, part value, part label, scenario name, difference) in points
_STACK_SIZES = {
    2: ((30, 15, 13, 17, 40), (28, 14, 12.5, 16, 36), (26, 13, 12, 15, 32), (24, 12, 11.5, 14, 30), (22, 11, 11, 13, 28),
        (20, 10.5, 10.5, 12, 26)),
    3: ((26, 14, 12.5, 16, 34), (24, 13, 12, 15, 32), (22, 12, 11.5, 14, 30), (20, 11, 11, 13, 28), (18, 10.5, 10.5, 12, 26)),
}


def _stacks_plan(spec: dict, costs: list[dict] | None = None):
    """Columns, label lanes and the difference lane. Always returns a plan for 2-3 scenarios (`ok` false when even the
    smallest sizes are tight): the kind's own layout has nowhere to hand a slide."""
    costs = _costs(spec) if costs is None else costs
    n = len(costs)
    if n not in (2, 3) or any(len(s["parts"]) < 1 for s in costs):
        return None
    unit = _unit(spec)
    d = _delta(spec, costs, unit)
    bare = _bare(costs)
    top, bot = TOP, _floor(spec)
    px = 0.32
    x0, x1 = L + px, R - px
    cl = (2.5 if n == 2 else 2.2) + GHOST_GAP + GHOST_W + GHOST_PAD - 0.4   # the step and the saving, beside the cheaper column
    tw_ = cl - (GHOST_GAP + GHOST_W + GHOST_PAD) - 0.05                     # the saving's figure and line
    slot = (x1 - x0 - cl) / n
    cwid = min(1.6, slot * (0.36 if n == 2 else 0.38))
    lead, sgap = 0.3, 0.22
    lw = slot - cwid - lead - sgap
    plan = None
    for tot_pt, val_pt, lab_pt, name_pt, call_pt in _STACK_SIZES[n]:
        cap_h = _lh(1, "body", 11) + 0.1 if unit["label"] else 0.0
        th = _lh(1, "headline", tot_pt, 0.9)
        name_n = max(_n_lines(s["name"], "body_semibold", name_pt, cwid + 0.5) for s in costs)
        nh = _lh(min(2, name_n), "body_semibold", name_pt, 1.05)
        ytop = top + 0.24 + cap_h + th + 0.1
        base = bot - 0.2 - nh - 0.14
        H = base - ytop
        ok = name_n <= 2 and all(_one_line(_fmt(s["total"], unit), "headline", tot_pt) <= cwid + 0.36 for s in costs)
        # the cheaper column's total stands over its own stack, clear of the dashed step beside it
        ok = ok and _one_line(_fmt(costs[d["lo"]]["total"], unit), "headline", tot_pt) <= cwid + 2 * (GHOST_GAP - 0.06)
        ok = ok and _one_line(d["value"], "headline", call_pt) <= tw_ and \
            _n_lines(d["line"], "body", max(12, val_pt), tw_) <= 3
        lanes = []
        for i, s in enumerate(costs):
            blocks = []
            for lab, v in s["parts"]:
                vh = _lh(1, "body_semibold", val_pt, 1.0)
                ok = ok and _one_line(_fmt(v, unit), "body_semibold", val_pt) <= lw
                if bare[i]:
                    blocks.append(vh + 0.02)
                    continue
                ln = _n_lines(lab, "body", lab_pt, lw)
                ok = ok and ln <= 2 and not _broken(lab, "body", lab_pt, lw)
                blocks.append(vh + 0.02 + _lh(min(2, ln), "body", lab_pt, 1.05))
            lanes.append(blocks)
            ok = ok and sum(blocks) + 0.06 * (len(blocks) - 1) <= base - (top + 0.24 + cap_h)
        plan = {"costs": costs, "n": n, "unit": unit, "d": d, "bare": bare, "tw": tw_, "x0": x0, "slot": slot, "cl": cl,
                "cwid": cwid, "lead": lead,
                "sgap": sgap, "lw": lw, "tot_pt": tot_pt, "val_pt": val_pt, "lab_pt": lab_pt, "name_pt": name_pt,
                "call_pt": call_pt, "cap_h": cap_h, "th": th, "nh": nh, "ytop": ytop, "base": base, "H": H,
                "lanes": lanes, "top": top, "bot": bot, "ok": ok}
        if ok:
            break
    return plan


@kind("tco", group="data",
      purpose="Compare what two or three ways of running the estate cost in total, part by part, and name the gap.",
      use_when="A business case, proposal or executive readout that weighs today's cost against the alternatives over the "
               "same term. 2-3 scenarios in `costs`, each a `name` and 2-5 `parts` (a label and a number); set `unit` "
               "({prefix, suffix, label}) once for every figure. The last scenario is the one argued for unless one says "
               "`highlight: true`; the first other one is the reference.",
      required=["headline", "costs"], optional=["unit", "words", "kicker", "source"],
      limits={"costs": [2, 3], "parts": [2, 5], "name_words": 4, "part_words": 5},
      motion="The plate settles; each column builds from the floor part by part with its labels; the total lands on "
             "top; then the gap to the reference rises as a dashed step beside the cheaper column and is named.",
      original="stacks", signature={"costs"}, aliases=("total_cost", "cost_comparison"))
def tco(spec: dict, ctx: Ctx):
    """A stacked column per scenario on one plate, each part labelled in a lane beside its column (value over label,
    on a quiet leader; a column whose parts repeat the one to its left prints its figures only). Every total stands
    on its own stack. Beside the cheaper column of the pair being compared, a dashed step rises from its total to the
    other's, and the gap is named beside it: the amount, and the share it is of the dearer total. For the total cost
    of ownership page of a business case."""
    rec_, c, m = _open("tco", spec, ctx)
    costs = clamp_items(_costs(spec), 2, 3, ctx, "tco.costs")
    for s in costs:
        s["parts"] = clamp_items(s["parts"], 1, 5, ctx, "tco.parts")
        s["total"] = sum(v for _, v in s["parts"])
    p = _stacks_plan(spec, costs) if len(costs) >= 2 else None
    if p is None or max(s["total"] for s in costs) <= 0:
        ctx.warnings.append(f"slide {ctx.slide_no}: tco needs 2-3 scenarios, each with parts that are numbers")
        source_line(rec_, spec.get("source"))
        return rec_
    if not p["ok"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: tco labels are long for the lanes; shorten the part labels")
    return _draw_stacks(rec_, c, m, spec, ctx, p)


def _draw_stacks(rec_, c, m, spec: dict, ctx: Ctx, p: dict):
    costs, n, unit, d = p["costs"], p["n"], p["unit"], p["d"]
    top, bot = p["top"], p["bot"]
    plate = c.panel(L, top, CW, bot - top, name="Cost Plate")
    on = {"container": plate.id}
    lit_c = _lit(c)
    cap = None
    if unit["label"]:
        cap = c.text(L + 0.32, top + 0.22, 6.0, _lh(1, "body", 11) + 0.02, unit["label"], name="Cost Unit", size=11,
                     min_size=10.5, color=_caption(c, plate.fill), max_lines=1, autofit=False, balance=False, **on)
    k = p["H"] / max(s["total"] for s in costs)
    base = p["base"]
    cols, x = [], p["x0"]
    for i, s in enumerate(costs):
        lane_x = x
        cx = x + p["lw"] + p["lead"]
        cols.append({"lane": lane_x, "cx": cx, "top": base - s["total"] * k})
        x += p["slot"] + (p["cl"] if i == d["lo"] else 0.0)
    built = []
    lo, hi = d["lo"], d["hi"]
    # the saving: a dashed step beside the cheaper column, from its total up to the dearer one's. The cheaper total
    # stands on its own stack as every total does (2.0: printed inside a ghost over the column, the box that the
    # bracket named as the saving carried two numbers)
    ce = cols[lo]["cx"] + p["cwid"]
    gx, gtop, gbot = ce + GHOST_GAP, cols[hi]["top"], cols[lo]["top"]
    ghost = step = gval = gline = None
    if gbot - gtop > 0.04:
        from ...core import mix
        ghost = c.shape("rect", gx, gtop, GHOST_W, gbot - gtop, name="Cost Ghost", role="decor", overlap_ok=True,
                        fill_raw=fx.linear([(lit_c, 0, 14), (lit_c, 100, 4)], 90), line_raw=_dashed(lit_c, 80, 1.0),
                        effects_raw="", **on)
        ghost.fill = mix(plate.fill or c.bg_hex, lit_c, 0.08)
        step = c.line(ce + 0.03, gbot, gx, gbot, name="Cost Ghost Step", color=lit_c, width=1.0, dash="dash", alpha=80)
        step.container = plate.id
    for i, s in enumerate(costs):
        col = cols[i]
        tones = _greens(c, len(s["parts"])) if i == d["hl"] else _greys(c, len(s["parts"]))
        segs, y = [], base
        for j, (lab, v) in enumerate(s["parts"]):
            h = v * k
            if h > 0.004:
                g = 0.025 if h > 0.08 else 0.0
                segs.append(_block(c, col["cx"], y - h + g, p["cwid"], max(0.004, h - g), tones[j],
                                   name=f"Cost {i + 1} Part {j + 1}", container=plate.id))
            else:
                segs.append(None)
            y -= h
        # labels: value over label in the lane to the left, spread so none touch, each on a quiet leader
        mids = []
        y = base
        for lab, v in s["parts"]:
            mids.append(y - v * k / 2)
            y -= v * k
        hs = p["lanes"][i]
        order = sorted(range(len(mids)), key=lambda j: mids[j])
        ys = _spread([mids[j] for j in order], [hs[j] for j in order], top + 0.24 + p["cap_h"], base - 0.1)
        labels = []
        for o, j in enumerate(order):
            lab, v = s["parts"][j]
            cy = ys[o]
            y0 = cy - hs[j] / 2
            vh = _lh(1, "body_semibold", p["val_pt"], 1.0)
            ve = _cell(c, col["lane"], y0, p["lw"], vh + 0.02, _fmt(v, unit), name=f"Cost {i + 1} Value {j + 1}",
                       size=p["val_pt"], min_size=10.5, font_role="body_semibold", align="r", max_lines=1,
                       color=c.s["text"], number=True, autofit=False, balance=False, **on)
            le = None if p["bare"][i] else \
                _cell(c, col["lane"], y0 + vh + 0.02, p["lw"], hs[j] - vh - 0.02 + 0.02, lab, name=f"Cost {i + 1} Label {j + 1}",
                      size=p["lab_pt"], min_size=10.5, align="r", max_lines=2, line_spacing=1.05,
                      color=c.s["text_secondary"], balance=False, **on)
            a = (col["lane"] + p["lw"] + 0.06, cy)
            b = (col["cx"] - 0.05, mids[j])
            lead = living.link(c, living.Path.line(a, b), name=f"Cost {i + 1} Leader {j + 1}", color=c.s["text_muted"],
                               width=0.8, lit=False, alpha=0.7)
            labels.append((j, ve, le, lead))
        labels.sort(key=lambda t: t[0])
        tw, tx, tpt = p["cwid"] + 0.36, col["cx"] - 0.18, p["tot_pt"]
        if i == lo and ghost is not None:              # over its own stack, clear of the dashed step beside it
            tw, tx = p["cwid"] + 2 * (GHOST_GAP - 0.06), col["cx"] - (GHOST_GAP - 0.06)
            while tpt > 14 and _one_line(_fmt(s["total"], unit), "headline", tpt) > tw - 0.02:
                tpt -= 1
        tot = _cell(c, tx, col["top"] - _lh(1, "headline", tpt, 0.9) - 0.1, tw, _lh(1, "headline", tpt, 0.9) + 0.02,
                    _fmt(s["total"], unit),
                    name=f"Cost {i + 1} Total", size=tpt, min_size=14, font_role="headline", align="ctr",
                    max_lines=1, line_spacing=0.9, color=c.accent_text if i == d["hl"] else c.s["text"],
                    number=i != d["hl"], autofit=False, balance=False, **on)
        name = c.text(col["cx"] - 0.25, base + 0.14, p["cwid"] + 0.5, p["nh"] + 0.04, s["name"], name=f"Cost {i + 1} Name",
                      size=p["name_pt"], min_size=11, font_role="body_semibold", align="ctr", max_lines=2,
                      line_spacing=1.05, color=c.accent_text if i == d["hl"] else c.s["text"], balance=False, **on)
        built.append({"segs": segs, "labels": labels, "total": tot, "name": name})
    floor_rule = _hairline(c, L + 0.32, base, CW - 0.64, name="Cost Floor", alpha=70, container=plate.id)
    if ghost is not None:
        bx = gx + GHOST_W + GHOST_PAD
        cw_ = p["tw"]
        vh = _lh(1, "headline", p["call_pt"], 0.9)
        lh_ = _lh(_n_lines(d["line"], "body", max(12, p["val_pt"]), cw_), "body", max(12, p["val_pt"]), 1.1)
        bh = vh + 0.06 + lh_
        mid = (gtop + gbot) / 2
        y0 = min(max(mid - bh / 2, top + 0.24 + p["cap_h"]), base - bh - 0.06)
        gval = _cell(c, bx, y0, cw_, vh + 0.02, d["value"], name="Cost Difference", size=p["call_pt"], min_size=18,
                     font_role="headline", color=c.accent_text, max_lines=1, line_spacing=0.9, autofit=False,
                     balance=False, **on)
        gline = c.text(bx, y0 + vh + 0.06, cw_, lh_ + 0.04, d["line"], name="Cost Difference Line",
                       size=max(12, p["val_pt"]), min_size=11, color=c.s["text_secondary"], max_lines=3, line_spacing=1.1,
                       balance=False, **on)
    # motion: the plate, then each column from the floor up with its labels, the cheaper one last; then the gap
    m.add(plate, "float_up", "after", dur=520, offset=0.02, level="subtle")
    m.add(cap, "fade", "with", delay=200, dur=360)
    m.add(floor_rule, "wipe", "with", direction="left", delay=200, dur=500)
    order = [i for i in range(n) if i != lo] + [lo]
    for q, i in enumerate(order):
        b = built[i]
        trig = "after" if q == 0 else (m.step if ctx.trigger == "click" else "after")
        first = True
        for j, seg in enumerate(b["segs"]):
            if seg is None:
                continue
            m.add(seg, "wipe", trig if first else "after", direction="bottom", dur=260 if not first else 320, level="subtle")
            first = False
            for jj, ve, le, lead in b["labels"]:
                if jj == j:
                    m.add(lead, "fade", "with", delay=120, dur=260)
                    m.add(ve, "fade", "with", delay=140, dur=300, level="subtle")
                    m.add(le, "fade", "with", delay=160, dur=300, level="subtle")
        m.add(b["total"], "zoom_fade", "after" if not first else trig, dur=420, scale_from=0.85, level="subtle")
        m.add(b["name"], "fade", "with", dur=360, level="subtle")
    if ghost is not None:
        m.add(step, "fade", m.step if ctx.trigger == "click" else "after", dur=240)
        m.add(ghost, "wipe", "after", direction="bottom", dur=520, level="subtle")
        m.add(gval, "zoom_fade", "with", delay=360, dur=480, scale_from=0.85, level="subtle")
        m.add(gline, "fade", "with", delay=480, dur=400, level="subtle")
    source_line(rec_, spec.get("source"))
    return rec_


# ------------------------------------------------------------------ tco: bars
def _bars_plan(spec: dict):
    """Rows, legend and callout, or None: the parts must come from one shared set of at most five labels (the legend
    names them once), and every figure must fit its place."""
    costs = _costs(spec)
    n = len(costs)
    if n not in (2, 3) or n != len(spec.get("costs") or []) or any(not 1 <= len(s["parts"]) <= 5 for s in costs):
        return None
    if any(len({lab for lab, _ in s["parts"]}) != len(s["parts"]) for s in costs):
        return None
    cats = []
    for s in costs:
        for lab, _ in s["parts"]:
            if lab not in cats:
                cats.append(lab)
    if len(cats) > 5 or max(s["total"] for s in costs) <= 0:
        return None
    unit = _unit(spec)
    d = _delta(spec, costs, unit)
    top, bot = TOP, _floor(spec)
    px = 0.32
    x0, x1 = L + px, R - px
    cl = 2.6
    for name_pt, tot_pt, leg_pt, val_pt, call_pt in ((17, 28, 13, 13, 36), (16, 26, 12.5, 12.5, 32), (15, 24, 12, 12, 30),
                                                     (14, 22, 11.5, 11.5, 28), (13, 20, 11, 11, 26)):
        nl = max(max(_one_line(s["name"], "body_semibold", name_pt) for s in costs),
                 max(_one_line(_fmt(s["total"], unit), "headline", tot_pt) for s in costs)) + 0.05
        if nl > 3.0:
            continue
        nl = max(nl, 1.5)
        bx0 = x0 + nl + 0.3
        bx1 = x1 - cl - 0.45
        # the legend: one row of swatches and labels, wrapped to two rows if need be
        items = [0.2 + 0.1 + _one_line(t, "body", leg_pt) for t in cats]
        rows_, cur = [[]], 0.0
        for j, wdt in enumerate(items):
            if rows_[-1] and cur + 0.36 + wdt > bx1 - bx0 + cl:
                rows_.append([])
                cur = 0.0
            rows_[-1].append(j)
            cur += (0.36 if len(rows_[-1]) > 1 else 0.0) + wdt
        if len(rows_) > 2:
            continue
        legh = len(rows_) * _lh(1, "body", leg_pt) + (len(rows_) - 1) * 0.08
        nh = _lh(1, "body_semibold", name_pt, 1.05)
        th = _lh(1, "headline", tot_pt, 0.9)
        rowh = nh + 0.04 + th
        cap_h = _lh(1, "body", 11) + 0.1 if unit["label"] else 0.0
        ytop = top + 0.24 + max(cap_h, 0.0) + legh + 0.28
        avail = bot - 0.24 - ytop
        if n * rowh + (n - 1) * 0.3 > avail:
            continue
        if _one_line(d["value"], "headline", call_pt) > cl - 0.6 or _n_lines(d["line"], "body", 13, cl - 0.6) > 3:
            continue
        return {"costs": costs, "n": n, "cats": cats, "unit": unit, "d": d, "x0": x0, "x1": x1, "cl": cl, "nl": nl,
                "bx0": bx0, "bx1": bx1, "rows": rows_, "legh": legh, "name_pt": name_pt, "tot_pt": tot_pt,
                "leg_pt": leg_pt, "val_pt": val_pt, "call_pt": call_pt, "nh": nh, "th": th, "rowh": rowh,
                "cap_h": cap_h, "ytop": ytop, "avail": avail, "top": top, "bot": bot}
    return None


@form("tco", "bars", fits=lambda s: _bars_plan(s) is not None)
def tco_bars(spec: dict, ctx: Ctx):
    """A horizontal stacked bar per scenario on one scale, the parts coloured by a shared legend; the cheaper bar of
    the pair carries a dashed ghost out to the dearer total and the saving is called out on a lit card at the right.
    Dealt when the scenarios share their part labels (five at most)."""
    from .signature import feature_panel
    from ...core import mix, contrast
    p = _bars_plan(spec)
    if p is None:
        return hand_back("tco", spec, ctx, "tco 'bars' needs the scenarios to share at most five part labels; drawn as "
                         "stacked columns")
    rec_, c, m = _open("tco", spec, ctx, "bars")
    costs, n, cats, unit, d = p["costs"], p["n"], p["cats"], p["unit"], p["d"]
    top, bot = p["top"], p["bot"]
    plate = c.panel(L, top, CW, bot - top, name="Cost Plate")
    on = {"container": plate.id}
    lit_c = _lit(c)
    cap = None
    y = top + 0.24
    if unit["label"]:
        cap = c.text(p["x0"], y, 6.0, _lh(1, "body", 11) + 0.02, unit["label"], name="Cost Unit", size=11, min_size=10.5,
                     color=_caption(c, plate.fill), max_lines=1, autofit=False, balance=False, **on)
        y += p["cap_h"]
    # the shared legend. On a dark plate the series run from the bright mint down to a deep green (2.0 review: four
    # strengths of Cato Green were four near-identical dark greens, the faintest lost in the plate)
    col = c.s["accent"] if c.dark else c.s["brand"]
    k_ = len(cats)
    hi_a, lo_a = 100, (36 if c.dark else 26)
    alphas = [round(hi_a - (hi_a - lo_a) * j / max(1, k_ - 1)) for j in range(k_)]

    def readable(a_: int) -> int:
        # a mid green is where neither black nor white reads well: step a series' strength down until one ink does,
        # over the plate and over the slide alike
        for a2 in range(a_, max(8, a_ - 20), -2):
            fills = (mix(plate.fill or c.bg_hex, col, a2 / 100), mix(c.bg_hex, col, a2 / 100))
            if max(min(contrast(f, k2) for f in fills) for k2 in ("FFFFFF", "000000")) >= 4.6:
                return a2
        return a_
    alphas = [readable(a_) for a_ in alphas]
    legend = []
    lh = _lh(1, "body", p["leg_pt"])
    for r, row in enumerate(p["rows"]):
        lx = p["bx0"]
        ly = y + r * (lh + 0.08)
        for j in row:
            sw = c.shape("roundRect", lx, ly + (lh - 0.2) / 2, 0.2, 0.2, name=f"Legend {j + 1} Swatch", role="diagram",
                         overlap_ok=True, adj=_round(0.2, 0.2, 0.04),
                         fill_raw=fx.linear([(col, 0, alphas[j]), (col, 100, max(8, round(alphas[j] * 0.8)))], 90),
                         line_raw=_edge(col, min(100, alphas[j] + 20), 0.5), effects_raw="", **on)
            tw = _one_line(cats[j], "body", p["leg_pt"]) + 0.06
            t = _cell(c, lx + 0.3, ly, tw, lh + 0.02, cats[j], name=f"Legend {j + 1}", size=p["leg_pt"], min_size=10.5,
                      color=c.s["text_secondary"], max_lines=1, autofit=False, balance=False, **on)
            legend.append((sw, t))
            lx += 0.3 + tw + 0.3
    # rows, centred in the room under the legend
    gap = min(0.6, (p["avail"] - n * p["rowh"]) / max(1, n - 1)) if n > 1 else 0.0
    block = n * p["rowh"] + (n - 1) * gap
    ry = p["ytop"] + (p["avail"] - block) / 2
    k = (p["bx1"] - p["bx0"]) / max(s["total"] for s in costs)
    bt = min(0.7, p["rowh"])
    axis = _hairline(c, p["bx0"] - 0.02, ry - 0.12, block + 0.24, name="Cost Axis", vertical=True, alpha=70,
                     container=plate.id)
    rows = []
    lo, hi = d["lo"], d["hi"]
    for i, s in enumerate(costs):
        yy = ry + i * (p["rowh"] + gap)
        mid = yy + p["rowh"] / 2
        is_hl = i == d["hl"]
        nm = c.text(p["x0"], yy, p["nl"], p["nh"] + 0.02, s["name"], name=f"Cost {i + 1} Name", size=p["name_pt"],
                    min_size=11, font_role="body_semibold", max_lines=1, color=c.accent_text if is_hl else c.s["text"],
                    autofit=False, balance=False, **on)
        tot = _cell(c, p["x0"], yy + p["nh"] + 0.04, p["nl"], p["th"] + 0.02, _fmt(s["total"], unit),
                    name=f"Cost {i + 1} Total", size=p["tot_pt"], min_size=14, font_role="headline", max_lines=1,
                    line_spacing=0.9, color=c.accent_text if is_hl else None, number=not is_hl, autofit=False,
                    balance=False, **on)
        segs, x = [], p["bx0"]
        vals = dict(s["parts"])
        for j, cat in enumerate(cats):
            v = vals.get(cat)
            if not v:
                continue
            w = v * k
            g = 0.025 if w > 0.08 else 0.0
            seg = _block(c, x, mid - bt / 2, max(0.004, w - g), bt, (col, alphas[j]), name=f"Cost {i + 1} Part {j + 1}",
                         horizontal=True, container=plate.id)
            txt = None
            label = _fmt(v, unit)
            if _one_line(label, "body_semibold", p["val_pt"]) + 0.2 <= w - g:
                # the ink that reads on the segment over the plate and over the slide alike: a mid green sits where
                # black and white both only just pass, and the two reads must not disagree
                fills = (mix(plate.fill or c.bg_hex, col, alphas[j] / 100), seg.fill or c.bg_hex)
                ink = max(("FFFFFF", "000000"), key=lambda k2: min(contrast(f, k2) for f in fills))
                txt = _cell(c, x + 0.1, mid - _lh(1, "body_semibold", p["val_pt"]) / 2, w - g - 0.2,
                            _lh(1, "body_semibold", p["val_pt"]) + 0.02, label, name=f"Cost {i + 1} Value {j + 1}",
                            size=p["val_pt"], min_size=10.5, font_role="body_semibold", color=ink, max_lines=1,
                            autofit=False, balance=False, container=seg.id)
            segs.append((seg, txt))
            x += w
        rows.append({"name": nm, "total": tot, "segs": segs, "mid": mid, "end": x})
    # the ghost out to the dearer total, and the saving called out at the right
    ghost = card = link = None
    lights = []
    gx0, gx1 = rows[lo]["end"], rows[hi]["end"]
    cw_ = p["cl"] - 0.6
    vh = _lh(1, "headline", p["call_pt"], 0.9)
    lh_ = _lh(_n_lines(d["line"], "body", 13, cw_), "body", 13, 1.1)
    chh = 0.26 + vh + 0.08 + lh_ + 0.26
    cx0 = p["x1"] - p["cl"] + 0.1
    cy0 = min(max(rows[lo]["mid"] - chh / 2, p["ytop"]), bot - 0.24 - chh)
    card = feature_panel(c, cx0, cy0, p["cl"] - 0.1, chh, name="Cost Saving")
    card.container = plate.id
    gval = _cell(c, cx0 + 0.25, cy0 + 0.26, cw_, vh + 0.02, d["value"], name="Cost Difference", size=p["call_pt"],
                 min_size=18, font_role="headline", color=WHITE, max_lines=1, line_spacing=0.9, autofit=False,
                 balance=False, container=card.id)
    gline = c.text(cx0 + 0.25, cy0 + 0.26 + vh + 0.08, cw_, lh_ + 0.04, d["line"], name="Cost Difference Line", size=13,
                   min_size=11, color=WHITE, max_lines=3, line_spacing=1.1, balance=False, container=card.id)
    if gx1 - gx0 > 0.04:
        ghost = c.shape("rect", gx0 + 0.02, rows[lo]["mid"] - bt / 2, gx1 - gx0 - 0.02, bt, name="Cost Ghost",
                        role="decor", overlap_ok=True, fill_raw=fx.linear([(lit_c, 0, 10), (lit_c, 100, 2)], 0),
                        line_raw=_dashed(lit_c, 70, 1.0), effects_raw="", **on)
        ghost.fill = mix(plate.fill or c.bg_hex, lit_c, 0.06)
    ly = rows[lo]["mid"]
    a = (max(gx0, gx1) + 0.06, ly)
    b = (cx0 - 0.04, min(max(ly, cy0 + 0.2), cy0 + chh - 0.2))
    if b[0] - a[0] > 0.2:
        path = living.Path.line(a, b) if abs(a[1] - b[1]) < 0.01 else \
            living.Path.polyline([a, ((a[0] + b[0]) / 2, a[1]), ((a[0] + b[0]) / 2, b[1]), b])
        link = living.link(c, path, name="Cost Saving Link", color=lit_c, width=1.4)
        lights = living.packets(c, m, path, name="Cost Saving", tail=2, delay=900)
    # motion: the legend, then each bar grows from the axis part by part; then the ghost, the link and the card
    m.add(plate, "float_up", "after", dur=520, offset=0.02, level="subtle")
    m.add(cap, "fade", "with", delay=200, dur=360)
    for q, (sw, t) in enumerate(legend):
        m.add(sw, "zoom_fade", "with", delay=240 + q * 70, dur=300, scale_from=0.5)
        m.add(t, "fade", "with", delay=260 + q * 70, dur=320)
    m.add(axis, "wipe", "with", direction="top", delay=300, dur=480)
    order = [i for i in range(n) if i != lo] + [lo]
    for q, i in enumerate(order):
        r = rows[i]
        trig = "after" if q == 0 else (m.step if ctx.trigger == "click" else "after")
        m.add(r["name"], "fade", trig, dur=360, level="subtle")
        m.add(r["total"], "zoom_fade", "with", delay=80, dur=420, scale_from=0.85, level="subtle")
        for j, (seg, txt) in enumerate(r["segs"]):
            m.add(seg, "wipe", "with", direction="left", delay=160 + j * 220, dur=300, level="subtle")
            m.add(txt, "fade", "with", delay=260 + j * 220, dur=260)
    trig = m.step if ctx.trigger == "click" else "after"
    if ghost is not None:
        m.add(ghost, "wipe", trig, direction="left", dur=480, level="subtle")
        trig = "after"
    m.add(link, "wipe", trig, direction="left", dur=420)
    m.add(card, "zoom_fade", "after" if link is not None else trig, dur=520, scale_from=0.92, level="subtle")
    m.add(gval, "zoom_fade", "with", delay=160, dur=420, scale_from=0.85, level="subtle")
    m.add(gline, "fade", "with", delay=260, dur=380, level="subtle")
    source_line(rec_, spec.get("source"))
    return rec_


# ================================================================== bom
def _bom_lines(spec: dict) -> list[dict]:
    out = []
    for ln in spec.get("lines") or []:
        if isinstance(ln, str):
            ln = {"item": ln}
        if not isinstance(ln, dict):
            continue
        item = str(ln.get("item") or ln.get("name") or "").strip()
        if not item:
            continue
        q = ln.get("qty", ln.get("quantity"))
        qty = "" if q is None or isinstance(q, bool) else (f"{q:,}" if isinstance(q, int) else str(q).strip())
        out.append({"item": item, "qty": qty, "note": str(ln.get("note") or ln.get("text") or "").strip()})
    return out


def _bom_total(spec: dict):
    t = spec.get("total")
    if isinstance(t, dict):
        v = str(t.get("value") or "").strip()
        return (str(t.get("label") or _words(spec, "total", "Total")), v) if v else None
    if t is None or isinstance(t, bool) or not str(t).strip():
        return None
    return (_words(spec, "total", "Total"), f"{t:,}" if isinstance(t, int) else str(t).strip())


# (item, note, quantity, total) in points
_RECEIPT_SIZES = ((22, 16, 26, 34), (20, 15, 24, 32), (19, 14, 22, 30), (18, 13.5, 20, 28), (17, 13, 19, 26),
                  (16, 12.5, 18, 24), (15, 12, 17, 22), (14, 11.5, 16, 21), (13, 11, 15, 20), (12.5, 10.5, 14, 19),
                  (12, 10.5, 13, 18))


def _receipt_plan(spec: dict, lines: list[dict] | None = None):
    """Receipt geometry: the largest type at which every line holds one row (the note under its item where there is
    room, else beside it); spare height loosens the rows. Always returns a plan for 1-10 lines; `ok` is false only
    when even the smallest type is tight."""
    lines = _bom_lines(spec) if lines is None else lines
    n = len(lines)
    if not n:
        return None
    total = _bom_total(spec)
    has_note = any(ln["note"] for ln in lines)
    room = _floor(spec) - TOP
    plan = None
    for item_pt, note_pt, qty_pt, tot_pt in _RECEIPT_SIZES:
        for under in ((True, False) if has_note else (False,)):
            qw = max([_one_line(ln["qty"], "headline", qty_pt) for ln in lines if ln["qty"]] + [0.5])
            tw = _one_line(total[1], "headline", tot_pt) if total else 0.0
            sw = max(2.0, max(qw, tw) + 0.7)                   # the stub, right of the perforation
            pad = 0.42
            iw = CW - sw - 2 * pad + 0.1                      # the item side, from the card's left pad to the perforation
            ih = _lh(1, "body_semibold", item_pt, 1.0)
            nh = _lh(1, "body", note_pt, 1.0)
            qh = _lh(1, "headline", qty_pt, 0.9)
            ok = True
            rows = []
            for ln in lines:
                wi = _one_line(ln["item"], "body_semibold", item_pt)
                wn = _one_line(ln["note"], "body", note_pt) if ln["note"] else 0.0
                if under:
                    ok = ok and wi + 0.6 <= iw and wn <= iw - 0.6
                    rows.append(max(ih + 0.04 + nh, qh))
                else:
                    ok = ok and wi + (0.24 + wn if wn else 0.0) + 0.6 <= iw
                    rows.append(max(ih, qh))
            ncol = None
            if not under and has_note:
                icw = max(_one_line(ln["item"], "body_semibold", item_pt) for ln in lines) + 0.4
                if icw + max(_one_line(ln["note"], "body", note_pt) for ln in lines) + 0.6 <= iw:
                    ncol = icw                                 # the notes' own column, aligned down the receipt
            pitch = 0.14 if under else 0.07
            head = _lh(1, "body_bold", 10.5) + 0.28
            foot = (0.22 + max(_lh(1, "body_semibold", item_pt), _lh(1, "headline", tot_pt, 0.9)) + 0.2) if total else 0.12
            h = 0.2 + head + sum(rows) + pitch * n + foot
            ok = ok and h <= room + 1e-6
            if ok:                                           # spare height loosens the rows, up to a point
                extra = min(0.3, (room - h) / n * 0.6)
                pitch += extra
                h += extra * n
            plan = {"lines": lines, "n": n, "total": total, "under": under, "has_note": has_note, "item_pt": item_pt,
                    "note_pt": note_pt, "qty_pt": qty_pt, "tot_pt": tot_pt, "sw": sw, "pad": pad, "iw": iw, "ih": ih,
                    "nh": nh, "qh": qh, "rows": rows, "pitch": pitch, "head": head, "foot": foot, "h": h,
                    "room": room, "ok": ok, "ncol": ncol}
            if ok:
                return plan
    return plan


@kind("bom", group="data",
      purpose="List what is in the order: each item with its quantity and a short note, and the total at the foot.",
      use_when="A proposal, quote or technical readout that shows what the customer is buying (sockets, licences, "
               "services) line by line. 3-10 `lines`, each an `item`, an optional `qty` and an optional `note`; an "
               "optional `total` (a figure, or {label, value}). Lines without a quantity show as included.",
      required=["headline", "lines"], optional=["total", "words", "kicker", "source"],
      limits={"lines": [3, 10], "item_words": 6, "note_words": 10, "qty_chars": 12},
      motion="The receipt settles; the lines print one after another, each leader running out to its quantity; the "
             "double rule draws and the total lands.",
      original="receipt", signature={"lines"}, aliases=("bill_of_materials", "order_summary"))
def bom(spec: dict, ctx: Ctx):
    """An itemised receipt on one paper-like card: item names with their notes, dotted leaders out to the quantities on
    a perforated stub at the right, a double rule and the total at the foot. Lines with no quantity carry a tick
    ("included"). For the bill of materials or order summary of a proposal."""
    rec_, c, m = _open("bom", spec, ctx)
    lines = clamp_items(_bom_lines(spec), 1, 10, ctx, "bom.lines")
    p = _receipt_plan(spec, lines)
    if p is None:
        source_line(rec_, spec.get("source"))
        return rec_
    if not p["ok"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: bom lines are long for one receipt; shorten the items or notes")
    lines, n, total = p["lines"], p["n"], p["total"]
    pad, sw = p["pad"], p["sw"]
    lit_c = _lit(c)
    y0 = TOP
    h = min(p["h"], p["room"])
    card = c.panel(L, y0, CW, h, name="Receipt")
    on = {"container": card.id}
    px = R - sw                                               # the perforation
    from ...core import mix
    stub = c.shape("rect", px, y0 + 0.06, sw - 0.06, h - 0.12, name="Receipt Stub", role="decor", overlap_ok=True,
                   fill_raw=fx.linear([(lit_c, 0, 9 if c.dark else 6), (lit_c, 100, 3 if c.dark else 2)], 0),
                   line_raw=NOLINE, effects_raw="", **on)
    stub.fill = mix(card.fill or c.bg_hex, lit_c, 0.06)
    perf = living.link(c, living.Path.line((px, y0 + 0.16), (px, y0 + h - 0.16)), name="Receipt Perforation",
                       color=c.s["text_muted"], width=1.2, lit=False, dash="sysDot", alpha=0.8)
    # headings
    hy = y0 + 0.2
    hh = _lh(1, "body_bold", 10.5)
    cap = _caption(c, card.fill)
    h1 = c.text(L + pad, hy, 3.0, hh + 0.02, _words(spec, "item", "Item").upper(), name="Receipt Heading Item", size=10.5,
                min_size=10.5, font_role="body_bold", color=cap, spacing=1.6, max_lines=1, fit=False, autofit=False,
                balance=False, **on)
    h2 = c.text(px + 0.3, hy, sw - 0.3 - pad, hh + 0.02, _words(spec, "qty", "Qty").upper(), name="Receipt Heading Qty",
                size=10.5, min_size=10.5, font_role="body_bold", color=cap, spacing=1.6, align="r", max_lines=1, fit=False,
                autofit=False, balance=False, **on)
    rule = _hairline(c, L + pad, hy + hh + 0.11, CW - 2 * pad, name="Receipt Head Rule", alpha=70, container=card.id)
    y = y0 + 0.2 + p["head"] + p["pitch"] / 2
    rows = []
    for i, (ln, rh) in enumerate(zip(lines, p["rows"])):
        cy_item = y + (rh - (p["ih"] + (0.04 + p["nh"] if p["under"] else 0.0))) / 2
        it = c.text(L + pad, cy_item, _one_line(ln["item"], "body_semibold", p["item_pt"]) + 0.08, p["ih"] + 0.02,
                    ln["item"], name=f"Receipt Item {i + 1}", size=p["item_pt"], min_size=10.5, font_role="body_semibold",
                    max_lines=1, autofit=False, balance=False, **on)
        it.meta["tabular"] = True
        end = L + pad + _one_line(ln["item"], "body_semibold", p["item_pt"])
        note = None
        if ln["note"]:
            if p["under"]:
                note = _cell(c, L + pad, cy_item + p["ih"] + 0.04, p["iw"] - 0.6, p["nh"] + 0.02, ln["note"],
                             name=f"Receipt Note {i + 1}", size=p["note_pt"], min_size=10.5, color=c.s["text_secondary"],
                             max_lines=1, autofit=False, balance=False, **on)
            else:
                nw = _one_line(ln["note"], "body", p["note_pt"]) + 0.08
                ny = cy_item + (p["ih"] - _lh(1, "body", p["note_pt"], 1.0)) * 0.72
                nx = L + pad + p["ncol"] if p["ncol"] is not None else end + 0.24
                note = _cell(c, nx, ny, nw, p["nh"] + 0.02, ln["note"], name=f"Receipt Note {i + 1}",
                             size=p["note_pt"], min_size=10.5, color=c.s["text_secondary"], max_lines=1, autofit=False,
                             balance=False, **on)
                end = nx + nw - 0.08
        ly = cy_item + p["ih"] * 0.72
        qty = tick = None
        if ln["qty"]:
            qy = cy_item + p["ih"] * 0.78 - p["qh"] * 0.8
            qty = _cell(c, px + 0.3, qy, sw - 0.3 - pad, p["qh"] + 0.02, ln["qty"], name=f"Receipt Qty {i + 1}",
                        size=p["qty_pt"], min_size=12, font_role="headline", align="r", max_lines=1, line_spacing=0.9,
                        number=True, autofit=False, balance=False, **on)
        else:
            d = 0.26
            tick = _tick(c, R - pad - d / 2, ly - 0.05, d, name=f"Receipt Tick {i + 1}", color=lit_c, container=card.id)
        a, b = (end + 0.14, ly), (px - 0.14, ly)
        lead = None
        if b[0] - a[0] > 0.3:
            lead = living.link(c, living.Path.line(a, b), name=f"Receipt Leader {i + 1}", color=c.s["text_muted"],
                               width=1.0, lit=False, dash="sysDot", alpha=0.75)
        rows.append({"item": it, "note": note, "qty": qty, "tick": tick, "lead": lead})
        y += rh + p["pitch"]
    foot = []
    if total:
        fy = y - p["pitch"] / 2 + 0.07
        r1 = _hairline(c, L + pad, fy, CW - 2 * pad, name="Receipt Foot Rule 1", alpha=80, container=card.id)
        r2 = _hairline(c, L + pad, fy + 0.06, CW - 2 * pad, name="Receipt Foot Rule 2", alpha=80, container=card.id)
        th = _lh(1, "headline", p["tot_pt"], 0.9)
        ty = fy + 0.18
        tl = c.text(L + pad, ty + (th - p["ih"]) * 0.75, 6.0, p["ih"] + 0.02, total[0], name="Receipt Total Label",
                    size=p["item_pt"], min_size=11, font_role="body_semibold", max_lines=1, autofit=False, balance=False, **on)
        tv = _cell(c, px + 0.3, ty, sw - 0.3 - pad, th + 0.02, total[1], name="Receipt Total", size=p["tot_pt"],
                   min_size=14, font_role="headline", color=c.s["accent"] if c.dark else "005543", align="r",
                   max_lines=1, line_spacing=0.9,
                   autofit=False, balance=False, **on)
        foot = [r1, r2, tl, tv]
    # motion: the receipt, its headings, then each line prints with its leader; the total last
    m.add(card, "float_up", "after", dur=520, offset=0.03, level="subtle")
    m.add(stub, "fade", "with", delay=160, dur=400)
    m.add(perf, "wipe", "with", direction="top", delay=200, dur=600)
    m.add(h1, "fade", "with", delay=240, dur=320)
    m.add(h2, "fade", "with", delay=240, dur=320)
    m.add(rule, "wipe", "with", direction="left", delay=260, dur=420)
    for i, r in enumerate(rows):
        dl = 380 + i * 150
        m.add(r["item"], "fade", "with", delay=dl, dur=300, level="subtle")
        m.add(r["note"], "fade", "with", delay=dl + 60, dur=300, level="subtle")
        m.add(r["lead"], "wipe", "with", direction="left", delay=dl + 80, dur=360)
        m.add(r["qty"], "zoom_fade", "with", delay=dl + 260, dur=320, scale_from=0.8, level="subtle")
        for e in r["tick"] or []:
            m.add(e, "zoom_fade", "with", delay=dl + 260, dur=300, scale_from=0.4)
    if foot:
        trig = m.step if ctx.trigger == "click" else "after"
        m.add(foot[0], "wipe", trig, direction="left", dur=420)
        m.add(foot[1], "wipe", "with", direction="left", delay=80, dur=420)
        m.add(foot[2], "fade", "with", delay=200, dur=360, level="subtle")
        m.add(foot[3], "zoom_fade", "with", delay=260, dur=480, scale_from=0.85, level="subtle")
    source_line(rec_, spec.get("source"))
    return rec_


# ------------------------------------------------------------------ bom: shelf
_SHELF_SIZES = ((28, 18, 22), (26, 17, 20), (24, 17, 18), (22, 16, 17), (20, 15, 16), (19, 14, 15), (18, 13.5, 14), (17, 13, 13.5), (16, 12.5, 13), (15, 12, 12.5), (14, 11.5, 12),
                (13, 11, 11.5))


def _shelf_plan(spec: dict):
    """Shelves and tiles, or None: every line needs a quantity (its badge), notes on every line or none, and the
    tiles must hold their words."""
    lines = _bom_lines(spec)
    n = len(lines)
    if not 3 <= n <= 10 or n != len(spec.get("lines") or []) or any(not ln["qty"] for ln in lines):
        return None
    notes = [bool(ln["note"]) for ln in lines]
    if any(notes) != all(notes):
        return None
    has_note = all(notes)
    total = _bom_total(spec)
    slots = n + (1 if total else 0)
    shelves = 1 if slots <= 5 else 2
    per = -(-slots // shelves)
    g = 0.24
    tw = (CW - g * (per - 1)) / per
    pad = 0.24
    iw = tw - 2 * pad
    room = _floor(spec) - TOP
    for item_pt, note_pt, badge_pt in _SHELF_SIZES:
        if any(_broken(ln["item"], "body_semibold", item_pt, iw) or _n_lines(ln["item"], "body_semibold", item_pt, iw) > 2
               for ln in lines):
            continue
        bw_max = max(_one_line(ln["qty"], "body_bold", badge_pt) for ln in lines) + 0.36
        if bw_max > tw - 0.3:
            continue
        in_ = max(_n_lines(ln["item"], "body_semibold", item_pt, iw) for ln in lines)
        nn = max((_n_lines(ln["note"], "body", note_pt, iw) for ln in lines if ln["note"]), default=0)
        if nn > 4:
            continue
        ih = _lh(in_, "body_semibold", item_pt, 1.1)
        nh = _lh(nn, "body", note_pt, 1.15) if nn else 0.0
        bh = _lh(1, "body_bold", badge_pt) + 0.14
        tile_h = 0.24 + bh * 0.5 + ih + (0.1 + nh if nn else 0.0) + 0.26
        shelf_h = bh / 2 + tile_h + 0.14 + 0.36
        if shelves * shelf_h - 0.36 > room:
            continue
        return {"lines": lines, "n": n, "total": total, "shelves": shelves, "per": per, "g": g, "tw": tw, "pad": pad,
                "iw": iw, "item_pt": item_pt, "note_pt": note_pt, "badge_pt": badge_pt, "ih": ih, "nh": nh, "bh": bh,
                "tile_h": tile_h, "shelf_h": shelf_h, "has_note": has_note, "room": room}
    return None


@form("bom", "shelf", fits=lambda s: _shelf_plan(s) is not None)
def bom_shelf(spec: dict, ctx: Ctx):
    """The items as tiles standing on shelves, each with its quantity on a badge pinned to its corner; the total takes
    the last place on the last shelf, lit. Dealt when every line has a quantity."""
    from .signature import feature_panel
    p = _shelf_plan(spec)
    if p is None:
        return hand_back("bom", spec, ctx, "bom 'shelf' needs a quantity on every line and short items; drawn as a receipt")
    rec_, c, m = _open("bom", spec, ctx, "shelf")
    lines, per, tw, g, pad, iw = p["lines"], p["per"], p["tw"], p["g"], p["pad"], p["iw"]
    lit_c = _lit(c)
    block = p["shelves"] * p["shelf_h"] - 0.36
    y = TOP + max(0.0, (p["room"] - block) / 2)
    tiles, planks, total_el = [], [], None
    slots = [("line", i) for i in range(len(lines))] + ([("total", 0)] if p["total"] else [])
    for s in range(p["shelves"]):
        row = slots[s * per:(s + 1) * per]
        ty = y + p["bh"] / 2
        base = ty + p["tile_h"]
        plank = c.shape("rect", L - 0.1, base, CW + 0.2, 0.13, name=f"Shelf {s + 1}", role="decor", overlap_ok=True,
                        fill_raw=fx.linear([(lit_c, 0, 70 if c.dark else 55), (c.s["brand"], 100, 40 if c.dark else 30)], 90),
                        line_raw=_edge(lit_c, 60, 0.5), effects_raw="")
        shadow = c.shape("rect", L - 0.1, base + 0.13, CW + 0.2, 0.2, name=f"Shelf {s + 1} Shadow", role="decor",
                         overlap_ok=True, fill_raw=fx.linear([(c.s["text_muted"], 0, 22 if c.dark else 16),
                                                               (c.s["text_muted"], 100, 0)], 90), line_raw=NOLINE,
                         effects_raw="")
        planks.append((plank, shadow))
        for q, (kind_, i) in enumerate(row):
            x = L + q * (tw + g) if kind_ == "line" else R - tw
            if kind_ == "total":
                card = feature_panel(c, x, ty, tw, p["tile_h"], name="Shelf Total")
                lab = c.text(x + pad, ty + 0.3, iw, _lh(1, "body_semibold", p["item_pt"]) + 0.02, p["total"][0],
                             name="Shelf Total Label", size=p["item_pt"], min_size=11, font_role="body_semibold",
                             color=WHITE, max_lines=1, autofit=False, balance=False, container=card.id)
                vh = _lh(1, "headline", p["item_pt"] * 1.7, 0.9)
                val = _cell(c, x + pad, ty + p["tile_h"] - 0.26 - vh, iw, vh + 0.02, p["total"][1], name="Shelf Total Value",
                            size=p["item_pt"] * 1.7, min_size=14, font_role="headline", color=WHITE, max_lines=1,
                            line_spacing=0.9, balance=False, container=card.id)
                total_el = (card, lab, val)
                continue
            ln = lines[i]
            card = c.panel(x, ty, tw, p["tile_h"], name=f"Shelf Item {i + 1}")
            on = {"container": card.id}
            bw = _one_line(ln["qty"], "body_bold", p["badge_pt"]) + 0.36
            badge = c.shape("roundRect", x + tw - bw - 0.18, ty - p["bh"] / 2, bw, p["bh"], name=f"Shelf Badge {i + 1}",
                            role="diagram", overlap_ok=True, fill=c.s["brand"], adj={"adj": 50000})
            badge.container = card.id
            bt = _cell(c, x + tw - bw - 0.18, ty - p["bh"] / 2 + 0.07, bw, p["bh"] - 0.12, ln["qty"],
                       name=f"Shelf Qty {i + 1}", size=p["badge_pt"], min_size=10.5, font_role="body_bold",
                       color=c.ink(c.s["brand"]), align="ctr", max_lines=1, autofit=False, balance=False,
                       container=badge.id)
            yy = ty + 0.24 + p["bh"] / 2
            it = c.text(x + pad, yy, iw, p["ih"] + 0.04, ln["item"], name=f"Shelf Item {i + 1} Name", size=p["item_pt"],
                        min_size=11, font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False, **on)
            nt = None
            if ln["note"]:
                nt = c.text(x + pad, yy + p["ih"] + 0.1, iw, p["nh"] + 0.04, ln["note"], name=f"Shelf Item {i + 1} Note",
                            size=p["note_pt"], min_size=10.5, color=c.s["text_secondary"], line_spacing=1.15, max_lines=4,
                            balance=False, **on)
            tiles.append({"card": card, "badge": badge, "qty": bt, "item": it, "note": nt, "shelf": s})
        y += p["shelf_h"]
    # motion: each shelf slides in, its tiles drop onto it, the badges pop; the total lands last
    for s, (plank, shadow) in enumerate(planks):
        trig = "after" if s == 0 else (m.step if ctx.trigger == "click" else "after")
        m.add(plank, "wipe", trig, direction="left", dur=480, level="subtle")
        m.add(shadow, "fade", "with", delay=200, dur=400)
        for q, t in enumerate(x for x in tiles if x["shelf"] == s):
            dl = 240 + q * 140
            m.add(t["card"], "float_up", "with", delay=dl, dur=460, offset=0.05, level="subtle")
            m.add(t["item"], "fade", "with", delay=dl + 160, dur=320, level="subtle")
            m.add(t["note"], "fade", "with", delay=dl + 220, dur=320, level="subtle")
            m.add(t["badge"], "zoom_fade", "with", delay=dl + 300, dur=320, scale_from=0.4)
            m.add(t["qty"], "fade", "with", delay=dl + 360, dur=260)
    if total_el:
        card, lab, val = total_el
        m.add(card, "zoom_fade", m.step if ctx.trigger == "click" else "after", dur=520, scale_from=0.92, level="subtle")
        m.add(lab, "fade", "with", delay=160, dur=320, level="subtle")
        m.add(val, "zoom_fade", "with", delay=240, dur=420, scale_from=0.85, level="subtle")
        living.halo(c, m, card, prst="roundRect", adj=_round(card.w + 0.14, card.h + 0.14, c.radius() + 0.07), pad=0.07,
                    delay=700)
    source_line(rec_, spec.get("source"))
    return rec_


# ================================================================== commitments
def _commits(spec: dict) -> list[dict]:
    out = []
    for cm in spec.get("commitments") or []:
        if not isinstance(cm, dict):
            continue
        metric = str(cm.get("metric") if cm.get("metric") is not None else (cm.get("value") or "")).strip()
        title = str(cm.get("title") or "").strip()
        if not metric or not title:
            continue
        out.append({"metric": metric, "title": title, "text": str(cm.get("text") or "").strip(),
                    "miss": str(cm.get("if_missed") or "").strip(), "hl": bool(cm.get("highlight"))})
    seen = False
    for cm in out:                                     # one lit commitment at most: the first one flagged
        cm["hl"], seen = cm["hl"] and not seen, seen or cm["hl"]
    return out


# (seal diameter, metric, title, text, if-missed) in inches and points, per count
_SEAL_SIZES = {
    2: ((2.1, 40, 21, 16, 13), (2.0, 36, 20, 15, 12.5), (1.9, 32, 19, 14.5, 12), (1.8, 30, 18, 14, 12), (1.7, 28, 17, 13, 11.5)),
    3: ((1.9, 34, 19, 15, 12.5), (1.8, 32, 18, 14.5, 12), (1.7, 30, 17, 14, 12), (1.6, 28, 16, 13, 11.5), (1.5, 26, 15, 12.5, 11)),
    4: ((1.7, 30, 17, 14, 12), (1.6, 28, 16, 13.5, 11.5), (1.5, 26, 15, 13, 11.5), (1.45, 24, 14.5, 12.5, 11), (1.4, 22, 14, 12, 11)),
    5: ((1.7, 26, 16, 13, 11.5), (1.6, 24, 15, 12.5, 11.5), (1.5, 22, 14, 12, 11), (1.4, 20, 13.5, 11.5, 11), (1.3, 19, 13, 11, 10.5)),
}
SEAL_T = 0.1                         # the Ring's thickness as a share of the seal's diameter
MISS_LAB = 0.26                      # the small "If missed" label over a remedy, and the air under it


def _caps_w(text: str, size: float = 10.5, spacing: float = 1.4) -> float:
    return textfit.width_pt(plain(text).upper(), "body_semibold", size, spacing) / 72 + 0.06


def _seals_plan(spec: dict, items: list[dict] | None = None):
    items = _commits(spec) if items is None else items
    n = len(items)
    if not 2 <= n <= 5:
        return None
    cw = CW / n
    pad = 0.3 if n <= 3 else 0.22
    iw = cw - 2 * pad
    room = _floor(spec) - TOP
    has_text = any(cm["text"] for cm in items)
    has_miss = any(cm["miss"] for cm in items)
    miss_lab = _words(spec, "if_missed", "If missed")
    plan = None
    for d, met_pt, tit_pt, txt_pt, mis_pt in _SEAL_SIZES[n]:
        inner = d * (1 - 2 * SEAL_T) * 0.8
        mpt = met_pt
        while mpt > 16 and max(_one_line(cm["metric"], "headline", mpt) for cm in items) > inner:
            mpt -= 1
        tn = max(_n_lines(cm["title"], "body_semibold", tit_pt, iw) for cm in items)
        xn = max((_n_lines(cm["text"], "body", txt_pt, iw) for cm in items if cm["text"]), default=0)
        # the remedy is the point of the row: a small label over it, the remedy itself semibold in the text colour
        # (2.0 review: "If missed: ..." was the faintest, smallest line on the slide, and wrapped)
        mis_pt = max(mis_pt, min(txt_pt, 13))
        mn = max((_n_lines(cm["miss"], "body_semibold", mis_pt, iw) for cm in items if cm["miss"]), default=0)
        th = _lh(tn, "body_semibold", tit_pt, 1.1)
        xh = _lh(xn, "body", txt_pt, 1.15) if xn else 0.0
        mh = (MISS_LAB + _lh(mn, "body_semibold", mis_pt, 1.1)) if mn else 0.0
        body = d / 2 + 0.24 + th + (0.12 + xh if xh else 0.0) + (0.16 + mh if mh else 0.0) + 0.32
        h = d / 2 + body
        broken = any(_broken(cm["title"], "body_semibold", tit_pt, iw) or _broken(cm["text"], "body", txt_pt, iw)
                     for cm in items)
        ok = (max(_one_line(cm["metric"], "headline", mpt) for cm in items) <= inner and tn <= 2 and xn <= 5
              and mn <= 3 and not broken and h <= room + 1e-6 and _caps_w(miss_lab) <= iw)
        plan = {"items": items, "n": n, "cw": cw, "pad": pad, "iw": iw, "d": d, "met_pt": mpt, "tit_pt": tit_pt,
                "txt_pt": txt_pt, "mis_pt": mis_pt, "th": th, "xh": xh, "mh": mh, "body": body, "h": h, "room": room,
                "has_text": has_text, "has_miss": has_miss, "miss_lab": miss_lab, "ok": ok}
        if ok:
            break
    return plan


@kind("commitments", group="proof",
      purpose="State what is promised in numbers: each commitment a figure and what it means, and what happens if "
              "it is missed.",
      use_when="A proposal, contract summary or executive readout that sets out service levels or guarantees. 2-5 "
               "`commitments`, each a `metric` (\"99.999%\", \"4h\"), a `title` and an optional `text`; add "
               "`if_missed` to say the remedy, and `highlight: true` on the one to light.",
      required=["headline", "commitments"], optional=["words", "kicker", "source"],
      limits={"commitments": [2, 5], "metric_chars": 8, "title_words": 6, "text_words": 12, "if_missed_words": 10},
      motion="The charter plate settles; the seals press onto its edge one by one, each Ring turning in; the promises "
             "fade up under them.",
      original="seals", signature={"commitments"}, aliases=("sla", "service_levels", "promises"))
def commitments(spec: dict, ctx: Ctx):
    """Each commitment as a round seal built from the Ring, its number at the centre, pressed onto the top edge of the
    plate that carries the promises: the title, what it covers and, when given, what happens if it is missed. One
    seal can be lit. For the service levels page of a proposal or a contract summary."""
    rec_, c, m = _open("commitments", spec, ctx)
    items = clamp_items(_commits(spec), 2, 5, ctx, "commitments.commitments")
    p = _seals_plan(spec, items)
    if p is None:
        source_line(rec_, spec.get("source"))
        return rec_
    if not p["ok"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: commitments hold more words than the seals' columns; shorten them")
    items, n, cw, pad, iw, d = p["items"], p["n"], p["cw"], p["pad"], p["iw"], p["d"]
    y_top = TOP + max(0.0, (p["room"] - p["h"]) / 2 - 0.05)
    py = y_top + d / 2                                   # the plate's top edge runs through the seals' centres
    plate = c.panel(L, py, CW, p["body"], name="Charter Plate", overlap_ok=True)
    divs = []
    for i in range(1, n):
        divs.append(_hairline(c, L + i * cw, py + d / 2 + 0.16, p["body"] - d / 2 - 0.4, name=f"Charter Divider {i}",
                              vertical=True, alpha=55, container=plate.id))
    seals = []
    for i, cm in enumerate(items):
        cx = L + (i + 0.5) * cw
        lit = cm["hl"]
        if lit:
            disc = _lit_disc(c, cx, py, d, name=f"Seal {i + 1}")
        else:
            disc = c.shape("ellipse", cx - d / 2, py - d / 2, d, d, name=f"Seal {i + 1}", role="diagram", overlap_ok=True,
                           fill=c.s["panel"])
        ring = c.ring(cx, py, d, name=f"Seal {i + 1} Ring", color=WHITE if lit else c.s["brand"], thickness=SEAL_T,
                      role="diagram")[0]
        ring.container = disc.id
        orb = living.orbit(c, m, cx, py, d * (1 - 2 * SEAL_T) - 0.12, name=f"Seal {i + 1} Rim",
                           color=WHITE if lit else c.s["brand"],
                           alpha=45, width=0.9, period=40000 + i * 4000, delay=600 + i * 200)
        mh = _lh(1, "headline", p["met_pt"], 0.9)
        inner = d * (1 - 2 * SEAL_T) * 0.84
        met = _cell(c, cx - inner / 2, py - mh / 2 - 0.02, inner, mh + 0.04, cm["metric"], name=f"Seal {i + 1} Metric",
                    size=p["met_pt"], min_size=16, font_role="headline", align="ctr", max_lines=1, line_spacing=0.9,
                    color=WHITE if lit else None, number=not lit, autofit=False, balance=False, container=disc.id)
        yy = py + d / 2 + 0.24
        x = L + i * cw + pad
        tit = c.text(x, yy, iw, p["th"] + 0.04, cm["title"], name=f"Seal {i + 1} Title", size=p["tit_pt"], min_size=12,
                     font_role="body_semibold", align="ctr", line_spacing=1.1, max_lines=2,
                     color=c.accent_text if lit else c.s["text"], balance=False, container=plate.id)
        yy += p["th"] + 0.12
        txt = mis = None
        if p["xh"]:
            if cm["text"]:
                txt = c.text(x, yy, iw, p["xh"] + 0.04, cm["text"], name=f"Seal {i + 1} Text", size=p["txt_pt"],
                             min_size=10.5, align="ctr", line_spacing=1.15, max_lines=5, color=c.s["text_secondary"],
                             balance=False, container=plate.id)
            yy += p["xh"] + 0.16
        if p["mh"] and cm["miss"]:
            lab = c.text(x, yy, iw, 0.22, plain(p["miss_lab"]).upper(), name=f"Seal {i + 1} If Missed Label", size=10.5,
                         font_role="body_semibold", spacing=1.4, align="ctr", anchor="ctr", max_lines=1, fit=False,
                         autofit=False, color=c.s["text_secondary"], balance=False, container=plate.id)
            mis = c.text(x, yy + MISS_LAB, iw, p["mh"] - MISS_LAB + 0.04, cm["miss"], name=f"Seal {i + 1} If Missed",
                         size=p["mis_pt"], min_size=10.5, font_role="body_semibold", align="ctr", line_spacing=1.1,
                         max_lines=3, color=c.s["text"], balance=True, container=plate.id)
            mis = [lab, mis]
        seals.append({"lit": lit, "disc": disc, "ring": ring, "orb": orb, "met": met, "tit": tit, "txt": txt, "mis": mis})
    # motion: the plate, then the seals press on one by one, each Ring wheeling in; the promise under each fades up
    m.add(plate, "float_up", "after", dur=520, offset=0.03, level="subtle")
    for e in divs:
        m.add(e, "fade", "with", delay=240, dur=400)
    for i, s in enumerate(seals):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "after")
        m.add(s["disc"], "zoom_fade", trig, dur=460, scale_from=1.25 if not s["lit"] else 1.35, level="subtle")
        m.add(s["ring"], "wheel", "with", delay=120, dur=620)
        m.add(s["met"], "zoom_fade", "with", delay=260, dur=420, scale_from=0.8, level="subtle")
        m.add(s["tit"], "fade", "with", delay=360, dur=380, level="subtle")
        m.add(s["txt"], "fade", "with", delay=440, dur=380, level="subtle")
        for e in s["mis"] or []:
            m.add(e, "fade", "with", delay=520, dur=380, level="subtle")
        if s["lit"]:
            living.halo(c, m, s["disc"], prst="ellipse", pad=0.08, delay=800)
    source_line(rec_, spec.get("source"))
    return rec_


# ------------------------------------------------------------------ commitments: rows
_ROW_SIZES = ((44, 20, 15, 15), (40, 19, 14.5, 14.5), (36, 18, 14, 14), (32, 17, 13.5, 13.5), (30, 16, 13, 13),
              (28, 15, 12.5, 12.5), (26, 14, 12, 12), (24, 13.5, 11.5, 11.5))


def _rows_plan(spec: dict):
    """The ledger, or None: every commitment needs `if_missed` (the right-hand column), and the rows must fit."""
    items = _commits(spec)
    n = len(items)
    if not 2 <= n <= 5 or n != len(spec.get("commitments") or []) or any(not cm["miss"] for cm in items):
        return None
    texts = [bool(cm["text"]) for cm in items]
    if any(texts) != all(texts):
        return None
    room = _floor(spec) - TOP
    pw = 3.9 if n <= 3 else 3.6
    for met_pt, tit_pt, txt_pt, mis_pt in _ROW_SIZES:
        mw = max(_one_line(cm["metric"], "headline", met_pt) for cm in items) + 0.1
        if mw > 3.2:
            continue
        tx = L + mw + 0.4
        tw = R - pw - 0.4 - tx
        iw = pw - 0.6
        head = _lh(1, "body_bold", 10.5) + 0.3
        for inline in ((False, True) if any(texts) else (False,)):
            # the promise's text under its title, or (when rows are short of height) beside it on one line
            rows, bad = [], False
            for cm in items:
                tn = _n_lines(cm["title"], "body_semibold", tit_pt, tw)
                xn = _n_lines(cm["text"], "body", txt_pt, tw) if cm["text"] else 0
                mn = _n_lines(cm["miss"], "body", mis_pt, iw)
                if tn > 2 or xn > 3 or mn > 4 or _broken(cm["miss"], "body", mis_pt, iw):
                    bad = True
                    break
                if inline:
                    if _one_line(cm["title"], "body_semibold", tit_pt) + 0.22 + _one_line(cm["text"], "body", txt_pt) > tw:
                        bad = True
                        break
                    left = _lh(1, "body_semibold", tit_pt, 1.1)
                else:
                    left = _lh(tn, "body_semibold", tit_pt, 1.1) + (0.08 + _lh(xn, "body", txt_pt, 1.15) if xn else 0.0)
                rows.append({"left": left, "miss": _lh(mn, "body", mis_pt, 1.15), "tn": tn, "xn": xn,
                             "h": max(_lh(1, "headline", met_pt, 0.9), left, _lh(mn, "body", mis_pt, 1.15))})
            if bad:
                continue
            gap = 0.24
            h = head + sum(r["h"] for r in rows) + gap * n + 0.1
            if h > room:
                continue
            gap = min(0.6, gap + (room - h) / n * 0.5)          # spare room loosens the rows a little
            return {"items": items, "n": n, "pw": pw, "met_pt": met_pt, "tit_pt": tit_pt, "txt_pt": txt_pt,
                    "mis_pt": mis_pt, "mw": mw, "tx": tx, "tw": tw, "iw": iw, "head": head, "rows": rows, "gap": gap,
                    "inline": inline, "h": head + sum(r["h"] for r in rows) + gap * n + 0.1, "room": room}
    return None


@form("commitments", "rows", fits=lambda s: _rows_plan(s) is not None)
def commitments_rows(spec: dict, ctx: Ctx):
    """A ledger of commitments: the number large at the left, the promise beside it, and what happens if it is missed
    on a panel down the right, one line per row. Dealt when every commitment says what happens if it is missed."""
    p = _rows_plan(spec)
    if p is None:
        return hand_back("commitments", spec, ctx, "commitments 'rows' needs `if_missed` on every commitment; drawn as seals")
    rec_, c, m = _open("commitments", spec, ctx, "rows")
    items, n, pw = p["items"], p["n"], p["pw"]
    y0 = TOP + max(0.0, (p["room"] - p["h"]) / 2 - 0.05)
    px = R - pw
    panel = c.panel(px, y0, pw, p["h"], name="Remedy Panel")
    hh = _lh(1, "body_bold", 10.5)
    cap = _caption(c)
    h1 = c.text(L, y0 + 0.14, 3.0, hh + 0.02, _words(spec, "commitment", "Commitment").upper(), name="Ledger Heading",
                size=10.5, min_size=10.5, font_role="body_bold", color=cap, spacing=1.6, max_lines=1, fit=False,
                autofit=False, balance=False)
    h2 = c.text(px + 0.3, y0 + 0.14, pw - 0.6, hh + 0.02, _words(spec, "if_missed", "If missed").upper(),
                name="Remedy Heading", size=10.5, min_size=10.5, font_role="body_bold", color=c.accent_text, spacing=1.6,
                max_lines=1, fit=False, autofit=False, balance=False, container=panel.id)
    y = y0 + p["head"]
    rows = []
    for i, (cm, r) in enumerate(zip(items, p["rows"])):
        rule = _hairline(c, L, y, px - L - 0.2, name=f"Ledger Rule {i + 1}", alpha=60)
        prule = _hairline(c, px + 0.3, y, pw - 0.6, name=f"Remedy Rule {i + 1}", alpha=45, container=panel.id)
        yy = y + p["gap"] / 2
        mh = _lh(1, "headline", p["met_pt"], 0.9)
        any_hl = any(x["hl"] for x in items)              # with one lit, the others step back to the text colour
        met = _cell(c, L, yy - 0.02, p["mw"] + 0.1, mh + 0.04, cm["metric"], name=f"Ledger Metric {i + 1}",
                    size=p["met_pt"], min_size=16, font_role="headline", max_lines=1, line_spacing=0.9,
                    color=c.accent_text if cm["hl"] else (c.s["text"] if any_hl else None),
                    number=cm["hl"] or not any_hl, autofit=False, balance=False)
        th = _lh(r["tn"], "body_semibold", p["tit_pt"], 1.1)
        tw_ = _one_line(cm["title"], "body_semibold", p["tit_pt"])
        tit = _cell(c, p["tx"], yy, tw_ + 0.08 if (p["inline"] and cm["text"]) else p["tw"], th + 0.04, cm["title"],
                    name=f"Ledger Title {i + 1}", size=p["tit_pt"], min_size=12, font_role="body_semibold",
                    line_spacing=1.1, max_lines=2, autofit=False, balance=False)
        txt = None
        if cm["text"] and p["inline"]:
            xh = _lh(1, "body", p["txt_pt"], 1.15)
            txt = _cell(c, p["tx"] + tw_ + 0.22, yy + (th - xh) * 0.75, p["tw"] - tw_ - 0.22, xh + 0.04, cm["text"],
                        name=f"Ledger Text {i + 1}", size=p["txt_pt"], min_size=10.5, line_spacing=1.15, max_lines=1,
                        color=c.s["text_secondary"], autofit=False, balance=False)
        elif cm["text"]:
            xh = _lh(r["xn"], "body", p["txt_pt"], 1.15)
            txt = _cell(c, p["tx"], yy + th + 0.08, p["tw"], xh + 0.04, cm["text"], name=f"Ledger Text {i + 1}",
                         size=p["txt_pt"], min_size=10.5, line_spacing=1.15, max_lines=3, color=c.s["text_secondary"],
                         balance=False)
        mis = _cell(c, px + 0.3, yy, p["iw"], r["miss"] + 0.04, cm["miss"], name=f"Remedy {i + 1}", size=p["mis_pt"],
                     min_size=10.5, line_spacing=1.15, max_lines=4, balance=False, container=panel.id)
        rows.append({"rule": rule, "prule": prule, "met": met, "tit": tit, "txt": txt, "mis": mis, "lit": cm["hl"]})
        y += r["h"] + p["gap"]
    # motion: the headings and the panel, then each row writes in left to right: number, promise, remedy
    m.add(panel, "float_up", "after", dur=520, offset=0.03, level="subtle")
    m.add(h1, "fade", "with", delay=120, dur=320)
    m.add(h2, "fade", "with", delay=160, dur=320)
    for i, r in enumerate(rows):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "after")
        m.add(r["rule"], "wipe", trig, direction="left", dur=420)
        m.add(r["prule"], "wipe", "with", direction="left", delay=200, dur=360)
        m.add(r["met"], "zoom_fade", "with", delay=120, dur=440, scale_from=0.8, level="subtle")
        m.add(r["tit"], "fade", "with", delay=240, dur=360, level="subtle")
        m.add(r["txt"], "fade", "with", delay=300, dur=360, level="subtle")
        m.add(r["mis"], "fade", "with", delay=380, dur=380, level="subtle")
    source_line(rec_, spec.get("source"))
    return rec_


# ================================================================== samples for `python -m cps.formcheck`
_PLANS_LEAST = {"headline": "Pick where to start *this quarter*",
                "plans": [{"name": "Core", "includes": ["SD-WAN at every site", "Firewall as a service"]},
                          {"name": "Complete", "recommended": True,
                           "includes": ["Everything in Core", "Threat prevention on every flow"]}]}
_PLANS_TYPICAL = {"headline": "Every plan runs on *the same platform*", "kicker": "Pricing", "per": "per site per month",
                  "plans": [{"name": "Essentials", "price": "$400", "for": "Branches that need a secure link",
                             "includes": ["SD-WAN and the private backbone", "Firewall as a service", "One console"]},
                            {"name": "Professional", "price": "$650", "for": "Most retail and office estates",
                             "recommended": True,
                             "includes": ["SD-WAN and the private backbone", "Threat prevention on every flow",
                                          "Secure web access for users", "One console"]},
                            {"name": "Enterprise", "price": "$900", "for": "Regulated and global estates",
                             "includes": ["Everything in Professional", "Data protection for SaaS apps",
                                          "Managed detection and response", "A named success manager"]}],
                  "source": "Sample content for the form check"}
_PLANS_MOST = {"headline": "Each region can *start where it stands*", "kicker": "Editions and pricing",
               "per": "per user per month",
               "plans": [{"name": "Starter", "price": "$8", "for": "Small offices and pilot sites",
                          "includes": ["Remote user access", "Firewall as a service", "Basic reports",
                                       "Thirty days of logs", "Email support", "One admin seat"]},
                         {"name": "Standard", "price": "$14", "for": "Offices that run their own apps",
                          "includes": ["Private app access", "Secure web gateway", "Ninety days of logs",
                                       "Support in office hours", "Five admin seats", "Custom block pages"]},
                         {"name": "Advanced", "price": "$21", "for": "Estates with sensitive data", "recommended": True,
                          "includes": ["Inline data protection", "Threat prevention", "A year of logs",
                                       "Support around the clock", "Device posture checks", "Unlimited admins"]},
                         {"name": "Premier", "price": "$30", "for": "Global estates under audit",
                          "includes": ["Managed detection", "A named success manager", "Quarterly reviews",
                                       "Reports for auditors", "Two site visits a year", "Priority support"]}],
               "source": "Sample content for the form check"}
_LADDER_LEAST = {"headline": "Start with the network, *add security* when ready", "cumulative": True,
                 "plans": [{"name": "Connect", "includes": ["SD-WAN at every site", "The private backbone"]},
                           {"name": "Protect", "recommended": True, "includes": ["Firewall as a service",
                                                                                 "Threat prevention"]}]}
_LADDER_TYPICAL = {"headline": "Each plan builds on *the one below it*", "kicker": "Pricing", "cumulative": True,
                   "per": "per site per month",
                   "plans": [{"name": "Essentials", "price": "$400", "for": "Branches that need a secure link",
                              "includes": ["SD-WAN and the private backbone", "Firewall as a service", "One console"]},
                             {"name": "Professional", "price": "$650", "for": "Most retail and office estates",
                              "recommended": True,
                              "includes": ["Threat prevention on every flow", "Secure web access for users"]},
                             {"name": "Enterprise", "price": "$900", "for": "Regulated and global estates",
                              "includes": ["Data protection for SaaS apps", "Managed detection and response"]}],
                   "source": "Sample content for the form check"}
_LADDER_MOST = {"headline": "A region climbs *only as far as it needs*", "kicker": "Editions",
                "cumulative": True, "per": "per user per month",
                "plans": [{"name": "Starter", "price": "$8", "for": "Small offices and pilots",
                           "includes": ["Remote user access", "Firewall as a service", "Basic reporting"]},
                          {"name": "Standard", "price": "$14", "for": "Offices with their own apps",
                           "includes": ["Private app access", "Secure web gateway"]},
                          {"name": "Advanced", "price": "$21", "for": "Estates with sensitive data", "recommended": True,
                           "includes": ["Inline data protection", "A year of logs"]},
                          {"name": "Premier", "price": "$30", "for": "Global estates under audit",
                           "includes": ["Managed detection", "A named success manager"]}],
                "source": "Sample content for the form check"}

_TCO_LEAST = {"headline": "The new design costs *a tenth* of the old one",
              "costs": [{"name": "Today", "parts": [{"label": "Circuits", "value": 900}, {"label": "Appliances", "value": 100}]},
                        {"name": "With Cato", "parts": [{"label": "Service", "value": 90}, {"label": "Rollout", "value": 10}]}]}
_TCO_TYPICAL = {"headline": "Over three years, the platform costs *a third less*", "kicker": "Total cost of ownership",
                "unit": {"prefix": "$", "suffix": "k", "label": "Three-year cost, USD thousands"},
                "costs": [{"name": "Today", "parts": [{"label": "MPLS circuits", "value": 1200},
                                                      {"label": "Firewall appliances", "value": 600},
                                                      {"label": "VPN and remote access", "value": 300},
                                                      {"label": "Operations staff", "value": 900}]},
                          {"name": "Refresh in place", "parts": [{"label": "MPLS circuits", "value": 1100},
                                                                 {"label": "Firewall appliances", "value": 800},
                                                                 {"label": "VPN and remote access", "value": 300},
                                                                 {"label": "Operations staff", "value": 800}]},
                          {"name": "With Cato", "parts": [{"label": "Internet circuits", "value": 500},
                                                          {"label": "Cato service", "value": 900},
                                                          {"label": "Operations staff", "value": 500}]}],
                "source": "Sample content for the form check"}
_TCO_MOST = {"headline": "Most of today's cost sits in *the circuits*", "kicker": "Five-year view",
             "unit": {"prefix": "$", "suffix": "k", "label": "Five-year cost, USD thousands"},
             "costs": [{"name": "Today", "parts": [{"label": "MPLS circuits", "value": 2000},
                                                   {"label": "Firewall appliances", "value": 800},
                                                   {"label": "Remote access", "value": 400},
                                                   {"label": "Support contracts", "value": 200},
                                                   {"label": "Operations staff", "value": 600}]},
                       {"name": "Refresh in place", "parts": [{"label": "MPLS circuits", "value": 1800},
                                                              {"label": "Firewall appliances", "value": 1000},
                                                              {"label": "Remote access", "value": 400},
                                                              {"label": "Support contracts", "value": 200},
                                                              {"label": "Operations staff", "value": 500}]},
                       {"name": "With Cato", "parts": [{"label": "MPLS circuits", "value": 200},
                                                       {"label": "Firewall appliances", "value": 20},
                                                       {"label": "Remote access", "value": 20},
                                                       {"label": "Support contracts", "value": 1200},
                                                       {"label": "Operations staff", "value": 300}]}],
             "source": "Sample content for the form check"}
_BARS_LEAST = {"headline": "The new design costs *a tenth* of the old one",
               "costs": [{"name": "Today", "parts": [{"label": "Network", "value": 900}, {"label": "Security", "value": 100}]},
                         {"name": "With Cato", "parts": [{"label": "Network", "value": 60}, {"label": "Security", "value": 40}]}]}
_BARS_TYPICAL = {"headline": "The platform costs *a third less* over three years", "kicker": "Total cost of ownership",
                 "unit": {"prefix": "$", "suffix": "k", "label": "Three-year cost, USD thousands"},
                 "costs": [{"name": "Today", "parts": [{"label": "Circuits", "value": 1200}, {"label": "Appliances", "value": 600},
                                                      {"label": "Operations", "value": 900}]},
                           {"name": "With Cato", "parts": [{"label": "Circuits", "value": 500},
                                                           {"label": "Service", "value": 900},
                                                           {"label": "Operations", "value": 400}]}],
                 "source": "Sample content for the form check"}
_BARS_MOST = {"headline": "Most of today's cost sits in *the circuits*", "kicker": "Five-year view",
              "unit": {"prefix": "$", "suffix": "k", "label": "Five-year cost, USD thousands"},
              "costs": [{"name": "Today", "parts": [{"label": "Circuits", "value": 2000}, {"label": "Appliances", "value": 800},
                                                   {"label": "Remote access", "value": 400}, {"label": "Support", "value": 200},
                                                   {"label": "Operations", "value": 600}]},
                        {"name": "Refresh in place", "parts": [{"label": "Circuits", "value": 1800},
                                                              {"label": "Appliances", "value": 1000},
                                                              {"label": "Remote access", "value": 400},
                                                              {"label": "Support", "value": 200},
                                                              {"label": "Operations", "value": 500}]},
                        {"name": "With Cato", "parts": [{"label": "Circuits", "value": 200}, {"label": "Appliances", "value": 20},
                                                       {"label": "Remote access", "value": 20}, {"label": "Support", "value": 1200},
                                                       {"label": "Operations", "value": 300}]}],
              "source": "Sample content for the form check"}

_BOM_LEAST = {"headline": "What the first phase *puts in place*",
              "lines": [{"item": "Cato Sockets", "qty": 12}, {"item": "SASE licences", "qty": "1,000 users"},
                        {"item": "Onboarding workshop"}]}
_BOM_TYPICAL = {"headline": "Everything the rollout needs, *in one order*", "kicker": "Bill of materials",
                "lines": [{"item": "Cato Socket X1600", "qty": 40, "note": "Branch sites, high availability pairs"},
                          {"item": "Cato Socket X1700", "qty": 4, "note": "Data centres and regional hubs"},
                          {"item": "SASE users", "qty": "2,000", "note": "Remote access and secure web"},
                          {"item": "Threat prevention", "qty": "All sites", "note": "IPS, anti-malware and DNS security"},
                          {"item": "Professional services", "note": "Design, migration and handover"}],
                "total": {"label": "Annual total", "value": "$480,000"}, "source": "Sample content for the form check"}
_BOM_MOST = {"headline": "The full order for *the global estate*", "kicker": "Order summary",
             "lines": [{"item": "Cato Socket X1500", "qty": 120, "note": "Small branches and shops"},
                       {"item": "Cato Socket X1600", "qty": 60, "note": "Offices with high availability"},
                       {"item": "Cato Socket X1700", "qty": 6, "note": "Data centres and hubs"},
                       {"item": "Virtual sockets", "qty": 12, "note": "Cloud regions in three providers"},
                       {"item": "SASE users", "qty": "8,000", "note": "Remote access and secure web"},
                       {"item": "Data protection", "qty": "8,000", "note": "Inline and API for SaaS apps"},
                       {"item": "Managed detection", "qty": "All sites", "note": "Around the clock"},
                       {"item": "Log retention", "qty": "1 year", "note": "Searchable in the console"},
                       {"item": "Training seats", "qty": 20, "note": "Admin and analyst courses"},
                       {"item": "Professional services", "note": "Design, migration and handover"}],
             "total": {"label": "Annual total", "value": "$2,400,000"}, "source": "Sample content for the form check"}
_SHELF_LEAST = {"headline": "What the first phase *puts in place*",
                "lines": [{"item": "Cato Sockets", "qty": 12}, {"item": "SASE licences", "qty": "1,000"},
                          {"item": "Workshop days", "qty": 2}]}
_SHELF_TYPICAL = {"headline": "Everything the rollout needs, *in one order*", "kicker": "Bill of materials",
                  "lines": [{"item": "Socket X1600", "qty": 40, "note": "Branch sites in pairs"},
                            {"item": "Socket X1700", "qty": 4, "note": "Data centres and hubs"},
                            {"item": "SASE users", "qty": "2,000", "note": "Remote access and web"},
                            {"item": "Service days", "qty": 30, "note": "Design and migration"}],
                  "total": {"label": "Annual total", "value": "$480k"}, "source": "Sample content for the form check"}
_SHELF_MOST = {"headline": "The full order for *the global estate*", "kicker": "Order summary",
               "lines": [{"item": "Socket X1500", "qty": 120, "note": "Small branches"},
                         {"item": "Socket X1600", "qty": 60, "note": "Offices in pairs"},
                         {"item": "Socket X1700", "qty": 6, "note": "Data centres"},
                         {"item": "Virtual sockets", "qty": 12, "note": "Cloud regions"},
                         {"item": "SASE users", "qty": "8,000", "note": "Remote and web"},
                         {"item": "Data protection", "qty": "8,000", "note": "Inline and API"},
                         {"item": "Managed detection", "qty": "1 year", "note": "Around the clock"},
                         {"item": "Log retention", "qty": "1 year", "note": "In the console"},
                         {"item": "Training seats", "qty": 20, "note": "Admin courses"}],
               "total": {"label": "Annual total", "value": "$2.4M"}, "source": "Sample content for the form check"}
_CM_LEAST = {"headline": "The uptime and repair times *we sign up to*",
             "commitments": [{"metric": "99.999%", "title": "Backbone uptime"},
                             {"metric": "4h", "title": "Hardware replaced on site", "highlight": True}]}
_CM_TYPICAL = {"headline": "What we commit to, *in writing*", "kicker": "Service levels",
               "commitments": [{"metric": "99.999%", "title": "Backbone availability",
                                "text": "Measured monthly across every point of presence"},
                               {"metric": "15 min", "title": "Response to a critical case", "highlight": True,
                                "text": "Around the clock, with an engineer on the line"},
                               {"metric": "4h", "title": "Hardware on site",
                                "text": "Replacement sockets at every listed site"}],
               "source": "Sample content for the form check"}
_CM_MOST = {"headline": "Every service level has *a remedy behind it*", "kicker": "Service levels",
            "commitments": [{"metric": "99.999%", "title": "Backbone uptime", "text": "Measured every month",
                             "if_missed": "Ten percent credit"},
                            {"metric": "15 min", "title": "Critical response", "highlight": True,
                             "text": "An engineer on the line", "if_missed": "Escalation"},
                            {"metric": "4h", "title": "Hardware on site", "text": "Weekends included",
                             "if_missed": "Hourly credit"},
                            {"metric": "30 days", "title": "Policy review", "text": "With your team",
                             "if_missed": "Free review"},
                            {"metric": "1 year", "title": "Log retention", "text": "Searchable online",
                             "if_missed": "Gap restored"}],
            "source": "Sample content for the form check"}
_ROWS_LEAST = {"headline": "Uptime and repair, with *a remedy for each*",
               "commitments": [{"metric": "99.999%", "title": "Backbone uptime", "if_missed": "Ten percent service credit"},
                               {"metric": "4h", "title": "Hardware on site", "highlight": True,
                                "if_missed": "Credit for each hour late"}]}
_ROWS_TYPICAL = {"headline": "What we commit to, and *what a miss costs us*", "kicker": "Service levels",
                 "commitments": [{"metric": "99.999%", "title": "Backbone availability",
                                  "text": "Measured monthly across every point of presence",
                                  "if_missed": "Service credit of ten percent of the monthly fee"},
                                 {"metric": "15 min", "title": "Response to a critical case", "highlight": True,
                                  "text": "Around the clock, with an engineer on the line",
                                  "if_missed": "Escalation to the regional support lead"},
                                 {"metric": "4h", "title": "Hardware on site",
                                  "text": "Replacement sockets at every listed site",
                                  "if_missed": "Credit for each hour past the window"}],
                 "source": "Sample content for the form check"}
_ROWS_MOST = {"headline": "Every service level has *a remedy behind it*", "kicker": "Service levels",
              "commitments": [dict(cm) for cm in _CM_MOST["commitments"]], "source": "Sample content for the form check"}

SAMPLES = {
    "plans": [_PLANS_LEAST, _PLANS_TYPICAL, _PLANS_MOST],
    ("plans", "ladder"): [_LADDER_LEAST, _LADDER_TYPICAL, _LADDER_MOST],
    "tco": [_TCO_LEAST, _TCO_TYPICAL, _TCO_MOST],
    ("tco", "bars"): [_BARS_LEAST, _BARS_TYPICAL, _BARS_MOST],
    "bom": [_BOM_LEAST, _BOM_TYPICAL, _BOM_MOST],
    ("bom", "shelf"): [_SHELF_LEAST, _SHELF_TYPICAL, _SHELF_MOST],
    "commitments": [_CM_LEAST, _CM_TYPICAL, _CM_MOST],
    ("commitments", "rows"): [_ROWS_LEAST, _ROWS_TYPICAL, _ROWS_MOST],
}
