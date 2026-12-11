"""Plug-in forms (2.0, group narrative2): seven more ways to set five story archetypes.

ring_list     zigzag     a lit spine down the middle, the points flagged off it to the left and the right in turn
options       tickets    each option a ticket with a perforated stub carrying its number or effort; the pick lit, forward
              spotlight  the recommended option large on a lit plate at centre stage, the others quiet cards beside it
comparison    split      two plates either side of a lit seam, a quiet half and a lit half, each pair of points level
              tally      a score sheet: an open Ring against, a filled Ring for, and the total at the foot of each column
cta           banner     the ask on one wide lit band with the Ring, the steps a row of numbered cards beneath it
exec_summary  memo       a one-page memo: the first point as a lead in large type, the rest in a ruled column, the ask boxed

Each form plans its layout with one function (`_*_plan`): `fits` asks whether a plan exists, the form draws it, and a
form asked for by name with content it cannot hold hands the slide back to the archetype's original layout.
"""
from __future__ import annotations

from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import CW, L, NEEDS, R, Ctx, Motion, form, hand_back, frame_motion, headline_and_kicker, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
TOP, FLOOR = 2.2, 6.35              # the content area: under a two-line headline, above the source line
MID_X = 13.333 / 2


# ================================================================== measuring and small parts
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _fit(text, role: str, pt: float, w: float, lines: int, ls: float = 1.15) -> float | None:
    """The height of a text set at `pt` in a box `w` wide, or None when it runs past `lines` lines or breaks a word."""
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return None if len(m.lines) > lines or m.broken_word else m.height_pt / 72


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _caption(c, fill: str | None = None) -> str:
    """A small label's colour: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _head_end(spec: dict) -> float:
    """Where the headline ends at the latest, as headline_and_kicker sets it."""
    from ...core import tokens
    hl = plain(str(spec.get("headline") or ""))
    if not hl:
        return 0.86
    t = tokens()["typography"]
    f = textfit.fit(hl, "headline", 11.0 * 72, 1.2 * 72, t["scale_pt"]["h1"], 26, t["line_spacing"]["headline"], max_lines=2)
    return 0.86 + f.height_pt / 72


def _plan_top(spec: dict) -> float:
    return max(TOP, _head_end(spec) + 0.32)


def _top(head) -> float:
    return max(TOP, head.y + head.text_h + 0.32) if head is not None else TOP


def _rule(c, x: float, y: float, length: float, *, name: str, vertical: bool = False, color: str | None = None,
          alpha: int = 60, container: int | None = None):
    """A hairline that fades out at both ends: from (x, y) rightwards, or downwards if `vertical`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 14, alpha), (col, 86, alpha), (col, 100, 0)]
    box = (x - 0.008, y, 0.016, length) if vertical else (x, y - 0.008, length, 0.016)
    return c.shape("rect", *box, name=name, role="decor", overlap_ok=True, fill_raw=fx.linear(stops, 90 if vertical else 0),
                   line_raw=NOLINE, container=container)


def _marker(c, x: float, y: float, d: float, *, name: str, color: str, container: int | None = None, solid: bool = False):
    """A point's mark: a small Ring, or a lit disc."""
    el = c.ring(x, y, d, name=name, kind="disc" if solid else "foundational", color=color, thickness=0.22, role="diagram")[0]
    el.container = container
    return el


def _badge_w(label: str) -> float:
    return _one_line(label, "body_bold", 10.5, 1.2) + 0.46


def _badge(c, x: float, y: float, label: str, *, container: int | None = None, align: str = "l"):
    """The recommended pill and its label; `x` is its left edge, or its right edge with align='r'."""
    bw = _badge_w(label)
    bx = x - bw if align == "r" else x
    pill = c.shape("roundRect", bx, y, bw, 0.32, name="Recommended Pill", role="panel", adj={"adj": 50000},
                   fill=c.s["accent"] if c.dark else c.ink(c.s["brand"]), container=container,
                   effects_raw=fx.effects(fx.glow(c.s["accent"], 8, 35)) if c.dark else fx.effects(fx.shadow("sm", c.s["text"])))
    lab = c.text(bx, y, bw, 0.32, label, name="Recommended Label", size=10.5, font_role="body_bold", align="ctr", anchor="ctr",
                 color=c.ink(c.s["accent"]) if c.dark else c.accent_text, spacing=1.2, fit=False, autofit=False,
                 container=pill.id)
    return pill, lab


def _rest(path_len: float, a: float, b: float, size: float = 0.1, tail: int = 2) -> float:
    """Where a light with its tail rests on a run of `path_len`: its streak centred on the stretch from a to b
    (distances along the run), the head ahead in the direction of travel."""
    sizes = [size * 0.8 ** j for j in range(tail + 1)]
    streak = sizes[0] / 2 + sum(0.55 * x for x in sizes[:-1]) + sizes[-1] / 2
    return min(0.94, max(0.06, ((a + b) / 2 + streak / 2 - sizes[0] / 2) / max(0.1, path_len)))


def _station(x0: float, y0: float, x1: float, y1: float, size: float = 0.1) -> tuple:
    """A station's box for packets(avoid=): trimmed so the light may rest just clear of it on a short stretch."""
    k = 0.1 - 0.02                                    # packets keeps its light size/2 + 0.1 off a box
    return (x0 + k, y0 + k, x1 - k, y1 - k)


def _click(ctx: Ctx) -> bool:
    return ctx.trigger == "click"


def _ask_parts(ask: str) -> tuple[str | None, str]:
    """'Decision today: approve the pilot' -> ('Decision today', 'Approve the pilot')."""
    head, sep, rest = ask.partition(":")
    if sep and rest.strip() and len(head.split()) <= 4:
        rest = rest.strip()
        return head.strip(), rest[:1].upper() + rest[1:]
    return None, ask


# ================================================================== ring_list: shared
def _list_items(spec: dict):
    items = spec.get("items")
    if not isinstance(items, list):
        return None
    out = []
    for it in items:
        if isinstance(it, str) and it.strip():
            out.append((it, None))
        elif isinstance(it, dict) and str(it.get("title") or "").strip():
            out.append((str(it["title"]), str(it["text"]) if it.get("text") else None))
        else:
            return None
    return out


def _side_ok(spec: dict) -> bool:
    lead, callout = spec.get("lead"), spec.get("callout")
    if lead is not None and not (isinstance(lead, str) and lead.strip()):
        return False
    return callout is None or (isinstance(callout, dict) and bool(callout.get("text")))


# ================================================================== ring_list: zigzag
def _zigzag_plan(spec: dict, top: float | None = None):
    pts = _list_items(spec)
    if not pts or not 3 <= len(pts) <= 5 or not _side_ok(spec) or spec.get("callout"):
        return None                                   # the spine fills the slide: a callout card has nowhere to stand
    n = len(pts)
    has = [d is not None for _, d in pts]
    if any(has) and not all(has):
        return None
    detail = all(has)
    top = _plan_top(spec) if top is None else top
    lead = spec.get("lead")
    lead_pt = lead_h = None
    if lead:
        lead_pt = next((pt for pt in (18, 17, 16, 15) if _fit(lead, "body", pt, 10.2, 2, 1.25) is not None), None)
        if lead_pt is None:
            return None
        lead_h = _h(lead, "body", lead_pt, 10.2, 1.25)
    y_list = top + (lead_h + 0.28 if lead else 0.0)
    room = FLOOR - y_list
    d = 0.58 if n <= 4 else 0.5
    stub = 0.3
    cw = MID_X - d / 2 - stub - L
    pad = 0.22
    iw = cw - 2 * pad
    for t_pt, d_pt in ((26, 16), (24, 16), (22, 15), (21, 15), (20, 14), (19, 14), (18, 13), (17, 13), (16, 13)):
        ths = [_fit(t, "headline", t_pt, iw, 2, 1.0) for t, _ in pts]
        dhs = [_fit(x, "body", d_pt, iw, 2 if n >= 5 else 3, 1.18) if detail else 0.0 for _, x in pts]
        if None in ths or None in dhs:
            continue
        th, dh = max(ths), max(dhs)
        ch = max(pad + th + (0.06 + dh if detail else 0.0) + pad, d + 0.2)
        # the first and last cards stand inside the room; the cards on one side are two stations apart
        pitch = min((room - ch) / (n - 1), 1.3 if n == 3 else 1.05)
        if pitch < d + 0.1 or ch > 2 * pitch - 0.16:
            continue
        total = ch + (n - 1) * pitch
        cy0 = y_list + max(0.0, (room - total) / 2 - 0.06) + ch / 2
        return {"pts": pts, "n": n, "detail": detail, "top": top, "lead_pt": lead_pt, "lead_h": lead_h, "d": d,
                "stub": stub, "cw": cw, "pad": pad, "iw": iw, "t_pt": t_pt, "d_pt": d_pt, "th": th, "ths": ths,
                "dhs": dhs, "ch": ch, "pitch": pitch, "cys": [cy0 + i * pitch for i in range(n)]}
    return None


@form("ring_list", "zigzag", original="rail", fits=lambda s: _zigzag_plan(s) is not None)
def ring_list_zigzag(spec: dict, ctx: Ctx):
    """A lit spine runs down the middle of the slide, a numbered Ring on it for each point and light running down it,
    the points flagged off it as cards to the left and the right in turn. For three to five points, each with a line
    of detail or none, and no callout."""
    if _zigzag_plan(spec) is None:
        return hand_back("ring_list", spec, ctx, "ring_list 'zigzag' holds 3-5 points of two lines, a detail on every "
                         "point or on none, and no callout; drawn as a rail")
    rec = ctx.deck.add("ring_list", "Title Only")
    rec.meta["variant"] = "zigzag"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _zigzag_plan(spec, _top(head)) or _zigzag_plan(spec)
    pts, n, d, cw, ch, pad, iw, cys = (p[k] for k in ("pts", "n", "d", "cw", "ch", "pad", "iw", "cys"))
    lit = _lit(c)
    lead = None
    if p["lead_h"]:
        lead = c.text(L, p["top"], 10.2, p["lead_h"] + 0.06, spec["lead"], name="Lead", size=p["lead_pt"],
                      min_size=p["lead_pt"], color=c.s["text_secondary"], line_spacing=1.25, max_lines=2, balance=False)
        m.add(lead, "fade", "after", dur=500, level="subtle")
    segs = [living.link(c, living.Path.line((MID_X, cys[k] + d / 2 + 0.04), (MID_X, cys[k + 1] - d / 2 - 0.04)),
                        name=f"Spine {k + 1}", color=lit, width=1.6) for k in range(n - 1)]
    made = []
    for i, (title, detail) in enumerate(pts):
        cy, left = cys[i], i % 2 == 0
        x = L if left else MID_X + d / 2 + p["stub"]
        card = c.panel(x, cy - ch / 2, cw, ch, name=f"Item {i + 1} Card")
        ring = c.ring(MID_X, cy, d, name=f"Item {i + 1} Ring", color=lit, thickness=0.15, role="diagram")[0]
        num = c.text(MID_X - d / 2, cy - 0.16, d, 0.32, f"{i + 1:02d}", name=f"Point {i + 1} Number",
                     size=13 if d >= 0.56 else 12, font_role="body_bold", align="ctr", anchor="ctr", fit=False,
                     autofit=False, container=ring.id)
        a, b = (x + cw + 0.02, MID_X - d / 2 - 0.04) if left else (MID_X + d / 2 + 0.04, x - 0.02)
        stub = living.link(c, living.Path.line((b, cy), (a, cy)) if left else living.Path.line((a, cy), (b, cy)),
                           name=f"Item {i + 1} Stub", color=lit, width=1.3)
        th = p["ths"][i]
        block = p["th"] + (0.06 + p["dhs"][i] if detail else 0.0)
        by = cy - block / 2
        al = "r" if left else "l"
        t = c.text(x + pad, by + (p["th"] - th), iw, th + 0.04, title, name=f"Item {i + 1} Title", size=p["t_pt"],
                   min_size=p["t_pt"], font_role="headline", align=al, max_lines=2, line_spacing=1.0,
                   container=card.id, balance=False)
        dt = c.text(x + pad, by + p["th"] + 0.06, iw, p["dhs"][i] + 0.04, detail, name=f"Item {i + 1} Text",
                    size=p["d_pt"], min_size=p["d_pt"], color=c.s["text_secondary"], align=al, max_lines=3,
                    line_spacing=1.18, container=card.id, balance=False) if detail else None
        made.append((card, ring, num, stub, t, dt, left))
    for i, (card, ring, num, stub, t, dt, left) in enumerate(made):
        if i == 0:
            trig, dl = ("after", 0) if lead is None else ("with", 250)
        else:
            trig = m.step if _click(ctx) else "with"
            dl = 0 if trig != "with" else 150 + i * 330
            m.add(segs[i - 1], "wipe", trig, direction="top", delay=max(0, dl - 150), dur=300, level="subtle")
            trig = "with"
        m.add(ring, "wheel", trig, delay=dl, dur=600, level="subtle")
        m.add(num, "fade", "with", delay=dl + 250, dur=300, level="subtle")
        m.add(stub, "wipe", "with", direction="right" if left else "left", delay=dl + 200, dur=300)
        m.add(card, "float_up", "with", delay=dl + 260, dur=500, offset=0.02, level="subtle")
        m.add(t, "fade", "with", delay=dl + 380, dur=420, level="subtle")
        m.add(dt, "fade", "with", delay=dl + 480, dur=420)
    # light runs the whole spine, slipping behind each Ring; at rest it sits in a stretch, clear of every station
    start = cys[0] + d / 2 + 0.04
    run = living.Path.line((MID_X, start), (MID_X, cys[-1] - d / 2 - 0.04))
    keep = [_station(MID_X - d / 2, y - d / 2, MID_X + d / 2, y + d / 2) for y in cys]
    k = (n - 1) // 2                                  # the stretch nearest the middle of the spine
    t0 = _rest(run.length(), cys[k] + d / 2 - start, cys[k + 1] - d / 2 - start)
    for dot in living.packets(c, m, run, name="Spine Light", color=lit, count=1, size=0.1, tail=2, speed=1.2, rest=1400,
                              delay=600 + 330 * n, t0=t0, avoid=keep):
        c.place_before(dot, made[0][1])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== options: shared
def _opts(spec: dict):
    raw = spec.get("options")
    if not isinstance(raw, list) or not 2 <= len(raw) <= 4:
        return None
    if any(not isinstance(o, dict) or not str(o.get("name") or "").strip() or len(o.get("points") or []) > 5 for o in raw):
        return None
    return raw


def _pts(o: dict) -> list[str]:
    return [str(p) for p in (o.get("points") or [])]


def _badge_text(o: dict) -> str:
    return plain(str(o.get("badge") or i18n.t("recommended"))).upper()


def _every_or_none(opts: list[dict], key: str) -> bool:
    has = [bool(str(o.get(key) or "").strip()) for o in opts]
    return all(has) or not any(has)


def _same_shape(opts: list[dict]) -> bool:
    """Every option or none carries a value, a tagline and points: siblings are filled alike."""
    return _every_or_none(opts, "value") and _every_or_none(opts, "tagline") and \
        (all(_pts(o) for o in opts) or not any(_pts(o) for o in opts))


# ================================================================== options: tickets
FWD_X, FWD_Y = 0.1, 0.16            # how far the recommended ticket stands forward of the others
FIG_PT = {2: 48, 3: 42, 4: 34}


def _tickets_plan(spec: dict, top: float | None = None):
    opts = _opts(spec)
    if opts is None or not _same_shape(opts):
        return None
    wins = [i for i, o in enumerate(opts) if o.get("recommended")]
    if len(wins) > 1:
        return None
    win = wins[0] if wins else None
    effort = bool(opts[0].get("value"))
    n = len(opts)
    top = _plan_top(spec) if top is None else top
    gap, pad = 0.36, 0.28
    tw = (CW - gap * (n - 1)) / n
    iw = tw - 2 * pad
    figs = [str(o["value"]) if effort else f"{i + 1:02d}" for i, o in enumerate(opts)]
    badge = _badge_text(opts[win]) if win is not None else ""
    if badge and _badge_w(badge) > tw - 0.3:
        return None
    beside = 0.5 if effort else 0.0                   # the small number at the stub's right, when the figure is an effort
    fig_pt = next((pt for pt in range(FIG_PT[n], 23, -2)
                   if all(_one_line(f, "headline_light", pt) + beside <= iw for f in figs)), None)
    if fig_pt is None:
        return None                                   # an effort that is a sentence, not a figure
    fig_h = fig_pt * 1.0 / 72
    sh = pad + fig_h + pad
    pg = 0.1                                          # the perforation between the stub and the ticket
    lift = FWD_Y + (0.16 if badge else 0.0)           # the pick stands forward, its pill on its top edge
    room = FLOOR - top - lift - FWD_Y
    for name_pt, body_pt in ((24, 16), (22, 15), (21, 15), (20, 14), (19, 14), (18, 13), (17, 13)):
        tag_pt = max(13, body_pt - 1)
        cols = []
        for o in opts:
            nh = _fit(o["name"], "headline", name_pt, iw, 2, 1.0)
            th = _fit(o["tagline"], "body", tag_pt, iw, 2) if o.get("tagline") else 0.0
            hs = [_fit(x, "body", body_pt, iw - 0.26, 3) for x in _pts(o)]
            if nh is None or th is None or None in hs:
                cols = None
                break
            cols.append({"nh": nh, "th": th, "hs": hs})
        if cols is None:
            continue
        nh_m, th_m = max(x["nh"] for x in cols), max(x["th"] for x in cols)
        pts_m = max((sum(x["hs"]) + 0.1 * (len(x["hs"]) - 1)) if x["hs"] else 0.0 for x in cols)
        bh = pad + nh_m + (0.06 + th_m if th_m else 0.0) + (0.4 + pts_m if pts_m else 0.0) + pad
        if sh + pg + bh > room:
            continue
        return {"opts": opts, "win": win, "effort": effort, "n": n, "gap": gap, "pad": pad, "tw": tw, "iw": iw,
                "figs": figs, "fig_pt": fig_pt, "fig_h": fig_h, "badge": badge, "sh": sh, "pg": pg, "lift": lift,
                "bh": min(bh + 0.2, room - sh - pg), "name_pt": name_pt, "body_pt": body_pt, "tag_pt": tag_pt,
                "cols": cols, "nh_m": nh_m, "th_m": th_m, "top": top}
    return None


@form("options", "tickets", original="cards", fits=lambda s: _tickets_plan(s) is not None)
def options_tickets(spec: dict, ctx: Ctx):
    """Each option is a ticket whose stub, set off by a perforation, carries its effort (or its number) in large light
    type above its name, tagline and points; the recommended ticket is lit, stands a little forward and arrives last.
    For two to four options filled alike."""
    if _tickets_plan(spec) is None:
        return hand_back("options", spec, ctx, "options 'tickets' holds 2-4 options filled alike (a value, a tagline and "
                         "points on every option or on none), points of three lines at most; drawn as cards")
    from .signature import feature_panel
    rec = ctx.deck.add("options", "Title Only")
    rec.meta["variant"] = "tickets"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _tickets_plan(spec, _top(head)) or _tickets_plan(spec)
    opts, win, n, gap, pad, tw, iw, sh, pg, bh = (p[k] for k in ("opts", "win", "n", "gap", "pad", "tw", "iw", "sh", "pg", "bh"))
    total = sh + pg + bh
    y_s = p["top"] + p["lift"] + max(0.0, (FLOOR - p["top"] - p["lift"] - FWD_Y - total) / 2 - 0.06)
    y_b = y_s + sh + pg
    lit_c = _lit(c)
    made = {}
    for i, o in enumerate(opts):
        lit = i == win
        x = L + i * (tw + gap)
        if lit:
            stub = feature_panel(c, x - FWD_X, y_s - FWD_Y, tw + 2 * FWD_X, sh + FWD_Y, name=f"Option {i + 1} Stub")
            body = feature_panel(c, x - FWD_X, y_b, tw + 2 * FWD_X, bh + FWD_Y, name=f"Option {i + 1}")
            ink = sec = c.ink(body.fill)
        else:
            stub = c.panel(x, y_s, tw, sh, name=f"Option {i + 1} Stub")
            body = c.panel(x, y_b, tw, bh, name=f"Option {i + 1}")
            ink, sec = c.s["text"], c.s["text_secondary"]
        fx0, fw = stub.x, stub.w
        perf = c.line(fx0 + 0.2, y_b - pg / 2, fx0 + fw - 0.2, y_b - pg / 2, name=f"Option {i + 1} Perforation",
                      color=ink if lit else c.s["text_muted"], width=1.5, dash="sysDot", role="decor", alpha=80)
        tx = x + pad
        top_els = [c.text(tx, y_s + pad, iw - (0.55 if p["effort"] else 0.0), p["fig_h"] + 0.06, p["figs"][i],
                          name=f"Option {i + 1} Figure",
                          size=p["fig_pt"], min_size=p["fig_pt"], font_role="headline_light", color=ink if lit else lit_c,
                          number=not lit, max_lines=1, line_spacing=0.9, fit=False, autofit=False, balance=False,
                          container=stub.id)]
        if p["effort"]:
            top_els.append(c.text(x + tw - pad - 0.5, y_s + pad + 0.04, 0.5, 0.26, f"{i + 1:02d}",
                                  name=f"Option {i + 1} Number", size=11, font_role="body_semibold", align="r",
                                  color=ink if lit else _caption(c, stub.fill), spacing=1.4, max_lines=1, fit=False,
                                  autofit=False, container=stub.id))
        pill = None
        if lit and p["badge"]:
            pill = _badge(c, x + tw / 2 - _badge_w(p["badge"]) / 2, y_s - FWD_Y - 0.16, p["badge"], container=stub.id)
        col = p["cols"][i]
        y = y_b + pad
        els = [c.text(tx, y, iw, col["nh"] + 0.04, o["name"], name=f"Option {i + 1} Name", size=p["name_pt"],
                      min_size=p["name_pt"], font_role="headline", color=ink, max_lines=2, line_spacing=1.0,
                      accent=ink if lit and not c.dark else None, container=body.id, balance=False)]
        y += p["nh_m"]
        if p["th_m"]:
            els.append(c.text(tx, y + 0.06, iw, col["th"] + 0.04, o["tagline"], name=f"Option {i + 1} Tagline",
                              size=p["tag_pt"], min_size=p["tag_pt"], color=sec, max_lines=2, container=body.id,
                              balance=False))
            y += 0.06 + p["th_m"]
        rule, marks = None, []
        if col["hs"]:
            tone = ink if lit else lit_c
            rule = c.shape("rect", tx, y + 0.19, iw, 0.022, name=f"Option {i + 1} Rule", role="decor", overlap_ok=True,
                           fill_raw=fx.linear([(tone, 0, 85), (tone, 100, 0)], 0), line_raw=NOLINE, container=body.id)
            y += 0.4
            for q, (pt_, ph) in enumerate(zip(_pts(o), col["hs"])):
                marks.append(_marker(c, tx + 0.07, y + 0.55 * textfit.first_line_pt(p["body_pt"], 1.15) / 72, 0.13,
                                     name=f"Option {i + 1} Point {q + 1} Marker", color=tone, container=body.id,
                                     solid=lit))
                els.append(c.text(tx + 0.26, y, iw - 0.26, ph + 0.04, pt_, name=f"Option {i + 1} Point {q + 1}",
                                  size=p["body_pt"], min_size=p["body_pt"], color=ink, max_lines=3, container=body.id,
                                  accent=ink if lit and not c.dark else None, balance=False))
                y += ph + 0.1
        made[i] = (stub, body, perf, top_els, pill, els, rule, marks)
    order = [i for i in range(n) if i != win] + ([win] if win is not None else [])
    for k, i in enumerate(order):
        stub, body, perf, top_els, pill, els, rule, marks = made[i]
        lit = i == win
        trig = m.step if lit else ("after" if k == 0 else "with")
        dl = k * 140 if trig == "with" else 0
        kind = "zoom_fade" if lit else "float_up"
        m.add(body, kind, trig, delay=dl, dur=650 if lit else 520, scale_from=0.94, offset=0.02, level="subtle")
        m.add(stub, kind, "with", delay=dl + 60, dur=650 if lit else 520, scale_from=0.94, offset=0.02, level="subtle")
        m.add(perf, "wipe", "with", direction="left", delay=dl + 320, dur=450, level="subtle")
        for j, e in enumerate(top_els):
            m.add(e, "fade", "with", delay=dl + 200 + j * 80, dur=400, level="subtle")
        if pill:
            m.add(pill[0], "zoom_fade", "with", delay=dl + 380, dur=400, scale_from=0.6, level="subtle")
            m.add(pill[1], "fade", "with", delay=dl + 440, dur=300, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 260 + j * 50, dur=380, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 360, dur=400)
        for j, e in enumerate(marks):
            m.add(e, "zoom_fade", "with", delay=dl + 380 + j * 50, dur=320, scale_from=0.4)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== options: spotlight
def _spot_plan(spec: dict, top: float | None = None):
    opts = _opts(spec)
    if opts is None or len(opts) not in (2, 3) or not _same_shape(opts):
        return None
    wins = [i for i, o in enumerate(opts) if o.get("recommended")]
    if len(wins) != 1:
        return None                                   # the stage is for one recommendation
    win, n = wins[0], len(opts)
    alts = [i for i in range(n) if i != win]
    top = _plan_top(spec) if top is None else top
    room = FLOOR - top
    gap = 0.4
    sw = 3.05 if n == 3 else 4.75
    pw = CW - (n - 1) * (sw + gap)
    pp, spd = 0.4, 0.28
    piw, siw = pw - 2 * pp, sw - 2 * spd
    rec_o = opts[win]
    badge = _badge_text(rec_o)
    if _badge_w(badge) > piw:
        return None
    has_value = bool(rec_o.get("value"))
    for (pn, pb), (sn, sb) in (((32, 17), (20, 14)), ((30, 17), (20, 14)), ((28, 16), (19, 13)), ((26, 16), (18, 13)),
                               ((26, 15), (17, 13)), ((24, 15), (17, 13)), ((24, 14), (16, 13))):
        pv, sv = pn, sn + 2                           # the value stands at the head of its card, beside the pill or index
        nh = _fit(rec_o["name"], "headline", pn, piw, 2, 1.0)
        th = _fit(rec_o["tagline"], "body", pb, piw, 2) if rec_o.get("tagline") else 0.0
        hs = [_fit(x, "body_semibold", pb, piw - 0.3, 3) for x in _pts(rec_o)]
        if nh is None or th is None or None in hs or \
                (has_value and _badge_w(badge) + 0.3 + _one_line(rec_o["value"], "headline", pv) > piw):
            continue
        p_hr = max(0.32, 1.1 * pv / 72 if has_value else 0.0)
        p_need = (pp + p_hr + 0.2 + nh + (0.08 + th if th else 0.0) + (0.44 + sum(hs) + 0.12 * (len(hs) - 1) if hs else 0.0)
                  + pp)
        side = []
        for i in alts:
            o = opts[i]
            snh = _fit(o["name"], "headline", sn, siw, 2, 1.0)
            sth = _fit(o["tagline"], "body", sb, siw, 2) if o.get("tagline") else 0.0
            shs = [_fit(x, "body", sb, siw - 0.24, 3) for x in _pts(o)]
            if snh is None or sth is None or None in shs or \
                    (has_value and 0.6 + _one_line(o["value"], "headline", sv) > siw):
                side = None
                break
            side.append({"nh": snh, "th": sth, "hs": shs})
        if side is None:
            continue
        snh_m, sth_m = max(x["nh"] for x in side), max(x["th"] for x in side)
        spts = max((sum(x["hs"]) + 0.08 * (len(x["hs"]) - 1)) if x["hs"] else 0.0 for x in side)
        s_hr = max(0.24, 1.1 * sv / 72 if has_value else 0.0)
        s_need = spd + s_hr + 0.14 + snh_m + (0.06 + sth_m if sth_m else 0.0) + (0.36 + spts if spts else 0.0) + spd
        ph = max(p_need + 0.2, s_need + 0.5)
        if ph > room:
            continue
        return {"opts": opts, "win": win, "alts": alts, "n": n, "gap": gap, "pw": pw, "sw": sw, "pp": pp, "spd": spd,
                "piw": piw, "siw": siw, "badge": badge, "pn": pn, "pb": pb, "sn": sn, "sb": sb, "pv": pv, "sv": sv,
                "nh": nh, "th": th, "hs": hs, "side": side, "snh_m": snh_m, "sth_m": sth_m, "ph": ph, "sh": s_need,
                "p_hr": p_hr, "s_hr": s_hr, "value": has_value, "top": top}
    return None


@form("options", "spotlight", original="cards", fits=lambda s: _spot_plan(s) is not None)
def options_spotlight(spec: dict, ctx: Ctx):
    """The recommended option takes centre stage on a large lit plate with a soft light behind it and every point in
    full, the alternatives beside it as smaller quiet cards that arrive first. For two or three options with exactly one
    recommended."""
    if _spot_plan(spec) is None:
        return hand_back("options", spec, ctx, "options 'spotlight' needs two or three options filled alike, exactly one "
                         "recommended; drawn as cards")
    from .signature import feature_panel
    rec = ctx.deck.add("options", "Title Only")
    rec.meta["variant"] = "spotlight"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _spot_plan(spec, _top(head)) or _spot_plan(spec)
    opts, win, alts, n, gap, pw, sw, pp, spd = (p[k] for k in ("opts", "win", "alts", "n", "gap", "pw", "sw", "pp", "spd"))
    piw, siw, ph, sh_ = p["piw"], p["siw"], p["ph"], p["sh"]
    if n == 3:
        px, sxs = L + sw + gap, [L, R - sw]
    elif win == 0:
        px, sxs = L, [R - sw]
    else:
        px, sxs = R - pw, [L]
    y0 = p["top"] + max(0.0, (FLOOR - p["top"] - ph) / 2 - 0.05)
    lit_c = _lit(c)
    # the light on the stage: a soft bloom behind the plate, kept inside the content area. PowerPoint draws the
    # circle-path gradient as true circles out to the box corners, so a wide ellipse clips it at the top and bottom
    # before it fades: a soft edge feathers that clip so the pool of light has no outline
    cyb, cxb = y0 + ph / 2, px + pw / 2
    eh = min(ph + 0.9, 2 * min(cyb - (p["top"] - 0.1), 6.45 - cyb))
    ew = min(pw + 1.4, 2 * min(cxb - 0.15, 13.333 - 0.15 - cxb))
    bloom = c.shape("ellipse", cxb - ew / 2, cyb - eh / 2, ew, eh, name="Spotlight Bloom", role="decor",
                    overlap_ok=True, line_raw=NOLINE,
                    fill_raw=fx.radial([(lit_c, 0, 30 if c.dark else 18), (lit_c, 30, 14 if c.dark else 8),
                                        (lit_c, 52, 5 if c.dark else 3), (lit_c, 70, 0), (lit_c, 100, 0)]),
                    effects_raw=fx.effects(fx.soft_edge(min(28.0, eh * 72 * 0.2))))
    c.behind_content(bloom)
    # ---- the alternatives
    sides = []
    sy = y0 + (ph - sh_) / 2
    for k, i in enumerate(alts):
        o, col, x = opts[i], p["side"][k], sxs[k]
        card = c.panel(x, sy, sw, sh_, name=f"Option {i + 1}")
        on = {"container": card.id}
        tx, y = x + spd, sy + spd
        els = [c.text(tx, y + p["s_hr"] / 2 - 0.12, 0.6, 0.24, f"{i + 1:02d}", name=f"Option {i + 1} Index", size=11,
                      font_role="body_semibold", color=_caption(c, card.fill), spacing=1.6, fit=False, autofit=False, **on)]
        if p["value"]:
            els.append(c.text(tx + 0.6, y, siw - 0.6, p["s_hr"], str(o["value"]), name=f"Option {i + 1} Value",
                              size=p["sv"], min_size=p["sv"], font_role="headline", align="r", anchor="ctr", max_lines=1,
                              line_spacing=0.95, fit=False, autofit=False, balance=False, **on))
        y += p["s_hr"] + 0.14
        els.append(c.text(tx, y, siw, col["nh"] + 0.04, o["name"], name=f"Option {i + 1} Name", size=p["sn"],
                          min_size=p["sn"], font_role="headline", max_lines=2, line_spacing=1.0, balance=False, **on))
        y += p["snh_m"]
        if p["sth_m"]:
            els.append(c.text(tx, y + 0.06, siw, col["th"] + 0.04, o["tagline"], name=f"Option {i + 1} Tagline",
                              size=p["sb"], min_size=p["sb"], color=c.s["text_secondary"], max_lines=2, balance=False, **on))
            y += 0.06 + p["sth_m"]
        marks = []
        if col["hs"]:
            els.append(_rule(c, tx, y + 0.18, siw, name=f"Option {i + 1} Rule", container=card.id))
            y += 0.36
            for q, (pt_, h_) in enumerate(zip(_pts(o), col["hs"])):
                marks.append(_marker(c, tx + 0.06, y + 0.55 * textfit.first_line_pt(p["sb"], 1.15) / 72, 0.12,
                                     name=f"Option {i + 1} Point {q + 1} Marker", color=c.s["text_muted"], **on))
                els.append(c.text(tx + 0.24, y, siw - 0.24, h_ + 0.04, pt_, name=f"Option {i + 1} Point {q + 1}",
                                  size=p["sb"], min_size=p["sb"], color=c.s["text_secondary"], max_lines=3,
                                  balance=False, **on))
                y += h_ + 0.08
        sides.append((card, els, marks))
    # ---- the recommended option on its lit plate
    o = opts[win]
    plate = feature_panel(c, px, y0, pw, ph, name=f"Option {win + 1}")
    ink = c.ink(plate.fill)
    acc = ink if not c.dark else None
    on = {"container": plate.id}
    tx, y = px + pp, y0 + pp
    pill, plab = _badge(c, tx, y + p["p_hr"] / 2 - 0.16, p["badge"], container=plate.id)
    pel = []
    if p["value"]:
        pel.append(c.text(tx + _badge_w(p["badge"]) + 0.3, y, piw - _badge_w(p["badge"]) - 0.3, p["p_hr"], str(o["value"]),
                          name=f"Option {win + 1} Value", size=p["pv"], min_size=p["pv"], font_role="headline", color=ink,
                          align="r", anchor="ctr", max_lines=1, line_spacing=0.95, fit=False, autofit=False,
                          balance=False, **on))
    y += p["p_hr"] + 0.2
    pel += [c.text(tx, y, piw, p["nh"] + 0.04, o["name"], name=f"Option {win + 1} Name", size=p["pn"], min_size=p["pn"],
                  font_role="headline", color=ink, max_lines=2, line_spacing=1.0, accent=acc, balance=False, **on)]
    y += p["nh"]
    if p["th"]:
        pel.append(c.text(tx, y + 0.08, piw, p["th"] + 0.04, o["tagline"], name=f"Option {win + 1} Tagline", size=p["pb"],
                          min_size=p["pb"], color=ink, max_lines=2, accent=acc, balance=False, **on))
        y += 0.08 + p["th"]
    prule, pmarks = None, []
    if p["hs"]:
        prule = c.shape("rect", tx, y + 0.22, piw, 0.022, name=f"Option {win + 1} Rule", role="decor", overlap_ok=True,
                        fill_raw=fx.linear([(ink, 0, 80), (ink, 100, 0)], 0), line_raw=NOLINE, container=plate.id)
        y += 0.44
        for q, (pt_, h_) in enumerate(zip(_pts(o), p["hs"])):
            pmarks.append(_marker(c, tx + 0.08, y + 0.55 * textfit.first_line_pt(p["pb"], 1.15) / 72, 0.14,
                                  name=f"Option {win + 1} Point {q + 1} Marker", color=ink, solid=True, **on))
            pel.append(c.text(tx + 0.3, y, piw - 0.3, h_ + 0.04, pt_, name=f"Option {win + 1} Point {q + 1}", size=p["pb"],
                              min_size=p["pb"], font_role="body_semibold", color=ink, max_lines=3, accent=acc,
                              balance=False, **on))
            y += h_ + 0.12
    # ---- motion: the alternatives first and quietly, then the light comes up on the recommendation
    for k, (card, els, marks) in enumerate(sides):
        m.add(card, "float_up", "after" if k == 0 else "with", delay=k * 140, dur=500, offset=0.02, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=k * 140 + 160 + j * 50, dur=380, level="subtle")
        for j, e in enumerate(marks):
            m.add(e, "fade", "with", delay=k * 140 + 260 + j * 50, dur=300)
    m.add(plate, "zoom_fade", m.step, dur=700, scale_from=0.94, level="subtle")
    m.add(bloom, "fade", "with", delay=150, dur=900, level="subtle")
    m.add(pill, "zoom_fade", "with", delay=300, dur=420, scale_from=0.6, level="subtle")
    m.add(plab, "fade", "with", delay=360, dur=300, level="subtle")
    for j, e in enumerate(pel):
        m.add(e, "fade", "with", delay=380 + j * 70, dur=420, level="subtle")
    m.add(prule, "wipe", "with", direction="left", delay=460, dur=420)
    for j, e in enumerate(pmarks):
        m.add(e, "zoom_fade", "with", delay=520 + j * 70, dur=320, scale_from=0.4)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== comparison: shared
def _sides(spec: dict):
    """The two sides as the original reads them: labels, points (one to five a side) and tags - 'Today' and
    'With Cato' only when the right side is Cato and the tag is not the label again, else the tags the spec gives."""
    left, right = spec.get("left"), spec.get("right")
    if not (isinstance(left, dict) and isinstance(right, dict) and left.get("label") and right.get("label")):
        return None
    lp, rp = [str(p) for p in left.get("points") or []], [str(p) for p in right.get("points") or []]
    if not (1 <= len(lp) <= 5 and 1 <= len(rp) <= 5):
        return None
    cato = "cato" in plain(str(right["label"])).lower()

    def tag(side: dict, default: str) -> str:
        t = plain(str(side.get("tag", default if cato else "") or "")).upper()
        return "" if "tag" not in side and t == plain(str(side["label"])).upper() else t
    return {"ll": str(left["label"]), "rl": str(right["label"]), "lp": lp, "rp": rp, "cato": cato,
            "lt": tag(left, i18n.t("today")), "rt": tag(right, i18n.t("with_cato"))}


def _label_pt(s: dict, w: float, sizes=(28, 26, 24, 22, 20)) -> float | None:
    if any(t and _one_line(t, "body_semibold", 11, 1.4) > w for t in (s["lt"], s["rt"])):
        return None
    return next((pt for pt in sizes if _one_line(s["ll"], "headline", pt) <= w and _one_line(s["rl"], "headline", pt) <= w),
                None)


# ================================================================== comparison: split
SEAM = 0.4                          # the gap between the two plates, where the seam runs
PAD_IN, PAD_OUT = 0.34, 0.4         # from the seam side of a plate to its words; from its outer edge to its words


def _split_plan(spec: dict, top: float | None = None):
    s = _sides(spec)
    if s is None or len(s["lp"]) != len(s["rp"]) or not 2 <= len(s["lp"]) <= 5:
        return None                                   # mirrored rows are read pair by pair
    top = _plan_top(spec) if top is None else top
    room = FLOOR - top
    hw = (CW - SEAM) / 2
    tw = hw - PAD_IN - PAD_OUT
    lab_pt = _label_pt(s, tw)
    if lab_pt is None:
        return None
    tags = bool(s["lt"] or s["rt"])
    head = 0.3 + (0.3 if tags else 0.0) + 1.15 * lab_pt / 72 + 0.2
    for pt in (20, 19, 18, 17, 16, 15, 14, 13):
        hl = [_fit(x, "body", pt, tw, 3) for x in s["lp"]]
        hr = [_fit(x, "body_semibold", pt, tw, 3) for x in s["rp"]]
        if None in hl or None in hr:
            continue
        hs = [max(a, b) + 0.26 for a, b in zip(hl, hr)]
        if head + sum(hs) + 0.2 <= room:
            return {**s, "hw": hw, "tw": tw, "lab_pt": lab_pt, "tags": tags, "head": head, "pt": pt, "hs": hs,
                    "spare": room - head - sum(hs) - 0.2, "top": top}
    return None


@form("comparison", "split", fits=lambda s: _split_plan(s) is not None)
def comparison_split(spec: dict, ctx: Ctx):
    """Two plates either side of a lit seam, the old way quiet on the left and the new way lit on the right, each side
    set against the seam so every pair of points sits level across it while light runs down the seam. Needs the same
    number of points on both sides."""
    if _split_plan(spec) is None:
        return hand_back("comparison", spec, ctx, "comparison 'split' needs two to five points on each side, the same "
                         "number on both, each up to three lines; drawn as the panel")
    from .signature import feature_panel
    rec = ctx.deck.add("comparison", "Title Only")
    rec.meta["variant"] = "split"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _split_plan(spec, _top(head)) or _split_plan(spec)
    hw, tw, lab_pt, pt = p["hw"], p["tw"], p["lab_pt"], p["pt"]
    rows = len(p["hs"])
    hs = [h + min(0.34, p["spare"] / rows) for h in p["hs"]]
    H = p["head"] + sum(hs) + 0.2
    y0 = p["top"] + max(0.0, (FLOOR - p["top"] - H) / 2 - 0.06)
    lit_c = _lit(c)
    quiet = c.panel(L, y0, hw, H, name="Left Half")
    bright = feature_panel(c, R - hw, y0, hw, H, name="Right Half")
    ink = c.ink(bright.fill)
    acc = ink if not c.dark else None
    lx, rx = L + PAD_OUT, R - hw + PAD_IN
    lab_h = 1.15 * lab_pt / 72
    ty = y0 + 0.3
    ly = ty + (0.3 if p["tags"] else 0.0)
    ltag = c.text(lx, ty, tw, 0.24, p["lt"], name="Left Tag", size=11, font_role="body_semibold", align="r",
                  color=_caption(c, quiet.fill), spacing=1.4, fit=False, autofit=False, container=quiet.id) if p["lt"] else None
    rtag = c.text(rx, ty, tw, 0.24, p["rt"], name="Right Tag", size=11, font_role="body_semibold", color=ink, spacing=1.4,
                  fit=False, autofit=False, container=bright.id) if p["rt"] else None
    llab = c.text(lx, ly, tw, lab_h + 0.04, p["ll"], name="Left Label", size=lab_pt, min_size=lab_pt, font_role="headline",
                  color=c.s["text_secondary"], align="r", max_lines=1, line_spacing=1.0, balance=False, container=quiet.id)
    rlab = c.text(rx, ly, tw, lab_h + 0.04, p["rl"], name="Right Label", size=lab_pt, min_size=lab_pt, font_role="headline",
                  color=ink, max_lines=1, line_spacing=1.0, accent=acc, balance=False, container=bright.id)
    lrows, rrows, cys = [], [], []
    y = y0 + p["head"]
    for i, h in enumerate(hs):
        # each pair is ruled off on both plates at the same height: the rows read as one line through the seam
        lrule = _rule(c, lx, y, tw, name=f"Left {i + 1} Rule", container=quiet.id, alpha=55)
        rrule = _rule(c, rx, y, tw, name=f"Right {i + 1} Rule", color=ink, alpha=40, container=bright.id)
        lt = c.text(lx, y + 0.06, tw, h - 0.12, p["lp"][i], name=f"Left {i + 1}", size=pt, min_size=pt, align="r",
                    anchor="ctr", color=c.s["text_secondary"], max_lines=3, container=quiet.id, balance=False)
        rt = c.text(rx, y + 0.06, tw, h - 0.12, p["rp"][i], name=f"Right {i + 1}", size=pt, min_size=pt,
                    font_role="body_semibold", anchor="ctr", color=ink, max_lines=3, accent=acc, container=bright.id,
                    balance=False)
        lrows.append((lrule, lt))
        rrows.append((rrule, rt))
        cys.append(y + h / 2)
        y += h
    # the seam: a line of light the height of the plates, a station where each pair crosses it
    sd = 0.18
    seam_path = living.Path.line((MID_X, y0 + 0.1), (MID_X, y0 + H - 0.1))
    seam = living.link(c, seam_path, name="Seam", color=lit_c, width=1.8)
    stations = [c.ring(MID_X, cy, sd, name=f"Pair {i + 1} Station", kind="disc", color=lit_c, role="diagram")[0]
                for i, cy in enumerate(cys)]
    m.add(quiet, "fade", "after", dur=500, level="subtle")
    m.stagger([ltag, llab], "fade", first="with", gap=90, dur=420, level="subtle")
    for i, (rule, t) in enumerate(lrows):
        m.add(rule, "wipe", "with", direction="right", delay=200 + i * 110, dur=420)
        m.add(t, "fade", "with", delay=220 + i * 110, dur=450, level="subtle")
    m.add(seam, "wipe", m.step, direction="top", dur=600, level="subtle")
    m.add(bright, "wipe", "with", direction="left", delay=150, dur=700, level="subtle")
    m.stagger([rtag, rlab], "fade", first="with", gap=90, dur=420, level="subtle")
    for i, ((rule, t), st) in enumerate(zip(rrows, stations)):
        trig = m.step if (_click(ctx) and i) else "with"
        dl = 0 if trig != "with" else 350 + i * 170
        m.add(st, "zoom_fade", trig, delay=dl, dur=380, scale_from=0.3, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl + 60, dur=420)
        m.add(t, "float_up", "with", delay=dl + 100, dur=480, level="subtle")
    keep = [_station(MID_X - sd / 2, cy - sd / 2, MID_X + sd / 2, cy + sd / 2) for cy in cys]
    k = (rows - 1) // 2
    t0 = _rest(seam_path.length(), cys[k] + sd / 2 - (y0 + 0.1), cys[k + 1] - sd / 2 - (y0 + 0.1))
    living.packets(c, m, seam_path, name="Seam Light", color=lit_c, count=1, size=0.1, tail=2, speed=1.1, rest=1500,
                   delay=900 + 170 * rows, t0=t0, avoid=keep)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== comparison: tally
T_PAD, T_GUT, MARK_COL, MARK_D = 0.34, 0.5, 0.8, 0.28


def _tally_plan(spec: dict, top: float | None = None):
    s = _sides(spec)
    if s is None or len(s["lp"]) != len(s["rp"]) or not 2 <= len(s["lp"]) <= 5:
        return None
    if not s["cato"]:
        return None                                   # a filled mark is a claim for Cato: only where the right side is Cato
    n = len(s["lp"])
    top = _plan_top(spec) if top is None else top
    room = FLOOR - top
    hw = (CW - 2 * T_PAD - T_GUT) / 2
    tw = hw - MARK_COL - 0.1
    lab_pt = _label_pt(s, tw, (24, 22, 20))
    if lab_pt is None:
        return None
    tags = bool(s["lt"] or s["rt"])
    head = 0.22 + (0.28 if tags else 0.0) + 1.15 * lab_pt / 72 + 0.14
    tot_pt = 30 if n <= 3 else 26
    foot = 0.1 + 0.07 + 0.08 + 1.1 * tot_pt / 72 + 0.16
    for pt in (18, 17, 16, 15, 14, 13):
        hl = [_fit(x, "body", pt, tw, 3) for x in s["lp"]]
        hr = [_fit(x, "body_semibold", pt, tw, 3) for x in s["rp"]]
        if None in hl or None in hr:
            continue
        hs = [max(a, b, MARK_D) + 0.16 for a, b in zip(hl, hr)]
        if head + sum(hs) + foot <= room:
            return {**s, "n": n, "hw": hw, "tw": tw, "lab_pt": lab_pt, "tags": tags, "head": head, "foot": foot,
                    "tot_pt": tot_pt, "pt": pt, "hs": hs, "spare": room - head - sum(hs) - foot, "top": top}
    return None


@form("comparison", "tally", fits=lambda s: _tally_plan(s) is not None)
def comparison_tally(spec: dict, ctx: Ctx):
    """A score sheet: a ruled row per pair of points, an open Ring against each point of the old way and a filled,
    numbered Ring for each of Cato's down a lit column, the totals at the foot under a double rule. Needs the same
    number of points on both sides, and Cato on the right."""
    if _tally_plan(spec) is None:
        return hand_back("comparison", spec, ctx, "comparison 'tally' needs Cato on the right and two to five points on "
                         "each side, the same number on both; drawn as the panel")
    rec = ctx.deck.add("comparison", "Title Only")
    rec.meta["variant"] = "tally"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _tally_plan(spec, _top(head)) or _tally_plan(spec)
    n, hw, tw, lab_pt, pt = p["n"], p["hw"], p["tw"], p["lab_pt"], p["pt"]
    hs = [h + min(0.3, p["spare"] / n) for h in p["hs"]]
    H = p["head"] + sum(hs) + p["foot"]
    y0 = p["top"] + max(0.0, (FLOOR - p["top"] - H) / 2 - 0.06)
    lit_c = _lit(c)
    sheet = c.panel(L, y0, CW, H, name="Score Sheet")
    on = {"container": sheet.id}
    lx = L + T_PAD
    rx = lx + hw + T_GUT
    lmx, rmx = lx + tw + 0.1 + MARK_COL / 2, rx + tw + 0.1 + MARK_COL / 2
    # the column that scores: a band of light down the marks for Cato, from the first row to the total (not up into
    # the heads, where an empty tinted cell read as a missing header)
    bw = MARK_COL - 0.1
    band = c.shape("roundRect", rmx - bw / 2, y0 + p["head"] - 0.06, bw, H - p["head"] + 0.06 - 0.12, name="Score Column",
                   role="decor", overlap_ok=True,
                   adj={"adj": int(min(50000, c.radius() / bw * 100000))}, container=sheet.id,
                   fill_raw=fx.linear([(c.s["brand"], 0, 40 if c.dark else 16), (c.s["brand"], 100, 12 if c.dark else 6)], 90),
                   line_raw=f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{lit_c}"><a:alpha val="40000"/></a:srgbClr>'
                            f'</a:solidFill></a:ln>')
    div = _rule(c, lx + hw + T_GUT / 2, y0 + 0.24, H - 0.48, name="Sheet Divider", vertical=True, container=sheet.id)
    lab_h = 1.15 * lab_pt / 72
    ty = y0 + 0.22
    ly = ty + (0.28 if p["tags"] else 0.0)
    heads = []
    for side, x, tag, lab in (("Left", lx, p["lt"], p["ll"]), ("Right", rx, p["rt"], p["rl"])):
        if tag:
            heads.append(c.text(x, ty, tw, 0.24, tag, name=f"{side} Tag", size=11, font_role="body_semibold",
                                color=c.accent_text if side == "Right" else _caption(c, sheet.fill), spacing=1.4,
                                fit=False, autofit=False, **on))
        heads.append(c.text(x, ly, tw, lab_h + 0.04, lab, name=f"{side} Label", size=lab_pt, min_size=lab_pt,
                            font_role="headline", color=c.s["text"] if side == "Right" else c.s["text_secondary"],
                            max_lines=1, line_spacing=1.0, balance=False, **on))
    made = []
    y = y0 + p["head"]
    for i, h in enumerate(hs):
        rule = _rule(c, lx - 0.1, y, CW - 2 * T_PAD + 0.2, name=f"Row {i + 1} Rule", alpha=50, **on)
        cy = y + h / 2
        lt = c.text(lx, y + 0.06, tw, h - 0.12, p["lp"][i], name=f"Left {i + 1}", size=pt, min_size=pt, anchor="ctr",
                    color=c.s["text_secondary"], max_lines=3, balance=False, **on)
        against = c.ring(lmx, cy, MARK_D, name=f"Left {i + 1} Mark", color=c.s["text_muted"], thickness=0.12,
                         role="diagram")[0]
        against.container = sheet.id
        rt = c.text(rx, y + 0.06, tw, h - 0.12, p["rp"][i], name=f"Right {i + 1}", size=pt, min_size=pt, anchor="ctr",
                    font_role="body_semibold", max_lines=3, balance=False, **on)
        mark = c.ring(rmx, cy, MARK_D, name=f"Right {i + 1} Mark", kind="disc", color=lit_c, role="diagram")[0]
        mark.container = sheet.id
        count = c.text(rmx - MARK_D / 2, cy - 0.14, MARK_D, 0.28, str(i + 1), name=f"Right {i + 1} Number", size=11,
                       font_role="body_bold", color=c.ink(lit_c), align="ctr", anchor="ctr", fit=False, autofit=False,
                       container=mark.id)
        made.append((rule, lt, against, rt, mark, count))
        y += h
    # the foot: a double rule under each column of marks, the totals beneath it
    fy = y + 0.1
    doubles = []
    for side, mx in (("Left", lmx), ("Right", rmx)):
        for k in range(2):
            doubles.append(c.shape("rect", mx - MARK_COL / 2 + 0.12, fy + k * 0.07 - 0.008, MARK_COL - 0.24, 0.016,
                                   name=f"{side} Total Rule {k + 1}", role="decor", overlap_ok=True, container=sheet.id,
                                   fill_raw=fx.linear([(c.s["text_muted"], 0, 75), (c.s["text_muted"], 100, 75)], 0),
                                   line_raw=NOLINE))
    th_ = 1.1 * p["tot_pt"] / 72
    tw_ = MARK_COL + 0.7
    ltot = c.text(lmx - tw_ / 2, fy + 0.15, tw_, th_ + 0.04, f"0/{n}", name="Left Total", size=p["tot_pt"],
                  min_size=p["tot_pt"], font_role="headline", color=c.s["text_secondary"], align="ctr", max_lines=1,
                  line_spacing=0.95, fit=False, autofit=False, balance=False, **on)
    rtot = c.text(rmx - tw_ / 2, fy + 0.15, tw_, th_ + 0.04, f"{n}/{n}", name="Right Total", size=p["tot_pt"],
                  min_size=p["tot_pt"], font_role="headline", color=c.s["accent"], number=True, align="ctr", max_lines=1,
                  line_spacing=0.95, fit=False, autofit=False, balance=False, **on)
    m.add(sheet, "fade", "after", dur=450, level="subtle")
    m.add(band, "wipe", "with", direction="top", delay=150, dur=650)
    m.add(div, "wipe", "with", direction="top", delay=150, dur=600)
    m.stagger(heads, "fade", first="with", gap=80, dur=400, level="subtle")
    for i, (rule, lt, against, rt, mark, count) in enumerate(made):
        trig = m.step if (_click(ctx) and i) else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 300
        m.add(lt, "fade", trig, delay=dl, dur=400, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl, dur=450)
        m.add(against, "fade", "with", delay=dl + 120, dur=350, level="subtle")
        m.add(rt, "fade", "with", delay=dl + 150, dur=400, level="subtle")
        m.add(mark, "zoom_fade", "with", delay=dl + 230, dur=380, scale_from=0.3, level="subtle")
        m.add(count, "fade", "with", delay=dl + 330, dur=250, level="subtle")
    for j, e in enumerate(doubles):
        m.add(e, "wipe", "after" if j == 0 else "with", direction="left", delay=j * 50, dur=350)
    m.add(ltot, "fade", "with", delay=200, dur=450, level="subtle")
    m.add(rtot, "zoom_fade", "with", delay=320, dur=550, scale_from=0.7, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== cta: banner
STEP_D = 0.44


def _banner_plan(spec: dict, top: float | None = None):
    steps, ask = spec.get("steps"), str(spec.get("ask") or "").strip()
    if not ask or not isinstance(steps, list) or not 2 <= len(steps) <= 4:
        return None                                   # the band is the ask: no ask, no banner
    if any(not isinstance(s, dict) or not str(s.get("title") or "").strip() for s in steps):
        return None
    n = len(steps)
    metas = [" · ".join(str(v) for v in (s.get("owner"), s.get("when")) if v) for s in steps]
    texts = [str(s.get("text") or "").strip() for s in steps]
    if (any(metas) and not all(metas)) or (any(texts) and not all(texts)):
        return None                                   # an owner and a date on every card or on none
    top = _plan_top(spec) if top is None else top
    room = FLOOR - top
    k_txt, a_txt = _ask_parts(ask)
    rd = 0.8
    ax = L + 0.4 + rd + 0.4
    aw = R - 0.4 - ax
    if k_txt and _one_line(k_txt.upper(), "body_semibold", 11, 1.6) > aw:
        k_txt, a_txt = None, ask
    a_pt = ah = None
    for pt in (32, 30, 28, 26, 24, 22):
        ah = _fit(a_txt, "headline", pt, aw, 2, 1.0)
        if ah is not None:
            a_pt = pt
            break
    if a_pt is None:
        return None
    bh = max(1.2, 0.32 + (0.34 if k_txt else 0.0) + ah + 0.32)
    lane = 0.32 + STEP_D + 0.14                       # from the band to the cards, the numbered stations between
    gap, pad = 0.3, 0.26
    cw = (CW - gap * (n - 1)) / n
    iw = cw - 2 * pad
    for t_pt, x_pt in ((22, 15), (20, 15), (19, 14), (18, 14), (17, 13), (16, 13)):
        ths = [_fit(s["title"], "headline", t_pt, iw, 2, 1.0) for s in steps]
        mhs = [_fit(mt, "body_semibold", 13, iw, 2, 1.1) if mt else 0.0 for mt in metas]
        xhs = [_fit(t, "body", x_pt, iw, 3, 1.18) if t else 0.0 for t in texts]
        if None in ths or None in mhs or None in xhs:
            continue
        th, mh, xh = max(ths), max(mhs), max(xhs)
        ch = pad + th + (0.1 + mh if mh else 0.0) + (0.1 + xh if xh else 0.0) + pad
        if bh + lane + ch > room:
            continue
        return {"steps": steps, "n": n, "metas": metas, "texts": texts, "k_txt": k_txt, "a_txt": a_txt, "a_pt": a_pt,
                "ah": ah, "aw": aw, "ax": ax, "rd": rd, "bh": bh, "lane": lane, "gap": gap, "pad": pad, "cw": cw, "iw": iw,
                "t_pt": t_pt, "x_pt": x_pt, "ths": ths, "th": th, "mh": mh, "xhs": xhs,
                "ch": min(ch + 0.16, room - bh - lane), "top": top}
    return None


@form("cta", "banner", fits=lambda s: _banner_plan(s) is not None)
def cta_banner(spec: dict, ctx: Ctx):
    """The ask first, in large type on one wide lit band beside the Cato Ring, then the steps as a row of numbered
    cards with their owner and date, light running the rail from the first number to the last. For two to four steps
    and an ask."""
    if _banner_plan(spec) is None:
        return hand_back("cta", spec, ctx, "cta 'banner' needs an `ask` of two lines and two to four steps, an owner or "
                         "date on every step or on none; drawn as columns")
    from .signature import feature_panel
    rec = ctx.deck.add("cta", "Title Only")
    rec.meta["variant"] = "banner"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _banner_plan(spec, _top(head)) or _banner_plan(spec)
    steps, n, bh, ch, cw, gap, pad, iw = (p[k] for k in ("steps", "n", "bh", "ch", "cw", "gap", "pad", "iw"))
    lit = _lit(c)
    total = bh + p["lane"] + ch
    y0 = p["top"] + max(0.0, (FLOOR - p["top"] - total) / 2 - 0.06)
    # ---- the ask on its band
    band = feature_panel(c, L, y0, CW, bh, name="Ask Band")
    ink = c.ink(band.fill)
    rd = p["rd"]
    ring = c.ring(L + 0.4 + rd / 2, y0 + bh / 2, rd, name="Ask Ring", color=c.s["accent"] if c.dark else ink, role="ring")[0]
    ring.container = band.id
    body = (0.34 if p["k_txt"] else 0.0) + p["ah"]
    ay = y0 + (bh - body) / 2
    ask_k = c.text(p["ax"], ay, p["aw"], 0.24, p["k_txt"].upper(), name="Ask Kicker", size=11, font_role="body_semibold",
                   color=ink, spacing=1.6, max_lines=1, fit=False, autofit=False, container=band.id,
                   balance=False) if p["k_txt"] else None
    ask = c.text(p["ax"], ay + (0.34 if p["k_txt"] else 0.0), p["aw"], p["ah"] + 0.06, p["a_txt"], name="Ask",
                 size=p["a_pt"], min_size=p["a_pt"], font_role="headline", color=ink, line_spacing=1.0, max_lines=2,
                 accent=ink if not c.dark else None, container=band.id, balance=False)
    # ---- the stations and the cards beneath them
    yl = y0 + bh + 0.32 + STEP_D / 2
    yc = yl + STEP_D / 2 + 0.14
    xs = [L + i * (cw + gap) + pad + STEP_D / 2 for i in range(n)]
    links = [living.link(c, living.Path.line((xs[i] + STEP_D / 2 + 0.06, yl), (xs[i + 1] - STEP_D / 2 - 0.06, yl)),
                         name=f"Step {i + 1} Rail", color=lit, width=1.6) for i in range(n - 1)]
    made = []
    for i, s in enumerate(steps):
        x = L + i * (cw + gap)
        card = c.panel(x, yc, cw, ch, name=f"Step {i + 1} Card")
        disc = c.ring(xs[i], yl, STEP_D, name=f"Step {i + 1} Marker", kind="disc", color=lit, role="diagram")[0]
        num = c.text(xs[i] - STEP_D / 2, yl - 0.15, STEP_D, 0.3, str(i + 1), name=f"Step {i + 1} Number", size=14,
                     font_role="headline", color=c.ink(lit), align="ctr", anchor="ctr", fit=False, autofit=False,
                     container=disc.id)
        body = p["th"] + (0.1 + p["mh"] if p["mh"] else 0.0) + (0.1 + max(p["xhs"]) if p["texts"][i] else 0.0)
        ty = yc + max(pad, (ch - body) / 2)              # the words sit in the middle of the card, however few
        t = c.text(x + pad, ty, iw, p["ths"][i] + 0.04, s["title"], name=f"Step {i + 1} Title", size=p["t_pt"],
                   min_size=p["t_pt"], font_role="headline", max_lines=2, line_spacing=1.0, container=card.id, balance=False)
        my = ty + p["th"] + 0.1
        who = c.text(x + pad, my, iw, p["mh"] + 0.04, p["metas"][i], name=f"Step {i + 1} Owner", size=13, min_size=13,
                     font_role="body_semibold", color=c.accent_text, line_spacing=1.1, max_lines=2, container=card.id,
                     balance=False) if p["metas"][i] else None
        xy = my + (p["mh"] + 0.1 if p["mh"] else 0.0)
        tx = c.text(x + pad, xy, iw, p["xhs"][i] + 0.04, p["texts"][i], name=f"Step {i + 1} Text", size=p["x_pt"],
                    min_size=p["x_pt"], color=c.s["text_secondary"], line_spacing=1.18, max_lines=3, container=card.id,
                    balance=False) if p["texts"][i] else None
        made.append((card, disc, num, t, who, tx))
    m.add(band, "zoom_fade", "after", dur=650, scale_from=0.97, level="subtle")
    m.add(ring, "wheel", "with", delay=200, dur=1000)
    m.add(ask_k, "fade", "with", delay=260, dur=400, level="subtle")
    m.add(ask, "fade", "with", delay=320, dur=500, level="subtle")
    for i, (card, disc, num, t, who, tx) in enumerate(made):
        trig = m.step if (_click(ctx) or i == 0) else "with"
        dl = 0 if trig != "with" else i * 260
        if i:
            m.add(links[i - 1], "wipe", trig, direction="left", delay=max(0, dl - 200), dur=350, level="subtle")
            trig = "with"
        m.add(disc, "zoom_fade", trig, delay=dl, dur=420, scale_from=0.5, level="subtle")
        m.add(num, "fade", "with", delay=dl + 120, dur=300, level="subtle")
        m.add(card, "float_up", "with", delay=dl + 80, dur=520, offset=0.02, level="subtle")
        for j, e in enumerate(x_ for x_ in (t, who, tx) if x_ is not None):
            m.add(e, "fade", "with", delay=dl + 200 + j * 80, dur=420, level="subtle")
    # light runs the rail toward the last step; at rest it sits in the last stretch, clear of the stations
    run = living.Path.line((xs[0] + STEP_D / 2 + 0.06, yl), (xs[-1] - STEP_D / 2 - 0.06, yl))
    keep = [_station(x - STEP_D / 2, yl - STEP_D / 2, x + STEP_D / 2, yl + STEP_D / 2) for x in xs]
    x_run = xs[0] + STEP_D / 2 + 0.06
    t0 = _rest(run.length(), xs[-2] + STEP_D / 2 - x_run, xs[-1] - STEP_D / 2 - x_run)
    for dot in living.packets(c, m, run, name="Rail Light", color=lit, count=1, size=0.1, tail=2, speed=2.0, rest=1300,
                              delay=900 + 260 * n, t0=t0, avoid=keep):
        c.place_before(dot, made[0][1])
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== exec_summary: memo
# exec_summary has no `ask` of its own; the memo boxes one when the slide gives it. The other exec_summary layouts
# have no place for it, so a slide that sets one is dealt the memo (base.NEEDS: the deal offers only the layouts that
# draw such a field, and a layout set by hand without a place for it says so)
NEEDS.setdefault("exec_summary", {})["ask"] = ("memo",)
MEMO_LW, MEMO_GUT, MEMO_NW = 4.6, 0.7, 0.62


def _memo_plan(spec: dict, top: float | None = None):
    pts = spec.get("points")
    if not isinstance(pts, list) or not 3 <= len(pts) <= 4 or spec.get("layout") == "grid":
        return None                                   # the first point leads: it needs two behind it
    if any(not isinstance(p, dict) or not str(p.get("title") or "").strip() or p.get("quote") for p in pts):
        return None
    first, col = pts[0], list(enumerate(pts[1:], 2))
    if first.get("tone") == "risk":
        return None                                   # a memo leads with its argument, not with a warning
    mets = [bool(p.get("metric")) for _, p in col]
    texts = [bool(p.get("text")) for _, p in col]
    if (any(mets) and not all(mets)) or (any(texts) and not all(texts)):
        return None                                   # a number and a detail beside every listed point or beside none
    ask = str(spec.get("ask") or "").strip() or None
    top = _plan_top(spec) if top is None else top
    fh = k_txt = a_txt = a_pt = ah = None
    kw = 0.0
    if ask:
        k_txt, a_txt = _ask_parts(ask)
        kw = 2.6 if k_txt else 0.0
        if k_txt and _one_line(k_txt.upper(), "body_semibold", 11, 1.6) > kw - 0.3:
            k_txt, a_txt, kw = None, ask, 0.0
        aw = CW - 0.8 - kw
        a_pt = next((pt for pt in (24, 22, 21, 20, 19, 18) if _fit(a_txt, "headline", pt, aw, 2, 1.05) is not None), None)
        if a_pt is None:
            return None
        ah = _h(a_txt, "headline", a_pt, aw, 1.05)
        fh = max(0.8, 0.24 + ah + 0.24)
    room = FLOOR - top - (fh + 0.28 if ask else 0.0)
    cx = L + MEMO_LW + MEMO_GUT
    mw = max((_one_line(p["metric"], "headline", 22) for _, p in col), default=0.0) + 0.1 if all(mets) else 0.0
    if mw > 2.0:
        return None
    tw = R - cx - MEMO_NW - (mw + 0.2 if mw else 0.0)
    # the lead: the first point set large - its number, its figure, its claim, its detail
    lead = None
    lm_pt = None
    if first.get("metric"):
        lm_pt = next((x for x in (48, 40, 34, 28) if _one_line(first["metric"], "headline_light", x) <= MEMO_LW), None)
        if lm_pt is None:
            return None
    lmh = lm_pt * 1.05 / 72 + 0.1 if lm_pt else 0.0
    for l_pt, lt_pt in ((40, 18), (36, 18), (32, 18), (30, 18), (28, 17), (26, 17), (24, 16), (22, 15), (20, 15)):
        # a short lead earns the larger type; a long one stays at 32pt or under so it never fills the column
        lh = _fit(first["title"], "headline_light", l_pt, MEMO_LW, 2 if l_pt > 32 else 4, 1.08)
        lth = _fit(first["text"], "body", lt_pt, MEMO_LW, 6, 1.25) if first.get("text") else 0.0
        if lh is None or lth is None:
            continue
        total = 0.4 + lmh + lh + (0.16 + lth if lth else 0.0)
        if total <= room:
            lead = {"l_pt": l_pt, "lh": lh, "lt_pt": lt_pt, "lth": lth, "lm_pt": lm_pt, "lmh": lmh, "total": total}
            break
    if lead is None:
        return None
    sizes = ((19, 15), (18, 15), (18, 14), (17, 14), (16, 13), (15, 13))
    for c_pt, x_pt in (((22, 15), (20, 15)) if not any(texts) and not mw else ()) + sizes:
        rows = []
        for num, p in col:
            th = _fit(p["title"], "body_semibold", c_pt, tw, 2, 1.1)
            xh = _fit(p["text"], "body", x_pt, tw, 3, 1.18) if p.get("text") else 0.0
            if th is None or xh is None:
                rows = None
                break
            rows.append({"num": num, "p": p, "th": th, "xh": xh, "h": max(0.28 + th + (0.05 + xh if xh else 0.0), 0.62)})
        if rows is None or sum(r["h"] for r in rows) > room:
            continue
        return {"col": rows, "first": first, **lead, "c_pt": c_pt, "x_pt": x_pt, "cx": cx, "tw": tw, "mw": mw,
                "ask": ask, "fh": fh, "k_txt": k_txt, "a_txt": a_txt, "a_pt": a_pt, "ah": ah, "kw": kw, "room": room,
                "top": top}
    return None


@form("exec_summary", "memo", original="rows", fits=lambda s: _memo_plan(s) is not None)
def exec_summary_memo(spec: dict, ctx: Ctx):
    """The summary as a one-page memo: the first point at the left as a lead in large type, the others in a ruled,
    numbered column at the right, and an ask, when the slide gives one, boxed in a lit foot. For three or four points
    read as a note to a decision maker."""
    if _memo_plan(spec) is None:
        return hand_back("exec_summary", spec, ctx, "exec_summary 'memo' holds 3-4 points without quotes, the first one "
                         "leading, a number and a detail on every listed point or on none; drawn as rows")
    from .signature import feature_panel
    rec = ctx.deck.add("exec_summary", "Title Only")
    rec.meta["variant"] = "memo"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    p = _memo_plan(spec, _top(head)) or _memo_plan(spec)
    rows, cx, tw, mw = p["col"], p["cx"], p["tw"], p["mw"]
    col_h = sum(r["h"] for r in rows)
    block = min(p["room"], max(col_h + 0.3 * len(rows), p["total"]))
    hs = [r["h"] + (block - col_h) / len(rows) for r in rows]
    full = block + ((p["fh"] + 0.28) if p["ask"] else 0.0)
    y0 = p["top"] + max(0.0, (FLOOR - p["top"] - full) / 2 - 0.06)
    # ---- the lead
    f = p["first"]
    y = y0 + max(0.0, (block - p["total"]) / 2)
    lead = [c.text(L, y, 1.0, 0.3, "01", name="Point 1 Number", size=13, font_role="body_bold", color=c.accent_text,
                   spacing=1.6, fit=False, autofit=False)]
    y += 0.4
    if p["lm_pt"]:
        lead.append(c.text(L, y, MEMO_LW, p["lmh"], f["metric"], name="Point 1 Metric", size=p["lm_pt"],
                           min_size=p["lm_pt"], font_role="headline_light", color=c.s["accent"], number=True, max_lines=1,
                           line_spacing=0.95, fit=False, autofit=False, balance=False))
        y += p["lmh"]
    lead.append(c.text(L, y, MEMO_LW, p["lh"] + 0.06, f["title"], name="Point 1 Claim", size=p["l_pt"], min_size=p["l_pt"],
                       font_role="headline_light", line_spacing=1.08, max_lines=4, balance=False))
    y += p["lh"]
    if p["lth"]:
        lead.append(c.text(L, y + 0.16, MEMO_LW, p["lth"] + 0.06, f["text"], name="Point 1 Detail", size=p["lt_pt"],
                           min_size=p["lt_pt"], color=c.s["text_secondary"], line_spacing=1.25, max_lines=6, balance=False))
    div = _rule(c, L + MEMO_LW + MEMO_GUT / 2, y0, block, name="Memo Divider", vertical=True)
    # ---- the ruled column
    made = []
    y = y0
    for i, (r, h) in enumerate(zip(rows, hs)):
        pt_ = r["p"]
        risk = pt_.get("tone") == "risk"
        rule = _rule(c, cx, y, R - cx, name=f"Point {r['num']} Rule", alpha=50) if i else None
        body = r["th"] + (0.05 + r["xh"] if r["xh"] else 0.0)
        by = y + (h - body) / 2
        tab = c.shape("rect", cx - 0.18, by + 0.03, 0.05, body - 0.06, name=f"Point {r['num']} Risk Tab", role="decor",
                      overlap_ok=True, fill_raw=fx.linear([(c.s["risk"], 0, None), (c.s["risk"], 100, 45)], 90),
                      line_raw=NOLINE) if risk else None
        num = c.text(cx, by - 0.03, MEMO_NW - 0.08, 0.4, f"{r['num']:02d}", name=f"Point {r['num']} Number", size=20,
                     font_role="headline_light", color=c.s["text"] if risk else c.s["accent"], number=not risk,
                     fit=False, autofit=False, balance=False)
        t = c.text(cx + MEMO_NW, by, tw, r["th"] + 0.04, pt_["title"], name=f"Point {r['num']} Claim", size=p["c_pt"],
                   min_size=p["c_pt"], font_role="body_semibold", line_spacing=1.1, max_lines=2, balance=False)
        x_ = c.text(cx + MEMO_NW, by + r["th"] + 0.05, tw, r["xh"] + 0.04, pt_["text"], name=f"Point {r['num']} Detail",
                    size=p["x_pt"], min_size=p["x_pt"], color=c.s["text_secondary"], line_spacing=1.18, max_lines=3,
                    balance=False) if r["xh"] else None
        met = c.text(R - mw, by - 0.03, mw, 0.42, pt_["metric"], name=f"Point {r['num']} Metric", size=22, min_size=22,
                     font_role="headline", color=c.s["text"] if risk else c.s["accent"], number=not risk, align="r",
                     max_lines=1, fit=False, autofit=False, balance=False) if mw else None
        made.append((rule, tab, num, t, x_, met))
        y += h
    # ---- the ask, boxed at the foot
    foot = []
    if p["ask"]:
        fy = y0 + block + 0.28
        box = feature_panel(c, L, fy, CW, p["fh"], name="Ask Box")
        ink = c.ink(box.fill)
        foot.append(box)
        if p["k_txt"]:
            foot.append(c.text(L + 0.4, fy + p["fh"] / 2 - 0.13, p["kw"] - 0.3, 0.26, p["k_txt"].upper(), name="Ask Kicker",
                               size=11, font_role="body_semibold", color=ink, spacing=1.6, anchor="ctr", max_lines=1,
                               fit=False, autofit=False, container=box.id, balance=False))
        foot.append(c.text(L + 0.4 + p["kw"], fy + (p["fh"] - p["ah"]) / 2, CW - 0.8 - p["kw"], p["ah"] + 0.06, p["a_txt"],
                           name="Ask", size=p["a_pt"], min_size=p["a_pt"], font_role="headline", color=ink,
                           line_spacing=1.05, max_lines=2, accent=ink if not c.dark else None, container=box.id,
                           balance=False))
    # ---- motion: the lead, then the column row by row, the ask last
    for j, e in enumerate(lead):
        m.add(e, "fade" if j == 0 else "float_up", "after" if j == 0 else "with", delay=j * 120, dur=520, level="subtle")
    m.add(div, "wipe", "with", direction="top", delay=200, dur=600)
    for i, (rule, tab, num, t, x_, met) in enumerate(made):
        trig = m.step if _click(ctx) else "with"
        dl = 0 if trig != "with" else 400 + i * 260
        m.add(num, "fade", trig, delay=dl, dur=380, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=dl, dur=450)
        m.add(tab, "wipe", "with", direction="top", delay=dl + 60, dur=300)
        m.add(t, "float_up", "with", delay=dl + 90, dur=480, level="subtle")
        m.add(x_, "fade", "with", delay=dl + 200, dur=420, level="subtle")
        m.add(met, "zoom_fade", "with", delay=dl + 160, dur=450, scale_from=0.8, level="subtle")
    if foot:
        m.add(foot[0], "float_up", m.step, dur=600, offset=0.02, level="subtle")
        for j, e in enumerate(foot[1:]):
            m.add(e, "fade", "with", delay=200 + j * 90, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== samples for the form check
_SRC = "Sample content for the form check"

_OPTS3 = [{"name": "Self-managed", "tagline": "Your team runs it", "value": "12 weeks",
           "points": ["You own every change", "Staff the night shift"]},
          {"name": "Co-managed", "tagline": "We share the work", "value": "8 weeks", "recommended": True,
           "points": ["Cato runs the backbone", "You keep the policy"]},
          {"name": "Fully managed", "tagline": "A partner runs it", "value": "6 weeks",
           "points": ["One contract", "Changes by ticket"]}]

_CMP4 = {"left": {"label": "Point products", "points": ["A firewall to patch at every site", "VPN boxes that fill up",
                                                       "Four consoles, four sets of logs", "Weeks to open an office"]},
         "right": {"label": "Cato SASE Platform", "points": ["Security in the cloud, always current",
                                                            "Users connect to the nearest PoP",
                                                            "One console and one data lake", "A new site live in a day"]}}

SAMPLES = {
    ("ring_list", "zigzag"): [
        {"headline": "Every new site takes the *same path*",
         "items": ["Plug in the socket", "Join the nearest PoP", "Inherit the global policy"]},
        {"headline": "What the team *keeps doing* after the pilot", "kicker": "Twelve weeks in", "source": _SRC,
         "lead": "We asked the pilot sites which routines stayed.",
         "items": [{"title": "Review the weekly report", "text": "Ten minutes on a Monday with the regional lead."},
                   {"title": "Tag new applications", "text": "So policy knows them on day one."},
                   {"title": "Check the last-mile links", "text": "Flagged before users notice."},
                   {"title": "Retire one old rule", "text": "The rule base shrinks every month."}]},
        {"headline": "The habits that made the pilot *stick*",
         "items": [{"title": "Review the weekly report", "text": "Ten minutes with the regional lead."},
                   {"title": "Tag new applications", "text": "Policy knows them on day one."},
                   {"title": "Watch the last-mile links", "text": "Flagged before users notice."},
                   {"title": "Retire one old rule", "text": "The rule base keeps shrinking."},
                   {"title": "Ask the users", "text": "Two questions at month end."}]},
    ],
    ("options", "tickets"): [
        {"headline": "Where to *start* the rollout",
         "options": [{"name": "Start with the branches", "points": ["Nine sites first", "Users follow in phase two"],
                      "recommended": True},
                     {"name": "Start with remote users", "points": ["Every laptop first", "Sites follow in phase two"]}]},
        {"headline": "Sharing the work gets every site live *this quarter*", "kicker": "Deployment paths",
         "options": _OPTS3, "source": _SRC},
        {"headline": "Pick the rollout pace that suits *your team*",
         "options": [{"name": "Partner-led", "tagline": "A partner runs it", "value": "6 wk",
                      "points": ["One contract", "Changes by ticket"]},
                     {"name": "Co-managed", "tagline": "We share the work", "value": "8 wk", "badge": "Our pick",
                      "recommended": True,
                      "points": ["Shared runbook", "You approve policy"]},
                     {"name": "Self-managed", "tagline": "Your team runs it", "value": "12 wk",
                      "points": ["Full control of timing", "Staff the night cutovers"]},
                     {"name": "Phased", "tagline": "Ten sites a month", "value": "20 wk",
                      "points": ["Lowest weekly effort", "Two systems run longer"]}]},
    ],
    ("options", "spotlight"): [
        {"headline": "Our recommendation for the pilot",
         "options": [{"name": "Nine sites first", "points": ["Hardware that leaves support first", "Done in twelve weeks"],
                      "recommended": True},
                     {"name": "All sites at once", "points": ["One big cutover weekend", "Every site moves together"]}]},
        {"headline": "Co-managed is the *fastest safe* path", "kicker": "Deployment paths", "options": _OPTS3,
         "source": _SRC},
        {"headline": "Bring remote users across *region by region*",
         "options": [{"name": "Users first", "tagline": "Every laptop in a month", "value": "4 weeks",
                      "points": ["The VPN switches off early", "Help desk takes the load at once"]},
                     {"name": "Region by region", "tagline": "One region a fortnight", "value": "10 weeks",
                      "recommended": True,
                      "points": ["A local champion in each region", "A steady trickle for the help desk",
                                 "The VPN stays up as a fallback"]},
                     {"name": "Sites first", "tagline": "Users follow later", "value": "16 weeks",
                      "points": ["Branches move first", "Two systems run for longer"]}]},
    ],
    ("comparison", "split"): [
        {"headline": "Branches change *on day one*",
         "left": {"label": "Appliances", "points": ["A firewall at every site", "A VPN for remote users"]},
         "right": {"label": "Cato", "points": ["Security in the cloud", "Users reach the nearest PoP"]}},
        {"headline": "One platform replaces the *stack of boxes*", "kicker": "Before and after", **_CMP4, "source": _SRC},
        {"headline": "Branch teams get their *evenings back*",
         "left": {"label": "Point products", "tag": "Today",
                  "points": ["Firewalls patched after hours", "VPN boxes full on Monday mornings",
                             "Four consoles for one incident", "Weeks to stage a new office",
                             "Renewals on three calendars"]},
         "right": {"label": "Cato SASE Platform", "tag": "After the move",
                   "points": ["Security stays current on its own", "Users connect to the nearest PoP",
                              "One timeline for every incident", "A new site live in a day",
                              "One subscription, one renewal"]}},
    ],
    ("comparison", "tally"): [
        {"headline": "The old way leaves *remote users* exposed",
         "left": {"label": "Point products", "points": ["No inspection for remote users", "No single log"]},
         "right": {"label": "Cato SASE Platform", "points": ["Every user inspected at the PoP", "One log for everything"]}},
        {"headline": "Where each approach *scores*", "kicker": "Scorecard", **_CMP4, "source": _SRC},
        {"headline": "Scored against the *RFP requirements*",
         "left": {"label": "Current estate", "tag": "Today",
                  "points": ["Inspection only where a box sits", "Remote users hairpin home",
                             "Policy rebuilt in four consoles", "New sites wait for hardware",
                             "Thirty days of logs at most"]},
         "right": {"label": "Cato SASE Platform",
                   "points": ["Every flow inspected at every PoP", "Users reach the nearest PoP",
                              "One policy for users and sites", "A new site live in a day",
                              "A year of logs in one place"]}},
    ],
    ("cta", "banner"): [
        {"headline": "Approve the pilot and we *start Monday*",
         "steps": [{"title": "Agree the pilot sites"}, {"title": "Run the pilot"}],
         "ask": "Approve the pilot today"},
        {"headline": "What happens after *today*", "kicker": "Next steps", "source": _SRC,
         "steps": [{"title": "Share the site list", "owner": "Your network team", "when": "This week"},
                   {"title": "Design workshop", "owner": "Cato and your architects", "when": "Week 2"},
                   {"title": "First site live", "owner": "Both teams", "when": "Week 4"}],
         "ask": "Decision today: approve the twelve-week pilot"},
        {"headline": "Five weeks from yes to the *first live site*",
         "steps": [{"title": "Confirm the sites", "owner": "IT", "when": "Week 1",
                    "text": "Nine sites with ageing hardware."},
                   {"title": "Ship and install", "owner": "Cato", "when": "Week 3",
                    "text": "One socket per site."},
                   {"title": "Move the first users", "owner": "Both teams", "when": "Week 5",
                    "text": "IT first, then finance."},
                   {"title": "Review the results", "owner": "Steering group", "when": "Week 12",
                    "text": "Latency, tickets and hours saved."}],
         "ask": "Your decision: fund the pilot and name a sponsor"},
    ],
    ("exec_summary", "memo"): [
        {"headline": "The short version",
         "points": [{"title": "Move the branches to one service"}, {"title": "Start with the nine sites that renew first"},
                    {"title": "Review the numbers after ninety days"}]},
        {"headline": "Where the network stands and *what we propose*", "kicker": "Executive summary", "source": _SRC,
         "points": [{"title": "One cloud service for every site and user",
                     "text": "Tested first at nine sites, then rolled out region by region."},
                    {"title": "Every branch runs its own firewall", "text": "Each one is patched by hand."},
                    {"title": "Remote users rely on two old VPN boxes", "text": "Both leave support in the autumn."}],
         "ask": "Decision today: approve the nine-site pilot"},
        {"headline": "The review found a cheaper path, and we ask the committee to *take it*",
         "points": [{"title": "Move every branch and remote user onto one cloud service", "metric": "41 sites",
                     "text": "It replaces three contracts that end next March and puts one policy everywhere."},
                    {"title": "New sites wait weeks for a circuit", "metric": "23 days",
                     "text": "Average lead time last year."},
                    {"title": "Renewal quotes are up again", "metric": "+8%", "tone": "risk",
                     "text": "The firewall quote arrived last week."},
                    {"title": "The pilot fits this year's budget", "metric": "$0",
                     "text": "It uses the approved refresh line."}],
         "ask": "Your decision: fund the pilot and name a sponsor"},
    ],
}
