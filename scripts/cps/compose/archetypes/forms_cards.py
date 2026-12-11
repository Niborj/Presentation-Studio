"""Plug-in forms for decisions, frameworks, comparisons and capability families (1.26).

options          rows     each option one full-width row in the look's material: its name at the left, its points across
                          the middle, its value at the right; the recommended row is lit, wider, and lands last
                 podium   the options stand on blocks on one floor: the recommended block tallest and lit, the others
                          stepping down from it, each option's value on the face of its block
pillars          portico  the pillars as tall columns between a plinth and a lintel; a `lead` is set on the lintel, lit
                 steps    the pillars as numbered steps of one stair, each a step higher, a line of light climbing them
comparison       versus   two cards face each other across the Ring: the old way set back and dimmed, the new way lit
                 ledger   one slim card per pair of points, the answers on the right standing on one lit plate
capability_grid  rail     the capabilities as Rings along one lit rail, their words flagged above and below it in turn
                 ribbon   one wide plate parted by hairlines of light into a cell per capability

Every form is dealt only where it holds the content (`fits`, from the same plan the form draws), is drawn in the look's
material with shaded fills, and passes the QA in all fourteen looks
(`python -m cps.formcheck options pillars comparison capability_grid`).
"""
from __future__ import annotations

import math

from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
TOP, FLOOR = 2.3, 6.3               # the content area: under a two-line headline, above the source line
WHITE = "FFFFFF"                    # words on the lit feature panel


# ------------------------------------------------------------------ measuring and small parts
def _fit(text, role: str, pt: float, w: float, lines: int, ls: float = 1.15) -> float | None:
    """The height of a text set at `pt` in a box `w` wide - or None when it would run past `lines` lines or break a
    word. Plans are made of these, so a form never fits content it would have to shrink or cut."""
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return None if len(m.lines) > lines or m.broken_word else m.height_pt / 72


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _mid(pt: float, ls: float = 1.15) -> float:
    """How far under the top of a text box the middle of its first line's letters sits (where a marker goes)."""
    return 0.56 * textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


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


def _marker(c, x: float, y: float, d: float, *, name: str, color: str, container: int | None = None, solid: bool = False):
    """A point's mark: a small Ring (or a lit disc where the point is an answer)."""
    el = c.ring(x, y, d, name=name, kind="disc" if solid else "foundational", color=color, thickness=0.22, role="diagram")[0]
    el.container = container
    return el


def _badge_text(o: dict) -> str:
    return plain(str(o.get("badge") or i18n.t("recommended"))).upper()


def _badge_w(label: str) -> float:
    return _one_line(label, "body_bold", 10.5, 1.2) + 0.46


def _badge(c, x: float, y: float, label: str, *, container: int | None = None, align: str = "l"):
    """The recommended pill and its label; `x` is its left edge, or its right edge with align='r'."""
    bw = _badge_w(label)
    bx = x - bw if align == "r" else x
    pill = c.shape("roundRect", bx, y, bw, 0.32, name="Recommended Pill", role="panel", adj={"adj": 50000},
                   fill=c.s["accent"] if c.dark else WHITE, container=container,
                   effects_raw=fx.effects(fx.glow(c.s["accent"], 8, 35)) if c.dark else fx.effects(fx.shadow("sm", c.s["text"])))
    lab = c.text(bx, y, bw, 0.32, label, name="Recommended Label", size=10.5, font_role="body_bold", align="ctr", anchor="ctr",
                 color=c.ink(c.s["accent"]) if c.dark else c.accent_text, spacing=1.2, fit=False, autofit=False,
                 container=pill.id)
    return pill, lab


def _calm_entrances(ctx: Ctx) -> bool:
    """A look that turns every rise into a fade (Editorial, Brief): its parts do not drop or slide either."""
    look = getattr(ctx.deck, "look", None)
    return look is not None and look.entrances.get("float_up") == "fade"


# ================================================================== options: rows and podium
def _options(spec: dict):
    raw = spec.get("options")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 4:
        return None
    if any(not isinstance(o, dict) or not o.get("name") or len(o.get("points") or []) > 5 for o in raw):
        return None
    return raw


def _points(o: dict) -> list[str]:
    return [str(p) for p in (o.get("points") or [])]


def _point_columns(opts: list[dict], k: int, pw: float, pt: float, gap_x: float = 0.34, gap_y: float = 0.09,
                   lines: int = 3):
    """Every option's points set in `k` columns across `pw`: per option, its cells (column, offset, height, text) and
    the height of its tallest column. None when a point would run past `lines` lines."""
    tw = (pw - gap_x * (k - 1)) / k - 0.26
    out = []
    for o in opts:
        pts = _points(o)
        per = math.ceil(len(pts) / k) if pts else 0
        cells, tall = [], 0.0
        for j in range(k):
            y = 0.0
            for p in pts[j * per:(j + 1) * per]:
                h = _fit(p, "body", pt, tw, lines)
                if h is None:
                    return None
                cells.append((j, y, h, p))
                y += h + gap_y
            tall = max(tall, y - gap_y if y else 0.0)
        out.append((cells, tall))
    return out


# name size, body size, the air above and below a row's words
_ROW_TIERS = ((26, 15, 0.22), (24, 15, 0.2), (24, 14, 0.2), (22, 14, 0.18), (22, 13, 0.16), (20, 13, 0.14), (20, 12, 0.13),
              (18, 12, 0.12))


def _rows_plan(spec: dict):
    opts = _options(spec)
    if opts is None:
        return None
    n = len(opts)
    win = next((i for i, o in enumerate(opts) if o.get("recommended")), None)
    pad, gut, gap = 0.34, 0.56, 0.14
    inner = CW - 2 * pad
    if win is not None and _badge_w(_badge_text(opts[win])) > 4.5:
        return None                                   # a badge is a word or two, not a sentence
    has_v = any(o.get("value") for o in opts)
    most = max(len(_points(o)) for o in opts)
    lift = 0.0 if win is None else (0.26 if win == 0 else 0.18)     # the badge rides the lit row's top edge
    room = FLOOR - TOP - lift - gap * (n - 1)
    # with no value at the right end, the points are first tried running across the row at every size down to 13pt:
    # taking the largest type first stacked them in the row's middle and left its right third empty (1.26)
    for wide_first in ((True, False) if (most and not has_v) else (False,)):
        for name_pt, body_pt, vpad in _ROW_TIERS:
            if wide_first and body_pt < 13:
                continue
            tag_pt, v_pt = max(12, body_pt - 1), name_pt + 2
            vw = 0.0
            if has_v:
                vw = max(1.5, max(_one_line(o["value"], "headline", v_pt) for o in opts if o.get("value")) + 0.12)
                if vw > 3.0:
                    continue
            side = gut + vw if has_v else 0.0
            name_w = min(3.6, max(2.6, max(_one_line(o["name"], "headline", name_pt) for o in opts) + 0.1))
            # columns of points, the lines a point may take, and whether the name takes the row's left half
            tries = [(k, 3, False) for k in range(1, min(3, most) + 1)] if most else [(1, 3, False)]
            if most and not has_v:
                # no value to anchor the right end: the points run across the row, one line each, where they divide
                # evenly; else they stack in the row's right half, the name in its left
                across = [k for k in (most, 2) if 2 <= k <= 3 and all(len(_points(o)) % k == 0 or len(_points(o)) < k for o in opts)]
                tries = [(k, 1, False) for k in dict.fromkeys(across)] + [(1, 3, True)] + tries[1:]
            if wide_first:
                tries = [t for t in tries if t[1] == 1 and not t[2]]
            for k, lines, half in tries:
                if most:
                    lw = max(2.6, min(name_w, inner - gut - side - 3.6))    # the points keep the wider share
                    lw = max(lw, round(inner * 0.4, 2)) if half else lw
                    pw = inner - lw - gut - side
                    if pw < 3.0:
                        continue
                else:
                    lw, pw = inner - side, 0.0
                left = [(_fit(o["name"], "headline", name_pt, lw, 2, 1.0),
                         _fit(o["tagline"], "body", tag_pt, lw, 2) if o.get("tagline") else 0.0) for o in opts]
                if any(a is None or b is None for a, b in left):
                    continue
                cols = _point_columns(opts, k, pw, body_pt, lines=lines) if most else [([], 0.0)] * n
                if cols is None:
                    continue
                need = [max(nh + (0.05 + th if th else 0.0), ph, 1.2 * v_pt / 72 + 0.1 if o.get("value") else 0.0) + 2 * vpad
                        for (nh, th), (_, ph), o in zip(left, cols, opts)]
                if max(need) * n <= room:
                    return {"opts": opts, "win": win, "pad": pad, "gut": gut, "gap": gap, "lift": lift, "room": room,
                            "name_pt": name_pt, "body_pt": body_pt, "tag_pt": tag_pt, "v_pt": v_pt, "lw": lw, "pw": pw,
                            "vw": vw, "k": k, "left": left, "cols": cols, "rh": max(need)}
    return None


@form("options", "rows", original="cards", fits=lambda s: _rows_plan(s) is not None)
def options_rows(spec: dict, ctx: Ctx):
    """Each option one full-width row in the look's material, read left to right: its name and tagline, its points
    across the middle, its value at the right. The recommended row is the lit one: wider than the rest, its badge on
    its top edge, landing last. For options compared line by line rather than card by card. Where no option has a
    value the points run across the row (one line each) or, failing that, stack in its right half."""
    plan = _rows_plan(spec)
    if plan is None:
        return hand_back("options", spec, ctx, "options 'rows' holds 2-4 options whose name, points and value fit one row "
                                               "each; drawn as cards")
    from .signature import feature_panel
    rec = ctx.deck.add("options", "Title Only")
    rec.meta["variant"] = "rows"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    opts, win, pad, gut, gap, lw, pw, vw, k = (plan[x] for x in ("opts", "win", "pad", "gut", "gap", "lw", "pw", "vw", "k"))
    name_pt, body_pt, tag_pt, v_pt = (plan[x] for x in ("name_pt", "body_pt", "tag_pt", "v_pt"))
    n = len(opts)
    rh = max(plan["rh"], min(1.45, plan["room"] / n))               # short content gets air, not a half-empty slide
    total = rh * n + gap * (n - 1) + plan["lift"]
    y = TOP + max(0.0, (FLOOR - TOP - total) / 2 - 0.1) + (plan["lift"] if win == 0 else 0.0)
    colw = (pw - 0.34 * (k - 1)) / k if pw else 0.0
    made = {}
    for i, o in enumerate(opts):
        on_lit = i == win
        if on_lit and i:
            y += plan["lift"]
        card = feature_panel(c, L - 0.12, y, CW + 0.24, rh, name=f"Option {i + 1}") if on_lit else \
            c.panel(L, y, CW, rh, name=f"Option {i + 1}")
        on = {"container": card.id}
        ink = WHITE if on_lit else c.s["text"]
        sec = (c.s["text_secondary"] if c.dark else WHITE) if on_lit else c.s["text_secondary"]
        tone = WHITE if on_lit else _lit(c)
        nh, th = plan["left"][i]
        yy = y + (rh - (nh + (0.05 + th if th else 0.0))) / 2
        els = [c.text(L + pad, yy, lw, nh + 0.04, o["name"], name=f"Option {i + 1} Name", size=name_pt, min_size=name_pt,
                      font_role="headline", color=ink, max_lines=2, line_spacing=1.0, balance=False,
                      accent=WHITE if (on_lit and not c.dark) else None, **on)]
        if th:
            els.append(c.text(L + pad, yy + nh + 0.05, lw, th + 0.04, o["tagline"], name=f"Option {i + 1} Tagline", size=tag_pt,
                              min_size=tag_pt, color=sec, max_lines=2, balance=False, **on))
        rules, marks = [], []
        hair = {"vertical": True, "color": WHITE if on_lit else None, "alpha": 45 if on_lit else 60, "container": card.id}
        if pw:
            px = L + pad + lw + gut
            rules.append(_rule(c, px - gut / 2, y + 0.16, rh - 0.32, name=f"Option {i + 1} Rule 1", **hair))
            cells, ph = plan["cols"][i]
            py = y + (rh - ph) / 2
            for q, (j, dy, h, text) in enumerate(cells):
                cx = px + j * (colw + 0.34)
                marks.append(_marker(c, cx + 0.07, py + dy + _mid(body_pt), 0.12, name=f"Option {i + 1} Point {q + 1} Marker",
                                     color=tone, container=card.id))
                els.append(c.text(cx + 0.26, py + dy, colw - 0.26, h + 0.04, text, name=f"Option {i + 1} Point {q + 1}",
                                  size=body_pt, min_size=body_pt, color=ink, max_lines=3, balance=False, **on))
        if vw:
            rules.append(_rule(c, R - pad - vw - gut / 2, y + 0.16, rh - 0.32, name=f"Option {i + 1} Rule 2", **hair))
            if o.get("value"):
                els.append(c.text(R - pad - vw, y + 0.06, vw, rh - 0.12, str(o["value"]), name=f"Option {i + 1} Value",
                                  size=v_pt, min_size=v_pt, font_role="headline", color=WHITE if on_lit else c.s["accent"],
                                  number=not on_lit, align="r", anchor="ctr", max_lines=1, line_spacing=1.0, autofit=False,
                                  balance=False, **on))
        badge = _badge(c, R - pad, y - 0.2, _badge_text(o), container=card.id, align="r") if on_lit else None
        made[i] = (card, rules, els, marks, badge)
        y += rh + gap
    order = [i for i in range(n) if i != win] + ([win] if win is not None else [])
    for k_, i in enumerate(order):
        card, rules, els, marks, badge = made[i]
        on_lit = i == win
        trig = m.step if (on_lit and ctx.trigger == "click") else ("after" if k_ == 0 or on_lit else "with")
        dl = k_ * 130 if trig == "with" else 0
        m.add(card, "zoom_fade" if on_lit else "float_up", trig, delay=dl, dur=650 if on_lit else 520, scale_from=0.96,
              offset=0.02, level="subtle")
        for e in rules:
            m.add(e, "wipe", "with", direction="top", delay=dl + 220, dur=420, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 160 + j * 40, dur=380, level="subtle")
        for j, e in enumerate(marks):
            m.add(e, "zoom_fade", "with", delay=dl + 200 + j * 40, dur=320, scale_from=0.4, level="subtle")
        if badge is not None:
            m.add(badge[0], "zoom_fade", "with", delay=dl + 420, dur=420, scale_from=0.5, level="subtle")
            m.add(badge[1], "fade", "with", delay=dl + 520, dur=300, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


_CARD_TIERS = ((26, 15), (24, 15), (24, 14), (22, 14), (22, 13), (20, 13), (20, 12), (18, 12))


def _podium_plan(spec: dict):
    opts = _options(spec)
    if opts is None:
        return None
    wins = [i for i, o in enumerate(opts) if o.get("recommended")]
    if len(wins) != 1 or any(not (_points(o) or o.get("value")) for o in opts):
        return None                                   # a podium has one winner, and every block has a face to fill
    n, win = len(opts), wins[0]
    gap, pad = 0.3, 0.3
    cw = min(4.4, (CW - gap * (n - 1)) / n)
    iw = cw - 2 * pad
    if _badge_w(_badge_text(opts[win])) > iw:
        return None                                   # the badge stands over its block, no wider than the block's words
    dist = [min(2, abs(i - win)) for i in range(n)]
    base = FLOOR - 0.06                               # the floor the blocks stand on
    badge = 0.32 + 0.14
    for name_pt, body_pt in _CARD_TIERS:
        tag_pt, v_pt = max(12, body_pt - 1), name_pt + 6
        cols = []
        for o in opts:
            nh = _fit(o["name"], "headline", name_pt, iw, 2, 1.0)
            th = _fit(o["tagline"], "body", tag_pt, iw, 2) if o.get("tagline") else 0.0
            hs = [_fit(p, "body", body_pt, iw - 0.26, 3) for p in _points(o)]
            wide = bool(o.get("value")) and _one_line(o["value"], "headline", v_pt) > iw
            if nh is None or th is None or None in hs or wide:
                cols = None
                break
            vh = 1.2 * v_pt / 72 if o.get("value") else 0.0
            face = 0.24 + vh + (0.26 if vh and hs else 0.0) + sum(hs) + 0.09 * max(0, len(hs) - 1) + 0.3
            cols.append({"nh": nh, "th": th, "vh": vh, "hs": hs, "head": nh + (0.05 + th if th else 0.0), "face": face})
        if cols is None:
            continue
        for step in (0.56, 0.48, 0.4, 0.32, 0.26):
            # the lit block is tall enough that every other block, a step or two lower, still holds its own face
            tall = max(col["face"] + step * d for col, d in zip(cols, dist))
            tops = [base - (tall - step * d) - 0.16 - col["head"] - (badge if i == win else 0.0)
                    for i, (col, d) in enumerate(zip(cols, dist))]
            if min(tops) >= TOP:
                return {"opts": opts, "win": win, "gap": gap, "pad": pad, "cw": cw, "iw": iw, "dist": dist, "base": base,
                        "name_pt": name_pt, "body_pt": body_pt, "tag_pt": tag_pt, "v_pt": v_pt, "cols": cols, "step": step,
                        "tall": tall, "spare": min(tops) - TOP}
    return None


@form("options", "podium", original="cards", fits=lambda s: _podium_plan(s) is not None)
def options_podium(spec: dict, ctx: Ctx):
    """The options stand on blocks on one floor, as on a podium: each option's name on top of its block, its value
    and points on the block's face. The recommended block is the tallest and the lit one, its badge above it; the
    others step down away from it and rise first. Needs exactly one recommended option."""
    plan = _podium_plan(spec)
    if plan is None:
        return hand_back("options", spec, ctx, "options 'podium' needs exactly one recommended option, and points or a "
                                               "value that fit the face of each block; drawn as cards")
    from .signature import feature_panel
    rec = ctx.deck.add("options", "Title Only")
    rec.meta["variant"] = "podium"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    opts, win, gap, pad, cw, iw, dist, cols, step = (plan[x] for x in ("opts", "win", "gap", "pad", "cw", "iw", "dist", "cols",
                                                                         "step"))
    name_pt, body_pt, tag_pt, v_pt = (plan[x] for x in ("name_pt", "body_pt", "tag_pt", "v_pt"))
    n = len(opts)
    # spare height goes into the blocks first (a podium is tall), then the whole podium moves up to the optical centre
    grow = min(0.5, plan["spare"] * 0.6)
    tall = plan["tall"] + grow
    base = plan["base"] - min(0.3, (plan["spare"] - grow) / 2)
    x0 = L + (CW - n * cw - gap * (n - 1)) / 2
    lit_c = _lit(c)
    floor_path = living.Path.line((L, base + 0.05), (R, base + 0.05))
    floor = living.link(c, floor_path, name="Podium Floor", color=lit_c, width=1.25)
    m.add(floor, "wipe", "after", direction="left", dur=700, level="subtle")
    living.packets(c, m, floor_path, name="Podium Light", color=lit_c, size=0.1, tail=2, speed=2.2, rest=1600, delay=700)
    made = {}
    for i, o in enumerate(opts):
        on_lit = i == win
        col = cols[i]
        x, h = x0 + i * (cw + gap), tall - step * dist[i]
        y = base - h
        block = feature_panel(c, x, y, cw, h, name=f"Option {i + 1}") if on_lit else c.panel(x, y, cw, h, name=f"Option {i + 1}")
        on = {"container": block.id}
        ink = WHITE if on_lit else c.s["text"]
        tone = WHITE if on_lit else lit_c
        tx = x + pad
        hy = y - 0.16 - col["head"]
        heads = [c.text(tx, hy, iw, col["nh"] + 0.04, o["name"], name=f"Option {i + 1} Name", size=name_pt, min_size=name_pt,
                        font_role="headline", max_lines=2, line_spacing=1.0, balance=False)]
        if col["th"]:
            heads.append(c.text(tx, hy + col["nh"] + 0.05, iw, col["th"] + 0.04, o["tagline"], name=f"Option {i + 1} Tagline",
                                size=tag_pt, min_size=tag_pt, color=c.s["text_secondary"], max_lines=2, balance=False))
        badge = _badge(c, tx, hy - 0.14 - 0.32, _badge_text(o)) if on_lit else None
        face, marks, rule = [], [], None
        fy = y + 0.24
        if col["vh"]:
            face.append(c.text(tx, fy, iw, col["vh"] + 0.04, str(o["value"]), name=f"Option {i + 1} Value", size=v_pt,
                               min_size=v_pt, font_role="headline", color=WHITE if on_lit else c.s["accent"],
                               number=not on_lit, max_lines=1, line_spacing=1.0, autofit=False, balance=False, **on))
            fy += col["vh"]
            if col["hs"]:
                rule = c.shape("rect", tx, fy + 0.1, iw, 0.022, name=f"Option {i + 1} Rule", role="decor", overlap_ok=True,
                               fill_raw=fx.linear([(tone, 0, 90), (tone, 100, 0)], 0), line_raw=NOLINE, container=block.id)
                fy += 0.26
        for q, (p, ph) in enumerate(zip(_points(o), col["hs"])):
            marks.append(_marker(c, tx + 0.07, fy + _mid(body_pt), 0.12, name=f"Option {i + 1} Point {q + 1} Marker",
                                 color=tone, container=block.id))
            face.append(c.text(tx + 0.26, fy, iw - 0.26, ph + 0.04, p, name=f"Option {i + 1} Point {q + 1}", size=body_pt,
                               min_size=body_pt, color=ink, max_lines=3, balance=False, **on))
            fy += ph + 0.09
        made[i] = (block, heads, face, marks, rule, badge)
    order = [i for i in range(n) if i != win] + [win]
    for k_, i in enumerate(order):
        block, heads, face, marks, rule, badge = made[i]
        on_lit = i == win
        trig = m.step if (on_lit and ctx.trigger == "click") else ("after" if k_ == 0 or on_lit else "with")
        dl = k_ * 150 if trig == "with" else 0
        m.add(block, "wipe", trig, direction="bottom", delay=dl, dur=720 if on_lit else 560, level="subtle")
        for j, e in enumerate(heads):
            m.add(e, "float_up", "with", delay=dl + 260 + j * 70, dur=450, level="subtle")
        for j, e in enumerate(face):
            m.add(e, "fade", "with", delay=dl + 320 + j * 45, dur=380, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 400, dur=420, level="subtle")
        for j, e in enumerate(marks):
            m.add(e, "zoom_fade", "with", delay=dl + 380 + j * 45, dur=320, scale_from=0.4, level="subtle")
        if badge is not None:
            m.add(badge[0], "zoom_fade", "with", delay=dl + 520, dur=420, scale_from=0.5, level="subtle")
            m.add(badge[1], "fade", "with", delay=dl + 620, dur=300, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== pillars: portico and steps
def _pillars(spec: dict):
    raw = spec.get("pillars")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 4 or any(not isinstance(p, dict) or not p.get("title") for p in raw):
        return None
    return raw


# title size, text size: one size per role across the pillars (a single pillar set smaller reads as a mistake)
_PILLAR_TIERS = ((28, 18), (26, 17), (24, 16), (22, 16), (22, 15), (20, 15), (20, 14), (18, 14), (18, 13), (17, 13), (16, 12))


def _pillar_tiers():
    """Sizes to try, with the lines a title may take: every title on one line while that leaves it 22pt or more
    (a two-word title broken for the sake of two points of size reads as an accident), then two lines."""
    return [(t, b, 1) for t, b in _PILLAR_TIERS if t >= 22] + [(t, b, 2) for t, b in _PILLAR_TIERS]


def _portico_plan(spec: dict):
    items = _pillars(spec)
    if items is None:
        return None
    n = len(items)
    lead = plain(str(spec.get("lead") or "")).strip()
    lead_pt, lh = 0, 0.16                             # no lead: the lintel is a slim beam
    cw = min({2: 4.0, 3: 3.3}.get(n, 2.7), (CW - 0.3 * (n + 1)) / n)
    space = (CW - n * cw) / (n + 1)
    # the lintel and the plinth span the colonnade with a short overhang: over two columns a page-wide lintel
    # stuck out more than an inch at each end (1.26)
    lx = L + space - min(space, 0.45)
    lw = CW - 2 * (lx - L)
    if lead:
        for lead_pt in (22, 20, 18, 16):
            t = _fit(lead, "headline", lead_pt, lw - 1.2, 2, 1.05)
            if t is not None:
                break
        else:
            return None
        lh = max(0.66, t + 0.34)
    pad = 0.26
    iw = cw - 2 * pad
    col_top, col_bot = TOP + lh + 0.12, FLOOR - 0.3   # under the lintel and its line of light; on the plinth's two steps
    mark = 0.5 if any(p.get("icon") for p in items) else 0.24
    for t_pt, b_pt, t_lines in _pillar_tiers():
        ths = [_fit(p["title"], "headline", t_pt, iw, t_lines, 1.0) for p in items]
        bhs = [_fit(p["text"], "body", b_pt, iw, 12, 1.2) if p.get("text") else 0.0 for p in items]
        if None in ths or None in bhs:
            continue
        if pad + mark + 0.14 + max(ths) + 0.16 + max(bhs) + pad <= col_bot - col_top:
            return {"items": items, "lead": lead, "lead_pt": lead_pt, "lh": lh, "cw": cw, "space": space, "pad": pad, "iw": iw,
                    "lx": lx, "lw": lw,
                    "col_top": col_top, "col_bot": col_bot, "mark": mark, "t_pt": t_pt, "b_pt": b_pt, "th": max(ths),
                    "bhs": bhs}
    return None


def _stone(c, x: float, y: float, w: float, h: float, *, name: str):
    """A slim beam of the portico in the brand's deep green, lit from above. The look's own panel all but vanished at
    this height: a sliver of glass on black, of white card on white (1.26)."""
    a, b = ("006F53", "003E34") if c.dark else ("128461", "005543")
    el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj={"adj": int(min(50000, 0.03 / max(0.01, h) * 100000))},
                 fill_raw=fx.linear([(a, 0, None), (b, 100, None)], 90), line_raw=fx.rim_line(c.dark, 0.75),
                 effects_raw=fx.effects(fx.shadow("sm", "002C28")))
    el.fill = b
    el.meta["material"] = "stone"
    return el


def _portico_fits(spec: dict) -> bool:
    """The portico is dealt only to a slide with a `lead` for its lintel: with nothing in the roof it was an empty
    bar over the columns (the 2.0 review). Asked for by name without one, it still draws, with a slim beam."""
    return bool(plain(str(spec.get("lead") or "")).strip()) and _portico_plan(spec) is not None


@form("pillars", "portico", fits=_portico_fits)
def pillars_portico(spec: dict, ctx: Ctx):
    """The pillars as the columns of a portico: tall, slim, standing on a stepped plinth and carrying a lintel. A
    `lead` (the promise the pillars hold up) is set on the lintel, which is then the lit plate; the portico is dealt
    only to a slide that has one (asked for by name without one, the lintel is a slim beam). The columns rise, the
    lintel lands on them, and light runs under it."""
    plan = _portico_plan(spec)
    if plan is None:
        return hand_back("pillars", spec, ctx, "pillars 'portico' holds 2-4 pillars whose words fit a slim column (and a "
                                               "lead of one or two lines); drawn as columns")
    from .diagrams import _icon_or_none
    from .signature import feature_panel
    rec = ctx.deck.add("pillars", "Title Only")
    rec.meta["variant"] = "portico"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    items, lead, lh, cw, space, pad, iw = (plan[x] for x in ("items", "lead", "lh", "cw", "space", "pad", "iw"))
    col_top, col_bot, mark, t_pt, b_pt, th, bhs = (plan[x] for x in ("col_top", "col_bot", "mark", "t_pt", "b_pt", "th", "bhs"))
    lit_c = _lit(c)
    lx, lw = plan["lx"], plan["lw"]
    plinth = [_stone(c, lx, col_bot + 0.2, lw, 0.1, name="Plinth Lower"),
              _stone(c, lx + 0.22, col_bot + 0.07, lw - 0.44, 0.1, name="Plinth Upper")]
    # light stands in the foot of every shaft, in the part the words leave free, from one height, so the colonnade
    # reads as one. It replaces four hairline flutes, which at this size read as stray ticks under the words (1.26)
    flute_y = col_top + pad + mark + 0.14 + th + 0.16 + max(bhs) + 0.3
    flute_h = col_bot - 0.03 - flute_y
    made = []
    for i, p in enumerate(items):
        x = L + space + i * (cw + space)
        col = c.panel(x, col_top, cw, col_bot - col_top, name=f"Pillar {i + 1} Column")
        on = {"container": col.id}
        ic = _icon_or_none(c, p.get("icon"), x + pad, col_top + pad, 0.46, p["title"], f"Pillar {i + 1} Icon", container=col.id)
        parts = [ic or c.text(x + pad, col_top + pad, iw, 0.24, f"{i + 1:02d}", name=f"Pillar {i + 1} Index", size=10.5,
                              font_role="body_semibold", color=c.accent_text, spacing=1.6, fit=False, autofit=False, **on)]
        ty = col_top + pad + mark + 0.14
        parts.append(c.text(x + pad, ty, iw, th + 0.04, p["title"], name=f"Pillar {i + 1} Title", size=t_pt, min_size=t_pt,
                            font_role="headline", max_lines=2, line_spacing=1.0, balance=False, **on))
        if p.get("text"):
            parts.append(c.text(x + pad, ty + th + 0.16, iw, bhs[i] + 0.04, p["text"], name=f"Pillar {i + 1} Text", size=b_pt,
                                min_size=b_pt, color=c.s["text_secondary"], line_spacing=1.2, balance=False, **on))
        flutes = []
        if flute_h >= 0.4:
            flutes.append(c.shape("rect", x + 0.03, flute_y, cw - 0.06, flute_h, name=f"Pillar {i + 1} Foot Light",
                                  role="decor", overlap_ok=True, line_raw=NOLINE, container=col.id,
                                  fill_raw=fx.linear([(lit_c, 0, 0), (lit_c, 100, 26 if c.dark else 16)], 90)))
        base = c.shape("rect", x + 0.14, col_bot - 0.045, cw - 0.28, 0.03, name=f"Pillar {i + 1} Base", role="decor",
                       overlap_ok=True, line_raw=NOLINE, container=col.id,
                       fill_raw=fx.linear([(lit_c, 0, 0), (lit_c, 50, 90), (lit_c, 100, 0)], 0))
        flutes.append(base)
        made.append((col, parts, flutes))
    from_lead = bool(lead)
    lintel = feature_panel(c, lx, TOP, lw, lh, name="Lintel") if from_lead else _stone(c, lx, TOP, lw, lh, name="Lintel")
    words = c.text(lx + 0.6, TOP + 0.06, lw - 1.2, lh - 0.12, lead, name="Lintel Text", size=plan["lead_pt"],
                   min_size=plan["lead_pt"], font_role="headline", color=WHITE, align="ctr", anchor="ctr", max_lines=2,
                   line_spacing=1.05, container=lintel.id) if from_lead else None
    beam = living.Path.line((lx + 0.25, TOP + lh + 0.06), (lx + lw - 0.25, TOP + lh + 0.06))
    arch = living.link(c, beam, name="Architrave", color=lit_c, width=1.25)
    m.add(plinth[0], "wipe", "after", direction="left", dur=500, level="subtle")
    m.add(plinth[1], "wipe", "with", direction="left", delay=120, dur=500, level="subtle")
    for i, (col, parts, flutes) in enumerate(made):
        dl = 220 + i * 150
        m.add(col, "wipe", "with", direction="bottom", delay=dl, dur=620, level="subtle")
        for j, e in enumerate(parts):
            m.add(e, "fade", "with", delay=dl + 300 + j * 80, dur=420, level="subtle")
        for j, e in enumerate(flutes):
            m.add(e, "wipe", "with", direction="bottom", delay=dl + 420 + j * 40, dur=450, level="subtle")
    m.add(lintel, "fade" if _calm_entrances(ctx) else "float_down", "after", dur=650, offset=0.02, level="subtle")
    m.add(words, "fade", "with", delay=250, dur=450, level="subtle")
    m.add(arch, "wipe", "with", direction="left", delay=350, dur=800, level="subtle")
    living.packets(c, m, beam, name="Portico Light", color=lit_c, size=0.1, tail=2, speed=2.4, rest=1500, delay=1100)
    source_line(rec, spec.get("source"))
    return rec


def _steps_plan(spec: dict):
    items = _pillars(spec)
    if items is None or spec.get("lead"):
        return None                                   # a lead has no place on a stair (the portico sets it)
    n = len(items)
    gap, pad, md = 0.16, 0.28, 0.46                   # md: the numbered Ring (or the pillar's icon)
    sw = (CW - gap * (n - 1)) / n                     # the stair spans the field (the 2.0 review: two steps of four
    iw = sw - 2 * pad                                 # and a half inches stood small in the middle of the slide)
    hmax = FLOOR - (TOP + 0.3)                        # the line of light runs just above the top step
    for t_pt, b_pt, t_lines in _pillar_tiers():
        bhs = [_fit(p["text"], "body", b_pt, iw, 12, 1.2) if p.get("text") else 0.0 for p in items]
        if None in bhs:
            continue
        # a title stands beside its mark while every title keeps to one line there; otherwise the mark stands over
        # the title, which takes the step's full width (the 2.0 review: beside an icon on four steps, every title
        # broke after its first word)
        for stack in ((False, True) if t_lines == 1 else (True,)):
            ths = [_fit(p["title"], "headline", t_pt, iw if stack else iw - md - 0.16, t_lines, 1.0) for p in items]
            if None in ths:
                continue
            need = [pad + ((md + 0.14 + a) if stack else max(md, a)) + (0.16 + b if b else 0.0) + pad
                    for a, b in zip(ths, bhs)]
            for rise in (0.62, 0.54, 0.46, 0.38, 0.3):
                h0 = max(nd - i * rise for i, nd in enumerate(need))  # the first step, so that every step holds its words
                if h0 + (n - 1) * rise <= hmax:
                    return {"items": items, "gap": gap, "pad": pad, "md": md, "sw": sw, "iw": iw, "t_pt": t_pt,
                            "b_pt": b_pt, "ths": ths, "bhs": bhs, "rise": rise, "h0": h0, "stack": stack,
                            "spare": hmax - h0 - (n - 1) * rise}
    return None


@form("pillars", "steps", fits=lambda s: _steps_plan(s) is not None)
def pillars_steps(spec: dict, ctx: Ctx):
    """The pillars as the steps of one stair, numbered, each a step higher than the last, with a line of light
    climbing them. For pillars that build on one another - the second needs the first. The stair spans the field and
    stands on its floor, rising left to right; the lower treads show through the taller steps as faint lines where
    the words leave room. A pillar's `icon` takes the place of its number, beside a one-line title or over a longer
    one."""
    plan = _steps_plan(spec)
    if plan is None:
        return hand_back("pillars", spec, ctx, "pillars 'steps' holds 2-4 pillars whose words fit a step (and no lead); "
                                               "drawn as columns")
    from .diagrams import _icon_or_none
    rec = ctx.deck.add("pillars", "Title Only")
    rec.meta["variant"] = "steps"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    items, gap, pad, md, sw, iw, t_pt, b_pt, ths, bhs, rise = (plan[x] for x in ("items", "gap", "pad", "md", "sw", "iw", "t_pt",
                                                                                 "b_pt", "ths", "bhs", "rise"))
    n = len(items)
    stack = plan["stack"]
    # spare height: two or three steps climb higher, and the steps grow by up to a third over their words, so the
    # stair fills the field (the 2.0 review: two short steps floated mid-slide); what is left centres it
    spare = plan["spare"]
    if 1 < n <= 3:
        up = min(spare * 0.5 / (n - 1), max(0.0, (1.25 if n == 2 else 0.95) - rise))
        rise += up
        spare -= up * (n - 1)
    grow = min(spare, max(0.25, 0.35 * plan["h0"]))
    h0 = plan["h0"] + grow
    base = FLOOR - (spare - grow) / 2
    x0 = L + (CW - n * sw - gap * (n - 1)) / 2
    lit_c = _lit(c)
    xs = [x0 + i * (sw + gap) for i in range(n)]
    ys = [base - (h0 + i * rise) for i in range(n)]
    made = []
    for i, p in enumerate(items):
        x, y = xs[i], ys[i]
        card = c.panel(x, y, sw, base - y, name=f"Pillar {i + 1} Step")
        on = {"container": card.id}
        ic = _icon_or_none(c, p.get("icon"), x + pad, y + pad, md, p["title"], f"Pillar {i + 1} Icon", container=card.id)
        marks = [ic]
        if ic is None:
            ring = c.ring(x + pad + md / 2, y + pad + md / 2, md, name=f"Pillar {i + 1} Ring", color=lit_c, thickness=0.09,
                          role="diagram")[0]
            ring.container = card.id
            marks = [ring, c.text(x + pad, y + pad, md, md, str(i + 1), name=f"Pillar {i + 1} Number", size=15,
                                  font_role="body_semibold", align="ctr", anchor="ctr", fit=False, autofit=False, **on)]
        if stack:                                     # the mark over the title, the title the step's full width
            ty, hh = y + pad + md + 0.14, ths[i]
            words = [c.text(x + pad, ty, iw, hh, p["title"], name=f"Pillar {i + 1} Title", size=t_pt, min_size=t_pt,
                            font_role="headline", max_lines=2, line_spacing=1.0, balance=False, **on)]
            bottom = ty + hh
        else:
            hh = max(md, ths[i])
            words = [c.text(x + pad + md + 0.16, y + pad, iw - md - 0.16, hh, p["title"], name=f"Pillar {i + 1} Title",
                            size=t_pt, min_size=t_pt, font_role="headline", anchor="ctr", max_lines=2, line_spacing=1.0,
                            balance=False, **on)]
            bottom = y + pad + hh
        if p.get("text"):
            words.append(c.text(x + pad, bottom + 0.16, iw, bhs[i] + 0.04, p["text"], name=f"Pillar {i + 1} Text", size=b_pt,
                                min_size=b_pt, color=c.s["text_secondary"], line_spacing=1.2, balance=False, **on))
            bottom += 0.16 + bhs[i]
        # the treads of the lower steps carry on through this one, under its words
        treads = [_rule(c, x + 0.18, ys[j], sw - 0.36, name=f"Pillar {i + 1} Tread {j + 1}", alpha=45, container=card.id)
                  for j in range(i) if ys[j] >= bottom + 0.22]
        made.append((card, marks, words, treads))
    # one line of light climbs the stair: over each tread, up each riser in the gap before the next step
    d = 0.13
    pts = [(xs[0], ys[0] - d)]
    for i in range(1, n):
        pts += [(xs[i] - gap / 2, ys[i - 1] - d), (xs[i] - gap / 2, ys[i] - d)]
    pts.append((xs[-1] + sw - 0.16, ys[-1] - d))     # it ends over the last step, not past it (the 2.0 review)
    path = living.fillet(pts, radius=0.12)
    line = living.link(c, path, name="Stair Line", color=lit_c, width=1.5)
    for i, (card, marks, words, treads) in enumerate(made):
        dl = i * 170
        m.add(card, "wipe", "after" if i == 0 else "with", direction="bottom", delay=dl, dur=600, level="subtle")
        for j, e in enumerate(marks):
            m.add(e, "zoom_fade" if j == 0 else "fade", "with", delay=dl + 260 + j * 80, dur=400, scale_from=0.5, level="subtle")
        for j, e in enumerate(words):
            m.add(e, "float_up" if j == 0 else "fade", "with", delay=dl + 320 + j * 90, dur=450, level="subtle")
        for j, e in enumerate(treads):
            m.add(e, "wipe", "with", direction="left", delay=dl + 480 + j * 60, dur=450, level="subtle")
    m.add(line, "wipe", "after", direction="left", dur=500 + 220 * n, level="subtle")
    living.packets(c, m, path, name="Stair Light", color=lit_c, size=0.1, tail=2, speed=1.8, rest=1500, delay=500 + 220 * n)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== comparison: versus and ledger
def _sides(spec: dict):
    """The two sides as the original reads them: labels, points (one to five a side) and tags - 'Today' and
    'With Cato' only when the right side is Cato, else the tags the spec gives, or none."""
    left, right = spec.get("left"), spec.get("right")
    if not (isinstance(left, dict) and isinstance(right, dict) and left.get("label") and right.get("label")):
        return None
    lp, rp = [str(p) for p in left.get("points") or []], [str(p) for p in right.get("points") or []]
    if not (1 <= len(lp) <= 5 and 1 <= len(rp) <= 5):
        return None
    cato = "cato" in plain(str(right["label"])).lower()
    lt = plain(str(left.get("tag", i18n.t("today") if cato else "") or "")).upper()
    rt = plain(str(right.get("tag", i18n.t("with_cato") if cato else "") or "")).upper()
    return {"ll": str(left["label"]), "rl": str(right["label"]), "lp": lp, "rp": rp, "lt": lt, "rt": rt}


def _label_pt(s: dict, lw: float, rw: float) -> float | None:
    """One size for both labels, each on one line (and tags that fit): None when a label is a sentence."""
    if any(t and _one_line(t, "body_semibold", 11, 1.4) > w for t, w in ((s["lt"], lw), (s["rt"], rw))):
        return None
    return next((pt for pt in (26, 24, 22, 20, 18) if _one_line(s["ll"], "headline", pt) <= lw
                 and _one_line(s["rl"], "headline", pt) <= rw), None)


def _versus_plan(spec: dict):
    s = _sides(spec)
    if s is None:
        return None
    mid, pad = 0.86, 0.34                             # the gap the Ring stands in; a card's inner margin
    pw = (CW - mid) / 2
    tw = pw - 2 * pad - 0.36                          # a point, clear of its marker
    lab_pt = _label_pt(s, pw - 2 * pad, pw - 2 * pad)
    if lab_pt is None:
        return None
    tags = bool(s["lt"] or s["rt"])
    head = 0.36 + (0.3 if tags else 0.0) + 1.2 * lab_pt / 72 + 0.34
    rows = max(len(s["lp"]), len(s["rp"]))
    room = FLOOR - TOP - head - 0.3
    for pt in (18, 17, 16, 15, 14, 13, 12):
        hl = [_fit(p, "body", pt, tw, 3) for p in s["lp"]]
        hr = [_fit(p, "body_semibold", pt, tw, 3) for p in s["rp"]]
        if None in hl or None in hr:
            continue
        hs = [max(hl[i] if i < len(hl) else 0.0, hr[i] if i < len(hr) else 0.0) + 0.22 for i in range(rows)]
        if sum(hs) <= room:
            return {**s, "mid": mid, "pad": pad, "pw": pw, "tw": tw, "lab_pt": lab_pt, "tags": tags, "head": head, "pt": pt,
                    "hs": hs, "hl": hl, "hr": hr, "spare": room - sum(hs)}
    return None


@form("comparison", "versus", fits=lambda s: _versus_plan(s) is not None)
def comparison_versus(spec: dict, ctx: Ctx):
    """Two cards face each other across the Cato Ring: the left side set back and dimmed, its points ranged right;
    the right side the lit card, a little larger. Points sit on shared rows, so each faces its answer where the
    counts match (they need not). The left arrives first; the right lands on its own step."""
    plan = _versus_plan(spec)
    if plan is None:
        return hand_back("comparison", spec, ctx, "comparison 'versus' holds one to five points a side, each up to three "
                                                  "lines, under one-line labels; drawn as the panel")
    from .signature import feature_panel
    rec = ctx.deck.add("comparison", "Title Only")
    rec.meta["variant"] = "versus"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    mid, pad, pw, tw, lab_pt, tags, pt = (plan[x] for x in ("mid", "pad", "pw", "tw", "lab_pt", "tags", "pt"))
    rows = len(plan["hs"])
    add = min(0.36, plan["spare"] / rows)             # air between the rows before the cards grow past their words
    hs = [h + add for h in plan["hs"]]
    H = plan["head"] + sum(hs) + 0.3
    y0 = TOP + max(0.0, (FLOOR - TOP - H) / 2 - 0.08)
    inset = 0.14
    lit_c = _lit(c)
    lcard = c.panel(L, y0 + inset, pw, H - 2 * inset, name="Left Panel")
    rcard = feature_panel(c, R - pw, y0, pw, H, name="Right Panel")
    lx, rx = L + pad, R - pw + pad
    lab_h = 1.2 * lab_pt / 72
    ty = y0 + 0.36
    ltag = c.text(lx, ty, pw - 2 * pad, 0.24, plan["lt"], name="Left Tag", size=11, font_role="body_semibold", align="r",
                  color=_caption(c, lcard.fill), spacing=1.4, fit=False, autofit=False, container=lcard.id) if plan["lt"] else None
    rtag = c.text(rx, ty, pw - 2 * pad, 0.24, plan["rt"], name="Right Tag", size=11, font_role="body_semibold", color=WHITE,
                  spacing=1.4, fit=False, autofit=False, container=rcard.id) if plan["rt"] else None
    ly = ty + (0.3 if tags else 0.0)
    llab = c.text(lx, ly, pw - 2 * pad, lab_h + 0.04, plan["ll"], name="Left Label", size=lab_pt, min_size=lab_pt,
                  font_role="headline", color=c.s["text_secondary"], align="r", max_lines=1, line_spacing=1.0, balance=False,
                  container=lcard.id)
    rlab = c.text(rx, ly, pw - 2 * pad, lab_h + 0.04, plan["rl"], name="Right Label", size=lab_pt, min_size=lab_pt,
                  font_role="headline", color=WHITE, max_lines=1, line_spacing=1.0, balance=False,
                  accent=WHITE if not c.dark else None, container=rcard.id)
    ry = ly + lab_h + 0.17
    lrule = _rule(c, lx, ry, pw - 2 * pad, name="Left Rule", alpha=55, container=lcard.id)
    rrule = _rule(c, rx, ry, pw - 2 * pad, name="Right Rule", color=WHITE, alpha=45, container=rcard.id)
    def rows_of(own: list[float]) -> list[float]:
        """A side's row heights: the shared rows where the counts match, else its own points spread over the
        same height (a short list hung from the top of its card leaves the card half empty)."""
        if len(own) == rows:
            return hs
        air = (sum(hs) - sum(own)) / len(own)
        return [h + air for h in own]

    lrows, rrows = [], []
    y = y0 + plan["head"]
    for i, h in enumerate(rows_of(plan["hl"])):
        mk = _marker(c, L + pw - pad - 0.09, y + h / 2, 0.16, name=f"Left {i + 1} Marker", color=c.s["text_muted"],
                     container=lcard.id)
        t = c.text(lx, y + 0.05, tw, h - 0.1, plan["lp"][i], name=f"Left {i + 1}", size=pt, min_size=pt, align="r",
                   anchor="ctr", color=c.s["text_secondary"], max_lines=3, container=lcard.id)
        lrows.append((mk, t))
        y += h
    y = y0 + plan["head"]
    for i, h in enumerate(rows_of(plan["hr"])):
        mk = _marker(c, rx + 0.09, y + h / 2, 0.16, name=f"Right {i + 1} Marker", color=WHITE if not c.dark else lit_c, solid=True,
                     container=rcard.id)
        t = c.text(rx + 0.36, y + 0.05, tw, h - 0.1, plan["rp"][i], name=f"Right {i + 1}", size=pt, min_size=pt,
                   font_role="body_semibold", anchor="ctr", color=WHITE, max_lines=3, accent=WHITE if not c.dark else None,
                   container=rcard.id)
        rrows.append((mk, t))
        y += h
    # the Ring stands in the gap between the two, at their middle: what the comparison turns on
    cx, cy, d = L + pw + mid / 2, y0 + H / 2, 0.7
    ring = c.ring(cx, cy, d, name="Versus Ring")[0]
    glow = living.halo(c, None, ring, pad=0.08)
    m.add(lcard, "fade", "after", dur=450, level="subtle")
    m.stagger([ltag, llab], "fade", first="with", gap=90, dur=420, level="subtle")
    m.add(lrule, "wipe", "with", direction="right", delay=200, dur=450, level="subtle")
    for i, (mk, t) in enumerate(lrows):
        m.add(mk, "fade", "with", delay=220 + i * 110, dur=350, level="subtle")
        m.add(t, "fade", "with", delay=220 + i * 110, dur=450, level="subtle")
    m.add(ring, "zoom_fade", "after", dur=550, scale_from=0.5, level="subtle")
    living.animate_halo(m, glow, delay=300)
    from ...core import tokens
    orbit = living.circle(cx, cy, d / 2 * (1 - tokens()["ring"]["foundational"]["thickness_ratio"]))
    living.packets(c, m, orbit, name="Versus Light", color=lit_c, size=0.08, tail=2, speed=1.0, loop=True, delay=600)
    m.add(rcard, "zoom_fade", m.step, dur=650, scale_from=0.96, level="subtle")
    m.stagger([rtag, rlab], "float_up", first="with", gap=100, dur=480, level="subtle")
    m.add(rrule, "wipe", "with", direction="left", delay=220, dur=450, level="subtle")
    for i, (mk, t) in enumerate(rrows):
        m.add(mk, "zoom_fade", "with", delay=260 + i * 130, dur=380, scale_from=0.3, level="subtle")
        m.add(t, "float_up", "with", delay=260 + i * 130, dur=480, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def _ledger_plan(spec: dict):
    s = _sides(spec)
    if s is None or len(s["lp"]) != len(s["rp"]):
        return None                                   # a ledger is read pair by pair
    lx, lw = L + 0.32, 4.9                            # the left point
    px = 7.02                                         # the lit plate runs from here to just past the rows' right edge
    pw = R - px                                       # flush with the margin (it used to run 0.07in past it)
    rx, rw = px + 0.34, pw - 0.68
    lab_pt = _label_pt(s, lw, rw)
    if lab_pt is None:
        return None
    rows = len(s["lp"])
    lab_pt = min(lab_pt, {4: 22, 5: 20}.get(rows, 24))            # five pairs leave the header less room
    tags = bool(s["lt"] or s["rt"])
    head = (0.28 if tags else 0.0) + 1.2 * lab_pt / 72 + 0.2
    gap = 0.1 if rows < 5 else 0.08
    room = FLOOR - TOP - 0.34 - head - gap * (rows - 1)          # the plate stands 0.17 above the header and below the rows
    for pt in (18, 17, 16, 15, 14, 13, 12):
        hl = [_fit(p, "body", pt, lw, 3) for p in s["lp"]]
        hr = [_fit(p, "body_semibold", pt, rw, 3) for p in s["rp"]]
        if None in hl or None in hr:
            continue
        hs = [max(0.48, max(a, b) + 0.22) for a, b in zip(hl, hr)]
        if sum(hs) <= room:
            return {**s, "lx": lx, "lw": lw, "px": px, "pw": pw, "rx": rx, "rw": rw, "lab_pt": lab_pt, "tags": tags,
                    "head": head, "gap": gap, "pt": pt, "hs": hs, "spare": room - sum(hs)}
    return None


@form("comparison", "ledger", fits=lambda s: _ledger_plan(s) is not None)
def comparison_ledger(spec: dict, ctx: Ctx):
    """Read pair by pair: each row a slim card in the look's material holding one point from the left, a small Ring,
    and its answer on the right. The answers stand on one lit plate that runs down every row, so the right column
    reads as a single thing. Needs the same number of points on both sides; rows build one at a time."""
    plan = _ledger_plan(spec)
    if plan is None:
        return hand_back("comparison", spec, ctx, "comparison 'ledger' needs the same number of points on both sides (one "
                                                  "to five, up to three lines each); drawn as the panel")
    from .signature import feature_panel
    rec = ctx.deck.add("comparison", "Title Only")
    rec.meta["variant"] = "ledger"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lx, lw, px, pw, rx, rw, lab_pt, tags, gap, pt = (plan[x] for x in ("lx", "lw", "px", "pw", "rx", "rw", "lab_pt", "tags",
                                                                        "gap", "pt"))
    rows = len(plan["hs"])
    add = min(0.46 if rows <= 3 else 0.36, plan["spare"] / rows)
    hs = [h + add for h in plan["hs"]]
    total = plan["head"] + sum(hs) + gap * (rows - 1)
    y0 = TOP + 0.17 + max(0.0, (FLOOR - TOP - 0.34 - total) / 2 - 0.06)
    lit_c = _lit(c)
    lab_h = 1.2 * lab_pt / 72
    ly = y0 + (0.28 if tags else 0.0)
    ltag = c.text(lx, y0, lw, 0.24, plan["lt"], name="Left Tag", size=11, font_role="body_semibold", color=_caption(c),
                  spacing=1.4, fit=False, autofit=False) if plan["lt"] else None
    llab = c.text(lx, ly, lw, lab_h + 0.04, plan["ll"], name="Left Label", size=lab_pt, min_size=lab_pt, font_role="headline",
                  color=c.s["text_secondary"], max_lines=1, line_spacing=1.0, balance=False)
    ring_x = lx + lw + 0.34
    made = []
    y = y0 + plan["head"]
    for i, h in enumerate(hs):
        # the rows are a layer the lit plate crosses on purpose
        card = c.panel(L, y, CW, h, name=f"Row {i + 1}", overlap_ok=True)
        lt = c.text(lx, y + 0.06, lw, h - 0.12, plan["lp"][i], name=f"Left {i + 1}", size=pt, min_size=pt, anchor="ctr",
                    color=c.s["text_secondary"], max_lines=3, container=card.id)
        ring = _marker(c, ring_x, y + h / 2, 0.2, name=f"Row {i + 1} Ring", color=lit_c, container=card.id)
        arrow = living.link(c, living.Path.line((ring_x + 0.2, y + h / 2), (px - 0.14, y + h / 2)), name=f"Row {i + 1} Arrow",
                            color=lit_c, width=1.25, tail="triangle")
        made.append([card, lt, ring, arrow, None])
        y += h + gap
    plate = feature_panel(c, px, y0 - 0.17, pw, total + 0.34, name="Right Plate", overlap_ok=True)
    rtag = c.text(rx, y0, rw, 0.24, plan["rt"], name="Right Tag", size=11, font_role="body_semibold", color=WHITE, spacing=1.4,
                  fit=False, autofit=False, container=plate.id) if plan["rt"] else None
    rlab = c.text(rx, ly, rw, lab_h + 0.04, plan["rl"], name="Right Label", size=lab_pt, min_size=lab_pt, font_role="headline",
                  color=WHITE, max_lines=1, line_spacing=1.0, balance=False, accent=WHITE if not c.dark else None,
                  container=plate.id)
    y = y0 + plan["head"]
    for i, h in enumerate(hs):
        made[i][4] = c.text(rx, y + 0.06, rw, h - 0.12, plan["rp"][i], name=f"Right {i + 1}", size=pt, min_size=pt,
                            font_role="body_semibold", anchor="ctr", color=WHITE, max_lines=3,
                            accent=WHITE if not c.dark else None, container=plate.id)
        y += h + gap
    m.stagger([ltag, llab], "fade", first="after", gap=90, dur=420, level="subtle")
    m.add(plate, "wipe", "with", direction="top", delay=150, dur=650, level="subtle")
    m.stagger([rtag, rlab], "fade", first="with", gap=90, dur=420, level="subtle")
    for i, (card, lt, ring, arrow, rt) in enumerate(made):
        trig = m.step if (ctx.trigger == "click" and i) else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 170
        m.add(card, "float_up", trig, delay=dl, dur=500, offset=0.02, level="subtle")
        m.add(lt, "fade", "with", delay=dl + 140, dur=400, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl + 240, dur=360, scale_from=0.3, level="subtle")
        m.add(arrow, "wipe", "with", direction="left", delay=dl + 340, dur=320, level="subtle")
        m.add(rt, "float_up", "with", delay=dl + 460, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== capability_grid: rail and ribbon
def _caps(spec: dict):
    raw = spec.get("items")
    if not isinstance(raw, list) or not 3 <= len(raw) <= 8 or any(not isinstance(it, dict) or not it.get("title") for it in raw):
        return None
    return raw


def _icon_queries(c, items: list[dict]) -> list[str | None]:
    """What each capability's mark is looked up by. The grid finds an icon for a capability from its `icon` or,
    failing that, its title; a form whose marks must match does that only when every one of them resolves -
    otherwise the icons the spec names are drawn and the rest keep the form's own mark."""
    from ..icons import find
    every = [it.get("icon") or it["title"] for it in items]
    if all(find(str(q), c.surface_name) for q in every):
        return every
    return [it.get("icon") for it in items]


def _rail_plan(spec: dict):
    items = _caps(spec)
    if items is None:
        return None
    n = len(items)
    d = 0.62 if n <= 5 else 0.54                      # the node Rings
    lead = d / 2 + 0.16                               # a block starts beside its flag pole, right of the node's centre
    # clear of the next block on its side of the rail (0.3 left a line of eight ending a hair short of the next pole)
    bw = min(3.2, (2 * (CW - lead) - 0.44 * (n - 1)) / (n + 1))
    pitch = (CW - lead - bw) / (n - 1)
    ry = 4.32
    avail = min(ry - d / 2 - 0.28 - (TOP + 0.05), FLOOR - (ry + d / 2 + 0.28))
    for t_pt, d_pt in ((22, 16), (20, 15), (19, 15), (18, 14), (17, 14), (16, 13), (15, 13), (15, 12), (14, 12)):
        ths = [_fit(it["title"], "headline", t_pt, bw, 2, 1.0) for it in items]
        dhs = [_fit(it["text"], "body", d_pt, bw, 6, 1.2) if it.get("text") else 0.0 for it in items]
        if None in ths or None in dhs:
            continue
        if max(a + (0.07 + b if b else 0.0) for a, b in zip(ths, dhs)) <= avail:
            return {"items": items, "d": d, "lead": lead, "bw": bw, "pitch": pitch, "ry": ry, "t_pt": t_pt, "d_pt": d_pt,
                    "ths": ths, "dhs": dhs}
    return None


@form("capability_grid", "rail", fits=lambda s: _rail_plan(s) is not None)
def capability_rail(spec: dict, ctx: Ctx):
    """The capabilities as Rings along one lit rail, light running through every one of them: one service after
    another on the same line. Each capability's name and line fly from a slim pole, above the rail and below it in
    turn, so eight of them still have room. A highlighted capability's Ring is lit and breathes."""
    plan = _rail_plan(spec)
    if plan is None:
        return hand_back("capability_grid", spec, ctx, "capability_grid 'rail' holds 3-8 capabilities with a name of one or "
                                                       "two lines and a short line each; drawn as the grid")
    from .diagrams import _icon_or_none
    rec = ctx.deck.add("capability_grid", "Title Only")
    rec.meta["variant"] = "rail"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    items, d, lead, bw, pitch, ry, t_pt, d_pt, ths, dhs = (plan[x] for x in ("items", "d", "lead", "bw", "pitch", "ry", "t_pt",
                                                                              "d_pt", "ths", "dhs"))
    n = len(items)
    lit_c = _lit(c)
    xs = [L + d / 2 + i * pitch for i in range(n)]
    # the rail is drawn from rim to rim, so each Ring's centre stays clear for its mark; light runs the whole of it
    stops = [L] + [v for x in xs for v in (x - d / 2 - 0.03, x + d / 2 + 0.03)] + [R]
    spans = [(a, b) for a, b in zip(stops[0::2], stops[1::2]) if b - a > 0.06]
    rail_ms = 600 + 220 * n
    at = lambda x: int(rail_ms * (x - L) / CW)        # noqa: E731 - the moment the rail's front passes x
    for k_, (a, b) in enumerate(spans):
        # the rail runs on under the last name to the margin, and ends in an arrow: without it the line stopped in
        # mid-air and the row looked as if a capability were missing (1.26)
        seg = living.link(c, living.Path.line((a, ry), (b, ry)), name=f"Rail {k_ + 1}", color=c.s["brand"], width=1.5,
                          tail="triangle" if k_ == len(spans) - 1 else None)
        m.add(seg, "wipe", "after" if k_ == 0 else "with", direction="left", delay=at(a), dur=max(150, at(b) - at(a)),
              level="subtle")
    light = living.packets(c, m, living.Path.line((L + 0.05, ry), (R - 0.05, ry)), name="Rail Light", color=lit_c, size=0.12,
                           tail=2, speed=2.2, rest=900, delay=rail_ms, t0=(xs[0] + pitch / 2 - L) / CW,
                           avoid=[(x - d / 2, ry - d / 2, x + d / 2, ry + d / 2) for x in xs])
    queries = _icon_queries(c, items)
    blocks = [a + (0.07 + b if b else 0.0) for a, b in zip(ths, dhs)]
    above_top = ry - d / 2 - 0.28 - max(blocks[0::2])               # the names above the rail share one line
    for i, it in enumerate(items):
        x, hot, above = xs[i], bool(it.get("highlight")), i % 2 == 0
        node = c.ring(x, ry, d, name=f"Capability {i + 1} Node", color=lit_c if hot else c.s["brand"], thickness=0.1,
                      role="diagram", overlap_ok=False)[0]
        if i == 0:
            for p_ in light:
                c.place_before(p_, node)              # the light passes under the Rings, through their centres
        s_ = d * 0.5
        mark = _icon_or_none(c, queries[i], x - s_ / 2, ry - s_ / 2, s_, it["title"], f"Capability {i + 1} Icon",
                             container=node.id)
        if mark is None:
            mark = c.ring(x, ry, d * 0.24, name=f"Capability {i + 1} Core", kind="disc", color=lit_c if hot else c.s["brand"],
                          role="diagram")[0]
            mark.container = node.id
        glow = living.halo(c, None, node, pad=0.07) if hot else None
        th, dh = ths[i], dhs[i]
        top = above_top if above else ry + d / 2 + 0.28
        tx = x + 0.16
        p0, p1 = (top - 0.04, ry - d / 2 - 0.05) if above else (ry + d / 2 + 0.05, top + blocks[i] + 0.04)
        pole = _rule(c, x, p0, p1 - p0, name=f"Capability {i + 1} Pole", vertical=True, color=lit_c if hot else None, alpha=80)
        title = c.text(tx, top, bw, th + 0.04, it["title"], name=f"Capability {i + 1} Title", size=t_pt, min_size=t_pt,
                       font_role="headline", color=c.accent_text if hot else None, max_lines=2, line_spacing=1.0, balance=False)
        text = c.text(tx, top + th + 0.07, bw, dh + 0.04, it["text"], name=f"Capability {i + 1} Text", size=d_pt, min_size=d_pt,
                      color=c.s["text_secondary"], line_spacing=1.2, balance=False) if dh else None
        t = max(0, at(x) - 60)
        m.add(node, "zoom_fade", "with", delay=t, dur=380, scale_from=0.3, level="subtle")
        m.add(mark, "fade", "with", delay=t + 160, dur=320, level="subtle")
        living.animate_halo(m, glow, delay=t + 260, period=2800)
        m.add(pole, "wipe", "with", direction="bottom" if above else "top", delay=t + 120, dur=320)
        m.add(title, "float_up", "with", delay=t + 200, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=t + 300, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def _ribbon_plan(spec: dict):
    items = _caps(spec)
    if items is None:
        return None
    n = len(items)
    pad = 0.3
    layouts = ([(n,)] if n <= 5 else []) + ([(math.ceil(n / 2), n // 2)] if n >= 5 else [])
    for rows in layouts:
        two = len(rows) == 2
        md = 0.3 if two else 0.36                     # the Ring index (or the capability's icon)
        widths = [CW / k for k in rows for _ in range(k)]
        limit = (FLOOR - TOP - 0.1) / 2 if two else 3.4
        for t_pt, d_pt in ((24, 16), (22, 16), (22, 15), (20, 15), (20, 14), (18, 14), (18, 13), (17, 13), (16, 13), (16, 12),
                           (15, 12)):
            # one row: the mark, then the name, then the line; two rows: the name beside the mark, to keep the cells low
            ths = [_fit(it["title"], "headline", t_pt, w - 2 * pad - (md + 0.14 if two else 0.0), 2, 1.0)
                   for it, w in zip(items, widths)]
            dhs = [_fit(it["text"], "body", d_pt, w - 2 * pad, 7, 1.2) if it.get("text") else 0.0 for it, w in zip(items, widths)]
            if None in ths or None in dhs:
                continue
            if two:
                need = [0.28 + max(md, a) + (0.12 + b if b else 0.0) + 0.3 for a, b in zip(ths, dhs)]
            else:
                need = [0.34 + md + 0.2 + a + (0.12 + b if b else 0.0) + 0.38 for a, b in zip(ths, dhs)]
            if max(need) <= limit:
                return {"items": items, "rows": rows, "two": two, "md": md, "pad": pad, "t_pt": t_pt, "d_pt": d_pt, "ths": ths,
                        "dhs": dhs, "rh": max(need), "limit": limit}
    return None


@form("capability_grid", "ribbon", fits=lambda s: _ribbon_plan(s) is not None)
def capability_ribbon(spec: dict, ctx: Ctx):
    """One wide plate in the look's material, parted by hairlines of light into a cell per capability: a family read
    as one thing. Three to five sit in one row, six to eight in two. Each cell carries a small Ring (or the
    capability's icon), its name and its line; a highlighted cell is washed with light. Light runs the plate's rim."""
    plan = _ribbon_plan(spec)
    if plan is None:
        return hand_back("capability_grid", spec, ctx, "capability_grid 'ribbon' holds 3-8 capabilities whose names and lines "
                                                       "fit a cell of one plate; drawn as the grid")
    from .diagrams import _icon_or_none
    rec = ctx.deck.add("capability_grid", "Title Only")
    rec.meta["variant"] = "ribbon"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    items, rows, two, md, pad, t_pt, d_pt, ths, dhs = (plan[x] for x in ("items", "rows", "two", "md", "pad", "t_pt", "d_pt",
                                                                          "ths", "dhs"))
    rh = min(plan["limit"], plan["rh"] + 0.2)
    drop = (rh - plan["rh"]) / 2                      # the air a cell gains is shared above and below its words
    ph = rh * len(rows)
    top = TOP + 0.05 + max(0.0, (FLOOR - TOP - 0.05 - ph) / 2 - 0.12)
    lit_c = _lit(c)
    plate = c.panel(L, top, CW, ph, name="Capability Ribbon")
    on = {"container": plate.id}
    rim_path = living.Path.line((L + 0.3, top), (R - 0.3, top))
    rim = living.link(c, rim_path, name="Ribbon Rim", color=lit_c, width=1.25)
    queries = _icon_queries(c, items)
    parts, cells = [], []
    if two:
        parts.append(_rule(c, L + 0.3, top + rh, CW - 0.6, name="Ribbon Row Rule", color=lit_c, alpha=70, container=plate.id))
    i = 0
    for r_, k in enumerate(rows):
        w, y = CW / k, top + r_ * rh
        for j in range(k):
            it, x = items[i], L + j * w
            hot = bool(it.get("highlight"))
            if j:
                parts.append(_rule(c, x, y + 0.26, rh - 0.52, name=f"Capability {i + 1} Divider", vertical=True, color=lit_c,
                                   alpha=70, container=plate.id))
            wash = None
            if hot:
                ww, wh = w - 0.2, rh - 0.2
                wash = c.shape("roundRect", x + 0.1, y + 0.1, ww, wh, name=f"Capability {i + 1} Light", role="decor",
                               overlap_ok=True, adj={"adj": int(min(50000, c.radius() / min(ww, wh) * 100000))},
                               fill_raw=fx.linear([(c.s["brand"], 0, 46 if c.dark else 20), (c.s["brand"], 100, 16 if c.dark else 8)], 90),
                               line_raw=f'<a:ln w="9525"><a:solidFill>{fx.tint(lit_c, alpha=45)}</a:solidFill></a:ln>',
                               container=plate.id)
            ix, iy = x + pad, y + (0.28 if two else 0.34) + drop
            my = iy + max(0.0, _mid(t_pt, 1.0) - md / 2) if two else iy
            mark = _icon_or_none(c, queries[i], ix, my, md, it["title"], f"Capability {i + 1} Icon", container=plate.id)
            index = None
            if mark is None:
                mark = c.ring(ix + md / 2, my + md / 2, md, name=f"Capability {i + 1} Ring", color=lit_c, thickness=0.16,
                              role="diagram", effects_raw=fx.effects(fx.glow(lit_c, 5, 38)) if (hot and c.dark) else None)[0]
                mark.container = plate.id
                if not two:
                    index = c.text(ix + md + 0.12, iy, 0.6, md, f"{i + 1:02d}", name=f"Capability {i + 1} Index", size=10.5,
                                   font_role="body_semibold", color=_caption(c, plate.fill), spacing=1.6, anchor="ctr",
                                   fit=False, autofit=False, **on)
            tone = c.accent_text if hot else None
            if two:
                hh = max(md, ths[i])
                title = c.text(ix + md + 0.14, iy + max(0.0, md / 2 - _mid(t_pt, 1.0)), w - 2 * pad - md - 0.14, ths[i] + 0.04,
                               it["title"], name=f"Capability {i + 1} Title", size=t_pt, min_size=t_pt, font_role="headline",
                               color=tone, max_lines=2, line_spacing=1.0, balance=False, **on)
                dy = iy + hh + 0.12
            else:
                title = c.text(ix, iy + md + 0.2, w - 2 * pad, ths[i] + 0.04, it["title"], name=f"Capability {i + 1} Title",
                               size=t_pt, min_size=t_pt, font_role="headline", color=tone, max_lines=2, line_spacing=1.0,
                               balance=False, **on)
                dy = iy + md + 0.2 + ths[i] + 0.12
            text = c.text(ix, dy, w - 2 * pad, dhs[i] + 0.04, it["text"], name=f"Capability {i + 1} Text", size=d_pt,
                          min_size=d_pt, color=c.s["text_secondary"], line_spacing=1.2, balance=False, **on) if dhs[i] else None
            cells.append((wash, mark, index, title, text))
            i += 1
    m.add(plate, "float_up", "after", dur=600, offset=0.02, level="subtle")
    m.add(rim, "wipe", "with", direction="left", delay=250, dur=900, level="subtle")
    for j, e in enumerate(parts):
        m.add(e, "wipe", "with", direction="left" if (two and j == 0) else "top", delay=200 + j * 70, dur=480, level="subtle")
    for i, (wash, mark, index, title, text) in enumerate(cells):
        dl = 260 + i * 110
        m.add(wash, "fade", "with", delay=dl, dur=500, level="subtle")
        m.add(mark, "zoom_fade", "with", delay=dl + 60, dur=380, scale_from=0.5, level="subtle")
        m.add(index, "fade", "with", delay=dl + 140, dur=320, level="subtle")
        m.add(title, "float_up", "with", delay=dl + 140, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=dl + 240, dur=420, level="subtle")
    living.packets(c, m, rim_path, name="Ribbon Light", color=lit_c, size=0.09, tail=2, speed=2.4, rest=1700, delay=1200)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SRC = "Sample content for the form check"
_PATHS = {"headline": "Sharing the work gets every site live *this quarter*", "kicker": "Deployment paths",
          "options": [{"name": "Self-managed", "tagline": "Your team runs it", "value": "12 weeks",
                       "points": ["You own every change", "Staff the night shift"]},
                      {"name": "Co-managed", "tagline": "We share the work", "value": "8 weeks", "recommended": True,
                       "points": ["Cato runs the backbone", "You keep the policy"]},
                      {"name": "Fully managed", "tagline": "A partner runs it", "value": "6 weeks",
                       "points": ["One contract", "Changes by ticket"]}],
          "source": _SRC}
_RENEW = {"headline": "Renew the firewalls or *retire them* for good", "kicker": "The decision",
          "options": [{"name": "Refresh the hardware", "tagline": "Same design, new boxes", "value": "$2.1M",
                       "points": ["Capital spend in year one", "Another five-year cycle", "Each site still patched by hand"]},
                      {"name": "Move to Cato", "tagline": "Security from the cloud", "value": "$1.4M", "recommended": True,
                       "badge": "Recommended by IT",
                       "points": ["A subscription, with no hardware to refresh", "New sites live in days",
                                  "Patching is done for you"]}],
          "source": "Three-year cost model, sample figures"}
_PLANTS = {"headline": "Two ways to cover the *new plants* before spring",
           "options": [{"name": "Extend the old network", "tagline": "More of what we have", "value": "9 months",
                        "points": ["New MPLS circuits", "A firewall pair per plant", "VPN for contractors",
                                   "Separate monitoring", "Two more engineers"]},
                       {"name": "Put them on Cato", "tagline": "Same service as head office", "value": "6 weeks",
                        "recommended": True,
                        "points": ["Internet circuits", "One Socket per plant", "Cato Client for contractors",
                                   "The console we already use", "No new hires"]}]}
_TIERS = {"headline": "The *third* tier covers users as well as sites",
          "options": [{"name": "Connect", "tagline": "Sites on the backbone", "value": "$9",
                       "points": ["A Socket at each site", "Global private backbone", "Traffic steering"]},
                      {"name": "Protect", "tagline": "Adds threat prevention", "value": "$14",
                       "points": ["Firewall and web gateway", "Intrusion prevention", "Anti-malware"]},
                      {"name": "Complete", "tagline": "Adds access and data", "value": "$19", "recommended": True,
                       "badge": "Our pick",
                       "points": ["Cato Client for every user", "CASB and DLP inline", "One policy for all of it"]},
                      {"name": "Complete with XDR", "tagline": "Adds detection", "value": "$24",
                       "points": ["Stories from every sensor", "Guided investigation"]}]}
_PLAIN = {"headline": "Both pilots worked, and we can only *fund one*",
          "options": [{"name": "Branch pilot", "points": ["Six sites in two regions", "Circuit costs down", "Users noticed nothing"]},
                      {"name": "Remote access pilot", "points": ["Four hundred users", "The VPN is switched off", "Fewer help desk calls"]}]}
_SEE = [{"title": "See", "text": "Every user, device and app shows up in one place."},
        {"title": "Decide", "text": "One policy says who can reach what, and from where."},
        {"title": "Enforce", "text": "The same rule applies at every PoP, in real time."}]
_TRIO = {"headline": "Security that *follows the user* wherever work happens", "kicker": "How we think about it", "pillars": _SEE}
_ROLLOUT = {"headline": "Every rollout rests on the same *four commitments*",
            "pillars": [{"title": "A named team", "icon": "users",
                         "text": "The same engineers stay with you from design to cutover."},
                        {"title": "A dated plan", "icon": "unified-management",
                         "text": "Each site has a week, an owner and a way back."},
                        {"title": "Tested first", "icon": "sandbox-security-research",
                         "text": "We prove the design at two pilot sites before the rest."},
                        {"title": "Measured after", "icon": "insights",
                         "text": "Thirty days of reports show what changed for users."}],
            "source": _SRC}
_PAIR = {"headline": "Network and security teams now *share* one view",
         "pillars": [{"title": "Network operations", "text": "Link health, routing and site status, live."},
                     {"title": "Security operations", "text": "Threats, policy hits and user risk on the same screen."}]}
_STAGES = {"headline": "Each stage *builds on* the one before it", "kicker": "The order of work",
           "pillars": [{"title": "Connect", "text": "Sites and users join one private backbone."},
                       {"title": "Protect", "text": "Threat prevention inspects every flow in a single pass."},
                       {"title": "Detect", "text": "Weak signals are joined into one story an analyst can act on."}],
           "source": _SRC}
_STACK = {"headline": "One platform replaces the *stack of boxes*", "kicker": "Before and after",
          "left": {"label": "Point products",
                   "points": ["A firewall to patch at every site", "VPN concentrators that fill up",
                              "Four consoles and four sets of logs", "Weeks to open a new office"]},
          "right": {"label": "Cato SASE Platform",
                    "points": ["Security runs in the cloud and stays current", "Users connect to the nearest PoP",
                               "One console and one data lake", "A new site is live in a day"]},
          "source": _SRC}
_MPLS = {"headline": "Keeping the MPLS contract costs more than *leaving it*",
         "left": {"label": "Renew MPLS", "tag": "Option A",
                  "points": ["Three more years at the current rate", "Sixty days to add a circuit", "Security stays as it is"]},
         "right": {"label": "Move to the backbone", "tag": "Option B",
                   "points": ["Internet circuits at each site", "A circuit is ordered and live in a week",
                              "Threat prevention is included", "An exit clause after the first year"]}}
_VPN = {"headline": "Remote access *without* the VPN",
        "left": {"label": "VPN", "points": ["Everyone lands on the whole network", "One gateway serves each region"]},
        "right": {"label": "Cato Client", "points": ["Each user reaches only their apps", "The nearest PoP, wherever they are"]}}
_OPS = {"headline": "What changes for the *operations team* on day one", "kicker": "Run and support",
        "left": {"label": "Five vendors",
                 "points": ["Five renewal dates to track", "Five support lines", "Policy copied by hand",
                            "Logs in five formats", "Upgrades booked for a Sunday night"]},
        "right": {"label": "Cato",
                  "points": ["One subscription", "One number to call", "A single rule base",
                             "Every event in one data lake", "Upgrades happen in the cloud"]},
        "source": _SRC}
_ENGINES = {"headline": "A single pass checks the traffic with *every engine*", "kicker": "Threat prevention",
            "items": [{"title": "Firewall", "text": "Rules by app and user for every site.", "icon": "firewall"},
                      {"title": "Secure web gateway", "text": "Risky sites are blocked before the page loads."},
                      {"title": "Intrusion prevention", "text": "Signatures tuned by Cato and updated daily.",
                       "highlight": True},
                      {"title": "Anti-malware", "text": "Files are scanned in flight."}],
            "source": _SRC}
_JOBS = {"headline": "The platform does *three jobs* the old stack kept apart",
         "items": [{"title": "Connect", "text": "A private backbone links every site, cloud and remote user over the best path."},
                   {"title": "Protect", "text": "Each flow is decrypted once and checked by every engine on the way."},
                   {"title": "Run", "text": "One console shows the network and its security, with a year of history."}]}
_SUITE = {"headline": "Eight services share *one policy* and one console",
          "items": [{"title": "SD-WAN", "text": "The best path for every app"}, {"title": "Firewall", "text": "Rules by app and user"},
                    {"title": "Web gateway", "text": "Safe browsing everywhere"}, {"title": "IPS", "text": "Tuned and updated for you"},
                    {"title": "CASB", "text": "Control over SaaS use"}, {"title": "DLP", "text": "Sensitive data stays put"},
                    {"title": "ZTNA", "text": "Access to named apps only", "highlight": True},
                    {"title": "XDR", "text": "Signals joined into stories"}]}
_EDGES = {"headline": "The same policy reaches *every edge* of the business",
          "items": [{"title": "Head office", "text": "Sockets in pairs, two circuits."}, {"title": "Branches", "text": "One Socket, live in a day."},
                    {"title": "Remote users", "text": "Cato Client on every laptop."}, {"title": "Cloud", "text": "A virtual Socket per region."},
                    {"title": "Partners", "text": "Browser access to named apps."}, {"title": "Factories", "text": "Machines kept apart from IT."}]}
SAMPLES = {
    ("options", "rows"): [_PATHS, _PLANTS, _TIERS, _PLAIN],
    ("options", "podium"): [_PATHS, _RENEW, {**_TIERS, "options": [{**o, "points": o["points"][:2]} for o in _TIERS["options"]]}],
    ("pillars", "portico"): [{**_TRIO, "lead": "The same protection at home, in the office and on the road"},
                             {**_TRIO, "headline": "Three pillars hold up *one promise*",
                              "lead": "Work from anywhere, on a network you can trust"},
                             {**_ROLLOUT, "lead": "Every site goes live on the date we gave you"},
                             {**_PAIR, "lead": "One screen for both teams"}],
    ("pillars", "steps"): [_STAGES, _ROLLOUT, _PAIR],
    ("comparison", "versus"): [_STACK, _MPLS, _VPN],
    ("comparison", "ledger"): [_STACK, _OPS, _VPN],
    ("capability_grid", "rail"): [_ENGINES, _JOBS, _SUITE],
    ("capability_grid", "ribbon"): [_ENGINES, _JOBS, _SUITE, _EDGES],
}
