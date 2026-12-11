"""Motion-graphics compositions from the Robin-Video kit (Cato social video, HyperFrames), rebuilt
as native PowerPoint: the same visual language a viewer already knows from Cato's videos.

ring_list    3-6 points with open-ring bullets drawn along a rail (Robin's `list` scene)
dot_matrix   a unit chart - every dot is one event, the ones that matter lit (the "review queue")
range_bars   ranges on one axis (latency, false-positive rate) with Cato's range lit
source_page  a real page from the source, a focus frame landing on the key region and a tag

All shapes are dimensional (shaded fills, rims, light), all text is live, every number is sourced.
"""
from __future__ import annotations

import math
from pathlib import Path

from .. import fx, i18n, textfit
from ..canvas import plain
from ...core import emu
from .base import CW, L, R, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line


# ------------------------------------------------------------------ ring list
def ring_list(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("ring_list", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=11.0)
    items = clamp_items(spec["items"], 2, 6, ctx, "ring_list.items")
    n = len(items)
    lead = spec.get("lead")
    callout = spec.get("callout")
    col_w = 6.9 if (lead or callout) else CW - 0.9
    top = max(2.35, (head.y + head.text_h + 0.5) if head is not None else 1.4)
    # a short list takes more room per point and sits on the content area's optical centre, not hanging from the top
    avail = 6.25 - top
    step = min(1.15 if n <= 4 else 0.95, avail / n)
    ring_d = min(0.62, step * 0.6)
    rx = L + ring_d / 2
    y_off = 0.0 if (lead or callout) else max(0.0, (avail - step * n) / 2) * 0.8
    ys = [top + y_off + step * i + step / 2 for i in range(n)]
    # the rail runs from ring to ring: one line behind them all showed through every ring's hole (1.26)
    from ..glyphs import Pen, stroke
    rail_pen = Pen()
    for ya, yb_ in zip(ys, ys[1:]):
        rail_pen.move((rx, ya + ring_d / 2)).line((rx, yb_ - ring_d / 2))
    rail = stroke(c, rail_pen, name="List Rail", color=c.s["accent"], width=1.5, alpha=35, role="decor", cap="flat") \
        if n > 1 and ys[1] - ys[0] > ring_d + 0.02 else None
    halo_ring = None
    if not (lead or callout):
        # nothing beside the points: the Ring as a tone-on-tone super-graphic bleeding off the right edge (Robin-Video's
        # list scene), so the right half is composed rather than empty
        from ..looks import SUPER_TONE
        tone, alpha = SUPER_TONE.get(c.surface_name, ("128461", 26))
        sd = 6.4
        halo_ring = c.ring(12.35, 4.35, sd, name="List Super Ring", color=tone, alpha=int(alpha * 0.75), role="backdrop")[0]
        c.behind_content(halo_ring)
    frame_motion(m, kicker, head)
    m.add(halo_ring, "zoom_fade", "after", dur=1200, scale_from=0.9)
    m.add(rail, "wipe", "after" if halo_ring is None else "with", direction="top", dur=350 * n)
    # one type size per role down the list: the largest at which every title (and every detail) fits
    texts = [None if isinstance(it, str) else it.get("text") for it in items]
    t_pt = min(textfit.fit(plain(it if isinstance(it, str) else it["title"]), "headline", col_w * 72,
                           step * (0.5 if tx else 0.8) * 72, 26 if n <= 4 else 22, 16, 1.0, max_lines=1 if tx else 2).pt
               for it, tx in zip(items, texts))
    d_pt = min((textfit.fit(plain(tx), "body", col_w * 72, step * 0.45 * 72, 14, 11, 1.15, max_lines=2).pt
                for tx in texts if tx), default=14)
    for i, it in enumerate(items):
        title = it if isinstance(it, str) else it["title"]
        detail = texts[i]
        cy = ys[i]
        ring = c.ring(rx, cy, ring_d, name=f"Item {i + 1} Ring", color=c.s["accent"], thickness=0.2, role="diagram")[0]
        t = c.text(L + ring_d + 0.35, cy - (step * 0.45 if detail else step * 0.4), col_w, step * (0.5 if detail else 0.8), title,
                   name=f"Item {i + 1} Title", size=t_pt, min_size=min(t_pt, 16), font_role="headline",
                   anchor="b" if detail else "ctr", max_lines=1 if detail else 2, line_spacing=1.0)
        d = c.text(L + ring_d + 0.35, cy + 0.06, col_w, step * 0.45, detail, name=f"Item {i + 1} Text", size=d_pt,
                   min_size=min(d_pt, 11), color=c.s["text_secondary"], max_lines=2) if detail else None
        trig = m.step if (ctx.trigger == "click" and i) else "with"
        dl = 0 if trig != "with" else 250 + i * 330
        m.add(ring, "wheel", trig, delay=dl, dur=600, level="subtle")
        m.add(t, "rise_word" if m.on("standard") else "fade", "with", delay=dl + 200, dur=420, word_gap_pct=12, level="subtle")
        m.add(d, "fade", "with", delay=dl + 380, dur=400)
    rx0 = L + col_w + ring_d + 0.9
    ry = top + 0.1
    if lead:
        lt = c.text(rx0, ry, R - rx0, 3.6 if not callout else 1.5, lead, name="Lead", size=18,
                    min_size=14, color=c.s["text_secondary"], line_spacing=1.3)
        m.add(lt, "fade", "with", delay=300, dur=600, level="subtle")
        ry += lt.text_h + 0.35
    if callout:
        # a documented case beside the points: a glass card with its own label
        cw_ = R - rx0
        body_h = textfit.measure(plain(callout.get("text", "")), "body", 15, (cw_ - 0.6) * 72, 1.25).height_pt / 72
        ch_ = min(6.3 - ry, 0.3 + 0.42 + body_h + 0.35)
        card = c.panel(rx0, ry, cw_, ch_, name="Callout Card", radius=0.14)
        ct = c.text(rx0 + 0.3, ry + 0.3, cw_ - 0.6, 0.24, (callout.get("title") or "").upper(), name="Callout Title",
                    size=11, font_role="body_semibold", color=c.accent_text, spacing=1.4, max_lines=1, fit=False,
                    autofit=False, container=card.id) if callout.get("title") else None
        cb = c.text(rx0 + 0.3, ry + 0.72, cw_ - 0.6, ch_ - 0.95, callout.get("text", ""), name="Callout Text", size=15,
                    min_size=12, color=c.s["text"], line_spacing=1.25, container=card.id)
        m.add(card, "float_up", m.step if ctx.trigger == "click" else "after", dur=550, offset=0.02, level="subtle")
        m.stagger([ct, cb], "fade", first="with", gap=100, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ dot matrix (unit chart)
def _dots_path(xs: list[tuple[float, float]], r: float, w: float, h: float) -> str:
    """One <a:path> drawing every dot as a closed circle (EMU of the shape box)."""
    re_ = emu(r)
    parts = []
    for x, y in xs:
        cx, cy = emu(x), emu(y)
        parts.append(f'<a:moveTo><a:pt x="{cx + re_}" y="{cy}"/></a:moveTo>'
                     f'<a:arcTo wR="{re_}" hR="{re_}" stAng="0" swAng="21600000"/><a:close/>')
    return f'<a:path w="{emu(w)}" h="{emu(h)}">{"".join(parts)}</a:path>'


def dot_matrix(spec: dict, ctx: Ctx):
    rec = ctx.deck.add("dot_matrix", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    total = max(10, min(int(spec["total"]), 2400))
    count = max(0, min(int(spec.get("count", 0)), total))
    if int(spec["total"]) > 2400:
        ctx.warnings.append(f"slide {ctx.slide_no}: dot_matrix shows at most 2,400 dots - say what one dot stands for")
    gx, gy, gw, gh = 6.15, 2.45, R - 6.15, 3.75
    cols = max(1, round(math.sqrt(total * gw / gh)))
    rows = math.ceil(total / cols)
    pitch = min(gw / cols, gh / rows)
    rr = pitch * 0.31
    W, H = cols * pitch, rows * pitch
    ox = gx + (gw - W) / 2
    pts = [((k % cols) * pitch + pitch / 2, (k // cols) * pitch + pitch / 2) for k in range(total)]
    lit_color = c.s["risk"] if spec.get("color", "risk") == "risk" else c.s["accent"]
    base = c.custom_shape(ox, gy, W, H, _dots_path(pts[count:], rr, W, H), name="Dot Grid", role="diagram",
                          fill_raw=fx.shade_fill(c.s["text_muted"], 55), descr=f"{total} dots")
    lit = c.custom_shape(ox, gy, W, H, _dots_path(pts[:count], rr, W, H), name="Dot Grid Lit", role="diagram",
                         fill_raw=fx.shade_fill(lit_color), effects_raw=fx.effects(fx.glow(lit_color, 3, 35)) if c.dark else "",
                         descr=f"{count} highlighted dots") if count else None
    if lit is not None:
        lit.container = base.id
    cap = c.text(ox, gy + H + 0.12, W, 0.3, spec.get("caption", ""), name="Grid Caption", size=12, color=c.s["text_muted"],
                 max_lines=1) if spec.get("caption") else None
    # the number and what it means, left
    val = c.text(L, 2.35, 5.2, 1.4, spec["value"], name="Hero Number", role="title", number=True, size=96, min_size=60,
                 font_role="headline", color=c.s["accent"], max_lines=1, autofit=False, line_spacing=0.9)
    lab = c.text(L, 2.35 + val.text_h + 0.15, 5.0, 0.9, spec["label"], name="Number Label", size=20, min_size=15,
                 font_role="body_semibold", max_lines=3)
    ctxt = c.text(L, 2.35 + val.text_h + lab.text_h + 0.4, 5.0, 1.6, spec["context"], name="Context", size=16, min_size=13,
                  color=c.s["text_secondary"], line_spacing=1.25) if spec.get("context") else None
    frame_motion(m, kicker, head)
    m.add(val, "zoom_fade", "after", dur=800, scale_from=0.85, level="subtle")
    m.add(lab, "fade", "with", delay=250, dur=500, level="subtle")
    m.add(base, "fade", "with", delay=300, dur=900)
    m.add(lit, "wipe", "after", direction="left", dur=1600, level="subtle")      # the queue fills, dot by dot
    m.add(cap, "fade", "with", delay=400, dur=500)
    m.add(ctxt, "fade", "with", delay=300, dur=600)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ range bars
def range_bars(spec: dict, ctx: Ctx):
    if ctx.variant("range_bars", spec) == "faders":
        from . import relief
        return relief.range_faders(spec, ctx)
    rec = ctx.deck.add("range_bars", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    ranges = clamp_items(spec["ranges"], 2, 6, ctx, "range_bars.ranges")
    unit = spec.get("unit", "")
    vmax = float(spec.get("max") or max(float(r["max"]) for r in ranges) * 1.1)
    vmin = float(spec.get("min", 0))
    ticks = spec.get("ticks") or [vmin + (vmax - vmin) * k / 4 for k in range(5)]
    lx, lw = L, 3.3
    ax0, ax1 = L + lw + 0.3, R - 0.4
    top = max(2.5, (head.y + head.text_h + 0.55) if head is not None else 1.5)
    bottom = 5.75
    n = len(ranges)
    row = (bottom - top) / n
    X = lambda v: ax0 + (float(v) - vmin) / (vmax - vmin) * (ax1 - ax0)  # noqa: E731
    frame_motion(m, kicker, head)
    axis = c.line(ax0, bottom + 0.1, ax1, bottom + 0.1, name="Axis", color=c.s["rule"], width=1, role="decor")
    m.add(axis, "wipe", "after", direction="left", dur=600)
    for k, tv in enumerate(ticks):
        gl = c.line(X(tv), top - 0.1, X(tv), bottom + 0.1, name=f"Grid {k + 1}", color=c.s["rule"], width=0.5, alpha=45, role="decor")
        tl = c.text(X(tv) - 0.5, bottom + 0.18, 1.0, 0.26, f"{tv:g}", name=f"Tick {k + 1}", role="decor", size=11, align="ctr",
                    color=c.s["text_muted"], fit=False, autofit=False)
        m.add(gl, "fade", "with", delay=100 + k * 40, dur=400)
        m.add(tl, "fade", "with", delay=100 + k * 40, dur=400)
    if unit:
        ul = c.text(ax1 - 2.0, bottom + 0.48, 2.0, 0.26, unit + (f"  ·  {i18n.t('lower_better')}" if spec.get("lower_is_better") else ""),
                    name="Axis Unit", role="decor", size=11, align="r", color=c.s["text_muted"], fit=False, autofit=False)
        m.add(ul, "fade", "with", delay=300, dur=400)
    for i, r in enumerate(ranges):
        cy = top + row * i + row / 2
        hl = bool(r.get("highlight"))
        col = c.s["accent"] if hl else c.s["text_muted"]
        lab = c.text(lx, cy - 0.3, lw, 0.6, r["label"], name=f"Range {i + 1} Label", size=16 if not hl else 17, min_size=12,
                     font_role="body_semibold" if hl else "body", color=c.s["accent"] if hl else c.s["text"], anchor="ctr",
                     max_lines=2, align="r")
        x0, x1 = X(r["min"]), X(max(float(r["max"]), float(r["min"]) + (vmax - vmin) * 0.012))
        bh = 0.2 if hl else 0.14
        bar = c.shape("roundRect", x0, cy - bh / 2, x1 - x0, bh, name=f"Range {i + 1} Bar", role="diagram", fill=col,
                      adj={"adj": 50000}, overlap_ok=True)
        val = f'{r["min"]:g}-{r["max"]:g}{(" " + unit) if unit and len(unit) <= 3 else ""}' if r["min"] != r["max"] else f'{r["max"]:g}'
        vtxt = r.get("value", val)
        vw = max(1.3, textfit.width_pt(plain(vtxt), "body_semibold", 12) / 72 + 0.12)   # a longer value label keeps one line
        right = x1 < ax1 - vw - 0.1
        # no room after the bar: before it, unless that runs into the label column - then above the bar's end
        vx = x1 + 0.12 if right else (x0 - vw - 0.12 if x0 - vw - 0.12 >= ax0 else x1 - vw)
        vt = c.text(vx, cy - 0.32, vw, 0.26, vtxt, name=f"Range {i + 1} Value",
                    size=12, font_role="body_semibold", color=c.s["accent"] if hl else c.s["text_secondary"], max_lines=1,
                    align="l" if right else "r", fit=False, autofit=False)
        trig = m.step if (ctx.trigger == "click" and hl) else "with"
        dl = 0 if trig != "with" else 400 + i * 180
        m.add(lab, "fade", trig, delay=dl, dur=400, level="subtle")
        m.add(bar, "wipe", "with", delay=dl + 100, dur=700, direction="left", level="subtle")
        m.add(vt, "fade", "with", delay=dl + 600, dur=350)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ source page
def source_page(spec: dict, ctx: Ctx):
    """Show the thing: a real page from the source document with the key region framed."""
    rec = ctx.deck.add("source_page", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=5.3, max_lines=3)
    img = Path(spec["image"]) if spec.get("image") else None
    bx, by, bw, bh = 6.35, 1.0, R - 6.35, 5.3
    if img is None or not img.exists():
        ctx.warnings.append(f"slide {ctx.slide_no}: source_page image not found: {spec.get('image')}")
        page = c.panel(bx, by, bw, bh, name="Page")
        px, py, pw, ph = bx, by, bw, bh
    else:
        from PIL import Image
        with Image.open(img) as im:
            iw, ih = im.size
        crop = spec.get("crop")                       # [x, y, w, h] fractions of the page
        if crop:
            iw, ih = iw * crop[2], ih * crop[3]
        s_ = min(bw / iw, bh / ih)
        pw, ph = iw * s_, ih * s_
        px, py = bx + (bw - pw) / 2, by + (bh - ph) / 2
        frame = c.panel(px - 0.12, py - 0.12, pw + 0.24, ph + 0.24, name="Page Frame")
        cr = (crop[0], crop[1], 1 - crop[0] - crop[2], 1 - crop[1] - crop[3]) if crop else None
        page = c.picture(img, px, py, pw, ph, name="Page", crop=cr, role="image",
                         descr=spec.get("alt", "Page from the source document"))
        page.container = frame.id
        m.add(frame, "float_up", "after", dur=700, offset=0.02, level="subtle")
    focus = spec.get("focus")
    fr = tag = None
    if focus:
        fx0, fy0, fw0, fh0 = focus
        if spec.get("crop"):
            cx0, cy0, cw0, ch0 = spec["crop"]
            fx0, fy0, fw0, fh0 = (fx0 - cx0) / cw0, (fy0 - cy0) / ch0, fw0 / cw0, fh0 / ch0
        X, Y, Wf, Hf = px + fx0 * pw, py + fy0 * ph, fw0 * pw, fh0 * ph
        fr = c.shape("roundRect", X - 0.06, Y - 0.06, Wf + 0.12, Hf + 0.12, name="Focus Frame", role="decor", overlap_ok=True,
                     adj={"adj": 9000}, line_raw=c.line_xml(c.s["accent"], 3.0),
                     effects_raw=fx.effects(fx.glow(c.s["accent"], 6, 40)) if c.dark else fx.effects(fx.shadow("sm", "002C28")))
        if spec.get("tag"):
            label = spec["tag"]
            tw = min(bw, 0.13 * len(label) + 0.6)
            ty = Y - 0.62 if Y - 0.62 > by else Y + Hf + 0.2
            tx = min(max(X, bx), R - tw)
            tag = c.shape("roundRect", tx, ty, tw, 0.42, name="Focus Tag", role="panel", fill=c.s["accent"], adj={"adj": 50000})
            tt = c.text(tx, ty, tw, 0.42, label, name="Focus Tag Label", size=13, font_role="body_bold",
                        color="000000" if c.dark else "FFFFFF", align="ctr", anchor="ctr", fit=False, autofit=False,
                        container=tag.id)
            tag.meta["label"] = tt.id
            tag.overlap_ok = tt.overlap_ok = True        # the tag annotates the page on purpose
    text_top = max(2.4, (head.y + head.text_h + 0.4) if head is not None else 1.4)
    body = c.text(L, text_top, 5.2, 6.2 - text_top, spec["text"], name="Body", size=17, min_size=13,
                  color=c.s["text_secondary"], line_spacing=1.3) if spec.get("text") else None
    frame_motion(m, kicker, head)
    m.add(page, "zoom_fade", "with" if img and img.exists() else "after", delay=200, dur=1600, scale_from=0.96, level="subtle")
    m.add(body, "fade", "with", delay=400, dur=600, level="subtle")
    m.add(fr, "zoom_fade", "after", dur=600, scale_from=1.25, level="subtle")     # the frame lands on the evidence
    if tag is not None:
        m.add(tag, "float_up", "with", delay=250, dur=500, level="subtle")
        m.add(next(e for e in c.elements if e.id == tag.meta["label"]), "fade", "with", delay=350, dur=300, level="subtle")
    source_line(rec, spec.get("source"))
    return rec
