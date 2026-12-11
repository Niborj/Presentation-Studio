"""Plug-in forms for proof slides (1.26): a customer story told result first.

The built-in `case_study` reads left to right - challenge, approach, outcome - with the outcome as the lit third card.
`results` turns it over: the outcome is a lit band across the slide, read before anything else, and the challenge
and the approach sit beneath it as the two halves of how it happened.
"""
from __future__ import annotations

from .. import fx, i18n, living, textfit
from ..canvas import plain
from .base import CW, L, Ctx, Motion, form, frame_motion, hand_back, headline_and_kicker, source_line
from .forms_data import NOLINE, _h, _one_line

TOP = 2.25                 # the band starts here under a headline of up to two lines
GAP = 0.26                 # between the band and the two cards
MID = 0.55                 # between the two cards: room for the lit link


def _outcomes(spec: dict) -> list[dict]:
    return [o for o in (spec.get("outcomes") or []) if isinstance(o, dict) and str(o.get("value", "")).strip()]


def _plan(spec: dict):
    """Where everything goes, or None when the story does not fit: the same measure `fits` and the drawing use."""
    outs = _outcomes(spec)
    if not (1 <= len(outs) <= 3) or len(outs) != len(spec.get("outcomes") or []):
        return None
    if not str(spec.get("challenge") or "").strip() or not str(spec.get("solution") or "").strip():
        return None
    tag_w = 1.85
    # one outcome alone is set larger and shares the band with a Ring at its far end; at the size of three it left
    # more than half the band empty (1.26)
    one = len(outs) == 1
    ow = (CW - 0.3 - tag_w - 0.3 - (1.6 if one else 0.0)) / len(outs)
    size = min(textfit.fit(plain(str(o["value"])), "headline", (ow - 0.5) * 72, (1.1 if one else 0.85) * 72,
                           60 if one else 46, 30, 0.9, max_lines=1).pt for o in outs)
    if any(_one_line(o["value"], "headline", size) > ow - 0.5 for o in outs):
        return None                                         # a value that will not sit on one line at 30pt
    vh = textfit.text_height_pt(1, "headline", size, 0.9) / 72 + 0.06
    lab_h = max(_h(o.get("label", ""), "body", 14, ow - 0.5) for o in outs)
    if lab_h > 2.4 * 14 * 1.15 / 72:
        return None                                         # an outcome's label runs to two lines at most
    bh = 0.26 + vh + 0.06 + lab_h + 0.26
    floor = 6.2 if spec.get("source") else 6.25
    room = floor - TOP - bh - GAP
    cw = (CW - MID) / 2
    for pt in (16, 15, 14, 13):
        text_h = max(_h(t, "body", pt, cw - 0.64, 1.25) for t in (spec["challenge"], spec["solution"]))
        need = 0.76 + text_h + 0.26                         # the tag row, the words, the foot
        if need <= room:
            return {"outs": outs, "size": size, "vh": vh, "lab_h": lab_h, "bh": bh, "floor": floor, "pt": pt,
                    "need": max(need, 1.55), "ow": ow, "tag_w": tag_w, "cw": cw}
    return None


@form("case_study", "results", original="story", fits=lambda s: _plan(s) is not None)
def case_study_results(spec: dict, ctx: Ctx):
    """The result first: the outcomes on one lit band across the slide, each number large with what it measures
    beneath it, and the challenge and the approach as two cards under the band, joined by a lit link. The band lands
    first; the two cards follow, one click each in click mode."""
    from .signature import feature_panel
    plan = _plan(spec)
    if plan is None:
        return hand_back("case_study", spec, ctx, "case_study 'results' holds 1-3 outcomes with one-line values, two-line "
                         "labels and a challenge and approach of about 30 words each; drawn as the story")
    rec = ctx.deck.add("case_study", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kk = spec.get("kicker") or " · ".join(x for x in (spec.get("customer"), spec.get("industry")) if x)
    kicker, head = headline_and_kicker(rec, {**spec, "kicker": kk})
    frame_motion(m, kicker, head)
    outs, bh, cw, ow, tag_w = plan["outs"], plan["bh"], plan["cw"], plan["ow"], plan["tag_w"]
    top = max(TOP, (head.y + head.text_h + 0.35) if head is not None else TOP)
    ch = min(plan["need"], plan["floor"] - top - bh - GAP)
    y0 = top + max(0.0, (plan["floor"] - top - (bh + GAP + ch)) / 2)

    # ---- the outcome band
    band = feature_panel(c, L, y0, CW, bh, name="Outcome Band")
    tag = c.text(L + 0.3, y0 + bh / 2 - 0.13, tag_w - 0.3, 0.26, i18n.t("outcome").upper(), name="Outcome Tag", size=11,
                 font_role="body_semibold", color="FFFFFF", spacing=1.6, fit=False, autofit=False, container=band.id)
    results = []
    for i, o in enumerate(outs):
        x = L + 0.3 + tag_w + i * ow
        rule = c.shape("rect", x - 0.008, y0 + 0.26, 0.016, bh - 0.52, name=f"Outcome {i + 1} Rule", role="decor",
                       overlap_ok=True, container=band.id, line_raw=NOLINE,
                       fill_raw=fx.linear([("FFFFFF", 0, 0), ("FFFFFF", 20, 45), ("FFFFFF", 80, 45), ("FFFFFF", 100, 0)], 90))
        v = c.text(x + 0.25, y0 + 0.26, ow - 0.5, plan["vh"], str(o["value"]), name=f"Outcome {i + 1} Value", size=plan["size"],
                   min_size=plan["size"], font_role="headline", color="FFFFFF", max_lines=1, line_spacing=0.9, autofit=False,
                   balance=False, container=band.id)
        lab = c.text(x + 0.25, y0 + 0.26 + plan["vh"] + 0.06, ow - 0.5, plan["lab_h"] + 0.04, o.get("label", ""),
                     name=f"Outcome {i + 1} Label", size=14, min_size=12, max_lines=2, color="FFFFFF", container=band.id)
        results.append((rule, v, lab))
    ring = None
    if len(outs) == 1:
        d_ = bh * 0.62
        ring = c.ring(L + CW - 0.36 - d_ / 2, y0 + bh / 2, d_, name="Outcome Ring", color=c.s["accent"] if c.dark else "FFFFFF",
                      alpha=26, role="decor")[0]
        ring.container = band.id

    # ---- how it happened: the challenge and the approach
    y1 = y0 + bh + GAP
    cards = []
    for i, (key, body) in enumerate((("challenge", spec["challenge"]), ("approach", spec["solution"]))):
        x = L + i * (cw + MID)
        card = c.panel(x, y1, cw, ch, name=f"{key.title()} Card")
        ctag = c.text(x + 0.32, y1 + 0.3, cw - 0.64, 0.26, f"{i + 1:02d}  ·  {i18n.t(key).upper()}", name=f"{key.title()} Tag",
                      size=11, font_role="body_semibold", color=c.s["text_secondary"], spacing=1.4, fit=False, autofit=False,
                      container=card.id)
        txt = c.text(x + 0.32, y1 + 0.76, cw - 0.64, ch - 0.76 - 0.26, body, name=f"{key.title()} Text", size=plan["pt"],
                     min_size=12, color=c.s["text_secondary"], line_spacing=1.25, container=card.id)
        cards.append((card, ctag, txt))
    mid = y1 + ch / 2
    path = living.Path.line((L + cw + 0.07, mid), (L + cw + MID - 0.07, mid))
    link = living.link(c, path, name="Story Link", width=1.6, tail="triangle")

    # ---- motion: the result, then how
    m.add(band, "zoom_fade", "after", dur=650, scale_from=0.96, level="subtle")
    m.add(tag, "fade", "with", delay=200, dur=400)
    m.add(ring, "wheel", "with", delay=350, dur=1200)
    for i, (rule, v, lab) in enumerate(results):
        d = 250 + i * 220
        m.add(rule, "wipe", "with", direction="top", delay=d - 60, dur=450)
        m.add(v, "zoom_fade", "with", delay=d, dur=600, scale_from=0.85, level="subtle")
        m.add(lab, "fade", "with", delay=d + 160, dur=420, level="subtle")
    click = ctx.trigger == "click"
    for i, (card, ctag, txt) in enumerate(cards):
        m.add(card, "float_up", m.step if click else "after" if i == 0 else "with", delay=0 if click or i == 0 else 260,
              dur=600, level="subtle")
        m.add(ctag, "fade", "with", delay=(0 if click or i == 0 else 260) + 150, dur=400)
        m.add(txt, "fade", "with", delay=(0 if click or i == 0 else 260) + 250, dur=500, level="subtle")
        if i == 0:
            m.add(link, "wipe", "with", direction="left", delay=420, dur=400, level="subtle")
    living.packets(c, m, path, name="Story Light", size=0.11, speed=0.8, rest=1400, delay=1900, t0=0.3)
    source_line(rec, spec.get("source"))
    return rec


SAMPLES = {
    ("case_study", "results"): [
        {"headline": "A logistics group put 180 depots on one policy",
         "customer": "Example customer", "industry": "Logistics",
         "challenge": "Each depot had its own firewall and rule set. A change took a fortnight to arrive.",
         "solution": "Ten depots a week moved onto the platform. The policy was written once, and each old "
                     "appliance was switched off on the day.",
         "outcomes": [{"value": "180", "label": "depots on one rule base"},
                      {"value": "1 day", "label": "for a change to reach them all"},
                      {"value": "0", "label": "appliances left to patch"}],
         "source": "Sample content for the form check"},
        {"headline": "One change window replaced forty",
         "kicker": "Example · Retail",
         "challenge": "Store firewalls were updated by hand, one region at a time, at night.",
         "solution": "A single policy now reaches every store when it is saved.",
         "outcomes": [{"value": "40 to 1", "label": "change windows each quarter"}]},
        {"headline": "The security team got its weekends back",
         "customer": "Example customer", "industry": "Healthcare",
         "challenge": "Three consoles showed three partial pictures of one incident. Analysts spent the first hour of "
                      "every alert deciding which console to believe.",
         "solution": "Network and security events now arrive as one story per incident, with the users and sites "
                     "attached. The on-call analyst reads one page.",
         "outcomes": [{"value": "3 to 1", "label": "consoles watched by the on-call analyst"},
                      {"value": "12 min", "label": "median time to understand an alert"}],
         "source": "Sample content for the form check"},
    ],
}
