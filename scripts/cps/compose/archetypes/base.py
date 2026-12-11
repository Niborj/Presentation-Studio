"""Shared frame, grid and motion helpers for archetypes."""
from __future__ import annotations

from dataclasses import dataclass, field

from ...animate.engine import Effect
from ...core import tokens
from .. import i18n
from ..canvas import Element, plain
from ..deck import Deck, SlideRecord

# grid (inches) - see assets/brand/tokens.json "grid"
L = 0.6
R = 13.333 - 0.6
CW = R - L
TOP = 2.2            # content top under a 1-2 line headline
BOTTOM = 6.45        # content must end above the source line
SRC_Y = 6.56         # source / footnote line
FOOTER_Y = 6.88      # footer band (logo, confidentiality, number) - keep clear

LEVELS = {"none": 0, "subtle": 1, "standard": 2, "cinematic": 3}


@dataclass
class Ctx:
    deck: Deck
    motion: str = "standard"       # none | subtle | standard | cinematic
    trigger: str = "auto"          # auto: builds play on entry | click: progressive disclosure
    mode: str = "executive"
    theme: str = "dark"
    section_index: int = 0
    section_count: int = 0
    slide_no: int = 0
    prev_archetype: str | None = None
    warnings: list[str] = field(default_factory=list)
    seed: int = 0                  # the deck's variety seed (meta.seed, else its title): which layout variants it gets
    uses: dict = field(default_factory=dict)
    classic: bool = False          # meta.variety: classic - the pre-1.26 chooser (rebuilds of older decks keep their layouts)
    avoid: dict = field(default_factory=dict)    # "archetype:variant" -> weight: what the last decks used (variety.deal)
    used: dict = field(default_factory=dict)     # "archetype:variant" -> times used in this deck
    last: dict = field(default_factory=dict)     # archetype -> the form its last slide took
    fixed: dict = field(default_factory=dict)    # deck-level choices already made (chapter style, the deck's DNA)
    forms: list = field(default_factory=list)    # every form this deck used, in order ("archetype:variant")
    replay: dict = field(default_factory=dict)   # archetype -> the forms its slides took last build, in order (a rebuild)
    kept_dna: dict = field(default_factory=dict) # the style choices the deck was dealt last build (a rebuild)

    # ------------------------------------------------------------ the deal (references/variety.md)
    def _rank(self, key: str, v: str) -> tuple:
        """Forms the last decks used go to the back of the queue; the deck's seed orders the rest. A form no deck
        has used for two decks counts as fresh, like one never used: ranked strictly by age, every type with four
        layouts would come round together every fourth deck, and two decks four apart would share half their hand."""
        import zlib
        w = round(self.avoid.get(f"{key}:{v}", 0.0), 3)
        return (0.0 if w <= 0.334 else w, zlib.crc32(f"{self.seed}:{key}:{v}".encode()))

    def deal(self, key: str, options) -> str:
        """One deck-level choice (corner style, frame mark, progress device, title composition...): the option the
        recent decks used least, the seed deciding between equals. The classic chooser keeps the first option."""
        if key not in self.fixed:
            opts = list(options)
            self.fixed[key] = opts[0] if self.classic or len(opts) == 1 else min(opts, key=lambda v: self._rank(key, v))
        return self.fixed[key]

    def pool(self, archetype: str, spec: dict) -> list[str]:
        """Every form of an archetype that can hold this slide's content in this look."""
        look = getattr(self.deck, "look", None)
        quiet = look is not None and (look.ambient < 1 or look.name in QUIET_LOOKS)
        strict = look is not None and look.strict
        only = next((forms for field_, forms in NEEDS.get(archetype, {}).items() if spec.get(field_)), None)
        out = []
        for v in VARIANTS[archetype] + EXPLICIT.get(archetype, ()):
            key = f"{archetype}:{v}"
            fits = FITS.get((archetype, v))
            if (only is not None and v not in only) or (fits is not None and not fits(spec)):
                continue
            if DROPS.get(key, lambda s: ())(spec):          # it would leave out something the slide carries
                continue
            if (quiet and key in BOLD) or (key in ONCE and self.used.get(key)) or key in ASKED or (strict and key in STRICT_OFF):
                continue
            out.append(v)
        return out or [VARIANTS[archetype][0]]

    def _took(self, archetype: str, v: str, count: bool = True) -> str:
        key = f"{archetype}:{v}"
        self.used[key] = self.used.get(key, 0) + 1
        if count:
            self.uses[archetype] = self.uses.get(archetype, 0) + 1
        self.last[archetype] = v
        self.forms.append(key)
        return v

    def variant(self, archetype: str, spec: dict) -> str:
        """The layout this slide uses (references/variety.md). A spec's `variant` wins. Otherwise the deck is dealt
        one: from every form that fits the content - the on-request forms included - the one this deck has used
        least, in an order that puts what the last decks used at the back and lets the deck's seed decide the rest.
        The look's own form leads the first time unless the last decks led with it too. Chapter dividers keep one
        style per deck; a form never repeats back to back. Rebuilding a deck keeps its layouts."""
        dealt = spec.get("_dealt")
        if dealt and dealt[0] == archetype:
            return dealt[1]                              # already dealt for this slide (archetypes._with_forms)
        opts = VARIANTS[archetype]
        extra = EXPLICIT.get(archetype, ())
        want = spec.get("variant")
        look_ = getattr(self.deck, "look", None)
        if want and look_ is not None and look_.strict and f"{archetype}:{want}" in STRICT_OFF:
            self.warnings.append(f"slide {self.slide_no}: Cato Official keeps to the plain layouts; '{archetype}:{want}' "
                                 "is not one, so the slide takes a plain layout")
            want = None
        queue = self.replay.get(archetype)
        kept = queue.pop(0) if queue else None           # what this slide took the last time the deck was built
        if want in opts or want in extra:
            # a layout set by hand that has no place for a field the slide carries: say so, the field is not drawn
            lost = [f for f, forms in NEEDS.get(archetype, {}).items() if spec.get(f) and want not in forms]
            lost += [f for f in DROPS.get(f"{archetype}:{want}", lambda s: ())(spec)]
            for f in lost:
                self.warnings.append(f"slide {self.slide_no}: the {archetype} layout '{want}' has no place for `{f}`; it is "
                                     "not shown. Leave `variant` out and the build picks a layout that draws it")
            return self._took(archetype, want, count=not self.classic)
        if want:
            self.warnings.append(f"slide {self.slide_no}: {archetype} has no variant '{want}' ({', '.join(opts + extra)})")
        if self.classic:
            return self._took(archetype, self._classic(archetype, spec), count=False)
        if archetype in DECK_LEVEL and archetype in self.fixed:
            return self._took(archetype, self.fixed[archetype])
        pool = self.pool(archetype, spec)
        if kept in pool:                                 # a rebuild plays the hand it was dealt, whatever has been added since
            if archetype in DECK_LEVEL:
                self.fixed[archetype] = kept
            return self._took(archetype, kept)
        order = sorted(pool, key=lambda v: self._rank(archetype, v))
        look = getattr(self.deck, "look", None)
        pref = (look.variants or {}).get(archetype) if look is not None else None
        if pref in pool and not self.uses.get(archetype) and self.avoid.get(f"{archetype}:{pref}", 0.0) < 0.5:
            pick = pref                                  # the look's own form leads, unless the last decks led with it
        else:
            cand = [v for v in order if v != self.last.get(archetype)] or order
            pick = min(cand, key=lambda v: (self.used.get(f"{archetype}:{v}", 0), order.index(v)))
        if archetype in DECK_LEVEL:
            self.fixed[archetype] = pick
        return self._took(archetype, pick)

    def _classic(self, archetype: str, spec: dict) -> str:
        """The chooser exactly as it was before 1.26: the look's form first, the rotating forms only, 1.8 archetypes
        keep their original on first use. Decks built before 1.26 rebuild with it, so their layouts do not move."""
        import zlib
        opts = VARIANTS[archetype]
        look = getattr(self.deck, "look", None)
        pref = (look.variants or {}).get(archetype) if look is not None else None
        fits = CLASSIC_FITS.get((archetype, pref))
        if pref and (archetype in DECK_LEVEL or not self.uses.get(archetype)) and (fits is None or fits(spec)):
            self.uses[archetype] = self.uses.get(archetype, 0) + 1
            return pref
        base = 0 if archetype in FIRST_KEEPS_ORIGINAL else (self.seed + zlib.crc32(archetype.encode())) % len(opts)
        if archetype in DECK_LEVEL:
            return opts[base]
        k = self.uses.get(archetype, 0)
        self.uses[archetype] = k + 1
        return opts[(base + k) % len(opts)]


# layout variants per archetype - the first is the original composition (references/variety.md)
VARIANTS = {
    "orbit": ("ring",),
    "stat_row": ("cards",),
    "section": ("ring", "type", "split"),
    "statement": ("ring", "centered", "rule"),
    "big_number": ("split", "hero", "stacked"),
    "quote": ("left", "centered"),
    "process": ("row", "column"),
    "pillars": ("columns", "rows"),
    "comparison": ("panel", "pairs"),
    "agenda": ("list", "tiles"),
    "cta": ("columns", "rows"),
    "converge": ("bowtie", "spiral"),
    # 1.8 (references/infographic-study.md): new compositions for archetypes that had one geometry
    "cycle": ("ring", "aperture", "swirl"),
    "timeline": ("axis", "wave"),
    "roadmap": ("track", "road"),
    "ring_stats": ("gauges", "radial", "arc"),
    "layers": ("bars", "stack"),
    "hub_spoke": ("radial", "branches"),
    "range_bars": ("bars",),
    "capability_grid": ("grid",),
    "team": ("row",),
}
# compositions chosen only deliberately - by `variant:` or by a look that prefers them (Look.variants) - and never
# rotated in, so a deck built before they existed keeps its layouts (1.9: the Relief forms, the racetrack)
EXPLICIT = {"hub_spoke": ("lens", "constellation", "beacon"), "ring_stats": ("dial", "faders"), "range_bars": ("faders",), "roadmap": ("racetrack", "groove", "perspective", "gauge"),
            "statement": ("paper", "sonar", "frost"), "section": ("chevrons", "glass"), "cycle": ("infinity", "dish", "iso", "rim", "belt", "knot"),
            "big_number": ("terraces", "slice"), "layers": ("glass",), "converge": ("lock",), "orbit": ("iso",), "stat_row": ("glass",),
            "process": ("serpentine",), "capability_grid": ("hive",),
            "team": ("fan",), "timeline": ("horizon",), "cta": ("climb",),
            # the tree's own function has always drawn three ways (`variant` or `direction`): top-down is its original,
            # and the two sideways trees are asked for by name, so a plug-in tree form leaves them understood (2.0)
            "tree": ("right", "bilateral")}
DECK_LEVEL = {"section"}


def _n(spec: dict, *keys: str) -> int:
    return len(next((spec[k] for k in keys if spec.get(k)), []))


def _hive_fits(spec: dict) -> bool:
    from .hive import words_fit                         # the cells' own measure (imported late: hive imports base)
    return words_fit(spec)


def _climb_fits(spec: dict) -> bool:
    from .climb import ask_fits                         # an ask that fits the destination disc
    return ask_fits(spec)


def _lit_stage(spec: dict) -> bool:
    return any(isinstance(s, dict) and s.get("highlight") for s in spec.get("stages", []))


def _pct(spec: dict) -> bool:
    import re
    mt = re.match(r"^\s*(\d+(?:[.,]\d+)?)\s*%\s*$", str(spec.get("value", "")))
    return bool(mt) and 0 < float(mt.group(1).replace(",", ".")) < 100


def _even_points(spec: dict) -> bool:
    a, b = (spec.get("left") or {}).get("points") or [], (spec.get("right") or {}).get("points") or []
    return 0 < len(a) == len(b) <= 5


# a form is dealt only where it can hold the slide's content: item counts it would otherwise clamp, fields it needs
# (a `current` phase, an `ask`), shapes it must never draw (four curled arms). Asking for a form by `variant:` still
# gets it, with a warning about what it cannot take.
FITS = {
    ("hub_spoke", "beacon"): lambda s: _n(s, "spokes") <= 6,
    ("orbit", "iso"): lambda s: _n(s, "items") <= 6,
    ("process", "column"): lambda s: _n(s, "steps") <= 5,
    # the ribbon draws numbers, not icons: steps that carry icons go to a layout that shows them
    ("process", "serpentine"): lambda s: 3 <= _n(s, "steps") <= 6 and not any(
        isinstance(x, dict) and x.get("icon") for x in s.get("steps") or []),
    ("roadmap", "track"): lambda s: not s.get("milestones"),
    ("roadmap", "road"): lambda s: not s.get("milestones"),
    ("roadmap", "racetrack"): lambda s: bool(s.get("milestones")),
    ("roadmap", "gauge"): lambda s: bool(s.get("current")) and not s.get("milestones") and _n(s, "phases") <= 5,
    ("roadmap", "perspective"): lambda s: not s.get("milestones"),
    ("cycle", "ring"): lambda s: _n(s, "stages") <= 6,
    ("cycle", "aperture"): lambda s: _n(s, "stages") <= 6,
    ("cycle", "swirl"): lambda s: _n(s, "stages") in (3, 5, 6),
    ("cycle", "infinity"): lambda s: _n(s, "stages") <= 6,
    ("cycle", "rim"): _lit_stage,                       # a lit rim says "we are here": only when the spec says where
    ("cycle", "knot"): lambda s: _n(s, "stages") in (3, 5, 6),
    ("converge", "bowtie"): lambda s: 3 <= _n(s, "inputs", "items") <= 6,     # two inputs are a lock, not a funnel
    ("converge", "spiral"): lambda s: _n(s, "inputs", "items") >= 3 and _n(s, "inputs", "items") != 4,
    ("converge", "lock"): lambda s: _n(s, "inputs", "items") in (2, 4),
    ("capability_grid", "hive"): lambda s: _hive_fits(s),
    ("timeline", "horizon"): lambda s: _n(s, "events") <= 6,
    ("cta", "climb"): lambda s: bool(s.get("ask")) and _climb_fits(s),
    ("agenda", "tiles"): lambda s: _n(s, "items") <= 5,
    ("comparison", "pairs"): _even_points,
    ("big_number", "slice"): _pct,
    ("ring_stats", "gauges"): lambda s: _n(s, "stats") <= 4,
    ("ring_stats", "radial"): lambda s: _n(s, "stats") <= 4,
    ("ring_stats", "arc"): lambda s: _n(s, "stats") <= 4,
    ("ring_stats", "dial"): lambda s: _n(s, "stats") <= 4,
    ("ring_stats", "faders"): lambda s: _n(s, "stats") >= 2,
}
def _about_seeing(spec: dict) -> bool:
    """The sonar is a picture of detection. It is dealt to a statement about seeing, finding or catching something,
    not to any punchline (1.26: it was drawn behind a line about stitching tools together)."""
    import re
    return bool(re.search(r"\b(see|sees|seen|seeing|sight|visib\w*|invisib\w*|blind\w*|watch\w*|detect\w*|find|finds|"
                          r"finding|found|spot|spots|spotted|catch\w*|caught|hunt\w*|signal\w*|listen\w*|hear|hears|"
                          r"heard|scan\w*|radar|sonar|track\w*|trace\w*|discover\w*|notice\w*|alert\w*|monitor\w*|"
                          r"observ\w*|hidden|hide|hides|hiding|unseen|search\w*|look|looks|looking)\b",
                          str(spec.get("text", "")), re.I))


def _statement_holds(spec: dict, w: float, h: float, start: float, floor: float, lines: int) -> bool:
    from .. import textfit
    from ..canvas import plain
    return textfit.fit(plain(str(spec.get("text", ""))), "headline", w * 72, h * 72, start, floor, 0.95, max_lines=lines).fits


# the drawn statements set their words in their own boxes: they are dealt only words that fit them
FITS.update({
    ("statement", "frost"): lambda s: _statement_holds(s, CW, 3.0, 96, 56, 2),
    ("statement", "sonar"): lambda s: _about_seeing(s) and _statement_holds(s, 7.4, 3.9, 56, 36, 4),
    ("statement", "paper"): lambda s: _statement_holds(s, 10.63, 3.3, 60, 40, 3),
})
# the fit rules the classic chooser used (1.19-1.25), kept so that rebuilds of older decks choose exactly as they did
CLASSIC_FITS = {
    ("hub_spoke", "beacon"): lambda s: _n(s, "spokes") <= 6,
    ("orbit", "iso"): lambda s: _n(s, "items") <= 6,
    # the ribbon draws numbers, not icons: steps that carry icons go to a layout that shows them
    ("process", "serpentine"): lambda s: 3 <= _n(s, "steps") <= 6 and not any(
        isinstance(x, dict) and x.get("icon") for x in s.get("steps") or []),
    ("roadmap", "gauge"): lambda s: bool(s.get("current")) and not s.get("milestones") and _n(s, "phases") <= 5,
    ("roadmap", "perspective"): lambda s: not s.get("milestones"),
    ("cycle", "rim"): _lit_stage,
    ("cycle", "knot"): lambda s: _n(s, "stages") in (3, 5, 6),
    ("converge", "lock"): lambda s: _n(s, "inputs", "items") in (2, 4),
    ("capability_grid", "hive"): lambda s: _hive_fits(s),
    ("timeline", "horizon"): lambda s: not s.get("span") and _n(s, "events") <= 6,
    ("cta", "climb"): lambda s: _climb_fits(s),
}
# a field only some forms draw: a slide that sets it is dealt one of those (the others would drop it)
NEEDS = {"cycle": {"callout": ("ring",)}, "timeline": {"span": ("axis",)}, "layers": {"explode": ("stack",)},
         "pillars": {"lead": ("portico",)}}          # only the portico's lintel carries a lead
# a field some forms have no place for: a slide that carries it is not dealt them (1.26: a centre label was dropped)
DROPS = {"cycle:dish": lambda s: ("center",) if s.get("center") else (),
         "cycle:iso": lambda s: ("center",) if s.get("center") else (),
         "cycle:knot": lambda s: ("center",) if s.get("center") and _n(s, "stages") == 3 else ()}
# forms with a lot of theatre (plexus meshes, beams, paper cuts, sonar): looks that promise calm are never dealt them
BOLD = {"hub_spoke:constellation", "hub_spoke:beacon", "statement:sonar", "statement:paper", "statement:frost", "section:chevrons",
        "cycle:swirl", "cycle:knot", "roadmap:perspective", "timeline:horizon"}
QUIET_LOOKS = {"boardroom", "brief", "editorial"}
# 2.1: the Cato Official look (Look.strict) keeps to plain, flat layouts. Forms that bring their own theatre - glass,
# paper, perspective and isometric depth, sonar and beams, dials, faders and moulded terraces, illustrated metaphors,
# rings in other colours than the Hub's - are never dealt to it, and a spec that names one gets the plain layout.
STRICT_OFF = BOLD | {
    "orbit:iso", "stat_row:glass", "section:glass", "big_number:terraces", "big_number:slice", "cta:climb",
    "converge:spiral", "converge:lock", "cycle:infinity", "cycle:dish", "cycle:iso", "cycle:rim", "cycle:belt",
    "roadmap:racetrack", "roadmap:groove", "roadmap:gauge", "ring_stats:dial", "ring_stats:faders", "layers:glass", "layers:stack",
    "layers:terraces", "hub_spoke:lens", "range_bars:faders", "capability_grid:hive", "team:fan", "process:serpentine",
    "pillars:portico", "switchboard:lamps", "bullseye:rings", "change_impact:rings", "stakeholders:rings",
    "impact_chain:rings", "iceberg:berg", "maturity:summit", "north_star:compass", "storyboard:reel", "bom:receipt",
    "commitments:seals", "principles:tablets"}
# a form that only works as a single moment in a deck
ONCE = {"statement:frost", "statement:paper", "statement:sonar"}
# drawn only when a slide asks by name, never dealt (decks built before 1.26 keep it where they had it): the glass
# of `frost` blurs half of the statement's last line, right for a line chosen for it and wrong as a surprise over a
# punchline (a trial deck, 1.26)
ASKED = {"statement:frost", "tree:right", "tree:bilateral",    # the sideways trees were always drawn on request only
         "benefits:ladder"}                                     # a ladder ranks its roles: only when the roles are ranked
# archetypes that gained variants in 1.8: the first use in a deck keeps the original layout (rebuilding an older deck
# does not change it); later uses rotate, and `variant:` chooses deliberately
FIRST_KEEPS_ORIGINAL = {"cycle", "timeline", "roadmap", "ring_stats", "layers", "hub_spoke"}


# ------------------------------------------------------------------ plug-in forms (archetypes/forms_*.py)
# A composition written outside its archetype's own function registers here under a variant name. It joins the
# archetype's pool (so decks are dealt it where it fits) and can be asked for with `variant:`. The classic chooser
# never picks one, so decks built before it existed do not change.
PLUG: dict = {}


def hand_back(archetype: str, spec: dict, ctx: "Ctx", why: str):
    """A form asked for by name with content it cannot hold: say why, and draw the archetype's original layout.
    The slide is recorded as the original, never as the form that turned it down."""
    from . import RAW                                   # the archetypes' own functions (imported late: they import base)
    first = VARIANTS[archetype][0]
    asked = ctx.last.get(archetype)
    ctx.warnings.append(f"slide {ctx.slide_no}: {why}")
    if asked and asked != first and ctx.forms and ctx.forms[-1] == f"{archetype}:{asked}":
        ctx.forms[-1] = f"{archetype}:{first}"
        ctx.used[f"{archetype}:{asked}"] = max(0, ctx.used.get(f"{archetype}:{asked}", 1) - 1)
        ctx.used[f"{archetype}:{first}"] = ctx.used.get(f"{archetype}:{first}", 0) + 1
        ctx.last[archetype] = first
    out = RAW[archetype]({**spec, "variant": first, "_dealt": (archetype, first)}, ctx)
    for r in (out if isinstance(out, list) else [out]):
        r.meta.setdefault("variant", None)              # so the wrapper does not record the form that was asked for
    return out


def form(archetype: str, variant: str, *, fits=None, bold: bool = False, once: bool = False, original: str = "classic"):
    """Decorator: register `fn(spec, ctx) -> SlideRecord` as a form of an archetype. `original` names the
    archetype's built-in composition when it had no variants before; `fits(spec)` says what content the form holds;
    `bold` keeps it out of the calm looks; `once` allows it one appearance per deck."""
    def deco(fn):
        PLUG[(archetype, variant)] = fn
        VARIANTS.setdefault(archetype, (original,))
        if variant not in EXPLICIT.get(archetype, ()):
            EXPLICIT[archetype] = EXPLICIT.get(archetype, ()) + (variant,)
        if fits is not None:
            FITS[(archetype, variant)] = fits
        if bold:
            BOLD.add(f"{archetype}:{variant}")
        if once:
            ONCE.add(f"{archetype}:{variant}")
        return fn
    return deco


# ------------------------------------------------------------------ plug-in kinds (new archetypes, since 2.0)
# A whole new kind of slide written in a plug-in module registers here with its catalog entry: what it is for, the
# fields it takes, the layout its own function draws. Other layouts of the kind register with @form as usual.
KINDS: dict = {}


def kind(name: str, *, group: str, purpose: str, use_when: str, required, optional=(), limits: dict | None = None,
         motion: str = "", original: str | None = None, fits=None, signature=None, aliases=()):
    """Decorator: register `fn(spec, ctx) -> SlideRecord` as a new kind of slide. `original` names the layout this
    function draws (give it whenever the kind has, or may get, other forms); `fits(spec)` says what content that
    layout holds; `signature` is the set of fields that identify the kind for `archetype: auto`; `aliases` are
    other names a spec may call it."""
    def deco(fn):
        if name in KINDS:
            raise ValueError(f"slide kind '{name}' is registered twice")
        KINDS[name] = {"fn": fn, "group": group, "purpose": purpose, "use_when": use_when, "required": list(required),
                       "optional": list(optional), "limits": dict(limits or {}), "motion": motion,
                       "signature": set(signature) if signature else None, "aliases": tuple(aliases)}
        if original:
            have = VARIANTS.get(name)
            if have is None:
                VARIANTS[name] = (original,)
            elif have[0] != original:
                # a form of this kind was registered before the kind itself and guessed the original's name
                VARIANTS[name] = (original,) + tuple(v for v in have[1:] if v != original)
            if fits is not None:
                FITS[(name, original)] = fits
        return fn
    return deco


# ------------------------------------------------------------------ the deck's DNA
# Choices made once per deck and held on every slide, so a deck is one system and two decks are two (the first
# option is how every deck was drawn before 1.26). A look may narrow a choice (Look.dna); `meta.dna` fixes one.
DNA = {
    "corners": ("soft", "crisp", "round"),          # the corner radius of every card and panel
    "frame": ("plain", "bar", "rule", "ring"),      # the mark that travels with headline and kicker
    "progress": ("line", "top", "segments"),        # how the deck shows how far through the story it is
    "title": ("a", "b", "c", "d"),                  # the title and closing composition within the look's hero style
    "chart": ("solid", "fade", "lollipop"),         # how bar and column charts are drawn when a slide names no style
    "drift": ("0", "1", "2", "3", "4", "5"),        # where the ambient light starts its round of the corners
}
CORNERS = {"soft": 1.0, "crisp": 0.5, "round": 1.6}


def deal_dna(ctx: "Ctx", look, meta: dict) -> dict:
    over = meta.get("dna") if isinstance(meta.get("dna"), dict) else {}
    out = {}
    for key, options in DNA.items():
        allowed = tuple(o for o in options if o in (look.dna.get(key) or options)) if look is not None else options
        want = str(over.get(key)) if over.get(key) is not None else None
        if want is not None and want not in options:
            ctx.warnings.append(f"meta.dna.{key}: '{want}' is not one of {', '.join(options)}")
        kept = ctx.kept_dna.get(key)                                   # a rebuild keeps the style it was dealt
        out[key] = want if want in options else kept if kept in (allowed or options) \
            else ctx.deal(f"dna.{key}", allowed or options)
    return out


class Motion:
    """Adds effects to a slide plan, honouring the deck's motion intensity.

    level: the minimum intensity at which an effect is used. 'subtle' effects are the
    few that carry meaning (hero entrance, progressive diagram steps)."""

    def __init__(self, rec: SlideRecord, ctx: Ctx):
        self.rec, self.ctx = rec, ctx

    def on(self, level: str = "standard") -> bool:
        return LEVELS[self.ctx.motion] >= LEVELS[level]

    @property
    def step(self) -> str:
        """Trigger for a progressive step: a click in click mode, otherwise after previous."""
        return "click" if self.ctx.trigger == "click" else "after"

    def add(self, el: Element | None, kind: str = "fade", trigger: str = "after", delay: int = 0, dur: int | None = None,
            level: str = "standard", **kw) -> Effect | None:
        if el is None or not self.on(level):
            return None
        look = getattr(self.ctx.deck, "look", None)
        if look is not None:
            kind = look.entrances.get(kind, kind)          # editorial: everything becomes a fade
        d = tokens()["motion"]["durations_ms"]
        dur = dur or {"fade": d["standard"], "float_up": d["emphasis"], "zoom_fade": d["emphasis"], "wipe": d["standard"],
                      "kinetic_word": d["standard"], "rise_word": d["standard"], "wheel": d["hero"]}.get(kind, d["standard"])
        if self.ctx.motion == "cinematic" and kind in ("float_up", "zoom_fade"):
            dur = int(dur * 1.15)
        if look is not None and kind not in ("travel",):
            dur = int(dur * look.speed)

        if kind == "wipe" and "direction" in kw:
            # a wipe is named by the side it enters from; "up" and "down" say which way it travels, so they are read
            # as the side they leave behind. Anything else fails here, at composing, not when the deck is saved.
            kw["direction"] = {"up": "bottom", "down": "top"}.get(kw["direction"], kw["direction"])
            if kw["direction"] not in ("left", "right", "top", "bottom"):
                raise ValueError(f"a wipe enters from left, right, top or bottom, not '{kw['direction']}'")
        e = Effect(el.id, kind, trigger, delay_ms=delay, dur_ms=dur, is_text_shape=el.is_text_shape,
                   is_graphic=el.is_graphic, **kw)
        self.rec.plan.add(e)
        return e

    def stagger(self, els: list[Element | None], kind: str = "float_up", first: str = "after", gap: int | None = None,
                level: str = "standard", dur: int | None = None, **kw) -> None:
        gap = gap if gap is not None else tokens()["motion"]["stagger_ms"]["standard"]
        n = 0
        for el in els:
            if el is None:
                continue
            self.add(el, kind, first if n == 0 else "with", delay=n * gap, dur=dur, level=level, **kw)
            n += 1


def headline_and_kicker(rec: SlideRecord, spec: dict, *, w: float = 11.0, x: float = L, size: float | None = None,
                        max_lines: int = 2, min_size: float = 26) -> tuple[Element | None, Element | None]:
    c = rec.canvas
    kicker = None
    y = tokens()["grid"]["title_top_in"]
    deck = c.deck
    chapter = getattr(deck, "chapter", None)
    frame = (getattr(deck, "dna", None) or {}).get("frame", "plain")
    marks = []
    kx = x
    has_kicker = bool(spec.get("kicker")) or bool(chapter and spec.get("eyebrow", True))
    lit = c.s["accent"] if c.dark else c.s["brand"]
    if has_kicker and frame == "rule":
        # a short lit rule leads the kicker in
        marks.append(c.shape("rect", x, 0.6, 0.36, 0.032, name="Kicker Rule", role="decor", overlap_ok=True,
                             fill_raw=fx_linear([(lit, 0, None), (c.s["brand"], 100, 60)]),
                             line_raw="<a:ln><a:noFill/></a:ln>"))
        kx = x + 0.5
    elif has_kicker and frame == "ring":
        # the Ring as the kicker's bullet
        marks.append(c.ring(x + 0.09, 0.62, 0.18, name="Kicker Ring", color=lit, thickness=0.2, role="decor")[0])
        kx = x + 0.3
    if spec.get("kicker"):
        kicker = c.text(kx, 0.5, w - (kx - x), 0.24, spec["kicker"].upper(), name="Kicker", size=11, font_role="body_semibold",
                        color=c.accent_text, spacing=1.6, fit=False, autofit=False)
        y = 0.86
    elif chapter and spec.get("eyebrow", True):
        # Robin-Video's chapter eyebrow ("02 · HOW IT WORKS"): it is the section title, shrunk -
        # named like it, so Morph carries the chapter title up into the corner
        k, title = chapter
        kicker = c.text(kx, 0.5, w - (kx - x), 0.24, f"{k:02d} · {title}".upper(), name=f"!!Chapter {k}", size=11,
                        font_role="body_semibold", color=c.accent_text, spacing=1.6, fit=False, autofit=False)
        y = 0.86
    head = None
    if spec.get("headline"):
        head = c.title(spec["headline"], x=x, y=y, w=w, h=1.25 if not kicker else 1.2, size=size, max_lines=max_lines,
                       min_size=min_size)
        if frame == "bar" and x - 0.2 >= 0.3:
            # a lit bar hangs in the margin beside the headline, as tall as its lines
            marks.append(c.shape("rect", x - 0.2, head.y + 0.07, 0.045, max(0.3, head.text_h - 0.12), name="Headline Bar",
                                 role="decor", overlap_ok=True, fill_raw=fx_linear([(lit, 0, None), (c.s["brand"], 100, 70)], 90),
                                 line_raw="<a:ln><a:noFill/></a:ln>"))
    rec.meta["frame_marks"] = [e.id for e in marks]
    rec.frame_marks = marks
    return kicker, head


def fx_linear(stops, angle: float = 0) -> str:
    from .. import fx
    return fx.linear(stops, angle)


def source_line(rec: SlideRecord, text: str | None, w: float = 9.5) -> Element | None:
    if not text:
        return None
    c = rec.canvas
    t = text if text.lower().startswith(i18n.source_prefixes()) else f"{i18n.t('source')}: {text}"
    return c.text(L, SRC_Y, w, 0.22, t, name="Source", size=9, color=c.s["text_muted"], fit=True, min_size=8, max_lines=1,
                  autofit=False)


def frame_motion(m: Motion, kicker, head) -> None:
    """Default headline entrance: the headline is present on arrival in subtle mode
    (no builds on text the audience must read first), fades in for standard+."""
    m.add(kicker, "fade", "after", dur=400, level="standard")
    m.add(head, "float_up" if m.on("cinematic") else "fade", "with" if kicker else "after", delay=80 if kicker else 0,
          dur=600, level="standard")
    for mark in getattr(m.rec, "frame_marks", []):        # the deck's frame mark arrives with the words it frames
        m.add(mark, "wipe" if mark.name != "Kicker Ring" else "fade", "with", delay=120, dur=450, level="standard",
              **({"direction": "top" if mark.name == "Headline Bar" else "left"} if mark.name != "Kicker Ring" else {}))


def words(text: str) -> int:
    return len(plain(text).split())


def clamp_items(items: list, lo: int, hi: int, ctx: Ctx, what: str) -> list:
    if len(items) > hi:
        ctx.warnings.append(f"slide {ctx.slide_no}: {what} has {len(items)} items; showing {hi} (split the slide or cut items)")
        return items[:hi]
    if len(items) < lo:
        ctx.warnings.append(f"slide {ctx.slide_no}: {what} has {len(items)} items; archetype expects at least {lo}")
    return items


def diagram_headline(rec: SlideRecord, spec: dict) -> tuple[Element | None, Element | None, float]:
    """Headline for a full-width diagram: one line when it fits at 24pt or more, else two lines at 28pt.
    Returns (kicker, headline, top) - top is where the diagram may start."""
    from .. import textfit
    hl = spec.get("headline") or ""
    look = getattr(rec.canvas.deck, "look", None)
    w = 11.0 if look is not None and look.watermark else CW     # Editorial and Brief set the page number top right
    one = textfit.fit(plain(hl), "headline", w * 72, 99 * 72, 30, 24, 1.0, max_lines=1)
    if not hl or (one.fits and len(one.lines) <= 1):
        kicker, head = headline_and_kicker(rec, spec, w=w, max_lines=1, size=30, min_size=24)
    else:
        kicker, head = headline_and_kicker(rec, spec, w=w, max_lines=2, size=28, min_size=24)
    top = (head.y + head.text_h + 0.2) if head is not None else (0.86 if kicker else 0.62)
    return kicker, head, max(top, 1.5 if kicker else 1.3)
