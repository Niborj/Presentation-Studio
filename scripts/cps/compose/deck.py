"""Deck assembly: base template -> slides -> motion -> manifest."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from pptx import Presentation

from ..animate.engine import MotionPlan, apply as apply_motion
from ..core import BASE_TEMPLATE
from . import i18n
from .canvas import SlideCanvas

GREEN_LAYOUTS = {"Title", "Section Divider", "Statement Green", "Blank Green", "Closing"}

# what a cut between two slides means (Deck._role), and the transition each role gets by default;
# looks override the vocabulary (looks.Look.transitions)
HERO_KINDS = {"statement", "quote", "big_number", "image_ring", "photo_split"}
DATA_KINDS = {"chart", "table", "ring_stats", "stat_row", "dot_matrix", "range_bars"}
SEQUENCE_KINDS = {"process", "timeline", "roadmap", "cycle", "flow", "cta", "agenda", "ring_list"}
NO_AUTO_PAIR = {"section", "title", "closing", "template_slide", "zoom_focus", "before_after"}
DEFAULT_VOCAB = {"content": "fade", "shift": "reveal", "open": "fade", "sequence": "push_left", "data": "wipe",
                 "hero": "fade_black", "section": "reveal_black", "close": "fade_black"}
ROLE_MS = {"content": 800, "shift": 900, "open": 1000, "sequence": 900, "data": 800, "hero": 1000, "section": 1200,
           "close": 1200}
FLOW_ROLES = {"content", "shift"}     # Morph-flow looks glide between content slides; structural cuts keep their own


@dataclass
class SlideRecord:
    index: int
    archetype: str
    layout: str
    surface: str
    canvas: SlideCanvas
    plan: MotionPlan = field(default_factory=MotionPlan)
    transition: str | None = "fade"
    transition_ms: int = 700
    notes: str = ""
    facts: list[str] = field(default_factory=list)
    embedded_media: list[str] = field(default_factory=list)
    spec_id: str | None = None
    transition_note: str | None = None
    meta: dict = field(default_factory=dict)


class Deck:
    def __init__(self, theme: str = "dark", template: Path = BASE_TEMPLATE, look=None, motion: str = "standard"):
        self.prs = Presentation(str(template))
        i18n.localize_masters(self.prs)
        self.theme = theme
        self.look = look
        self.motion_level = motion
        masters = self.prs.slide_masters
        self.layouts_by = {"light": {l.name: l for l in masters[0].slide_layouts},
                           "dark": {l.name: l for l in masters[1].slide_layouts}}
        self.master = masters[1 if theme == "dark" else 0]
        self.layouts = self.layouts_by[theme]
        self.slides: list[SlideRecord] = []
        self.media_cache: dict = {}
        self.section = (0, 0)       # (current, total) - for progress dots
        self.chapter: tuple[int, str] | None = None   # (number, title) of the current section
        self.dna: dict = {}         # the deck's own style choices (archetypes/base.py DNA), dealt once per deck
        self.icons = "matched"      # "matched": every icon in one ink (canvas.icon); "official": the official colours

    def add(self, archetype: str, layout: str = "Title Only", surface: str | None = None) -> SlideRecord:
        native = "green" if layout in GREEN_LAYOUTS else self.theme
        from .looks import rhythm
        cycle = rhythm(self.look, self.theme) if self.look is not None else ()
        if surface is None and cycle and layout not in GREEN_LAYOUTS:
            # Robin-Video rhythm: each chapter gets its own surface; without chapters it turns every two slides
            k = self.section[0] if self.section[1] else len(self.slides) // 2
            native = cycle[k % len(cycle)]
        surf = surface or native
        # a light slide in a dark deck (or vice versa) uses the other master, so its footer
        # logo and text colours are right for that surface
        master = "light" if surf == "light" else ("dark" if surf == "dark" else self.theme)
        if master == "light" and surf != "light" and layout not in GREEN_LAYOUTS:
            # a pine, charcoal or green slide in a light deck: the light master's footer (a dark green logo, dark
            # page number) all but vanished on it wherever the look drew no atmosphere to redraw the footer over (1.26)
            master = "dark"
        lay = self.layouts_by[master].get(layout) or self.layouts[layout]
        slide = self.prs.slides.add_slide(lay)
        canvas = SlideCanvas(slide, surf, deck=self)
        layout_surface = "green" if layout in GREEN_LAYOUTS else master
        if surf != layout_surface:
            canvas.background(surf)
        rec = SlideRecord(len(self.slides) + 1, archetype, layout, surf, canvas)
        self.slides.append(rec)
        if self.look is not None:
            from . import looks
            tree = canvas.tree
            before = len(tree)
            n_el = len(canvas.elements)
            looks.atmosphere(canvas, self.look, archetype, rec.index - 1, rec, self.motion_level)
            if len(canvas.elements) > n_el:
                # layout art (footer, hero logo) draws *below* slide objects, so a slide-level
                # atmosphere would hide it: redraw it just above the atmosphere
                if layout in ("Title", "Closing"):
                    canvas.logo(0.6, 0.6, 1.15, name="Hero Logo (slide)").role = "decor"
                else:
                    canvas.footer_overlay()
            # everything added so far goes to the back, beneath the layout placeholders
            new = list(tree)[before:]
            for k, node in enumerate(new):
                tree.remove(node)
                tree.insert(2 + k, node)
            # chapter position now reads from the chapter eyebrow and the progress line (Robin-Video)
        if layout in ("Title", "Closing") and surf == "light" and not any(e.name == "Hero Logo (slide)" for e in canvas.elements):
            # the Title and Closing layouts carry a white logo for the green hero; on white paper it would vanish
            canvas.logo(0.6, 0.6, 1.15, name="Hero Logo (slide)").role = "decor"
        return rec



    # ------------------------------------------------------------ transitions and logical Morph
    def _base(self, rec: SlideRecord) -> str:
        return rec.archetype.split(":")[0]

    def _role(self, prev: SlideRecord, rec: SlideRecord) -> str:
        """What the cut between two slides means - the look turns that into a transition."""
        b, pb = self._base(rec), self._base(prev)
        if b == "section":
            return "section"
        if b == "closing":
            return "close"
        if b in HERO_KINDS:
            return "hero"
        if pb in HERO_KINDS or pb in ("title", "section"):
            return "open"            # the first content after a hero moment
        if b in DATA_KINDS:
            return "data"
        if b in SEQUENCE_KINDS and pb in SEQUENCE_KINDS:
            return "sequence"
        from .archetypes import CATALOG
        if CATALOG.get(b, {}).get("group") != CATALOG.get(pb, {}).get("group"):
            return "shift"           # a different kind of idea (narrative -> diagram -> proof)
        return "content"

    def _carried(self, prev: SlideRecord, rec: SlideRecord) -> set[str]:
        """Forced '!!' objects that genuinely travel from prev to rec (not persistent chrome)."""
        pe = {e.name: e for e in prev.canvas.elements if e.name.startswith("!!")}
        ne = {e.name: e for e in rec.canvas.elements if e.name.startswith("!!")}
        out = set()
        for n in set(pe) & set(ne):
            if n.startswith(("!!Progress", "!!Ambient")):
                continue                                  # chrome: present everywhere, carries no meaning
            if n == "!!Ring Hero" and max(pe[n].w, ne[n].w) < 1.0:
                continue                                  # two corner anchors: chrome, not a journey
            if n.startswith("!!Chapter") and self._base(prev) not in ("section", "agenda") and self._base(rec) != "section":
                continue                                  # the chapter eyebrow stays put inside a chapter
            a_, b_ = pe[n], ne[n]
            if max(abs(a_.x - b_.x), abs(a_.y - b_.y), abs(a_.w - b_.w), abs(a_.h - b_.h)) < 0.3:
                continue                                  # it would not move: nothing for Morph to tell
            out.add(n)
        return out

    def _pair_same_composition(self, prev: SlideRecord, rec: SlideRecord) -> set[str]:
        """Two slides of the same composition: their like-named parts become forced Morph pairs
        (the structure stays, the content changes) - e.g. a process that gains a step."""
        if self._base(prev) != self._base(rec) or self._base(rec) in NO_AUTO_PAIR:
            return set()
        skip = ("Headline", "Kicker", "Source", "Footer", "Atmosphere", "Hero Logo", "Progress Dot", "Folio")

        def bare(name: str) -> str:
            return name[2:] if name.startswith("!!") else name

        # compared by bare name: pairing this slide with the one before already renamed its parts '!!', and a run of
        # three would otherwise lose the third (its bare names matched nothing, so everything on it faded in again)
        pn = {bare(e.name): e for e in prev.canvas.elements if not bare(e.name).startswith(skip)}
        nn = {bare(e.name): e for e in rec.canvas.elements if not bare(e.name).startswith(skip)}
        # a part both slides already name '!!' is chrome Morph holds anyway: it does not make two slides one composition
        common = {n for n in set(pn) & set(nn) if not (pn[n].name.startswith("!!") and nn[n].name.startswith("!!"))}
        if len(common) < 3:
            return set()
        for n in common:
            for el, cv in ((pn[n], prev.canvas), (nn[n], rec.canvas)):
                if not el.name.startswith("!!"):
                    cv.rename(el, "!!" + n)
        return {"!!" + n for n in common}

    @staticmethod
    def _arrive_by_morph(rec: SlideRecord, carried: set[str]) -> None:
        """An object Morph carries is already on screen when the slide lands: an entrance effect
        would hide it during the transition and replay it after - drop those entrances."""
        from ..animate.engine import ENTRANCE
        ids = {e.id for e in rec.canvas.elements if e.name in carried}
        kept, click = [], False
        for e in rec.plan.effects:
            if e.spid in ids and e.kind in ENTRANCE:
                click = click or e.trigger == "click"       # a step whose first part Morph carries still waits for its click
                continue
            if e.ambient and e.trigger != "click":
                kept.append(e)                              # living light on a carried part starts as the slide lands
                continue
            if click and e.trigger != "click":
                e.trigger = "click"
            click = False
            kept.append(e)
        if len(kept) != len(rec.plan.effects):
            rec.plan.effects[:] = kept
            rec.meta["morph_arrivals"] = sorted(carried)

    def plan_transitions(self) -> None:

        if self.motion_level == "none":
            for rec in self.slides:
                if not rec.meta.get("transition_fixed"):
                    rec.transition, rec.transition_ms = "fade", 600
            return
        vocab = dict(DEFAULT_VOCAB)
        if self.look is not None:
            vocab.update(self.look.transitions)
        for i, rec in enumerate(self.slides):
            if i == 0 or rec.meta.get("transition_fixed"):
                continue
            prev = self.slides[i - 1]
            role = self._role(prev, rec)
            carried = self._carried(prev, rec) or self._pair_same_composition(prev, rec)
            if carried:
                # everything Morph pairs is on screen as the slide lands - the travellers and the '!!' chrome
                # that holds still (a chapter eyebrow) - so none of it may replay an entrance
                held = {e.name for e in rec.canvas.elements if e.name.startswith("!!")} & \
                       {e.name for e in prev.canvas.elements if e.name.startswith("!!")}
                self._arrive_by_morph(rec, carried | held)
                rec.transition = "morph"
                rec.transition_ms = 1600 if "!!Ring Hero" in carried or any(n.startswith("!!Chapter") for n in carried) else 1300
                rec.transition_note = f"{role}: Morph carries " + ", ".join(sorted(carried)[:3]) + ("..." if len(carried) > 3 else "")
            elif rec.meta.get("appendix") == "page":
                # reference pages, opened from the index as often as in order: a quick fade, never a show
                rec.transition, rec.transition_ms = "fade", 500
                rec.transition_note = "appendix: quick fade (reference page)"
            elif (self.look is not None and self.look.morph_flow and role in FLOW_ROLES
                  and self.motion_level in ("standard", "cinematic")):
                rec.transition, rec.transition_ms = "morph", 1200
                rec.transition_note = f"{role}: Morph flow (the light glides)"
                # the '!!' chrome both slides share (chapter eyebrow, progress line) is held by the Morph: an entrance
                # would blink it out for the transition and fade it back (found by motion.plan, 1.6)
                held = {e.name for e in rec.canvas.elements if e.name.startswith("!!")} & \
                       {e.name for e in prev.canvas.elements if e.name.startswith("!!")}
                self._arrive_by_morph(rec, held)
            else:
                t = vocab.get(role, vocab["content"])
                recent = [r.transition for r in self.slides[max(0, i - 2):i]]
                if len(recent) == 2 and recent[0] == recent[1] == t:
                    # never three identical cuts in a row: the alternate keeps the rhythm alive. A calm look whose shift,
                    # open and content cuts are all one fade (Brief) falls back on a plain cut, the calmest change
                    # there is (2.0 trials: 13 of 14 Brief slides faded, six in a row)
                    t = next(x for x in (vocab["shift"], vocab["open"], vocab["content"], "cut", "fade") if x != t)
                rec.transition, rec.transition_ms = t, ROLE_MS.get(role, 800)
                rec.transition_note = f"{role}: {t}"
        # pairing the next slide renames this one's parts ('!!'), after this slide's own arrivals were settled: once
        # every pair is named, whatever a Morph really carries in must not replay an entrance (found rebuilding a
        # three-slide build_step run, where the middle slide's stepper both Morphed and faded in)
        for i, rec in enumerate(self.slides[1:], 1):
            if rec.transition == "morph":
                prev = self.slides[i - 1]
                held = {e.name for e in rec.canvas.elements if e.name.startswith("!!")} & \
                       {e.name for e in prev.canvas.elements if e.name.startswith("!!")}
                self._arrive_by_morph(rec, held)

    def add_progress(self) -> None:
        """Robin-Video's progress line: a thin Highlight Green rule whose length is the share of the story told.
        Named '!!Progress', so Morph grows it. The deck's DNA picks the device: a line along the bottom edge, a line
        along the top edge, or a rail cut into the deck's chapters that fills chapter by chapter."""
        from . import fx
        story = [r for r in self.slides if not r.meta.get("appendix")]   # the appendix is past the end of the story
        n = len(story)
        style = self.dna.get("progress", "line")
        # the chapters as runs of slides: a run starts at each section divider (and at slide 1)
        runs, start = [], 1
        for r in story:
            if self._base(r) == "section" and r.index > start:
                runs.append((start, r.index - 1))
                start = r.index
        runs.append((start, n))
        if style == "segments" and not 3 <= len(runs) <= 9:
            style = "line"                                               # a rail needs chapters to cut it into
        for rec in self.slides:
            if self._base(rec) in ("title", "closing") or n < 4 or rec.meta.get("appendix"):
                continue
            c = rec.canvas
            lit = c.s["accent"] if c.surface_name != "light" else c.s["brand"]
            glow = fx.effects(fx.glow(lit, 4, 35)) if c.dark else ""
            none = "<a:ln><a:noFill/></a:ln>"
            if style == "segments":
                gap, x = 0.07, 0.0
                for k, (a, b) in enumerate(runs):
                    w = 13.333 * (b - a + 1) / n - (gap if k < len(runs) - 1 else 0)
                    done = min(1.0, max(0.0, (rec.index - a + 1) / (b - a + 1)))
                    c.shape("rect", x, 7.455, w, 0.045, name=f"!!Progress Rail {k + 1}", role="decor", overlap_ok=True,
                            fill_raw=fx.linear([(c.s["text_muted"], 0, 26), (c.s["text_muted"], 100, 14)], 0), line_raw=none)
                    if done > 0:
                        c.shape("rect", x, 7.455, max(0.02, w * done), 0.045, name=f"!!Progress {k + 1}", role="decor",
                                overlap_ok=True, fill_raw=fx.linear([(c.s["brand"], 0, 70), (lit, 100, None)], 0),
                                line_raw=none, effects_raw=glow if a <= rec.index <= b else "")
                    x += w + gap
            else:
                w = 13.333 * rec.index / n
                c.shape("rect", 0, 0.0 if style == "top" else 7.455, w, 0.045, name="!!Progress", role="decor", overlap_ok=True,
                        fill_raw=fx.linear([(c.s["brand"], 0, 70), (lit, 100, None)], 0), line_raw=none, effects_raw=glow)
            for sid in rec.meta.get("on_top", []):          # a capture that zooms to fill the slide covers the chrome
                node = c._find(sid)
                parent = node.getparent()
                parent.remove(node)
                parent.append(node)

    def finalize(self) -> None:
        self.add_progress()
        self.plan_transitions()
        for rec in self.slides:
            if rec.meta.get("appendix") == "page":
                for e in rec.plan.effects:                  # a page opened from the index is whole: no click to build it
                    if e.trigger == "click":
                        e.trigger = "after"
            rec.canvas.remove_empty_placeholders()
            if self.look is not None and self.look.strict:
                from .fx import flatten
                flatten(rec.canvas.slide._element)              # Cato Official: flat Brand Hub colour only (2.1)
            apply_motion(rec.canvas.slide._element, rec.plan, rec.transition, rec.transition_ms)
            if rec.notes:
                rec.canvas.notes(rec.notes)

    def save(self, path: Path) -> Path:
        self.finalize()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(path))
        return path

    # ------------------------------------------------------------ manifest
    def manifest(self) -> dict:
        slides = []
        for r in self.slides:
            kinds = []
            if r.transition == "morph":
                kinds.append("morph_transition")
            elif r.transition and r.transition != "none":
                kinds.append("slide_transition")
            if r.plan:
                kinds.append("object_animation")
            if r.embedded_media:
                kinds.append("embedded_motion_media")
            morph_names = sorted({e.name for e in r.canvas.elements if e.name.startswith("!!")})
            slides.append({
                "index": r.index, "id": r.spec_id, "archetype": r.archetype, "layout": r.layout, "surface": r.surface,
                "motion": kinds or ["static"],
                "transition": {"type": r.transition or "none", "duration_ms": r.transition_ms,
                               **({"note": r.transition_note} if r.transition_note else {})},
                "morph_objects": morph_names,
                **({"variant": r.meta["variant"]} if r.meta.get("variant") else {}),
                **({"appendix": r.meta["appendix"]} if r.meta.get("appendix") else {}),
                "effects": [{"spid": e.spid, "shape": self._name(r, e.spid), "kind": e.kind, "trigger": e.trigger,
                             "delay_ms": e.delay_ms, "duration_ms": e.dur_ms,
                             **({"ambient": True} if e.ambient else {}), **({"repeat": e.repeat} if e.repeat else {}),
                             **({"paragraph": e.paragraph} if e.paragraph is not None else {}),
                             **({"chart_build": e.chart} if e.chart else {})} for e in r.plan.effects],
                "embedded_media": [{"file": m, "editable": False, "label": "non-editable motion element"} for m in r.embedded_media],
                "facts": r.facts,
                "elements": [{k: v for k, v in asdict(el).items() if k != "meta"} | {"meta": el.meta} for el in r.canvas.elements],
            })
        return {"theme": self.theme, "slide_count": len(self.slides), "slides": slides}

    @staticmethod
    def _name(r: SlideRecord, spid: int) -> str:
        return next((e.name for e in r.canvas.elements if e.id == spid), f"#{spid}")

    def write_manifest(self, path: Path) -> Path:
        path.write_text(json.dumps(self.manifest(), indent=1, default=str))
        return path
