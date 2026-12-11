"""Draft plug-in kinds for decisions (2.0): the shape of a choice, the futures it could lead to, what pushes for it and
against it, and where a thing sits between two extremes.

decision_tree  tree    the question on a plate at the left, the answers fanning right on S-curves to their outcomes
               paths   the question across the top, each answer a column that drops straight down to its outcome
scenarios      fan     from one point marked today, paths fan out to each scenario: the best rising, the worst falling
               cards   the scenarios as cards side by side, a likelihood meter on each, the base case raised and lit
forces         arrows  a force-field diagram: driving arrows from the left, restraining from the right, length by weight
               field   the change on a lit plate, the forces as chips in a column either side, a count over each column
spectrum       slider  one track between two poles, a marker at each position, labels above and below in turn
               scale   one short track per position, stacked as rows on the same scale

Every layout has a plan function that measures the content and returns the geometry, or None: `fits` asks whether a
plan exists and the layout draws it. A kind's own layout holds anything inside the kind's limits (and says so in a
composer note when the content is past them); its second layout hands back what it cannot hold. The few words a
layout writes itself (The question, Recommended, Today, Base case ...) are English by default and can be replaced
through `labels`.
"""
from __future__ import annotations

import re

from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, diagram_headline, form, frame_motion, hand_back, kind, source_line
from .signature import feature_panel

NOLINE = "<a:ln><a:noFill/></a:ln>"
WHITE = "FFFFFF"                    # words on the lit feature panel
FLOOR = 6.3                         # content ends here; the source line sits below it
EMU = 914400

WORDS = {"question": "The question", "recommended": "Recommended", "today": "Today", "base": "Base case",
         "likelihood": "Likelihood", "driving": "Driving forces", "restraining": "Restraining forces",
         "change": "The change"}


# ================================================================== shared pieces
def _top(spec: dict) -> float:
    """Where the content may start under `diagram_headline`, known before the slide exists: the headline is one line
    at 30pt when it fits (measured at the narrower width of the looks that set a page number top right), else two at
    28pt; a kicker is assumed."""
    hl = plain(spec.get("headline") or "")
    one = textfit.fit(hl, "headline", 11.0 * 72, 99 * 72, 30, 24, 1.0, max_lines=1) if hl else None
    return (1.58 if (one is None or (one.fits and len(one.lines) <= 1)) else 2.0) + 0.3


def _head(rec, spec: dict, m) -> None:
    kicker, head, _ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)


def _label(spec: dict, key: str) -> str:
    """A word the layout writes itself: the spec's own (`labels: {today: "Now"}`) or the English default."""
    own = spec.get("labels") if isinstance(spec.get("labels"), dict) else {}
    return str(own.get(key) or WORDS[key])


def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _lines(text, role: str, pt: float, w: float, ls: float = 1.15) -> int:
    """How many lines a text runs to; a word too long for the width counts as far too many."""
    f = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return 99 if f.broken_word else len(f.lines)


def _w1(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caps(c, x: float, y: float, w: float, text: str, *, name: str, color: str, size: float = 10.5, align: str = "l",
          h: float = 0.24, anchor: str = "ctr", spacing: float = 1.4, container=None):
    """A small label in tracked capitals, on one line."""
    return c.text(x, y, w, h, plain(text).upper(), name=name, size=size, font_role="body_semibold", color=color,
                  spacing=spacing, align=align, anchor=anchor, max_lines=1, fit=False, autofit=False, balance=False,
                  container=container)


def _caps_w(text: str, size: float = 10.5, spacing: float = 1.4) -> float:
    return _w1(plain(text).upper(), "body_semibold", size, spacing) + 0.06


def _hairline(c, x: float, y: float, w: float, *, name: str, vertical: bool = False, length: float = 0.0, alpha: int = 60):
    """A rule that fades out at both ends (never a flat line): horizontal by default, `vertical` with a `length`."""
    col = c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    if vertical:
        return c.shape("rect", x - 0.008, y, 0.016, length, name=name, role="decor", overlap_ok=True,
                       fill_raw=fx.linear(stops, 90), line_raw=NOLINE)
    return c.shape("rect", x, y - 0.008, w, 0.016, name=name, role="decor", overlap_ok=True,
                   fill_raw=fx.linear(stops, 0), line_raw=NOLINE)


def _freeform(c, cmds: list, *, name: str, fill_raw: str, role: str = "decor"):
    """A closed freeform from M / L / C / Z commands in slide inches (a wash of light under a fan of paths)."""
    pts = [p for cmd in cmds for p in cmd[1:]]
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
    w, h = max(0.01, x1 - x0), max(0.01, y1 - y0)
    pt = lambda p: f'<a:pt x="{int(round((p[0] - x0) * EMU))}" y="{int(round((p[1] - y0) * EMU))}"/>'  # noqa: E731
    body = []
    for cmd in cmds:
        if cmd[0] == "M":
            body.append(f"<a:moveTo>{pt(cmd[1])}</a:moveTo>")
        elif cmd[0] == "L":
            body.append(f"<a:lnTo>{pt(cmd[1])}</a:lnTo>")
        elif cmd[0] == "C":
            body.append(f"<a:cubicBezTo>{pt(cmd[1])}{pt(cmd[2])}{pt(cmd[3])}</a:cubicBezTo>")
        else:
            body.append("<a:close/>")
    xml = f'<a:path w="{int(round(w * EMU))}" h="{int(round(h * EMU))}">{"".join(body)}</a:path>'
    el = c.custom_shape(x0, y0, w, h, xml, name=name, role=role, fill_raw=fill_raw, line_raw=NOLINE, effects_raw="")
    el.meta["decor"] = "light"
    return el


def _box(el, pad: float = 0.0) -> tuple:
    return (el.x - pad, el.y - pad, el.x + el.w + pad, el.y + el.h + pad)


def _text_box(el, pad: float = 0.04) -> tuple:
    """The box a text actually inks (its lines, not its frame), for packets to keep clear of."""
    th = min(el.h, getattr(el, "text_h", None) or el.h)
    anchor = (el.meta or {}).get("anchor", "t")
    y = el.y + (el.h - th) if anchor == "b" else el.y + (el.h - th) / 2 if anchor == "ctr" else el.y
    return (el.x - pad, y - pad, el.x + el.w + pad, y + th + pad)


def _track(c, x0: float, x1: float, y: float, t: float, *, name: str):
    """A groove for a marker to ride in: sunk into the surface in Relief, a shaded bar of the muted grey elsewhere."""
    adj = {"adj": 50000}
    if c.relief:
        return c.pressed("roundRect", x0, y - t / 2, x1 - x0, t, name=name, role="decor", adj=adj, overlap_ok=True)
    col = c.s["text_muted"]
    return c.shape("roundRect", x0, y - t / 2, x1 - x0, t, name=name, role="decor", overlap_ok=True, adj=adj,
                   fill_raw=fx.linear([(col, 0, 40 if c.dark else 30), (col, 100, 22 if c.dark else 16)], 90), line_raw=NOLINE)


def _some(ctx, items: list, has, what: str, each: str) -> None:
    """A composer note when an optional field is on some items only: like things should carry like fields."""
    got = [bool(has(it)) for it in items]
    if any(got) and not all(got):
        ctx.warnings.append(f"slide {ctx.slide_no}: only some {what} carry {each}; give every one of them {each}, or none")


def _first_only(items: list, key: str) -> list:
    """At most one item carries the emphasis: the first that asks for it."""
    seen = False
    for it in items:
        if it[key] and seen:
            it[key] = False
        seen = seen or it[key]
    return items


# ================================================================== decision_tree
def _branches(spec: dict) -> list[dict]:
    out = []
    for b in spec.get("branches") or []:
        if isinstance(b, dict):
            out.append({"answer": str(b.get("answer") or b.get("label") or ""),
                        "then": str(b.get("then") or b.get("outcome") or ""), "note": str(b.get("note") or ""),
                        "rec": bool(b.get("recommended") or b.get("highlight"))})
    return _first_only(out, "rec")


# (question, answer, outcome, note) sizes, largest first: two branches start at the top, four further down
_TREE_TIERS = ((30, 20, 22, 16), (28, 18, 20, 15), (26, 17, 19, 14.5), (24, 16, 18, 14), (22, 15, 17, 13.5),
               (20, 14, 16, 13), (18, 13, 15, 12.5), (17, 12, 14, 12), (16, 11, 13, 11))
_TREE_START = {2: 0, 3: 2}


def _tree_plan(br: list, question: str, top: float, strict: bool = False, tag: str = WORDS["recommended"]):
    """The tree's geometry: the plate, the answers' column and the outcome cards (each as tall as its words), or
    None when nothing fits and `strict`; otherwise the smallest set, marked tight."""
    n = len(br)
    room = FLOOR - top
    tiers = _TREE_TIERS[_TREE_START.get(n, 4):]
    for k, (q_pt, a_pt, t_pt, n_pt) in enumerate(tiers):
        last = k == len(tiers) - 1
        pw = 3.5 if n <= 2 else 3.2
        qw = pw - 0.64
        if _lines(question, "headline", q_pt, qw, 1.0) > 6 and not last:
            continue
        q_h = _h(question, "headline", q_pt, qw, 1.0)
        plate_need = 0.3 + 0.34 + q_h + 0.32
        aw = min(2.5, max(1.3, max(_w1(b["answer"], "body_semibold", a_pt) for b in br) + 0.1,
                          _caps_w(tag) + 0.04 if any(b["rec"] for b in br) else 0.0))
        if any(_lines(b["answer"], "body_semibold", a_pt, aw, 1.05) > 2 for b in br) and not last:
            continue
        a_h = max(_h(b["answer"], "body_semibold", a_pt, aw, 1.05) for b in br)
        node_d = 0.42 if n <= 2 else 0.36
        x_node = L + pw
        cw = 4.6
        fan = (R - cw - 0.34 - aw) - (x_node + node_d / 2)
        cw += max(0.0, min(1.0, fan - 1.9))           # a short answer column gives its room to the outcomes
        iw = cw - 0.6
        if any(_lines(b["then"], "body_semibold", t_pt, iw, 1.1) > 3 or
               (b["note"] and _lines(b["note"], "body", n_pt, iw, 1.15) > 3) for b in br) and not last:
            continue
        pad = 0.28 if n <= 2 else 0.2 if n == 3 else 0.17
        low = {2: 1.3, 3: 0.96}.get(n, 0.8)
        ths = [_h(b["then"], "body_semibold", t_pt, iw, 1.1) for b in br]
        nhs = [(_h(b["note"], "body", n_pt, iw, 1.15) if b["note"] else 0.0) for b in br]
        blocks = [th + ((0.08 + nh) if nh else 0.0) for th, nh in zip(ths, nhs)]
        hs = [max(low, bl + 2 * pad) for bl in blocks]
        gap = 0.3 if n <= 2 else 0.22 if n == 3 else 0.15
        total = sum(hs) + gap * (n - 1)
        tight = total > room or plate_need > room
        if tight and not last:
            continue
        if tight:
            if strict:
                return None
            gap = 0.1
            squeeze = min(1.0, (room - gap * (n - 1)) / sum(hs))
            hs = [h * squeeze for h in hs]
            total = sum(hs) + gap * (n - 1)
        x_card = R - cw
        return {"n": n, "q_pt": q_pt, "a_pt": a_pt, "t_pt": t_pt, "n_pt": n_pt, "pw": pw, "qw": qw, "q_h": q_h,
                "top": top, "room": room, "plate_h": min(room, max(plate_need, 0.5 * total, 1.5)), "aw": aw, "a_h": a_h, "node_d": node_d,
                "x_node": x_node, "cw": cw, "iw": iw, "x_card": x_card, "x_j": x_card - 0.22 - aw - 0.12,
                "pad": pad, "ths": ths, "nhs": nhs, "blocks": blocks, "hs": hs, "gap": gap, "total": total, "tight": tight}
    return None


@kind("decision_tree", group="diagram",
      purpose="Lay out one question and where each answer to it leads, with the path you recommend lit.",
      use_when="A decision with two to four possible answers, each leading to a different next step: an "
               "if-this-then-that for a design choice, a rollout order or a buying decision. Mark one branch "
               "`recommended`. `variant: paths` sets the question across the top with the answers dropping beneath.",
      required=["headline", "question", "branches"], optional=["kicker", "source", "labels"],
      limits={"branches": [2, 4], "question_words": 16, "answer_words": 4, "then_words": 10, "note_words": 14},
      motion="The question plate rises, then each branch in turn: its curve draws out of the decision node, the answer "
             "fades onto it and the outcome card lands. Light keeps running along the recommended path.",
      original="tree", signature={"question", "branches"}, aliases=("choice_tree", "if_then"))
def decision_tree(spec: dict, ctx: Ctx):
    """The question on a plate at the left; its answers fan out on S-curves, each named on its own run, into outcome
    cards at the right. The recommended branch is lit and light runs along it."""
    br = clamp_items(_branches(spec), 2, 4, ctx, "decision_tree.branches")
    rec = ctx.deck.add("decision_tree", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    _head(rec, spec, m)
    question = str(spec.get("question") or "")
    if not br:
        source_line(rec, spec.get("source"))
        return rec
    p = _tree_plan(br, question, _top(spec), tag=_label(spec, "recommended"))
    _some(ctx, br, lambda b: b["note"], "branches", "a note")
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: this decision tree holds more words than it sets well (a question of "
                            "16 words, answers of 4, outcomes of 10, notes of 14); it is set as small as it goes - shorten it")
    n, hs, gap = p["n"], p["hs"], p["gap"]
    any_rec = any(b["rec"] for b in br)
    cy = p["top"] + p["room"] / 2 - 0.04
    y0 = cy - p["total"] / 2
    ys, y = [], y0
    for h in hs:
        ys.append(y)
        y += h + gap
    # ---- the question
    pw, ph = p["pw"], p["plate_h"]
    plate = c.panel(L, cy - ph / 2, pw, ph, name="Question Plate")
    blk = 0.34 + p["q_h"]
    ty = cy - blk / 2
    q_lab = _caps(c, L + 0.32, ty, p["qw"], _label(spec, "question"), name="Question Label", color=c.accent_text,
                  container=plate.id)
    q_txt = c.text(L + 0.32, ty + 0.34, p["qw"], p["q_h"] + 0.06, question, name="Question", size=p["q_pt"],
                   min_size=min(p["q_pt"], 14), font_role="headline", line_spacing=1.0, max_lines=6, balance=False,
                   container=plate.id)
    nd = p["node_d"]
    node = c.ring(p["x_node"], cy, nd, name="Decision Node", kind="disc", color=c.s["brand"], role="diagram")[0]
    halo = living.halo(c, None, node, color=c.s["brand"], pad=0.06) if not any_rec else None
    # ---- the branches
    lit = c.s["accent"]
    x_j, x_card, cw, iw, aw = p["x_j"], p["x_card"], p["cw"], p["iw"], p["aw"]
    origin = (p["x_node"] + nd / 2 + 0.03, cy)
    made = []
    for i, b in enumerate(br):
        yc = ys[i] + hs[i] / 2
        path = living.s_curve(origin, (x_j, yc), "h", 0.5).then(living.Path.line((x_j, yc), (x_card - 0.05, yc)))
        if b["rec"]:
            link = living.link(c, path, name=f"Branch {i + 1} Link", color=lit, width=2.4, role="diagram")
        elif any_rec:
            link = living.link(c, path, name=f"Branch {i + 1} Link", color=c.s["text_muted"], width=1.25, lit=False,
                               alpha=80, role="diagram")
        else:
            link = living.link(c, path, name=f"Branch {i + 1} Link", color=c.s["brand"], width=1.6, role="diagram")
        ans = c.text(x_j + 0.12, yc - 0.08 - p["a_h"] - 0.04, aw, p["a_h"] + 0.04, b["answer"], name=f"Branch {i + 1} Answer",
                     size=p["a_pt"], min_size=min(p["a_pt"], 11), font_role="body_semibold", line_spacing=1.05,
                     color=c.accent_text if b["rec"] else c.s["text"], anchor="b", max_lines=2, balance=False)
        card = feature_panel(c, x_card, ys[i], cw, hs[i], name=f"Branch {i + 1} Outcome") if b["rec"] else \
            c.panel(x_card, ys[i], cw, hs[i], name=f"Branch {i + 1} Outcome")
        ink, sec = (WHITE, WHITE) if b["rec"] else (c.s["text"], c.s["text_secondary"])
        th, nh = p["ths"][i], p["nhs"][i]
        by = ys[i] + max(0.08, (hs[i] - p["blocks"][i]) / 2)
        els = []
        tag = _caps(c, x_j + 0.12, yc + 0.08, aw, _label(spec, "recommended"), name=f"Branch {i + 1} Tag",
                    color=c.accent_text) if b["rec"] else None
        els.append(c.text(x_card + 0.3, by, iw, th + 0.04, b["then"], name=f"Branch {i + 1} Outcome Text", size=p["t_pt"],
                          min_size=min(p["t_pt"], 10.5), font_role="body_semibold", color=ink, line_spacing=1.1,
                          max_lines=3, balance=False, container=card.id))
        if b["note"]:
            els.append(c.text(x_card + 0.3, by + th + 0.08, iw, nh + 0.04, b["note"], name=f"Branch {i + 1} Note",
                              size=p["n_pt"], min_size=min(p["n_pt"], 10.5), color=sec, line_spacing=1.15, max_lines=3,
                              balance=False, container=card.id))
        made.append((b, path, link, ans, tag, card, els))
    # ---- motion: the question, the node, then each branch top to bottom; light on the recommended path
    m.add(plate, "float_up", "after", dur=520, offset=0.02)
    m.add(q_lab, "fade", "with", delay=120, dur=350)
    m.add(q_txt, "fade", "with", delay=160, dur=420)
    m.add(node, "zoom_fade", "after", dur=380, scale_from=0.4, level="subtle")
    living.animate_halo(m, halo, delay=200)
    for i, (b, path, link, ans, tag, card, els) in enumerate(made):
        lvl = "subtle" if b["rec"] or not any_rec else "standard"
        m.add(link, "wipe", "after" if i == 0 else m.step, direction="left", dur=560, level=lvl)
        m.add(ans, "fade", "with", delay=260, dur=380, level=lvl)
        m.add(tag, "fade", "with", delay=320, dur=380, level=lvl)
        m.add(card, "zoom_fade" if b["rec"] else "float_up", "with", delay=380, dur=560, scale_from=0.94, offset=0.02,
              level=lvl)
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=480 + j * 80, dur=380, level=lvl)
    for i, (b, path, link, ans, tag, card, els) in enumerate(made):
        if b["rec"] or not any_rec:
            living.packets(c, m, path, name=f"Branch {i + 1} Light", count=1, tail=2, speed=1.7, t0=0.4,
                           delay=400 + 700 * i if not any_rec else 400, rest=900 + 300 * i,
                           avoid=[_text_box(ans), _box(node, 0.05)] + ([_box(tag, 0.04)] if tag is not None else []))
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ decision_tree: paths
_PATH_TIERS = ((28, 18, 20, 15), (26, 17, 19, 14.5), (24, 16, 18, 14), (22, 15, 17, 13.5), (20, 14, 16, 13),
               (19, 13.5, 15, 12.5), (18, 13, 14, 12))
_PATH_START = {2: 0, 3: 1, 4: 3}


def _paths_plan(spec: dict):
    """The columns' geometry, or None: two to four answers of one line each, outcomes of up to three lines and notes
    on every branch or on none, under a question of one or two lines."""
    br, question = _branches(spec), str(spec.get("question") or "")
    n = len(br)
    if not 2 <= n <= 4 or n != len(spec.get("branches") or []) or not question.strip():
        return None
    if any(not b["answer"].strip() or not b["then"].strip() for b in br):
        return None
    notes = [bool(b["note"]) for b in br]
    if any(notes) != all(notes):
        return None
    any_rec = any(b["rec"] for b in br)
    gap = 0.32 if n <= 3 else 0.26
    cw = (CW - gap * (n - 1)) / n
    if any_rec and _caps_w(_label(spec, "recommended")) > cw + gap - 0.5:
        return None                                   # the tag beside the lit drop would reach the next one
    top = _top(spec)
    room = FLOOR - top
    iw = cw - 0.56
    for q_pt, a_pt, t_pt, n_pt in _PATH_TIERS[_PATH_START[n]:]:
        qw = CW - 0.64
        if _lines(question, "headline", q_pt, qw, 1.0) > 2:
            continue
        q_h = _h(question, "headline", q_pt, qw, 1.0)
        plate_h = 0.22 + 0.3 + q_h + 0.24
        pill_w = max(_w1(b["answer"], "body_semibold", a_pt) for b in br) + 0.56
        if pill_w > cw - 0.16:
            continue
        pill_h = round(a_pt * 1.25 / 72 + 0.22, 3)
        if any(_lines(b["then"], "body_semibold", t_pt, iw, 1.1) > 3 for b in br):
            continue
        if notes[0] and any(_lines(b["note"], "body", n_pt, iw, 1.15) > 3 for b in br):
            continue
        th = max(_h(b["then"], "body_semibold", t_pt, iw, 1.1) for b in br)
        nh = max(_h(b["note"], "body", n_pt, iw, 1.15) for b in br) if notes[0] else 0.0
        block = th + ((0.08 + nh) if nh else 0.0)
        ch = max(1.05 if n <= 2 else 0.95, block + 0.5)
        drop = room - plate_h - ch
        stem = 0.2
        if drop - stem - pill_h < 0.9:                 # the lit drop under the answer needs room to carry light
            continue
        drop = min(drop, stem + pill_h + 1.4)
        return {"top": top, "room": room, "br": br, "n": n, "q_pt": q_pt, "a_pt": a_pt, "t_pt": t_pt, "n_pt": n_pt, "gap": gap, "cw": cw, "iw": iw,
                "qw": qw, "q_h": q_h, "plate_h": plate_h, "pill_w": min(pill_w, cw - 0.16), "pill_h": pill_h, "th": th,
                "nh": nh, "block": block, "ch": ch, "drop": drop, "stem": stem, "any_rec": any_rec}
    return None


@form("decision_tree", "paths", original="tree", fits=lambda s: _paths_plan(s) is not None)
def decision_tree_paths(spec: dict, ctx: Ctx):
    """The question across the top; each answer drops straight down from a pill to its outcome card, so the answers read
    side by side. The recommended column is lit and light runs down it."""
    p = _paths_plan(spec)
    if p is None:
        return hand_back("decision_tree", spec, ctx, "decision_tree 'paths' holds 2-4 branches with one-line answers, "
                         "short outcomes and notes on all or none; drawn as a tree")
    rec = ctx.deck.add("decision_tree", "Title Only")
    rec.meta["variant"] = "paths"
    c, m = rec.canvas, Motion(rec, ctx)
    _head(rec, spec, m)
    br, n, cw, iw, gap = p["br"], p["n"], p["cw"], p["iw"], p["gap"]
    any_rec = p["any_rec"]
    total = p["plate_h"] + p["drop"] + p["ch"]
    y0 = p["top"] + max(0.0, (p["room"] - total) / 2) * 0.7
    plate = c.panel(L, y0, CW, p["plate_h"], name="Question Plate")
    q_lab = _caps(c, L + 0.32, y0 + 0.22, p["qw"], _label(spec, "question"), name="Question Label", color=c.accent_text,
                  container=plate.id)
    q_txt = c.text(L + 0.32, y0 + 0.52, p["qw"], p["q_h"] + 0.06, spec["question"], name="Question", size=p["q_pt"],
                   min_size=p["q_pt"], font_role="headline", line_spacing=1.0, max_lines=2, balance=False,
                   container=plate.id)
    y_top = y0 + p["plate_h"]
    y_pill = y_top + p["stem"]
    y_card = y_top + p["drop"]
    lit = c.s["accent"]
    made = []
    for i, b in enumerate(br):
        x = L + i * (cw + gap)
        xc = x + cw / 2
        hot = b["rec"]
        color, width, on = (lit, 2.2, True) if hot else ((c.s["text_muted"], 1.25, False) if any_rec else (c.s["brand"], 1.6, True))
        stem = living.link(c, living.Path.line((xc, y_top + 0.02), (xc, y_pill)), name=f"Answer {i + 1} Stem", color=color,
                           width=width, lit=on, alpha=None if on else 80, role="diagram")
        drop_path = living.Path.line((xc, y_pill + p["pill_h"]), (xc, y_card - 0.06))
        drop = living.link(c, drop_path, name=f"Answer {i + 1} Drop", color=color, width=width, lit=on,
                           alpha=None if on else 80, tail="triangle", role="diagram")
        pw = p["pill_w"]
        if hot:
            pill = c.shape("roundRect", xc - pw / 2, y_pill, pw, p["pill_h"], name=f"Answer {i + 1} Pill", role="panel",
                           fill=c.s["brand"], adj={"adj": 50000})
            a_ink = c.ink(c.s["brand"])
        else:
            pill = c.panel(xc - pw / 2, y_pill, pw, p["pill_h"], name=f"Answer {i + 1} Pill", radius=p["pill_h"] / 2)
            a_ink = c.s["text"]
        ans = c.text(xc - pw / 2 + 0.22, y_pill, pw - 0.44, p["pill_h"], b["answer"], name=f"Answer {i + 1}",
                     size=p["a_pt"], min_size=p["a_pt"], font_role="body_semibold", color=a_ink, align="ctr",
                     anchor="ctr", max_lines=1, container=pill.id)
        card = feature_panel(c, x, y_card - 0.12, cw, p["ch"] + 0.12, name=f"Outcome {i + 1}") if hot else \
            c.panel(x, y_card, cw, p["ch"], name=f"Outcome {i + 1}")
        ink, sec = (WHITE, WHITE) if hot else (c.s["text"], c.s["text_secondary"])
        by = y_card + (p["ch"] - p["block"]) / 2
        els = []
        tag = None
        if hot:
            # the tag names the lit drop, beside it at mid-height: on its right, or on its left in the last column
            ty = y_pill + p["pill_h"] + (y_card - y_pill - p["pill_h"]) / 2 - 0.12
            tw = _caps_w(_label(spec, "recommended"))
            left = i == n - 1
            tag = _caps(c, xc - 0.16 - tw if left else xc + 0.16, ty, tw, _label(spec, "recommended"),
                        name=f"Answer {i + 1} Tag", color=c.accent_text, align="r" if left else "l")
        els.append(c.text(x + 0.28, by, iw, p["th"] + 0.04, b["then"], name=f"Outcome {i + 1} Text", size=p["t_pt"],
                          min_size=p["t_pt"], font_role="body_semibold", color=ink, line_spacing=1.1, max_lines=3,
                          balance=False, container=card.id))
        if b["note"]:
            els.append(c.text(x + 0.28, by + p["th"] + 0.08, iw, p["nh"] + 0.04, b["note"], name=f"Outcome {i + 1} Note",
                              size=p["n_pt"], min_size=p["n_pt"], color=sec, line_spacing=1.15, max_lines=3,
                              balance=False, container=card.id))
        made.append((b, stem, drop, drop_path, pill, ans, tag, card, els))
    m.add(plate, "float_up", "after", dur=520, offset=0.02)
    m.add(q_lab, "fade", "with", delay=120, dur=350)
    m.add(q_txt, "fade", "with", delay=160, dur=420)
    for i, (b, stem, drop, _dp, pill, ans, tag, card, els) in enumerate(made):
        lvl = "subtle" if b["rec"] or not any_rec else "standard"
        m.add(stem, "wipe", "after" if i == 0 else m.step, direction="top", dur=260, level=lvl)
        m.add(pill, "zoom_fade", "with", delay=180, dur=420, scale_from=0.6, level=lvl)
        m.add(ans, "fade", "with", delay=260, dur=360, level=lvl)
        m.add(drop, "wipe", "with", direction="top", delay=420, dur=480, level=lvl)
        m.add(tag, "fade", "with", delay=600, dur=380, level=lvl)
        m.add(card, "zoom_fade" if b["rec"] else "float_up", "with", delay=700, dur=560, scale_from=0.94, offset=0.02,
              level=lvl)
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=820 + j * 80, dur=380, level=lvl)
    for i, (b, stem, drop, dp, pill, ans, tag, card, els) in enumerate(made):
        if b["rec"] or not any_rec:
            living.packets(c, m, dp, name=f"Answer {i + 1} Light", count=1, tail=2, speed=1.0, t0=0.6,
                           delay=400 + (500 * i if not any_rec else 0), rest=900 + 250 * i,
                           avoid=[_box(tag, 0.02)] if tag is not None else ())
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== scenarios
def _pct(v):
    """A likelihood as a whole percentage (60, '60%', 0.6), or None when it is given as a word."""
    if v is None or v == "" or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        if 0 < f < 1:
            f *= 100
        return max(0, min(100, int(round(f))))
    mt = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*%?\s*", str(v))
    return max(0, min(100, int(round(float(mt.group(1).replace(",", ".")))))) if mt else None


def _likely(v) -> str:
    """What a layout writes for a likelihood: '60%' for a number, the word as given otherwise."""
    p = _pct(v)
    return f"{p}%" if p is not None else ("" if v in (None, "") or isinstance(v, bool) else str(v).strip())


def _scenarios(spec: dict) -> list[dict]:
    out = []
    for s in spec.get("scenarios") or []:
        if isinstance(s, dict):
            v = s.get("value")
            out.append({"name": str(s.get("name") or s.get("title") or ""), "text": str(s.get("text") or ""),
                        "value": "" if v in (None, "") else str(v), "likely": _likely(s.get("likelihood")),
                        "pct": _pct(s.get("likelihood")), "base": bool(s.get("base") or s.get("highlight"))})
    return _first_only(out, "base")


# (name, text, value) sizes, largest first
_FAN_TIERS = ((22, 16, 40), (20, 15, 36), (19, 14.5, 32), (18, 14, 30), (17, 13.5, 28), (16, 13, 26), (15, 12.5, 24),
              (14, 12, 22), (13, 11, 20))
_FAN_START = {2: 0, 3: 2}
X_TODAY = L + 1.6                   # where the fan leaves from; the past runs in from the margin


def _fan_plan(sc: list, top: float, strict: bool = False, base_word: str = WORDS["base"]):
    """The fan's geometry: where its paths end, the value column, the label blocks and their sizes; the smallest set
    marked tight when nothing fits (None when `strict`)."""
    n = len(sc)
    room = FLOOR - top
    vals = any(s["value"] for s in sc)
    pitch = min(2.0, room / n)
    tiers = _FAN_TIERS[_FAN_START.get(n, 4):]
    for k, (n_pt, t_pt, v_pt) in enumerate(tiers):
        last = k == len(tiers) - 1
        vw = (max(_w1(s["value"], "headline", v_pt) for s in sc if s["value"]) + 0.06) if vals else 0.0
        if vw > 2.2 and not last:
            continue
        v_h = v_pt * 1.05 / 72 + 0.06
        for lw in (4.2, 4.7, 5.2):
            x_lab = R - lw
            x_val = x_lab - (vw + 0.22 if vals else 0.0)
            x_e = x_val - 0.3
            if x_e - X_TODAY < 2.6:
                break
            if any(_lines(s["name"], "body_semibold", n_pt, lw, 1.05) > 2 or
                   (s["text"] and _lines(s["text"], "body", t_pt, lw, 1.15) > 3) for s in sc):
                continue
            nhs = [_h(s["name"], "body_semibold", n_pt, lw, 1.05) for s in sc]
            ths = [(_h(s["text"], "body", t_pt, lw, 1.15) if s["text"] else 0.0) for s in sc]
            blocks = [(0.28 if s["base"] else 0.0) + nh + ((0.06 + th) if th else 0.0) for s, nh, th in zip(sc, nhs, ths)]
            if max(blocks) <= pitch - 0.12 and (not vals or v_h <= pitch - 0.12):
                return {"n": n, "top": top, "room": room, "pitch": pitch, "n_pt": n_pt, "t_pt": t_pt, "v_pt": v_pt,
                        "vals": vals, "vw": vw, "v_h": v_h, "lw": lw, "x_lab": x_lab, "x_val": x_val, "x_e": x_e,
                        "nhs": nhs, "ths": ths, "blocks": blocks, "tight": False}
        if last:
            if strict:
                return None
            lw = 5.2
            x_lab = R - lw
            x_val = x_lab - (vw + 0.22 if vals else 0.0)
            nhs = [min(_h(s["name"], "body_semibold", n_pt, lw, 1.05), 0.45) for s in sc]
            ths = [(min(_h(s["text"], "body", t_pt, lw, 1.15), 0.6) if s["text"] else 0.0) for s in sc]
            blocks = [(0.28 if s["base"] else 0.0) + nh + ((0.06 + th) if th else 0.0) for s, nh, th in zip(sc, nhs, ths)]
            return {"n": n, "top": top, "room": room, "pitch": pitch, "n_pt": n_pt, "t_pt": t_pt, "v_pt": v_pt,
                    "vals": vals, "vw": vw, "v_h": v_h, "lw": lw, "x_lab": x_lab, "x_val": x_val, "x_e": x_val - 0.3,
                    "nhs": nhs, "ths": ths, "blocks": blocks, "tight": True}
    return None


@kind("scenarios", group="narrative",
      purpose="Show the futures a plan could run into, side by side, with the one you plan for marked.",
      use_when="A forecast, a business case or a risk discussion with two to four scenarios, listed from best to "
               "worst. Mark the one you plan around `base: true`; give each a `value` (a number for the outcome) and a "
               "`likelihood` if you have them. `variant: cards` sets them as cards with a likelihood meter on each.",
      required=["headline", "scenarios"], optional=["kicker", "source", "labels"],
      limits={"scenarios": [2, 4], "name_words": 4, "text_words": 16, "value_chars": 7},
      motion="The past draws in to the point marked today; then each path fans out to its scenario, which lands with "
             "its value and words. Light keeps running out along the base case.",
      original="fan", signature={"scenarios"}, aliases=("what_if", "outlook"))
def scenarios(spec: dict, ctx: Ctx):
    """From one point marked today, a path for each scenario fans out to its value and words, the best rising and the
    worst falling, with a wash of light over the spread. The base case is lit and light runs along it."""
    sc = clamp_items(_scenarios(spec), 2, 4, ctx, "scenarios.scenarios")
    rec = ctx.deck.add("scenarios", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    _head(rec, spec, m)
    if not sc:
        source_line(rec, spec.get("source"))
        return rec
    p = _fan_plan(sc, _top(spec))
    _some(ctx, sc, lambda x: x["likely"], "scenarios", "a likelihood")
    _some(ctx, sc, lambda x: x["text"], "scenarios", "a line of text")
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these scenarios hold more words than the fan sets well (names of 4 "
                            "words, text of 16, values of 7 characters); they are set as small as they go - shorten them")
    if p["vals"] and not all(s["value"] for s in sc):
        ctx.warnings.append(f"slide {ctx.slide_no}: only some scenarios carry a value; give every scenario one, or none")
    n, pitch = p["n"], p["pitch"]
    lit, quiet = c.s["accent"], c.s["text_muted"]
    any_base = any(s["base"] for s in sc)
    y_first = p["top"] + (p["room"] - pitch * n) / 2
    ys = [y_first + (i + 0.5) * pitch for i in range(n)]
    y_now = (ys[0] + ys[-1]) / 2
    x_e = p["x_e"]
    r_now, d_end = 0.22, 0.28
    o = (X_TODAY + r_now + 0.03, y_now)
    paths = [living.s_curve(o, (x_e - d_end / 2 - 0.05, y), "h", 0.55) for y in ys]
    # ---- the spread between the best and the worst: a wash of light, from nothing at today to the ends
    best, worst = paths[0], paths[-1].reversed()
    cmds = [("M", best.start)] + [("C",) + seg for seg in best.segs] + [("L", worst.start)] + \
        [("C",) + seg for seg in worst.segs] + [("Z",)]
    wash = _freeform(c, cmds, name="Scenario Spread",
                     fill_raw=fx.linear([(_lit(c), 0, 0), (_lit(c), 72, 15 if c.dark else 10),
                                         (_lit(c), 100, 5 if c.dark else 3)], 0))
    # ---- the past, the point marked today
    past = c.shape("rect", L, y_now - 0.02, X_TODAY - r_now - 0.06 - L, 0.04, name="The Past", role="decor",
                   overlap_ok=True, line_raw=NOLINE, fill_raw=fx.linear([(_lit(c), 0, 0), (_lit(c), 100, 85)], 0))
    now = c.ring(X_TODAY, y_now, 2 * r_now, name="Today", kind="foundational", color=c.s["brand"], thickness=0.22,
                 role="diagram")[0]
    now_lab = _caps(c, X_TODAY - 0.9, y_now - r_now - 0.36, 1.8, _label(spec, "today"), name="Today Label",
                    color=c.accent_text, align="ctr")
    made = []
    for i, s in enumerate(sc):
        y, path = ys[i], paths[i]
        if s["base"]:
            link = living.link(c, path, name=f"Scenario {i + 1} Path", color=lit, width=2.4, role="diagram")
        elif any_base:
            link = living.link(c, path, name=f"Scenario {i + 1} Path", color=quiet, width=1.3, lit=False, dash="dash",
                               alpha=85, role="diagram")
        else:
            link = living.link(c, path, name=f"Scenario {i + 1} Path", color=c.s["brand"], width=1.6, role="diagram")
        if s["base"]:
            end = c.ring(x_e, y, d_end + 0.06, name=f"Scenario {i + 1} End", kind="disc", color=_lit(c), role="diagram")[0]
            glow = living.halo(c, None, end, color=_lit(c), pad=0.06)
        else:
            end = c.ring(x_e, y, d_end, name=f"Scenario {i + 1} End", kind="foundational", color=c.s["brand"],
                         thickness=0.24, role="diagram")[0]
            glow = None
        # the likelihood rides the path's last stretch, on the side away from the curve
        like = None
        if s["likely"]:
            up = y <= y_now + 0.01
            ly = y - 0.1 - 0.24 if up else y + 0.1
            like = c.text(x_e - d_end / 2 - 1.45, ly, 1.3, 0.24, s["likely"], name=f"Scenario {i + 1} Likelihood",
                          size=12, min_size=10.5, font_role="body_semibold", align="r", anchor="ctr", max_lines=1,
                          color=c.accent_text if s["base"] else c.s["text_secondary"], balance=False)
        val = None
        if s["value"]:
            val = c.text(p["x_val"], y - p["v_h"] / 2, p["vw"], p["v_h"], s["value"], name=f"Scenario {i + 1} Value",
                         size=p["v_pt"], min_size=min(p["v_pt"], 18), font_role="headline", align="r", anchor="ctr",
                         max_lines=1, line_spacing=0.95, color=c.accent_text if s["base"] else None,
                         number=not s["base"], autofit=False, balance=False)
        by = y - p["blocks"][i] / 2
        els = []
        if s["base"]:
            els.append(_caps(c, p["x_lab"], by, p["lw"], _label(spec, "base"), name=f"Scenario {i + 1} Tag",
                             color=c.accent_text))
            by += 0.28
        els.append(c.text(p["x_lab"], by, p["lw"], p["nhs"][i] + 0.04, s["name"], name=f"Scenario {i + 1} Name",
                          size=p["n_pt"], min_size=min(p["n_pt"], 10.5), font_role="body_semibold", line_spacing=1.05,
                          max_lines=2, balance=False))
        if s["text"]:
            els.append(c.text(p["x_lab"], by + p["nhs"][i] + 0.06, p["lw"], p["ths"][i] + 0.04, s["text"],
                              name=f"Scenario {i + 1} Text", size=p["t_pt"], min_size=min(p["t_pt"], 10.5),
                              color=c.s["text_secondary"], line_spacing=1.15, max_lines=3, balance=False))
        made.append((s, path, link, end, glow, like, val, els))
    # ---- motion
    m.add(past, "wipe", "after", direction="left", dur=600)
    m.add(now, "zoom_fade", "after", dur=420, scale_from=0.4, level="subtle")
    m.add(now_lab, "fade", "with", delay=150, dur=350)
    m.add(wash, "fade", "with", delay=300, dur=900)
    for i, (s, path, link, end, glow, like, val, els) in enumerate(made):
        lvl = "subtle" if s["base"] or not any_base else "standard"
        m.add(link, "wipe", "after" if i == 0 else m.step, direction="left", dur=650, level=lvl)
        m.add(end, "zoom_fade", "with", delay=520, dur=380, scale_from=0.4, level=lvl)
        living.animate_halo(m, glow, delay=700)
        m.add(like, "fade", "with", delay=560, dur=350, level=lvl)
        m.add(val, "zoom_fade", "with", delay=600, dur=480, scale_from=0.85, level=lvl)
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=660 + j * 80, dur=380, level=lvl)
    for i, (s, path, link, end, glow, like, val, els) in enumerate(made):
        if s["base"] or not any_base:
            living.packets(c, m, path, name=f"Scenario {i + 1} Light", count=1, tail=2, speed=1.6, t0=0.45,
                           delay=500 + (600 * i if not any_base else 0), rest=1000 + 300 * i,
                           avoid=[_box(now, 0.06), _box(end, 0.06)] + ([_text_box(like)] if like is not None else []))
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ scenarios: cards
_CARD_TIERS = ((26, 48, 17), (24, 44, 16), (22, 40, 15), (21, 36, 14.5), (20, 34, 14), (19, 32, 13.5), (18, 30, 13))
_CARD_START = {2: 0, 3: 1, 4: 3}


def _cards_plan(spec: dict):
    """The cards' sizes, or None: two to four scenarios, each with a name, a line of text and a likelihood given as a
    number (the meter shows a share), with values on all or none."""
    sc = _scenarios(spec)
    n = len(sc)
    if not 2 <= n <= 4 or n != len(spec.get("scenarios") or []):
        return None
    if any(not s["name"].strip() or not s["text"].strip() for s in sc):
        return None
    vals, likes = [bool(s["value"]) for s in sc], [bool(s["likely"]) for s in sc]
    if any(vals) != all(vals) or not all(likes) or any(s["pct"] is None for s in sc):
        return None
    top = _top(spec)
    room = FLOOR - top
    gap = 0.3
    cw = (CW - gap * (n - 1)) / n
    iw = cw - 0.6
    if _caps_w(_label(spec, "likelihood")) > iw - 0.72:
        return None
    for tier_pt, val_pt, text_pt in _CARD_TIERS[_CARD_START[n]:]:
        # names keep to one line across the cards: the name alone gives up to 3pt for it, else it takes two lines
        name_pt = next((pt for pt in (tier_pt, tier_pt - 1, tier_pt - 2, tier_pt - 3)
                        if all(_lines(s["name"], "headline", pt, iw, 1.0) == 1 for s in sc)), tier_pt)
        if any(_lines(s["name"], "headline", name_pt, iw, 1.0) > 2 for s in sc):
            continue
        if vals[0] and any(_w1(s["value"], "headline", val_pt) > iw for s in sc):
            continue
        if any(_lines(s["text"], "body", text_pt, iw, 1.18) > 5 for s in sc):
            continue
        nh = max(_h(s["name"], "headline", name_pt, iw, 1.0) for s in sc)
        vh = val_pt * 1.22 / 72 + 0.04 if vals[0] else 0.0
        th = max(_h(s["text"], "body", text_pt, iw, 1.18) for s in sc)
        meter = 0.56 if likes[0] else 0.0
        need = 0.3 + 0.3 + nh + ((0.14 + vh) if vh else 0.0) + 0.16 + th + ((0.3 + meter) if meter else 0.0) + 0.32
        # a short set stands taller (the meter keeps to the foot), so two cards do not float as a band mid-slide
        ch = max(need, min(room - 0.34, 3.0 if n <= 2 else 2.8))
        if need + 0.34 <= room:
            return {"sc": sc, "n": n, "top": top, "room": room, "gap": gap, "cw": cw, "iw": iw, "name_pt": name_pt,
                    "val_pt": val_pt, "text_pt": text_pt, "nh": nh, "vh": vh, "th": th, "meter": meter, "ch": ch,
                    "vals": vals[0], "likes": likes[0]}
    return None


@form("scenarios", "cards", original="fan", fits=lambda s: _cards_plan(s) is not None)
def scenarios_cards(spec: dict, ctx: Ctx):
    """The scenarios as cards side by side, each with its name, a large value, a line on what happens and a small meter
    of how likely it is. The base case is raised and lit, and lands last."""
    p = _cards_plan(spec)
    if p is None:
        return hand_back("scenarios", spec, ctx, "scenarios 'cards' holds 2-4 scenarios with short text, a likelihood "
                         "(as a number) on each and values on all or none; drawn as a fan")
    rec = ctx.deck.add("scenarios", "Title Only")
    rec.meta["variant"] = "cards"
    c, m = rec.canvas, Motion(rec, ctx)
    _head(rec, spec, m)
    sc, n, cw, iw, gap, ch = p["sc"], p["n"], p["cw"], p["iw"], p["gap"], p["ch"]
    top = p["top"] + (p["room"] - ch) / 2 + 0.04
    made = []
    for i, s in enumerate(sc):
        x = L + i * (cw + gap)
        hot = s["base"]
        card = feature_panel(c, x, top - 0.17, cw, ch + 0.34, name=f"Scenario {i + 1}") if hot else \
            c.panel(x, top, cw, ch, name=f"Scenario {i + 1}")
        on = {"container": card.id}
        ink, sec = (WHITE, WHITE) if hot else (c.s["text"], c.s["text_secondary"])
        tone = WHITE if hot else _lit(c)
        y = top + 0.3
        idx = f"{i + 1:02d}" + (f"   {plain(_label(spec, 'base')).upper()}" if hot else "")
        els = [_caps(c, x + 0.3, y, iw, idx, name=f"Scenario {i + 1} Index", color=WHITE if hot else c.accent_text, **on)]
        y += 0.3
        els.append(c.text(x + 0.3, y, iw, p["nh"] + 0.04, s["name"], name=f"Scenario {i + 1} Name", size=p["name_pt"],
                          min_size=p["name_pt"], font_role="headline", color=ink, line_spacing=1.0, max_lines=2,
                          balance=False, **on))
        y += p["nh"]
        if p["vals"]:
            y += 0.14
            els.append(c.text(x + 0.3, y, iw, p["vh"], s["value"], name=f"Scenario {i + 1} Value", size=p["val_pt"],
                              min_size=p["val_pt"], font_role="headline", color=WHITE if hot else None, number=not hot,
                              line_spacing=0.95, max_lines=1, autofit=False, balance=False, **on))
            y += p["vh"]
        y += 0.16
        els.append(c.text(x + 0.3, y, iw, p["th"] + 0.04, s["text"], name=f"Scenario {i + 1} Text", size=p["text_pt"],
                          min_size=p["text_pt"], color=sec, line_spacing=1.18, max_lines=5, **on))   # balanced: no widow
        meter = []
        if p["likes"]:
            my = top + ch - 0.32 - p["meter"]
            meter.append(_caps(c, x + 0.3, my, iw - 0.72, _label(spec, "likelihood"), name=f"Scenario {i + 1} Likelihood Label",
                               color=WHITE if hot else c.s["text_secondary"], **on))
            meter.append(c.text(x + 0.3 + iw - 0.66, my - 0.04, 0.66, 0.3, s["likely"], name=f"Scenario {i + 1} Likelihood",
                                size=15, min_size=15, font_role="body_semibold", color=ink, align="r", anchor="ctr",
                                max_lines=1, autofit=False, balance=False, **on))
            ty, t = my + 0.4, 0.09
            col = WHITE if hot else c.s["text_muted"]
            meter.append(c.shape("roundRect", x + 0.3, ty, iw, t, name=f"Scenario {i + 1} Meter Track", role="decor",
                                 overlap_ok=True, adj={"adj": 50000}, line_raw=NOLINE, container=card.id,
                                 fill_raw=fx.linear([(col, 0, 30 if hot else (34 if c.dark else 24)),
                                                     (col, 100, 18 if hot else (20 if c.dark else 14))], 90)))
            fw = max(t, iw * s["pct"] / 100)
            meter.append(c.shape("roundRect", x + 0.3, ty, fw, t, name=f"Scenario {i + 1} Meter", role="decor",
                                 overlap_ok=True, adj={"adj": 50000}, line_raw=NOLINE, container=card.id,
                                 fill_raw=fx.linear([(tone, 0, 70 if not hot else 85), (tone, 100, None)], 0),
                                 effects_raw=fx.effects(fx.glow(tone, 4, 30)) if (c.dark and not hot) else None))
        made.append((card, els, meter, hot))
    order = [k for k, x in enumerate(made) if not x[3]] + [k for k, x in enumerate(made) if x[3]]
    for n_, k in enumerate(order):
        card, els, meter, hot = made[k]
        trig = m.step if (hot and ctx.trigger == "click") else ("after" if n_ == 0 or hot else "with")
        dl = n_ * 140 if trig == "with" else 0
        m.add(card, "zoom_fade" if hot else "float_up", trig, delay=dl, dur=650 if hot else 520, scale_from=0.94,
              offset=0.025, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 160 + j * 60, dur=380, level="subtle")
        for j, e in enumerate(meter):
            if e.name.endswith("Meter"):
                m.add(e, "wipe", "with", direction="left", delay=dl + 520, dur=700, level="subtle")
            else:
                m.add(e, "fade", "with", delay=dl + 380 + j * 60, dur=350)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== forces
def _forces(items) -> list[dict]:
    out = []
    for f in items or []:
        t, w = (f.get("text") or f.get("label") or f.get("name") or "", f.get("weight")) if isinstance(f, dict) else (f, None)
        try:
            w = None if w in (None, "") or isinstance(w, bool) else max(1, min(3, int(round(float(w)))))
        except (TypeError, ValueError):
            w = None
        if str(t).strip():
            out.append({"text": str(t), "weight": w})
    return out


def _min_width(text: str, role: str, pt: float, lines: int, lo: float, hi: float, ls: float = 1.1):
    """The narrowest width (to 0.05in) at which a text sets in `lines` lines or fewer; None when even `hi` cannot."""
    if _lines(text, role, pt, hi, ls) > lines:
        return None
    while hi - lo > 0.05:
        mid = (lo + hi) / 2
        if _lines(text, role, pt, mid, ls) <= lines:
            hi = mid
        else:
            lo = mid
    return hi


_ARROW_PTS = (22, 21, 20, 19, 18, 17, 16, 15, 14, 13, 12, 11)
SHAFT = 0.76                        # an arrow's shaft, as a share of its height


def _change_plate(change: str):
    """The change's plate at the head of the line: one line as wide as 6in when it goes, else two lines."""
    for c_pt in (22, 21, 20, 19, 18):
        if _w1(change, "headline", c_pt) + 0.6 <= 6.0:
            return {"pt": c_pt, "w": max(2.6, _w1(change, "headline", c_pt) + 0.6), "h": c_pt * 1.2 / 72 + 0.34}
    for c_pt in (20, 18, 16, 15):
        if _lines(change, "headline", c_pt, 4.9, 1.0) <= 2:
            return {"pt": c_pt, "w": 5.4, "h": _h(change, "headline", c_pt, 4.9, 1.0) + 0.34}
    return {"pt": 15, "w": 5.4, "h": min(1.2, _h(change, "headline", 15, 4.9, 1.0) + 0.34)}


def _arrows_plan(dr: list, rs: list, change: str, top: float, strict: bool = False):
    """The force field's geometry: the change plate, one arrow height and pitch for both sides (from the room), the
    largest words that set inside the shafts, and each arrow's length from its weight (1-3) with room for its words;
    the smallest set marked tight when nothing fits (None when `strict`)."""
    k = max(len(dr), len(rs), 1)
    x_c = L + CW / 2
    half = x_c - 0.14 - L
    plate = _change_plate(change) if change else None
    y_arrows = top + (plate["h"] + 0.3 if plate else 0.5)
    room = FLOOR - y_arrows
    gap = 0.16 if k <= 3 else 0.12
    ah = max(0.44, min(1.05 if k <= 2 else 0.9, (room - gap * (k - 1)) / k))
    head = 0.5 * ah
    t_room = SHAFT * ah - 0.06
    weighted = any(f["weight"] for f in dr + rs)
    ws = [f["weight"] or 2 for f in dr + rs]
    pts = [pt for pt in _ARROW_PTS if pt * 1.22 / 72 <= 0.86 * t_room] or [11]

    def floor_of(nds):
        return max([1.9] + [nd if w == 1 else 2 * nd - half if w == 2 else 0.0 for nd, w in zip(nds, ws)])

    # first every arrow long enough for its words on one line, at most four sizes down (2.0 review: the shortest
    # arrow alone broke onto two lines); then words on two lines where the shafts take them, as small as needed
    for one_line in (True, False):
        for j, t_pt in enumerate(pts):
            if one_line and t_pt < pts[0] - 4:
                break
            last = j == len(pts) - 1 and not one_line
            lines = 1 if one_line else 2 if 2 * t_pt * 1.12 / 72 <= t_room else 1
            needs = []
            for f in dr + rs:
                tw = _min_width(f["text"], "body_semibold", t_pt, lines, 0.5, half - head - 0.42)
                needs.append(None if tw is None else tw + head + 0.42)
            if any(x is None for x in needs) and not last:
                continue
            broken = any(x is None for x in needs)
            needs = [x or half for x in needs]
            base = floor_of(needs)
            if (base > 0.62 * half and weighted or base > half) and not last:
                continue                              # the weights would hardly differ in length: set the words smaller
            base = min(base, half)
            step = (half - base) / 2
            # without weights every arrow runs the full half, so the field starts at the margin and ends at the line
            lens = [base + (w - 1) * step for w in ws] if weighted else [half] * len(ws)
            pitch = ah + gap if k == 1 else min(ah * (2.0 if k <= 2 else 1.7), max(ah + gap, (room - ah) / (k - 1)))
            total = ah + pitch * (k - 1)
            tight = broken or total > room + 0.01
            if tight and one_line:
                continue
            if tight and strict:
                return None
            lines = 2 if 2 * t_pt * 1.12 / 72 <= t_room else 1          # the box may still take two lines
            return {"x_c": x_c, "half": half, "plate": plate, "y_arrows": y_arrows, "room": room, "t_pt": t_pt,
                    "ah": ah, "head": head, "lines": lines, "lens": lens, "pitch": pitch, "total": min(total, room),
                    "k": k, "weighted": weighted, "tight": tight}
    return None


@kind("forces", group="diagram",
      purpose="Weigh what pushes a change forward against what holds it back.",
      use_when="A change being argued for (a migration, a new policy, a vendor switch) with two to five driving and "
               "two to five restraining forces, each a short phrase with an optional `weight` of 1 to 3. Name the "
               "change in `change`. `variant: field` sets the forces as chips around the change with a count on each side.",
      required=["headline", "driving", "restraining"], optional=["change", "kicker", "source", "labels"],
      limits={"driving": [2, 5], "restraining": [2, 5], "force_words": 6, "change_words": 10, "weight": [1, 3]},
      motion="The change and its line arrive first; the driving arrows push in from the left one by one, then the "
             "restraining arrows from the right. Light keeps running down the line of the change.",
      original="arrows", signature={"driving", "restraining"}, aliases=("force_field", "push_pull"))
def forces(spec: dict, ctx: Ctx):
    """A lit line down the middle for the change, driving forces as arrows pushing in from the left and restraining
    forces pushing back from the right, each as long as its weight. Light runs down the line of the change."""
    dr = clamp_items(_forces(spec.get("driving")), 2, 5, ctx, "forces.driving")
    rs = clamp_items(_forces(spec.get("restraining")), 2, 5, ctx, "forces.restraining")
    rec = ctx.deck.add("forces", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    _head(rec, spec, m)
    change = str(spec.get("change") or "")
    p = _arrows_plan(dr, rs, change, _top(spec))
    _some(ctx, dr + rs, lambda f: f["weight"], "forces", "a weight (forces without one are drawn at 2)")
    if p is None or not (dr or rs):
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these forces hold more words than the arrows set well (6 words a "
                            "force, 10 for the change); they are set as small as they go - shorten them")
    top, x_c, ah, head, pitch = _top(spec), p["x_c"], p["ah"], p["head"], p["pitch"]
    y_a = p["y_arrows"] + max(0.0, (p["room"] - p["total"]) / 2) * 0.6
    lit = c.s["accent"]
    # ---- the two sides' names, the change
    h_dr = _caps(c, L, top, 3.0, _label(spec, "driving"), name="Driving Label", color=c.accent_text)
    h_rs = _caps(c, R - 3.0, top, 3.0, _label(spec, "restraining"), name="Restraining Label", color=c.s["text_secondary"],
                 align="r")
    plate = ch_txt = None
    if p["plate"]:
        pl = p["plate"]
        plate = c.panel(x_c - pl["w"] / 2, top - 0.06, pl["w"], pl["h"], name="Change Plate")
        ch_txt = c.text(x_c - pl["w"] / 2 + 0.25, top - 0.06 + 0.18, pl["w"] - 0.5, pl["h"] - 0.36, change, name="Change",
                        size=pl["pt"], min_size=min(pl["pt"], 14), font_role="headline", align="ctr", anchor="ctr",
                        line_spacing=1.0, max_lines=3, container=plate.id)
    y_l0 = (top - 0.06 + p["plate"]["h"] + 0.02) if p["plate"] else y_a - 0.34
    y_l1 = y_a + p["total"] + 0.3
    spine_path = living.Path.line((x_c, y_l0), (x_c, y_l1))
    spine = living.link(c, spine_path, name="Change Line", color=lit, width=2.4, role="diagram")
    adj = {"adj1": int(SHAFT * 100000), "adj2": 50000}
    t_h = SHAFT * ah - 0.06
    made, tips = [], []
    for side, items in (("driving", dr), ("restraining", rs)):
        off = 0 if side == "driving" else len(dr)
        y0 = y_a + (p["total"] - ah - pitch * (len(items) - 1)) / 2
        for i, f in enumerate(items):
            ln = p["lens"][off + i]
            y = y0 + i * pitch
            nm = f"{'Driving' if side == 'driving' else 'Restraining'} {i + 1}"
            if side == "driving":
                x = x_c - 0.14 - ln
                arrow = c.shape("rightArrow", x, y, ln, ah, name=nm, role="diagram", fill=c.s["brand"], adj=adj)
                txt = c.text(x + 0.22, y + (ah - t_h) / 2, ln - head - 0.42, t_h, f["text"], name=f"{nm} Text",
                             size=p["t_pt"], min_size=min(p["t_pt"], 10.5), font_role="body_semibold",
                             color=c.ink(c.s["brand"]), align="r", anchor="ctr", line_spacing=1.1, max_lines=p["lines"],
                             balance=True, container=arrow.id)
                tips.append((x_c - 0.14 - head - 0.1, y - 0.05, x_c + 0.02, y + ah + 0.05))
            else:
                x = x_c + 0.14
                arrow = c.panel(x, y, ln, ah, name=nm, prst="leftArrow", adj=adj)
                txt = c.text(x + head + 0.2, y + (ah - t_h) / 2, ln - head - 0.42, t_h, f["text"], name=f"{nm} Text",
                             size=p["t_pt"], min_size=min(p["t_pt"], 10.5), font_role="body_semibold", color=c.s["text"],
                             anchor="ctr", line_spacing=1.1, max_lines=p["lines"], balance=True, container=arrow.id)
                tips.append((x_c - 0.02, y - 0.05, x_c + 0.14 + head + 0.1, y + ah + 0.05))
            made.append((side, arrow, txt))
    # ---- motion: the sides' names and the change, its line; the driving forces push in, then the restraining
    m.stagger([h_dr, h_rs], "fade", first="after", gap=80, dur=350)
    m.add(plate, "float_up", "with", delay=120, dur=520, offset=0.02)
    m.add(ch_txt, "fade", "with", delay=220, dur=420)
    m.add(spine, "wipe", "after", direction="top", dur=650, level="subtle")
    first = {"driving": True, "restraining": True}
    for k_, (side, arrow, txt) in enumerate(made):
        trig = ("after" if side == "driving" else m.step) if first[side] else "with"
        idx = sum(1 for x in made[:k_] if x[0] == side)
        dl = 0 if first[side] else idx * 160
        first[side] = False
        m.add(arrow, "wipe", trig, direction="left" if side == "driving" else "right", delay=dl, dur=560, level="subtle")
        m.add(txt, "fade", "with", delay=dl + 300, dur=380, level="subtle")
    living.packets(c, m, spine_path, name="Change Light", count=1, tail=2, speed=1.2, t0=0.5, delay=600, rest=1100,
                   avoid=tips)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ forces: field
FIELD_PLATE, FIELD_FAN = 3.0, 1.0


def _field_plan(spec: dict):
    """The field's geometry, or None: a named change, two to five forces a side in a line or two each, and weights on
    every force or on none."""
    dr, rs = _forces(spec.get("driving")), _forces(spec.get("restraining"))
    change = str(spec.get("change") or "").strip()
    if not change or not (2 <= len(dr) <= 5 and 2 <= len(rs) <= 5):
        return None
    if len(dr) != len(spec.get("driving") or []) or len(rs) != len(spec.get("restraining") or []):
        return None
    ws = [bool(f["weight"]) for f in dr + rs]
    if any(ws) != all(ws):
        return None
    weighted = ws[0]
    k = max(len(dr), len(rs))
    top = _top(spec)
    col_w = (CW - FIELD_PLATE - 2 * FIELD_FAN) / 2
    y_ch = top + 0.74
    room = FLOOR - y_ch
    pips = 0.62 if weighted else 0.0
    tw = col_w - 0.44 - pips
    gap = 0.14 if k <= 3 else 0.11
    pw = FIELD_PLATE - 0.6
    for t_pt in (18, 17, 16, 15, 14, 13):
        if any(_lines(f["text"], "body_semibold", t_pt, tw, 1.1) > 2 for f in dr + rs):
            continue
        hmax = max(_h(f["text"], "body_semibold", t_pt, tw, 1.1) for f in dr + rs)
        chh = max(0.56, hmax + (0.2 if k <= 3 else 0.16), min(1.1, 0.6 * room / k))
        if k * chh + gap * (k - 1) > room:
            continue
        c_pt = next((pt for pt in (26, 24, 22, 20, 18, 16) if _lines(change, "headline", pt, pw, 1.0) <= 4), None)
        if c_pt is None:
            return None
        c_h = _h(change, "headline", c_pt, pw, 1.0)
        pitch = chh + gap if k == 1 else min(chh + 0.4, (room - chh) / (k - 1))
        total = chh + pitch * (k - 1)
        plate_h = min(total + 0.3, max(c_h + 0.32 + 0.6, 0.6 * total, 1.8))
        if c_h + 0.32 + 0.5 > plate_h:
            continue
        return {"dr": dr, "rs": rs, "change": change, "top": top, "col_w": col_w, "y_ch": y_ch, "room": room,
                "t_pt": t_pt, "chh": chh, "tw": tw, "pips": pips, "weighted": weighted, "c_pt": c_pt, "c_h": c_h,
                "pitch": pitch, "total": total, "plate_h": plate_h, "k": k}
    return None


@form("forces", "field", original="arrows", fits=lambda s: _field_plan(s) is not None)
def forces_field(spec: dict, ctx: Ctx):
    """The change on a lit plate in the middle, driving forces as chips at the left and restraining forces at the right,
    each joined to the plate under a count of its side. Weights show as filled marks and as the thickness of each
    link; light runs in along the driving links."""
    p = _field_plan(spec)
    if p is None:
        return hand_back("forces", spec, ctx, "forces 'field' needs a `change`, 2-5 short forces a side and weights on "
                         "all or none; drawn as arrows")
    rec = ctx.deck.add("forces", "Title Only")
    rec.meta["variant"] = "field"
    c, m = rec.canvas, Motion(rec, ctx)
    _head(rec, spec, m)
    dr, rs, col_w, chh, pitch = p["dr"], p["rs"], p["col_w"], p["chh"], p["pitch"]
    lit, quiet = c.s["accent"], c.s["text_muted"]
    y_c0 = p["y_ch"] + max(0.0, (p["room"] - p["total"]) / 2) * 0.6
    cy = y_c0 + p["total"] / 2
    x_pl = L + col_w + FIELD_FAN
    ph = p["plate_h"]
    plate = feature_panel(c, x_pl, cy - ph / 2, FIELD_PLATE, ph, name="Change Plate")
    blk = 0.32 + p["c_h"]
    pl_lab = _caps(c, x_pl + 0.3, cy - blk / 2, FIELD_PLATE - 0.6, _label(spec, "change"), name="Change Label", color=WHITE,
                   container=plate.id)
    pl_txt = c.text(x_pl + 0.3, cy - blk / 2 + 0.32, FIELD_PLATE - 0.6, p["c_h"] + 0.06, p["change"], name="Change",
                    size=p["c_pt"], min_size=p["c_pt"], font_role="headline", color=WHITE, line_spacing=1.0, max_lines=4,
                    balance=False, container=plate.id)
    heads, made = [], []
    widths = {1: 1.1, 2: 1.8, 3: 2.6}
    for side, items in (("driving", dr), ("restraining", rs)):
        left = side == "driving"
        x0 = L if left else R - col_w
        nm = "Driving" if left else "Restraining"
        nw = _w1(str(len(items)), "headline", 36) + 0.14
        num = c.text(x0, p["top"] - 0.1, nw, 0.7, str(len(items)), name=f"{nm} Count", size=36, min_size=36,
                     font_role="headline", number=True, anchor="ctr", max_lines=1, fit=False, autofit=False, balance=False)
        lab = _caps(c, x0 + nw + 0.04, p["top"] + 0.12, col_w - nw - 0.04, _label(spec, side), name=f"{nm} Label",
                    color=c.accent_text if left else c.s["text_secondary"])
        heads += [num, lab]
        n_s = len(items)
        y0 = y_c0 + (p["total"] - chh - pitch * (n_s - 1)) / 2
        spread = min(0.34, (ph - 0.7) / max(1, n_s - 1))
        for i, f in enumerate(items):
            y = y0 + i * pitch
            yc = y + chh / 2
            chip = c.panel(x0, y, col_w, chh, name=f"{nm} {i + 1}")
            tx = x0 + 0.22 + (p["pips"] if left else 0.0)
            txt = c.text(tx, y + 0.07, p["tw"], chh - 0.14, f["text"], name=f"{nm} {i + 1} Text", size=p["t_pt"],
                         min_size=p["t_pt"], font_role="body_semibold", anchor="ctr", line_spacing=1.1, max_lines=2,
                         balance=True, container=chip.id)
            marks = []
            if p["weighted"]:
                px = x0 + 0.22 if left else x0 + col_w - 0.22 - 0.46
                for j in range(3):
                    mx = px + 0.06 + j * 0.17
                    on = j < f["weight"]
                    mk = c.shape("ellipse" if on else "donut", mx - 0.06, yc - 0.06, 0.12, 0.12, name=f"{nm} {i + 1} Weight {j + 1}",
                                 role="decor", overlap_ok=True, fill=_lit(c) if on else quiet, alpha=None if on else 80,
                                 adj=None if on else {"adj": 14000}, container=chip.id,
                                 descr=f"weight {f['weight']} of 3" if j == 0 else "")
                    marks.append(mk)
            ya = cy + (i - (n_s - 1) / 2) * spread
            a = (x0 + col_w + 0.03, yc) if left else (x0 - 0.03, yc)
            b = (x_pl - 0.03, ya) if left else (x_pl + FIELD_PLATE + 0.03, ya)
            path = living.s_curve(a, b, "h", 0.5)
            wd = widths[f["weight"]] if p["weighted"] else 1.6
            link = living.link(c, path, name=f"{nm} {i + 1} Link", color=lit if left else quiet, width=wd, lit=left,
                               alpha=None if left else 80, role="diagram")
            made.append((side, chip, txt, marks, link, path))
    m.add(plate, "zoom_fade", "after", dur=600, scale_from=0.92, level="subtle")
    m.add(pl_lab, "fade", "with", delay=200, dur=350)
    m.add(pl_txt, "fade", "with", delay=260, dur=420, level="subtle")
    m.stagger(heads, "fade", first="after", gap=60, dur=350)
    first = {"driving": True, "restraining": True}
    for side, chip, txt, marks, link, path in made:
        trig = ("after" if side == "driving" else m.step) if first[side] else "with"
        idx = sum(1 for x in made if x[0] == side and x[1].y < chip.y)
        dl = 0 if first[side] else idx * 150
        first[side] = False
        m.add(chip, "float_up", trig, delay=dl, dur=480, offset=0.02, level="subtle")
        m.add(txt, "fade", "with", delay=dl + 140, dur=360, level="subtle")
        for j, mk in enumerate(marks):
            m.add(mk, "zoom_fade", "with", delay=dl + 220 + j * 60, dur=300, scale_from=0.4)
        m.add(link, "wipe", "with", direction="left" if side == "driving" else "right", delay=dl + 260, dur=500)
    for i, (side, chip, txt, marks, link, path) in enumerate(made):
        if side == "driving" and path.length() >= 1.0:
            living.packets(c, m, path, name=f"Driving {i + 1} Light", count=1, tail=2, speed=1.0, t0=0.5,
                           delay=700 + 420 * i, rest=1200 + 200 * i, avoid=[_box(plate, 0.05), _box(chip, 0.05)])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== spectrum
def _poles(spec: dict) -> tuple[str, str]:
    p = spec.get("poles") or []
    if isinstance(p, dict):
        p = [p.get("left") or p.get("from") or "", p.get("right") or p.get("to") or ""]
    p = [str(x or "") for x in list(p)[:2]] + ["", ""]
    return p[0], p[1]


def _positions(spec: dict) -> list[dict]:
    out = []
    for q in spec.get("positions") or []:
        if not isinstance(q, dict):
            continue
        try:
            at, ok = max(0.0, min(100.0, float(str(q.get("at")).strip().rstrip("%")))), True
        except (TypeError, ValueError):
            at, ok = 50.0, False
        out.append({"label": str(q.get("label") or q.get("name") or ""), "at": at,
                    "note": str(q.get("note") or q.get("text") or ""), "hot": bool(q.get("highlight")), "ok": ok})
    return _first_only(out, "hot")


def _spread(cs: list, ws: list, lo: float, hi: float, gap: float):
    """Centres for boxes of widths `ws` wanted at `cs` (sorted), moved apart as little as it takes to keep `gap`
    between them inside [lo, hi]; None when they cannot all fit."""
    if sum(ws) + gap * (len(ws) - 1) > hi - lo + 1e-6:
        return None
    xs = list(cs)
    for _ in range(400):
        moved = False
        for i in range(len(xs)):
            xs[i] = min(max(xs[i], lo + ws[i] / 2), hi - ws[i] / 2)
        for i in range(len(xs) - 1):
            need = (ws[i] + ws[i + 1]) / 2 + gap
            d = xs[i + 1] - xs[i]
            if d < need - 1e-4:
                xs[i] -= (need - d) / 2
                xs[i + 1] += (need - d) / 2
                moved = True
        if not moved:
            break
    ok = all(xs[i + 1] - xs[i] >= (ws[i] + ws[i + 1]) / 2 + gap - 0.01 for i in range(len(xs) - 1))
    ok = ok and all(lo - 0.01 <= x - w / 2 and x + w / 2 <= hi + 0.01 for x, w in zip(xs, ws))
    return xs if ok else None


_SLIDER_TIERS = ((20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12), (13, 11))


def _slider_plan(poles: tuple, ps: list, top: float, strict: bool = False):
    """The slider's geometry: pole words at the track's ends, a marker per position, labels alternating above and
    below and spread so they never collide; the smallest set marked tight when nothing fits (None when `strict`)."""
    room = FLOOR - top
    order = sorted(range(len(ps)), key=lambda i: ps[i]["at"])
    side = {i: ("up" if k % 2 == 0 else "down") for k, i in enumerate(order)}
    for j, (l_pt, n_pt) in enumerate(_SLIDER_TIERS):
        last = j == len(_SLIDER_TIERS) - 1
        p_pt = min(18, l_pt)
        pw = [((_min_width(t, "body_semibold", p_pt, 1, 0.5, 2.2) or _min_width(t, "body_semibold", p_pt, 2, 0.5, 2.2))
               if t else 0.0) for t in poles]
        if any(x is None for x in pw):
            if not last:
                continue
            pw = [2.2 if x is None else x for x in pw]
        x0 = L + (pw[0] + 0.32 if pw[0] else 0.2)
        x1 = R - (pw[1] + 0.32 if pw[1] else 0.2)
        for lw in (2.6, 2.3, 2.0, 1.8):
            bad = any(_lines(q["label"], "body_semibold", l_pt, lw, 1.08) > 2 or
                      (q["note"] and _lines(q["note"], "body", n_pt, lw, 1.15) > 2) for q in ps)
            if bad and not last:
                continue
            hs = [min(2 * l_pt * 1.08 / 72 + 0.08, _h(q["label"], "body_semibold", l_pt, lw, 1.08)) +
                  ((0.05 + min(2 * n_pt * 1.15 / 72 + 0.08, _h(q["note"], "body", n_pt, lw, 1.15))) if q["note"] else 0.0)
                  for q in ps]
            xs = {i: x0 + ps[i]["at"] / 100 * (x1 - x0) for i in range(len(ps))}
            cx = {}
            fail = False
            for sd in ("up", "down"):
                ids = [i for i in order if side[i] == sd]
                if not ids:
                    continue
                ws = [lw] * len(ids)
                got = _spread([xs[i] for i in ids], ws, L, R, 0.24)
                if got is None:
                    fail = True
                    break
                cx.update(dict(zip(ids, got)))
            if fail:
                continue
            ha = max([hs[i] for i in range(len(ps)) if side[i] == "up"] or [0.0])
            hb = max([hs[i] for i in range(len(ps)) if side[i] == "down"] or [0.0])
            core = 0.36
            leader = max(0.5, min(1.0, (room - ha - hb - core) / (2 if hb else 1.6) - 0.05))
            total = ha + leader + core + ((leader + hb) if hb else 0.32)
            tight = bad or total > room + 0.01
            if tight and (strict or not last):
                continue
            y_t = top + max(0.0, (room - total) / 2) + ha + leader + core / 2
            gaps = [xs[order[k + 1]] - xs[order[k]] for k in range(len(order) - 1)]
            g = min(gaps) if gaps else 9.0
            d = max(0.1, min(0.34, g - 0.1))              # markers shrink so close positions stay apart
            grow = max(0.0, min(0.08, g - d - 0.04))       # the highlighted one is larger, while there is room
            return {"x0": x0, "x1": x1, "pw": pw, "p_pt": p_pt, "l_pt": l_pt, "n_pt": n_pt, "lw": lw, "hs": hs,
                    "xs": xs, "cx": cx, "side": side, "order": order, "leader": leader, "y_t": y_t, "core": core,
                    "d": d, "grow": grow, "tight": tight}
    return None


@kind("spectrum", group="diagram",
      purpose="Place one or more things on a line between two opposite ends.",
      use_when="Where something sits between two poles: a maturity stance, an operating model, a risk appetite, or "
               "where we are against where we are going. `poles` names the two ends; each of the one to five "
               "`positions` has a label, an `at` from 0 to 100 and an optional note, and one may be `highlight`. "
               "`variant: scale` gives each position its own short track, stacked as rows.",
      required=["headline", "poles", "positions"], optional=["kicker", "source"],
      limits={"positions": [1, 5], "pole_words": 4, "label_words": 5, "note_words": 10, "at": [0, 100]},
      motion="The track draws from one pole to the other; the markers land from left to right, each with its leader "
             "and words. Light runs along the track toward the highlighted position.",
      original="slider", signature={"poles", "positions"}, aliases=("continuum", "where_we_sit"))
def spectrum(spec: dict, ctx: Ctx):
    """One track between two poles with a marker at each position; the labels take turns above and below the track
    and move apart when positions sit close, each tied to its marker by a leader. The highlighted position is lit,
    and light runs along the track toward it."""
    ps = clamp_items(_positions(spec), 1, 5, ctx, "spectrum.positions")
    poles = _poles(spec)
    rec = ctx.deck.add("spectrum", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    _head(rec, spec, m)
    if not ps:
        source_line(rec, spec.get("source"))
        return rec
    if any(not q["ok"] for q in ps):
        ctx.warnings.append(f"slide {ctx.slide_no}: a position has no number in `at` (0 to 100); it is set in the middle")
    p = _slider_plan(poles, ps, _top(spec))
    _some(ctx, ps, lambda q: q["note"], "positions", "a note")
    if p is None:
        source_line(rec, spec.get("source"))
        return rec
    if p["tight"]:
        ctx.warnings.append(f"slide {ctx.slide_no}: these positions hold more words than the slider sets well (labels of "
                            "5 words, notes of 10); they are set as small as they go - shorten them")
    lit, quiet = c.s["accent"], c.s["text_muted"]
    y_t, x0, x1, d = p["y_t"], p["x0"], p["x1"], p["d"]
    track = _track(c, x0, x1, y_t, 0.1, name="Track")
    pole_els = []
    for k, t in enumerate(poles):
        if not t:
            continue
        w = p["pw"][k]
        ph = _h(t, "body_semibold", p["p_pt"], w, 1.05) + 0.04
        pole_els.append(c.text(L if k == 0 else R - w, y_t - ph / 2, w, ph, t, name=f"Pole {k + 1}", size=p["p_pt"],
                               min_size=min(p["p_pt"], 13), font_role="body_semibold", align="l" if k == 0 else "r",
                               anchor="ctr", line_spacing=1.05, max_lines=2, balance=False,
                               color=c.s["text_secondary"]))
    made = []
    for i in p["order"]:
        q = ps[i]
        xm, up = p["xs"][i], p["side"][i] == "up"
        if q["hot"]:
            mk = c.ring(xm, y_t, d + p["grow"], name=f"Position {i + 1} Marker", kind="disc", color=_lit(c),
                        role="diagram")[0]
            glow = living.halo(c, None, mk, color=_lit(c), pad=0.07 if d >= 0.3 else 0.04)
        else:
            mk = c.ring(xm, y_t, d, name=f"Position {i + 1} Marker", kind="foundational", color=c.s["brand"],
                        thickness=0.24, role="diagram")[0]
            glow = None
        r = (d + (p["grow"] if q["hot"] else 0.0)) / 2
        cx, h, lw = p["cx"][i], p["hs"][i], p["lw"]
        if up:
            yb = y_t - p["core"] / 2 - p["leader"]
            a, b = (xm, y_t - r - 0.03), (cx, yb + 0.02)
            y_lab = yb - h
        else:
            yb = y_t + p["core"] / 2 + p["leader"]
            a, b = (xm, y_t + r + 0.03), (cx, yb - 0.02)
            y_lab = yb
        path = living.s_curve(a, b, "v", 0.5) if abs(cx - xm) > 0.04 else living.Path.line(a, b)
        lead = living.link(c, path, name=f"Position {i + 1} Leader", color=lit if q["hot"] else quiet,
                           width=1.8 if q["hot"] else 1.1, lit=q["hot"], alpha=None if q["hot"] else 85, role="diagram")
        lh = min(2 * p["l_pt"] * 1.08 / 72 + 0.08, _h(q["label"], "body_semibold", p["l_pt"], lw, 1.08))
        els = [c.text(cx - lw / 2, y_lab, lw, lh + 0.02, q["label"], name=f"Position {i + 1} Label", size=p["l_pt"],
                      min_size=min(p["l_pt"], 10.5), font_role="body_semibold", align="ctr", line_spacing=1.08,
                      max_lines=2, color=c.accent_text if q["hot"] else None)]
        if q["note"]:
            els.append(c.text(cx - lw / 2, y_lab + lh + 0.05, lw, h - lh - 0.03, q["note"], name=f"Position {i + 1} Note",
                              size=p["n_pt"], min_size=min(p["n_pt"], 10.5), align="ctr", line_spacing=1.15,
                              max_lines=2, color=c.s["text_secondary"]))
        made.append((q, mk, glow, lead, up, els))
    # ---- motion: the track and its poles, then each position from left to right
    m.add(track, "wipe", "after", direction="left", dur=700)
    for k, e in enumerate(pole_els):
        m.add(e, "fade", "with", delay=150 + 350 * k, dur=380)
    for k, (q, mk, glow, lead, up, els) in enumerate(made):
        lvl = "subtle" if q["hot"] else "standard"
        trig = "after" if k == 0 else "with"
        dl = 0 if k == 0 else 220 * k
        m.add(mk, "zoom_fade", trig, delay=dl, dur=420, scale_from=0.3, level=lvl)
        living.animate_halo(m, glow, delay=dl + 300)
        m.add(lead, "wipe", "with", direction="bottom" if up else "top", delay=dl + 200, dur=380, level=lvl)
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 380 + 70 * j, dur=380, level=lvl)
    # ---- light in the groove: toward the highlighted position from both ends, else once along the whole track
    marks = [_box(x[1], 0.05) for x in made]
    hot = next((i for i in p["order"] if ps[i]["hot"]), None)
    if hot is not None:
        xh = p["xs"][hot]
        runs = [r_ for r_ in (((x0 + 0.06, y_t), (xh - 0.24, y_t)), ((x1 - 0.06, y_t), (xh + 0.24, y_t)))
                if abs(r_[1][0] - r_[0][0]) >= 1.0]
        for k, (a, b) in enumerate(runs):
            living.packets(c, m, living.Path.line(a, b), name=f"Track Light {k + 1}", count=1, tail=2, speed=1.4,
                           t0=0.5, delay=900 + 500 * k, rest=1100 + 300 * k, avoid=marks)
    else:
        living.packets(c, m, living.Path.line((x0 + 0.06, y_t), (x1 - 0.06, y_t)), name="Track Light", count=1, tail=2,
                       speed=1.4, t0=0.5, delay=900, rest=1200, avoid=marks)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ spectrum: scale
_SCALE_TIERS = ((20, 15), (19, 14.5), (18, 14), (17, 13.5), (16, 13), (15, 12.5), (14, 12))
SCALE_COL = 3.9


def _scale_plan(spec: dict):
    """The rows' geometry, or None: two named poles, two to five positions each with a label, notes on all or none."""
    poles, ps = _poles(spec), _positions(spec)
    n = len(ps)
    if not all(t.strip() for t in poles) or not 2 <= n <= 5 or n != len(spec.get("positions") or []):
        return None
    if any(not q["label"].strip() or not q["ok"] for q in ps):
        return None
    notes = [bool(q["note"]) for q in ps]
    if any(notes) != all(notes):
        return None
    top = _top(spec)
    y_rows = top + 0.44
    room = FLOOR - y_rows
    x0, x1 = L + SCALE_COL + 0.5, R - 0.2
    if any(_caps_w(t) > (x1 - x0) / 2 - 0.3 for t in poles):
        return None
    rh = min(1.7 if n <= 2 else 1.3, room / n)
    lw = SCALE_COL
    for l_pt, n_pt in _SCALE_TIERS:
        if any(_lines(q["label"], "body_semibold", l_pt, lw, 1.08) > 2 or
               (q["note"] and _lines(q["note"], "body", n_pt, lw, 1.15) > 2) for q in ps):
            continue
        hs = [_h(q["label"], "body_semibold", l_pt, lw, 1.08) + ((0.05 + _h(q["note"], "body", n_pt, lw, 1.15))
                                                                  if q["note"] else 0.0) for q in ps]
        if max(hs) > rh - 0.2:
            continue
        return {"poles": poles, "ps": ps, "n": n, "top": top, "y_rows": y_rows, "room": room, "rh": rh, "x0": x0,
                "x1": x1, "lw": lw, "l_pt": l_pt, "n_pt": n_pt, "hs": hs}
    return None


@form("spectrum", "scale", original="slider", fits=lambda s: _scale_plan(s) is not None)
def spectrum_scale(spec: dict, ctx: Ctx):
    """Each position on its own short track, stacked as rows under the two poles: the label and note at the left, the
    marker on its row's track, a faint line down the middle for the balance point. Suits several things placed on the
    same scale, such as teams, products or sites."""
    p = _scale_plan(spec)
    if p is None:
        return hand_back("spectrum", spec, ctx, "spectrum 'scale' holds 2-5 labelled positions with a number in `at`, "
                         "notes on all or none and two short poles; drawn as a slider")
    rec = ctx.deck.add("spectrum", "Title Only")
    rec.meta["variant"] = "scale"
    c, m = rec.canvas, Motion(rec, ctx)
    _head(rec, spec, m)
    ps, n, rh, x0, x1, lw = p["ps"], p["n"], p["rh"], p["x0"], p["x1"], p["lw"]
    lit, quiet = c.s["accent"], c.s["text_muted"]
    y_r = p["y_rows"] + (p["room"] - rh * n) / 2
    heads = [_caps(c, x0 - 0.17, y_r - 0.4, (x1 - x0) / 2, p["poles"][0], name="Pole 1", color=c.s["text_secondary"]),
             _caps(c, (x0 + x1) / 2 + 0.17, y_r - 0.4, (x1 - x0) / 2, p["poles"][1], name="Pole 2",
                   color=c.s["text_secondary"], align="r")]
    mid = _hairline(c, (x0 + x1) / 2, y_r + 0.08, 0, name="Balance Line", vertical=True, length=rh * n - 0.16, alpha=45)
    rows = []
    any_hot = any(q["hot"] for q in ps)
    for i, q in enumerate(ps):
        yc = y_r + (i + 0.5) * rh
        rule = _hairline(c, L, y_r + (i + 1) * rh, R - L, name=f"Row {i + 1} Rule", alpha=40) if i < n - 1 else None
        h = p["hs"][i]
        lh = _h(q["label"], "body_semibold", p["l_pt"], lw, 1.08)
        els = [c.text(L, yc - h / 2, lw, lh + 0.02, q["label"], name=f"Position {i + 1} Label", size=p["l_pt"],
                      min_size=p["l_pt"], font_role="body_semibold", line_spacing=1.08, max_lines=2, balance=False,
                      color=c.accent_text if q["hot"] else None)]
        if q["note"]:
            els.append(c.text(L, yc - h / 2 + lh + 0.05, lw, h - lh - 0.03, q["note"], name=f"Position {i + 1} Note",
                              size=p["n_pt"], min_size=p["n_pt"], line_spacing=1.15, max_lines=2, balance=False,
                              color=c.s["text_secondary"]))
        track = _track(c, x0, x1, yc, 0.09, name=f"Position {i + 1} Track")
        xm = x0 + q["at"] / 100 * (x1 - x0)
        if q["hot"]:
            mk = c.ring(xm, yc, 0.4, name=f"Position {i + 1} Marker", kind="disc", color=_lit(c), role="diagram")[0]
            glow = living.halo(c, None, mk, color=_lit(c), pad=0.07)
        else:
            mk = c.ring(xm, yc, 0.32, name=f"Position {i + 1} Marker", kind="foundational", color=c.s["brand"],
                        thickness=0.24, role="diagram")[0]
            glow = None
        rows.append((q, yc, xm, rule, els, track, mk, glow))
    m.stagger(heads, "fade", first="after", gap=80, dur=350)
    m.add(mid, "fade", "with", delay=200, dur=500)
    for i, (q, yc, xm, rule, els, track, mk, glow) in enumerate(rows):
        lvl = "subtle" if q["hot"] or not any_hot else "standard"
        trig = "after" if i == 0 else "with"
        dl = 0 if i == 0 else 200 * i
        for j, e in enumerate(els):
            m.add(e, "fade", trig if j == 0 else "with", delay=dl + 60 * j, dur=380, level=lvl)
        m.add(rule, "fade", "with", delay=dl + 100, dur=400)
        m.add(track, "wipe", "with", direction="left", delay=dl + 120, dur=520)
        m.add(mk, "zoom_fade", "with", delay=dl + 420, dur=380, scale_from=0.3, level=lvl)
        living.animate_halo(m, glow, delay=dl + 700)
    # no light runs the tracks: on a row of values a resting point of light reads as a second, unexplained position
    # (2.0 review); the highlighted marker's halo is the slide's light
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_TREE_MIN = {"headline": "Which sites go *first* depends on one date",
             "question": "Do the branch firewall renewals land before the summer?",
             "branches": [{"answer": "Yes", "then": "Start with the branches in May"},
                          {"answer": "No", "then": "Start with remote users and add the branches in autumn"}]}
_TREE_MID = {"headline": "The *data centre* link depends on its traffic", "kicker": "Design choice",
             "question": "How much traffic still has to reach the data centre?",
             "branches": [{"answer": "Most of it", "then": "Keep both circuits, add a Socket to each",
                           "note": "Safe, and the bill stays."},
                          {"answer": "About half", "then": "One circuit plus internet, two Sockets",
                           "note": "Cuts cost, keeps a fallback.", "recommended": True},
                          {"answer": "Very little", "then": "Internet only, apps moved to the cloud",
                           "note": "Cheapest once the apps move."}]}
_TREE_MAX = {"headline": "Our advice depends on the *pilot*", "kicker": "Rollout",
             "question": "How many pilot sites hit their targets by week twelve?",
             "branches": [{"answer": "All nine", "then": "Roll out to every branch",
                           "note": "Sockets ordered in June."},
                          {"answer": "Seven or eight", "then": "Fix what missed, then roll out to the remaining branches",
                           "note": "Adds about a month.", "recommended": True},
                          {"answer": "Four to six", "then": "Extend the pilot six weeks", "note": "Same sites."},
                          {"answer": "Fewer", "then": "Review the design", "note": "Nothing is switched off."}],
             "source": "Pilot plan"}
_PATHS_MIN = {"headline": "One question decides the *order*",
              "question": "Will the firewall renewals land before the summer?",
              "branches": [{"answer": "Yes", "then": "Branches first, from May"},
                           {"answer": "No", "then": "Remote users first, branches in autumn"}]}
_PATHS_MAX = {"headline": "Our advice depends on the *pilot*", "kicker": "Rollout decision",
              "question": "How many pilot sites hit their targets by week twelve?",
              "branches": [{"answer": "All nine", "then": "Roll out to every branch", "note": "Sockets ordered in June."},
                           {"answer": "Seven or eight", "then": "Fix what missed, then roll out",
                            "note": "Adds about a month.", "recommended": True},
                           {"answer": "Four to six", "then": "Extend the pilot", "note": "Six more weeks."},
                           {"answer": "Fewer", "then": "Review the design", "note": "Nothing is switched off."}],
              "source": "Pilot plan"}

_FAN_MIN = {"headline": "The *bandwidth bill* could go either way",
            "scenarios": [{"name": "Traffic stays flat", "text": "The current circuits cover us to 2027", "base": True},
                          {"name": "Video doubles", "text": "Every branch needs an upgrade next year"}]}
_CARDS_MIN = {"headline": "The *bandwidth bill* could go either way",
              "scenarios": [{"name": "Traffic stays flat", "text": "The current circuits cover us to 2027", "likelihood": 70,
                             "base": True},
                            {"name": "Video doubles", "text": "Every branch needs an upgrade next year", "likelihood": 30}]}
_FAN_MID = {"headline": "What the move could save over *three years*", "kicker": "Business case",
            "scenarios": [{"name": "Fast rollout", "text": "All sites live by the end of the year", "value": "+34%",
                           "likelihood": 25},
                          {"name": "Planned rollout", "text": "Sites move as their contracts end", "value": "+22%",
                           "likelihood": 55, "base": True},
                          {"name": "Slow rollout", "text": "The renewals slip into next year", "value": "+9%",
                           "likelihood": 20}]}
_FAN_MAX = {"headline": "How the *year* could turn out", "kicker": "Planning range",
            "scenarios": [{"name": "Hiring plan holds", "text": "Two new regions open on time", "value": "+18%",
                           "likelihood": 20},
                          {"name": "Steady year", "text": "Growth runs at last year's pace", "value": "+8%",
                           "likelihood": 50, "base": True},
                          {"name": "One region pauses", "text": "Its sites wait a quarter", "value": "+3%", "likelihood": 20},
                          {"name": "Budget freeze", "text": "Only renewals go ahead", "value": "-4%", "likelihood": 10}],
            "source": "Finance model"}

_FORCES_MIN = {"headline": "What helps the move and what slows it",
               "driving": ["Firewall renewals due in March", "Remote work is here to stay"],
               "restraining": ["Branch staff are busy", "Change freeze in December"]}
_FORCES_MID = {"headline": "The case for moving the *branches* this year", "kicker": "Force field",
               "change": "Move the branches to SASE",
               "driving": [{"text": "Renewals due in March", "weight": 3}, {"text": "Fewer consoles to run", "weight": 2},
                           {"text": "New sites open faster", "weight": 1}],
               "restraining": [{"text": "Staff time at each site", "weight": 2},
                               {"text": "The circuit contract runs to June", "weight": 3}]}
_FORCES_MAX = {"headline": "More is pushing for the move than *against* it", "kicker": "Force field",
               "change": "Retire the VPN for every remote user by the autumn",
               "driving": [{"text": "Concentrators are out of support", "weight": 3},
                           {"text": "Users complain about speed", "weight": 2},
                           {"text": "Audit asked for per-app access", "weight": 2},
                           {"text": "One client for all", "weight": 1},
                           {"text": "Licences come up in May", "weight": 1}],
               "restraining": [{"text": "Help desk needs training", "weight": 2},
                               {"text": "Some apps need a legacy port", "weight": 3},
                               {"text": "Summer holidays", "weight": 1}],
               "source": "Workshop notes"}

_SLIDER_MIN = {"headline": "Our *remote access* still leans on the network",
                "poles": ["Network first", "Identity first"], "positions": [{"label": "Where we are today", "at": 30}]}
_SLIDER_MID = {"headline": "We keep the *policy* and hand over the running", "kicker": "Operating model",
               "poles": ["Run it ourselves", "Fully managed"],
               "positions": [{"label": "Today", "at": 12, "note": "Six tools, all run in house"},
                             {"label": "Co-managed", "at": 55, "note": "We set policy, the provider runs it",
                              "highlight": True},
                             {"label": "Managed SOC", "at": 88, "note": "Everything handed over"}]}
_SLIDER_MAX = {"headline": "The plan puts us just past the *median*", "kicker": "Zero trust",
               "poles": ["Trust by default", "Check every request"],
               "positions": [{"label": "Flat network", "at": 6, "note": "Where we started"},
                             {"label": "Median peer", "at": 40, "note": "Survey of 60 firms"},
                             {"label": "Our plan", "at": 47, "note": "Per-app access by Q3", "highlight": True},
                             {"label": "Audit ask", "at": 54, "note": "Minimum for the audit"},
                             {"label": "Full ZTNA", "at": 92, "note": "Every app, every user"}],
               "source": "Industry survey"}
_SCALE_MIN = {"headline": "Onboarding is still *mostly by hand*",
              "poles": ["Manual", "Automated"],
              "positions": [{"label": "New sites", "at": 25}, {"label": "Policy changes", "at": 70}]}
_SCALE_MID = {"headline": "Which jobs we keep and which we hand over", "kicker": "Operating model",
              "poles": ["Run in house", "Fully managed"],
              "positions": [{"label": "Firewall rules", "at": 25, "note": "Our team knows the apps"},
                            {"label": "Remote access", "at": 62, "note": "The provider runs the clients",
                             "highlight": True},
                            {"label": "Threat hunting", "at": 85, "note": "Around the clock is out of reach"}]}
_SCALE_MAX = {"headline": "How far each region has *moved*", "kicker": "Rollout",
              "poles": ["Legacy WAN", "Fully on SASE"],
              "positions": [{"label": "North", "at": 90, "note": "Last MPLS link off in May"},
                            {"label": "Central", "at": 70, "note": "Two sites left"},
                            {"label": "South", "at": 45, "note": "Waiting on circuits", "highlight": True},
                            {"label": "East", "at": 30, "note": "Starts after the freeze"},
                            {"label": "West", "at": 10, "note": "Pilot only"}],
              "source": "Rollout tracker"}

SAMPLES = {
    ("decision_tree", "tree"): [_TREE_MIN, _TREE_MID, _TREE_MAX],
    ("decision_tree", "paths"): [_PATHS_MIN, _TREE_MID, _PATHS_MAX],
    ("scenarios", "fan"): [_FAN_MIN, _FAN_MID, _FAN_MAX],
    ("scenarios", "cards"): [_CARDS_MIN, _FAN_MID, _FAN_MAX],
    ("forces", "arrows"): [_FORCES_MIN, _FORCES_MID, _FORCES_MAX],
    ("forces", "field"): [{**_FORCES_MIN, "change": "Move the branches to SASE"}, _FORCES_MID, _FORCES_MAX],
    ("spectrum", "slider"): [_SLIDER_MIN, _SLIDER_MID, _SLIDER_MAX],
    ("spectrum", "scale"): [_SCALE_MIN, _SCALE_MID, _SCALE_MAX],
}
