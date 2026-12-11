"""`map`: real geography, drawn natively (references/infographic-study.md).

Countries are editable freeforms re-projected from true longitude/latitude, so a slide can show the
world, a region or any crop, light the countries or regions that matter, and put sites, PoPs and
routes where they really are. Styles: `solid` (shaded land, borders cut in the background colour),
`dots` (a halftone of land, lit dots for the highlighted countries) and `outline` (drawn coastlines).
"""
from __future__ import annotations

import math

from .. import fx, geo, glyphs, living
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, diagram_headline, frame_motion, headline_and_kicker, source_line
from .signature import _arc, _pop, _pulse


def _style(spec: dict, c) -> str:
    s = spec.get("style")
    if s in ("solid", "dots", "outline"):
        return s
    look = c.look
    if look and look.name in ("signal", "aurora", "momentum", "pulse", "horizon"):
        return "dots"
    if look and look.name in ("schematic", "brief", "editorial"):
        return "outline"
    return "solid"


def _view(spec: dict, sites: list, lit: list[str], aspect: float) -> tuple:
    v = spec.get("view", "auto")
    if isinstance(v, (list, tuple)) and len(v) == 4:
        return tuple(float(x) for x in v)
    if isinstance(v, str) and v.lower().replace(" ", "_") in geo.VIEWS:
        k = v.lower().replace(" ", "_")
        return geo.VIEWS[k] if k == "world" else geo.to_aspect(geo.VIEWS[k], aspect)
    pts = [s["ll"] for s in sites]
    tab = geo.countries_table()
    w = geo.world()["countries"]
    for iso in lit:
        if iso in w:
            xs = [p[0] for r in w[iso]["rings"] for p in r]
            ys = [p[1] for r in w[iso]["rings"] for p in r]
            pts += [(min(ys), min(xs)), (max(ys), max(xs))]
        elif iso in tab:
            pts.append((float(tab[iso]["lat"]), float(tab[iso]["lon"])))
    if not pts or (max(p[1] for p in pts) - min(p[1] for p in pts)) > 200:
        return geo.VIEWS["world"]
    return geo.fit_view(pts, pad_deg=5.0, aspect=aspect)


def _sites(spec: dict, ctx: Ctx) -> list[dict]:
    out = []
    for i, s in enumerate(spec.get("sites", [])[:24]):
        d = s if isinstance(s, dict) else {"city": s}
        ll = geo.locate(d)
        if ll is None:
            ctx.warnings.append(f"slide {ctx.slide_no}: map site '{d.get('city') or d.get('label') or s}' is not a known city "
                                f"(give lat and lon)")
            continue
        out.append({"ll": ll, "label": d.get("label", d.get("city", "")), "value": d.get("value"),
                    "kind": d.get("kind", "site"), "key": str(d.get("label") or d.get("city") or i).lower()})
    return out


def map_(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("map", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    side = bool(spec.get("stats") or spec.get("lead"))
    if side:
        kicker, head = headline_and_kicker(rec, spec, w=4.55, max_lines=3)
        box = (5.45, 1.05, R - 5.45, 5.35)
    else:
        kicker, head, top = diagram_headline(rec, spec)
        box = (L, top + 0.05, CW, 6.35 - top - 0.05)
    frame_motion(m, kicker, head)
    style = _style(spec, c)
    sites = _sites(spec, ctx)
    lit = geo.resolve_countries(spec.get("highlight", []))
    for bad in [x for x in lit if x.startswith("?")]:
        ctx.warnings.append(f"slide {ctx.slide_no}: map highlight '{bad[1:]}' is not a country, region or area")
    lit = [x for x in lit if not x.startswith("?")]
    view = _view(spec, sites, lit, aspect=box[2] / box[3])
    fr = geo.Frame(view, *box, align="r" if side else "ctr")
    world = geo.world()
    tol = max(0.004, min(0.012, 0.0035 * fr.deg_per_in / 6))
    shapes = {}
    for iso, cn in world["countries"].items():
        rings = geo.project_rings(cn["rings"], fr, tol_in=tol)
        if rings:
            shapes[iso] = rings
    other = [r for o in world["other"] for r in geo.project_rings(o["rings"], fr, tol_in=tol)]
    if other:
        shapes["~"] = other

    dark = c.dark
    crop = tuple(view) != geo.VIEWS["world"]

    def land_fill(color, alpha):
        """Cropped land fades out toward the frame (no hard cut where the view ends); the world stays crisp."""
        if not crop:
            return fx.shade_fill(color, alpha)
        a = alpha if alpha is not None else 100
        return fx.radial([(color, 0, a), (color, 58, a), (color, 86, a * 0.35), (color, 100, 0)])
    # palette colours only: land is Cato Green (or grey on white) let through by alpha
    land, land_a = ("128461", 34) if dark else ("C8C8C8", 70)
    land_dot, dot_a = ("128461", 62) if dark else ("128461", 38)
    lit_fill = c.s["accent"] if dark else c.s["brand"]
    strength = living.strength(c)
    bloom = None
    if dark:
        bloom = c.shape("ellipse", fr.x - 0.4, fr.y - 0.3, fr.w + 0.8, fr.h + 0.6, name="Map Light", role="backdrop",
                        overlap_ok=True, line_raw="<a:ln><a:noFill/></a:ln>",
                        fill_raw=fx.radial([("128461", 0, 26), ("128461", 55, 10), ("128461", 72, 0), ("128461", 100, 0)]))
        c.behind_content(bloom)
    base, lit_els, borders = [], [], None
    lit_drawn = [iso for iso in lit if iso in shapes]
    if style == "dots":
        pitch = max(0.07, min(0.11, fr.w / 120))
        grid = geo.land_dots(shapes, fr, pitch)
        r = pitch * 0.32
        plain_dots = [p for k, ps in grid.items() if k not in lit_drawn for p in ps]
        if plain_dots:
            bb = (fr.x, fr.y, fr.x + fr.w, fr.y + fr.h)
            base.append(c.custom_shape(*bb[:2], fr.w, fr.h, geo.dots_xml(plain_dots, r, bb), name="Map Land",
                                       role="backdrop", fill_raw=land_fill(land_dot, dot_a)))
        for iso in lit_drawn:
            ps = grid.get(iso, [])
            if not ps:
                continue
            xs, ys = [p[0] for p in ps], [p[1] for p in ps]
            bb = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)
            lit_els.append(c.custom_shape(bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1], geo.dots_xml(ps, r * 1.12, bb),
                                          name=f"Map {iso}", role="diagram", fill_raw=fx.shade_fill(lit_fill),
                                          effects_raw=fx.effects(fx.glow(lit_fill, 4 * strength, 40 * strength)) if dark else ""))
    else:
        rest = [r for k, rs in shapes.items() if k not in lit_drawn for r in rs]
        if rest and style == "solid":
            bb = geo.bbox(rest)
            base.append(c.custom_shape(bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1], geo.path_xml(rest, bb), name="Map Land",
                                       role="backdrop", fill_raw=land_fill(land, land_a)))
        for iso in lit_drawn:
            rs = shapes[iso]
            bb = geo.bbox(rs)
            fill = fx.shade_fill(lit_fill, 35 if style == "outline" else None)
            eff = fx.effects(fx.glow(lit_fill, 6 * strength, 30 * strength)) if dark else fx.effects(fx.shadow("sm", "002C28"))
            lit_els.append(c.custom_shape(bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1], geo.path_xml(rs, bb), name=f"Map {iso}",
                                          role="diagram", fill_raw=fill, effects_raw=eff))
        # coasts and borders on top, as open lines that lift along the frame edge (no straight cut where the view ends)
        every = [r for rs in shapes.values() for r in rs]
        if every:
            bb = geo.bbox(every)
            frame_box = (fr.x, fr.y, fr.x + fr.w, fr.y + fr.h)
            if style == "outline":
                ln = f'<a:ln w="{int(0.75 * 12700)}" cap="rnd">{land_fill(c.s["brand"], 70 if dark else 85)}<a:round/></a:ln>'
            else:
                ln = f'<a:ln w="{int(0.6 * 12700)}" cap="rnd"><a:solidFill><a:srgbClr val="{glyphs.cut_color(c)}"/></a:solidFill><a:round/></a:ln>'
            borders = c.custom_shape(bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1], geo.lines_xml(every, bb, frame_box),
                                     name="Map Borders", role="backdrop", fill_raw="<a:noFill/>", line_raw=ln)
    c.behind_content(*base)
    # countries too small to draw at this scale (Singapore, Bahrain, Luxembourg ...) are lit as a point
    tab = geo.countries_table()
    for iso in lit:
        if iso in lit_drawn or iso not in tab:
            continue
        lon, lat = float(tab[iso]["lon"]), float(tab[iso]["lat"])
        if fr.contains(lon, lat):
            px, py = fr(lon, lat)
            lit_els.append(c.shape("ellipse", px - 0.07, py - 0.07, 0.14, 0.14, name=f"Map {iso}", role="diagram",
                                   overlap_ok=True, fill_raw=fx.light_point(lit_fill), line_raw="<a:ln><a:noFill/></a:ln>",
                                   effects_raw=fx.effects(fx.glow(lit_fill, 5, 40)) if dark else ""))
    lit_els.sort(key=lambda e: e.x)

    # sites: west to east; hubs carry a ring, everything else a light point with a ripple
    pts, marks, chips = {}, [], []
    occupied = [(e.x, e.y, e.x + e.w, e.y + e.h) for e in ([head] if head else []) + ([kicker] if kicker else [])]
    for j, s in enumerate(sorted(sites, key=lambda s: s["ll"][1])):
        lat, lon = s["ll"]
        if not fr.contains(lon, lat, pad=-0.02):
            ctx.warnings.append(f"slide {ctx.slide_no}: map site '{s['label']}' is outside the view")
            continue
        px, py = fr(lon, lat)
        pts[s["key"]] = (px, py)
        hub = s["kind"] in ("hub", "hq")
        dot, pulse = _pop(c, px, py, j, size=0.17 if hub else 0.12)
        ring = None
        if hub:
            ring = c.ring(px, py, 0.42, name=f"Hub {j + 1} Ring", kind="outline", color=c.s["accent"], thickness=0.12,
                          role="diagram")[0]
        marks.append((dot, pulse, ring))
        occupied.append((px - 0.2, py - 0.2, px + 0.2, py + 0.2))      # the dot and its ripple ring
    # routes: arcs between sites (by label or city), light travelling each way
    routes = []
    hub_key = next((s["key"] for s in sites if s["kind"] in ("hub", "hq") and s["key"] in pts), None)
    pairs = spec.get("routes", [])
    if pairs == "hub" and hub_key:
        pairs = [[hub_key, s["key"]] for s in sites if s["key"] != hub_key]
    for k, pr in enumerate(pairs if isinstance(pairs, list) else []):
        a, b = (str(x).lower() for x in pr[:2])
        pa, pb = pts.get(a), pts.get(b)
        if pa is None or pb is None:
            ctx.warnings.append(f"slide {ctx.slide_no}: map route {pr} names a site that is not on the map")
            continue
        d = math.dist(pa, pb)
        routes.append(_arc(c, pa, pb, lift=max(0.12, d * 0.16), name=f"Route {k + 1}", color=c.s["accent"], width=1.2))

    # labels keep off the routes where they can: sample every curve into small obstacles
    lanes = []
    for _, route in routes:
        smp = route._samples(16)
        lanes += [(q[0] - 0.05, q[1] - 0.05, q[0] + 0.05, q[1] + 0.05) for _, q in smp[::2]]
    for j, s in enumerate(sorted(sites, key=lambda s: s["ll"][1])):
        if s["key"] not in pts or not (s["label"] or s["value"]):
            chips.append(None)
            continue
        px, py = pts[s["key"]]
        txt = s["label"] + (f"  **{s['value']}**" if s.get("value") else "")
        from .. import textfit
        tw = textfit.measure(plain(txt), "body_semibold", 11, 9e9, 1.0).width_pt / 72 + 0.26
        tw = min(2.6, max(0.6, tw))
        th = 0.28
        best = None
        for obstacles in (occupied + lanes, occupied):
            for dx, dy in ((0.24, -th / 2), (-0.24 - tw, -th / 2), (-tw / 2, -0.24 - th), (-tw / 2, 0.24),
                           (0.2, -th - 0.14), (0.2, 0.14), (-0.2 - tw, -th - 0.14), (-0.2 - tw, 0.14)):
                bx, by = px + dx, py + dy
                b = (bx, by, bx + tw, by + th)
                if bx < L - 0.05 or bx + tw > R + 0.05 or by < fr.y - 0.1 or by + th > 6.42:
                    continue
                if any(not (b[2] <= o[0] or b[0] >= o[2] or b[3] <= o[1] or b[1] >= o[3]) for o in obstacles):
                    continue
                best = b
                break
            if best:
                break
        if best is None:
            ctx.warnings.append(f"slide {ctx.slide_no}: map label '{s['label']}' has no free space (fewer labels or a "
                                f"tighter view)")
            chips.append(None)
            continue
        occupied.append(best)
        chip = c.shape("roundRect", best[0], best[1], tw, th, name=f"Site {j + 1} Tag", role="panel",
                       fill=glyphs.cut_color(c) if dark else "FFFFFF", alpha=82, adj={"adj": 50000}, overlap_ok=True,
                       line=c.s["brand"], line_w=0.75)
        lab = c.text(best[0] + 0.13, best[1], tw - 0.2, th, txt, name=f"Site {j + 1} Label", size=11, font_role="body_semibold",
                     color=c.s["text"], anchor="ctr", max_lines=1, fit=False, autofit=False, container=chip.id)
        chips.append((chip, lab))
    # evidence column (as in globe): sourced stats or a lead
    col = []
    if side:
        y = max(2.3, head.y + head.text_h + 0.4) if head is not None else 1.4
        for i, s in enumerate(spec.get("stats", [])[:3]):
            v = c.text(L, y, 4.5, 0.8, s["value"], name=f"Stat {i + 1} Value", size=44, min_size=30, font_role="headline",
                       color=c.s["accent"], number=True, max_lines=1, autofit=False, line_spacing=0.9)
            lb = c.text(L, y + v.text_h + 0.08, 4.4, 0.5, s["label"], name=f"Stat {i + 1} Label", size=14, min_size=12,
                        color=c.s["text_secondary"], max_lines=2)
            col.append((v, lb))
            y += v.text_h + lb.text_h + 0.4
        if spec.get("lead") and y < 5.6:
            col.append((c.text(L, y, 4.4, 6.3 - y, spec["lead"], name="Lead", size=16, min_size=12,
                               color=c.s["text_secondary"], line_spacing=1.25), None))
    legend = None
    if spec.get("legend") and lit_els:
        from .. import textfit
        lw_ = min(4.2, textfit.measure(plain(spec["legend"]), "body", 11, 9e9, 1.0).width_pt / 72 + 0.15)
        lx, ly = fr.x + 0.05, min(fr.y + fr.h - 0.36, 6.06)
        sw = c.shape("roundRect", lx, ly + 0.11, 0.3, 0.16, name="Legend Swatch", role="diagram", fill=lit_fill,
                     adj={"adj": 50000}, overlap_ok=True)
        legend = (sw, c.text(lx + 0.4, ly, lw_, 0.38, spec["legend"], name="Legend", size=11, color=c.s["text_secondary"],
                             anchor="ctr", max_lines=1, fit=False, autofit=False))

    # motion: the land settles, lit countries light up west to east, sites pop with ripples, routes draw
    m.add(bloom, "fade", "after", dur=900)
    for i, el in enumerate(base + ([borders] if borders else [])):
        m.add(el, "zoom_fade", "with" if (bloom or i) else "after", dur=1200, scale_from=0.96, level="subtle")
    # the lit countries drop into place one beat apart, west to east, and bounce as they land - the map bundle's
    # assembly (PowerPoint's own p14 bounce; calm looks land without it)
    beat = min(250, int(2000 / max(1, len(lit_els))))
    for i, el in enumerate(lit_els):
        m.add(el, "glide", "with", delay=500 + i * beat, dur=800, dy=-0.05, bounce=0 if living.calm(c) else 60,
              level="subtle")
    t0 = 900 + len(lit_els) * beat
    for j, (dot, pulse, ring) in enumerate(marks):
        m.add(dot, "zoom_fade", "with", delay=t0 + j * 110, dur=450, scale_from=0.2)
        m.add(pulse, "fade", "with", delay=t0 + j * 110, dur=300)
        m.add(ring, "zoom_fade", "with", delay=t0 + j * 110, dur=600, scale_from=0.5)
        if m.on("standard"):
            _pulse(rec, pulse, t0 + 600 + j * 330)
    for j, ch in enumerate(chips):
        if ch:
            m.add(ch[0], "fade", "with", delay=t0 + 200 + j * 110, dur=400)
            m.add(ch[1], "fade", "with", delay=t0 + 200 + j * 110, dur=400)
    for k, (a, route) in enumerate(routes):
        m.add(a, "wipe", "with", delay=t0 + 500 + k * 200, dur=900, direction="left")
        living.packets(c, m, route if k % 2 == 0 else route.reversed(), name=f"Route {k + 1} Traffic", size=0.09,
                       speed=1.5, rest=500 + 240 * k, delay=t0 + 1400 + k * 260, t0=0.3 + 0.1 * (k % 5))
    for i, (v, lb) in enumerate(col):
        m.stagger([v, lb], "float_up", first="after" if i == 0 else "with", gap=120, dur=550, level="subtle")
    if legend:
        m.stagger(list(legend), "fade", first="with", gap=60, dur=400)
    rec.meta["map"] = {"style": style, "view": [round(v, 2) for v in view], "countries": len(shapes),
                       "lit": lit, "sites": len(pts), "routes": len(routes)}
    source_line(rec, spec.get("source"))
    return rec
