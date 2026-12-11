"""Workshop kinds (2.0 draft): slides the room does something with - read from the back of a room, so each one is
built around one unmistakable object.

exercise   card       a timed task: a large timer Ring (the arc is the timebox), the task, numbered steps, what to bring back
           stations   the task across the top with who works on it, then the steps as stations on a path that runs
                      from a small timer to the output
quiz       tiles      a question with lettered answer tiles; the right one lights on its own click
           list       the question very large at the left, the choices as lettered rows at the right
persona    profile    who the person is in a band, then what they care about, struggle with and what to say to them
           card       an identity card: a lit panel with the person, labelled rows beside it
do_dont    split      Do (lit, filled Ring marks) beside Don't (quiet, crossed Ring marks)
           pairs      each don't joined by a lit link to the do that replaces it
"""
from __future__ import annotations

import re

from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import (CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind,
                   source_line)

NOLINE = "<a:ln><a:noFill/></a:ln>"
TOP, FLOOR = 2.2, 6.35             # the content area: under a two-line headline, above the source line
ROOM = FLOOR - TOP
WHITE = "FFFFFF"                   # words on the lit feature panel

_WORDS = {
    "en": {"minutes": "minutes", "minute": "minute", "bring": "Bring back", "answer": "Answer", "why": "Why",
           "note": "Note", "cares": "Cares about", "pains": "Struggles with", "say": "Say this", "avoid": "Avoid",
           "do": "Do", "dont": "Don't", "instead": "Do instead"},
    "pt": {"minutes": "minutos", "minute": "minuto", "bring": "O que entregar", "answer": "Resposta", "why": "Por quê",
           "note": "Nota", "cares": "Valoriza", "pains": "Dificuldades", "say": "Diga isto", "avoid": "Evite",
           "do": "Faça", "dont": "Não faça", "instead": "Faça assim"},
    "es": {"minutes": "minutos", "minute": "minuto", "bring": "Qué entregar", "answer": "Respuesta", "why": "Por qué",
           "note": "Nota", "cares": "Le importa", "pains": "Le cuesta", "say": "Diga esto", "avoid": "Evite",
           "do": "Haz", "dont": "No hagas", "instead": "Haz esto"},
    "fr": {"minutes": "minutes", "minute": "minute", "bring": "À rapporter", "answer": "Réponse", "why": "Pourquoi",
           "note": "Note", "cares": "Ce qui compte", "pains": "Ce qui bloque", "say": "À dire", "avoid": "À éviter",
           "do": "À faire", "dont": "À ne pas faire", "instead": "À faire plutôt"},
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


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _fl(pt: float, ls: float = 1.15) -> float:
    """The height of a text's first line: a mark centred on it sits level with the words."""
    return textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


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


def _pill_size(text: str, max_w: float, wide: float | None = None):
    """(pt, w, h[, pad]) of a label pill that holds `text` on one line, or on two (three at the last) at a smaller
    size. Given `wide`, a line that overruns `max_w` stays one line in a pill up to that wide (snugger at the sides)."""
    for pt in (15, 14, 13):
        tw = _one_line(text, "body_semibold", pt)
        if tw + 0.56 <= max_w:
            return pt, tw + 0.56, 0.48
    for pt in ((13, 12) if wide else ()):
        tw = _one_line(text, "body_semibold", pt)
        if tw + 0.44 <= wide:
            return pt, tw + 0.44, 0.48, 0.2
    for pt, lines in ((13, 2), (12, 2), (12, 3)):
        h = _fit(text, "body_semibold", pt, max_w - 0.5, lines, 1.1)
        if h is not None:
            return pt, max_w, h + 0.26
    return 12, max_w, _h(text, "body_semibold", 12, max_w - 0.5, 1.1) + 0.26


def _pill(c, x: float, y: float, text: str, size, *, name: str):
    pt, w, h = size[:3]
    pad = size[3] if len(size) > 3 else 0.25
    pill = c.panel(x, y, w, h, name=name, prst="roundRect", adj={"adj": 50000})
    t = c.text(x + pad, y, w - 2 * pad, h, text, name=f"{name} Text", size=pt, min_size=pt, font_role="body_semibold",
               color=c.s["text"], align="ctr", anchor="ctr", max_lines=3, line_spacing=1.1, autofit=False, balance=False,
               container=pill.id)
    return pill, t


# ================================================================== the timer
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
    num = str(int(v)) if re.fullmatch(r"\d+(?:[.,]0+)?", txt) else txt
    return num, min(1.0, v / 60), _say("minute" if v == 1 else "minutes")


def _timer(c, cx: float, cy: float, d: float, mins, *, name: str, unit_pt: float, glow: bool = True, t: float = 0.075):
    """A timer Ring: a quiet track, a lit arc from twelve o'clock for the timebox (a share of the hour), the minutes
    inside. Returns its parts and the circle its light runs on."""
    lit = _lit(c)
    num, frac, unit = mins if mins else ("?", 0.25, _say("minutes"))
    track = c.ring(cx, cy, d, name=f"{name} Track", color=c.s["text_muted"], alpha=30, thickness=t, role="diagram")[0]
    eff = fx.effects(fx.glow(lit, 7 * living.strength(c), 42)) if (glow and c.dark) else None
    if frac >= 0.999:
        arc = c.ring(cx, cy, d, name=f"{name} Arc", color=lit, thickness=t, role="diagram", effects_raw=eff)[0]
    else:
        arc = c.arc(cx, cy, d, 270, (270 + 360 * max(0.03, frac)) % 360, name=f"{name} Arc", color=lit, thickness=t,
                    effects_raw=eff)
    inner = d * (1 - 2 * t)
    nw = inner * 0.8
    size = textfit.fit(plain(num), "headline", nw * 72, inner * 0.46 * 72, max(30, d * 36), 18, 0.9, max_lines=1).pt
    nh = textfit.text_height_pt(1, "headline", size, 0.9) / 72 + 0.04
    uh = textfit.text_height_pt(1, "body_semibold", unit_pt, 1.0) / 72 + 0.04
    gy = cy - (nh + 0.03 + uh) / 2 + 0.02
    numeral = c.text(cx - nw / 2, gy, nw, nh, num, name=f"{name} Numeral", size=size, min_size=size, font_role="headline",
                     align="ctr", anchor="ctr", max_lines=1, number=True, line_spacing=0.9, autofit=False, balance=False)
    unit_el = c.text(cx - nw / 2, gy + nh + 0.03, nw, uh, unit.upper(), name=f"{name} Unit", size=unit_pt,
                     font_role="body_semibold", color=c.s["text_secondary"], align="ctr", spacing=1.4, fit=False,
                     autofit=False, balance=False)
    path = living.circle(cx, cy, d / 2 - t * d / 2)
    rest = max(0.03, frac) if frac < 0.999 else 0.5            # the light rests at the lit arc's leading end, never
                                                               # on the free track, where it read as a second marker
    return {"track": track, "arc": arc, "num": numeral, "unit": unit_el, "path": path, "rest": rest, "band": t * d}


# ================================================================== exercise: card (the kind's own layout)
_CARD_ALONE = ((44, 0, 0), (40, 0, 0), (36, 0, 0), (32, 0, 0), (30, 0, 0), (28, 0, 0))
_CARD_TIERS = ((32, 19, 17), (30, 18, 17), (28, 17, 16), (26, 16, 16), (24, 16, 15), (24, 15, 15), (22, 15, 14),
               (22, 14, 14), (20, 14, 13), (20, 13, 13))


def _exercise(spec: dict):
    return _str(spec.get("task")), _mins(spec), _strs(spec.get("steps")), _str(spec.get("output")), _str(spec.get("groups"))


def _card_plan(spec: dict, force: bool = False):
    task, mins, steps, out, groups = _exercise(spec)
    steps = steps[:4]
    d = 3.1 if groups else 3.3
    pill = _pill_size(groups, d, wide=d + 0.45) if groups else None      # one line, up to the gap before the words
    rx = L + d + 0.7
    rw = R - rx
    lab = _say("bring").upper()
    lab_w = _one_line(lab, "body_semibold", 11, 1.4) + 0.44
    alone = not steps and not out
    tiers = _CARD_ALONE if alone else _CARD_TIERS

    def attempt(tpt, spt, opt, loose):
        if loose:
            th, sh = _h(task, "headline", tpt, rw, 1.0), [_h(s, "body", spt, rw - 0.66) for s in steps]
            oh = _h(out, "body", opt, rw - 0.6 - lab_w) if out else 0.0
        else:
            th = _fit(task, "headline", tpt, rw, 4 if alone else 3, 1.0)
            sh = [_fit(s, "body", spt, rw - 0.66, 2) for s in steps]
            oh = _fit(out, "body", opt, rw - 0.6 - lab_w, 2) if out else 0.0
            if th is None or None in sh or oh is None:
                return None
        rows = [max(0.4, 0.2 - _fl(spt) / 2 + h) for h in sh]
        steps_h = sum(rows) + 0.14 * max(0, len(rows) - 1)
        strip_h = max(0.66, oh + 0.36) if out else 0.0
        H = th + (0.36 + steps_h if steps else 0.0) + (0.36 + strip_h if out else 0.0)
        if H > ROOM and not loose:
            return None
        return {"task": task, "mins": mins, "steps": steps, "out": out, "groups": groups, "d": d, "pill": pill, "rx": rx,
                "rw": rw, "lab": lab, "lab_w": lab_w, "tpt": tpt, "spt": spt, "opt": opt, "th": th, "sh": sh, "rows": rows,
                "oh": oh, "strip_h": strip_h, "H": H}

    for tpt, spt, opt in tiers:
        p = attempt(tpt, spt, opt, False)
        if p:
            return p
    return attempt(*tiers[-1], True) if force else None


@kind("exercise", group="narrative",
      purpose="Hand the room a timed task: what to do, how long it takes, how to go about it and what to bring back.",
      use_when="A workshop, training or working session that sets an exercise or a breakout. One task, a time in "
               "minutes, up to four steps and the output each group returns. `groups` says who works on it in a few "
               "words (\"Groups of four\", \"Same tables, then the whole room\"): six words at most.",
      required=["headline", "task", "minutes"], optional=["steps", "output", "groups", "kicker", "source"],
      limits={"steps": [0, 4], "minutes": [1, 120], "task_words": 30, "step_words": 14, "output_words": 20,
              "groups_words": 6},
      motion="The timer's arc sweeps in from twelve o'clock as the task appears; a light keeps circling the dial. The "
             "steps follow in order, then the strip of what to bring back.",
      original="card", signature={"task", "minutes"}, aliases=("activity", "breakout"))
def exercise(spec: dict, ctx: Ctx):
    """A timed exercise: a large timer Ring at the left, its numeral the minutes and its lit arc the timebox (a share
    of the hour), the task in large type beside it, the steps numbered and what each group brings back in a strip."""
    rec = ctx.deck.add("exercise", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    steps = clamp_items(_strs(spec.get("steps")), 0, 4, ctx, "exercise.steps")
    p = _card_plan({**spec, "steps": steps}, force=True)
    if p["mins"] is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: exercise needs `minutes` as a number; the timer shows a question mark")
    d, rx, rw = p["d"], p["rx"], p["rw"]
    mid = TOP + ROOM / 2
    left_h = d + (0.26 + p["pill"][2] if p["pill"] else 0.0)
    ly = mid - left_h / 2
    cx, cy = L + d / 2, ly + d / 2
    tm = _timer(c, cx, cy, d, p["mins"], name="Timer", unit_pt=14)
    pill = None
    if p["pill"]:
        pw = p["pill"][1]
        pill = _pill(c, max(L, cx - pw / 2), ly + d + 0.26, p["groups"], p["pill"], name="Groups")

    y = mid - min(p["H"], ROOM) / 2
    task = c.text(rx, y, rw, p["th"] + 0.06, p["task"], name="Task", size=p["tpt"], min_size=min(p["tpt"], 20),
                  font_role="headline", line_spacing=1.0, max_lines=4 if not (p["steps"] or p["out"]) else 3,
                  anchor="t")
    y += p["th"] + 0.36
    rows = []
    lit = _lit(c)
    for i, s in enumerate(p["steps"]):
        rcy = y + 0.2
        ring, num = _num_ring(c, rx + 0.2, rcy, 0.4, i + 1, name=f"Step {i + 1}", pt=13, color=lit)
        txt = c.text(rx + 0.66, rcy - _fl(p["spt"]) / 2, rw - 0.66, p["sh"][i] + 0.06, s, name=f"Step {i + 1} Text",
                     size=p["spt"], min_size=min(p["spt"], 12), color=c.s["text"], max_lines=2, balance=False)
        rows.append((ring, num, txt))
        y += p["rows"][i] + 0.14
    strip = []
    if p["out"]:
        y += 0.36 - 0.14 if p["steps"] else 0.0
        sh = p["strip_h"]
        panel = c.panel(rx, y, rw, sh, name="Output Strip")
        lab = c.text(rx + 0.3, y, p["lab_w"] - 0.3, sh, p["lab"], name="Output Label", size=11, min_size=11,
                     font_role="body_semibold", color=c.accent_text if not c.dark else c.s["accent"], spacing=1.4,
                     anchor="ctr", fit=False, autofit=False, balance=False, container=panel.id)
        div = _rule(c, rx + 0.3 + p["lab_w"] - 0.22, y + 0.16, sh - 0.32, name="Output Divider", vertical=True,
                    container=panel.id)
        txt = c.text(rx + 0.3 + p["lab_w"], y, rw - 0.6 - p["lab_w"], sh, p["out"], name="Output Text", size=p["opt"],
                     min_size=min(p["opt"], 12), color=c.s["text"], anchor="ctr", max_lines=2, balance=False,
                     container=panel.id)
        strip = [panel, lab, div, txt]

    # ---- motion: the dial and the task, then the timebox sweeps in; the steps in order; what to bring back
    m.add(tm["track"], "fade", "after", dur=400)
    m.add(tm["num"], "zoom_fade", "with", delay=100, dur=500, scale_from=0.8)
    m.add(tm["unit"], "fade", "with", delay=250, dur=400)
    m.add(task, "fade", "with", delay=150, dur=500)
    if pill:
        m.add(pill[0], "fade", "with", delay=350, dur=400)
        m.add(pill[1], "fade", "with", delay=420, dur=400)
    m.add(tm["arc"], "wheel", "with", delay=450, dur=1400, level="subtle")
    for i, (ring, num, txt) in enumerate(rows):
        m.add(ring, "zoom_fade", "after" if i == 0 else "with", delay=i * 200, dur=380, scale_from=0.5)
        m.add(num, "fade", "with", delay=i * 200 + 120, dur=300)
        m.add(txt, "fade", "with", delay=i * 200 + 100, dur=420)
    if strip:
        m.add(strip[0], "float_up", "after", dur=520, offset=0.02)
        for j, e in enumerate(strip[1:]):
            m.add(e, "fade", "with", delay=180 + 60 * j, dur=380)
    living.packets(c, m, tm["path"], name="Timer Light", size=min(0.17, tm["band"] * 0.85), speed=1.5, tail=2, loop=True,
                   t0=tm["rest"], delay=600, count=1)      # one light: a second, half a turn on, rests on the free track
    source_line(rec, spec.get("source"))
    return rec


def _num_ring(c, cx: float, cy: float, d: float, k: int, *, name: str, pt: float, color: str, ink: str | None = None,
              container: int | None = None):
    ring = c.ring(cx, cy, d, name=f"{name} Ring", color=color, thickness=0.1, role="diagram")[0]
    ring.container = container
    num = c.text(cx - d / 2, cy - d / 2, d, d, str(k), name=f"{name} Number", size=pt, min_size=pt, font_role="body_semibold",
                 color=ink or c.s["text"], align="ctr", anchor="ctr", fit=False, autofit=False, balance=False,
                 container=container)
    return ring, num


# ================================================================== exercise: stations
_ST_TASK = (28, 26, 24)            # the task in headline type: one line across the slide when it can, else two
_ST_STEP = (17, 16, 15, 14)        # the station labels: two lines when they can, three only at the smaller sizes
_ST_GAP = 0.5                      # the least air between the task (or its groups) and the path


def _st_pill(groups: str):
    """(pt, w, h) of the groups pill that stands under the task: one line, as long as the words need (up to half the
    slide), so a groups line of six words or so holds. None when it would run longer."""
    for pt in (15, 14, 13):
        tw = _one_line(groups, "body_semibold", pt)
        if tw + 0.56 <= CW / 2:
            return pt, tw + 0.56, 0.48
    return None


def _stations_plan(spec: dict):
    """The stations' geometry from the measured words, or None: 2-4 steps, a time, an output, a task of two lines at
    most at 24pt, station labels of three lines at most (two wherever a size from 17pt to 14pt allows) and a groups
    line that fits one pill (about six words). The plan is made for a headline of two lines; under a one-line headline
    the layout sits higher and gives the spare room to the path."""
    task, mins, steps, out, groups = _exercise(spec)
    n = len(steps)
    if not task or mins is None or not out or not 2 <= n <= 4 or len(spec.get("steps") or []) != n:
        return None
    pill = _st_pill(groups) if groups else None
    if groups and pill is None:
        return None
    lab = _say("bring").upper()
    if _one_line(lab, "body_semibold", 11, 1.4) > (2.45 if n == 4 else 2.8) - 0.56:
        return None
    d2, sd = 1.5, 0.62
    hx = L + d2 / 2                                       # the timer's centre
    x0 = hx + d2 / 2 + 0.3
    task_fit = next(((tpt, th) for lines in (1, 2) for tpt in _ST_TASK
                     for th in [_fit(task, "headline", tpt, CW, lines, 1.0)] if th is not None), None)
    if task_fit is None:
        return None
    tpt, th = task_fit
    head_h = th + (0.2 + pill[2] if pill else 0.0)
    # labels of two lines at the largest size any output width allows, then three lines at the smaller sizes
    for lines, sizes in ((2, _ST_STEP), (3, _ST_STEP[2:])):
        for spt in sizes:
            for ow in ((2.75, 2.45) if n == 4 else (3.1, 2.8)):
                seg = (R - ow - 0.3 - x0) / n
                sw = seg - 0.16
                shs = [_fit(s, "body", spt, sw, lines) for s in steps]
                opt = spt
                oh = _fit(out, "body", opt, ow - 0.56, 5)
                if None in shs or oh is None:
                    continue
                oh_card = 0.3 + 0.26 + 0.12 + oh + 0.3
                above = max(d2 / 2, oh_card / 2, sd / 2)
                below = max(d2 / 2, sd / 2 + 0.22 + max(shs), oh_card / 2)
                H = head_h + _ST_GAP + above + below
                if H <= ROOM:
                    return {"task": task, "mins": mins, "steps": steps, "out": out, "groups": groups, "n": n, "d2": d2,
                            "sd": sd, "ow": ow, "pill": pill, "hx": hx, "x0": x0, "seg": seg, "sw": sw, "lab": lab,
                            "tpt": tpt, "spt": spt, "opt": opt, "th": th, "shs": shs, "lines": lines, "oh": oh,
                            "oh_card": oh_card, "above": above, "below": below, "head_h": head_h, "H": H}
    return None


def _stations_why(spec: dict) -> str:
    """What keeps a slide off the stations, in the words of its own fields (the fallback note names the real cause)."""
    task, mins, steps, out, groups = _exercise(spec)
    n = len(steps)
    if not 2 <= n <= 4 or len(spec.get("steps") or []) != n:
        return f"holds 2-4 steps (this slide has {len(spec.get('steps') or [])})"
    if not task or mins is None or not out:
        return "needs a `task`, `minutes` as a number and an `output` for the path to end in"
    if groups and _st_pill(groups) is None:
        return "holds a `groups` line of about six words; this one is longer"
    if _fit(task, "headline", 24, CW, 2, 1.0) is None:
        return "holds a `task` of two lines at 24pt; this one runs longer"
    sw = (R - (2.45 if n == 4 else 2.8) - 0.3 - (L + 1.8)) / n - 0.16
    if any(_fit(s, "body", 14, sw, 3) is None for s in steps):
        return "holds steps of three lines under their stations at 14pt; shorten the longest step"
    if _fit(out, "body", 14, (2.45 if n == 4 else 2.8) - 0.56, 5) is None:
        return "holds an `output` of five lines in its card; shorten it"
    return "has no room for this task, steps and output together under the headline"


@form("exercise", "stations", original="card", fits=lambda s: _stations_plan(s) is not None)
def exercise_stations(spec: dict, ctx: Ctx):
    """The task across the slide with who works on it in a pill under it, then the steps as stations on a lit path
    that starts at a small timer and ends in the output, lit as the place the work arrives. For an exercise of two to
    four steps where the order matters and the room should see where it ends."""
    from .signature import feature_panel
    p = _stations_plan(spec)
    if p is None:
        return hand_back("exercise", spec, ctx, f"exercise 'stations' {_stations_why(spec)}; drawn as the card")
    rec = ctx.deck.add("exercise", "Title Only")
    rec.meta["variant"] = "stations"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    n, d2, sd, ow, hx = p["n"], p["d2"], p["sd"], p["ow"], p["hx"]
    # the task stands close under the headline (higher under one line than two); a little of the room left goes to
    # the air above the path and the rest stays at the foot, so no wide empty band opens anywhere
    hb = (head.y + head.text_h) if head is not None else 1.4
    y0 = min(TOP, max(1.92, hb + 0.48))
    spare = max(0.0, FLOOR - y0 - p["H"])
    task = c.text(L, y0, CW, p["th"] + 0.06, p["task"], name="Task", size=p["tpt"], min_size=p["tpt"],
                  font_role="headline", line_spacing=1.0, max_lines=2)
    # who works on it, on a pill under the task
    pill = _pill(c, L, y0 + p["th"] + 0.2, p["groups"], p["pill"], name="Groups") if p["pill"] else None
    yp = y0 + p["head_h"] + _ST_GAP + min(0.35, spare * 0.4) + p["above"]
    tm = _timer(c, hx, yp, d2, p["mins"], name="Timer", unit_pt=10.5, glow=False, t=0.085)
    lit = _lit(c)
    xs = [p["x0"] + p["seg"] * (i + 0.5) for i in range(n)]
    card_x = R - ow
    # the path, one lit link between each pair of neighbours, so no line runs behind a station
    ends = [hx + d2 / 2 + 0.06] + [x + sd / 2 + 0.06 for x in xs]
    starts = [x - sd / 2 - 0.06 for x in xs] + [card_x - 0.06]
    links = [living.link(c, living.Path.line((a, yp), (b, yp)), name=f"Path {k + 1}", width=1.6,
                         tail="triangle" if k == n else None) for k, (a, b) in enumerate(zip(ends, starts))]
    stations = []
    for i, (x, s) in enumerate(zip(xs, p["steps"])):
        disc = c.panel(x - sd / 2, yp - sd / 2, sd, sd, name=f"Station {i + 1}", prst="ellipse")
        ring = c.ring(x, yp, sd, name=f"Station {i + 1} Ring", color=lit, thickness=0.075, role="diagram")[0]
        num = c.text(x - sd / 2, yp - sd / 2, sd, sd, str(i + 1), name=f"Station {i + 1} Number", size=16, min_size=16,
                     font_role="body_semibold", color=c.s["text"], align="ctr", anchor="ctr", fit=False, autofit=False,
                     balance=False, container=disc.id)
        txt = c.text(x - p["sw"] / 2, yp + sd / 2 + 0.22, p["sw"], p["shs"][i] + 0.06, s, name=f"Station {i + 1} Text",
                     size=p["spt"], min_size=p["spt"], color=c.s["text"], align="ctr", max_lines=p["lines"], balance=False)
        stations.append((disc, ring, num, txt))
    oh = p["oh_card"]
    card = feature_panel(c, card_x, yp - oh / 2, ow, oh, name="Output Card")
    clab = c.text(card_x + 0.28, yp - oh / 2 + 0.3, ow - 0.56, 0.26, p["lab"], name="Output Label", size=11, min_size=11,
                  font_role="body_semibold", color=WHITE, spacing=1.4, fit=False, autofit=False, balance=False,
                  container=card.id)
    ctext = c.text(card_x + 0.28, yp - oh / 2 + 0.3 + 0.38, ow - 0.56, p["oh"] + 0.06, p["out"], name="Output Text",
                   size=p["opt"], min_size=p["opt"], color=WHITE, max_lines=5, balance=False, container=card.id)

    # ---- motion: the task and the clock, then the path runs station by station into the output
    m.add(task, "fade", "after", dur=500)
    if pill:
        m.add(pill[0], "fade", "with", delay=200, dur=400)
        m.add(pill[1], "fade", "with", delay=260, dur=400)
    m.add(tm["track"], "fade", "with", delay=300, dur=400)
    m.add(tm["num"], "zoom_fade", "with", delay=400, dur=450, scale_from=0.8)
    m.add(tm["unit"], "fade", "with", delay=500, dur=350)
    m.add(tm["arc"], "wheel", "with", delay=550, dur=1000, level="subtle")
    t = 0
    for k, ln in enumerate(links):
        m.add(ln, "wipe", "after" if k == 0 else "with", direction="left", delay=t, dur=380, level="subtle")
        t += 380
        if k < n:
            disc, ring, num, txt = stations[k]
            m.add(disc, "zoom_fade", "with", delay=t - 60, dur=380, scale_from=0.5, level="subtle")
            m.add(ring, "zoom_fade", "with", delay=t - 60, dur=380, scale_from=0.5, level="subtle")
            m.add(num, "fade", "with", delay=t + 120, dur=300)
            m.add(txt, "fade", "with", delay=t + 100, dur=420, level="subtle")
            t += 220
    m.add(card, "zoom_fade", "with", delay=t, dur=600, scale_from=0.92, level="subtle")
    m.add(clab, "fade", "with", delay=t + 250, dur=350)
    m.add(ctext, "fade", "with", delay=t + 320, dur=420, level="subtle")
    # a comet runs the whole path, from the clock into the output; it rests in the last stretch, clear of the stations
    whole = living.Path.line((ends[0], yp), (starts[-1], yp))
    last_mid = ((ends[-1] + starts[-1]) / 2 - ends[0]) / max(0.1, starts[-1] - ends[0])
    boxes = [(x - sd / 2, yp - sd / 2, x + sd / 2, yp + sd / 2) for x in xs]
    living.packets(c, m, whole, name="Path Light", size=0.12, speed=1.6, tail=2, t0=last_mid, rest=900, delay=t + 600,
                   avoid=boxes)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== quiz: shared parts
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


def _reveal(c, m, box, text: str, i: int, *, pt: float, d: float, horizontal: bool, pad: float, tx: float, tw: float,
            ty: float, th: float, lab_room: float):
    """The answer, lit: a feature panel laid exactly over the answer's tile with its own words in white and a filled
    Ring in place of the open one, and the word Answer. In a still picture it is simply the answer, lit."""
    from .signature import feature_panel
    x, y, w, h = box
    lit = feature_panel(c, x, y, w, h, name="Answer", overlap_ok=True)
    cx, cy = x + pad + d / 2, (y + h / 2) if horizontal else (y + pad + d / 2)
    disc = _yes(c, cx, cy, d + 0.04, name="Answer Mark", color=WHITE, container=lit.id)
    let = c.text(cx - d / 2, cy - d / 2, d, d, _letter(i), name="Answer Letter", size=round(d * 34), min_size=round(d * 34),
                 font_role="headline", color="006F53", align="ctr", anchor="ctr", fit=False, autofit=False, balance=False,
                 container=disc.id)
    word = _say("answer").upper()
    ww = _one_line(word, "body_semibold", 11, 1.4) + 0.06
    tag = c.text(x + w - pad - ww, (cy - 0.13), ww, 0.26, word, name="Answer Tag", size=11, min_size=11,
                 font_role="body_semibold", color=WHITE, spacing=1.4, fit=False, autofit=False, balance=False,
                 container=lit.id)
    words = c.text(tx, ty, tw, th, text, name="Answer Text", size=pt, min_size=pt, font_role="body_semibold", color=WHITE,
                   anchor="ctr" if horizontal else "t", max_lines=4, balance=False, container=lit.id)
    for e in (let, tag, words):
        e.overlap_ok = True                            # laid over the tile's own words on purpose: the lit copy
    return [lit, disc, let, tag, words]


# ================================================================== quiz: tiles (the kind's own layout)
_TILE_TIERS = {2: ((40, 26, 0.74), (36, 24, 0.7), (34, 22, 0.66), (32, 21, 0.64), (30, 20, 0.62), (28, 18, 0.6)),
               3: ((36, 22, 0.66), (34, 21, 0.64), (32, 20, 0.62), (30, 19, 0.6), (28, 18, 0.58), (26, 17, 0.56)),
               4: ((34, 20, 0.6), (32, 19, 0.58), (30, 18, 0.56), (28, 17, 0.54), (26, 16, 0.52), (24, 15, 0.5)),
               5: ((32, 19, 0.58), (30, 18, 0.56), (28, 17, 0.54), (26, 16, 0.52), (24, 15, 0.5), (22, 14, 0.48))}
_TILE_GAP, _TILE_PAD = 0.26, 0.3


def _tiles_plan(spec: dict, force: bool = False):
    q, ch, ans, expl = _quiz(spec)
    n = len(ch)
    if not q or not 2 <= n <= 5:
        if not force:
            return None
        n = min(5, max(2, n))
        ch = (ch + ["", ""])[:n]
    tw = (CW - _TILE_GAP * (n - 1)) / n
    horizontal = n <= 2
    tag_w = (_one_line(_say("answer").upper(), "body_semibold", 11, 1.4) + 0.3) if ans else 0.0
    why = _why(ans)
    why_w = _one_line(why, "body_semibold", 12, 1.4) + 0.36
    tiers = _TILE_TIERS[n]

    def attempt(qpt, cpt, d, loose):
        if horizontal:
            cw_ = tw - 2 * _TILE_PAD - d - 0.28 - tag_w
        else:
            cw_ = tw - 2 * _TILE_PAD
        if loose:
            qh = _h(q, "headline", qpt, CW, 1.0)
            chs = [_h(x, "body_semibold", cpt, cw_, 1.15) for x in ch]
            eh = _h(expl, "body", 15, CW - why_w) if expl else 0.0
        else:
            qh = _fit(q, "headline", qpt, CW, 3, 1.0)
            chs = [_fit(x, "body_semibold", cpt, cw_, 3 if horizontal else 4, 1.15) for x in ch]
            eh = (_fit(expl, "body", 16, CW - why_w, 2) or _fit(expl, "body", 15, CW - why_w, 3)) if expl else 0.0
            if qh is None or None in chs or eh is None:
                return None
        top_row = d + (0 if horizontal else 0.0)
        tile_h = (max(d, max(chs)) + 2 * _TILE_PAD) if horizontal else (_TILE_PAD + top_row + 0.22 + max(chs) + _TILE_PAD)
        H = qh + 0.45 + tile_h + (0.4 + eh if expl else 0.0)
        if H > ROOM and not loose:
            return None
        return {"q": q, "ch": ch, "ans": ans, "expl": expl, "n": n, "tw": tw, "cw": cw_, "horizontal": horizontal,
                "qpt": qpt, "cpt": cpt, "d": d, "qh": qh, "chs": chs, "eh": eh, "tile_h": tile_h, "H": H, "why": why,
                "why_w": why_w, "tag_w": tag_w, "ept": 16 if expl and _fit(expl, "body", 16, CW - why_w, 2) else 15}

    for qpt, cpt, d in tiers:
        p = attempt(qpt, cpt, d, False)
        if p:
            return p
    return attempt(*tiers[-1], True) if force else None


def _explain(c, x: float, y: float, w: float, p: dict, *, name: str = "Explain"):
    lab = c.text(x, y + _fl(p["ept"]) / 2 - 0.13, p["why_w"] - 0.2, 0.26, p["why"], name=f"{name} Label", size=12,
                 min_size=12, font_role="body_semibold", color=c.accent_text, spacing=1.4, fit=False, autofit=False,
                 balance=False)
    txt = c.text(x + p["why_w"], y, w - p["why_w"], p["eh"] + 0.06, p["expl"], name=f"{name} Text", size=p["ept"],
                 min_size=min(p["ept"], 12), color=c.s["text_secondary"], max_lines=4, balance=False)
    return lab, txt


@kind("quiz", group="narrative",
      purpose="Ask the room a question with lettered answers, and show which one is right when you are ready.",
      use_when="A training, enablement or workshop deck checking what the room took in. One question, 2-5 choices; "
               "name the `answer` to light it on its own click.",
      required=["headline", "question", "choices"], optional=["answer", "explain", "kicker", "source"],
      limits={"choices": [2, 5], "question_words": 30, "choice_words": 12, "explain_words": 30},
      motion="The question first, then the answer tiles one after another. The right answer lights on its own click, "
             "with the reason beneath it.",
      original="tiles", signature={"question", "choices"}, aliases=("knowledge_check", "check_question"))
def quiz(spec: dict, ctx: Ctx):
    """A question in large type with its choices as lettered tiles beneath it, A to E. When the spec names the answer,
    that tile lights on its own click after the others arrive, so the room can answer first; printed, it shows lit."""
    rec = ctx.deck.add("quiz", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    ch = clamp_items(_strs(spec.get("choices")), 2, 5, ctx, "quiz.choices")
    p = _tiles_plan({**spec, "choices": ch}, force=True)
    n, tw, d, pad = p["n"], p["tw"], p["d"], _TILE_PAD
    y = TOP + max(0.0, (ROOM - p["H"]) / 2) - 0.05
    qel = c.text(L, y, CW, p["qh"] + 0.06, p["q"], name="Question", size=p["qpt"], min_size=min(p["qpt"], 22),
                 font_role="headline", line_spacing=1.0, max_lines=3)
    ty = y + p["qh"] + 0.45
    th = p["tile_h"]
    lit = _lit(c)
    tiles, reveal = [], []
    for i, txt in enumerate(p["ch"]):
        x = L + i * (tw + _TILE_GAP)
        tile = c.panel(x, ty, tw, th, name=f"Choice {_letter(i)}")
        cx, cy = x + pad + d / 2, (ty + th / 2) if p["horizontal"] else (ty + pad + d / 2)
        ring = c.ring(cx, cy, d, name=f"Choice {_letter(i)} Ring", color=lit, thickness=0.08, role="diagram")[0]
        let = c.text(cx - d / 2, cy - d / 2, d, d, _letter(i), name=f"Choice {_letter(i)} Letter", size=round(d * 34),
                     min_size=round(d * 34), font_role="headline", color=c.s["text"], align="ctr", anchor="ctr", fit=False,
                     autofit=False, balance=False, container=tile.id)
        if p["horizontal"]:
            bx, by, bw, bh = x + pad + d + 0.28, ty + pad, p["cw"], th - 2 * pad
        else:
            bx, by, bw, bh = x + pad, ty + pad + d + 0.22, p["cw"], p["chs"][i] + 0.06
        words = c.text(bx, by, bw, bh, txt, name=f"Choice {_letter(i)} Text", size=p["cpt"], min_size=min(p["cpt"], 12),
                       font_role="body_semibold", color=c.s["text"], anchor="ctr" if p["horizontal"] else "t",
                       max_lines=4, balance=False, container=tile.id)
        tiles.append((tile, ring, let, words))
        if p["ans"] == i + 1:
            for e in (let, words):
                e.meta["under_glass"] = True           # the lit copy lies over these words on purpose, not a stray line
            reveal = _reveal(c, m, (x, ty, tw, th), txt, i, pt=p["cpt"], d=d, horizontal=p["horizontal"], pad=pad, tx=bx,
                             ty=by, tw=bw, th=bh, lab_room=p["tag_w"])
    ex = _explain(c, L, ty + th + 0.4, CW, p) if p["expl"] else ()

    # ---- motion: the question, the choices in order; the answer on its own click, with the reason
    m.add(qel, "fade", "after", dur=500)
    for i, (tile, ring, let, words) in enumerate(tiles):
        dl = i * 130
        m.add(tile, "float_up", "after" if i == 0 else "with", delay=dl, dur=500, offset=0.02, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl + 160, dur=380, scale_from=0.5)
        m.add(let, "fade", "with", delay=dl + 200, dur=300)
        m.add(words, "fade", "with", delay=dl + 180, dur=400, level="subtle")
    _animate_reveal(m, reveal, ex)
    source_line(rec, spec.get("source"))
    return rec


def _animate_reveal(m, reveal: list, ex) -> None:
    if reveal:
        lit, disc, let, tag, words = reveal
        m.add(lit, "zoom_fade", "click", dur=550, scale_from=0.94, level="subtle")
        m.add(disc, "zoom_fade", "with", delay=200, dur=380, scale_from=0.4, level="subtle")
        m.add(let, "fade", "with", delay=260, dur=300, level="subtle")
        m.add(words, "fade", "with", delay=180, dur=380, level="subtle")
        m.add(tag, "fade", "with", delay=320, dur=320, level="subtle")
        for j, e in enumerate(ex):
            m.add(e, "fade", "with", delay=420 + j * 80, dur=420, level="subtle")
    else:
        for j, e in enumerate(ex):
            m.add(e, "fade", "after" if j == 0 else "with", delay=j * 80, dur=420)


# ================================================================== quiz: list
_LIST_QW, _LIST_GAP = 5.2, 0.55
_LIST_TIERS = ((44, 22, 0.56), (40, 21, 0.56), (38, 20, 0.54), (36, 19, 0.52), (34, 18, 0.52), (32, 17, 0.5),
               (30, 16, 0.5), (30, 15, 0.48))


def _list_plan(spec: dict):
    q, ch, ans, expl = _quiz(spec)
    n = len(ch)
    if not q or not 2 <= n <= 5 or n != len(spec.get("choices") or []):
        return None
    qw = _LIST_QW
    rx = L + qw + _LIST_GAP
    rw = R - rx
    pad = {2: 0.3, 3: 0.26, 4: 0.18, 5: 0.12}[n]
    tag_w = (_one_line(_say("answer").upper(), "body_semibold", 11, 1.4) + 0.3) if ans else 0.0
    why = _why(ans)
    for qpt, cpt, d in _LIST_TIERS:
        d = min(d, 0.5 if n == 4 else 0.44 if n == 5 else d)
        cw_ = rw - 0.28 - d - 0.26 - 0.26 - tag_w
        qh = _fit(q, "headline", qpt, qw, 6, 1.0)
        chs = [_fit(x, "body_semibold", cpt, cw_, 2, 1.15) for x in ch]
        eh = _fit(expl, "body", 15, qw, 5) if expl else 0.0
        if qh is None or None in chs or eh is None:
            continue
        rh = max(d, max(chs)) + 2 * pad
        gap = 0.2 if n <= 3 else 0.16 if n == 4 else 0.13
        rb = n * rh + (n - 1) * gap
        left = qh + (0.45 + 0.36 + eh if expl else 0.0)
        H = max(rb, left)
        if H <= ROOM:
            return {"q": q, "ch": ch, "ans": ans, "expl": expl, "n": n, "qw": qw, "rx": rx, "rw": rw, "pad": pad, "qpt": qpt,
                    "cpt": cpt, "d": d, "cw": cw_, "qh": qh, "chs": chs, "eh": eh, "rh": rh, "gap": gap, "rb": rb,
                    "left": left, "H": H, "why": why, "tag_w": tag_w}
    return None


@form("quiz", "list", original="tiles", fits=lambda s: _list_plan(s) is not None)
def quiz_list(spec: dict, ctx: Ctx):
    """The question set very large down the left, the choices as lettered rows stacked at the right. For a question
    that is a sentence or two; the named answer lights on its own click and its reason appears under the question."""
    p = _list_plan(spec)
    if p is None:
        return hand_back("quiz", spec, ctx, "quiz 'list' holds a question of up to six lines and 2-5 choices of two "
                         "lines; drawn as tiles")
    rec = ctx.deck.add("quiz", "Title Only")
    rec.meta["variant"] = "list"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    n, rx, rw, pad, d, rh, gap = p["n"], p["rx"], p["rw"], p["pad"], p["d"], p["rh"], p["gap"]
    y0 = TOP + max(0.0, (ROOM - p["H"]) / 2) - 0.05
    ry = y0 + max(0.0, (p["H"] - p["rb"]) / 2)
    qel = c.text(L, y0, p["qw"], p["qh"] + 0.06, p["q"], name="Question", size=p["qpt"], min_size=p["qpt"],
                 font_role="headline", line_spacing=1.0, max_lines=6)
    lit = _lit(c)
    rows, reveal = [], []
    for i, txt in enumerate(p["ch"]):
        y = ry + i * (rh + gap)
        row = c.panel(rx, y, rw, rh, name=f"Choice {_letter(i)}")
        cx, cy = rx + 0.28 + d / 2, y + rh / 2
        ring = c.ring(cx, cy, d, name=f"Choice {_letter(i)} Ring", color=lit, thickness=0.08, role="diagram")[0]
        let = c.text(cx - d / 2, cy - d / 2, d, d, _letter(i), name=f"Choice {_letter(i)} Letter", size=round(d * 34),
                     min_size=round(d * 34), font_role="headline", color=c.s["text"], align="ctr", anchor="ctr", fit=False,
                     autofit=False, balance=False, container=row.id)
        bx = rx + 0.28 + d + 0.26
        words = c.text(bx, y + pad, p["cw"], rh - 2 * pad, txt, name=f"Choice {_letter(i)} Text", size=p["cpt"],
                       min_size=p["cpt"], font_role="body_semibold", color=c.s["text"], anchor="ctr", max_lines=2,
                       balance=False, container=row.id)
        rows.append((row, ring, let, words))
        if p["ans"] == i + 1:
            for e in (let, words):
                e.meta["under_glass"] = True           # the lit copy lies over these words on purpose, not a stray line
            reveal = _reveal(c, m, (rx, y, rw, rh), txt, i, pt=p["cpt"], d=d, horizontal=True, pad=0.28, tx=bx,
                             ty=y + pad, tw=p["cw"], th=rh - 2 * pad, lab_room=p["tag_w"])
    ex = ()
    if p["expl"]:
        ey = ry + p["rb"] - p["eh"] - 0.36                    # the reason closes the left column, level with the last row
        ey = max(ey, y0 + p["qh"] + 0.45)
        lab = c.text(L, ey, p["qw"], 0.26, p["why"], name="Explain Label", size=12, min_size=12, font_role="body_semibold",
                     color=c.accent_text, spacing=1.4, fit=False, autofit=False, balance=False)
        txt = c.text(L, ey + 0.36, p["qw"], p["eh"] + 0.06, p["expl"], name="Explain Text", size=15, min_size=15,
                     color=c.s["text_secondary"], max_lines=5, balance=False)
        ex = (lab, txt)

    m.add(qel, "fade", "after", dur=500)
    for i, (row, ring, let, words) in enumerate(rows):
        dl = i * 120
        m.add(row, "float_up", "after" if i == 0 else "with", delay=dl, dur=480, offset=0.02, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl + 150, dur=360, scale_from=0.5)
        m.add(let, "fade", "with", delay=dl + 190, dur=300)
        m.add(words, "fade", "with", delay=dl + 170, dur=380, level="subtle")
    _animate_reveal(m, reveal, ex)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== persona: shared parts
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


# ================================================================== persona: profile (the kind's own layout)
_PRO_TIERS = ((18, 22), (17, 21), (16, 20), (15, 19), (14, 18), (13, 17), (12, 16))
_PRO_GAP, _PRO_PAD = 0.26, 0.22
_PRO_BGAP, _PRO_HGAP, _PRO_SGAP = 0.3, 0.16, 0.2     # band to columns, heading to items, columns to the strip


def _profile_plan(pp: dict, force: bool = False):
    cw = (CW - 2 * _PRO_GAP) / 3
    iw = cw - 2 * _PRO_PAD
    about_x = L + 6.75
    aw = R - about_x
    av_lab = _say("avoid")
    cols = [("cares", pp["cares"]), ("pains", pp["pains"]), ("say", [_quoted(s) for s in pp["say"]])]
    heads = [_say(k) for k, _ in cols]
    igap = 0.2 if max(len(x) for _, x in cols) <= 3 else 0.13
    for ipt, hpt in _PRO_TIERS:
        loose = force and (ipt, hpt) == _PRO_TIERS[-1]
        npt = 30 if ipt >= 16 else 26
        d = 0.94 if ipt >= 15 else 0.8
        nx = L + d + 0.34
        nw = (about_x - 0.5 - nx) if pp["about"] else (R - nx)
        nh = _fit(pp["name"], "headline", npt, nw, 1, 1.0) or (_fit(pp["name"], "headline", 24, nw, 2, 1.0) if loose or ipt < 16 else None)
        rpt, apt = (17, 16) if ipt >= 15 else (15, 14)
        rh = _fit(pp["role"], "body", rpt, nw, 2) if pp["role"] else 0.0
        ah = _fit(pp["about"], "body", apt, aw, 3) if pp["about"] else 0.0
        hh = max(_fit(h, "headline", hpt, iw, 1, 1.0) or 99 for h in heads)
        ihs = [[_fit(t, "body_semibold" if k == "say" else "body", ipt, iw, 3) for t in items] for k, items in cols]
        av_w = _one_line(av_lab, "body_semibold", ipt + 1) + 0.62
        av_tw = R - 0.3 - (L + 0.3 + av_w)
        av_h = _fit("   ·   ".join(pp["avoid"]), "body", ipt, av_tw, 2) if pp["avoid"] else 0.0
        if loose:
            nh = nh or _h(pp["name"], "headline", 22, nw, 1.0)
            rh = rh if rh is not None else _h(pp["role"], "body", rpt, nw)
            ah = ah if ah is not None else _h(pp["about"], "body", apt, aw)
            ihs = [[h if h is not None else _h(t, "body", ipt, iw) for h, t in zip(row, items)]
                   for row, (k, items) in zip(ihs, cols)]
            av_h = av_h if av_h is not None else _h("   ·   ".join(pp["avoid"]), "body", ipt, av_tw)
            hh = min(hh, 0.4)
        if nh is None or rh is None or ah is None or hh > 1 or any(None in r for r in ihs) or av_h is None:
            continue
        band = max(d, nh + (0.08 + rh if pp["role"] else 0.0), ah)
        col_need = [_PRO_PAD + hh + _PRO_HGAP + sum(r) + igap * max(0, len(r) - 1) + _PRO_PAD for r in ihs]
        col_h = max(col_need)
        strip = max(0.5, av_h + 0.24) if pp["avoid"] else 0.0
        H = band + _PRO_BGAP + col_h + (_PRO_SGAP + strip if pp["avoid"] else 0.0)
        if H <= ROOM or loose:
            return {"d": d, "nx": nx, "nw": nw, "about_x": about_x, "aw": aw, "npt": npt, "nh": nh, "rh": rh, "ah": ah,
                    "rpt": rpt, "apt": apt, "hpt": hpt, "ipt": ipt, "hh": hh, "igap": igap,
                    "ihs": ihs, "cols": cols, "heads": heads, "cw": cw, "iw": iw, "band": band, "col_h": col_h,
                    "strip": strip, "av_w": av_w, "av_tw": av_tw, "av_h": av_h, "av_lab": av_lab, "H": H,
                    "over": H > ROOM}
    return None


@kind("persona", group="narrative",
      purpose="Put one person in front of the room: who they are, what they care about, what gets in their way and "
              "what to say to them.",
      use_when="Enablement, training or a deal workshop where the team is about to meet a buyer or a role. One persona; "
               "2-4 cares and struggles, 1-4 lines to say, up to 3 things to avoid.",
      required=["headline", "persona", "cares", "pains", "say"], optional=["avoid", "kicker", "source"],
      limits={"cares": [2, 4], "pains": [2, 4], "say": [1, 4], "avoid": [0, 3], "item_words": 8, "about_words": 20},
      motion="The person arrives first, then the three columns left to right, the lit Say this column last; the "
             "things to avoid come in quietly at the foot.",
      original="profile", signature={"persona"}, aliases=("buyer", "audience_profile"))
def persona(spec: dict, ctx: Ctx):
    """A persona in two tiers: the person's initial in a Ring with their name, role and a line about them across the
    top, then three columns (what they care about, what they struggle with, what to say to them, the last one lit)
    and what to avoid as a quiet strip at the foot."""
    rec = ctx.deck.add("persona", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    pp = _persona(spec)
    pp["cares"] = clamp_items(pp["cares"], 2, 4, ctx, "persona.cares")
    pp["pains"] = clamp_items(pp["pains"], 2, 4, ctx, "persona.pains")
    pp["say"] = clamp_items(pp["say"], 1, 4, ctx, "persona.say")
    pp["avoid"] = clamp_items(pp["avoid"], 0, 3, ctx, "persona.avoid")
    p = _profile_plan(pp, force=True)
    if p["over"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: persona lists run long for one slide; keep each line to about "
                            "eight words")
    from .signature import feature_panel
    y0 = TOP + max(0.0, (ROOM - p["H"]) / 2) - 0.05
    d, band = p["d"], p["band"]
    lit = _lit(c)
    # ---- who
    cy = y0 + band / 2
    ring = c.ring(L + d / 2, cy, d, name="Persona Ring", color=lit, thickness=0.085, role="diagram")[0]
    ini = c.text(L, cy - d / 2, d, d, pp["initial"], name="Persona Initial", size=round(d * 36), min_size=round(d * 36),
                 font_role="headline", color=c.s["text"], align="ctr", anchor="ctr", fit=False, autofit=False, balance=False)
    who_h = p["nh"] + (0.08 + p["rh"] if pp["role"] else 0.0)
    wy = cy - who_h / 2
    name = c.text(p["nx"], wy, p["nw"], p["nh"] + 0.04, pp["name"], name="Persona Name", size=p["npt"], min_size=22,
                  font_role="headline", line_spacing=1.0, max_lines=2)
    role = c.text(p["nx"], wy + p["nh"] + 0.08, p["nw"], p["rh"] + 0.06, pp["role"], name="Persona Role", size=p["rpt"],
                  min_size=13, color=c.s["text_secondary"], max_lines=2) if pp["role"] else None
    about = div = None
    if pp["about"]:
        div = _rule(c, p["about_x"] - 0.3, y0 + 0.04, band - 0.08, name="Persona Divider", vertical=True)
        about = c.text(p["about_x"], cy - p["ah"] / 2, p["aw"], p["ah"] + 0.06, pp["about"], name="Persona About",
                       size=p["apt"], min_size=12, color=c.s["text_secondary"], max_lines=3)
    # ---- three columns
    ty = y0 + band + _PRO_BGAP
    cols = []
    for k, ((key, items), heading) in enumerate(zip(p["cols"], p["heads"])):
        x = L + k * (p["cw"] + _PRO_GAP)
        on = key == "say"
        card = feature_panel(c, x, ty, p["cw"], p["col_h"], name=f"{heading} Column") if on else \
            c.panel(x, ty, p["cw"], p["col_h"], name=f"{heading} Column")
        ink = WHITE if on else c.s["text"]
        hd = c.text(x + _PRO_PAD, ty + _PRO_PAD, p["iw"], p["hh"] + 0.04, heading, name=f"{heading} Heading",
                    size=p["hpt"], min_size=p["hpt"], font_role="headline", color=ink, line_spacing=1.0, max_lines=1,
                    balance=False, container=card.id)
        hs = p["ihs"][k]
        free = p["col_h"] - (2 * _PRO_PAD + p["hh"] + _PRO_HGAP + sum(hs))
        gap = min(0.5, free / max(1, len(hs) - 1)) if len(hs) > 1 else 0.0
        y = ty + _PRO_PAD + p["hh"] + _PRO_HGAP
        els = []
        for j, (t, h) in enumerate(zip(items, hs)):
            if j:
                els.append(_rule(c, x + _PRO_PAD, y - gap / 2, p["iw"], name=f"{heading} Rule {j}",
                                 color=WHITE if on else None, alpha=45 if on else 60, container=card.id))
            els.append(c.text(x + _PRO_PAD, y, p["iw"], h + 0.05, t, name=f"{heading} Item {j + 1}", size=p["ipt"],
                              min_size=min(p["ipt"], 11), font_role="body_semibold" if on else "body",
                              color=WHITE if on else c.s["text_secondary"], max_lines=3, balance=False,
                              container=card.id))
            y += h + gap
        cols.append((card, hd, els, on))
    strip_els = []
    if pp["avoid"]:
        sy = ty + p["col_h"] + _PRO_SGAP
        sh = p["strip"]
        panel = c.panel(L, sy, CW, sh, name="Avoid Strip")
        ring_, bar = _no(c, L + 0.3 + 0.15, sy + sh / 2, 0.3, name="Avoid Mark", color=c.s["text_muted"], container=panel.id)
        lab = c.text(L + 0.3 + 0.46, sy, p["av_w"] - 0.46, sh, p["av_lab"], name="Avoid Label", size=p["ipt"] + 1,
                     min_size=p["ipt"] + 1, font_role="body_semibold", color=c.s["text"], anchor="ctr", fit=False,
                     autofit=False, balance=False, container=panel.id)
        txt = c.text(L + 0.3 + p["av_w"], sy, p["av_tw"], sh, "   ·   ".join(pp["avoid"]),
                     name="Avoid Items", size=p["ipt"], min_size=min(p["ipt"], 11), color=c.s["text_secondary"],
                     anchor="ctr", max_lines=2, balance=False, container=panel.id)
        strip_els = [panel, ring_, bar, lab, txt]

    # ---- motion: the person, then the three columns left to right, the lit one last; the strip at the foot
    m.add(ring, "wheel", "after", dur=700)
    m.add(ini, "fade", "with", delay=200, dur=400)
    m.add(name, "fade", "with", delay=150, dur=450)
    m.add(role, "fade", "with", delay=250, dur=450)
    m.add(div, "wipe", "with", direction="top", delay=300, dur=450)
    m.add(about, "fade", "with", delay=380, dur=450)
    for k, (card, hd, els, on) in enumerate(cols):
        dl = k * 220
        m.add(card, "zoom_fade" if on else "float_up", "after" if k == 0 else "with", delay=dl, dur=560,
              scale_from=0.95, offset=0.02, level="subtle")
        m.add(hd, "fade", "with", delay=dl + 150, dur=380)
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 220 + j * 60, dur=360, level="subtle")
    if strip_els:
        m.add(strip_els[0], "fade", "after", dur=450)
        for j, e in enumerate(strip_els[1:]):
            m.add(e, "wipe" if e.name == "Avoid Mark Bar" else "fade", "with", delay=120 + j * 60, dur=380,
                  **({"direction": "left"} if e.name == "Avoid Mark Bar" else {}))
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== persona: card
_CARD_PW = 3.3                        # the identity card; the rest goes to the lists, two items to a line
_PC_LGAP, _PC_RPAD = 0.12, 0.32       # between lines of items, above and below a row's words
_PC_TIERS = ((17, 19), (16, 18), (15, 18), (15, 17), (14, 17), (14, 16), (13, 16))


def _pcard_plan(spec: dict):
    pp = _persona(spec)
    if not pp["name"] or not (2 <= len(pp["cares"]) <= 4 and 2 <= len(pp["pains"]) <= 4 and 1 <= len(pp["say"]) <= 4
                              and len(pp["avoid"]) <= 3):
        return None
    pw, pad = _CARD_PW, 0.38
    piw = pw - 2 * pad
    rx = L + pw + 0.42
    rw = R - rx
    rows = [("cares", pp["cares"]), ("pains", pp["pains"]), ("say", [_quoted(s) for s in pp["say"]])] + \
        ([("avoid", pp["avoid"])] if pp["avoid"] else [])
    labels = [_say(k) for k, _ in rows]
    lw = min(2.4, max(1.8, max(_one_line(t, "headline", _PC_TIERS[0][1]) for t in labels) + 0.28))
    gx = rx + lw
    gw = R - gx
    cell = (gw - 0.3) / 2
    for ipt, lpt in _PC_TIERS:
        nh = _fit(pp["name"], "headline", 28, piw, 2, 1.0) or _fit(pp["name"], "headline", 24, piw, 2, 1.0)
        rh = _fit(pp["role"], "body", 16, piw, 2) if pp["role"] else 0.0
        ah = _fit(pp["about"], "body", 14, piw, 5) if pp["about"] else 0.0
        lhs = [_fit(t, "headline", lpt, lw - 0.25, 2, 1.0) for t in labels]
        if nh is None or rh is None or ah is None or None in lhs:
            continue
        grid = []
        for key, items in rows:
            hs = [_fit(t, "body_semibold" if key == "say" else "body", ipt, cell - 0.3, 3) for t in items]
            if None in hs:
                grid = None
                break
            lines = [max(hs[i:i + 2]) for i in range(0, len(hs), 2)]
            grid.append((hs, lines))
        if grid is None:
            continue
        row_hs = [max(lh, sum(ln) + _PC_LGAP * (len(ln) - 1)) + _PC_RPAD for lh, (_, ln) in zip(lhs, grid)]
        rows_h = sum(row_hs)
        ring_d = 1.1
        id_need = pad + ring_d + 0.35 + nh + (0.08 + rh if pp["role"] else 0) + (0.2 + ah if pp["about"] else 0) + pad
        H = max(rows_h, id_need, 3.3)
        if H <= ROOM:
            return {"pp": pp, "pw": pw, "pad": pad, "piw": piw, "rx": rx, "rw": rw, "lw": lw, "gx": gx, "cell": cell,
                    "rows": rows, "labels": labels, "ipt": ipt, "lpt": lpt, "nh": nh, "rh": rh, "ah": ah, "lhs": lhs,
                    "grid": grid, "row_hs": row_hs, "rows_h": rows_h, "ring_d": ring_d, "H": H}
    return None


@form("persona", "card", original="profile", fits=lambda s: _pcard_plan(s) is not None)
def persona_card(spec: dict, ctx: Ctx):
    """An identity card: a lit panel at the left holds the person (the initial in a Ring at the top, the name, role
    and a line about them at the foot), and labelled rows at the right say what they care about, what they struggle
    with, what to say and what to avoid. For a persona whose lists are short."""
    from .signature import feature_panel
    p = _pcard_plan(spec)
    if p is None:
        return hand_back("persona", spec, ctx, "persona 'card' holds short lists (2-4 cares and struggles, 1-4 lines "
                         "to say, up to 3 to avoid); drawn as the profile")
    rec = ctx.deck.add("persona", "Title Only")
    rec.meta["variant"] = "card"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    pp, pw, pad, piw, H = p["pp"], p["pw"], p["pad"], p["piw"], p["H"]
    y0 = TOP + max(0.0, (ROOM - H) / 2) - 0.05
    panel = feature_panel(c, L, y0, pw, H, name="Identity Card")
    rd = p["ring_d"]
    ring = c.ring(L + pad + rd / 2, y0 + pad + rd / 2, rd, name="Persona Ring", color=WHITE, thickness=0.08,
                  role="diagram")[0]
    ring.container = panel.id
    ini = c.text(L + pad, y0 + pad, rd, rd, pp["initial"], name="Persona Initial", size=round(rd * 34),
                 min_size=round(rd * 34), font_role="headline", color=WHITE, align="ctr", anchor="ctr", fit=False,
                 autofit=False, balance=False, container=panel.id)
    foot = p["nh"] + (0.08 + p["rh"] if pp["role"] else 0) + (0.2 + p["ah"] if pp["about"] else 0)
    fy = y0 + H - pad - foot
    name = c.text(L + pad, fy, piw, p["nh"] + 0.04, pp["name"], name="Persona Name", size=28, min_size=24,
                  font_role="headline", color=WHITE, line_spacing=1.0, max_lines=2, container=panel.id)
    fy += p["nh"] + 0.08
    role = about = None
    if pp["role"]:
        role = c.text(L + pad, fy, piw, p["rh"] + 0.05, pp["role"], name="Persona Role", size=16, min_size=16,
                      font_role="body_semibold", color=WHITE, max_lines=2, container=panel.id)
        fy += p["rh"] + 0.2
    if pp["about"]:
        about = c.text(L + pad, fy, piw, p["ah"] + 0.05, pp["about"], name="Persona About", size=14, min_size=14,
                       color=WHITE, max_lines=5, container=panel.id)
    # ---- the rows, spread to the card's height
    extra = (H - p["rows_h"]) / len(p["rows"])
    lit = _lit(c)
    y = y0
    made = []
    for k, ((key, items), label) in enumerate(zip(p["rows"], p["labels"])):
        h = p["row_hs"][k] + extra
        rule = _rule(c, p["rx"], y, p["rw"], name=f"{label} Rule") if k else None
        hs, lines = p["grid"][k]
        block = sum(lines) + _PC_LGAP * (len(lines) - 1)
        by = y + (h - max(block, p["lhs"][k])) / 2
        lab = c.text(p["rx"], by, p["lw"] - 0.25, p["lhs"][k] + 0.04, label, name=f"{label} Label", size=p["lpt"],
                     min_size=p["lpt"], font_role="headline", color=c.s["text"], line_spacing=1.0, max_lines=2,
                     balance=False)
        els = []
        iy = by
        for j, t in enumerate(items):
            col, line = j % 2, j // 2
            ix = p["gx"] + col * (p["cell"] + 0.3)
            if line and col == 0:
                iy += lines[line - 1] + _PC_LGAP
            mcy = iy + _fl(p["ipt"]) / 2
            if key == "avoid":
                mk = _no(c, ix + 0.09, mcy, 0.18, name=f"{label} Mark {j + 1}", color=c.s["text_muted"])
            else:
                mk = (_yes(c, ix + 0.09, mcy, 0.13, name=f"{label} Mark {j + 1}", color=lit),)
            tx = c.text(ix + 0.3, iy, p["cell"] - 0.3, hs[j] + 0.05, t, name=f"{label} Item {j + 1}", size=p["ipt"],
                        min_size=p["ipt"], font_role="body_semibold" if key == "say" else "body",
                        color=c.s["text"] if key == "say" else c.s["text_secondary"], max_lines=3)   # balanced: no widow
            els.append((mk, tx))
        made.append((rule, lab, els))
        y += h

    m.add(panel, "zoom_fade", "after", dur=600, scale_from=0.95, level="subtle")
    m.add(ring, "wheel", "with", delay=250, dur=800)
    m.add(ini, "fade", "with", delay=450, dur=400)
    m.add(name, "fade", "with", delay=300, dur=450, level="subtle")
    m.add(role, "fade", "with", delay=380, dur=450)
    m.add(about, "fade", "with", delay=450, dur=450)
    for k, (rule, lab, els) in enumerate(made):
        dl = k * 240
        m.add(rule, "wipe", "after" if k == 0 else "with", direction="left", delay=dl, dur=450)
        m.add(lab, "fade", "after" if (k == 0 and rule is None) else "with", delay=dl + 80, dur=400, level="subtle")
        for j, (mk, tx) in enumerate(els):
            for e in mk:
                m.add(e, "zoom_fade", "with", delay=dl + 160 + j * 70, dur=320, scale_from=0.4)
            m.add(tx, "fade", "with", delay=dl + 180 + j * 70, dur=380, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== do_dont: shared parts
def _dd(spec: dict):
    labels = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    return (_strs(spec.get("do")), _strs(spec.get("dont")), _str(labels.get("do")) or _say("do"),
            _str(labels.get("dont")) or _say("dont"))


def _do_ink(c) -> str:
    """The filled mark on the lit Do panel: Highlight Green on dark looks, white on light ones."""
    return c.s["accent"] if c.dark else WHITE


# ================================================================== do_dont: split (the kind's own layout)
_SPLIT_GAP, _SPLIT_PAD = 0.34, 0.36
_SPLIT_TIERS = ((24, 36), (22, 34), (21, 32), (20, 32), (19, 30), (18, 30), (17, 28), (16, 28), (15, 26), (14, 26))


def _split_plan(do: list, dont: list, l_do: str, l_dont: str, force: bool = False):
    sw = (CW - _SPLIT_GAP) / 2
    md = 0.3
    tw = sw - 2 * _SPLIT_PAD - md - 0.24
    hd = 0.56
    for ipt, hpt in _SPLIT_TIERS:
        if max(len(do), len(dont)) >= 4 and ipt > 20:
            continue
        loose = force and (ipt, hpt) == _SPLIT_TIERS[-1]
        hw = sw - 2 * _SPLIT_PAD - hd - 0.26
        hh = [_fit(t, "headline", hpt, hw, 1, 1.0) for t in (l_do, l_dont)]
        dh = [_fit(t, "body_semibold", ipt, tw, 3) for t in do]
        nh = [_fit(t, "body", ipt, tw, 3) for t in dont]
        if loose:
            hh = [h or _h(t, "headline", hpt, hw, 1.0) for h, t in zip(hh, (l_do, l_dont))]
            dh = [h if h is not None else _h(t, "body_semibold", ipt, tw) for h, t in zip(dh, do)]
            nh = [h if h is not None else _h(t, "body", ipt, tw) for h, t in zip(nh, dont)]
        if None in hh or None in dh or None in nh:
            continue
        most = max(len(do), len(dont))
        gap = (0.34 if ipt >= 18 else 0.28) if most <= 3 else 0.26 if most == 4 else 0.2
        need = [_SPLIT_PAD + hd + 0.34 + sum(hs) + gap * max(0, len(hs) - 1) + _SPLIT_PAD for hs in (dh, nh)]
        ph = max(need)
        if ph <= ROOM or loose:
            return {"sw": sw, "md": md, "tw": tw, "hd": hd, "ipt": ipt, "hpt": hpt, "hh": max(hh), "dh": dh, "nh": nh,
                    "gap": gap, "ph": ph}
    return None


@kind("do_dont", group="narrative",
      purpose="Set out what to do and what not to do, side by side, so the room leaves with the habit and its opposite.",
      use_when="Enablement, training or a working session on a practice: talking to a buyer, writing policy, running a "
               "cutover. 2-5 dos and 2-5 don'ts; `labels` renames the two sides.",
      required=["headline", "do", "dont"], optional=["labels", "kicker", "source"],
      limits={"do": [2, 5], "dont": [2, 5], "item_words": 14},
      motion="The Do side lands lit, its marks filling one after another; the Don't side follows quietly and each of "
             "its marks is struck through as it arrives.",
      original="split", signature={"do", "dont"}, aliases=("dos_and_donts", "do_not"))
def do_dont(spec: dict, ctx: Ctx):
    """Two sides: Do on a lit panel, each line marked by a filled Ring, and Don't on a quiet one, each line marked by
    an open Ring struck through. For habits, practices and rules of thumb the room should take away."""
    from .signature import feature_panel
    rec = ctx.deck.add("do_dont", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    do, dont, l_do, l_dont = _dd(spec)
    do = clamp_items(do, 2, 5, ctx, "do_dont.do")
    dont = clamp_items(dont, 2, 5, ctx, "do_dont.dont")
    p = _split_plan(do, dont, l_do, l_dont, force=True)
    sw, md, hd, ph = p["sw"], p["md"], p["hd"], p["ph"]
    y0 = TOP + max(0.0, (ROOM - ph) / 2) - 0.05
    sides = []
    for k, (items, label, hs) in enumerate(((do, l_do, p["dh"]), (dont, l_dont, p["nh"]))):
        on = k == 0
        x = L + k * (sw + _SPLIT_GAP)
        panel = feature_panel(c, x, y0, sw, ph, name=f"{label} Side") if on else c.panel(x, y0, sw, ph, name=f"{label} Side")
        hcx, hcy = x + _SPLIT_PAD + hd / 2, y0 + _SPLIT_PAD + hd / 2
        mark = (_yes(c, hcx, hcy, hd, name=f"{label} Mark", color=_do_ink(c), container=panel.id),) if on else \
            _no(c, hcx, hcy, hd, name=f"{label} Mark", color=c.s["text_muted"], container=panel.id)
        lab = c.text(x + _SPLIT_PAD + hd + 0.26, hcy - p["hh"] / 2 - 0.02, sw - 2 * _SPLIT_PAD - hd - 0.26, p["hh"] + 0.06,
                     label, name=f"{label} Label", size=p["hpt"], min_size=p["hpt"], font_role="headline",
                     color=WHITE if on else c.s["text"], line_spacing=1.0, max_lines=1, balance=False, container=panel.id)
        gap = p["gap"]                    # both lists top-aligned on one pitch; the shorter one leaves room below
        y = y0 + _SPLIT_PAD + hd + 0.34
        rows = []
        for j, (t, h) in enumerate(zip(items, hs)):
            rule = _rule(c, x + _SPLIT_PAD, y - gap / 2, sw - 2 * _SPLIT_PAD, name=f"{label} Rule {j}",
                         color=WHITE if on else None, alpha=40 if on else 55, container=panel.id) if j else None
            mcx, mcy = x + _SPLIT_PAD + md / 2, y + _fl(p["ipt"]) / 2
            mk = (_yes(c, mcx, mcy, md, name=f"{label} Mark {j + 1}", color=_do_ink(c), container=panel.id),) if on else \
                _no(c, mcx, mcy, md, name=f"{label} Mark {j + 1}", color=c.s["text_muted"], container=panel.id)
            tx = c.text(x + _SPLIT_PAD + md + 0.24, y, p["tw"], h + 0.06, t, name=f"{label} Item {j + 1}", size=p["ipt"],
                        min_size=min(p["ipt"], 12), font_role="body_semibold" if on else "body",
                        color=WHITE if on else c.s["text_secondary"], max_lines=3, balance=False, container=panel.id)
            rows.append((rule, mk, tx))
            y += h + gap
        sides.append((panel, mark, lab, rows, on))

    # ---- motion: Do lands lit and its marks fill; Don't follows quietly and each mark is struck through
    for k, (panel, mark, lab, rows, on) in enumerate(sides):
        m.add(panel, "zoom_fade" if on else "float_up", "after", dur=600 if on else 520, scale_from=0.95, offset=0.02,
              level="subtle")
        _mark_in(m, mark, on, 150)
        m.add(lab, "fade", "with", delay=180, dur=400)
        for j, (rule, mk, tx) in enumerate(rows):
            dl = 320 + j * 200
            m.add(rule, "wipe", "with", direction="left", delay=dl - 80, dur=400)
            _mark_in(m, mk, on, dl)
            m.add(tx, "fade", "with", delay=dl + 60, dur=420, level="subtle")
    living.halo(c, m, sides[0][1][0], color=_do_ink(c) if c.dark else WHITE, pad=0.06, delay=300, period=3600)
    source_line(rec, spec.get("source"))
    return rec


def _mark_in(m, mk: tuple, on: bool, delay: int) -> None:
    if on:
        m.add(mk[0], "zoom_fade", "with", delay=delay, dur=380, scale_from=0.4, level="subtle")
    else:
        m.add(mk[0], "fade", "with", delay=delay, dur=320)
        m.add(mk[1], "wipe", "with", direction="left", delay=delay + 260, dur=300)


# ================================================================== do_dont: pairs
_PAIR_LINK = 1.3
_PAIR_TIERS = {2: (22, 21, 20, 19, 18), 3: (20, 19, 18, 17, 16), 4: (18, 17, 16, 15, 14), 5: (17, 16, 15, 14)}


def _pairs_plan(spec: dict):
    do, dont, l_do, l_dont = _dd(spec)
    n = len(do)
    if not 2 <= n <= 5 or n != len(dont) or n != len(spec.get("do") or []) or n != len(spec.get("dont") or []):
        return None
    cw = (CW - _PAIR_LINK) / 2
    pad, md = 0.28, 0.3
    tw = cw - 2 * pad - md - 0.22
    lab_dont, lab_do = l_dont.upper(), (_say("instead") if not _str((spec.get("labels") or {}).get("do")) else l_do).upper()
    if max(_one_line(lab_dont, "body_semibold", 12, 1.4), _one_line(lab_do, "body_semibold", 12, 1.4)) > cw - 0.6:
        return None
    for ipt in _PAIR_TIERS[n]:
        dh = [_fit(t, "body_semibold", ipt, tw, 3) for t in do]
        nh = [_fit(t, "body", ipt, tw, 3) for t in dont]
        if None in dh or None in nh:
            continue
        rh = max(md, max(dh + nh)) + 2 * {2: 0.34, 3: 0.28, 4: 0.2, 5: 0.15}[n]
        gap = {2: 0.26, 3: 0.22, 4: 0.16, 5: 0.12}[n]
        H = 0.3 + 0.24 + n * rh + (n - 1) * gap
        if H <= ROOM:
            return {"do": do, "dont": dont, "n": n, "cw": cw, "pad": pad, "md": md, "tw": tw, "ipt": ipt, "dh": dh, "nh": nh,
                    "rh": rh, "gap": gap, "H": H, "lab_do": lab_do, "lab_dont": lab_dont}
    return None


@form("do_dont", "pairs", original="split", fits=lambda s: _pairs_plan(s) is not None)
def do_dont_pairs(spec: dict, ctx: Ctx):
    """Each don't on a ghosted card at the left, joined by a lit link to the do that replaces it on a card at the
    right: the habit and its fix read as one row. For lists of equal length where every don't has its own do."""
    p = _pairs_plan(spec)
    if p is None:
        return hand_back("do_dont", spec, ctx, "do_dont 'pairs' needs as many dos as don'ts (2-5 of each, three lines "
                         "at most); drawn as the split")
    rec = ctx.deck.add("do_dont", "Title Only")
    rec.meta["variant"] = "pairs"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    n, cw, pad, md, rh, gap = p["n"], p["cw"], p["pad"], p["md"], p["rh"], p["gap"]
    y0 = TOP + max(0.0, (ROOM - p["H"]) / 2) - 0.05
    xr = L + cw + _PAIR_LINK
    heads = [c.text(L + pad, y0, cw - pad, 0.3, p["lab_dont"], name="Dont Heading", size=12, min_size=12,
                    font_role="body_semibold", color=c.s["text_secondary"], spacing=1.4, anchor="b", fit=False,
                    autofit=False, balance=False),
             c.text(xr + pad, y0, cw - pad, 0.3, p["lab_do"], name="Do Heading", size=12, min_size=12,
                    font_role="body_semibold", color=c.accent_text, spacing=1.4, anchor="b", fit=False, autofit=False,
                    balance=False)]
    lit = _lit(c)
    muted = c.s["text_muted"]
    rows = []
    y = y0 + 0.3 + 0.24
    for i in range(n):
        ghost = c.shape("roundRect", L, y, cw, rh, name=f"Dont {i + 1}", role="panel",
                        line_raw=c.line_xml(muted, 1.0, dash="dash", alpha=80),
                        adj={"adj": int(min(50000, c.radius() / min(cw, rh) * 100000))})
        mcy = y + rh / 2
        nmk = _no(c, L + pad + md / 2, mcy, md, name=f"Dont {i + 1} Mark", color=muted, container=ghost.id)
        ntx = c.text(L + pad + md + 0.22, y, p["tw"], rh, p["dont"][i], name=f"Dont {i + 1} Text", size=p["ipt"],
                     min_size=p["ipt"], color=c.s["text_secondary"], anchor="ctr", max_lines=3, balance=False,
                     container=ghost.id)
        card = c.panel(xr, y, cw, rh, name=f"Do {i + 1}")
        dmk = _yes(c, xr + pad + md / 2, mcy, md, name=f"Do {i + 1} Mark", color=lit, container=card.id)
        dtx = c.text(xr + pad + md + 0.22, y, p["tw"], rh, p["do"][i], name=f"Do {i + 1} Text", size=p["ipt"],
                     min_size=p["ipt"], font_role="body_semibold", color=c.s["text"], anchor="ctr", max_lines=3,
                     balance=False, container=card.id)
        path = living.Path.line((L + cw + 0.1, mcy), (xr - 0.1, mcy))
        link = living.link(c, path, name=f"Pair {i + 1} Link", width=1.6, tail="triangle")
        rows.append((ghost, nmk, ntx, link, path, card, dmk, dtx))
        y += rh + gap

    # ---- motion: row by row, the don't, the link running across, the do landing
    m.stagger(heads, "fade", first="after", gap=80, dur=350)
    t = 0
    for i, (ghost, nmk, ntx, link, path, card, dmk, dtx) in enumerate(rows):
        dl = i * 380
        m.add(ghost, "fade", "after" if i == 0 else "with", delay=dl, dur=380)
        m.add(nmk[0], "fade", "with", delay=dl + 80, dur=300)
        m.add(nmk[1], "wipe", "with", direction="left", delay=dl + 300, dur=260)
        m.add(ntx, "fade", "with", delay=dl + 100, dur=380)
        m.add(link, "wipe", "with", direction="left", delay=dl + 300, dur=420, level="subtle")
        m.add(card, "float_up", "with", delay=dl + 560, dur=480, offset=0.02, level="subtle")
        m.add(dmk, "zoom_fade", "with", delay=dl + 700, dur=340, scale_from=0.4, level="subtle")
        m.add(dtx, "fade", "with", delay=dl + 660, dur=400, level="subtle")
        t = dl + 1100
    for i, row in enumerate(rows):
        living.packets(c, m, row[4], name=f"Pair {i + 1} Light", size=0.11, speed=0.8, rest=1500, t0=0.45,
                       delay=t + i * 300)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_EX_MIN = {"headline": "Draw the branch as it is *today*", "task": "Sketch how one branch reaches the internet now.",
           "minutes": 10}
_EX_TYPICAL = {"headline": "Map one site before we redesign it", "kicker": "Exercise 1",
               "task": "Pick a branch you know well and draw how its traffic leaves the building.",
               "minutes": 15, "groups": "Groups of four",
               "steps": ["List every box between the users and the internet", "Mark who looks after each one",
                         "Circle the part that breaks most often"],
               "output": "One sketch per group, with the weak spot circled"}
_EX_MOST = {"headline": "Plan the pilot cutover for your own region", "kicker": "Breakout",
            "task": "Agree which three sites go first and what must be true before each one moves.",
            "minutes": 25, "groups": "Regional teams, then the whole room",
            "steps": ["Choose three sites and say why", "Name the owner for the night",
                      "Write the test that proves it worked", "Note what would stop you"],
            "output": "A one-page plan per region",
            "source": "Sample content for the form check"}
_ST_MIN = {"headline": "Two steps to a *first policy*", "task": "Write one rule for guest Wi-Fi.", "minutes": 8,
           "steps": ["Pick the users it covers", "Choose what they may reach"],
           "output": "The rule, written out in one line"}
_ST_MOST = {"headline": "From one site to a cutover plan", "kicker": "Breakout",
            "task": "Take one site from today's estate to the night it moves.",
            "minutes": 30, "groups": "Groups of three",
            "steps": ["Draw the site as it is", "Mark what moves first", "Name the owner on the night",
                      "Write the test for the morning"],
            "output": "A cutover card for the site, ready for the readout",
            "source": "Sample content for the form check"}
_ST_WIDE = {"headline": "Choose the sites that *teach us most*", "kicker": "Exercise 2",
            "task": "Pick ten sites so every type on the wall appears at least once.",
            "minutes": 50, "groups": "Same tables, then the whole room",
            "steps": ["Two candidates per type", "Drop sites with a freeze or refit", "Check the circuits are ready",
                      "Agree the order and owners"],
            "output": "Ten sites in order, each with an owner",
            "source": "Sample content for the form check"}

_QZ_MIN = {"headline": "Let's see what stuck from the *demo*", "question": "Does a site need its own firewall once it is connected?",
           "choices": ["Yes", "No"], "answer": 2}
_QZ_TYPICAL = {"headline": "Where is the policy *enforced*?", "kicker": "Knowledge check",
               "question": "A user in Lisbon opens a SaaS app. Where is the traffic inspected?",
               "choices": ["On the laptop", "At the nearest PoP", "In the head office", "At the app"],
               "answer": 2, "explain": "Every flow is inspected at the PoP it enters, close to the user."}
_QZ_MOST = {"headline": "One more before the break", "kicker": "Check yourself",
            "question": "The pilot added five sites in a week. What saved the most time?",
            "choices": ["More engineers", "Sockets that ship ready", "Longer change windows", "Fewer users per site",
                        "Skipping tests"],
            "answer": 2, "explain": "Sockets arrived ready, so each night was plug in and check.",
            "source": "Sample content for the form check"}

_PS_MIN = {"headline": "Who we are meeting on *Thursday*",
           "persona": {"name": "Dana", "role": "Network lead"},
           "cares": ["Uptime at every store", "Fewer night changes"],
           "pains": ["Too many consoles", "Slow ticket queues"],
           "say": ["One place to change policy"]}
_PS_TYPICAL = {"headline": "Talk to the network lead about *her nights*", "kicker": "Buyer profile",
               "persona": {"name": "Maria Costa", "role": "Head of network, retail",
                           "about": "Runs 300 stores with a team of six."},
               "cares": ["Stores open on time", "A calm on-call rota", "Clear change windows"],
               "pains": ["Firewalls patched by hand", "Four vendors to chase"],
               "say": ["A new store is live in a day", "One policy reaches every site"],
               "avoid": ["Talking price first", "Product names"]}
_PS_MOST = {"headline": "The security lead *signs off* the pilot", "kicker": "Persona",
            "persona": {"name": "Sam Okafor", "role": "Security lead",
                        "about": "Owns the audit and the board report."},
            "cares": ["A clean audit", "Seeing every user", "Short reports", "Fewer alerts"],
            "pains": ["Laptop blind spots", "Logs in five places", "Slow incident reviews"],
            "say": ["One log for every flow", "Proof from the pilot"],
            "avoid": ["Big promises", "Jargon", "Rival bashing"],
            "source": "Sample content for the form check"}

_DD_MIN = {"headline": "Two habits for the *first call*", "do": ["Ask how a change gets made today", "Let them draw it"],
           "dont": ["Open with the product", "Guess their topology"]}
_DD_TYPICAL = {"headline": "How to run the discovery *workshop*", "kicker": "Field guide",
               "do": ["Start with the sites they worry about", "Write their words on the board", "Agree the next step"],
               "dont": ["Read the slides aloud", "Argue about the incumbent", "Leave without a date"]}
_DD_MOST = {"headline": "Writing a rule the whole team can read", "kicker": "Policy hygiene",
            "labels": {"do": "Keep", "dont": "Drop"},
            "do": ["Name the rule after what it allows", "Group users by role", "Log every block",
                   "Review rules each quarter", "Test in one site first"],
            "dont": ["Use any-any rules", "Name a rule after a person", "Copy old rules over"],
            "source": "Sample content for the form check"}
_DD_PAIRS_MIN = {"headline": "Swap two habits *this week*",
                 "dont": ["Patch store firewalls by hand", "Wait for the change window"],
                 "do": ["Change one policy for every site", "Push the fix the day it lands"]}
_DD_PAIRS = {"headline": "Small swaps that save a *night shift*", "kicker": "Field guide",
             "dont": ["Open a ticket for every change", "Build a rule per site", "Read logs on five consoles"],
             "do": ["Change it once in the console", "Write one rule for the group", "Search one log for the flow"]}
_DD_PAIRS_MOST = {"headline": "What the pilot team does *differently*", "kicker": "Ways of working",
                  "dont": ["Ship a box to each site", "Test on the night", "Name rules after people",
                           "Chase four vendors", "Report from spreadsheets"],
                  "do": ["Send a socket, ready to plug in", "Test in one site a week before", "Name rules for what they do",
                         "Call one support line", "Export the report from the console"],
                  "source": "Sample content for the form check"}

SAMPLES = {
    ("exercise", "card"): [_EX_MIN, _EX_TYPICAL, _EX_MOST],
    ("exercise", "stations"): [_ST_MIN, {**_EX_TYPICAL, "headline": "Three stops to a *map of the site*"}, _ST_MOST,
                               _ST_WIDE],
    ("quiz", "tiles"): [_QZ_MIN, _QZ_TYPICAL, _QZ_MOST],
    ("quiz", "list"): [_QZ_MIN, _QZ_TYPICAL, _QZ_MOST],
    ("persona", "profile"): [_PS_MIN, _PS_TYPICAL, _PS_MOST],
    ("persona", "card"): [_PS_MIN, _PS_TYPICAL, _PS_MOST],
    ("do_dont", "split"): [_DD_MIN, _DD_TYPICAL, _DD_MOST],
    ("do_dont", "pairs"): [_DD_PAIRS_MIN, _DD_PAIRS, _DD_PAIRS_MOST],
}
