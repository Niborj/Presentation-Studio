"""The appendix: reference pages that sit after the closing, outside the story (1.24.0).

It opens at a section divider marked `appendix: true`, or one whose short title or headline starts with Appendix
(Anexo, Annexe, Anhang...); `appendix: false` keeps a divider of that name a chapter. Everything from that divider to
the end is the appendix. Its divider becomes an index - every page grouped by its kicker ("Appendix · AMER · Metric
6 · 1 of 2" files under AMER as "Metric 6", pages 62-63), each entry a native link to its page - and every page links
back to the index, so a presenter can jump to a table in the Q&A and come back. The pacing checks leave it out and
its pages arrive on a quick fade (compose/deck.py, validate/).
"""
from __future__ import annotations

import re

from . import i18n
from .canvas import plain

WORDS = re.compile(r"^\s*(appendix|appendices|anexos?|annexes?|anhang|ap[êe]ndices?|ap[ée]ndices?|allegat[oi]|bijlage)\b",
                   re.I)
PAGE = re.compile(r"[\s·|:,–—-]*\(?(\d+)\s*(?:of|/|de|von|sur|di)\s*(\d+)\)?\s*$", re.I)
SEP = re.compile(r"\s+[·|]\s+")


def start(slides: list[dict], resolve) -> int | None:
    """The spec index of the appendix divider, if the deck has one (never the first or last slide)."""
    for k, s in enumerate(slides):
        if resolve(s.get("archetype", "")) != "section" or k in (0, len(slides) - 1) or s.get("appendix") is False:
            continue
        named = WORDS.match(plain(str(s.get("short") or ""))) or WORDS.match(plain(str(s.get("headline") or "")))
        if s.get("appendix") is True or named:
            return k
    return None


def loose(slides: list[dict], resolve) -> int | None:
    """With no divider: the spec index of the first reference page after the close. Every slide after the deck's
    last closing or cta must open its kicker (or headline) with Appendix, or be marked `appendix: true` - one or two
    such pages need no index, and each links back to the close (one PoV deck ends on a single table of site addressing)."""
    close = max((k for k, s in enumerate(slides) if resolve(s.get("archetype", "")) in ("closing", "cta")), default=None)
    if close is None or close == len(slides) - 1:
        return None

    def marked(s):
        return s.get("appendix") is True or (s.get("appendix") is not False and any(
            WORDS.match(plain(str(s.get(f) or ""))) for f in ("kicker", "headline")))
    return close + 1 if all(marked(s) for s in slides[close + 1:]) else None


def entry(kicker: str | None, headline: str | None) -> tuple[str, str, tuple[int, int] | None]:
    """(group, item, (page, of)) from a page's kicker, else its headline: 'Appendix · AMER · Metric 6 · 1 of 2' ->
    ('AMER', 'Metric 6', (1, 2)); 'Appendix · Data coverage' -> ('', 'Data coverage', None)."""
    text = plain(kicker or "") or plain(headline or "")
    text = WORDS.sub("", text).lstrip(" ·:|,–—-")
    part = None
    m = PAGE.search(text)
    if m and m.start() > 0:
        part, text = (int(m[1]), int(m[2])), text[:m.start()]
    parts = [p.strip(" ·:|,–—-") for p in SEP.split(text) if p.strip(" ·:|,–—-")] or [plain(headline or "")]
    group, item = (parts[0], " · ".join(parts[1:])) if len(parts) >= 2 else ("", parts[0])
    if len(item) > 40:                                   # a headline standing in for a kicker: its first words
        item = item[:39].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return group, item, part


def directory(pages: list) -> list[tuple[str, list[dict]]]:
    """Group the appendix pages for the index: [(group, [{item, first, last, rec}])], groups in order of first
    appearance; consecutive pages of one item ('1 of 2', '2 of 2') become one entry spanning both."""
    groups: dict[str, list[dict]] = {}
    for rec in pages:
        kicker, headline = rec.meta.get("appendix_label", (None, None))
        if not (kicker or headline):
            continue                                     # a later build of the page before: the entry already opens it
        group, item, part = entry(kicker, headline)
        rows = groups.setdefault(group, [])
        if rows and rows[-1]["item"] == item and part and part[0] > 1:
            rows[-1]["last"] = rec.index
            continue
        rows.append({"item": item, "first": rec.index, "last": rec.index, "rec": rec})
    return [(g or i18n.t("reference"), rows) for g, rows in groups.items()]


def _link(rec, el, target, tip: str) -> None:
    """A native slide jump on the shape: in the slide show, a click on it opens the target slide."""
    shape = next(s for s in rec.canvas.slide.shapes if s.shape_id == el.id)
    shape.click_action.target_slide = target.canvas.slide
    shape.click_action._hlink.set("tooltip", tip)


def _layout(blocks, w: float, h: float, num_w: float):
    """The largest type at which the index fits its box: one group per column when they fit, otherwise the rows run
    on from column to column, and the longest entry still fits its column. Returns (pt, row height, header height,
    columns) or None."""
    from . import textfit
    longest = max((r["item"] for _, rows in blocks for r in rows), key=len, default="")
    for pt in (16, 15, 14, 13, 12, 11, 10):
        rh, hh = pt * 1.95 / 72, pt * 2.6 / 72
        k = min(4, len(blocks))
        cw = (w - 0.4 * (k - 1)) / k
        if textfit.width_pt(longest, "body", pt) > (cw - num_w - 0.1) * 72 and pt > 10:
            continue
        if len(blocks) <= 4 and all(hh + len(rows) * rh <= h for _, rows in blocks):
            return pt, rh, hh, [[(g, rows)] for g, rows in blocks]
        cols, cur, used = [], [], 0.0
        for g, rows in blocks:                       # run on: a group may continue at the head of the next column
            rows = list(rows)
            while rows:
                room = int((h - used - hh) // rh)
                if room < 1 or (room < 2 and len(rows) > 1):
                    cols.append(cur)
                    cur, used = [], 0.0
                    continue
                take, rows = rows[:room], rows[room:]
                cur.append((g, take))
                used += hh + len(take) * rh + 0.12
        if cur:
            cols.append(cur)
        if len(cols) <= 4:
            return pt, rh, hh, cols
    return None


def furnish(deck, ctx) -> None:
    """Draw the index on the appendix divider, link every entry to its page and every page back to the index. Pages
    after the close with no divider (`loose`) link back to the close instead."""
    divider = next((r for r in deck.slides if r.meta.get("appendix") == "divider"), None)
    pages = [r for r in deck.slides if r.meta.get("appendix") == "page"]
    if divider is None and not pages:
        return
    first = divider or pages[0]
    close = deck.slides[first.index - 2] if first.index > 1 else None
    blocks = directory(pages)
    if divider is not None:
        _index(divider, blocks, ctx)
    _links(deck, ctx, divider, pages, blocks, first, close)


def _index(divider, blocks, ctx) -> None:
    """The directory of pages on the divider, each entry a link to its page."""
    from .archetypes.base import Motion
    c, m = divider.canvas, Motion(divider, ctx)
    x, y, w, h = divider.meta.get("index_box", (0.6, 3.1, 12.13, 3.45))
    num_w = 0.75
    lay = _layout(blocks, w, h, num_w) if blocks else None
    if lay is None:
        if blocks:
            ctx.warnings.append(f"slide {divider.index}: the appendix has more pages than its index can list - "
                                "group them with kickers ('Appendix · Region · Topic')")
    else:
        pt, rh, hh, cols = lay
        gap = 0.4
        cw = (w - gap * (len(cols) - 1)) / max(1, len(cols))
        # on the Cato Green divider the accent is too close in value for small caps: they go white there
        label = "FFFFFF" if c.surface_name == "green" else c.accent_text
        k = 0
        for ci, col in enumerate(cols):
            cx, cy = x + ci * (cw + gap), y
            for gi, (g, rows) in enumerate(col):
                head = c.text(cx, cy, cw, hh * 0.62, g, name=f"Index Group {ci + 1}.{gi + 1}", size=max(10, pt - 4),
                              font_role="body_semibold", color=label, caps=True, spacing=1.6, fit=False,
                              autofit=False, max_lines=1)
                bar = c.shape("rect", cx, cy + hh * 0.66, cw, 0.02, name=f"Index Rule {ci + 1}.{gi + 1}", role="decor",
                              overlap_ok=True, fill=c.s["accent"] if c.dark else c.s["brand"])
                m.add(head, "fade", "with", delay=150 + 120 * ci, dur=450)
                m.add(bar, "wipe", "with", delay=200 + 120 * ci, direction="left", dur=500)
                ry = cy + hh
                for row in rows:
                    pages_txt = str(row["first"]) if row["first"] == row["last"] else f"{row['first']}–{row['last']}"
                    item = c.text(cx, ry, cw - num_w - 0.1, rh, row["item"], name=f"Index Entry {k + 1}", size=pt,
                                  min_size=max(9, pt - 3), color=c.s["text"], anchor="ctr", max_lines=1)
                    num = c.text(cx + cw - num_w, ry, num_w, rh, pages_txt, name=f"Index Page {k + 1}", size=pt,
                                 font_role="body_semibold", color=c.accent_text, align="r", anchor="ctr", fit=False,
                                 autofit=False, max_lines=1)
                    rule = c.line(cx, ry + rh, cx + cw, ry + rh, name=f"Index Line {k + 1}", color=c.s["rule"],
                                  width=0.5, role="decor")
                    tip = f"{row['item']} - slide {row['first']}"
                    for el in (item, num):
                        _link(divider, el, row["rec"], tip)
                    d = 300 + 120 * ci + 45 * (k % 12)
                    m.add(item, "fade", "with", delay=d, dur=350)
                    m.add(num, "fade", "with", delay=d, dur=350)
                    m.add(rule, "fade", "with", delay=d, dur=350)
                    ry += rh
                    k += 1
                cy = ry + 0.12
        divider.meta["index_entries"] = k


def _links(deck, ctx, divider, pages, blocks, first, close) -> None:
    """The way in from the story, and the way back: to the index, or to the close when there is none."""
    # the way in: a story slide that names its detail (`detail: AMER · Metrics 1–2`, or an appendix slide's `id`)
    # links straight to those pages
    rows = [(g, r) for g, rs in blocks for r in rs]
    for rec in deck.slides[:first.index - 1]:
        want = rec.meta.get("detail")
        if not want:
            continue
        key = plain(str(want)).lower().replace("appendix · ", "").strip()
        hit = next((r for g, r in rows if key in (f"{g} · {r['item']}".lower(), r["item"].lower())
                    or key == (r["rec"].spec_id or "").lower()), None) or \
            next((r for g, r in rows if key in f"{g} · {r['item']}".lower()), None)
        if hit is None:
            ctx.warnings.append(f"slide {rec.index}: detail '{want}' matches no appendix page - use the page's kicker "
                                "after 'Appendix ·' (AMER · Metric 6) or its id")
            continue
        span = str(hit["first"]) if hit["first"] == hit["last"] else f"{hit['first']}–{hit['last']}"
        link = rec.canvas.text(8.55, 7.0, 3.6, 0.22, f"{i18n.t('detail_in_appendix')} · {span}  ›",
                               name="Footer Detail Link", role="decor", size=9, font_role="body_semibold",
                               color=rec.canvas.s["text_secondary"], align="r", fit=False, autofit=False, max_lines=1)
        link.overlap_ok = True
        _link(rec, link, hit["rec"], f"{hit['item']} - slide {hit['first']}")
    # the way back: every page to the index, and the index to the close the appendix follows
    for rec in pages:
        if divider is None and close is None:
            break
        back = rec.canvas.text(10.05, 7.0, 2.1, 0.22, f"↩  {i18n.t('appendix_index')}", name="Footer Appendix Link",
                               role="decor", size=9, font_role="body_semibold", color=rec.canvas.s["text_secondary"],
                               align="r", fit=False, autofit=False, max_lines=1) if divider is not None else \
            rec.canvas.text(9.55, 7.0, 2.6, 0.22, f"←  {i18n.t('back_to_close')}", name="Footer Close Link",
                            role="decor", size=9, font_role="body_semibold", color=rec.canvas.s["text_secondary"],
                            align="r", fit=False, autofit=False, max_lines=1)
        back.overlap_ok = True
        _link(rec, back, divider or close, i18n.t("appendix_index" if divider is not None else "back_to_close"))
    if divider is not None and close is not None:
        c = divider.canvas
        ret = c.text(9.55, 7.0, 2.6, 0.22, f"←  {i18n.t('back_to_close')}", name="Footer Close Link", role="decor",
                     size=9, font_role="body_semibold", color=c.s["text_secondary"], align="r", fit=False,
                     autofit=False, max_lines=1)
        ret.overlap_ok = True
        _link(divider, ret, close, i18n.t("back_to_close"))
