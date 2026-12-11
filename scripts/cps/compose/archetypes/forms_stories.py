"""Draft plug-in forms (2.0): one more way to draw six of the slides that carry the story.

acronym       spine     the word reads down one lit spine at the left, a letter to a row; each letter's term and what
                        it means run to the right of it
case_study    headline  the main result very large on a lit panel at the left; the challenge and the approach as a
                        two-step run beside it, the other results on a strip beneath
maturity      summit    the levels as numbered markers on a ridge that climbs to a peak: today lit, the target flagged,
                        the names and notes in one row at the foot
exec_summary  quad      two to four tall numbered tiles, each claim set as a headline, its number large at the foot
agenda        track     the chapters as numbered stations on one line across the slide, their names above and below it
                        in turn
pillars       banners   the pillars as banners hanging from one lit rail, a large numeral at the head of each and a
                        pointed foot

Every form is dealt only where it holds the content (`fits`), and each plan function is shared by `fits` and the
drawing, so the two cannot disagree
(`CPS_DRAFT_FORMS=draft_stories python -m cps.formcheck acronym:spine case_study:headline ...`).
"""
from __future__ import annotations

import math

from .. import fx, living, textfit
from ..canvas import plain
from .base import (BOTTOM, CW, L, R, Ctx, Motion, diagram_headline, form, frame_motion, hand_back, headline_and_kicker,
                   i18n, source_line, tokens)

NOLINE = "<a:ln><a:noFill/></a:ln>"
TOP, FLOOR = 2.3, 6.3               # the content area: under a two-line headline, above the source line
WHITE = "FFFFFF"                    # words on the lit feature panel


# ================================================================== measuring and small parts
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _fit(text, role: str, pt: float, w: float, lines: int, ls: float = 1.15) -> float | None:
    """The height of a text set at `pt` in a box `w` wide - or None when it would run past `lines` lines or break a
    word. Plans are made of these, so a form never fits content it would have to shrink or cut."""
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return None if len(m.lines) > lines or m.broken_word else m.height_pt / 72


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _fl(pt: float, ls: float = 1.0) -> float:
    """The height of a text's first line: two texts whose first lines share a centre read as one row."""
    return textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _head_end(spec: dict) -> float:
    """Where the headline ends at the latest, measured as headline_and_kicker sets it (a chapter eyebrow can add the
    kicker's line, so `fits` always allows for one)."""
    hl = plain(str(spec.get("headline") or ""))
    if not hl:
        return 0.86
    t = tokens()["typography"]
    f = textfit.fit(hl, "headline", 11.0 * 72, 1.2 * 72, t["scale_pt"]["h1"], 26, t["line_spacing"]["headline"], max_lines=2)
    return 0.86 + f.height_pt / 72


def _dtop(spec: dict) -> float:
    """Where a diagram may start under `diagram_headline`, known before the slide exists. A kicker is assumed, and the
    narrower headline of the looks that set a page number beside it, so the drawing never has less room than this."""
    hl = plain(str(spec.get("headline") or ""))
    one = textfit.fit(hl, "headline", 11.0 * 72, 99 * 72, 30, 24, 1.0, max_lines=1) if hl else None
    return 1.58 if (one is None or (one.fits and len(one.lines) <= 1)) else 2.0


def _fade(c, x: float, y: float, w: float, h: float, color: str, a0: float, a1: float, *, name: str, down: bool = False,
          container: int | None = None):
    """A thin bar of light that runs from one strength to another (left to right, or downward): never a flat line."""
    el = c.shape("rect", x, y, w, h, name=name, role="decor", overlap_ok=True,
                 fill_raw=fx.linear([(color, 0, a0), (color, 100, a1)], 90 if down else 0), line_raw=NOLINE)
    el.container = container
    return el


def _rule(c, x: float, y: float, length: float, *, name: str, vertical: bool = False, color: str | None = None,
          alpha: int = 60, container: int | None = None):
    """A hairline that fades out at both ends (never a flat line): from (x, y) rightwards, or downwards if `vertical`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    box = (x - 0.008, y, 0.016, length) if vertical else (x, y - 0.008, length, 0.016)
    el = c.shape("rect", *box, name=name, role="decor", overlap_ok=True, fill_raw=fx.linear(stops, 90 if vertical else 0),
                 line_raw=NOLINE)
    el.container = container
    return el


def _poly(c, pts: list, *, name: str, fill_raw: str, role: str = "decor", effects_raw: str = ""):
    """A closed polygon through `pts` as one editable freeform (a wash under a ridge, a pennant)."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = min(xs), min(ys)
    w, h = max(max(xs) - x0, 0.01), max(max(ys) - y0, 0.01)
    e = lambda v: int(round(v * 914400))  # noqa: E731
    pt = lambda p: f'<a:pt x="{e(p[0] - x0)}" y="{e(p[1] - y0)}"/>'  # noqa: E731
    body = f"<a:moveTo>{pt(pts[0])}</a:moveTo>" + "".join(f"<a:lnTo>{pt(p)}</a:lnTo>" for p in pts[1:]) + "<a:close/>"
    return c.custom_shape(x0, y0, w, h, f'<a:path w="{e(w)}" h="{e(h)}">{body}</a:path>', name=name, role=role,
                          fill_raw=fill_raw, line_raw=NOLINE, effects_raw=effects_raw)


def _round(c, w: float, h: float, k: float = 1.0) -> dict:
    """The corner of a small rounded part, in the deck's corner style."""
    return {"adj": int(min(50000, c.radius() * k / max(0.01, min(w, h)) * 100000))}


# ================================================================== acronym: spine
_SPINE_CAP = {2: 1.7, 3: 1.28, 4: 1.0, 5: 0.84, 6: 0.72}         # a row is this tall at most
# term size, text size: one size per role down the rows
_SPINE_TIERS = ((36, 20), (32, 19), (30, 18), (28, 17), (26, 16), (24, 15), (22, 15), (20, 14), (18, 13), (17, 13),
                (16, 12))
_SPINE_FIRST = {2: 0, 3: 2, 4: 4, 5: 6, 6: 7}                   # where a list of n rows starts in the tiers


def _letters(spec: dict):
    raw = spec.get("letters")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 6:
        return None
    if any(not isinstance(it, dict) or not str(it.get("term") or "").strip() for it in raw):
        return None
    return raw


def _glyph(it: dict) -> str:
    return str(it.get("letter") or str(it["term"]).strip()[0]).upper()


def _spine_plan(spec: dict, top: float | None = None):
    items = _letters(spec)
    if items is None or any(not str(it.get("text") or "").strip() for it in items):
        return None                                    # a row is a letter, its term and a line on what it means
    n = len(items)
    top = _dtop(spec) + 0.3 if top is None else top
    room = FLOOR - top
    pitch = min(_SPINE_CAP[n], room / n)
    glyphs = [_glyph(it) for it in items]
    lsize = min(100, int(pitch * 58))
    widest = max(_one_line(g, "headline", lsize) for g in glyphs)
    if widest > 1.9:                                   # a letter that is two or three characters: the spine stays slim
        lsize = int(lsize * 1.9 / widest)
        widest = max(_one_line(g, "headline", lsize) for g in glyphs)
    if lsize < 30:
        return None
    sw = max(1.2, min(2.4, widest + 0.6))
    x_t = L + sw + 0.5
    tw = R - x_t
    for t_pt, b_pt in _SPINE_TIERS[_SPINE_FIRST[n]:]:
        tcw = min(max(_one_line(it["term"], "headline", t_pt) for it in items) + 0.12, tw * 0.36)
        x_b = x_t + tcw + 0.45
        bw = R - x_b
        ths = [_fit(it["term"], "headline", t_pt, tcw, 2, 1.0) for it in items]
        bhs = [_fit(it["text"], "body", b_pt, bw, 3, 1.2) for it in items]
        if None in ths or None in bhs:
            continue
        if max(max(a, b) for a, b in zip(ths, bhs)) + 0.18 <= pitch:
            return {"items": items, "n": n, "pitch": pitch, "lsize": lsize, "sw": sw, "x_t": x_t, "tcw": tcw, "x_b": x_b,
                    "bw": bw, "t_pt": t_pt, "b_pt": b_pt, "ths": ths, "bhs": bhs,
                    "y0": top + max(0.0, (room - n * pitch) * 0.42)}
    return None


@form("acronym", "spine", original="classic", fits=lambda s: _spine_plan(s) is not None)
def acronym_spine(spec: dict, ctx: Ctx):
    """The acronym reads down one lit spine at the left, a letter to a row, and each letter's term and what it means
    run to the right of it. For an acronym whose letters each need a line of explanation; a `highlight` letter
    stands on a bright tile and its row is lit."""
    if _spine_plan(spec) is None:
        return hand_back("acronym", spec, ctx, "acronym 'spine' holds 2-6 letters that each have a short term and a line "
                         "on what it means; drawn as cards")
    from .signature import feature_panel
    rec = ctx.deck.add("acronym", "Title Only")
    rec.meta["variant"] = "spine"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    p = _spine_plan(spec, top + 0.3) or _spine_plan(spec)
    items, n, pitch, sw, y0 = p["items"], p["n"], p["pitch"], p["sw"], p["y0"]
    lit = _lit(c)
    rec.meta["word"] = spec.get("word") or "".join(_glyph(it) for it in items)
    lit_i = next((i for i, it in enumerate(items) if it.get("highlight")), None)
    plate = feature_panel(c, L, y0, sw, n * pitch, name="Acronym Spine")
    fl_t, fl_b = _fl(p["t_pt"]), _fl(p["b_pt"], 1.2)
    rows, tile = [], None
    for i, it in enumerate(items):
        y = y0 + i * pitch
        cy = y + pitch / 2
        hl = i == lit_i
        wash = None
        ink, on = WHITE, plate
        if hl:
            # the letter that matters: a bright tile on the spine, and light running from it along its row
            wash = _fade(c, L + sw + 0.1, y + 0.06, R - L - sw - 0.1, pitch - 0.12, lit, 18 if c.dark else 11, 0,
                         name=f"Letter {i + 1} Light")
            fill = c.s["accent"] if c.dark else WHITE
            tw_, th_ = sw - 0.2, pitch - 0.16
            tile = on = c.shape("roundRect", L + 0.1, y + 0.08, tw_, th_, name=f"Letter {i + 1} Tile", role="panel", fill=fill,
                                adj=_round(c, tw_, th_, 0.8), container=plate.id, effects_raw=fx.effects(fx.shadow("sm")))
            ink = c.ink(fill) if c.dark else c.accent_text
        let = c.text(L, y, sw, pitch, _glyph(it), name=f"Letter {i + 1}", size=p["lsize"], min_size=p["lsize"],
                     font_role="headline", color=ink, align="ctr", anchor="ctr", line_spacing=0.85, max_lines=1, fit=False,
                     autofit=False, balance=False, container=on.id)
        # the term's first line and the text's first line share a centre; the pair is centred on the letter
        down = max(p["ths"][i] - fl_t / 2, p["bhs"][i] - fl_b / 2)
        yc = cy - (down - fl_t / 2) / 2
        term = c.text(p["x_t"], yc - fl_t / 2, p["tcw"], p["ths"][i] + 0.05, it["term"], name=f"Letter {i + 1} Term",
                      size=p["t_pt"], min_size=p["t_pt"], font_role="headline", color=c.accent_text if hl else c.s["text"],
                      line_spacing=1.0, max_lines=2, balance=False)
        txt = c.text(p["x_b"], yc - fl_b / 2, p["bw"], p["bhs"][i] + 0.05, it["text"], name=f"Letter {i + 1} Text",
                     size=p["b_pt"], min_size=p["b_pt"], color=c.s["text_secondary"], line_spacing=1.2, max_lines=3)
        rows.append((wash, on if hl else None, let, term, txt))
    rules = [_rule(c, p["x_t"], y0 + i * pitch, R - p["x_t"], name=f"Row {i} Rule") for i in range(1, n)]
    seams = [c.shape("rect", L + 0.24, y0 + i * pitch - 0.006, sw - 0.48, 0.012, name=f"Spine Seam {i}", role="decor",
                     overlap_ok=True, container=plate.id, line_raw=NOLINE,
                     fill_raw=fx.linear([(WHITE, 0, 0), (WHITE, 50, 42), (WHITE, 100, 0)], 0)) for i in range(1, n)]
    # the spine draws down, the letters drop onto it one beat apart and spell the word, then the rows read out
    m.add(plate, "wipe", "after", direction="top", dur=650, level="subtle")
    for i, (wash, tl, let, term, txt) in enumerate(rows):
        dl = 200 + 130 * i
        m.add(tl, "fade", "with", delay=dl, dur=350, level="subtle")
        m.add(let, "glide", "with", delay=dl, dur=650, dy=-0.04, bounce=0 if living.calm(c) else 50, level="subtle")
    for i, seam in enumerate(seams):
        m.add(seam, "fade", "with", delay=330 + 130 * i, dur=400)
    for i, (wash, tl, let, term, txt) in enumerate(rows):
        dl = 110 * i
        m.add(term, "float_up", "after" if i == 0 else "with", delay=dl, dur=450, level="subtle")
        m.add(txt, "fade", "with", delay=dl + 130, dur=450)
        m.add(wash, "wipe", "with", direction="left", delay=dl + 200, dur=600)
        if i:
            m.add(rules[i - 1], "wipe", "with", direction="left", delay=dl - 40, dur=450)
    if tile is not None:
        living.halo(c, m, tile, color=lit, prst="roundRect", adj=_round(c, tile.w + 0.1, tile.h + 0.1, 0.9), pad=0.05,
                    delay=900)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== case_study: headline
CS_PW, CS_GAP, CS_PAD, CS_CPAD, CS_RD = 4.5, 0.3, 0.36, 0.32, 0.52     # the lit panel, the gap, paddings, a step's Ring
CS_MARK = 0.46                      # the small Ring in the lit panel's top right corner, level with the tag


def _outs(spec: dict) -> list[dict]:
    return [o for o in (spec.get("outcomes") or []) if isinstance(o, dict) and str(o.get("value", "")).strip()]


def _strip_plan(others: list[dict], rw: float):
    """The other results on one strip: each number with its label beside it, or over it where the label is long."""
    k = len(others)
    if len({bool(str(o.get("label") or "").strip()) for o in others}) > 1:
        return None                                    # a label beside every number on the strip, or beside none
    gap = 0.5
    cell = (rw - 2 * CS_CPAD - gap * (k - 1)) / k
    vals = [plain(str(o["value"])) for o in others]
    labs = [str(o.get("label") or "").strip() for o in others]
    for v_pt in (32, 30, 28, 26, 24):
        vw = max(_one_line(v, "headline", v_pt) for v in vals) + 0.04
        lw = cell - vw - 0.26
        if lw < 1.7:
            continue
        lhs = [_fit(t, "body", 13.5, lw, 2, 1.18) if t else 0.0 for t in labs]
        if None not in lhs:
            return {"mode": "side", "v_pt": v_pt, "vw": vw, "lw": lw, "cell": cell, "gap": gap, "lh": max(lhs),
                    "h": 0.2 + max(_fl(v_pt), max(lhs)) + 0.2}
    for v_pt in (30, 28, 26, 24):
        if any(_one_line(v, "headline", v_pt) > cell for v in vals):
            continue
        lhs = [_fit(t, "body", 13.5, cell, 2, 1.18) if t else 0.0 for t in labs]
        if None not in lhs:
            return {"mode": "stack", "v_pt": v_pt, "vw": cell, "lw": cell, "cell": cell, "gap": gap, "lh": max(lhs),
                    "h": 0.18 + _fl(v_pt) + 0.04 + max(lhs) + 0.2}
    return None


def _headline_plan(spec: dict, top: float | None = None):
    outs = _outs(spec)
    if not 1 <= len(outs) <= 3 or len(outs) != len(spec.get("outcomes") or []):
        return None
    chal, sol = (str(spec.get(k) or "").strip() for k in ("challenge", "solution"))
    if not chal or not sol:
        return None
    top = max(2.25, _head_end(spec) + 0.3) if top is None else top
    floor = 6.2 if spec.get("source") else 6.3
    room = floor - top
    iw = CS_PW - 2 * CS_PAD
    parts = [plain(str(x)).strip().upper() for x in (spec.get("customer"), spec.get("industry")) if str(x or "").strip()]
    tag = " · ".join(parts) or plain(i18n.t("outcome")).upper()
    tag_w = iw - CS_MARK - 0.3                         # the Ring keeps the panel's top right corner
    tm = textfit.measure(tag, "body_semibold", 11, tag_w * 72, 1.15, 1.5)
    if len(tm.lines) > 1 and len(parts) == 2:          # the customer over the industry, rather than a break after the dot
        tag = "\n".join(parts)
        tm = textfit.measure(tag, "body_semibold", 11, tag_w * 72, 1.15, 1.5)
    if len(tm.lines) > 2 or tm.broken_word:
        return None
    tag_h = tm.height_pt / 72
    value = plain(str(outs[0]["value"]))
    label = str(outs[0].get("label") or "").strip()

    def left(pt):
        """The lit panel with the result at `pt`: (value height, label size, label height, what the panel needs)."""
        vh = textfit.text_height_pt(1, "headline", pt, 0.9) / 72 + 0.05
        l_pt = 18 if pt >= 64 else 16
        lh = _fit(label, "body", l_pt, iw, 3, 1.2) if label else 0.0
        return None if lh is None else (vh, l_pt, lh, CS_PAD + tag_h + 0.36 + vh + (0.08 + lh if lh else 0.0) + CS_PAD)
    sizes = [(pt, left(pt)) for pt in (96, 88, 80, 72, 64, 56, 48, 44, 40) if _one_line(value, "headline", pt) <= iw]
    sizes = [(pt, v) for pt, v in sizes if v is not None and v[3] <= room]
    if not sizes:
        return None                                    # a result that is a sentence
    rw = R - (L + CS_PW + CS_GAP)
    others = outs[1:]
    strip = _strip_plan(others, rw) if others else None
    if others and strip is None:
        return None
    strip_part = CS_GAP + strip["h"] if others else 0.0
    sw_ = rw - 2 * CS_CPAD - CS_RD - 0.24              # a step's words, beside its Ring
    for pt in (17, 16, 15, 14, 13):
        s1, s2 = (max(CS_RD, 0.36 + _h(t, "body", pt, sw_, 1.25)) for t in (chal, sol))
        card_need = CS_CPAD + s1 + 0.34 + s2 + CS_CPAD
        if card_need + strip_part > room:
            continue
        hh = min(room, max(card_need + strip_part, 3.3))
        v_pt, (vh, l_pt, lh, need) = next(((a, b) for a, b in sizes if b[3] <= hh), sizes[-1])
        hh = max(hh, need)
        return {"outs": outs, "chal": chal, "sol": sol, "tag": tag, "tag_w": tag_w, "tag_h": tag_h, "label": label,
                "v_pt": v_pt, "vh": vh, "l_pt": l_pt, "lh": lh, "left_need": need, "strip": strip, "strip_part": strip_part,
                "sw": sw_, "pt": pt, "s1": s1, "s2": s2, "card_need": card_need, "H": hh,
                "y0": top + max(0.0, (room - hh) * 0.45)}
    return None


@form("case_study", "headline", original="story", fits=lambda s: _headline_plan(s) is not None)
def case_study_headline(spec: dict, ctx: Ctx):
    """The story led by its main result: the first outcome set very large on a lit panel at the left, under the
    customer's name. Beside it the challenge and the approach read as a two-step run, and any other outcomes stand on
    a strip beneath. For a customer story with one number worth a headline."""
    if _headline_plan(spec) is None:
        return hand_back("case_study", spec, ctx, "case_study 'headline' holds 1-3 outcomes with short values and labels, and "
                         "a challenge and an approach of 20-40 words each (about 20 beside three outcomes); drawn as the story")
    from .signature import feature_panel
    rec = ctx.deck.add("case_study", "Title Only")
    rec.meta["variant"] = "headline"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)       # the customer is named on the panel, not in the kicker
    frame_motion(m, kicker, head)
    top = max(2.25, head.y + head.text_h + 0.3) if head is not None else 2.25
    p = _headline_plan(spec, top) or _headline_plan(spec)
    outs, y0, hh, lit = p["outs"], p["y0"], p["H"], _lit(c)
    iw = CS_PW - 2 * CS_PAD

    # ---- the result
    panel = feature_panel(c, L, y0, CS_PW, hh, name="Outcome Panel")
    mark = c.ring(L + CS_PW - CS_PAD - CS_MARK / 2, y0 + CS_PAD + _fl(11, 1.15) / 2, CS_MARK, name="Outcome Ring",
                  color=c.s["accent"] if c.dark else WHITE, alpha=45, role="decor")[0]
    mark.container = panel.id
    tag = c.text(L + CS_PAD, y0 + CS_PAD, p["tag_w"], p["tag_h"] + 0.04, p["tag"], name="Outcome Tag", size=11,
                 font_role="body_semibold", color=WHITE, spacing=1.5, max_lines=2, fit=False, autofit=False, balance=False,
                 container=panel.id)
    tab = _fade(c, L + CS_PAD, y0 + CS_PAD + p["tag_h"] + 0.13, 0.62, 0.035, WHITE, 95, 25, name="Outcome Tab",
                container=panel.id)
    vy = y0 + CS_PAD + p["tag_h"] + 0.36 + (hh - p["left_need"]) * 0.5
    val = c.text(L + CS_PAD, vy, iw, p["vh"], str(outs[0]["value"]), name="Outcome 1 Value", size=p["v_pt"],
                 min_size=p["v_pt"], font_role="headline", color=WHITE, max_lines=1, line_spacing=0.9, autofit=False,
                 balance=False, container=panel.id)
    lab = c.text(L + CS_PAD, vy + p["vh"] + 0.08, iw, p["lh"] + 0.05, p["label"], name="Outcome 1 Label", size=p["l_pt"],
                 min_size=p["l_pt"], color=WHITE, line_spacing=1.2, max_lines=3, container=panel.id) if p["label"] else None

    # ---- how it happened: the challenge, then the approach
    rx = L + CS_PW + CS_GAP
    rw = R - rx
    card_h = hh - p["strip_part"]
    card = c.panel(rx, y0, rw, card_h, name="Story Card")
    spare = card_h - p["card_need"]
    gap = 0.34 + min(0.45, spare * 0.5)
    sy = y0 + CS_CPAD + (spare - (gap - 0.34)) / 2
    cxr = rx + CS_CPAD + CS_RD / 2
    tx = rx + CS_CPAD + CS_RD + 0.24
    steps = []
    for i, (key, body, sh) in enumerate((("challenge", p["chal"], p["s1"]), ("approach", p["sol"], p["s2"]))):
        ring = c.ring(cxr, sy + CS_RD / 2, CS_RD, name=f"{key.title()} Ring", color=c.s["brand"], thickness=0.1,
                      role="diagram", overlap_ok=False)[0]
        ring.container = card.id
        num = c.text(cxr - CS_RD / 2, sy + CS_RD / 2 - 0.17, CS_RD, 0.34, str(i + 1), name=f"{key.title()} Number", size=15,
                     font_role="headline", align="ctr", anchor="ctr", color=c.s["accent"], fit=False, autofit=False,
                     container=ring.id)
        stag = c.text(tx, sy, p["sw"], 0.26, i18n.t(key).upper(), name=f"{key.title()} Tag", size=11,
                      font_role="body_semibold", color=c.accent_text, spacing=1.5, fit=False, autofit=False, balance=False,
                      container=card.id)
        txt = c.text(tx, sy + 0.36, p["sw"], sh - 0.36 + 0.06, body, name=f"{key.title()} Text", size=p["pt"],
                     min_size=p["pt"], color=c.s["text_secondary"], line_spacing=1.25, balance=False, container=card.id)
        steps.append((ring, num, stag, txt, sy))
        sy += sh + gap
    path = living.Path.line((cxr, steps[0][4] + CS_RD + 0.07), (cxr, steps[1][4] - 0.07))
    rail = living.link(c, path, name="Story Path", color=lit, width=1.5, tail="triangle")

    # ---- what else it brought
    cells, strip = [], None
    if p["strip"]:
        sp = p["strip"]
        ys_ = y0 + card_h + CS_GAP
        strip = c.panel(rx, ys_, rw, sp["h"], name="Outcome Strip")
        for j, o in enumerate(outs[1:]):
            x = rx + CS_CPAD + j * (sp["cell"] + sp["gap"])
            sep = _rule(c, x - sp["gap"] / 2, ys_ + 0.16, sp["h"] - 0.32, name=f"Outcome {j + 2} Rule", vertical=True,
                        container=strip.id) if j else None
            side = sp["mode"] == "side"
            # beside its number, a label starts where that number ends (the cells are read one at a time)
            vw = min(sp["vw"], _one_line(o["value"], "headline", sp["v_pt"]) + 0.04) if side else sp["vw"]
            v = c.text(x, ys_ if side else ys_ + 0.18, vw, sp["h"] if side else _fl(sp["v_pt"]) + 0.04, str(o["value"]),
                       name=f"Outcome {j + 2} Value", number=True, size=sp["v_pt"], min_size=sp["v_pt"], font_role="headline",
                       color=c.s["accent"], anchor="ctr" if side else "t", line_spacing=1.0, max_lines=1, autofit=False,
                       balance=False, container=strip.id)
            lb = None
            if str(o.get("label") or "").strip():
                box = (x + vw + 0.26, ys_ + 0.1, sp["cell"] - vw - 0.26, sp["h"] - 0.2) if side else \
                    (x, ys_ + 0.18 + _fl(sp["v_pt"]) + 0.04, sp["lw"], sp["lh"] + 0.05)
                lb = c.text(*box, str(o["label"]), name=f"Outcome {j + 2} Label", size=13.5, min_size=13.5,
                            color=c.s["text_secondary"], anchor="ctr" if side else "t", line_spacing=1.18, max_lines=2,
                            container=strip.id)
            cells.append((sep, v, lb))

    # ---- motion: the result first, then how it happened, then what else it brought
    m.add(panel, "zoom_fade", "after", dur=650, scale_from=0.94, level="subtle")
    m.add(mark, "wheel", "with", delay=300, dur=1100)
    m.add(tag, "fade", "with", delay=180, dur=400)
    m.add(tab, "wipe", "with", direction="left", delay=260, dur=350)
    m.add(val, "zoom_fade", "with", delay=260, dur=600, scale_from=0.85, level="subtle")
    m.add(lab, "fade", "with", delay=420, dur=450, level="subtle")
    m.add(card, "float_up", m.step, dur=600, offset=0.02, level="subtle")
    for i, (ring, num, stag, txt, _) in enumerate(steps):
        dl = 150 + i * 340
        if i:
            m.add(rail, "wipe", "with", direction="top", delay=dl - 170, dur=300, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl, dur=420, scale_from=0.6, level="subtle")
        m.add(num, "fade", "with", delay=dl + 100, dur=320, level="subtle")
        m.add(stag, "fade", "with", delay=dl + 120, dur=380)
        m.add(txt, "fade", "with", delay=dl + 200, dur=480, level="subtle")
    m.add(strip, "float_up", m.step, dur=550, offset=0.02, level="subtle")
    for j, (sep, v, lb) in enumerate(cells):
        m.add(sep, "wipe", "with", direction="top", delay=120 + j * 200, dur=350)
        m.add(v, "zoom_fade", "with", delay=160 + j * 200, dur=520, scale_from=0.85, level="subtle")
        m.add(lb, "fade", "with", delay=300 + j * 200, dur=420, level="subtle")
    living.halo(c, m, panel, color=lit, prst="roundRect", adj=_round(c, CS_PW + 0.1, hh + 0.1), pad=0.05, delay=1300,
                period=3600)
    if path.length() >= 1.0:                           # light runs from the challenge to the approach where the run is long enough
        living.packets(c, m, path, name="Story Light", color=lit, count=1, size=0.09, speed=0.8, rest=1500, delay=1900,
                       t0=0.45)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== maturity: summit
SM_R, SM_RH = 0.27, 0.34            # the radius of a level's Ring, and of today's disc


def _levels(spec: dict) -> list[dict]:
    return [x for x in (spec.get("levels") or []) if isinstance(x, dict) and str(x.get("title", "")).strip()]


def _cur_tgt(spec: dict, n: int):
    """(today's level, the target), counted from 0; today is None when the spec says nobody knows (`current: 0`)."""
    raw = spec.get("current", 1)
    try:
        cur = None if raw in (0, False, None, "0", "none", "None") else min(n - 1, max(0, int(raw) - 1))
        tgt = min(n - 1, max(0, int(spec.get("target", n)) - 1))
    except (TypeError, ValueError):
        return None
    return cur, tgt


def _summit_plan(spec: dict, top: float | None = None):
    lv = _levels(spec)
    n = len(lv)
    if not 3 <= n <= 6 or n != len(spec.get("levels") or []):
        return None
    ct = _cur_tgt(spec, n)
    if ct is None:
        return None
    cur, tgt = ct
    noted = [bool(str(x.get("text") or "").strip()) for x in lv]
    if any(noted) and not all(noted):
        return None                                    # a note under some names and not others leaves holes in the row
    bare = not any(noted)
    top = _dtop(spec) if top is None else top
    floor = FLOOR if spec.get("source") else 6.4
    slot = CW / n
    w_lab = min(2.9, slot - 0.3)
    xs = [L + slot * (i + 0.5) for i in range(n)]
    label = plain(str(spec.get("current_label", "We are here")))
    tag_w = _one_line(label, "body_bold", 10.5) + 0.46
    if cur is not None and tag_w > 3.2:
        return None
    lead = plain(str(spec.get("lead") or "")).strip()
    rr = [SM_RH if i == cur else SM_R for i in range(n)]
    flag = tgt != cur
    # what stands over each marker: today's tag, the target's pennant, or nothing
    over = [0.62 if i == cur else 0.74 if (flag and i == tgt) else 0.12 for i in range(n)]
    half = [max(rr[i], tag_w / 2 if i == cur else 0.0, 0.45 if (flag and i == tgt) else 0.0) for i in range(n)]
    tiers = ((22, 0), (20, 0), (18, 0), (16, 0), (15, 0)) if bare else ((17, 13.5), (16, 13), (15, 12.5), (14, 12), (13, 12))
    for t_pt, b_pt in tiers:
        ths = [_fit(x["title"], "body_semibold", t_pt, w_lab, 3 if bare else 2, 1.1) for x in lv]
        bhs = [0.0] * n if bare else [_fit(x["text"], "body", b_pt, w_lab, 4, 1.2) for x in lv]
        if None in ths or None in bhs:
            continue
        th, bh = max(ths), max(bhs)
        y_text = floor - (th + (0.08 + bh if bh else 0.0))
        y_base = y_text - 0.3
        y_lo = y_base - 0.38 - rr[0]                   # the first marker stands clear of the ground
        for mode in (("sky", "row") if lead else ("none",)):
            lead_w, lead_h, y_min = 0.0, 0.0, top + 0.08
            if mode == "sky":                          # the lead in the open sky over the low end of the ridge
                lead_w = CW * 0.46
                lead_h = _fit(lead, "body", 15, lead_w, 3, 1.25)
            elif mode == "row":                        # or on a line of its own under the headline
                lead_w = CW * 0.72
                lead_h = _fit(lead, "body", 15, lead_w, 2, 1.25)
                y_min = top + 0.06 + (lead_h or 0.0) + 0.16
            if lead_h is None:
                continue
            rise = min(2.4, y_lo - (y_min + over[-1] + rr[-1]))
            if rise < 0.9:
                continue
            ys = [y_lo - rise * (i / (n - 1)) ** 1.35 for i in range(n)]
            if mode == "sky":
                under = top + 0.06 + lead_h + 0.2
                edge = L + lead_w + 0.2
                k = min(n - 2, max(0, int((edge - xs[0]) // slot)))
                ridge = ys[k] + (ys[k + 1] - ys[k]) * min(1.0, max(0.0, (edge - xs[k]) / slot))
                if ridge < under + 0.1 or any(ys[i] - rr[i] - over[i] < under for i in range(n) if xs[i] - half[i] < edge):
                    continue
            return {"lv": lv, "n": n, "cur": cur, "tgt": tgt, "bare": bare, "xs": xs, "ys": ys, "rr": rr, "w_lab": w_lab,
                    "t_pt": t_pt, "b_pt": b_pt, "th": th, "bhs": bhs, "y_text": y_text, "y_base": y_base, "label": label,
                    "tag_w": tag_w, "lead": lead, "lead_w": lead_w, "lead_h": lead_h, "flag": flag}
    return None


@form("maturity", "summit", original="stairs", fits=lambda s: _summit_plan(s) is not None)
def maturity_summit(spec: dict, ctx: Ctx):
    """The levels as numbered markers on a ridge that climbs from the left to a peak at the right, their names and
    notes in one row at its foot. The stretch already climbed is drawn heavy, today's marker is lit and tagged
    (`current_label`), light runs up the next pitch and a pennant marks the target. For a journey that is a climb:
    each level harder won than the last."""
    plan = _summit_plan(spec)
    if plan is None:
        return hand_back("maturity", spec, ctx, "maturity 'summit' holds 3-6 levels with names of two lines and a short note "
                         "on every level or on none; drawn as stairs")
    rec = ctx.deck.add("maturity", "Title Only")
    rec.meta["variant"] = "summit"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    p = _summit_plan(spec, top) or plan
    lv, n, cur, tgt, xs, ys, rr = (p[k] for k in ("lv", "n", "cur", "tgt", "xs", "ys", "rr"))
    y_base, y_text, w_lab = p["y_base"], p["y_text"], p["w_lab"]
    lit, quiet = _lit(c), c.s["text_muted"]

    lead = c.text(L, top + 0.06, p["lead_w"], p["lead_h"] + 0.06, spec["lead"], name="Lead", size=15, min_size=15,
                  color=c.s["text_secondary"], line_spacing=1.25, max_lines=3) if p["lead"] else None
    # the mountain: light under the ridge, from the ground at the left margin up to the peak and down its far side
    wash = _poly(c, [(L, y_base)] + list(zip(xs, ys)) + [(R, y_base)], name="Summit Wash",
                 fill_raw=fx.linear([(lit, 0, 22 if c.dark else 13), (lit, 100, 0)], 90))
    ground = _rule(c, L, y_base, CW, name="Summit Ground", alpha=55)

    # ---- the ridge, pitch by pitch: climbed, planned, beyond the plan
    pitches = []
    for i in range(n - 1):
        (ax, ay), (bx, by) = (xs[i], ys[i]), (xs[i + 1], ys[i + 1])
        d = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / d, (by - ay) / d
        path = living.Path.line((ax + ux * (rr[i] + 0.09), ay + uy * (rr[i] + 0.09)),
                                (bx - ux * (rr[i + 1] + 0.09), by - uy * (rr[i + 1] + 0.09)))
        if cur is not None and i + 1 <= cur:
            kind, el = "done", living.link(c, path, name=f"Ridge {i + 1}", color=lit, width=2.6, role="diagram")
        elif i + 1 <= tgt and (cur is None or i >= cur):
            kind, el = "plan", living.link(c, path, name=f"Ridge {i + 1}", color=lit, width=1.3, role="diagram")
        else:
            kind, el = "beyond", living.link(c, path, name=f"Ridge {i + 1}", color=quiet, width=1.1, dash="dash", alpha=75,
                                            lit=False, role="diagram")
        pitches.append((kind, el, path))

    # ---- the markers, each with its stem to the ground and its words under it
    made = []
    for i, x_ in enumerate(lv):
        x, y, r = xs[i], ys[i], rr[i]
        here = i == cur
        past = cur is not None and i < cur
        ahead = not here and not past and i <= tgt
        if here:                                       # today: a lit disc
            node = c.ring(x, y, 2 * r, name=f"Level {i + 1} Marker", kind="disc", color=lit, role="diagram", overlap_ok=False)[0]
            ink = c.ink(lit)
        elif past:                                     # climbed: a heavy Ring
            node = c.ring(x, y, 2 * r, name=f"Level {i + 1} Marker", color=lit, thickness=0.2, role="diagram", overlap_ok=False)[0]
            ink = c.s["text"]
        elif ahead:                                    # on the plan: an open Ring
            node = c.ring(x, y, 2 * r, name=f"Level {i + 1} Marker", color=lit, thickness=0.1, role="diagram", overlap_ok=False)[0]
            ink = c.s["text"]
        else:                                          # beyond it: a quiet one
            node = c.ring(x, y, 2 * r, name=f"Level {i + 1} Marker", color=quiet, thickness=0.1, alpha=85, role="diagram",
                          overlap_ok=False)[0]
            ink = c.s["text_secondary"]
        num = c.text(x - r, y - 0.17, 2 * r, 0.34, str(i + 1), name=f"Level {i + 1} Number", size=16 if here else 14,
                     font_role="headline", align="ctr", anchor="ctr", color=ink, fit=False, autofit=False, container=node.id)
        on = here or past or ahead
        stem = _fade(c, x - 0.008, y + r + 0.06, 0.016, y_base - 0.05 - (y + r + 0.06), lit if on else quiet,
                     70 if on else 45, 18, name=f"Level {i + 1} Stem", down=True)
        title = c.text(x - w_lab / 2, y_text, w_lab, p["th"] + 0.05, x_["title"], name=f"Level {i + 1} Title", size=p["t_pt"],
                       min_size=p["t_pt"], font_role="body_semibold", color=c.s["text"] if on else c.s["text_secondary"],
                       align="ctr", line_spacing=1.1, max_lines=3 if p["bare"] else 2)
        note = None if p["bare"] else c.text(x - w_lab / 2, y_text + p["th"] + 0.08, w_lab, p["bhs"][i] + 0.05, x_["text"],
                                             name=f"Level {i + 1} Text", size=p["b_pt"], min_size=p["b_pt"],
                                             color=c.s["text_secondary"], align="ctr", line_spacing=1.2, max_lines=4)
        made.append((node, num, stem, title, note))

    # ---- today's tag, and the pennant on the target
    tag = tag_t = pole = pennant = None
    if cur is not None:
        tx = min(max(xs[cur] - p["tag_w"] / 2, L), R - p["tag_w"])
        tag = c.shape("roundRect", tx, ys[cur] - rr[cur] - 0.16 - 0.3, p["tag_w"], 0.3, name="Here Tag", role="panel", fill=lit,
                      adj={"adj": 50000}, overlap_ok=True)
        tag_t = c.text(tag.x, tag.y, tag.w, tag.h, p["label"], name="Here Label", size=10.5, font_role="body_bold",
                       color=c.ink(lit), align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False, container=tag.id)
    if p["flag"]:
        px, py = xs[tgt], ys[tgt] - rr[tgt] - 0.07
        pole = _fade(c, px - 0.011, py - 0.58, 0.022, 0.58, lit, 100, 65, name="Target Pole", down=True)
        pennant = _poly(c, [(px + 0.011, py - 0.58), (px + 0.42, py - 0.45), (px + 0.011, py - 0.32)], name="Target Pennant",
                        fill_raw=fx.shade_fill(lit))

    # ---- motion: the mountain, the climb marker by marker, then where we are and where we are going
    m.add(lead, "fade", "after", dur=450)
    m.add(wash, "fade", "after", dur=700)
    m.add(ground, "wipe", "with", direction="left", dur=600)
    for i, (node, num, stem, title, note) in enumerate(made):
        dl = 170 * i
        if i:
            m.add(pitches[i - 1][1], "wipe", "with", direction="left", delay=dl - 110, dur=320, level="subtle")
        m.add(node, "zoom_fade", "after" if i == 0 else "with", delay=dl, dur=420, scale_from=0.5, level="subtle")
        m.add(num, "fade", "with", delay=dl + 110, dur=320, level="subtle")
        m.add(stem, "wipe", "with", direction="top", delay=dl + 140, dur=300)
        m.add(title, "float_up", "with", delay=dl + 180, dur=460, level="subtle")
        m.add(note, "fade", "with", delay=dl + 280, dur=420)
    first = "after"
    if m.add(tag, "glide", first, dur=450, dy=0.03, level="subtle") is not None:
        first = "with"
    m.add(tag_t, "fade", "with", delay=120, dur=300, level="subtle")
    if m.add(pole, "wipe", first, direction="bottom", delay=250 if first == "with" else 0, dur=350, level="subtle") is not None:
        first = "with"
    m.add(pennant, "wipe", "with", direction="left", delay=520 if tag is not None else 280, dur=320, level="subtle")
    beacon = made[cur][0] if cur is not None else made[tgt][0]
    living.halo(c, m, beacon, color=lit, pad=0.06, delay=900, period=3400)
    nxt = next((path for kind, _, path in pitches if kind == "plan"), None) if cur is not None else None
    if nxt is not None and nxt.length() >= 1.0:        # light climbs the next pitch, from today toward the target
        living.packets(c, m, nxt, name="Climb Light", color=lit, count=1, size=0.12, tail=2, speed=1.0, rest=1400,
                       delay=1700, t0=0.5)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== exec_summary: quad
# number at the foot, claim, detail, numeral: one size per role across the tiles
_QUAD_TIERS = {2: ((54, 30, 18, 40), (48, 28, 17, 36), (44, 26, 16, 34), (40, 24, 15, 32), (36, 22, 15, 30)),
               3: ((44, 26, 16, 34), (40, 24, 15, 32), (36, 22, 15, 30), (34, 20, 14, 28), (30, 20, 13, 28)),
               4: ((36, 22, 15, 30), (34, 20, 14, 28), (30, 20, 13, 26), (28, 18, 13, 26), (26, 18, 12.5, 24))}
_QUAD_BARE = {2: (38, 34, 30), 3: (30, 28, 26, 24), 4: (26, 24, 22, 20)}      # claims that stand alone are set larger
QD_GAP, QD_PAD = 0.28, 0.3


def _points(spec: dict):
    pts = spec.get("points")
    if not isinstance(pts, list) or any(not isinstance(p, dict) or not str(p.get("title") or "").strip() for p in pts):
        return None
    return pts


def _quad_plan(spec: dict, top: float | None = None):
    pts = _points(spec)
    if pts is None or not 2 <= len(pts) <= 4 or spec.get("layout") == "grid":
        return None
    if any(p.get("quote") for p in pts):
        return None                                    # a tile has no place for what someone said
    n = len(pts)
    mets = [bool(str(p.get("metric") or "").strip()) for p in pts]
    texts = [bool(str(p.get("text") or "").strip()) for p in pts]
    if (any(mets) and not all(mets)) or (any(texts) and not all(texts)):
        return None                                    # a number or a detail on every tile, or on none
    top = max(TOP, _head_end(spec) + 0.32) if top is None else top
    room = FLOOR - top
    tw_ = (CW - QD_GAP * (n - 1)) / n
    iw = tw_ - 2 * QD_PAD
    tiers = _QUAD_TIERS[n]
    if not any(texts):
        tiers = tuple((tiers[0][0], c_pt, 0, tiers[0][3]) for c_pt in _QUAD_BARE[n]) + tiers
    for m_pt, c_pt, t_pt, n_pt in tiers:
        if any(mets) and any(_one_line(p["metric"], "headline", m_pt) > iw for p in pts):
            continue
        chs = [_fit(p["title"], "headline", c_pt, iw, 3, 1.0) for p in pts]
        ths = [_fit(p["text"], "body", t_pt, iw, 5, 1.2) for p in pts] if any(texts) else [0.0] * n
        if None in chs or None in ths:
            continue
        ch, th = max(chs), max(ths)
        num_h = _fl(n_pt)
        foot = 0.22 + 0.16 + _fl(m_pt) if any(mets) else 0.0     # the space over the hairline, under it, the number
        need = QD_PAD + num_h + 0.2 + ch + (0.12 + th if th else 0.0) + foot + QD_PAD
        if need > room:
            continue
        # a tile with a number at its foot may stand a little taller than its words; one without is as tall as they are
        hh = min(room, max(need, min(3.3, need + 0.55))) if any(mets) else need
        return {"pts": pts, "n": n, "tw": tw_, "iw": iw, "m_pt": m_pt if any(mets) else None, "c_pt": c_pt,
                "t_pt": t_pt if any(texts) else None, "n_pt": n_pt, "ch": ch, "ths": ths, "num_h": num_h, "H": hh,
                "y0": top + max(0.0, (room - hh) * 0.45)}
    return None


@form("exec_summary", "quad", original="rows", fits=lambda s: _quad_plan(s) is not None)
def exec_summary_quad(spec: dict, ctx: Ctx):
    """Two to four tall tiles side by side, numbered, each claim set as a headline with its detail under it and its
    number large at the foot of the tile. For short claims of equal weight that each rest on one figure; a `tone:
    risk` tile is marked in Risk Red."""
    if _quad_plan(spec) is None:
        return hand_back("exec_summary", spec, ctx, "exec_summary 'quad' holds 2-4 short claims without quotes, with a number "
                         "and a detail on every tile or on none; drawn as rows")
    rec = ctx.deck.add("exec_summary", "Title Only")
    rec.meta["variant"] = "quad"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    top = max(TOP, head.y + head.text_h + 0.32) if head is not None else TOP
    p = _quad_plan(spec, top) or _quad_plan(spec)
    pts, y0, hh, iw, lit = p["pts"], p["y0"], p["H"], p["iw"], _lit(c)
    for i, pt_ in enumerate(pts):
        x = L + i * (p["tw"] + QD_GAP)
        risk = pt_.get("tone") == "risk"
        tile = c.panel(x, y0, p["tw"], hh, name=f"Point {i + 1} Tile", radius=0.14)
        on = {"container": tile.id}
        # a short tab of light on the tile's top edge: Risk Red where the point is a warning
        tab = _fade(c, x + QD_PAD, y0, 0.7, 0.05, c.s["risk"] if risk else lit, 100, 35, name=f"Point {i + 1} Tab")
        num = c.text(x + QD_PAD, y0 + QD_PAD, 1.4, p["num_h"] + 0.04, f"{i + 1:02d}", name=f"Point {i + 1} Number",
                     size=p["n_pt"], font_role="headline_light", color=c.s["text"] if risk else c.s["accent"],
                     number=not risk, line_spacing=1.0, fit=False, autofit=False, **on)
        warn = None
        if risk:                                       # a warning is marked by shape as well as colour: a Risk Red Ring
            warn = c.ring(x + p["tw"] - QD_PAD - 0.21, y0 + QD_PAD + p["num_h"] / 2, 0.42, name=f"Point {i + 1} Risk Ring",
                          color=c.s["risk"], role="diagram", overlap_ok=False)[0]
            warn.container = tile.id
        cy = y0 + QD_PAD + p["num_h"] + 0.2
        claim = c.text(x + QD_PAD, cy, iw, p["ch"] + 0.05, pt_["title"], name=f"Point {i + 1} Claim", size=p["c_pt"],
                       min_size=p["c_pt"], font_role="headline", line_spacing=1.0, max_lines=3, balance=False, **on)
        detail = c.text(x + QD_PAD, cy + p["ch"] + 0.12, iw, p["ths"][i] + 0.05, pt_["text"], name=f"Point {i + 1} Detail",
                        size=p["t_pt"], min_size=p["t_pt"], color=c.s["text_secondary"], line_spacing=1.2, balance=False,
                        **on) if p["t_pt"] else None
        rule = metric = None
        if p["m_pt"]:
            fl_m = _fl(p["m_pt"])
            my = y0 + hh - QD_PAD - fl_m
            rule = _rule(c, x + QD_PAD, my - 0.16, iw, name=f"Point {i + 1} Rule", color=c.s["risk"] if risk else None,
                         container=tile.id)
            metric = c.text(x + QD_PAD, my, iw, fl_m + 0.05, pt_["metric"], name=f"Point {i + 1} Metric", number=not risk,
                            size=p["m_pt"], min_size=p["m_pt"], font_role="headline",
                            color=c.s["text"] if risk else c.s["accent"],     # a warning's number is not set in green
                            line_spacing=1.0, max_lines=1, autofit=False, balance=False, **on)
        m.add(tile, "float_up", "after" if i == 0 else m.step, dur=550, offset=0.02, level="subtle")
        m.add(tab, "wipe", "with", direction="left", delay=200, dur=350, level="subtle")
        for q, e in enumerate(x_ for x_ in (num, claim, detail) if x_ is not None):
            m.add(e, "fade", "with", delay=150 + q * 90, dur=420, level="subtle")
        m.add(warn, "zoom_fade", "with", delay=260, dur=420, scale_from=0.6, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=420, dur=400)
        m.add(metric, "zoom_fade", "with", delay=480, dur=550, scale_from=0.85, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== agenda: track
def _items(spec: dict):
    items = spec.get("items")
    if not isinstance(items, list):
        return None
    out = [it if isinstance(it, str) else (it.get("title") if isinstance(it, dict) else None) for it in items]
    return None if any(not str(t or "").strip() for t in out) else [str(t) for t in out]


def _active(spec: dict, n: int):
    a = spec.get("active")
    return a if isinstance(a, int) and not isinstance(a, bool) and 1 <= a <= n else None


def _item_name(ctx: Ctx, labels, i: int) -> str:
    """An agenda whose items are the deck's chapters names them as the dividers do, so Morph grows each item into
    its divider (the built-in list and tiles do the same)."""
    return f"!!Chapter {i + 1}" if ctx.section_count == len(labels) else f"Agenda {i + 1} Item"


def _track_plan(spec: dict):
    labels = _items(spec)
    if labels is None or not 3 <= len(labels) <= 7:      # two chapters leave the line all but empty
        return None
    n = len(labels)
    title = str(spec.get("headline") or i18n.t("agenda"))
    ls = tokens()["typography"]["line_spacing"]["headline"]
    hf = textfit.fit(plain(title), "headline", 11.0 * 72, 1.25 * 72, 40, 30, ls, max_lines=2)
    if not hf.fits or hf.broken_word:
        return None
    y = 0.62 + hf.height_pt / 72
    lead_h = 0.0
    if spec.get("lead"):
        lf = textfit.fit(plain(str(spec["lead"])), "body", 9.0 * 72, 0.75 * 72, 16, 13, 1.15, max_lines=2)
        if not lf.fits or lf.broken_word:
            return None
        lead_h = lf.height_pt / 72
        y += 0.18 + lead_h
    top = max(2.0, y + 0.45)
    room = BOTTOM - top
    active = _active(spec, n)
    d = 0.8 if n <= 3 else 0.68 if n <= 5 else 0.6
    da = d * 1.25 if active else d                     # the chapter we are in stands larger
    pitch = (CW - da) / (n - 1)
    # a name may run as wide as leaves a gap to the next name on its side of the line: the first and last names are
    # set from the margins, the others are centred on their stations
    w_lab = min({2: 5.0, 3: 4.4, 4: 3.9}.get(n, 9.9), 2 * pitch - 0.34,
                (2 * pitch + da / 2 - 0.34) / 1.5 if n >= 4 else 9.9, (CW - 0.4) / 2 if n == 3 else 9.9)
    side_h = min(1.7, (room - da) / 2 - 0.3)           # what a name may take on its side of the line
    if side_h < 0.5:
        return None
    pt0 = 34 if n <= 3 else 28 if n == 4 else 24 if n == 5 else 21 if n == 6 else 19
    fits_ = [textfit.fit(plain(t), "headline", w_lab * 72, side_h * 72, pt0, 16, 1.0, max_lines=3) for t in labels]
    if any(not f.fits or f.broken_word for f in fits_):
        return None
    pt = pt_a = min(f.pt for f in fits_)
    if active:
        fa = textfit.fit(plain(labels[active - 1]), "headline", w_lab * 72, side_h * 72, pt * 1.16, pt * 1.16, 1.0, max_lines=3)
        if fa.fits and not fa.broken_word:
            pt_a = pt * 1.16                           # the chapter we are in is set a size up
    hs = [_h(t, "headline", pt_a if active and i + 1 == active else pt, w_lab, 1.0) for i, t in enumerate(labels)]
    up, dn = max(hs[0::2]), max(hs[1::2])
    stem = max(0.3, min(0.66, (room - da - up - dn) / 2 * 0.5))
    block = up + dn + da + 2 * stem
    return {"labels": labels, "title": title, "lead_h": lead_h, "active": active, "d": d, "da": da, "pitch": pitch,
            "w_lab": w_lab, "pt": pt, "pt_a": pt_a, "up": up, "dn": dn, "stem": stem,
            "y_line": top + (room - block) / 2 + up + stem + da / 2}


@form("agenda", "track", fits=lambda s: _track_plan(s) is not None)
def agenda_track(spec: dict, ctx: Ctx):
    """The chapters as numbered stations on one line that crosses the slide from margin to margin, their names set
    above and below it in turn. The line is lit as far as the chapter we are in, which stands larger. For three to
    seven chapters; the alternation gives long names room."""
    p = _track_plan(spec)
    if p is None:
        return hand_back("agenda", spec, ctx, "agenda 'track' holds 3-7 chapters whose names fit above and below one line, "
                         "under a headline of two lines at most; drawn as a list")
    rec = ctx.deck.add("agenda", "Title Only")
    rec.meta["variant"] = "track"
    c, m = rec.canvas, Motion(rec, ctx)
    labels, active, d, da, pitch, w_lab, stem, yl = (p[k] for k in ("labels", "active", "d", "da", "pitch", "w_lab", "stem",
                                                                     "y_line"))
    n, lit = len(labels), _lit(c)
    head = c.title(p["title"], x=L, y=0.62, w=11.0, h=1.25, size=40, min_size=30, max_lines=2)
    lead = c.text(L, 0.62 + head.text_h + 0.18, 9.0, p["lead_h"] + 0.06, spec["lead"], name="Agenda Lead", size=16, min_size=13,
                  color=c.s["text_secondary"], max_lines=2) if spec.get("lead") else None
    xs = [L + da / 2 + i * pitch for i in range(n)]
    # the line: quiet from end to end, lit over it as far as the chapter we are in (all of it when none is marked)
    reach = xs[active - 1] if active else xs[-1]
    ahead = living.link(c, living.Path.line((xs[0], yl), (xs[-1], yl)), name="Agenda Line", color=c.s["text_muted"], width=1.1,
                        lit=False, alpha=60) if active and active < n else None
    lit_path = living.Path.line((xs[0], yl), (reach, yl)) if reach - xs[0] > 0.1 else None
    done = living.link(c, lit_path, name="Agenda Line Lit", color=lit, width=1.8) if lit_path is not None else None
    els = []
    for i, label in enumerate(labels):
        x = xs[i]
        here = active is not None and i + 1 == active
        dim = active is not None and not here
        above = i % 2 == 0
        r = (da if here else d) / 2
        # a station is a solid token on the line, so the line (and the light on it) passes behind it
        back = None if here else c.shape("ellipse", x - r, yl - r, 2 * r, 2 * r, name=f"Agenda {i + 1} Station", role="decor",
                                         overlap_ok=True, fill=c.s["panel"])
        ring = c.ring(x, yl, 2 * r, name=f"Agenda {i + 1} Ring", kind="disc" if here else "foundational",
                      color=lit if here else c.s["brand"], thickness=0.1, role="diagram", overlap_ok=False)[0]
        num = c.text(x - r, yl - 0.18, 2 * r, 0.36, str(i + 1), name=f"Agenda {i + 1} Number",
                     size=19 if here else 17 if d >= 0.75 else 15, font_role="headline", align="ctr", anchor="ctr",
                     color=c.ink(lit) if here else (c.s["text_secondary"] if dim else c.s["accent"]), fit=False, autofit=False,
                     container=ring.id)
        # a short stroke of light joins the station to its name
        tcol = c.s["text_muted"] if dim else lit
        reach_ = da / 2 + stem - 0.08
        tick = _fade(c, x - 0.009, yl - reach_, 0.018, reach_ - r - 0.05, tcol, 25, 85, name=f"Agenda {i + 1} Tick", down=True) \
            if above else _fade(c, x - 0.009, yl + r + 0.05, 0.018, reach_ - r - 0.05, tcol, 85, 25, name=f"Agenda {i + 1} Tick",
                                down=True)
        size = p["pt_a"] if here else p["pt"]
        bx = L if i == 0 else R - w_lab if i == n - 1 else x - w_lab / 2
        box = (bx, yl - da / 2 - stem - p["up"] - 0.05, w_lab, p["up"] + 0.05) if above else \
            (bx, yl + da / 2 + stem, w_lab, p["dn"] + 0.05)
        txt = c.text(*box, label, name=_item_name(ctx, labels, i), size=size, min_size=size, font_role="headline",
                     anchor="b" if above else "t", align="l" if i == 0 else "r" if i == n - 1 else "ctr", line_spacing=1.0,
                     max_lines=3, color=c.s["text_muted"] if dim else c.s["text"])
        els.append((back, ring, num, tick, txt, above))
    m.add(head, "fade", "after", dur=500)
    m.add(lead, "fade", "with", delay=150, dur=500)
    first = "after"
    if m.add(ahead, "wipe", first, direction="left", dur=700, level="subtle") is not None:
        first = "with"
    m.add(done, "wipe", first, direction="left", dur=700, level="subtle")
    for i, (back, ring, num, tick, txt, above) in enumerate(els):
        dl = 120 + i * 120
        m.add(back, "zoom_fade", "with", delay=dl, dur=420, scale_from=0.6)
        m.add(ring, "zoom_fade", "with", delay=dl, dur=420, scale_from=0.6)
        m.add(num, "fade", "with", delay=dl + 100, dur=350)
        m.add(tick, "wipe", "with", delay=dl + 160, dur=280, direction="bottom" if above else "top")
        m.add(txt, "float_up", "with", delay=dl + 130, dur=480)
        if (c.dark and active is None) or i + 1 == active:
            living.halo(c, m, ring, color=lit, pad=0.05, delay=1000 + i * 120)
    if lit_path is not None and lit_path.length() >= 1.2:      # light runs the lit stretch, toward the chapter we are in
        runs = (active or n) - 1                       # it rests halfway along the middle stretch of the lit line
        dots = living.packets(c, m, lit_path, name="Agenda Light", color=lit, count=1, size=0.11, tail=2, delay=1600,
                              rest=1800, t0=(runs // 2 + 0.5) / runs,
                              avoid=[(x - da / 2 - 0.16, yl - 0.4, x + da / 2 + 0.16, yl + 0.4) for x in xs])
        under = els[0][0] or els[0][1]
        for dot in dots:
            c.place_before(dot, under)                 # it passes behind the stations and rests between two of them
    return rec


# ================================================================== pillars: banners
# numeral, title, text: one size per role across the banners
_BANNER_TIERS = {2: ((60, 30, 18), (54, 28, 17), (48, 26, 16), (44, 24, 16), (40, 22, 15), (36, 20, 14)),
                 3: ((54, 28, 17), (48, 26, 16), (44, 24, 15), (40, 22, 15), (36, 20, 14), (34, 20, 13), (30, 18, 13)),
                 4: ((48, 24, 15), (44, 22, 15), (40, 22, 14), (36, 20, 14), (34, 20, 13), (30, 18, 13), (28, 18, 12.5),
                     (26, 17, 12))}
BN_GAP, BN_PAD, BN_ICON, BN_FOOT = 0.3, 0.3, 0.56, 0.2      # between banners, inside one, an icon, the foot's share


def _pillars(spec: dict):
    raw = spec.get("pillars")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 4 or any(not isinstance(p, dict) or not p.get("title") for p in raw):
        return None
    return raw


def _banner_plan(spec: dict, top: float | None = None):
    items = _pillars(spec)
    if items is None or spec.get("lead"):
        return None                                    # a lead has no place on a rail (the portico sets it)
    n = len(items)
    if any(not str(p.get("text") or "").strip() for p in items):
        return None                                    # a banner is a numeral, a name and what it means
    icons = [bool(p.get("icon")) for p in items]
    if any(icons) and not all(icons):
        return None                                    # icons on every banner or on none
    top = max(TOP, _head_end(spec) + 0.3) if top is None else top
    bw = (CW - BN_GAP * (n - 1)) / n
    iw = bw - 2 * BN_PAD
    hmax = FLOOR - top - 0.16                          # under the rail, down to the tip of the foot
    tiers = _BANNER_TIERS[n]
    for num_pt, t_pt, b_pt, t_lines in [(a, b, d, 1) for a, b, d in tiers if b >= 22] + [(a, b, d, 2) for a, b, d in tiers]:
        ths = [_fit(p["title"], "headline", t_pt, iw, t_lines, 1.0) for p in items]
        bhs = [_fit(p["text"], "body", b_pt, iw, 9, 1.2) for p in items]
        if None in ths or None in bhs:
            continue
        head_h = max(_fl(num_pt), BN_ICON if all(icons) else 0.0)
        need = BN_PAD + head_h + 0.26 + max(ths) + 0.12 + max(bhs) + 0.22     # down to where the foot starts to taper
        hh = max(need / (1 - BN_FOOT), min(3.0, hmax))
        if hh > hmax:
            continue
        return {"items": items, "n": n, "bw": bw, "iw": iw, "num_pt": num_pt, "t_pt": t_pt, "b_pt": b_pt, "th": max(ths),
                "bhs": bhs, "head_h": head_h, "H": hh, "icons": all(icons),
                "y0": top + max(0.0, (hmax - hh) * 0.4)}
    return None


def _banner(c, x: float, y: float, w: float, h: float, *, name: str):
    """A banner with a pointed foot, in the look's own material."""
    el = c.panel(x, y, w, h, name=name, prst="flowChartOffpageConnector")
    if "material" not in el.meta:                      # the plain material shades only the outlines it knows: shade this one
        c.remove(el)
        el = c.shape("flowChartOffpageConnector", x, y, w, h, name=name, role="panel", fill_raw=fx.shade_fill(c.s["panel"]),
                     line_raw=fx.rim_line(c.dark, 0.75), effects_raw=fx.depth(w, h, c.dark, None))
        el.fill = c.s["panel"]
    return el


@form("pillars", "banners", fits=lambda s: _banner_plan(s) is not None)
def pillars_banners(spec: dict, ctx: Ctx):
    """The pillars as banners hanging side by side from one lit rail, each with a large numeral at its head, its name
    and what it means beneath, and a pointed foot. For principles or commitments of equal standing; an `icon` on
    every pillar is drawn beside its numeral. The banners unroll from the rail one after another."""
    if _banner_plan(spec) is None:
        return hand_back("pillars", spec, ctx, "pillars 'banners' holds 2-4 pillars that each have a name and a short text "
                         "(icons on all or none, no lead); drawn as columns")
    from ..icons import find
    rec = ctx.deck.add("pillars", "Title Only")
    rec.meta["variant"] = "banners"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    top = max(TOP, head.y + head.text_h + 0.3) if head is not None else TOP
    p = _banner_plan(spec, top) or _banner_plan(spec)
    items, n, bw, iw, hh, lit = p["items"], p["n"], p["bw"], p["iw"], p["H"], _lit(c)
    names = [find(str(q["icon"]), c.surface_name) for q in items] if p["icons"] else []
    if p["icons"] and not all(names):
        ctx.warnings.append(f"slide {ctx.slide_no}: pillars 'banners' draws icons on every banner or on none, and found "
                            "none for one of them; the banners are drawn without icons")
        names = []
    rail_y = p["y0"] + 0.04
    by = rail_y + 0.12
    rail_path = living.Path.line((L, rail_y), (R, rail_y))
    rail = living.link(c, rail_path, name="Banner Rail", color=lit, width=2.0)
    made = []
    for i, it in enumerate(items):
        x = L + i * (bw + BN_GAP)
        ban = _banner(c, x, by, bw, hh, name=f"Pillar {i + 1} Banner")
        on = {"container": ban.id}
        num = c.text(x + BN_PAD, by + BN_PAD, iw - (BN_ICON + 0.2 if names else 0.0), p["head_h"], f"{i + 1:02d}",
                     name=f"Pillar {i + 1} Number", size=p["num_pt"], font_role="headline_light", color=c.s["accent"],
                     number=True, anchor="ctr", line_spacing=1.0, fit=False, autofit=False, **on)
        icon = None
        if names:
            icon = c.icon(names[i], x + bw - BN_PAD - BN_ICON, by + BN_PAD + (p["head_h"] - BN_ICON) / 2, BN_ICON,
                          label=str(it["title"]), el_name=f"Pillar {i + 1} Icon", on=ban.fill if ban.fill and len(ban.fill) == 6 else None)
            icon.container = ban.id
        ty = by + BN_PAD + p["head_h"] + 0.26
        tab = _fade(c, x + BN_PAD, ty - 0.15, 0.62, 0.035, lit, 100, 30, name=f"Pillar {i + 1} Tab", container=ban.id)
        title = c.text(x + BN_PAD, ty, iw, p["th"] + 0.05, it["title"], name=f"Pillar {i + 1} Title", size=p["t_pt"],
                       min_size=p["t_pt"], font_role="headline", line_spacing=1.0, max_lines=2, balance=False, **on)
        text = c.text(x + BN_PAD, ty + p["th"] + 0.12, iw, p["bhs"][i] + 0.05, it["text"], name=f"Pillar {i + 1} Text",
                      size=p["b_pt"], min_size=p["b_pt"], color=c.s["text_secondary"], line_spacing=1.2, balance=False, **on)
        made.append((ban, num, icon, tab, title, text))
    # the rail draws across, the banners unroll from it one after another, then light runs the rail
    m.add(rail, "wipe", "after", direction="left", dur=650, level="subtle")
    for i, (ban, num, icon, tab, title, text) in enumerate(made):
        dl = 200 + i * 170
        m.add(ban, "wipe", "with", direction="top", delay=dl, dur=650, level="subtle")
        m.add(num, "fade", "with", delay=dl + 300, dur=400, level="subtle")
        m.add(icon, "zoom_fade", "with", delay=dl + 360, dur=420, scale_from=0.6)
        m.add(tab, "wipe", "with", direction="left", delay=dl + 420, dur=320)
        m.add(title, "float_up", "with", delay=dl + 420, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=dl + 520, dur=450, level="subtle")
    living.packets(c, m, rail_path, name="Rail Light", color=lit, count=1, size=0.1, tail=2, speed=2.4, rest=1600,
                   delay=1300, t0=0.5 if n % 2 == 0 else 0.5 - (bw + BN_GAP) / (2 * CW))
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples for the form check
_SRC = "Sample content for the form check"

SAMPLES = {
    ("acronym", "spine"): [
        {"headline": "One policy now covers the *offices and the plants*",
         "letters": [{"letter": "IT", "term": "Office network", "text": "Laptops, phones and the apps people use every day."},
                     {"letter": "OT", "term": "Plant network", "text": "The controllers and sensors that run each production line."}]},
        {"kicker": "What the name means", "headline": "SASE puts the network and its security in *one service*",
         "letters": [{"term": "Secure", "text": "Every connection is inspected, wherever it starts."},
                     {"term": "Access", "text": "People reach the apps they need and nothing else."},
                     {"term": "Service", "text": "It is delivered from the cloud. There are no boxes to patch."},
                     {"term": "Edge", "highlight": True, "text": "It runs in a PoP close to every site and user."}]},
        {"kicker": "The programme", "headline": "What *SIMPLE* stands for in this rollout", "word": "SIMPLE", "source": _SRC,
         "letters": [{"term": "Sites", "text": "Every branch on one network."},
                     {"term": "Identity", "text": "Access follows the person."},
                     {"term": "Monitoring", "text": "One console for the whole estate."},
                     {"term": "Policy", "highlight": True, "text": "Written once and applied everywhere."},
                     {"term": "Links", "text": "Two circuits at each site."},
                     {"term": "Edge", "text": "Security runs in the nearest PoP."}]},
    ],
    ("case_study", "headline"): [
        {"headline": "One change window replaced forty",
         "challenge": "Store firewalls were updated by hand, one region at a time, at night.",
         "solution": "A single policy now reaches every store when it is saved.",
         "outcomes": [{"value": "40 to 1", "label": "change windows each quarter"}]},
        {"headline": "A logistics group put its depots on one policy",
         "customer": "Example customer", "industry": "Logistics",
         "challenge": "Each depot had its own firewall and its own rule set. A change took a fortnight to arrive.",
         "solution": "Ten depots a week moved onto the platform. Each old appliance was switched off on the day.",
         "outcomes": [{"value": "180", "label": "depots on one rule base"},
                      {"value": "1 day", "label": "for a change to reach them all"}]},
        {"kicker": "Customer story", "headline": "The security team got its weekends back",
         "customer": "Example customer", "industry": "Healthcare", "source": _SRC,
         "challenge": "Three consoles showed three partial pictures of one incident. Analysts lost the first hour deciding "
                      "which to believe.",
         "solution": "Network and security events now arrive as one story per incident. The analyst on call reads one page.",
         "outcomes": [{"value": "12 min", "label": "median time to understand an alert"},
                      {"value": "3 to 1", "label": "consoles to watch"},
                      {"value": "0", "label": "weekend call-outs last quarter"}]},
    ],
    ("maturity", "summit"): [
        {"headline": "The first step is the one that matters",
         "levels": [{"title": "Appliances at every site"}, {"title": "Sites on one network"},
                    {"title": "Security in the network"}]},
        {"headline": "Two steps from one policy for every site", "current": 2, "target": 4, "current_label": "Today",
         "levels": [{"title": "Separate tools", "text": "A firewall, a VPN and a web gateway, each with its own console."},
                    {"title": "Shared visibility", "text": "Events land in one place. Policy is still set three times."},
                    {"title": "One policy", "text": "A rule is written once and applies everywhere."},
                    {"title": "One platform", "text": "Networking and security run as one service."}]},
        {"kicker": "Programme status", "headline": "Where the rollout stands after the first quarter", "source": _SRC,
         "current": 3, "target": 5, "current_label": "End of Q1",
         "lead": "Two regions are live. This year's plan reaches the data centres.",
         "levels": [{"title": "Pilot", "text": "Twelve stores"}, {"title": "Region one", "text": "The north"},
                    {"title": "Region two", "text": "The south"}, {"title": "All stores", "text": "The other regions"},
                    {"title": "Data centres", "text": "Both sites"}, {"title": "Partners", "text": "Supplier access"}]},
    ],
    ("exec_summary", "quad"): [
        {"headline": "Two decisions for the committee",
         "points": [{"title": "Approve a pilot at nine sites this spring"},
                    {"title": "Hold the firewall renewal until the pilot reports"}]},
        {"headline": "Three findings from the network review",
         "points": [{"title": "New sites wait weeks for a circuit", "metric": "23 days",
                     "text": "Average lead time for a branch link last year."},
                    {"title": "Most traffic already goes to the cloud", "metric": "64%",
                     "text": "It still passes through the two data centres first."},
                    {"title": "Firewall renewals land in March", "metric": "41 sites",
                     "text": "Deciding before then avoids another three-year term."}]},
        {"kicker": "Executive summary", "headline": "Where the branch network stands, and what we propose", "source": _SRC,
         "points": [{"title": "Every branch runs its own firewall", "metric": "41 boxes",
                     "text": "Each one is patched by hand, a site at a time."},
                    {"title": "The VPN leaves support this autumn", "metric": "2 units", "tone": "risk",
                     "text": "Remote users depend on both of them."},
                    {"title": "Cloud traffic takes the long way", "metric": "+38 ms",
                     "text": "It crosses a data centre before it reaches the internet."},
                    {"title": "One service can replace all three", "metric": "9 sites",
                     "text": "The pilot starts in spring and runs for twelve weeks."}]},
    ],
    ("agenda", "track"): [
        {"items": ["What the review found", "What we propose", "What happens next"]},
        {"headline": "Today's session", "lead": "Ninety minutes, with a break after the demo.", "active": 3,
         "items": [{"title": "Your priorities for the year"}, {"title": "What we heard from the sites"},
                   {"title": "A live look at the console"}, {"title": "Pilot scope and timing"},
                   {"title": "Questions"}]},
        {"headline": "What we will cover this morning", "lead": "Stop us at any point. The order can change.",
         "items": ["Why the estate costs more each year", "How traffic moves between sites today",
                   "What a single service would replace", "Security for people working from home",
                   "The pilot at nine sites", "Cost over three years", "What we need from you"]},
    ],
    ("pillars", "banners"): [
        {"headline": "Network and security teams now *share* one view",
         "pillars": [{"title": "One console", "text": "Both teams see the same sites, users and events."},
                     {"title": "One policy", "text": "A rule is written once and applies everywhere."}]},
        {"kicker": "How we think about it", "headline": "Security that *follows the user* wherever work happens",
         "pillars": [{"title": "See", "text": "Every user, device and app shows up in one place."},
                     {"title": "Decide", "text": "One policy says who may reach what, from any site."},
                     {"title": "Protect", "text": "Traffic is inspected in the PoP nearest to the user."}]},
        {"kicker": "Our commitments", "headline": "Each rollout rests on *four commitments*", "source": _SRC,
         "pillars": [{"title": "No site left dark", "icon": "branch",
                      "text": "The old link stays up until the new one has run a week."},
                     {"title": "One named owner", "icon": "users",
                      "text": "One engineer runs your rollout from first site to last."},
                     {"title": "Policy before boxes", "icon": "policy",
                      "text": "Rules are agreed and tested before hardware ships."},
                     {"title": "Numbers you can check", "icon": "visibility",
                      "text": "Uptime at every site, shared with you each month."}]},
    ],
}
