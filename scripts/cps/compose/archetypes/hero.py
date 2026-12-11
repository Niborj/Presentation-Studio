"""Hero moments: title, section, statement, big number, quote, closing.

All of them carry the same '!!Ring Hero' object, so with Morph the Cato Ring
travels and rescales between hero moments - the deck's signature motion."""
from __future__ import annotations

import math

from ...animate.engine import Effect
from ...core import mix
from .. import fx, i18n, living
from ..canvas import plain
from ..looks import PLATES, light_sweep
from .base import CW, L, R, SRC_Y, Ctx, Motion, headline_and_kicker, frame_motion, source_line

HERO_POS = {  # (cx, cy, d) of the hero ring per archetype
    "title": (10.75, 3.9, 6.9),
    "closing": (10.75, 3.9, 6.9),
    "section": (10.6, 3.75, 4.0),
    "statement": (11.55, 5.15, 1.9),
    "quote": (11.9, 1.45, 1.2),
}


def _hero_ring(c, kind: str, echo: bool = True, alpha_echo: int | None = None):
    cx, cy, d = HERO_POS[kind]
    out = []
    if echo:
        out += c.ring(cx, cy, d * 1.62, name="!!Ring Echo", kind="concentric", color=c.s["ring_backdrop"],
                      alpha=alpha_echo if alpha_echo is not None else c.s["ring_backdrop_alpha"], role="backdrop")
    out += c.ring(cx, cy, d, name="!!Ring Hero", color=c.s["ring"], role="ring")
    return out[-1], out[:-1]


# Per-look hero compositions for the title and closing slides (see references/looks.md):
# headline box (x, y, w, h), alignment, subtitle box, hero ring (cx, cy, d) and ring thickness.
HERO_LAYOUT = {
    "ring":     dict(head=(L, 1.85, 6.5, 2.6), align="l", sub=(L, 4.65, 6.4, 0.9), ring=(10.95, 3.9, 6.9), echo=True),
    "flow":     dict(head=(L, 1.5, 7.4, 2.95), align="l", sub=(L, 4.65, 7.0, 0.9), ring=(10.13, 3.75, 3.05)),
    "portal":   dict(head=(1.1, 4.05, 11.133, 1.85), align="ctr", sub=(2.2, 6.04, 8.933, 0.36), ring=(6.667, 2.55, 1.55)),

    "globe":    dict(head=(L, 1.7, 5.75, 2.7), align="l", sub=(L, 4.6, 5.5, 0.9), ring=(10.4, 4.6, 8.3), thickness=0.012),
    "daylight": dict(head=(L, 1.85, 6.6, 2.6), align="l", sub=(L, 4.65, 6.4, 0.9), ring=(10.95, 3.9, 6.1)),
    "type":     dict(head=(L, 1.3, 12.13, 3.95), align="l", sub=(L, 5.85, 6.4, 0.8), ring=(12.43, 0.92, 0.56)),
    # Robin-Video hook: a giant tone-on-tone Ring bleeding off the top right, headline anchored low
    "super":    dict(head=(L, 1.95, 9.4, 3.25), align="l", sub=(L, 5.35, 8.2, 0.6), ring=(11.7, 1.6, 10.2)),
    # 1.5 looks. Horizon: the Ring half risen over a lit horizon, presenter on the ground below it
    "horizon":  dict(head=(L, 1.25, 6.35, 2.75), align="l", sub=(L, 4.2, 6.2, 0.85), ring=(10.0, 5.35, 6.2), horizon=5.35),
    # Contour: the Ring is the summit; contour lines crowd on its left and open to the right
    "contour":  dict(head=(L, 1.85, 6.5, 2.6), align="l", sub=(L, 4.65, 6.4, 0.9), ring=(10.55, 3.75, 3.6)),
    # Graphite: a rim-lit Ring inside a turning precision bezel
    "graphite": dict(head=(L, 1.85, 6.3, 2.6), align="l", sub=(L, 4.65, 6.2, 0.9), ring=(10.2, 3.85, 4.8)),
    # Schematic: the Ring set out as a construction drawing (centre lines, construction circle, dimension)
    "schematic": dict(head=(L, 1.85, 6.4, 2.6), align="l", sub=(L, 4.65, 6.2, 0.9), ring=(10.35, 3.8, 4.1)),
    # 1.9 Relief: the Ring lifted on ripple terraces moulded out of the surface (Neumorphic v1 #17)
    "relief":   dict(head=(L, 1.85, 6.2, 2.6), align="l", sub=(L, 4.65, 6.2, 0.9), ring=(10.4, 3.8, 2.75),
                     terraces=(5.7, 0.84, 4)),
}
# The deck's title DNA (base.DNA "title"): other placements of the same composition - the Ring larger and bleeding
# off a corner, or smaller and whole; 'd' hangs it from the top right corner (looks.TOP_RING_HEROES). 'a' is HERO_LAYOUT
# itself; styles not listed have one placement (looks.FIXED_HEROES).
HERO_ALT = {
    "ring":      {"b": dict(ring=(11.55, 5.7, 8.6)), "c": dict(ring=(10.15, 3.75, 4.5)), "d": dict(ring=(11.75, 1.35, 8.2))},
    "daylight":  {"b": dict(ring=(11.4, 5.4, 7.6)), "c": dict(ring=(10.3, 3.75, 4.4)), "d": dict(ring=(11.7, 1.45, 7.4))},
    "super":     {"b": dict(ring=(12.0, 6.7, 10.4)), "c": dict(ring=(12.7, 3.75, 8.4))},
    "globe":     {"b": dict(ring=(10.9, 3.75, 7.2)), "c": dict(ring=(10.95, 5.3, 9.0))},
    "contour":   {"b": dict(ring=(10.85, 3.9, 3.0)), "c": dict(ring=(10.5, 3.7, 3.9))},
    "graphite":  {"b": dict(ring=(10.55, 3.8, 4.1)), "c": dict(ring=(10.35, 3.75, 5.2))},
    "schematic": {"b": dict(ring=(10.6, 3.8, 3.5)), "c": dict(ring=(10.3, 3.75, 4.5))},
    "relief":    {"b": dict(ring=(10.5, 3.8, 3.3), terraces=(6.4, 0.84, 4)), "c": dict(ring=(10.3, 3.8, 2.3), terraces=(5.0, 0.8, 5))},
}
NOFILL = "<a:ln><a:noFill/></a:ln>"
SUPER_TONE = {"green": "003E34", "pine": "128461", "charcoal": "464646", "dark": "128461", "light": "128461"}
# Cato PoPs lit on the globe (offsets from the globe centre, inches)
GLOBE_POPS = [(-2.15, -1.55), (-0.85, -2.55), (0.55, -1.1), (-1.7, 0.55), (1.65, -2.2), (-0.2, 0.95), (1.05, 0.25)]


def _plate(c, n: int):
    return next((e for e in c.elements if e.name == f"Atmosphere {n}"), None)


# The hero Cato logo sits at (0.6, 0.6), 1.15in wide (0.45in high); its clear space is ~0.18in.
COBRAND_DIVIDER_X, COBRAND_CY, COBRAND_LOGO_H = 1.97, 0.825, 0.4
KICKER_TOP, KICKER_GAP = 1.25, 0.45   # a hero kicker starts below the logo's clear space, 0.45in above the words


def _cobrand(c, spec: dict, ctx: Ctx) -> list:
    """A customer's logo beside the Cato logo: a hairline divider, then the logo exactly as supplied
    (never recoloured), seated on a shaded white plate where the surface is dark or green."""
    from pathlib import Path
    from PIL import Image
    p = Path(spec["logo"])
    if not p.exists():
        ctx.warnings.append(f"slide {ctx.slide_no}: logo not found: {spec['logo']}")
        return []
    with Image.open(p) as im:
        iw, ih = im.size
    lw = min(2.6, COBRAND_LOGO_H * iw / ih)
    lh = lw * ih / iw
    out = [c.line(COBRAND_DIVIDER_X, 0.6, COBRAND_DIVIDER_X, 1.05, name="Co-brand Divider", width=0.75, alpha=45,
                  color="FFFFFF" if c.dark else c.s["text_muted"], role="decor")]
    x = COBRAND_DIVIDER_X + 0.2
    plate = None
    if c.dark:
        px, py = 0.16, 0.1
        pw, ph = lw + 2 * px, lh + 2 * py
        plate = c.shape("roundRect", x, COBRAND_CY - ph / 2, pw, ph, name="Co-brand Plate", role="panel", fill="FFFFFF",
                        adj={"adj": int(0.1 / ph * 100000)})
        out.append(plate)
        x += px
    logo = c.picture(p, x, COBRAND_CY - lh / 2, lw, lh, name="Co-brand Logo", role="image",
                     descr=spec.get("logo_alt") or f"{p.stem.replace('-', ' ')}")
    if plate is not None:
        logo.container = plate.id
    out.append(logo)
    return out


def _hero_open(spec: dict, ctx: Ctx, kind: str):
    """Title and closing slides, composed in the deck look's hero style."""
    look = ctx.deck.look
    variant = look.hero if look else "ring"
    G = HERO_LAYOUT.get(variant, HERO_LAYOUT["ring"])
    comp = (getattr(ctx.deck, "dna", None) or {}).get("title", "a")
    if kind == "closing" and not ctx.classic:
        # the close is the opening's sibling, not its copy: it takes another of the look's hero compositions
        # (1.26: reviewers of four trial decks each called the two slides identical)
        allowed = (look.dna.get("title") if look is not None else None) or ("a",) + tuple(HERO_ALT.get(variant, {}))
        others = [o for o in ("a",) + tuple(HERO_ALT.get(variant, {})) if o in allowed and o != comp]
        if others:
            comp = ctx.deal("dna.closing", others)
    alt = HERO_ALT.get(variant, {}).get(comp)
    if alt:
        G = {**G, **alt}
    from ..looks import hero_surface
    surf = hero_surface(look, kind, ctx.deck.theme)
    rec = ctx.deck.add(kind, "Title" if kind == "title" else "Closing", surface=surf)
    c, m = rec.canvas, Motion(rec, ctx)
    big = ctx.mode in ("keynote", "launch")
    scale = look.type_scale if look else 1.0
    if kind == "title":
        text, base = spec["headline"], {"type": 72 if not big else 84, "portal": 50 if not big else 60}.get(variant, 66 if big else 46)
    else:
        text, base = spec.get("headline", i18n.t("thanks")), {"type": 72, "portal": 50}.get(variant, 54)
    hx, hy, hw, hh = G["head"]
    align = G["align"]
    lines = 2 if variant == "portal" else 3
    sx, sy, sw, sh = G["sub"]

    # ---- objectives under the subtitle ("after this session you can explain..."): the type block
    # rises to make room, so the list sits on the bottom margin of a left-aligned composition
    points = list(spec.get("points") or []) if kind == "title" else []
    if points and (align != "l" or variant == "type"):
        ctx.warnings.append(f"slide {ctx.slide_no}: title points need a left-aligned hero (look '{variant}'); not shown")
        points = []
    points = points[:4]
    pts_label = spec.get("points_label")
    if points:
        block = (0.34 if pts_label else 0) + 0.4 * len(points)
        pts_y = 6.42 - block
        sy = pts_y - 0.3 - sh
        hy = min(hy, 1.25)
        hh = sy - 0.14 - hy
    # the kicker stands above the headline's first line, so a headline that fills its box would lift it onto the
    # logo: with a kicker the box starts low enough to leave it room (a headline that already left room is unchanged)
    if spec.get("kicker") and hy < KICKER_TOP + KICKER_GAP:
        hh, hy = hh - (KICKER_TOP + KICKER_GAP - hy), KICKER_TOP + KICKER_GAP

    # ---- the hero ring, and what each composition adds around it
    cx, cy, d = G["ring"]
    echo = []
    if G.get("echo"):
        echo = c.ring(cx, cy, d * 1.62, name="!!Ring Echo", kind="concentric", color=c.s["ring_backdrop"],
                      alpha=c.s["ring_backdrop_alpha"], role="backdrop")
    halo = None
    if variant in ("flow", "portal"):
        hd = d * 2.6
        halo = c.shape("ellipse", cx - hd / 2, cy - hd / 2, hd, hd, name="Hero Halo", role="backdrop", overlap_ok=True,
                       fill_raw=fx.radial([("00FFCC", 0, 30), ("128461", 30, 18), ("128461", 66, 0), ("128461", 100, 0)]),
                       line_raw="<a:ln><a:noFill/></a:ln>")
    globe, pops = None, []
    if variant == "globe":
        gp = PLATES / "globe-dots.png"
        if gp.exists():
            gd = d * 1.0
            globe = c.picture(gp, cx - gd / 2, cy - gd / 2, gd, gd, name="Globe", role="backdrop", overlap_ok=True, alpha=90,
                              descr="Global network globe (generated brand plate)")
            globe.meta.update({"plate": "globe-dots.png", "alpha": 90})
    terraces = []
    if G.get("terraces") and c.relief:
        # concentric plates each 0.84 of the one below, raised by the same light, so their shadows step like terraces
        td, k_, n_ = G["terraces"]
        for k in range(n_):
            terraces.append(c.raised("ellipse", cx - td / 2, cy - td / 2, td, td, name=f"Terrace {k + 1}", role="backdrop",
                                     overlap_ok=True, strength=0.8 + 0.2 * k / max(1, n_ - 1)))
            td *= k_
    if variant == "super":
        tone = SUPER_TONE.get(c.surface_name, "128461")
        hero = c.ring(cx, cy, d, name="!!Ring Hero", color=tone, alpha=55, role="ring")[0]
        echo = c.ring(cx, cy, d * 0.7, name="Super Ring Echo", color=tone, alpha=33, role="decor", thickness=0.06)
    else:
        hero = c.ring(cx, cy, d, name="!!Ring Hero", color=c.s["ring"], role="ring", thickness=G.get("thickness"))[0]
    dawn = ground = horizon = None
    if variant == "horizon":
        hz = G["horizon"]
        dawn = c.shape("ellipse", cx - 6.4, hz - 2.7, 12.8, 5.4, name="Dawn Glow", role="backdrop", overlap_ok=True,
                       fill_raw=fx.radial([("00FFCC", 0, 24), ("128461", 26, 20), ("128461", 72, 0), ("128461", 100, 0)]),
                       line_raw=NOFILL)
        # the ground hides the Ring's lower half, so it sits half risen; it catches a little Dark Pine light
        ground = c.shape("rect", 0, hz, 13.333, 7.5 - hz, name="Horizon Ground", role="backdrop", overlap_ok=True,
                         fill_raw=fx.linear([("002C28", 0, None), ("000000", 45, None), ("000000", 100, None)], 90),
                         line_raw=NOFILL)
        mid = cx / 13.333 * 100
        horizon = c.shape("rect", 0, hz - 0.012, 13.333, 0.024, name="Horizon", role="backdrop", overlap_ok=True,
                          fill_raw=fx.linear([("00FFCC", 0, 0), ("00FFCC", mid - 34, 28), ("00FFCC", mid, 95), ("00FFCC", 100, 30)], 0),
                          line_raw=NOFILL, effects_raw=fx.effects(fx.glow("00FFCC", 6, 40)))
    contours = []
    if variant == "contour":
        # perfect circles (never a distorted Ring): even steps on the steep left side, opening to the right
        for k in range(1, 5):
            left, right = cx - d / 2 - 0.32 * k, cx + d / 2 + 0.45 * k ** 1.6
            dk = right - left
            index = k == 2                                # the index contour, as on a map, is the bold one
            el = c.ring(left + dk / 2, cy + 0.12 * k, dk, name=f"Contour {k}", role="backdrop",
                        color=c.s["accent"] if index else c.s["accent_soft"], alpha=62 if index else 46 - 8 * k,
                        thickness=(0.026 if index else 0.016) / dk,
                        effects_raw=fx.effects(fx.glow(c.s["accent"], 4, 26)) if index else "")[0]
            contours.append(el)
    bez, rim = [], None
    if variant == "graphite":
        from ..looks import bezel
        bez = bezel(c, rec, cx, cy, d * 1.27, name="Bezel", spin=m.on("standard"))   # whole bezel inside the frame
        # a rim of light along the top-left edge, where the Ring's own gradient is lit from
        rim = c.arc(cx, cy, d + 0.04, 195, 285, name="Rim Light", color="00FFCC", thickness=0.018, alpha=85, role="backdrop",
                    effects_raw=fx.effects(fx.glow("00FFCC", 8, 40)))
    drawing = {}
    if variant == "schematic":
        from ..looks import bezel
        col, cd = c.s["brand"], d * 1.45
        drawing["circle"] = c.shape("ellipse", cx - cd / 2, cy - cd / 2, cd, cd, name="Construction Circle", role="backdrop",
                                    overlap_ok=True, fill_raw="<a:noFill/>", line_raw=c.line_xml(col, 0.75, "dash", alpha=50))
        drawing["ticks"] = bezel(c, rec, cx, cy, cd, name="Construction Ticks", spin=False, minor=False, color=col, alpha=0.8)[0]
        x0 = max(G["head"][0] + G["head"][2] + 0.25, cx - d * 0.8)
        drawing["h"] = c.line(x0, cy, min(13.1, cx + d * 0.8), cy, name="Centre Line", color=col, width=0.6,
                              dash="lgDashDot", alpha=60, role="decor")
        drawing["v"] = c.line(cx, max(0.55, cy - d * 0.8), cx, min(6.95, cy + d * 0.8), name="Centre Line Vertical", color=col,
                              width=0.6, dash="lgDashDot", alpha=60, role="decor")
        dy = cy - d / 2 - 0.42
        drawing["dim"] = c.line(cx - d / 2, dy, cx + d / 2, dy, name="Dimension Line", color=col, width=0.75, head="triangle",
                                tail="triangle", alpha=85, role="decor")
        drawing["ext"] = [c.line(x, dy - 0.12, x, cy - 0.32, name=f"Extension Line {i + 1}", color=col, width=0.5, alpha=55,
                                 role="decor") for i, x in enumerate((cx - d / 2, cx + d / 2))]
    if variant == "globe":
        for j, (ox, oy) in enumerate(GLOBE_POPS):
            px, py = cx + ox, cy + oy
            if py > 6.6:
                continue
            pulse = c.shape("donut", px - 0.21, py - 0.21, 0.42, 0.42, name=f"PoP Pulse {j + 1}", role="backdrop", overlap_ok=True,
                            adj={"adj": 7000}, fill_raw=fx.ring_fill("00FFCC", 70), line_raw="<a:ln><a:noFill/></a:ln>")
            dot = c.shape("ellipse", px - 0.06, py - 0.06, 0.12, 0.12, name=f"PoP {j + 1}", role="backdrop", overlap_ok=True,
                          fill_raw=fx.light_point("00FFCC"), line_raw="<a:ln><a:noFill/></a:ln>",
                          effects_raw=fx.effects(fx.glow("00FFCC", 7, 45)))
            pops.append((dot, pulse))
    rule = None
    if variant == "type":
        rule = c.line(L, 5.55, R, 5.55, name="Title Rule", color=c.s["rule"], width=0.75, role="decor")
    scrim = None
    if variant == "portal":
        # seat the headline: the tunnel darkens toward the bottom of the frame
        scrim = c.shape("rect", 0, 3.6, 13.333, 3.9, name="Hero Scrim", role="backdrop", overlap_ok=True,
                        fill_raw=fx.linear([("000000", 0, 0), ("000000", 38, 62), ("000000", 100, 82)], 90),
                        line_raw="<a:ln><a:noFill/></a:ln>")

    c.behind_content(*echo, halo, globe, dawn, *contours, *terraces, *bez, hero, rim, ground, horizon,
                     *[x for pair in pops for x in pair], rule, scrim, drawing.get("circle"), drawing.get("ticks"))

    # ---- an abstract attack path that a lit Ring interrupts (spec `path: {points: [[x, y]...], stop: k}`):
    # the steps before the stop are live (Risk nodes), the protection point is a glowing Ring, and what
    # would have followed stays dashed and dim - the whole thesis of a prevention deck in one gesture
    path_live, path_stop, path_dead = [], None, []
    pth = spec.get("path") if kind == "title" else None
    if pth and len(pth.get("points", [])) >= 3:
        pp = [tuple(map(float, p)) for p in pth["points"]]
        k = max(1, min(int(pth.get("stop", len(pp) // 2)), len(pp) - 2))
        # one smooth curve through the steps: the live part burns Risk red up to the Ring's rim, the rest is dashed
        spans = living.smooth(pp, 0.6)
        spans[k - 1] = spans[k - 1].outside(pp[k], 0.42, at_end=True)
        spans[k] = spans[k].outside(pp[k], 0.42, at_end=False)
        for i, span in enumerate(spans):
            live = i < k
            seg = living.link(c, span, name=f"Attack Path {i + 1}", color=c.s["risk"] if live else c.s["text_muted"],
                              width=2.0 if live else 1.25, dash=None if live else "dash", alpha=None if live else 55,
                              lit=live, role="diagram")
            (path_live if live else path_dead).append(seg)
        attack = living.Path(spans[0].start, [sg for span in spans[:k] for sg in span.segs])
        for i, (x, y) in enumerate(pp):
            if i == k:
                path_stop = c.ring(x, y, 0.74, name="Protection Point", color=c.s["accent"], thickness=0.2, role="diagram")[0]
                stop_glow = living.halo(c, None, path_stop, pad=0.08)
            elif i < k:
                path_live.append(c.ring(x, y, 0.2, name=f"Attack Step {i + 1}", kind="disc", color=c.s["risk"], role="diagram")[0])
            else:
                path_dead.append(c.ring(x, y, 0.22, name=f"Prevented Step {i + 1}", color=c.s["text_muted"], thickness=0.16,
                                        alpha=60, role="diagram")[0])

    # ---- type
    # a kicker and objectives both take the headline's room, so it may go to the portal's 30pt floor
    floor = 30 if variant == "portal" or (points and spec.get("kicker")) else 34
    # a manual break ("\n") is the writer's and is kept, so each line wraps on its own and may need one line more than
    # the layout's cap: one more per break before failing at the floor, the box height still the bound (2.0 trials:
    # a break failed text.overflow at 34pt on a title headline that fitted without it)
    breaks = plain(text).count("\n")
    if breaks:
        from .. import textfit
        from ...core import tokens
        ls = 0.92 if variant == "type" else tokens()["typography"]["line_spacing"]["headline"]
        if not textfit.fit(plain(text), "headline", hw * 72, hh * 72, spec.get("size", base * scale), floor, ls,
                           max_lines=lines).fits:
            lines += breaks
    head = c.title(
text, x=hx, y=hy, w=hw, h=hh, size=spec.get("size", base * scale),
                   min_size=floor,
                   max_lines=lines, anchor="b", align=align,
                   line_spacing=0.92 if variant == "type" else None)
    kicker = None
    if spec.get("kicker"):
        top = max(KICKER_TOP, hy + hh - head.text_h - KICKER_GAP)   # a headline too long to fit never lifts it onto the logo
        kicker = c.text(hx if align == "l" else 2.2, top, 7.0 if align == "l" else 8.933, 0.26, spec["kicker"].upper(), name="Kicker",
                        size=12, font_role="body_semibold", color=c.accent_text, spacing=1.6, fit=False, autofit=False, align=align)
    if variant == "type":
        sy = max(sy, hy + hh + 0.5)
    sub_text = spec.get("subtitle") if kind == "title" else spec.get("contact")
    sub = c.fill_placeholder(1 if kind == "title" else 10, sub_text, size=19 if kind == "title" else 18, min_size=14,
                             color=c.s["text_secondary"], name="Subtitle" if kind == "title" else "Contact",
                             box=(sx, sy, sw, sh), align=align) if sub_text else None
    pts_els = []
    if points:
        y = pts_y
        if pts_label:
            pts_els.append(c.text(sx, y, sw, 0.24, pts_label.upper(), name="Objectives Label", size=11, font_role="body_semibold",
                                  color=c.accent_text, spacing=1.6, fit=False, autofit=False))
            y += 0.34
        for i, p in enumerate(points):
            dot = c.ring(sx + 0.1, y + 0.17, 0.2, name=f"Objective {i + 1} Ring", color=c.s["accent"], thickness=0.22,
                         role="diagram", overlap_ok=False)[0]
            t = c.text(sx + 0.38, y, sw - 0.38, 0.34, p, name=f"Objective {i + 1}", size=17, min_size=13, max_lines=1,
                       font_role="body_medium")
            pts_els.append((dot, t))
            y += 0.4
    who = role = None
    if kind == "title":
        meta = " · ".join(x for x in (spec.get("role"), spec.get("date")) if x)
        if variant == "portal":
            line = " · ".join(x for x in (spec.get("presenter"), meta) if x)
            who = c.fill_placeholder(13, line, size=12, color=c.s["text_secondary"], name="Presenter",
                                     box=(2.2, sy + 0.44 if sub_text else sy, 8.933, 0.26),

                                     align="ctr") if line else None
        elif variant == "type":
            who = c.fill_placeholder(13, spec["presenter"], size=13, font_role="body_semibold", name="Presenter",
                                     box=(7.4, 5.85, 5.33, 0.3), align="r") if spec.get("presenter") else None
            role = c.fill_placeholder(14, meta, size=12, color=c.s["text_secondary"], name="Presenter Role",
                                      box=(7.4, 6.18, 5.33, 0.3), align="r") if meta else None
        else:
            who = c.fill_placeholder(13, spec["presenter"], size=13, font_role="body_semibold", name="Presenter") if spec.get("presenter") else None
            role = c.fill_placeholder(14, meta, size=12, color=c.s["text_secondary"], name="Presenter Role") if meta else None
    cobrand = _cobrand(c, spec, ctx) if spec.get("logo") else []

    # ---- motion: each composition has its own opening move
    p2 = _plate(c, 2) or _plate(c, 1)
    lvl = "subtle" if kind == "title" else "cinematic"
    if variant == "flow" and p2 is not None:
        m.add(p2, "wipe", "after", direction="left", dur=2000, level="standard")      # the data streams flow into the ring
        m.add(halo, "fade", "with", delay=1100, dur=1200)
        m.add(hero, "zoom_fade", "with", delay=1100, dur=1100, scale_from=0.7, level=lvl)
    elif variant == "portal" and p2 is not None:
        m.add(p2, "zoom_fade", "after", dur=2600, scale_from=0.62, level="standard")  # the camera falls into the tunnel
        m.add(halo, "fade", "with", delay=900, dur=1400)
        m.add(hero, "zoom_fade", "with", delay=900, dur=1300, scale_from=0.35, level=lvl)
    elif variant == "globe":
        m.add(globe, "zoom_fade", "after", dur=1800, scale_from=0.9, level="standard")
        m.add(hero, "wheel", "with", delay=500, dur=1600, level=lvl)                   # the orbit draws itself
        for j, (dot, pulse) in enumerate(pops):
            m.add(dot, "zoom_fade", "with", delay=900 + j * 140, dur=500, scale_from=0.2)
            m.add(pulse, "fade", "with", delay=900 + j * 140, dur=300)
            if m.on("standard"):
                rec.plan.add(Effect(pulse.id, "ripple", "with", delay_ms=1400 + j * 380, dur_ms=2400, repeat=-1, ambient=True,
                                    is_text_shape=pulse.is_text_shape))
    elif variant == "type":
        m.add(rule, "wipe", "after", direction="left", dur=900, level=lvl)
        m.add(hero, "fade", "with", delay=300, dur=700, level=lvl)
    elif variant == "horizon":
        m.add(horizon, "split", "after", dur=900, level="standard")                  # the horizon opens from the middle
        m.add(dawn, "fade", "with", delay=300, dur=1600, level="standard")
        m.add(hero, "float_up", "with", delay=350, dur=1900, offset=0.2, level=lvl)   # and the Ring rises over it
    elif variant == "contour":
        m.add(hero, "zoom_fade", "after", dur=1100, scale_from=0.82, level=lvl)
        for k, e in enumerate(contours):
            m.add(e, "wheel", "with", delay=400 + k * 220, dur=1200, level="standard")  # the lines draw outward
            if m.on("standard"):
                rec.plan.add(Effect(e.id, "travel", "with", dur_ms=16000, path=f"M 0 0 L {-0.003 * (k + 1):.3f} "
                                    f"{0.002 * (k + 1):.3f} E", is_text_shape=True, decel=False, ambient=True))
    elif variant == "graphite":
        for i, e in enumerate(bez):
            m.add(e, "wheel", "with" if i else "after", dur=1400, level="standard")
        m.add(hero, "zoom_fade", "with", delay=300, dur=1200, scale_from=0.88, level=lvl)
        m.add(rim, "fade", "with", delay=1200, dur=900, level="standard")
    elif variant == "schematic":
        # drawn the way a draughtsman would: centre lines, construction circle, the part, then its dimension
        m.add(drawing["h"], "wipe", "after", direction="left", dur=700, level="standard")
        m.add(drawing["v"], "wipe", "with", direction="top", delay=150, dur=700, level="standard")
        m.add(drawing["circle"], "wheel", "with", delay=300, dur=1300, level="standard")
        m.add(drawing["ticks"], "fade", "with", delay=1000, dur=500, level="standard")
        m.add(hero, "zoom_fade", "with", delay=700, dur=1000, scale_from=0.9, level=lvl)
        m.add(drawing["dim"], "wipe", "with", direction="left", delay=1300, dur=600, level="standard")
        for e in drawing["ext"]:
            m.add(e, "fade", "with", delay=1300, dur=500, level="standard")
        if m.on("standard"):
            rec.plan.add(Effect(drawing["circle"].id, "spin_slow", "with", dur_ms=36000, turn=360, repeat=-1, ambient=True,
                                decel=False))
    elif terraces:
        # the terraces press up out of the surface from the outside in, the Ring last; then they breathe, a ripple
        # that never stops (Neumorphic v2 #1, slowed and kept small)
        for k, e in enumerate(terraces):
            m.add(e, "zoom_fade", "after" if k == 0 else "with", delay=250 * k, dur=750, scale_from=0.9, level="standard")
        m.add(hero, "zoom_fade", "with" if m.on("standard") else "after", delay=250 * len(terraces), dur=900,
              scale_from=0.8, level=lvl)
        if m.on("standard"):
            for k, e in enumerate(terraces):
                rec.plan.add(Effect(e.id, "breathe", "with", delay_ms=1600 + 250 * k, dur_ms=5200, repeat=-1, ambient=True,
                                    scale_by=1.03, depth=0.0, is_text_shape=False))
    elif variant == "super":
        m.add(hero, "zoom_fade", "after", dur=1400, scale_from=0.86, level=lvl)
        for i, e in enumerate(echo):
            m.add(e, "zoom_fade", "with", delay=200, dur=1400, scale_from=0.8, level="standard")
        if m.on("standard"):
            for k, e in enumerate([hero] + list(echo)):
                rec.plan.add(Effect(e.id, "travel", "with", dur_ms=16000, path=f"M 0 0 L {-0.01 * (k + 1):.3f} 0.008 E",
                                    is_text_shape=True, decel=False, ambient=True))
    else:
        m.add(hero, "zoom_fade", "after", dur=1200 if kind == "title" else 1100, scale_from=0.82 if kind == "title" else 0.9,
              level=lvl)
        for i, e in enumerate(echo):
            m.add(e, "fade", "with", delay=250 + i * 120, dur=1400, level="standard" if kind == "title" else "cinematic")
    m.add(kicker, "fade", "with", delay=300, dur=500, level="subtle")
    if variant == "portal" and m.on("standard"):
        m.add(head, "kinetic_word", "with", delay=1300, dur=600, word_gap_pct=14)
    elif look is not None and look.rise and m.on("standard"):
        m.add(head, "rise_word", "with", delay=250, dur=520, word_gap_pct=14, level="subtle")
    else:
        m.add(head, "float_up", "with" if kind == "title" or m.on("cinematic") else "after", delay=380 if kind == "title" else 300,
              dur=850, level="subtle")
    if look is not None and look.sweep and m.on("standard"):
        light_sweep(c, rec, head.box[:2] + (head.w, head.h), trigger="after", delay=150)
    m.add(sub, "fade", "after", dur=600, level="subtle")
    for i, el in enumerate(pts_els):
        if isinstance(el, tuple):
            m.add(el[0], "wheel", "with", delay=250 + i * 220, dur=500, level="subtle")
            m.add(el[1], "fade", "with", delay=350 + i * 220, dur=450, level="subtle")
        else:
            m.add(el, "fade", "with", delay=100, dur=400, level="subtle")
    if path_stop is not None:
        segs = [e for e in path_live if e.name.startswith("Attack Path")]
        for i, seg in enumerate(segs):
            m.add(seg, "wipe", "with" if i else "after", delay=0 if not i else i * 260, dur=300, direction="left")
        for i, dot in enumerate(e for e in path_live if not e.name.startswith("Attack Path")):
            m.add(dot, "zoom_fade", "with", delay=i * 260, dur=300, scale_from=0.2)
        m.add(path_stop, "zoom_fade", "with", delay=len(segs) * 260 + 120, dur=700, scale_from=0.3)
        for i, el in enumerate(path_dead):
            m.add(el, "fade", "with", delay=len(segs) * 260 + 700 + i * 60, dur=600)
        # then the attack keeps coming and keeps dying at the Ring
        living.animate_halo(m, stop_glow, delay=len(segs) * 260 + 600, period=2600)
        living.packets(c, m, attack, name="Attack Light", color=c.s["risk"], size=0.15, tail=2, speed=2.0, rest=1200,
                       t0=0.6, delay=len(segs) * 260 + 1200)
    m.add(who, "fade", "with", delay=150, dur=600, level="subtle")
    m.add(role, "fade", "with", delay=250, dur=600, level="subtle")
    for i, el in enumerate(cobrand):
        m.add(el, "fade", "with", delay=200 + i * 80, dur=600, level="subtle")
    if kind == "title":
        rec.transition = "fade"
    else:
        rec.transition = "morph" if m.on("standard") else "fade"
        rec.transition_ms = 1700
    return rec


def title(spec: dict, ctx: Ctx):
    return _hero_open(spec, ctx, "title")


def _look_surface(ctx: Ctx, kind: str, default: str) -> str:
    from ..looks import hero_surface
    return hero_surface(ctx.deck.look, kind, ctx.deck.theme) or default


def section(spec: dict, ctx: Ctx):
    variant = ctx.variant("section", spec)
    surface = "green" if variant == "glass" else (spec.get("surface") or _look_surface(ctx, "section", "green"))
    rec = ctx.deck.add("section", "Section Divider" if surface == "green" else "Blank", surface=surface if surface != "green" else None)
    c, m = rec.canvas, Motion(rec, ctx)
    rec.meta["variant"] = variant
    if spec.get("_appendix") == "divider":
        return _section_appendix(spec, ctx, rec, c, m)
    if variant != "ring":
        return _section_alt(spec, ctx, rec, c, m, variant)
    cx, cy, d = HERO_POS["section"]
    track = c.ring(cx, cy, d * 1.3, name="Section Track", thickness=0.018, color=c.s["accent_soft"], alpha=30, role="backdrop")[0]
    hero, _ = _hero_ring(c, "section", echo=False)
    k, n = ctx.section_index, max(ctx.section_count, 1)
    arc = None
    if ctx.section_count:
        start = 270.0
        end = (start + 360.0 * k / n) % 360 if k < n else start - 0.1
        arc = c.arc(cx, cy, d * 1.3 + 0.05, start, end, name="Section Progress", color=c.s["accent"], thickness=0.03)
    num = None if spec.get("number") is False else \
        c.text(L, 1.0, 4.5, 1.75, spec.get("number") or f"{k:02d}", name="Section Number", number=True, size=120,
               font_role="headline_light", color=c.s["accent"], anchor="b", line_spacing=0.9, fit=True, min_size=90,
               max_lines=1, autofit=False)
    head = c.title(spec["headline"], x=L, y=3.0, w=6.7, h=1.6, size=44, min_size=34, max_lines=2,
                   name=f"!!Chapter {k}" if ctx.section_count else "Headline")
    if ctx.section_count:
        ctx.deck.chapter = (k, plain(spec.get("short") or spec["headline"]))
    lead = c.text(L, 3.0 + head.text_h + 0.3, 6.5, 1.0, spec["lead"], name="Section Lead", size=18, min_size=15,
                  color=c.s["text_secondary"], max_lines=3) if spec.get("lead") else None
    m.add(num, "fade", "after", dur=600, level="subtle")
    m.add(head, "float_up", "with", delay=150, dur=700, level="subtle")
    m.add(lead, "fade", "after", dur=500)
    m.add(track, "fade", "with", dur=600)
    m.add(arc, "wheel", "with", delay=200, dur=1100)
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1500
    return rec


def _section_appendix(spec, ctx, rec, c, m):
    """The appendix divider is its index: the chapter number and headline set compactly at the top over the progress
    rule, the lower half left for the directory of pages that compose/appendix.py draws once every page exists."""
    k, n = ctx.section_index, max(ctx.section_count, 1)
    rec.meta["variant"] = "index"
    number = None if spec.get("number") is False else (spec.get("number") or f"{k:02d}")
    name = f"!!Chapter {k}" if ctx.section_count else "Headline"
    eyebrow = c.text(L, 0.75, 6.0, 0.3, f"{number}  /  {n:02d}" if number and ctx.section_count else (number or ""),
                     name="Section Number", size=15, font_role="body_semibold", color=c.accent_text, spacing=2.0,
                     fit=False, autofit=False) if number else None
    hero = c.ring(12.2, 1.0, 0.8, name="!!Ring Hero", color=c.s["ring"], role="ring")[0]
    from .. import textfit
    if textfit.fit(plain(spec["headline"]), "headline", 9.6 * 72, 1.0 * 72, 44, 34, 0.95, max_lines=1).fits:
        head = c.title(spec["headline"], x=L, y=1.2, w=9.6, h=1.0, size=44, min_size=34, max_lines=1, name=name)
    else:                                                          # a long headline takes a second line
        head = c.title(spec["headline"], x=L, y=1.2, w=10.6, h=1.6, size=36, min_size=28, max_lines=2, name=name)
    ly = head.y + head.text_h + 0.18
    lead = c.text(L, ly, 9.8, 0.62, spec["lead"], name="Section Lead", size=16, min_size=13,
                  color=c.s["text_secondary"], max_lines=2) if spec.get("lead") else None
    ry = (lead.y + lead.text_h if lead is not None else ly) + 0.3
    rule = c.line(L, ry, R, ry, name="Section Rule", color=c.s["rule"], width=0.75, role="decor")
    bar = c.shape("rect", L, ry - 0.02, max(0.3, (R - L) * k / n), 0.04, name="Section Progress", role="decor",
                  overlap_ok=True, fill=c.s["accent"]) if ctx.section_count else None
    rec.meta["index_box"] = (L, ry + 0.35, R - L, 6.72 - (ry + 0.35))
    m.add(eyebrow, "fade", "after", dur=500, level="subtle")
    m.add(head, "float_up", "with", delay=100, dur=650, level="subtle")
    m.add(hero, "fade", "with", delay=250, dur=600, level="subtle")
    m.add(lead, "fade", "with", delay=250, dur=500)
    m.add(rule, "wipe", "with", direction="left", delay=150, dur=600)
    m.add(bar, "wipe", "with", direction="left", delay=400, dur=800)
    if ctx.section_count:
        ctx.deck.chapter = (k, plain(spec.get("short") or spec["headline"]))
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1200
    return rec


def _section_alt(spec, ctx, rec, c, m, variant):
    """The other chapter dividers. split: a tile on the left holds the Ring with the chapter number in its hole,
    the headline sits right. type: the headline set large across the frame over a progress rule, the Ring a mark.
    chevrons (on request; Momentum's own): paper chevrons cut from the background fly in - forward motion."""
    k, n = ctx.section_index, max(ctx.section_count, 1)
    number = None if spec.get("number") is False else (spec.get("number") or f"{k:02d}")
    name = f"!!Chapter {k}" if ctx.section_count else "Headline"
    if variant == "chevrons":
        return _section_chevrons(spec, ctx, rec, c, m, k, n, number, name)
    if variant == "glass":
        return _section_glass(spec, ctx, rec, c, m, k, n, number, name)
    if variant == "split":
        tile = c.panel(L, 1.0, 4.6, 5.2, name="Section Tile", radius=0.2)
        cx, cy, d = L + 2.3, 3.6, 3.4
        track = c.ring(cx, cy, d * 1.14, name="Section Track", thickness=0.018, color=c.s["accent_soft"], alpha=30,
                       role="backdrop")[0]
        hero = c.ring(cx, cy, d, name="!!Ring Hero", color=c.s["ring"], role="ring")[0]
        for e in (track, hero):
            e.container = tile.id
        arc = c.arc(cx, cy, d * 1.14 + 0.05, 270.0, (270.0 + 360.0 * k / n) % 360 if k < n else 269.9,
                    name="Section Progress", color=c.s["accent"], thickness=0.03) if ctx.section_count else None
        num = c.text(cx - 0.95, cy - 0.62, 1.9, 1.24, number, name="Section Number", number=True, size=96, min_size=60,
                     font_role="headline_light", color=c.s["accent"], align="ctr", anchor="ctr", line_spacing=0.9,
                     max_lines=1, autofit=False, container=hero.id) if number else None
        head = c.title(spec["headline"], x=5.75, y=1.6, w=6.98, h=2.4, size=46, min_size=34, max_lines=3, name=name)
        lead = c.text(5.75, 1.6 + 2.4 + 0.3, 6.6, 1.3, spec["lead"], name="Section Lead", size=19, min_size=15,
                      color=c.s["text_secondary"], max_lines=3) if spec.get("lead") else None
        m.add(tile, "fade", "after", dur=500, level="subtle")
        m.add(hero, "zoom_fade", "with", delay=100, dur=900, scale_from=0.8, level="subtle")
        m.add(track, "fade", "with", delay=200, dur=600)
        m.add(arc, "wheel", "with", delay=300, dur=1100)
        m.add(num, "fade", "with", delay=400, dur=600, level="subtle")
        m.add(head, "float_up", "with", delay=250, dur=700, level="subtle")
        m.add(lead, "fade", "after", dur=500)
    else:                                                   # type
        eyebrow = c.text(L, 1.15, 6.0, 0.3, f"{number}  /  {n:02d}" if number and ctx.section_count else (number or ""),
                         name="Section Number", size=15, font_role="body_semibold", color=c.accent_text, spacing=2.0,
                         fit=False, autofit=False) if number else None
        hero = c.ring(12.2, 1.3, 0.9, name="!!Ring Hero", color=c.s["ring"], role="ring")[0]
        # the chapter number, drawn in light at a size no slide text uses, standing on the progress rule
        numeral = c.outline_text(8.3, 1.25, R - 8.3, 3.5, number, name="Section Numeral", size=215,
                                 color=c.s["accent"] if c.dark else c.s["brand"], alpha=48 if c.dark else 60,
                                 width_pt=1.6) if number else None
        c.behind_content(numeral)
        head = c.title(spec["headline"], x=L, y=1.75, w=7.6 if numeral is not None else 10.9, h=2.7, size=62, min_size=40,
                       max_lines=3 if numeral is not None else 2, name=name)
        rule = c.line(L, 4.75, R, 4.75, name="Section Rule", color=c.s["rule"], width=0.75, role="decor")
        bar = c.shape("rect", L, 4.73, max(0.3, (R - L) * k / n), 0.04, name="Section Progress", role="decor",
                      overlap_ok=True, fill=c.s["accent"]) if ctx.section_count else None
        lead = c.text(L, 5.05, 8.4, 1.1, spec["lead"], name="Section Lead", size=19, min_size=15,
                      color=c.s["text_secondary"], max_lines=2) if spec.get("lead") else None
        m.add(eyebrow, "fade", "after", dur=500, level="subtle")
        m.add(numeral, "zoom_fade", "with", delay=100, dur=1400, scale_from=0.94)
        if numeral is not None and m.on("standard"):
            # it drifts a fraction while the chapter title is read (the bundle's slow counter-drift on big glyphs)
            rec.plan.add(Effect(numeral.id, "travel", "with", delay_ms=1500, dur_ms=14000, path="M 0 0 L -0.012 0.004 E",
                                is_text_shape=True, decel=False, ambient=True))
        m.add(head, "float_up", "with", delay=150, dur=700, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=300, dur=700)
        m.add(bar, "wipe", "with", direction="left", delay=700, dur=900)
        m.add(hero, "fade", "with", delay=400, dur=700, level="subtle")
        m.add(lead, "fade", "after", dur=500)
    if ctx.section_count:
        ctx.deck.chapter = (k, plain(spec.get("short") or spec["headline"]))
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1500
    return rec


def statement(spec: dict, ctx: Ctx):
    surface = spec.get("surface") or _look_surface(ctx, "statement", ctx.theme)
    rec = ctx.deck.add("statement", "Blank Green" if surface == "green" else "Blank",
                       surface=None if surface in ("green", ctx.theme) else surface)
    c, m = rec.canvas, Motion(rec, ctx)
    bg = spec.get("background")
    ring = spec.get("ring", not bg)
    if bg:
        # embedded motion media: an ambient loop native animation cannot produce (labelled non-editable)
        from pathlib import Path
        from ...core import ASSETS
        p = Path(bg) if Path(bg).exists() else ASSETS / "motion" / f"{bg}.gif"
        if p.exists():
            loop = c.image_cover(p, 0, 0, 13.333, 7.5, name="Motion Background", role="backdrop", overlap_ok=True,
                                 descr="Looping motion background (embedded GIF, non-editable)")
            c.above_atmosphere(loop)
            if not any(e.name == "Footer Logo (slide)" for e in c.elements):
                c.footer_overlay()

            rec.embedded_media.append(p.name)

        else:
            ctx.warnings.append(f"slide {ctx.slide_no}: motion background not found: {bg}")
    variant = rec.meta["variant"] = ctx.variant("statement", spec)
    if variant == "paper" and not bg:
        return _statement_paper(spec, ctx, rec, c, m)
    if variant == "sonar" and not bg:
        return _statement_sonar(spec, ctx, rec, c, m)
    if variant == "frost" and not bg:
        return _statement_frost(spec, ctx, rec, c, m)
    if variant in ("paper", "sonar", "frost"):           # over a motion background the drawn forms step aside
        variant = rec.meta["variant"] = "ring"
    # where the words sit in each variant: (x, w, align); rule adds a lit bar, centered lifts the Ring above the words
    places = {"ring": (L, 10.6 if ring else CW, "l"), "centered": (1.35, 10.63, "ctr"), "rule": (L + 0.5, 9.0, "l")}
    if not spec.get("variant"):
        # a rotated layout must hold the words: a long statement that only fits wide steps to a wider layout
        from .. import textfit
        def _fits(v):
            th_ = 3.3 if (v == "centered" and spec.get("kicker")) else (3.7 if v == "centered" else 3.9)
            return textfit.fit(plain(spec["text"]), "headline", places[v][1] * 72, th_ * 72, 60, 40, 0.95,
                               max_lines=3).fits
        if not _fits(variant):
            variant = rec.meta["variant"] = next((v for v in ("ring", "centered") if _fits(v)), variant)
    tx, tw, align = places[variant]
    bar = None
    if ring and variant == "ring":
        hero, echo = _hero_ring(c, "statement")
    elif ring and variant == "centered":
        hero = c.ring(6.667, 1.3, 0.85, name="!!Ring Hero", color=c.s["ring"], role="ring")[0]
    elif ring:                                              # rule: a tone-on-tone Ring bleeding off the right edge
        hero = c.ring(13.9, 3.75, 7.2, name="!!Ring Hero", color=c.s["ring"], alpha=40, role="ring")[0]
        c.behind_content(hero)
    if variant == "rule":
        bar = c.shape("rect", L, 1.75, 0.08, 3.3, name="Statement Bar", role="decor", overlap_ok=True, fill=c.s["accent"])

    kicker = None
    if spec.get("kicker"):
        ky = 1.95 if variant == "centered" else 1.0
        kicker = c.text(tx, ky, tw, 0.26, spec["kicker"].upper(), name="Kicker", size=12, font_role="body_semibold",
                        color=c.accent_text, spacing=1.6, fit=False, autofit=False, align=align)
    # centered stacks Ring, kicker and words down the middle, so the words start below whatever sits above them
    ty, th = ((2.4, 3.3) if kicker else (1.95, 3.7)) if variant == "centered" else (1.45, 3.9)
    s = c.text(tx, ty, tw, th, spec["text"], name="Statement", role="title", size=spec.get("size", 68 if ctx.mode in ("keynote", "launch") else 60),
               min_size=40, font_role="headline", line_spacing=0.95, anchor="ctr", max_lines=3, align=align)
    att = None
    if spec.get("attribution"):
        y = ty + th / 2 + s.text_h / 2 + 0.35
        att = c.text(tx, y, 8.0 if align == "l" else tw, 0.62, spec["attribution"], name="Attribution", size=15, min_size=13,
                     color=c.s["text_secondary"], max_lines=2, line_spacing=1.2, align=align)
    m.add(bar, "wipe", "after", direction="top", dur=600)
    m.add(kicker, "fade", "after" if bar is None else "with", dur=400, level="subtle")
    look = ctx.deck.look
    if m.on("standard") and look is not None and look.sweep and len(plain(spec["text"]).split()) <= 6:
        m.add(s, "kinetic_letter", "after" if not kicker else "with", delay=150, dur=420, word_gap_pct=6)  # keynote punch
    elif m.on("standard") and look is not None and look.rise:
        m.add(s, "rise_word", "after" if not kicker else "with", delay=150, dur=520, word_gap_pct=15)   # Robin-Video rise
    elif m.on("standard"):
        m.add(s, "kinetic_word", "after" if not kicker else "with", delay=150, dur=550, word_gap_pct=16)
    else:
        m.add(s, "fade", "after", dur=700, level="subtle")
    m.add(att, "fade", "after", dur=500)
    if look is not None and look.sweep and m.on("standard"):
        tb = (tx, ty + th / 2 - s.text_h / 2, s.w, s.text_h)
        light_sweep(c, rec, tb, trigger="after", delay=100)
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1600
    return rec


def _statement_frost(spec, ctx, rec, c, m):
    """The words run under a band of frosted glass (Glassmorphism #2, g4 G7): the statement set large, and a glass
    band across the lower part of its last line - the letters it covers show through it blurred, the rest stay sharp,
    and the attribution sits on the glass. The whole statement stays live text; the blurred picture carries the
    covered words as its description. Once per deck."""
    from .. import frost, textfit
    words = spec["text"]
    tw = CW
    # set as one paragraph per line (textfit over-measures display sizes, so each line fits), so PowerPoint breaks
    # exactly where the blurred letters under the glass were drawn
    fit = textfit.fit(plain(words), "headline", tw * 72, 3.0 * 72, spec.get("size", 96), 56, 0.95, max_lines=2)
    # even lines, so the glass crosses a full last line ("Securing it / shouldn't be hard", not "... / be hard")
    size, lines = fit.pt, textfit.balanced_lines(plain(words), "headline", fit.pt, tw * 72)
    marked, on, k = [], False, 0
    for line in lines:
        out = "*" if on else ""
        n_ = 0
        while n_ < len(line) and k < len(words):
            ch = words[k]
            k += 1
            if ch == "*":
                on = not on
                out += "*"
                continue
            out += ch
            n_ += 1
        while k < len(words) and words[k] == " ":          # the break's own space
            k += 1
        marked.append(out.rstrip() + ("*" if on else ""))
    pitch = textfit.line_height_pt("headline", size, 0.95) / 72
    th = textfit.text_height_pt(len(lines), "headline", size, 0.95) / 72
    ty = 3.55 - th / 2 - (0.35 if spec.get("attribution") else 0.05)     # the slim strip needs less room below
    kicker = c.text(L, ty - 0.55, tw, 0.26, spec["kicker"].upper(), name="Kicker", size=12, font_role="body_semibold",
                    color=c.accent_text, spacing=1.6, fit=False, autofit=False) if spec.get("kicker") else None
    st = c.text(L, ty, tw, th + 0.12, marked if len(marked) > 1 else words, name="Statement", role="title", size=size,
                min_size=size, font_role="headline", line_spacing=0.95, anchor="t", max_lines=2, autofit=False)
    st.meta["under_glass"] = True              # the band crossing its last line is the design, not a stray line
    last_top = ty + (len(lines) - 1) * pitch
    # deep enough to carry the attribution; without one, a slim strip just past the covered letters' descenders
    band = (0.0, last_top + pitch * 0.5, 13.333, 1.45 if spec.get("attribution") else round(pitch * 0.5 + 0.3, 2))
    accent = c.s["accent"] if c.dark else c.s["brand"]
    covered = lines[-1]
    img = frost.words_under_glass(c, words, L, ty, size, pitch, lines, c.s["text"], accent, band)
    pic = c.picture(img, *band, name="Frost Band", role="decor", overlap_ok=True,
                    descr=f"Frosted glass over the words: {covered}")
    fill, rim, _ = fx.glass("FFFFFF", 1.5 if c.dark else 3.0)
    tint = c.shape("rect", *band, name="Frost Band Glass", role="decor", overlap_ok=True, fill_raw=fill,
                   line_raw=rim if c.dark else c.line_xml(c.s["brand"], 0.75, alpha=40),
                   effects_raw=fx.effects(fx.shadow("lg", "000000" if c.dark else "002C28")))
    att = c.text(L, band[1] + band[3] - 0.62, 8.5, 0.42, spec["attribution"], name="Attribution", size=16, min_size=13,
                 color=c.s["text"], max_lines=1) if spec.get("attribution") else None
    m.add(kicker, "fade", "after", dur=400, level="subtle")
    if m.on("standard"):
        m.add(st, "rise_word", "after" if not kicker else "with", delay=150, dur=520, word_gap_pct=15)
    else:
        m.add(st, "fade", "after", dur=700, level="subtle")
    m.add(pic, "wipe", "after", dur=900, direction="left", level="subtle")
    m.add(tint, "wipe", "with", dur=900, direction="left", level="subtle")
    m.add(att, "fade", "with", delay=700, dur=500)
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1600
    return rec


def _statement_sonar(spec, ctx, rec, c, m):
    """The words, and a signal going out (Neumorphic v1 PPT #9, g8 idea 6): broken concentric arcs radiate left from a
    lit point at the right edge - detection, visibility, the engine listening. The arcs appear outward and a ripple
    runs through them every seven seconds. For a statement about seeing or catching something; once per deck."""
    import zlib
    tx, tw = L, 7.4
    ox, oy = 12.35, 3.95
    arcs = living.sonar(c, m, ox, oy, name="Sonar", facing=180, r0=0.42, step=0.29, count=12, delay=900,
                        seed=zlib.crc32(plain(spec["text"]).encode()))
    c.behind_content(*arcs)
    lit = c.s["accent"] if c.dark else c.s["brand"]
    core = c.shape("ellipse", ox - 0.11, oy - 0.11, 0.22, 0.22, name="Sonar Source", role="decor", overlap_ok=True,
                   fill_raw=fx.radial([(lit, 0, None), (lit, 100, 75)]), line_raw="<a:ln><a:noFill/></a:ln>",
                   effects_raw=fx.effects(fx.glow(lit, 8, 45)) if c.dark else "")
    kicker = c.text(tx, 1.0, tw, 0.26, spec["kicker"].upper(), name="Kicker", size=12, font_role="body_semibold",
                    color=c.accent_text, spacing=1.6, fit=False, autofit=False) if spec.get("kicker") else None
    st = c.text(tx, 1.45, tw, 3.9, spec["text"], name="Statement", role="title", size=spec.get("size", 56), min_size=36,
                font_role="headline", line_spacing=0.95, anchor="ctr", max_lines=4)
    att = c.text(tx, 1.45 + 3.9 / 2 + st.text_h / 2 + 0.35, tw, 0.62, spec["attribution"], name="Attribution", size=15,
                 min_size=13, color=c.s["text_secondary"], max_lines=2, line_spacing=1.2) if spec.get("attribution") else None
    m.add(kicker, "fade", "after", dur=400, level="subtle")
    if m.on("standard"):
        m.add(st, "kinetic_word", "after" if not kicker else "with", delay=150, dur=550, word_gap_pct=16)
    else:
        m.add(st, "fade", "after", dur=700, level="subtle")
    m.add(core, "zoom_fade", "with", delay=700, dur=400, scale_from=0.3, level="subtle")
    living.halo(c, m, core, delay=1100)
    m.add(att, "fade", "after", dur=500)
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1600
    return rec


PAPER_PLATE = {"green": "aurora-green.jpg", "light": "aurora-light.jpg"}   # everything else: the dark aurora


ORBS = [  # (cx, cy, d, colour, stops) - light orbs in Highlight Green and Cato Green, deep orbs in Forest and Dark Pine
    (10.9, 2.0, 3.6, "00FFCC", [(0, 0.55), (0.45, 0.22), (1.0, 0)]),
    (7.9, 5.1, 2.6, "128461", [(0, 0.85), (0.5, 0.35), (1.0, 0)]),
    (3.7, 6.75, 3.4, "002C28", [(0, 0.75), (0.55, 0.35), (1.0, 0)]),    # clear of the footer logo
    (12.6, 6.4, 2.4, "006F53", [(0, 0.7), (0.5, 0.3), (1.0, 0)]),
]


def _section_glass(spec, ctx, rec, c, m, k, n, number, name):
    """Glass on green (Glassmorphism 02, g4 G2): the chapter on a pane of glass over the green hero gradient, light
    orbs in Highlight Green and Cato Green and deep ones in Forest and Dark Pine behind it. The pane is real frost -
    the orbs it covers show through it blurred - lit from the top left, its shadow tinted Dark Pine. A small sharp orb
    sits in front for depth; the orbs breathe; the chapter dots count the way through the deck."""
    from .. import frost
    orbs = []
    for i, (ox, oy, d, col, stops) in enumerate(ORBS):
        el = c.shape("ellipse", ox - d / 2, oy - d / 2, d, d, name=f"Orb {i + 1}", role="backdrop", overlap_ok=True,
                     fill_raw=fx.radial([(col, int(p * 100), int(a * 100)) for p, a in stops]),
                     line_raw="<a:ln><a:noFill/></a:ln>")
        el.meta["orb"] = (col, stops)
        orbs.append(el)
    px, py, pw, ph = L, 1.45, 7.6, 4.55
    fill, rim, _ = fx.glass("FFFFFF", 1.75)
    pane = c.shape("roundRect", px, py, pw, ph, name="Chapter Glass", role="panel", adj={"adj": 6000}, fill_raw=fill,
                   line_raw=rim, effects_raw=fx.effects(fx.shadow("xl", "002C28")))
    pane.fill = mix(c.bg_hex, "FFFFFF", 0.14)
    pane = frost.wrap(c, pane, {"adj": 6000})
    num = c.text(px + 0.55, py + 0.4, 3.0, 1.4, number, name="Section Number", number=True, size=96, min_size=72,
                 font_role="headline_light", color="FFFFFF", anchor="b", line_spacing=0.9, max_lines=1, autofit=False,
                 container=pane.id) if number else None
    head = c.title(spec["headline"], x=px + 0.55, y=py + 1.95, w=pw - 1.1, h=1.5, size=40, min_size=30, max_lines=2,
                   name=name)
    head.container = pane.id
    c.to_front(head)                                  # the layout's title placeholder starts behind the glass
    if ctx.section_count:
        ctx.deck.chapter = (k, plain(spec.get("short") or spec["headline"]))
    from .. import textfit
    lh = textfit.measure(plain(spec.get("lead") or ""), "body", 17, (pw - 1.1) * 72, 1.15).height_pt / 72 + 0.06
    lead = c.text(px + 0.55, py + ph - 0.55 - lh, pw - 1.1, lh, spec["lead"], name="Section Lead", size=17,
                  min_size=14, color="FFFFFF", max_lines=2, container=pane.id) if spec.get("lead") else None
    dots = []
    for j in range(n if ctx.section_count else 0):
        on = j + 1 == k
        dd = 0.16 if on else 0.11
        dots.append(c.shape("ellipse", px + 0.6 + j * 0.34 - dd / 2, py + ph - 0.28 - dd / 2, dd, dd,
                            name=f"Chapter Dot {j + 1}", role="decor", overlap_ok=True,
                            fill_raw=fx.radial([("00FFCC" if on else "FFFFFF", 0, None if on else 55),
                                                ("00FFCC" if on else "FFFFFF", 100, 85 if on else 40)])))
    front = c.shape("ellipse", px + pw - 0.55, py - 0.4, 0.9, 0.9, name="Front Orb", role="decor", overlap_ok=True,
                    fill_raw=fx.radial([("00FFCC", 0, 95), ("00FFCC", 70, 80), ("128461", 100, 70)], cx=38, cy=32),
                    line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=fx.effects(fx.glow("00FFCC", 10, 30)))
    for i, o in enumerate(orbs):
        m.add(o, "fade", "after" if i == 0 else "with", delay=150 * i, dur=1100, level="subtle")
    m.add(pane, "float_up", "with", delay=400, dur=900, level="subtle")
    m.add(num, "fade", "with", delay=800, dur=600, level="subtle")
    m.add(head, "float_up", "with", delay=950, dur=700, level="subtle")
    m.add(lead, "fade", "with", delay=1200, dur=500)
    for j, dt in enumerate(dots):
        m.add(dt, "zoom_fade", "with", delay=1300 + 80 * j, dur=250, scale_from=0.3)
    m.add(front, "zoom_fade", "with", delay=1100, dur=600, scale_from=0.4, level="subtle")
    if not living.calm(c):
        for i, o in enumerate(orbs + [front]):
            m.add(o, "breathe", "with", delay=1800 + 300 * i, dur=int(6200 * living.MISMATCH[i % 7]), repeat=-1,
                  ambient=True, scale_by=1.06, depth=0.25, level="subtle")
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1500
    return rec


def _section_chevrons(spec, ctx, rec, c, m, k, n, number, name):
    """A chapter divider of paper chevrons cut from the slide's background (Parallax s12): four layers with chevron
    edges, nested and left-anchored, fly in from the left nearest first, then breathe on a scale ramp. The chapter's
    words sit on the nearest layer."""
    from ..glyphs import Pen
    W, H = 13.333, 7.5
    base = _paper_stage(c, rec)
    dep = 0.12 * W
    layers = []
    for j, frac in enumerate((0.97, 0.79, 0.61, 0.43)):           # the widest lowest, the nearest on top
        w = frac * W
        pen = Pen().poly([(0, 0), (w, 0), (w + dep, H / 2), (w, H), (0, H)])
        layers.append(c.paper(pen, name=f"Chevron {4 - j}", shadow_deg=0, blur=60, dist=14, strength=0.55))
    c.behind_content(base, *layers)
    num = c.text(L, 1.0, 4.5, 1.75, number, name="Section Number", number=True, size=120, font_role="headline_light",
                 color=c.s["accent"], anchor="b", line_spacing=0.9, fit=True, min_size=90, max_lines=1,
                 autofit=False) if number else None
    head = c.title(spec["headline"], x=L, y=3.0, w=4.9, h=2.1, size=44, min_size=30, max_lines=3, name=name)
    lead = c.text(L, 3.0 + head.text_h + 0.3, 4.9, 1.0, spec["lead"], name="Section Lead", size=17, min_size=14,
                  color=c.s["text_secondary"], max_lines=3) if spec.get("lead") else None
    if m.on("standard"):
        # nearest first: each layer glides in from the left a beat after the one above it, then all breathe, the
        # nearest the most (the bundle's scale ramp, kept small)
        for i, el in enumerate(reversed(layers)):
            m.add(el, "glide", "after" if i == 0 else "with", delay=110 * i, dur=1400, dx=-0.45, level="standard")
        for i, el in enumerate(reversed(layers)):
            rec.plan.add(Effect(el.id, "breathe", "with", delay_ms=1600, dur_ms=8000 + 900 * i, repeat=-1, ambient=True,
                                scale_by=1.06 - 0.012 * i, depth=0.0, is_text_shape=True))
        m.add(num, "fade", "with", delay=700, dur=600, level="subtle")
        m.add(head, "float_up", "with", delay=850, dur=700, level="subtle")
    else:
        m.add(num, "fade", "after", dur=600, level="subtle")
        m.add(head, "float_up", "with", delay=150, dur=700, level="subtle")
    m.add(lead, "fade", "after", dur=500)
    if ctx.section_count:
        ctx.deck.chapter = (k, plain(spec.get("short") or spec["headline"]))
    rec.transition = "push_left" if m.on("standard") else "fade"
    rec.transition_ms = 900
    return rec


def _paper_stage(c, rec):
    """Ready a slide for paper layers: the look's atmosphere would sit between the paper and the background and give
    the cuts away, so this slide's atmosphere becomes its background image; a full-slide base layer goes at the back
    and the footer is redrawn above the paper. Returns the base layer."""
    from ..glyphs import Pen
    gone = {e.id for e in list(c.elements) if e.name.startswith(("Atmosphere", "!!Ambient"))}
    for e in [e for e in c.elements if e.id in gone]:
        c.remove(e)
    rec.plan.effects = [e for e in rec.plan.effects if e.spid not in gone]
    c.image_background(PLATES / PAPER_PLATE.get(c.surface_name, "aurora-dark-2.jpg"))
    base = c.paper(Pen().poly([(0, 0), (13.333, 0), (13.333, 7.5), (0, 7.5)]), name="Paper Base")
    c.send_to_back(base)
    if not any(e.name == "Footer Logo (slide)" for e in c.elements):
        c.footer_overlay()                       # the paper covers the layout's own footer art: redraw it above
    return base


def _statement_paper(spec: dict, ctx: Ctx, rec, c, m):
    """The statement over paper layers cut from the slide's own background (Parallax s1, the bundle's strongest motion
    idea): at rest the cuts show only as soft shadows; in the show the layers slide apart once and keep breathing, each
    carrying its slice of the image, so the background opens in depth behind the words. The words sit on top, so a
    printed page or a static render always reads."""
    from ..glyphs import Pen
    W, H = 13.333, 7.5
    base = _paper_stage(c, rec)
    layers = []
    # three nested slanted layers from each side, the larger lower in the stack (their seams fan like dealt cards)
    for side, cuts in (("left", ((0.43, 0.35), (0.33, 0.24), (0.22, 0.13))), ("right", ((0.42, 0.50), (0.31, 0.40), (0.20, 0.29)))):
        for k, (top, bot) in enumerate(cuts):
            if side == "left":
                pen = Pen().poly([(0, 0), (W * top, 0), (W * bot, H), (0, H)])
                travel, shadow = -(0.20 + 0.06 * (2 - k)), 0
            else:
                pen = Pen().poly([(W, 0), (W * (1 - top), 0), (W * (1 - bot), H), (W, H)])
                travel, shadow = 0.22 + 0.07 * (2 - k), 180
            layers.append((c.paper(pen, name=f"Paper {side.title()} {k + 1}", shadow_deg=shadow), travel, k))
    c.behind_content(base, *[e for e, _, _ in layers])
    kicker = c.text(1.35, 1.95, 10.63, 0.26, spec["kicker"].upper(), name="Kicker", size=12, font_role="body_semibold",
                    color=c.accent_text, spacing=1.6, fit=False, autofit=False, align="ctr") if spec.get("kicker") else None
    ty, th = (2.4, 3.3) if kicker else (2.0, 3.6)
    s = c.text(1.35, ty, 10.63, th, spec["text"], name="Statement", role="title",
               size=spec.get("size", 68 if ctx.mode in ("keynote", "launch") else 60), min_size=40, font_role="headline",
               line_spacing=0.95, anchor="ctr", max_lines=3, align="ctr")
    att = c.text(1.35, ty + th / 2 + s.text_h / 2 + 0.35, 10.63, 0.62, spec["attribution"], name="Attribution", size=15,
                 min_size=13, color=c.s["text_secondary"], max_lines=2, line_spacing=1.2, align="ctr") \
        if spec.get("attribution") else None
    if m.on("standard"):
        # the layers part once (2.2 s, eased), the nearest travelling furthest, then breathe at mismatched periods
        for i, (el, travel, k) in enumerate(layers):
            rec.plan.add(Effect(el.id, "travel", "after" if i == 0 else "with", delay_ms=60 * k, dur_ms=2200,
                                path=f"M 0 0 L {travel:.3f} 0 E", is_text_shape=True, decel=True))
        for i, (el, travel, k) in enumerate(layers):
            rec.plan.add(Effect(el.id, "breathe", "with", delay_ms=2300, dur_ms=9000 + 1100 * i, repeat=-1, ambient=True,
                                scale_by=1.06 + 0.02 * k, depth=0.0, is_text_shape=True))
        rec.plan.add(Effect(base.id, "breathe", "with", delay_ms=2300, dur_ms=12500, repeat=-1, ambient=True,
                            scale_by=1.03, depth=0.0, is_text_shape=True))
        m.add(kicker, "fade", "with", delay=200, dur=500)
        m.add(s, "zoom_fade", "with", delay=300, dur=1600, scale_from=0.9, level="subtle")
    else:
        m.add(kicker, "fade", "after", dur=400, level="subtle")
        m.add(s, "fade", "after" if kicker is None else "with", dur=700, level="subtle")
    m.add(att, "fade", "after", dur=500)
    rec.transition = "fade"
    rec.transition_ms = 900
    return rec


def _percent(value) -> float | None:
    import re
    mt = re.match(r"^\D{0,2}?(\d+(?:\.\d+)?)\s*%$", str(value).strip())
    return float(mt.group(1)) if mt else None


def _gauge(spec, ctx, rec, c, m, kicker, head, pct):
    """Robin-Video's stat scene: the number inside a Ring whose Highlight Green arc draws to the value."""
    top = 2.05 if head else 1.3
    d = 4.1
    cx, cy = L + d / 2 + 0.05, top + 0.12 + d / 2
    track = c.ring(cx, cy, d, name="Gauge Track", color=c.s["brand"], alpha=35, thickness=0.09, role="decor")[0]
    end = 270 + 3.6 * min(pct, 99.9)
    arc = c.arc(cx, cy, d, 270, end % 360, name="Gauge Arc", color=c.s["accent"], thickness=0.09)
    val = c.text(cx - d * 0.39, cy - 0.8, d * 0.78, 1.6, spec["value"], name="Hero Number", role="title", number=True,
                 size=spec.get("size", 88), min_size=44, font_role="headline", color=c.s["accent"], align="ctr", anchor="ctr",
                 line_spacing=0.9, max_lines=1, autofit=False, container=track.id)
    x = L + d + 0.75
    label = c.text(x, top + 0.55, R - x, 1.6, spec["label"], name="Number Label", size=28, min_size=20, font_role="headline",
                   max_lines=3, line_spacing=1.08)
    ctx_txt = c.text(x, top + 0.55 + label.text_h + 0.3, R - x, 1.7, spec["context"], name="Context", size=17, min_size=13,
                     color=c.s["text_secondary"], line_spacing=1.25) if spec.get("context") else None
    src = source_line(rec, spec.get("source"))
    frame_motion(m, kicker, head)
    m.add(track, "fade", "after", dur=500)
    m.add(arc, "wheel", "with", delay=150, dur=1500, level="subtle")
    m.add(val, "zoom_fade", "with", delay=250, dur=900, scale_from=0.8, level="subtle")
    m.add(label, "rise_word" if m.on("standard") else "fade", "with", delay=600, dur=450, word_gap_pct=10, level="subtle")
    m.add(ctx_txt, "fade", "after", dur=500)
    m.add(src, "fade", "with", delay=200, dur=400)
    return rec


def big_number(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("big_number", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    look = ctx.deck.look
    pct = _percent(spec["value"])
    if pct is not None and spec.get("gauge", look is not None and look.name == "pulse"):
        return _gauge(spec, ctx, rec, c, m, kicker, head, pct)
    variant = rec.meta["variant"] = ctx.variant("big_number", spec)
    if variant == "slice" and not (pct is not None and 0 < pct < 100):
        if spec.get("variant") == "slice":
            ctx.warnings.append(f"slide {ctx.slide_no}: big_number slice needs a percentage between 0 and 100 - "
                                "set as the split layout")
        variant = rec.meta["variant"] = "split"        # a look's preferred slice quietly keeps the original here
    if variant != "split":
        return _big_number_alt(spec, ctx, rec, c, m, kicker, head, variant)
    top = 2.05 if head else 1.3
    val = c.text(L, top, 6.7, 2.55, spec["value"], name="Hero Number", role="title", number=True, size=spec.get("size", 150), min_size=84,
                 font_role="headline", color=c.s["accent"], anchor="b", line_spacing=0.9, max_lines=1, autofit=False)
    label = c.text(L, top + 2.7, 6.3, 0.95, spec["label"], name="Number Label", size=20, min_size=16, font_role="body_semibold",
                   max_lines=2)
    rule = c.line(7.35, top + 0.35, 7.35, top + 3.55, name="Divider", color=c.s["rule"], width=1)
    ctx_txt = c.text(7.75, top + 0.35, 4.95, 3.2, spec.get("context", ""), name="Context", size=18, min_size=14,
                     color=c.s["text_secondary"], line_spacing=1.2) if spec.get("context") else None
    src = source_line(rec, spec.get("source"))
    frame_motion(m, kicker, head)
    m.add(val, "zoom_fade", "after", dur=900, scale_from=0.85, level="subtle")
    m.add(label, "fade", "with", delay=350, dur=500, level="subtle")
    m.add(rule, "wipe", "after", direction="top", dur=500)
    m.add(ctx_txt, "fade", "with", delay=150, dur=600)
    m.add(src, "fade", "with", delay=300, dur=400)
    if look is not None and look.sweep and m.on("standard"):
        light_sweep(c, rec, (L, top + 2.55 - val.text_h, 6.7, val.text_h), trigger="after", delay=0)
    return rec



def _big_number_alt(spec, ctx, rec, c, m, kicker, head, variant):
    """hero: one huge number centred with its label beneath and the context under a short rule.
    stacked: the number and its label on one line, the context in a measure below a full-width rule."""
    top = 2.05 if head else 1.3
    look = ctx.deck.look
    if variant == "terraces":
        return _big_number_terraces(spec, ctx, rec, c, m, kicker, head)
    if variant == "slice":
        pct = _percent(spec["value"])
        if pct is not None and 0 < pct < 100:
            return _big_number_slice(spec, ctx, rec, c, m, kicker, head, pct)
        ctx.warnings.append(f"slide {ctx.slide_no}: big_number slice needs a percentage between 0 and 100 - set as hero")
        variant = rec.meta["variant"] = "hero"
    if variant == "hero":
        # the number takes what the label and the context leave above the source line (a long context - a
        # Portuguese deck's three lines - pushed it into the source at the fixed 2.7in)
        from .. import textfit
        lab_h = min(0.95, textfit.measure(plain(spec["label"]), "body_semibold", 22, 8.93 * 72, 1.0).height_pt / 72)
        ctx_h = min(1.1, textfit.measure(plain(spec["context"]), "body", 16, 8.13 * 72, 1.2).height_pt / 72) \
            if spec.get("context") else 0
        val_h = max(1.6, min(2.7, SRC_Y - 0.12 - top - 0.15 - lab_h - (0.45 + ctx_h if ctx_h else 0)))
        val = c.text(L, top, CW, val_h, spec["value"], name="Hero Number", role="title", number=True,
                     size=spec.get("size", round(170 * min(1.0, val_h / 2.7))), min_size=96, font_role="headline",
                     color=c.s["accent"], align="ctr", anchor="b", line_spacing=0.9, max_lines=1, autofit=False)
        ly = top + val_h + 0.15
        label = c.text(2.2, ly, 8.93, 0.95, spec["label"], name="Number Label", size=22, min_size=16,
                       font_role="body_semibold", align="ctr", max_lines=2)
        rule = c.line(6.667 - 0.6, ly + label.text_h + 0.25, 6.667 + 0.6, ly + label.text_h + 0.25,
                      name="Divider", color=c.s["accent"], width=1.25)
        cy_ = ly + label.text_h + 0.45
        ctx_txt = c.text(2.6, cy_, 8.13, max(0.3, min(1.1, SRC_Y - 0.08 - cy_)), spec["context"], name="Context",
                         size=16, min_size=13, color=c.s["text_secondary"], align="ctr", line_spacing=1.2,
                         max_lines=3) if spec.get("context") else None
        rule_dir = "left"
    else:                                                   # stacked
        val = c.text(L, top, 6.2, 2.4, spec["value"], name="Hero Number", role="title", number=True, size=spec.get("size", 140),
                     min_size=84, font_role="headline", color=c.s["accent"], anchor="b", line_spacing=0.9, max_lines=1,
                     autofit=False)
        label = c.text(L + 6.45, top + 0.9, R - L - 6.45, 1.5, spec["label"], name="Number Label", size=26, min_size=18,
                       font_role="headline", anchor="b", max_lines=3, line_spacing=1.08)
        rule = c.line(L, top + 2.65, R, top + 2.65, name="Divider", color=c.s["rule"], width=0.75)
        ctx_txt = c.text(L, top + 2.95, 8.6, 1.2, spec["context"], name="Context", size=17, min_size=13,
                         color=c.s["text_secondary"], line_spacing=1.25, max_lines=3) if spec.get("context") else None
        rule_dir = "left"
    src = source_line(rec, spec.get("source"))
    frame_motion(m, kicker, head)
    m.add(val, "zoom_fade", "after", dur=900, scale_from=0.85, level="subtle")
    m.add(label, "fade", "with", delay=350, dur=500, level="subtle")
    m.add(rule, "wipe", "after", direction=rule_dir, dur=500)
    m.add(ctx_txt, "fade", "with", delay=150, dur=600)
    m.add(src, "fade", "with", delay=300, dur=400)
    if look is not None and look.sweep and m.on("standard"):
        light_sweep(c, rec, (val.x, top + (2.7 if variant == "hero" else 2.4) - val.text_h, val.w, val.text_h),
                    trigger="after", delay=0)
    return rec


def _big_number_slice(spec, ctx, rec, c, m, kicker, head, pct):
    """A share lifted out of the whole (Glass #35, g4 G6): a lit disc for the whole, the share cut from it and pulled
    out along its bisector as a glass wedge - the slice's own colour blurred inside it over the slide's background,
    a top-left tint and a lit rim - with its number beside it on a leader. A flat disc, no extrusion."""
    from ..glyphs import Pen, glyph
    top = (head.y + head.text_h + 0.35) if head is not None else 1.3
    D = min(4.3, 6.3 - top)
    r = D / 2
    cx, cy = L + 0.25 + r, top + r + max(0.0, (6.3 - top - D) / 2)
    a0 = -math.pi / 2
    a1 = a0 + 2 * math.pi * pct / 100
    ab = (a0 + a1) / 2
    lift = 0.3
    ox, oy = lift * math.cos(ab), lift * math.sin(ab)

    def sector(t0, t1, dx=0.0, dy=0.0):
        k = max(2, int(abs(t1 - t0) / (2 * math.pi) * 96))
        return [(cx + dx, cy + dy)] + [(cx + dx + r * math.cos(t0 + (t1 - t0) * j / k),
                                       cy + dy + r * math.sin(t0 + (t1 - t0) * j / k)) for j in range(k + 1)]
    rest_col, lit = "006F53", "00FFCC"
    rest_fill = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0">{fx.tint(rest_col, 80, 20)}</a:gs>'
                 f'<a:gs pos="60000">{fx.tint(rest_col)}</a:gs><a:gs pos="100000">{fx.tint(rest_col, 70)}</a:gs></a:gsLst>'
                 f'<a:path path="circle"><a:fillToRect l="35000" t="30000" r="65000" b="70000"/></a:path>'
                 f'<a:tileRect/></a:gradFill>')
    rest = glyph(c, Pen().poly(sector(a1, a0 + 2 * math.pi)), name="Whole", color=rest_col, role="diagram", cut=None,
                 lift=False, fill_raw=rest_fill, line_raw=fx.rim_line(c.dark, 0.75),
                 effects_raw=fx.effects(fx.shadow("lg", "000000" if c.dark else "002C28")))
    wedge = sector(a0, a1, ox, oy)
    ground = c.paper(Pen().poly(wedge), name="Slice Ground", role="decor", shadow_deg=None if c.dark else 45, blur=24,
                     dist=10)
    xs, ys = [q[0] for q in wedge], [q[1] for q in wedge]
    twin = glyph(c, Pen().poly(wedge), name="Slice Twin", color=lit, role="decor", cut=None, lift=False,
                 fill_raw=fx.radial([(lit, 0, 70 if c.dark else 55), (lit, 100, 40 if c.dark else 30)], cx=50, cy=50),
                 line_raw="<a:ln><a:noFill/></a:ln>",
                 effects_raw=fx.effects(fx.soft_edge(min(18, max(8, 0.08 * min(max(xs) - min(xs), max(ys) - min(ys)) * 72)))))
    gfill, gline, _ = fx.glass("FFFFFF", 1.6 if c.dark else 3.0)
    glass = glyph(c, Pen().poly(wedge), name="Slice", color="FFFFFF", role="panel", cut=None, lift=False, fill_raw=gfill,
                  line_raw=gline if c.dark else c.line_xml(c.s["brand"], 1.0, alpha=60),
                  effects_raw=fx.effects(fx.glow(lit, 6, 30)) if c.dark else "")
    glass.fill = mix(c.bg_hex, lit, 0.5)
    # the number beside the slice, on a leader from the middle of its arc
    x = L + D + 1.05
    val = c.text(x, cy - 1.75, R - x, 1.45, spec["value"], name="Hero Number", role="title", number=True,
                 size=spec.get("size", 96), min_size=56, font_role="headline", color=c.s["accent"], anchor="b",
                 line_spacing=0.9, max_lines=1, autofit=False)
    leader = None
    if math.cos(ab) > 0.15:
        mx, my = cx + ox + (r + 0.12) * math.cos(ab), cy + oy + (r + 0.12) * math.sin(ab)
        leader = c.line(mx, my, x - 0.15, cy - 1.75 + 1.45 * 0.62, name="Slice Leader", color=c.s["accent"], width=0.75,
                        alpha=70, role="decor")
    label = c.text(x, cy - 0.2, R - x, 0.95, spec["label"], name="Number Label", size=24, min_size=16,
                   font_role="headline", max_lines=2, line_spacing=1.08)
    rule = c.shape("rect", x, cy - 0.2 + label.text_h + 0.25, 0.9, 0.04, name="Divider", role="decor", overlap_ok=True,
                   fill_raw=fx.linear([(c.s["accent"], 0, None), (c.s["brand"], 100, None)], 0),
                   line_raw="<a:ln><a:noFill/></a:ln>")
    ctx_txt = c.text(x, rule.y + 0.3, R - x, 1.4, spec["context"], name="Context", size=16, min_size=13,
                     color=c.s["text_secondary"], line_spacing=1.25, max_lines=4) if spec.get("context") else None
    src = source_line(rec, spec.get("source"))
    frame_motion(m, kicker, head)
    m.add(rest, "zoom_fade", "after", dur=800, scale_from=0.9, level="subtle")
    # the slice comes out of the whole: every layer of the glass starts in place and glides out together
    calm = living.calm(c)
    for e in (ground, twin, glass):
        m.add(e, "glide", "with", delay=700, dur=900, dx=-ox / 13.333, dy=-oy / 7.5, bounce=0 if calm else 30,
              level="subtle")
    m.add(leader, "wipe", "with", delay=1400, dur=400, direction="left")
    m.add(val, "zoom_fade", "with", delay=1450, dur=800, scale_from=0.8, level="subtle")
    m.add(label, "fade", "with", delay=1700, dur=500, level="subtle")
    m.add(rule, "wipe", "with", delay=1800, direction="left", dur=500)
    m.add(ctx_txt, "fade", "with", delay=1900, dur=600)
    m.add(src, "fade", "with", delay=2000, dur=400)
    living.packets(c, m, living.circle(cx, cy, r + 0.16), name="Whole Light", size=0.09, tail=2, speed=1.4, rest=1600,
                   delay=2400)
    return rec


def _big_number_terraces(spec, ctx, rec, c, m, kicker, head):
    """The number at the centre of ripple terraces (Neumorphic v1 #17, v2 #1): five rings, each 0.84 of the one
    outside it, raised out of the surface in Relief and drawn as faint lit bands elsewhere; they rise from the
    outside in and then breathe at mismatched periods. Label and context sit to the right."""
    top = (head.y + head.text_h + 0.3) if head is not None else 1.3
    D = min(5.0, 6.35 - top)
    cx, cy = L + D / 2, top + D / 2 + max(0.0, (6.35 - top - D) / 2)
    rings, d = [], D
    for k in range(5):
        if c.relief:
            rings.append(c.raised("ellipse", cx - d / 2, cy - d / 2, d, d, name=f"Terrace {k + 1}", role="backdrop",
                                  overlap_ok=True, strength=0.75 + 0.06 * k))
        else:
            rings.append(c.ring(cx, cy, d, name=f"Terrace {k + 1}", color=c.s["brand"] if k < 4 else c.s["accent"],
                                alpha=18 + 9 * k if k < 4 else 85, thickness=0.035 if k < 4 else 0.06,
                                role="backdrop")[0])
        d *= 0.84
    c.behind_content(*rings)
    inner = d / 0.84 * (0.86 if c.relief else 0.7)          # inside the innermost ring's hole, clear of its band
    val = c.text(cx - inner / 2, cy - inner * 0.32, inner, inner * 0.64, spec["value"], name="Hero Number", role="title",
                 number=True, size=spec.get("size", 88), min_size=40, font_role="headline", color=c.s["accent"],
                 align="ctr", anchor="ctr", line_spacing=0.9, max_lines=1, autofit=False)
    x = L + D + 0.7
    label = c.text(x, cy - 1.15, R - x, 1.3, spec["label"], name="Number Label", size=26, min_size=18,
                   font_role="headline", anchor="b", max_lines=3, line_spacing=1.08)
    rule = c.shape("rect", x, cy + 0.3, 0.9, 0.04, name="Divider", role="decor", overlap_ok=True,
                   fill_raw=fx.linear([(c.s["accent"], 0, None), (c.s["brand"], 100, None)], 0),
                   line_raw="<a:ln><a:noFill/></a:ln>")
    ctx_txt = c.text(x, cy + 0.6, R - x, 1.4, spec["context"], name="Context", size=17, min_size=13,
                     color=c.s["text_secondary"], line_spacing=1.25, max_lines=4) if spec.get("context") else None
    src = source_line(rec, spec.get("source"))
    frame_motion(m, kicker, head)
    for k, e in enumerate(rings):
        m.add(e, "zoom_fade", "after" if k == 0 else "with", delay=200 * k, dur=750, scale_from=0.9, level="subtle")
    m.add(val, "zoom_fade", "with", delay=900, dur=900, scale_from=0.8, level="subtle")
    m.add(label, "fade", "with", delay=1200, dur=500, level="subtle")
    m.add(rule, "wipe", "with", delay=1300, direction="left", dur=500)
    m.add(ctx_txt, "fade", "with", delay=1450, dur=600)
    m.add(src, "fade", "with", delay=1500, dur=400)
    if m.on("standard"):
        for k, e in enumerate(rings):
            rec.plan.add(Effect(e.id, "breathe", "with", delay_ms=2200 + 250 * k, dur_ms=int(5200 * (1 + 0.13 * k)),
                                repeat=-1, ambient=True, scale_by=1.025, depth=0.0, is_text_shape=e.is_text_shape))
    return rec


def quote(spec: dict, ctx: Ctx):
    surface = spec.get("surface") or _look_surface(ctx, "quote", "green")
    rec = ctx.deck.add("quote", "Blank Green" if surface == "green" else "Blank",
                       surface=None if surface in ("green", ctx.theme) else surface)
    c, m = rec.canvas, Motion(rec, ctx)
    variant = rec.meta["variant"] = ctx.variant("quote", spec)
    centered = variant == "centered"
    # the words carry the slide: a short line is set big, a long one smaller, and the whole block (mark, words,
    # attribution) sits on the slide's optical centre rather than hanging from the top
    words = len(plain(spec["quote"]).split())
    size = spec.get("size") or (52 if words <= 10 else 44 if words <= 18 else 38 if words <= 30 else 32)
    qw = 10.13 if centered else 10.4
    qx = 1.6 if centered else L
    align = "ctr" if centered else "l"
    from .. import textfit
    est = textfit.fit(plain(spec["quote"]), "headline", qw * 72, 3.6 * 72, size, 24, 1.05, max_lines=6)
    role = " · ".join(x for x in (spec.get("role"), spec.get("company")) if x)
    block = 1.2 + est.height_pt / 72 + 0.5 + (0.72 if role else 0.36) + (0.85 if centered else 0)
    qy = 0.75 + 1.2 + max(0.0, (6.3 - 0.75 - block) / 2)
    if centered:
        hero = None
        glyph = c.text(5.867, qy - 1.45, 1.6, 1.6, "“", name="Quote Mark", role="decor", size=150, font_role="headline",
                       color=c.s["accent"], fit=False, autofit=False, line_spacing=0.8, align="ctr")
    else:
        hero, _ = _hero_ring(c, "quote", echo=False)
        glyph = c.text(L - 0.05, qy - 1.6, 1.6, 1.75, "“", name="Quote Mark", role="decor", size=170, font_role="headline",
                       color=c.s["accent"], fit=False, autofit=False, line_spacing=0.8)
    glyph.overlap_ok = True

    q = c.text(qx, qy, qw, max(1.0, est.height_pt / 72 + 0.15), spec["quote"], name="Quote", role="title", size=size,
               min_size=24, font_role="headline", line_spacing=1.05, max_lines=6, align=align)
    y = qy + q.text_h + 0.5
    # the attribution follows a short lit rule, as a magazine sets a byline
    ax = qx if not centered else 2.6
    rule = None
    if not centered:
        rule = c.shape("rect", ax, y + 0.15, 0.45, 0.03, name="Quote Rule", role="decor", overlap_ok=True,
                       fill_raw=fx.linear([(c.s["accent"], 0, None), (c.s["brand"], 100, None)], 0),
                       line_raw="<a:ln><a:noFill/></a:ln>")
        ax += 0.65
    name = c.text(ax, y, 8.0 if not centered else 8.13, 0.32, spec["name"], name="Quote Name",
                  size=16, font_role="body_semibold", max_lines=1, align=align)
    who = c.text(ax, y + 0.36, 9.0 if not centered else 8.13, 0.3, role, name="Quote Role", size=14,
                 color=c.s["text_secondary"], max_lines=1, align=align) if role else None
    if centered:
        ry = min(6.1, y + (0.85 if role else 0.5) + 0.35)
        hero = c.ring(6.667, ry, 0.5, name="!!Ring Hero", color=c.s["ring"], role="ring")[0]
    src = source_line(rec, spec.get("source"))
    m.add(glyph, "fade", "after", dur=500, level="subtle")
    m.add(q, "kinetic_word" if m.on("cinematic") else "fade", "with", delay=150, dur=700 if not m.on("cinematic") else 450,
          level="subtle", word_gap_pct=10)
    m.add(rule, "wipe", "after", direction="left", dur=400)
    m.add(name, "fade", "with" if rule is not None else "after", delay=150 if rule is not None else 0, dur=500)
    m.add(who, "fade", "with", delay=120, dur=500)
    m.add(src, "fade", "with", delay=200, dur=400)
    rec.transition = "morph" if m.on("standard") else "fade"
    rec.transition_ms = 1400
    return rec


def closing(spec: dict, ctx: Ctx):
    return _hero_open(spec, ctx, "closing")
