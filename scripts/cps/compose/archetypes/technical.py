"""Technical diagrams, drawn natively so every box, line and label stays editable.

topology  - an architecture on explicit coordinates: zones (clouds, planes, sites) holding nodes,
            joined by straight or elbow links, with brackets and dashed annotations. Two slides of the same
            system share element names, so Morph carries what changed (a boundary that moves, a part
            that leaves) while the new parts build in on click.
sequence  - a sequence diagram: participant headers (Cato parts lit, the rest in the look's panel),
            dashed lifelines, messages (calls solid, returns dashed, blocks in Risk Red), processing
            notes on a lifeline and the outcomes as an alt fragment. The request path plays as one
            beat and each outcome arrives on its own click.
"""
from __future__ import annotations

from ...core import contrast, emu, mix
from .. import fx, living, textfit
from ..canvas import PT_PER_IN, Element, plain
from ..icons import find as find_icon
from .base import CW, L, R, Ctx, Motion, clamp_items, diagram_headline, frame_motion, headline_and_kicker, source_line

ROWS_BOTTOM = 6.48          # sequence rows end here; the legend sits below (above the footer band)


def _adj(radius: float, w: float, h: float) -> dict:
    return {"adj": int(min(50000, radius / max(0.01, min(w, h)) * 100000))}


def _lit(c, x, y, w, h, *, name: str, radius: float = 0.1, strength: float = 1.0, container: int | None = None) -> Element:
    """A Cato part: deep pine glass with a Highlight Green rim and, on dark, a soft glow."""
    el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj=_adj(radius, w, h), container=container,
                 fill_raw=fx.linear([("003E34", 0, 94), ("002C28", 100, 94)], 90),
                 line_raw=c.line_xml(c.s["accent"], 1.0, alpha=int(55 + 35 * strength)),
                 effects_raw=fx.effects(fx.glow(c.s["accent"], 2 + 5 * strength, int(10 + 20 * strength)) if c.dark else "",
                                        fx.shadow("md")))
    el.fill = "002C28"
    el.meta["material"] = "lit"
    return el


def _plain_box(c, x, y, w, h, *, name: str, radius: float = 0.1, container: int | None = None) -> Element:
    """Everything that is not Cato: neutral frosted glass on dark (no green, so the lit Cato parts read
    as Cato at a glance), the look's lifted card on light."""
    if not c.dark:
        el = c.panel(x, y, w, h, name=name, radius=radius)
        el.container = container
        return el
    f, l, e = fx.glass(strength=1.3)
    el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj=_adj(radius, w, h), container=container,
                 fill_raw=f, line_raw=l, effects_raw=e)
    el.fill = mix(c.bg_hex, "FFFFFF", 0.08)
    el.meta["material"] = "glass"
    return el


def _risk_box(c, x, y, w, h, *, name: str, radius: float = 0.1, container: int | None = None) -> Element:
    """What the attacker does: the neutral glass with a Risk (Coral) rim and a faint warm glow, so a suspicious
    step reads at a glance beside the lit Cato parts - colour on the rim only, never on text."""
    # on white the warmth is Risk Red lifted to a blush (luminance 5% + 95%), not an off-palette #FBF3F3
    blush = (f'<a:gradFill flip="none" rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr val="FFFFFF"/></a:gs>'
             f'<a:gs pos="100000">{fx.tint(c.s["risk"], 5, 95)}</a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>')
    f, _, _ = fx.glass(strength=1.3) if c.dark else (blush, None, None)
    el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj=_adj(radius, w, h), container=container,
                 fill_raw=f, line_raw=c.line_xml(c.s["risk"], 1.1, alpha=85),
                 effects_raw=fx.effects(fx.glow(c.s["risk"], 4, 18) if c.dark else "", fx.shadow("md")))
    el.fill = mix(c.bg_hex, "FFFFFF", 0.08) if c.dark else "FFFFFF"
    el.meta["material"] = "risk"
    return el


def _box_text(c, box: Element, title: str, subtitle: str | None, *, lit: bool, name: str, area: tuple | None = None,
              size: float = 12, body: str | list | None = None) -> list[Element]:
    """Title (and subtitle, and a few body lines) centred in a box, measured so the block sits optically centred."""
    x, y, w, h = area or (box.x, box.y, box.w, box.h)
    tw = w - 0.2
    t_lines = len(textfit.wrap(plain(title), "body_semibold", size, tw * PT_PER_IN)) or 1
    t_h = min(2, t_lines) * size * 1.2 / PT_PER_IN
    s_h = 10.5 * 1.1 / PT_PER_IN if subtitle else 0
    paras = body if isinstance(body, list) else ([body] if body else [])
    b_h = textfit.measure("\n".join(plain(t) for t in paras), "body", 10.5, tw * PT_PER_IN, 1.08).height_pt / PT_PER_IN \
        if paras else 0
    block = t_h + (s_h + 0.02 if subtitle else 0) + (b_h + 0.08 if paras else 0)
    ty = y + (h - block) / 2
    color = "FFFFFF" if lit else c.s["text"]
    if not subtitle and not paras:
        # a title alone fills the box anchored to the middle, so it stays centred however PowerPoint wraps it
        return [c.text(x + 0.1, y, tw, h, title, name=f"{name} Title", size=size, min_size=10.5, font_role="body_semibold",
                       color=color, align="ctr", anchor="ctr", max_lines=2, line_spacing=1.0, container=box.id)]
    out = [c.text(x + 0.1, ty, tw, t_h + 0.02, title, name=f"{name} Title", size=size, min_size=10.5,
                  font_role="body_semibold", color=color, align="ctr", max_lines=2, line_spacing=1.0, container=box.id)]
    if subtitle:
        out.append(c.text(x + 0.1, ty + t_h + 0.02, tw, s_h + 0.02, subtitle, name=f"{name} Subtitle", size=10.5,
                          min_size=10.5, color=c.s["accent_soft"] if lit else (
                              # glass shows the atmosphere through it, lighter than its recorded fill: secondary there
                              c.s["text_muted"] if contrast(c.s["text_muted"], box.fill or c.bg_hex) >= 4.5
                              and (box.meta or {}).get("material") != "glass" else c.s["text_secondary"]),
                          align="ctr", max_lines=1,
                          line_spacing=1.0, container=box.id))
    if paras:
        by = ty + t_h + (s_h + 0.02 if subtitle else 0) + 0.08
        out.append(c.text(x + 0.1, by, tw, b_h + 0.04, paras, name=f"{name} Body", size=10.5, min_size=10.5,
                          color=c.s["text_secondary"], align="ctr", line_spacing=1.08, container=box.id))
    return out


def _polyline(c, pts: list[tuple[float, float]], *, name: str, color: str, width: float = 1.25, dash: str | None = None,
              head: str | None = None, tail: str | None = "triangle", glow: bool = False, curve: bool = False,
              radius: float = 0.2) -> Element:
    """A link as one editable freeform: straight between aligned boxes, filleted round its corners when it
    has elbows, or one S-curve between its ends (`curve`). Lit links (Cato, risk) are neon; the rest stay quiet."""
    if curve:
        (x1, y1), (x2, y2) = pts[0], pts[-1]
        (ax, ay), (bx, by) = pts[0], pts[1]
        path = living.s_curve(pts[0], pts[-1], axis="h" if abs(bx - ax) >= abs(by - ay) else "v")
    elif len(pts) > 2:
        path = living.fillet(pts, radius)
    else:
        path = living.Path.line(*pts)
    el = living.link(c, path, name=name, color=color, width=width, lit=glow, dash=dash, head=head, tail=tail,
                     role="connector" if glow else "diagram")
    el.meta["points"] = pts
    return el


def _direction(pts) -> str:
    """Where a link's wipe enters from: the side its first segment starts on."""
    (x1, y1), (x2, y2) = pts[0], pts[1]
    if abs(x2 - x1) >= abs(y2 - y1):
        return "left" if x2 >= x1 else "right"
    return "top" if y2 >= y1 else "bottom"


# ------------------------------------------------------------------ topology
def _zone(c, z: dict, *, container: int | None) -> tuple[Element, Element | None]:
    tone, inner = z.get("tone", "neutral"), bool(z.get("inner"))
    x, y, w, h = (float(z[k]) for k in ("x", "y", "w", "h"))
    ink = c.s["text"]
    if tone == "cato":
        fill = fx.linear([(c.s["brand"], 0, 16 if not inner else 10), (c.s["brand"], 100, 5 if not inner else 3)], 90)
        line = c.line_xml(c.s["brand"] if inner else c.s["accent"], 1.0, dash="dash" if inner else None,
                          alpha=90 if inner else 55)
        eff = fx.effects(fx.glow(c.s["accent"], 5, 10)) if c.dark and not inner else ""
        label_color = c.s["accent_soft"] if inner else c.s["accent"]
        resolved = mix(c.bg_hex, c.s["brand"], 0.12)
    else:
        fill = fx.linear([(ink, 0, 7 if not inner else 4), (ink, 100, 2)], 90)
        line = c.line_xml(c.s["text_muted"], 1.0, dash="dash" if inner else "lgDash", alpha=75)
        eff = ""
        label_color = c.s["text_secondary"]
        resolved = mix(c.bg_hex, ink, 0.05)
    el = c.shape("roundRect", x, y, w, h, name=f"Zone {z['id']}", role="panel", adj=_adj(0.14, w, h), container=container,
                 fill_raw=fill, line_raw=line, effects_raw=eff)
    el.fill = resolved
    lab = None
    if z.get("title"):
        cap = min(w - 0.46, float(z.get("label_w", 99)))       # label_w keeps a long label clear of a node beside it
        sp = _caps_spacing(z["title"], cap)
        lw = min(w - 0.36, cap + 0.1, textfit.measure(z["title"].upper(), "body_semibold", 10.5, 99 * PT_PER_IN, 1.0, sp).width_pt
                 / PT_PER_IN + 0.1)
        lab = c.text(x + 0.18, y + 0.1, lw, 0.2, z["title"].upper(), name=f"Zone {z['id']} Label", size=10.5,
                     font_role="body_semibold", color=label_color, spacing=sp, max_lines=1, fit=False, autofit=False,
                     container=el.id)
    return el, lab


def _caps_spacing(text: str, width: float, size: float = 10.5, spacing: float = 1.4) -> float:
    """Letter-spacing for a small-caps label: the house tracking, tightened (never below 0.2pt) until it fits."""
    for sp in (spacing, 1.0, 0.6, 0.2):
        if textfit.measure(text.upper(), "body_semibold", size, 99 * PT_PER_IN, 1.0, sp).width_pt / PT_PER_IN <= width:
            return sp
    return 0.2


def _inside(box, outer) -> bool:
    return box[0] >= outer[0] - 0.01 and box[1] >= outer[1] - 0.01 and box[2] <= outer[2] + 0.01 and box[3] <= outer[3] + 0.01


def _bounds(d: dict) -> tuple[float, float, float, float]:
    x, y, w, h = (float(d[k]) for k in ("x", "y", "w", "h"))
    return x, y, x + w, y + h


def _edge_toward(box, target) -> tuple[float, float]:
    """Where a ray from the box's centre toward `target` leaves the box."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = target[0] - cx, target[1] - cy
    sx = (x1 - cx) / abs(dx) if abs(dx) > 1e-6 else float("inf")
    sy = (y1 - cy) / abs(dy) if abs(dy) > 1e-6 else float("inf")
    k = min(sx, sy)
    return cx + dx * k, cy + dy * k


def _route(a, b, lk: dict) -> list[tuple[float, float]] | None:
    """The link's points by what the two boxes share. `route` (straight | elbow | diagonal | curve) picks the
    shape; by default boxes in one row or column join straight, and any other pair turns one corner (an elbow,
    the way an architecture drawing runs its traces)."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    route = lk.get("route") or ("curve" if lk.get("curve") else "auto")
    ac, bc = ((ax0 + ax1) / 2, (ay0 + ay1) / 2), ((bx0 + bx1) / 2, (by0 + by1) / 2)
    if route == "diagonal":
        return [_edge_toward(a, bc), _edge_toward(b, ac)]
    if route == "curve":
        # an S-curve between facing sides: across when the boxes sit side by side, else up or down
        if abs(bc[0] - ac[0]) >= abs(bc[1] - ac[1]):
            return [(ax1, ac[1]), (bx0, bc[1])] if bc[0] > ac[0] else [(ax0, ac[1]), (bx1, bc[1])]
        return [(ac[0], ay1), (bc[0], by0)] if bc[1] > ac[1] else [(ac[0], ay0), (bc[0], by1)]
    lo, hi = max(ay0, by0), min(ay1, by1)
    if hi - lo > 0.04:
        y = float(lk.get("y", (lo + hi) / 2))
        if ax1 <= bx0 + 0.01:
            return [(ax1, y), (bx0, y)]
        if bx1 <= ax0 + 0.01:
            return [(ax0, y), (bx1, y)]
    lo, hi = max(ax0, bx0), min(ax1, bx1)
    if hi - lo > 0.04:
        x = float(lk.get("x", (lo + hi) / 2))
        if ay1 <= by0 + 0.01:
            return [(x, ay1), (x, by0)]
        if by1 <= ay0 + 0.01:
            return [(x, ay0), (x, by1)]
    if route == "straight":
        return None                                   # asked for straight, but nothing is shared: the spec needs a path
    # an elbow: leave from the side facing the target, run across, then turn into its top or bottom
    if bc[0] >= ax1 or bc[0] <= ax0:
        x_out = ax1 if bc[0] > ac[0] else ax0
        y_in = by0 if bc[1] > ac[1] else by1
        return [(x_out, ac[1]), (bc[0], ac[1]), (bc[0], y_in)]
    y_out = ay1 if bc[1] > ac[1] else ay0
    x_in = bx0 if bc[0] > ac[0] else bx1
    return [(ac[0], y_out), (ac[0], bc[1]), (x_in, bc[1])]


def topology(spec: dict, ctx: Ctx):
    """An architecture drawn from coordinates: zones, nodes, links, brackets and notes, built in steps."""
    if spec.get("projection") == "iso" or spec.get("variant") == "iso":
        from .isomap import topology_iso
        return topology_iso(spec, ctx)
    rec = ctx.deck.add("topology", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    staged: list[tuple[int, str, list, list]] = []      # (step, kind, elements, link points | [node halo])

    # zones, outermost first, so a plane sits inside its cloud
    zones = sorted(spec.get("zones", []), key=lambda z: -float(z["w"]) * float(z["h"]))
    zone_boxes: list[tuple[tuple, Element]] = []
    for z in zones:
        b = _bounds(z)
        parent = min((e for zb, e in zone_boxes if _inside(b, zb)), key=lambda e: e.w * e.h, default=None)
        el, lab = _zone(c, z, container=parent.id if parent else None)
        zone_boxes.append((b, el))
        staged.append((int(z.get("step", 0)), "zone", [el, lab], []))

    def holder(b):
        return min((e for zb, e in zone_boxes if _inside(b, zb)), key=lambda e: e.w * e.h, default=None)

    # nodes
    boxes: dict[str, tuple] = {}
    for nd in spec.get("nodes", []):
        nid = nd["id"]
        b = _bounds(nd)
        boxes[nid] = b
        x, y, x1, y1 = b
        w, h = x1 - x, y1 - y
        par = holder(b)
        lit = nd.get("tone") == "cato"
        box = _lit(c, x, y, w, h, name=f"Node {nid}", strength=1.4 if nd.get("hero") else 1.0,
                   container=par.id if par else None) if lit else \
            _risk_box(c, x, y, w, h, name=f"Node {nid}", container=par.id if par else None) if nd.get("tone") == "risk" else \
            _plain_box(c, x, y, w, h, name=f"Node {nid}", container=par.id if par else None)
        els: list[Element | None] = [box]
        # the hero part (the engine, the PoP) breathes light; ordinary parts only glow
        glow = living.halo(c, None, box, prst="roundRect", pad=0.06, adj=_adj(0.14, w + 0.12, h + 0.12)) \
            if nd.get("hero") or (lit and nd.get("pulse")) else None
        area = None
        if nd.get("icon"):
            iname = find_icon(nd["icon"], "dark" if c.dark else "light")
            if iname:
                isz = min(0.34, h - 0.16)
                ic = c.icon(iname, x + 0.14, y + (h - isz) / 2, isz, label=nd["title"], el_name=f"Node {nid} Icon")
                ic.container = box.id
                els.append(ic)
                area = (x + 0.14 + isz, y, w - 0.14 - isz, h)
        if nd.get("gpu"):
            # the GPUs the analysis runs on: a small stack in the corner, front card labelled
            gw, gh = 0.62, 0.3
            gx, gy = x + 0.22, y1 - 0.24 - gh
            for k in (2, 1, 0):
                card = c.shape("roundRect", gx + 0.09 * k, gy - 0.07 * k, gw, gh, name=f"Node {nid} GPU {k + 1}", role="panel",
                               adj=_adj(0.06, gw, gh), container=box.id, overlap_ok=k > 0,
                               fill_raw=fx.linear([(c.s["brand"], 0, 92 - 18 * k), ("005543", 100, 92 - 18 * k)], 90),
                               line_raw=c.line_xml(c.s["accent"], 0.75, alpha=80 - 20 * k), effects_raw=fx.effects(fx.shadow("sm")))
                card.fill = mix(c.bg_hex, c.s["brand"], 0.85)
                els.append(card)
            els.append(c.text(gx, gy + 0.06, gw, 0.18, nd.get("gpu_label", "GPU"), name=f"Node {nid} GPU Label", size=10.5,
                              font_role="body_semibold", color="FFFFFF", align="ctr", max_lines=1, fit=False, autofit=False,
                              container=els[-1].id))
            area = (x, y + 0.12, w, h - 0.12 - gh - 0.5)
        els += _box_text(c, box, nd["title"], nd.get("subtitle"), lit=lit, name=f"Node {nid}", area=area,
                         size=float(nd.get("size", 12)), body=nd.get("text"))
        staged.append((int(nd.get("step", 0)), "node", els, [glow]))

    # brackets: a rail beside a group of nodes ("these three are managed together")
    for br in spec.get("brackets", []):
        x, y1, y2 = float(br["x"]), float(br["y1"]), float(br["y2"])
        tick = float(br.get("tick", 0.12))
        el = _polyline(c, [(x + tick, y1), (x, y1), (x, y2), (x + tick, y2)], name=f"Bracket {br['id']}",
                       color=c.s["text_muted"], width=1.0, tail=None)
        staged.append((int(br.get("step", 0)), "bracket", [el], []))

    # links
    for k, lk in enumerate(spec.get("links", [])):
        lid = lk.get("id") or f"{lk.get('from', 'p')}-{lk.get('to', k)}"
        pts = [tuple(map(float, p)) for p in lk["path"]] if lk.get("path") else \
            _route(boxes[lk["from"]], boxes[lk["to"]], lk) if lk.get("from") in boxes and lk.get("to") in boxes else None
        if not pts:
            ctx.warnings.append(f"slide {ctx.slide_no}: topology link {lid} asks for a straight route but its ends share "
                                f"no row or column - give it a path, or route: elbow | diagonal | curve")
            continue
        tone = lk.get("tone", "cato")
        color = {"cato": c.s["accent"], "neutral": c.s["text_secondary"], "muted": c.s["text_muted"],
                 "risk": c.s["risk"]}.get(tone, c.s["accent"])
        el = _polyline(c, pts, name=f"Link {lid}", color=color, width=1.4 if tone == "cato" else 1.1,
                       dash="dash" if lk.get("dash") else None, head="triangle" if lk.get("both") else None,
                       tail=None if lk.get("arrow") is False else "triangle", glow=tone in ("cato", "risk"),
                       curve=(lk.get("route") or ("curve" if lk.get("curve") else "")) == "curve")
        el.meta.update({"tone": tone, "both": bool(lk.get("both")), "dash": bool(lk.get("dash")),
                        "flow": lk.get("flow", tone in ("cato", "risk"))})
        els = [el]
        if lk.get("label"):
            # a few words on what travels the link: above a horizontal run, beside a vertical one
            lines_ = str(lk["label"]).split("\n")
            lw_ = max(textfit.measure(plain(t), "body", 10.5, 99 * PT_PER_IN, 1.0).width_pt for t in lines_) / PT_PER_IN + 0.08
            lh_ = 0.19 * len(lines_) + 0.02
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            if lk.get("label_at"):
                lx, ly = map(float, lk["label_at"])
                align = "ctr"
            elif abs(x2 - x1) >= abs(y2 - y1):
                lx, ly, align = (x1 + x2) / 2 - lw_ / 2, y1 - 0.04 - lh_, "ctr"
            else:
                lx, ly, align = x1 + 0.1, (y1 + y2) / 2 - lh_ / 2, "l"
            els.append(c.text(lx, ly, lw_, lh_, lines_, name=f"Link {lid} Label", size=10.5, min_size=10.5,
                              color=c.s["text_secondary"], align=align, max_lines=len(lines_), line_spacing=1.05,
                              fit=False, autofit=False))
        staged.append((int(lk.get("step", 1)), "link", els, pts))

    # annotations: what travels where, written beside the link it explains
    for nt in spec.get("annotations", []):
        x, y, w = float(nt["x"]), float(nt["y"]), float(nt["w"])
        title = nt.get("title")
        body = nt.get("text", "")
        tw = w - 0.3
        bh = textfit.measure(plain(body), "body", 10.5, tw * PT_PER_IN, 1.08).height_pt / PT_PER_IN
        h = float(nt.get("h", 0.2 + (0.24 if title else 0) + bh))
        par = holder((x, y, x + w, y + h))
        box = c.shape("roundRect", x, y, w, h, name=f"Note {nt['id']}", role="panel", adj=_adj(0.08, w, h),
                      container=par.id if par else None,
                      fill_raw=fx.linear([("002C28", 0, 92), ("000000", 100, 92)], 90) if c.dark else
                      fx.linear([("FFFFFF", 0, 96), ("128461", 100, 6)], 90),
                      line_raw=c.line_xml(c.s["accent_soft"], 0.9, dash="dash", alpha=85), effects_raw=fx.effects(fx.shadow("md")))
        box.fill = "021715" if c.dark else "F8FBFA"
        els = [box]
        ty = y + 0.1
        if title:
            els.append(c.text(x + 0.15, ty, tw, 0.2, title.upper(), name=f"Note {nt['id']} Title", size=10.5,
                              font_role="body_semibold", color=c.s["accent_soft"], spacing=_caps_spacing(title, tw - 0.05, 10.5, 1.2),
                              max_lines=1, fit=False, autofit=False, container=box.id))
            ty += 0.24
        els.append(c.text(x + 0.15, ty, tw, max(0.18, y + h - 0.08 - ty), body, name=f"Note {nt['id']} Text", size=10.5,
                          min_size=10.5, color=c.s["text"], line_spacing=1.08, container=box.id))
        for j, tgt in enumerate(nt.get("to", [])):
            tx, ty_ = map(float, tgt)
            sx, sy = min(max(tx, x), x + w), min(max(ty_, y), y + h)     # leave from the nearest point of the edge
            els.append(c.line(sx, sy, tx, ty_, name=f"Note {nt['id']} Leader {j + 1}", color=c.s["accent_soft"], width=0.9,
                              dash="sysDash", tail="oval", role="diagram"))
        staged.append((int(nt.get("step", 1)), "note", els, []))

    # the side panel: how the picture works, in words (it arrives with the frame)
    pnl = spec.get("panel")
    if pnl:
        px = float(pnl.get("x", 8.85))
        py0, py1 = float(pnl.get("y", max(1.6, top + 0.05))), 6.42
        box = c.panel(px, py0, R - px, py1 - py0, name="Panel", radius=0.14)
        pw = R - px - 0.56
        els = [box]
        ty = py0 + 0.3
        if pnl.get("title"):
            els.append(c.text(px + 0.28, ty, pw, 0.24, pnl["title"].upper(), name="Panel Title", size=11,
                              font_role="body_semibold", color=c.accent_text, spacing=_caps_spacing(pnl["title"], pw - 0.05, 11),
                              max_lines=1, fit=False, autofit=False, container=box.id))
            ty += 0.48
        items = pnl.get("items", [])
        els.append(c.text(px + 0.28, ty, pw, py1 - 0.25 - ty, items, name="Panel Items", size=13, min_size=10.5,
                          color=c.s["text_secondary"], bullet="•", line_spacing=1.12, space_after_pt=8,
                          container=box.id))
        staged.append((int(pnl.get("step", 0)), "panel", els, []))

    # legend: what the line styles mean
    if spec.get("legend"):
        lx, ly = float(spec.get("legend_x", L)), float(spec.get("legend_y", 6.52))
        lg = []
        for k, en in enumerate(spec["legend"]):
            kind = en.get("line", "cato")
            col = {"cato": c.s["accent"], "risk": c.s["risk"], "neutral": c.s["text_secondary"]}.get(kind, c.s["text_muted"])
            lg.append(c.line(lx, ly + 0.1, lx + 0.36, ly + 0.1, name=f"Legend {k + 1} Line", color=col,
                             width=1.4 if kind in ("cato", "risk") else 1.1, dash="dash" if en.get("dash") else None,
                             role="decor"))
            tw = textfit.measure(plain(en["label"]), "body", 10.5, 9 * PT_PER_IN, 1.0).width_pt / PT_PER_IN + 0.06
            lg.append(c.text(lx + 0.46, ly, tw, 0.2, en["label"], name=f"Legend {k + 1} Text", size=10.5,
                             color=c.s["text_muted"], max_lines=1, fit=False, autofit=False))
            lx += 0.46 + tw + 0.4
        staged.append((0, "legend", lg, []))

    # motion: step 0 is the frame (it arrives with the slide), each later step is one click
    order = {"zone": 0, "node": 1, "bracket": 2, "link": 3, "note": 4, "panel": 5, "legend": 6}
    words = [(e.x, e.y, e.x + e.w, e.y + e.h) for _, kind, els, _ in staged if kind == "link" for e in els[1:]]
    for step in sorted({s for s, *_ in staged}):
        group = sorted((g for g in staged if g[0] == step), key=lambda g: order[g[1]])
        first = True
        for n, (_, kind, els, extra) in enumerate(group):
            els = [e for e in els if e is not None]
            if not els:
                continue
            trig = ("after" if step == 0 else m.step) if first else "with"
            delay = 0 if first else min(900, 70 * n)
            if kind == "link":
                m.add(els[0], "wipe", trig, delay=delay, dur=450, direction=_direction(extra), level="subtle")
                m.stagger(els[1:], "fade", first="with", gap=0, dur=400, level="subtle")
                lk = els[0]
                if lk.meta.get("flow") and not lk.meta.get("dash"):
                    # traffic: light runs every lit link (both ways on a two-way link) for as long as the slide is up
                    col = c.s["risk"] if lk.meta.get("tone") == "risk" else c.s["accent"]
                    out = living.packets(c, m, lk.path, name=f"{lk.name} Traffic", color=col, delay=delay + 500 + 90 * n,
                                         speed=2.0, rest=600 + 110 * (n % 5), t0=0.3 + 0.13 * (n % 4), avoid=words)
                    if lk.meta.get("both"):                # and the return light keeps apart from the outbound one
                        living.packets(c, m, lk.path.reversed(), name=f"{lk.name} Return", color=col,
                                       delay=delay + 1300 + 90 * n, speed=2.0, rest=900, t0=0.75,
                                       avoid=words + [(d.x - 0.3, d.y, d.x + d.w + 0.3, d.y + d.h) for d in out])
            elif kind in ("zone", "bracket", "legend"):
                m.stagger(els, "fade", first=trig, gap=0, dur=450, level="subtle")
            elif kind == "panel":
                m.add(els[0], "fade", trig, delay=delay, dur=500, level="subtle")
                m.stagger(els[1:], "float_up", first="with", gap=120, dur=500, offset=0.015, level="subtle")
            elif kind == "node":
                m.add(els[0], "zoom_fade" if step else "fade", trig, delay=delay, dur=450, scale_from=0.9, level="subtle")
                living.animate_halo(m, extra[0] if extra else None, delay=delay + 250, period=3000 + 150 * n)
                m.stagger(els[1:], "fade", first="with", gap=40, dur=350, level="subtle")
            else:
                m.add(els[0], "float_up", trig, delay=delay, dur=500, offset=0.02, level="subtle")
                m.stagger(els[1:], "fade", first="with", gap=60, dur=350, level="subtle")
            first = False
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ sequence
MSG_H, NOTE_H, BR_GAP, BR_SEP = 0.3, 0.29, 0.12, 0.18    # MSG_H: label, clear air, arrow; BR_SEP: clearance above a divider
LOOP_HEAD, LOOP_PAD = 0.3, 0.08                          # a loop fragment's tab row and its closing margin


def _chip(c, x, cy, text: str, *, name: str, tone: str, container: int | None = None) -> tuple[Element, Element]:
    """A guard chip sitting on a branch separator: allowed / anonymized / blocked."""
    label = plain(text).upper()
    m_ = textfit.measure(label, "body_semibold", 10.5, 9 * PT_PER_IN, 1.0, 1.0)
    w, h = m_.width_pt / PT_PER_IN + 0.34, 0.25
    col = {"risk": c.s["risk"], "soft": c.s["accent_soft"], "warn": c.s["warning"],
           "muted": c.s["text_muted"]}.get(tone, c.s["accent"])
    # on dark the chip is black with the tone as lit text; on white Risk Red, Sunflower and the soft greens are too
    # light to read as text, so the chip takes the tone and the words take the ink that reads on it
    chip = c.shape("roundRect", x, cy - h / 2, w, h, name=name, role="panel", adj={"adj": 50000}, container=container,
                   fill_raw=fx.linear([("002C28", 0, 98), ("000000", 100, 98)], 90) if c.dark else fx.shade_fill(col),
                   line_raw=c.line_xml(col, 0.9, alpha=90),
                   effects_raw=fx.effects(fx.glow(col, 3, 22) if c.dark else "", fx.shadow("sm")))
    chip.fill = "0A0A0A" if c.dark else col
    t = c.text(x + 0.17, cy - 0.085, w - 0.3, 0.18, label, name=f"{name} Text", size=10.5, font_role="body_semibold",
               color=col if c.dark else c.ink(col), spacing=1.0, max_lines=1, fit=False, autofit=False, container=chip.id)
    return chip, t


def sequence(spec: dict, ctx: Ctx):
    """A sequence diagram: who talks to whom, in order, and what each outcome looks like."""
    rec = ctx.deck.add("sequence", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top_ = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    tag = f"S{ctx.slide_no}"                     # messages never pair across slides; lanes (by id) do
    parts = clamp_items(spec["participants"], 2, 7, ctx, "sequence.participants")
    pitch = CW / len(parts)
    xs = {p["id"]: L + pitch * (i + 0.5) for i, p in enumerate(parts)}
    order = {p["id"]: i for i, p in enumerate(parts)}
    cato = {p["id"]: bool(p.get("cato")) for p in parts}
    top = max(top_ + 0.05, 1.55 if kicker else 1.32)
    hh = 0.54 if any(p.get("subtitle") for p in parts) else 0.44
    hw = min(2.15, pitch - 0.24)

    # 1 participant headers and lifelines --------------------------------------------------------
    headers = []
    for p in parts:
        x = xs[p["id"]] - hw / 2
        box = _lit(c, x, top, hw, hh, name=f"Lane {p['id']}", strength=0.8) if cato[p["id"]] else \
            _plain_box(c, x, top, hw, hh, name=f"Lane {p['id']}")
        glow = living.halo(c, None, box, prst="roundRect", pad=0.05, adj=_adj(0.14, hw + 0.1, hh + 0.1)) if cato[p["id"]] else None
        headers.append([box] + _box_text(c, box, p["title"], p.get("subtitle"), lit=cato[p["id"]], name=f"Lane {p['id']}")
                       + [glow])

    # 2 rows: measure, then fit the vertical space ---------------------------------------------
    pre = spec.get("messages", [])
    outs = clamp_items(spec.get("outcomes", []), 0, 4, ctx, "sequence.outcomes")
    def rows_h(items, s):
        return sum((LOOP_HEAD + rows_h(it["messages"], 1) + LOOP_PAD) * s if "loop" in it else
                   (NOTE_H if "note" in it else MSG_H) * s for it in items)
    y0 = top + hh + 0.14
    need = rows_h(pre, 1) + (sum(BR_GAP + rows_h(o["messages"], 1) for o in outs) + BR_SEP * (len(outs) - 1) + 0.16
                             if outs else 0)
    avail = ROWS_BOTTOM - y0
    # short diagrams breathe; long ones tighten - a dense one down to 0.76, its labels closing on their arrows -
    # so the rows never run into the legend and the footer
    scale = max(0.76, min(1.6, avail / max(need, 0.01)))
    if need * scale > avail + 0.02:
        ctx.warnings.append(f"slide {ctx.slide_no}: sequence needs {need:.2f}in of rows, {avail:.2f}in available - "
                            "split the diagram or cut messages")
    elif scale < 0.88:
        ctx.warnings.append(f"slide {ctx.slide_no}: sequence fits only tightened ({len(pre)} request rows and "
                            f"{len(outs)} outcomes) - it reads better split across two slides")

    # the band's dashed edges sit halfway across a gap, where a label centred in that gap would sit too
    bd = spec.get("band")
    edges = [xs[bd["from"]] - pitch / 2 + 0.06, xs[bd["to"]] + pitch / 2 - 0.06] \
        if bd and bd.get("from") in xs and bd.get("to") in xs else []

    def message(it: dict, y: float, rh: float, k: str) -> list[Element]:
        if "note" in it:
            at = it["at"]
            nw = min(pitch - 0.3, textfit.measure(plain(it["note"]), "body_semibold", 10.5, 9 * PT_PER_IN, 1.0).width_pt
                     / PT_PER_IN + 0.4)
            nh = min(0.26, rh - 0.04)
            # in tightened rows the next label rises above its row (ly below): the pill rises as far, clear of it
            ny = y + (rh - nh) / 2 - max(0.0, (0.3 - MSG_H * scale) / 2)
            cuts.setdefault(at, []).append((ny, ny + nh))           # the lifeline breaks around the pill
            box = _lit(c, xs[at] - nw / 2, ny, nw, nh, name=f"{tag} Note {k}", radius=0.06, strength=0.6) if cato.get(at) \
                else _plain_box(c, xs[at] - nw / 2, ny, nw, nh, name=f"{tag} Note {k}", radius=0.06)
            t = c.text(xs[at] - nw / 2 + 0.1, ny + (nh - 0.17) / 2, nw - 0.2, 0.18, it["note"], name=f"{tag} Note {k} Text",
                       size=10.5, font_role="body_semibold", color="FFFFFF" if cato.get(at) else c.s["text"], align="ctr",
                       max_lines=1, fit=False, autofit=False, container=box.id)
            above["span"] = None                                   # the pill stands between the rows
            return [box, t]
        a, b = it["from"], it["to"]
        if a not in xs or b not in xs or a == b:
            ctx.warnings.append(f"slide {ctx.slide_no}: sequence message '{it.get('text', '')}' has unknown or equal ends")
            return []
        ret, risk = bool(it.get("return")), bool(it.get("risk"))
        if risk:
            color, width, glow = c.s["risk"], 1.15, True          # a blocked step burns red
        elif ret:
            color, width, glow = (c.s["accent_soft"] if cato[a] else c.s["text_muted"]), 1.0, False
        else:
            lit = cato[a] or cato[b]
            color, width, glow = (c.s["accent"], 1.35, True) if lit else (c.s["text_secondary"], 1.15, False)
        # clear air between the words and the lit arrow (its glow reached the descenders). A tightened row splits
        # what air it has evenly above and below its words - set at the row's foot, the arrow above ran along the
        # next label's top - its words drop to their 10.5pt floor in a box their line just fills, and its light
        # reaches no further than that air
        tight = rh < 0.34
        lh, pt = (0.18, 10.5) if tight else (0.2, 11)
        air = min(0.07, (rh - lh) / 2)
        ly = y + (rh - 0.3) / 2
        ay = ly + lh + air
        ln = living.link(c, living.Path.line((xs[a], ay), (xs[b], ay)), name=f"{tag} Msg {k}", color=color, width=width,
                         lit=glow, dash="dash" if ret else None, tail="arrow" if ret else "triangle",
                         role="connector" if glow else "diagram", reach=air * 72 if tight else None)
        ln.meta["direction"] = "left" if xs[b] > xs[a] else "right"
        # the label sits in the gap beside the tail, clear of the lifelines the arrow crosses
        step_ = 1 if order[b] > order[a] else -1
        nxt = parts[order[a] + step_]["id"]
        text = it.get("text", "")
        # Risk Red words only where they read (black); on charcoal or pine the red arrow carries the meaning
        color_t = (c.s["risk"] if contrast(c.s["risk"], c.bg_hex) >= 4.5 else c.s["text"]) if risk else c.s["text_secondary"]
        need = textfit.measure(plain(text), "body", 10.5, 99 * PT_PER_IN, 1.0).width_pt / PT_PER_IN + 0.04
        prev, above["span"] = above["span"], sorted((xs[a], xs[b]))
        if need <= pitch - 0.08 or abs(order[b] - order[a]) < 2:
            gap = (xs[a], xs[nxt])

            def crowded(g):       # a tightened row sets its words close under the lit arrow of the row above
                mid = (g[0] + g[1]) / 2
                return tight and prev is not None and prev[0] < mid + need / 2 and mid - need / 2 < prev[1]
            if crowded(gap) and abs(order[b] - order[a]) >= 2:
                head = (xs[b], xs[parts[order[b] - step_]["id"]])   # the gap at the arrowhead, when it's clear
                if not crowded(head):
                    gap = head
            cx, bw_ = (gap[0] + gap[1]) / 2, pitch - 0.08
            lo, hi = sorted(gap)
            for ex in edges:      # the band's dashed edge would run through the words: they take the wider side
                if lo < ex < hi and abs(ex - cx) < need * pt / 10.5 / 2 + 0.06:
                    s0, s1 = (ex, hi) if hi - ex >= ex - lo else (lo, ex)
                    if s1 - s0 - 0.12 >= need * pt / 10.5:
                        cx, bw_ = (s0 + s1) / 2, s1 - s0 - 0.08
                    elif s1 - s0 - 0.08 >= need:              # at the 10.5pt floor it still clears both lines
                        cx, bw_, pt = (s0 + s1) / 2, s1 - s0 - 0.04, 10.5
            lab = c.text(cx - bw_ / 2, ly, bw_, lh, text, name=f"{tag} Msg {k} Label", size=pt,
                         min_size=10.5, color=color_t, align="ctr", max_lines=1, line_spacing=1.0)
            return [ln, lab]
        # too long for one gap on a long arrow: it runs on from the tail, and the lifeline it crosses
        # breaks around the words (drawn later as segments) so no line runs through them
        lw = min(2 * pitch - 0.3, need + 0.1)
        lx0 = xs[a] + 0.14 if step_ > 0 else xs[a] - 0.14 - lw
        for pid, px in xs.items():
            if lx0 - 0.06 < px < lx0 + lw + 0.06:
                cuts.setdefault(pid, []).append((ly - 0.03, ly + lh))
        lab = c.text(lx0, ly, lw, lh, text, name=f"{tag} Msg {k} Label", size=10.5, min_size=10.5, color=color_t,
                     align="l" if step_ > 0 else "r", max_lines=1, line_spacing=1.0)
        return [ln, lab]

    cuts: dict[str, list[tuple[float, float]]] = {}     # lifeline gaps behind long labels and notes
    above: dict[str, list | None] = {"span": None}       # the arrow of the row above, while rows run on unbroken
    y = y0
    beats: list[tuple[str, list]] = []          # ("path"|"branch", [(item, elements)])
    path = []
    for k, it in enumerate(pre, 1):
        rh = (NOTE_H if "note" in it else MSG_H) * scale
        path.append((it, message(it, y, rh, str(k))))
        y += rh
    beats.append(("path", path))
    frame = None
    branches = []
    if outs:
        y += 0.06 * scale
        fy = y
        for j, o in enumerate(outs, 1):
            if j > 1:
                y += BR_SEP * scale          # the last arrow of the branch above stays clear of the divider and chip
            sep_y = y
            tone = "risk" if o.get("risk") else ("warn" if "anonym" in plain(o.get("guard", "")).lower() else "accent")
            sep = None if j == 1 else c.line(L + 0.06, sep_y, R - 0.06, sep_y, name=f"{tag} Branch {j} Divider",
                                             color=c.s["text_muted"], width=0.75, dash="sysDash", alpha=70, role="decor")
            chip = _chip(c, L + 0.16, sep_y, o.get("guard", ""), name=f"{tag} Branch {j} Guard", tone=tone)
            y += BR_GAP * scale
            above["span"] = None                                   # a branch opens on its own air
            items = []
            for k, it in enumerate(o["messages"], 1):
                if "loop" in it:
                    # a loop fragment inside the outcome: an inset frame with its tab, then its own rows
                    ly0 = y
                    tab = _chip(c, L + 0.42, ly0 + 0.13 * scale, "Loop", name=f"{tag} Loop {j}.{k} Tab", tone="muted")
                    cond = c.text(tab[0].x + tab[0].w + 0.12, ly0 + 0.13 * scale - 0.1, 3.0, 0.2, it["loop"],
                                  name=f"{tag} Loop {j}.{k} Label", size=10.5, color=c.s["text_secondary"], max_lines=1,
                                  fit=False, autofit=False)
                    y += LOOP_HEAD * scale
                    above["span"] = None
                    inner = []
                    for q, sub in enumerate(it["messages"], 1):
                        rh = (NOTE_H if "note" in sub else MSG_H) * scale
                        inner.append((sub, message(sub, y, rh, f"{j}.{k}.{q}")))
                        y += rh
                    y += LOOP_PAD * scale
                    box = c.shape("roundRect", L + 0.32, ly0 + 0.13 * scale, CW - 0.64, y - ly0 - 0.13 * scale,
                                  name=f"{tag} Loop {j}.{k} Frame", role="decor", overlap_ok=True,
                                  adj=_adj(0.08, CW - 0.64, y - ly0), fill_raw="<a:noFill/>",
                                  line_raw=c.line_xml(c.s["text_muted"], 0.75, dash="dash", alpha=75), effects_raw="")
                    c.above_atmosphere(box)
                    items.append(({"loop_frame": True}, [box, *tab, cond]))
                    items.extend(inner)
                    continue
                rh = (NOTE_H if "note" in it else MSG_H) * scale
                items.append((it, message(it, y, rh, f"{j}.{k}")))
                y += rh
            branches.append((sep, chip, items))
        y += 0.1 * scale
        frame = c.shape("roundRect", L, fy, CW, y - fy, name=f"{tag} Outcomes Frame", role="decor", overlap_ok=True,
                        adj=_adj(0.1, CW, y - fy), fill_raw=fx.linear([(c.s["text"], 0, 4), (c.s["text"], 100, 1)], 90),
                        line_raw=c.line_xml(c.s["text_muted"], 0.75, alpha=70), effects_raw="")
        c.above_atmosphere(frame)
        if spec.get("fragment"):
            # the fragment's name on its top edge, at the right (the guard chips own the left)
            fw = textfit.measure(plain(spec["fragment"]).upper(), "body_semibold", 10.5, 9 * PT_PER_IN, 1.0, 1.0).width_pt \
                / PT_PER_IN + 0.34
            ftab = _chip(c, R - 0.2 - fw, fy, spec["fragment"], name=f"{tag} Fragment Tab", tone="muted")
            frame_tab = ftab
        else:
            frame_tab = None
    else:
        frame_tab = None
    y_end = y + 0.04

    # the band: where the Cato parts run (e.g. an Outpost in the customer environment), behind the lanes
    band = None
    if edges:
        bx0, bx1 = edges
        band = c.shape("roundRect", bx0, top - 0.1, bx1 - bx0, y_end + 0.06 - (top - 0.1), name="Band", role="decor",
                       overlap_ok=True, adj=_adj(0.14, bx1 - bx0, 1.0),
                       fill_raw=fx.linear([(c.s["brand"], 0, 9), (c.s["brand"], 100, 3)], 90),
                       line_raw=c.line_xml(c.s["brand"], 1.0, dash="dash", alpha=85), effects_raw="")
        c.above_atmosphere(band)

    lifelines = []
    for p in parts:
        y_a, spans = top + hh, []
        for g0, g1 in sorted(cuts.get(p["id"], [])):
            spans.append((y_a, g0))
            y_a = g1
        spans.append((y_a, y_end))
        for n_, (s0, s1) in enumerate(spans):
            ll = c.line(xs[p["id"]], s0, xs[p["id"]], s1, name=f"Lifeline {p['id']}" + (f" {n_ + 1}" if n_ else ""),
                        color=c.s["brand"] if cato[p["id"]] else c.s["rule"], width=0.9 if cato[p["id"]] else 0.75,
                        dash="dash", role="decor")
            c.above_atmosphere(ll)               # beneath the messages and their labels
            lifelines.append(ll)

    # 3 legend ---------------------------------------------------------------------------------
    ly = min(6.6, y_end + 0.12)
    legend = []
    lx = L
    entries = [("lit", spec.get("legend", {}).get("cato", "Cato Networks")),
               ("plain", spec.get("legend", {}).get("other", "Customer and AI app")),
               ("return", "Return / response")]
    def _risky(items):
        return any(_risky(it["messages"]) if "loop" in it else it.get("risk") for it in items)
    if any(_risky(o["messages"]) for o in outs) or _risky(pre):
        entries.append(("risk", spec.get("legend", {}).get("risk", "Blocked")))
    if band is not None:
        entries.append(("band", ": ".join(x for x in (bd.get("label"), bd.get("text")) if x)))
    for kind, label in entries:
        if not str(label).strip():               # a blank label drops the entry (a flow with no Cato part)
            continue
        if kind == "lit":
            sw = _lit(c, lx, ly + 0.02, 0.3, 0.16, name="Legend Cato Swatch", radius=0.04, strength=0.5)
            gap = 0.4
        elif kind == "band":
            sw = c.shape("roundRect", lx, ly + 0.02, 0.3, 0.16, name="Legend Band Swatch", role="decor", overlap_ok=True,
                         adj={"adj": 25000}, fill_raw=fx.linear([(c.s["brand"], 0, 18), (c.s["brand"], 100, 6)], 90),
                         line_raw=c.line_xml(c.s["brand"], 1.0, dash="dash", alpha=90), effects_raw="")
            gap = 0.4
        elif kind == "plain":
            if c.dark:
                # the frosted glass of the diagram's own boxes all but vanishes at the size of a legend key: the key
                # keeps the glass and gets a rim that reads (1.26)
                sw = c.shape("roundRect", lx, ly + 0.02, 0.3, 0.16, name="Legend Other Swatch", role="decor", overlap_ok=True,
                             adj={"adj": 25000}, fill_raw=fx.glass(strength=1.3)[0],
                             line_raw=c.line_xml("FFFFFF", 0.9, alpha=60), effects_raw="")
            else:
                sw = _plain_box(c, lx, ly + 0.02, 0.3, 0.16, name="Legend Other Swatch", radius=0.04)
            gap = 0.4
        else:
            sw = c.line(lx, ly + 0.1, lx + 0.36, ly + 0.1, name=f"Legend {kind.title()} Line",
                        color=c.s["risk"] if kind == "risk" else c.s["text_muted"], width=1.1,
                        dash="dash" if kind == "return" else None, role="decor")
            gap = 0.46
        tw = textfit.measure(plain(label), "body", 10.5, 9 * PT_PER_IN, 1.0).width_pt / PT_PER_IN + 0.06
        t = c.text(lx + gap, ly, tw, 0.2, label, name=f"Legend {kind.title()} Text", size=10.5, color=c.s["text_muted"],
                   max_lines=1, fit=False, autofit=False)
        legend += [sw, t]
        lx += gap + tw + 0.4

    # light descends every Cato lifeline: the platform is working through the whole exchange
    falls = []
    for p in parts:
        if cato[p["id"]] and not living.calm(c):
            drop = living.Path.line((xs[p["id"]], top + hh + 0.06), (xs[p["id"]], y_end - 0.04))
            for dot in living.packets(c, None, drop, name=f"Lifeline {p['id']} Light", size=0.1,
                                      t0=0.3 + 0.2 * (order[p["id"]] % 3)):
                c.place_before(dot, headers[0][0])          # under the messages and their labels
                falls.append((dot, drop))

    # 4 motion: actors, then the request path as one beat, then each outcome on a click --------
    for n, els in enumerate(headers):
        m.add(els[0], "zoom_fade", "after" if n == 0 else "with", delay=n * 70, dur=450, scale_from=0.9, level="subtle")
        living.animate_halo(m, els[-1], delay=n * 70 + 300, period=3000 + 200 * n)
        m.stagger(els[1:-1], "fade", first="with", gap=0, dur=350, level="subtle")
    m.add(band, "fade", "with", delay=150, dur=600, level="subtle")
    for n, ll in enumerate(lifelines):
        m.add(ll, "wipe", "with", delay=250 + int((ll.x - L) / pitch) * 50, dur=500, direction="top", level="subtle")
    for n, (dot, drop) in enumerate(falls):
        living.animate_packet(m, dot, drop, delay=900 + 500 * n, speed=1.15, rest=1500)
    m.stagger(legend, "fade", first="with", gap=0, dur=400, level="standard")

    def play(items, first_trigger):
        trig = first_trigger
        for it, els in items:
            if not els:
                continue
            if it.get("loop_frame"):
                m.add(els[0], "fade", trig, dur=350, level="subtle")
                m.stagger(els[1:], "fade", first="with", gap=40, dur=300, level="subtle")
            elif "note" in it:
                m.add(els[0], "zoom_fade", trig, dur=320, scale_from=0.8, level="subtle")
                m.add(els[1], "fade", "with", delay=60, dur=260, level="subtle")
            else:
                m.add(els[0], "wipe", trig, dur=380, direction=els[0].meta["direction"], level="subtle")
                m.stagger(els[2:] + els[1:2], "fade", first="with", gap=0, dur=300, level="subtle")
            trig = "after"

    play(path, m.step)
    for j, (sep, chip, items) in enumerate(branches):
        trig = m.step
        if j == 0 and frame is not None:
            m.add(frame, "fade", trig, dur=400, level="subtle")
            trig = "with"
            if frame_tab is not None:
                m.stagger(list(frame_tab), "fade", first="with", gap=40, dur=350, level="subtle")
        if sep is not None:
            m.add(sep, "wipe", trig, dur=400, direction="left", level="subtle")
            trig = "with"
        m.add(chip[0], "zoom_fade", trig, dur=350, scale_from=0.8, level="subtle")
        m.add(chip[1], "fade", "with", delay=60, dur=300, level="subtle")
        play(items, "after")
    source_line(rec, spec.get("source"))
    return rec
