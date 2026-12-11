"""Draft plug-in forms for slides about time (2.0, group time2): seven more ways to set six archetypes.

timeline  spine    a vertical spine at the left third, dates set large to its left, events to its right
roadmap   lanes    the milestones sorted into three lanes (done, now, next) around `current`, the current lane lit
          arcs     three horizon arcs rippling out from the lower left, the milestones set on them
gantt     bands    the plan as wide rounded bands on a quiet calendar field, the workstream named over each row
calendar  strip    the month as one long strip of days, the marked days raised as flags above it
maturity  dial     the levels as segments of a half dial, a needle at the current level, a marker at the target
agenda    clock    the items as numbered segments round a Ring at the left, the list at the right keyed by number

Each form plans its layout with one function (`_*_plan`): `fits` asks whether a plan exists, the form draws that
plan, and a form asked for by name with content it cannot hold hands the slide back to the archetype's original.
"""
from __future__ import annotations

import math

from ...core import contrast, mix, tokens
from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import BOTTOM, CW, L, R, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
ON_LIT = "FFFFFF"                   # words on the lit feature panel
FLOOR = 6.36                        # content ends here (the source line is below)
TOP = 2.25                          # and starts here under a headline of up to two lines
MID_X = 13.333 / 2


# ================================================================== shared pieces
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text or "")), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _one_line(text, role: str, pt: float) -> float:
    return textfit.width_pt(plain(str(text or "")), role, pt) / 72


def _lines(text, role: str, pt: float, w: float) -> int:
    return len(textfit.wrap(plain(str(text or "")), role, pt, max(0.2, w) * 72))


def _fits(texts, role: str, pt: float, w: float, lines: int) -> bool:
    """Every text sets at `pt` in `w` within `lines` lines, no word broken."""
    for t in texts:
        if not t:
            continue
        m = textfit.measure(plain(str(t)), role, pt, max(0.2, w) * 72, 1.0)
        if len(m.lines) > lines or m.broken_word:
            return False
    return True


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _done(c) -> str:
    """What is behind us recedes: deep green on a dark slide, light moss on a light one, so the lit step leads."""
    return "006F53" if c.dark else c.s["accent_soft"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _fade(c, x: float, y: float, w: float, h: float, color: str, a0: float, a1: float, *, name: str, down: bool = False):
    """A thin bar of light running from one strength to another (left to right, or downward): never a flat line."""
    return c.shape("rect", x, y, w, h, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear([(color, 0, a0), (color, 100, a1)], 90 if down else 0), line_raw=NOLINE)


def _hairline(c, x: float, y: float, w: float, *, name: str, alpha: int = 55):
    """A rule that fades out at both ends."""
    col = c.s["text_muted"]
    stops = [(col, 0, 0), (col, 15, alpha), (col, 85, alpha), (col, 100, 0)]
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True, fill_raw=fx.linear(stops, 0),
                   line_raw=NOLINE)


def _head_end(spec: dict) -> float:
    """Where the headline ends at the latest, as headline_and_kicker sets it (a chapter eyebrow may add a kicker)."""
    hl = plain(str(spec.get("headline") or ""))
    if not hl:
        return 0.86
    t = tokens()["typography"]
    f = textfit.fit(hl, "headline", 11.0 * 72, 1.2 * 72, t["scale_pt"]["h1"], 26, t["line_spacing"]["headline"], max_lines=2)
    return 0.86 + f.height_pt / 72


def _top(spec: dict) -> float:
    return max(TOP, _head_end(spec) + 0.3)


def _halo_rect(c, m, el, *, delay: int, color: str | None = None):
    """A breathing edge of light round a lit card."""
    r = c.radius()
    adj = {"adj": int(min(50000, (r + 0.07) / max(0.01, min(el.w, el.h) + 0.14) * 100000))}
    return living.halo(c, m, el, prst="roundRect", adj=adj, delay=delay, color=color)


class _Outline:
    """A closed outline in slide inches (lines, quarter-circle corners and arcs) written as one freeform."""

    def __init__(self):
        self.cmds: list = []

    def move(self, p):
        self.cmds.append(("M", p))
        return self

    def line(self, p):
        self.cmds.append(("L", p))
        return self

    def curve(self, c1, c2, p):
        self.cmds.append(("C", c1, c2, p))
        return self

    def corner(self, a, k, b):
        """A rounded corner from a to b whose sharp point would be k (a quarter circle for a square corner)."""
        self.line(a)
        f = 0.5523
        return self.curve((a[0] + (k[0] - a[0]) * f, a[1] + (k[1] - a[1]) * f),
                          (b[0] + (k[0] - b[0]) * f, b[1] + (k[1] - b[1]) * f), b)

    def arc(self, cx, cy, r, a0, a1):
        """A circular arc from angle a0 to a1 (degrees, clockwise from 3 o'clock), joined by a line to where it starts."""
        p = living.arc(cx, cy, r, a0, a1)
        self.cmds.append(("L" if self.cmds else "M", p.start))
        for s in p.segs:
            self.cmds.append(("C",) + tuple(s))
        return self

    def close(self):
        self.cmds.append(("Z",))
        return self

    def bbox(self):
        pts = [q for cmd in self.cmds for q in cmd[1:]]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def xml(self, box=None) -> str:
        from ...core import emu
        x0, y0, x1, y1 = box or self.bbox()
        pt = lambda p: f'<a:pt x="{emu(p[0] - x0)}" y="{emu(p[1] - y0)}"/>'  # noqa: E731
        out = []
        for cmd in self.cmds:
            if cmd[0] == "M":
                out.append(f"<a:moveTo>{pt(cmd[1])}</a:moveTo>")
            elif cmd[0] == "L":
                out.append(f"<a:lnTo>{pt(cmd[1])}</a:lnTo>")
            elif cmd[0] == "C":
                out.append(f"<a:cubicBezTo>{pt(cmd[1])}{pt(cmd[2])}{pt(cmd[3])}</a:cubicBezTo>")
            else:
                out.append("<a:close/>")
        return f'<a:path w="{emu(max(0.01, x1 - x0))}" h="{emu(max(0.01, y1 - y0))}">{"".join(out)}</a:path>'


def _band_fill(c) -> tuple[str, str, str]:
    """(fill, line, resolved colour) of a quiet band of the plan's material: deep pine on a dark slide, a wash of Cato
    Green on a light one. Never flat."""
    if c.dark:
        fill = fx.linear([(c.s["panel"], 0, 96), (c.s["panel"], 100, 78)], 90)
        line = (f'<a:ln w="9525"><a:gradFill><a:gsLst><a:gs pos="0">{fx.tint(c.s["brand"], alpha=70)}</a:gs>'
                f'<a:gs pos="100000">{fx.tint(c.s["brand"], alpha=15)}</a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/>'
                f'</a:gradFill></a:ln>')
        return fill, line, mix(c.bg_hex, c.s["panel"], 0.9)
    fill = fx.linear([(c.s["brand"], 0, 8), (c.s["brand"], 100, 15)], 90)
    line = f'<a:ln w="9525"><a:solidFill>{fx.tint(c.s["brand"], alpha=28)}</a:solidFill></a:ln>'
    return fill, line, mix(c.bg_hex, c.s["brand"], 0.12)


def _events(spec: dict, lo: int, hi: int):
    ev = spec.get("events")
    if spec.get("span") or not isinstance(ev, list) or not lo <= len(ev) <= hi:
        return None                               # an exposure span belongs on the axis, which draws it
    if any(not isinstance(e, dict) or e.get("date") in (None, "") or not str(e.get("title") or "").strip() for e in ev):
        return None
    if 0 < sum(1 for e in ev if e.get("text")) < len(ev):
        return None                               # a line of text under some events and not others leaves holes
    return ev


def _hl_index(items) -> int | None:
    return next((i for i, e in enumerate(items) if isinstance(e, dict) and e.get("highlight")), None)


# ================================================================== timeline: spine
def _spine_plan(spec: dict):
    ev = _events(spec, 3, 6)
    if ev is None:
        return None
    n = len(ev)
    top = _top(spec)
    room = FLOOR - top
    has_text = bool(ev[0].get("text"))
    x_lines = 2 if n <= 4 else 1                       # a line of text each; four or fewer events may take two
    for d_pt, t_pt, x_pt in ((40, 26, 17), (36, 24, 16), (32, 22, 15), (30, 21, 14.5), (28, 20, 14), (26, 19, 13.5),
                             (24, 18, 13), (22, 17, 12.5), (20, 16, 12)):
        dw = max(_one_line(e["date"], "headline", d_pt) for e in ev) + 0.06
        if dw > 3.5:
            continue
        sx = max(L + max(dw, 1.7) + 0.5, 3.9)         # the spine, at the left third; the dates end 0.5in short of it
        tx = sx + 0.55
        tw = R - tx
        if not _fits([e["title"] for e in ev], "headline", t_pt, tw, 1 if n >= 5 else 2):
            continue
        if has_text and not _fits([e["text"] for e in ev], "body", x_pt, tw, x_lines):
            continue
        # the dates, the spine and the text stand as one block centred on the slide, the text column as wide as its
        # longest line; text that needs the full width keeps the spine at the left third
        used = max([_one_line(e["title"], "headline", t_pt) for e in ev] +
                   ([_one_line(e["text"], "body", x_pt) for e in ev] if has_text else []))
        used = min(tw, used + 0.1)
        sx = max(sx, (L + R) / 2 + (0.5 + dw - 0.55 - used) / 2)
        tx = sx + 0.55
        tw = R - tx
        ths = [_h(e["title"], "headline", t_pt, tw, 1.0) for e in ev]
        xhs = [(_h(e["text"], "body", x_pt, tw, 1.15) if has_text else 0.0) for e in ev]
        block = max(t + ((0.07 + x) if has_text else 0.0) for t, x in zip(ths, xhs))
        lead = textfit.first_line_pt(t_pt, 1.0) / 72        # the title's first line sits level with the Ring
        pitch = min(1.45 if n <= 4 else 1.2, room / n)
        if block + 0.1 > pitch or pitch < 0.62:
            continue
        y0 = top + (room - n * pitch) / 2
        return {"ev": ev, "n": n, "d_pt": d_pt, "t_pt": t_pt, "x_pt": x_pt, "sx": sx, "tx": tx, "tw": tw, "ths": ths,
                "xhs": xhs, "pitch": pitch, "y0": y0, "lead": lead, "has_text": has_text, "block": block,
                "x_lines": x_lines}
    return None


@form("timeline", "spine", original="axis", fits=lambda s: _spine_plan(s) is not None)
def timeline_spine(spec: dict, ctx: Ctx):
    """A vertical spine: each date set large to its left, a Ring on the spine, and the event and its line of text to
    its right, so time reads down the page. The block stands centred on the slide (long text keeps the spine at the
    left third). Light runs down the spine; a highlighted event's Ring is lit. For three to six events."""
    p = _spine_plan(spec)
    if p is None:
        return hand_back("timeline", spec, ctx, "timeline 'spine' holds 3-6 dated events with a short title and at most "
                         "two lines of text each (on every event or none, no span); drawn as the axis")
    rec = ctx.deck.add("timeline", "Title Only")
    rec.meta["variant"] = "spine"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    ev, n, sx, tx, tw, pitch = p["ev"], p["n"], p["sx"], p["tx"], p["tw"], p["pitch"]
    hl = _hl_index(ev)
    lit = _lit(c)
    d = 0.36 if pitch >= 1.0 else 0.3
    # each row's title block is centred on its pitch; the Ring and the date sit level with the title's first line
    cys = []
    for i in range(n):
        blk = p["ths"][i] + ((0.07 + p["xhs"][i]) if p["has_text"] else 0.0)
        ty = p["y0"] + i * pitch + (pitch - p["block"]) / 2
        cys.append((ty, ty + p["lead"] / 2 + 0.01, blk))
    first, last = cys[0][1], cys[-1][1]
    spine_path = living.Path.line((sx, first), (sx, last))
    spine = living.link(c, spine_path, name="Timeline Spine", color=lit, width=1.6)
    c.behind_content(spine)
    rows = []
    for i, e in enumerate(ev):
        ty, cy, _ = cys[i]
        here = i == hl
        ring = c.ring(sx, cy, d * (1.25 if here else 1.0), name=f"Event {i + 1} Ring", kind="disc" if here else "foundational",
                      color=lit if here else c.s["brand"], thickness=0.22, role="diagram", overlap_ok=False)[0]
        dh = p["d_pt"] * 1.2 / 72
        date = c.text(L, cy - dh / 2 - 0.02, sx - 0.5 - L, dh + 0.04, e["date"], name=f"Event {i + 1} Date", size=p["d_pt"],
                      min_size=p["d_pt"], font_role="headline", align="r", anchor="ctr", max_lines=1,
                      color=c.accent_text if here else c.s["text"], line_spacing=1.0, autofit=False, balance=False)
        title = c.text(tx, ty, tw, p["ths"][i] + 0.04, e["title"], name=f"Event {i + 1} Title", size=p["t_pt"], min_size=p["t_pt"],
                       font_role="headline", line_spacing=1.0, max_lines=2, color=c.s["text"], balance=False)
        text = c.text(tx, ty + p["ths"][i] + 0.07, tw, p["xhs"][i] + 0.04, e["text"], name=f"Event {i + 1} Text", size=p["x_pt"],
                      min_size=p["x_pt"], color=c.s["text_secondary"], max_lines=p["x_lines"], balance=False) \
            if p["has_text"] else None
        tick = _fade(c, sx + d / 2 + 0.06, cy - 0.008, tx - sx - d / 2 - 0.16, 0.016, lit if here else c.s["text_muted"], 85, 0,
                     name=f"Event {i + 1} Tick")
        rows.append((ring, date, tick, title, text, here))
    m.add(spine, "wipe", "after", direction="top", dur=500 + 220 * n, level="subtle")
    for i, (ring, date, tick, title, text, here) in enumerate(rows):
        at = int((500 + 220 * n) * (cys[i][1] - first) / max(0.01, last - first)) - 60 if n > 1 else 0
        m.add(ring, "zoom_fade", "with", delay=max(0, at), dur=380, scale_from=0.3, level="subtle")
        m.add(date, "fade", "with", delay=max(0, at) + 80, dur=400, level="subtle")
        m.add(tick, "wipe", "with", delay=max(0, at) + 120, dur=300, direction="left")
        m.add(title, "float_up", "with", delay=max(0, at) + 140, dur=450, level="subtle")
        m.add(text, "fade", "with", delay=max(0, at) + 220, dur=400)
        if here:
            living.halo(c, m, ring, color=lit, pad=0.06, delay=max(0, at) + 500)
    if last - first >= 1.2:
        dots = living.packets(c, m, spine_path, name="Spine Light", color=lit, size=0.1, tail=2, speed=1.4, rest=1400,
                              t0=0.4, delay=1600,
                              avoid=[(sx - 0.25, cy - 0.25, sx + 0.25, cy + 0.25) for _, cy, _ in cys])
        for dot in dots:
            c.place_before(dot, rows[0][0])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== roadmap: shared
_WORDS = {
    "en": {"done": "Done", "now": "Now", "next": "Next", "near": "Near term", "mid": "Mid term", "far": "Long term"},
    "pt": {"done": "Feito", "now": "Agora", "next": "Depois", "near": "Curto prazo", "mid": "Médio prazo",
           "far": "Longo prazo"},
    "es": {"done": "Hecho", "now": "Ahora", "next": "Después", "near": "Corto plazo", "mid": "Medio plazo",
           "far": "Largo plazo"},
    "fr": {"done": "Fait", "now": "En cours", "next": "Ensuite", "near": "Court terme", "mid": "Moyen terme",
           "far": "Long terme"},
}


def _word(key: str) -> str:
    return _WORDS.get(i18n.lang().split("-")[0].lower(), _WORDS["en"])[key]


def _milestones(spec: dict, lo: int, hi: int):
    """The roadmap's milestones (phases belong to the classic phase cards), each with a title; a line of text on
    every milestone or on none."""
    ms = spec.get("milestones")
    if not isinstance(ms, list) or not lo <= len(ms) <= hi:
        return None
    if any(not isinstance(s, dict) or not str(s.get("title") or "").strip() for s in ms):
        return None
    if 0 < sum(1 for s in ms if s.get("text")) < len(ms):
        return None
    return ms


def _ms_current(spec: dict, ms: list):
    cur = spec.get("current")
    if cur is None:
        cur = next((i + 1 for i, s in enumerate(ms) if str(s.get("state", "")).lower() in ("active", "current")), None)
    try:
        cur = int(cur)
    except (TypeError, ValueError):
        return None
    return cur if 1 <= cur <= len(ms) else None


def _ms_label(s: dict, i: int) -> str:
    return str(s.get("label") or s.get("when") or s.get("timeframe") or i + 1)


# ================================================================== roadmap: lanes
LANE_NAME, LANE_GAP, CARD_GAP = 1.62, 0.16, 0.14


def _lanes_plan(spec: dict):
    ms = _milestones(spec, 5, 12)
    if ms is None:
        return None
    n = len(ms)
    cur = _ms_current(spec, ms)
    if cur is None or not 2 <= cur <= n - 1:
        return None                               # three lanes need something done and something still to come
    groups = (ms[:cur - 1], [ms[cur - 1]], ms[cur:])
    if max(len(groups[0]), len(groups[2])) > 6:
        return None
    has_text = bool(ms[0].get("text"))
    top = _top(spec)
    lead = str(spec.get("lead") or "").strip()
    lead_h = 0.0
    if lead:
        if not _fits([lead], "body", 15, CW, 1):
            return None
        lead_h = 0.5
    y0 = top + lead_h
    room = FLOOR - y0
    ax = L + LANE_NAME
    aw = R - 0.14 - ax
    words = [_word(k) for k in ("done", "now", "next")]
    if max(_one_line(w, "headline", 17) for w in words) > LANE_NAME - 0.72:
        return None
    k = max(len(groups[0]), len(groups[2]))          # one column grid for both card lanes, so their cards line up
    cw = min(5.0, (aw - CARD_GAP * (k - 1)) / k)
    iw = cw - 0.3
    for t_pt, x_pt, n_pt in ((17, 13, 24), (16, 12.5, 22), (15, 12, 21), (14, 11.5, 20), (13, 11, 18)):
        cards = []
        for g in (groups[0], groups[2]):
            if not _fits([s["title"] for s in g], "headline", t_pt, iw, 2):
                break
            if not _fits([_ms_label(s, 0) for s in g], "body_semibold", 11.5, iw, 1):
                break
            if has_text and not _fits([s["text"] for s in g], "body", x_pt, iw, 3):
                break
            th = max(_h(s["title"], "headline", t_pt, iw, 1.05) for s in g)
            xh = max(_h(s["text"], "body", x_pt, iw, 1.15) for s in g) if has_text else 0.0
            cards.append({"cw": cw, "iw": iw, "th": th, "xh": xh, "ch": 0.14 + 0.24 + th + ((0.07 + xh) if has_text else 0) + 0.16})
        if len(cards) < 2:
            continue
        now = groups[1][0]
        lw = 4.2                                   # the current milestone's name; its text runs beside it
        rw = aw - lw - 0.3
        span = None
        if not has_text:
            # no text to run beside it: the current milestone is a lit card on the same grid, as many columns wide as
            # its name needs, in a lane like the others rather than a lit bar across the slide
            for lines in (1, 2):
                span = next((q for q in range(1, k + 1)
                             if _fits([now["title"]], "headline", n_pt, q * cw + (q - 1) * CARD_GAP - 0.4, lines)), None)
                if span:
                    break
            if span is None:
                continue
            lw = span * cw + (span - 1) * CARD_GAP - 0.4
        if not _fits([now["title"]], "headline", n_pt, lw, 2):
            continue
        if has_text and not _fits([now["text"]], "body", x_pt + 2.5, rw, 3):
            continue
        nth = _h(now["title"], "headline", n_pt, lw, 1.02)
        nxh = _h(now["text"], "body", x_pt + 2.5, rw, 1.15) if has_text else 0.0
        now_ch = 0.14 + 0.24 + nth + 0.12                 # the lit card's label, name and foot, when it is a card
        nh = max(0.26 + nth, nxh) + 0.4 if span is None else now_ch + 0.2
        hs = [cards[0]["ch"] + 0.24, nh, cards[1]["ch"] + 0.24]
        total = sum(hs) + 2 * LANE_GAP
        if total > room:
            continue
        grow = min(room - total, 0.75) / 3          # short content: the lanes breathe a little, never balloon
        hs = [h + grow for h in hs]
        total = sum(hs) + 2 * LANE_GAP
        return {"groups": groups, "cur": cur, "has_text": has_text, "t_pt": t_pt, "x_pt": x_pt, "n_pt": n_pt,
                "cards": cards, "lw": lw, "rw": rw, "nth": nth, "nxh": nxh, "hs": hs, "lead": lead,
                "lead_y": top, "y0": y0 + (room - total) / 2, "ax": ax, "aw": aw, "words": words, "span": span,
                "now_w": span * cw + (span - 1) * CARD_GAP if span else 0.0, "now_ch": now_ch}
    return None


@form("roadmap", "lanes", original="track", fits=lambda s: _lanes_plan(s) is not None)
def roadmap_lanes(spec: dict, ctx: Ctx):
    """The milestones sorted into three lanes across the slide by where they stand against `current`: what is done,
    what is happening now and what comes next. The done and next lanes carry their milestones as cards on one column
    grid; the now lane is lit and sets the current milestone large with its text beside it (with no text, the current
    milestone is a lit card on the same grid). A rail runs down through the three lanes' marks and light travels it.
    For five to twelve milestones with something on each side of the current one."""
    from .signature import feature_panel
    p = _lanes_plan(spec)
    if p is None:
        return hand_back("roadmap", spec, ctx, "roadmap 'lanes' needs 5-12 titled milestones and a `current` one with "
                         "milestones before and after it (at most six either side); drawn as the original")
    rec = ctx.deck.add("roadmap", "Title Only")
    rec.meta["variant"] = "lanes"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    lead = None
    if p["lead"]:
        lead = c.text(L, p["lead_y"], CW, 0.36, p["lead"], name="Roadmap Lead", size=15, min_size=15, color=c.s["text_secondary"],
                      max_lines=1, autofit=False, balance=False)
    ys, y = [], p["y0"]
    for h in p["hs"]:
        ys.append(y)
        y += h + LANE_GAP
    mx = L + 0.36                                  # the lanes' marks sit on one rail
    lanes = []
    for j, key in enumerate(("done", "now", "next")):
        ly, lh = ys[j], p["hs"][j]
        here = key == "now"
        lit_lane = here and not p["span"]
        if lit_lane:
            band = feature_panel(c, L, ly, CW, lh, name="Lane Now")
        elif c.relief:
            band = c.pressed("roundRect", L, ly, CW, lh, name=f"Lane {key.title()}", overlap_ok=True,
                             adj={"adj": int(min(50000, c.radius() / lh * 100000))})
        else:
            f_, l_, res = _band_fill(c)
            band = c.shape("roundRect", L, ly, CW, lh, name=f"Lane {key.title()}", role="panel", fill_raw=f_, line_raw=l_,
                           overlap_ok=True, adj={"adj": int(min(50000, c.radius() / lh * 100000))})
            band.fill = res
        cy = ly + lh / 2
        d = 0.34
        if here:
            mark = c.ring(mx, cy, d + 0.06, name="Lane Now Mark", kind="disc",
                          color=(c.s["accent"] if c.dark else "FFFFFF") if lit_lane else lit, role="diagram")[0]
        elif key == "done":
            mark = c.ring(mx, cy, d, name="Lane Done Mark", kind="disc", color=_done(c), role="diagram")[0]
        else:
            mark = c.ring(mx, cy, d, name="Lane Next Mark", kind="foundational", color=c.s["brand"] if c.dark else c.s["brand"],
                          thickness=0.22, role="diagram")[0]
        word = c.text(mx + 0.3, cy - 0.2, LANE_NAME - 0.72, 0.4, p["words"][j], name=f"Lane {key.title()} Name", size=17,
                      min_size=17, font_role="headline", anchor="ctr", max_lines=1, autofit=False, balance=False,
                      color=ON_LIT if lit_lane else c.s["text"], container=band.id)
        items = []
        if here and p["span"]:
            s = p["groups"][1][0]
            ch_ = p["now_ch"]
            card = feature_panel(c, p["ax"], cy - ch_ / 2, p["now_w"], ch_, name="Milestone Now")
            on = {"container": card.id}
            lab = c.text(p["ax"] + 0.2, cy - ch_ / 2 + 0.14, p["lw"], 0.24, _ms_label(s, p["cur"] - 1).upper(),
                         name="Milestone Now Label", size=11.5, min_size=11.5, font_role="body_semibold", color=ON_LIT,
                         spacing=1.2, max_lines=1, autofit=False, balance=False, **on)
            title = c.text(p["ax"] + 0.2, cy - ch_ / 2 + 0.38, p["lw"], p["nth"] + 0.04, s["title"], name="Milestone Now Title",
                           size=p["n_pt"], min_size=p["n_pt"], font_role="headline", color=ON_LIT, line_spacing=1.02,
                           max_lines=2, balance=False, **on)
            items.append((card, lab, title, None))
        elif here:
            s = p["groups"][1][0]
            on = {"container": band.id}
            x0 = p["ax"]
            blk = 0.26 + p["nth"]
            ty = cy - blk / 2
            lab = c.text(x0, ty, p["lw"], 0.24, _ms_label(s, p["cur"] - 1).upper(), name="Milestone Now Label", size=11.5,
                         min_size=11.5, font_role="body_semibold", color=ON_LIT, spacing=1.2, max_lines=1, autofit=False,
                         balance=False, **on)
            title = c.text(x0, ty + 0.26, p["lw"], p["nth"] + 0.04, s["title"], name="Milestone Now Title", size=p["n_pt"],
                           min_size=p["n_pt"], font_role="headline", color=ON_LIT, line_spacing=1.02, max_lines=2,
                           balance=False, **on)
            text = c.text(x0 + p["lw"] + 0.3, cy - p["nxh"] / 2 - 0.02, p["rw"], p["nxh"] + 0.04, s["text"],
                          name="Milestone Now Text", size=p["x_pt"] + 2.5, min_size=p["x_pt"] + 2.5, color=ON_LIT, max_lines=3,
                          balance=False, **on) if p["has_text"] else None
            items.append((None, lab, title, text))
        else:
            g = p["groups"][0] if key == "done" else p["groups"][2]
            cd = p["cards"][0] if key == "done" else p["cards"][2 - 1]
            base = 0 if key == "done" else p["cur"]
            for i, s in enumerate(g):
                x = p["ax"] + i * (cd["cw"] + CARD_GAP)
                card = c.panel(x, cy - cd["ch"] / 2, cd["cw"], cd["ch"], name=f"Milestone {base + i + 1}")
                on = {"container": card.id}
                yy = cy - cd["ch"] / 2 + 0.14
                lab = c.text(x + 0.15, yy, cd["iw"], 0.24, _ms_label(s, base + i).upper(), name=f"Milestone {base + i + 1} Label",
                             size=11.5, min_size=11.5, font_role="body_semibold", spacing=1.2, max_lines=1, autofit=False,
                             balance=False, color=_caption(c, card.fill) if key == "done" else c.accent_text, **on)
                title = c.text(x + 0.15, yy + 0.24, cd["iw"], cd["th"] + 0.04, s["title"], name=f"Milestone {base + i + 1} Title",
                               size=p["t_pt"], min_size=p["t_pt"], font_role="headline", line_spacing=1.05, max_lines=2,
                               balance=False, color=c.s["text"], **on)
                text = c.text(x + 0.15, yy + 0.24 + cd["th"] + 0.07, cd["iw"], cd["xh"] + 0.04, s["text"],
                              name=f"Milestone {base + i + 1} Text", size=p["x_pt"], min_size=p["x_pt"], line_spacing=1.15,
                              max_lines=3, balance=False, color=c.s["text_secondary"], **on) if p["has_text"] else None
                items.append((card, lab, title, text))
        lanes.append((band, mark, word, items, here))
    rail_path = living.Path.line((mx, ys[0] + p["hs"][0] / 2), (mx, ys[2] + p["hs"][2] / 2))
    rail = living.link(c, rail_path, name="Lane Rail", color=lit, width=1.4)
    c.place_before(rail, lanes[0][1])
    # motion: the rail drops through the lanes; what is done settles in, the lit lane arrives on its own beat, then
    # what comes next; light keeps running the rail down
    m.add(lead, "fade", "after", dur=400)
    m.add(rail, "wipe", "after" if lead is None else "with", direction="top", dur=900, level="subtle")
    for j, (band, mark, word, items, here) in enumerate(lanes):
        trig = m.step if here else "with"
        t0 = 0 if here else (200 if j == 0 else 400)
        m.add(band, "zoom_fade" if here else "fade", trig, delay=t0, dur=550 if here else 450, scale_from=0.96,
              level="subtle")
        m.add(mark, "zoom_fade", "with", delay=t0 + 150, dur=350, scale_from=0.3, level="subtle")
        m.add(word, "fade", "with", delay=t0 + 200, dur=350, level="subtle")
        for i, (card, lab, title, text) in enumerate(items):
            dl = t0 + 250 + 110 * i
            m.add(card, "float_up", "with", delay=dl, dur=450, offset=0.02, level="subtle")
            m.add(lab, "fade", "with", delay=dl + 80, dur=350, level="subtle")
            m.add(title, "fade", "with", delay=dl + 120, dur=400, level="subtle")
            m.add(text, "fade", "with", delay=dl + 180, dur=400)
        if here:
            _halo_rect(c, m, items[0][0] if p["span"] else band, delay=700)
    marks = [ln[1] for ln in lanes]
    dots = living.packets(c, m, rail_path, name="Rail Light", color=lit, size=0.09, tail=2, speed=1.0, rest=1500, t0=0.25,
                          delay=1800, avoid=[(mk.x - 0.08, mk.y - 0.08, mk.x + mk.w + 0.08, mk.y + mk.h + 0.08) for mk in marks])
    for dot in dots:
        c.place_before(dot, marks[0])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== roadmap: arcs
def _box_dist(o, b):
    """(nearest, farthest) distance from point o to the box b = (x0, y0, x1, y1)."""
    nx = min(max(o[0], b[0]), b[2])
    ny = min(max(o[1], b[1]), b[3])
    far = max(math.dist(o, (x, y)) for x in (b[0], b[2]) for y in (b[1], b[3]))
    return math.dist(o, (nx, ny)), far


def _hit(a, b, pad: float = 0.0) -> bool:
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


def _arcs_plan(spec: dict):
    ms = _milestones(spec, 5, 9)
    if ms is None:
        return None
    n = len(ms)
    cur = _ms_current(spec, ms)
    has_text = bool(ms[0].get("text"))
    top = _top(spec)
    o = (L + 0.45, FLOOR - 0.47)                 # where the ripples start
    hgt = o[1] - top
    radii = (0.66 * hgt, 1.45 * hgt, 2.3 * hgt)
    a = math.ceil(n / 3)
    b = math.ceil((n - a) / 2)
    groups = [list(range(a)), list(range(a, a + b)), list(range(a + b, n))]
    lead = str(spec.get("lead") or "").strip()
    blocked = [(o[0] - 0.42, o[1] - 0.42, o[0] + 0.42, o[1] + 0.42)]
    lead_box = None
    if lead:
        lw = 3.6
        if not _fits([lead], "body", 14, lw, 3):
            return None
        lh = _h(lead, "body", 14, lw, 1.15)
        lead_box = (L, top, L + lw, top + lh)
        blocked.append(lead_box)
    caps = []
    for i, r in enumerate(radii):
        dy = FLOOR - o[1]
        x = o[0] + math.sqrt(max(0.0, r * r - dy * dy))
        w = _one_line(_word(("near", "mid", "far")[i]).upper(), "body_semibold", 11, ) * 1.15 + 0.1
        if x + 0.14 + w > R:
            return None
        caps.append((x + 0.14, FLOOR - 0.27, x + 0.14 + w, FLOOR))
    blocked += caps
    for t_pt, x_pt, wl in ((16, 12.5, 2.3), (15, 12, 2.2), (14, 11.5, 2.1), (13, 11, 2.0), (12.5, 11, 1.9)):
        if not _fits([s["title"] for s in ms], "headline", t_pt, wl, 2):
            continue
        if has_text and not _fits([s["text"] for s in ms], "body", x_pt, wl, 3):
            continue
        nodes, boxes, ok = [], [], True
        taken = list(blocked)
        for gi, idx in enumerate(groups):
            r = radii[gi]
            ta = -math.degrees(math.asin(min(1.0, (o[1] - top - 0.3) / r)))
            ta = max(ta, -84.0)
            tb = -6.0
            k = len(idx)
            for q, i in enumerate(idx):
                th = ta + (q + 0.5) * (tb - ta) / k
                nx, ny = o[0] + r * math.cos(math.radians(th)), o[1] + r * math.sin(math.radians(th))
                here = cur == i + 1
                d = 0.42 if here else 0.32
                nodes.append((i, gi, th, nx, ny, d))
                taken.append((nx - d / 2 - 0.05, ny - d / 2 - 0.05, nx + d / 2 + 0.05, ny + d / 2 + 0.05))
        for (i, gi, th, nx, ny, d) in nodes:
            s = ms[i]
            tth = _h(s["title"], "headline", t_pt, wl, 1.02)
            xh = _h(s["text"], "body", x_pt, wl, 1.12) if has_text else 0.0
            bh = 0.23 + tth + ((0.04 + xh) if has_text else 0.0)
            best = None
            for dx in (0.26, 0.4, 0.6, 0.85, 1.1, 1.4, -wl / 2, -wl - 0.26, -wl - 0.45):
                for k_ in range(0, 15):
                    dy_ = -bh - 0.25 + k_ * 0.1
                    bx = (nx + dx, ny + dy_, nx + dx + wl, ny + dy_ + bh)
                    if bx[0] < L or bx[2] > R or bx[1] < top or bx[3] > FLOOR:
                        continue
                    near, far = _box_dist(o, bx)
                    if near < radii[gi] + 0.2 or (gi < 2 and far > radii[gi + 1] - 0.2):
                        continue
                    if any(_hit(bx, t, 0.08) for t in taken):
                        continue
                    cost = _box_dist((nx, ny), bx)[0] + (0.3 if dx < 0 else 0.0) + 0.05 * abs(dy_ + bh / 2)
                    if best is None or cost < best[0]:
                        best = (cost, bx)
            if best is None:
                ok = False
                break
            taken.append(best[1])
            boxes.append((i, best[1], tth, xh))
        if ok:
            return {"ms": ms, "cur": cur, "has_text": has_text, "o": o, "radii": radii, "top": top, "nodes": nodes,
                    "boxes": {i: (bx, tth, xh) for i, bx, tth, xh in boxes}, "t_pt": t_pt, "x_pt": x_pt, "wl": wl,
                    "lead": lead, "lead_box": lead_box, "caps": caps}
    return None


@form("roadmap", "arcs", original="track", fits=lambda s: _arcs_plan(s) is not None)
def roadmap_arcs(spec: dict, ctx: Ctx):
    """Three horizon arcs sweeping out from the lower left like ripples, near term, mid term and long term; the
    milestones sit on them in order, each named just outside its arc, and the current one is lit. Light runs out along
    every arc. For five to nine milestones."""
    p = _arcs_plan(spec)
    if p is None:
        return hand_back("roadmap", spec, ctx, "roadmap 'arcs' holds 5-9 titled milestones whose names find room beside "
                         "their arcs; drawn as the original")
    rec = ctx.deck.add("roadmap", "Title Only")
    rec.meta["variant"] = "arcs"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    o, radii, top = p["o"], p["radii"], p["top"]
    arcs, paths = [], []
    for gi, r in enumerate(radii):
        a0 = -math.degrees(math.asin(min(1.0, (o[1] - top + 0.02) / r)))
        a0 = max(a0, -90.0)
        a1 = math.degrees(math.asin(min(1.0, (FLOOR - o[1]) / r)))
        path = living.arc(o[0], o[1], r, a0, a1)
        glow = living.link(c, path, name=f"Horizon {gi + 1} Glow", color=lit, width=9, lit=False, alpha=(14, 10, 7)[gi])
        line = living.link(c, path, name=f"Horizon {gi + 1}", color=lit, width=(1.7, 1.3, 1.0)[gi], alpha=(100, 70, 48)[gi])
        cap = c.text(p["caps"][gi][0], p["caps"][gi][1], p["caps"][gi][2] - p["caps"][gi][0], 0.27,
                     _word(("near", "mid", "far")[gi]).upper(), name=f"Horizon {gi + 1} Name", size=11, min_size=11,
                     font_role="body_semibold", spacing=1.15, color=_caption(c), anchor="b", max_lines=1, autofit=False,
                     balance=False)
        arcs.append((glow, line, cap))
        paths.append(path)
    c.behind_content(*[e for a_ in arcs for e in a_[:2]])
    # no mark at the ripples' centre: a Ring there stood alone, named by nothing and far from every arc
    lead = None
    if p["lead"]:
        lb = p["lead_box"]
        lead = c.text(lb[0], lb[1], lb[2] - lb[0], lb[3] - lb[1] + 0.04, p["lead"], name="Roadmap Lead", size=14, min_size=14,
                      color=c.s["text_secondary"], max_lines=3)
    marks = []
    for (i, gi, th, nx, ny, d) in p["nodes"]:
        s = p["ms"][i]
        here = p["cur"] == i + 1
        done = p["cur"] is not None and i + 1 < p["cur"]
        if here:
            node = c.ring(nx, ny, d, name=f"Milestone {i + 1} Ring", kind="disc", color=lit, role="diagram",
                          overlap_ok=False)[0]
        elif done:
            node = c.ring(nx, ny, d, name=f"Milestone {i + 1} Ring", kind="disc", color=_done(c), role="diagram",
                          overlap_ok=False)[0]
        else:
            node = c.ring(nx, ny, d, name=f"Milestone {i + 1} Ring", kind="foundational", color=c.s["brand"], thickness=0.24,
                          role="diagram", overlap_ok=False)[0]
        bx, tth, xh = p["boxes"][i]
        left = bx[2] < nx
        al = "r" if left else "l"
        lab = c.text(bx[0], bx[1], bx[2] - bx[0], 0.23, _ms_label(s, i).upper(), name=f"Milestone {i + 1} Label", size=11.5,
                     min_size=11.5, font_role="body_semibold", spacing=1.2, color=c.accent_text, align=al, max_lines=1,
                     autofit=False, balance=False)
        title = c.text(bx[0], bx[1] + 0.23, bx[2] - bx[0], tth + 0.04, s["title"], name=f"Milestone {i + 1} Title",
                       size=p["t_pt"], min_size=p["t_pt"], font_role="headline", line_spacing=1.02, align=al, max_lines=2,
                       balance=False, color=c.s["text"])
        text = c.text(bx[0], bx[1] + 0.27 + tth, bx[2] - bx[0], xh + 0.04, s["text"], name=f"Milestone {i + 1} Text",
                      size=p["x_pt"], min_size=p["x_pt"], line_spacing=1.12, align=al, max_lines=3, balance=False,
                      color=c.s["text_secondary"]) if p["has_text"] else None
        # a label that had to stand off from its Ring gets a fine leader to it
        near = _box_dist((nx, ny), bx)[0]
        tick = None
        if near > d / 2 + 0.3:
            qx, qy = min(max(nx, bx[0]), bx[2]), min(max(ny, bx[1]), bx[3])
            ux, uy = (qx - nx) / near, (qy - ny) / near
            tick = living.link(c, living.Path.line((nx + ux * (d / 2 + 0.06), ny + uy * (d / 2 + 0.06)),
                                                   (qx - ux * 0.08, qy - uy * 0.08)),
                               name=f"Milestone {i + 1} Leader", color=c.s["text_muted"], width=0.75, lit=False, alpha=70)
        marks.append((gi, node, tick, lab, title, text, here))
    # motion: each horizon ripples out in turn, its milestones ring in along it and their names follow; then light
    # runs out along every arc
    m.add(lead, "fade", "after", dur=400)
    for gi, (glow, line, cap) in enumerate(arcs):
        t = 250 + 450 * gi
        m.add(line, "zoom_fade", "after" if gi == 0 and lead is None else "with", delay=t, dur=600, scale_from=0.85,
              level="subtle")
        m.add(glow, "fade", "with", delay=t, dur=600)
        m.add(cap, "fade", "with", delay=t + 300, dur=400)
        for k_, (g2, node, tick, lab, title, text, here) in enumerate([mk for mk in marks if mk[0] == gi]):
            dl = t + 250 + 120 * k_
            m.add(node, "zoom_fade", "with", delay=dl, dur=380, scale_from=0.3, level="subtle")
            m.add(tick, "fade", "with", delay=dl + 100, dur=300)
            m.add(lab, "fade", "with", delay=dl + 120, dur=350, level="subtle")
            m.add(title, "fade", "with", delay=dl + 160, dur=400, level="subtle")
            m.add(text, "fade", "with", delay=dl + 220, dur=400)
            if here:
                living.halo(c, m, node, color=lit, pad=0.07, delay=dl + 500)
    avoid = [(mk[1].x - 0.1, mk[1].y - 0.1, mk[1].x + mk[1].w + 0.1, mk[1].y + mk[1].h + 0.1) for mk in marks]
    for gi, path in enumerate(paths):
        dots = living.packets(c, m, path, name=f"Horizon {gi + 1} Light", color=lit, size=0.09, tail=2, speed=1.6 + 0.5 * gi,
                              rest=1400, t0=0.35 + 0.15 * gi, delay=2200 + 300 * gi, avoid=avoid)
        for dot in dots:
            c.place_before(dot, marks[0][1])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== gantt: bands
GANTT_STATES = ("done", "active", "planned", "risk")


def _gantt_rows(spec: dict):
    rows = spec.get("rows")
    if not isinstance(rows, list) or not 2 <= len(rows) <= 9:
        return None
    out = []
    for r in rows:
        if not isinstance(r, dict) or not str(r.get("label") or "").strip():
            return None
        bars = r.get("bars")
        if bars is None:
            bars = [{**{k: r[k] for k in ("start", "end", "state") if k in r}, **({"label": r["note"]} if r.get("note") else {})}]
        if not isinstance(bars, list) or not 1 <= len(bars) <= 4:
            return None
        bb = []
        for b in bars:
            try:
                s0 = float(b.get("start", 1))
                s1 = float(b.get("end", b.get("start", 1)))
            except (TypeError, ValueError, AttributeError):
                return None
            st = b.get("state", "planned")
            bb.append({"s0": s0, "s1": max(s0, s1), "state": st if st in GANTT_STATES else "planned",
                       "label": str(b.get("label") or "").strip()})
        bb.sort(key=lambda b: b["s0"])
        if any(a["s1"] > b["s0"] - 1 + 0.02 for a, b in zip(bb, bb[1:])):
            return None                               # bars in one row run one after another
        out.append({"label": str(r["label"]), "bars": bb})
    return out


def _gantt_plan(spec: dict):
    rows = _gantt_rows(spec)
    if rows is None:
        return None
    cols = [str(x) for x in spec.get("columns") or []]
    if len(cols) > 16:
        return None
    if len(cols) < 2:
        try:
            cols = [f"W{i + 1}" for i in range(int(spec.get("weeks", 8)))]
        except (TypeError, ValueError):
            return None
    nc = len(cols)
    if not 2 <= nc <= 16:
        return None
    cw = CW / nc
    if any(_one_line(x, "body_semibold", 10.5) > cw - 0.06 for x in cols):
        return None
    phases, k = [], 1
    for ph in (spec.get("phases") or []):
        if not isinstance(ph, dict) or not str(ph.get("name") or "").strip():
            return None
        span = ph.get("span") or [k, k + int(ph.get("weeks", 1)) - 1]
        k = int(span[1]) + 1
        x0, x1 = L + (span[0] - 1) * cw, L + span[1] * cw
        if _one_line(ph["name"], "body_semibold", 11.5) > x1 - x0 - 0.3:
            return None
        phases.append((x0, x1, str(ph["name"]), bool(ph.get("current") or ph.get("active"))))
    if len(phases) > 4:
        return None
    miles = spec.get("milestones") or []
    if not isinstance(miles, list) or len(miles) > 6 or any(not isinstance(q, dict) or "at" not in q for q in miles):
        return None
    today = spec.get("today")
    try:
        today = None if today is None else float(today)
    except (TypeError, ValueError):
        return None
    top = _top(spec)
    y = top
    ph_y = y if phases else None
    y += 0.4 if phases else 0.0
    col_y = y
    y += 0.3
    mile_y = y if miles else None
    y += 0.42 if miles else 0.0
    rows_y = y
    tag_h = 0.38 if today is not None else 0.0
    avail = FLOOR - rows_y - tag_h
    n = len(rows)
    name_h = 0.23
    row_h = avail / n
    band_h = min(0.7, row_h - name_h - 0.1)
    if band_h < 0.3:
        return None                               # more workstreams than wide bands can hold: the classic plan does
    row_h = name_h + band_h + 0.1
    for r in rows:
        if _one_line(r["label"].upper(), "body_semibold", 11) * 1.12 > CW:
            return None
    lab_pt = None
    for pt in (12.5, 12, 11.5, 11):
        if all(_one_line(b["label"], "body_semibold", pt) + 0.3 <= (b["s1"] - b["s0"] + 1) * cw - 0.08
               for r in rows for b in r["bars"] if b["label"]):
            lab_pt = pt
            break
    if lab_pt is None:
        return None
    # milestones: a Ring on the milestone row and its name beside it, to the right where there is room
    ms_out, placed = [], []
    for q in sorted(miles, key=lambda q: float(q["at"])):
        x = L + float(q["at"]) * cw - (cw / 2 if q.get("mid") else 0)
        x = min(max(x, L + 0.16), R - 0.16)
        w = _one_line(q.get("label", ""), "body_semibold", 11.5) + 0.08
        right = (x + 0.2, x + 0.2 + w)
        left = (x - 0.2 - w, x - 0.2)
        ok = None
        for box in (right, left):
            if box[0] < L or box[1] > R:
                continue
            if any(box[0] < b[1] + 0.12 and b[0] < box[1] + 0.12 for b in placed):
                continue
            ok = box
            break
        if ok is None:
            return None
        placed += [ok, (x - 0.16, x + 0.16)]
        ms_out.append((x, ok, str(q.get("label", ""))))
    total = rows_y + n * row_h + tag_h
    shift = max(0.0, (FLOOR - total) / 2)
    return {"rows": rows, "cols": cols, "nc": nc, "cw": cw, "phases": phases, "miles": ms_out, "today": today,
            "ph_y": None if ph_y is None else ph_y + shift, "col_y": col_y + shift,
            "mile_y": None if mile_y is None else mile_y + shift, "rows_y": rows_y + shift, "row_h": row_h,
            "band_h": band_h, "name_h": name_h, "lab_pt": lab_pt}


@form("gantt", "bands", original="classic", fits=lambda s: _gantt_plan(s) is not None)
def gantt_bands(spec: dict, ctx: Ctx):
    """The plan as wide rounded bands on a quiet calendar field that runs the full width of the slide: one row per
    workstream, its name set small above its bands, each band's label inside it; milestones as Rings on their own row
    and the today line lit. For two to six workstreams with short bar labels."""
    p = _gantt_plan(spec)
    if p is None:
        return hand_back("gantt", spec, ctx, "gantt 'bands' holds the workstreams that fit as wide bands with every bar "
                         "label inside its bar; drawn as the original")
    rec = ctx.deck.add("gantt", "Title Only")
    rec.meta["variant"] = "bands"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    cw, nc = p["cw"], p["nc"]
    field_top = p["col_y"] + 0.28
    field_bot = p["rows_y"] + len(p["rows"]) * p["row_h"] - 0.06
    # the calendar field: every other column carries a faint wash, so time reads across without a grid
    wash = []
    tint = c.s["brand"] if not c.dark else c.s["accent_soft"]
    for j in range(nc):
        if j % 2 == 0:
            wash.append(c.shape("rect", L + j * cw, field_top, cw, field_bot - field_top, name=f"Column {j + 1} Wash",
                                role="decor", overlap_ok=True, line_raw=NOLINE,
                                fill_raw=fx.linear([(tint, 0, 9 if c.dark else 7), (tint, 100, 3 if c.dark else 3)], 90)))
    c.behind_content(*wash)
    heads = [c.text(L + j * cw, p["col_y"], cw, 0.26, name_, name=f"Column {j + 1}", size=10.5, min_size=10.5,
                    font_role="body_semibold", color=_caption(c), align="ctr", anchor="ctr", max_lines=1, fit=False,
                    autofit=False, balance=False) for j, name_ in enumerate(p["cols"])]
    phase_els = []
    for i, (x0, x1, nm, cur) in enumerate(p["phases"]):
        if cur:
            tile = c.shape("roundRect", x0 + 0.03, p["ph_y"], x1 - x0 - 0.06, 0.32, name=f"Phase {i + 1}", role="panel", fill=lit,
                           adj={"adj": 50000}, overlap_ok=True,
                           effects_raw=fx.effects(fx.glow(lit, 5 * living.strength(c), 30)) if c.dark else None)
        else:
            f_, l_, res = _band_fill(c)
            tile = c.shape("roundRect", x0 + 0.03, p["ph_y"], x1 - x0 - 0.06, 0.32, name=f"Phase {i + 1}", role="panel",
                           fill_raw=f_, line_raw=l_, adj={"adj": 50000}, overlap_ok=True)
            tile.fill = res
        t = c.text(x0 + 0.1, p["ph_y"], x1 - x0 - 0.2, 0.32, nm, name=f"Phase {i + 1} Name", size=11.5, min_size=11.5,
                   font_role="body_semibold", color=c.ink(lit) if cur else c.s["text"], align="ctr", anchor="ctr", max_lines=1,
                   fit=False, autofit=False, balance=False, container=tile.id)
        phase_els.append((tile, t))
    mile_els = []
    if p["miles"]:
        my = p["mile_y"] + 0.19
        gaps = sorted([(b[0] - 0.1, b[1] + 0.1) for _, b, _ in p["miles"]] + [(x - 0.2, x + 0.2) for x, _, _ in p["miles"]])
        segs, x_ = [], L
        for g0, g1 in gaps:
            if g0 - x_ >= 0.3:
                segs.append((x_, g0))
            x_ = max(x_, g1)
        if R - x_ >= 0.3:
            segs.append((x_, R))
        rails = [_hairline(c, a, my, b - a, name=f"Milestone Row {k + 1}", alpha=60) for k, (a, b) in enumerate(segs)]
        for k, (x, box, label) in enumerate(p["miles"]):
            ring = c.ring(x, my, 0.3, name=f"Milestone {k + 1} Ring", kind="foundational", color=lit, thickness=0.26,
                          role="diagram")[0]
            lab = c.text(box[0], my - 0.15, box[1] - box[0], 0.3, label, name=f"Milestone {k + 1} Label", size=11.5,
                         min_size=11.5, font_role="body_semibold", color=c.s["text"], anchor="ctr",
                         align="r" if box[1] < x else "l", max_lines=1, fit=False, autofit=False, balance=False)
            mile_els.append((ring, lab))
        mile_els[:0] = [(r_, None) for r_ in rails]
    rows_els, active = [], []
    for i, r in enumerate(p["rows"]):
        ry = p["rows_y"] + i * p["row_h"]
        name_ = c.text(L, ry, CW, p["name_h"], r["label"].upper(), name=f"Row {i + 1} Label", size=11, min_size=11,
                       font_role="body_semibold", color=c.s["text_secondary"], spacing=1.12, anchor="ctr", max_lines=1,
                       fit=False, autofit=False, balance=False)
        by = ry + p["name_h"] + 0.02
        bars = []
        for b_, b in enumerate(r["bars"]):
            x0 = L + (b["s0"] - 1) * cw + 0.04
            x1 = max(L + b["s1"] * cw - 0.04, x0 + 0.3)
            st = b["state"]
            nm = f"Bar {i + 1}.{b_ + 1}"
            if st == "done":
                el = c.shape("roundRect", x0, by, x1 - x0, p["band_h"], name=nm, role="panel", adj={"adj": 50000},
                             fill=_done(c))
            elif st == "active":
                el = c.shape("roundRect", x0, by, x1 - x0, p["band_h"], name=nm, role="panel", adj={"adj": 50000}, fill=lit,
                             effects_raw=fx.effects(fx.glow(lit, 7 * living.strength(c), 34 * living.strength(c)))
                             if c.dark else fx.effects(fx.shadow("sm", "002C28")))
                active.append(el)
            else:
                risk = st == "risk"
                el = c.shape("roundRect", x0, by, x1 - x0, p["band_h"], name=nm, role="panel", adj={"adj": 50000},
                             fill=c.s["panel"] if c.dark else "FFFFFF", alpha=75 if c.dark and not risk else None,
                             line=c.s["risk"] if risk else (c.s["accent_soft"] if c.dark else c.s["brand"]),
                             line_w=1.5 if risk else 0.9,
                             effects_raw=None if c.dark else fx.effects(fx.shadow("sm", "002C28")))
            lab = None
            if b["label"]:
                ink = c.ink(el.fill) if st in ("done", "active") else c.s["text"]
                lab = c.text(x0 + 0.15, by, x1 - x0 - 0.3, p["band_h"], b["label"], name=f"{nm} Label", size=p["lab_pt"],
                             min_size=p["lab_pt"], font_role="body_semibold", color=ink, anchor="ctr", max_lines=1, fit=False,
                             autofit=False, balance=False, container=el.id)
            bars.append((el, lab))
        rows_els.append((name_, bars))
    tline = tag = tag_t = None
    tpath = None
    if p["today"] is not None:
        tx = min(max(L + p["today"] * cw, L + 0.05), R - 0.05)
        t_top = p["rows_y"] - 0.04 if p["miles"] else field_top + 0.04      # clear of the milestone names
        tpath = living.Path.line((tx, t_top), (tx, field_bot + 0.04))
        tline = living.link(c, tpath, name="Today Line", color=lit, width=1.6)
        c.place_before(tline, rows_els[0][1][0][0])
        label = str(spec.get("today_label") or i18n.t("today"))
        tw = _one_line(label, "body_bold", 11) + 0.36
        tgx = min(max(tx - tw / 2, L), R - tw)
        tag = c.shape("roundRect", tgx, field_bot + 0.06, tw, 0.28, name="Today Tag", role="panel", fill=lit, adj={"adj": 50000},
                      overlap_ok=True, effects_raw=fx.effects(fx.glow(lit, 5 * living.strength(c), 30)) if c.dark else None)
        tag_t = c.text(tgx, field_bot + 0.06, tw, 0.28, label, name="Today Label", size=11, min_size=11, font_role="body_bold",
                       color=c.ink(lit), align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False,
                       container=tag.id)
    # motion: the calendar lands, each workstream's bands wipe in along time on the 250 ms beat, the milestones ring
    # in, then the today line drops and light runs what is in flight
    m.add(wash[0] if wash else None, "fade", "after", dur=500)
    for w_ in wash[1:]:
        m.add(w_, "fade", "with", dur=500)
    m.stagger(heads, "fade", first="with", gap=25, dur=300)
    for k, (tile, t) in enumerate(phase_els):
        m.add(tile, "wipe", "with", delay=150 + 120 * k, dur=450, direction="left")
        m.add(t, "fade", "with", delay=250 + 120 * k, dur=350)
    for i, (name_, bars) in enumerate(rows_els):
        t0 = 350 + 250 * i
        m.add(name_, "fade", "with", delay=t0, dur=350, level="subtle")
        for b_, (el, lab) in enumerate(bars):
            m.add(el, "wipe", "with", delay=t0 + 120 + 90 * b_, dur=600, direction="left", level="subtle")
            m.add(lab, "fade", "with", delay=t0 + 400 + 90 * b_, dur=350, level="subtle")
    t1 = 350 + 250 * len(rows_els) + 300
    for k, (ring, lab) in enumerate(mile_els):
        if lab is None:
            m.add(ring, "wipe", "with", delay=t1 - 200, dur=500, direction="left")
            continue
        m.add(ring, "zoom_fade", "with", delay=t1 + 140 * k, dur=400, scale_from=0.3, level="subtle")
        m.add(lab, "fade", "with", delay=t1 + 100 + 140 * k, dur=350, level="subtle")
    if tline is not None:
        m.add(tline, "wipe", "after", direction="top", dur=700, level="subtle")
        m.add(tag, "zoom_fade", "with", delay=350, dur=400, scale_from=0.5, level="subtle")
        m.add(tag_t, "fade", "with", delay=450, dur=300, level="subtle")
        dots = living.packets(c, m, tpath, name="Today Light", color=lit, size=0.08, tail=2, speed=0.9, rest=1600, t0=0.15,
                              delay=1400)
        for d in dots:
            c.place_before(d, rows_els[0][1][0][0])
    for k, el in enumerate(active):
        path = living.Path.line((el.x + el.h / 2, el.y + 0.035), (el.x + el.w - el.h / 2, el.y + 0.035))
        if path.length() > 0.5:
            living.packets(c, m, path, name=f"Active {k + 1}", color="FFFFFF" if c.dark else c.s["accent_soft"], size=0.06,
                           speed=0.9, rest=900, delay=1800 + 300 * k, t0=0.3)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== calendar: strip
CAL_KINDS = ("window", "freeze", "milestone", "workshop")
_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
           "december"]


def _cal_plan(spec: dict):
    import calendar as cal
    mo = spec.get("month", 1)
    if isinstance(mo, int) and not isinstance(mo, bool):
        if not 1 <= mo <= 12:
            return None
        month = mo
    else:
        key = str(mo).strip().lower()[:3]
        month = next((k + 1 for k, nm in enumerate(_MONTHS) if nm.startswith(key)), None)
        if month is None:
            return None
    try:
        year = int(spec.get("year", 2026))
    except (TypeError, ValueError):
        return None
    nd = cal.monthrange(year, month)[1]
    sunday = str(spec.get("week_start", "mon")).lower().startswith("sun")
    evs = spec.get("events")
    if not isinstance(evs, list) or not 1 <= len(evs) <= 6:
        return None
    events = []
    for i, ev in enumerate(evs):
        if not isinstance(ev, dict) or not str(ev.get("label") or "").strip():
            return None
        kind = ev.get("kind", "window" if ev.get("from") else "milestone")
        if kind not in CAL_KINDS:
            return None
        try:
            d0 = int(ev.get("from") or ev.get("date") or 0)
            d1 = int(ev.get("to") or d0)
        except (TypeError, ValueError):
            return None
        if not 1 <= d0 <= d1 <= nd:
            return None
        events.append({"i": i, "kind": kind, "d0": d0, "d1": d1, "label": str(ev["label"]), "active": bool(ev.get("active"))})
    top = _top(spec)
    # the strip: every day in one row, a little extra room where a week starts
    wk0 = 6 if sunday else 0
    starts = [d for d in range(2, nd + 1) if cal.weekday(year, month, d) == wk0]
    wgap = 0.1
    cell = (CW - 0.16 - wgap * len(starts)) / nd
    xs, x = {}, L + 0.08
    for d in range(1, nd + 1):
        if d in starts:
            x += wgap
        xs[d] = x
        x += cell
    weekend = {d for d in range(1, nd + 1) if cal.weekday(year, month, d) in (5, 6)}
    strip_h = 0.64
    title = f"{cal.month_name[month]} {year}"
    note = str(spec.get("note") or "").strip()
    tw = _one_line(title, "headline", 20) + 0.1
    if note and _one_line(note, "body", 12) > CW - tw - 0.4:
        return None
    strip_y = FLOOR - 0.5 - strip_h
    mon = cal.month_abbr[month].upper()
    for fw, l_pt in ((2.4, 14), (2.25, 13.5), (2.1, 13), (2.0, 12.5), (1.9, 12)):
        if not _fits([e["label"] for e in events], "body", l_pt, fw - 0.3, 2):
            continue
        items = []
        for e in sorted(events, key=lambda e: (e["d0"], e["d1"])):
            px = xs[e["d0"]] + cell / 2 if e["kind"] in ("milestone", "workshop") else xs[e["d0"]] + min(cell / 2, 0.16)
            h = 0.14 + 0.22 + _h(e["label"], "body", l_pt, fw - 0.3, 1.1) + 0.14
            items.append((e, px, h))

        def floor_of(tier, placed, h):
            # a tier's floor sits just above the tallest flag of the tier below it
            yb = strip_y - 0.3
            for t_ in range(tier):
                yb -= max([f["h"] for f in placed if f["tier"] == t_] + [h]) + 0.16
            return yb

        def options(e, px, h, placed):
            for tier in range(4):
                yb = floor_of(tier, placed, h)
                if yb - h < top:
                    return
                for bx0 in (px - 0.03, px - fw + 0.03):     # the flag flies right of its pole, or left of it
                    if bx0 < L or bx0 + fw > R:
                        continue
                    box = (bx0, yb - h, bx0 + fw, yb)
                    clash = False
                    for f in placed:
                        fb = f["box"]
                        if _hit(box, fb, 0.12):
                            clash = True
                        elif f["tier"] < tier and fb[0] - 0.08 < px < fb[2] + 0.08:
                            clash = True          # my pole would run through a lower flag
                        elif f["tier"] > tier and box[0] - 0.08 < f["px"] < box[2] + 0.08:
                            clash = True          # a higher flag's pole would run through mine
                        if clash:
                            break
                    if not clash:
                        yield {"e": e, "px": px, "h": h, "tier": tier, "box": box}

        def place(k, placed):
            if k == len(items):
                return placed
            for f in options(*items[k], placed):
                got = place(k + 1, placed + [f])
                if got:
                    return got
            return None

        flags = place(0, [])
        ok = flags is not None
        if ok:
            # few flags leave the top of the frame empty: the strip and its flags rise together to sit in the middle
            lift = max(0.0, (min(f["box"][1] for f in flags) - top) / 2)
            strip_y -= lift
            for f in flags:
                f["box"] = (f["box"][0], f["box"][1] - lift, f["box"][2], f["box"][3] - lift)
            when = {f["e"]["i"]: (f"{f['e']['d0']}" if f["e"]["d0"] == f["e"]["d1"] else f"{f['e']['d0']}-{f['e']['d1']}")
                    + f" {mon}" for f in flags}
            return {"nd": nd, "xs": xs, "cell": cell, "weekend": weekend, "strip_y": strip_y, "strip_h": strip_h,
                    "title": title, "tw": tw, "note": note, "flags": flags, "fw": fw, "l_pt": l_pt, "when": when,
                    "events": events}
    return None


@form("calendar", "strip", original="classic", fits=lambda s: _cal_plan(s) is not None)
def calendar_strip(spec: dict, ctx: Ctx):
    """The month as one long strip of days across the slide, weeks a hair apart and weekends quiet; change windows
    and freezes run along the strip behind their days, milestones are ringed and workshops dotted, and every marked day
    is raised as a flag above the strip carrying its dates and name. The active event's flag is lit. For one to six
    events in one month."""
    from .signature import feature_panel
    p = _cal_plan(spec)
    if p is None:
        return hand_back("calendar", spec, ctx, "calendar 'strip' needs 1-6 events on days of the month whose flags find "
                         "room above the strip; drawn as the month grid")
    rec = ctx.deck.add("calendar", "Title Only")
    rec.meta["variant"] = "strip"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    sy, sh, cell, xs = p["strip_y"], p["strip_h"], p["cell"], p["xs"]
    if c.relief:
        strip = c.pressed("roundRect", L, sy, CW, sh, name="Month Strip", overlap_ok=True,
                          adj={"adj": int(min(50000, c.radius() / sh * 100000))})
    else:
        f_, l_, res = _band_fill(c)
        strip = c.shape("roundRect", L, sy, CW, sh, name="Month Strip", role="panel", fill_raw=f_, line_raw=l_, overlap_ok=True,
                        adj={"adj": int(min(50000, c.radius() / sh * 100000))})
        strip.fill = res
    # weekends: a quieter wash under each Saturday and Sunday pair
    shade = []
    run = sorted(p["weekend"])
    groups = []
    for d in run:
        if groups and d == groups[-1][-1] + 1:
            groups[-1].append(d)
        else:
            groups.append([d])
    for g in groups:
        x0, x1 = xs[g[0]] + 0.02, xs[g[-1]] + cell - 0.02
        shade.append(c.shape("roundRect", x0, sy + 0.08, x1 - x0, sh - 0.16, name=f"Weekend {g[0]}", role="decor",
                             overlap_ok=True, adj={"adj": 30000}, line_raw=NOLINE,
                             fill_raw=fx.linear([("000000" if c.dark else c.s["brand"], 0, 22 if c.dark else 6),
                                                 ("000000" if c.dark else c.s["brand"], 100, 12 if c.dark else 3)], 90)))
    bars, marks = [], []
    for e in p["events"]:
        if e["kind"] in ("window", "freeze"):
            col = c.s["risk"] if e["kind"] == "freeze" else lit
            x0, x1 = xs[e["d0"]] + 0.03, xs[e["d1"]] + cell - 0.03
            bh = sh - 0.22
            bar = c.shape("roundRect", x0, sy + 0.11, x1 - x0, bh, name=f"Event {e['i'] + 1} Bar", role="decor", overlap_ok=True,
                          adj={"adj": 50000}, fill_raw=fx.linear([(col, 0, 26 if c.dark else 20), (col, 100, 14 if c.dark else 10)], 0),
                          line_raw=c.line_xml(col, 1.5 if e["active"] else 1.0,
                                              alpha=100 if e["active"] else (85 if e["kind"] == "freeze" else 45)))
            bars.append((e, bar))
    nums = {}
    event_days = {e["d0"] for e in p["events"]}
    on_bar = {d for e in p["events"] if e["kind"] in ("window", "freeze") for d in range(e["d0"], e["d1"] + 1)}
    for d, x in xs.items():
        we = d in p["weekend"]
        nums[d] = c.text(x, sy + (sh - 0.3) / 2, cell, 0.3, str(d), name=f"Day {d} Number", size=12 if cell >= 0.33 else 11,
                         min_size=10.5, font_role="body_semibold" if d in event_days else "body",
                         color=_caption(c, strip.fill) if we and d not in on_bar else c.s["text"], align="ctr", anchor="ctr", max_lines=1,
                         fit=False, autofit=False, balance=False, container=strip.id)
    for e in p["events"]:
        cx_ = xs[e["d0"]] + cell / 2
        if e["kind"] == "milestone":
            ring = c.ring(cx_, sy + sh / 2, min(0.46, cell + 0.1), name=f"Event {e['i'] + 1} Ring", kind="outline", color=lit,
                          thickness=0.09, role="decor")[0]
            marks.append((e, ring))
        elif e["kind"] == "workshop":
            dot = c.shape("ellipse", cx_ - 0.045, sy + sh - 0.15, 0.09, 0.09, name=f"Event {e['i'] + 1} Dot", role="decor",
                          overlap_ok=True, fill=lit)
            marks.append((e, dot))
    flags = []
    for f in p["flags"]:
        e, box = f["e"], f["box"]
        here = e["active"]
        bx, by, bw, bh = box[0], box[1], box[2] - box[0], box[3] - box[1]
        if here:
            card = feature_panel(c, bx, by, bw, bh, name=f"Event {e['i'] + 1} Flag")
        else:
            card = c.panel(bx, by, bw, bh, name=f"Event {e['i'] + 1} Flag")
        on = {"container": card.id}
        risk = e["kind"] == "freeze"
        date = c.text(bx + 0.15, by + 0.12, bw - 0.3, 0.24, p["when"][e["i"]], name=f"Event {e['i'] + 1} Date", size=11,
                      min_size=11, font_role="body_semibold", spacing=1.15, max_lines=1, autofit=False, balance=False,
                      color=ON_LIT if here else (c.s["text"] if risk else c.accent_text), **on)
        lab = c.text(bx + 0.15, by + 0.36, bw - 0.3, bh - 0.48, e["label"], name=f"Event {e['i'] + 1} Label", size=p["l_pt"],
                     min_size=p["l_pt"], line_spacing=1.1, max_lines=2, balance=False,
                     color=ON_LIT if here else c.s["text"], **on)
        pole_col = c.s["risk"] if risk else (lit if here else c.s["text_muted"])
        pole = _fade(c, f["px"] - 0.012, box[3], 0.024, sy - box[3] + 0.02, pole_col, 90 if here or risk else 70, 25,
                     name=f"Event {e['i'] + 1} Pole", down=True)
        foot = c.shape("ellipse", f["px"] - 0.045, sy - 0.045, 0.09, 0.09, name=f"Event {e['i'] + 1} Foot", role="decor",
                       overlap_ok=True, fill=pole_col)
        flags.append((e, pole, foot, card, date, lab))
    month = c.text(L, sy + sh + 0.1, p["tw"] + 0.1, 0.4, p["title"], name="Calendar Month", size=20, min_size=20,
                   font_role="headline", anchor="ctr", max_lines=1, autofit=False, balance=False)
    note = c.text(L + p["tw"] + 0.4, sy + sh + 0.1, CW - p["tw"] - 0.4, 0.4, p["note"], name="Calendar Note", size=12,
                  min_size=12, color=_caption(c), anchor="ctr", max_lines=1, autofit=False, balance=False) if p["note"] else None
    # motion: the strip runs out across the month and the days count in, then each event marks its days and raises
    # its flag, in date order; the active one's flag breathes
    m.add(strip, "wipe", "after", direction="left", dur=900, level="subtle")
    for s_ in shade:
        m.add(s_, "fade", "with", delay=300, dur=500)
    for k, d in enumerate(sorted(nums)):
        m.add(nums[d], "fade", "with", delay=150 + 22 * k, dur=300, level="subtle")
    m.add(month, "fade", "with", delay=400, dur=400, level="subtle")
    m.add(note, "fade", "with", delay=600, dur=400)
    t = 1100
    for e, pole, foot, card, date, lab in flags:
        for e2, bar in bars:
            if e2 is e:
                m.add(bar, "wipe", "with", delay=t, dur=500, direction="left", level="subtle")
        for e2, mk in marks:
            if e2 is e:
                m.add(mk, "zoom_fade", "with", delay=t, dur=400, scale_from=0.3, level="subtle")
        m.add(foot, "zoom_fade", "with", delay=t + 150, dur=300, scale_from=0.3)
        m.add(pole, "wipe", "with", delay=t + 200, dur=400, direction="bottom", level="subtle")
        m.add(card, "float_up", "with", delay=t + 450, dur=450, offset=0.03, level="subtle")
        m.add(date, "fade", "with", delay=t + 550, dur=300, level="subtle")
        m.add(lab, "fade", "with", delay=t + 600, dur=350, level="subtle")
        if e["active"]:
            _halo_rect(c, m, card, delay=t + 900)
        t += 280
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== maturity: dial
def _dial_plan(spec: dict):
    lv = spec.get("levels")
    if not isinstance(lv, list) or not 3 <= len(lv) <= 6:
        return None
    if any(not isinstance(x, dict) or not str(x.get("title") or "").strip() for x in lv):
        return None
    n = len(lv)
    has_text = bool(lv[0].get("text"))
    if 0 < sum(1 for x in lv if x.get("text")) < n:
        return None
    raw = spec.get("current", 1)
    if raw in (0, False, None, "0", "none", "None"):
        return None                               # the dial needs somewhere to point; the staircase can stand unlit
    try:
        cur = int(raw) - 1
        tgt = int(spec.get("target", n)) - 1
    except (TypeError, ValueError):
        return None
    if not (0 <= cur < n and 0 <= tgt < n):
        return None
    here = str(spec.get("current_label") or "We are here")
    top = _top(spec)
    lead = str(spec.get("lead") or "").strip()
    cx = MID_X
    for t_pt, x_pt, h_pt in ((16, 12.5, 15), (15, 12, 14), (14, 11.5, 13.5), (13, 11, 13)):
        ctext = lv[cur].get("text") or ""
        if ctext and not _fits([ctext], "body", h_pt, 4.6, 3):
            continue
        ch = _h(ctext, "body", h_pt, 4.6, 1.12) if ctext else 0.0
        for ro in (2.7, 2.5, 2.35, 2.2, 2.05, 1.9, 1.75):
            under = 0.34 + 0.3 + (0.1 + ch if ctext else 0.0)
            cy = FLOOR - under - 0.02
            band = min(0.56, ro * 0.27)
            ra = ro + 0.22
            boxes, ok = {}, True
            sides = {"l": [], "r": [], "t": []}
            for i in range(n):
                phi = 180 + (i + 0.5) * 180 / n
                ax, ay = cx + ra * math.cos(math.radians(phi)), cy + ra * math.sin(math.radians(phi))
                # a level near the top of the dial is named above it, over its own segment
                side = "t" if 240 <= phi <= 300 else ("l" if phi < 270 else "r")
                sides[side].append((i, phi, ax, ay))
            def measure(i, w):
                th = _h(lv[i]["title"], "headline", t_pt, w, 1.02)
                xh = _h(lv[i].get("text"), "body", x_pt, w, 1.12) if has_text and i != cur else 0.0
                return th, xh, th + ((0.05 + xh) if xh else 0.0)
            tops = sorted(sides["t"], key=lambda q: q[2])
            cap = 3.4 if len(tops) == 1 else 2.6
            spans = []
            for i, phi, ax, ay in tops:
                w = min(cap, max(_one_line(lv[i]["title"], "headline", t_pt),
                                 _one_line(lv[i].get("text"), "body", x_pt) if has_text and i != cur else 0.0) + 0.08)
                if not _fits([lv[i]["title"]], "headline", t_pt, w, 2) or (has_text and i != cur and
                                                                            not _fits([lv[i]["text"]], "body", x_pt, w, 3)):
                    ok = False
                    break
                spans.append([i, ax - w / 2, ax + w / 2])
            if not ok:
                continue
            for k in range(1, len(spans)):                  # two names over the top stand apart, each over its segment
                lap = spans[k - 1][2] + 0.24 - spans[k][1]
                if lap > 0:
                    spans[k - 1][1] -= lap / 2
                    spans[k - 1][2] -= lap / 2
                    spans[k][1] += lap / 2
                    spans[k][2] += lap / 2
            for i, x0, x1 in spans:
                th, xh, h = measure(i, x1 - x0)
                near = 0.0 if x0 <= cx <= x1 else min(abs(x0 - cx), abs(x1 - cx))
                yb = cy - math.sqrt(max(0.0, ra * ra - near * near)) - 0.04
                boxes[i] = (x0, yb - h, x1, yb, th, xh, "ctr")
            for side in ("l", "r"):
                # from the top of the dial down: each label centred on its anchor, pushed down clear of the one above
                prev = top - 0.12
                for i, phi, ax, ay in sorted(sides[side], key=lambda q: q[3]):
                    w, h = 3.2, 0.0
                    for _ in range(3):
                        th, xh, h = measure(i, w)
                        y0 = max(ay - h / 2, prev + 0.12, top)
                        y1 = y0 + h
                        dy = max(0.0, cy - y1) if y1 < cy else 0.0
                        edge = math.sqrt(max(0.0, ra * ra - dy * dy)) if dy < ra else 0.0
                        w = min(3.2, (cx - edge - 0.04 - L) if side == "l" else (R - cx - edge - 0.04))
                    if w < 1.6 or not _fits([lv[i]["title"]], "headline", t_pt, w, 2) or \
                            (has_text and i != cur and not _fits([lv[i]["text"]], "body", x_pt, w, 3)):
                        ok = False
                        break
                    th, xh, h = measure(i, w)
                    y0 = max(ay - h / 2, prev + 0.12, top)
                    dy = max(0.0, cy - (y0 + h))
                    edge = math.sqrt(max(0.0, ra * ra - dy * dy)) if dy < ra else 0.0
                    if side == "l":
                        x1 = cx - edge - 0.04
                        boxes[i] = (x1 - w, y0, x1, y0 + h, th, xh, "r")
                    else:
                        x0 = cx + edge + 0.04
                        boxes[i] = (x0, y0, x0 + w, y0 + h, th, xh, "l")
                    prev = y0 + h
                    if y0 + h > FLOOR:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            if any(b[1] < top - 0.01 or b[0] < L - 0.01 or b[2] > R + 0.01 for b in boxes.values()):
                continue
            bl = list(boxes.values())
            if any(_hit(a_, b_, 0.08) for j, a_ in enumerate(bl) for b_ in bl[j + 1:]):
                continue
            under_box = (cx - 2.4, cy + 0.3, cx + 2.4, FLOOR)
            if any(_hit(b, under_box) for b in boxes.values()):
                continue
            lead_box = None
            if lead:
                for lx in (L, R - 3.3):
                    if not _fits([lead], "body", 14, 3.3, 4):
                        break
                    lh = _h(lead, "body", 14, 3.3, 1.15)
                    cand = (lx, top, lx + 3.3, top + lh)
                    near, _ = _box_dist((cx, cy), cand)
                    if near > ra + 0.1 and not any(_hit(cand, b, 0.15) for b in boxes.values()):
                        lead_box = cand
                        break
                if lead_box is None:
                    continue
            return {"lv": lv, "n": n, "cur": cur, "tgt": tgt, "here": here, "has_text": has_text, "cx": cx, "cy": cy, "ro": ro,
                    "band": band, "boxes": boxes, "t_pt": t_pt, "x_pt": x_pt, "h_pt": h_pt, "ctext": ctext, "ch": ch,
                    "lead": lead, "lead_box": lead_box}
    return None


@form("maturity", "dial", original="stairs", fits=lambda s: _dial_plan(s) is not None)
def maturity_dial(spec: dict, ctx: Ctx):
    """The levels as numbered segments of a half dial: the levels behind us a quieter green, the current one lit with
    the needle pointing at it, the target ringed, every level named round the outside of the dial and the current
    level's words set under the hub beneath the 'We are here' tag. Light climbs the rim as far as today. For three to
    six levels with somewhere to point."""
    p = _dial_plan(spec)
    if p is None:
        return hand_back("maturity", spec, ctx, "maturity 'dial' needs 3-6 titled levels, a current level and names that "
                         "fit round the dial; drawn as the staircase")
    rec = ctx.deck.add("maturity", "Title Only")
    rec.meta["variant"] = "dial"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    cx, cy, ro, band, n, cur, tgt = p["cx"], p["cy"], p["ro"], p["band"], p["n"], p["cur"], p["tgt"]
    d = 2 * ro
    gap = 1.6
    segs = []
    for i in range(n):
        a0 = 180 + i * 180 / n + gap / 2
        a1 = 180 + (i + 1) * 180 / n - gap / 2
        alpha = None
        if i == cur:
            col = lit
        elif i < cur:
            # behind us: deep green on a dark slide, a pale tint of the lit green on a light one - both on the green ramp
            col, alpha = (_done(c), None) if c.dark else (lit, 42)
        else:
            col = c.s["panel_line"] if c.dark else c.s["rule"]
        seg = c.arc(cx, cy, d, a0, a1 % 360 if a1 >= 360 else a1, name=f"Level {i + 1}", color=col, thickness=band / d,
                    alpha=alpha, effects_raw=fx.effects(fx.glow(lit, 8 * living.strength(c), 32)) if i == cur and c.dark else None)
        mid = math.radians(180 + (i + 0.5) * 180 / n)
        rm = ro - band / 2
        num = c.text(cx + rm * math.cos(mid) - 0.32, cy + rm * math.sin(mid) - 0.18, 0.64, 0.36, f"{i + 1:02d}",
                     name=f"Level {i + 1} Number", size=19, min_size=19, font_role="body_bold", align="ctr", anchor="ctr",
                     max_lines=1, color=c.s["text"] if alpha else c.ink(col), autofit=False, balance=False, fit=False,
                     container=seg.id)
        segs.append((seg, num, mid))
    target = None
    if tgt != cur:
        mid = segs[tgt][2]
        rm = ro - band / 2
        target = c.ring(cx + rm * math.cos(mid), cy + rm * math.sin(mid), band * 0.92, name="Target Ring", kind="outline",
                        color=c.s["accent"] if c.dark else c.s["brand"], thickness=0.1, role="decor")[0]
    # the needle: drawn in a box centred on the hub, so it turns about the hub
    ln = ro - band - 0.12
    mid = segs[cur][2]
    tip = (cx + ln * math.cos(mid), cy + ln * math.sin(mid))
    px, py = -math.sin(mid) * 0.075, math.cos(mid) * 0.075
    tail = (cx - 0.22 * math.cos(mid), cy - 0.22 * math.sin(mid))
    o = _Outline().move((tail[0] + px * 0.6, tail[1] + py * 0.6)).line(tip).line((tail[0] - px * 0.6, tail[1] - py * 0.6)).close()
    box = (cx - ln, cy - ln, cx + ln, cy + ln)
    needle = c.custom_shape(box[0], box[1], 2 * ln, 2 * ln, o.xml(box), name="Needle", role="diagram",
                            fill_raw=fx.linear([(lit, 0, 100), (lit, 100, 70)], 0), line_raw=NOLINE,
                            effects_raw=fx.effects(fx.glow(lit, 5 * living.strength(c), 30)) if c.dark else
                            fx.effects(fx.shadow("sm", "002C28")))
    needle.overlap_ok = True
    hub = c.ring(cx, cy, 0.5, name="Dial Hub", kind="foundational", color=c.s["brand"], thickness=0.24, role="diagram")[0]
    # the rim lights as far as today
    rim_path = living.arc(cx, cy, ro + 0.07, 180, 180 + (cur + 1) * 180 / n - gap / 2)
    rim = living.link(c, rim_path, name="Dial Rim", color=lit, width=1.4)
    labels = []
    for i in range(n):
        b = p["boxes"][i]
        x0, y0, x1, y1, th, xh, al = b
        # balanced, so no name or line of text ends on a lone word
        t = c.text(x0, y0, x1 - x0, th + 0.04, p["lv"][i]["title"], name=f"Level {i + 1} Title", size=p["t_pt"],
                   min_size=p["t_pt"], font_role="headline", line_spacing=1.02, align=al, max_lines=2,
                   color=c.accent_text if i == cur else c.s["text"])
        x = c.text(x0, y0 + th + 0.05, x1 - x0, xh + 0.04, p["lv"][i]["text"], name=f"Level {i + 1} Text", size=p["x_pt"],
                   min_size=p["x_pt"], line_spacing=1.12, align=al, max_lines=3,
                   color=c.s["text_secondary"]) if xh else None
        labels.append((t, x))
    tw = _one_line(p["here"].upper(), "body_bold", 11) * 1.12 + 0.4
    tag = c.shape("roundRect", cx - tw / 2, cy + 0.34, tw, 0.3, name="Here Tag", role="panel", fill=lit, adj={"adj": 50000},
                  overlap_ok=True, effects_raw=fx.effects(fx.glow(lit, 5 * living.strength(c), 30)) if c.dark else None)
    tag_t = c.text(cx - tw / 2, cy + 0.34, tw, 0.3, p["here"].upper(), name="Here Label", size=11, min_size=11,
                   font_role="body_bold", spacing=1.12, color=c.ink(lit), align="ctr", anchor="ctr", max_lines=1, fit=False,
                   autofit=False, balance=False, container=tag.id)
    ctext = c.text(cx - 2.3, cy + 0.74, 4.6, p["ch"] + 0.04, p["ctext"], name="Here Text", size=p["h_pt"], min_size=p["h_pt"],
                   line_spacing=1.12, align="ctr", max_lines=3, balance=False, color=c.s["text"]) if p["ctext"] else None
    lead = None
    if p["lead_box"]:
        lb = p["lead_box"]
        lead = c.text(lb[0], lb[1], lb[2] - lb[0], lb[3] - lb[1] + 0.04, p["lead"], name="Maturity Lead", size=14, min_size=14,
                      color=c.s["text_secondary"], max_lines=4, balance=False)
    # motion: the dial lands level by level, the needle sweeps to where we are, the tag and our words follow, the
    # target rings in; light keeps climbing the rim
    m.add(lead, "fade", "after", dur=400)
    m.add(hub, "zoom_fade", "after" if lead is None else "with", dur=400, scale_from=0.3, level="subtle")
    for i, (seg, num, _) in enumerate(segs):
        m.add(seg, "fade", "with", delay=150 + 160 * i, dur=450, level="subtle")
        m.add(num, "fade", "with", delay=250 + 160 * i, dur=350, level="subtle")
        t, x = labels[i]
        m.add(t, "fade", "with", delay=250 + 160 * i, dur=400, level="subtle")
        m.add(x, "fade", "with", delay=320 + 160 * i, dur=400)
    m.add(needle, "wheel", m.step, dur=900, level="subtle")
    m.add(rim, "wipe", "with", direction="left", dur=900)
    m.add(tag, "zoom_fade", "with", delay=700, dur=400, scale_from=0.5, level="subtle")
    m.add(tag_t, "fade", "with", delay=800, dur=300, level="subtle")
    m.add(ctext, "fade", "with", delay=900, dur=400, level="subtle")
    if target is not None:
        m.add(target, "zoom_fade", "with", delay=1100, dur=450, scale_from=0.5, level="subtle")
        living.halo(c, m, target, color=lit, pad=0.05, delay=1600)
    living.halo(c, m, hub, color=lit, pad=0.05, delay=1400)
    if rim_path.length() > 0.8:
        dots = living.packets(c, m, rim_path, name="Rim Light", color=lit, size=0.08, tail=2, speed=1.0, rest=1400, t0=0.5,
                              delay=1900)
        for dot in dots:
            c.place_before(dot, segs[0][0])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== agenda: clock
def _ag_items(spec: dict):
    items = spec.get("items")
    if not isinstance(items, list):
        return None
    out = [it if isinstance(it, str) else (it.get("title") if isinstance(it, dict) else None) for it in items]
    return None if any(not str(t or "").strip() for t in out) else [str(t) for t in out]


def _ag_active(spec: dict, n: int):
    a = spec.get("active")
    return a if isinstance(a, int) and not isinstance(a, bool) and 1 <= a <= n else None


def _ag_name(ctx: Ctx, labels, i: int) -> str:
    """An agenda whose items are the deck's chapters names them as the dividers do, so Morph grows each item into its
    divider."""
    return f"!!Chapter {i + 1}" if ctx.section_count == len(labels) else f"Agenda {i + 1} Item"


CLOCK_D = 5.0                                     # the ring of segments, at the left


def _clock_plan(spec: dict):
    labels = _ag_items(spec)
    if labels is None or not 2 <= len(labels) <= 7:
        return None
    n = len(labels)
    title = str(spec.get("headline") or i18n.t("agenda"))
    ls = tokens()["typography"]["line_spacing"]["headline"]
    tx = L + CLOCK_D + 0.6
    tw = 11.5 - tx                                # clear of the folio a magazine look sets top right
    hf = next((f for f in (textfit.fit(plain(title), "headline", tw * 72, 1.3 * 72, hi, lo, ls, max_lines=k)
                           for k, hi, lo in ((1, 40, 32), (2, 36, 30))) if f.fits and not f.broken_word), None)
    if hf is None:
        return None
    head_h = hf.height_pt / 72
    lead = str(spec.get("lead") or "").strip()
    lead_h = 0.0
    if lead:
        if not _fits([lead], "body", 16, tw, 2):
            return None
        lead_h = _h(lead, "body", 16, tw, 1.15)
    list_top = 0.62 + head_h + (0.16 + lead_h if lead else 0.0) + 0.4
    room = FLOOR - list_top
    nx = tx + 0.72
    nw = R - nx
    for t_pt in (26, 24, 22, 20, 18):
        if not _fits(labels, "headline", t_pt, nw, 2):
            continue
        hs = [_h(t, "headline", t_pt, nw, 1.02) for t in labels]
        pitch = min(0.95, room / n)
        if max(hs) + 0.14 > pitch:
            continue
        return {"labels": labels, "n": n, "title": title, "head_pt": hf.pt, "head_h": head_h, "lead": lead,
                "lead_h": lead_h, "tx": tx, "tw": tw, "nx": nx, "nw": nw, "t_pt": t_pt, "hs": hs, "pitch": pitch,
                "list_y": list_top + (room - pitch * n) / 2, "active": _ag_active(spec, n)}
    return None


@form("agenda", "clock", original="list", fits=lambda s: _clock_plan(s) is not None)
def agenda_clock(spec: dict, ctx: Ctx):
    """The agenda as a clock face at the left: one numbered segment per item round a Cato Ring, read clockwise from
    twelve, and the list at the right keyed by the same numbers. The item we are on, when given, is lit in both places
    and its number stands in the Ring's hole. For two to seven items."""
    p = _clock_plan(spec)
    if p is None:
        return hand_back("agenda", spec, ctx, "agenda 'clock' holds 2-7 items and a headline that fits beside the clock; "
                         "drawn as a list")
    rec = ctx.deck.add("agenda", "Title Only")
    rec.meta["variant"] = "clock"
    c, m = rec.canvas, Motion(rec, ctx)
    lit = _lit(c)
    n, act = p["n"], p["active"]
    head = c.title(p["title"], x=p["tx"], y=0.62, w=p["tw"], h=1.3, size=p["head_pt"], min_size=p["head_pt"], max_lines=2)
    tab = None                                    # the Brief look's tab stays over the headline (forms_story._move_tab)
    tab_old = next((e for e in c.elements if e.name == "Report Tab"), None)
    if tab_old is not None:
        c.remove(tab_old)
        tab = c.shape("rect", p["tx"], 0.4, 0.55, 0.06, name="Report Tab", role="decor", overlap_ok=True, fill=c.s["accent"])
    lead = c.text(p["tx"], 0.62 + p["head_h"] + 0.16, p["tw"], p["lead_h"] + 0.06, p["lead"], name="Agenda Lead", size=16,
                  min_size=16, color=c.s["text_secondary"], max_lines=2) if p["lead"] else None
    ccx, ccy = L + CLOCK_D / 2, (0.75 + FLOOR) / 2 + 0.05
    band = 0.62
    base = c.s["brand"] if c.dark else c.s["accent_soft"]
    gap = 2.4 if n > 2 else 3.0
    segs = []
    for i in range(n):
        a0 = 270 + i * 360 / n + gap / 2
        a1 = 270 + (i + 1) * 360 / n - gap / 2
        here = act == i + 1
        col = (c.s["accent"] if c.dark else c.s["brand"]) if here else base
        seg = c.arc(ccx, ccy, CLOCK_D, a0 % 360, a1 % 360, name=f"Agenda Segment {i + 1}", color=col, thickness=band / CLOCK_D,
                    role="decor",
                    effects_raw=fx.effects(fx.glow(lit, 8 * living.strength(c), 32)) if here and c.dark else None)
        mid = math.radians(270 + (i + 0.5) * 360 / n)
        rm = CLOCK_D / 2 - band / 2
        num = c.text(ccx + rm * math.cos(mid) - 0.32, ccy + rm * math.sin(mid) - 0.2, 0.64, 0.4, f"{i + 1:02d}",
                     name=f"Agenda Segment {i + 1} Number", size=20, min_size=20, font_role="headline", align="ctr",
                     anchor="ctr", max_lines=1, color=c.ink(col), autofit=False, balance=False, fit=False, container=seg.id)
        segs.append((seg, num))
    ring = c.ring(ccx, ccy, 2.5, name="Agenda Ring", kind="foundational", color=c.s["brand"], role="diagram")[0]
    big = c.text(ccx - 0.7, ccy - 0.38, 1.4, 0.76, f"{act:02d}", name="Agenda Current Number", size=40, min_size=40,
                 font_role="headline", align="ctr", anchor="ctr", max_lines=1, color=c.accent_text, autofit=False,
                 balance=False, fit=False) if act else None
    orbit = living.orbit(c, m, ccx, ccy, CLOCK_D - 2 * band - 0.42, name="Agenda Orbit", color=lit, alpha=45, period=40000)
    rows = []
    for i, t in enumerate(p["labels"]):
        y = p["list_y"] + i * p["pitch"]
        here = act == i + 1
        lh = textfit.first_line_pt(p["t_pt"], 1.02) / 72
        ny = y + (p["pitch"] - p["hs"][i]) / 2
        cyn = ny + lh / 2 + 0.01
        disc = None
        if here:
            disc = c.ring(p["tx"] + 0.24, cyn, 0.52, name=f"Agenda {i + 1} Disc", kind="disc", color=lit, role="diagram")[0]
        num = c.text(p["tx"] - 0.06, cyn - 0.2, 0.6, 0.4, f"{i + 1:02d}", name=f"Agenda {i + 1} Index", size=18, min_size=18,
                     font_role="headline", align="ctr", anchor="ctr", max_lines=1, autofit=False, balance=False, fit=False,
                     color=c.ink(lit) if here else c.accent_text, **({"container": disc.id} if disc else {}))
        title = c.text(p["nx"], ny, p["nw"], p["hs"][i] + 0.04, t, name=_ag_name(ctx, p["labels"], i), size=p["t_pt"],
                       min_size=p["t_pt"], font_role="headline", line_spacing=1.02, max_lines=2, balance=False,
                       color=c.s["text"] if (act is None or here) else c.s["text_secondary"])
        rows.append((disc, num, title))
    # motion: the clock face sweeps round, each segment and its line in the list arriving together; the item we are
    # on lights last and its number settles into the Ring
    m.add(tab, "fade", "after", dur=300)
    m.add(head, "fade", "after" if tab is None else "with", dur=500, level="subtle")
    m.add(lead, "fade", "with", delay=200, dur=400)
    m.add(ring, "zoom_fade", "with", delay=200, dur=500, scale_from=0.6, level="subtle")
    for i, (seg, num) in enumerate(segs):
        dl = 400 + 220 * i
        m.add(seg, "wheel", "with", delay=dl, dur=450, level="subtle")
        m.add(num, "fade", "with", delay=dl + 200, dur=300, level="subtle")
        disc, idx, title = rows[i]
        m.add(disc, "zoom_fade", "with", delay=dl + 100, dur=350, scale_from=0.4, level="subtle")
        m.add(idx, "fade", "with", delay=dl + 100, dur=300, level="subtle")
        m.add(title, "float_up", "with", delay=dl + 150, dur=450, offset=0.02, level="subtle")
    if act:
        m.add(big, "zoom_fade", "with", delay=400 + 220 * n, dur=500, scale_from=0.6, level="subtle")
        living.halo(c, m, rows[act - 1][0], color=lit, pad=0.06, delay=900 + 220 * n)
    if orbit is not None:
        c.place_before(orbit, segs[0][0])
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_EV_SHORT = [{"date": "2024", "title": "Pilot at two sites"},
             {"date": "2025", "title": "Every branch on the backbone", "highlight": True},
             {"date": "2026", "title": "Remote users move over"}]
_EV_TYPICAL = [{"date": "Jan", "title": "Pilot sites live", "text": "Rotterdam and Lyon go first."},
               {"date": "Mar", "title": "Twelve branches", "text": "One region at a time, a night each."},
               {"date": "May", "title": "VPN switched off", "text": "Remote users connect through the client.",
                "highlight": True},
               {"date": "Jul", "title": "Firewalls retired", "text": "The last boxes go back to the lessor."},
               {"date": "Sep", "title": "One policy", "text": "Sites and users share one rule base."}]
_EV_LONG = [{"date": "Q1 2026", "title": "Design workshop", "text": "Policy model agreed."},
            {"date": "Q2 2026", "title": "Pilot at two sites", "text": "Rotterdam and Lyon cut over."},
            {"date": "Q3 2026", "title": "Twelve branches", "text": "A region a week."},
            {"date": "Q4 2026", "title": "Remote users move", "text": "No more VPN.", "highlight": True},
            {"date": "Q1 2027", "title": "Firewalls retired", "text": "Leases end in March."},
            {"date": "Q2 2027", "title": "Cloud sites join", "text": "One connector each."},
            {"date": "Q3 2027", "title": "One policy", "text": "For every edge."}]

_MS12 = [{"label": "Jan", "title": "Design workshop"}, {"label": "Feb", "title": "Pilot sites"},
         {"label": "Mar", "title": "Wave one"}, {"label": "Apr", "title": "Wave two"},
         {"label": "May", "title": "Remote users"}, {"label": "Jun", "title": "VPN off"},
         {"label": "Jul", "title": "Wave three"}, {"label": "Aug", "title": "Firewalls out"},
         {"label": "Sep", "title": "Cloud sites"}, {"label": "Oct", "title": "Wave four"},
         {"label": "Nov", "title": "Audit"}, {"label": "Dec", "title": "One policy"}]
_MS7 = [{"label": "Q1", "title": "Design workshop", "text": "The policy model is agreed."},
        {"label": "Q2", "title": "Pilot sites live", "text": "Two branches on the backbone."},
        {"label": "Q3", "title": "Twelve branches", "text": "A region a week."},
        {"label": "Q4", "title": "Remote users move", "text": "The client replaces the VPN."},
        {"label": "Q1 2027", "title": "Firewalls retired", "text": "Leases end at the depots."},
        {"label": "Q2 2027", "title": "Cloud sites join", "text": "One connector per region."},
        {"label": "Q3 2027", "title": "One policy", "text": "Sites and users share rules."}]

SAMPLES = {
    ("timeline", "spine"): [
        {"headline": "Every branch joined *within two years*", "events": _EV_SHORT},
        {"headline": "Each step left the network *simpler* than before", "kicker": "Rollout", "events": _EV_TYPICAL},
        {"headline": "We reach *one policy* by the middle of next year", "kicker": "The plan",
         "events": _EV_LONG[:6], "source": "Project plan, version 3"},
    ],
    ("roadmap", "lanes"): [
        {"headline": "Two sites are live and the *branches* are next", "current": 3,
         "milestones": [dict(x, text=None) for x in _MS7[:5]]},
        {"headline": "Remote users move over *this quarter*", "kicker": "Where we are", "current": 4, "milestones": _MS7},
        {"headline": "Half the year is behind us and *the VPN is off*", "kicker": "The year", "current": 7,
         "milestones": _MS12, "lead": "Each wave moves one region over a single weekend.", "source": "Programme plan"},
    ],
    ("roadmap", "arcs"): [
        {"headline": "The pilot comes first and *one policy* follows", "current": 2,
         "milestones": [dict(x, text=None) for x in _MS7[:5]]},
        {"headline": "Each horizon builds on *the one before*", "kicker": "Horizons", "current": 2, "milestones": _MS7[:6],
         "lead": "Dates further out move as the waves land."},
        {"headline": "Nine milestones take us to *one policy*", "kicker": "The plan", "current": 4,
         "milestones": _MS12[:8] + [_MS12[11]], "source": "Programme plan"},
    ],
    ("gantt", "bands"): [
        {"headline": "Two workstreams carry the *pilot*",
         "rows": [{"label": "Pilot sites", "start": 1, "end": 3, "state": "done", "note": "Two sites"},
                  {"label": "Remote access", "start": 3, "end": 6, "state": "active", "note": "Client rollout"}],
         "weeks": 6},
        {"headline": "The branches move while *remote access* goes live", "kicker": "Rollout",
         "rows": [{"label": "Design", "start": 1, "end": 2, "state": "done", "note": "Policy model"},
                  {"label": "Branches", "bars": [{"start": 2, "end": 4, "state": "done", "label": "Wave one"},
                                                 {"start": 5, "end": 7, "state": "active", "label": "Wave two"}]},
                  {"label": "Remote access", "start": 3, "end": 6, "state": "active", "note": "Client to every user"},
                  {"label": "Firewalls", "start": 6, "end": 8, "state": "risk", "note": "Lease end"},
                  {"label": "Cloud sites", "start": 7, "end": 8, "state": "planned", "note": "Two regions"}],
         "weeks": 8, "today": 4.5},
        {"headline": "The year runs in *three phases*", "kicker": "Programme",
         "columns": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
         "phases": [{"name": "Prepare", "span": [1, 3]}, {"name": "Move", "span": [4, 9], "current": True},
                    {"name": "Retire", "span": [10, 12]}],
         "rows": [{"label": "Branches", "bars": [{"start": 2, "end": 4, "state": "done", "label": "Wave one"},
                                                 {"start": 5, "end": 8, "state": "active", "label": "Wave two"},
                                                 {"start": 9, "end": 11, "state": "planned", "label": "Wave three"}]},
                  {"label": "Remote access", "start": 3, "end": 7, "state": "active", "note": "Client rollout"},
                  {"label": "Firewalls", "start": 8, "end": 12, "state": "risk", "note": "Leases end"},
                  {"label": "Cloud sites", "start": 6, "end": 10, "state": "planned", "note": "Two regions"}],
         "milestones": [{"at": 4, "label": "Pilot signed off"}, {"at": 7, "label": "VPN off"},
                        {"at": 12, "label": "One policy"}],
         "today": 6.5, "source": "Programme plan"},
    ],
    ("calendar", "strip"): [
        {"headline": "The cutover lands on *one night* in June", "month": 6, "year": 2026,
         "events": [{"label": "Cutover night", "date": 18, "kind": "milestone"}]},
        {"headline": "Three windows carry the *June* move", "kicker": "Change plan", "month": "June", "year": 2026,
         "events": [{"label": "Branch window", "from": 8, "to": 12, "kind": "window", "active": True},
                    {"label": "Quarter-end freeze", "from": 24, "to": 30, "kind": "freeze"},
                    {"label": "Cutover night", "date": 18, "kind": "milestone"},
                    {"label": "Runbook workshop", "date": 3, "kind": "workshop"}],
         "note": "Windows open at 22:00 local time."},
        {"headline": "July holds *six* dates for the rollout", "kicker": "Change plan", "month": 7, "year": 2026,
         "events": [{"label": "Runbook workshop", "date": 2, "kind": "workshop"},
                    {"label": "Wave one window", "from": 6, "to": 10, "kind": "window"},
                    {"label": "Pilot review", "date": 14, "kind": "milestone"},
                    {"label": "Wave two window", "from": 15, "to": 21, "kind": "window", "active": True},
                    {"label": "VPN switched off", "date": 23, "kind": "milestone"},
                    {"label": "Month-end freeze", "from": 27, "to": 31, "kind": "freeze"}],
         "note": "All windows run overnight.", "source": "Change calendar"},
    ],
    ("maturity", "dial"): [
        {"headline": "We stand on the *middle* step", "current": 2,
         "levels": [{"title": "Separate tools"}, {"title": "One network"}, {"title": "One policy"}],
         "lead": "The plan moves every site and user to one policy."},
        {"headline": "Two levels behind us, *two* to go", "kicker": "Maturity", "current": 3, "target": 5,
         "levels": [{"title": "Separate tools", "text": "Each site runs its own boxes."},
                    {"title": "Shared backbone", "text": "Sites meet on one private network."},
                    {"title": "Unified policy", "text": "One rule base for sites and users."},
                    {"title": "Zero trust", "text": "Every session checked against identity."},
                    {"title": "Self-tuning", "text": "Policy follows risk as it changes."}]},
        {"headline": "Today we sit at level *three* of six", "kicker": "Maturity", "current": 3, "target": 5,
         "levels": [{"title": "Separate tools", "text": "Boxes at each site."},
                    {"title": "Shared backbone", "text": "One private network."},
                    {"title": "Unified policy", "text": "One rule base."},
                    {"title": "Zero trust", "text": "Identity on every session."},
                    {"title": "Self-tuning", "text": "Policy follows risk."},
                    {"title": "Autonomous", "text": "Fixes ship before tickets."}],
         "source": "Maturity review"},
    ],
    ("agenda", "clock"): [
        {"items": ["Where we are", "Where we go next"]},
        {"headline": "Today's session", "items": ["The network today", "Pilot results", "The rollout plan",
                                                  "Costs and savings", "Next steps"], "active": 2,
         "lead": "Ninety minutes, with time for questions after each part."},
        {"headline": "Two days on the new network", "items": ["Welcome", "The network today", "Pilot results",
                                                              "The rollout plan", "Security policy", "Costs and savings",
                                                              "Next steps"], "active": 7},
    ],
}
