"""Real product captures on a stage, and the stepped deployment diagram.

screen      - the user's screenshots or screen recordings, framed on the look's stage. Videos are
              embedded natively (poster frame, In Click Sequence play, click-to-pause) and, on the
              play click, glide up to fill the slide so a recording reads at full size.
build_step  - one step of a rollout: a progress rail across the top, a diagram that gains its
              new parts (nodes around the Cato SASE Platform, capability rows inside it) and a panel
              saying what the team does and gets. Consecutive steps share names, so Morph keeps
              the diagram still and only the new parts arrive.
"""
from __future__ import annotations

from pathlib import Path

from ...animate.engine import Effect, MediaNode
from .. import fx, i18n, living, mediaprobe, textfit
from ..canvas import PT_PER_IN, Element, plain
from ..icons import find as find_icon
from .base import CW, L, R, SRC_Y, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line

SLIDE_W, SLIDE_H = 13.333, 7.5
STAGE_BOTTOM = 6.72                  # the stage (and its frame) ends above the footer band


def _px(path: Path) -> tuple[int, int]:
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def _fit(aspect: float, x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
    """The largest box of this aspect inside the area, centred."""
    w, h = x1 - x0, y1 - y0
    if w / h > aspect:
        bw, bh = h * aspect, h
    else:
        bw, bh = w, w / aspect
    return x0 + (w - bw) / 2, y0 + (h - bh) / 2, bw, bh


def _frame(c, x, y, w, h, *, name: str, pad: float = 0.07, overlap_ok: bool = False) -> Element:
    """The stage: the look's panel material a hair larger than the capture, with a lit rim."""
    fr = c.panel(x - pad, y - pad, w + 2 * pad, h + 2 * pad, name=name, radius=0.14, overlap_ok=overlap_ok)
    return fr


def _tag(c, x, y, text: str, *, name: str, container: int | None) -> tuple[Element, Element]:
    """A small glass chip naming a capture (top-left of its frame)."""
    m = textfit.measure(plain(text).upper(), "body_semibold", 10.5, 99 * PT_PER_IN, 1.0, 0.6)
    w = m.width_pt / PT_PER_IN + 0.4
    chip = c.shape("roundRect", x, y, w, 0.3, name=name, role="panel", adj={"adj": 50000}, container=container,
                   fill_raw=fx.linear([("002C28", 0, 80), ("000000", 100, 72)], 90), line_raw=c.line_xml(c.s["accent"], 0.75, alpha=70),
                   effects_raw=fx.effects(fx.glow(c.s["accent"], 4, 25), fx.shadow("md")))
    chip.fill = "0A0A0A"
    t = c.text(x + 0.17, y + 0.05, w - 0.3, 0.2, text.upper(), name=f"{name} Text", size=10.5, font_role="body_semibold",
               color=c.s["accent"], spacing=0.6, fit=False, autofit=False, container=chip.id)
    return chip, t


def _callout(c, sx, sy, sw, sh, i: int, co: dict, container: int) -> tuple[Element, Element, Element, Element]:
    """A numbered marker on the capture and a glass chip beside it carrying the note."""
    px, py = sx + sw * float(co.get("x", 0.5)), sy + sh * float(co.get("y", 0.5))
    d = 0.36
    marker = c.ring(px, py, d, name=f"Callout {i + 1} Marker", kind="disc", color=c.s["accent"], role="diagram")[0]
    marker.container = container
    num = c.text(px - d / 2, py - 0.12, d, 0.24, str(i + 1), name=f"Callout {i + 1} Number", size=12, font_role="headline",
                 color=c.ink(), align="ctr", anchor="ctr", fit=False, autofit=False, container=marker.id)
    text = co["text"]
    m = textfit.measure(plain(text), "body_semibold", 11, 3.0 * PT_PER_IN, 1.1)
    cw = min(3.3, m.width_pt / PT_PER_IN + 0.4)
    ch = m.height_pt / PT_PER_IN + 0.18
    left = co.get("side", "right" if co.get("x", 0.5) < 0.62 else "left") == "left"
    cx = px - d / 2 - 0.1 - cw if left else px + d / 2 + 0.1
    cy = py - ch / 2
    chip = c.shape("roundRect", cx, cy, cw, ch, name=f"Callout {i + 1} Chip", role="panel", adj={"adj": 30000},
                   # a Dark Grey sheen on the top edge over black (the old #1C1C1C top was off the Brand Hub palette)
                   container=container, fill_raw=fx.linear([("464646", 0, 86), ("000000", 55, 84), ("000000", 100, 80)], 90),
                   line_raw=c.line_xml(c.s["accent"], 0.75, alpha=60), effects_raw=fx.effects(fx.shadow("lg")))
    chip.fill = "0A0A0A"
    t = c.text(cx + 0.2, cy + 0.09, cw - 0.36, ch - 0.16, text, name=f"Callout {i + 1} Text", size=11, min_size=10.5,
               font_role="body_semibold", color="FFFFFF", container=chip.id, line_spacing=1.1)
    return marker, num, chip, t


def screen(spec: dict, ctx: Ctx):
    """One or two real captures (screenshots or a screen recording) on the look's stage."""
    rec = ctx.deck.add("screen", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=CW, max_lines=1, size=30)
    top = 1.52 if kicker else 1.3
    video = spec.get("video")
    images = spec.get("images") or ([spec["image"]] if spec.get("image") else [])
    points = clamp_items(spec.get("points", []), 0, 3, ctx, "screen.points")
    x0 = L
    side = None
    if points or spec.get("text"):
        x0 = L + 3.35                                   # a story column on the left
        side = (L, top + 0.1, 3.0)
    frame_motion(m, kicker, head)
    on_top: list[int] = []
    # the source sits under the story column when it fits there; otherwise the stage stops above the source line
    src = spec.get("source")
    src_narrow = bool(side and src and textfit.width_pt(f"{i18n.t('source')}: {plain(src)}", "body", 9) / 72 <= 3.0)
    bottom = SRC_Y - 0.1 if src and not src_narrow else STAGE_BOTTOM

    if video and Path(video).exists():
        vp = Path(video)
        info = mediaprobe.probe(str(vp))
        poster = Path(spec["poster"]) if spec.get("poster") and Path(spec["poster"]).exists() else mediaprobe.poster(vp)
        if poster is None:
            raise SystemExit(f"slide {ctx.slide_no}: video {vp.name} needs a poster: image (ffmpeg not found)")
        pw, ph = (info["w"], info["h"]) if info["w"] else _px(poster)
        sx, sy, sw, sh = _fit(pw / ph, x0, top, R, bottom)
        frame = _frame(c, sx, sy, sw, sh, name="Screen Frame")
        vid = c.video(vp, sx, sy, sw, sh, name=f"Video: {vp.stem}", poster=poster, geometry="roundRect",
                      adj={"adj": int(0.07 / min(sw, sh) * 100000)}, duration_ms=info["duration_ms"] or None,
                      descr=spec.get("alt", f"Screen recording: {plain(spec.get('headline', vp.stem))}"))
        vid.container = frame.id
        rec.embedded_media.append(vp.name)
        rec.meta["video"] = {"file": vp.name, "duration_ms": info["duration_ms"], "px": [pw, ph], "bytes": vp.stat().st_size}
        m.add(frame, "fade", "after", dur=500, level="subtle")
        m.add(vid, "zoom_fade", "with", delay=120, dur=700, scale_from=0.96, level="subtle")
        start = spec.get("start", "click")
        trig = "click" if start == "click" else "after"
        dur = info["duration_ms"] or 60000
        badge = []
        if start == "click":
            # a play mark on the poster (and in the PDF): it says 'this is a video' and leaves on the play click
            bx, by = sx + sw / 2, sy + sh / 2
            ring_b = c.shape("ellipse", bx - 0.46, by - 0.46, 0.92, 0.92, name="Play Badge", role="decor", overlap_ok=True,
                             fill_raw=fx.linear([("002C28", 0, 64), ("000000", 100, 55)], 90), line_raw=c.line_xml(c.s["accent"], 1.5),
                             effects_raw=fx.effects(fx.glow(c.s["accent"], 8, 35)))
            glyph = c.shape("triangle", bx - 0.13, by - 0.15, 0.34, 0.3, rot=90, name="Play Glyph", role="decor",
                            overlap_ok=True, fill=c.s["accent"])
            badge = [ring_b, glyph]
            m.add(ring_b, "zoom_fade", "with", delay=500, dur=500, scale_from=0.6, level="subtle")
            m.add(glyph, "fade", "with", delay=650, dur=350, level="subtle")
        if spec.get("zoom", True):
            # the play click lifts the recording out of its frame to fill the slide, then it plays
            s = min(SLIDE_W / sw, SLIDE_H / sh)
            dx = (SLIDE_W / 2 - (sx + sw / 2)) / SLIDE_W
            dy = (SLIDE_H / 2 - (sy + sh / 2)) / SLIDE_H
            rec.plan.add(Effect(vid.id, "grow", trig, dur_ms=900, scale_by=round(s, 4), is_text_shape=False))
            rec.plan.add(Effect(vid.id, "travel", "with", dur_ms=900, path=f"M 0 0 L {dx:.4f} {dy:.4f} E", is_text_shape=False))
            for b in badge:
                rec.plan.add(Effect(b.id, "fade_out", "with", dur_ms=300))
            rec.plan.add(Effect(vid.id, "media_play", "with", delay_ms=700, dur_ms=dur, is_text_shape=False))
            on_top += [vid.id] + [b.id for b in badge]       # the badge stays over the poster until it leaves
        else:
            rec.plan.add(Effect(vid.id, "media_play", trig, dur_ms=dur, is_text_shape=False))
            for b in badge:
                rec.plan.add(Effect(b.id, "fade_out", "with", dur_ms=300))
        rec.plan.media.append(MediaNode(vid.id, volume=int(spec.get("volume", 80)), loop=bool(spec.get("loop", False)),
                                        fullscreen=bool(spec.get("fullscreen", False))))
        main = (vid, sx, sy, sw, sh)
    else:
        if video:
            ctx.warnings.append(f"slide {ctx.slide_no}: video not found: {video}")
        imgs = [Path(p) for p in images if Path(p).exists()]
        if len(imgs) < len(images):
            ctx.warnings.append(f"slide {ctx.slide_no}: {len(images) - len(imgs)} screenshot(s) not found")
        labels = spec.get("labels", [])
        if len(imgs) >= 2:
            # two captures, cascaded: the second overlaps the first's lower right, both framed
            a, b = imgs[:2]
            aw, ah = _px(a)
            bw_, bh_ = _px(b)
            w1 = (R - x0) * 0.66
            h1 = w1 * ah / aw
            if top + h1 > bottom - 1.2:
                h1 = bottom - 1.2 - top
                w1 = h1 * aw / ah
            w2 = (R - x0) * 0.62
            h2 = w2 * bh_ / bw_
            if h2 > bottom - top - 1.4:
                h2 = bottom - top - 1.4
                w2 = h2 * bw_ / bh_
            pos = [(x0 + 0.07, top + 0.07, w1, h1), (R - 0.07 - w2, bottom - 0.07 - h2, w2, h2)]
            shots = []
            for k, (p, (px_, py_, pw_, ph_)) in enumerate(zip((a, b), pos)):
                fr = _frame(c, px_, py_, pw_, ph_, name=f"Screen Frame {k + 1}", overlap_ok=k == 1)
                pic = c.image_cover(p, px_, py_, pw_, ph_, name=f"Screenshot: {p.stem}", geometry="roundRect",
                                    adj={"adj": int(0.07 / min(pw_, ph_) * 100000)}, overlap_ok=k == 1,
                                    descr=(spec.get("alts") or [None, None])[k] or f"Product screenshot: {p.stem}")
                pic.container = fr.id
                tag = _tag(c, px_ + 0.16, py_ + 0.16, labels[k], name=f"Screen Tag {k + 1}", container=pic.id) \
                    if k < len(labels) else (None, None)
                if k == 1:
                    for e in (fr, pic) + tuple(x for x in tag if x):
                        e.overlap_ok = True
                shots.append((fr, pic, tag))
            for k, (fr, pic, tag) in enumerate(shots):
                kind = "fade" if k == 0 else "float_up"
                m.add(fr, kind, "after", delay=0 if k == 0 else 150, dur=600, level="subtle", offset=0.03)
                m.add(pic, kind, "with", delay=100, dur=600, level="subtle", offset=0.03)
                m.stagger([t for t in tag if t], "fade", first="with", gap=60, dur=300)
            main = None
        elif imgs:
            p = imgs[0]
            pw, ph = _px(p)
            sx, sy, sw, sh = _fit(pw / ph, x0, top, R, bottom)
            frame = _frame(c, sx, sy, sw, sh, name="Screen Frame")
            pic = c.picture(p, sx, sy, sw, sh, name=f"Screenshot: {p.stem}", geometry="roundRect",
                            adj={"adj": int(0.07 / min(sw, sh) * 100000)},
                            descr=spec.get("alt", f"Product screenshot: {plain(spec.get('headline', p.stem))}"))
            pic.container = frame.id
            pic.meta["effective_dpi"] = pw / sw
            m.add(frame, "fade", "after", dur=500, level="subtle")
            m.add(pic, "zoom_fade", "with", delay=120, dur=700, scale_from=0.96, level="subtle")
            if labels:
                for e in _tag(c, sx + 0.16, sy + 0.16, labels[0], name="Screen Tag 1", container=pic.id):
                    m.add(e, "fade", "with", delay=400, dur=300)
            main = (pic, sx, sy, sw, sh)
        else:
            ctx.warnings.append(f"slide {ctx.slide_no}: screen has no capture - a labelled placeholder was used")
            sx, sy, sw, sh = _fit(16 / 9, x0, top, R, bottom)
            frame = _frame(c, sx, sy, sw, sh, name="Screen Frame")
            ph_ = c.text(sx, sy, sw, sh, "Product screenshot", name="Screenshot Placeholder", role="decor", size=16,
                         color=c.s["text_muted"], align="ctr", anchor="ctr", container=frame.id)
            m.add(frame, "fade", "after", dur=500, level="subtle")
            main = None
        if main and spec.get("zoom"):
            el, sx, sy, sw, sh = main
            s = min(SLIDE_W / sw, SLIDE_H / sh)
            dx = (SLIDE_W / 2 - (sx + sw / 2)) / SLIDE_W
            dy = (SLIDE_H / 2 - (sy + sh / 2)) / SLIDE_H
            rec.plan.add(Effect(el.id, "grow", "click", dur_ms=900, scale_by=round(s, 4), is_text_shape=False))
            rec.plan.add(Effect(el.id, "travel", "with", dur_ms=900, path=f"M 0 0 L {dx:.4f} {dy:.4f} E", is_text_shape=False))
            on_top.append(el.id)

    # numbered notes on the capture (screenshots only: a recording zooms over them)
    if main and not video:
        el, sx, sy, sw, sh = main
        for i, co in enumerate(clamp_items(spec.get("callouts", []), 0, 4, ctx, "screen.callouts")):
            marker, num, chip, t = _callout(c, sx, sy, sw, sh, i, co, el.id)
            m.add(marker, "zoom_fade", m.step, dur=400, scale_from=0.3, level="subtle")
            m.add(num, "fade", "with", delay=80, dur=300, level="subtle")
            m.add(chip, "float_up", "with", delay=120, dur=450, level="subtle", offset=0.02)
            m.add(t, "fade", "with", delay=200, dur=400, level="subtle")

    # the story column
    if side:
        lx, y, lw = side
        if spec.get("text"):
            t = c.text(lx, y, lw, 1.5, spec["text"], name="Lead", size=16, min_size=12, color=c.s["text_secondary"],
                       line_spacing=1.25, max_lines=6)
            m.add(t, "fade", "after", dur=500, level="subtle")
            y += t.text_h + 0.35
        for i, p_ in enumerate(points):
            mark = c.ring(lx + 0.17, y + 0.17, 0.34, name=f"Point {i + 1} Marker", color=c.s["brand"], thickness=0.12,
                          role="diagram")[0]
            tt = c.text(lx + 0.5, y + 0.02, lw - 0.5, 0.6, p_["title"] if isinstance(p_, dict) else p_,
                        name=f"Point {i + 1} Title", size=15, min_size=12, font_role="body_semibold", max_lines=2)
            y2 = y + 0.02 + tt.text_h + 0.06
            tx = None
            if isinstance(p_, dict) and p_.get("text"):
                tx = c.text(lx + 0.5, y2, lw - 0.5, 0.75, p_["text"], name=f"Point {i + 1} Text", size=12, min_size=10.5,
                            color=c.s["text_secondary"], max_lines=3)
                y2 += tx.text_h
            m.add(mark, "zoom_fade", "after", dur=400, scale_from=0.4, level="subtle")
            m.stagger([tt, tx], "float_up", first="with", gap=90, dur=450, level="subtle")
            y = y2 + 0.32
    if on_top:
        rec.meta["on_top"] = on_top                     # stays above chrome added later (progress line)
    source_line(rec, src, w=3.1 if src_narrow else 9.5)
    return rec


# ------------------------------------------------------------------ build_step
COL_W = 2.38          # node column width: a 10.5pt label of ~2.2in on one line
GAP = 0.25
LEFT_X = L
HUB_X, HUB_W = L + COL_W + GAP, 2.86
RIGHT_X = HUB_X + HUB_W + GAP
DIAG_TOP, DIAG_BOTTOM = 2.27, 6.5
SLOTS = 6
PANEL_X = RIGHT_X + COL_W + 0.4
PANEL_W = R - PANEL_X


def _slot_y(slot: int, span: int = 1) -> tuple[float, float]:
    pitch = (DIAG_BOTTOM - DIAG_TOP) / SLOTS
    y = DIAG_TOP + slot * pitch
    return y, pitch * span - 0.1


def _lit_panel(c, x, y, w, h, *, name: str) -> Element:
    """The part this step adds: dark glass with an accent rim and the look's glow."""
    el = c.shape("roundRect", x, y, w, h, name=name, role="panel", adj={"adj": int(0.1 / min(w, h) * 100000)},
                 fill_raw=fx.linear([("003E34", 0, 92), ("002C28", 100, 92)], 90),
                 line_raw=c.line_xml(c.s["accent"], 1.25, alpha=90),
                 effects_raw=fx.effects(fx.glow(c.s["accent"], 7, 32) if c.dark else "", fx.shadow("lg")))
    el.fill = "002C28"
    el.meta["material"] = "lit"
    return el


def build_step(spec: dict, ctx: Ctx):
    """One step of a rollout, drawn so consecutive steps Morph: the rail fills, new parts glow in."""
    rec = ctx.deck.add("build_step", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec, w=CW, max_lines=1, size=30)
    frame_motion(m, kicker, head)

    # 1 progress rail -------------------------------------------------------------------------
    steps = spec.get("steps", [])
    cur = int(spec.get("current", 0))
    rail = []
    lit_parts = []
    if steps:
        n = len(steps)
        pitch = CW / n
        ry = 1.6
        xs = [L + pitch * (i + 0.5) for i in range(n)]
        track = c.line(xs[0], ry, xs[-1], ry, name="Step Track", color=c.s["rule"], width=1.0, role="decor")
        rail.append(track)
        if cur >= 1:
            prog = c.shape("rect", xs[0], ry - 0.018, max(0.02, xs[min(cur, n) - 1] - xs[0]), 0.036, name="Step Progress",
                           role="decor", overlap_ok=True, fill_raw=fx.linear([(c.s["brand"], 0, None), (c.s["accent"], 100, None)], 0),
                           line_raw="<a:ln><a:noFill/></a:ln>", effects_raw=fx.effects(fx.glow(c.s["accent"], 4, 40)))
            lit_parts.append(prog)
        for i, (x, label) in enumerate(zip(xs, steps)):
            k = i + 1
            state = "current" if k == cur else ("done" if k < cur else "next")
            d = 0.3 if state == "current" else 0.24
            if state == "current":
                dot = c.ring(x, ry, d, name=f"Step Dot {k}", kind="disc", color=c.s["accent"], role="diagram")[0]
                num_color = c.ink()
            elif state == "done":
                dot = c.ring(x, ry, d, name=f"Step Dot {k}", kind="disc", color=c.s["brand"], role="diagram")[0]
                num_color = "FFFFFF"
            else:
                dot = c.shape("ellipse", x - d / 2, ry - d / 2, d, d, name=f"Step Dot {k}", role="diagram",
                              fill_raw=fx.linear([("002C28", 0, 92), ("000000", 100, 88)], 90) if c.dark else
                              fx.linear([("FFFFFF", 0, None), ("F0F0F0", 100, None)], 90),
                              line_raw=c.line_xml(c.s["rule"], 1.0), effects_raw="<a:effectLst/>")
                dot.fill = "000000" if c.dark else "F0F0F0"
                num_color = c.s["text_secondary"]          # the muted grey fell to 3.5:1 on the black dot
            dot.overlap_ok = True
            num = c.text(x - d / 2, ry - 0.09, d, 0.18, str(k), name=f"Step Num {k}", size=10.5 if state != "current" else 11,
                         font_role="body_semibold", color=num_color, align="ctr", anchor="ctr", fit=False, autofit=False,
                         container=dot.id)
            lab = c.text(x - pitch / 2 + 0.03, ry + 0.2, pitch - 0.06, 0.37, label, name=f"Step Label {k}", size=10.5,
                         min_size=10.5, font_role="body_semibold" if state == "current" else "body",
                         color=c.s["accent"] if state == "current" else (c.s["text_secondary"] if state == "done" else c.s["text_muted"]),
                         align="ctr", max_lines=2, line_spacing=1.0)
            rail += [dot, num, lab]

    # 2 hub: the Cato SASE Platform and what is switched on inside it ---------------------------
    hub = spec.get("hub", {})
    hp = c.panel(HUB_X, DIAG_TOP, HUB_W, DIAG_BOTTOM - DIAG_TOP - 0.1, name="Hub Panel", radius=0.16)
    ring = c.ring(HUB_X + 0.36, DIAG_TOP + 0.36, 0.42, name="Hub Ring", role="ring", thickness=0.22)[0]
    ring.container = hp.id
    title, tw = (hub.get("title") or "Cato SASE Platform").upper(), HUB_W - 0.78
    track = 1.2                                     # small caps tighten their tracking before they shrink or wrap
    while track > 0 and textfit.width_pt(title, "body_semibold", 11, track) / 72 > tw - 0.12:
        track = round(track - 0.2, 1)
    htitle = c.text(HUB_X + 0.68, DIAG_TOP + 0.24, tw, 0.24, title,
                    name="Hub Title", size=11, font_role="body_semibold", color=c.s["accent"], spacing=track, fit=True,
                    min_size=10.5, max_lines=1, container=hp.id)
    y = DIAG_TOP + 0.74
    hsub = None
    if hub.get("subtitle"):
        hsub = c.text(HUB_X + 0.2, y, HUB_W - 0.4, 0.24, hub["subtitle"], name="Hub Subtitle", size=11,
                      font_role="body_semibold", color=c.s["text"], max_lines=1, container=hp.id)
        y += 0.32
    rows_old, rows_new = [], []
    foot_h = 0.46
    foot_y = DIAG_BOTTOM - 0.1 - 0.16 - foot_h
    rows = hub.get("rows", [])
    avail = foot_y - 0.12 - y
    rh = min(0.34, (avail - 0.06 * max(0, len(rows) - 1)) / max(1, len(rows)))
    for i, r in enumerate(rows):
        r = r if isinstance(r, dict) else {"text": r}
        new = bool(r.get("new"))
        pill = c.shape("roundRect", HUB_X + 0.14, y, HUB_W - 0.28, rh, name=f"Hub Row {plain(r['text'])}", role="panel",
                       adj={"adj": 50000}, container=hp.id,
                       fill_raw=fx.linear([(c.s["brand"], 0, 85 if c.dark else None), ("005543", 100, 85 if c.dark else None)], 90)
                       if new else (fx.linear([("FFFFFF", 0, 9), ("FFFFFF", 100, 4)], 90) if c.dark else
                                    fx.linear([("F0F0F0", 0, None), ("F0F0F0", 100, 80)], 90)),
                       line_raw=c.line_xml(c.s["accent"], 0.75, alpha=80) if new else
                       (c.line_xml("FFFFFF", 0.5, alpha=14) if c.dark else c.line_xml(c.s["panel_line"], 0.5)),
                       effects_raw=fx.effects(fx.glow(c.s["accent"], 5, 30)) if new and c.dark else "<a:effectLst/>")
        pill.fill = ("0E5A48" if c.dark else "128461") if new else ("0F1716" if c.dark else "F0F0F0")
        t = c.text(HUB_X + 0.2, y + (rh - 0.18) / 2, HUB_W - 0.4, 0.2, r["text"], name=f"Hub Row Text {plain(r['text'])}",
                   size=10.5, min_size=10.5, font_role="body_semibold" if new else "body",
                   color="FFFFFF" if new else c.s["text"], align="ctr", max_lines=1, container=pill.id)  # full ink on a grey row
        (rows_new if new else rows_old).append((pill, t))
        y += rh + 0.06
    foot = None
    if hub.get("footer", "Cato Management Application"):
        fp = c.shape("roundRect", HUB_X + 0.2, foot_y, HUB_W - 0.4, foot_h, name="Hub Footer", role="panel",
                     adj={"adj": 50000}, container=hp.id,
                     fill_raw=fx.linear([("002C28", 0, 76 if c.dark else None), ("000000" if c.dark else "003E34", 100, 70 if c.dark else None)], 90),
                     line_raw=c.line_xml(c.s["brand"], 1.0), effects_raw="<a:effectLst/>")
        fp.fill = "050A09" if c.dark else "002C28"
        ft = c.text(HUB_X + 0.3, foot_y + (foot_h - 0.2) / 2, HUB_W - 0.6, 0.22, hub.get("footer", "Cato Management Application"),
                    name="Hub Footer Text", size=10.5, min_size=10.5, font_role="body_semibold", color="FFFFFF", align="ctr",
                    max_lines=1, container=fp.id)
        foot = (fp, ft)

    # 3 nodes around the hub ------------------------------------------------------------------
    by_id = {}
    nodes_old, nodes_new = [], []
    for nd in spec.get("nodes", []):
        side = nd.get("side", "left")
        x = LEFT_X if side == "left" else RIGHT_X
        span = int(nd.get("span", 1))
        ny, nh = _slot_y(int(nd.get("slot", 0)), span)
        nid = nd.get("id") or plain(nd["title"])
        new = bool(nd.get("new"))
        box = _lit_panel(c, x, ny, COL_W, nh, name=f"Node {nid}") if new else \
            c.panel(x, ny, COL_W, nh, name=f"Node {nid}", radius=0.1)
        parts = [box]
        tx = x + 0.1
        icon = nd.get("icon")
        if icon:
            iname = find_icon(icon, "dark" if c.dark else "light")
            if iname:
                ic = c.icon(iname, x + 0.12, ny + min(0.14, (nh - 0.32) / 2), 0.32, label=nd["title"], el_name=f"Node {nid} Icon")
                ic.container = box.id
                parts.append(ic)
                tx = x + 0.54
        tw = x + COL_W - 0.07 - tx
        lines = len(textfit.wrap(plain(nd["title"]), "body_semibold", 11, tw * PT_PER_IN))
        tt = c.text(tx, ny + 0.09, tw, 0.2 * lines, nd["title"], name=f"Node {nid} Title", size=11, min_size=10.5,
                    font_role="body_semibold", color="FFFFFF" if new or c.dark else c.s["text"], max_lines=2, line_spacing=1.0,
                    container=box.id)
        parts.append(tt)
        if nd.get("text"):
            yy = ny + 0.09 + tt.text_h + 0.04
            body = c.text(tx, yy, tw, max(0.18, ny + nh - 0.06 - yy), nd["text"], name=f"Node {nid} Text", size=10.5,
                          min_size=10.5, color=c.s["accent_soft"] if new else c.s["text_secondary"], line_spacing=1.05,
                          container=box.id)
            parts.append(body)
        by_id[nid] = (box, side, ny, nh)
        (nodes_new if new else nodes_old).append((nd, parts))

    # 4 links: node -> hub (horizontal), or node -> node in the same column (vertical) -------
    links_old, links_new = [], []
    for nd, parts in nodes_old + nodes_new:
        nid = nd.get("id") or plain(nd["title"])
        target = nd.get("link", "hub")
        if not target or target == "none":
            continue
        box, side, ny, nh = by_id[nid]
        new = bool(nd.get("new"))
        col = c.s["accent"] if new else c.s["brand"]
        if target == "hub":
            yc = ny + nh / 2
            x1, x2 = (LEFT_X + COL_W, HUB_X) if side == "left" else (RIGHT_X, HUB_X + HUB_W)
            path = living.Path.line((x1, yc), (x2, yc))
            ln = living.link(c, path, name=f"Link {nid}", color=col, width=1.5 if new else 1.25)
        elif target in by_id:
            tb, tside, ty, th = by_id[target]
            xc = (LEFT_X if side == "left" else RIGHT_X) + COL_W / 2
            ya, yb = (ny + nh, ty) if ty > ny else (ty + th, ny)
            path = living.Path.line((xc, ya), (xc, yb))
            ln = living.link(c, path, name=f"Link {nid}", color=col, width=1.5 if new else 1.25, tail="triangle")
        else:
            continue
        ln.meta["new"] = new
        (links_new if new else links_old).append(ln)

    # 5 the step panel: what the team does, what it gets --------------------------------------
    c.line(PANEL_X - 0.21, DIAG_TOP + 0.05, PANEL_X - 0.21, DIAG_BOTTOM - 0.15, name="Panel Divider", color=c.s["rule"],
           width=0.75, role="decor")
    pnl = spec.get("panel", {})
    py = DIAG_TOP - 0.02
    plabel = None
    if pnl.get("label"):                   # optional: the kicker and the rail already say which step this is
        plabel = c.text(PANEL_X, py, PANEL_W, 0.22, pnl["label"].upper(), name="Panel Label", size=10.5,
                        font_role="body_semibold", color=c.s["accent"], spacing=1.4, fit=False, autofit=False)
        py += 0.3
    ptitle = c.text(PANEL_X, py, PANEL_W, 0.6, pnl.get("title", ""), name="Panel Title", size=17, min_size=14,
                    font_role="body_semibold", color=c.s["text"], max_lines=2, line_spacing=1.05) if pnl.get("title") else None
    if ptitle:
        py += ptitle.text_h + 0.2
    sections = pnl.get("sections", [])
    # one type size for every section: the largest at which all of them fit the panel
    avail = DIAG_BOTTOM - 0.05 - py - 0.28 * len(sections) - 0.14 * max(0, len(sections) - 1)
    bw = (PANEL_W - 0.28) * PT_PER_IN

    def _h(sec, pt):
        return textfit.measure("\n".join(plain(i) for i in sec.get("items", [])), "body", pt, bw, 1.08, 0, 3).height_pt / PT_PER_IN
    size = next((pt for pt in (12, 11.5, 11, 10.5) if sum(_h(s_, pt) + 0.04 for s_ in sections) <= avail), 10.5)
    if sum(_h(s_, size) + 0.04 for s_ in sections) > avail:
        ctx.warnings.append(f"slide {ctx.slide_no}: build_step panel text does not fit at 10.5pt - shorten the items")
    sec_els = []
    for k, s_ in enumerate(sections, 1):
        lab = c.text(PANEL_X, py, PANEL_W, 0.22, s_.get("label", "").upper(), name=f"Panel Section {k} Label", size=10.5,
                     font_role="body_semibold", color=c.s["accent_soft"] if c.dark else c.accent_text, spacing=1.2, fit=False,
                     autofit=False)
        py += 0.28
        body = c.text(PANEL_X, py, PANEL_W, _h(s_, size) + 0.04, s_.get("items", []), name=f"Panel Section {k} Items",
                      size=size, min_size=size, color=c.s["text_secondary"], bullet="•", line_spacing=1.08, space_after_pt=3)
        py += body.text_h + 0.14
        sec_els.append((lab, body))

    # 6 motion: the frame is present, then what this step adds arrives in reading order -----
    m.stagger(rail + lit_parts, "fade", first="after", gap=0, dur=500)
    hub_old = [hp, ring, htitle, hsub] + [e for pr in rows_old for e in pr] + (list(foot) if foot else [])
    m.stagger(hub_old, "fade", first="with", gap=0, dur=500)
    m.stagger([e for _, ps in nodes_old for e in ps] + links_old, "fade", first="with", gap=0, dur=500)
    # what is already running carries traffic into the cloud from the moment the slide lands
    for k, ln in enumerate(links_old):
        living.packets(c, m, ln.path, name=f"{ln.name} Traffic", color=c.s["brand"] if not c.dark else c.s["accent"],
                       size=0.1, speed=1.6, rest=900 + 170 * k, delay=600 + 230 * k, t0=0.3 + 0.15 * (k % 3))
    for pill, t in rows_new:
        m.add(pill, "wipe", "after", dur=450, direction="left", level="subtle")
        m.add(t, "fade", "with", delay=150, dur=350, level="subtle")
    for (nd, parts), ln in zip(nodes_new, links_new + [None] * len(nodes_new)):
        m.add(parts[0], "zoom_fade", "after", dur=550, scale_from=0.85, level="subtle")
        m.stagger(parts[1:], "fade", first="with", gap=60, dur=350, level="subtle")
        if ln is not None:
            m.add(ln, "wipe", "with", delay=250, dur=450, direction="right" if nd.get("side", "left") == "right" else "left",
                  level="subtle")
            living.packets(c, m, ln.path, name=f"{ln.name} Traffic", size=0.12, speed=1.8, rest=700, delay=700, t0=0.55)
    m.add(plabel, "fade", "after", dur=350)
    m.add(ptitle, "float_up", "with", delay=80, dur=500, offset=0.02)
    for lab, body in sec_els:
        m.add(lab, "fade", "after", dur=300)
        m.add(body, "float_up", "with", delay=80, dur=500, offset=0.02)
    source_line(rec, spec.get("source"))
    return rec
