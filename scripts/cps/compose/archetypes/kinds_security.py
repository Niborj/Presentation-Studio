"""Draft plug-in kinds for network and security stories (2.0): how an attack runs and where it breaks, what a policy
rule says, how an incident unfolded, and one site's facts on a page.

kill_chain    chain     the stages as linked plates, the attacker's progress lit in risk to a gate under the stage
                        where a control stops it; the stages after the gate ghosted
              lanes     two lanes: the attacker's moves above, the defence's answer below each one
policy_rule   sentence  the rule set as one large sentence, each part a labelled chip, the action lit
              blocks    the parts as blocks on a rail that leads to the lit action plate, light running the rail,
                        the traffic it matches listed under
incident      log       a time-stamped log down a rail, the state changes marked on it, the time between them beside it
              clock     a time axis with a mark per entry spaced by when it happened, bracketed spans for the time to
                        detect, contain and recover above it, the entries flagged in a row below
site_profile  card      a lit plate with the site's name and its users, what is installed and its circuits beside it
              sheet     the facts as a data sheet in two columns beside a small living diagram of the site (users,
                        socket, two circuits as links of light, PoP)

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether a
plan exists and the layout draws it. A kind's own layout holds anything inside the kind's limits (and says so in a
composer note when the content is past them); its second layout hands back what it cannot hold. The words a layout
writes itself (Stopped by, If, Detected ...) are English by default and can be replaced through `labels`.
Status is told by shape and word as well as colour: risk red marks only the attacker's progress and undetected time.
"""
from __future__ import annotations

import re

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words on the lit feature panel
TOP, FLOOR = 2.3, 6.3               # the content frame under a two-line headline; the source line sits below it
ROOM = FLOOR - TOP
LIFT = 0.42                         # a block shorter than the frame stands a little above its middle

WORDS = {
    # kill_chain
    "stopped_by": "Stopped by", "also": "Also stopped by", "reached": "Reached", "not_reached": "Not reached",
    "attacker": "Attacker", "defence": "Defence",
    # policy_rule: the chips' labels and the words that join them into a sentence
    "who": "Who", "what": "Application", "where": "Where", "when": "When", "then": "Action", "matches": "Matches",
    "j_who": "If", "j_what": "use", "j_where": "from", "j_when": "during", "j_then": "then",
    # incident
    "detect": "Detected", "contain": "Contained", "recover": "Recovered",
    "to_detect": "to detect", "to_contain": "to contain", "to_recover": "to recover",
    "u_min": "min", "u_h": "h", "u_day": "day", "u_days": "days",
    # site_profile
    "users": "Users", "installed": "Installed", "circuits": "Circuits", "notes": "Notes",
    "pop": "Cato PoP", "socket": "Socket", "users_unit": "users",
}


# ================================================================== shared pieces
def _label(spec: dict, key: str) -> str:
    """A word the layout writes itself: the spec's own (`labels: {stopped_by: "Blocked by"}`) or the English default."""
    own = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    v = own.get(key)
    return str(WORDS[key] if v is None else v)


def _h(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _n(text: str, role: str, pt: float, w: float, ls: float = 1.15) -> int:
    """How many lines a text runs to; a word too long for the width counts as far too many."""
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return 99 if f.broken_word else len(f.lines)


def _w1(text: str, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _lh(role: str, pt: float, ls: float = 1.0, lines: int = 1) -> float:
    return textfit.text_height_pt(lines, role, pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    if fill is None:
        return c.s["text_secondary"]             # free on the slide: some looks light their backdrop unevenly
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill) >= 4.6 else c.s["text_secondary"]


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60,
              color: str | None = None, container=None):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE, container=container)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE, container=container)


def _caps(c, x: float, y: float, w: float, text: str, *, name: str, color: str, size: float = 10.5, align: str = "l",
          h: float = 0.24, anchor: str = "ctr", spacing: float = 1.4, container=None):
    """A small label in tracked capitals, on one line."""
    return c.text(x, y, w, h, plain(text).upper(), name=name, size=size, font_role="body_semibold", color=color, spacing=spacing,
                  align=align, anchor=anchor, max_lines=1, fit=False, autofit=False, balance=False, container=container)


def _caps_w(text: str, size: float = 10.5, spacing: float = 1.4) -> float:
    return _w1(plain(text).upper(), "body_semibold", size, spacing) + 0.06


def _cell(c, *a, **kw):
    """A cell of a sheet set as text: marked tabular, so the density check treats it as it treats a table's cells."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _adj(c, w: float, h: float, r: float | None = None) -> dict:
    r = c.radius() if r is None else r
    return {"adj": int(min(50000, r / max(0.01, min(w, h)) * 100000))}


def _ghost(c, x: float, y: float, w: float, h: float, *, name: str):
    """A card that did not happen: a dashed outline in the muted ink, no fill and no light."""
    el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj=_adj(c, w, h), fill_raw="<a:noFill/>",
                 line_raw=c.line_xml(c.s["text_muted"], 1.0, dash="dash", alpha=75), effects_raw="")
    el.meta["material"] = "ghost"
    return el


def _dot(c, cx: float, cy: float, d: float, *, name: str, color: str, glow: bool = True, container=None, descr: str = ""):
    """A filled mark: a disc of one palette colour, shaded, glowing on dark."""
    return c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=color, overlap_ok=True,
                   container=container, descr=descr,
                   effects_raw=fx.effects(fx.glow(color, 5, 34)) if (glow and c.dark) else None)


def _open_ring(c, cx: float, cy: float, d: float, *, name: str, color: str, alpha: int | None = 80, container=None,
               descr: str = ""):
    """An open Ring: the mark of something not (yet) reached."""
    return c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=color, alpha=alpha,
                   adj={"adj": 12000}, overlap_ok=True, container=container, descr=descr)


def _half_ring(c, cx: float, cy: float, d: float, *, name: str, color: str, container=None, descr: str = "") -> list:
    """A half Ring: a thin ring with its left half filled."""
    ring = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, role="diagram", fill=color, adj={"adj": 11000},
                   overlap_ok=True, container=container, descr=descr)
    inset = 0.15 * d
    half = c.shape("pie", cx - d / 2 + inset, cy - d / 2 + inset, d - 2 * inset, d - 2 * inset, name=f"{name} Half",
                   role="diagram", fill=color, adj={"adj1": 5400000, "adj2": 16200000}, overlap_ok=True, container=ring.id)
    return [ring, half]


def _box(el, pad: float = 0.0) -> tuple:
    return (el.x - pad, el.y - pad, el.x + el.w + pad, el.y + el.h + pad)


def _strs(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        v = [v]
    return [str(x).strip() for x in v if str(x).strip()]


# ================================================================== kill_chain
def _stages(spec: dict) -> list[dict]:
    out = []
    for s in spec.get("attack") or []:
        if isinstance(s, str):
            s = {"stage": s}
        if isinstance(s, dict) and str(s.get("stage") or "").strip():
            out.append({"stage": str(s["stage"]).strip(), "what": str(s.get("what") or "").strip(),
                        "stopped_by": str(s.get("stopped_by") or "").strip()})
    return out


# ------------------------------------------------------------------ kill_chain: chain
_CHAIN_TIERS = ((30, 17), (28, 17), (26, 16), (24, 16), (22, 15), (21, 14.5), (20, 14), (19, 13.5), (18, 13), (17, 12.5),
                (16, 12), (15, 11.5), (14, 11), (13, 10.5), (12, 10.5))                    # stage name, what
_CHAIN_START = {3: 0, 4: 2, 5: 3, 6: 5, 7: 6}
_GATE_PT = (26, 24, 22, 20, 19, 18, 17, 16, 15, 14)
TRACK_GAP = 0.46                    # from the plates' foot to the track's centre line
GATE_DROP = 0.6                     # from the track's centre line to the gate's top
STATION = 0.36                      # a numbered station on the track
FULL_TOP, FULL_FLOOR = 2.22, 6.42   # the most a tall chain may take: the frame's own edges


def _gates_plan(stages: list[dict], gates: list[int], labels: list[str], n: int, pw: float, gap: float, tpt: float) -> dict:
    """The gates under the chain: one type size for every control's name; each gate centred under its stage and as
    wide as its name needs (up to 3.2in, never narrower than a plate); gates that would touch fall back to the width
    of their own plates, with tighter padding."""
    cx = [L + i * (pw + gap) + pw / 2 for i in range(n)]
    out = None
    for gpt in [g for g in _GATE_PT if g <= tpt + 2] or [_GATE_PT[-1]]:
        gw = [max(pw, min(3.2, max(_w1(stages[i]["stopped_by"], "headline", gpt), _caps_w(labels[k], 11, 1.4)) + 0.5))
              for k, i in enumerate(gates)]
        gx = [min(max(L, cx[i] - gw[k] / 2), R - gw[k]) for k, i in enumerate(gates)]
        gp, lpt, lsp = 0.24, 11, 1.4
        if any(gx[k] + gw[k] + 0.2 > gx[k + 1] for k in range(len(gates) - 1)):
            gw = [pw] * len(gates)
            gx = [cx[i] - pw / 2 for i in gates]
            gp = 0.18 if pw < 2 else 0.24
        if any(_caps_w(lb, lpt, lsp) > w - 2 * gp for lb, w in zip(labels, gw)):
            lpt, lsp = 10.5, 1.0
        # a label too long for its gate wraps to a second line (every gate then keeps the same height)
        lab_lines = max(len(textfit.wrap(plain(lb).upper(), "body_semibold", lpt, (w - 2 * gp) * 72, lsp))
                        if _caps_w(lb, lpt, lsp) > w - 2 * gp else 1 for lb, w in zip(labels, gw))
        lab_ok = lab_lines <= 2
        lab_h = 0.24 if lab_lines == 1 else 0.42
        lines = [_n(stages[i]["stopped_by"], "headline", gpt, gw[k] - 2 * gp, 1.02) for k, i in enumerate(gates)]
        gh = max(_h(stages[i]["stopped_by"], "headline", gpt, gw[k] - 2 * gp, 1.02) for k, i in enumerate(gates))
        out = {"gpt": gpt, "gw": gw, "gx": gx, "gp": gp, "lpt": lpt, "lsp": lsp, "nh": gh, "lab_h": lab_h,
               "gh": 0.2 + lab_h + 0.08 + gh + 0.22, "tight": not (lab_ok and max(lines) <= 3)}
        if not out["tight"]:
            break
    return out


def _chain_plan(stages: list[dict], spec: dict):
    """Plate widths, type sizes and the heights of the three bands (plates, track, gates). `tight` says the content is
    past what the layout holds at its smallest type (the kind's own layout still draws it, as small as it goes)."""
    n = len(stages)
    if not 3 <= n <= 7:
        return None
    gap = 0.4 if n <= 4 else 0.32 if n <= 6 else 0.28
    pw = (CW - gap * (n - 1)) / n
    pad = 0.32 if n <= 3 else 0.26 if n <= 5 else 0.2 if n == 6 else 0.16
    iw = pw - 2 * pad
    gates = [i for i, s in enumerate(stages) if s["stopped_by"]]
    any_what = any(s["what"] for s in stages)
    t_max, w_max = 3, (4 if n <= 4 else 6)
    labels = [_label(spec, "stopped_by" if k == 0 else "also") for k in range(len(gates))]
    plan = None
    for start in range(_CHAIN_START[n], len(_CHAIN_TIERS)):
        tpt, wpt = _CHAIN_TIERS[start]
        th = max(_h(s["stage"], "headline", tpt, iw, 1.02) for s in stages)
        wh = max((_h(s["what"], "body", wpt, iw, 1.2) for s in stages if s["what"]), default=0.0)
        plate_h = pad + th + (0.14 + wh if any_what else 0.0) + pad
        ok = all(_n(s["stage"], "headline", tpt, iw, 1.02) <= t_max for s in stages) and \
            all(_n(s["what"], "body", wpt, iw, 1.2) <= w_max for s in stages if s["what"])
        gate = _gates_plan(stages, gates, labels, n, pw, gap, tpt) if gates else None
        if gate is not None and gate["tight"]:
            ok = False
        below = GATE_DROP + gate["gh"] if gate else STATION / 2 + 0.06 + 0.26
        total = plate_h + TRACK_GAP + below
        ok = ok and total <= FULL_FLOOR - FULL_TOP
        plan = {"n": n, "gap": gap, "pw": pw, "pad": pad, "iw": iw, "tpt": tpt, "wpt": wpt, "th": th, "wh": wh,
                "plate_h": plate_h, "any_what": any_what, "gates": gates, "gate": gate, "labels": labels,
                "total": total, "tight": not ok, "t_max": t_max, "w_max": w_max}
        if ok:
            break
    return plan


def _chain_fit(spec: dict) -> bool:
    st = _stages(spec)
    if not 3 <= len(st) <= 7 or len(st) != len(spec.get("attack") or []):
        return False
    whats = [bool(s["what"]) for s in st]
    if any(whats) != all(whats):
        return False                                    # a plate with words under its name beside one without is a hole
    p = _chain_plan(st, spec)
    return p is not None and not p["tight"]


def _station(c, cx: float, cy: float, k: int, state: str, *, name: str, lit: str) -> list:
    """A numbered station on the track: a filled red disc where the attack got to, the lit Ring where it was stopped,
    an open quiet ring where it never arrived."""
    d = STATION + (0.1 if state == "gate" else 0.0)
    if state == "reached":
        disc = _dot(c, cx, cy, d, name=f"{name} Station", color=c.s["risk"])
        ink = c.ink(c.s["risk"])
    elif state == "gate":
        disc = c.ring(cx, cy, d, name=f"{name} Station", color=lit, thickness=0.13, role="diagram")[0]
        ink = c.accent_text
    else:
        disc = _open_ring(c, cx, cy, d, name=f"{name} Station", color=c.s["text_muted"], alpha=70)
        ink = _caption(c)
    num = c.text(cx - d / 2, cy - 0.15, d, 0.3, str(k), name=f"{name} Number", size=11, font_role="body_semibold",
                 align="ctr", anchor="ctr", color=ink, fit=False, autofit=False, balance=False, container=disc.id)
    return [disc, num]


@kind("kill_chain", group="diagram",
      purpose="How an attack runs, stage by stage, and where a control breaks the chain.",
      use_when="A security pitch, a threat briefing or an incident review that shows the attacker's steps in order. "
               "3-7 stages; each a `stage`, optionally `what` the attacker does there and `stopped_by` naming the "
               "control that breaks the chain at that stage. `variant: lanes` sets the defence's answer under every stage.",
      required=["headline", "attack"], optional=["kicker", "source", "labels"],
      limits={"attack": [3, 7], "stage_words": 4, "what_words": 14, "control_words": 5},
      motion="The plates rise left to right; the attacker's progress then draws in red along the track to the gate, "
             "which lands on its own beat (a click in click mode). A comet runs the red track and the gate breathes.",
      original="chain", fits=_chain_fit, signature={"attack"}, aliases=("attack_chain", "attack_path"))
def kill_chain(spec: dict, ctx: Ctx):
    """The stages as plates over a numbered track, the attacker's progress lit in red up to a gate under the stage where a
    control stops it, the stages after it ghosted. Suits an attack told as a chain with one decisive control."""
    stages = clamp_items(_stages(spec), 3, 7, ctx, "kill_chain.attack")
    rec = ctx.deck.add("kill_chain", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _chain_plan(stages, spec)
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: this attack is longer than the chain holds (stages of 4 words, what "
                            "the attacker does in 14, controls in 5); it is set as small as it goes - shorten it or split the slide")
    n, gap, pw, pad, iw = p["n"], p["gap"], p["pw"], p["pad"], p["iw"]
    gates, gate = p["gates"], p["gate"]
    g0 = gates[0] if gates else None
    slack = 1 if p["tight"] else 0
    lit, risk, quiet = _lit(c), c.s["risk"], c.s["text_muted"]
    y0 = max(FULL_TOP, TOP + (ROOM - p["total"]) * LIFT)
    ph = p["plate_h"]
    yt = y0 + ph + TRACK_GAP                                         # the track
    xs = [L + i * (pw + gap) for i in range(n)]
    cx = [x + pw / 2 for x in xs]

    # ---- the plates: reached ones in the look's material, the ones after the gate ghosted
    plates = []
    for i, s in enumerate(stages):
        after = g0 is not None and i > g0
        card = _ghost(c, xs[i], y0, pw, ph, name=f"Stage {i + 1}") if after else c.panel(xs[i], y0, pw, ph, name=f"Stage {i + 1}")
        on = {"container": card.id}
        title = c.text(xs[i] + pad, y0 + pad, iw, p["th"] + 0.05, s["stage"], name=f"Stage {i + 1} Title", size=p["tpt"],
                       min_size=min(p["tpt"], 12), font_role="headline", line_spacing=1.02, max_lines=p["t_max"] + slack,
                       color=c.s["text_secondary"] if after else c.s["text"], **on)
        what = c.text(xs[i] + pad, y0 + pad + p["th"] + 0.14, iw, p["wh"] + 0.05, s["what"], name=f"Stage {i + 1} Text",
                      size=p["wpt"], min_size=10.5, line_spacing=1.2, max_lines=p["w_max"] + slack,
                      color=_caption(c) if after else c.s["text_secondary"], **on) if s["what"] else None
        plates.append((card, title, what))

    # ---- the track: red as far as the attack got, quiet and dashed beyond the gate; a numbered station per stage
    stop = g0 if g0 is not None else n - 1
    r0 = STATION / 2 + 0.03
    run = living.Path.line((cx[0] + r0, yt), (cx[stop] - r0 - (0.05 if g0 is not None else 0.0), yt)) if stop > 0 else None
    red = living.link(c, run, name="Attack Track", color=risk, width=2.2) if run else None
    rest = living.link(c, living.Path.line((cx[stop] + r0 + 0.05, yt), (cx[-1] - r0, yt)), name="Track Beyond", color=quiet,
                       width=1.25, lit=False, dash="dash", alpha=70) if stop < n - 1 else None
    stations, words = [], []
    for i in range(n):
        state = "gate" if i == g0 else "reached" if i <= stop else "beyond"
        stations.append(_station(c, cx[i], yt, i + 1, state, name=f"Stage {i + 1}", lit=lit))
        if g0 is not None and i not in gates:
            words.append(_caps(c, xs[i] + 0.04, yt + STATION / 2 + 0.06, pw - 0.08,
                               _label(spec, "reached" if i <= stop else "not_reached"), name=f"Stage {i + 1} State",
                               color=_caption(c), size=10.5, spacing=1.2, align="ctr", h=0.24))

    # ---- the gates: the first is the lit break in the chain, any later one a quiet backstop
    gate_els = []
    if gate:
        gw, gx, gp = gate["gw"], gate["gx"], gate["gp"]
        gy = yt + GATE_DROP
        for k, i in enumerate(gates):
            first = k == 0
            panel = feature_panel(c, gx[k], gy, gw[k], gate["gh"], name=f"Gate {k + 1}") if first else \
                c.panel(gx[k], gy, gw[k], gate["gh"], name=f"Gate {k + 1}")
            on = {"container": panel.id}
            if gate["lab_h"] > 0.3:
                lab = c.text(gx[k] + gp, gy + 0.2, gw[k] - 2 * gp, gate["lab_h"], plain(p["labels"][k]).upper(),
                             name=f"Gate {k + 1} Label", size=gate["lpt"], font_role="body_semibold", spacing=gate["lsp"],
                             line_spacing=1.0, max_lines=2, fit=False, autofit=False, balance=False,
                             color=WHITE if first else _caption(c, panel.fill), **on)
            else:
                lab = _caps(c, gx[k] + gp, gy + 0.2, gw[k] - 2 * gp, p["labels"][k], name=f"Gate {k + 1} Label",
                            size=gate["lpt"], spacing=gate["lsp"], color=WHITE if first else _caption(c, panel.fill), h=0.24,
                            **on)
            name = c.text(gx[k] + gp, gy + 0.2 + gate["lab_h"] + 0.08, gw[k] - 2 * gp, gate["nh"] + 0.05, stages[i]["stopped_by"],
                          name=f"Gate {k + 1} Control", size=gate["gpt"], min_size=min(gate["gpt"], 12), font_role="headline",
                          line_spacing=1.02, max_lines=3 + slack, color=WHITE if first else c.s["text"], **on)
            top = yt + (STATION + 0.1) / 2 + 0.02 if first else yt + STATION / 2 + 0.02
            drop = living.link(c, living.Path.line((cx[i], top), (cx[i], gy - 0.02)), name=f"Gate {k + 1} Link",
                               color=lit if first else quiet, width=1.8 if first else 1.2, lit=first)
            gate_els.append((panel, lab, name, drop))

    # ---- motion: the plates in reading order, then the track and its stations, then the gate on its own beat
    for i, (card, title, what) in enumerate(plates):
        d = i * 110
        m.add(card, "float_up", "after" if i == 0 else "with", delay=d, dur=520, offset=0.02, level="subtle")
        m.add(title, "fade", "with", delay=d + 160, dur=380, level="subtle")
        m.add(what, "fade", "with", delay=d + 240, dur=380)
    for i, (disc, num) in enumerate(stations):
        m.add(disc, "zoom_fade", "after" if i == 0 else "with", delay=min(i, stop) * 220, dur=360, scale_from=0.4,
              level="subtle")
        m.add(num, "fade", "with", delay=min(i, stop) * 220 + 120, dur=260)
    m.add(red, "wipe", "with", direction="left", delay=120, dur=220 * stop, level="subtle")
    m.add(rest, "fade", "with", delay=220 * stop, dur=400)
    m.stagger(words, "fade", first="with", gap=60, dur=300)
    for k, (panel, lab, name, drop) in enumerate(gate_els):
        trig = m.step if k == 0 else "with"
        m.add(drop, "wipe", trig, direction="top", delay=0 if k == 0 else 300 * k, dur=320, level="subtle")
        m.add(panel, "zoom_fade", "with", delay=180 + 300 * k, dur=560, scale_from=0.92, level="subtle")
        m.add(lab, "fade", "with", delay=380 + 300 * k, dur=320)
        m.add(name, "fade", "with", delay=440 + 300 * k, dur=380, level="subtle")
    if run is not None and run.length() >= 1.0:
        avoid = [_box(st[0], 0.04) for st in stations] + [_box(w) for w in words]
        living.packets(c, m, run, name="Attack Light", color=risk, size=0.12, tail=2, speed=1.6, rest=1500, delay=900,
                       t0=0.5, avoid=avoid)
    if gate_els:
        living.halo(c, m, gate_els[0][0], color=lit, prst="roundRect", adj=_adj(c, gate_els[0][0].w, gate_els[0][0].h),
                    pad=0.06, delay=1200, period=3600)
    else:
        living.halo(c, m, stations[-1][0], color=risk, pad=0.06, delay=1200, period=3000)     # the attack got through
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ kill_chain: lanes
_LANE_TIERS = ((26, 17, 20), (24, 16, 19), (22, 15, 18), (20, 14.5, 17), (19, 14, 16), (18, 13.5, 15.5), (17, 13, 15),
               (16, 12.5, 14.5), (15, 12, 14), (14, 11.5, 13), (13, 11, 12.5))         # stage name, what, the control
_LANE_START = {3: 0, 4: 1, 5: 3, 6: 4}
LANE_GAP = 1.14                     # between the lanes: the answers climb it (long enough to carry light)
BAND_PAD = 0.14                     # the band around its row of cards


def _lanes_plan(spec: dict):
    st = _stages(spec)
    n = len(st)
    if not 3 <= n <= 6 or n != len(spec.get("attack") or []):
        return None
    if not all(s["stopped_by"] for s in st):
        return None                                     # an attacker's move with no answer under it would leave a hole
    whats = [bool(s["what"]) for s in st]
    if any(whats) != all(whats):
        return None
    hw = 0.2 + max(_caps_w(_label(spec, "attacker"), 10.5, 1.4), _caps_w(_label(spec, "defence"), 10.5, 1.4)) + 0.22
    x0 = L + hw                                         # the lane's name heads each band at its left
    gap = 0.38 if n <= 4 else 0.3
    cw = (R - BAND_PAD - x0 - gap * (n - 1)) / n
    pad = 0.28 if n <= 4 else 0.15                      # 2.1: Inter Bold controls ("Anti-malware") need the width
    iw = cw - 2 * pad
    for tpt, wpt, dpt in _LANE_TIERS[_LANE_START[n]:]:
        th = max(_h(s["stage"], "headline", tpt, iw, 1.02) for s in st)
        wh = max((_h(s["what"], "body", wpt, iw, 1.2) for s in st if s["what"]), default=0.0)
        dh = max(_h(s["stopped_by"], "body_semibold", dpt, iw, 1.08) for s in st)
        ok = all(_n(s["stage"], "headline", tpt, iw, 1.02) <= 2 for s in st) and \
            all(_n(s["what"], "body", wpt, iw, 1.2) <= 4 for s in st if s["what"]) and \
            all(_n(s["stopped_by"], "body_semibold", dpt, iw, 1.08) <= 3 for s in st)
        ah = pad + th + (0.12 + wh if whats[0] else 0.0) + pad
        dh_ = max(0.74, pad * 0.8 + dh + pad * 0.8)
        total = BAND_PAD + ah + LANE_GAP + dh_ + BAND_PAD
        if ok and total <= ROOM:
            return {"st": st, "n": n, "hw": hw, "x0": x0, "gap": gap, "cw": cw, "pad": pad, "iw": iw, "tpt": tpt, "wpt": wpt,
                    "dpt": dpt, "th": th, "wh": wh, "dh": dh, "ah": ah, "dh_": dh_, "total": total, "what": whats[0]}
    return None


@form("kill_chain", "lanes", original="chain", fits=lambda s: _lanes_plan(s) is not None)
def kill_chain_lanes(spec: dict, ctx: Ctx):
    """Two lanes: the attacker's moves along the top linked in red, and under each one the defence's answer, joined to it
    by a link the light climbs. Suits defence in depth, where every stage has its own control."""
    p = _lanes_plan(spec)
    if p is None:
        return hand_back("kill_chain", spec, ctx, "kill_chain 'lanes' holds 3-6 stages that each name the control that "
                         "stops them (`stopped_by`), with `what` on all or none and short enough for a narrow card "
                         "(about 8 words at six stages); drawn as the chain")
    rec = ctx.deck.add("kill_chain", "Title Only")
    rec.meta["variant"] = "lanes"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    st, n, x0, gap, cw, pad, iw = p["st"], p["n"], p["x0"], p["gap"], p["cw"], p["pad"], p["iw"]
    lit, risk = _lit(c), c.s["risk"]
    y0 = TOP + max(0.0, ROOM - p["total"]) * LIFT
    ya = y0 + BAND_PAD                                   # the attacker's cards
    yd = ya + p["ah"] + LANE_GAP                         # the defence's cards
    xs = [x0 + i * (cw + gap) for i in range(n)]

    # ---- the two lanes: a quiet band for the attacker, a band of Cato light for the defence, each named at its head
    bands, names = [], []
    for k, (key, y, h, col, a0) in enumerate((("attacker", ya, p["ah"], c.s["text_muted"], 18 if c.dark else 13),
                                              ("defence", yd, p["dh_"], c.s["brand"], 24 if c.dark else 15))):
        bh = h + 2 * BAND_PAD
        band = c.shape("roundRect", L, y - BAND_PAD, CW, bh, name=f"Lane {k + 1}", role="decor", overlap_ok=True,
                       adj=_adj(c, CW, bh), line_raw=NOLINE,
                       fill_raw=fx.linear([(col, 0, a0), (col, 65, a0 * 0.55), (col, 100, a0 * 0.15)], 0))
        cy = y + h / 2
        mark = _dot(c, L + 0.31, cy - 0.2, 0.18, name=f"Lane {k + 1} Mark", color=risk, glow=False) if key == "attacker" else \
            c.ring(L + 0.31, cy - 0.2, 0.24, name=f"Lane {k + 1} Mark", color=lit, thickness=0.24, role="diagram")[0]
        word = _caps(c, L + 0.2, cy + 0.02, p["hw"] - 0.3, _label(spec, key), name=f"Lane {k + 1} Name", size=10.5,
                     color=c.s["text"], h=0.26)
        bands.append(band)
        names.append((mark, word))

    # ---- the attacker's moves, linked in red
    from ...core import contrast
    moves, links = [], []
    for i, s in enumerate(st):
        card = c.panel(xs[i], ya, cw, p["ah"], name=f"Move {i + 1}")
        on = {"container": card.id}
        # the band under a grey glass card lifts it: where the card is light already, the move's words go full strength
        soft = c.s["text_secondary"] if not card.fill or contrast(c.s["text_secondary"], card.fill) >= 7.0 else c.s["text"]
        title = c.text(xs[i] + pad, ya + pad, iw, p["th"] + 0.05, s["stage"], name=f"Move {i + 1} Title", size=p["tpt"],
                       min_size=p["tpt"], font_role="headline", line_spacing=1.02, max_lines=2, **on)
        what = c.text(xs[i] + pad, ya + pad + p["th"] + 0.12, iw, p["wh"] + 0.05, s["what"], name=f"Move {i + 1} Text",
                      size=p["wpt"], min_size=p["wpt"], line_spacing=1.2, max_lines=4, color=soft,
                      **on) if p["what"] else None
        moves.append((card, title, what))
        if i:
            my = ya + p["ah"] / 2
            links.append(living.link(c, living.Path.line((xs[i - 1] + cw + 0.05, my), (xs[i] - 0.05, my)),
                                     name=f"Move {i} Link", color=risk, width=1.6, tail="triangle"))

    # ---- under each move, the defence's answer, joined to it by a link the light climbs
    answers = []
    for i, s in enumerate(st):
        card = c.panel(xs[i], yd, cw, p["dh_"], name=f"Answer {i + 1}")
        name = c.text(xs[i] + pad * 0.6, yd + 0.08, cw - 1.2 * pad, p["dh_"] - 0.16, s["stopped_by"],
                      name=f"Answer {i + 1} Control", size=p["dpt"], min_size=p["dpt"], font_role="body_semibold",
                      line_spacing=1.08, max_lines=3, align="ctr", anchor="ctr", container=card.id)
        cxi = xs[i] + cw / 2
        path = living.Path.line((cxi, yd - 0.05), (cxi, ya + p["ah"] + 0.07))
        up = living.link(c, path, name=f"Answer {i + 1} Link", color=lit, width=1.6, tail="triangle")
        answers.append((card, name, up, path))

    # ---- motion: the lanes, the attack left to right, then the answers rise under it on their own beat
    for k, band in enumerate(bands):
        m.add(band, "fade", "after" if k == 0 else "with", dur=420)
        m.add(names[k][0], "zoom_fade", "with", delay=120 + k * 80, dur=320, scale_from=0.5)
        m.add(names[k][1], "fade", "with", delay=160 + k * 80, dur=320)
    for i, (card, title, what) in enumerate(moves):
        d = i * 140
        m.add(card, "float_up", "after" if i == 0 else "with", delay=d, dur=500, offset=0.02, level="subtle")
        m.add(title, "fade", "with", delay=d + 140, dur=360, level="subtle")
        m.add(what, "fade", "with", delay=d + 220, dur=360)
        if i:
            m.add(links[i - 1], "wipe", "with", direction="left", delay=d - 60, dur=260)
    for i, (card, name, up, path) in enumerate(answers):
        d = i * 160
        m.add(card, "float_up", m.step if i == 0 else "with", delay=d, dur=500, offset=0.03, level="subtle")
        m.add(name, "fade", "with", delay=d + 160, dur=360, level="subtle")
        m.add(up, "wipe", "with", direction="bottom", delay=d + 260, dur=340, level="subtle")
    for i, (card, name, up, path) in enumerate(answers):
        living.packets(c, m, path, name=f"Answer {i + 1} Light", size=0.1, speed=0.9, rest=1800 + 260 * i,
                       delay=1400 + 300 * i, t0=0.45)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== policy_rule
_RULE_ORDER = ("who", "what", "where", "when", "then")


def _rule(spec: dict) -> dict:
    """The rule's parts as strings (a list becomes a comma-separated run), in reading order; empty parts dropped."""
    r = spec.get("rule") if isinstance(spec.get("rule"), dict) else {}
    out = {}
    for k in _RULE_ORDER:
        v = r.get(k)
        if isinstance(v, (list, tuple)):
            v = ", ".join(str(x).strip() for x in v if str(x).strip())
        v = str(v or "").strip()
        if v:
            out[k] = v
    return out


def _examples(spec: dict) -> list[str]:
    return _strs(spec.get("examples"))


def _rule_ok(spec: dict) -> bool:
    r = _rule(spec)
    return all(k in r for k in ("who", "what", "then"))


# ------------------------------------------------------------------ policy_rule: sentence
_SENT_PT = (40, 36, 33, 30, 28, 26, 24, 22, 20, 18)
CHIP_PX, CHIP_TOP, CHIP_LAB, CHIP_GAP, CHIP_BOT = 0.24, 0.16, 0.22, 0.06, 0.2
JOIN_GAP, UNIT_GAP, LINE_GAP = 0.16, 0.24, 0.26
EX_PT = 15


def _chip_h(pt: float) -> float:
    return CHIP_TOP + CHIP_LAB + CHIP_GAP + _lh("headline", pt, 1.0) + CHIP_BOT


def _splits(n: int, k: int):
    """Every way to cut n units into k contiguous lines (as lists of line lengths)."""
    if k == 1:
        yield [n]
        return
    for first in range(1, n - k + 2):
        for rest in _splits(n - first, k - 1):
            yield [first] + rest


def _examples_plan(exs: list[str], spec: dict, width: float, force: bool = False):
    """The strip of matching traffic under the rule: a label, then one column per example, each column as wide as its
    example on one line where they all fit, else shared out by their length, so a long example does not wrap beside
    a short one with room to spare. Examples that would all wrap side by side stack, one a line, where that is no
    taller. `pos` holds each example's offset from the first and its width."""
    if not exs:
        return None
    lab_w = _caps_w(_label(spec, "matches"), 11, 1.4) + 0.3
    k = len(exs)
    cg = 0.36
    room = width - 0.3 - lab_w - 0.3
    avail = room - cg * (k - 1)
    for pt in (EX_PT, 14, 13):
        need = [_w1(e, "body", pt) + 0.08 + 0.26 for e in exs]       # the text on one line, the marker and its gap
        colws = need if sum(need) <= avail else [avail * w / sum(need) for w in need]
        tws = [w - 0.26 for w in colws]
        lines = [_n(e, "body", pt, tw, 1.2) for e, tw in zip(exs, tws)]
        if max(lines) <= (5 if force and pt == 13 else 3):
            th = max(_h(e, "body", pt, tw, 1.2) for e, tw in zip(exs, tws))
            pos = [(sum(colws[:j]) + cg * j, 0.0, tws[j]) for j in range(k)]
            rh = [_h(e, "body", pt, room - 0.26, 1.2) for e in exs]
            stacked = sum(rh) + 0.1 * (k - 1)
            if k > 1 and max(lines) > 1 and max(n_ for n_ in (_n(e, "body", pt, room - 0.26, 1.2) for e in exs)) == 1 \
                    and stacked <= th + 0.12:
                th = stacked
                pos = [(0.0, sum(rh[:j]) + 0.1 * j, room - 0.26) for j in range(k)]
            return {"pt": pt, "lab_w": lab_w, "pos": pos, "cg": cg, "th": th, "h": max(0.28 + th + 0.28, 0.82)}
    return None


def _sentence_plan(spec: dict, force: bool = False):
    r = _rule(spec)
    if not all(k in r for k in ("who", "what", "then")):
        return None
    keys = [k for k in _RULE_ORDER if k in r]
    exs = _examples(spec)[:3]
    ex = _examples_plan(exs, spec, CW, force) if exs else None
    if exs and ex is None:
        return None
    ex_h = (0.5 + ex["h"]) if ex else 0.0
    best = None
    for pt in _SENT_PT:
        units = []
        for k in keys:
            jw = _w1(_label(spec, "j_" + k), "headline", pt) + 0.04
            cw_ = max(_w1(r[k], "headline", pt), _caps_w(_label(spec, k), 10.5, 1.4)) + 2 * CHIP_PX
            units.append((jw, cw_))
        widths = [jw + JOIN_GAP + cw_ for jw, cw_ in units]
        if max(widths) > CW:
            continue
        n_u = len(units)
        for alone in (True, False):                   # the action on a line of its own reads best; size comes first
            for nl in (1, 2, 3):
                cands = []
                for cut in _splits(n_u, nl) if nl <= n_u else []:
                    if alone and nl > 1 and cut[-1] != 1:
                        continue
                    lines, i = [], 0
                    for c_ in cut:
                        lines.append(list(range(i, i + c_)))
                        i += c_
                    lw = [sum(widths[j] for j in ln) + UNIT_GAP * (len(ln) - 1) for ln in lines]
                    if max(lw) <= CW:
                        cands.append((max(lw), lines, lw))
                if cands:
                    mw, lines, lw = min(cands, key=lambda t: t[0])
                    ch = _chip_h(pt)
                    total = nl * ch + (nl - 1) * LINE_GAP + ex_h
                    if total <= ROOM or (force and pt == _SENT_PT[-1]):
                        best = {"pt": pt, "keys": keys, "r": r, "units": units, "lines": lines, "lw": lw, "ch": ch,
                                "nl": nl, "block": nl * ch + (nl - 1) * LINE_GAP, "ex": ex, "exs": exs, "total": total}
                    break
            if best:
                break
        if best:
            break
    return best


@kind("policy_rule", group="diagram",
      purpose="One access or security rule, read out as a sentence: who, using what, from where and when, then what happens.",
      use_when="A policy design, a proof of concept or a training deck that explains a single rule. `rule` holds `who`, "
               "`what` (the application or traffic), `then` (the action) and optionally `where` and `when`; "
               "`examples` (1-3) are short lines of traffic the rule matches. `variant: blocks` sets the parts on a rail "
               "that runs into the action.",
      required=["headline", "rule"], optional=["examples", "kicker", "source", "labels"],
      limits={"part_words": 3, "action_words": 3, "examples": [0, 3], "example_words": 10},
      motion="The sentence builds part by part in reading order; the action lands lit on its own beat (a click in click "
             "mode) and breathes; the matching traffic follows.",
      original="sentence", fits=lambda s: _sentence_plan(s) is not None, signature={"rule"},
      aliases=("firewall_rule", "access_rule"))
def policy_rule(spec: dict, ctx: Ctx):
    """The rule set as one large sentence, each part a labelled chip joined by plain words and the action a lit chip on its
    own line, the traffic it matches in a strip under it. Suits a slide that has to make one rule plain."""
    rec = ctx.deck.add("policy_rule", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    exs_all = _examples(spec)
    if len(exs_all) > 3:
        clamp_items(exs_all, 0, 3, ctx, "policy_rule.examples")
    p = _sentence_plan(spec)
    if p is None:
        r = _rule(spec)
        if not all(k in r for k in ("who", "what", "then")):
            ctx.warnings.append(f"slide {ctx.slide_no}: policy_rule needs `rule.who`, `rule.what` and `rule.then`")
            source_line(rec, spec.get("source"))
            return rec
        ctx.warnings.append(f"slide {ctx.slide_no}: this rule is longer than the sentence holds (parts of 3 words, the "
                            "action in 3, examples in 10); it is set as small as it goes - shorten it")
        p = _sentence_plan(spec, force=True)
        if p is None:
            source_line(rec, spec.get("source"))
            return rec
    lit = _lit(c)
    pt, ch = p["pt"], p["ch"]
    y0 = TOP + (ROOM - p["total"]) * LIFT
    lh = _lh("headline", pt, 1.0)
    built = []
    action = None
    for li, line in enumerate(p["lines"]):
        y = y0 + li * (ch + LINE_GAP)
        x = L
        for j in line:
            key = p["keys"][j]
            jw, cw_ = p["units"][j]
            vy = y + CHIP_TOP + CHIP_LAB + CHIP_GAP
            join = c.text(x, vy - 0.02, jw + 0.06, lh + 0.06, _label(spec, "j_" + key), name=f"Rule {key.title()} Join",
                          size=pt, font_role="headline", color=c.s["text_secondary"], max_lines=1, fit=False,
                          autofit=False, balance=False, line_spacing=1.0)
            cx_ = x + jw + JOIN_GAP
            is_action = key == "then"
            chip = feature_panel(c, cx_, y, cw_, ch, name="Rule Action") if is_action else \
                c.panel(cx_, y, cw_, ch, name=f"Rule {key.title()}")
            on = {"container": chip.id}
            lab = _caps(c, cx_ + CHIP_PX, y + CHIP_TOP, cw_ - 2 * CHIP_PX, _label(spec, key), name=f"Rule {key.title()} Label",
                        size=10.5, h=CHIP_LAB, color=WHITE if is_action else _caption(c, chip.fill), **on)
            val = c.text(cx_ + CHIP_PX - 0.02, vy - 0.02, cw_ - 2 * CHIP_PX + 0.08, lh + 0.06, p["r"][key],
                         name=f"Rule {key.title()} Value", size=pt, font_role="headline", max_lines=1, fit=False,
                         autofit=False, balance=False, line_spacing=1.0, color=WHITE if is_action else c.s["text"], **on)
            built.append((join, chip, lab, val, is_action))
            if is_action:
                action = chip
            x = cx_ + cw_ + UNIT_GAP

    # ---- the traffic it matches
    ex_els = []
    if p["ex"]:
        e = p["ex"]
        ey = y0 + p["block"] + 0.5
        strip = c.panel(L, ey, CW, e["h"], name="Matches")
        on = {"container": strip.id}
        lab = _caps(c, L + 0.3, ey + 0.28, e["lab_w"], _label(spec, "matches"), name="Matches Label", size=11,
                    color=c.accent_text if c.dark else _caption(c, strip.fill), h=0.26, anchor="t", **on)
        ex_els.append(strip)
        ex_els.append(lab)
        x0 = L + 0.3 + e["lab_w"] + 0.3
        for k, t in enumerate(p["exs"]):
            ox, oy, tw_ = e["pos"][k]
            x, y_ = x0 + ox, ey + 0.28 + oy
            mark = _dot(c, x + 0.06, y_ + _lh("body", e["pt"], 1.2) / 2 + 0.01, 0.11, name=f"Match {k + 1} Mark",
                        color=lit, container=strip.id)
            tx = c.text(x + 0.26, y_, tw_, _h(t, "body", e["pt"], tw_, 1.2) + 0.05, t, name=f"Match {k + 1} Text",
                        size=e["pt"], min_size=e["pt"], line_spacing=1.2, max_lines=3, color=c.s["text_secondary"], **on)
            ex_els.extend([mark, tx])

    # ---- motion: the sentence in reading order, the action on its own beat, then the traffic it matches
    first = True
    for join, chip, lab, val, is_action in built:
        if is_action:
            m.add(join, "fade", m.step, dur=300)
            m.add(chip, "zoom_fade", "with", delay=160, dur=560, scale_from=0.9, level="subtle")
            m.add(lab, "fade", "with", delay=380, dur=300)
            m.add(val, "fade", "with", delay=420, dur=380, level="subtle")
            continue
        m.add(join, "fade", "after" if first else "with", delay=0 if first else 200, dur=320)
        m.add(chip, "float_up", "with", delay=120, dur=480, offset=0.02, level="subtle")
        m.add(lab, "fade", "with", delay=260, dur=300)
        m.add(val, "fade", "with", delay=300, dur=360, level="subtle")
        first = False
    m.stagger(ex_els, "fade", first="after", gap=70, dur=320)
    if action is not None:
        living.halo(c, m, action, color=lit, prst="roundRect", adj=_adj(c, action.w, action.h), pad=0.06, delay=1200,
                    period=3600)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ policy_rule: blocks
_BLOCK_TIERS = ((32, 44), (30, 40), (28, 36), (26, 34), (24, 32), (22, 30), (20, 28), (19, 26), (18, 24), (17, 22), (16, 20))   # part value, action
PLATE_W = 3.4
STEM = 0.4                          # from a block's foot to its station on the rail


def _blocks_plan(spec: dict):
    r = _rule(spec)
    if not all(k in r for k in ("who", "what", "then")):
        return None
    exs = _examples(spec)
    if len(exs) > 3:
        return None
    keys = [k for k in ("who", "what", "where", "when") if k in r]
    nb = len(keys)
    left_w = CW - PLATE_W - 0.55
    bgap = 0.3
    bw = (left_w - bgap * (nb - 1)) / nb
    bp = 0.24
    for vpt, apt in _BLOCK_TIERS:
        if any(_n(r[k], "headline", vpt, bw - 2 * bp, 1.04) > 3 for k in keys):
            continue
        if _n(r["then"], "headline", apt, PLATE_W - 0.64, 1.02) > 3:
            continue
        if any(_caps_w(_label(spec, k), 10.5, 1.4) > bw - 2 * bp for k in keys):
            continue
        vh = max(_h(r[k], "headline", vpt, bw - 2 * bp, 1.04) for k in keys)
        ah = _h(r["then"], "headline", apt, PLATE_W - 0.64, 1.02)
        bh = 0.2 + 0.24 + 0.1 + vh + 0.24
        ex_pt, ex_rows = EX_PT, []
        if exs:
            for ex_pt in (EX_PT, 14):
                ex_rows = [_h(e, "body", ex_pt, left_w - 0.3, 1.2) for e in exs]
                if all(_n(e, "body", ex_pt, left_w - 0.3, 1.2) <= 2 for e in exs):
                    break
            else:
                continue
        ex_h = (0.44 + 0.28 + sum(ex_rows) + 0.12 * (len(exs) - 1)) if exs else 0.0
        below = STEM + (ex_h if exs else 0.36)
        total = bh + below
        plate_h = max(total, 0.2 + 0.26 + 0.12 + ah + 0.3)
        if max(total, plate_h) <= ROOM:
            return {"r": r, "keys": keys, "nb": nb, "bw": bw, "bgap": bgap, "bp": bp, "left_w": left_w, "vpt": vpt,
                    "apt": apt, "vh": vh, "ah": ah, "bh": bh, "exs": exs, "ex_pt": ex_pt, "ex_rows": ex_rows,
                    "ex_h": ex_h, "total": max(total, plate_h), "plate_h": plate_h}
    return None


@form("policy_rule", "blocks", original="sentence", fits=lambda s: _blocks_plan(s) is not None)
def policy_rule_blocks(spec: dict, ctx: Ctx):
    """The rule's conditions as blocks on a rail that runs into the lit action plate, light travelling the rail as a match
    would, the traffic it matches listed under it. Suits a rule read as a pipeline of checks."""
    p = _blocks_plan(spec)
    if p is None:
        return hand_back("policy_rule", spec, ctx, "policy_rule 'blocks' holds conditions of up to three lines and at most "
                         "three examples of up to two lines; drawn as the sentence")
    rec = ctx.deck.add("policy_rule", "Title Only")
    rec.meta["variant"] = "blocks"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    r, keys, bw, bgap, bp = p["r"], p["keys"], p["bw"], p["bgap"], p["bp"]
    y0 = TOP + (ROOM - p["total"]) * LIFT
    bh = p["bh"]
    ry = y0 + bh + STEM                                  # the rail
    px_ = R - PLATE_W

    blocks = []
    for i, k in enumerate(keys):
        x = L + i * (bw + bgap)
        card = c.panel(x, y0, bw, bh, name=f"Rule {k.title()}")
        on = {"container": card.id}
        lab = _caps(c, x + bp, y0 + 0.2, bw - 2 * bp, _label(spec, k), name=f"Rule {k.title()} Label", size=10.5,
                    color=_caption(c, card.fill), h=0.24, **on)
        val = c.text(x + bp, y0 + 0.2 + 0.24 + 0.1, bw - 2 * bp, p["vh"] + 0.05, r[k], name=f"Rule {k.title()} Value",
                     size=p["vpt"], min_size=p["vpt"], font_role="headline", line_spacing=1.04, max_lines=3, **on)
        cxb = x + bw / 2
        stem = living.link(c, living.Path.line((cxb, y0 + bh + 0.03), (cxb, ry - 0.1)), name=f"Rule {k.title()} Stem",
                           color=c.s["text_muted"], width=1.2, lit=False, tail=None)
        station = _dot(c, cxb, ry, 0.18, name=f"Rule {k.title()} Station", color=lit)
        blocks.append((card, lab, val, stem, station))

    plate = feature_panel(c, px_, y0, PLATE_W, p["plate_h"], name="Rule Action")
    on = {"container": plate.id}
    inner = 0.26 + 0.12 + p["ah"]
    ay = y0 + (p["plate_h"] - inner) / 2
    alab = _caps(c, px_ + 0.32, ay, PLATE_W - 0.64, _label(spec, "then"), name="Rule Action Label", size=11, color=WHITE,
                 h=0.26, **on)
    aval = c.text(px_ + 0.32, ay + 0.38, PLATE_W - 0.64, p["ah"] + 0.05, r["then"], name="Rule Action Value", size=p["apt"],
                  min_size=p["apt"], font_role="headline", line_spacing=1.02, max_lines=3, color=WHITE, **on)
    x_first = L + bw / 2
    rail_path = living.Path.line((x_first + 0.12, ry), (px_ - 0.06, ry))
    segs = []
    xs = [L + i * (bw + bgap) + bw / 2 for i in range(len(keys))] + [px_ - 0.06]
    for i in range(len(keys)):
        a, b_ = xs[i] + 0.13, xs[i + 1] - (0.13 if i + 1 < len(keys) else 0.0)
        segs.append(living.link(c, living.Path.line((a, ry), (b_, ry)), name=f"Rail {i + 1}", color=lit, width=2.0,
                                tail="triangle" if i + 1 == len(keys) else None))

    ex_els = []
    if p["exs"]:
        ey = ry + 0.44
        lab = _caps(c, L, ey, 3.0, _label(spec, "matches"), name="Matches Label", size=11, color=c.accent_text, h=0.26)
        ex_els.append(lab)
        y = ey + 0.28 + 0.06
        for k, (t, h) in enumerate(zip(p["exs"], p["ex_rows"])):
            mark = _dot(c, L + 0.07, y + _lh("body", p["ex_pt"], 1.2) / 2 + 0.01, 0.11, name=f"Match {k + 1} Mark", color=lit)
            tx = c.text(L + 0.3, y, p["left_w"] - 0.3, h + 0.05, t, name=f"Match {k + 1} Text", size=p["ex_pt"],
                        min_size=p["ex_pt"], line_spacing=1.2, max_lines=2, color=c.s["text_secondary"])
            ex_els.extend([mark, tx])
            y += h + 0.12

    # ---- motion: the conditions left to right, the rail drawing through them into the action, then the traffic
    for i, (card, lab, val, stem, station) in enumerate(blocks):
        d = i * 140
        m.add(card, "float_up", "after" if i == 0 else "with", delay=d, dur=500, offset=0.02, level="subtle")
        m.add(lab, "fade", "with", delay=d + 120, dur=300)
        m.add(val, "fade", "with", delay=d + 160, dur=360, level="subtle")
        m.add(stem, "wipe", "with", direction="top", delay=d + 260, dur=240)
        m.add(station, "zoom_fade", "with", delay=d + 380, dur=300, scale_from=0.4)
    for i, seg in enumerate(segs):
        m.add(seg, "wipe", m.step if i == 0 else "after", direction="left", dur=260, level="subtle")
    m.add(plate, "zoom_fade", "with", delay=120, dur=560, scale_from=0.94, level="subtle")
    m.add(alab, "fade", "with", delay=340, dur=300)
    m.add(aval, "fade", "with", delay=400, dur=380, level="subtle")
    m.stagger(ex_els, "fade", first="after", gap=80, dur=320)
    avoid = [_box(b[4], 0.05) for b in blocks]
    living.packets(c, m, rail_path, name="Rule Light", size=0.12, tail=2, speed=1.8, rest=1400, delay=900, t0=0.5,
                   avoid=avoid)
    living.halo(c, m, plate, color=lit, prst="roundRect", adj=_adj(c, plate.w, plate.h), pad=0.06, delay=1400, period=3800)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== incident
_STATE_WORDS = {
    "detect": ("detect", "detected", "detection", "alert", "alerted", "identified", "spotted"),
    "contain": ("contain", "contained", "containment", "isolated", "isolate", "blocked", "stopped"),
    "recover": ("recover", "recovered", "recovery", "restored", "resolved", "closed", "back"),
}
_PHASE_OF = {"detect": "to_detect", "contain": "to_contain", "recover": "to_recover"}
_WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _state(v) -> str:
    v = str(v or "").strip().lower()
    for k, words in _STATE_WORDS.items():
        if v in words:
            return k
    return ""


def _entries(spec: dict) -> list[dict]:
    out = []
    for e in spec.get("entries") or []:
        if not isinstance(e, dict):
            continue
        t, title = str(e.get("time") or "").strip(), str(e.get("title") or "").strip()
        if t and title:
            out.append({"time": t, "title": title, "text": str(e.get("text") or "").strip(), "state": _state(e.get("state"))})
    return out


def _clock(t: str):
    """Minutes for one time stamp, and whether it named its day: (minutes, dated) or None. Reads 09:40, 9.40 pm,
    Day 2 09:40, D2 09:40, Tue 09:40, 2026-03-04 09:40 and relative stamps such as T+15m, +1h 20m or T+2d."""
    s_ = t.strip().lower()
    bare = re.fullmatch(r"t?\s*\+\s*(\d+)", s_)
    if bare:
        return int(bare.group(1)), True
    rel = re.fullmatch(r"t?\s*\+\s*(?:(\d+)\s*d(?:ays?)?)?\s*(?:(\d+)\s*h(?:ours?|rs?)?)?\s*(?:(\d+)\s*m(?:in(?:utes?)?)?)?", s_)
    if rel and any(rel.groups()):
        d, h, mi = (int(x or 0) for x in rel.groups())
        return d * 1440 + h * 60 + mi, True
    base, dated = 0, False
    iso = re.match(r"(\d{4})-(\d{2})-(\d{2})[\s,t]*", s_)
    if iso:
        import datetime as _dt
        try:
            base = _dt.date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3))).toordinal() * 1440
        except ValueError:
            return None
        s_, dated = s_[iso.end():], True
    else:
        day = re.match(r"(?:day|d)\s*(\d+)[\s,·-]*", s_)
        wd = re.match(r"(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?[\s,·-]*", s_)
        if day:
            base, s_, dated = int(day.group(1)) * 1440, s_[day.end():], True
        elif wd:
            base, s_, dated = _WEEKDAYS.index(wd.group(1)) * 1440, s_[wd.end():], "weekday"
    tm = re.fullmatch(r"(\d{1,2})[:.h](\d{2})\s*(am|pm)?", s_.strip())
    if not tm:
        return (base, dated) if dated and not s_.strip() else None
    h, mi = int(tm.group(1)), int(tm.group(2))
    if tm.group(3) == "pm" and h < 12:
        h += 12
    if tm.group(3) == "am" and h == 12:
        h = 0
    if h > 23 or mi > 59:
        return None
    return base + h * 60 + mi, dated


def _minutes(entries: list[dict]):
    """Each entry's time in minutes from the first, in order (a clock that runs past midnight rolls on to the next
    day, a weekday that comes round again to the next week), or None when a stamp cannot be read."""
    out, prev = [], None
    for e in entries:
        got = _clock(e["time"])
        if got is None:
            return None
        v, dated = got
        if prev is not None and v < prev:
            if dated is True:
                return None                         # a dated stamp that runs backwards: the order is not time order
            step = 7 * 1440 if dated == "weekday" else 1440
            while v < prev:
                v += step
        out.append(v)
        prev = v
    return [v - out[0] for v in out]


def _dur(spec: dict, mins: float) -> str:
    mins = int(round(mins))
    u_m, u_h, u_d, u_ds = (_label(spec, k) for k in ("u_min", "u_h", "u_day", "u_days"))
    if mins < 60:
        return f"{mins} {u_m}"
    if mins < 1440:
        h, mi = divmod(mins, 60)
        return f"{h} {u_h}" + (f" {mi} {u_m}" if mi else "")
    d, rem = divmod(mins, 1440)
    h = rem // 60
    return f"{d} {u_d if d == 1 else u_ds}" + (f" {h} {u_h}" if h else "")


def _phases(entries: list[dict]) -> list[tuple]:
    """The spans between the state changes: (from entry, to entry, phase), from the first entry to the first detection,
    on to containment, on to recovery (whichever of them the log names, each at its first mention)."""
    marks, seen = [], set()
    for i, e in enumerate(entries):
        if e["state"] and e["state"] not in seen:
            seen.add(e["state"])
            marks.append((i, e["state"]))
    marks.sort()
    out, a = [], 0
    for i, st in marks:
        if i > a:
            out.append((a, i, _PHASE_OF[st]))
        a = max(a, i)
    return out


def _phase_colour(c, ph: str | None) -> str:
    return {"to_detect": c.s["risk"], "to_contain": _lit(c)}.get(ph or "", c.s["text_muted"])


def _segment_phases(entries: list[dict], phases: list[tuple]) -> list:
    """The phase each stretch of the rail (entry i to i + 1) belongs to; None after the last state change."""
    seg = [None] * max(0, len(entries) - 1)
    for a, b_, ph in phases:
        for i in range(a, b_):
            seg[i] = ph
    return seg


def _marker(c, cx: float, cy: float, state: str, colour: str, *, name: str, lit: str) -> list:
    """An entry on the rail: a small dot in the colour of its stretch; a state change a larger mark in Cato light,
    told by shape as well as word: an open Ring when the attack is detected, a half Ring when it is contained, a full
    disc when the service is back."""
    if state == "detect":
        return [c.ring(cx, cy, 0.3, name=f"{name} Mark", color=lit, thickness=0.16, role="diagram")[0]]
    if state == "contain":
        return _half_ring(c, cx, cy, 0.3, name=f"{name} Mark", color=lit)
    if state == "recover":
        return [_dot(c, cx, cy, 0.3, name=f"{name} Mark", color=lit)]
    return [_dot(c, cx, cy, 0.15, name=f"{name} Mark", color=colour, glow=False)]


# ------------------------------------------------------------------ incident: log
_LOG_TIERS = ((24, 17, 22), (22, 16, 20), (20, 15, 18), (19, 14.5, 17), (18, 14, 16), (17, 13.5, 15.5), (16, 13, 15), (15, 12.5, 14), (14, 12, 13),
              (13, 11, 12.5), (12, 10.5, 11.5))                       # title, text, time
RULER_W = 2.5
ROW_GAP_MIN, ROW_GAP_MAX = 0.2, 0.62


def _log_plan(spec: dict, entries: list[dict]):
    n = len(entries)
    if not 1 <= n:
        return None
    mins = _minutes(entries)
    phases = _phases(entries) if mins is not None else []
    phases = [(a, b_, ph) for a, b_, ph in phases if mins[b_] > mins[a]] if phases else []
    ruler = bool(phases)
    states = any(e["state"] for e in entries)
    plan = None
    for tpt, xpt, mpt in _LOG_TIERS:
        time_w = max(_w1(e["time"], "body_semibold", mpt) for e in entries)
        if states:
            time_w = max(time_w, max(_caps_w(_label(spec, e["state"]), 10.5, 1.2) for e in entries if e["state"]))
        time_w = min(time_w + 0.04, 2.4)
        rail_x = L + time_w + 0.34
        ex = rail_x + 0.38
        ew = (R - RULER_W - 0.45 if ruler else R) - ex
        for mode in ("stack", "side"):
            if mode == "side":
                tw_ = min(max(_w1(e["title"], "body_semibold", tpt) for e in entries) + 0.1, ew * 0.42)
                xw = ew - tw_ - 0.3
                if xw < 1.6:
                    continue
            rows, ok = [], True
            for e in entries:
                th_lines = _n(e["title"], "body_semibold", tpt, ew if mode == "stack" else tw_, 1.1)
                th = _h(e["title"], "body_semibold", tpt, ew if mode == "stack" else tw_, 1.1)
                xh = _h(e["text"], "body", xpt, ew if mode == "stack" else xw, 1.18) if e["text"] else 0.0
                xl = _n(e["text"], "body", xpt, ew if mode == "stack" else xw, 1.18) if e["text"] else 0
                ok = ok and th_lines <= 2 and xl <= (3 if mode == "stack" else 2) and \
                    _n(e["time"], "body_semibold", mpt, time_w + 0.1) <= 1
                body = th + (0.05 + xh if (e["text"] and mode == "stack") else 0.0)
                if mode == "side":
                    body = max(th, xh)
                left = _lh("body_semibold", mpt, 1.0) + (0.27 if e["state"] else 0.0)
                rows.append(max(body, left))
            used = sum(rows)
            gap = min(ROW_GAP_MAX + (0.2 if n <= 4 else 0.0), (ROOM - used) / (n - 1)) if n > 1 else 0.0
            ok = ok and gap >= ROW_GAP_MIN
            cand = {"tpt": tpt, "xpt": xpt, "mpt": mpt, "time_w": time_w, "rail_x": rail_x, "ex": ex, "ew": ew,
                    "mode": mode, "rows": rows, "gap": max(gap, 0.12), "ruler": ruler, "phases": phases, "mins": mins,
                    "tight": not ok}
            if mode == "side":
                # the notes column only as wide as its longest note, the ruler drawn in beside it and the whole log
                # centred, so short notes on a few rows leave no wide hole before the ruler
                nw = max((min(xw, _w1(e["text"], "body", xpt) + 0.1) for e in entries if e["text"]), default=xw)
                cand.update({"tw": tw_, "xw": xw, "dx": (xw - nw) / 2 if ruler else 0.0})
            if ok:
                return cand
            plan = cand
    return plan


@kind("incident", group="narrative",
      purpose="How an incident unfolded, entry by entry, and how long it took to detect, contain and recover.",
      use_when="An incident review, a post-mortem or a readout of a proof of concept. 3-8 `entries` in time order, "
               "each a `time` (09:40, Day 2 09:40, Tue 09:40, 2026-03-04 09:40 or T+15m), a `title`, optional `text` "
               "and an optional `state` (detect, contain or recover) on the entries where the incident changed state. "
               "`variant: clock` lays the entries on a time axis with the spans bracketed.",
      required=["headline", "entries"], optional=["kicker", "source", "labels"],
      limits={"entries": [3, 8], "title_words": 6, "text_words": 14},
      motion="The log writes itself top to bottom, the rail drawing down with it; the time to detect, contain and "
             "recover lands on its own beat (a click in click mode). A comet runs the rail.",
      original="log", fits=lambda s: 3 <= len(_entries(s)) <= 8 and not (_log_plan(s, _entries(s)) or {"tight": True})["tight"],
      signature={"entries"}, aliases=("incident_timeline", "postmortem"))
def incident(spec: dict, ctx: Ctx):
    """A time-stamped log down a rail that runs red until the attack is detected and lit while it is contained, each state
    change marked on it by shape and word, with the time to detect, contain and recover beside it. Suits an incident
    told in order, with its numbers."""
    entries = clamp_items(_entries(spec), 3, 8, ctx, "incident.entries")
    rec = ctx.deck.add("incident", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _log_plan(spec, entries) if entries else None
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: this log is longer than the slide holds (titles of 6 words, text of "
                            "14); it is set as small as it goes - shorten the entries or split the log")
    lit = _lit(c)
    n = len(entries)
    rows, gap = p["rows"], p["gap"]
    total = sum(rows) + gap * (n - 1)
    y0 = TOP + max(0.0, ROOM - total) * LIFT
    ys, y = [], y0
    for h in rows:
        ys.append(y)
        y += h + gap
    seg = _segment_phases(entries, p["phases"])
    dx = p.get("dx", 0.0)                                # the log's shift right when it stands centred
    rx = p["rail_x"] + dx
    cy = [ys[i] + _lh("body_semibold", max(p["tpt"], p["mpt"]), 1.0) / 2 + 0.01 for i in range(n)]
    states = any(e["state"] for e in entries)
    slack = 1 if p["tight"] else 0

    # ---- the rail, coloured by what was going on: red while the attacker was unseen, lit while being contained
    rails = []
    for i in range(n - 1):
        ph = seg[i]
        if not states:
            col, on_ = lit, True
        else:
            col, on_ = _phase_colour(c, ph), ph in ("to_detect", "to_contain")
        r0 = 0.17 if entries[i]["state"] else 0.1
        r1 = 0.17 if entries[i + 1]["state"] else 0.1
        rails.append(living.link(c, living.Path.line((rx, cy[i] + r0), (rx, cy[i + 1] - r1)), name=f"Rail {i + 1}",
                                 color=col, width=2.0 if on_ else 1.4, lit=on_, tail=None,
                                 alpha=None if on_ else 80))
    rows_els = []
    for i, e in enumerate(entries):
        ph = seg[i] if i < n - 1 else (seg[i - 1] if i else None)
        if e["state"]:
            ph = None
        col = (lit if not states else _phase_colour(c, ph))
        marks = _marker(c, rx, cy[i], e["state"], col, name=f"Entry {i + 1}", lit=lit)
        tm = _cell(c, L + dx, cy[i] - _lh("body_semibold", p["mpt"], 1.0) / 2 - 0.02, p["time_w"], _lh("body_semibold", p["mpt"], 1.0) + 0.04,
                   e["time"], name=f"Entry {i + 1} Time", size=p["mpt"], font_role="body_semibold", align="r", anchor="ctr",
                   max_lines=1, fit=False, autofit=False, balance=False, color=c.s["text"])
        st = _caps(c, L + dx, cy[i] + _lh("body_semibold", p["mpt"], 1.0) / 2 + 0.03, p["time_w"], _label(spec, e["state"]),
                   name=f"Entry {i + 1} State", color=c.accent_text, size=10.5, spacing=1.2, align="r", h=0.24) \
            if e["state"] else None
        tw_ = p["ew"] if p["mode"] == "stack" else p["tw"]
        ty = cy[i] - _lh("body_semibold", p["tpt"], 1.1) / 2 - 0.02
        th = _h(e["title"], "body_semibold", p["tpt"], tw_, 1.1)
        title = c.text(p["ex"] + dx, ty, tw_, th + 0.05, e["title"], name=f"Entry {i + 1} Title", size=p["tpt"],
                       min_size=min(p["tpt"], 10.5), font_role="body_semibold", line_spacing=1.1, max_lines=2 + slack,
                       color=c.s["text"])
        text = None
        if e["text"]:
            if p["mode"] == "stack":
                xh = _h(e["text"], "body", p["xpt"], p["ew"], 1.18)
                text = c.text(p["ex"], ty + th + 0.05, p["ew"], xh + 0.05, e["text"], name=f"Entry {i + 1} Text",
                              size=p["xpt"], min_size=10.5, line_spacing=1.18, max_lines=3 + slack, color=c.s["text_secondary"])
            else:
                xx = p["ex"] + dx + p["tw"] + 0.3
                nw_ = p["xw"] - 2 * dx                     # the notes column, as narrow as its longest note
                xh = _h(e["text"], "body", p["xpt"], nw_, 1.18)
                text = c.text(xx, cy[i] - _lh("body", p["xpt"], 1.18) / 2 - 0.02, nw_, xh + 0.05, e["text"],
                              name=f"Entry {i + 1} Text", size=p["xpt"], min_size=10.5, line_spacing=1.18,
                              max_lines=2 + slack, color=c.s["text_secondary"])
        rows_els.append((marks, tm, st, title, text))

    # ---- the ruler: one bracket per span, its length in large type beside it
    ruler = []
    if p["ruler"]:
        rlx = R - RULER_W - dx
        dpt = 26 if n <= 5 else 22
        blocks = []
        for a, b_, ph in p["phases"]:
            ya, yb = cy[a] + 0.05, cy[b_] - 0.05
            blocks.append([(ya + yb) / 2, ya, yb, ph, _dur(spec, p["mins"][b_] - p["mins"][a])])
        bh = _lh("headline", dpt, 1.0) + 0.04 + 0.24
        cen = [b_[0] for b_ in blocks]
        for k in range(1, len(cen)):                       # keep the figures apart where the spans are short
            cen[k] = max(cen[k], cen[k - 1] + bh + 0.14)
        over = cen[-1] + bh / 2 - (y0 + total)
        if over > 0:
            cen = [v - over for v in cen]
            for k in range(len(cen) - 2, -1, -1):
                cen[k] = min(cen[k], cen[k + 1] - bh - 0.14)
        for k, (mid, ya, yb, ph, dur) in enumerate(blocks):
            col = _phase_colour(c, ph)
            on_ = ph != "to_recover"
            path = living.Path.polyline([(rlx, ya), (rlx + 0.16, ya), (rlx + 0.16, yb), (rlx, yb)])
            br = living.link(c, path, name=f"Span {k + 1} Bracket", color=col, width=1.8 if on_ else 1.3, lit=on_, tail=None)
            ty = cen[k] - bh / 2
            fig = c.text(rlx + 0.42, ty - 0.03, RULER_W - 0.42, _lh("headline", dpt, 1.0) + 0.08, dur,
                         name=f"Span {k + 1} Figure", size=dpt, font_role="headline", max_lines=1, fit=False, autofit=False,
                         balance=False, line_spacing=1.0, color=c.s["text"])
            cap = _caps(c, rlx + 0.42, ty + _lh("headline", dpt, 1.0) + 0.04, RULER_W - 0.42, _label(spec, ph),
                        name=f"Span {k + 1} Caption", color=_caption(c), size=10.5, spacing=1.2, h=0.24)
            ruler.append((br, fig, cap))

    # ---- motion: the log writes itself top to bottom, the rail drawing with it; the spans land on their own beat
    for i, (marks, tm, st, title, text) in enumerate(rows_els):
        trig = "after" if i == 0 else "with"
        d = i * 260
        m.add(marks[0], "zoom_fade", trig, delay=d, dur=320, scale_from=0.4, level="subtle")
        for extra in marks[1:]:
            m.add(extra, "fade", "with", delay=d + 120, dur=260)
        m.add(tm, "fade", "with", delay=d + 60, dur=320)
        m.add(st, "fade", "with", delay=d + 140, dur=300)
        m.add(title, "float_up", "with", delay=d + 80, dur=420, offset=0.02, level="subtle")
        m.add(text, "fade", "with", delay=d + 180, dur=380)
        if i < len(rails):
            m.add(rails[i], "wipe", "with", direction="top", delay=d + 160, dur=240)
    for k, (br, fig, cap) in enumerate(ruler):
        m.add(br, "wipe", m.step if k == 0 else "with", direction="top", delay=k * 260, dur=360, level="subtle")
        m.add(fig, "fade", "with", delay=k * 260 + 200, dur=380, level="subtle")
        m.add(cap, "fade", "with", delay=k * 260 + 260, dur=320)
    run = living.Path.line((rx, cy[0]), (rx, cy[-1]))
    if run.length() >= 1.0:
        avoid = [_box(r_[0][0], 0.05) for r_ in rows_els]
        living.packets(c, m, run, name="Log Light", size=0.11, tail=2, speed=0.9, rest=1800, delay=1000, t0=0.5,
                       avoid=avoid)
    if ruler:
        last = [r_ for r_ in rows_els if r_[0] and entries[rows_els.index(r_)]["state"]]
        if last:
            living.halo(c, m, last[-1][0][0], color=lit, prst="ellipse", pad=0.05, delay=1400, period=3200)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ incident: clock
_CLOCK_TIERS = ((18, 14.5, 28), (17, 14, 26), (16, 13.5, 24), (15, 13, 22), (14, 12.5, 20), (13.5, 12, 19))
LEAD = 0.72                         # from the axis down to the row of flags: the leaders fan out over it
TURN = 0.32                         # from the axis down to where the first leader turns across


def _place(raw: list[float], x0: float, x1: float, dmin: float):
    """Positions for the markers along x0..x1: as near to proportional to time as a minimum spacing allows."""
    gaps = [b_ - a for a, b_ in zip(raw, raw[1:])]
    span = x1 - x0
    if dmin * len(gaps) > span:
        return None
    lo, hi = 0.0, span / max(1e-6, sum(gaps)) if sum(gaps) > 0 else 0.0
    if sum(gaps) <= 0:
        return [x0 + span * i / max(1, len(gaps)) for i in range(len(raw))]
    for _ in range(60):                                  # the scale at which the stretched gaps fill the span
        mid = (lo + hi) / 2
        tot = sum(max(dmin, g * mid) for g in gaps)
        lo, hi = (mid, hi) if tot < span else (lo, mid)
    xs, x = [x0], x0
    for g in gaps:
        x += max(dmin, g * lo)
        xs.append(x)
    k = span / max(1e-6, xs[-1] - x0)
    return [x0 + (v - x0) * k for v in xs]


def _clock_plan(spec: dict):
    entries = _entries(spec)
    n = len(entries)
    if not 3 <= n <= 8 or n != len(spec.get("entries") or []):
        return None
    texts = [bool(e["text"]) for e in entries]
    if any(texts) != all(texts):
        return None
    mins = _minutes(entries)
    if mins is None or mins[-1] <= 0:
        return None
    phases = [(a, b_, ph) for a, b_, ph in _phases(entries) if mins[b_] > mins[a]]
    if not phases:
        return None
    xs = _place(mins, L + 0.15, R - 0.15, 0.36)
    if xs is None:
        return None
    gap = 0.26
    sw = (CW + gap) / n - gap                            # one flag per slot, the slots evenly across the frame
    tw = sw - 0.16
    for tpt, xpt, dpt in _CLOCK_TIERS:
        if any(_n(e["title"], "body_semibold", tpt, tw, 1.08) > 2 for e in entries) or \
                any(_n(e["text"], "body", xpt, tw, 1.16) > 3 for e in entries if e["text"]):
            continue
        if any(max(_caps_w(e["time"], 11, 1.0), _caps_w(_label(spec, e["state"]), 10.5, 1.0) if e["state"] else 0) > tw
               for e in entries):
            continue
        # the time and the state word share a line where they fit, else the state word goes under the time
        heads = [0.3 if not e["state"] or _caps_w(e["time"], 11, 1.0) + 0.14 +
                 _caps_w(_label(spec, e["state"]), 10.5, 1.0) <= tw else 0.56 for e in entries]
        fh = [hd + _h(e["title"], "body_semibold", tpt, tw, 1.08) +
              (0.04 + _h(e["text"], "body", xpt, tw, 1.16) if e["text"] else 0.0) for e, hd in zip(entries, heads)]
        # the spans' figures above the axis, each centred on its bracket; one that would stand too close to the figure
        # before it climbs to a second tier on a short stem from its bracket, so no two figures read as one
        bw = [max(_w1(_dur(spec, mins[b_] - mins[a]), "headline", dpt), _caps_w(_label(spec, ph), 10.5, 1.2))
              for a, b_, ph in phases]
        spans = _span_tiers([(xs[a] + 0.04 * (k > 0), xs[b_] - 0.04) for k, (a, b_, ph) in enumerate(phases)], bw)
        if spans is None:
            continue
        cen, tier, stem = spans
        tier_h = _lh("headline", dpt, 1.0) + 0.02 + 0.24 + 0.2                  # figure, caption and the gap above it
        top_h = tier_h - 0.06 + 0.14 + 0.16 + 0.3 + (tier_h if 1 in tier else 0.0)   # tiers, bracket, gap
        lead = _leader_plan(xs, [L + i * (sw + gap) for i in range(n)])
        total = top_h + lead["drop"] + max(fh)
        if total > ROOM:
            continue
        return {"entries": entries, "mins": mins, "phases": phases, "xs": xs, "sw": sw, "gap": gap, "tw": tw,
                "heads": heads, "tpt": tpt, "xpt": xpt, "dpt": dpt, "fh": fh, "bw": bw, "cen": cen, "tier": tier,
                "stem": stem, "tier_h": tier_h, "top_h": top_h, "lead": lead, "total": total}
    return None


SPAN_GAP = 0.55                     # the least clear space between two span figures on one tier


def _span_tiers(brs: list[tuple], bw: list[float]):
    """Where each span's figure stands: (centres, tiers, stem x). A figure is centred on its bracket on the first
    tier; one that would come within SPAN_GAP of the figure before it climbs to the second tier, its stem rising from
    the bracket where no first-tier figure stands. None when a figure has nowhere to go."""
    cen, tier, stem = [], [], []
    for k, (xa, xb) in enumerate(brs):
        w = bw[k]
        clamp = lambda x: min(max(x, L + w / 2), R - w / 2)  # noqa: E731
        lows = [(cen[j] - bw[j] / 2 - 0.1, cen[j] + bw[j] / 2 + 0.1) for j in range(k) if tier[j] == 0]
        stems = [stem[j] for j in range(k) if stem[j] is not None]
        placed = False
        for t in (0, 1):
            if t == 0:
                cc, sx = clamp((xa + xb) / 2), None
                if any(cc - w / 2 - 0.1 <= s <= cc + w / 2 + 0.1 for s in stems):
                    continue                                   # it would stand on a second-tier figure's stem
            else:
                mid = (xa + xb) / 2
                cands = sorted((xa + 0.03 + q * 0.02 for q in range(max(1, int((xb - xa - 0.06) / 0.02) + 1))),
                               key=lambda x: abs(x - mid))
                sx = next((x for x in cands if not any(lo <= x <= hi for lo, hi in lows)), None)
                if sx is None:
                    continue
                cc = clamp(sx)
            prev = [j for j in range(k) if tier[j] == t]
            if prev and cc - w / 2 < cen[prev[-1]] + bw[prev[-1]] / 2 + SPAN_GAP:
                continue
            cen.append(cc)
            tier.append(t)
            stem.append(sx)
            placed = True
            break
        if not placed:
            return None
    return cen, tier, stem


def _leader_plan(xs: list[float], sxs: list[float]) -> dict:
    """How each mark's leader reaches its flag: straight down, then across at its own level, then down again. Leaders
    running the same way nest without crossing: one whose run passes over the next mark's drop turns below it. The
    drop from the axis to the flags grows with the deepest nest."""
    n = len(xs)
    depth = [0] * n
    for sign in (1, -1):                                     # leaders running right, then those running left
        grp = [i for i in range(n) if sign * (sxs[i] - xs[i]) > 0.04]
        for i in sorted(grp, key=lambda i: -sign * xs[i]):   # the far end first, so every inner depth is known
            inner = [j for j in grp if j != i and sign * (xs[j] - xs[i]) > 0 and sign * (sxs[i] - xs[j]) > -0.05]
            depth[i] = 1 + max((depth[j] for j in inner), default=0) if inner else 0
    deep = max(depth)
    pitch = 0.11
    drop = max(LEAD, TURN + pitch * deep + 0.2)              # axis to the first turn, the nested turns, the last run down
    return {"depth": depth, "pitch": pitch, "drop": drop, "sxs": sxs}


@form("incident", "clock", original="log", fits=lambda s: _clock_plan(s) is not None)
def incident_clock(spec: dict, ctx: Ctx):
    """The entries on a time axis spaced by when they happened, bracketed spans above it for the time to detect, contain
    and recover, each entry flagged below. Suits an incident where the waiting is the story."""
    p = _clock_plan(spec)
    if p is None:
        return hand_back("incident", spec, ctx, "incident 'clock' holds 3-8 entries whose times it can read, with at "
                         "least one state change and text on all or none; drawn as the log")
    rec = ctx.deck.add("incident", "Title Only")
    rec.meta["variant"] = "clock"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    lit = _lit(c)
    entries, xs, n = p["entries"], p["xs"], len(p["entries"])
    y0 = TOP + (ROOM - p["total"]) * LIFT
    ay = y0 + p["top_h"]                                 # the axis
    seg = _segment_phases(entries, p["phases"])

    # ---- the axis, coloured by what was going on, and a mark per entry
    axis = []
    for i in range(n - 1):
        ph = seg[i]
        col, on_ = _phase_colour(c, ph), ph in ("to_detect", "to_contain")
        r0 = 0.17 if entries[i]["state"] else 0.1
        r1 = 0.17 if entries[i + 1]["state"] else 0.1
        if xs[i + 1] - xs[i] > r0 + r1 + 0.04:
            axis.append(living.link(c, living.Path.line((xs[i] + r0, ay), (xs[i + 1] - r1, ay)), name=f"Axis {i + 1}",
                                    color=col, width=2.0 if on_ else 1.4, lit=on_, tail=None, alpha=None if on_ else 80))
    marks = []
    for i, e in enumerate(entries):
        ph = None if e["state"] else (seg[i] if i < n - 1 else seg[i - 1])
        marks.append(_marker(c, xs[i], ay, e["state"], _phase_colour(c, ph), name=f"Entry {i + 1}", lit=lit))

    # ---- the spans above the axis
    spans = []
    fig_h = _lh("headline", p["dpt"], 1.0)
    bars = []
    for k, (a, b_, ph) in enumerate(p["phases"]):
        col, on_ = _phase_colour(c, ph), ph != "to_recover"
        by = ay - 0.3
        xa, xb = xs[a] + 0.04 * (k > 0), xs[b_] - 0.04
        path = living.Path.polyline([(xa, ay - 0.2), (xa, by), (xb, by), (xb, ay - 0.2)])
        br = living.link(c, path, name=f"Span {k + 1} Bracket", color=col, width=1.8 if on_ else 1.3, lit=on_, tail=None)
        bars.append((xa, xb, by))
        w = p["bw"][k] + 0.1
        fx_ = p["cen"][k] - w / 2
        cy_ = by - 0.14 - 0.24 - p["tier_h"] * p["tier"][k]           # the caption's top, on the first or second tier
        cap = _caps(c, fx_, cy_, w, _label(spec, ph), name=f"Span {k + 1} Caption", color=_caption(c),
                    size=10.5, spacing=1.2, align="ctr", h=0.24)
        fig = c.text(fx_, cy_ - 0.02 - fig_h - 0.04, w, fig_h + 0.06, _dur(spec, p["mins"][b_] - p["mins"][a]),
                     name=f"Span {k + 1} Figure", size=p["dpt"], font_role="headline", align="ctr", max_lines=1, fit=False,
                     autofit=False, balance=False, line_spacing=1.0, color=c.s["text"])
        st_ = None
        if p["stem"][k] is not None:                      # a second-tier figure stands on a stem from its bracket
            st_ = living.link(c, living.Path.line((p["stem"][k], by), (p["stem"][k], cy_ + 0.28)),
                              name=f"Span {k + 1} Stem", color=col, width=1.0, lit=False, tail=None, alpha=80)
        spans.append((br, fig, cap, st_))

    # ---- the flags in one row below, each joined to its mark by a leader that drops, runs across at its own level and
    # drops again (in order, so no two leaders cross)
    flags = []
    ld = p["lead"]
    fy0 = ay + ld["drop"]
    for i, e in enumerate(entries):
        sx_ = ld["sxs"][i]
        r0 = 0.17 if e["state"] else 0.1
        if abs(sx_ - xs[i]) <= 0.04:
            route = living.Path.line((xs[i], ay + r0 + 0.02), (sx_, fy0 + 0.02))
        else:
            ty_ = ay + TURN + ld["pitch"] * ld["depth"][i]
            route = living.fillet([(xs[i], ay + r0 + 0.02), (xs[i], ty_), (sx_, ty_), (sx_, fy0 + 0.02)], radius=0.08)
        lead = living.link(c, route, name=f"Entry {i + 1} Leader", color=c.s["text_muted"], width=1.0, lit=False,
                           tail=None, alpha=80)
        pole = _hairline(c, sx_, fy0, 0, name=f"Entry {i + 1} Stem", vertical=True, length=p["fh"][i] + 0.04, alpha=55)
        hx = sx_ + 0.16
        fy = fy0
        tm = _caps(c, hx, fy, _caps_w(e["time"], 11, 1.0), e["time"], name=f"Entry {i + 1} Time", color=c.accent_text,
                   size=11, spacing=1.0, h=0.24)
        one = p["heads"][i] < 0.5
        stx = hx + _caps_w(e["time"], 11, 1.0) + 0.14 if one else hx
        st = _caps(c, stx, fy if one else fy + 0.26, p["tw"] - (stx - hx), _label(spec, e["state"]),
                   name=f"Entry {i + 1} State", color=_caption(c), size=10.5, spacing=1.0, h=0.24) if e["state"] else None
        th = _h(e["title"], "body_semibold", p["tpt"], p["tw"], 1.08)
        fy += p["heads"][i] - 0.3
        title = c.text(hx, fy + 0.3, p["tw"], th + 0.05, e["title"], name=f"Entry {i + 1} Title", size=p["tpt"],
                       min_size=p["tpt"], font_role="body_semibold", line_spacing=1.08, max_lines=2, color=c.s["text"])
        text = c.text(hx, fy + 0.3 + th + 0.04, p["tw"], _h(e["text"], "body", p["xpt"], p["tw"], 1.16) + 0.05, e["text"],
                      name=f"Entry {i + 1} Text", size=p["xpt"], min_size=p["xpt"], line_spacing=1.16, max_lines=3,
                      color=c.s["text_secondary"]) if e["text"] else None
        flags.append((lead, pole, tm, st, title, text))

    # ---- motion: the axis and the entries left to right, then the spans on their own beat
    for i in range(n):
        d = i * 220
        m.add(marks[i][0], "zoom_fade", "after" if i == 0 else "with", delay=d, dur=320, scale_from=0.4, level="subtle")
        for extra in marks[i][1:]:
            m.add(extra, "fade", "with", delay=d + 120, dur=260)
        lead, pole, tm, st, title, text = flags[i]
        m.add(lead, "wipe", "with", direction="top", delay=d + 80, dur=260)
        m.add(pole, "wipe", "with", direction="top", delay=d + 200, dur=200)
        m.add(tm, "fade", "with", delay=d + 160, dur=300)
        m.add(st, "fade", "with", delay=d + 200, dur=300)
        m.add(title, "float_up", "with", delay=d + 180, dur=400, offset=0.02, level="subtle")
        m.add(text, "fade", "with", delay=d + 260, dur=360)
        if i < len(axis):
            m.add(axis[i], "wipe", "with", direction="left", delay=d + 120, dur=220)
    for k, (br, fig, cap, st_) in enumerate(spans):
        m.add(br, "wipe", m.step if k == 0 else "with", direction="left", delay=k * 280, dur=380, level="subtle")
        m.add(st_, "wipe", "with", direction="bottom", delay=k * 280 + 160, dur=260)
        m.add(fig, "fade", "with", delay=k * 280 + 220, dur=380, level="subtle")
        m.add(cap, "fade", "with", delay=k * 280 + 280, dur=320)
    # the light runs the longest span's bracket, the time going by, and stays off the axis where it would read as an
    # entry
    xa, xb, by = max(bars, key=lambda b: b[1] - b[0])
    stems = [(s - 0.1, by - 0.1, s + 0.1, by + 0.1) for s in p["stem"] if s is not None]
    if xb - xa >= 1.5:
        living.packets(c, m, living.Path.line((xa + 0.1, by), (xb - 0.1, by)), name="Clock Light", size=0.1, tail=2,
                       count=1, speed=1.6, rest=1600, delay=1000, t0=0.5, avoid=stems)
    stated = [i for i, e in enumerate(entries) if e["state"]]
    if stated:
        living.halo(c, m, marks[stated[-1]][0], color=lit, prst="ellipse", pad=0.05, delay=1400, period=3200)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== site_profile
def _profile(spec: dict) -> dict:
    pr = spec.get("profile") if isinstance(spec.get("profile"), dict) else {}
    users = pr.get("users")
    users = "" if users is None else (f"{users:,}" if isinstance(users, int) else str(users).strip())
    return {"name": str(pr.get("name") or "").strip(), "type": str(pr.get("type") or "").strip(), "users": users,
            "circuits": _strs(pr.get("circuits")), "kit": _strs(pr.get("kit")), "notes": str(pr.get("notes") or "").strip()}


def _figure(v: str) -> bool:
    """A value short enough to set as a large figure (340, 1,200, ~90)."""
    return bool(v) and len(v) <= 7 and bool(re.search(r"\d", v))


# ------------------------------------------------------------------ site_profile: card
_CARD_TIERS = ((44, 17, 54), (40, 17, 54), (36, 16, 54), (32, 16, 48), (30, 15, 44), (28, 15, 40), (26, 14, 36),
               (24, 13, 32), (22, 12, 28))                                   # name, notes, the users figure
CARD_PW = 5.2
CARD_PAD = 0.4
_LIST_PT = (18, 17, 16, 15, 14, 13)
LIST_HEAD = 0.28 + 0.46 + 0.24      # a list panel's icon and label, and the gap under them
ROW_MIN, ROW_MAX = 0.18, 0.36        # the space between a list's rows


def _card_plan(spec: dict):
    pr = _profile(spec)
    if not pr["name"]:
        return None
    lists = [(k, pr[k]) for k in ("kit", "circuits") if pr[k]]
    pw = CARD_PW if lists else CW
    iw = pw - 2 * CARD_PAD
    plan = first = None
    for npt, xpt, upt in _CARD_TIERS:
        nh = _h(pr["name"], "headline", npt, iw, 1.02)
        ok = _n(pr["name"], "headline", npt, iw, 1.02) <= 2
        xh = _h(pr["notes"], "body", xpt, iw, 1.22) if pr["notes"] else 0.0
        ok = ok and (not pr["notes"] or _n(pr["notes"], "body", xpt, iw, 1.22) <= 6)
        big = _figure(pr["users"])
        uh = (_lh("headline", upt, 1.0) + 0.06 + 0.26) if big else (_lh("headline", 24, 1.0) + 0.06 + 0.26 if pr["users"] else 0)
        if pr["users"] and not big:
            ok = ok and _n(pr["users"], "headline", 24, iw) <= 1
        plate_h = CARD_PAD + (0.36 if pr["type"] else 0.0) + nh + (0.2 + xh if pr["notes"] else 0.0) + \
            (0.36 + uh if pr["users"] else 0.0) + CARD_PAD
        # the lists beside the plate
        lw = (CW - pw - 0.36 - 0.3 * (len(lists) - 1)) / len(lists) if lists else 0.0
        lpt, rows_h = None, []
        for pt in _LIST_PT:
            if all(_n(t, "body", pt, lw - 0.6, 1.15) <= 2 for k, items in lists for t in items):
                rh = [[_h(t, "body", pt, lw - 0.6, 1.15) for t in items] for k, items in lists]
                if max((LIST_HEAD + sum(r) + ROW_MIN * (len(r) - 1) + 0.3 for r in rh), default=0.0) <= FULL_FLOOR - FULL_TOP:
                    lpt, rows_h = pt, rh
                    break
        if lists and lpt is None:
            ok = False
            lpt = _LIST_PT[-1]
            rows_h = [[_h(t, "body", lpt, lw - 0.6, 1.15) for t in items] for k, items in lists]
        list_h = max((LIST_HEAD + sum(r) + ROW_MIN * (len(r) - 1) + 0.3 for r in rows_h), default=0.0)
        room = FULL_FLOOR - FULL_TOP
        H = min(room, max(plate_h, list_h, 3.2 if lists else 2.6))
        ok = ok and plate_h <= room and list_h <= room
        plan = {"pr": pr, "lists": lists, "pw": pw, "iw": iw, "npt": npt, "nh": nh, "xpt": xpt, "xh": xh, "big": big, "upt": upt,
                "lw": lw, "lpt": lpt, "rows_h": rows_h, "H": H, "plate_h": plate_h, "tight": not ok}
        # the largest type at which the plate stands no taller than the lists beside it need, so they are not left
        # half empty beside it; else the largest type that fits
        if ok and (not lists or plate_h <= max(list_h, 3.2) + 0.1):
            return plan
        first = first or (plan if ok else None)
    return first or plan


@kind("site_profile", group="narrative",
      purpose="One site's facts on a page: what it is, how many people work there, what is installed and how it connects.",
      use_when="A design, rollout or cutover deck that introduces a site before its plan. `profile` holds the site's "
               "`name` and optionally its `type`, `users`, `circuits` (a short list), `kit` (a short list of what is "
               "installed) and `notes`. `variant: sheet` sets the facts as a data sheet beside a small living diagram "
               "of the site.",
      required=["headline", "profile"], optional=["kicker", "source", "labels"],
      limits={"name_words": 5, "circuits": [0, 4], "kit": [0, 6], "item_words": 8, "notes_words": 30},
      motion="The lit plate lands first with the site's name and its users; the lists beside it follow row by row on "
             "their own beat (a click in click mode). The plate breathes.",
      original="card", fits=lambda s: not (_card_plan(s) or {"tight": True})["tight"], signature={"profile"},
      aliases=("site_card", "site_facts"))
def site_profile(spec: dict, ctx: Ctx):
    """A fact card for one site: its name, type and notes on a lit plate with its users set large, and beside it what is
    installed and the circuits it runs on. Suits the slide that introduces a site in a rollout deck."""
    rec = ctx.deck.add("site_profile", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    raw = _profile(spec)
    if len(raw["circuits"]) > 4 or len(raw["kit"]) > 6:
        pr_spec = dict(spec.get("profile") or {})
        pr_spec["circuits"] = clamp_items(raw["circuits"], 0, 4, ctx, "site_profile.circuits")
        pr_spec["kit"] = clamp_items(raw["kit"], 0, 6, ctx, "site_profile.kit")
        spec = {**spec, "profile": pr_spec}
    p = _card_plan(spec)
    if p is None:
        ctx.warnings.append(f"slide {ctx.slide_no}: site_profile needs `profile.name`")
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: this site's facts are longer than the card holds (a name of 5 "
                            "words, list items of 8, notes of 30); they are set as small as they go - shorten them")
    pr, H, pw, iw = p["pr"], p["H"], p["pw"], p["iw"]
    lit = _lit(c)
    y0 = max(FULL_TOP, TOP + (ROOM - H) * LIFT)

    # ---- the plate: what the site is, its name, its notes and its people
    plate = feature_panel(c, L, y0, pw, H, name="Site Plate")
    on = {"container": plate.id}
    y = y0 + CARD_PAD + (0.0 if pr["users"] else max(0.0, H - p["plate_h"]) / 2)   # no figure to anchor the foot: centre
    typ = None
    if pr["type"]:
        typ = _caps(c, L + CARD_PAD, y, iw, pr["type"], name="Site Type", size=11, color=WHITE, h=0.26, **on)
        y += 0.36
    name = c.text(L + CARD_PAD, y, iw, p["nh"] + 0.06, pr["name"], name="Site Name", size=p["npt"], min_size=min(p["npt"], 20),
                  font_role="headline", line_spacing=1.02, max_lines=2 + (1 if p["tight"] else 0), color=WHITE, **on)
    y += p["nh"]
    notes = None
    if pr["notes"]:
        notes = c.text(L + CARD_PAD, y + 0.2, iw, p["xh"] + 0.05, pr["notes"], name="Site Notes", size=p["xpt"],
                       min_size=10.5, line_spacing=1.22, max_lines=6 + (2 if p["tight"] else 0), color=WHITE, **on)
    users = []
    if pr["users"]:
        fpt = p["upt"] if p["big"] else 24
        fh = _lh("headline", fpt, 1.0)
        uy = y0 + H - CARD_PAD - 0.26 - 0.06 - fh
        users.append(c.text(L + CARD_PAD - 0.03, uy - 0.04, iw, fh + 0.1, pr["users"], name="Site Users Figure", size=fpt,
                            font_role="headline", max_lines=1, fit=False, autofit=False, balance=False, line_spacing=1.0,
                            color=WHITE, **on))
        users.append(_caps(c, L + CARD_PAD, uy + fh + 0.06, iw, _label(spec, "users"), name="Site Users Label", size=11,
                           color=WHITE, h=0.26, **on))

    # ---- beside it, what is installed and the circuits, one panel each
    panels = []
    x = L + pw + 0.36
    for k, (key, items) in enumerate(p["lists"]):
        lw = p["lw"]
        card = c.panel(x, y0, lw, H, name=f"Site {key.title()}")
        on2 = {"container": card.id}
        ic = c.icon("socket" if key == "kit" else "network", x + 0.3, y0 + 0.28, 0.46, on=card.fill,
                    el_name=f"Site {key.title()} Icon")
        ic.container = card.id
        lab = _caps(c, x + 0.3 + 0.46 + 0.16, y0 + 0.28 + 0.1, lw - 1.2, _label(spec, "installed" if key == "kit" else "circuits"),
                    name=f"Site {key.title()} Label", size=11, color=c.accent_text, h=0.26, **on2)
        rows = []
        ry = y0 + LIST_HEAD
        hs = p["rows_h"][k]
        rg = min(ROW_MAX, (H - LIST_HEAD - sum(hs) - 0.3) / max(1, len(hs) - 1)) if len(hs) > 1 else ROW_MAX
        rg = max(ROW_MIN, rg)
        for j, (t, h) in enumerate(zip(items, hs)):
            if j:
                rows.append(_hairline(c, x + 0.3, ry - rg / 2, lw - 0.6, name=f"Site {key.title()} Rule {j}", container=card.id))
            rows.append(c.text(x + 0.3, ry, lw - 0.6, h + 0.05, t, name=f"Site {key.title()} {j + 1}", size=p["lpt"],
                               min_size=10.5, line_spacing=1.15, max_lines=2 + (1 if p["tight"] else 0), color=c.s["text"],
                               **on2))
            ry += h + rg
        panels.append((card, ic, lab, rows))
        x += lw + 0.3

    # ---- motion: the plate and its words, then the lists on their own beat
    m.add(plate, "zoom_fade", "after", dur=560, scale_from=0.95, level="subtle")
    m.add(typ, "fade", "with", delay=220, dur=320)
    m.add(name, "float_up", "with", delay=260, dur=460, offset=0.03, level="subtle")
    m.add(notes, "fade", "with", delay=420, dur=400)
    for k, el in enumerate(users):
        m.add(el, "fade" if k else "zoom_fade", "with", delay=520 + 80 * k, dur=420, **({} if k else {"scale_from": 0.8}))
    for k, (card, ic, lab, rows) in enumerate(panels):
        m.add(card, "float_up", m.step if k == 0 else "with", delay=200 * k, dur=500, offset=0.03, level="subtle")
        m.add(ic, "zoom_fade", "with", delay=200 * k + 160, dur=320, scale_from=0.6)
        m.add(lab, "fade", "with", delay=200 * k + 200, dur=300)
        m.stagger(rows, "fade", first="with", gap=70, dur=300)
    living.halo(c, m, plate, color=lit, prst="roundRect", adj=_adj(c, plate.w, plate.h), pad=0.06, delay=1200, period=4000)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ site_profile: sheet
SHEET_W = 7.0
SHEET_H = 4.1                       # the tallest the sheet grows
DIAG_MIN = 3.5                      # the shortest it shrinks: room for the diagram's two tiers and the circuits between them
DIAG_AX = 2.6                       # the diagram's spine, in from the frame's left edge
DIAG_UX = 1.5                       # the users, left of the socket
DIAG_BEND = 0.2                     # how far the two circuits bow apart
DIAG_GAP = 0.36
SP = 0.4                            # the sheet's side padding
CELL_GAP = 0.4                      # between its two columns
CELL_TOP, CELL_BOT = 0.16, 0.14     # a cell's space above its label and under its value


def _sheet_plan(spec: dict):
    pr = _profile(spec)
    if not pr["name"] or len(pr["circuits"]) > 2 or len(pr["kit"]) > 3:
        return None
    if sum(bool(pr[k]) for k in ("users", "circuits", "kit", "notes")) < 2:
        return None                                     # a data sheet with one fact on it is a card
    cells = [k for k in ("circuits", "kit") if pr[k]]
    cw2 = (SHEET_W - 2 * SP - CELL_GAP) / 2
    full = SHEET_W - 2 * SP
    dw = CW - SHEET_W - DIAG_GAP
    chord = SHEET_H - 0.32 - 0.8 - 0.08 - 0.66 - 0.36 - 0.3
    cl_w = min(DIAG_AX - chord * DIAG_BEND - 0.16 - 0.24, dw - 0.24 - DIAG_AX - chord * DIAG_BEND - 0.16)
    if any(_n(t, "body", 12.5, cl_w, 1.1) > 2 for t in pr["circuits"]):
        return None
    big = _figure(pr["users"])
    if pr["users"] and not big:
        return None                                     # the sheet heads with the number of users, or none
    for npt, vpt in ((34, 17), (32, 16), (30, 16), (28, 15), (26, 14.5), (24, 14)):
        uw = max(_w1(pr["users"], "headline", npt + 4), _caps_w(_label(spec, "users"), 10.5, 1.2)) + 0.3 if big else 0.0
        nw = full - uw
        if _n(pr["name"], "headline", npt, nw, 1.02) > 2:
            continue
        nh = _h(pr["name"], "headline", npt, nw, 1.02)
        head_in = max((0.36 if pr["type"] else 0.0) + nh, (_lh("headline", npt + 4, 1.0) + 0.04 + 0.24) if big else 0.0)
        ok, hs = True, {}
        for k in cells:
            w = cw2 if len(cells) == 2 else full
            ok = ok and all(_n(t, "body", vpt, w, 1.16) <= 2 for t in pr[k])
            hs[k] = sum(_h(t, "body", vpt, w, 1.16) for t in pr[k]) + 0.05 * (len(pr[k]) - 1)
        if pr["notes"]:
            ok = ok and _n(pr["notes"], "body", vpt, full, 1.2) <= 3
            hs["notes"] = _h(pr["notes"], "body", vpt, full, 1.2)
        if not ok:
            continue
        rows = ([cells] if cells else []) + ([["notes"]] if pr["notes"] else [])
        row_h = [CELL_TOP + 0.26 + 0.04 + max(hs[k] for k in r) + CELL_BOT for r in rows]
        head = 0.3 + head_in + 0.16
        need = head + sum(row_h) + 0.12
        H = min(SHEET_H, max(DIAG_MIN, need + 0.24))     # as tall as the facts need, never shorter than the diagram
        if need <= H:
            extra = min(0.5, (H - need) / max(1, len(rows)))
            row_h = [h + extra for h in row_h]
            return {"pr": pr, "cw2": cw2, "full": full, "dw": dw, "npt": npt, "vpt": vpt, "nh": nh, "nw": nw, "uw": uw,
                    "big": big, "rows": rows, "row_h": row_h, "hs": hs, "head": head, "H": H, "cl_w": cl_w}
    return None


@form("site_profile", "sheet", original="card", fits=lambda s: _sheet_plan(s) is not None)
def site_profile_sheet(spec: dict, ctx: Ctx):
    """The site's facts as a data sheet in two columns beside a small living diagram of how it connects (users, socket,
    circuits as links of light, PoP). Suits a design deck where the connectivity is the point."""
    p = _sheet_plan(spec)
    if p is None:
        return hand_back("site_profile", spec, ctx, "site_profile 'sheet' holds a named site with up to two short "
                         "circuits (two lines beside the diagram), up to three items of kit, users as a number and notes "
                         "of up to three lines; drawn as the card")
    rec = ctx.deck.add("site_profile", "Title Only")
    rec.meta["variant"] = "sheet"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    pr, H = p["pr"], p["H"]
    lit = _lit(c)
    y0 = max(FULL_TOP, TOP + (ROOM - H) * LIFT)

    # ---- the sheet: what the site is, its name and its users, then its facts side by side
    sheet = c.panel(L, y0, SHEET_W, H, name="Site Sheet")
    on = {"container": sheet.id}
    y = y0 + 0.3
    typ = None
    if pr["type"]:
        typ = _caps(c, L + SP, y, p["nw"], pr["type"], name="Site Type", size=11, color=c.accent_text, h=0.26, **on)
        y += 0.36
    name = c.text(L + SP, y, p["nw"], p["nh"] + 0.06, pr["name"], name="Site Name", size=p["npt"], min_size=p["npt"],
                  font_role="headline", line_spacing=1.02, max_lines=2, **on)
    users = []
    if p["big"]:
        upt = p["npt"] + 4
        ux = L + SHEET_W - SP - p["uw"] + 0.3
        users.append(c.text(ux, y0 + 0.3 - 0.04, p["uw"] - 0.3, _lh("headline", upt, 1.0) + 0.08, pr["users"],
                            name="Site Users Figure", size=upt, font_role="headline", align="r", max_lines=1, fit=False,
                            autofit=False, balance=False, line_spacing=1.0, color=c.s["text"], **on))
        users.append(_caps(c, ux, y0 + 0.3 + _lh("headline", upt, 1.0) + 0.04, p["uw"] - 0.3, _label(spec, "users"),
                           name="Site Users Label", size=10.5, spacing=1.2, align="r", color=_caption(c, sheet.fill), h=0.24,
                           **on))
    y = y0 + p["head"]
    cells = []
    for j, (row, rh) in enumerate(zip(p["rows"], p["row_h"])):
        rule = _hairline(c, L + SP, y, p["full"], name=f"Sheet Rule {j + 1}", container=sheet.id)
        for k, key in enumerate(row):
            x = L + SP + k * (p["cw2"] + CELL_GAP)
            w = p["cw2"] if len(row) == 2 else p["full"]
            lab = _caps(c, x, y + CELL_TOP, w, _label(spec, {"kit": "installed"}.get(key, key)), name=f"Sheet {key.title()} Label",
                        size=10.5, spacing=1.2, color=_caption(c, sheet.fill), h=0.26, **on)
            v = pr[key]
            txt = "\n".join(v) if isinstance(v, list) else v
            val = _cell(c, x, y + CELL_TOP + 0.3, w, p["hs"][key] + 0.06, txt, name=f"Sheet {key.title()} Value",
                        size=p["vpt"], min_size=p["vpt"], line_spacing=1.2 if key == "notes" else 1.16, max_lines=8,
                        color=c.s["text"], **on)
            cells.append((rule if k == 0 else None, lab, val))
        y += rh

    # ---- the diagram: the users beside the socket at the foot, the circuits rising as links of light to the PoP
    dx = L + SHEET_W + DIAG_GAP
    dw = p["dw"]
    frame = c.panel(dx, y0, dw, H, name="Site Diagram")
    ax = dx + DIAG_AX                                    # the spine: socket under PoP
    pop_d, tile = 0.8, 0.66
    pop_y = y0 + 0.32 + pop_d / 2
    sock_y = y0 + H - 0.3 - 0.36 - tile / 2              # room under the tiles for the users' label
    ux = ax - DIAG_UX
    pop = c.shape("ellipse", ax - pop_d / 2, pop_y - pop_d / 2, pop_d, pop_d, name="Diagram PoP", role="diagram",
                  overlap_ok=True, container=frame.id, line_raw=NOLINE,
                  fill_raw=fx.radial([(c.s["accent"], 0, None), (c.s["brand"], 100, None)]) if c.dark else
                  fx.radial([("128461", 0, None), ("005543", 100, None)]))
    pop_ic = c.icon("cato-sase-cloud-platform", ax - 0.26, pop_y - 0.26, 0.52, variant="light" if c.dark else "green",
                    el_name="Diagram PoP Icon")
    pop_ic.container = pop.id
    nodes = []
    for key, cx_, icon in (("socket", ax, "socket"), ("users", ux, "users")):
        t = c.panel(cx_ - tile / 2, sock_y - tile / 2, tile, tile, name=f"Diagram {key.title()}", overlap_ok=True)
        t.container = frame.id
        ic = c.icon(icon, cx_ - 0.21, sock_y - 0.21, 0.42, on=t.fill, el_name=f"Diagram {key.title()} Icon")
        ic.container = t.id
        nodes.append((t, ic))
    sock_lab = next((k for k in pr["kit"] if "socket" in k.lower()), _label(spec, "socket"))
    usr_lab = f"{pr['users']} {_label(spec, 'users_unit')}" if _figure(pr["users"]) else _label(spec, "users")
    lx = ax + 0.52
    lw_ = dx + dw - 0.24 - lx
    labels = []
    for txt, cy_, nm in ((_label(spec, "pop"), pop_y, "PoP"), (sock_lab, sock_y, "Socket")):
        hh = _h(txt, "body_semibold", 13, lw_, 1.08)
        labels.append(c.text(lx, cy_ - hh / 2 - 0.02, lw_, hh + 0.05, txt, name=f"Diagram {nm} Label", size=13, min_size=10.5,
                             font_role="body_semibold", line_spacing=1.08, max_lines=2, color=c.s["text"],
                             container=frame.id))
    labels.append(c.text(ux - 0.8, sock_y + tile / 2 + 0.08, 1.6, 0.26, usr_lab, name="Diagram Users Label", size=13,
                         min_size=10.5, font_role="body_semibold", align="ctr", max_lines=1, color=c.s["text"],
                         container=frame.id))
    lan = living.link(c, living.Path.line((ux + tile / 2 + 0.04, sock_y), (ax - tile / 2 - 0.04, sock_y)), name="Diagram LAN",
                      color=c.s["text_muted"], width=1.3, lit=False, tail=None)
    a_, b_ = (ax, sock_y - tile / 2 - 0.04), (ax, pop_y + pop_d / 2 + 0.04)
    circuits = pr["circuits"] or [""]
    paths = [living.Path.line(a_, b_)] if len(circuits) == 1 else [living.bow(a_, b_, DIAG_BEND), living.bow(a_, b_, -DIAG_BEND)]
    wan, clabels = [], []
    mid_y = (a_[1] + b_[1]) / 2
    apex = (a_[1] - b_[1]) * DIAG_BEND if len(paths) > 1 else 0.0
    for k, (path, t) in enumerate(zip(paths, circuits)):
        wan.append(living.link(c, path, name=f"Diagram Circuit {k + 1}", color=lit, width=2.0, tail=None))
        if not t:
            continue
        hh = _h(t, "body", 12.5, p["cl_w"], 1.1)
        if k == 0:
            x_, al = ax - apex - 0.16 - p["cl_w"], "r"
        else:
            x_, al = ax + apex + 0.16, "l"
        clabels.append(c.text(x_, mid_y - hh / 2 - 0.02, p["cl_w"], hh + 0.05, t, name=f"Diagram Circuit {k + 1} Label",
                              size=12.5, min_size=10.5, line_spacing=1.1, max_lines=2, align=al,
                              color=c.s["text_secondary"], container=frame.id))

    # ---- motion: the sheet row by row, then the diagram builds from the users up to the PoP on its own beat
    m.add(sheet, "float_up", "after", dur=500, offset=0.03, level="subtle")
    m.add(typ, "fade", "with", delay=160, dur=300)
    m.add(name, "fade", "with", delay=200, dur=400, level="subtle")
    m.stagger(users, "fade", first="with", gap=80, dur=360)
    for j, (rule, lab, val) in enumerate(cells):
        m.add(rule, "wipe", "with", direction="left", delay=320 + 120 * j, dur=300)
        m.add(lab, "fade", "with", delay=380 + 120 * j, dur=300)
        m.add(val, "fade", "with", delay=420 + 120 * j, dur=340)
    m.add(frame, "fade", m.step, dur=400)
    for k, (t, ic) in enumerate(reversed(nodes)):
        m.add(t, "zoom_fade", "with", delay=120 + 260 * k, dur=400, scale_from=0.7, level="subtle")
        m.add(ic, "fade", "with", delay=220 + 260 * k, dur=300)
    m.add(lan, "wipe", "with", direction="left", delay=260, dur=260)
    for k, w in enumerate(wan):
        m.add(w, "wipe", "with", direction="bottom", delay=640 + 80 * k, dur=420, level="subtle")
    m.add(pop, "zoom_fade", "with", delay=900, dur=480, scale_from=0.6, level="subtle")
    m.add(pop_ic, "fade", "with", delay=1040, dur=320)
    m.stagger(labels + clabels, "fade", first="with", gap=80, dur=300)
    for k, path in enumerate(paths):
        living.packets(c, m, path, name=f"Circuit {k + 1} Light", size=0.11, speed=1.0, rest=1200 + 400 * k,
                       delay=1500 + 500 * k, t0=0.45)
    living.halo(c, m, pop, color=lit, prst="ellipse", pad=0.06, delay=1700, period=3400)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples (python -m cps.formcheck kill_chain policy_rule incident site_profile)
SAMPLES = {
    ("kill_chain", "chain"): [
        {"headline": "The phishing run ended at the second step",
         "attack": [{"stage": "Phishing email"}, {"stage": "Fake sign-in page", "stopped_by": "Phishing protection"},
                    {"stage": "Mailbox takeover"}]},
        {"headline": "Where the ransomware attempt *broke*", "kicker": "Incident review",
         "attack": [{"stage": "Phishing email", "what": "An invoice arrives with a link to a lookalike domain."},
                    {"stage": "Loader runs", "what": "A script on the laptop pulls the next stage down."},
                    {"stage": "Call home", "what": "The malware tries to reach its control server.",
                     "stopped_by": "Threat prevention"},
                    {"stage": "Spread", "what": "It would scan the branch for file shares."},
                    {"stage": "Encrypt", "what": "Files on the shares would be locked."}]},
        {"headline": "Seven steps to a data theft, two places it stops", "kicker": "Threat briefing",
         "source": "Invented example",
         "attack": [{"stage": "Recon", "what": "Staff names gathered."},
                    {"stage": "Phishing", "what": "A payroll email lands."},
                    {"stage": "Stolen login", "what": "A fake portal takes it."},
                    {"stage": "Remote sign-in", "what": "Tried from abroad.", "stopped_by": "Remote access policy"},
                    {"stage": "Spread", "what": "Shares probed."},
                    {"stage": "Staging", "what": "Files zipped.", "stopped_by": "Data loss prevention"},
                    {"stage": "Theft", "what": "Archive uploaded."}]},
    ],
    ("kill_chain", "lanes"): [
        {"headline": "Each step the attacker takes meets a control",
         "attack": [{"stage": "Phishing email", "stopped_by": "Phishing protection"},
                    {"stage": "Malware download", "stopped_by": "Anti-malware"},
                    {"stage": "Call home", "stopped_by": "DNS protection"}]},
        {"headline": "Four moves, four answers from one platform", "kicker": "Defence in depth",
         "attack": [{"stage": "Phishing", "what": "A lookalike invoice lands in a mailbox.", "stopped_by": "Phishing protection"},
                    {"stage": "Download", "what": "A loader is fetched from a new domain.", "stopped_by": "Anti-malware"},
                    {"stage": "Call home", "what": "It tries to reach a control server.", "stopped_by": "IPS"},
                    {"stage": "Exfiltration", "what": "Files head to personal storage.", "stopped_by": "Data loss prevention"}]},
        {"headline": "Six stages, each with its own answer", "kicker": "Threat briefing",
         "source": "Sample content for the form check",
         "attack": [{"stage": "Recon", "what": "Exposed services are scanned.", "stopped_by": "Firewall"},
                    {"stage": "Phishing", "what": "A payroll lure is sent.", "stopped_by": "Phishing protection"},
                    {"stage": "Sign-in", "what": "A stolen login is tried.", "stopped_by": "Remote access policy"},
                    {"stage": "Loader", "what": "A script fetches malware.", "stopped_by": "Anti-malware"},
                    {"stage": "Spread", "what": "Other sites are probed.", "stopped_by": "IPS"},
                    {"stage": "Theft", "what": "Files are uploaded.", "stopped_by": "Data loss prevention"}]},
    ],
}
SAMPLES.update({
    "policy_rule": [
        {"headline": "Contractors never reach the admin consoles",
         "rule": {"who": "Contractors", "what": "Admin consoles", "then": "Block"}},
        {"headline": "Payroll files stay off personal drives", "kicker": "Data protection",
         "rule": {"who": "Finance team", "what": "Personal cloud storage", "where": "Any site", "then": "Block uploads"},
         "examples": ["A finance laptop uploads payroll.xlsx to a personal drive",
                      "A salary report heads for a private sync folder"]},
        {"headline": "Late-night access to production asks for a second factor", "kicker": "Access policy",
         "source": "Invented example",
         "rule": {"who": "Remote engineers", "what": "Production SSH", "where": "Outside the EU", "when": "Out of hours",
                  "then": "Ask for MFA"},
         "examples": ["An engineer in Lisbon opens SSH to db-07 at 23:40",
                      "A contractor laptop reaches the build server on Sunday",
                      "A jump host session starts from a hotel network"]},
    ],
})
SAMPLES.update({
    ("incident", "log"): [
        {"headline": "The outage at the warehouse lasted under an hour",
         "entries": [{"time": "06:10", "title": "Scanners lose the stock system"},
                     {"time": "06:24", "title": "Traffic moved to the backup link"},
                     {"time": "06:58", "title": "Primary circuit back, traffic returns"}]},
        {"headline": "A stolen login was caught in 40 minutes", "kicker": "Incident review",
         "entries": [{"time": "08:47", "title": "Phishing email opened", "text": "A finance user enters a password on a lookalike page."},
                     {"time": "09:12", "title": "Sign-in from a new country"},
                     {"time": "09:27", "title": "Alert raised by the SOC", "state": "detect",
                      "text": "Impossible travel flagged against the user's last session."},
                     {"time": "09:41", "title": "Account locked, sessions cut", "state": "contain"},
                     {"time": "11:30", "title": "Password reset, user back at work", "state": "recover"}]},
        {"headline": "Two days from first beacon to a clean network", "kicker": "Post-mortem", "source": "Invented example",
         "entries": [{"time": "Mon 14:05", "title": "Laptop beacons out", "text": "One call every ten minutes."},
                     {"time": "Mon 16:40", "title": "Second host infected"},
                     {"time": "Mon 18:15", "title": "Beacon pattern found", "state": "detect", "text": "Threat hunting."},
                     {"time": "Mon 18:32", "title": "Both hosts isolated", "state": "contain"},
                     {"time": "Mon 21:00", "title": "Domain blocked"},
                     {"time": "Tue 09:30", "title": "Hosts reimaged", "text": "From clean builds."},
                     {"time": "Tue 15:00", "title": "Passwords rotated"},
                     {"time": "Wed 10:00", "title": "Back to normal", "state": "recover"}]},
    ],
    ("incident", "clock"): [
        {"headline": "Most of this incident was waiting to be seen",
         "entries": [{"time": "02:10", "title": "Unusual upload starts"},
                     {"time": "07:45", "title": "Data loss alert", "state": "detect"},
                     {"time": "08:05", "title": "Upload blocked", "state": "contain"}]},
        {"headline": "Detection took longer than the fix", "kicker": "Incident review",
         "entries": [{"time": "08:47", "title": "Phishing email opened"},
                     {"time": "09:12", "title": "Foreign sign-in"},
                     {"time": "10:27", "title": "SOC raises an alert", "state": "detect"},
                     {"time": "10:41", "title": "Account locked", "state": "contain"},
                     {"time": "12:30", "title": "User back at work", "state": "recover"}]},
        {"headline": "From first beacon to a clean network", "kicker": "Post-mortem", "source": "Invented example",
         "entries": [{"time": "Mon 14:05", "title": "Beacon starts", "text": "Every ten minutes."},
                     {"time": "Mon 16:40", "title": "Second host", "text": "Same pattern."},
                     {"time": "Mon 18:15", "title": "Pattern spotted", "state": "detect", "text": "Threat hunting."},
                     {"time": "Mon 18:32", "title": "Hosts isolated", "state": "contain", "text": "Both cut off."},
                     {"time": "Tue 09:30", "title": "Hosts reimaged", "text": "Clean builds."},
                     {"time": "Wed 10:00", "title": "Back to normal", "state": "recover", "text": "Watch kept."}]},
    ],
})
SAMPLES.update({
    ("site_profile", "card"): [
        {"headline": "Lyon is the first branch to move",
         "profile": {"name": "Lyon branch"}},
        {"headline": "The Rotterdam warehouse runs on two circuits", "kicker": "Site survey",
         "profile": {"name": "Rotterdam warehouse", "type": "Warehouse", "users": 120,
                     "circuits": ["1 Gbps fibre", "4G backup"], "kit": ["Cato Socket, HA pair", "Six Wi-Fi access points"]}},
        {"headline": "Head office moves last, with the most to carry", "kicker": "Rollout plan", "source": "Invented example",
         "profile": {"name": "Madrid head office", "type": "Head office", "users": 640,
                     "circuits": ["2 Gbps fibre", "500 Mbps cable", "4G backup", "MPLS until cutover"],
                     "kit": ["Cato Socket, HA pair", "Core switch stack", "Badge readers on their own VLAN", "24 access points",
                             "Two print servers", "Door entry system"],
                     "notes": "Finance and the service desk sit here. Cutover runs on a Saturday night."}},
    ],
    ("site_profile", "sheet"): [
        {"headline": "Lyon is the first branch to move",
         "profile": {"name": "Lyon branch", "users": 45, "circuits": ["500 Mbps fibre"]}},
        {"headline": "The Rotterdam warehouse runs on two circuits", "kicker": "Site survey",
         "profile": {"name": "Rotterdam warehouse", "type": "Warehouse", "users": 120,
                     "circuits": ["1 Gbps fibre", "4G backup"], "kit": ["Cato Socket, HA pair", "Six Wi-Fi access points"]}},
        {"headline": "Head office moves last, with the most to carry", "kicker": "Rollout plan", "source": "Invented example",
         "profile": {"name": "Madrid head office", "type": "Head office", "users": 640,
                     "circuits": ["2 Gbps fibre", "500 Mbps cable"],
                     "kit": ["Cato Socket, HA pair", "Core switch stack", "24 access points"],
                     "notes": "Finance and the service desk sit here. Cutover runs on a Saturday night."}},
    ],
})
