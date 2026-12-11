"""People: the team behind the account, portraits framed by a thin Cato Ring.

team - 2-6 people in one row: a circular portrait (the user's photograph, never stock or generated)
       inside a Cato Green ring, the name, the role and an optional email; an optional note bar under
       the row says how the team works with the customer. Portraits zoom in left to right, a lit rail joins
       each to the next with light running along it, and on dark looks each ring breathes.
"""
from __future__ import annotations

from pathlib import Path

from ...core import mix
from .. import textfit
from ..canvas import PT_PER_IN, plain
from .base import CW, L, R, Ctx, Motion, clamp_items, frame_motion, headline_and_kicker, source_line


def _portrait(c, pp: dict, i: int, cx: float, cy: float, d: float, ini_pt: float = 30, pad: float = 0.2):
    """The person's photograph (or, with none supplied, their initials on a shaded disc - never a stock or generated
    face) inside a thin Cato Green ring. Returns (ring, photo or disc)."""
    ring = c.ring(cx, cy, d + pad, name=f"Person {i + 1} Ring", color=c.s["brand"],
                  thickness=0.03, role="diagram", overlap_ok=True)[0]
    src = Path(pp["photo"]) if pp.get("photo") else None
    if src is not None and src.exists():
        photo = c.image_cover(src, cx - d / 2, cy - d / 2, d, d, name=f"Person {i + 1} Photo", geometry="ellipse",
                              descr=f"Portrait of {plain(pp['name'])}")
        photo.container = ring.id
        return ring, photo
    disc = c.ring(cx, cy, d, name=f"Person {i + 1} Photo", kind="disc", color=c.s["panel_line"] if c.dark else c.s["panel"],
                  role="diagram", overlap_ok=True)[0]
    disc.container = ring.id
    initials = "".join(w[0] for w in plain(pp["name"]).split()[:2]).upper()
    ih = min(0.6, d * 0.5)
    ini = c.text(cx - d / 2, cy - ih / 2, d, ih, initials, name=f"Person {i + 1} Initials", size=ini_pt, font_role="headline",
                 color=c.s["accent_soft"] if c.dark else c.s["brand"], align="ctr", anchor="ctr", max_lines=1, fit=False,
                 autofit=False, container=disc.id)
    disc.meta["initials"] = ini.id
    return ring, disc


def team(spec: dict, ctx: Ctx):
    if ctx.variant("team", spec) == "fan":
        return team_fan(spec, ctx)
    rec = ctx.deck.add("team", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    people = clamp_items(spec["people"], 2, 6, ctx, "team.people")
    n = len(people)
    note = spec.get("note")
    top = 2.05
    bottom = 5.2 if note else 6.25
    col = CW / n
    d = min(1.6, col - 0.6, bottom - top - 1.3)
    frame_motion(m, kicker, head)

    # if one address has to break before the @, all of them do, so the row keeps one rhythm
    split_mail = any(textfit.measure(pp["email"], "body", 10.5, 99 * PT_PER_IN, 1.0).width_pt / PT_PER_IN > col - 0.12
                     for pp in people if pp.get("email") and "@" in pp["email"])
    # roles share one depth, so every email starts on the same line
    role_w = col - 0.1
    role_h = max((min(0.5, textfit.measure(plain(pp["role"]), "body", 13, role_w * PT_PER_IN, 1.1).height_pt / PT_PER_IN)
                  for pp in people if pp.get("role")), default=0.0)
    if not note:           # with no note under it the row stands mid-stage, a touch high, not hung from the headline
        block = d + 0.73 + role_h + (0.3 if any(pp.get("email") for pp in people) else 0)
        top += max(0.0, (bottom - top - block) / 2 - 0.15)
    cols = []
    for i, pp in enumerate(people):
        cx = L + col * (i + 0.5)
        cy = top + d / 2 + 0.08
        ring, photo = _portrait(c, pp, i, cx, cy, d)
        tw = col - 0.2
        ty = cy + d / 2 + 0.32
        name = c.text(cx - tw / 2, ty, tw, 0.32, pp["name"], name=f"Person {i + 1} Name", size=17, min_size=13,
                      font_role="body_semibold", align="ctr", max_lines=1)
        ty += name.text_h + 0.08
        role = c.text(cx - role_w / 2, ty, role_w, 0.5, pp.get("role", ""), name=f"Person {i + 1} Role", size=13, min_size=11,
                      color=c.s["text_secondary"], align="ctr", max_lines=2, line_spacing=1.1) if pp.get("role") else None
        if role_h:
            ty += role_h + 0.08
        mail = None
        if pp.get("email"):
            # a long address breaks before the @ rather than spilling into the next column
            em = pp["email"]
            lines = [em] if not split_mail or "@" not in em else [em[:em.index("@")], em[em.index("@"):]]
            mail = c.text(cx - (col - 0.06) / 2, ty, col - 0.06, 0.2 * len(lines) + 0.02, lines, name=f"Person {i + 1} Email",
                          size=11, min_size=10.5, color=c.accent_text, align="ctr", max_lines=len(lines), line_spacing=1.05)
        cols.append((ring, photo, name, role, mail))

    # one team, not a row of strangers: a lit rail joins each portrait to the next and light runs along it, left to
    # right (six across, the rings nearly touch and the row itself carries that)
    from .. import living
    lit = c.s["accent"] if c.dark else c.s["brand"]
    ry, rr = top + d / 2 + 0.08, (d + 0.2) / 2 + 0.12
    rails = []
    for i in range(n - 1):
        x0, x1 = L + col * (i + 0.5) + rr, L + col * (i + 1.5) - rr
        if x1 - x0 >= 0.45:
            path = living.Path.line((x0, ry), (x1, ry))
            rails.append((i, living.link(c, path, name=f"Team Rail {i + 1}", color=lit, width=1.2, alpha=0.6), path))
    c.behind_content(*[ln for _, ln, _ in rails])

    nb = None
    if note:
        ny, nh = 5.55, 0.85
        nb = c.panel(L, ny, CW, nh, name="Team Note", radius=0.14)
        nt = c.text(L + 0.35, ny + 0.17, CW - 0.7, 0.22, (note.get("title") or "").upper(), name="Team Note Title", size=11,
                    font_role="body_semibold", color=c.accent_text, spacing=1.4, max_lines=1, fit=False, autofit=False,
                    container=nb.id) if note.get("title") else None
        th = textfit.measure(plain(note.get("text", "")), "body", 15, (CW - 0.7) * PT_PER_IN, 1.2).height_pt / PT_PER_IN
        nx = c.text(L + 0.35, ny + (0.45 if nt else 0.2), CW - 0.7, max(0.28, min(th + 0.04, nh - 0.5)), note.get("text", ""),
                    name="Team Note Text", size=15, min_size=12, color=c.s["text"], max_lines=1)
        nx.container = nb.id

    for i, (ring, photo, name, role, mail) in enumerate(cols):
        trig = "after" if i == 0 else "with"
        dl = i * 140
        m.add(ring, "zoom_fade", trig, delay=dl, dur=600, scale_from=0.85, level="subtle")
        m.add(photo, "zoom_fade", "with", delay=dl + 80, dur=600, scale_from=0.9, level="subtle")
        if photo is not None and photo.meta.get("initials"):
            ini = next(e for e in c.elements if e.id == photo.meta["initials"])
            m.add(ini, "fade", "with", delay=dl + 250, dur=400, level="subtle")
        m.stagger([name, role, mail], "fade", first="with", gap=80, dur=400, level="subtle")
        if c.dark:                                   # each ring breathes, once its person has arrived
            living.halo(c, m, ring, color=lit, pad=0.06, delay=900 + dl)
    for i, ln, path in rails:                        # each rail draws in once both its people are there
        m.add(ln, "wipe", "with", delay=(i + 1) * 140 + 300, dur=500, direction="left", level="subtle")
        living.packets(c, m, path, name=f"Team Light {i + 1}", color=lit, count=1, size=0.09,
                       delay=1500 + 500 * i, rest=2200)
    if nb is not None:
        m.add(nb, "float_up", m.step if ctx.trigger == "click" else "after", dur=550, offset=0.02, level="subtle")
        m.stagger([e for e in (nt, nx) if e is not None], "fade", first="with", gap=100, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


def team_fan(spec: dict, ctx: Ctx):
    """The team round the customer (`variant: fan`): the customer a lit disc on the left, the people fanned out on an
    arc to its right - each portrait joined to the customer by a line that light runs in along - with their names
    set beside them, so no line crosses a word. A note on how the team works sits under the customer."""
    import math

    from .. import fx, living
    rec = ctx.deck.add("team", "Title Only")
    rec.meta["variant"] = "fan"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    people = clamp_items(spec["people"], 2, 6, ctx, "team.people")
    n = len(people)
    note = spec.get("note")
    lit = c.s["accent"] if c.dark else c.s["brand"]
    # the customer: a lit disc at the left
    hd, rx = 1.8, 3.6
    # the note, when there is one, sits under the customer (lifted a little to make room), narrow enough that the
    # lowest line leaves the customer above its corner
    nw = hd + 1.4
    top, bottom = 2.25, 6.25
    step_ = (bottom - top) / n
    d = min(1.05, step_ - 0.22)
    ry = (bottom - top) / 2 + step_ * 0.9
    cy0 = (top + bottom) / 2
    # the people evenly down the slide on an arc that bows away from the customer (offsets from the customer)
    rel = [(rx * math.sqrt(max(0.0, 1 - ((y - cy0) / ry) ** 2)), y) for y in (top + step_ * (k + 0.5) for k in range(n))]

    def _w(text, size, role="body"):
        return textfit.measure(plain(text), role, size, 99 * PT_PER_IN, 1.0).width_pt / PT_PER_IN

    def _need(pp):
        inline = pp.get("role") and pp.get("email") and step_ < 0.9
        role_line = (_w(pp["role"], 13) if pp.get("role") else 0) + ((0.33 + _w(pp["email"], 11)) if inline else 0)
        return max(_w(pp["name"], 17, "body_semibold"), role_line,
                   _w(pp["email"], 11) if pp.get("email") and not inline else 0)
    # the whole fan - customer, arc and words - centred across the slide
    right = max(rx_ + d / 2 + 0.3 + _need(pp) for (rx_, _), pp in zip(rel, people))
    hx = max(L + 0.1 + hd / 2, (L + R) / 2 - (right - hd / 2) / 2)
    hy = cy0 - (0.35 if note else 0.0)
    hub = c.shape("ellipse", hx - hd / 2, hy - hd / 2, hd, hd, name="Customer", role="panel",
                  fill_raw=('<a:gradFill flip="none" rotWithShape="1"><a:gsLst>'
                            f'<a:gs pos="0">{fx.tint(lit, 55)}</a:gs><a:gs pos="100000">{fx.tint(lit, 28)}</a:gs>'
                            '</a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill>') if c.dark
                  else fx.linear([(lit, 0, None), (lit, 100, 78)], 45),
                  line_raw=c.line_xml(lit, 1.25, alpha=85),
                  effects_raw=fx.effects(fx.glow(lit, 10 * living.strength(c), 35)) if c.dark
                  else fx.effects(fx.shadow("lg", "002C28")))
    hub.fill = mix(lit, "000000", 0.55) if c.dark else lit
    who = spec.get("customer") or "You"
    hub_t = c.text(hx - hd / 2 + 0.15, hy - 0.45, hd - 0.3, 0.9, who, name="Customer Name", size=22, min_size=14,
                   font_role="headline", color="FFFFFF", align="ctr", anchor="ctr", max_lines=2, line_spacing=1.0,
                   container=hub.id)
    spots = [(hx + rx_, y) for rx_, y in rel]
    links, rows = [], []
    for i, (pp, (px, py)) in enumerate(zip(people, spots)):
        ring, photo = _portrait(c, pp, i, px, py, d, ini_pt=max(14, round(30 * d / 1.4)), pad=0.12)
        # the line from the customer's rim to the portrait ring's rim
        ang = math.atan2(py - hy, px - hx)
        a = (hx + (hd / 2 + 0.08) * math.cos(ang), hy + (hd / 2 + 0.08) * math.sin(ang))
        b = (px - (d / 2 + 0.14) * math.cos(ang), py - (d / 2 + 0.14) * math.sin(ang))
        path = living.Path.line(b, a)                    # drawn from the person to the customer: light runs inward
        ln = living.link(c, path, name=f"Person {i + 1} Link", color=lit, width=1.2, alpha=0.6)
        links.append((ln, path))
        # the name, role and address beside the portrait, out to the right margin; on a crowded arc the address
        # joins the role's line, so each person stays within their own share of the height
        tx = px + d / 2 + 0.3
        tw = R - tx
        has_role, has_mail = bool(pp.get("role")), bool(pp.get("email"))
        inline = has_role and has_mail and step_ < 0.9
        lines = 1 + has_role + (has_mail and not inline)
        y0 = py - (0.32 if lines > 1 else 0.17) - (0.11 if lines == 3 else 0)
        name = c.text(tx, y0, tw, 0.34, pp["name"], name=f"Person {i + 1} Name", size=17, min_size=13,
                      font_role="body_semibold", max_lines=1)
        rw = textfit.measure(plain(pp["role"]), "body", 13, tw * PT_PER_IN, 1.0).width_pt / PT_PER_IN + 0.08 \
            if inline else tw
        role = c.text(tx, y0 + 0.36, rw, 0.26, pp["role"], name=f"Person {i + 1} Role", size=13, min_size=11,
                      color=c.s["text_secondary"], max_lines=1) if has_role else None
        mx = tx + rw + 0.25 if inline else tx
        mail = c.text(mx, y0 + (0.38 if inline else (0.64 if has_role else 0.36)), R - mx, 0.22, pp["email"],
                      name=f"Person {i + 1} Email", size=11, min_size=10.5, color=c.accent_text,
                      max_lines=1) if has_mail else None
        rows.append((ring, photo, name, role, mail))
    c.behind_content(*[ln for ln, _ in links])
    nb = nt = nx = None
    if note:
        nxp = max(L, hx - nw / 2)
        ny = hy + hd / 2 + 0.25
        th = textfit.measure(plain(note.get("text", "")), "body", 12, (nw - 0.5) * PT_PER_IN, 1.2).height_pt / PT_PER_IN
        nh = min(6.35 - ny, th + (0.7 if note.get("title") else 0.42))
        nb = c.panel(nxp, ny, nw, nh, name="Team Note", radius=0.14)
        nt = c.text(nxp + 0.25, ny + 0.18, nw - 0.5, 0.22, (note.get("title") or "").upper(), name="Team Note Title",
                    size=11, font_role="body_semibold", color=c.accent_text, spacing=1.4, max_lines=1, fit=False,
                    autofit=False, container=nb.id) if note.get("title") else None
        nx = c.text(nxp + 0.25, ny + (0.46 if nt else 0.22), nw - 0.5, nh - (0.6 if nt else 0.36), note.get("text", ""),
                    name="Team Note Text", size=12, min_size=10.5, color=c.s["text"], max_lines=4, line_spacing=1.2,
                    container=nb.id)
    # motion: the customer first; then each person arrives down the arc, their line drawing in to the customer
    m.add(hub, "zoom_fade", "after", dur=600, scale_from=0.8)
    m.add(hub_t, "fade", "with", delay=250, dur=400)
    living.halo(c, m, hub, pad=0.1, delay=700)
    for i, ((ring, photo, name, role, mail), (ln, path)) in enumerate(zip(rows, links)):
        dl = 500 + i * 160
        m.add(ring, "zoom_fade", "with", delay=dl, dur=500, scale_from=0.8, level="subtle")
        m.add(photo, "zoom_fade", "with", delay=dl + 60, dur=500, scale_from=0.85, level="subtle")
        if photo is not None and photo.meta.get("initials"):
            ini = next(e for e in c.elements if e.id == photo.meta["initials"])
            m.add(ini, "fade", "with", delay=dl + 220, dur=350, level="subtle")
        m.add(ln, "wipe", "with", delay=dl + 150, dur=500, direction="left", level="subtle")
        m.stagger([name, role, mail], "fade", first="with", gap=70, dur=380, level="subtle")
        living.packets(c, m, path, name=f"Person {i + 1} Light", color=lit, count=1, size=0.09,
                       delay=1400 + 700 * i, rest=2400)
    if nb is not None:
        m.add(nb, "float_up", m.step if ctx.trigger == "click" else "after", dur=550, offset=0.02, level="subtle")
        m.stagger([e for e in (nt, nx) if e is not None], "fade", first="with", gap=100, dur=450, level="subtle")
    source_line(rec, spec.get("source"))
    return rec
