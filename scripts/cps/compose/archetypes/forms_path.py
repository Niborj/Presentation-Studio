"""Plug-in forms for "where we are and where we are going" slides (1.26).

The built-in `maturity` is a staircase: each level a taller block, a line climbing along the tops. `track` lays the
same levels along a rail, like stations on a line: the stretch already travelled is lit, the stretch the plan covers
carries light toward the target, and what lies beyond is dashed. Each station has a card beneath it. It reads as a
journey instead of a climb, which suits a plan that is about distance covered more than about rank.
"""
from __future__ import annotations

from .. import fx, living
from .base import BOTTOM, CW, L, Ctx, Motion, diagram_headline, form, frame_motion, hand_back, source_line
from .forms_data import NOLINE, _h, _lit

GAP = 0.2                  # between the cards
PAD = 0.24                 # inside a card
RAIL = 0.78                # the rail sits this far under the headline: room for the tag over today's station
DROP = 0.44                # from the rail to the top of the cards


def _levels(spec: dict) -> list[dict]:
    return [x for x in (spec.get("levels") or []) if isinstance(x, dict) and str(x.get("title", "")).strip()]


def _plan(spec: dict):
    """Card width, type sizes and height, or None when the levels do not fit: shared by `fits` and the drawing."""
    lv = _levels(spec)
    n = len(lv)
    if not (3 <= n <= 6) or n != len(spec.get("levels") or []):
        return None
    cw = (CW - GAP * (n - 1)) / n
    lead_h = min(_h(spec["lead"], "body", 15, CW * 0.72, 1.25), 2 * 15 * 1.25 / 72 + 0.02) + 0.16 if spec.get("lead") else 0.0
    room = BOTTOM - (0.12 if spec.get("source") else 0) - (1.95 + lead_h + RAIL + DROP)      # under a two-line headline
    bare = not any(x.get("text") for x in lv)              # titles alone are set larger: they are the whole card
    for tpt, bpt in ((22, 0), (20, 0), (18, 0), (16, 0), (14, 0), (13, 0)) if bare else \
            ((16, 13), (15, 12.5), (14, 12), (13, 11.5), (13, 11)):
        th = max(_h(x["title"], "body_semibold", tpt, cw - 2 * PAD, 1.1) for x in lv)
        bh = max((_h(x["text"], "body", bpt, cw - 2 * PAD, 1.22) for x in lv if x.get("text")), default=0.0)
        if th > (3.3 if bare else 2.3) * tpt * 1.1 / 72 or bh > 5.4 * bpt * 1.22 / 72:
            continue                                        # a title of two lines, a note of five, at most
        need = PAD + 0.26 + 0.1 + th + (0.1 + bh if bh else 0) + PAD
        if need <= room:
            return {"lv": lv, "cw": cw, "tpt": tpt, "bpt": bpt, "th": th, "bh": bh, "need": need, "lead_h": lead_h,
                    "bare": bare}
    return None


def _has_current(s: dict) -> bool:
    return s.get("current", 1) not in (0, False, None, "0", "none", "None")


# the track lights today's station: a slide that says nobody knows where the customer stands (`current: 0`) keeps the stairs
@form("maturity", "track", original="stairs", fits=lambda s: _has_current(s) and _plan(s) is not None)
def maturity_track(spec: dict, ctx: Ctx):
    """The levels as stations along a rail, a card under each. The stretch already travelled is lit; light runs
    along the stretch the plan covers, from today's station to the Ring that marks the target; the rest is dashed.
    Today's card is the lit one and carries the tag (`current_label`). The rail draws first, the stations and cards
    follow left to right, then the light starts moving."""
    from .signature import feature_panel
    plan = _plan(spec)
    if plan is None:
        return hand_back("maturity", spec, ctx, "maturity 'track' holds 3-6 levels with titles of two lines and notes of "
                         "five; drawn as stairs")
    rec = ctx.deck.add("maturity", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    lv, cw = plan["lv"], plan["cw"]
    n = len(lv)
    cur = min(n - 1, max(0, int(spec.get("current", 1)) - 1))
    tgt = min(n - 1, max(0, int(spec.get("target", n)) - 1))
    lit = _lit(c)
    quiet = c.s["text_muted"]

    lead = None
    if spec.get("lead"):
        lead = c.text(L, top + 0.02, CW * 0.72, plan["lead_h"] - 0.12, spec["lead"], name="Lead", size=15, min_size=12,
                      color=c.s["text_secondary"], line_spacing=1.25, max_lines=2)
        top += plan["lead_h"]
    floor = BOTTOM - (0.12 if spec.get("source") else 0)
    ch = min(floor - (top + RAIL + DROP), max(plan["need"], 1.5 if plan["bare"] else 2.1))
    spare = floor - (top + RAIL + DROP + ch)
    ry = top + RAIL + 0.42 * max(0.0, spare)                # the rail and its cards stand mid-stage, a little high
    cy = ry + DROP
    xs = [L + cw / 2 + i * (cw + GAP) for i in range(n)]

    # ---- the rail: all of it dashed, the travelled stretch lit over it, the planned stretch carrying light
    # every line stops at the rim of the target's Ring: the rail and the Ring's own stem used to cross inside it (1.26)
    rim = 0.21 + 0.04
    stretches = [(xs[0], xs[tgt] - rim), (xs[tgt] + rim, xs[-1])] if tgt != cur else [(xs[0], xs[-1])]
    tracks = [living.link(c, living.Path.line((a, ry), (b, ry)), name="Track" if k == 0 else f"Track {k + 1}", color=quiet,
                          width=1.1, dash="dash", alpha=70, lit=False, role="diagram")
              for k, (a, b) in enumerate(stretches) if b - a > 0.1]
    whole = tracks[0] if tracks else None
    done_path = living.Path.line((xs[0], ry), (xs[cur], ry)) if cur > 0 else None
    done = living.link(c, done_path, name="Travelled", color=lit, width=2.4, role="diagram") if done_path else None
    plan_path = living.Path.line((xs[cur], ry), (xs[tgt] - rim, ry)) if tgt > cur else None
    ahead = living.link(c, plan_path, name="Planned", color=lit, width=1.2, alpha=80, lit=False, role="diagram") \
        if plan_path else None

    made = []
    for i, x_ in enumerate(lv):
        x = xs[i]
        here, past = i == cur, i < cur
        on_plan = cur < i <= tgt                             # a stage the plan reaches: drawn in the light, not greyed
        s0 = rim if (i == tgt and not here) else 0.0
        stem = c.shape("rect", x - 0.008, ry + s0, 0.016, DROP - s0, name=f"Level {i + 1} Stem", role="decor", overlap_ok=True,
                       line_raw=NOLINE,
                       fill_raw=fx.linear([(lit if (past or here or on_plan) else quiet, 0, 70 if (past or here) else 45),
                                           (lit if (past or here or on_plan) else quiet, 100, 0)], 90))
        if here:
            fill, eff = living.dot_fill(c, lit)
            dot = c.shape("ellipse", x - 0.17, ry - 0.17, 0.34, 0.34, name=f"Level {i + 1} Station", role="diagram",
                          overlap_ok=True, fill_raw=fill, line_raw=NOLINE, effects_raw=eff)
        elif i == tgt:
            dot = c.ring(x, ry, 0.42, name=f"Level {i + 1} Station", kind="outline", color=lit, thickness=0.14, role="diagram")[0]
        elif past:
            fill, eff = living.dot_fill(c, lit)
            dot = c.shape("ellipse", x - 0.1, ry - 0.1, 0.2, 0.2, name=f"Level {i + 1} Station", role="diagram", overlap_ok=True,
                          fill_raw=fill, line_raw=NOLINE, effects_raw=eff)
        elif on_plan:
            dot = c.ring(x, ry, 0.22, name=f"Level {i + 1} Station", color=lit, thickness=0.22, role="diagram")[0]
        else:
            dot = c.ring(x, ry, 0.2, name=f"Level {i + 1} Station", color=quiet, thickness=0.2, alpha=80, role="decor")[0]
        x0 = x - cw / 2
        card = feature_panel(c, x0, cy, cw, ch, name=f"Level {i + 1} Card") if here else c.panel(x0, cy, cw, ch, name=f"Level {i + 1} Card")
        # a stage between today and the target is part of the plan and reads as strongly as the target does: only the
        # stages past the target are quiet (the one in between used to be greyed while the target was not) (1.26)
        ink = "FFFFFF" if here else c.s["text"] if i <= tgt else c.s["text_secondary"]
        num = c.text(x0 + PAD, cy + PAD, cw - 2 * PAD, 0.26, f"{i + 1:02d}", name=f"Level {i + 1} Number", size=12,
                     font_role="body_semibold", color="FFFFFF" if here else c.accent_text, spacing=1.4, max_lines=1, fit=False,
                     autofit=False, container=card.id)
        ty = cy + PAD + 0.26 + 0.1
        title = c.text(x0 + PAD, ty, cw - 2 * PAD, plan["th"] + 0.04, x_["title"], name=f"Level {i + 1} Title", size=plan["tpt"],
                       min_size=12, font_role="body_semibold", color=ink, line_spacing=1.1, max_lines=3 if plan["bare"] else 2,
                       container=card.id)
        text = c.text(x0 + PAD, ty + plan["th"] + 0.1, cw - 2 * PAD, max(0.3, ch - (ty - cy) - plan["th"] - 0.1 - PAD + 0.06),
                      x_["text"], name=f"Level {i + 1} Text", size=plan["bpt"], min_size=10.5,
                      color="FFFFFF" if here else c.s["text_secondary"], line_spacing=1.22, max_lines=5, container=card.id) \
            if x_.get("text") else None
        made.append((stem, dot, card, [num, title] + ([text] if text else [])))

    # today's tag, over its station
    label = str(spec.get("current_label", "We are here"))
    tw_ = min(cw + GAP - 0.1, 0.105 * len(label) + 0.42)
    tx = min(max(xs[cur] - tw_ / 2, L), L + CW - tw_)
    tag = c.shape("roundRect", tx, ry - 0.62, tw_, 0.3, name="Here Tag", role="panel", fill=lit, adj={"adj": 50000},
                  overlap_ok=True)
    tag_t = c.text(tag.x, tag.y, tag.w, tag.h, label, name="Here Label", size=10.5, font_role="body_bold", color=c.ink(lit),
                   align="ctr", anchor="ctr", max_lines=1, fit=False, autofit=False, container=tag.id)

    # ---- motion: the line, the stations and their cards left to right, then where we are and where we are going
    m.add(lead, "fade", "after", dur=450)
    m.add(whole, "wipe", "after", direction="left", dur=700, level="subtle")
    for extra in tracks[1:]:
        m.add(extra, "wipe", "with", direction="left", delay=500, dur=300, level="subtle")
    for i, (stem, dot, card, inner) in enumerate(made):
        d = 150 + 130 * i
        m.add(dot, "zoom_fade", "with", delay=d, dur=380, scale_from=0.4, level="subtle")
        m.add(stem, "wipe", "with", direction="top", delay=d + 100, dur=300)
        m.add(card, "float_up", "with", delay=d + 160, dur=520, offset=0.02, level="subtle")
        for k, el in enumerate(inner):
            m.add(el, "fade", "with", delay=d + 280 + 70 * k, dur=340)
    m.add(done, "wipe", "after", direction="left", dur=700, level="subtle")
    m.add(tag, "glide", "with" if done is not None else "after", delay=450 if done is not None else 0, dur=450, dy=0.03,
          level="subtle")
    m.add(tag_t, "fade", "with", delay=(450 if done is not None else 0) + 120, dur=300, level="subtle")
    m.add(ahead, "wipe", "with", direction="left", delay=(450 if done is not None else 0) + 350, dur=700)
    living.halo(c, m, made[cur][1], pad=0.06, delay=1200, period=3400)
    if plan_path is not None:
        # at rest the light sits half a station on from today, never on top of a station in between
        living.packets(c, m, plan_path, name="Plan Light", size=0.11, tail=2, speed=1.1, rest=1100, delay=1900, count=1,
                       t0=0.5 / (tgt - cur))
    source_line(rec, spec.get("source"))
    return rec


SAMPLES = {
    ("maturity", "track"): [
        {"headline": "Two steps from one policy for every site",
         "current": 2, "target": 4, "current_label": "Today",
         "levels": [{"title": "Separate tools", "text": "A firewall, a VPN and a web gateway, each with its own console."},
                    {"title": "Shared visibility", "text": "Events land in one place. Policy is still set three times."},
                    {"title": "One policy", "text": "A rule is written once and applies to sites, users and cloud."},
                    {"title": "One platform", "text": "Networking and security run as one service."}]},
        {"headline": "Where the rollout stands after the first quarter",
         "kicker": "Programme status", "current": 3, "target": 5, "current_label": "End of Q1",
         "lead": "Two regions are live. The plan for the year covers the stores and the two data centres.",
         "levels": [{"title": "Pilot", "text": "Twelve stores"}, {"title": "Region one", "text": "The north"},
                    {"title": "Region two", "text": "The south"}, {"title": "All stores", "text": "The remaining regions"},
                    {"title": "Data centres", "text": "Both sites"}],
         "source": "Sample content for the form check"},
        {"headline": "The first step is the one that matters", "current": 1, "target": 3,
         "levels": [{"title": "Appliances at every site"}, {"title": "Sites on one network"},
                    {"title": "Security in the network"}]},
    ],
}
