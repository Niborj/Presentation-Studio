"""Design QA from the element registry (manifest) and rendered slide images."""
from __future__ import annotations

import re
import zipfile
from collections import Counter
from functools import lru_cache

from pathlib import Path

from ..core import brand_colors, contrast, surface
from .result import Check

SAFE = (0.4, 0.38, 12.93, 6.82)          # x0, y0, x1, y1 for content (inches)
FOOTER = (0.0, 6.86, 13.333, 7.5)
LOGO_ZONE = (0.45, 6.86, 1.4, 7.3)
HERO_LOGO_ZONE = (0.42, 0.42, 1.93, 1.23)  # the Title and Closing logo (0.6, 0.6; 1.15 x 0.45in) and its clear space
TEXT_ROLES = {"title", "text"}
DENSITY = {"keynote": 35, "executive": 70, "pitch": 70, "strategy": 90, "technical": 110, "training": 100,
           "proposal": 110, "review": 90, "readout": 100, "competitive": 90, "workshop": 80, "launch": 50}
# reading slides (summaries, comparisons, tables, customer stories) legitimately carry more words; so do the 2.0 kinds
# that are read or kept rather than presented line by line (a FAQ, a risk register, a battlecard, a talk track)
READING = {"exec_summary": 1.3, "comparison": 1.25, "table": 1.3, "case_study": 1.25,
           "roadmap": 1.15, "layers": 1.15, "quote": 1.35, "options": 1.25,
           "bento": 1.2, "build_step": 1.8, "topology": 1.5, "sequence": 1.6,
           "roadmap:racetrack": 1.45, "gantt": 1.3, "tree": 1.3, "calendar": 1.8,   # a month carries its 31 days
           "faq": 1.45, "risks": 1.45, "battlecard": 1.35, "talk_track": 1.3, "voices": 1.25, "objections": 1.2,
           "customer_journey": 1.15, "plans": 1.15, "criteria": 1.15, "retro": 1.15, "change_impact": 1.15,
           "findings": 1.3, "day_plan": 1.15}   # a findings ledger is scanned like a table; a day plan's times are read
# spec fields that are not the writer's copy on the slide: the ledger and the notes, the layout's settings, and the
# fields a layout turns into its own labels (a tag, a status, a tone, `labels:` overrides)
NOT_COPY = {"notes", "facts", "source", "sources", "chapter", "archetype", "variant", "layout", "id", "transition",
            "transition_ms", "motion", "trigger", "icon", "icons", "image", "images", "screenshot", "background", "photo",
            "video", "poster", "logo", "detail", "focus", "tone", "color", "tag", "tags", "status", "state", "severity",
            "level", "kind", "labels"}
_WORD = re.compile(r"\w[\w'’.%$€£+-]*")


def _words(text: str) -> list[str]:
    """Words as a reader counts them: punctuation, separators ('·', '&', '—') and markup are not words."""
    out = []
    for w in _WORD.findall(re.sub(r"\*+", "", text or "").replace("’", "'")):
        w = w.strip(".,;:!?'\"()").lower()
        if w:
            out.append(w)
    return out


def _copy_of(v, key=None):
    if key in NOT_COPY or (isinstance(key, str) and key.startswith("_")):
        return
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from _copy_of(x, k)
    elif isinstance(v, list):
        for x in v:
            yield from _copy_of(x, key)


def copy_words(s: dict, spec_slide: dict | None = None) -> int:
    """The words content.density counts on one slide. With the slide's spec: only the writer's own words that the slide
    shows. A layout's labels ('WHY IT MATTERS', 'THEY SAY', a stage's 'REACHED'), the chapter eyebrow, the source line,
    tags and counts the layout works out cost the copy nothing, and a list line or cell marked tabular is still the
    writer's sentence (2.0 launch trial: whats_new and objections hid 73 and 85 words behind that mark while a spotlight
    spent ten of its fifty on labels). Without a spec, the 1.x count: every word set as text except tabular cells.
    Either way an appendix index is navigation, and a step's own numeral ('01', '2') is not a word of copy (the same
    list was 33 words on a rail and 37 on a ladder, 1.26)."""
    shown = [e for e in s["elements"] if e["role"] in TEXT_ROLES | {"panel"} and e.get("text")
             and not e["name"].startswith(("Index Entry", "Index Page", "Index Group"))
             and not (e["name"].endswith((" Number", " Index", " Numeral"))
                      and re.fullmatch(r"\d{1,2}\.?", (e.get("text") or "").strip()))]
    if spec_slide is None:
        return sum(len(e["text"].split()) for e in shown if not (e.get("meta") or {}).get("tabular"))
    shown = [e for e in shown if "Source" not in e["name"] and not e["name"].startswith(("Footer", "Folio"))
             and not (e["name"].startswith("!!Chapter") and e["role"] != "title")]     # the eyebrow, not a divider's title
    writer = Counter(w for t in _copy_of(spec_slide) for w in _words(t))
    on_slide = Counter(w for e in shown for w in _words(e["text"]))
    return sum(min(k, writer[w]) for w, k in on_slide.items())


def _inter(a, b) -> float:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    w, h = min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0)
    return w * h if w > 0 and h > 0 else 0.0


def _box(e):
    return e["x"], e["y"], e["x"] + e["w"], e["y"] + e["h"]


def _text_box(e):
    """The area text actually occupies, from the measured height and anchor."""
    x0, y0, x1, y1 = _box(e)
    th = min(e.get("text_h") or e["h"], e["h"])
    anchor = (e.get("meta") or {}).get("anchor", "t")
    if anchor == "b":
        return x0, y1 - th, x1, y1
    if anchor == "ctr":
        mid = (y0 + y1) / 2
        return x0, mid - th / 2, x1, mid + th / 2
    return x0, y0, x1, y0 + th


def _ink_box(e):
    """The measured text itself: the text box narrowed to the widest line, by alignment."""
    x0, y0, x1, y1 = _text_box(e)
    meta = e.get("meta") or {}
    tw = meta.get("text_w")
    if not tw or tw >= x1 - x0:
        return x0, y0, x1, y1
    align = meta.get("align", "l")
    if align == "ctr":
        mid = (x0 + x1) / 2
        return mid - tw / 2, y0, mid + tw / 2, y1
    return (x1 - tw, y0, x1, y1) if align == "r" else (x0, y0, x0 + tw, y1)


def _crosses(seg, box, inset: float = 0.03) -> bool:
    """Does the straight segment pass through the box (shrunk by `inset`, so a line that only grazes
    the line-height padding above or beside the letters is not a hit)?  Liang-Barsky clipping."""
    (x1, y1, x2, y2), (bx0, by0, bx1, by1) = seg, (box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset)
    if bx1 <= bx0 or by1 <= by0:
        return False
    dx, dy, t0, t1 = x2 - x1, y2 - y1, 0.0, 1.0
    for p, q in ((-dx, x1 - bx0), (dx, bx1 - x1), (-dy, y1 - by0), (dy, by1 - y1)):
        if p == 0:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True


@lru_cache(maxsize=32)
def _plate_px(src: str):
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    im.thumbnail((320, 180))
    return im


def _under_plates(e, els, base: str) -> str:
    """Composite every atmosphere picture under the text's box over `base` and average it -
    the colour the reader actually sees behind the words."""
    from PIL import Image
    tb = _text_box(e)
    col = base
    for x in els:
        src = (x.get("meta") or {}).get("src")
        if x["role"] != "backdrop" or not src or x["w"] < 6:
            continue
        if _inter(tb, _box(x)) <= 0:
            continue
        im = _plate_px(src)
        W, H = im.size
        fx0 = max(0.0, (tb[0] - x["x"]) / x["w"]); fx1 = min(1.0, (tb[2] - x["x"]) / x["w"])
        fy0 = max(0.0, (tb[1] - x["y"]) / x["h"]); fy1 = min(1.0, (tb[3] - x["y"]) / x["h"])
        if fx1 <= fx0 or fy1 <= fy0:
            continue
        crop = im.crop((int(fx0 * W), int(fy0 * H), max(int(fx0 * W) + 1, int(fx1 * W)), max(int(fy0 * H) + 1, int(fy1 * H))))
        r, g, b = (int(col[i:i + 2], 16) for i in (0, 2, 4))
        ground = Image.new("RGBA", crop.size, (r, g, b, 255))
        a = (x.get("meta") or {}).get("alpha", 100) / 100
        if a < 1:
            crop = crop.copy()
            crop.putalpha(crop.getchannel("A").point(lambda v: int(v * a)))
        comp = Image.alpha_composite(ground, crop).convert("RGB").resize((1, 1), Image.BOX).getpixel((0, 0))
        # the brightest quarter matters more than the mean for legibility
        col = "%02X%02X%02X" % comp
    return col


def _bg_for(e, els, surf_bg):
    """Opaque colour behind a text element: its container, or the top-most filled shape under it."""
    surf_bg = _under_plates(e, els, surf_bg)

    if e.get("container"):
        cont = next((x for x in els if x["id"] == e["container"]), None)
        if cont and (cont.get("meta") or {}).get("prst") == "donut":
            return surf_bg  # text sits in the ring's hole
        if cont and cont.get("fill"):
            return cont["fill"]
    best = None
    tb = _text_box(e)
    area = (tb[2] - tb[0]) * (tb[3] - tb[1]) or 1
    for x in els:
        if x is e or not x.get("fill") or x["role"] in TEXT_ROLES:
            continue
        if (x.get("meta") or {}).get("prst") in ("donut", "blockArc") or x["role"] == "backdrop":
            continue  # ring holes and arc segments do not cover their bounding box; judged by eye in renders

        if _inter(tb, _box(x)) / area > 0.6:
            best = x["fill"]
    return best or surf_bg


def check_slides(manifest: dict, mode: str = "executive", spec: dict | None = None) -> list[Check]:
    """`spec` (the deck spec as composed, with `_expanded_slides`) lets the density check count only the writer's own
    words (copy_words); without it the 1.x count applies."""
    out: list[Check] = []
    slides = manifest["slides"]
    slide_specs = (spec.get("_expanded_slides") or spec.get("slides")) if spec else None
    for s in slides:
        n = s["index"]
        els = s["elements"]
        surf = surface(s["surface"])
        bg = surf["background"].get("solid") or surf["background"]["gradient"][0]
        # 1 text fit (measured with the brand fonts)
        for e in els:
            if e["role"] in TEXT_ROLES and e.get("text"):
                meta = e.get("meta") or {}
                if meta.get("fits") is False or (e.get("text_h") and e["text_h"] > e["h"] + 0.04):
                    tall = e.get("text_h") and e["text_h"] > e["h"] + 0.04
                    # when the height is not what failed, the numbers would read as if it fitted: say what did
                    why = f"({e['text_h']:.2f}in text in {e['h']:.2f}in)" if tall or not e.get("text_h") else \
                        "(it runs to more lines than this layout allows: shorten it, or choose another layout)"
                    out.append(Check("text.overflow", "fail", f"'{e['name']}' does not fit its box at {e['size_pt']:.0f}pt "
                                     + why, [e["text"][:80]], n))
                if meta.get("broken_word"):
                    out.append(Check("text.broken_word", "fail", f"'{e['name']}' breaks a word across lines", [e["text"][:80]], n))
                floor = 8 if e["name"] in ("Source", "Kicker") or "Source" in e["name"] else 10.5
                if e.get("size_pt") and e["size_pt"] < floor:
                    out.append(Check("text.min_size", "fail", f"'{e['name']}' is {e['size_pt']:.1f}pt (< {floor}pt)", [], n))
            elif e["role"] == "panel" and e.get("text") and e.get("text_h"):
                # a pill or bar that measured its own text: the text must fit inside the shape's insets
                meta = e.get("meta") or {}
                inner = e["h"] - 2 * meta.get("insets", 0.05)
                if meta.get("fits") is False or e["text_h"] > inner + 0.04:
                    out.append(Check("text.overflow", "fail", f"'{e['name']}' does not fit its shape at {e['size_pt']:.1f}pt "
                                     f"({e['text_h']:.2f}in text in {max(0.0, inner):.2f}in)", [e["text"][:80]], n))
        # 2 margins and footer band
        for e in els:
            decorative = e["role"] in ("backdrop", "ring", "decor") or (e.get("overlap_ok") and e["role"] not in TEXT_ROLES)
            redrawn = any(x["name"] in ("Footer Logo (slide)", "Hero Logo (slide)") for x in els)
            if decorative and (e["role"] == "backdrop" and redrawn or e["name"].startswith(("Footer", "Hero Logo"))):
                continue  # atmosphere sits beneath a redrawn footer
            if decorative:

                # rings may bleed off-canvas on purpose, but never over the footer logo
                full_bleed = e["w"] >= 13.0 and e["h"] >= 7.0 and any(x["name"] == "Footer Logo (slide)" for x in els)

                if _inter(_box(e), LOGO_ZONE) > 0.02 and not full_bleed and not e["name"].startswith("Footer"):

                    out.append(Check("layout.footer_collision", "warn" if e["role"] == "backdrop" else "fail",
                                     f"'{e['name']}' covers the footer logo", [], n))
                continue
            x0, y0, x1, y1 = _text_box(e) if e["role"] in TEXT_ROLES else _box(e)
            if x0 < SAFE[0] - 0.01 or y0 < SAFE[1] - 0.01 or x1 > SAFE[2] + 0.01 or y1 > SAFE[3] + 0.01:
                out.append(Check("layout.margins", "fail", f"'{e['name']}' leaves the safe area "
                                 f"({x0:.2f},{y0:.2f})-({x1:.2f},{y1:.2f})", [], n))
            if _inter((x0, y0, x1, y1), FOOTER) > 0.01:
                out.append(Check("layout.footer_collision", "fail", f"'{e['name']}' runs into the footer band", [], n))
        # 2b the folio (Editorial, Brief) is decoration but it is read: nothing may sit on its digits
        for f in (e for e in els if e["name"] == "Folio"):
            for x in els:
                if x is f or x["role"] in ("backdrop", "decor") or x["name"].startswith("Footer"):
                    continue
                if x["role"] == "panel" and x["w"] >= 12.5:
                    continue        # a full-frame tile (zoom detail) hides the folio rather than colliding with it
                other = _box(x)
                if x["role"] in TEXT_ROLES and x.get("text"):
                    other = _ink_box(x)
                    meta = x.get("meta") or {}
                    if not meta.get("text_w") and (x.get("lines") or 1) <= 1 and x.get("size_pt") and x.get("font_role"):
                        from ..compose import textfit           # a one-line box that did not record its width
                        tw = textfit.width_pt(re.sub(r"\*+", "", x["text"]), x["font_role"], x["size_pt"]) / 72
                        x0, y0, x1, y1 = _text_box(x)
                        other = (x1 - tw, y0, x1, y1) if meta.get("align") == "r" else (x0, y0, min(x1, x0 + tw), y1)
                if _inter(_ink_box(f), other) > 0.005:
                    out.append(Check("layout.folio", "fail", f"'{x['name']}' covers the folio number", [], n))
        # 2c the hero logo is layout art (or a redrawn decor copy), so 3 cannot see it: a kicker lifted by a tall
        # headline, or anything else, must stay out of the logo and its clear space
        if s.get("layout") in ("Title", "Closing"):
            for x in els:
                if x["role"] not in TEXT_ROLES | {"diagram", "icon", "chart", "table", "panel", "image"} or x.get("overlap_ok"):
                    continue
                if x["role"] in TEXT_ROLES and not (x.get("text") or "").strip():
                    continue
                if _inter(_ink_box(x) if x["role"] in TEXT_ROLES else _box(x), HERO_LOGO_ZONE) > 0.005:
                    out.append(Check("layout.logo_collision", "fail", f"'{x['name']}' sits on the Cato logo",
                                     [(x.get("text") or "")[:80]], n))
        # 3 unintended overlaps between readable things
        readable = [e for e in els if e["role"] in TEXT_ROLES | {"diagram", "icon", "chart", "table", "panel", "image"}
                    and not e.get("overlap_ok")]
        by_id = {e["id"]: e for e in els}

        def chain(e):
            seen, c = set(), e.get("container")
            while c and c not in seen:
                seen.add(c)
                c = (by_id.get(c) or {}).get("container")
            return seen
        for i, a in enumerate(readable):
            for b in readable[i + 1:]:
                ca, cb = chain(a), chain(b)
                if a["id"] in cb or b["id"] in ca:
                    continue  # one sits inside the other on purpose
                if ca & cb and a["role"] not in TEXT_ROLES and b["role"] not in TEXT_ROLES:
                    continue

                if a["role"] == "panel" and b["role"] == "panel":
                    continue
                if a["role"] == "panel" and b.get("container") is None and b["role"] in TEXT_ROLES:
                    # text drawn on a panel without declaring it - fine if fully inside
                    if _inter(_text_box(b), _box(a)) >= 0.98 * (_text_box(b)[2] - _text_box(b)[0]) * (_text_box(b)[3] - _text_box(b)[1]):
                        continue
                if b["role"] == "panel" and a.get("container") is None and a["role"] in TEXT_ROLES:
                    ta = _text_box(a)
                    if _inter(ta, _box(b)) >= 0.98 * (ta[2] - ta[0]) * (ta[3] - ta[1]):
                        continue
                ba = _text_box(a) if a["role"] in TEXT_ROLES else _box(a)
                bb = _text_box(b) if b["role"] in TEXT_ROLES else _box(b)
                ov = _inter(ba, bb)
                if ov > 0.015:
                    out.append(Check("layout.overlap", "fail" if a["role"] in TEXT_ROLES and b["role"] in TEXT_ROLES else "warn",
                                     f"'{a['name']}' overlaps '{b['name']}' ({ov:.2f} sq in)", [], n))
        # 3b straight rules, ticks and brackets must not cut through words (a line has no area, so 3 cannot see it)
        inked = [e for e in els if e["role"] in TEXT_ROLES and e.get("text", "").strip()]
        for ln in els:
            mt = ln.get("meta") or {}
            if "x1" not in mt or ln["role"] in ("backdrop", "decor"):
                continue
            seg = (mt["x1"], mt["y1"], mt["x2"], mt["y2"])
            hit = next((t for t in inked if t.get("container") != ln["id"] and _crosses(seg, _ink_box(t))), None)
            if hit:
                out.append(Check("layout.line_through_text", "fail", f"'{ln['name']}' cuts through '{hit['name']}'",
                                 [hit["text"][:80]], n))
        # 4 contrast
        for e in els:
            if e["role"] in TEXT_ROLES | {"panel"} and e.get("text") and e.get("color"):
                back = _bg_for(e, els, bg) if e["role"] != "panel" else (e.get("fill") or bg)
                ratio = contrast(e["color"], back)
                large = (e.get("size_pt") or 0) >= 24 or ((e.get("font_role") or "").startswith(("body_bold", "body_semibold", "headline")) and (e.get("size_pt") or 0) >= 18.5)
                need = 3.0 if large else 4.5
                if e["name"] in ("Source",) or "Source" in e["name"]:
                    need = 3.0
                if ratio < need:
                    out.append(Check("text.contrast", "fail" if ratio < need - 0.6 else "warn",
                                     f"'{e['name']}' contrast {ratio:.1f}:1 (needs {need}:1) - #{e['color']} on #{back}", [], n))
        # 4b table cells: they are not elements, so the composer records each kind of cell's text and fill
        for e in els:
            for cell in (e.get("meta") or {}).get("cells", []) if e["role"] == "table" else []:
                ratio = contrast(cell["color"], cell["fill"])
                need = 3.0 if cell["size_pt"] >= 18.5 or (cell["bold"] and cell["size_pt"] >= 14) else 4.5
                if ratio < need:
                    out.append(Check("text.contrast", "fail" if ratio < need - 0.6 else "warn",
                                     f"'{e['name']}' cells: #{cell['color']} on #{cell['fill']} is {ratio:.1f}:1 "
                                     f"(needs {need}:1)", [], n))
        # 5 density
        sp = slide_specs[n - 1] if slide_specs is not None and 0 < n <= len(slide_specs) else None
        words = copy_words(s, sp if isinstance(sp, dict) else None)
        limit = DENSITY.get(mode, 80) * READING.get(s["archetype"], READING.get(s["archetype"].split(":")[0], 1.0))
        if s.get("appendix") == "page":
            limit *= 1.4             # a reference page is read on request, not presented
        limit = round(limit)         # the number the message shows is the number compared ("88 words, target <= 88")
        of = " of copy" if sp is not None else ""
        if words > limit * 1.35:
            out.append(Check("content.density", "fail", f"{words} words{of} on slide (limit for {mode}: ~{limit:.0f})", [], n))
        elif words > limit:
            out.append(Check("content.density", "warn", f"{words} words{of} on slide (target for {mode}: <= {limit:.0f})", [], n))

        # 6 low resolution imagery
        for e in els:
            dpi = (e.get("meta") or {}).get("effective_dpi")
            if dpi and dpi < 110 and e["role"] != "backdrop":   # soft ambient loops are exempt

                out.append(Check("image.resolution", "warn", f"'{e['name']}' renders at {dpi:.0f} dpi", [], n))
        # 7 whitespace balance (content centre of mass)
        content = [e for e in els if e["role"] in TEXT_ROLES | {"diagram", "chart", "table", "panel", "icon", "image", "imported"}
                   or (e["role"] == "ring" and e["w"] > 1.0)]

        if content and s["archetype"].split(":")[0] not in ("title", "closing", "statement", "section", "quote", "globe", "photo_split"):
            area = sum(e["w"] * e["h"] for e in content)
            cx = sum((e["x"] + e["w"] / 2) * e["w"] * e["h"] for e in content) / max(area, 1e-6)
            cy = sum((e["y"] + e["h"] / 2) * e["w"] * e["h"] for e in content) / max(area, 1e-6)
            bottom = max(e["y"] + e["h"] for e in content)
            if cx < 4.0 or cx > 9.3:
                out.append(Check("layout.balance", "warn", f"content weight sits far to one side (centre x={cx:.1f}in)", [], n))
            if bottom < 4.3 and s["archetype"] not in ("big_number",):
                out.append(Check("layout.balance", "warn", f"content ends at {bottom:.1f}in - lower third empty", [], n))
    # 8 repetition across the deck - the story only: an appendix is reference pages, a run of tables by design
    story = [s for s in slides if not s.get("appendix")]
    arch = [s["archetype"].split(":")[0] for s in story]
    # a build_step run is one diagram told over several slides, its steps Morphing: one beat, not a repetition
    for i in range(2, len(arch)):
        if arch[i] == arch[i - 1] == arch[i - 2] and arch[i] != "build_step":
            out.append(Check("deck.repetition", "warn", f"three '{arch[i]}' slides in a row (slides {i - 1}-{i + 1})", [], i + 1))
    beats = [a for i, a in enumerate(arch) if not (a == "build_step" and i and arch[i - 1] == "build_step")]
    variety = len(set(beats)) / max(1, len(beats))
    out.append(Check("deck.variety", "pass" if variety >= 0.5 or len(beats) < 6 else "warn",
                     f"{len(set(beats))} distinct archetypes across {len(beats)} slides"
                     + (" before the appendix" if len(story) < len(slides) else "")
                     + f" (variety {variety:.0%}" + ("; a build-step run counts once" if len(beats) < len(arch) else "")
                     + ")"))
    pages = [s for s in slides if s.get("appendix") == "page"]
    divider = next((s for s in slides if s.get("appendix") == "divider"), None)
    if pages and divider is None:                # a page or two after the close: no index, each links back to it
        n_ = len(pages)
        out.append(Check("deck.appendix", "pass", f"appendix: {n_} reference page{'s' if n_ > 1 else ''} after the close "
                         f"at slide {pages[0]['index'] - 1}, each linked back to it"))
    elif pages:
        listed = sum(1 for e in divider["elements"] if e["name"].startswith("Index Entry"))
        out.append(Check("deck.appendix", "pass" if listed else "warn",
                         f"appendix: {len(pages)} reference pages after slide {divider['index'] - 1}, "
                         + (f"{listed} entries on its index, each page linked back" if listed else
                            "but its index lists none of them")))
    return out


def check_brand_colors(pptx: Path) -> list[Check]:
    allowed = brand_colors() | {"FFFFFF", "000000"}
    z = zipfile.ZipFile(pptx)
    bad = Counter()
    for n in z.namelist():
        if re.match(r"ppt/(slides|charts)/[^/]+\.xml$", n):
            for v in re.findall(rb'srgbClr val="([0-9A-Fa-f]{6})"', z.read(n)):
                v = v.decode().upper()
                if v not in allowed:
                    bad[v] += 1
    return [Check("brand.palette", "warn" if bad else "pass",
                  "every colour on slides and charts comes from the Brand Hub palette" if not bad else
                  f"{len(bad)} off-palette colours used", [f"#{k} x{v}" for k, v in bad.most_common(10)])]


# ------------------------------------------------------------------ 2.1: the Cato Ring and flat colour (Brand Hub)
# The Ring's four official forms and their band (fraction of the diameter): foundational 21.94%; double 6.85% with
# a 7.26% gap (inner band 9.54% of its own diameter); concentric 4.05% / 4.45% gap (4.88%, 6.14% inner bands).
RING_ADJ = (21940, 6850, 9543, 4050, 4880, 6136)
RING_MARK_MAX = 12000           # a diagram mark (progress ring, status dot, gauge) stays thinner than the Ring
HUB_GRADIENTS = ({"128461", "00392F"}, {"474747", "000000"})
RETIRED_PLATES = ("bokeh-", "ring-tunnel", "topo-rings")
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


def _sp_facts(sp) -> dict:
    """What the Ring check needs of one p:sp: its geometry, box, adjust value, fill and effects."""
    geo = sp.find(f".//{_A}prstGeom")
    nv = sp.find(f"{_P}nvSpPr/{_P}cNvPr")
    sppr = sp.find(f"{_P}spPr")
    off = sppr.find(f"{_A}xfrm/{_A}off") if sppr is not None else None
    ext = sppr.find(f"{_A}xfrm/{_A}ext") if sppr is not None else None
    gd = geo.find(f"{_A}avLst/{_A}gd") if geo is not None else None
    adj = int(gd.get("fmla").split()[-1]) if gd is not None and gd.get("fmla", "").startswith("val") else 25000
    fill = None
    if sppr is not None:
        for kind in ("solidFill", "gradFill", "blipFill", "noFill", "pattFill"):
            el = sppr.find(f"{_A}{kind}")
            if el is not None:
                fill = (kind, el)
                break
    eff = sppr.find(f"{_A}effectLst") if sppr is not None else None
    return {"prst": geo.get("prst") if geo is not None else None, "name": nv.get("name", "") if nv is not None else "",
            "x": int(off.get("x")) / 914400 if off is not None else 0, "y": int(off.get("y")) / 914400 if off is not None else 0,
            "w": int(ext.get("cx")) / 914400 if ext is not None else 0, "h": int(ext.get("cy")) / 914400 if ext is not None else 0,
            "adj": adj, "fill": fill, "effects": [c.tag.split("}")[1] for c in eff] if eff is not None else [],
            "d3": sppr is not None and (sppr.find(f"{_A}scene3d") is not None or sppr.find(f"{_A}sp3d") is not None)}


def _fill_colours(fill) -> tuple[str, set, bool]:
    """(kind, colours, translucent) of a fill element."""
    if fill is None:
        return "none", set(), False
    kind, el = fill
    cols = {c.get("val").upper() for c in el.iter(f"{_A}srgbClr")}
    alpha = any(int(a.get("val")) < 100000 for a in el.iter(f"{_A}alpha"))
    return kind, cols, alpha


def check_ring(pptx: Path, manifest: dict, strict: bool = False) -> list[Check]:
    """brand.ring: every Ring on every slide is one of the Brand Hub's forms - its official band, 1:1, Cato Green
    (flat, or the Hub's green gradient), opaque, with no glow, shadow, soft edge, bevel or 3D; its centre on the slide;
    and on a surface it stands out from (2.4:1). Every other ring shape is a diagram mark: no wider than 12% of its
    diameter, flat, without effects. No retired ring plate (out-of-focus rings, ring tunnel) appears.
    brand.flat (strict decks, the Cato Official look): no gradient but the Hub's two, no effect, no 3D anywhere."""
    from pptx import Presentation
    from ..core import mix
    prs = Presentation(str(pptx))
    by_index = {s["index"]: s for s in manifest["slides"]}
    bad, flat_bad, n_ring, n_mark = [], [], 0, 0
    for i, slide in enumerate(prs.slides, start=1):
        ms = by_index.get(i, {})
        metas = {e["name"]: e.get("meta") or {} for e in ms.get("elements", [])}
        for e in ms.get("elements", []):
            plate = (e.get("meta") or {}).get("plate", "")
            if plate.startswith(RETIRED_PLATES):
                bad.append(f"slide {i}: retired ring plate {plate}")
        try:
            b = surface(ms.get("surface") or manifest.get("theme", "dark"))["background"]
            bg = b["solid"] if "solid" in b else mix(b["gradient"][0], b["gradient"][1], 0.5)
        except KeyError:
            bg = "000000"
        for sp in slide.shapes._spTree.iter(f"{_P}sp"):
            f = _sp_facts(sp)
            kind, cols, translucent = _fill_colours(f["fill"])
            if strict:
                if kind == "gradFill" and not any(cols == g or cols <= g for g in HUB_GRADIENTS) and \
                        not (metas.get(f["name"]) or {}).get("plate"):
                    flat_bad.append(f"slide {i}: '{f['name']}' gradient {'/'.join(sorted(cols))}")
                if f["effects"] or f["d3"]:
                    flat_bad.append(f"slide {i}: '{f['name']}' {'3D' if f['d3'] else '/'.join(f['effects'])}")
            if f["prst"] == "blockArc":
                if f["effects"] or f["d3"]:
                    bad.append(f"slide {i}: ring segment '{f['name']}' carries {'/'.join(f['effects']) or '3D'}")
                continue
            if f["prst"] != "donut":
                continue
            meta = metas.get(f["name"], {})
            brand = meta.get("ring") == "brand" or f["adj"] > RING_MARK_MAX + 100
            where = f"slide {i}: '{f['name']}'"
            if not brand:
                n_mark += 1
                if f["effects"] or f["d3"]:
                    bad.append(f"{where} (a diagram mark) carries {'/'.join(f['effects']) or '3D'}")
                continue
            n_ring += 1
            if not any(abs(f["adj"] - a) <= max(60, a * 0.02) for a in RING_ADJ):
                bad.append(f"{where} band {f['adj'] / 1000:.2f}% is not an official Ring proportion")
            if abs(f["w"] - f["h"]) > 0.01:
                bad.append(f"{where} is stretched ({f['w']:.2f} x {f['h']:.2f}in)")
            if kind == "solidFill" and cols != {"128461"} or kind == "gradFill" and not cols <= {"128461", "00392F"} \
                    or kind not in ("solidFill", "gradFill", "blipFill"):
                bad.append(f"{where} is {'/'.join(sorted(cols)) or kind}, not Cato Green")
            if translucent:
                bad.append(f"{where} is translucent")
            if f["effects"] or f["d3"]:
                bad.append(f"{where} carries {'/'.join(f['effects']) or '3D'}")
            cx, cy = f["x"] + f["w"] / 2, f["y"] + f["h"] / 2
            if not (0 <= cx <= 13.333 and 0 <= cy <= 7.5):
                bad.append(f"{where} has its centre off the slide, so its silhouette is lost")
            if contrast("128461", bg) < 2.4:
                bad.append(f"{where} stands on a green surface (#{bg}) where it vanishes")
    out = [Check("brand.ring", "fail" if bad else "pass",
                 f"{n_ring} Cato Ring{'s' if n_ring != 1 else ''} in the Brand Hub's form (official band, 1:1, flat Cato "
                 f"Green, no effects, on a surface it stands out from); {n_mark} diagram ring marks flat and under 12%"
                 if not bad else f"{len(bad)} Ring problems: the Ring must stay in the Brand Hub's form", bad[:20])]
    if strict:
        out.append(Check("brand.flat", "fail" if flat_bad else "pass",
                         "Cato Official: flat Brand Hub colour throughout (only the Hub's gradients, no effects or 3D)"
                         if not flat_bad else f"{len(flat_bad)} shapes are not flat Brand Hub colour", flat_bad[:20]))
    return out


def _rel_lum(rgb):
    import numpy as np
    c = rgb / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def text_clarity(im, e: dict, inside: tuple | None = None) -> dict | None:
    """What a reader sees behind one text element in PowerPoint's render: the words are split from their background
    (Otsu on luminance, the class nearer the text colour, grown by 2 px to drop anti-aliasing), then the background
    is compared with the text colour - its median (is the text readable at all?) and its worst 5% (does something
    bright or dark - a glow, a line, a packet of light, a ring band - run behind the words?). `inside` is the inner
    edge of the text's own panel: its rim frames the words, it doesn't cross them."""
    import numpy as np
    from PIL import ImageFilter
    W, H = im.size
    ppi = W / 13.333
    x0, y0, x1, y1 = _ink_box(e)
    bx = (max(0, int((x0 - 0.02) * ppi)), max(0, int((y0 - 0.02) * ppi)), min(W, int((x1 + 0.02) * ppi)),
          min(H, int((y1 + 0.02) * ppi)))
    if inside is not None:          # a title set close under a lit node's top edge read that rim as a line (a bank's topology slides)
        bx = (max(bx[0], int(inside[0] * ppi)), max(bx[1], int(inside[1] * ppi)), min(bx[2], int(inside[2] * ppi)),
              min(bx[3], int(inside[3] * ppi)))
    if bx[2] - bx[0] < 8 or bx[3] - bx[1] < 6:
        return None
    from PIL import Image
    L = _rel_lum(np.asarray(im.crop(bx), float))
    h_ = e["color"]
    tl = float(_rel_lum(np.array([[int(h_[i:i + 2], 16) for i in (0, 2, 4)]], float))[0])
    light = tl > float(np.median(L))           # lighter than what surrounds it, whatever the absolute level
    hist, edges = np.histogram(L, bins=64, range=(0, 1))
    cum = np.cumsum(hist)
    mids = (edges[:-1] + edges[1:]) / 2
    cum_m = np.cumsum(hist * mids)
    best, thr = -1.0, 0.5
    for k in range(1, 63):
        w0 = cum[k]
        w1 = L.size - w0
        if w0 == 0 or w1 == 0:
            continue
        v = w0 * w1 * (cum_m[k] / w0 - (cum_m[-1] - cum_m[k]) / w1) ** 2
        if v > best:
            best, thr = v, edges[k + 1]
    glyph = (L > thr) if light else (L < thr)
    grown = np.asarray(Image.fromarray((glyph * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    bg = L[~grown]
    if bg.size < 40:
        return None
    ratio = lambda b: (max(tl, b) + 0.05) / (min(tl, b) + 0.05)  # noqa: E731
    # a line through the words, in either polarity (a bright rule behind white text hides inside the glyph class):
    # ink - anything well away from the background - running unbroken far longer than any letter could, across a
    # row or down a column
    base = float(np.median(bg))
    ink = np.abs(L - base) > max(0.04, abs(tl - base) * 0.35)
    size_in = (e.get("size_pt") or 12) / 72

    def longest(a):
        best = 0
        for row in a:
            run = 0
            for v in row:
                run = run + 1 if v else 0
                best = max(best, run)
        return best
    line = longest(ink) > 2.2 * size_in * ppi or longest(ink.T) > 2.0 * size_in * ppi
    return {"median": ratio(base), "worst": ratio(float(np.quantile(bg, 0.95 if light else 0.05))), "line": line}


def check_clarity(pngs: list[Path], manifest: dict) -> list[Check]:
    """Legibility read from PowerPoint's own render, not from the manifest's colours: plates, glows, light packets,
    contour lines and ring bands all count. A text whose background is too close to it fails; one with something
    running behind the words gets a warning."""
    from PIL import Image
    out: list[Check] = []
    n_text = 0
    for s, p in zip(manifest["slides"], pngs):
        im = Image.open(p).convert("RGB")
        by_id = {x["id"]: x for x in s["elements"]}
        for e in s["elements"]:
            if e["role"] not in TEXT_ROLES or not e.get("text") or not e.get("color") or e["name"] in ("Folio", "Quote Mark"):
                continue
            box = by_id.get(e.get("container"))
            inside = (box["x"] + 0.03, box["y"] + 0.03, box["x"] + box["w"] - 0.03, box["y"] + box["h"] - 0.03) \
                if box and box.get("w") and box.get("h") else None
            r = text_clarity(im, e, inside)
            if r is None:
                continue
            n_text += 1
            size = e.get("size_pt") or 0
            big = size >= 18.5 or (size >= 14 and "bold" in (e.get("font_role") or "") or "semibold" in (e.get("font_role") or ""))
            need = 3.0 if big else (4.5 if size >= 9.5 else 3.0)      # source lines are captions, judged as large
            if r["median"] < need:
                out.append(Check("render.text_contrast", "fail", f"'{e['name']}' renders at {r['median']:.1f}:1 against "
                                 f"what is behind it (needs {need}:1)", [e["text"][:80]], s["index"]))
            elif (e.get("meta") or {}).get("under_glass") or (e.get("meta") or {}).get("in_ring"):
                continue                       # words deliberately run under a glass band (statement frost), or a
                                               # number set in its own small Ring, whose stroke the sample catches
            elif r["worst"] < need * 0.8:
                out.append(Check("render.text_crossing", "warn", f"something runs behind '{e['name']}' (the worst of its "
                                 f"background is {r['worst']:.1f}:1) - move the text or quiet what is behind it",
                                 [e["text"][:80]], s["index"]))
            elif r["line"]:
                out.append(Check("render.text_crossing", "warn", f"a line runs through '{e['name']}' - move the text "
                                 "or break the line around it", [e["text"][:80]], s["index"]))
    out.insert(0, Check("render.clarity", "fail" if any(c.status == "fail" for c in out) else "pass",
                        f"read {n_text} text elements in PowerPoint's render against what is actually behind them"))
    return out


def check_renders(pngs: list[Path], manifest: dict) -> list[Check]:
    """Pixel checks on PowerPoint's own render: blank slides and accidental edge clutter."""
    from PIL import Image, ImageStat
    out = []
    for i, p in enumerate(pngs, 1):
        im = Image.open(p).convert("L")
        st = ImageStat.Stat(im)
        if st.stddev[0] < 3:
            out.append(Check("render.blank", "fail", "slide renders blank", [], i))
    out.append(Check("render.slides", "pass" if len(pngs) == manifest["slide_count"] else "fail",
                     f"PowerPoint rendered {len(pngs)} of {manifest['slide_count']} slides"))
    return out


def check_readback_layout(manifest: dict, readback: list[dict]) -> list[Check]:
    """Layout as PowerPoint itself set it (read-back, in points): text that PowerPoint wraps taller than its
    box, and tables whose rows PowerPoint grows past the composed height into what sits below them."""
    out: list[Check] = []
    if len(readback) != manifest["slide_count"]:
        return out                                   # motion.readback already fails a short read-back
    for s, rb in zip(manifest["slides"], readback):
        n, els = s["index"], s["elements"]
        by_name: dict = {}
        for e in els:
            by_name.setdefault(e["name"], e)
        for sh in rb.get("shapes", []):
            e = by_name.get(sh["name"])
            if e is None:
                continue
            top, h = sh["top"] / 72, sh["h"] / 72
            if e["role"] == "table" and h > e["h"] + 0.05:
                x0, x1 = e["x"], e["x"] + e["w"]
                below = [x for x in els if x["id"] not in (e["id"], e.get("container")) and x.get("container") != e["id"]
                         and x["role"] in TEXT_ROLES | {"panel", "chart", "image"} and x["y"] >= e["y"] + e["h"] - 0.02
                         and min(x1, x["x"] + x["w"]) > max(x0, x["x"])]
                edges = [((_text_box(x) if x["role"] in TEXT_ROLES else _box(x))[1], x["name"]) for x in below]
                limit, what = min(edges + [(SAFE[3], "the footer")])
                if top + h > limit + 0.01:
                    out.append(Check("render.table_overflow", "fail",
                                     f"PowerPoint grows '{e['name']}' to {h:.2f}in (composed {e['h']:.2f}in): it ends at "
                                     f"{top + h:.2f}in and runs into {what if what == 'the footer' else repr(what)}", [], n))
            elif e["role"] in TEXT_ROLES | {"panel"} and e.get("text") and sh.get("text_h") is not None:
                meta = e.get("meta") or {}
                if meta.get("fits") is False or (e.get("text_h") or 0) > e["h"] + 0.04:
                    continue                         # the composer's own measurement already fails it
                insets = 0.0 if e["role"] in TEXT_ROLES else meta.get("insets", 0.05)
                inner, th = h - 2 * insets, sh["text_h"] / 72
                if th > inner + 0.06:
                    out.append(Check("render.text_overflow", "fail",
                                     f"PowerPoint sets '{e['name']}' {th:.2f}in tall in a {max(0.0, inner):.2f}in box "
                                     f"(composed for {e.get('text_h') or 0:.2f}in)", [e["text"][:80]], n))
    if not out:
        out.append(Check("render.layout", "pass", "PowerPoint's own layout keeps text inside its boxes and tables above "
                                                  "what follows them"))
    return out
