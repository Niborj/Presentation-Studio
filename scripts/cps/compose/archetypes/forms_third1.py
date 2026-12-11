"""Plug-in layouts for the proposal and review kinds (2.0, third group): one more way to draw each of eight kinds.

criteria   bar     the tally as the hero ("8 of 10"), one long bar cut into a segment per criterion with its state
                   mark under it, and only what is not met written out beneath, each on its own card (with a
                   `total`, the met ones not listed lead the bar as one lit run as wide as their share)
scope      cut     one list of everything on one sheet, a dashed cut line across it: in scope above the line and lit,
                   out of scope below it and quiet, the assumptions in a narrow column at the right margin
risks      cards   a card per risk carrying two three-step meters (likelihood, impact), the mitigation in its body and
                   the owner on its foot
raci       roles   a column per role under a Ring monogram: the tasks it does or answers for as lettered chips, and
                   under a rule, quieter, the tasks it is consulted or informed on
faq        cards   question cards in a grid, a large Q in each card's corner, the answer under the question
kpi        strip   every measure on one wide band parted by hairlines: the value very large, its label, a trend chevron
                   and word under it, the target in small type; no cards
retro      arrow   one long arrow across the slide: what went well behind it, what to improve at the present (lit), what
                   comes next at the arrowhead, each stretch's notes hanging under it
waterfall  sum     the bridge as arithmetic: the start, each change and the end as numerals in a row with plus, minus
                   and equals signs set between them, a thin proportional bar under each, the end on a lit plate

Every layout plans before it draws: one function measures the content and returns the geometry, `fits` asks whether a
plan exists, and the layout draws the plan. What a layout cannot hold it hands back to the kind's own layout.

List lines, notes and figures are marked tabular, as the cells of a table drawn in shapes are (`forms_data._cell`).
"""
from __future__ import annotations

import re

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"
TOP = 2.2                            # content starts here, under a headline of up to two lines
CAP = 10.5                           # small tracked capitals: state words, column labels


# ================================================================== shared pieces
def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _w1(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _nl(text: str, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text)), role, pt, max(0.2, w) * 72))


def _broken(text: str, role: str, pt: float, w: float) -> bool:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72).broken_word


def _lh(n: int, role: str, pt: float, ls: float = 1.15) -> float:
    return textfit.text_height_pt(n, role, pt, ls) / 72


def _fit_one(text: str, role: str, w: float, max_pt: float, min_pt: float) -> float:
    """The largest size at which `text` sets on one line `w` inches wide; `min_pt` when nothing larger does."""
    pt = max_pt
    while pt > min_pt and _w1(text, role, pt) > w:
        pt -= 1
    return max(pt, min_pt)


def _floor(spec: dict) -> float:
    """Where cards end: their shadows stay clear of the source line."""
    return 6.3 if spec.get("source") else 6.36


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 5.2 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60,
              container: int | None = None, color: str | None = None):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True, container=container,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True, container=container,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _lead_rule(c, x: float, y: float, w: float, *, name: str, color: str, container: int | None = None, alpha: int = 85):
    """A short rule that leads in from the left at full strength and fades to nothing."""
    return c.shape("rect", x, y - 0.011, w, 0.022, name=name, role="decor", overlap_ok=True, container=container,
                   line_raw=NOLINE, fill_raw=fx.linear([(color, 0, alpha), (color, 100, 0)], 0))


def _t(c, x, y, w, h, text, *, name: str, pt: float, role: str = "body", color: str | None = None, ls: float = 1.15,
       container: int | None = None, tabular: bool = True, balance: bool = False, **kw):
    """Text set at the size its plan measured (it never steps down on its own: the plan already chose)."""
    el = c.text(x, y, w, h, text, name=name, size=pt, min_size=pt, font_role=role, color=color, line_spacing=ls,
                container=container, balance=balance, **kw)
    if tabular:
        el.meta["tabular"] = True
    return el


def _caps(c, x, y, w, text, *, name: str, color: str, pt: float = CAP, align: str = "l", spacing: float = 1.2,
          container: int | None = None):
    """A small tracked capital label on one line."""
    return c.text(x, y, w, 0.24, plain(str(text)).upper(), name=name, size=pt, min_size=pt, font_role="body_semibold",
                  color=color, spacing=spacing, max_lines=1, autofit=False, balance=False, align=align,
                  container=container)


def _open(name: str, spec: dict, ctx: Ctx, variant: str):
    rec = ctx.deck.add(name, "Title Only")
    rec.meta["variant"] = variant
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    return rec, c, m


def _glow(c, col: str, r: float = 5, a: float = 38):
    return fx.effects(fx.glow(col, r, a)) if c.dark else None


def _round(w: float, h: float, r: float = 0.05) -> dict:
    return {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))}


def _edge(color: str, alpha: int = 55, width_pt: float = 0.75, dash: str | None = None) -> str:
    """A hairline outline in a shape's own colour, so a faint fill still has an edge."""
    d = f'<a:prstDash val="{dash}"/>' if dash else ""
    return (f'<a:ln w="{int(width_pt * 12700)}" cap="rnd"><a:solidFill><a:srgbClr val="{color}"><a:alpha val="{alpha * 1000}"/>'
            f'</a:srgbClr></a:solidFill>{d}<a:round/></a:ln>')


def _half(c, x: float, y: float, d: float, col: str, *, name: str, container: int | None = None) -> list:
    """A Ring half filled: the outline and its left half."""
    ring = c.shape("donut", x, y, d, d, name=name, fill=col, adj={"adj": 12000}, role="diagram", overlap_ok=True,
                   container=container)
    ins = d * 0.13
    half = c.shape("pie", x + ins, y + ins, d - 2 * ins, d - 2 * ins, name=f"{name} Half", fill=col, role="diagram",
                   overlap_ok=True, adj={"adj1": 5400000, "adj2": 16200000}, container=ring.id)
    return [ring, half]


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").replace("−", "-").strip())
    except ValueError:
        return None


DESC = 0.24                          # where a line's baseline sits above the foot of its box, in ems


# ================================================================== criteria: bar
STATES = ("met", "partial", "open", "na")
WORDS = {"met": "Met", "partial": "Partly", "open": "Open", "na": "N/A"}
_STATE = {"met": "met", "yes": "met", "done": "met", "pass": "met", "passed": "met", "compliant": "met", "complete": "met",
          "full": "met", "true": "met",
          "partial": "partial", "partly": "partial", "part": "partial", "in progress": "partial", "some": "partial",
          "partially met": "partial", "limited": "partial",
          "open": "open", "no": "open", "not met": "open", "gap": "open", "missing": "open", "false": "open", "fail": "open",
          "failed": "open", "todo": "open", "to do": "open", "planned": "open", "roadmap": "open",
          "na": "na", "n/a": "na", "n.a.": "na", "not applicable": "na", "none": "na", "-": "na"}


def _state(v) -> str | None:
    t = re.sub(r"[_\s]+", " ", plain(str(v if v is not None else "")).strip().lower())
    return _STATE.get(t) or _STATE.get(t.replace("-", " "))


def _labels(spec: dict) -> dict:
    """The state words, and the line for what a `total` counts but the slide does not list: the kind's own reading
    (kinds_proposal), so every criteria layout says the same."""
    from . import kinds_proposal
    return kinds_proposal._labels(spec)


def _criteria(spec: dict) -> list[dict]:
    out = []
    for it in spec.get("criteria") or []:
        if isinstance(it, str):
            it = {"text": it}
        if not isinstance(it, dict) or not str(it.get("text", "")).strip():
            continue
        out.append({"text": str(it["text"]).strip(), "state": _state(it.get("state")) or "open",
                    "raw": it.get("state"), "note": str(it.get("note") or "").strip()})
    return out


def _mark(c, state: str, cx: float, cy: float, d: float, *, name: str, container: int | None = None) -> list:
    """A state as a shape: a filled Ring (met), a half-filled Ring (partly), an open Ring (open), a dash (n/a)."""
    lit = _lit(c)
    kw = {"role": "diagram", "overlap_ok": True, "container": container}
    x, y = cx - d / 2, cy - d / 2
    if state == "met":
        return [c.shape("ellipse", x, y, d, d, name=name, fill=lit, effects_raw=_glow(c, lit), **kw)]
    if state == "partial":
        return _half(c, x, y, d, lit, name=name, container=container)
    if state == "open":
        return [c.shape("donut", x, y, d, d, name=name, fill=c.s["text_secondary"], adj={"adj": 12000}, **kw)]
    w, h = d * 0.66, max(0.045, d * 0.15)
    return [c.shape("roundRect", cx - w / 2, cy - h / 2, w, h, name=name, fill=c.s["text_muted"], adj={"adj": 50000}, **kw)]


def _word_color(c, state: str, fill: str | None) -> str:
    return c.accent_text if state == "met" else c.s["text_secondary"] if state in ("partial", "open") else _caption(c, fill)


HERO = (132, 120, 110, 100, 92, 84, 76, 68, 62)  # the count's size, the largest that the room above the bar takes
BAR_TEXT = ((20, 16), (19, 15.5), (18, 15), (17, 14.5), (16, 14), (15, 13.5), (14, 13), (13, 12))
BAR_H, BAR_MG, BAR_D = 0.42, 0.1, 0.2            # the bar's height; the gap to the state marks; the marks
LEG_PT, LEG_ROW = 15, 0.3                        # the legend beside the count
G1, G2 = 0.24, 0.3                               # count to bar; bar to cards
CPX, CPY = 0.28, 0.22                            # a card's padding
WORD_ROW = 0.26                                  # the met word under "of N"
SEG_GAP = 0.06                                   # the cut between two segments of the bar
RUN_PT = 12                                      # the line under the run of met ones a `total` counts but does not list


def _na_note(lab: dict, n: int) -> str:
    """The legend's line for the criteria that do not apply: said once, beside the counts but not among them."""
    from . import kinds_proposal
    word = lab["na"]
    return f"{n} not applicable" if word == kinds_proposal.WORDS["na"] else f"{n} {word}"


def _hero_h(v: float) -> float:
    """The count's block: its line, or the word under "of N" where that reaches lower."""
    vh = _lh(1, "headline", v, 0.9)
    return max(vh, vh - DESC * v / 72 + 0.1 + WORD_ROW)


def _tally_plan(spec: dict):
    items = _criteria(spec)
    n = len(items)
    if not 3 <= n <= 10 or spec.get("tally", True) is False:
        return None
    if any(it["raw"] is not None and _state(it["raw"]) is None for it in items):
        return None                                               # a state nobody can read: the sheet says so
    from . import kinds_proposal
    if spec.get("total") is not None and not kinds_proposal._total(spec, n):
        return None                                               # a total nobody can count against: the sheet says so
    lab = _labels(spec)
    t = kinds_proposal._tally(spec, items)                        # against `total` when the slide gives one
    count, appl, extra = t["count"], t["of"], t["extra"]
    order = [it for s in STATES for it in items if it["state"] == s]
    rest = [it for it in order if it["state"] != "met"]
    k = len(rest)
    if not count["met"] or not 1 <= k <= 4:
        return None                                               # a tally worth leading with: some met, a few not
    # the bar tells the truth: every piece as wide as its share of the whole, the met ones a `total` counts but the
    # slide does not list as one lit run ahead of the listed ones; a whole so large that a listed criterion's segment
    # would be narrower than its mark is turned down (ticks or gates draw it). The whole is what applies: a criterion
    # that does not apply has no share of it, so it stays off the bar (2.0 review: "7 of 9" over ten segments)
    nb = n - count["na"]
    unit = (CW - SEG_GAP * (nb + (1 if extra else 0) - 1)) / (nb + extra)
    if unit < BAR_D + 0.02:
        return None
    run_txt = lab["unlisted"].replace("{n}", str(extra)) if extra else ""
    if run_txt and BAR_D + 0.12 + _w1(run_txt, "body", RUN_PT) + 0.06 > extra * unit:
        return None
    used = [s for s in STATES if count[s] and s != "na"]          # the counts add up to "of N"
    na_txt = _na_note(lab, count["na"]) if count["na"] else ""      # and the ones that do not apply are said apart
    room = _floor(spec) - TOP
    lg_word = max(_w1(lab[s], "body", LEG_PT) for s in used)
    lg_cnt = max(_w1(str(count[s]), "body_semibold", LEG_PT) for s in used) + 0.04
    lg_w = 0.34 + max(lg_word + 0.3 + lg_cnt, _w1(na_txt, "body", LEG_PT) + 0.06 if na_txt else 0.0)
    lg_h = LEG_ROW * (len(used) + (1 if na_txt else 0))
    gap = 0.26
    cw = (CW - gap * (k - 1)) / k
    iw = cw - 2 * CPX
    has_note = any(it["note"] for it in rest)
    side = k == 1 and has_note                                    # one card spans the frame: its note sits beside
    if max(_w1(lab[it["state"]].upper(), "body_semibold", CAP, 1.2) for it in rest) + 0.4 > iw:
        return None
    below = BAR_H + BAR_MG + max(BAR_D, _lh(1, "body", RUN_PT, 1.0) + 0.02 if run_txt else 0.0)

    def card(tp, np_):
        tw = iw * 0.5 if side else iw
        nw = iw - tw - 0.5 if side else iw
        tl = max(_nl(it["text"], "body_semibold", tp, tw) for it in rest)
        nl = max((_nl(it["note"], "body", np_, nw) for it in rest if it["note"]), default=0)
        if tl > 3 or nl > 2 or any(_broken(it["text"], "body_semibold", tp, tw) for it in rest):
            return None
        th = _lh(tl, "body_semibold", tp, 1.12)
        nh = _lh(nl, "body", np_) if nl else 0.0
        body = max(th, nh) if side else th + (0.06 + nh if nl else 0.0)
        return {"tp": tp, "np": np_, "tw": tw, "nw": nw, "th": th, "nh": nh, "ch": 2 * CPY + 0.24 + 0.1 + body}

    # the count leads: it keeps its size before the cards keep theirs
    for hmin, tmin in ((100, 16), (84, 15), (68, 14), (62, 13)):
        for tp, np_ in BAR_TEXT:
            if tp < tmin:
                break
            cd = card(tp, np_)
            if cd is None:
                continue
            hero_room = room - cd["ch"] - below - G1 - G2
            for v in HERO:
                if v < hmin:
                    break
                hb = _hero_h(v)
                vh = _lh(1, "headline", v, 0.9)
                op = max(24, min(40, round(v * 0.3)))
                of_w = max(_w1(f"of {appl}", "headline", op), _w1(lab["met"].upper(), "body_semibold", 13, 1.6))
                nw_ = _w1(str(count["met"]), "headline", v)
                if hb <= hero_room and lg_h <= hb and nw_ + 0.24 + of_w + 0.6 + lg_w <= CW:
                    return {"items": items, "order": order, "rest": rest, "lab": lab, "count": count, "appl": appl,
                            "used": used, "na_txt": na_txt, "room": room, "lg_w": lg_w, "lg_word": lg_word, "lg_cnt": lg_cnt, "lg_h": lg_h, "gap": gap, "cw": cw, "iw": iw,
                            "side": side, **cd, "v": v, "vh": vh, "hb": hb, "op": op, "num_w": nw_, "below": below,
                            "hero_room": hero_room, "unit": unit, "extra": extra, "run_txt": run_txt}
    return None


def _bar_refusal(spec: dict) -> str:
    """Why the bar turned a slide down, naming the field that stopped it."""
    from . import kinds_proposal
    n = len(_criteria(spec))
    if spec.get("tally", True) is False:
        return "criteria 'bar' is a tally and the slide sets `tally: false`; drawn as ticks"
    if spec.get("total") is not None and 3 <= n <= 10:
        total = kinds_proposal._total(spec, n)
        if not total:
            return (f"criteria 'bar' counts against `total`, and '{spec['total']}' is not a whole number at least as "
                    f"large as the {n} criteria listed; drawn as ticks")
        most = int((CW - SEG_GAP * n) / (BAR_D + 0.02))
        if total > most:
            return (f"criteria 'bar' gives every requirement its share of the bar, and with `total: {total}` a listed "
                    f"one's segment is narrower than its mark (the bar holds a total of up to {most} beside {n} "
                    "listed); drawn as ticks")
    return "criteria 'bar' needs 3-10 criteria with a tally, some met and one to four not; drawn as ticks"


@form("criteria", "bar", original="ticks", fits=lambda s: _tally_plan(s) is not None)
def criteria_bar(spec: dict, ctx: Ctx):
    """The tally is the hero: "8 of 10" set very large, one long bar under it cut into a segment per criterion that
    applies with each state's mark beneath, and only the criteria not yet met written out on cards with their notes.
    One that does not apply has a card but no segment, and the legend says it apart from the counts. For a
    compliance or acceptance summary that is mostly met, where the count is the message. With a `total` ("41 of
    46"), the met ones not listed lead the bar as one lit run as wide as their share."""
    p = _tally_plan(spec)
    if p is None:
        return hand_back("criteria", spec, ctx, _bar_refusal(spec))
    rec, c, m = _open("criteria", spec, ctx, "bar")
    lab, count, order, rest, v, vh = p["lab"], p["count"], p["order"], p["rest"], p["v"], p["vh"]
    lit = _lit(c)
    # room to spare goes to the air between the three parts, then the whole is centred in the content area
    slack = max(0.0, p["hero_room"] - p["hb"])
    g1, g2 = G1 + min(0.24, slack * 0.3), G2 + min(0.24, slack * 0.3)
    total = p["hb"] + g1 + p["below"] + g2 + p["ch"]
    y0 = TOP + max(0.0, (p["room"] - total) / 2 - 0.08)

    # ---- the count, "of N" and the word beside it; the legend at the right
    num = c.text(L - 0.03, y0, p["num_w"] + 0.1, vh + 0.02, str(count["met"]), name="Tally Count", size=v, min_size=v,
                 font_role="headline", number=True, line_spacing=0.9, max_lines=1, autofit=False, balance=False)
    base = y0 + vh - DESC * v / 72                                   # the count's baseline
    op = p["op"]
    oh = _lh(1, "headline", op, 1.0)
    ox = L + p["num_w"] + 0.2
    of = c.text(ox, base + DESC * op / 72 - oh, _w1(f"of {p['appl']}", "headline", op) + 0.16, oh + 0.02,
                f"of {p['appl']}",
                name="Tally Of", size=op, min_size=op, font_role="headline", color=c.s["text_secondary"], max_lines=1,
                line_spacing=1.0, autofit=False, balance=False)
    word = c.text(ox + 0.02, base + 0.1, 3.2, WORD_ROW, lab["met"].upper(), name="Tally Word", size=13, min_size=13,
                  font_role="body_semibold", color=c.accent_text, spacing=1.6, max_lines=1, autofit=False, balance=False)
    legend = []
    lx = R - p["lg_w"]
    ly = base + 0.1 + WORD_ROW - p["lg_h"]
    for j, s in enumerate(p["used"]):
        yy = ly + j * LEG_ROW
        mk = _mark(c, s, lx + 0.1, yy + LEG_ROW / 2, 0.2, name=f"Legend {WORDS[s].replace('/', '')} Mark")
        lt = _t(c, lx + 0.34, yy, p["lg_word"] + 0.06, LEG_ROW, lab[s], name=f"Legend {WORDS[s].replace('/', '')}",
                pt=LEG_PT, color=c.s["text_secondary"], max_lines=1, autofit=False, anchor="ctr", ls=1.0, tabular=False)
        ln = _t(c, R - p["lg_cnt"], yy, p["lg_cnt"], LEG_ROW, str(count[s]), name=f"Legend {WORDS[s].replace('/', '')} Count",
                pt=LEG_PT, role="body_semibold", align="r", max_lines=1, autofit=False, anchor="ctr", ls=1.0)
        legend.append((mk, lt, ln))
    if p["na_txt"]:
        yy = ly + len(p["used"]) * LEG_ROW
        mk = _mark(c, "na", lx + 0.1, yy + LEG_ROW / 2, 0.2, name="Legend NA Mark")
        lt = _t(c, lx + 0.34, yy, p["lg_w"] - 0.34, LEG_ROW, p["na_txt"], name="Legend NA", pt=LEG_PT,
                color=c.s["text_secondary"], max_lines=1, autofit=False, anchor="ctr", ls=1.0, tabular=False)
        legend.append((mk, lt, None))

    # ---- the bar: a segment per criterion, met first, each state's mark under its segment; with a `total`, the met
    # ones not listed go first as one lit run as wide as their share, its mark and line under it
    by = y0 + p["hb"] + g1
    sg, sw = SEG_GAP, p["unit"]
    muted = c.s["text_muted"]
    segs = []
    x, lit_end, run_cap = L, L, None
    my = by + BAR_H + BAR_MG + BAR_D / 2                                # the middle of the row of marks
    if p["extra"]:
        rw = p["extra"] * sw
        run = c.shape("roundRect", x, by, rw, BAR_H, name="Segment Unlisted", role="diagram", fill=lit,
                      adj=_round(rw, BAR_H, 0.06), overlap_ok=True, descr=f"{p['run_txt']}: {lab['met']}")
        mk = _mark(c, "met", x + BAR_D / 2, my, BAR_D, name="Segment Unlisted Mark")
        rh = _lh(1, "body", RUN_PT, 1.0) + 0.04
        run_cap = _t(c, x + BAR_D + 0.12, my - rh / 2, rw - BAR_D - 0.12, rh, p["run_txt"], name="Segment Unlisted Count",
                     pt=RUN_PT, color=c.s["text_secondary"], max_lines=1, autofit=False, anchor="ctr", ls=1.0)
        segs.append(([run], mk))
        x = lit_end = x + rw
        x += sg
    for j, it in enumerate(it for it in order if it["state"] != "na"):
        s = it["state"]
        alt = f"{plain(it['text'])}: {lab[s]}" + (f" ({plain(it['note'])})" if it["note"] else "")
        parts = []
        if s == "met":
            parts.append(c.shape("roundRect", x, by, sw, BAR_H, name=f"Segment {j + 1}", role="diagram", fill=lit,
                                 adj=_round(sw, BAR_H, 0.06), overlap_ok=True, descr=alt))
        else:
            a0, a1 = (24, 12) if s != "na" else (12, 6)
            parts.append(c.shape("roundRect", x, by, sw, BAR_H, name=f"Segment {j + 1}", role="diagram", overlap_ok=True,
                                 adj=_round(sw, BAR_H, 0.06), fill_raw=fx.linear([(muted, 0, a0), (muted, 100, a1)], 90),
                                 line_raw=_edge(muted, 45 if s != "na" else 35, 0.75, "dash" if s == "na" else None),
                                 effects_raw="", descr=alt))
            if s == "partial":
                parts.append(c.shape("roundRect", x, by, sw / 2, BAR_H, name=f"Segment {j + 1} Half", role="diagram",
                                     fill=lit, alpha=70, adj=_round(sw / 2, BAR_H, 0.06), overlap_ok=True))
        mk = _mark(c, s, x + sw / 2, my, BAR_D, name=f"Segment {j + 1} Mark")
        segs.append((parts, mk))
        if s == "met":
            lit_end = x + sw
        x += sw + sg

    # ---- what is not met, each on a card with its mark, state word, line and note
    cy0 = by + p["below"] + g2
    cards = []
    cw, ch = p["cw"], p["ch"]
    for i, it in enumerate(rest):
        x = L + i * (cw + p["gap"])
        card = c.panel(x, cy0, cw, ch, name=f"Open Item {i + 1} Card")
        on = card.id
        s = it["state"]
        mk = _mark(c, s, x + CPX + 0.1, cy0 + CPY + 0.12, 0.2, name=f"Open Item {i + 1} Mark", container=on)
        sw_ = _caps(c, x + CPX + 0.32, cy0 + CPY, p["iw"] - 0.32, lab[s], name=f"Open Item {i + 1} State",
                    color=_word_color(c, s, card.fill), container=on)
        ty = cy0 + CPY + 0.24 + 0.1
        txt = _t(c, x + CPX, ty, p["tw"], p["th"] + 0.05, it["text"], name=f"Open Item {i + 1}", pt=p["tp"],
                 role="body_semibold", ls=1.12, container=on)
        note = None
        if it["note"]:
            if p["side"]:
                nx = x + CPX + p["tw"] + 0.5
                note = _t(c, nx, ty, p["nw"], p["nh"] + 0.05, it["note"], name=f"Open Item {i + 1} Note", pt=p["np"],
                          color=c.s["text_secondary"], container=on)
            else:
                note = _t(c, x + CPX, ty + p["th"] + 0.06, p["iw"], p["nh"] + 0.05, it["note"],
                          name=f"Open Item {i + 1} Note", pt=p["np"], color=c.s["text_secondary"], container=on)
        cards.append((card, mk, sw_, txt, note))

    # ---- motion: the count lands, the bar fills segment by segment, then what is still open
    m.add(num, "zoom_fade", "after", dur=620, scale_from=0.8, level="subtle")
    m.add(of, "fade", "with", delay=260, dur=400, level="subtle")
    m.add(word, "fade", "with", delay=340, dur=400)
    for j, (mk, lt, ln) in enumerate(legend):
        for e in mk:
            m.add(e, "zoom_fade", "with", delay=420 + j * 80, dur=320, scale_from=0.4)
        m.add(lt, "fade", "with", delay=420 + j * 80, dur=320)
        m.add(ln, "fade", "with", delay=460 + j * 80, dur=320)
    for j, (parts, mk) in enumerate(segs):
        for q, e in enumerate(parts):
            m.add(e, "wipe", "after" if j == 0 and q == 0 else "with", direction="left", delay=j * 90 + q * 120,
                  dur=360, level="subtle")
        for e in mk:
            m.add(e, "zoom_fade", "with", delay=j * 90 + 160, dur=320, scale_from=0.4, level="subtle")
        if j == 0:
            m.add(run_cap, "fade", "with", delay=260, dur=380)
    for i, (card, mk, sw_, txt, note) in enumerate(cards):
        trig = m.step if i == 0 else "with"
        dl = 0 if i == 0 else i * 130
        m.add(card, "float_up", trig, delay=dl, dur=520, offset=0.02, level="subtle")
        for e in mk:
            m.add(e, "zoom_fade", "with", delay=dl + 160, dur=340, scale_from=0.4)
        m.add(sw_, "fade", "with", delay=dl + 180, dur=340)
        m.add(txt, "fade", "with", delay=dl + 140, dur=380, level="subtle")
        m.add(note, "fade", "with", delay=dl + 240, dur=380)
    lit_w = lit_end - L
    if lit_w >= 1.2:
        living.beam(c, m, L, by, lit_w, BAR_H, name="Tally Sweep", delay=1400)       # light reads the run that is met
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== scope: cut
def _scope_lists(spec: dict):
    def clean(v):
        return [str(x).strip() for x in v if str(x).strip()] if isinstance(v, (list, tuple)) else []
    return clean(spec.get("in_scope")), clean(spec.get("out_of_scope")), clean(spec.get("assumptions"))


CUT_LADDER = ((22, 19, 0.24), (20, 18, 0.22), (19, 17, 0.21), (18, 16, 0.2), (17, 15, 0.19), (16, 14.5, 0.18),
              (15, 14, 0.17), (14, 13, 0.16), (13.5, 12.5, 0.16), (13, 12, 0.15))
ASM_W = 2.95                          # the assumptions column
CUT_PX, CUT_PY = 0.34, 0.28           # the sheet's padding
CUT_HEAD = 0.36                       # "In scope" over the list it heads
CUT_Z = 0.7                           # the cut's band: air over the dashed line, "Out of scope" under it
CUT_UNDER = 0.44                      # the part of the band under the line


def _rows(hs: list[float], cols: int) -> list[float]:
    return [max(hs[r * cols:(r + 1) * cols]) for r in range(-(-len(hs) // cols))]


def _cut_plan(spec: dict):
    ins, outs, asm = _scope_lists(spec)
    if not (2 <= len(ins) <= 7 and 1 <= len(outs) <= 6 and len(asm) <= 4):
        return None
    room = _floor(spec) - TOP
    sw = CW - (ASM_W + 0.26 if asm else 0.0)
    cg = 0.4
    for tp, op, d in CUT_LADDER:
        # two columns while they hold; three when the list is long (both sides of the cut keep the same columns)
        for cols in (2, 3):
            if cols == 3 and len(ins) <= 4 and len(outs) <= 4:
                break
            colw = (sw - 2 * CUT_PX - cg * (cols - 1)) / cols
            od = d * 0.85
            itw, otw = colw - d - 0.16, colw - d - 0.16
            il = [_nl(t, "body_semibold", tp, itw) for t in ins]
            ol = [_nl(t, "body", op, otw) for t in outs]
            if max(il) > 2 or max(ol) > 2 or any(_broken(t, "body_semibold", tp, itw) for t in ins) or \
                    any(_broken(t, "body", op, otw) for t in outs):
                continue
            ihs = _rows([max(d, _lh(k, "body_semibold", tp, 1.12)) for k in il], cols)
            ohs = _rows([max(od, _lh(k, "body", op)) for k in ol], cols)
            in_h = sum(ihs) + 0.12 * (len(ihs) - 1)
            out_h = sum(ohs) + 0.12 * (len(ohs) - 1)
            need = 2 * CUT_PY + CUT_HEAD + in_h + CUT_Z + out_h
            asm_p = None
            if asm:
                aw = ASM_W - 2 * 0.26 - 0.2 - 0.14
                for ap in [x for x in (16, 15, 14, 13.5, 13, 12.5, 12) if x <= tp - 1.5] or [12]:
                    al = [_nl(a, "body", ap, aw) for a in asm]
                    if max(al) <= 4 and not any(_broken(a, "body", ap, aw) for a in asm):
                        hs = [_lh(k, "body", ap) for k in al]
                        asm_p = {"ap": ap, "aw": aw, "hs": hs,
                                 "need": 2 * 0.26 + 0.38 + sum(hs) + 0.16 * (len(hs) - 1)}
                        break
                if asm_p is None:
                    continue
            if need <= room and (asm_p is None or asm_p["need"] <= room):
                return {"ins": ins, "outs": outs, "asm": asm, "room": room, "sw": sw, "cg": cg, "cols": cols,
                        "colw": colw, "tp": tp, "op": op, "d": d, "od": od, "itw": itw, "otw": otw, "ihs": ihs,
                        "ohs": ohs, "in_h": in_h, "out_h": out_h, "need": need, "asm_p": asm_p}
    return None


def _assume_mark(c, cx: float, cy: float, d: float, *, name: str, container: int) -> list:
    """What is assumed: a dotted Ring, the kind's own mark for it."""
    col = c.s["text_secondary"]
    ln = (f'<a:ln w="{int(2.2 * 12700)}" cap="rnd"><a:solidFill>{fx.tint(col)}</a:solidFill>'
          f'<a:prstDash val="sysDot"/><a:round/></a:ln>')
    return [c.shape("ellipse", cx - d / 2 + 0.02, cy - d / 2 + 0.02, d - 0.04, d - 0.04, name=name, role="diagram",
                    overlap_ok=True, container=container, fill_raw="<a:noFill/>", line_raw=ln)]


@form("scope", "cut", original="fence", fits=lambda s: _cut_plan(s) is not None)
def scope_cut(spec: dict, ctx: Ctx):
    """One list of everything on one sheet with a dashed cut line across it: what is in scope above the line, lit, and
    what is out below it, quiet. What the plan assumes stands in a narrow column at the right margin. For a statement
    of work read top to bottom, where the line itself is the point."""
    p = _cut_plan(spec)
    if p is None:
        return hand_back("scope", spec, ctx, "scope 'cut' holds 2-7 in scope and 1-6 out of scope of two lines at most, "
                         "and up to 4 assumptions; drawn as the fence")
    rec, c, m = _open("scope", spec, ctx, "cut")
    lit = _lit(c)
    tp, op, d, od = p["tp"], p["op"], p["d"], p["od"]
    asm_p = p["asm_p"]
    # room to spare: the rows take air (to a cap) and the cut's band widens, then the sheet is centred
    slack = max(0.0, p["room"] - max(p["need"], asm_p["need"] if asm_p else 0.0))
    nrows = len(p["ihs"]) + len(p["ohs"]) - 2
    rg = 0.12 + (min(0.26, slack * 0.45 / nrows) if nrows else 0.0)
    cz = CUT_Z + min(0.36, slack * 0.25)
    in_h = sum(p["ihs"]) + rg * (len(p["ihs"]) - 1)
    out_h = sum(p["ohs"]) + rg * (len(p["ohs"]) - 1)
    H = max(2 * CUT_PY + CUT_HEAD + in_h + cz + out_h, asm_p["need"] if asm_p else 0.0)
    H = min(p["room"], H + max(0.0, p["room"] - H) * 0.4)
    y0 = TOP + max(0.0, (p["room"] - H) / 2 - 0.06)
    sw = p["sw"]
    sheet = c.panel(L, y0, sw, H, name="Scope Sheet")
    on = sheet.id
    hy = y0 + CUT_PY + max(0.0, (H - 2 * CUT_PY - CUT_HEAD - in_h - cz - out_h) / 2)
    iy = hy + CUT_HEAD
    cut_y = iy + in_h + cz - CUT_UNDER
    # light pools on the in-scope side of the line and fades out upwards
    pool = c.shape("rect", L + 0.06, y0 + 0.08, sw - 0.12, cut_y - y0 - 0.08, name="In Scope Light", role="decor",
                   overlap_ok=True, container=on, line_raw=NOLINE,
                   fill_raw=fx.linear([(c.s["brand"], 0, 0), (c.s["brand"], 100, 16 if c.dark else 9)], 90))
    cols = p["cols"]
    xs = [L + CUT_PX + q * (p["colw"] + p["cg"]) for q in range(cols)]
    flh = _lh(1, "body_semibold", tp, 1.12)
    made_in = []
    y = iy
    for r, rh in enumerate(p["ihs"]):
        for q in range(cols):
            i = r * cols + q
            if i >= len(p["ins"]):
                break
            mk = c.shape("ellipse", xs[q], y + (flh - d) / 2, d, d, name=f"In Scope {i + 1} Mark", fill=lit,
                         role="diagram", overlap_ok=True, container=on)
            tx = _t(c, xs[q] + d + 0.16, y, p["itw"], rh + 0.05, p["ins"][i], name=f"In Scope {i + 1}", pt=tp,
                    role="body_semibold", ls=1.12, container=on)
            made_in.append((mk, tx))
        y += rh + rg
    # the cut: a dashed line across the sheet; each side is named at the head of its list
    path = living.Path.line((L + 0.02, cut_y), (L + sw - 0.02, cut_y))
    cut = living.link(c, path, name="Cut Line", color=lit, width=1.5, dash="dash")
    cut.container = on
    up = _caps(c, L + CUT_PX, hy, 3.0, "In scope", name="In Scope Label", color=c.accent_text, pt=11,
               spacing=1.6, container=on)
    down = _caps(c, L + CUT_PX, cut_y + 0.09, 3.0, "Out of scope", name="Out Of Scope Label", color=c.s["text_secondary"],
                 pt=11, spacing=1.6, container=on)
    oy = cut_y + CUT_UNDER
    oflh = _lh(1, "body", op)
    made_out = []
    y = oy
    for r, rh in enumerate(p["ohs"]):
        for q in range(cols):
            i = r * cols + q
            if i >= len(p["outs"]):
                break
            mk = c.shape("donut", xs[q] + (d - od) / 2, y + (oflh - od) / 2, od, od, name=f"Out Of Scope {i + 1} Mark",
                         fill=c.s["text_muted"], adj={"adj": 12000}, role="diagram", overlap_ok=True, container=on)
            tx = _t(c, xs[q] + d + 0.16, y, p["otw"], rh + 0.05, p["outs"][i], name=f"Out Of Scope {i + 1}", pt=op,
                    color=c.s["text_secondary"], container=on)
            made_out.append((mk, tx))
        y += rh + rg
    # what the plan assumes: a narrow column at the right margin, its lines spread down it
    column = alab = None
    made_asm = []
    if asm_p:
        ax = L + sw + 0.26
        column = c.panel(ax, y0, R - ax, H, name="Assumptions Column")
        aid = column.id
        alab = _caps(c, ax + 0.26, y0 + 0.26, R - ax - 0.52, "We assume", name="Assumptions Label",
                     color=c.s["text_secondary"], pt=11, spacing=1.6, container=aid)
        hs = asm_p["hs"]
        spare = max(0.0, H - asm_p["need"])
        ag = 0.16 + (min(1.0, spare * 0.8 / (len(hs) - 1)) if len(hs) > 1 else 0.0)
        y = max(y0 + 0.26 + 0.38, iy)                         # the first one reads level with the first thing in scope
        alh = _lh(1, "body", asm_p["ap"])
        for i, a in enumerate(p["asm"]):
            rule = _hairline(c, ax + 0.26, y - ag / 2, R - ax - 0.52, name=f"Assumption {i + 1} Rule", container=aid) \
                if i else None
            mk = _assume_mark(c, ax + 0.26 + 0.1, y + alh / 2, 0.2, name=f"Assumption {i + 1} Mark", container=aid)
            tx = _t(c, ax + 0.26 + 0.34, y, asm_p["aw"], hs[i] + 0.05, a, name=f"Assumption {i + 1}", pt=asm_p["ap"],
                    color=c.s["text_secondary"], container=aid)
            made_asm.append((rule, mk, tx))
            y += hs[i] + ag

    # ---- motion: the sheet and what is in; the cut draws across; then what is out, and what is assumed
    m.add(sheet, "float_up", "after", dur=540, offset=0.02, level="subtle")
    m.add(pool, "fade", "with", delay=200, dur=700)
    m.add(up, "fade", "with", delay=220, dur=360, level="subtle")
    for i, (mk, tx) in enumerate(made_in):
        m.add(mk, "zoom_fade", "with", delay=260 + i * 90, dur=360, scale_from=0.4, level="subtle")
        m.add(tx, "fade", "with", delay=280 + i * 90, dur=380, level="subtle")
    m.add(cut, "wipe", m.step, direction="left", dur=700, level="subtle")
    m.add(down, "fade", "with", delay=260, dur=360, level="subtle")
    for i, (mk, tx) in enumerate(made_out):
        m.add(mk, "fade", "with", delay=380 + i * 90, dur=340)
        m.add(tx, "fade", "with", delay=400 + i * 90, dur=380, level="subtle")
    if column is not None:
        m.add(column, "float_up", m.step, dur=500, offset=0.02, level="subtle")
        m.add(alab, "fade", "with", delay=150, dur=360)
        for i, (rule, mk, tx) in enumerate(made_asm):
            m.add(rule, "wipe", "with", direction="left", delay=200 + i * 110, dur=380)
            for e in mk:
                m.add(e, "fade", "with", delay=220 + i * 110, dur=340)
            m.add(tx, "fade", "with", delay=240 + i * 110, dur=380, level="subtle")
    lab_w = _w1("OUT OF SCOPE", "body_semibold", 11, 1.6) + 0.3
    living.packets(c, m, path, name="Cut Light", size=0.11, speed=1.6, delay=1600, t0=0.58, tail=2, count=1,
                   avoid=[(L, cut_y - 0.2, L + CUT_PX + lab_w, cut_y + 0.4)])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== risks: cards
_LEVEL = {"low": 1, "l": 1, "1": 1, "minor": 1, "unlikely": 1, "rare": 1,
          "medium": 2, "med": 2, "m": 2, "moderate": 2, "2": 2, "possible": 2,
          "high": 3, "h": 3, "3": 3, "major": 3, "severe": 3, "critical": 3, "likely": 3}
LEVEL_WORDS = {1: "Low", 2: "Medium", 3: "High"}
NO_MITIGATION = "Not agreed yet"
NO_OWNER = "To be named"
METERS = (("li", "Likelihood"), ("im", "Impact"))


def _lvl(v) -> int:
    return _LEVEL.get(plain(str(v if v is not None else "")).strip().lower(), 2)


def _risks(spec: dict) -> list[dict]:
    out = []
    for r in spec.get("risks") or []:
        if not isinstance(r, dict) or not str(r.get("title", "")).strip():
            continue
        li, im = _lvl(r.get("likelihood")), _lvl(r.get("impact"))
        out.append({"title": str(r["title"]).strip(), "li": li, "im": im, "score": li * im,
                    "mitigation": str(r.get("mitigation") or "").strip(), "owner": str(r.get("owner") or "").strip()})
    return out


RISK_LADDER = ((28, 20), (26, 19), (24, 18), (22, 17), (21, 16.5), (20, 16), (19, 15.5), (18, 15), (17, 14.5), (16, 14), (15, 13.5), (14, 13), (13.5, 13), (13, 12.5))
RISK_GRID = {3: ((3, 1),), 4: ((4, 1), (2, 2)), 5: ((3, 2),), 6: ((3, 2),)}
STEP_W, STEP_G, STEP_H = 0.085, 0.04, 0.22      # a meter's three steps
LEVEL_PT = 13                                   # the level's word beside its steps
RPX, RPY = 0.22, 0.2                            # a card's padding


def _meter_dims(tp: float) -> dict:
    """A meter's parts at the card's scale: its label, its steps and its widest level word. Large type gets
    larger meters, so a short card still reads from the back of the room."""
    k = max(1.0, min(1.5, tp / 17))
    sw, sg, sh = STEP_W * k, STEP_G * k, STEP_H * k
    wpt, lpt = round(LEVEL_PT * k * 2) / 2, round(CAP * min(k, 1.15) * 2) / 2
    steps = 3 * sw + 2 * sg
    word = max(_w1(w, "body_semibold", wpt) for w in LEVEL_WORDS.values()) + 0.04
    lab = max(_w1(t.upper(), "body_semibold", lpt, 1.0) for _, t in METERS) + 0.04
    one = max(lab, steps + 0.08 + word)
    row = max(sh, _lh(1, "body", wpt, 1.0)) + 0.03
    cap_h = _lh(1, "body_semibold", lpt, 1.0)
    return {"k": k, "sw": sw, "sg": sg, "sh": sh, "wpt": wpt, "lpt": lpt, "steps": steps, "word": word, "lab": lab,
            "one": one, "gap": 0.22 * k, "row": row, "cap_h": cap_h, "pair_w": 2 * one + 0.22 * k,
            "stack_w": lab + 0.12 + steps + 0.08 + word, "pair_h": cap_h + 0.05 + row, "stack_h": 2 * row + 0.05}


def _cards_plan(spec: dict):
    rs = _risks(spec)
    n = len(rs)
    if not 3 <= n <= 6:
        return None
    has_mit = any(r["mitigation"] for r in rs)
    has_own = any(r["owner"] for r in rs)
    note = str(spec.get("note") or "").strip()
    room = _floor(spec) - TOP
    note_h = 0.0
    if note:
        if _nl(note, "body", 13, CW) > 2:
            return None
        note_h = _h(note, "body", 13, CW) + 0.14
    for tp, bp in RISK_LADDER:
        md = _meter_dims(tp)
        for cols, rows in RISK_GRID[n]:
            gap = 0.24 if cols < 4 else 0.2
            cw = (CW - gap * (cols - 1)) / cols
            iw = cw - 2 * RPX
            pair = md["pair_w"] <= iw                 # side by side where the card is wide enough, else stacked
            if not pair and md["stack_w"] > iw:
                continue
            mh = md["pair_h"] if pair else md["stack_h"]
            tl = max(_nl(r["title"], "body_semibold", tp, iw) for r in rs)
            ml = max(_nl(r["mitigation"] or NO_MITIGATION, "body", bp, iw) for r in rs) if has_mit else 0
            if tl > 3 or ml > 4 or any(_broken(r["title"], "body_semibold", tp, iw) for r in rs) or \
                    (has_mit and any(_broken(r["mitigation"] or NO_MITIGATION, "body", bp, iw) for r in rs)):
                continue
            own_pt = max(12.0, min(14.0, bp - 1))
            own_lab = _w1("OWNER", "body_semibold", CAP, 1.2) + 0.12
            if has_own and any(_w1(r["owner"] or NO_OWNER, "body_semibold", own_pt) > iw - own_lab for r in rs):
                continue
            th = _lh(tl, "body_semibold", tp, 1.12)
            bh = _lh(ml, "body", bp) if ml else 0.0
            foot = (0.12 + _lh(1, "body_semibold", own_pt)) if has_own else 0.0
            ch = 2 * RPY + mh + 0.12 + th + (0.06 + bh if ml else 0.0) + (0.1 + foot if has_own else 0.0)
            avail = (room - note_h - gap * (rows - 1)) / rows
            if ch <= avail:
                return {"rs": rs, "n": n, "cols": cols, "rows": rows, "gap": gap, "cw": cw, "iw": iw, "md": md,
                        "pair": pair, "mh": mh, "tp": tp, "bp": bp, "th": th, "bh": bh, "foot": foot, "own_pt": own_pt,
                        "own_lab": own_lab, "ch": ch, "avail": avail, "room": room, "note": note, "note_h": note_h,
                        "has_mit": has_mit, "has_own": has_own}
    return None


def _steps(c, x: float, foot: float, level: int, md: dict, *, name: str, container: int) -> list:
    """Three steps rising like a signal from `foot`, lit up to the level: Risk Red at high, amber at medium, grey at
    low."""
    col = c.s["risk"] if level == 3 else c.s["warning"] if level == 2 else c.s["text_secondary"]
    out = []
    for k in range(3):
        hk = md["sh"] * (0.45, 0.72, 1.0)[k]
        on = k < level
        out.append(c.shape("roundRect", x + k * (md["sw"] + md["sg"]), foot - hk, md["sw"], hk, name=f"{name} Step {k + 1}",
                           role="diagram", overlap_ok=True, container=container, adj={"adj": 30000},
                           fill=col if on else c.s["text_muted"], alpha=None if on else 30, line_raw=NOLINE,
                           effects_raw=""))
    return out


@form("risks", "cards", original="register", fits=lambda s: _cards_plan(s) is not None)
def risks_cards(spec: dict, ctx: Ctx):
    """A card per risk. Each carries two small three-step meters, likelihood and impact, rising like a signal and
    named by level, then the risk, the mitigation in the body and the owner on the foot. For three to six risks
    whose mitigations are worth reading in full."""
    p = _cards_plan(spec)
    if p is None:
        return hand_back("risks", spec, ctx, "risks 'cards' holds 3-6 risks whose titles and mitigations fit a card; "
                         "drawn as the register")
    rec, c, m = _open("risks", spec, ctx, "cards")
    rs, cols, rows, gap, cw, iw = (p[k] for k in ("rs", "cols", "rows", "gap", "cw", "iw"))
    ch = p["ch"] + (min(0.3, (p["avail"] - p["ch"]) * 0.3) if rows == 1 else min(0.12, (p["avail"] - p["ch"]) * 0.5))
    total = rows * ch + gap * (rows - 1) + p["note_h"]
    y0 = TOP + max(0.0, (p["room"] - total) / 2 - 0.08)
    made = []
    for i, r in enumerate(rs):
        row, col = divmod(i, cols)
        in_row = min(cols, len(rs) - row * cols)
        x0 = L if in_row == cols else L + (CW - (in_row * cw + (in_row - 1) * gap)) / 2      # a short last row sits centred
        x, y = x0 + col * (cw + gap), y0 + row * (ch + gap)
        card = c.panel(x, y, cw, ch, name=f"Risk {i + 1} Card")
        on = card.id
        cap = _caption(c, card.fill)
        meters = []
        md = p["md"]
        for j, (key, word) in enumerate(METERS):
            if p["pair"]:
                mx = x + RPX + j * (md["one"] + md["gap"])
                lab = _caps(c, mx, y + RPY, md["one"], word, name=f"Risk {i + 1} {word} Label", color=cap,
                            spacing=1.0, container=on, pt=md["lpt"])
                sy, sx = y + RPY + md["cap_h"] + 0.05, mx
            else:
                sy = y + RPY + j * (md["row"] + 0.05)
                lab = _caps(c, x + RPX, sy + (md["row"] - md["cap_h"]) / 2 + 0.01, md["lab"], word,
                            name=f"Risk {i + 1} {word} Label", color=cap, spacing=1.0, container=on, pt=md["lpt"])
                sx = x + RPX + md["lab"] + 0.12
            foot = sy + md["row"] - DESC * md["wpt"] / 72      # the steps stand on the level word's baseline
            steps = _steps(c, sx, foot, r[key], md, name=f"Risk {i + 1} {word}", container=on)
            wx = sx + md["steps"] + 0.08
            lvl = _t(c, wx, sy, md["word"] + 0.06, md["row"], LEVEL_WORDS[r[key]], name=f"Risk {i + 1} {word} Level",
                     pt=md["wpt"], role="body_semibold" if r[key] == 3 else "body", ls=1.0,
                     color=c.s["text"] if r[key] == 3 else c.s["text_secondary"], container=on, max_lines=1,
                     autofit=False, anchor="b", tabular=False)
            meters.append((lab, steps, lvl))
        ty = y + RPY + p["mh"] + 0.12
        title = _t(c, x + RPX, ty, iw, p["th"] + 0.05, r["title"], name=f"Risk {i + 1} Title", pt=p["tp"],
                   role="body_semibold", ls=1.12, container=on)
        mit = None
        if p["has_mit"]:
            mit = _t(c, x + RPX, ty + p["th"] + 0.06, iw, p["bh"] + 0.05, r["mitigation"] or NO_MITIGATION,
                     name=f"Risk {i + 1} Mitigation", pt=p["bp"], container=on,
                     color=c.s["text_secondary"] if r["mitigation"] else cap)
        rule = own_lab = own = None
        if p["has_own"]:
            fy = y + ch - RPY - p["foot"]
            rule = _hairline(c, x + RPX, fy, iw, name=f"Risk {i + 1} Foot Rule", container=on)
            oy = fy + 0.12
            olh = _lh(1, "body_semibold", p["own_pt"])
            own_lab = _caps(c, x + RPX, oy + (olh - 0.24) / 2 + 0.01, p["own_lab"], "Owner", name=f"Risk {i + 1} Owner Label",
                            color=cap, container=on)
            own = _t(c, x + RPX + p["own_lab"], oy, iw - p["own_lab"], olh + 0.04, r["owner"] or NO_OWNER,
                     name=f"Risk {i + 1} Owner", pt=p["own_pt"], role="body_semibold" if r["owner"] else "body",
                     color=c.s["text"] if r["owner"] else cap, container=on, max_lines=1, autofit=False)
        made.append((card, meters, title, mit, rule, own_lab, own))
    note = None
    if p["note"]:
        note = _t(c, L, y0 + rows * ch + gap * (rows - 1) + 0.14, CW, p["note_h"] - 0.1, p["note"], name="Risks Note",
                  pt=13, color=c.s["text_secondary"], tabular=False)

    # ---- motion: the cards rise in reading order; each meter's steps climb to its level
    for i, (card, meters, title, mit, rule, own_lab, own) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 140
        m.add(card, "float_up", trig, delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(title, "fade", "with", delay=dl + 140, dur=380, level="subtle")
        for j, (lab, steps, lvl) in enumerate(meters):
            m.add(lab, "fade", "with", delay=dl + 220 + j * 120, dur=320)
            for k, e in enumerate(steps):
                m.add(e, "wipe", "with", direction="bottom", delay=dl + 280 + j * 120 + k * 90, dur=260, level="subtle")
            m.add(lvl, "fade", "with", delay=dl + 520 + j * 120, dur=320)
        m.add(mit, "fade", "with", delay=dl + 300, dur=380, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 360, dur=380)
        m.add(own_lab, "fade", "with", delay=dl + 400, dur=320)
        m.add(own, "fade", "with", delay=dl + 420, dur=340)
    m.add(note, "fade", "after", dur=400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== raci: roles
RACI_WORDS = {"R": "Responsible", "A": "Accountable", "C": "Consulted", "I": "Informed"}
_RACI_FULL = {"responsible": "R", "accountable": "A", "consulted": "C", "informed": "I"}
ROLE_LADDER = ((19, 15.5, 0.34), (18, 15, 0.33), (17, 14.5, 0.32), (16, 14, 0.31), (15, 13.5, 0.3), (14.5, 13, 0.29),
               (14, 13, 0.28), (13.5, 12.5, 0.27), (13, 12, 0.26), (12.5, 11.5, 0.25))
#                                                    (does / answers for pt, consulted / informed pt, chip)
ROLE_PX, ROLE_PY = 0.22, 0.2                        # the sheet's padding
ROLE_IN = 0.16                                      # a column's inner margin
ROLE_FOOT = 0.42                                    # the legend's line
HEAD_GAP, QUIET_GAP = 0.26, 0.38                    # header to tasks; tasks to the quiet ones


def _letters(v) -> list[str]:
    out = []
    for tok in re.findall(r"[A-Za-z]+", plain(str(v if v is not None else ""))):
        t = tok.lower()
        got = [_RACI_FULL[t]] if t in _RACI_FULL else (list(tok.upper()) if re.fullmatch(r"[RACIraci]{1,4}", tok) else [])
        for ch in got:
            if ch not in out:
                out.append(ch)
    return out[:2]


def _raci(spec: dict):
    roles = [str(r).strip() for r in spec.get("roles") or [] if str(r).strip()]
    tasks = []
    for t in spec.get("tasks") or []:
        if not isinstance(t, dict) or not str(t.get("title", "")).strip():
            continue
        rmap = t.get("roles") if isinstance(t.get("roles"), dict) else {}
        low = {plain(str(k)).strip().lower(): v for k, v in rmap.items()}
        tasks.append({"title": str(t["title"]).strip(), "cells": [_letters(low.get(r.lower())) for r in roles]})
    return roles, tasks


def _monograms(roles: list[str]) -> list[str]:
    """Each role's initials for its Ring: the first letters of its first two words (one for a one-word name), longer
    where two roles would read alike."""
    words = [[w for w in re.findall(r"[A-Za-z0-9]+", r) if w.lower() not in ("and", "of", "the", "for")] or [r] for r in roles]
    out = ["".join(w[0] for w in ws[:2]).upper() for ws in words]
    clash = {x for x in out if out.count(x) > 1}
    for i in range(len(out)):
        if out[i] in clash:
            ws = words[i]
            out[i] = ("".join(w[0] for w in ws[:3]) if len(ws) > 2 else (ws[0][:2] + "".join(w[0] for w in ws[1:2]))).upper()
    return out


def _roles_plan(spec: dict):
    roles, tasks = _raci(spec)
    nr, nt = len(roles), len(tasks)
    if not (2 <= nr <= 6 and 3 <= nt <= 8):
        return None
    if any(not any(t["cells"]) for t in tasks):
        return None                                               # a task nobody holds has no column to stand in
    cols = []
    for k in range(nr):
        does = [(i, t["cells"][k]) for i, t in enumerate(tasks) if set(t["cells"][k]) & {"R", "A"}]
        hears = [(i, t["cells"][k]) for i, t in enumerate(tasks) if t["cells"][k] and not set(t["cells"][k]) & {"R", "A"}]
        if not does and not hears:
            return None                                           # a role with nothing to do is an empty column
        cols.append((does, hears))
    any_hears = any(h for _, h in cols)
    room = _floor(spec) - TOP
    colw = (CW - 2 * ROLE_PX) / nr
    inner = colw - 2 * ROLE_IN
    monos = _monograms(roles)

    def attempt(tp, cp, d, flow):
        dm = max(0.46, min(0.6, d * 1.75))
        hp = min(19.0, tp + 1)
        beside = inner - dm - 0.12
        if all(not _broken(r, "headline", hp, beside) and _nl(r, "headline", hp, beside) <= 2 for r in roles):
            name_w, under = beside, False
        elif all(not _broken(r, "headline", hp, inner) and _nl(r, "headline", hp, inner) <= 2 for r in roles):
            name_w, under = inner, True
        else:
            return None
        nl = max(_nl(r, "headline", hp, name_w) for r in roles)
        nh = _lh(nl, "headline", hp, 1.0)
        head_h = (dm + 0.1 + nh) if under else max(dm, nh)
        dc = d * 0.84
        ind = [d + 0.12] * nr                     # one chip per cell: a cell with two letters carries both
        tws = [inner - x for x in ind]
        if min(tws) < 0.9:
            return None
        does_h, hears_h = [], []
        for k, (does, hears) in enumerate(cols):
            hs = []
            for i, _ in does:
                ln = _nl(tasks[i]["title"], "body_semibold", tp, tws[k])
                if ln > 3 or _broken(tasks[i]["title"], "body_semibold", tp, tws[k]):
                    return None
                hs.append(max(d, _lh(ln, "body_semibold", tp, 1.1)))
            does_h.append(hs)
            hs = []
            for i, _ in hears:
                ln = _nl(tasks[i]["title"], "body", cp, tws[k])
                if ln > 3 or _broken(tasks[i]["title"], "body", cp, tws[k]):
                    return None
                hs.append(max(dc, _lh(ln, "body", cp)))
            hears_h.append(hs)
        rg = 0.1

        def stack(hs):
            return sum(hs) + rg * (len(hs) - 1) if hs else 0.0
        if flow:
            body = max(stack(a) + (QUIET_GAP if a and b else 0.0) + stack(b) for a, b in zip(does_h, hears_h))
        else:
            body = max(stack(a) for a in does_h) + (QUIET_GAP + max(stack(b) for b in hears_h) if any_hears else 0.0)
        need = 2 * ROLE_PY + head_h + HEAD_GAP + body + ROLE_FOOT
        if need > room:
            return None
        return {"roles": roles, "tasks": tasks, "cols": cols, "monos": monos, "room": room, "colw": colw,
                "inner": inner, "tp": tp, "cp": cp, "d": d, "dc": dc, "dm": dm, "hp": hp, "under": under,
                "name_w": name_w, "nh": nh, "head_h": head_h, "ind": ind, "tws": tws, "does_h": does_h,
                "hears_h": hears_h, "any_hears": any_hears, "rg": rg, "need": need, "flow": flow, "body": body}

    # the bands line up across the roles while the type holds; past that each column runs on by itself
    for tp, cp, d in ROLE_LADDER:
        if tp >= 14 and (p := attempt(tp, cp, d, False)):
            return p
    for flow in (True, False):
        for tp, cp, d in ROLE_LADDER:
            if (p := attempt(tp, cp, d, flow)):
                return p
    return None


def _chip(c, letters, cx: float, cy: float, d: float, *, name: str, container: int | None, pt: float) -> list:
    """A RACI cell on its chip: R and A filled and lit (A also ringed), C an open Ring, I a faint disc. A cell with
    two letters ("A/R") is one chip carrying both, drawn as the stronger of the two."""
    lit = _lit(c)
    letters = list(letters)
    letter = next((x for x in "ARCI" if x in letters), letters[0])
    word = "".join(letters)
    if len(word) > 1:
        pt = max(10.5, pt - 2)
    kw = {"role": "diagram", "overlap_ok": True, "container": container}
    x, y = cx - d / 2, cy - d / 2
    els = []
    if letter in "RA":
        if letter == "A":
            o = d + 0.08
            els.append(c.shape("donut", cx - o / 2, cy - o / 2, o, o, name=f"{name} Ring", fill=lit, adj={"adj": 6500}, **kw))
        disc = c.shape("ellipse", x, y, d, d, name=name, fill=lit, **kw)
        ink = c.ink(lit)
    elif letter == "C":
        disc = c.shape("donut", x, y, d, d, name=name, fill=c.s["text_secondary"], adj={"adj": 9000}, **kw)
        ink = c.s["text_secondary"]
    else:
        disc = c.shape("ellipse", x, y, d, d, name=name, fill=c.s["text_muted"], alpha=20,
                       line_raw=_edge(c.s["text_secondary"], 80, 1.0), **kw)
        ink = c.s["text"]                                  # the faint disc keeps it quiet; the letter and edge still read
    els.append(disc)
    els.append(c.text(x - 0.04, y, d + 0.08, d, word, name=f"{name} Letter", size=pt, min_size=pt, font_role="body_bold",
                      color=ink,
                      align="ctr", anchor="ctr", max_lines=1, autofit=False, balance=False, container=disc.id,
                      line_spacing=1.0))
    return els


@form("raci", "roles", original="grid", fits=lambda s: _roles_plan(s) is not None)
def raci_roles(spec: dict, ctx: Ctx):
    """A column per role, headed by a Ring monogram: first the tasks the role does or answers for, each with its R or
    A chip, then under a rule and quieter the tasks it is consulted or informed on. For a RACI read role by role,
    "what is mine", when each role holds a handful of tasks."""
    p = _roles_plan(spec)
    if p is None:
        return hand_back("raci", spec, ctx, "raci 'roles' needs every task held by someone and every role holding a "
                         "task, with titles that fit its columns; drawn as the grid")
    rec, c, m = _open("raci", spec, ctx, "roles")
    roles, tasks, cols, colw, d, dc, dm, tp, cp = (p[k] for k in ("roles", "tasks", "cols", "colw", "d", "dc", "dm",
                                                                    "tp", "cp"))
    lit = _lit(c)
    slack = max(0.0, p["room"] - p["need"])
    most_rows = max(len(a) + len(b) for a, b in cols)
    rg = p["rg"] + min(0.14, slack * 0.4 / max(1, most_rows))

    def stack(hs):
        return sum(hs) + rg * (len(hs) - 1) if hs else 0.0
    if p["flow"]:
        body = max(stack(a) + (QUIET_GAP if a and b else 0.0) + stack(b) for a, b in zip(p["does_h"], p["hears_h"]))
        band1 = 0.0
    else:
        band1 = max(stack(a) for a in p["does_h"])
        body = band1 + (QUIET_GAP + max(stack(b) for b in p["hears_h"]) if p["any_hears"] else 0.0)
    H = 2 * ROLE_PY + p["head_h"] + HEAD_GAP + body + ROLE_FOOT
    H = min(p["room"], H + max(0.0, p["room"] - H) * 0.2)
    y0 = TOP + max(0.0, (p["room"] - H) / 2 - 0.06)
    sheet = c.panel(L, y0, CW, H, name="Roles Sheet")
    on = sheet.id
    hy = y0 + ROLE_PY
    b1 = hy + p["head_h"] + HEAD_GAP
    foot_y = y0 + H - ROLE_FOOT
    lp = max(10.5, round(d * 72 * 0.42 * 2) / 2)
    used = set()
    made = []
    dividers = [_hairline(c, L + ROLE_PX + k * colw, y0 + 0.2, 0, name=f"Role {k + 1} Divider", vertical=True,
                          length=foot_y - y0 - 0.3, container=on) for k in range(1, len(roles))]
    head_rule = _hairline(c, L + ROLE_PX, b1 - HEAD_GAP / 2, CW - 2 * ROLE_PX, name="Header Rule", container=on)
    split = None
    if p["any_hears"] and not p["flow"]:
        split = _hairline(c, L + ROLE_PX, b1 + band1 + QUIET_GAP / 2, CW - 2 * ROLE_PX, name="Consulted Rule",
                          container=on, alpha=40)
    splits = []
    for k, role in enumerate(roles):
        x = L + ROLE_PX + k * colw + ROLE_IN
        mcx, mcy = x + dm / 2, hy + (p["head_h"] if not p["under"] else dm) / 2
        ring = c.ring(mcx, mcy, dm, name=f"Role {k + 1} Monogram", color=lit, thickness=0.08, role="diagram")[0]
        ring.container = on
        mono = p["monos"][k]
        mpt = max(11.0, min(18.0, dm * 72 * (0.34 if len(mono) <= 2 else 0.27)))
        mt = c.text(mcx - dm / 2, mcy - dm / 2, dm, dm, mono, name=f"Role {k + 1} Monogram Letters", size=mpt, min_size=mpt,
                    font_role="headline", color=c.s["text"], align="ctr", anchor="ctr", max_lines=1, autofit=False,
                    balance=False, container=ring.id, line_spacing=1.0)
        if p["under"]:
            nm = c.text(x, hy + dm + 0.1, p["name_w"], p["nh"] + 0.06, role, name=f"Role {k + 1}", size=p["hp"],
                        min_size=p["hp"], font_role="headline", line_spacing=1.0, max_lines=2, balance=False, container=on)
        else:
            nm = c.text(x + dm + 0.12, hy, p["name_w"], p["head_h"], role, name=f"Role {k + 1}", size=p["hp"],
                        min_size=p["hp"], font_role="headline", line_spacing=1.0, max_lines=2, anchor="ctr",
                        balance=False, container=on)
        does, hears = cols[k]
        ind, tw = p["ind"][k], p["tws"][k]
        rows = []
        y = b1
        for j, (i, cell) in enumerate(does):
            h = p["does_h"][k][j]
            flh = _lh(1, "body_semibold", tp, 1.1)
            cy = y + max(d, flh) / 2
            used.update(cell)
            chips = _chip(c, cell, x + d / 2, cy, d, name=f"Role {k + 1} Task {i + 1} {''.join(cell)}", container=on,
                          pt=lp)
            tx = _t(c, x + ind, y + max(0.0, (d - flh) / 2), tw, h + 0.04, tasks[i]["title"],
                    name=f"Role {k + 1} Task {i + 1}", pt=tp, role="body_semibold", ls=1.1, container=on)
            rows.append((chips, tx))
            y += h + rg
        quiet = []
        if p["flow"]:
            if does and hears:
                splits.append(_hairline(c, x, y - rg + QUIET_GAP / 2, p["inner"], name=f"Role {k + 1} Consulted Rule",
                                        container=on, alpha=40))
                y += QUIET_GAP - rg
        else:
            y = b1 + band1 + QUIET_GAP
        for j, (i, cell) in enumerate(hears):
            h = p["hears_h"][k][j]
            flh = _lh(1, "body", cp)
            cy = y + max(dc, flh) / 2
            used.update(cell)
            chips = _chip(c, cell, x + d / 2, cy, dc, name=f"Role {k + 1} Task {i + 1} {''.join(cell)}", container=on,
                          pt=max(10.5, lp - 1))
            tx = _t(c, x + ind, y + max(0.0, (dc - flh) / 2), tw, h + 0.04, tasks[i]["title"],
                    name=f"Role {k + 1} Task {i + 1}", pt=cp, color=c.s["text_secondary"], container=on)
            quiet.append((chips, tx))
            y += h + rg
        made.append((ring, mt, nm, rows, quiet))
    # the legend in the sheet's foot, one line: only the letters the slide uses
    foot_rule = _hairline(c, L + ROLE_PX, foot_y, CW - 2 * ROLE_PX, name="Legend Rule", container=on)
    ly = foot_y + (ROLE_FOOT - 0.28) / 2
    legend, lx = [], L + ROLE_PX + ROLE_IN
    for ch in "RACI":
        if ch not in used:
            continue
        ld = 0.24
        off = 0.05 if ch == "A" else 0.0
        legend += _chip(c, ch, lx + off + ld / 2, ly + 0.14, ld, name=f"Legend {ch}", container=on, pt=10.5)
        wx = lx + ld + 2 * off + 0.1
        ww = _w1(RACI_WORDS[ch], "body", 13) + 0.08
        legend.append(_t(c, wx, ly + 0.02, ww, 0.26, RACI_WORDS[ch], name=f"Legend {ch} Word", pt=13,
                         color=c.s["text_secondary"], tabular=False, max_lines=1, autofit=False, container=on))
        lx = wx + ww + 0.36

    # ---- motion: the sheet, then each role's Ring and name left to right; its tasks follow; the quiet ones last
    m.add(sheet, "float_up", "after", dur=520, offset=0.02, level="subtle")
    for e in dividers:
        m.add(e, "wipe", "with", direction="top", delay=200, dur=480)
    m.add(head_rule, "wipe", "with", direction="left", delay=240, dur=520)
    for k, (ring, mt, nm, rows, quiet) in enumerate(made):
        dl = 200 + k * 150
        m.add(ring, "zoom_fade", "with", delay=dl, dur=420, scale_from=0.5, level="subtle")
        m.add(mt, "fade", "with", delay=dl + 120, dur=320, level="subtle")
        m.add(nm, "fade", "with", delay=dl + 100, dur=380, level="subtle")
    for k, (ring, mt, nm, rows, quiet) in enumerate(made):
        first = k == 0
        for j, (chips, tx) in enumerate(rows):
            for e in chips:
                m.add(e, "fade" if e.is_text_shape else "zoom_fade", m.step if first else "with",
                      delay=0 if first else k * 150 + j * 90, dur=340, scale_from=0.4, level="subtle")
                first = False
            m.add(tx, "fade", "with", delay=k * 150 + j * 90 + 60, dur=360, level="subtle")
    m.add(split, "wipe", "after", direction="left", dur=420)
    for j, e in enumerate(splits):
        m.add(e, "wipe", "after" if j == 0 and split is None else "with", direction="left", delay=j * 80, dur=420)
    for k, (ring, mt, nm, rows, quiet) in enumerate(made):
        for j, (chips, tx) in enumerate(quiet):
            for e in chips:
                m.add(e, "fade", "with", delay=120 + k * 80 + j * 70, dur=300)
            m.add(tx, "fade", "with", delay=140 + k * 80 + j * 70, dur=340)
    m.add(foot_rule, "wipe", "after", direction="left", dur=300)
    for j, e in enumerate(legend):
        m.add(e, "fade", "with", delay=100 + j * 30, dur=300)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== faq: cards
QCARD_LADDER = ((24, 18, 72), (23, 17, 68), (22, 16, 64), (21, 15.5, 60), (20, 15, 58), (19, 14.5, 54), (18, 14, 52), (17, 13.5, 48),
                (16, 13, 46), (15, 12.5, 44), (14, 12, 40), (13.5, 11.5, 38))      # (question pt, answer pt, Q pt)
QCARD_GRID = {3: ((3, 1),), 4: ((2, 2), (4, 1)), 5: ((3, 2),), 6: ((3, 2),)}


def _pairs(spec: dict) -> list[tuple[str, str]]:
    out = []
    for q in spec.get("questions") or []:
        if isinstance(q, dict) and str(q.get("q", "")).strip():
            out.append((str(q["q"]).strip(), str(q.get("a") or "").strip()))
    return out


def _qcards_plan(spec: dict):
    qs = _pairs(spec)
    n = len(qs)
    if not 3 <= n <= 6 or any(not a for _, a in qs):
        return None                                               # a card with no answer is half a card
    room = _floor(spec) - TOP
    pad = 0.28
    best = None
    for cols, rows in QCARD_GRID[n]:                              # each grid at its largest type; the larger wins
        for qp, ap, Q in QCARD_LADDER:
            if best and ap <= best["ap"]:
                break
            gap = 0.26 if cols < 4 else 0.22
            cw = (CW - gap * (cols - 1)) / cols
            iw = cw - 2 * pad
            avail = (room - gap * (rows - 1)) / rows
            qw = _w1("Q", "headline", Q) + 0.06
            qtw = iw - qw - 0.12
            ql = max(_nl(q, "body_semibold", qp, qtw) for q, _ in qs)
            al = max(_nl(a, "body", ap, iw) for _, a in qs)
            if ql > 3 or al > 7 or any(_broken(q, "body_semibold", qp, qtw) for q, _ in qs) or \
                    any(_broken(a, "body", ap, iw) for _, a in qs):
                continue
            qh = _lh(ql, "body_semibold", qp, 1.1)
            qbox = _lh(1, "headline", Q, 0.9)
            qblock = max(qh, textfit.cap_height_pt("headline", Q) / 72 + 0.06)
            ah = _lh(al, "body", ap, 1.2)
            ch = 2 * pad + qblock + 0.3 + ah
            if ch <= avail:
                best = {"qs": qs, "n": n, "cols": cols, "rows": rows, "gap": gap, "cw": cw, "pad": pad, "iw": iw,
                        "qp": qp, "ap": ap, "Q": Q, "qw": qw, "qtw": qtw, "qh": qh, "qbox": qbox, "qblock": qblock,
                        "ah": ah, "ch": ch, "avail": avail, "room": room}
                break
    return best


@form("faq", "cards", original="pairs", fits=lambda s: _qcards_plan(s) is not None)
def faq_cards(spec: dict, ctx: Ctx):
    """Question cards in a grid: a large Q in each card's top corner, the question beside it and the answer beneath
    a short lit rule. For three to six questions that each deserve a card of their own."""
    p = _qcards_plan(spec)
    if p is None:
        return hand_back("faq", spec, ctx, "faq 'cards' holds 3-6 questions, each with an answer that fits a card; "
                         "drawn as pairs")
    rec, c, m = _open("faq", spec, ctx, "cards")
    qs, cols, rows, gap, cw, pad, iw = (p[k] for k in ("qs", "cols", "rows", "gap", "cw", "pad", "iw"))
    lit = _lit(c)
    ch = p["ch"] + (min(0.4, (p["avail"] - p["ch"]) * 0.35) if rows == 1 else min(0.16, (p["avail"] - p["ch"]) * 0.3))
    total = rows * ch + gap * (rows - 1)
    y0 = TOP + max(0.0, (p["room"] - total) / 2 - 0.08)
    Q = p["Q"]
    flh = _lh(1, "body_semibold", p["qp"], 1.1)
    cap_q = textfit.cap_height_pt("headline", Q) / 72
    made = []
    for i, (q, a) in enumerate(qs):
        row, col = divmod(i, cols)
        in_row = min(cols, len(qs) - row * cols)
        x0 = L if in_row == cols else L + (CW - (in_row * cw + (in_row - 1) * gap)) / 2      # a short last row sits centred
        x, y = x0 + col * (cw + gap), y0 + row * (ch + gap)
        card = c.panel(x, y, cw, ch, name=f"Question {i + 1} Card")
        on = card.id
        top = y + pad
        # the Q's cap top meets the question's first line; its box starts above, where the type's own air sits
        qy = top - (p["qbox"] - DESC * Q / 72 - cap_q) + 0.02
        qm = c.text(x + pad - 0.02, qy, p["qw"] + 0.04, p["qbox"] + 0.02, "Q", name=f"Question {i + 1} Mark", size=Q, min_size=Q,
                    font_role="headline", color=c.accent_text, number=True, line_spacing=0.9, max_lines=1,
                    autofit=False, balance=False, container=on)
        qt = _t(c, x + pad + p["qw"] + 0.12, top - (flh - textfit.cap_height_pt("body_semibold", p["qp"]) / 72) * 0.55,
                p["qtw"], p["qh"] + 0.05, q, name=f"Question {i + 1}", pt=p["qp"], role="body_semibold", ls=1.1,
                container=on)
        ry = top + p["qblock"] + 0.15
        rule = _lead_rule(c, x + pad, ry, min(1.2, iw * 0.4), name=f"Question {i + 1} Rule", color=lit, container=on)
        at = _t(c, x + pad, ry + 0.15, iw, p["ah"] + 0.05, a, name=f"Answer {i + 1}", pt=p["ap"], ls=1.2,
                color=c.s["text_secondary"], container=on)
        made.append((card, qm, qt, rule, at))

    # ---- motion: cards rise in reading order; the Q lands, the question, then the answer under its rule
    for i, (card, qm, qt, rule, at) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 150
        m.add(card, "float_up", trig, delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(qm, "zoom_fade", "with", delay=dl + 140, dur=460, scale_from=0.6, level="subtle")
        m.add(qt, "fade", "with", delay=dl + 200, dur=400, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 320, dur=380)
        m.add(at, "fade", "with", delay=dl + 380, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== kpi: strip
# A KPI is read, and its status worded, by the kind's own module (kinds_review): one rule for every kpi layout, so a
# closed quarter reads "Target met" on the strip as it does on the tiles (2.0 trials: "On track" read as a forecast).
def _kpi_items(spec: dict) -> list[dict]:
    from . import kinds_review
    return kinds_review._kpi_items(spec)


def _kpi_words(spec: dict) -> dict:
    from . import kinds_review
    return kinds_review._kpi_words(spec)


def _status(k: dict, words: dict) -> str:
    from . import kinds_review
    return kinds_review._status(k, words)


def _statuses(k: dict, words: dict) -> list[str]:
    from . import kinds_review
    return kinds_review._statuses(k, words)


def _has_status(k: dict) -> bool:
    from . import kinds_review
    return kinds_review._has_status(k)


def _area(path, floor: float):
    xs = [path.start[0]] + [p[0] for s in path.segs for p in s]
    ys = [path.start[1]] + [p[1] for s in path.segs for p in s]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(max(ys), floor)
    w, h = max(x1 - x0, 0.01), max(y1 - y0, 0.01)

    def pt(p):
        return f'<a:pt x="{int(round((p[0] - x0) * 914400))}" y="{int(round((p[1] - y0) * 914400))}"/>'
    body = f"<a:moveTo>{pt(path.start)}</a:moveTo>" + "".join(
        f"<a:cubicBezTo>{pt(a)}{pt(b)}{pt(e)}</a:cubicBezTo>" for a, b, e in path.segs)
    body += f"<a:lnTo>{pt((path.end[0], floor))}</a:lnTo><a:lnTo>{pt((path.start[0], floor))}</a:lnTo><a:close/>"
    return x0, y0, w, h, f'<a:path w="{int(round(w * 914400))}" h="{int(round(h * 914400))}">{body}</a:path>'


def _spark(c, vals: list, x: float, y: float, w: float, h: float, *, name: str):
    """A sparkline: the line as one path, the area under it fading to nothing, the last point lit. A series that
    barely moves (under 2% of its own size) draws nearly flat, as it is."""
    lo, hi = min(vals), max(vals)
    least = 0.02 * max(abs(lo), abs(hi))
    if hi - lo < least:
        mid = (hi + lo) / 2
        lo, hi = mid - least / 2, mid + least / 2
    r = 0.07
    n = len(vals)
    pts = [(x + (w - r) * i / (n - 1), y + h - r - (h - 2 * r) * ((v - lo) / (hi - lo) if hi > lo else 0.5))
           for i, v in enumerate(vals)]
    spans = living.smooth(pts, tension=0.35)
    path = spans[0]
    for s in spans[1:]:
        path.segs += s.segs
    lit = _lit(c)
    area = c.custom_shape(*_area(path, y + h), name=f"{name} Area", role="decor",
                          fill_raw=fx.linear([(lit, 0, 30 if c.dark else 20), (lit, 100, 0)], 90))
    line = living.link(c, path, name=f"{name} Line", color=lit, width=1.8, role="diagram")
    fill, eff = living.dot_fill(c, lit)
    ex, ey = pts[-1]
    dot = c.shape("ellipse", ex - r, ey - r, 2 * r, 2 * r, name=f"{name} Now", role="diagram", overlap_ok=True,
                  fill_raw=fill, line_raw=NOLINE, effects_raw=eff)
    return area, line, dot


def _chevron(c, cx: float, cy: float, d: float, trend: str, good, *, name: str) -> list:
    """Which way a number is heading as a chevron (up, down, or level), in the lit green when that is good and Risk
    Red when it is not; with no direction given, a filled Ring (good) or an open one (not)."""
    col = _lit(c) if good is True else c.s["risk"] if good is False else c.s["text_secondary"]
    if trend:
        w = d * 0.78
        return [c.shape("chevron", cx - w / 2, cy - w / 2, w, w, name=name, role="diagram", fill=col, overlap_ok=True,
                        rot={"up": 270, "down": 90}.get(trend, 0), adj={"adj": 52000}, line_raw=NOLINE, effects_raw="")]
    dd = d * 0.62
    if good is True:
        return [c.shape("ellipse", cx - dd / 2, cy - dd / 2, dd, dd, name=name, role="diagram", fill=col, overlap_ok=True)]
    return [c.shape("donut", cx - dd / 2, cy - dd / 2, dd, dd, name=name, role="diagram", fill=col, adj={"adj": 14000},
                    overlap_ok=True)]


STRIP = {2: (120, 22, 16), 3: (104, 20, 15), 4: (84, 18, 14), 5: (68, 16, 13.5), 6: (58, 15, 13)}   # value, label, small
STRIP_PX, STRIP_PY = 0.3, 0.36


def _strip_plan(spec: dict):
    raw = spec.get("kpis") or []
    items = _kpi_items(spec)
    n = len(items)
    if not 2 <= n <= 6 or n != len(raw) or any(not k["label"] or not k["value"] for k in items):
        return None
    # one row of figures across the band: a status, a target or a note on every measure or on none
    for f in (_has_status, lambda k: bool(k["target"]), lambda k: bool(k["note"])):
        if len({f(k) for k in items}) > 1:
            return None
    words = _kpi_words(spec)
    stat, targ, notes = _has_status(items[0]), bool(items[0]["target"]), bool(items[0]["note"])
    spark = all(k["spark"] for k in items)
    room = _floor(spec) - TOP
    cw = CW / n
    px = STRIP_PX if n <= 4 else 0.22
    iw = cw - 2 * px
    v_hi, l0, s0 = STRIP[n]
    for step in range(6):
        l_pt, s_pt = max(13.0, l0 - step), max(12.0, s0 - step * 0.5)
        v_max = v_hi * (1 - 0.08 * step)
        v_pt = min(_fit_one(k["value"], "headline", iw, v_max, 30) for k in items)
        if any(_w1(k["value"], "headline", v_pt) > iw for k in items):
            return None
        vh = _lh(1, "headline", v_pt, 0.9)
        ll = max(_nl(k["label"], "body_semibold", l_pt, iw) for k in items)
        if ll > (2 if n <= 4 else 3) or any(_broken(k["label"], "body_semibold", l_pt, iw) for k in items):
            continue
        lab_h = _lh(ll, "body_semibold", l_pt, 1.1)
        d = max(0.3, s_pt * 0.026)
        row = max(d, _lh(1, "body_semibold", s_pt))
        sw = max((_w1(w, "body_semibold", s_pt) for k in items for w in _statuses(k, words)), default=0.0) if stat else 0.0
        tw = max(_w1(f'{words["target"]} {k["target"]}', "body", s_pt) for k in items) if targ else 0.0
        inline = not (stat and targ) or d + 0.12 + sw + 0.3 + tw <= iw
        if stat and sw + d + 0.12 > iw or targ and tw > iw:
            continue
        st_h = 0.0 if not (stat or targ) else (row if inline else row + 0.04 + _lh(1, "body", s_pt))
        n_pt = max(11.5, s_pt - 1)
        nl = max(_nl(k["note"], "body", n_pt, iw) for k in items) if notes else 0
        if nl > 3:
            continue
        note_h = _lh(nl, "body", n_pt) if nl else 0.0
        need = 2 * STRIP_PY + vh + 0.08 + lab_h + (0.22 + st_h if st_h else 0.0) + (0.14 + note_h if nl else 0.0)
        sp_h = 0.0
        if spark:
            sp_h = max(0.5, min(1.0, room - need - 0.22))
            need += 0.22 + sp_h
        if need <= room:
            return {"items": items, "n": n, "cw": cw, "px": px, "iw": iw, "v_pt": v_pt, "vh": vh, "l_pt": l_pt, "lab_h": lab_h,
                    "s_pt": s_pt, "d": d, "row": row, "inline": inline, "st_h": st_h, "n_pt": n_pt, "note_h": note_h,
                    "spark": spark, "sp_h": sp_h, "need": need, "room": room, "words": words, "stat": stat,
                    "targ": targ, "notes": notes}
    return None


@form("kpi", "strip", original="tiles", fits=lambda s: _strip_plan(s) is not None)
def kpi_strip(spec: dict, ctx: Ctx):
    """Every measure on one wide band across the slide, parted by hairlines, with no cards: each value set very large,
    its label under it, a trend chevron and its word under that and the target in small type. For a scorecard of
    two to six numbers that reads as one line."""
    p = _strip_plan(spec)
    if p is None:
        return hand_back("kpi", spec, ctx, "kpi 'strip' holds 2-6 KPIs with short labels, and a status, target or note "
                         "on every KPI or on none; drawn as tiles")
    rec, c, m = _open("kpi", spec, ctx, "strip")
    from .kinds_review import _period, _settled
    p = _strip_plan(_settled(spec, ctx)) or p                   # measured with the words this deck draws
    items, n, cw, iw, words = p["items"], p["n"], p["cw"], p["iw"], {**p["words"], "period": _period(spec, ctx)}
    lit = _lit(c)
    slack = max(0.0, p["room"] - p["need"])
    py = STRIP_PY + min(0.24, slack * 0.2)
    H = p["need"] - 2 * STRIP_PY + 2 * py
    y0 = TOP + max(0.0, (p["room"] - H) / 2 - 0.08)
    top = c.shape("rect", L, y0 - 0.012, CW, 0.024, name="Strip Top Rule", role="decor", overlap_ok=True, line_raw=NOLINE,
                  fill_raw=fx.linear([(lit, 0, 0), (lit, 12, 90), (lit, 70, 60), (lit, 100, 0)], 0))
    foot = _hairline(c, L, y0 + H, CW, name="Strip Foot Rule", alpha=55)
    divs = [_hairline(c, L + k * cw, y0 + 0.26, 0, name=f"KPI {k + 1} Divider", vertical=True, length=H - 0.52, alpha=55)
            for k in range(1, n)]
    made = []
    s_pt, d, row = p["s_pt"], p["d"], p["row"]
    for i, k in enumerate(items):
        x = L + i * cw + p["px"]
        y = y0 + py
        value = _t(c, x - 0.02, y, iw + 0.04, p["vh"] + 0.02, k["value"], name=f"KPI {i + 1} Value", pt=p["v_pt"],
                   role="headline", ls=0.9, number=True, max_lines=1, autofit=False)
        y += p["vh"] + 0.08
        label = _t(c, x, y, iw, p["lab_h"] + 0.04, k["label"], name=f"KPI {i + 1} Label", pt=p["l_pt"],
                   role="body_semibold", ls=1.1, color=c.s["text"])
        y += p["lab_h"]
        mark, small = [], []
        if p["st_h"]:
            y += 0.22
            if p["stat"]:
                mark = _chevron(c, x + d / 2, y + row / 2, d, k["trend"], k["good"], name=f"KPI {i + 1} Trend")
                word = _status(k, words)
                small.append(_t(c, x + d + 0.12, y, _w1(word, "body_semibold", s_pt) + 0.1, row, word,
                                name=f"KPI {i + 1} Status", pt=s_pt, role="body_semibold", max_lines=1, autofit=False,
                                anchor="ctr", color=c.s["text"] if k["good"] is not False else c.s["text"]))
            if p["targ"]:
                tt = f'{words["target"]} {k["target"]}'
                tw_ = _w1(tt, "body", s_pt) + 0.1
                if p["inline"] and p["stat"]:
                    small.append(_t(c, x + iw - tw_, y, tw_, row, tt, name=f"KPI {i + 1} Target", pt=s_pt, align="r",
                                    color=c.s["text_secondary"], max_lines=1, autofit=False, anchor="ctr"))
                else:
                    ty = y + (row + 0.04 if p["stat"] else 0.0)
                    small.append(_t(c, x, ty, tw_, _lh(1, "body", s_pt) + 0.04, tt, name=f"KPI {i + 1} Target", pt=s_pt,
                                    color=c.s["text_secondary"], max_lines=1, autofit=False))
            y += p["st_h"]
        note = None
        if p["notes"]:
            y += 0.14
            note = _t(c, x, y, iw, p["note_h"] + 0.04, k["note"], name=f"KPI {i + 1} Note", pt=p["n_pt"],
                      color=c.s["text_secondary"])
            y += p["note_h"]
        spark = None
        if p["spark"]:
            y += 0.22
            spark = _spark(c, k["spark"], x, y, iw, p["sp_h"], name=f"KPI {i + 1} Spark")
        made.append((value, label, mark, small, note, spark))

    # ---- motion: the band draws, then the values land left to right, each with its label and its chevron
    m.add(top, "wipe", "after", direction="left", dur=600, level="subtle")
    m.add(foot, "wipe", "with", direction="left", delay=120, dur=600)
    for j, e in enumerate(divs):
        m.add(e, "wipe", "with", direction="top", delay=200 + j * 60, dur=420)
    for i, (value, label, mark, small, note, spark) in enumerate(made):
        trig = "with" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 300 + i * 200 if trig == "with" else 0
        m.add(value, "zoom_fade", trig, delay=dl, dur=560, scale_from=0.85, level="subtle")
        m.add(label, "fade", "with", delay=dl + 160, dur=380, level="subtle")
        for e in mark:
            m.add(e, "zoom_fade", "with", delay=dl + 300, dur=340, scale_from=0.4, level="subtle")
        for e in small:
            m.add(e, "fade", "with", delay=dl + 340, dur=340)
        m.add(note, "fade", "with", delay=dl + 400, dur=340)
    for i, (value, label, mark, small, note, spark) in enumerate([x for x in made if x[5]]):
        area, line, dot = spark
        m.add(line, "wipe", "after" if i == 0 else "with", direction="left", delay=i * 140, dur=800, level="subtle")
        m.add(area, "fade", "with", delay=i * 140 + 250, dur=600)
        m.add(dot, "zoom_fade", "with", delay=i * 140 + 700, dur=320, scale_from=0.3, level="subtle")
        living.halo(c, m, dot, pad=0.05, delay=i * 140 + 1000)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== retro: arrow
_RETRO = (("went_well", "Went well", "Went Well"), ("to_improve", "To improve", "To Improve"), ("next", "Next", "Next"))
ARROW_LADDER = ((22, 24, 0.78), (21, 23, 0.74), (20, 22, 0.7), (19, 21, 0.66), (18, 20, 0.64), (17, 20, 0.62),
                (16, 19, 0.6), (15, 18, 0.58), (14.5, 18, 0.56), (14, 17, 0.56), (13.5, 17, 0.54), (13, 16, 0.54))
ARROW_GAP = 0.08                       # the cut between two stretches of the arrow


def _retro_groups(spec: dict) -> list[tuple]:
    labels = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    out = []
    for key, default, name in _RETRO:
        raw = spec.get(key)
        items = [str(x) for x in raw if str(x).strip()] if isinstance(raw, (list, tuple)) else ([str(raw)] if raw else [])
        if key == "next" and not items:
            continue
        out.append((key, str(labels.get(key) or default), name, items))
    return out


def _retro_mark(c, key: str, cx: float, cy: float, d: float, *, name: str, ink: str | None = None,
                container: int | None = None) -> list:
    """A group's mark, drawn from the Ring: filled for what went well, open with a gap for what to improve, opened by
    an arrow for what comes next."""
    lit = ink or _lit(c)
    if key == "went_well":
        ring = c.ring(cx, cy, d, name=name, color=lit, thickness=0.13, role="diagram")[0]
        core = c.shape("ellipse", cx - d * 0.23, cy - d * 0.23, d * 0.46, d * 0.46, name=f"{name} Core", role="diagram",
                       fill=lit, overlap_ok=True, container=ring.id, line_raw=NOLINE)
        ring.container = container
        return [ring, core]
    if key == "to_improve":
        el = c.arc(cx, cy, d, 335, 275, name=name, color=lit, thickness=0.13)
        el.container = container
        return [el]
    ring = c.arc(cx, cy, d, 38, 322, name=name, color=lit, thickness=0.13)
    ring.container = container
    arrow = c.shape("rightArrow", cx - d * 0.14, cy - d * 0.2, d * 0.8, d * 0.4, name=f"{name} Arrow", role="diagram",
                    fill=lit, adj={"adj1": 34000, "adj2": 62000}, overlap_ok=True, container=ring.id, line_raw=NOLINE)
    return [ring, arrow]


def _item_mark(c, key: str, cx: float, cy: float, d: float, *, name: str):
    """The small mark on a note: the group's mark again at reading size (a disc, an open Ring, a chevron)."""
    lit = _lit(c)
    if key == "went_well":
        return c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=c.s["text_secondary"],
                       overlap_ok=True)
    if key == "to_improve":
        return c.ring(cx, cy, d, name=name, color=lit, thickness=0.22, role="diagram")[0]
    return c.shape("chevron", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=lit, adj={"adj": 55000},
                   overlap_ok=True, line_raw=NOLINE)


def _arrow_plan(spec: dict):
    groups = _retro_groups(spec)
    if len(groups) != 3 or any(not 1 <= len(g[3]) <= 5 for g in groups):
        return None                                               # past, present and ahead: the arrow needs all three
    for key, _, _ in _RETRO:
        raw = spec.get(key)
        if isinstance(raw, (list, tuple)) and len(raw) != len([x for x in raw if str(x).strip()]):
            return None
    room = _floor(spec) - TOP
    sw = (CW - 2 * ARROW_GAP) / 3
    for pt, hp, bh in ARROW_LADDER:
        md = max(0.14, min(0.2, pt * 0.0105))
        hd = bh * 0.5                                             # the group's mark on the arrow
        head = bh * 0.62                                          # the arrowhead's depth
        lab_w = max(_w1(g[1], "headline", hp) for g in groups) + 0.06
        if 0.26 + hd + 0.14 + lab_w > sw - head - 0.1:
            continue
        tw = sw - 0.26 - md - 0.16 - 0.12
        ok, cols = True, []
        for g in groups:
            ls = [_nl(t, "body", pt, tw) for t in g[3]]
            ok = ok and max(ls) <= 3 and not any(_broken(t, "body", pt, tw) for t in g[3])
            cols.append([_lh(k, "body", pt) for k in ls])
        if not ok:
            continue
        # one row pitch in all three stretches: the i-th notes stand level, each row as tall as its tallest note (a
        # note measured a line longer than it set left a gap in one column only)
        most = max(len(hs) for hs in cols)
        rows = [max(hs[i] for hs in cols if i < len(hs)) for i in range(most)]
        for ng in (0.22, 0.16):
            col_h = sum(rows) + ng * (most - 1)
            need = bh + 0.36 + col_h
            if need <= room:
                return {"groups": groups, "room": room, "sw": sw, "pt": pt, "hp": hp, "bh": bh, "md": md, "hd": hd,
                        "head": head, "tw": tw, "cols": cols, "rows": rows, "ng": ng, "col_h": col_h, "need": need}
    return None


@form("retro", "arrow", original="columns", fits=lambda s: _arrow_plan(s) is not None)
def retro_arrow(spec: dict, ctx: Ctx):
    """One long arrow across the slide in three stretches: what went well behind it (quiet), what to improve at the
    present (lit) and what comes next at the arrowhead (drawn, not yet travelled); each stretch's notes hang under
    it. For a look back that has to end on what happens next."""
    from .signature import feature_panel
    p = _arrow_plan(spec)
    if p is None:
        return hand_back("retro", spec, ctx, "retro 'arrow' needs what went well, what to improve and what comes next, "
                         "1-5 short notes each; drawn as columns")
    rec, c, m = _open("retro", spec, ctx, "arrow")
    groups, sw, pt, hp, bh, md, hd = (p[k] for k in ("groups", "sw", "pt", "hp", "bh", "md", "hd"))
    lit = _lit(c)
    slack = max(0.0, p["room"] - p["need"])
    most = max(len(g[3]) for g in groups)
    ng = p["ng"] + (min(0.22, slack * 0.35 / (most - 1)) if most > 1 else 0.0)
    drop = 0.36 + min(0.24, slack * 0.2)
    col_h = sum(p["rows"]) + ng * (most - 1)
    total = bh + drop + col_h
    y0 = TOP + max(0.0, (p["room"] - total) / 2 - 0.1)
    muted = c.s["text_muted"]
    stretches = []
    for j, (key, label, name, items) in enumerate(groups):
        x = L + j * (sw + ARROW_GAP)
        if key == "went_well":
            # the stretch already travelled: grey warming to green toward the present, so it reads as done rather
            # than switched off (a flat grey looked disabled)
            band = c.shape("roundRect", x, y0, sw, bh, name=f"{name} Stretch", role="diagram", overlap_ok=False,
                           adj=_round(sw, bh, c.radius(0.08)), line_raw=_edge(lit, 45 if c.dark else 55), effects_raw="",
                           fill_raw=fx.linear([(muted, 0, 26 if c.dark else 20), (lit, 100, 24 if c.dark else 28)], 0))
            ink, mk_ink = c.s["text"], c.s["text_secondary"]
        elif key == "to_improve":
            band = feature_panel(c, x, y0, sw, bh, name=f"{name} Stretch", radius=0.08)
            ink, mk_ink = WHITE, WHITE
        else:
            band = c.shape("homePlate", x, y0, sw, bh, name=f"{name} Stretch", role="diagram", overlap_ok=False,
                           adj={"adj": int(p["head"] / bh * 100000)}, effects_raw="",
                           fill_raw=fx.linear([(lit, 0, 12 if c.dark else 8), (lit, 100, 4 if c.dark else 3)], 0),
                           line_raw=_edge(lit, 85, 1.25, "dash"))
            ink, mk_ink = c.accent_text, None
        mark = _retro_mark(c, key, x + 0.26 + hd / 2, y0 + bh / 2, hd, name=f"{name} Mark", ink=mk_ink, container=band.id)
        head = c.text(x + 0.26 + hd + 0.14, y0 + 0.04, sw - 0.26 - hd - 0.14 - p["head"] * (key == "next") - 0.06, bh - 0.08,
                      label, name=f"{name} Label", size=hp, min_size=hp, font_role="headline", color=ink, anchor="ctr",
                      max_lines=1, line_spacing=1.0, autofit=False, balance=False, container=band.id)
        # the notes hang from the stretch on a thin stem that ends at the last of them
        nx = x + 0.26
        y = y0 + bh + drop
        flh = _lh(1, "body", pt)
        notes = []
        ys = []
        for i, t in enumerate(items):
            h = p["cols"][j][i]
            cy = y + flh / 2
            ys.append(cy)
            mk = _item_mark(c, key, nx + md / 2, cy, md, name=f"{name} Note {i + 1} Mark")
            tx = _t(c, nx + md + 0.16, y, p["tw"], h + 0.05, t, name=f"{name} Note {i + 1}", pt=pt,
                    color=c.s["text_secondary"] if key == "went_well" else c.s["text"])
            notes.append((mk, tx))
            y += p["rows"][i] + ng
        tone = lit if key != "went_well" else muted
        stem = c.shape("rect", nx + md / 2 - 0.01, y0 + bh, 0.02, ys[-1] - (y0 + bh), name=f"{name} Stem", role="decor",
                       overlap_ok=True, line_raw=NOLINE,
                       fill_raw=fx.linear([(tone, 0, 70 if key != "went_well" else 55), (tone, 100, 25)], 90))
        stretches.append((band, mark, head, stem, notes, key))

    # ---- motion: the arrow draws left to right, stretch by stretch; then each stretch's notes drop under it
    for j, (band, mark, head, stem, notes, key) in enumerate(stretches):
        trig = "after" if j == 0 else "with"
        m.add(band, "wipe", trig, direction="left", delay=j * 380, dur=520, level="subtle")
        for e in mark:
            m.add(e, "zoom_fade", "with", delay=j * 380 + 300, dur=360, scale_from=0.5)
        m.add(head, "fade", "with", delay=j * 380 + 320, dur=380, level="subtle")
    for j, (band, mark, head, stem, notes, key) in enumerate(stretches):
        trig = m.step if j == 0 or ctx.trigger == "click" else "with"
        dl = 0 if trig != "with" else j * 260
        m.add(stem, "wipe", trig, direction="top", delay=dl, dur=500)
        for i, (mk, tx) in enumerate(notes):
            m.add(mk, "zoom_fade", "with", delay=dl + 160 + i * 110, dur=320, scale_from=0.4)
            m.add(tx, "fade", "with", delay=dl + 180 + i * 110, dur=380, level="subtle")
    # (2.0 review: a blade of light resting on the present stretch read as a hard stripe, a render fault; the lit
    # panel carries the present on its own)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== waterfall: sum
def _decimals(v: float) -> int:
    return 0 if float(v).is_integer() else min(2, len(f"{abs(v):.6f}".rstrip("0").split(".")[1]))


def _bridge(spec: dict):
    """The bridge as numbers: start, deltas, the running totals and how a value is written."""
    st = spec.get("start") if isinstance(spec.get("start"), dict) else {}
    sv = _num(st.get("value"))
    deltas = [{"label": str(d.get("label") or ""), "value": _num(d.get("value")), "bad": bool(d.get("bad"))}
              for d in (spec.get("deltas") or []) if isinstance(d, dict) and _num(d.get("value")) is not None]
    if sv is None or not deltas:
        return None
    end = spec.get("end") if isinstance(spec.get("end"), dict) else {}
    unit = spec.get("unit") if isinstance(spec.get("unit"), dict) else {}
    pre, suf = str(unit.get("prefix") or ""), str(unit.get("suffix") or "").strip()
    word = bool(suf) and suf[0].isalpha() and len(suf) > 2
    dec = max(_decimals(v) for v in [sv] + [d["value"] for d in deltas])
    run = [sv]
    for d in deltas:
        run.append(round(run[-1] + d["value"], 6))

    def fmt(v: float) -> str:
        """A figure as the sum sets it: no sign (the operator before it is the sign), the unit's marks on it and a
        unit that is a word left off (it is said once, beside the totals)."""
        return f"{'−' if v < 0 else ''}{pre}{abs(v):,.{dec}f}{'' if word else suf}"
    def parts(v: float) -> tuple[str, str, str]:
        """A figure in three pieces: the unit's mark before it, the number, the mark after it (a word unit is left
        off, said once by the total)."""
        return pre, f"{'−' if v < 0 else ''}{abs(v):,.{dec}f}", "" if word else suf
    return {"start": str(st.get("label") or ""), "sv": sv, "deltas": deltas, "end": str(end.get("label") or "Total"),
            "run": run, "fmt": fmt, "parts": parts, "word": suf if word else ""}


SUM_SIZES = {4: 96, 5: 80, 6: 68, 7: 58, 8: 50}      # the numerals' largest size, by how many the sum has


def _mark_pt(v: float) -> float:
    """The size of a unit's mark ($, M, %) beside a numeral: half the numeral, never under 14pt."""
    return max(14.0, round(v * 0.5))
SUM_PX, SUM_PY = 0.3, 0.32                           # the sheet's padding
PLATE_PX = 0.28                                       # the end plate's padding round its figure
PLATE_OUT = 0.14                                      # how far the plate stands above and below the sheet


def _sum_plan(spec: dict):
    b = _bridge(spec)
    if b is None or not 2 <= len(b["deltas"]) <= 6 or len(b["deltas"]) != len(spec.get("deltas") or []):
        return None
    if not b["start"] or any(not d["label"] for d in b["deltas"]):
        return None                                               # every figure needs its name under it
    k = len(b["deltas"]) + 2
    room = _floor(spec) - TOP
    note = str(spec.get("note") or "").strip()
    note_h = 0.0
    if note:
        if _nl(note, "body", 14, CW) > 2:
            return None
        note_h = _h(note, "body", 14, CW) + 0.2
    parts, run = b["parts"], b["run"]
    figs = [parts(b["sv"])] + [parts(abs(d["value"])) for d in b["deltas"]] + [parts(run[-1])]

    def fig_w(f, v):
        """A figure's width: the number at its size, the unit's marks at half of it."""
        mp = _mark_pt(v)
        return (_w1(f[0], "headline", mp) + 0.02 if f[0] else 0.0) + _w1(f[1], "headline", v) + \
            (_w1(f[2], "headline", mp) + 0.02 if f[2] else 0.0)
    labels = [b["start"]] + [d["label"] for d in b["deltas"]] + [b["end"]]
    # the largest size at which the figures, their signs and the word after the total share one row
    for v_pt in range(SUM_SIZES[k], 27, -2):
        op_pt = round(v_pt * 0.6)
        ow = max(0.36, max(_w1(s, "headline", op_pt) for s in "+−=") + 0.14)      # a sign's slot
        u_pt = max(14, round(v_pt * 0.26))
        uw = (_w1(b["word"], "body_semibold", u_pt) + 0.12) if b["word"] else 0.0
        cw = (CW - 2 * SUM_PX - 2 * PLATE_PX - uw - (k - 1) * ow) / k
        if cw < 0.8 or max(fig_w(f, v_pt) for f in figs) > cw - 0.06:
            continue
        widths = [cw] * (k - 1) + [cw + uw]
        for l_pt in (17, 16, 15, 14, 13.5, 13, 12.5, 12):
            ln = max(_nl(t, "body_semibold", l_pt, w - 0.04) for t, w in zip(labels, widths))
            if ln <= 3 and not any(_broken(t, "body_semibold", l_pt, w - 0.04) for t, w in zip(labels, widths)):
                break
        else:
            continue
        vh = _lh(1, "headline", v_pt, 0.9)
        lab_h = _lh(ln, "body_semibold", l_pt, 1.1)
        bar = 0.1
        H = 2 * SUM_PY + vh + 0.16 + bar + 0.2 + lab_h
        if H + 2 * PLATE_OUT + 0.18 + note_h <= room:
            return {"b": b, "k": k, "room": room, "note": note, "note_h": note_h, "figs": figs, "labels": labels,
                    "ow": ow, "op_pt": op_pt, "cw": cw, "uw": uw, "u_pt": u_pt, "v_pt": v_pt, "l_pt": l_pt, "ln": ln,
                    "vh": vh, "lab_h": lab_h, "bar": bar, "H": H}
    return None


@form("waterfall", "sum", original="bridge", fits=lambda s: _sum_plan(s) is not None)
def waterfall_sum(spec: dict, ctx: Ctx):
    """The bridge as arithmetic: the start, each change and the end set as large numerals in one row with plus, minus
    and equals signs set as type between them, a thin bar under each figure in proportion to it and its name under
    that. The end stands on the one lit plate. For a bridge the room should be able to add up."""
    from .signature import feature_panel
    p = _sum_plan(spec)
    if p is None:
        return hand_back("waterfall", spec, ctx, "waterfall 'sum' holds 2-6 named steps whose figures and names fit one "
                         "row; drawn as the bridge")
    rec, c, m = _open("waterfall", spec, ctx, "sum")
    b, k, cw, ow, v_pt, vh, uw = (p[x] for x in ("b", "k", "cw", "ow", "v_pt", "vh", "uw"))
    run = b["run"]
    lit = _lit(c)
    H = p["H"]
    block = H + 2 * PLATE_OUT + (0.18 + p["note_h"] if p["note"] else 0.0)
    y0 = TOP + PLATE_OUT + max(0.0, (p["room"] - block) / 2 - 0.06)
    sheet_w = 2 * SUM_PX + (k - 1) * cw + (k - 2) * ow
    px0 = L + sheet_w + ow                                        # where the end plate starts
    sheet = c.panel(L, y0, sheet_w, H, name="Sum Sheet")
    plate = feature_panel(c, px0, y0 - PLATE_OUT, R - px0, H + 2 * PLATE_OUT, name="End Plate")
    sid, pid = sheet.id, plate.id
    vals = [abs(b["sv"])] + [abs(d["value"]) for d in b["deltas"]] + [abs(run[-1])]
    top = max(vals) or 1.0
    vy = y0 + SUM_PY
    base = vy + vh - DESC * v_pt / 72                             # the figures' baseline
    by = vy + vh + 0.16
    ly = by + p["bar"] + 0.2
    op_pt = p["op_pt"]
    oh = _lh(1, "headline", op_pt, 1.0) + 0.1
    axis = base - textfit.cap_height_pt("headline", v_pt) / 72 / 2  # the signs sit on the figures' middle
    muted = c.s["text_muted"]
    made = []
    for j in range(k):
        last, first = j == k - 1, j == 0
        x = px0 + PLATE_PX if last else L + SUM_PX + j * (cw + ow)
        on = pid if last else sid
        d = None if (first or last) else b["deltas"][j - 1]
        op = None
        if j:
            sign = "=" if last else ("+" if d["value"] >= 0 else "−")
            ox = px0 - ow if last else x - ow
            op = c.text(ox, axis - oh / 2, ow, oh, sign, name=f"Sign {j}", size=op_pt, min_size=op_pt,
                        font_role="headline", color=c.s["text_secondary"], align="ctr", anchor="ctr", max_lines=1,
                        line_spacing=1.0, autofit=False, balance=False, container=None if last else sid)
        ink = WHITE if last else (c.s["text"] if first or d["value"] >= 0 else c.s["text_secondary"])
        pre, core, suf = p["figs"][j]
        nm = "End" if last else "Start" if first else f"Step {j}"
        mp = _mark_pt(v_pt)
        mh = _lh(1, "headline", mp, 0.9)
        my = base + DESC * mp / 72 - mh                       # the marks share the numeral's baseline
        fx0 = x
        marks = []
        if pre:
            pw = _w1(pre, "headline", mp)
            marks.append(c.text(fx0, my, pw + 0.02, mh + 0.02, pre, name=f"{nm} Unit Mark", size=mp, min_size=mp,
                                font_role="headline", color=ink, line_spacing=0.9, max_lines=1, autofit=False,
                                balance=False, container=on))
            fx0 += pw + 0.02
        fw = _w1(core, "headline", v_pt)
        fig = c.text(fx0, vy, fw + 0.03, vh + 0.02, core, name=f"{nm} Value", size=v_pt, min_size=v_pt, font_role="headline",
                     color=ink, number=bool(first or (d and d["value"] >= 0)), line_spacing=0.9, max_lines=1,
                     autofit=False, balance=False, container=on)               # the end stays white on its plate
        fig.meta["tabular"] = True
        if suf:
            marks.append(c.text(fx0 + fw + 0.03, my, _w1(suf, "headline", mp) + 0.06, mh + 0.02, suf, name=f"{nm} Unit",
                                size=mp, min_size=mp, font_role="headline", color=ink, line_spacing=0.9, max_lines=1,
                                autofit=False, balance=False, container=on))
        fw = fx0 + fw - x
        unit = None
        if last and b["word"]:
            u_pt = p["u_pt"]
            uh = _lh(1, "body_semibold", u_pt, 1.0)
            unit = _t(c, x + fw + 0.08, base + DESC * u_pt / 72 - uh, uw, uh, b["word"], name="End Unit", pt=u_pt,
                      role="body_semibold", ls=1.0, color=WHITE, max_lines=1, autofit=False, container=on,
                      tabular=False)
        bw = max(0.08, (cw - 0.1) * vals[j] / top)
        if last:
            col = c.s["accent"] if c.dark else WHITE
            bar = c.shape("roundRect", x, by, bw, p["bar"], name="End Bar", role="diagram", overlap_ok=True,
                          adj={"adj": 50000}, fill_raw=fx.linear([(col, 0, 70), (col, 100, None)], 0), line_raw=NOLINE,
                          effects_raw="", container=pid)
        elif first:
            bar = c.shape("roundRect", x, by, bw, p["bar"], name="Start Bar", role="diagram", overlap_ok=True,
                          adj={"adj": 50000}, fill_raw=fx.shade_fill(c.s["brand"]), line_raw=NOLINE, effects_raw="",
                          container=sid)
        else:
            fall = d["value"] < 0 and not d["bad"]
            col = c.s["risk"] if d["bad"] else lit if d["value"] >= 0 else muted
            bar = c.shape("roundRect", x, by, bw, p["bar"], name=f"Step {j} Bar", role="diagram", overlap_ok=True,
                          adj={"adj": 50000}, line_raw=NOLINE, effects_raw="", container=sid,
                          fill_raw=fx.linear([(col, 0, 45 if fall else 60), (col, 100, 80 if fall else None)], 0))
        flag = None
        if d is not None and d["bad"]:
            fd = 0.16
            fx_ = x + bw + 0.1 if bw + 0.32 <= cw else x + cw - fd
            flag = c.ring(fx_ + fd / 2, by + p["bar"] / 2, fd, name=f"Step {j} Flag", color=c.s["risk"], thickness=0.2,
                          role="diagram")[0]
            flag.container = sid
        lw = (cw + uw if last else cw) - 0.04
        lab = _t(c, x, ly, lw, p["lab_h"] + 0.05, p["labels"][j],
                 name="End Label" if last else "Start Label" if first else f"Step {j} Label", pt=p["l_pt"],
                 role="body_semibold", ls=1.1, container=on, tabular=False,
                 color=WHITE if last else c.s["text"] if first else c.s["text_secondary"])
        made.append((op, fig, unit, bar, flag, lab, marks))
    note = _t(c, L, y0 + H + PLATE_OUT + 0.18, CW, p["note_h"] - 0.14, p["note"], name="Sum Note", pt=14,
              color=c.s["text_secondary"], tabular=False) if p["note"] else None

    # ---- motion: the sum reads out left to right, sign by figure; the end lands last on its plate and keeps a halo
    m.add(sheet, "float_up", "after", dur=520, offset=0.02, level="subtle")
    for j, (op, fig, unit, bar, flag, lab, marks) in enumerate(made):
        last = j == k - 1
        if last:
            m.add(plate, "zoom_fade", m.step, dur=560, scale_from=0.96, level="subtle")
            m.add(op, "fade", "with", delay=0, dur=360, level="subtle")
            trig, dl = "with", 200
        else:
            trig = "with" if j == 0 else (m.step if ctx.trigger == "click" else "after")
            dl = 160 if j == 0 else 0
            m.add(op, "fade", trig, delay=dl, dur=300, level="subtle")
            trig, dl = "with", dl + 120
        m.add(fig, "zoom_fade" if last else "fade", trig, delay=dl, dur=460, scale_from=0.85, level="subtle")
        m.add(unit, "fade", "with", delay=dl + 80, dur=360)
        for e in marks:
            m.add(e, "fade", "with", delay=dl + 60, dur=360, level="subtle")
        m.add(bar, "wipe", "with", direction="left", delay=dl + 160, dur=420, level="subtle")
        m.add(flag, "zoom_fade", "with", delay=dl + 300, dur=300, scale_from=0.4)
        m.add(lab, "fade", "with", delay=dl + 200, dur=360, level="subtle")
    m.add(note, "fade", "after", dur=400)
    living.halo(c, m, plate, prst="roundRect", adj=_round(plate.w + 0.14, plate.h + 0.14, c.radius() + 0.07), pad=0.07,
                delay=900)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_SRC = "Sample content for the form check"

_BAR_MIN = {"headline": "The pilot met *two of its three* goals",
            "criteria": [{"text": "Every pilot site live on its planned night", "state": "met"},
                         {"text": "Remote staff off the old VPN", "state": "met"},
                         {"text": "Guest Wi-Fi on the new policy", "state": "partial", "note": "Two sites left"}]}
_BAR_MID = {"headline": "Security is *met today* on five of seven requirements", "kicker": "RFP section 4",
            "criteria": [{"text": "Single policy for sites and remote users", "state": "met", "note": "One rule base"},
                         {"text": "Inline inspection of TLS traffic", "state": "met"},
                         {"text": "Logs kept for twelve months", "state": "met"},
                         {"text": "Private access without a VPN client", "state": "met"},
                         {"text": "Threat prevention at every PoP", "state": "met"},
                         {"text": "Data controls for the main SaaS apps", "state": "partial", "note": "Two apps in phase two"},
                         {"text": "On-premises log collector", "state": "open", "note": "Proposed as a cloud export"}]}
_BAR_MAX = {"headline": "Seven of nine requirements are *compliant on day one*", "kicker": "Compliance summary",
            "labels": {"met": "Compliant", "partial": "Partial", "open": "Roadmap"},
            "criteria": [{"text": "Every branch reaches its PoP over two links", "state": "met"},
                         {"text": "One policy for users, sites and workloads", "state": "met"},
                         {"text": "Threat prevention on all traffic, east to west", "state": "met"},
                         {"text": "Remote users reach private apps with no VPN", "state": "met"},
                         {"text": "Change windows cut to one a quarter", "state": "met"},
                         {"text": "Security events kept searchable for a year", "state": "met"},
                         {"text": "A named engineer for the first ninety days", "state": "met"},
                         {"text": "Data controls for the six named SaaS apps", "state": "partial",
                          "note": "Four at go-live, two later"},
                         {"text": "Local breakout in two regulated countries", "state": "open",
                          "note": "Waiting on a legal decision"},
                         {"text": "Support for the old proxy chain", "state": "na", "note": "Retired by the customer"}],
            "source": _SRC}
# an RFP answer that lists only its exceptions: the bar draws the 42 not listed as one lit run, then the four
_BAR_TOTAL = {"headline": "We meet *42 of the 46* requirements in full, and these four in part or later",
              "kicker": "RFP compliance", "total": 46,
              "criteria": [{"text": "Data controls for the six named SaaS apps", "state": "partial",
                            "note": "Four at go-live, two later"},
                           {"text": "Logs held on site for seven years", "state": "partial", "note": "Kept in a cloud archive"},
                           {"text": "Local breakout in two regulated countries", "state": "open",
                            "note": "Waiting on a legal decision"},
                           {"text": "Support for the old proxy chain", "state": "open", "note": "Planned for next year"}],
              "source": _SRC}

_CUT_MIN ={"headline": "The pilot covers *two things*, and only two",
            "in_scope": ["Three branch sites move onto the new network", "Remote access for the finance team"],
            "out_of_scope": ["The data centres stay as they are"]}
_CUT_MID = {"headline": "What this proposal *covers*", "kicker": "Scope of work",
            "in_scope": ["Forty branch sites onto one network", "Remote access for 2,000 users",
                         "Firewall and web policy rebuilt in the console", "Training for the network team",
                         "Ninety days of hands-on support after cutover"],
            "out_of_scope": ["Replacing the store Wi-Fi", "The two warehouses, in phase two", "Changes to the ERP system"],
            "assumptions": ["Circuits at every site are ordered by the customer", "One change window a week is available"]}
_CUT_MAX = {"headline": "Where the first phase stops, *agreed before we start*", "kicker": "Statement of work",
            "in_scope": ["All 64 stores and both offices", "Remote access for every employee",
                         "One policy for every site and user", "Data controls for four SaaS apps",
                         "Monitoring of every last-mile link", "Two training days for both teams",
                         "A named engineer for ninety days"],
            "out_of_scope": ["Store Wi-Fi and its access points", "The warehouse scanner network",
                             "Moving apps to the cloud", "Replacing the identity provider", "The payment terminals",
                             "The old proxy after cutover"],
            "assumptions": ["A second circuit is installed at every store", "A two-hour window per store on weeknights",
                            "The identity provider is reachable from the console", "Store managers are told a week ahead"],
            "source": _SRC}

_CARDS_MIN = {"headline": "What could *slow the rollout*",
              "risks": [{"title": "Circuits arrive late at rural stores", "likelihood": "high", "impact": "medium"},
                        {"title": "Store staff miss the cutover window", "likelihood": "medium", "impact": "low"},
                        {"title": "An old firewall rule hides a dependency", "likelihood": "low", "impact": "high"}]}
_CARDS_MID = {"headline": "What could hold up the rollout, and *what holds each risk down*", "kicker": "Delivery risks",
              "risks": [{"title": "Circuits arrive late at rural stores", "likelihood": "high", "impact": "medium",
                         "mitigation": "5G carries them until the fibre is in"},
                        {"title": "A legacy rule hides an app dependency", "likelihood": "medium", "impact": "high",
                         "mitigation": "Traffic review before every wave"},
                        {"title": "Users ignore the client prompt", "likelihood": "medium", "impact": "medium",
                         "mitigation": "Pushed by device management"},
                        {"title": "Holiday freeze moves wave four", "likelihood": "high", "impact": "low",
                         "mitigation": "No waves planned in December"},
                        {"title": "Auditors ask for in-country logs", "likelihood": "low", "impact": "medium",
                         "mitigation": "Nightly export to your own storage"},
                        {"title": "Key staff pulled onto the ERP work", "likelihood": "medium", "impact": "medium"}]}
_CARDS_MAX = {"headline": "What could move the go-live date, and the owner of each risk",
              "kicker": "Risk register",
              "risks": [{"title": "Second circuits arrive late at rural stores", "likelihood": "high", "impact": "high",
                         "mitigation": "Stores go live on 5G and move to fibre when it lands, with no second visit",
                         "owner": "Network team"},
                        {"title": "A legacy firewall rule hides an app dependency", "likelihood": "medium",
                         "impact": "high",
                         "mitigation": "Two weeks of traffic review before each wave, with app owners in the room",
                         "owner": "Cato engineer"},
                        {"title": "Holiday change freeze pushes wave four into spring", "likelihood": "high",
                         "impact": "low", "mitigation": "No waves planned between December and mid January",
                         "owner": "Programme lead"},
                        {"title": "Auditors ask for logs kept inside the country", "likelihood": "low",
                         "impact": "high"}],
              "note": "Scores are reviewed at every steering meeting, and the register goes to the auditors each quarter.",
              "source": _SRC}

_ROLES_MIN = {"headline": "Who does what *in the pilot*", "roles": ["Customer", "Cato"],
              "tasks": [{"title": "Order the circuits", "roles": {"Customer": "A", "Cato": "C"}},
                        {"title": "Write the first policy", "roles": {"Customer": "A", "Cato": "R"}},
                        {"title": "Run the cutover nights", "roles": {"Customer": "I", "Cato": "R"}}]}
_ROLES_MID = {"headline": "One owner for every task in the rollout", "kicker": "Roles and responsibilities",
              "roles": ["Customer IT", "Cato", "Partner", "Store managers"],
              "tasks": [{"title": "Order the circuits", "roles": {"Customer IT": "A", "Partner": "R", "Cato": "I"}},
                        {"title": "Design the network and policy", "roles": {"Customer IT": "A", "Cato": "R", "Partner": "C"}},
                        {"title": "Ship and fit the sockets", "roles": {"Partner": "R", "Customer IT": "A",
                                                                       "Store managers": "I"}},
                        {"title": "Run each cutover night", "roles": {"Partner": "R", "Cato": "C", "Customer IT": "A",
                                                                      "Store managers": "I"}},
                        {"title": "Train the network team", "roles": {"Cato": "R", "Customer IT": "A"}},
                        {"title": "Sign off each wave", "roles": {"Customer IT": "A", "Cato": "C", "Partner": "C",
                                                                  "Store managers": "C"}}]}
_ROLES_MAX = {"headline": "Roles for the whole programme, *agreed at the kickoff workshop*", "kicker": "RACI",
              "roles": ["Network team", "Security team", "Cato delivery", "Partner"],
              "tasks": [{"title": "Install the second circuits", "roles": {"Network team": "A", "Partner": "R"}},
                        {"title": "Design the first policy", "roles": {"Security team": "A", "Cato delivery": "R",
                                                                      "Network team": "C"}},
                        {"title": "Review traffic before each wave", "roles": {"Security team": "A/R",
                                                                             "Cato delivery": "C"}},
                        {"title": "Run each cutover night", "roles": {"Partner": "A/R", "Network team": "I"}},
                        {"title": "Train both internal teams", "roles": {"Cato delivery": "A/R", "Security team": "I"}},
                        {"title": "Sign off each wave", "roles": {"Network team": "A", "Security team": "C",
                                                                 "Partner": "I"}}],
              "source": _SRC}

_QC_MIN = {"headline": "Three questions the board *always asks*",
           "questions": [{"q": "What happens if a PoP goes down?",
                          "a": "Each site holds tunnels to two PoPs. Traffic moves to the second in seconds."},
                         {"q": "Do we replace our firewalls on day one?",
                          "a": "No. Each one is switched off on the night its site goes live."},
                         {"q": "How long does a site take?",
                          "a": "Most pass traffic within an hour of the socket being plugged in."}]}
_QC_MID = {"headline": "What buyers ask us *before they sign*", "kicker": "Questions and answers",
           "questions": [{"q": "How long does a site take to go live?",
                          "a": "Most sites are passing traffic within an hour of the socket being plugged in."},
                         {"q": "Where is our traffic inspected?",
                          "a": "At the nearest PoP. Every engine runs there, in one pass, for every flow."},
                         {"q": "Can we keep our current identity provider?",
                          "a": "Yes. Users sign in the way they do today, and groups come across as they are."},
                         {"q": "Who do we call when something breaks?",
                          "a": "Our support team, around the clock. Your named engineer stays with you for the first "
                               "ninety days."}]}
_QC_MAX = {"headline": "The RFP's open questions, *answered plainly*", "kicker": "Clarifications",
           "questions": [{"q": "How many PoPs will our sites use?",
                          "a": "Each site connects to its nearest two. In your regions that is five PoPs."},
                         {"q": "What if a store loses its fibre?",
                          "a": "Traffic moves to the 5G link in seconds and we chase the carrier for you."},
                         {"q": "Is encrypted traffic inspected too?",
                          "a": "Yes, by category. Banking and health sites are left alone by default."},
                         {"q": "Can our auditors get the logs?",
                          "a": "Yes. Logs are kept a year and exported nightly to your own storage."},
                         {"q": "Do remote staff need a VPN?",
                          "a": "No. A light client, or a browser for contractors, gives them only their apps."},
                         {"q": "What does the pilot cost?",
                          "a": "Nothing for sixty days at three sites. You keep the setup if you go ahead."}],
           "source": _SRC}

_STRIP_4 = [{"label": "Sites on the platform", "value": "41", "target": "45", "trend": "up", "good": True},
            {"label": "Service uptime", "value": "99.9%", "target": "99.5%", "trend": "flat", "good": True},
            {"label": "Open tickets", "value": "12", "target": "10", "trend": "down", "good": True},
            {"label": "Days to add a site", "value": "6", "target": "3", "trend": "up", "good": False}]
_STRIP_6 = [{"label": "Sites on the platform", "value": "41", "target": "45", "trend": "up", "good": True,
             "spark": [18, 20, 22, 24, 26, 29, 31, 33, 35, 38, 40, 41], "note": "Four wait on circuits"},
            {"label": "Remote users enrolled", "value": "2,860", "target": "3,000", "trend": "up", "good": True,
             "spark": [900, 1200, 1450, 1700, 1980, 2150, 2300, 2480, 2600, 2710, 2800, 2860],
             "note": "Two teams join in October"},
            {"label": "Service uptime", "value": "99.9%", "target": "99.5%", "trend": "flat", "good": True,
             "spark": [99.93, 99.96, 99.94, 99.95, 99.96, 99.95, 99.97, 99.94, 99.95, 99.96, 99.95, 99.95],
             "note": "No outages this quarter"},
            {"label": "Open support tickets", "value": "12", "target": "10", "trend": "down", "good": True,
             "spark": [44, 40, 37, 31, 29, 27, 22, 21, 19, 15, 14, 12], "note": "Most are policy changes"},
            {"label": "Days to add a site", "value": "6", "target": "3", "trend": "up", "good": False,
             "spark": [3, 3, 3, 4, 4, 4, 5, 4, 5, 5, 6, 6], "note": "Circuit lead times grew"},
            {"label": "Threats blocked a week", "value": "1,340", "target": "1,000", "trend": "up", "good": True,
             "spark": [620, 700, 760, 840, 910, 980, 1040, 1100, 1180, 1250, 1300, 1340],
             "note": "Phishing leads the list"}]
# a closed quarter: `good` says whether each figure met its target ("Target met", "Target missed")
_STRIP_CLOSED = [{"label": "Sites on the platform", "value": "45", "target": "45", "trend": "up", "good": True},
                 {"label": "Service uptime", "value": "99.9%", "target": "99.5%", "trend": "flat", "good": True},
                 {"label": "Open tickets", "value": "9", "target": "10", "trend": "down", "good": True},
                 {"label": "Days to add a site", "value": "6", "target": "3", "trend": "up", "good": False}]

_ARROW_MIN ={"headline": "What the pilot taught us *before wave two*",
              "went_well": ["Every site cut over on its planned night"],
              "to_improve": ["Order the circuits before the hardware ships"],
              "next": ["Order wave two circuits this month"]}
_ARROW_MID = {"headline": "What the first wave of sites taught us", "kicker": "Rollout review",
              "went_well": ["Every site cut over on its planned night", "The help desk took fewer calls than a normal week",
                            "One policy now covers stores and offices"],
              "to_improve": ["Circuits were ordered after the hardware shipped", "Store managers heard about the change late",
                             "Two printers needed rules nobody had listed"],
              "next": ["Order circuits eight weeks ahead", "Brief each region a fortnight before",
                       "Add a device survey to the site checklist"]}
_ARROW_MAX = {"headline": "A year on the platform, looked at honestly by the people who ran it", "kicker": "Annual review",
              "labels": {"went_well": "Worked", "to_improve": "Fell short", "next": "Next quarter"},
              "went_well": ["All 41 sites cut over inside their window", "Fewer help desk calls than a normal week",
                            "One policy covers stores, offices and homes", "New sites come online in days",
                            "Network and security events on one screen"],
              "to_improve": ["Circuits were ordered after the hardware", "Store managers heard about cutovers late",
                             "Two printer models needed unlisted rules", "Runbooks still describe retired firewalls",
                             "Board reports are still built by hand"],
              "next": ["Order every circuit eight weeks ahead", "Brief each region a fortnight before",
                       "Add a device survey to the checklist", "Rewrite the runbooks with operations",
                       "Schedule the board report monthly"],
              "source": _SRC}

_SUM_MIN = {"headline": "The estate shrinks to *nine boxes*",
            "start": {"label": "Boxes today", "value": 52},
            "deltas": [{"label": "Branch firewalls retired", "value": -38}, {"label": "VPN concentrators retired", "value": -5}],
            "end": {"label": "Boxes after"}}
_SUM_MID = {"headline": "Where the network budget goes *after the move*", "kicker": "Annual run rate",
            "start": {"label": "Run rate today", "value": 4.2},
            "deltas": [{"label": "Cato subscription", "value": 1.1}, {"label": "MPLS circuits ended", "value": -1.6},
                       {"label": "Firewall refresh avoided", "value": -0.9}],
            "end": {"label": "Run rate after"}, "unit": {"prefix": "$", "suffix": "M"},
            "note": "Annual figures from the finance model, in millions."}
_SUM_MAX = {"headline": "How the count of connected sites moved over the year, wave by wave", "kicker": "Sites on the platform",
            "start": {"label": "Sites last January", "value": 120},
            "deltas": [{"label": "Pilot sites", "value": 9}, {"label": "Wave one", "value": 34},
                       {"label": "Two firms bought", "value": 22}, {"label": "Stores closed", "value": -14},
                       {"label": "Held back by circuits", "value": -11, "bad": True}, {"label": "Wave two", "value": 28}],
            "end": {"label": "Sites this January"}, "unit": {"suffix": "sites"},
            "note": "Eleven sites wait on circuits and move into the first wave of next year.", "source": _SRC}

SAMPLES = {
    ("criteria", "bar"): [_BAR_MIN, _BAR_MID, _BAR_MAX, _BAR_TOTAL],
    ("scope", "cut"): [_CUT_MIN, _CUT_MID, _CUT_MAX],
    ("risks", "cards"): [_CARDS_MIN, _CARDS_MID, _CARDS_MAX],
    ("raci", "roles"): [_ROLES_MIN, _ROLES_MID, _ROLES_MAX],
    ("faq", "cards"): [_QC_MIN, _QC_MID, _QC_MAX],
    ("kpi", "strip"): [
        {"headline": "Two numbers sum up the pilot", "kpis": [{"label": "Sites live", "value": "9"},
                                                              {"label": "Service uptime", "value": "99.95%"}]},
        {"headline": "The quarter closed ahead on *three of four* measures", "kicker": "Q3 scorecard", "kpis": _STRIP_4},
        {"headline": "The six measures the steering group reviews, with this quarter's targets", "kicker": "Quarterly scorecard",
         "kpis": _STRIP_6, "words": {"good": "On track", "bad": "Behind", "target": "Goal"}, "source": _SRC},
        {"headline": "Q3 closed with *three of four* targets met", "kicker": "Q3 results", "period": "closed",
         "kpis": _STRIP_CLOSED, "source": _SRC},
    ],
    ("retro", "arrow"): [_ARROW_MIN, _ARROW_MID, _ARROW_MAX],
    ("waterfall", "sum"): [_SUM_MIN, _SUM_MID, _SUM_MAX],
}
