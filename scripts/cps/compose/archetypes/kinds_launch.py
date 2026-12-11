"""Draft kinds for product launches and "what's new" briefings (2.0): what shipped, why it matters, how to talk about it.

whats_new    cards     a grid of change cards, each with a tag pill (word and mark), its title and a line of detail
             notes     release notes grouped by tag: each group a plate, its count and tag at the left, its lines at the right
spotlight    stage     the feature's name very large on a lit stage, the Ring as its spotlight; what, why and how beside it
positioning  sentence  the positioning statement as one large sentence, a clause to a line, each led by its label in the margin
             blocks    the six clauses as a board of labelled cards, three by two; the difference is the lit card
talk_track   script    one row per beat under Say, Ask and Show, the beat's number and time on a rail at the left
             beats     the beats as a run of cards hung from a lit rail: the time as a tag, the say line large, ask and show small

Every layout plans from the measured words (`fits` asks whether a plan exists, the layout draws the plan), is drawn
with shaded fills in the look's material, and is built in all fourteen looks by
`CPS_DRAFT_FORMS=draft_launch python -m cps.formcheck whats_new spotlight positioning talk_track`.

The entries of a release-notes list and the cells of a talk track are marked tabular, as the table forms mark theirs:
the density check counts the prose around them.
"""
from __future__ import annotations

import re

from ...core import emu
from .. import fx, living, textfit
from ..canvas import plain
from .base import CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, hand_back, headline_and_kicker, kind, source_line

NOLINE = "<a:ln><a:noFill/></a:ln>"
TOP = 2.3                           # content starts here under a headline of up to two lines
GAP = 0.24                          # between sibling cards


# ------------------------------------------------------------------ measuring and small parts
def _h(text, role: str, pt: float, w: float, ls: float = 1.15) -> float:
    return textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls).height_pt / 72


def _fit(text, role: str, pt: float, w: float, lines: int, ls: float = 1.15) -> float | None:
    """The height of a text set at `pt` in a box `w` wide, or None when it runs past `lines` lines or breaks a word."""
    m = textfit.measure(plain(str(text)), role, pt, max(0.2, w) * 72, ls)
    return None if len(m.lines) > lines or m.broken_word else m.height_pt / 72


def _one_line(text, role: str, pt: float, spacing: float = 0.0) -> float:
    return textfit.width_pt(plain(str(text)), role, pt, spacing) / 72


def _mid(pt: float, ls: float = 1.15) -> float:
    """How far under the top of a text box the middle of its first line's letters sits (where a marker goes)."""
    return 0.56 * textfit.first_line_pt(pt, ls) / 72


def _lit(c) -> str:
    return c.s["accent"] if c.dark else c.s["brand"]


def _floor(spec: dict) -> float:
    return 6.3 if spec.get("source") else 6.38


def _caption(c, fill: str | None = None) -> str:
    """The colour of a small label: muted where that still reads on what it sits on, else the secondary text colour."""
    from ...core import contrast
    return c.s["text_muted"] if contrast(c.s["text_muted"], fill or c.bg_hex) >= 4.6 else c.s["text_secondary"]


def _cell(c, *a, **kw):
    """An entry of the slide's own list or table set as text: marked tabular, as the table forms mark theirs."""
    el = c.text(*a, **kw)
    el.meta["tabular"] = True
    return el


def _rule(c, x: float, y: float, length: float, *, name: str, vertical: bool = False, color: str | None = None,
          alpha: int = 60, container: int | None = None):
    """A hairline that fades out at both ends (never a flat line): from (x, y) rightwards, or downwards if `vertical`."""
    col = color or c.s["text_muted"]
    stops = [(col, 0, 0), (col, 18, alpha), (col, 82, alpha), (col, 100, 0)]
    box = (x - 0.008, y, 0.016, length) if vertical else (x, y - 0.008, length, 0.016)
    el = c.shape("rect", *box, name=name, role="decor", overlap_ok=True, fill_raw=fx.linear(stops, 90 if vertical else 0),
                 line_raw=NOLINE)
    el.container = container
    return el


def _dash(c, x: float, y: float, *, name: str, container: int | None = None):
    """A short muted stroke where a row has nothing to say in a column every other row uses: empty on purpose."""
    col = c.s["text_muted"]
    el = c.shape("rect", x, y - 0.012, 0.26, 0.024, name=name, role="decor", overlap_ok=True, line_raw=NOLINE,
                 fill_raw=fx.linear([(col, 0, 70), (col, 100, 25)], 0))
    el.container = container
    return el


def _numbered(c, cx: float, cy: float, d: float, n: int, *, name: str, color: str, ink: str, size: float = 10.5,
              container: int | None = None):
    """The default marker: a Ring with the item's number in it."""
    ring = c.ring(cx, cy, d, name=f"{name} Ring", color=color, thickness=0.1, role="diagram")[0]
    ring.container = container
    num = c.text(cx - d / 2, cy - d / 2, d, d, str(n), name=f"{name} Number", size=size, font_role="body_bold", align="ctr",
                 anchor="ctr", color=ink, fit=False, autofit=False, balance=False, container=ring.id)
    return ring, num


def _label(c, x: float, y: float, w: float, text: str, *, name: str, color: str, container: int | None = None,
           align: str = "l", size: float = 11):
    """A small capitalised label over a block of words."""
    return c.text(x, y, w, 0.24, plain(text).upper(), name=name, size=size, font_role="body_semibold", color=color,
                  spacing=1.4, fit=False, autofit=False, max_lines=1, balance=False, align=align, container=container)


def _strip(text: str, *words: str) -> str:
    """A clause without the connecting word the layout sets beside it ("who need..." under WHO reads "need...")."""
    t = plain(str(text or "")).strip()
    for w in words:
        if w and re.match(rf"^{re.escape(w)}\b", t, re.I):
            t = t[len(w):].lstrip(" ,:")
            break
    return t


def _accent(text: str) -> str:
    t = plain(str(text or "")).strip()
    return f"*{t}*" if t else ""


# ================================================================== tags: one word and one mark each
TAGS = ("new", "improved", "fixed", "preview")
TAG_WORD = {"new": "New", "improved": "Improved", "fixed": "Fixed", "preview": "Preview"}
_TAG_ALIAS = {"added": "new", "launch": "new", "launched": "new", "ga": "new", "improvement": "improved",
              "update": "improved", "updated": "improved", "better": "improved", "faster": "improved", "fix": "fixed",
              "bug": "fixed", "bugfix": "fixed", "resolved": "fixed", "beta": "preview", "early access": "preview",
              "coming soon": "preview", "soon": "preview", "pilot": "preview"}
PILL_H = 0.3
MARK_D = 0.13


def _tag(v) -> str:
    t = plain(str(v or "")).strip().lower()
    return t if t in TAGS else _TAG_ALIAS.get(t, "new")


def _pill_w(tag: str, pt: float = 10.5) -> float:
    return 0.13 + MARK_D + 0.09 + _one_line(TAG_WORD[tag].upper(), "body_bold", pt, 1.2) + 0.14


def _tag_mark(c, tag: str, cx: float, cy: float, d: float, *, name: str, ink: str, container: int | None):
    """A tag's mark, so tags differ by shape as well as by word: new a filled disc, improved a rising triangle, fixed a
    tick, preview an open ring (not finished yet)."""
    if tag == "new":
        el = c.shape("ellipse", cx - d / 2, cy - d / 2, d, d, name=name, role="decor", fill=ink, overlap_ok=True)
    elif tag == "improved":
        w, h = d * 1.08, d * 0.94
        el = c.shape("triangle", cx - w / 2, cy - h / 2 - 0.005, w, h, name=name, role="decor", fill=ink, overlap_ok=True)
    elif tag == "fixed":
        w, h = d * 1.15, d * 0.9
        pts = [(0.04, 0.52), (0.38, 0.9), (0.96, 0.08)]
        path = (f'<a:path w="{emu(w)}" h="{emu(h)}" fill="none"><a:moveTo><a:pt x="{emu(pts[0][0] * w)}" '
                f'y="{emu(pts[0][1] * h)}"/></a:moveTo>' + "".join(
                    f'<a:lnTo><a:pt x="{emu(px * w)}" y="{emu(py * h)}"/></a:lnTo>' for px, py in pts[1:]) + "</a:path>")
        el = c.custom_shape(cx - w / 2, cy - h / 2, w, h, path, name=name, role="decor", fill_raw="<a:noFill/>",
                            line_raw=f'<a:ln w="{int(1.9 * 12700)}" cap="rnd"><a:solidFill>{fx.tint(ink)}</a:solidFill>'
                                     f'<a:round/></a:ln>')
    else:
        el = c.shape("donut", cx - d / 2, cy - d / 2, d, d, name=name, role="decor", fill=ink, overlap_ok=True,
                     adj={"adj": 17000})
    el.container = container
    return el


def _pill(c, x: float, y: float, tag: str, *, name: str, container: int | None = None) -> list:
    """A tag pill that reads on every surface: the brand fill, its ink from `c.ink`, the tag's mark and its word."""
    w = _pill_w(tag)
    pill = c.shape("roundRect", x, y, w, PILL_H, name=f"{name} Pill", role="panel", adj={"adj": 50000}, fill=c.s["brand"],
                   overlap_ok=True)
    pill.container = container
    ink = c.ink(c.s["brand"])
    mark = _tag_mark(c, tag, x + 0.13 + MARK_D / 2, y + PILL_H / 2, MARK_D, name=f"{name} Mark", ink=ink,
                     container=pill.id)
    word = c.text(x + 0.13 + MARK_D + 0.09, y, w - 0.13 - MARK_D - 0.09, PILL_H, TAG_WORD[tag].upper(), name=f"{name} Tag",
                  size=10.5, font_role="body_bold", color=ink, spacing=1.2, anchor="ctr", fit=False, autofit=False,
                  balance=False, container=pill.id)
    return [pill, mark, word]


def _changes(spec: dict) -> list[dict]:
    out = []
    for ch in spec.get("changes") or []:
        if isinstance(ch, str):
            ch = {"title": ch}
        if not isinstance(ch, dict) or not str(ch.get("title") or "").strip():
            continue
        out.append({"title": str(ch["title"]).strip(), "tag": _tag(ch.get("tag")), "text": str(ch.get("text") or "").strip()})
    return out


# ================================================================== whats_new: cards
CP = 0.26                           # a card's inner margin
PT_GAP, TT_GAP = 0.18, 0.12          # pill to title, title to text
RGAP = 0.24                         # between rows of cards
ARRANGE = {1: ((1,),), 2: ((2,),), 3: ((3,),), 4: ((4,), (2, 2)), 5: ((3, 2),), 6: ((3, 3),), 7: ((4, 3),), 8: ((4, 4),)}
_C_TIERS = ((30, 19), (28, 18), (26, 17), (24, 16), (22, 16), (21, 15), (20, 15), (19, 14), (18, 14), (17, 13), (16, 13),
            (15, 12), (14, 12), (13, 11), (12, 10.5))


def _card_rows(chs: list[dict], arr: tuple) -> list[list[dict]]:
    rows, i = [], 0
    for k in arr:
        rows.append(chs[i:i + k])
        i += k
    return rows


def _cards_plan(chs: list[dict], room: float, force: bool = False):
    """The arrangement and type sizes for a grid of change cards: the largest title size (one size for every card)
    whose rows fit the room, and of two arrangements the one that fills it best. None for mixed detail (some cards
    with a line, some without) unless forced."""
    n = len(chs)
    has = [bool(ch["text"]) for ch in chs]
    if not force and (not 3 <= n <= 8 or (any(has) and not all(has))):
        return None
    best = None
    tiers = _C_TIERS if force else _C_TIERS[:-2]
    for arr in ARRANGE.get(n, ((4, 4),)):
        rows = _card_rows(chs, arr)
        for ti, (tp, bp) in enumerate(tiers):
            plan_rows, ok = [], True
            for row in rows:
                k = len(row)
                cw = (CW - GAP * (k - 1)) / k
                iw = cw - 2 * CP
                th = [_fit(ch["title"], "headline", tp, iw, 3, 1.05) for ch in row]
                bh = [_fit(ch["text"], "body", bp, iw, 7 if force else 5) for ch in row if ch["text"]]
                if None in th or None in bh:
                    ok = False
                    break
                t, b = max(th), (max(bh) if bh else 0.0)
                plan_rows.append({"cards": row, "cw": cw, "th": t, "bh": b, "text": bool(bh),
                                  "h": CP + PILL_H + PT_GAP + t + (TT_GAP + b if bh else 0.0) + CP - 0.02})
            if not ok:
                continue
            total = sum(r["h"] for r in plan_rows) + RGAP * (len(rows) - 1)
            if total <= room or (force and ti == len(tiers) - 1):
                key = (ti, -total)
                if best is None or key < best[0]:
                    best = (key, {"rows": plan_rows, "tp": tp, "bp": bp, "total": total})
                break
    if best is None:
        return None
    p = best[1]
    # with room to spare the cards grow taller (their words settle at the foot, the pill stays at the top)
    grow = min(1.3, max(0.0, room - p["total"]) * 0.6 / len(p["rows"]))
    for r in p["rows"]:
        r["h"] += grow
    p["total"] += grow * len(p["rows"])
    return p


def _changes_room(spec: dict) -> float:
    return _floor(spec) - TOP


@kind("whats_new", group="narrative",
      purpose="What shipped: the changes in a release, each tagged new, improved, fixed or in preview.",
      use_when="A launch, a quarterly what's-new or a release briefing that lists what changed. 3-8 changes, each a "
               "short title, its tag, and (on every change or none) one line on what it means.",
      required=["headline", "changes"], optional=["kicker", "source"],
      limits={"changes": [3, 8], "title_words": 6, "text_words": 12, "tag": list(TAGS)},
      motion="Cards rise row by row in reading order; each tag pill lands with its card, the words follow.",
      original="cards", fits=lambda s: _cards_plan(_changes(s), _changes_room(s)) is not None,
      signature={"changes"}, aliases=("release_notes", "changelog"))
def whats_new(spec: dict, ctx: Ctx):
    """A grid of change cards: each carries a tag pill told apart by word and by mark (new a disc, improved a rising
    triangle, fixed a tick, preview an open ring), the change's title and a line on what it means. Three to eight
    changes; the cards grow with fewer, and every card in a row shares one title height."""
    chs = clamp_items(_changes(spec), 3, 8, ctx, "whats_new.changes")
    rec = ctx.deck.add("whats_new", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    room = _changes_room(spec)
    p = _cards_plan(chs, room) or _cards_plan(chs, room, force=True)
    y = TOP + max(0.0, (room - p["total"]) / 2 - 0.08)
    made = []
    for r, row in enumerate(p["rows"]):
        cw, h = row["cw"], row["h"]
        for k, ch in enumerate(row["cards"]):
            i = len(made)
            x = L + k * (cw + GAP)
            iw = cw - 2 * CP
            card = c.panel(x, y, cw, h, name=f"Change {i + 1}")
            on = {"container": card.id}
            pill = _pill(c, x + CP, y + CP, ch["tag"], name=f"Change {i + 1}", container=card.id)
            words = row["th"] + (TT_GAP + row["bh"] if row["text"] else 0.0)
            ty = y + h - CP + 0.02 - words                     # the words sit at the card's foot
            if row["text"] and not ch["text"]:
                ty += (row["bh"] + TT_GAP) / 2                 # a card with no line (forced): its title lower down
            title = c.text(x + CP, ty, iw, row["th"] + 0.06, ch["title"], name=f"Change {i + 1} Title", size=p["tp"],
                           min_size=p["tp"], font_role="headline", line_spacing=1.05, color=c.s["text"], balance=False, **on)
            body = _cell(c, x + CP, ty + row["th"] + TT_GAP, iw, row["bh"] + 0.06, ch["text"],
                         name=f"Change {i + 1} Text", size=p["bp"], min_size=p["bp"], color=c.s["text_secondary"],
                         balance=False, **on) if ch["text"] else None
            made.append((card, pill, title, body))
        y += h + RGAP
    for i, (card, pill, title, body) in enumerate(made):
        dl = i * 110
        m.add(card, "float_up", "after" if i == 0 else "with", delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(pill[0], "zoom_fade", "with", delay=dl + 140, dur=380, scale_from=0.7)
        for e in pill[1:]:
            m.add(e, "fade", "with", delay=dl + 220, dur=300)
        m.add(title, "fade", "with", delay=dl + 180, dur=400, level="subtle")
        m.add(body, "fade", "with", delay=dl + 260, dur=400, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== whats_new: notes
NP = 0.3                            # a group plate's inner margin at the sides
NGAP = 0.14                         # between group plates
# title, detail, the air above and below a line, the plate's margin above and below, the count's size
_N_TIERS = ((20, 16, 0.15, 0.22, 40), (19, 15, 0.14, 0.2, 40), (18, 15, 0.13, 0.18, 38), (17, 14, 0.12, 0.16, 36),
            (16, 14, 0.1, 0.15, 34), (15, 13, 0.09, 0.13, 32), (14, 13, 0.08, 0.12, 30), (14, 12, 0.07, 0.11, 30),
            (13, 12, 0.06, 0.1, 28))


def _groups(chs: list[dict]) -> list[tuple[str, list[dict]]]:
    return [(t, [ch for ch in chs if ch["tag"] == t]) for t in TAGS if any(ch["tag"] == t for ch in chs)]


def _notes_plan(spec: dict):
    chs = _changes(spec)
    if not 3 <= len(chs) <= 8:
        return None
    groups = _groups(chs)
    if len(groups) == len(chs):
        return None                                       # one change per tag leaves nothing to group: cards say it better
    has = [bool(ch["text"]) for ch in chs]
    cols = all(has) or not any(has)                       # title and detail side by side; mixed detail stacks under
    pw = max(_pill_w(t) for t, _ in groups)
    room = _floor(spec) - TOP
    for tp, bp, air, pad, npt in _N_TIERS:
        numw = max(_one_line(str(len(g[1])), "headline", npt) for g in groups)
        hc = NP + numw + 0.2 + pw + 0.34                  # the head column: count, tag, and the air before the rule
        lx = L + hc + 0.32
        lw = R - NP - lx
        num_h = textfit.text_height_pt(1, "headline", npt, 0.9) / 72
        tw = lw
        if cols and any(has):
            tw = min(lw * 0.4, max(_one_line(ch["title"], "body_semibold", tp) for ch in chs) + 0.05)
        out, ok = [], True
        for t, items in groups:
            hs = []
            for ch in items:
                th = _fit(ch["title"], "body_semibold", tp, tw, 2)
                if th is None:
                    ok = False
                    break
                if ch["text"]:
                    bh = _fit(ch["text"], "body", bp, (lw - tw - 0.3) if cols else lw, 3)
                    if bh is None:
                        ok = False
                        break
                    hs.append((th, bh, max(th, bh) if cols else th + 0.05 + bh))
                else:
                    hs.append((th, 0.0, th))
            if not ok:
                break
            body = sum(h[2] + 2 * air for h in hs)
            out.append({"tag": t, "items": items, "hs": hs, "body": body,
                        "h": max(num_h + 2 * pad, body + 2 * max(0.04, pad - air))})
        if not ok:
            continue
        total = sum(g["h"] for g in out) + NGAP * (len(out) - 1)
        if total <= room:
            # with room to spare the lines breathe a little more (up to a cap), so a short list still fills the frame
            n_items = sum(len(g["items"]) for g in out)
            extra = min(0.12, (room - total) / max(1, 2 * n_items + 2 * len(out)))
            for g in out:
                g["body"] += 2 * extra * len(g["items"])
                g["h"] = max(g["h"] + 2 * extra, g["body"] + 2 * max(0.04, pad - air))
            total = sum(g["h"] for g in out) + NGAP * (len(out) - 1)
            return {"groups": out, "tp": tp, "bp": bp, "air": air + extra, "cols": cols, "tw": tw, "hc": hc, "lx": lx,
                    "lw": lw, "numw": numw, "num_h": num_h, "npt": npt, "total": total, "room": room}
    return None


@form("whats_new", "notes", original="cards", fits=lambda s: _notes_plan(s) is not None)
def whats_new_notes(spec: dict, ctx: Ctx):
    """Release notes grouped by tag: each group a plate with its count set large and its tag pill at the left, and
    its changes as lines at the right, a hairline between them. Suits a longer or wordier release, and one where
    only some changes carry a line of detail."""
    plan = _notes_plan(spec)
    if plan is None:
        return hand_back("whats_new", spec, ctx, "whats_new 'notes' groups 3-8 changes with short lines, two or more under one tag; drawn as cards")
    rec = ctx.deck.add("whats_new", "Title Only")
    rec.meta["variant"] = "notes"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    tp, bp, air, cols, tw, lx, lw = (plan[k] for k in ("tp", "bp", "air", "cols", "tw", "lx", "lw"))
    y = TOP + max(0.0, (plan["room"] - plan["total"]) / 2 - 0.08)
    made, n = [], 0
    for g_i, g in enumerate(plan["groups"]):
        gh = g["h"]
        plate = c.panel(L, y, CW, gh, name=f"Group {g_i + 1}")
        on = {"container": plate.id}
        # the head: the count set large, the tag pill beside it, both on the middle of the plate
        hy = y + (gh - plan["num_h"]) / 2
        num = c.text(L + NP, hy, plan["numw"] + 0.1, plan["num_h"] + 0.04, str(len(g["items"])), name=f"Group {g_i + 1} Count",
                     size=plan["npt"], min_size=plan["npt"], font_role="headline", line_spacing=0.9, number=True, fit=False,
                     autofit=False, balance=False, **on)
        pill = _pill(c, L + NP + plan["numw"] + 0.2, hy + plan["num_h"] / 2 - PILL_H / 2 + 0.02, g["tag"],
                     name=f"Group {g_i + 1}", container=plate.id)
        div = _rule(c, L + plan["hc"], y + 0.12, gh - 0.24, name=f"Group {g_i + 1} Divider", vertical=True, alpha=55,
                    container=plate.id)
        ly = y + (gh - g["body"]) / 2
        lines = []
        for j, (ch, (th, bh, rh)) in enumerate(zip(g["items"], g["hs"])):
            n += 1
            rule = _rule(c, lx, ly, lw, name=f"Line {n} Rule", alpha=45, container=plate.id) if j else None
            ty = ly + air
            t = _cell(c, lx, ty, tw, th + 0.05, ch["title"], name=f"Line {n} Title", size=tp, min_size=tp,
                      font_role="body_semibold", color=c.s["text"], balance=False, **on)
            d = None
            if ch["text"]:
                bx, by, bw = (lx + tw + 0.3, ty + (_mid(tp) - _mid(bp)), lw - tw - 0.3) if cols else (lx, ty + th + 0.05, lw)
                d = _cell(c, bx, by, bw, bh + 0.05, ch["text"], name=f"Line {n} Text", size=bp, min_size=bp,
                          color=c.s["text_secondary"], balance=False, **on)
            lines.append((rule, t, d))
            ly += rh + 2 * air
        made.append((plate, num, pill, div, lines))
        y += gh + NGAP
    for g_i, (plate, num, pill, div, lines) in enumerate(made):
        trig = "after" if g_i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else g_i * 320
        m.add(plate, "float_up", trig, delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(num, "zoom_fade", "with", delay=dl + 140, dur=480, scale_from=0.7, level="subtle")
        m.add(pill[0], "zoom_fade", "with", delay=dl + 200, dur=380, scale_from=0.7)
        for e in pill[1:]:
            m.add(e, "fade", "with", delay=dl + 260, dur=300)
        m.add(div, "wipe", "with", direction="top", delay=dl + 180, dur=420)
        for j, (rule, t, d) in enumerate(lines):
            m.add(rule, "wipe", "with", direction="left", delay=dl + 240 + j * 110, dur=380)
            m.add(t, "fade", "with", delay=dl + 260 + j * 110, dur=380, level="subtle")
            m.add(d, "fade", "with", delay=dl + 320 + j * 110, dur=380, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== spotlight: stage
SW = 5.5                            # the stage's width
SP = 0.36                           # the stage's inner margin
_SPOT = {"what": "What it is", "why": "Why it matters", "how": "How to use it"}
_S_TIERS = ((22, 18, 16), (21, 17, 16), (20, 17, 15), (19, 16, 15), (18, 16, 14), (17, 15, 14), (16, 14, 13),
            (15, 14, 13), (15, 13, 13), (14, 13, 12), (13, 12, 12), (12, 11, 11), (11, 10.5, 10.5))
STEP_D = 0.34
LAB, SEP, SGAP = 0.32, 0.38, 0.1    # a label to its words, one block to the next (a rule between), one step to the next


def _spot(spec: dict) -> dict:
    how = [plain(str(x)).strip() for x in (spec.get("how") or []) if isinstance(x, (str, int, float)) and str(x).strip()]
    if isinstance(spec.get("how"), str):
        how = [plain(spec["how"]).strip()]
    return {"feature": plain(str(spec.get("feature") or "")).strip(), "what": str(spec.get("what") or "").strip(),
            "why": str(spec.get("why") or "").strip(), "how": how, "tag": plain(str(spec.get("tag") or "")).strip()}


def _steps_h(how: list[str], sp: float, w: float, lines: int = 3):
    hs = []
    for t in how:
        h = _fit(t, "body", sp, w - 0.52, lines)
        if h is None:
            return None
        hs.append(max(STEP_D, h))
    return hs


def _column_plan(f: dict, w: float, room: float, force: bool = False):
    """The words beside the stage: what (largest), why, and the steps; the largest sizes whose blocks fit the room."""
    tiers = _S_TIERS if force else _S_TIERS[:-3]
    for wp, yp, sp in tiers:
        a = _fit(f["what"], "body", wp, w, 99 if force else 4)
        b = _fit(f["why"], "body", yp, w, 99 if force else 5)
        s = _steps_h(f["how"], sp, w, 99 if force else 3) if f["how"] else []
        if a is None or b is None or s is None:
            continue
        for sep, sgap in ((SEP, SGAP), (0.28, 0.05)):            # the blocks drawn closer before the words get smaller
            blocks = [LAB + a, LAB + b] + ([LAB + sum(s) + sgap * (len(s) - 1)] if s else [])  # each under its label
            need = sum(blocks) + sep * (len(blocks) - 1)
            if need <= room or (force and (wp, yp, sp) == tiers[-1] and sep != SEP):
                return {"wp": wp, "yp": yp, "sp": sp, "a": a, "b": b, "s": s, "need": need, "sep": sep, "sgap": sgap}
    return None


def _name_fit(name: str, w: float, h: float, hi: float = 60, lo: float = 28):
    return textfit.fit(name, "headline", w * 72, h * 72, hi, lo, 0.95, max_lines=2)


@kind("spotlight", group="narrative",
      purpose="One feature in the spotlight: its name, what it is, why it matters and how to start using it.",
      use_when="A launch or what's-new deck that gives one feature its own slide. A name of a few words, one sentence on "
               "what it is, one on why it matters, and up to four short steps to use it.",
      required=["headline", "feature", "what", "why"], optional=["how", "tag", "kicker", "source"],
      limits={"how": [0, 4], "feature_words": 4, "what_words": 20, "why_words": 20, "step_words": 8, "tag_words": 4},
      motion="The stage lights first and its Ring keeps breathing over the name; what, why and the steps follow in "
             "reading order, the steps on a click of their own in click mode.",
      original="stage", signature={"feature", "what", "why"}, aliases=("feature", "feature_spotlight"))
def spotlight(spec: dict, ctx: Ctx):
    """The feature's name set very large on a lit stage at the left, the Ring above it as its spotlight with a soft
    cone of light falling on the name; what it is and why it matters beside the stage, and the steps to use it
    numbered beneath them. Suits a launch slide that gives one feature the room."""
    from .signature import feature_panel
    f = _spot(spec)
    f["how"] = clamp_items(f["how"], 0, 4, ctx, "spotlight.how")
    rec = ctx.deck.add("spotlight", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    floor = _floor(spec)
    room = floor - TOP
    rx = L + SW + 0.5
    rw = R - rx
    p = _column_plan(f, rw, room) or _column_plan(f, rw, room, force=True)

    # ---- the stage: a lit panel, the Ring as its spotlight, a cone of light on the name
    stage = feature_panel(c, L, TOP, SW, room, name="Stage")
    on = {"container": stage.id}
    ink = c.ink(stage.fill)
    ring_c = c.s["accent"] if c.dark else ink
    tag_h = 0.34 if f["tag"] else 0.0
    d = max(0.8, min(1.3, room * 0.3))
    name_room = room - SP - d - 0.4 - tag_h - 0.42
    nf = _name_fit(f["feature"], SW - 2 * SP, name_room)
    if not nf.fits:
        nf = _name_fit(f["feature"], SW - 2 * SP, name_room, 28, 18)
    name_h = nf.height_pt / 72
    ny = TOP + room - 0.42 - name_h
    cx, cy = L + SW / 2, TOP + SP + d / 2
    ring = c.ring(cx, cy, d, name="Spotlight Ring", color=ring_c, thickness=0.16, role="diagram",
                  effects_raw=fx.effects(fx.glow(ring_c, 10, 40 if c.dark else 30)))[0]
    ring.container = stage.id
    ctop, cbot = cy + d / 2 + 0.06, ny - tag_h - 0.08
    cone = None
    if cbot - ctop > 0.3:
        cw_ = SW - 2 * SP
        top_w = d * 0.62
        a = int(min(50000 * cw_ / min(cw_, cbot - ctop), (cw_ - top_w) / 2 / min(cw_, cbot - ctop) * 100000))
        cone = c.shape("trapezoid", L + SP, ctop, cw_, cbot - ctop, name="Spotlight Cone", role="decor", overlap_ok=True,
                       adj={"adj": a}, line_raw=NOLINE,
                       fill_raw=fx.linear([(ring_c, 0, 30 if c.dark else 26), (ring_c, 100, 0)], 90),
                       effects_raw=fx.effects(fx.soft_edge(8)))
        cone.container = stage.id
    tag = c.text(L + SP, ny - tag_h, SW - 2 * SP, 0.26, f["tag"].upper(), name="Feature Tag", size=11.5,
                 font_role="body_semibold", color=ink, spacing=1.6, align="ctr", fit=False, autofit=False, max_lines=1,
                 balance=False, **on) if f["tag"] else None
    name = c.text(L + SP, ny, SW - 2 * SP, name_h + 0.08, f["feature"], name="Feature Name", size=nf.pt, min_size=nf.pt,
                  font_role="headline", line_spacing=0.95, color=ink, align="ctr", balance=False, **on)

    # ---- beside it: what it is, why it matters, how to use it
    y = TOP + max(0.0, (room - p["need"]) / 2)
    blocks = []
    for key, size, hgt, col in (("what", p["wp"], p["a"], c.s["text"]), ("why", p["yp"], p["b"], c.s["text_secondary"])):
        # every block under its label, what it is too (2.0 review: unlabelled, it read as a label gone missing)
        lab = _label(c, rx, y, rw, _SPOT[key], name=f"{key.title()} Label", color=c.accent_text)
        top = LAB
        txt = c.text(rx, y + top, rw, hgt + 0.06, f[key], name=f"{key.title()} Text", size=size, min_size=size, color=col,
                     balance=False)
        y += top + hgt
        rule = _rule(c, rx, y + p["sep"] / 2, rw, name=f"{key.title()} Rule", alpha=50) if (key == "what" or f["how"]) else None
        blocks.append((lab, txt, rule))
        y += p["sep"]
    steps = []
    if f["how"]:
        lab = _label(c, rx, y, rw, _SPOT["how"], name="How Label", color=c.accent_text)
        sy = y + LAB
        for i, (t, h) in enumerate(zip(f["how"], p["s"])):
            ring_s, num = _numbered(c, rx + STEP_D / 2, sy + _mid(p["sp"]), STEP_D, i + 1, name=f"Step {i + 1}",
                                    color=_lit(c), ink=c.s["text"])
            txt = c.text(rx + 0.52, sy, rw - 0.52, h + 0.06, f["how"][i], name=f"Step {i + 1} Text", size=p["sp"],
                         min_size=p["sp"], color=c.s["text"], balance=False)
            steps.append((ring_s, num, txt))
            sy += h + p["sgap"]
        steps.insert(0, lab)

    # ---- motion: the stage lights, the Ring and its cone, the name; then the words in reading order
    m.add(stage, "zoom_fade", "after", dur=650, scale_from=0.96, level="subtle")
    m.add(ring, "zoom_fade", "with", delay=200, dur=600, scale_from=0.5, level="subtle")
    living.halo(c, m, ring, color=ring_c, pad=0.09, delay=700)
    m.add(cone, "wipe", "with", direction="top", delay=420, dur=700)
    m.add(tag, "fade", "with", delay=560, dur=400)
    m.add(name, "float_up", "with", delay=520, dur=600, offset=0.02, level="subtle")
    for k, (lab, txt, rule) in enumerate(blocks):
        m.add(lab, "fade", "after" if k == 0 else "with", delay=0 if k == 0 else 260, dur=350)   # what leads, after the stage
        m.add(txt, "fade", "with", delay=120 if k == 0 else 340, dur=450, level="subtle")
        m.add(rule, "wipe", "with", direction="left", delay=200 + (260 if k else 0), dur=420)
    if steps:
        m.add(steps[0], "fade", m.step, dur=350, level="subtle")
        for i, (ring_s, num, txt) in enumerate(steps[1:]):
            m.add(ring_s, "zoom_fade", "with", delay=120 + i * 140, dur=380, scale_from=0.4, level="subtle")
            m.add(num, "fade", "with", delay=200 + i * 140, dur=300, level="subtle")
            m.add(txt, "fade", "with", delay=180 + i * 140, dur=380, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== positioning: the clauses
POS_LABELS = ("For", "Who", "Is", "That", "Unlike", "We")


def _clauses(spec: dict) -> list[str]:
    """The six clauses as the slide sets them, each without the connecting word its label carries; the product
    and the difference in the accent."""
    product = _strip(spec.get("product"), "the")
    category = _strip(spec.get("category"), "is")
    return [_strip(spec.get("audience"), "for"), _strip(spec.get("need"), "who"),
            (_accent(product) + (f", {category}" if category else "")) if product else category,
            _strip(spec.get("benefit"), "that", "which"), _strip(spec.get("unlike"), "unlike"),
            _accent(_strip(spec.get("difference"), "we", "our product", product))]


# ================================================================== positioning: sentence
LBW = 1.3                           # the margin the labels stand in
_P_TIERS = [(pt, 1) for pt in (36, 34, 32, 30, 28, 26, 24, 22)] + [(pt, 2) for pt in (26, 24, 22, 21, 20, 19, 18)]


def _sentence_plan(spec: dict, force: bool = False):
    cl = _clauses(spec)
    room = _floor(spec) - TOP
    lw = R - (L + LBW + 0.4)
    tiers = _P_TIERS + ([(17, 3), (16, 3), (15, 3), (14, 4)] if force else [])
    for pt, most in tiers:
        hs = [_fit(t, "headline", pt, lw, most, 1.02) for t in cl]
        if None in hs:
            continue
        need = sum(hs) + 0.2 * 5
        if need <= room or (force and (pt, most) == tiers[-1]):
            gap = min(0.44, max(0.2, (room - sum(hs)) / 5 * 0.85))
            return {"cl": cl, "pt": pt, "hs": hs, "gap": gap, "total": sum(hs) + gap * 5, "lw": lw, "room": room}
    return None


@kind("positioning", group="narrative",
      purpose="The positioning statement: for whom, what they need, what the product is and does, and what sets it apart.",
      use_when="A launch, pitch or messaging slide that states the positioning in one sentence. Each clause a short line "
               "(audience, need, product, category, benefit, the alternative, the difference).",
      required=["headline", "audience", "need", "product", "category", "benefit", "unlike", "difference"],
      optional=["kicker", "source"],
      limits={"clause_words": 10, "product_words": 4},
      motion="The sentence builds a clause at a time, each label lighting with its line; the difference lands last, "
             "on a click of its own in click mode, with the margin lit beside it.",
      original="sentence", signature={"audience", "unlike", "difference"}, aliases=("positioning_statement",))
def positioning(spec: dict, ctx: Ctx):
    """The positioning statement set as one large sentence, a clause to a line, each line led by its label in the
    margin (for, who, is, that, unlike, we) with the product and the difference in the accent. The margin's rule
    lights beside the difference."""
    p = _sentence_plan(spec) or _sentence_plan(spec, force=True)
    rec = ctx.deck.add("positioning", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    pt, hs, gap = p["pt"], p["hs"], p["gap"]
    tx = L + LBW + 0.4
    y = TOP + max(0.0, (p["room"] - p["total"]) / 2 - 0.05)
    y_top = y
    cap = _caption(c)
    made = []
    for i, (lab, t, h) in enumerate(zip(POS_LABELS, p["cl"], hs)):
        mid = y + _mid(pt, 1.02)
        label = _label(c, L, mid - 0.13, LBW, lab, name=f"{lab} Label", color=c.accent_text if i == 5 else cap, align="r",
                       size=12)
        line = c.text(tx, y, p["lw"], h + 0.08, t, name=f"{lab} Clause", size=pt, min_size=pt, font_role="headline",
                      line_spacing=1.02, color=c.s["text"], balance=False)
        made.append((label, line, y, h))
        y += h + gap
    y_end = y - gap
    rule = _rule(c, L + LBW + 0.2, y_top - 0.06, y_end - y_top + 0.12, name="Margin Rule", vertical=True, alpha=55)
    # the margin lights beside the difference: a short lit bar on the rule, as tall as its line
    _, _, wy, wh = made[-1]
    lit = _lit(c)
    bar = c.shape("rect", L + LBW + 0.2 - 0.025, wy, 0.05, wh, name="Difference Bar", role="decor", overlap_ok=True,
                  line_raw=NOLINE, fill_raw=fx.linear([(lit, 0, None), (c.s["brand"], 100, 60)], 90),
                  effects_raw=fx.effects(fx.glow(lit, 6, 45)) if c.dark else None)
    m.add(rule, "wipe", "after", direction="top", dur=700)
    for i, (label, line, _, _) in enumerate(made[:-1]):
        m.add(label, "fade", "with", delay=150 + i * 260, dur=380)
        m.add(line, "float_up", "with", delay=150 + i * 260, dur=520, offset=0.02, level="subtle")
    label, line, _, _ = made[-1]
    m.add(bar, "wipe", m.step, direction="top", dur=450, level="subtle")
    m.add(label, "fade", "with", delay=80, dur=380, level="subtle")
    m.add(line, "float_up", "with", delay=120, dur=600, offset=0.02, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== positioning: blocks
BP = 0.3                            # a block's inner margin
BGAP = 0.26
_B_TIERS = (28, 26, 24, 22, 21, 20, 19, 18, 17, 16)


def _blocks_plan(spec: dict):
    cl = _clauses(spec)
    if not all(plain(t).strip() for t in cl):
        return None
    room = _floor(spec) - TOP
    cw = (CW - 2 * BGAP) / 3
    iw = cw - 2 * BP
    for pt in _B_TIERS:
        hs = [_fit(t, "headline", pt, iw, 4, 1.05) for t in cl]
        if None in hs:
            continue
        rows = [max(hs[:3]), max(hs[3:])]
        ch = [BP + 0.24 + 0.16 + r + BP for r in rows]
        if sum(ch) + BGAP <= room:
            # a short statement grows its blocks a little (up to a cap) so the board still fills the frame
            extra = min(0.5, (room - sum(ch) - BGAP) / 2 * 0.6)
            ch = [h + extra for h in ch]
            return {"cl": cl, "pt": pt, "rows": rows, "ch": ch, "cw": cw, "iw": iw, "total": sum(ch) + BGAP, "room": room}
    return None


@form("positioning", "blocks", original="sentence", fits=lambda s: _blocks_plan(s) is not None)
def positioning_blocks(spec: dict, ctx: Ctx):
    """The six clauses of the positioning statement as a board of labelled cards, three by two, read left to right;
    the difference is the lit card that closes it. Suits a statement whose clauses run long."""
    from .signature import feature_panel
    p = _blocks_plan(spec)
    if p is None:
        return hand_back("positioning", spec, ctx, "positioning 'blocks' needs six short clauses; drawn as the sentence")
    rec = ctx.deck.add("positioning", "Title Only")
    rec.meta["variant"] = "blocks"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    cw, iw, pt = p["cw"], p["iw"], p["pt"]
    y = TOP + max(0.0, (p["room"] - p["total"]) / 2 - 0.06)
    made = []
    for i, (lab, t) in enumerate(zip(POS_LABELS, p["cl"])):
        r, k = divmod(i, 3)
        x = L + k * (cw + BGAP)
        yy = y + (p["ch"][0] + BGAP if r else 0.0)
        h = p["ch"][r]
        lit = i == 5
        card = feature_panel(c, x, yy, cw, h, name=f"{lab} Block") if lit else c.panel(x, yy, cw, h, name=f"{lab} Block")
        on = {"container": card.id}
        ink = c.ink(card.fill) if lit else c.s["text"]
        # the words sit on the middle of the block's room under the label, so a short clause is not left at the top
        body = h - BP - 0.4 - BP
        th = p["rows"][r]
        label = _label(c, x + BP, yy + BP, iw, lab, name=f"{lab} Label", color=ink if lit else c.accent_text, **on)
        text = c.text(x + BP, yy + BP + 0.4 + (body - th) / 2, iw, th + 0.08, t.replace("*", "") if lit else t,
                      name=f"{lab} Clause", size=pt, min_size=pt, font_role="headline", line_spacing=1.05, color=ink,
                      balance=False, **on)
        made.append((card, label, text, lit))
    for i, (card, label, text, lit) in enumerate(made):
        trig = (m.step if ctx.trigger == "click" else "after") if lit else ("after" if i == 0 else "with")
        dl = 0 if trig != "with" else i * 160
        m.add(card, "zoom_fade" if lit else "float_up", trig, delay=dl, dur=620 if lit else 500, scale_from=0.94,
              offset=0.02, level="subtle")
        m.add(label, "fade", "with", delay=dl + 160, dur=350)
        m.add(text, "fade", "with", delay=dl + 220, dur=420, level="subtle")
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== talk_track: the beats
_TT = {"say": "Say", "ask": "Ask", "show": "Show"}


def _beats(spec: dict) -> list[dict]:
    out = []
    for b in spec.get("beats") or []:
        if isinstance(b, str):
            b = {"say": b}
        if not isinstance(b, dict):
            continue
        beat = {k: str(b.get(k) or "").strip() for k in ("say", "ask", "show", "time")}
        if beat["say"] or beat["ask"] or beat["show"]:
            out.append(beat)
    return out


def _time_w(t: str) -> float:
    return _one_line(t.upper(), "body_bold", 10.5, 1.2) + 0.3


# ================================================================== talk_track: script
RING_D = 0.42
RP = 0.24                           # a row's inner margin at the sides
ROWGAP, HEADS = 0.12, 0.34          # between rows; the column heads and the air under them
# say, ask and show, and the margin above and below a row's words
_T_TIERS = ((24, 18, 0.22), (22, 17, 0.2), (20, 16, 0.19), (19, 16, 0.18), (18, 15, 0.17), (17, 15, 0.16), (16, 14, 0.15), (15, 14, 0.14), (15, 13, 0.13), (14, 13, 0.12),
            (14, 12, 0.11), (13, 12, 0.1), (12, 11, 0.1), (11, 10.5, 0.1))
_W = {"say": 2.2, "ask": 1.0, "show": 1.0}


def _script_plan(beats: list[dict], room: float, force: bool = False):
    cols = ["say"] + [k for k in ("ask", "show") if any(b[k] for b in beats)]
    times = any(b["time"] for b in beats)
    pw = max([_time_w(b["time"]) for b in beats if b["time"]] or [0.0])
    numw = RING_D + (0.12 + pw if times else 0.0) + 0.24
    px = L + numw
    inner = R - px - 2 * RP - 0.36 * (len(cols) - 1)
    ws = {k: inner * _W[k] / sum(_W[k] for k in cols) for k in cols}
    tiers = _T_TIERS if force else _T_TIERS[:-2]
    for sp, op, rpv in tiers:
        rows, ok = [], True
        for b in beats:
            hs = {}
            for k in cols:
                if not b[k]:
                    continue
                h = _fit(b[k], "body_semibold" if k == "say" else "body", sp if k == "say" else op, ws[k] - 0.14,
                         99 if force else (5 if k == "say" else 4))
                if h is None:
                    ok = False
                    break
                hs[k] = h
            if not ok:
                break
            rows.append({"hs": hs, "h": max([RING_D + 0.16] + [h + 2 * rpv for h in hs.values()])})
        if not ok:
            continue
        total = HEADS + sum(r["h"] for r in rows) + ROWGAP * (len(rows) - 1)
        if total <= room or (force and (sp, op, rpv) == tiers[-1]):
            extra = min(0.3, max(0.0, room - total) / len(rows) * 0.7)
            for r in rows:
                r["h"] += extra
            total += extra * len(rows)
            return {"cols": cols, "ws": ws, "rows": rows, "sp": sp, "op": op, "numw": numw, "px": px, "pw": pw,
                    "times": times, "total": total}
    return None


@kind("talk_track", group="narrative",
      purpose="How to talk about it: the beats of a pitch or demo, what to say at each, what to ask and what to show.",
      use_when="Enablement for a launch: a talk track, demo script or call plan in 2-5 beats. Each beat says something; "
               "a question to ask, a thing to show and a time are optional.",
      required=["headline", "beats"], optional=["kicker", "source"],
      limits={"beats": [2, 5], "say_words": 18, "ask_words": 10, "show_words": 6, "time_words": 2},
      motion="The column heads, then the beats one by one down the rail, each number lighting as its row lands.",
      original="script", signature={"beats"}, aliases=("talk_tracks", "script"))
def talk_track(spec: dict, ctx: Ctx):
    """A run of show: one row per beat under three column heads (Say, Ask, Show), the beat's number on a lit rail at
    the left with its time beside it. A column no beat uses is not drawn; a beat with nothing for a column others
    use shows a short muted stroke there."""
    beats = clamp_items(_beats(spec), 2, 5, ctx, "talk_track.beats")
    rec = ctx.deck.add("talk_track", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    room = _floor(spec) - TOP
    p = _script_plan(beats, room) or _script_plan(beats, room, force=True)
    cols, ws, px = p["cols"], p["ws"], p["px"]
    y = TOP + max(0.0, (room - p["total"]) / 2 - 0.06)
    xs, x = {}, px + RP
    for k in cols:
        xs[k] = x
        x += ws[k] + 0.36
    heads = [_label(c, xs[k], y, ws[k], _TT[k], name=f"{_TT[k]} Head", color=c.accent_text if k == "say" else _caption(c),
                    size=11) for k in cols]
    y += HEADS
    lit = _lit(c)
    made, centres = [], []
    for i, (b, row) in enumerate(zip(beats, p["rows"])):
        h = row["h"]
        card = c.panel(px, y, R - px, h, name=f"Beat {i + 1}")
        on = {"container": card.id}
        cy = y + h / 2
        ring, num = _numbered(c, L + RING_D / 2, cy, RING_D, i + 1, name=f"Beat {i + 1}", color=lit, ink=c.s["text"], size=13)
        centres.append(cy)
        tm = []
        if p["times"]:
            tx = L + RING_D + 0.12
            if b["time"]:
                tw = _time_w(b["time"])
                pill = c.shape("roundRect", tx, cy - PILL_H / 2, tw, PILL_H, name=f"Beat {i + 1} Time Pill", role="panel",
                               adj={"adj": 50000}, fill=c.s["brand"])
                tm = [pill, c.text(tx, cy - PILL_H / 2, tw, PILL_H, b["time"].upper(), name=f"Beat {i + 1} Time", size=10.5,
                                   font_role="body_bold", color=c.ink(c.s["brand"]), spacing=1.2, align="ctr", anchor="ctr",
                                   fit=False, autofit=False, balance=False, container=pill.id)]
            else:
                tm = [_dash(c, tx + 0.1, cy, name=f"Beat {i + 1} No Time")]
        cells = []
        for k in cols:
            sz = p["sp"] if k == "say" else p["op"]
            if b[k]:
                hh = row["hs"][k]
                cells.append(_cell(c, xs[k], y + (h - hh) / 2, ws[k], hh + 0.06, b[k], name=f"Beat {i + 1} {_TT[k]}", size=sz, min_size=sz,
                                   font_role="body_semibold" if k == "say" else "body", anchor="ctr",
                                   color=c.s["text"] if k == "say" else c.s["text_secondary"], balance=False, **on))
            else:
                cells.append(_dash(c, xs[k], cy, name=f"Beat {i + 1} No {_TT[k]}", container=card.id))
        made.append((card, ring, num, tm, cells))
        y += h + ROWGAP
    # the rail: lit links joining each beat's number to the next, light running down the longer ones
    links = []
    for i in range(len(centres) - 1):
        a, b_ = centres[i] + RING_D / 2 + 0.05, centres[i + 1] - RING_D / 2 - 0.05
        if b_ - a > 0.1:
            path = living.Path.line((L + RING_D / 2, a), (L + RING_D / 2, b_))
            links.append((living.link(c, path, name=f"Rail {i + 1}", color=lit, width=1.4), path))
    m.stagger(heads, "fade", first="after", gap=80, dur=350)
    for i, (card, ring, num, tm, cells) in enumerate(made):
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 300
        m.add(card, "float_up", trig, delay=dl, dur=520, offset=0.02, level="subtle")
        m.add(ring, "zoom_fade", "with", delay=dl + 120, dur=420, scale_from=0.4, level="subtle")
        m.add(num, "fade", "with", delay=dl + 200, dur=300, level="subtle")
        for j, e in enumerate(tm):
            m.add(e, "fade", "with", delay=dl + 220 + j * 40, dur=320)
        for j, e in enumerate(cells):
            m.add(e, "fade", "with", delay=dl + 200 + j * 90, dur=380, level="subtle")
        if i < len(links):
            el, path = links[i]
            m.add(el, "wipe", "with", direction="top", delay=dl + 300, dur=420)
            if path.length() >= 1.0:
                living.packets(c, m, path, name=f"Rail {i + 1} Light", delay=dl + 700, tail=2)
    source_line(rec, spec.get("source"))
    return rec


# ================================================================== talk_track: beats
KP = 0.24                           # a beat card's inner margin
KGAP = 0.26
NODE_D = 0.46
STEM = 0.3                          # from a beat's number down to its card
PG, RG, SLAB, SMG = 0.16, 0.28, 0.25, 0.1   # pill to say line, say line to the small lines (a rule between), label to
                                            # its words, one small line to the next
_K2_TIERS = ((24, 15), (22, 15), (21, 14), (20, 14), (19, 14), (18, 14), (17, 13), (16, 13), (15, 13), (14, 13))


def _beats_plan(spec: dict):
    beats = _beats(spec)
    n = len(beats)
    if not 2 <= n <= 5 or not all(b["say"] for b in beats):
        return None
    for k in ("ask", "show", "time"):
        if any(b[k] for b in beats) and not all(b[k] for b in beats):
            return None                               # every field or none: a gap on one card reads as a hole
    small = [k for k in ("ask", "show") if beats[0][k]]
    times = bool(beats[0]["time"])
    cw = (CW - KGAP * (n - 1)) / n
    iw = cw - 2 * KP
    if times and max(_time_w(b["time"]) for b in beats) > iw:
        return None
    room = _floor(spec) - TOP
    for sp, op in _K2_TIERS:
        say = [_fit(b["say"], "headline", sp, iw, 5, 1.08) for b in beats]
        if None in say:
            continue
        sm = {}
        for k in small:
            hs = [_fit(b[k], "body", op, iw, 3) for b in beats]
            if None in hs:
                break
            sm[k] = max(hs)
        if len(sm) < len(small):
            continue
        sh = max(say)
        ch = KP + (PILL_H + PG if times else 0.0) + sh + (RG + sum(SLAB + h for h in sm.values()) + SMG * (len(sm) - 1)
                                                          if sm else 0.0) + KP
        top_gap = NODE_D + STEM
        if top_gap + ch <= room:
            extra = min(0.4, (room - top_gap - ch) * 0.5)
            return {"beats": beats, "sp": sp, "op": op, "sh": sh, "sm": sm, "small": small, "times": times, "cw": cw, "iw": iw,
                    "ch": ch + extra, "extra": extra, "total": top_gap + ch + extra, "room": room}
    return None


@form("talk_track", "beats", original="script", fits=lambda s: _beats_plan(s) is not None)
def talk_track_beats(spec: dict, ctx: Ctx):
    """The beats as a run of cards hung from a lit rail, light running along it from beat to beat: each card has the
    beat's time as a tag, the line to say set large, and what to ask and show as two small labelled lines. Suits a
    short talk track whose beats all carry the same fields."""
    p = _beats_plan(spec)
    if p is None:
        return hand_back("talk_track", spec, ctx, "talk_track 'beats' needs 2-5 short beats that all carry the same fields; "
                         "drawn as the script")
    rec = ctx.deck.add("talk_track", "Title Only")
    rec.meta["variant"] = "beats"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)
    frame_motion(m, kicker, head)
    beats, cw, iw = p["beats"], p["cw"], p["iw"]
    lit = _lit(c)
    y0 = TOP + max(0.0, (p["room"] - p["total"]) / 2 - 0.06)
    ny = y0 + NODE_D / 2
    top = y0 + NODE_D + STEM
    made, nodes = [], []
    for i, b in enumerate(beats):
        x = L + i * (cw + KGAP)
        cx = x + cw / 2
        ring, num = _numbered(c, cx, ny, NODE_D, i + 1, name=f"Beat {i + 1}", color=lit, ink=c.s["text"], size=13)
        nodes.append((cx, ring, num))
        card = c.panel(x, top, cw, p["ch"], name=f"Beat {i + 1}")
        on = {"container": card.id}
        els = []
        y = top + KP + p["extra"] / 2
        if p["times"]:
            tw = _time_w(b["time"])
            pill = c.shape("roundRect", x + KP, y, tw, PILL_H, name=f"Beat {i + 1} Time Pill", role="panel",
                           adj={"adj": 50000}, fill=c.s["brand"], overlap_ok=True)
            pill.container = card.id
            els += [pill, c.text(x + KP, y, tw, PILL_H, b["time"].upper(), name=f"Beat {i + 1} Time", size=10.5,
                                 font_role="body_bold", color=c.ink(c.s["brand"]), spacing=1.2, align="ctr", anchor="ctr",
                                 fit=False, autofit=False, balance=False, container=pill.id)]
            y += PILL_H + PG
        # the say line and the small lines are balanced: never one word alone on a last line (2.0 review)
        els.append(_cell(c, x + KP, y, iw, p["sh"] + 0.08, b["say"], name=f"Beat {i + 1} Say", size=p["sp"],
                         min_size=p["sp"], font_role="headline", line_spacing=1.08, color=c.s["text"], **on))
        y += p["sh"]
        if p["small"]:
            els.append(_rule(c, x + KP, y + RG / 2, iw, name=f"Beat {i + 1} Rule", alpha=50, container=card.id))
            y += RG
            for k in p["small"]:
                els.append(_label(c, x + KP, y, iw, _TT[k], name=f"Beat {i + 1} {_TT[k]} Label", color=c.accent_text,
                                  size=10.5, **on))
                els.append(_cell(c, x + KP, y + SLAB, iw, p["sm"][k] + 0.06, b[k], name=f"Beat {i + 1} {_TT[k]}",
                                 size=p["op"], min_size=p["op"], color=c.s["text_secondary"], **on))
                y += SLAB + p["sm"][k] + SMG
        stem = living.link(c, living.Path.line((cx, ny + NODE_D / 2 + 0.04), (cx, top - 0.02)), name=f"Beat {i + 1} Stem",
                           color=lit, width=1.2)
        made.append((card, stem, els))
    # the rail: lit links from each beat's number to the next, light running along each
    rails = []
    for i in range(len(nodes) - 1):
        a, b_ = nodes[i][0] + NODE_D / 2 + 0.06, nodes[i + 1][0] - NODE_D / 2 - 0.06
        path = living.Path.line((a, ny), (b_, ny))
        rails.append((living.link(c, path, name=f"Rail {i + 1}", color=lit, width=1.4), path))
    boxes = [(cx - NODE_D / 2, ny - NODE_D / 2, cx + NODE_D / 2, ny + NODE_D / 2) for cx, _, _ in nodes]
    for i, (card, stem, els) in enumerate(made):
        cx, ring, num = nodes[i]
        trig = "after" if i == 0 else (m.step if ctx.trigger == "click" else "with")
        dl = 0 if trig != "with" else i * 320
        m.add(ring, "zoom_fade", trig, delay=dl, dur=420, scale_from=0.4, level="subtle")
        m.add(num, "fade", "with", delay=dl + 100, dur=300, level="subtle")
        m.add(stem, "wipe", "with", direction="top", delay=dl + 160, dur=300)
        m.add(card, "float_up", "with", delay=dl + 200, dur=520, offset=0.02, level="subtle")
        for j, e in enumerate(els):
            m.add(e, "fade", "with", delay=dl + 320 + j * 60, dur=360, level="subtle")
        if i < len(rails):
            el, path = rails[i]
            m.add(el, "wipe", "with", direction="left", delay=dl + 260, dur=480)
            living.packets(c, m, path, name=f"Rail {i + 1} Light", delay=dl + 800, tail=2, avoid=boxes)
    source_line(rec, spec.get("source"))
    return rec


# ------------------------------------------------------------------ samples for `python -m cps.formcheck`
_WN_FEW = {"headline": "Three changes *shipped this month*",
           "changes": [{"title": "Policy search in the console", "tag": "new"},
                       {"title": "Faster tunnel setup on mobile", "tag": "improved"},
                       {"title": "Report exports keep their filters", "tag": "fixed"}]}
_WN_MID = {"headline": "What changed in the *spring release*", "kicker": "Release notes",
           "changes": [{"title": "Policy search", "tag": "new",
                        "text": "Find any rule by user, site or app in a second."},
                       {"title": "Site health view", "tag": "new",
                        "text": "Every link and tunnel on one screen, live."},
                       {"title": "Mobile tunnel setup", "tag": "improved",
                        "text": "Laptops and phones connect in about half the time."},
                       {"title": "Faster log search", "tag": "improved",
                        "text": "A month of events comes back in seconds."},
                       {"title": "Exports keep filters", "tag": "fixed",
                        "text": "A saved report opens the way you left it."}]}
_WN_MAX = {"headline": "Everything that shipped *this quarter*", "kicker": "Quarterly release briefing",
           "changes": [{"title": "Policy search", "tag": "new", "text": "Every rule that touches a user, site or app."},
                       {"title": "Site health view", "tag": "new", "text": "Links, tunnels and the nearest PoP, live."},
                       {"title": "Scheduled reports", "tag": "new", "text": "The weekly summary lands on the day you pick."},
                       {"title": "Laptop tunnel setup", "tag": "improved", "text": "Hotel and airport networks connect twice as fast."},
                       {"title": "Month-long log search", "tag": "improved", "text": "Thirty days of events back in seconds."},
                       {"title": "Saved report filters", "tag": "fixed", "text": "Reports open exactly the way they were saved."},
                       {"title": "Audit trail time zones", "tag": "fixed", "text": "Each entry shows local time beside UTC."},
                       {"title": "Policy suggestions", "tag": "preview", "text": "Draft rules from real traffic, for you to approve."}],
           "source": "Release notes, placeholder"}

_WN_NOTES_FEW = {"headline": "Three fixes and *one new view*",
                 "changes": [{"title": "Site health view", "tag": "new"},
                             {"title": "Report exports keep their filters", "tag": "fixed"},
                             {"title": "Audit times show the local zone", "tag": "fixed"},
                             {"title": "Alerts no longer repeat overnight", "tag": "fixed"}]}

_SPOT_FEW = {"headline": "Find any rule *in a second*", "feature": "Policy search",
             "what": "A search box that reads every rule in the console.",
             "why": "Admins stop scrolling through hundreds of rules to answer one question."}
_SPOT_MID = {"headline": "Every site's health on *one screen*", "feature": "Site health", "tag": "New this spring",
             "what": "A live view of each site's links, tunnels and nearest PoP.",
             "why": "The network team sees a failing link before the store does, and knows which carrier to call.",
             "how": ["Open Monitoring and choose Site health", "Pin the sites you watch most"]}
_SPOT_MAX = {"headline": "The console now *drafts your rules*", "kicker": "Feature spotlight",
             "feature": "Policy suggestions", "tag": "Pilot preview",
             "what": "It reads a month of traffic and drafts rules for what people already do.",
             "why": "Teams leaving an old firewall start with a first draft on day one.",
             "how": ["Turn on suggestions in Policy", "Let traffic run for a week", "Approve or edit each rule",
                     "Publish to one site first"],
             "source": "Product briefing"}

_POS_FEW = {"headline": "Our positioning, *plainly*", "audience": "Retail IT teams", "need": "need stores online fast",
            "product": "Cato SASE Platform", "category": "a cloud network", "benefit": "connects a store in a day",
            "unlike": "boxes at every branch", "difference": "inspect traffic at the PoP"}
_POS_MID = {"headline": "How we say it *in one sentence*", "audience": "IT teams at growing retailers",
            "need": "need every new store online the day it opens", "product": "Cato SASE Platform",
            "category": "one cloud service for network and security",
            "benefit": "puts a store on the network with a socket and a policy",
            "unlike": "a firewall and a router shipped to every branch",
            "difference": "run every check once, at the nearest PoP"}
_POS_MAX = {"headline": "Where every launch asset *starts*", "kicker": "Messaging house",
            "audience": "IT leaders at firms with offices on three continents",
            "need": "need one rule set for every office and laptop", "product": "Cato SASE Platform",
            "category": "one cloud service for network and security",
            "benefit": "puts every user and site under one policy",
            "unlike": "a stack of appliances, each with its own console",
            "difference": "inspect every flow once, at the nearest PoP", "source": "Messaging workshop"}

_TT_FEW = {"headline": "Two beats that *open the call*",
           "beats": [{"say": "You told us new stores wait weeks for a circuit and a firewall."},
                     {"say": "Here is a store that went live in an afternoon with one socket."}]}
_TT_MID = {"headline": "The demo in *four beats*", "kicker": "Talk track",
           "beats": [{"say": "Start with the problem they named: sites that take weeks to bring online.",
                      "ask": "How long did the last store take?", "show": "The site list, empty", "time": "2 min"},
                     {"say": "Add a site with a socket and one policy, live.", "show": "The new site turning green",
                      "time": "4 min"},
                     {"say": "Put a remote user on the same rules as the office.",
                      "ask": "Who manages remote access today?", "show": "One rule for both", "time": "3 min"},
                     {"say": "Close on the single console and the single bill.",
                      "ask": "What would you retire first?", "time": "1 min"}]}
_TT_MAX = {"headline": "A first call that ends with a *pilot booked*", "kicker": "Launch enablement",
           "beats": [{"say": "Open on the pain: three consoles, no single view.",
                      "ask": "Who owns an outage?", "show": "Their diagram", "time": "3 min"},
                     {"say": "One policy for a store, a laptop and a cloud app.",
                      "ask": "How many rule sets today?", "show": "The policy page", "time": "5 min"},
                     {"say": "Trace a blocked threat from the event to the rule.",
                      "ask": "How long does that take?", "show": "An event", "time": "5 min"},
                     {"say": "Plan the cutover for their first five sites.",
                      "ask": "Which site goes first?", "show": "A rollout plan", "time": "4 min"},
                     {"say": "Agree the pilot: two sites, thirty days, one goal.",
                      "ask": "Who signs off?", "show": "The pilot page", "time": "3 min"}],
           "source": "Enablement plan, placeholder timings"}
_TT_BEATS_MID = {"headline": "Open, show, *close*", "kicker": "Talk track",
                 "beats": [{"say": "New stores wait weeks for circuits.", "ask": "How long did the last one take?",
                            "show": "Their site list", "time": "2 min"},
                           {"say": "One socket, one policy, live today.", "ask": "Who sets up a site now?",
                            "show": "A site turning green", "time": "4 min"},
                           {"say": "Two sites, thirty days, then decide.", "ask": "Who signs off?",
                            "show": "The pilot plan", "time": "2 min"}]}
_TT_BEATS_MAX = {"headline": "Five beats from *hello to a pilot*", "kicker": "Launch enablement",
                 "beats": [{"say": "Three consoles, no single view.", "ask": "Who owns an outage?",
                            "show": "Their diagram", "time": "3 min"},
                           {"say": "One rule for store and laptop.", "ask": "How many rule sets?",
                            "show": "The policy page", "time": "5 min"},
                           {"say": "A threat, traced end to end.", "ask": "How long does it take?",
                            "show": "An event", "time": "5 min"},
                           {"say": "Their first five sites, planned.", "ask": "Which site goes first?",
                            "show": "A rollout plan", "time": "4 min"},
                           {"say": "Two sites, thirty days.", "ask": "Who signs off?",
                            "show": "The pilot page", "time": "3 min"}],
                 "source": "Enablement plan, placeholder timings"}

SAMPLES = {
    ("whats_new", "cards"): [_WN_FEW, _WN_MID, _WN_MAX],
    ("whats_new", "notes"): [_WN_NOTES_FEW, _WN_MID, _WN_MAX],
    ("spotlight", "stage"): [_SPOT_FEW, _SPOT_MID, _SPOT_MAX],
    "positioning": [_POS_FEW, _POS_MID, _POS_MAX],
    ("talk_track", "script"): [_TT_FEW, _TT_MID, _TT_MAX],
    ("talk_track", "beats"): [_TT_FEW, _TT_BEATS_MID, _TT_BEATS_MAX],
}
