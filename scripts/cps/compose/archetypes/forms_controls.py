"""Plug-in forms for control slides (1.26): what a policy switches on, as a panel of lamps.

The built-in `switchboard` is a list of toggles. `lamps` is a console: each control a key-sized tile in the look's
material with an indicator lamp. Lamps that are on are lit and breathe; the ones left off stay hollow. It reads at a
glance as "how much of this is on", which is the question a policy slide is usually answering.
"""
from __future__ import annotations

import math

from .. import fx, living
from .base import BOTTOM, CW, L, Ctx, Motion, diagram_headline, form, frame_motion, hand_back, source_line
from .forms_data import NOLINE, _h, _lit

GAP = 0.22


def _on(it: dict) -> bool:
    return str(it.get("state", "on")).lower() in ("on", "true", "1", "yes")


def _plan(spec: dict):
    """Tile grid and type sizes, or None when the controls do not fit: shared by `fits` and the drawing."""
    items = [it for it in (spec.get("items") or []) if isinstance(it, dict) and it.get("title")]
    n = len(items)
    if not (3 <= n <= 10) or n != len(spec.get("items") or []):
        return None
    rows = 1 if n <= 4 else 2
    cols = math.ceil(n / rows)
    cw = (CW - GAP * (cols - 1)) / cols
    room = (BOTTOM - 1.95 - GAP * (rows - 1)) / rows          # under a two-line headline
    pad = 0.26
    # one row of three or four tiles has the room for larger words: at the two-row sizes its tiles stood a third empty
    for tpt, bpt in (((21, 15), (19, 14)) if rows == 1 else ()) + ((17, 13), (16, 12.5), (15, 12), (14, 11.5), (13, 11)):
        th = max(_h(it["title"], "body_semibold", tpt, cw - 2 * pad, 1.1) for it in items)
        bh = max((_h(it["text"], "body", bpt, cw - 2 * pad, 1.2) for it in items if it.get("text")), default=0.0)
        if th > 2.3 * tpt * 1.1 / 72 or bh > 3.4 * bpt * 1.2 / 72:
            continue                                          # a title of two lines, a note of three, at most
        need = pad + 0.3 + 0.2 + th + (0.1 + bh if bh else 0) + pad
        if need <= room:
            return {"items": items, "rows": rows, "cols": cols, "cw": cw, "pad": pad, "tpt": tpt, "bpt": bpt, "th": th,
                    "bh": bh, "need": need}
    return None


@form("switchboard", "lamps", original="toggles", fits=lambda s: _plan(s) is not None)
def switchboard_lamps(spec: dict, ctx: Ctx):
    """A console of key-sized tiles, one per control, each with an indicator lamp: lit and breathing when the control
    is on, hollow when it is off. Tiles that are on carry a lit edge. The tiles arrive together, then the lamps come
    on one beat apart."""
    plan = _plan(spec)
    if plan is None:
        return hand_back("switchboard", spec, ctx, "switchboard 'lamps' holds 3-10 controls with titles of two lines and "
                         "notes of three; drawn as toggles")
    rec = ctx.deck.add("switchboard", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    items, rows, cols, cw, pad = plan["items"], plan["rows"], plan["cols"], plan["cw"], plan["pad"]
    floor = BOTTOM - (0.12 if spec.get("source") else 0)
    lamp_d = 0.3 if rows == 2 else 0.46                    # one row of tiles stands taller, with larger lamps
    # a tile is as tall as its words need, plus a little air: one row used to stand 2.7in whatever it held (1.26)
    th_ = min((floor - top - 0.15 - GAP * (rows - 1)) / rows,
              max(plan["need"] + lamp_d - 0.3 + (0.0 if rows == 2 else 0.22), 1.7 if rows == 2 else 2.0))
    y0 = top + 0.15 + max(0.0, (floor - top - 0.15 - (rows * th_ + GAP * (rows - 1))) / 2)
    lit = _lit(c)
    made = []
    for i, it in enumerate(items):
        r, k = divmod(i, cols)
        in_row = cols if r < rows - 1 else len(items) - cols * (rows - 1)
        x0 = L + (CW - (in_row * cw + (in_row - 1) * GAP)) / 2           # a short last row sits centred
        x, y = x0 + k * (cw + GAP), y0 + r * (th_ + GAP)
        on = _on(it)
        tile = c.panel(x, y, cw, th_, name=f"Control {i + 1} Tile")
        edge = c.shape("rect", x + pad, y + 0.012, cw - 2 * pad, 0.04, name=f"Control {i + 1} Edge", role="decor",
                       overlap_ok=True, container=tile.id, line_raw=NOLINE,
                       fill_raw=fx.linear([(lit, 0, 0), (lit, 30, 90), (lit, 70, 90), (lit, 100, 0)], 0),
                       effects_raw=fx.effects(fx.glow(lit, 5, 35)) if c.dark else None) if on else None
        d = lamp_d
        lx, ly = x + pad + d / 2, y + pad + d / 2
        if on:
            lamp = c.shape("ellipse", lx - d / 2, ly - d / 2, d, d, name=f"Control {i + 1} Lamp", role="decor", overlap_ok=True,
                           container=tile.id, fill_raw=fx.light_point(lit), line_raw=NOLINE,
                           effects_raw=fx.effects(fx.glow(lit, 7 * living.strength(c), 40)) if c.dark else None)
        else:
            lamp = c.ring(lx, ly, d, name=f"Control {i + 1} Lamp", color=c.s["text_muted"], thickness=0.16, alpha=70,
                          role="decor")[0]
            lamp.container = tile.id
        ty = y + pad + d + 0.2
        title = c.text(x + pad, ty, cw - 2 * pad, plan["th"] + 0.04, it["title"], name=f"Control {i + 1} Title", size=plan["tpt"],
                       min_size=12, font_role="body_semibold", color=c.s["text"] if on else c.s["text_secondary"],
                       line_spacing=1.1, max_lines=2, container=tile.id)
        text = c.text(x + pad, ty + plan["th"] + 0.1, cw - 2 * pad, max(0.3, th_ - (ty - y) - plan["th"] - 0.1 - pad + 0.06),
                      it["text"], name=f"Control {i + 1} Text", size=plan["bpt"], min_size=10.5, color=c.s["text_secondary"],
                      line_spacing=1.2, max_lines=3, container=tile.id) if it.get("text") else None
        made.append((on, tile, edge, lamp, title, text))

    for i, (on, tile, edge, lamp, title, text) in enumerate(made):
        dl = 70 * i
        m.add(tile, "float_up", "after" if i == 0 else "with", delay=dl, dur=500, offset=0.02, level="subtle")
        m.add(title, "fade", "with", delay=dl + 120, dur=380)
        m.add(text, "fade", "with", delay=dl + 180, dur=380)
        if not on:
            m.add(lamp, "fade", "with", delay=dl + 120, dur=300)
    k = 0
    for on, tile, edge, lamp, title, text in made:
        if not on:
            continue
        # the power-on moment: each lamp comes on a beat after the last, its edge lights, and it keeps breathing
        m.add(lamp, "zoom_fade", "after" if k == 0 else "with", delay=0 if k == 0 else 220 * k, dur=420, scale_from=0.4,
              level="subtle")
        m.add(edge, "wipe", "with", direction="left", delay=220 * k + 120, dur=420)
        living.halo(c, m, lamp, pad=0.05, delay=220 * k + 420, period=3400 + 260 * k)
        k += 1
    source_line(rec, spec.get("source"))
    return rec


SAMPLES = {
    ("switchboard", "lamps"): [
        {"headline": "What the branch policy switches on",
         "items": [{"title": "Firewall", "text": "Every flow, in and out", "state": "on"},
                   {"title": "Web gateway", "text": "Categories set by the security team", "state": "on"},
                   {"title": "Threat prevention", "text": "Blocks known and suspected malware", "state": "on"},
                   {"title": "Data controls", "text": "Planned for the second phase", "state": "off"}]},
        {"headline": "Six controls come with every site, two wait for the pilot",
         "kicker": "Policy at go-live",
         "items": [{"title": "Firewall", "state": "on"}, {"title": "Web gateway", "state": "on"},
                   {"title": "Intrusion prevention", "state": "on"}, {"title": "Malware scanning", "state": "on"},
                   {"title": "Remote access", "state": "on"}, {"title": "DNS protection", "state": "on"},
                   {"title": "Data loss prevention", "state": "off"}, {"title": "Browser isolation", "state": "off"}],
         "source": "Sample content for the form check"},
        {"headline": "The guest network gets less, on purpose",
         "items": [{"title": "Internet access", "text": "Filtered by category. Streaming is capped during trading hours.",
                    "state": "on"},
                   {"title": "Threat prevention", "text": "The same engines the staff network uses.", "state": "on"},
                   {"title": "Access to store systems", "text": "Tills, stock and cameras are not reachable from here.",
                    "state": "off"},
                   {"title": "Printing", "text": "Left off until the franchise owners ask for it.", "state": "off"},
                   {"title": "Device visibility", "text": "Each device is listed by type the moment it joins.",
                    "state": "on"}]},
    ],
}
