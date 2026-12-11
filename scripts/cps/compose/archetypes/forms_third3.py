"""Draft layouts by group third3 (2.0): a second layout for eight kinds that are already wired in.

exercise:worksheet   a worksheet: the task at the top, each step a numbered prompt with an empty ruled answer box beside
                     it, what to bring back in a lit box at the foot, the minutes (and the groups) on a badge at the top
                     right, clear of the sheet
quiz:versus          exactly two choices as two large halves facing each other across a lit seam; the answer half lights
                     on its own click
persona:map          an empathy map: the person at the crossing (initial in a Ring, name, role), what they care about and
                     struggle with in the upper quarters, what to say and what to avoid in the lower ones
do_dont:grid         every rule its own tile, dos first, each tile led by its mark and its word, in a wrapping grid
whats_new:lead       the lead change large on a lit panel with its line in full, the others as a compact tagged list
spotlight:banner     the feature's name very large across a lit band, what and why in two columns under it, the steps as a
                     numbered strip at the foot
talk_track:prompter  a teleprompter: the say lines large and centred in a column, the beat's number and time in the left
                     margin, ask and show as small notes in the right margin; light reads along the first line
landscape:diagonal   the players along one rising diagonal (placed by the sum of their two scores), names alternating
                     above and below it on short ticks, ours lit with a halo; the axes' low ends at its foot, their high
                     ends at its head

Every layout plans from the measured words (`fits` asks whether a plan exists, the layout draws the plan) and is built
in all fourteen looks by `CPS_DRAFT_FORMS=draft_third3 python -m cps.formcheck exercise:worksheet quiz:versus
persona:map do_dont:grid whats_new:lead spotlight:banner talk_track:prompter landscape:diagonal`.
"""
from __future__ import annotations

import math
import random
import re

from ...core import emu
from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words and marks on the lit feature panel
TOP = 2.2                           # content starts here under a headline of up to two lines

_WORDS = {
    "en": {"minutes": "minutes", "minute": "minute", "bring": "Bring back", "answer": "Answer", "why": "Why",
           "note": "Note", "or": "or", "cares": "Cares about", "pains": "Struggles with", "say": "Say this",
           "avoid": "Avoid", "do": "Do", "dont": "Don't", "what": "What it is", "whyit": "Why it matters",
           "how": "How to use it", "ask": "Ask", "show": "Show"},
    "pt": {"minutes": "minutos", "minute": "minuto", "bring": "O que entregar", "answer": "Resposta", "why": "Por quê",
           "note": "Nota", "or": "ou", "cares": "Valoriza", "pains": "Dificuldades", "say": "Diga isto",
           "avoid": "Evite", "do": "Faça", "dont": "Não faça", "what": "O que é", "whyit": "Por que importa",
           "how": "Como usar", "ask": "Pergunte", "show": "Mostre"},
    "es": {"minutes": "minutos", "minute": "minuto", "bring": "Qué entregar", "answer": "Respuesta", "why": "Por qué",
           "note": "Nota", "or": "o", "cares": "Le importa", "pains": "Le cuesta", "say": "Diga esto",
           "avoid": "Evite", "do": "Haz", "dont": "No hagas", "what": "Qué es", "whyit": "Por qué importa",
           "how": "Cómo usarlo", "ask": "Pregunte", "show": "Muestre"},
    "fr": {"minutes": "minutes", "minute": "minute", "bring": "À rapporter", "answer": "Réponse", "why": "Pourquoi",
           "note": "Note", "or": "ou", "cares": "Ce qui compte", "pains": "Ce qui bloque", "say": "À dire",
           "avoid": "À éviter", "do": "À faire", "dont": "À ne pas faire", "what": "Ce que c'est",
           "whyit": "Pourquoi c'est utile", "how": "Comment s'en servir", "ask": "Demander", "show": "Montrer"},
}


# ================================================================== measuring and small parts
def _say(key: str) -> str:
    table = _WORDS.get(i18n.lang().split("-")[0].lower(), _WORDS["en"])
    return table.get(key, _WORDS["en"][key])


def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _fit(text, role: str, pt: float, w: float, lines: int, ls: float = 1.15) -> float | None:
    """The height of a text set at `pt` in a box `w` wide, or None when it runs past `lines` lines or breaks a word."""
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return None if len(m.lines) > lines or m.broken_word else m.height_pt / 72


def _lines(text, role: str, pt: float, w: float) -> int:
    return len(textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, 1.15).lines)


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _fl(pt: float, ls: float = 1.15) -> float:
    """The height of a text's first line: a mark centred on it sits level with the words."""
    return textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _floor(spec: dict) -> float:
    return 6.3 if spec.get("source") else 6.38


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _cell(c, *a, **kw):
    """An entry of the slide's own list set as text: marked tabular, as the table forms mark theirs."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _str(v) -> str:
    if isinstance(v, dict):
        v = v.get("text") or v.get("title") or ""
    return str(v or "").strip()


def _strs(v) -> list[str]:
    return [s for s in (_str(x) for x in (v or [])) if s] if isinstance(v, (list, tuple)) else []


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


def _yes(c, cx: float, cy: float, d: float, *, name: str, color: str, container: int | None = None):
    """A filled Ring: the mark of a thing to do, or of the right answer."""
    el = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=color, overlap_ok=True)
    el.container = container
    return el


def _no(c, cx: float, cy: float, d: float, *, name: str, color: str, container: int | None = None):
    """An open Ring crossed by a bar, drawn from two shapes: the mark of a thing not to do."""
    t = 0.12
    ring = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=f"{name} Ring", role="diagram", fill=color,
                   adj={"adj": int(t * 100000)}, overlap_ok=True)
    bw, bh = d * (1 - 2 * t) + 0.01, max(0.026, d * t * 0.95)
    bar = c.shape("rect", cx - bw / 2, cy - bh / 2, bw, bh, name=f"{name} Bar", role="diagram", fill=color, rot=45,
                  overlap_ok=True)
    ring.container = bar.container = container
    return ring, bar


def _numbered(c, cx: float, cy: float, d: float, n: int, *, name: str, color: str, ink: str, size: float = 12,
              container: int | None = None):
    """A Ring with the item's number in it."""
    ring = c.ring(cx, cy, d, name=f"{name} Ring", color=color, thickness=0.1, role="diagram")[0]
    ring.container = container
    num = c.text(cx - d / 2, cy - d / 2, d, d, str(n), name=f"{name} Number", size=size, min_size=size,
                 font_role="body_semibold", align="ctr", anchor="ctr", color=ink, fit=False, autofit=False,
                 balance=False, container=ring.id)
    return ring, num


def _label(c, x: float, y: float, w: float, text: str, *, name: str, color: str, container: int | None = None,
           align: str = "l", size: float = 11):
    """A small capitalised label over a block of words."""
    return c.text(x, y, w, 0.24, plain(text).upper(), name=name, size=size, min_size=size, font_role="body_semibold",
                  color=color, spacing=1.4, fit=False, autofit=False, max_lines=1, balance=False, align=align,
                  container=container)


def _adj(c, w: float, h: float, key: str = "adj") -> dict:
    return {key: int(min(50000, c.radius() / max(0.01, min(w, h)) * 100000))}


def _glow(c, m, el, box, *, prst: str, adj: dict | None = None, delay: int = 0, period: int = 3600):
    """A halo drawn to a box of our own (the tab's halo stops at the sheet's edge): it breathes as living.halo does."""
    color = _lit(c)
    s = living.strength(c)
    x, y, w, h = box
    hal = c.shape(prst, x, y, w, h, name=f"{el.name} Halo", role="decor", overlap_ok=True, adj=adj,
                  fill_raw="<a:noFill/>",
                  line_raw=f'<a:ln w="{int(1.1 * 12700)}"><a:solidFill>{fx.tint(color, 60, 40, 70 if c.dark else 55)}'
                           f'</a:solidFill></a:ln>',
                  effects_raw=fx.effects(fx.glow(color, (7 + 4 * s) if c.dark else 4, min(55, 40 * s) if c.dark else 22)))
    hal.container = el.container
    hal.meta["decor"] = "light"
    c.place_before(hal, el)
    living.animate_halo(m, hal, delay=delay, period=period)
    return hal


# ================================================================== exercise: worksheet
def _mins(spec: dict):
    """(numeral, share of an hour, unit word) from `minutes`, or None when it names no number."""
    raw = spec.get("minutes")
    txt = plain(str(raw if raw is not None else "")).strip()
    mt = re.search(r"\d+(?:[.,]\d+)?", txt)
    if not mt:
        return None
    v = float(mt.group(0).replace(",", "."))
    if v <= 0:
        return None
    num = str(int(v)) if re.fullmatch(r"\d+(?:[.,]0+)?", txt) else mt.group(0)
    return num, min(1.0, v / 60), _say("minute" if v == 1 else "minutes")


def _exercise(spec: dict):
    return _str(spec.get("task")), _mins(spec), _strs(spec.get("steps")), _str(spec.get("output")), _str(spec.get("groups"))


WS_PAD = 0.22                       # the sheet's inner margin
WS_ND = 0.36                        # a step's number Ring
WS_PW = 4.2                         # the prompt column
WS_ROW = 0.4                        # the least height of a step's row: its answer box
WS_RGAP = 0.08                      # between rows
WS_LINE = 0.3                       # between the writing lines in an answer box
WS_INSET = 0.3                      # the tab's distance from the sheet's right edge
WS_LIFT = 0.16                      # the tab stands this far clear of the sheet's top edge, its halo too
_WS_TIERS = ((28, 17, 16), (26, 17, 16), (26, 16, 15), (24, 16, 15), (24, 15, 14), (22, 15, 14), (22, 14, 13),
             (20, 14, 13))


def _ws_tab(mins, groups: str):
    """The tab's size: the minutes as a numeral with its unit beside it, the groups (when given) on a line under them."""
    num, _, unit = mins
    npt, upt, gpt = 26, 10.5, 11.5
    nw = _one_line(num, "headline", npt) + 0.04
    uw = _one_line(unit.upper(), "body_semibold", upt, 1.3) + 0.04
    w = max(1.4, 0.24 + nw + 0.08 + uw + 0.24)
    gh = 0.0
    if groups:
        gw = _one_line(groups, "body_semibold", gpt) + 0.06
        if gw + 0.4 <= 2.6:
            w = max(w, gw + 0.4)
            gh = textfit.text_height_pt(1, "body_semibold", gpt, 1.05) / 72
        else:
            w = 2.6
            gh = _fit(groups, "body_semibold", gpt, w - 0.4, 2, 1.05)
            if gh is None:
                return None
    nh = textfit.text_height_pt(1, "headline", npt, 0.9) / 72 + 0.04
    top = 0.08 + nh + 0.05
    h = top + (0.07 + gh + 0.1 if groups else 0.06)
    return {"w": w, "h": h, "npt": npt, "upt": upt, "gpt": gpt, "nw": nw, "uw": uw, "nh": nh, "gh": gh, "top": top,
            "num": num, "unit": unit.upper()}


def _ws_plan(spec: dict):
    task, mins, steps, out, groups = _exercise(spec)
    if not task or mins is None or len(steps) > 4 or len(steps) != len(spec.get("steps") or []):
        return None
    tab = _ws_tab(mins, groups)
    if tab is None:
        return None
    room = _floor(spec) - TOP
    tw = CW - tab["w"] - WS_INSET - 0.5               # the task, clear of the tab
    inner = CW - 2 * WS_PAD
    lab = _say("bring").upper()
    lab_w = _one_line(lab, "body_semibold", 11, 1.4) + 0.56
    for tpt, spt, opt in _WS_TIERS:
        th = _fit(task, "headline", tpt, tw, 2 if steps else 3, 1.0)
        sh = [_fit(s, "body", spt, WS_PW, 2) for s in steps]
        oh = _fit(out, "body", opt, inner - 0.3 - lab_w, 2) if out else 0.0
        if th is None or None in sh or oh is None:
            continue
        head = max(th + 0.18, tab["h"] + WS_LIFT)
        rows = [max(WS_ROW, h + 0.14) for h in sh]
        foot = max(0.5, oh + 0.26) if out else 0.0
        body = (sum(rows) + WS_RGAP * (len(rows) - 1)) if steps else 1.1
        sheet = WS_PAD + body + (0.2 + foot if out else 0.0) + WS_PAD
        if head + sheet <= room:
            spare = room - head - sheet
            if steps:                                  # the answer boxes take the room, up to a generous size each
                most = 1.25 if len(rows) > 1 else 2.0          # a lone step's box is most of the sheet
                grow = min(spare * 0.85 / len(rows), max(0.0, most - min(rows)))
                rows = [r + grow for r in rows]
                body = sum(rows) + WS_RGAP * (len(rows) - 1)
            else:
                body += min(spare * 0.85, 1.6)
            sheet = WS_PAD + body + (0.2 + foot if out else 0.0) + WS_PAD
            return {"task": task, "mins": mins, "steps": steps, "out": out, "groups": groups, "tab": tab, "tw": tw,
                    "tpt": tpt, "spt": spt, "opt": opt, "th": th, "sh": sh, "oh": oh, "head": head, "rows": rows,
                    "foot": foot, "body": body, "sheet": sheet, "lab": lab, "lab_w": lab_w, "room": room,
                    "H": head + sheet}
    return None


def _answer_box(c, x: float, y: float, w: float, h: float, *, name: str, container: int):
    """An empty answer box: a dashed outline over the faintest tint, with writing lines from its foot upwards."""
    muted = c.s["text_muted"]
    box = c.shape("roundRect", x, y, w, h, name=name, role="decor", adj=_adj(c, w, h),
                  line_raw=c.line_xml(muted, 1.0, dash="dash", alpha=75),
                  fill_raw=fx.linear([(muted, 0, 7 if c.dark else 5), (muted, 100, 2)], 90))
    box.container = container
    box.overlap_ok = True
    n = max(1, int((h - 0.2) / WS_LINE))
    lines = [_rule(c, x + 0.18, y + h - 0.14 - k * WS_LINE, w - 0.36, name=f"{name} Line {k + 1}", alpha=38,
                   container=container) for k in range(n)]
    return box, lines


@form("exercise", "worksheet", original="card", fits=lambda s: _ws_plan(s) is not None)
def exercise_worksheet(spec: dict, ctx: Ctx):
    """A worksheet the room fills in: the task at the top, each step a numbered prompt with an empty ruled answer box
    beside it, and what to bring back in a lit box at the foot of the sheet. The minutes stand on a badge over the sheet's
    top right, with the groups under them. For an exercise whose steps each ask for something written down."""
    from .signature import feature_panel
    p = _ws_plan(spec)
    if p is None:
        return hand_back("exercise", spec, ctx, "exercise 'worksheet' needs the minutes as a number and up to four "
                         "short steps; drawn as the card")
    rec = ctx.deck.add("exercise", "Title Only")
    rec.meta["variant"] = "worksheet"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    tab = p["tab"]
    y0 = TOP + max(0.0, (p["room"] - p["H"]) / 2) - 0.04
    sy = y0 + p["head"]                                # the sheet's top edge
    task = c.text(L, sy - 0.18 - p["th"], p["tw"], p["th"] + 0.06, p["task"], name="Task", size=p["tpt"],
                  min_size=p["tpt"], font_role="headline", line_spacing=1.0, max_lines=3, anchor="b")
    sheet = c.panel(L, sy, CW, p["sheet"], name="Worksheet")
    on = {"container": sheet.id}
    # ---- the tab: a badge over the sheet's top right, a gutter clear of its edge (2.0 review: standing on the edge,
    # its halo and shadow overlapped the sheet by a few points)
    tx, tw_, th_ = R - WS_INSET - tab["w"], tab["w"], tab["h"]
    ty = sy - WS_LIFT - th_
    brand = c.s["brand"]
    ink = c.ink(brand)
    tab_el = c.shape("roundRect", tx, ty, tw_, th_, name="Minutes Tab", role="panel", fill=brand,
                     adj={"adj": int(min(50000, c.radius(0.12) / min(tw_, th_) * 100000))}, overlap_ok=True)
    row_w = tab["nw"] + 0.08 + tab["uw"]
    nx = tx + (tw_ - row_w) / 2
    numeral = c.text(nx, ty + 0.08, tab["nw"], tab["nh"], tab["num"], name="Minutes Numeral", size=tab["npt"],
                     min_size=tab["npt"], font_role="headline", color=ink, anchor="ctr", line_spacing=0.9,
                     fit=False, autofit=False, balance=False, container=tab_el.id)
    unit = c.text(nx + tab["nw"] + 0.08, ty + 0.08, tab["uw"], tab["nh"], tab["unit"], name="Minutes Unit",
                  size=tab["upt"], min_size=tab["upt"], font_role="body_semibold", color=ink, spacing=1.3, anchor="ctr",
                  fit=False, autofit=False, balance=False, container=tab_el.id)
    tab_parts = [numeral, unit]
    if p["groups"]:
        tab_parts.append(_rule(c, tx + 0.2, ty + tab["top"] + 0.02, tw_ - 0.4, name="Tab Rule", color=ink, alpha=45,
                               container=tab_el.id))
        tab_parts.append(c.text(tx + 0.2, ty + tab["top"] + 0.06, tw_ - 0.4, tab["gh"] + 0.04, p["groups"],
                                name="Groups", size=tab["gpt"], min_size=tab["gpt"], font_role="body_semibold",
                                color=ink, align="ctr", line_spacing=1.05, max_lines=2, balance=False,
                                container=tab_el.id))
    # ---- the steps: a numbered prompt, an empty ruled box beside it
    lit = _lit(c)
    x0 = L + WS_PAD
    ax = x0 + WS_ND + 0.22 + WS_PW + 0.3
    aw = R - WS_PAD - ax
    y = sy + WS_PAD
    rows = []
    if p["steps"]:
        for i, (s, rh) in enumerate(zip(p["steps"], p["rows"])):
            ph = p["sh"][i]
            py = y + min((rh - ph) / 2, 0.1)
            ring, num = _numbered(c, x0 + WS_ND / 2, py + _fl(p["spt"]) / 2, WS_ND, i + 1, name=f"Step {i + 1}",
                                  color=lit, ink=c.s["text"], size=12, container=sheet.id)
            prompt = c.text(x0 + WS_ND + 0.22, py, WS_PW, ph + 0.06, s, name=f"Step {i + 1} Prompt", size=p["spt"],
                            min_size=p["spt"], color=c.s["text"], max_lines=2, balance=False, **on)
            box, lines = _answer_box(c, ax, y, aw, rh, name=f"Step {i + 1} Answer", container=sheet.id)
            rows.append((ring, num, prompt, box, lines))
            y += rh + WS_RGAP
        y -= WS_RGAP
    else:
        box, lines = _answer_box(c, x0, y, CW - 2 * WS_PAD, p["body"], name="Answer", container=sheet.id)
        rows.append((None, None, None, box, lines))
        y += p["body"]
    foot = []
    if p["out"]:
        fy, fh = y + 0.2, p["foot"]
        fw = CW - 2 * WS_PAD
        panel = feature_panel(c, x0, fy, fw, fh, name="Bring Back")
        panel.container = sheet.id
        lab = c.text(x0 + 0.28, fy, p["lab_w"] - 0.28, fh, p["lab"], name="Bring Back Label", size=11, min_size=11,
                     font_role="body_semibold", color=WHITE, spacing=1.4, anchor="ctr", fit=False, autofit=False,
                     balance=False, container=panel.id)
        div = _rule(c, x0 + p["lab_w"] - 0.2, fy + 0.14, fh - 0.28, name="Bring Back Divider", vertical=True, color=WHITE,
                    alpha=45, container=panel.id)
        txt = c.text(x0 + p["lab_w"], fy, fw - p["lab_w"] - 0.3, fh, p["out"], name="Bring Back Text", size=p["opt"],
                     min_size=p["opt"], color=WHITE, anchor="ctr", max_lines=2, balance=False, container=panel.id)
        foot = [panel, lab, div, txt]

    # ---- motion: the task, the sheet with its tab, the steps in order with their boxes, then the box at the foot
    m.add(task, "fade", "after", dur=500)
    m.add(sheet, "float_up", "with", delay=150, dur=560, offset=0.02, level="subtle")
    m.add(tab_el, "wipe", "with", direction="bottom", delay=420, dur=420, level="subtle")
    for j, e in enumerate(tab_parts):
        m.add(e, "fade", "with", delay=620 + j * 60, dur=340)
    for i, (ring, num, prompt, box, lines) in enumerate(rows):
        dl = i * 200
        first = "after" if i == 0 else "with"
        if ring is not None:
            m.add(ring, "zoom_fade", first, delay=dl, dur=360, scale_from=0.5)
            m.add(num, "fade", "with", delay=dl + 100, dur=280)
            m.add(prompt, "fade", "with", delay=dl + 80, dur=400, level="subtle")
            m.add(box, "wipe", "with", direction="left", delay=dl + 160, dur=420, level="subtle")
        else:
            m.add(box, "wipe", first, direction="left", dur=520, level="subtle")
        for k, ln in enumerate(lines):
            m.add(ln, "wipe", "with", direction="left", delay=dl + 300 + k * 60, dur=360)
    if foot:
        m.add(foot[0], "zoom_fade", "after", dur=520, scale_from=0.94, level="subtle")
        for j, e in enumerate(foot[1:]):
            m.add(e, "fade", "with", delay=200 + j * 70, dur=380, level="subtle" if e is foot[-1] else "standard")
    pad = 0.06
    _glow(c, m, tab_el, (tx - pad, ty - pad, tw_ + 2 * pad, th_ + 2 * pad), prst="roundRect",
          adj={"adj": int(min(50000, (c.radius(0.12) + pad) / min(tw_ + 2 * pad, th_ + 2 * pad) * 100000))}, delay=700)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== quiz: versus
def _quiz(spec: dict):
    q = _str(spec.get("question"))
    ch = _strs(spec.get("choices"))
    a = spec.get("answer")
    if isinstance(a, str) and a.strip():
        t = a.strip()
        a = int(t) if t.isdigit() else (ord(t[0].upper()) - 64 if len(t) == 1 and t.isalpha() else None)
    a = a if isinstance(a, int) and not isinstance(a, bool) and 1 <= a <= len(ch) else None
    return q, ch, a, _str(spec.get("explain"))


def _letter(i: int) -> str:
    return chr(65 + i)


def _why(ans) -> str:
    return (f"{_say('why')} {_letter(ans - 1)}" if ans else _say("note")).upper()


VS_SEAM = 1.04                      # the seam between the two halves
VS_PAD = 0.42                       # a half's inner margin
VS_BADGE = 0.66                     # the word between them
_VS_TIERS = ((36, 32, 0.92), (34, 30, 0.88), (32, 28, 0.84), (30, 26, 0.8), (28, 24, 0.76), (26, 22, 0.72),
             (24, 20, 0.68))


def _vs_plan(spec: dict):
    q, ch, ans, expl = _quiz(spec)
    if not q or len(ch) != 2 or len(spec.get("choices") or []) != 2:
        return None
    room = _floor(spec) - TOP
    hw = (CW - VS_SEAM) / 2
    iw = hw - 2 * VS_PAD
    why = _why(ans)
    why_w = _one_line(why, "body_semibold", 12, 1.4) + 0.36
    tag_w = _one_line(_say("answer").upper(), "body_semibold", 11, 1.4) + 0.1
    ept, eh = 16, 0.0
    if expl:
        eh = _fit(expl, "body", 16, CW - why_w, 2)
        if eh is None:
            ept, eh = 15, _fit(expl, "body", 15, CW - why_w, 3)
        if eh is None:
            return None
    # stacked: each letter's Ring over its words; facing: the Rings face each other across the seam, the words outside
    for facing in (False, True):
        for qpt, cpt, d in _VS_TIERS:
            qh = _fit(q, "headline", qpt, CW - 1.2, 3, 1.0)
            chs = [_fit(t, "body_semibold", cpt, iw - (d + 0.3 if facing else 0.0), 4 if facing else 3, 1.1) for t in ch]
            if qh is None or None in chs:
                continue
            half = (2 * VS_PAD + max(d, max(chs)) + 0.1) if facing else (VS_PAD + d + 0.28 + max(chs) + VS_PAD)
            H = qh + 0.42 + half + (0.36 + eh if expl else 0.0)
            if H <= room:
                grow = min(0.9 if not facing else 0.6, (room - H) * 0.6)
                return {"q": q, "ch": ch, "ans": ans, "expl": expl, "hw": hw, "iw": iw, "qpt": qpt, "cpt": cpt, "d": d,
                        "qh": qh, "chs": chs, "ept": ept, "eh": eh, "half": half + grow, "H": H + grow, "why": why,
                        "why_w": why_w, "tag_w": tag_w, "room": room, "facing": facing,
                        "tw": iw - (d + 0.3 if facing else 0.0)}
    return None


@form("quiz", "versus", original="tiles", fits=lambda s: _vs_plan(s) is not None)
def quiz_versus(spec: dict, ctx: Ctx):
    """Two choices as two large halves facing each other across a lit seam, the question above them, the word or
    where the seam crosses the middle. When the spec names the answer, that half lights on its own click, so the room
    can pick a side first. Only for a question with exactly two choices."""
    from .signature import feature_panel
    p = _vs_plan(spec)
    if p is None:
        return hand_back("quiz", spec, ctx, "quiz 'versus' holds exactly two short choices; drawn as tiles")
    rec = ctx.deck.add("quiz", "Title Only")
    rec.meta["variant"] = "versus"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    hw, d, half = p["hw"], p["d"], p["half"]
    y = TOP + max(0.0, (p["room"] - p["H"]) / 2) - 0.04
    qel = c.text(L + 0.6, y, CW - 1.2, p["qh"] + 0.06, p["q"], name="Question", size=p["qpt"], min_size=p["qpt"],
                 font_role="headline", line_spacing=1.0, max_lines=3, align="ctr")
    hy = y + p["qh"] + 0.42
    lit = _lit(c)
    block = d + 0.28 + max(p["chs"])
    by = hy + (half - block) / 2                      # the ring and words sit in the middle of each half
    halves, reveal = [], []
    facing = p["facing"]
    for i, txt in enumerate(p["ch"]):
        x = L + i * (hw + VS_SEAM)
        tile = c.panel(x, hy, hw, half, name=f"Choice {_letter(i)}")
        if facing:                                     # the Rings face each other across the seam
            cx = x + hw - VS_PAD - d / 2 if i == 0 else x + VS_PAD + d / 2
            cy = hy + half / 2
            wx = x + VS_PAD if i == 0 else cx + d / 2 + 0.3
            wy, wh, align, anchor = hy + VS_PAD, half - 2 * VS_PAD, "r" if i == 0 else "l", "ctr"
        else:
            cx, cy = x + hw / 2, by + d / 2
            wx, wy, wh, align, anchor = x + VS_PAD, by + d + 0.28, p["chs"][i] + 0.08, "ctr", "t"
        ring = c.ring(cx, cy, d, name=f"Choice {_letter(i)} Ring", color=lit, thickness=0.08, role="diagram")[0]
        ring.container = tile.id
        let = c.text(cx - d / 2, cy - d / 2, d, d, _letter(i), name=f"Choice {_letter(i)} Letter", size=round(d * 34),
                     min_size=round(d * 34), font_role="headline", color=c.s["text"], align="ctr", anchor="ctr",
                     fit=False, autofit=False, balance=False, container=tile.id)
        words = c.text(wx, wy, p["tw"], wh, txt, name=f"Choice {_letter(i)} Text", size=p["cpt"], min_size=p["cpt"],
                       font_role="body_semibold", color=c.s["text"], align=align, anchor=anchor, line_spacing=1.1,
                       max_lines=4, container=tile.id)
        halves.append((tile, ring, let, words))
        if p["ans"] == i + 1:
            for e in (let, words):
                e.meta["under_glass"] = True           # the lit copy lies over these words on purpose
            glass = feature_panel(c, x, hy, hw, half, name="Answer", overlap_ok=True)
            disc = _yes(c, cx, cy, d + 0.04, name="Answer Mark", color=WHITE, container=glass.id)
            alet = c.text(cx - d / 2, cy - d / 2, d, d, _letter(i), name="Answer Letter", size=round(d * 34),
                          min_size=round(d * 34), font_role="headline", color="006F53", align="ctr", anchor="ctr",
                          fit=False, autofit=False, balance=False, container=disc.id)
            word = _say("answer").upper()
            if facing:                                 # the word under the lit Ring
                gx, gy, galign = cx - p["tag_w"] / 2, cy + d / 2 + 0.08, "ctr"
            else:                                      # the word in the half's outer top corner
                gx, gy, galign = (x + 0.24, hy + 0.2, "l") if i == 0 else (x + hw - 0.24 - p["tag_w"], hy + 0.2, "r")
            tag = c.text(gx, gy, p["tag_w"], 0.26, word, name="Answer Tag", size=11, min_size=11,
                         font_role="body_semibold", color=WHITE, spacing=1.4, align=galign, fit=False, autofit=False,
                         balance=False, container=glass.id)
            aw = c.text(wx, wy, p["tw"], wh, txt, name="Answer Text", size=p["cpt"], min_size=p["cpt"],
                        font_role="body_semibold", color=WHITE, align=align, anchor=anchor, line_spacing=1.1,
                        max_lines=4, container=glass.id)
            for e in (alet, tag, aw):
                e.overlap_ok = True
            alet.meta["tabular"] = aw.meta["tabular"] = True     # the lit copy repeats the choice: its words count once
            reveal = [glass, disc, alet, tag, aw]
    # ---- the seam: a lit line broken by the word between the halves, light running along it
    sx = L + hw + VS_SEAM / 2
    mid = hy + half / 2
    badge = c.panel(sx - VS_BADGE / 2, mid - VS_BADGE / 2, VS_BADGE, VS_BADGE, name="Seam Badge", prst="ellipse")
    bring = c.ring(sx, mid, VS_BADGE, name="Seam Badge Ring", color=lit, thickness=0.06, role="diagram")[0]
    bring.container = badge.id
    orw = c.text(sx - VS_BADGE / 2, mid - VS_BADGE / 2, VS_BADGE, VS_BADGE, _say("or"), name="Seam Word", size=16,
                 min_size=16, font_role="body_semibold", color=c.s["text"], align="ctr", anchor="ctr", fit=False,
                 autofit=False, balance=False, container=badge.id)
    segs = []
    for k, (a, b) in enumerate(((hy + 0.18, mid - VS_BADGE / 2 - 0.1), (mid + VS_BADGE / 2 + 0.1, hy + half - 0.18))):
        if b - a > 0.25:
            path = living.Path.line((sx, a), (sx, b))
            segs.append((living.link(c, path, name=f"Seam {k + 1}", color=lit, width=1.4), path))
    ex = ()
    if p["expl"]:
        ey = hy + half + 0.36
        elab = c.text(L, ey + _fl(p["ept"]) / 2 - 0.13, p["why_w"] - 0.2, 0.26, p["why"], name="Explain Label", size=12,
                      min_size=12, font_role="body_semibold", color=c.accent_text, spacing=1.4, fit=False,
                      autofit=False, balance=False)
        etxt = c.text(L + p["why_w"], ey, CW - p["why_w"], p["eh"] + 0.06, p["expl"], name="Explain Text",
                      size=p["ept"], min_size=p["ept"], color=c.s["text_secondary"], max_lines=3, balance=False)
        ex = (elab, etxt)

    # ---- motion: the question; the halves come in from either side; the seam draws; the answer on its own click
    m.add(qel, "fade", "after", dur=500)
    for i, (tile, ring, let, words) in enumerate(halves):
        dl = i * 220
        m.add(tile, "zoom_fade", "after" if i == 0 else "with", delay=dl, dur=520, scale_from=0.96, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl + 160, dur=380, scale_from=0.5)
        m.add(let, "fade", "with", delay=dl + 220, dur=300)
        m.add(words, "fade", "with", delay=dl + 200, dur=420, level="subtle")
    m.add(badge, "zoom_fade", "with", delay=420, dur=420, scale_from=0.5)
    m.add(bring, "wheel", "with", delay=480, dur=600)
    m.add(orw, "fade", "with", delay=560, dur=320)
    for k, (el, path) in enumerate(segs):
        m.add(el, "wipe", "with", direction="top" if k == 0 else "bottom", delay=520, dur=480)
        if path.length() >= 1.0:
            living.packets(c, m, path, name=f"Seam {k + 1} Light", size=0.1, speed=0.9, rest=1400, tail=2,
                           delay=1100 + k * 500,
                           avoid=[(sx - VS_BADGE / 2, mid - VS_BADGE / 2, sx + VS_BADGE / 2, mid + VS_BADGE / 2)])
    if reveal:
        glass, disc, alet, tag, aw = reveal
        m.add(glass, "zoom_fade", "click", dur=550, scale_from=0.95, level="subtle")
        m.add(disc, "zoom_fade", "with", delay=200, dur=380, scale_from=0.4, level="subtle")
        m.add(alet, "fade", "with", delay=260, dur=300, level="subtle")
        m.add(aw, "fade", "with", delay=180, dur=380, level="subtle")
        m.add(tag, "fade", "with", delay=320, dur=320, level="subtle")
        for j, e in enumerate(ex):
            m.add(e, "fade", "with", delay=420 + j * 80, dur=420, level="subtle")
    else:
        for j, e in enumerate(ex):
            m.add(e, "fade", "after" if j == 0 else "with", delay=j * 80, dur=420)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== persona: map
def _persona(spec: dict):
    pr = spec.get("persona")
    if isinstance(pr, str):
        pr = {"name": pr}
    pr = pr if isinstance(pr, dict) else {}
    name, role, about = _str(pr.get("name")), _str(pr.get("role")), _str(pr.get("about"))
    return {"name": name, "role": role, "about": about, "initial": next((ch.upper() for ch in name if ch.isalpha()), "?"),
            "cares": _strs(spec.get("cares")), "pains": _strs(spec.get("pains")), "say": _strs(spec.get("say")),
            "avoid": _strs(spec.get("avoid"))}


def _quoted(t: str) -> str:
    t = t.strip().strip('"“”')
    return f"“{t}”"


PM_CC = 3.3                         # the centre column the person stands in
PM_GAP = 0.36                       # between a quarter and the centre column
PM_AX = 0.3                         # from the cross's horizontal axis to the quarters above and below it
PM_MD = 0.24                        # a heading's mark
PM_IND = PM_MD + 0.16               # the quarter's words start here, under the heading's words
_PM_KEYS = ("cares", "pains", "say", "avoid")      # top left, top right, bottom left, bottom right
_PM_TIERS = ((17, 21), (16, 20), (16, 19), (15, 19), (15, 18), (14, 18), (14, 17), (13, 16))


def _pm_plan(spec: dict):
    pp = _persona(spec)
    if not pp["name"] or not (2 <= len(pp["cares"]) <= 4 and 2 <= len(pp["pains"]) <= 4 and 1 <= len(pp["say"]) <= 4
                              and 1 <= len(pp["avoid"]) <= 3):
        return None                                   # an empty quarter would leave a hole in the map
    room = _floor(spec) - TOP
    qw = (CW - PM_CC - 2 * PM_GAP) / 2
    iw = qw - PM_IND
    items = {"cares": pp["cares"], "pains": pp["pains"], "say": [_quoted(s) for s in pp["say"]], "avoid": pp["avoid"]}
    heads = {k: _say(k) for k in _PM_KEYS}
    for ipt, hpt in _PM_TIERS:
        hhs = [_fit(heads[k], "headline", hpt, iw, 1, 1.0) for k in _PM_KEYS]
        if None in hhs:
            continue
        hh = max(hhs)
        ih = {k: [_fit(t, "body_semibold" if k == "say" else "body", ipt, iw, 2) for t in items[k]] for k in _PM_KEYS}
        if any(None in v for v in ih.values()):
            continue
        igap = 0.12 if ipt >= 15 else 0.09
        qh = {k: hh + 0.18 + sum(v) + igap * (len(v) - 1) for k, v in ih.items()}
        top_h, bot_h = max(qh["cares"], qh["pains"]), max(qh["say"], qh["avoid"])
        d = 1.0 if ipt >= 15 else 0.88
        nh = next((h for h in (_fit(pp["name"], "headline", pt, PM_CC, 2, 1.0) for pt in (28, 26, 24)) if h), None)
        npt = next((pt for pt in (28, 26, 24) if _fit(pp["name"], "headline", pt, PM_CC, 2, 1.0)), 24)
        rh = _fit(pp["role"], "body", 15, PM_CC, 2) if pp["role"] else 0.0
        ah = _fit(pp["about"], "body", 13, PM_CC, 3) if pp["about"] else 0.0
        if nh is None or rh is None or ah is None:
            continue
        below = d / 2 + 0.2 + nh + (0.06 + rh if pp["role"] else 0.0) + (0.12 + ah if pp["about"] else 0.0)
        H = top_h + PM_AX + max(PM_AX + bot_h, below)
        if H <= room:
            return {"pp": pp, "items": items, "heads": heads, "qw": qw, "iw": iw, "ipt": ipt, "hpt": hpt, "hh": hh,
                    "ih": ih, "igap": igap, "top_h": top_h, "bot_h": bot_h, "d": d, "npt": npt, "nh": nh, "rh": rh,
                    "ah": ah, "below": below, "H": H, "room": room}
    return None


def _pm_mark(c, key: str, cx: float, cy: float, *, name: str):
    """A quarter's mark: an open Ring for what they care about and struggle with, a filled one for what to say, a
    crossed one for what to avoid."""
    lit = _lit(c)
    if key == "say":
        return (_yes(c, cx, cy, PM_MD, name=name, color=lit),)
    if key == "avoid":
        return _no(c, cx, cy, PM_MD + 0.02, name=name, color=c.s["text_muted"])
    return (c.ring(cx, cy, PM_MD, name=name, color=lit, thickness=0.16, role="diagram")[0],)


@form("persona", "map", original="profile", fits=lambda s: _pm_plan(s) is not None)
def persona_map(spec: dict, ctx: Ctx):
    """An empathy map: the person stands where two axes cross, their initial in a Ring with the name, role and a line
    about them under it; what they care about and what they struggle with fill the upper quarters, what to say and
    what to avoid the lower ones. For a persona with something in every quarter."""
    p = _pm_plan(spec)
    if p is None:
        return hand_back("persona", spec, ctx, "persona 'map' needs something in all four quarters (cares, struggles, "
                         "what to say and what to avoid) in short lines; drawn as the profile")
    rec = ctx.deck.add("persona", "Title Only")
    rec.meta["variant"] = "map"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    pp, qw, d = p["pp"], p["qw"], p["d"]
    lit = _lit(c)
    y0 = TOP + max(0.0, (p["room"] - p["H"]) / 2) - 0.04
    mid = y0 + p["top_h"] + PM_AX
    cx = L + CW / 2
    # ---- the person, at the crossing
    ld = min(3.4, 2 * (mid - TOP) + 0.8)
    light = c.shape("ellipse", cx - ld / 2, mid - ld / 2, ld, ld, name="Persona Light", role="decor", overlap_ok=True,
                    line_raw=NOLINE, fill_raw=fx.radial([(c.s["brand"], 0, 34 if c.dark else 16), (c.s["brand"], 100, 0)]))
    light.meta["decor"] = "light"
    ring = c.ring(cx, mid, d, name="Persona Ring", color=lit, thickness=0.085, role="diagram",
                  effects_raw=fx.effects(fx.glow(lit, 6, 36)) if c.dark else None)[0]
    ini = c.text(cx - d / 2, mid - d / 2, d, d, pp["initial"], name="Persona Initial", size=round(d * 36),
                 min_size=round(d * 36), font_role="headline", color=c.s["text"], align="ctr", anchor="ctr", fit=False,
                 autofit=False, balance=False)
    y = mid + d / 2 + 0.2
    name = c.text(cx - PM_CC / 2, y, PM_CC, p["nh"] + 0.05, pp["name"], name="Persona Name", size=p["npt"],
                  min_size=p["npt"], font_role="headline", align="ctr", line_spacing=1.0, max_lines=2)
    y += p["nh"]
    role = about = None
    if pp["role"]:
        role = c.text(cx - PM_CC / 2, y + 0.06, PM_CC, p["rh"] + 0.05, pp["role"], name="Persona Role", size=15,
                      min_size=15, color=c.s["text_secondary"], align="ctr", max_lines=2)
        y += 0.06 + p["rh"]
    if pp["about"]:
        about = c.text(cx - PM_CC / 2, y + 0.12, PM_CC, p["ah"] + 0.05, pp["about"], name="Persona About", size=13,
                       min_size=13, color=c.s["text_secondary"], align="ctr", max_lines=3)
        y += 0.12 + p["ah"]
    stack_bottom = y
    # ---- the cross: two hairlines that break around the person
    ytop, ybot = mid - PM_AX - p["top_h"], mid + PM_AX + p["bot_h"]
    axes = [_rule(c, L, mid, qw + PM_GAP * 0.6, name="Axis Left", alpha=55),
            _rule(c, R - qw - PM_GAP * 0.6, mid, qw + PM_GAP * 0.6, name="Axis Right", alpha=55)]
    if mid - d / 2 - 0.22 - ytop > 0.3:
        axes.append(_rule(c, cx, ytop, mid - d / 2 - 0.22 - ytop, name="Axis Top", vertical=True, alpha=55))
    if ybot - stack_bottom - 0.2 > 0.3:
        axes.append(_rule(c, cx, stack_bottom + 0.2, ybot - stack_bottom - 0.2, name="Axis Bottom", vertical=True,
                          alpha=55))
    # ---- the four quarters
    quarters = []
    for k, key in enumerate(_PM_KEYS):
        x = L if k % 2 == 0 else R - qw
        qy = ytop if k < 2 else mid + PM_AX
        mk = _pm_mark(c, key, x + PM_MD / 2, qy + p["hh"] / 2 + 0.01, name=f"{p['heads'][key]} Mark")
        hd = c.text(x + PM_IND, qy, p["iw"], p["hh"] + 0.04, p["heads"][key], name=f"{p['heads'][key]} Heading",
                    size=p["hpt"], min_size=p["hpt"], font_role="headline", color=c.s["text"], line_spacing=1.0,
                    max_lines=1, balance=False)
        iy = qy + p["hh"] + 0.18
        els = []
        for j, (t, h) in enumerate(zip(p["items"][key], p["ih"][key])):
            els.append(_cell(c, x + PM_IND, iy, p["iw"], h + 0.05, t, name=f"{p['heads'][key]} Item {j + 1}", size=p["ipt"],
                              min_size=p["ipt"], font_role="body_semibold" if key == "say" else "body",
                              color=c.s["text"] if key == "say" else c.s["text_secondary"], max_lines=2, balance=False))
            iy += h + p["igap"]
        quarters.append((mk, hd, els))

    # ---- motion: the person arrives at the crossing, the cross draws out from them, the quarters in reading order
    m.add(light, "fade", "after", dur=600)
    m.add(ring, "wheel", "with", delay=100, dur=700)
    m.add(ini, "fade", "with", delay=300, dur=400)
    m.add(name, "fade", "with", delay=350, dur=450, level="subtle")
    m.add(role, "fade", "with", delay=430, dur=450)
    m.add(about, "fade", "with", delay=500, dur=450)
    for j, ax_ in enumerate(axes):
        m.add(ax_, "wipe", "with", direction=("right", "left", "bottom", "top")[j], delay=550, dur=520)
    for k, (mk, hd, els) in enumerate(quarters):
        dl = k * 200
        first = "after" if k == 0 else "with"
        m.add(mk[0], "zoom_fade", first, delay=dl, dur=360, scale_from=0.4)
        if len(mk) > 1:
            m.add(mk[1], "wipe", "with", direction="left", delay=dl + 240, dur=280)
        m.add(hd, "fade", "with", delay=dl + 80, dur=380, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 160 + j * 70, dur=360, level="subtle")
    living.halo(c, m, ring, color=lit, pad=0.09, delay=800)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== do_dont: grid
def _dd(spec: dict):
    labels = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    return (_strs(spec.get("do")), _strs(spec.get("dont")), _str(labels.get("do")) or _say("do"),
            _str(labels.get("dont")) or _say("dont"))


DG_PAD = 0.26                       # a tile's inner margin
DG_MD = 0.32                        # a tile's mark
DG_GAP = 0.22                       # between tiles
_DG_TIERS = (22, 21, 20, 19, 18, 17, 16, 15, 14)


def _dg_cols(nd: int, nn: int) -> int:
    n = nd + nn
    if n == 4:
        return 2                                      # two and two: the dos over the don'ts, never four tall tiles
    if n <= 5:
        return n
    if 3 <= nd <= 5 and nn <= nd and math.ceil(n / nd) == 2:
        return nd                                     # the dos fill the first row, the don'ts the second
    return {6: 3, 7: 4, 8: 4, 9: 5, 10: 5}[n]


def _dg_plan(spec: dict):
    do, dont, l_do, l_dont = _dd(spec)
    if not (2 <= len(do) <= 5 and 2 <= len(dont) <= 5) or len(do) != len(spec.get("do") or []) or \
            len(dont) != len(spec.get("dont") or []):
        return None
    n = len(do) + len(dont)
    cols = _dg_cols(len(do), len(dont))
    rows = math.ceil(n / cols)
    tw = (CW - DG_GAP * (cols - 1)) / cols
    iw = tw - 2 * DG_PAD
    if max(_one_line(t.upper(), "body_semibold", 11, 1.3) for t in (l_do, l_dont)) > iw - DG_MD - 0.18:
        return None
    room = _floor(spec) - TOP
    most = 5 if cols >= 5 else 4
    for ipt in _DG_TIERS:
        if cols >= 5 and ipt > 18:
            continue
        hs = [_fit(t, "body_semibold", ipt, iw, most) for t in do] + [_fit(t, "body", ipt, iw, most) for t in dont]
        if None in hs:
            continue
        th = DG_PAD + DG_MD + 0.22 + max(hs) + DG_PAD
        H = rows * th + (rows - 1) * DG_GAP
        if H <= room:
            grow = min(0.45, (room - H) / rows * 0.5)
            return {"do": do, "dont": dont, "l_do": l_do, "l_dont": l_dont, "n": n, "cols": cols, "rows": rows,
                    "tw": tw, "iw": iw, "ipt": ipt, "hs": hs, "th": th + grow, "H": H + grow * rows, "room": room}
    return None


@form("do_dont", "grid", original="split", fits=lambda s: _dg_plan(s) is not None)
def do_dont_grid(spec: dict, ctx: Ctx):
    """Every rule its own tile, the dos first and the don'ts after them in reading order, wrapping into a grid (four
    rules sit two by two, the dos over the don'ts). A do is a card in the look's material led by a filled Ring and its
    word; a don't is a ghosted card led by a crossed Ring. For up to ten rules of thumb that each deserve a moment on
    their own."""
    p = _dg_plan(spec)
    if p is None:
        return hand_back("do_dont", spec, ctx, "do_dont 'grid' holds up to ten short rules (2-5 of each); drawn as the "
                         "split")
    rec = ctx.deck.add("do_dont", "Title Only")
    rec.meta["variant"] = "grid"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    cols, tw, th, iw = p["cols"], p["tw"], p["th"], p["iw"]
    y0 = TOP + max(0.0, (p["room"] - p["H"]) / 2) - 0.04
    lit, muted = _lit(c), c.s["text_muted"]
    rules = [(t, True) for t in p["do"]] + [(t, False) for t in p["dont"]]
    tiles = []
    for i, ((t, on), h) in enumerate(zip(rules, p["hs"])):
        r_, k = divmod(i, cols)
        x, y = L + k * (tw + DG_GAP), y0 + r_ * (th + DG_GAP)
        label = p["l_do"] if on else p["l_dont"]
        j = i + 1 if on else i - len(p["do"]) + 1
        nm = f"{'Do' if on else 'Dont'} {j}"
        if on:
            tile = c.panel(x, y, tw, th, name=nm)
        else:
            tile = c.shape("roundRect", x, y, tw, th, name=nm, role="panel", adj=_adj(c, tw, th),
                           line_raw=c.line_xml(muted, 1.0, dash="dash", alpha=80),
                           fill_raw=fx.linear([(muted, 0, 6 if c.dark else 4), (muted, 100, 0)], 90))
        mcx, mcy = x + DG_PAD + DG_MD / 2, y + DG_PAD + DG_MD / 2
        mk = (_yes(c, mcx, mcy, DG_MD, name=f"{nm} Mark", color=lit, container=tile.id),) if on else \
            _no(c, mcx, mcy, DG_MD, name=f"{nm} Mark", color=muted, container=tile.id)
        word = c.text(x + DG_PAD + DG_MD + 0.16, mcy - 0.13, iw - DG_MD - 0.16, 0.26, label.upper(), name=f"{nm} Word",
                      size=11, min_size=11, font_role="body_semibold", color=c.accent_text if on else c.s["text_secondary"],
                      spacing=1.3, anchor="ctr", fit=False, autofit=False, max_lines=1, balance=False, container=tile.id)
        word.meta["tabular"] = True                    # the same word on every tile of its kind: a label, not prose
        txt = c.text(x + DG_PAD, y + DG_PAD + DG_MD + 0.22, iw, th - 2 * DG_PAD - DG_MD - 0.22, t, name=f"{nm} Text",
                     size=p["ipt"], min_size=p["ipt"], font_role="body_semibold" if on else "body",
                     color=c.s["text"] if on else c.s["text_secondary"], anchor="b", max_lines=5, container=tile.id)
        tiles.append((tile, mk, word, txt, on))

    # ---- motion: the tiles in reading order; a do's mark fills as it lands, a don't's mark is struck through
    for i, (tile, mk, word, txt, on) in enumerate(tiles):
        dl = i * 120
        m.add(tile, "float_up", "after" if i == 0 else "with", delay=dl, dur=480, offset=0.02, level="subtle")
        if on:
            m.add(mk[0], "zoom_fade", "with", delay=dl + 160, dur=360, scale_from=0.4, level="subtle")
        else:
            m.add(mk[0], "fade", "with", delay=dl + 160, dur=300)
            m.add(mk[1], "wipe", "with", direction="left", delay=dl + 400, dur=280)
        m.add(word, "fade", "with", delay=dl + 200, dur=320)
        m.add(txt, "fade", "with", delay=dl + 220, dur=400, level="subtle")
    living.halo(c, m, tiles[0][1][0], color=lit, pad=0.06, delay=500, period=3600)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== whats_new: lead
TAGS = ("new", "improved", "fixed", "preview")
TAG_WORD = {"new": "New", "improved": "Improved", "fixed": "Fixed", "preview": "Preview"}
_TAG_ALIAS = {"added": "new", "launch": "new", "launched": "new", "ga": "new", "improvement": "improved",
              "update": "improved", "updated": "improved", "better": "improved", "faster": "improved", "fix": "fixed",
              "bug": "fixed", "bugfix": "fixed", "resolved": "fixed", "beta": "preview", "early access": "preview",
              "coming soon": "preview", "soon": "preview", "pilot": "preview"}
PILL_H = 0.3
MARK_D = 0.13


def _tag(v) -> str:
    t = plain(str(v or "")).strip().lower()
    return t if t in TAGS else _TAG_ALIAS.get(t, "new")


def _pill_w(tag: str, pt: float = 10.5) -> float:
    return 0.13 + MARK_D + 0.09 + _one_line(TAG_WORD[tag].upper(), "body_bold", pt, 1.2) + 0.14


def _tag_mark(c, tag: str, cx: float, cy: float, d: float, *, name: str, ink: str, container: int | None):
    """A tag's mark, so tags differ by shape as well as by word: new a filled disc, improved a rising triangle, fixed a
    tick, preview an open ring."""
    if tag == "new":
        el = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="decor", fill=ink, overlap_ok=True)
    elif tag == "improved":
        w, h = d * 1.08, d * 0.94
        el = c.shape("triangle", cx - w / 2, cy - h / 2 - 0.005, w, h, name=name, role="decor", fill=ink, overlap_ok=True)
    elif tag == "fixed":
        w, h = d * 1.15, d * 0.9
        pts = [(0.04, 0.52), (0.38, 0.9), (0.96, 0.08)]
        path = (f'<a:path w="{emu(w)}" h="{emu(h)}" fill="none"><a:moveTo><a:pt x="{emu(pts[0][0] * w)}" '
                f'y="{emu(pts[0][1] * h)}"/></a:moveTo>' + "".join(
                    f'<a:lnTo><a:pt x="{emu(px * w)}" y="{emu(py * h)}"/></a:lnTo>' for px, py in pts[1:]) + "</a:path>")
        el = c.custom_shape(cx - w / 2, cy - h / 2, w, h, path, name=name, role="decor", fill_raw="<a:noFill/>",
                            line_raw=f'<a:ln w="{int(1.9 * 12700)}" cap="rnd"><a:solidFill>{fx.tint(ink)}</a:solidFill>'
                                     f'<a:round/></a:ln>')
    else:
        el = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, role="decor", fill=ink, overlap_ok=True,
                     adj={"adj": 17000})
    el.container = container
    return el


def _pill(c, x: float, y: float, tag: str, *, name: str, fill: str | None = None, container: int | None = None) -> list:
    """A tag pill: a fill that reads where it sits (the brand fill, or white on the lit panel), its mark and word."""
    w = _pill_w(tag)
    fill = fill or c.s["brand"]
    pill = c.shape("roundRect", x, y, w, PILL_H, name=f"{name} Pill", role="panel", adj={"adj": 50000}, fill=fill,
                   overlap_ok=True)
    pill.container = container
    ink = "006F53" if fill == WHITE else c.ink(fill)
    mark = _tag_mark(c, tag, x + 0.13 + MARK_D / 2, y + PILL_H / 2, MARK_D, name=f"{name} Mark", ink=ink,
                     container=pill.id)
    word = c.text(x + 0.13 + MARK_D + 0.09, y, w - 0.13 - MARK_D - 0.09, PILL_H, TAG_WORD[tag].upper(), name=f"{name} Tag",
                  size=10.5, min_size=10.5, font_role="body_bold", color=ink, spacing=1.2, anchor="ctr", fit=False,
                  autofit=False, balance=False, container=pill.id)
    return [pill, mark, word]


def _changes(spec: dict) -> list[dict]:
    out = []
    for ch in spec.get("changes") or []:
        if isinstance(ch, str):
            ch = {"title": ch}
        if not isinstance(ch, dict) or not str(ch.get("title") or "").strip():
            continue
        out.append({"title": str(ch["title"]).strip(), "tag": _tag(ch.get("tag")), "text": str(ch.get("text") or "").strip()})
    return out


WL_PAD = 0.4                        # the lead panel's inner margin
WL_GAP = 0.45                       # between the lead and the list
_WL_LEAD = ((40, 20), (38, 20), (36, 19), (34, 19), (32, 18), (30, 18), (28, 17), (26, 16))
_WL_LIST = ((19, 15), (18, 15), (18, 14), (17, 14), (16, 13.5), (16, 13), (15, 13), (15, 12), (14, 12), (14, 11.5))


def _wl_plan(spec: dict):
    chs = _changes(spec)
    n = len(chs)
    if not 3 <= n <= 8 or n != len(spec.get("changes") or []):
        return None
    has = [bool(ch["text"]) for ch in chs]
    if any(has) and not all(has):
        return None                                   # every change with its line, or none
    news = [i for i, ch in enumerate(chs) if ch["tag"] == "new"]
    li = news[0] if len(news) == 1 else 0             # the one change tagged new leads; else the first
    lead, rest = chs[li], [ch for i, ch in enumerate(chs) if i != li]
    room = _floor(spec) - TOP
    best = None
    for lw in ((5.0,) if len(rest) <= 4 else (4.4, 4.0, 3.6)):     # a long list narrows the lead to stay readable
        p = _wl_fit(lead, rest, all(has), room, lw)
        if p is None or (lw < 4.4 and p["lp"]["tp"] < 30):
            continue
        if p["bp"] >= 13:
            return p
        if best is None or (p["bp"], p["tp"]) > (best["bp"], best["tp"]):
            best = p
    return best


def _wl_fit(lead: dict, rest: list[dict], text: bool, room: float, lw: float):
    """The lead `lw` wide and the list beside it, each at the largest type that fits; None when either cannot."""
    liw = lw - 2 * WL_PAD
    rx = L + lw + WL_GAP
    rw = R - rx
    pcol = max(_pill_w(ch["tag"]) for ch in rest) + 0.26
    tw = rw - pcol
    lp = None
    for tp, bp in _WL_LEAD:
        th = _fit(lead["title"], "headline", tp, liw, 3, 1.02)
        bh = _fit(lead["text"], "body", bp, liw, 5) if lead["text"] else 0.0
        if th is None or bh is None:
            continue
        need = WL_PAD + PILL_H + 0.4 + th + (0.18 + bh if lead["text"] else 0.0) + WL_PAD
        if need <= room:
            lp = {"tp": tp, "bp": bp, "th": th, "bh": bh, "need": need}
            break
    if lp is None:
        return None
    rp = 0.1 if len(rest) >= 7 else 0.12 if len(rest) >= 6 else 0.16
    # stacked: each line under its title; inline (for a long list): the titles in a column, their lines beside them
    for inline in ((False, True) if text else (False,)):
        for tp, bp in _WL_LIST:
            if inline:
                tcol = min(max(_one_line(ch["title"], "body_semibold", tp) for ch in rest) + 0.34, tw * 0.46)
                ths = [_fit(ch["title"], "body_semibold", tp, tcol - 0.3, 2) for ch in rest]
                bhs = [_fit(ch["text"], "body", bp, tw - tcol, 2) for ch in rest]
                if None in ths or None in bhs:
                    continue
                hs = [max(PILL_H, t, b) + 2 * rp for t, b in zip(ths, bhs)]
            else:
                tcol = tw
                ths = [_fit(ch["title"], "body_semibold", tp, tw, 2) for ch in rest]
                bhs = [_fit(ch["text"], "body", bp, tw, 2) for ch in rest] if text else [0.0] * len(rest)
                if None in ths or None in bhs:
                    continue
                hs = [max(PILL_H, t) + (0.05 + b if b else 0.0) + 2 * rp for t, b in zip(ths, bhs)]
            total = sum(hs)
            if total <= room:
                H = min(room, max(lp["need"], total + 0.5, 0.8 * room))
                return {"lead": lead, "rest": rest, "lw": lw, "liw": liw, "rx": rx, "rw": rw, "pcol": pcol, "tw": tw,
                        "lp": lp, "tp": tp, "bp": bp, "ths": ths, "bhs": bhs, "rp": rp, "hs": hs, "total": total,
                        "H": H, "room": room, "text": text, "inline": inline, "tcol": tcol}
    return None


@form("whats_new", "lead", original="cards", fits=lambda s: _wl_plan(s) is not None)
def whats_new_lead(spec: dict, ctx: Ctx):
    """One change leads: the first (or the one change tagged new) set large on a lit panel with its line in full, and
    the others in a compact list at the right, each with its tag pill, title and line (a long list narrows the lead so
    its lines stay readable). For a release with one headline change and a few smaller ones."""
    from .signature import feature_panel
    p = _wl_plan(spec)
    if p is None:
        return hand_back("whats_new", spec, ctx, "whats_new 'lead' needs 3-8 changes, each with its line or none; drawn "
                         "as cards")
    rec = ctx.deck.add("whats_new", "Title Only")
    rec.meta["variant"] = "lead"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lead, lp, H = p["lead"], p["lp"], p["H"]
    y0 = TOP + max(0.0, (p["room"] - H) / 2) - 0.04
    panel = feature_panel(c, L, y0, p["lw"], H, name="Lead Change")
    on = {"container": panel.id}
    pill = _pill(c, L + WL_PAD, y0 + WL_PAD, lead["tag"], name="Lead", fill=WHITE, container=panel.id)
    words = lp["th"] + (0.18 + lp["bh"] if lead["text"] else 0.0)
    ty = y0 + H - WL_PAD - words                      # the words settle at the panel's foot
    title = c.text(L + WL_PAD, ty, p["liw"], lp["th"] + 0.08, lead["title"], name="Lead Title", size=lp["tp"],
                   min_size=lp["tp"], font_role="headline", line_spacing=1.02, color=WHITE, accent=WHITE, max_lines=3,
                   balance=False, **on)
    body = c.text(L + WL_PAD, ty + lp["th"] + 0.18, p["liw"], lp["bh"] + 0.06, lead["text"], name="Lead Text",
                  size=lp["bp"], min_size=lp["bp"], color=WHITE, max_lines=5, balance=False, **on) if lead["text"] else None
    # ---- the others, as a list spread to the lead's height
    extra = min(0.45, (H - p["total"]) / len(p["rest"]))
    y = y0 + (H - p["total"] - extra * len(p["rest"])) / 2      # a short list sits level with the lead's middle
    rows = []
    for i, (ch, h) in enumerate(zip(p["rest"], p["hs"])):
        h += extra
        rule = _rule(c, p["rx"], y, p["rw"], name=f"Change {i + 1} Rule", alpha=50) if i else None
        th, bh = p["ths"][i], p["bhs"][i]
        block = max(PILL_H, th, bh) if p["inline"] else max(PILL_H, th) + (0.05 + bh if bh else 0.0)
        by = y + (h - block) / 2
        tl_y = by + max(0.0, (PILL_H - _fl(p["tp"])) / 2 - 0.02) if th < PILL_H + 0.1 else by
        pl = _pill(c, p["rx"], tl_y + _fl(p["tp"]) / 2 - PILL_H / 2, ch["tag"], name=f"Change {i + 1}")
        tx = p["rx"] + p["pcol"]
        tt = _cell(c, tx, tl_y, p["tcol"] - (0.3 if p["inline"] else 0.0), th + 0.05, ch["title"],
                   name=f"Change {i + 1} Title", size=p["tp"], min_size=p["tp"], font_role="body_semibold",
                   color=c.s["text"], max_lines=2, balance=False)
        if p["inline"]:                                # the line beside its title, first lines level
            bx, by_, bw = tx + p["tcol"], tl_y + (_fl(p["tp"]) - _fl(p["bp"])) / 2, p["tw"] - p["tcol"]
        else:
            bx, by_, bw = tx, tl_y + th + 0.05, p["tw"]
        bt = _cell(c, bx, by_, bw, bh + 0.05, ch["text"], name=f"Change {i + 1} Text", size=p["bp"], min_size=p["bp"],
                   color=c.s["text_secondary"], max_lines=2, balance=False) if bh else None
        rows.append((rule, pl, tt, bt))
        y += h

    # ---- motion: the lead lands lit and its words follow; the list runs down beside it
    m.add(panel, "zoom_fade", "after", dur=600, scale_from=0.95, level="subtle")
    m.add(pill[0], "zoom_fade", "with", delay=250, dur=380, scale_from=0.7)
    for e in pill[1:]:
        m.add(e, "fade", "with", delay=330, dur=300)
    m.add(title, "float_up", "with", delay=300, dur=520, offset=0.02, level="subtle")
    m.add(body, "fade", "with", delay=450, dur=450, level="subtle")
    for i, (rule, pl, tt, bt) in enumerate(rows):
        dl = i * 130
        first = "after" if i == 0 else "with"
        if rule is not None:
            m.add(rule, "wipe", first, direction="left", delay=dl, dur=400)
            first = "with"
        m.add(pl[0], "zoom_fade", first, delay=dl + 60, dur=340, scale_from=0.7)
        for e in pl[1:]:
            m.add(e, "fade", "with", delay=dl + 120, dur=280)
        m.add(tt, "fade", "with", delay=dl + 100, dur=380, level="subtle")
        m.add(bt, "fade", "with", delay=dl + 160, dur=380, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== spotlight: banner
def _spot(spec: dict) -> dict:
    how = [plain(str(x)).strip() for x in (spec.get("how") or []) if isinstance(x, (str, int, float)) and str(x).strip()]
    if isinstance(spec.get("how"), str):
        how = [plain(spec["how"]).strip()]
    return {"feature": plain(str(spec.get("feature") or "")).strip(), "what": str(spec.get("what") or "").strip(),
            "why": str(spec.get("why") or "").strip(), "how": how, "tag": plain(str(spec.get("tag") or "")).strip()}


SB_PAD = 0.36                       # the band's inner margin at the sides


def _two_lines(text: str, most: float, pt: float = 11, spacing: float = 1.4):
    """A small capitalised label on one line, or broken into two even lines, each no wider than `most`: (lines, the
    column it needs). No lines when it cannot."""
    one = _one_line(text, "body_semibold", pt, spacing)
    if one + 0.06 <= most:
        return [text], one + 0.06 + 0.42
    words = text.split()
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        w = max(_one_line(a, "body_semibold", pt, spacing), _one_line(b, "body_semibold", pt, spacing)) + 0.06
        if w <= most and (best is None or w < best[1]):
            best = ([a, b], w)
    return (best[0], best[1] + 0.42) if best else ([], 0.0)
SB_V = 0.26                         # and above and below its words
SB_GAP = 0.27                       # between the band, the columns and the strip
SB_LAB = 0.32                       # a label to its words
SB_SD = 0.36                        # a step's number Ring
_SB_NAME = ((88, 1), (80, 1), (72, 1), (66, 1), (60, 1), (54, 1), (48, 1), (48, 2), (44, 2), (40, 2))
_SB_COLS = ((20, 16), (19, 16), (18, 15), (17, 15), (16, 14), (15, 14), (15, 13))


def _sb_plan(spec: dict):
    f = _spot(spec)
    if not f["feature"] or not f["what"] or not f["why"] or len(f["how"]) > 4:
        return None
    room = _floor(spec) - TOP
    tag_h = 0.34 if f["tag"] else 0.0
    nw_full = CW - 2 * SB_PAD
    colw = (CW - 0.7) / 2
    n = len(f["how"])
    lab_how = _say("how").upper()
    hl_lines, hl_w = _two_lines(lab_how, 1.25) if n else ([], 0.0)
    if n and not hl_lines:
        return None
    seg = (CW - 0.3 - hl_w - 0.1) / n if n else 0.0
    sw = seg - 0.1 - SB_SD - 0.16 - 0.14
    for npt, nl in _SB_NAME:
        nh = _fit(f["feature"], "headline", npt, nw_full, nl, 0.95)
        if nh is None or (nl == 2 and _lines(f["feature"], "headline", npt, nw_full) < 2):
            continue
        band = SB_V + tag_h + nh + SB_V
        for wp, sp in _SB_COLS:
            wh = _fit(f["what"], "body", wp, colw, 4)
            yh = _fit(f["why"], "body", wp, colw, 4)
            shs = [_fit(t, "body", sp, sw, 2) for t in f["how"]]
            if wh is None or yh is None or None in shs:
                continue
            cols = SB_LAB + max(wh, yh)
            strip = max(0.66, max(shs) + 0.3, 0.3 + 0.21 * len(hl_lines)) if n else 0.0
            H = band + SB_GAP + cols + (SB_GAP + strip if n else 0.0)
            if H <= room:
                name_w = max(_one_line(t, "headline", npt) for t in
                             textfit.measure(f["feature"], "headline", npt, nw_full * 72, 0.95).lines) if nl == 2 else \
                    _one_line(f["feature"], "headline", npt)
                d = min(band - 0.5, 1.25)
                ring = d >= 0.6 and name_w + 0.6 + d + 0.2 <= nw_full
                spare = room - H
                return {"f": f, "npt": npt, "nl": nl, "nh": nh, "band": band + min(0.3, spare * 0.3), "tag_h": tag_h,
                        "wp": wp, "sp": sp, "wh": wh, "yh": yh, "shs": shs, "colw": colw, "cols": cols, "strip": strip,
                        "n": n, "seg": seg, "sw": sw, "hl_w": hl_w, "hl_lines": hl_lines, "ring": ring, "d": d,
                        "name_w": name_w, "H": H + min(0.3, spare * 0.3), "room": room}
    return None


@form("spotlight", "banner", original="stage", fits=lambda s: _sb_plan(s) is not None)
def spotlight_banner(spec: dict, ctx: Ctx):
    """The feature's name set very large across the full width on a lit band, a Ring glowing at the band's far end
    when the name leaves room for it; what it is and why it matters in two columns under the band, and the steps to
    use it as a numbered strip at the foot. For a launch slide that names one feature loudly."""
    from .signature import feature_panel
    p = _sb_plan(spec)
    if p is None:
        return hand_back("spotlight", spec, ctx, "spotlight 'banner' needs a short feature name, what and why of a few "
                         "lines and up to four short steps; drawn as the stage")
    rec = ctx.deck.add("spotlight", "Title Only")
    rec.meta["variant"] = "banner"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    f, band = p["f"], p["band"]
    y0 = TOP + max(0.0, (p["room"] - p["H"]) / 2) - 0.04
    panel = feature_panel(c, L, y0, CW, band, name="Banner")
    ink = c.ink(panel.fill)
    on = {"container": panel.id}
    words = p["tag_h"] + p["nh"]
    wy = y0 + (band - words) / 2
    tag = c.text(L + SB_PAD, wy, CW - 2 * SB_PAD, 0.26, f["tag"].upper(), name="Feature Tag", size=11.5, min_size=11.5,
                 font_role="body_semibold", color=ink, spacing=1.6, fit=False, autofit=False, max_lines=1, balance=False,
                 **on) if f["tag"] else None
    name = c.text(L + SB_PAD, wy + p["tag_h"], CW - 2 * SB_PAD, p["nh"] + 0.1, f["feature"], name="Feature Name",
                  size=p["npt"], min_size=p["npt"], font_role="headline", line_spacing=0.95, color=ink, accent=ink,
                  max_lines=p["nl"], balance=False, **on)
    ring = None
    if p["ring"]:
        d = p["d"]
        ring_c = c.s["accent"] if c.dark else ink
        ring = c.ring(R - SB_PAD - d / 2, y0 + band / 2, d, name="Banner Ring", color=ring_c, thickness=0.16,
                      role="diagram", effects_raw=fx.effects(fx.glow(ring_c, 10, 40 if c.dark else 30)))[0]
        ring.container = panel.id
    # ---- what and why, two columns under the band
    cy0 = y0 + band + SB_GAP
    colw = p["colw"]
    xs = (L, L + colw + 0.7)
    cols = []
    for k, (key, txt, hh) in enumerate((("what", f["what"], p["wh"]), ("whyit", f["why"], p["yh"]))):
        lab = _label(c, xs[k], cy0, colw, _say(key), name=f"{_say(key)} Label", color=c.accent_text)
        body = c.text(xs[k], cy0 + SB_LAB, colw, hh + 0.06, txt, name=f"{_say(key)} Text", size=p["wp"], min_size=p["wp"],
                      color=c.s["text"], max_lines=4)                     # balanced: never a word alone on a line
        cols.append((lab, body))
    div = _rule(c, L + CW / 2, cy0, p["cols"], name="Column Divider", vertical=True, alpha=50)
    # ---- the steps, a numbered strip at the foot
    strip = []
    if p["n"]:
        sy, sh = cy0 + p["cols"] + SB_GAP, p["strip"]
        sp_el = c.panel(L, sy, CW, sh, name="Steps Strip")
        nl = len(p["hl_lines"])
        hl = [c.text(L + 0.3, sy + sh / 2 - 0.21 * nl / 2 + 0.21 * j - 0.02, p["hl_w"] - 0.3, 0.25, t,
                     name=f"Steps Label {j + 1}", size=11, min_size=11, font_role="body_semibold", color=c.accent_text,
                     spacing=1.4, max_lines=1, fit=False, autofit=False, balance=False, container=sp_el.id)
              for j, t in enumerate(p["hl_lines"])]
        strip = [sp_el, hl]
        lit = _lit(c)
        x = L + 0.3 + p["hl_w"]
        for i, (t, h) in enumerate(zip(f["how"], p["shs"])):
            parts = []
            if i:
                parts.append(_rule(c, x - 0.1, sy + 0.14, sh - 0.28, name=f"Step {i + 1} Divider", vertical=True, alpha=45,
                                   container=sp_el.id))
            rg, num = _numbered(c, x + 0.1 + SB_SD / 2, sy + sh / 2, SB_SD, i + 1, name=f"Step {i + 1}", color=lit,
                                ink=c.s["text"], size=12, container=sp_el.id)
            tx = c.text(x + 0.1 + SB_SD + 0.16, sy, p["sw"], sh, t, name=f"Step {i + 1} Text", size=p["sp"],
                        min_size=p["sp"], color=c.s["text"], anchor="ctr", max_lines=2,
                        container=sp_el.id)
            strip.append(parts + [rg, num, tx])
            x += p["seg"]

    # ---- motion: the band lights and the name rises on it; what, why; the steps on a click of their own
    m.add(panel, "wipe", "after", direction="left", dur=700, level="subtle")
    m.add(tag, "fade", "with", delay=350, dur=400)
    m.add(name, "float_up", "with", delay=300, dur=650, offset=0.03, level="subtle")
    if ring is not None:
        m.add(ring, "zoom_fade", "with", delay=600, dur=600, scale_from=0.4, level="subtle")
        living.halo(c, m, ring, color=c.s["accent"] if c.dark else ink, pad=0.09, delay=1100)
    for k, (lab, body) in enumerate(cols):
        m.add(lab, "fade", "after" if k == 0 else "with", delay=k * 260, dur=340)
        m.add(body, "fade", "with", delay=80 + k * 260, dur=450, level="subtle")
    m.add(div, "wipe", "with", direction="top", delay=200, dur=450)
    if strip:
        m.add(strip[0], "float_up", m.step, dur=480, offset=0.02, level="subtle")
        for j, e in enumerate(strip[1]):
            m.add(e, "fade", "with", delay=150 + j * 60, dur=340)
        for i, parts in enumerate(strip[2:]):
            for j, e in enumerate(parts):
                kind_ = "zoom_fade" if e.name.endswith("Ring") else "fade"
                m.add(e, kind_, "with", delay=220 + i * 160 + j * 40, dur=360,
                      **({"scale_from": 0.4} if kind_ == "zoom_fade" else {}))
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== talk_track: prompter
_TT_KEYS = ("ask", "show")


def _beats(spec: dict) -> list[dict]:
    out = []
    for b in spec.get("beats") or []:
        if isinstance(b, str):
            b = {"say": b}
        if not isinstance(b, dict):
            continue
        beat = {k: str(b.get(k) or "").strip() for k in ("say", "ask", "show", "time")}
        if beat["say"] or beat["ask"] or beat["show"]:
            out.append(beat)
    return out


TP_LM = 1.35                        # the left margin: the beat's number and its time
TP_RM = 2.8                         # the right margin: what to ask and what to show
TP_GAP = 0.26                       # from a margin to the prompter's glass
TP_ND = 0.44                        # a beat's number Ring
TP_IN = 0.42                        # the glass's inner margin at the sides (the cues stand in it)
_TP_TIERS = ((26, 13), (24, 13), (23, 12.5), (22, 12.5), (21, 12), (20, 12), (19, 11.5), (18, 11.5), (17, 11),
             (16, 11), (16, 10.5))


def _tp_plan(spec: dict):
    beats = _beats(spec)
    n = len(beats)
    if not 2 <= n <= 5 or n != len(spec.get("beats") or []) or not all(b["say"] for b in beats):
        return None
    times = [bool(b["time"]) for b in beats]
    if any(times) and not all(times):
        return None                                   # a time on every beat or on none
    notes = any(b["ask"] or b["show"] for b in beats)
    if notes and not all(b["ask"] or b["show"] for b in beats):
        return None                                   # a margin note beside every beat, or none at all
    room = _floor(spec) - TOP
    px = L + (TP_LM if all(times) else TP_ND + 0.1) + TP_GAP
    pw = (R - (TP_RM + TP_GAP if notes else 0.0)) - px
    sw = pw - 2 * TP_IN
    tm_w = max([_one_line(b["time"].upper(), "body_semibold", 11, 1.2) + 0.04 for b in beats if b["time"]] or [0.0])
    if all(times) and TP_ND + 0.14 + tm_w > TP_LM:
        return None
    lw = max(_one_line(_say(k).upper(), "body_semibold", 10.5, 1.4) for k in _TT_KEYS) + 0.16
    nw = TP_RM - lw
    for sp, op in _TP_TIERS:
        shs = [_fit(b["say"], "headline", sp, sw, 3, 1.05) for b in beats]
        if None in shs:
            continue
        rows, ok = [], True
        for b, sh in zip(beats, shs):
            nh, nhs = 0.0, {}
            for k in _TT_KEYS:
                if b[k]:
                    h = _fit(b[k], "body", op, nw, 2)
                    if h is None:
                        ok = False
                        break
                    nhs[k] = h
                    nh += (0.08 if nh else 0.0) + h
            if not ok:
                break
            rows.append({"sh": sh, "nh": nh, "nhs": nhs, "h": max(sh + 0.32, nh + 0.22, TP_ND + 0.22)})
        if not ok:
            continue
        total = sum(r["h"] for r in rows)
        if total <= room:
            grow = min(0.3, (room - total) / n * 0.6)
            for r in rows:
                r["h"] += grow
            return {"beats": beats, "times": all(times), "notes": notes, "px": px, "pw": pw, "sw": sw, "sp": sp,
                    "op": op, "rows": rows, "total": total + grow * n, "room": room, "tm_w": tm_w, "lw": lw, "nw": nw}
    return None


@form("talk_track", "prompter", original="script", fits=lambda s: _tp_plan(s) is not None)
def talk_track_prompter(spec: dict, ctx: Ctx):
    """A teleprompter: what to say set large and centred, beat under beat, on a tall pane of the look's material; the
    beat's number and its time in the left margin, what to ask and what to show as small notes in the right margin. The
    first line sits on a lit reading line with cues at both ends and a light that reads along it. For a talk track
    the presenter rehearses line by line."""
    p = _tp_plan(spec)
    if p is None:
        return hand_back("talk_track", spec, ctx, "talk_track 'prompter' needs 2-5 beats that each say something, with "
                         "a time on all or none and a note beside all or none; drawn as the script")
    rec = ctx.deck.add("talk_track", "Title Only")
    rec.meta["variant"] = "prompter"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    px, pw, sw = p["px"], p["pw"], p["sw"]
    lit = _lit(c)
    y0 = TOP + max(0.0, (p["room"] - p["total"]) / 2) - 0.04
    glass = c.panel(px, y0, pw, p["total"], name="Prompter")
    on = {"container": glass.id}
    nx = R - TP_RM
    made = []
    y = y0
    eye = None
    for i, (b, row) in enumerate(zip(p["beats"], p["rows"])):
        h = row["h"]
        cy = y + h / 2
        parts = []
        if i:
            parts.append(_rule(c, px + 0.2, y, pw - 0.4, name=f"Beat {i + 1} Rule", alpha=45, container=glass.id))
        if i == 0:                                     # the reading line: a band of light, a cue at each end
            band = c.shape("rect", px + 0.08, y + 0.08, pw - 0.16, h - 0.16, name="Reading Line", role="decor",
                           overlap_ok=True, line_raw=NOLINE,
                           fill_raw=fx.linear([(lit, 0, 0), (lit, 22, 16 if c.dark else 12), (lit, 78, 16 if c.dark else 12),
                                               (lit, 100, 0)], 0))
            band.container = glass.id
            cw_, ch_ = 0.15, 0.17
            cues = [c.shape("triangle", px + 0.13, cy - cw_ / 2, ch_, cw_, name="Cue Left", role="decor", fill=lit,
                            rot=90, overlap_ok=True),
                    c.shape("triangle", px + pw - 0.13 - ch_, cy - cw_ / 2, ch_, cw_, name="Cue Right", role="decor",
                            fill=lit, rot=270, overlap_ok=True)]
            for e in cues:
                e.container = glass.id
            eye = (band, cues, (px + 0.08, y + 0.08, pw - 0.16, h - 0.16))
        say = _cell(c, px + TP_IN, cy - row["sh"] / 2, sw, row["sh"] + 0.06, b["say"], name=f"Beat {i + 1} Say",
                    size=p["sp"], min_size=p["sp"], font_role="headline", line_spacing=1.05, color=c.s["text"],
                    align="ctr", max_lines=3, **on)
        ring, num = _numbered(c, L + TP_ND / 2, cy, TP_ND, i + 1, name=f"Beat {i + 1}", color=lit, ink=c.s["text"], size=13)
        margin = [ring, num]
        if p["times"]:
            margin.append(c.text(L + TP_ND + 0.14, cy - 0.13, TP_LM - TP_ND - 0.14, 0.26, b["time"].upper(),
                                 name=f"Beat {i + 1} Time", size=11, min_size=11, font_role="body_semibold",
                                 color=c.s["text_secondary"], spacing=1.2, anchor="ctr", fit=False, autofit=False,
                                 max_lines=1, balance=False))
        notes = []
        if p["notes"]:
            ny = cy - row["nh"] / 2
            for k in _TT_KEYS:
                if not b[k]:
                    continue
                hh = row["nhs"][k]
                notes.append(_label(c, nx, ny + _fl(p["op"]) / 2 - 0.12, p["lw"], _say(k),
                                    name=f"Beat {i + 1} {k.title()} Label",
                                    color=c.accent_text if k == "ask" else c.s["text_secondary"], size=10.5))
                notes.append(_cell(c, nx + p["lw"], ny, p["nw"], hh + 0.05, b[k], name=f"Beat {i + 1} {k.title()}",
                                   size=p["op"], min_size=p["op"], color=c.s["text_secondary"], max_lines=2,
                                   balance=False))
                ny += hh + 0.08
        made.append((parts, say, margin, notes))
        y += h

    # ---- motion: the pane, then the beats one by one; the reading line lights under the first and light reads along it
    m.add(glass, "float_up", "after", dur=520, offset=0.02, level="subtle")
    if eye:
        m.add(eye[0], "wipe", "with", direction="left", delay=250, dur=600, level="subtle")
        for j, e in enumerate(eye[1]):
            m.add(e, "zoom_fade", "with", delay=500 + j * 80, dur=360, scale_from=0.4)
    for i, (parts, say, margin, notes) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 260
        for e in parts:
            m.add(e, "wipe", trig, direction="left", delay=dl, dur=380)
            trig = "with"
        m.add(margin[0], "zoom_fade", trig, delay=dl, dur=380, scale_from=0.4, level="subtle")
        for j, e in enumerate(margin[1:]):
            m.add(e, "fade", "with", delay=dl + 100 + j * 60, dur=300)
        m.add(say, "float_up", "with", delay=dl + 80, dur=500, offset=0.02, level="subtle")
        for j, e in enumerate(notes):
            m.add(e, "fade", "with", delay=dl + 260 + j * 60, dur=340, level="subtle")
    if eye:
        bx, by, bw, bh = eye[2]
        living.beam(c, m, bx, by, bw, bh, name="Reading Light", delay=1200, t0=1.0)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== landscape: diagonal
def _axis(a) -> dict:
    d = a if isinstance(a, dict) else {}
    return {k: plain(str(d.get(k) or "")).strip() for k in ("low", "high", "label")}


def _players(spec: dict) -> list[dict]:
    out = []
    for q in spec.get("players") or []:
        if not isinstance(q, dict) or not str(q.get("name") or "").strip():
            continue
        try:
            x, y = float(q.get("x", 50)), float(q.get("y", 50))
        except (TypeError, ValueError):
            x = y = 50.0
        out.append({"name": plain(str(q["name"])).strip(), "x": min(100.0, max(0.0, x)), "y": min(100.0, max(0.0, y)),
                    "us": bool(q.get("us")) and not any(o["us"] for o in out), "note": str(q.get("note") or "").strip()})
    return out


def _hit(a, b) -> float:
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


LD_SIDE = {"above": ("n", "nl", "nw", "w"), "below": ("s", "sr", "se", "e")}     # tucked over or under its Ring first
LD_TICK = 0.2                       # a label set off along the line stands this far from its Ring, on a leader tick


def _ld_spot(cx: float, cy: float, r: float, w: float, h: float, where: str):
    """A label of w x h about a Ring of radius r: its top-left corner and how its words are ranged. Above the rising
    line is up and to the left of a Ring, below it down and to the right."""
    k = 0.72 * r
    if where == "nl":                                  # over the Ring, running back down the line's upper side
        return cx + 0.12 - w, cy - r - LD_TICK - h, "r"
    if where == "sr":                                  # under it, running on along the lower side
        return cx - 0.12, cy + r + LD_TICK, "l"
    if where == "n":
        return cx - w / 2, cy - r - 0.07 - h, "ctr"
    if where == "s":
        return cx - w / 2, cy + r + 0.07, "ctr"
    if where == "nw":
        return cx - k - 0.06 - w, cy - k - 0.04 - h, "r"
    if where == "se":
        return cx + k + 0.06, cy + k + 0.04, "l"
    if where == "w":
        return cx - r - 0.1 - w, cy - h + 0.1, "r"
    return cx + r + 0.1, cy - 0.1, "l"                 # "e"


def _ld_blocks(ax: dict, ay: dict, end: str, w_max: float = 2.5):
    """The words at one end of the diagonal: each axis's end there, with the axis's name over it in small capitals.
    Returns (lines, width, height) where each line is (text, role, pt, height, is_label)."""
    lines = []
    for a in (ay, ax):
        if a["label"]:
            lines.append((a["label"].upper(), "body_semibold", 10.5, 0.22, True))
        h = _fit(a[end], "body_semibold", 15, w_max, 2, 1.05)
        if h is None:
            return None
        lines.append((a[end], "body_semibold", 15, h, False))
    w = 0.0
    for t, role, pt, h, lab in lines:
        if lab:
            w = max(w, min(w_max, _one_line(t, role, pt, 1.3) + 0.06))
        else:
            ws = [_one_line(s, role, pt) for s in textfit.measure(t, role, pt, w_max * 72, 1.05).lines]
            w = max(w, min(w_max, max(ws) + 0.06))
    height = sum(ln[3] + (0.04 if ln[4] else 0.1) for ln in lines) - 0.1     # as the layout stacks them
    return lines, w, height


def _ld_nodes(ps: list[dict], start, end, name_pt: float, note_pt: float) -> list[dict]:
    (sx, sy), (ex, ey) = start, end
    length = math.hypot(ex - sx, ey - sy)
    nodes = []
    for q in ps:
        r = 0.2 if q["us"] else 0.15
        nw = _one_line(q["name"], "body_bold" if q["us"] else "body_semibold", name_pt) + 0.1
        nh = textfit.text_height_pt(1, "body_semibold", name_pt, 1.0) / 72 + 0.02
        tw = _one_line(q["note"], "body", note_pt) + 0.1 if q["note"] else 0.0
        if tw > 2.1:                                  # two even lines, never a word alone on the second
            tw = next((w / 100 for w in range(int(tw * 50) + 10, 211, 4) if _fit(q["note"], "body", note_pt, w / 100, 2, 1.05)),
                      2.1)
        th = _h(q["note"], "body", note_pt, tw, 1.05) + 0.02 if q["note"] else 0.0
        nodes.append({**q, "r": r, "rl": r + 0.12 if q["us"] else r, "t": 0.07 + 0.86 * (q["x"] + q["y"]) / 200,
                      "w": max(nw, tw), "nh": nh, "th": th, "h": nh + th})
    order = sorted(range(len(nodes)), key=lambda i: (nodes[i]["t"], i))
    gap = min(0.34, max(0.16, (length * 0.86 - sum(2 * n_["rl"] for n_ in nodes)) / max(1, len(nodes) - 1) * 0.6))
    for _ in range(200):                              # players with near sums are set apart, room for a label each
        moved = False
        for a_, b_ in zip(order, order[1:]):
            a, b = nodes[a_], nodes[b_]
            need = (a["rl"] + b["rl"] + gap) / length
            if b["t"] - a["t"] < need - 1e-6:
                push = (need - (b["t"] - a["t"])) / 2
                a["t"], b["t"] = a["t"] - push, b["t"] + push
                moved = True
        lo, hi = 0.035, 0.965
        if nodes[order[0]]["t"] < lo:
            nodes[order[0]]["t"] = lo
        if nodes[order[-1]]["t"] > hi:
            nodes[order[-1]]["t"] = hi
        if not moved:
            break
    for n_ in nodes:
        n_["cx"], n_["cy"] = sx + n_["t"] * (ex - sx), sy + n_["t"] * (ey - sy)
    return nodes, order


def _ld_place(nodes: list[dict], order: list[int], line, blocks: list, area):
    """A place for every label, above or below the line by turns along it, where it crosses no Ring, no other label,
    the line itself, the words at either end or the edge of the frame. Returns (places, overlap)."""
    (sx, sy), (ex, ey) = line
    x0, y0, x1, y1 = area
    pts = [(sx + (ex - sx) * k / 160, sy + (ey - sy) * k / 160) for k in range(161)]
    rings = [(n_["cx"] - n_["rl"] - 0.04, n_["cy"] - n_["rl"] - 0.04, n_["cx"] + n_["rl"] + 0.04, n_["cy"] + n_["rl"] + 0.04)
             for n_ in nodes]
    rank_of = {i: k for k, i in enumerate(order)}
    orders = [order, order[::-1]]
    rng = random.Random(len(nodes))
    for _ in range(30):
        o = order[:]
        rng.shuffle(o)
        orders.append(o)
    best = None
    for parity in (0, 1):
        for seq in orders:
            placed, cost, bad = {}, 0.0, 0.0
            for i in seq:
                n_ = nodes[i]
                pref = "above" if (rank_of[i] + parity) % 2 else "below"
                other = "below" if pref == "above" else "above"
                pick = None
                for rank, where in enumerate(LD_SIDE[pref] + LD_SIDE[other]):
                    rr = n_["rl"] - 0.04 if n_["us"] else n_["r"]      # our label clears the halo too
                    x, y, align = _ld_spot(n_["cx"], n_["cy"], rr, n_["w"], n_["h"], where)
                    box = (x, y, x + n_["w"], y + n_["h"])
                    out = max(0.0, x0 - box[0]) + max(0.0, box[2] - x1) + max(0.0, y0 - box[1]) + max(0.0, box[3] - y1)
                    over = sum(_hit(box, rg) for j, rg in enumerate(rings) if j != i) + \
                        sum(_hit(box, (q[0] - 0.06, q[1] - 0.035, q[2] + 0.06, q[3] + 0.035)) for q, _ in placed.values()) + \
                        sum(_hit(box, (b[0] - 0.12, b[1] - 0.08, b[2] + 0.12, b[3] + 0.08)) for b in blocks)
                    cross = sum(1 for px_, py_ in pts if box[0] - 0.05 < px_ < box[2] + 0.05 and box[1] - 0.05 < py_ < box[3] + 0.05)
                    score = 1000 * (out + over + 0.01 * cross) + rank * 0.6 + (3 if rank >= 3 else 0)
                    if pick is None or score < pick[0]:
                        pick = (score, box, align, out + over + 0.01 * cross)
                placed[i] = (pick[1], pick[2])
                cost += pick[0]
                bad += pick[3]
            if best is None or (bad, cost) < (best[2], best[1]):
                best = (placed, cost, bad)
            if bad == 0 and cost < 4:
                break
    return [best[0][i] for i in range(len(nodes))], best[2]


def _ld_plan(spec: dict):
    ax, ay, ps = _axis(spec.get("x_axis")), _axis(spec.get("y_axis")), _players(spec)
    if not 3 <= len(ps) <= 8 or len(ps) != len(spec.get("players") or []) or \
            not all((ax["low"], ax["high"], ay["low"], ay["high"])):
        return None
    floor = _floor(spec)
    foot, head = _ld_blocks(ax, ay, "low"), _ld_blocks(ax, ay, "high")
    if foot is None or head is None:
        return None
    _, fw, fh = foot
    _, hw, hh = head
    start = (L + fw + 0.3, floor - max(0.32, fh / 2))
    end = (R - hw - 0.3, TOP + max(0.32, hh / 2))
    fbox = (L, start[1] - fh / 2, L + fw, start[1] + fh / 2)
    hbox = (R - hw, end[1] - hh / 2, R, end[1] + hh / 2)
    for name_pt, note_pt, notes in ((14, 11, True), (13, 10.5, True), (12, 10.5, True)):
        nodes, order = _ld_nodes(ps, start, end, name_pt, note_pt)
        spots, bad = _ld_place(nodes, order, (start, end), [fbox, hbox], (L, TOP - 0.05, R, floor))
        if bad == 0:
            return {"ax": ax, "ay": ay, "ps": ps, "foot": foot, "head": head, "start": start, "end": end, "fbox": fbox,
                    "hbox": hbox, "nodes": nodes, "order": order, "spots": spots, "name_pt": name_pt,
                    "note_pt": note_pt}
    return None


@form("landscape", "diagonal", original="map", fits=lambda s: _ld_plan(s) is not None)
def landscape_diagonal(spec: dict, ctx: Ctx):
    """The market as one rising line: each player stands on a diagonal that runs from where both axes are low to where
    both are high, placed by the sum of its two scores, with its name above or below the line by turns, tied to its
    node by a short tick. Ours is lit,
    larger and haloed; light runs up the line. The low ends of both axes are named at its foot, the high ends at its
    head. For a market that is better read as a single climb than as four quadrants."""
    p = _ld_plan(spec)
    if p is None:
        return hand_back("landscape", spec, ctx, "landscape 'diagonal' needs both ends of both axes named and 3-8 "
                         "players whose names and notes clear each other along one line; drawn as the map")
    rec = ctx.deck.add("landscape", "Title Only")
    rec.meta["variant"] = "diagonal"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    (sx, sy), (ex, ey) = p["start"], p["end"]
    # ---- the line, from where both axes run low to where both run high
    path = living.Path.line((sx, sy), (ex, ey))
    line = living.link(c, path, name="Diagonal", color=lit, width=1.8, tail="triangle")
    foot_dot = c.shape("ellipse", sx - 0.07, sy - 0.07, 0.14, 0.14, name="Diagonal Foot", role="decor",
                       fill=c.s["text_muted"], overlap_ok=True)
    ends = []
    for key, (lines, w, h), box, align in (("Foot", p["foot"], p["fbox"], "r"), ("Head", p["head"], p["hbox"], "l")):
        y = box[1]
        x = box[0] if align == "l" else box[2] - w
        for j, (t, role, pt, hh, lab) in enumerate(lines):
            if lab:
                el = c.text(x, y, w, hh, t, name=f"{key} Axis Label {j + 1}", size=pt, min_size=pt, font_role=role,
                            color=c.accent_text, spacing=1.3, align=align, fit=False, autofit=False, max_lines=1,
                            balance=False)
                y += hh + 0.04
            else:
                el = c.text(x, y, w, hh + 0.04, t, name=f"{key} End {j + 1}", size=pt, min_size=pt, font_role=role,
                            color=c.s["text"] if key == "Head" else c.s["text_secondary"], align=align,
                            line_spacing=1.05, max_lines=2, balance=False)
                y += hh + 0.1
            ends.append(el)
    # ---- the players: a Ring each on the line, its name where it crosses nothing
    made = []
    for i, n_ in enumerate(p["nodes"]):
        us = n_["us"]
        ring = c.ring(n_["cx"], n_["cy"], 2 * n_["r"], name=f"Player {i + 1}", color=lit if us else c.s["text_secondary"],
                      thickness=0.22 if us else 0.18, role="diagram",
                      effects_raw=fx.effects(fx.glow(lit, 7, 40)) if (us and c.dark) else None)[0]
        ring.meta["descr"] = f"{n_['name']}: {n_['x']:.0f}, {n_['y']:.0f}"
        disc = c.shape("ellipse", n_["cx"] - n_["r"] * 0.62, n_["cy"] - n_["r"] * 0.62, n_["r"] * 1.24, n_["r"] * 1.24,
                       name=f"Player {i + 1} Core", role="decor", fill=c.s["panel"] if not us else lit, overlap_ok=True)
        disc.container = ring.id
        box, align = p["spots"][i]
        label = _cell(c, box[0], box[1], n_["w"], n_["nh"] + 0.02, n_["name"], name=f"Player {i + 1} Name",
                      size=p["name_pt"], min_size=p["name_pt"], font_role="body_bold" if us else "body_semibold",
                      color=c.accent_text if us else c.s["text"], align=align, line_spacing=1.0, fit=False,
                      autofit=False, balance=False)
        note = _cell(c, box[0], box[1] + n_["nh"], n_["w"], n_["th"], n_["note"], name=f"Player {i + 1} Note",
                     size=p["note_pt"], min_size=p["note_pt"], color=c.s["text_secondary"], align=align,
                     line_spacing=1.05, fit=False, autofit=False, balance=False) if n_["note"] else None
        # a label set off along the line hangs on a short tick from its own Ring, so it never reads as the
        # neighbour's (the 2.0 review: eight names, each between two Rings)
        tick = None
        rr = n_["rl"] - 0.04 if us else n_["r"]
        if box[0] < n_["cx"] < box[2]:
            above, below = (n_["cy"] - rr) - box[3], box[1] - (n_["cy"] + rr)
            col = lit if us else c.s["text_secondary"]
            if above >= 0.12:
                y_a, y_b, a_top, a_bot = box[3] + 0.03, n_["cy"] - rr - 0.03, 30, 85
            elif below >= 0.12:
                y_a, y_b, a_top, a_bot = n_["cy"] + rr + 0.03, box[1] - 0.03, 85, 30
            else:
                y_a = y_b = None
            if y_a is not None:
                tick = c.shape("rect", n_["cx"] - 0.01, y_a, 0.02, y_b - y_a, name=f"Player {i + 1} Tick", role="decor",
                               overlap_ok=True, line_raw=NOLINE, fill_raw=fx.linear([(col, 0, a_top), (col, 100, a_bot)], 90))
        made.append((n_, ring, disc, label, note, tick))

    # ---- motion: the line draws up from its foot, the ends are named, the players land in order along it, ours last
    m.add(foot_dot, "zoom_fade", "after", dur=300, scale_from=0.3)
    m.add(line, "wipe", "with", direction="left", delay=100, dur=900, level="subtle")
    m.stagger(ends, "fade", first="with", gap=60, dur=360, level="subtle")
    seq = sorted(range(len(made)), key=lambda i: (made[i][0]["us"], made[i][0]["t"]))
    for k, i in enumerate(seq):
        n_, ring, disc, label, note, tick = made[i]
        trig = m.step if (n_["us"] and ctx.trigger == "click") else ("after" if k == 0 or n_["us"] else "with")
        dl = k * 130 if trig == "with" else 0
        m.add(ring, "zoom_fade", trig, delay=dl, dur=520 if n_["us"] else 400, scale_from=0.3, level="subtle")
        m.add(disc, "fade", "with", delay=dl + 80, dur=300)
        m.add(tick, "wipe", "with", direction="bottom" if tick is not None and tick.y < n_["cy"] else "top",
              delay=dl + 100, dur=260, level="subtle")
        m.add(label, "fade", "with", delay=dl + 140, dur=360, level="subtle")
        m.add(note, "fade", "with", delay=dl + 200, dur=340, level="subtle")
        if n_["us"]:
            living.halo(c, m, ring, color=lit, pad=0.08, delay=dl + 300)
    boxes = [(n_["cx"] - n_["rl"] - 0.05, n_["cy"] - n_["rl"] - 0.05, n_["cx"] + n_["rl"] + 0.05, n_["cy"] + n_["rl"] + 0.05)
             for n_ in p["nodes"]]
    living.packets(c, m, path, name="Diagonal Light", size=0.12, speed=1.4, rest=1200, tail=2, delay=1600, avoid=boxes)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_WS_MIN = {"headline": "Write down how *one site* connects today",
           "task": "Describe the route from one branch to the internet, box by box.", "minutes": 10}
_WS_TYPICAL = {"headline": "Fill in the sheet for *your busiest site*", "kicker": "Exercise 2",
               "task": "Take the site that calls the help desk most and work through it.", "minutes": 15,
               "steps": ["Name the site and how many people work there", "List every box between users and the internet",
                         "Note who fixes each box when it fails"],
               "output": "One sheet per table, handed to the facilitator"}
_WS_MOST = {"headline": "Plan the first three sites *for the pilot*", "kicker": "Breakout",
            "task": "Agree which sites move first and what must be true before each one moves.", "minutes": 25,
            "groups": "Regional teams",
            "steps": ["Choose three sites and say why", "Name the owner for the night",
                      "Write the test that proves it worked", "Note what would stop you"],
            "output": "A one-page plan per region for the readout", "source": "Sample content for the form check"}

_VS_MIN = {"headline": "Quick check before we *move on*", "question": "Does a remote user need a VPN client of their own?",
           "choices": ["Yes", "No"], "answer": 2}
_VS_TYPICAL = {"headline": "Where does inspection *happen*?", "kicker": "Knowledge check",
               "question": "A user in Lisbon opens a SaaS app. Where is the traffic inspected?",
               "choices": ["In the head office data centre", "At the PoP nearest the user"], "answer": 2,
               "explain": "Every flow is inspected at the PoP it enters, close to the user."}
_VS_MOST = {"headline": "Pick the *faster* path to a new store", "kicker": "Check yourself",
            "question": "A store opens next month and needs network and security on day one. Which plan gets it "
                        "live sooner?",
            "choices": ["Order a circuit, ship a firewall, book an engineer",
                        "Ship a socket that pulls its policy at power-up"],
            "answer": 2, "explain": "The socket finds the nearest PoP and takes the store policy.",
            "source": "Sample content"}

_PM_MIN = {"headline": "Who we are meeting on *Thursday*", "persona": {"name": "Dana", "role": "Network lead"},
           "cares": ["Uptime at every store", "Fewer night changes"], "pains": ["Too many consoles", "Slow ticket queues"],
           "say": ["One place to change policy"], "avoid": ["Talking price first"]}
_PM_TYPICAL = {"headline": "Talk to the network lead about *her nights*", "kicker": "Buyer profile",
               "persona": {"name": "Maria Costa", "role": "Head of network, retail",
                           "about": "Runs 300 stores with a team of six."},
               "cares": ["Stores open on time", "A calm on-call rota", "Clear change windows"],
               "pains": ["Firewalls patched by hand", "Four vendors to chase"],
               "say": ["A new store is live in a day", "One policy reaches every site"],
               "avoid": ["Talking price first", "Product names"]}
_PM_MOST = {"headline": "The security lead *signs off* the pilot", "kicker": "Persona",
            "persona": {"name": "Sam Okafor", "role": "Security lead", "about": "Owns the audit and the board report."},
            "cares": ["A clean audit", "Seeing every user", "Short reports", "Fewer alerts"],
            "pains": ["Laptop blind spots", "Logs in five places", "Slow incident reviews"],
            "say": ["One log for every flow", "Proof from the pilot", "Rules you can read"],
            "avoid": ["Big promises", "Jargon", "Rival bashing"], "source": "Sample content for the form check"}

_DG_MIN = {"headline": "Two habits for the *first call*", "do": ["Ask how a change gets made today", "Let them draw it"],
           "dont": ["Open with the product", "Guess their topology"]}
_DG_TYPICAL = {"headline": "House rules for the discovery *workshop*", "kicker": "Field guide",
               "do": ["Start with the sites they worry about", "Write their words on the board", "Agree the next step"],
               "dont": ["Read the slides aloud", "Argue about the incumbent", "Leave without a date"]}
_DG_MOST = {"headline": "Ten rules for a policy *the whole team can read*", "kicker": "Policy hygiene",
            "labels": {"do": "Keep", "dont": "Drop"},
            "do": ["Name each rule for what it allows", "Group users by role", "Log every block",
                   "Review rules each quarter", "Test in one site first"],
            "dont": ["Use any-any rules", "Name a rule after a person", "Copy old rules over",
                     "Stack exceptions on exceptions", "Change rules on a Friday"],
            "source": "Sample content for the form check"}

_WL_MIN = {"headline": "One new view and *two fixes*",
           "changes": [{"title": "Faster tunnel setup on mobile", "tag": "improved"},
                       {"title": "Site health view", "tag": "new"},
                       {"title": "Report exports keep their filters", "tag": "fixed"}]}
_WL_TYPICAL = {"headline": "The spring release leads with *policy search*", "kicker": "Release notes",
               "changes": [{"title": "Policy search", "tag": "new",
                            "text": "Find any rule by user, site or app in a second."},
                           {"title": "Site health view", "tag": "improved",
                            "text": "Every link and tunnel on one screen, live."},
                           {"title": "Mobile tunnel setup", "tag": "improved",
                            "text": "Laptops and phones connect in about half the time."},
                           {"title": "Faster log search", "tag": "improved",
                            "text": "A month of events comes back in seconds."},
                           {"title": "Exports keep filters", "tag": "fixed",
                            "text": "A saved report opens the way you left it."}]}
_WL_MOST = {"headline": "Everything that shipped *this quarter*", "kicker": "Quarterly release briefing",
            "changes": [{"title": "Policy suggestions", "tag": "preview",
                         "text": "Draft rules from real traffic, for you to approve."},
                        {"title": "Site health view", "tag": "new", "text": "Links, tunnels and the nearest PoP, live."},
                        {"title": "Scheduled reports", "tag": "improved", "text": "The weekly summary lands on the day you pick."},
                        {"title": "Laptop tunnel setup", "tag": "improved", "text": "Hotel networks connect twice as fast."},
                        {"title": "Month-long log search", "tag": "improved", "text": "Thirty days of events back in seconds."},
                        {"title": "Saved report filters", "tag": "fixed", "text": "Reports open the way they were saved."},
                        {"title": "Audit trail time zones", "tag": "fixed", "text": "Each entry shows local time beside UTC."},
                        {"title": "Alert repeats", "tag": "fixed", "text": "One alert per event, even overnight."}],
            "source": "Release notes, placeholder"}

_SB_MIN = {"headline": "Find any rule *in a second*", "feature": "Policy search",
           "what": "A search box that reads every rule in the console.",
           "why": "Admins stop scrolling through hundreds of rules to answer one question."}
_SB_TYPICAL = {"headline": "Every site's health on *one screen*", "feature": "Site health", "tag": "New this spring",
               "what": "A live view of each site's links, tunnels and nearest PoP.",
               "why": "The network team sees a failing link before the store does, and knows which carrier to call.",
               "how": ["Open Monitoring and choose Site health", "Pin the sites you watch most"]}
_SB_MOST = {"headline": "The console now *drafts your rules*", "kicker": "Feature spotlight",
            "feature": "Policy suggestions", "tag": "Pilot preview",
            "what": "It reads a month of traffic and drafts the rules for you.",
            "why": "Teams leaving an old firewall start with a draft on day one.",
            "how": ["Turn it on in Policy", "Let traffic run a week", "Approve or edit each rule",
                    "Publish to one site first"],
            "source": "Product briefing, placeholder"}

_TP_MIN = {"headline": "How to *open the call*",
           "beats": [{"say": "You told us new stores wait weeks for a circuit and a firewall."},
                     {"say": "Here is a store that went live in an afternoon with one socket."}]}
_TP_TYPICAL = {"headline": "The demo in *four beats*", "kicker": "Talk track",
               "beats": [{"say": "Start with the problem they named: sites that take weeks to bring online.",
                          "ask": "How long did the last store take?", "time": "2 min"},
                         {"say": "Add a site with a socket and one policy, live.", "show": "The new site turning green",
                          "time": "4 min"},
                         {"say": "Put a remote user on the same rules as the office.",
                          "ask": "Who manages remote access today?", "show": "One rule for both", "time": "3 min"},
                         {"say": "Close on the single console and the single bill.",
                          "ask": "What would you retire first?", "time": "1 min"}]}
_TP_MOST = {"headline": "A first call that ends with a *pilot booked*", "kicker": "Launch enablement",
            "beats": [{"say": "Open on the pain: three consoles and no single view.",
                       "ask": "Who owns an outage?", "show": "Their diagram", "time": "3 min"},
                      {"say": "One policy for a store, a laptop and a cloud app.",
                       "ask": "How many rule sets today?", "show": "The policy page", "time": "5 min"},
                      {"say": "Trace a blocked threat from the event to the rule.",
                       "ask": "How long does that take now?", "show": "An event", "time": "5 min"},
                      {"say": "Plan the cutover for their first five sites.",
                       "ask": "Which site goes first?", "show": "A rollout plan", "time": "4 min"},
                      {"say": "Agree the pilot: two sites, thirty days, one goal.",
                       "ask": "Who signs off?", "show": "The pilot page", "time": "3 min"}],
            "source": "Enablement plan, placeholder timings"}

_LX = {"low": "A box at each site", "high": "One cloud service"}
_LY = {"low": "Network only", "high": "Network and security"}
_LD_MIN = {"headline": "Only one option runs *both* as a service", "x_axis": _LX, "y_axis": _LY,
           "players": [{"name": "Cato", "x": 86, "y": 84, "us": True}, {"name": "The incumbent", "x": 20, "y": 70},
                       {"name": "Vendor A", "x": 30, "y": 22}]}
_LD_TYPICAL = {"headline": "The market climbs from boxes to *one service*", "kicker": "Positioning",
               "x_axis": {**_LX, "label": "How it is delivered"}, "y_axis": {**_LY, "label": "What it covers"},
               "players": [{"name": "Cato", "x": 88, "y": 86, "us": True, "note": "One service, one policy"},
                           {"name": "The incumbent", "x": 16, "y": 60, "note": "Strong firewall, box by box"},
                           {"name": "Vendor A", "x": 50, "y": 56, "note": "Appliances, cloud console"},
                           {"name": "Vendor B", "x": 78, "y": 52, "note": "Cloud network, security added"},
                           {"name": "Carrier MPLS", "x": 14, "y": 10, "note": "A managed circuit"}]}
_LD_MOST = {"headline": "The shortlist, ranked by *how far each name has climbed*", "kicker": "Positioning",
            "x_axis": {"low": "Hardware at every site", "high": "Delivered as one service", "label": "How it is delivered"},
            "y_axis": {"low": "Connectivity only", "high": "Network and security", "label": "What it covers"},
            "players": [{"name": "Cato", "x": 92, "y": 92, "us": True, "note": "One service, one policy"},
                        {"name": "Vendor C", "x": 70, "y": 66, "note": "Two products, one contract"},
                        {"name": "Vendor D", "x": 72, "y": 44, "note": "Security, no backbone"},
                        {"name": "Vendor B", "x": 60, "y": 34, "note": "Cloud network first"},
                        {"name": "Vendor A", "x": 30, "y": 46, "note": "Appliances, cloud console"},
                        {"name": "The incumbent", "x": 12, "y": 48, "note": "Firewall, box by box"},
                        {"name": "Regional integrator", "x": 26, "y": 14, "note": "Managed boxes"},
                        {"name": "Carrier MPLS", "x": 8, "y": 6, "note": "A managed circuit"}],
            "source": "Analyst notes and customer interviews, placeholder"}

SAMPLES = {
    ("exercise", "worksheet"): [_WS_MIN, _WS_TYPICAL, _WS_MOST],
    ("quiz", "versus"): [_VS_MIN, _VS_TYPICAL, _VS_MOST],
    ("persona", "map"): [_PM_MIN, _PM_TYPICAL, _PM_MOST],
    ("do_dont", "grid"): [_DG_MIN, _DG_TYPICAL, _DG_MOST],
    ("whats_new", "lead"): [_WL_MIN, _WL_TYPICAL, _WL_MOST],
    ("spotlight", "banner"): [_SB_MIN, _SB_TYPICAL, _SB_MOST],
    ("talk_track", "prompter"): [_TP_MIN, _TP_TYPICAL, _TP_MOST],
    ("landscape", "diagonal"): [_LD_MIN, _LD_TYPICAL, _LD_MOST],
}
