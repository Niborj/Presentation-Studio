"""Looks: complete visual languages inside the Brand Hub.

A look decides the *atmosphere* behind every slide (light blooms, depth-of-field plates,
vignette, watermarks, ambient rings), the *materials* of panels, rings, numbers and
connectors, and the *motion personality* (speed, ambient Morph-flow, parallax drift, light
sweeps). Archetypes stay the same; the look changes how they feel.

Techniques come from the reference study (references/reference-study.md): Morph-flow decks
whose background shapes glide on every transition; glass cards over imagery; soft radial
light; out-of-focus depth layers; giant watermark type; one neon accent on dark canvases.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..core import ASSETS
from . import fx

PLATES = ASSETS / "plates"
HERO = {"title", "closing", "section", "statement", "quote", "image_ring", "globe"}
FULL_BLEED = {"photo_split"}


# choreography: where the ambient light and ring sit on slide i (cycled) - corners and edges,
# away from the headline (top-left) and the content body
BLOOM_PATH = [(11.6, -0.6, 10.5), (12.8, 7.6, 11.0), (10.4, 8.4, 9.5), (13.6, 2.6, 10.0), (-1.2, 8.2, 9.0), (8.6, -1.4, 10.5)]
RING_PATH = [(12.6, 6.4, 9.5), (13.7, 0.2, 7.8), (11.3, 8.6, 12.0), (14.2, 4.0, 10.5), (0.2, 8.4, 9.0), (9.6, -1.6, 11.5)]


@dataclass
class Look:
    name: str
    label: str
    summary: str
    theme: str = "dark"                 # default deck theme
    panel: str = "glass"                # glass | lift | outline | satin
    hero_ring: str = "gradient_glow"    # plain (shaded, no glow) | gradient | gradient_glow
    numbers: str = "gradient"           # solid | gradient
    accent_text: str = "solid"          # solid | gradient (headline/statement accents)
    node_glow: bool = False
    line_glow: bool = False
    neon: float = 1.0                   # light in diagrams (compose/living.py): glow of lit links, halos, packets
    ambient: float = 1.0                # diagram life: 1 = full; below 1 calm (slow sparse light, still halos, no radar/orbits/beams)
    bloom: float = 0.0                  # content-slide bloom intensity (0 = none)
    ambient_ring: float = 0.0           # retired in 2.1: a faint second Ring orbiting the hero Ring is not on the Hub
    vignette: float = 0.0
    watermark: bool = False             # giant faint slide number (editorial)
    content_plate: tuple | None = None  # (plate, alpha) behind content slides
    hero_plates: dict = field(default_factory=dict)   # archetype -> [(plate, alpha), ...]
    morph_flow: bool = False            # Morph on every transition (ambient objects glide)
    drift: bool = False                 # slow parallax drift of plates during a slide
    sweep: bool = False                 # light sweep across hero headlines
    speed: float = 1.0
    entrances: dict = field(default_factory=dict)     # remap of entrance kinds (editorial: all fades)
    hero: str = "ring"                  # title/closing composition: ring | flow | portal | globe | daylight | type
    hero_surface: dict = field(default_factory=dict)  # archetype -> surface for hero moments (else template default)
    type_scale: float = 1.0             # hero headline scale
    cards: bool = True                  # columns (pillars) sit on material cards
    super_ring: bool = False            # retired in 2.1: tone-on-tone Rings cut by the frame lose the Ring's silhouette
    rhythm: tuple = ()                  # content surfaces cycled by chapter, e.g. ("pine", "charcoal")
    rhythm_light: tuple = ()            # the same on a light deck (meta.theme: light), when the look has a light form
    rise: bool = False                  # statements and hero headlines rise word by word from a mask
    transitions: dict = field(default_factory=dict)   # cut role (content | open | sequence | data | hero | section | close) -> transition
    horizon: bool = False               # a lit horizon under the footer that rises a little on every slide (Horizon)
    bezel: bool = False                 # a quarter of a precision bezel turning in the top-right corner (Graphite)
    tab: bool = False                   # a short accent tab above every headline, as in a printed report (Brief)
    variants: dict = field(default_factory=dict)      # archetype -> the look's own composition, used the first time
    dna: dict = field(default_factory=dict)           # DNA choice -> the options this look allows (base.DNA; default: all)
    strict: bool = False                # the Brand Hub and nothing else (Cato Official): flat fills, no light, glass or
                                        # plates, the Hub's three type styles, plain layouts only (archetypes/base.STRICT_OFF)


LOOKS: dict[str, Look] = {
    "obsidian": Look(
        "obsidian", "Obsidian", "Executive calm: black canvas, soft green light, glass panels, the flat Cato Ring on hero moments.",
        bloom=26, ambient_ring=0, vignette=55, neon=0.85,
        hero_plates={"title": [("aurora-hero.jpg", 100)], "closing": [("aurora-hero.jpg", 100)],
                     "section": [("aurora-green.jpg", 100)], "statement": [("aurora-dark-2.jpg", 100)],
                     "quote": [("aurora-green.jpg", 100)], "globe": [("aurora-dark-1.jpg", 100)]},
        hero="ring", rise=True, variants={"orbit": "iso"}, hero_surface={"title": "dark", "closing": "dark"},
        transitions={"content": "fade", "shift": "reveal", "open": "fade", "sequence": "push_left", "data": "wipe", "hero": "fade_black", "section": "reveal_black", "close": "fade_black"}),
    "aurora": Look(
        "aurora", "Aurora", "Living light: luminous green light fields behind every slide, flowing data lines on hero moments.",
        bloom=0, vignette=45, content_plate=("aurora-content.jpg", 100), accent_text="gradient",

        hero_plates={"title": [("aurora-hero.jpg", 100), ("flow-lines.png", 95)],
                     "closing": [("aurora-hero.jpg", 100), ("flow-lines.png", 95)],
                     "section": [("aurora-green.jpg", 100)],
                     "statement": [("aurora-dark-2.jpg", 100), ("flow-lines-green.png", 70)],
                     "quote": [("aurora-green.jpg", 100)],
                     "globe": [("aurora-dark-2.jpg", 100)]},
        drift=True, speed=1.1, hero="flow", rise=True, hero_surface={"title": "dark", "closing": "dark"},
        variants={"hub_spoke": "lens", "section": "glass", "cta": "climb"},
        transitions={"content": "reveal", "shift": "pan_up", "open": "fade", "sequence": "push_left", "data": "wipe", "hero": "fade", "section": "circle", "close": "circle"}),
    "momentum": Look(
        "momentum", "Momentum", "Cinematic keynote: Morph-flow on every transition, gliding light, kinetic type, light sweeps.",
        bloom=30, vignette=60, accent_text="gradient", line_glow=True, node_glow=True,
        content_plate=("particles.png", 22),
        hero_plates={"title": [("aurora-hero.jpg", 100), ("particles.png", 45)],
                     "closing": [("aurora-hero.jpg", 100), ("particles.png", 45)],
                     "section": [("aurora-dark-2.jpg", 100)],
                     "statement": [("flow-lines.png", 85)], "quote": [("aurora-dark-1.jpg", 100)],
                     "globe": [("aurora-dark-1.jpg", 100), ("particles.png", 40)]},
        morph_flow=True, drift=True, sweep=True, speed=1.15, hero="portal", type_scale=1.1, neon=1.15,
        variants={"statement": "paper", "section": "chevrons"},
        transitions={"content": "fade", "shift": "reveal", "open": "zoom", "sequence": "push_left", "data": "wipe",
                     "hero": "fade_black", "section": "zoom", "close": "circle"},
        hero_surface={"title": "dark", "closing": "dark", "section": "dark", "quote": "dark"}),
    "signal": Look(
        "signal", "Signal", "Technical precision: perspective grid and particle network, outline panels, glowing nodes and connectors.",
        panel="outline", hero_ring="gradient_glow", numbers="solid", node_glow=True, line_glow=True, neon=1.2,
        bloom=18, vignette=50, content_plate=("grid-perspective.png", 70),
        hero_plates={"title": [("grid-perspective.png", 90), ("particles.png", 45)],
                     "closing": [("grid-perspective.png", 90), ("particles.png", 45)],
                     "section": [("particles.png", 60), ("grid-perspective.png", 80)],
                     "statement": [("particles.png", 55)], "quote": [("grid-perspective.png", 70)],
                     "globe": [("particles.png", 45)]},
        speed=0.9, hero="globe", rise=True, hero_surface={"title": "dark", "closing": "dark", "section": "dark", "quote": "dark"},
        variants={"hub_spoke": "constellation", "capability_grid": "hive"},
        transitions={"content": "fade", "shift": "push_left", "open": "split", "sequence": "push_left", "data": "wipe", "hero": "fade_black", "section": "split", "close": "fade"}),
    "daylight": Look(
        "daylight", "Daylight", "Clarity on white: soft green daylight, lifted cards with elevation, the Ring in the Hub's green gradient.",
        theme="light", panel="lift", hero_ring="gradient", numbers="gradient", bloom=0, vignette=0, neon=0.9,
        content_plate=("aurora-light.jpg", 100),
        hero_plates={"title": [("aurora-light.jpg", 100)], "closing": [("aurora-light.jpg", 100)],
                     "section": [("aurora-green.jpg", 100)], "statement": [("aurora-light.jpg", 100)],
                     "quote": [("aurora-green.jpg", 100)], "globe": [("aurora-light.jpg", 100)]},
        hero="daylight", rise=True, hero_surface={"title": "light", "closing": "light"}, variants={"statement": "frost"},
        transitions={"content": "fade", "shift": "reveal", "open": "pan_up", "sequence": "push_left", "data": "wipe", "hero": "fade", "section": "pan_up", "close": "fade"}),
    "editorial": Look(
        "editorial", "Editorial", "Magazine restraint: black and white, satin panels, big type, folio numbers, quiet light - fades only.",
        panel="satin", hero_ring="plain", numbers="solid", watermark=True, hero="type", type_scale=1.0, cards=False, neon=0.6,
        hero_surface={"title": "dark", "closing": "dark", "section": "dark", "quote": "dark"}, variants={"big_number": "slice"},
        transitions={"content": "fade", "shift": "wipe", "open": "fade", "sequence": "wipe", "data": "wipe", "hero": "fade_black", "section": "fade_black", "close": "fade_black"},
        entrances={"float_up": "fade", "zoom_fade": "fade", "wheel": "fade", "glide": "fade", "kinetic_word": "fade", "kinetic_letter": "fade",
                   "rise_word": "fade"}),
}

LOOKS["boardroom"] = Look(
    "boardroom", "Boardroom", "Mature calm for banks, boards and regulated audiences: Obsidian's black canvas, glass and soft "
    "light, half the neon, unhurried diagram light and no cyber devices (no grids, particles, radar, orbits or scan beams).",
    bloom=20, ambient_ring=0, vignette=50, neon=0.5, ambient=0.5,
    hero_plates={"title": [("aurora-hero.jpg", 100)], "closing": [("aurora-hero.jpg", 100)],
                 "section": [("aurora-green.jpg", 100)], "statement": [("aurora-dark-2.jpg", 100)],
                 "quote": [("aurora-green.jpg", 100)], "globe": [("aurora-dark-1.jpg", 100)]},
    hero="ring", rise=False, speed=0.95, variants={"stat_row": "glass"}, hero_surface={"title": "dark", "closing": "dark"},
    entrances={"kinetic_word": "fade", "kinetic_letter": "fade", "rise_word": "fade"},
    transitions={"content": "fade", "shift": "reveal", "open": "fade", "sequence": "push_left", "data": "wipe",
                 "hero": "fade_black", "section": "reveal_black", "close": "fade_black"})

LOOKS["pulse"] = Look(
    "pulse", "Pulse", "Robin-Video energy: pine and charcoal surfaces by chapter, a giant Cato Ring on the title, ring gauges, "
    "ring-bullet lists, masked word rises, iris transitions and a progress line.",
    panel="glass", hero_ring="gradient_glow", numbers="gradient", node_glow=True, line_glow=False,
    bloom=0, vignette=0, rhythm=("pine", "charcoal"), rise=True, hero="super",
    hero_plates={}, hero_surface={"title": "pine", "closing": "pine", "section": "green", "statement": "pine",
                                  "quote": "charcoal"},
    variants={"stat_row": "glass"},
    transitions={"content": "fade", "shift": "push_left", "open": "circle", "sequence": "push_left", "data": "wipe",
                 "hero": "circle", "section": "circle", "close": "circle"},
    speed=1.0)

# ------------------------------------------------------------------ 1.5: five more looks
LOOKS["horizon"] = Look(
    "horizon", "Horizon", "Vision and kick-offs: a black canvas with dawn light on a low horizon. The title Ring has risen "
    "above it, and on content slides the lit horizon climbs a little with every slide.",
    bloom=0, vignette=40, neon=0.9, content_plate=("horizon-content.jpg", 100), horizon=True,
    hero_plates={"title": [("horizon-dawn.jpg", 100)], "closing": [("horizon-dawn.jpg", 100)],
                 # the hard horizon belongs to the title and closing, where the Ring rises behind it; elsewhere a Ring
                 # would sit in front of the horizon, so those moments get the low dawn light only
                 "section": [("horizon-content.jpg", 100)], "statement": [("horizon-content.jpg", 100)],
                 "quote": [("horizon-content.jpg", 100)], "globe": [("horizon-content.jpg", 100)]},
    hero="horizon", rise=True, hero_surface={"title": "dark", "closing": "dark", "section": "dark", "quote": "dark"},
    variants={"roadmap": "perspective", "team": "fan", "timeline": "horizon"},
    transitions={"content": "fade", "shift": "pan_up", "open": "pan_up", "sequence": "push_left", "data": "wipe",
                 "hero": "fade_black", "section": "pan_up", "close": "fade_black"})

LOOKS["contour"] = Look(
    "contour", "Contour", "Territory and direction: Dark Pine slides drawn over with the contour lines of a hill, tight on "
    "one side and open on the other. The title Ring stands on the summit.",
    panel="glass", bloom=16, vignette=35, neon=0.9, rhythm=("pine",),
    content_plate=("contour-corner.png", 60),
    hero_plates={"title": [("contour-field.png", 100)], "closing": [("contour-field.png", 100)],
                 "section": [("aurora-green.jpg", 100), ("contour-corner.png", 70)],
                 "statement": [("contour-corner.png", 100)], "quote": [("contour-corner.png", 80)],
                 "globe": [("contour-field.png", 100)]},
    drift=True, hero="contour", rise=True, hero_surface={"title": "pine", "closing": "pine", "statement": "pine", "quote": "pine"},
    variants={"layers": "glass"},
    transitions={"content": "fade", "shift": "reveal", "open": "zoom", "sequence": "push_left", "data": "wipe",
                 "hero": "fade", "section": "circle", "close": "circle"})

LOOKS["graphite"] = Look(
    "graphite", "Graphite", "Engineered and neutral: the Hub's neutral gradient, machined metal panels, a precision bezel "
    "turning in the corner, and green kept for the one thing that matters.",
    panel="metal", hero_ring="gradient_glow", numbers="solid", bloom=0, vignette=45, neon=0.8,
    rhythm=("charcoal",), content_plate=("graphite-sheen.png", 100), bezel=True,
    hero_plates={"title": [("graphite-sheen.png", 100)], "closing": [("graphite-sheen.png", 100)],
                 "section": [("graphite-sheen.png", 100)], "statement": [("graphite-sheen.png", 100)],
                 "quote": [("graphite-sheen.png", 100)], "globe": [("graphite-sheen.png", 100)]},
    hero="graphite", rise=False, speed=0.95, variants={"hub_spoke": "beacon"},
    hero_surface={"title": "charcoal", "closing": "charcoal", "section": "charcoal", "statement": "charcoal", "quote": "dark"},
    entrances={"kinetic_word": "fade", "kinetic_letter": "fade"},
    transitions={"content": "fade", "shift": "push_up", "open": "reveal", "sequence": "push_left", "data": "wipe",
                 "hero": "fade_black", "section": "split", "close": "fade_black"})

LOOKS["schematic"] = Look(
    "schematic", "Schematic", "The drawing board: white sheets on a Cato Green drafting grid, drafted cards with "
    "hairline borders, and the flat Ring on the title sheet.",
    theme="light", panel="drafted", hero_ring="gradient", numbers="solid", bloom=0, vignette=0, neon=0.8,
    content_plate=("schematic-grid.png", 75),
    hero_plates={"title": [("schematic-grid.png", 100)], "closing": [("schematic-grid.png", 100)],
                 "statement": [("schematic-grid.png", 90)], "quote": [("schematic-grid.png", 90)],
                 "globe": [("schematic-grid.png", 90)]},
    hero="schematic", rise=False, variants={"cycle": "iso", "converge": "lock"},
    hero_surface={"title": "light", "closing": "light", "quote": "light"},
    entrances={"kinetic_word": "fade", "kinetic_letter": "fade", "rise_word": "fade"},
    transitions={"content": "fade", "shift": "wipe", "open": "reveal", "sequence": "push_left", "data": "wipe",
                 "hero": "fade", "section": "reveal", "close": "fade"})

LOOKS["brief"] = Look(
    "brief", "Brief", "Made to be read: white paper, satin panels, hairline rules, an accent tab over every headline "
    "and folio numbers. No atmosphere and no word builds, so it prints and reads well without a presenter.",
    theme="light", panel="satin", hero_ring="plain", numbers="solid", watermark=True, tab=True, hero="type",
    cards=False, neon=0.6, ambient=0.5, rise=False, variants={"roadmap": "gauge", "cycle": "rim"},
    dna={"frame": ("plain",)},
    hero_surface={"title": "light", "closing": "light", "section": "light", "statement": "light", "quote": "light"},
    entrances={"float_up": "fade", "zoom_fade": "fade", "wheel": "fade", "glide": "fade", "kinetic_word": "fade", "kinetic_letter": "fade",
               "rise_word": "fade"},
    transitions={"content": "fade", "shift": "fade", "open": "fade", "sequence": "wipe", "data": "wipe",
                 "hero": "fade", "section": "fade", "close": "fade"})

# ------------------------------------------------------------------ 1.9: from the neumorphic bundle (infographic-study.md)
LOOKS["relief"] = Look(
    "relief", "Relief", "Soft depth moulded from one surface: cards, wells and tracks raised or pressed into Dark Pine "
    "(Pale Grey on a light deck) by light alone, the flat Ring above them, and one lit part where it matters.",
    panel="relief", hero_ring="gradient", numbers="gradient", bloom=0, vignette=0, neon=0.75,
    rhythm=("pine",), rhythm_light=("light",), hero="relief", rise=False,
    variants={"ring_stats": "dial", "range_bars": "faders", "roadmap": "groove", "cycle": "infinity",
              "big_number": "terraces"},
    hero_surface={"title": "pine", "closing": "pine", "section": "pine", "statement": "pine", "quote": "pine"},
    entrances={"kinetic_word": "fade", "kinetic_letter": "fade", "rise_word": "fade"},
    transitions={"content": "fade", "shift": "reveal", "open": "fade", "sequence": "push_left", "data": "wipe",
                 "hero": "fade", "section": "fade", "close": "fade"})

# ------------------------------------------------------------------ 2.1: the Brand Hub, exactly
# Marketing asked for one look with no interpretation at all. Everything in it is on the Brand Hub
# (catonetworks.com/company/brand): Black, White and the green gradient as surfaces, the flat Cato Green Ring in its
# official proportion, Archivo Medium / Inter Bold / Inter Regular, outline icons, flat palette colours. No light,
# glass, glow, plates, texture or shading; plain fades; and only the plain layouts (archetypes/base.STRICT_OFF).
LOOKS["official"] = Look(
    "official", "Cato Official", "The Brand Hub exactly: Black, White and Cato Green, the flat Cato Green Ring in its "
    "official proportions, Archivo Medium, Inter Bold and Inter Regular, flat colour, plain fades. Nothing added.",
    theme="dark", panel="satin", hero_ring="plain", numbers="solid", accent_text="solid", node_glow=False,
    line_glow=False, neon=0.0, ambient=0.0, bloom=0, vignette=0, hero="official", rise=False, speed=1.0, strict=True,
    cards=True, hero_surface={"title": "dark", "closing": "dark", "section": "green", "statement": "dark", "quote": "dark"},
    rhythm_light=("light",),            # `theme: light`: the Hub's White on every slide, heroes too, the Ring on White
    dna={"corners": ("soft",), "frame": ("plain",), "progress": ("line",), "title": ("a",), "chart": ("solid",),
         "drift": ("0",)},
    entrances={k: "fade" for k in ("float_up", "float_down", "zoom_fade", "wheel", "glide", "kinetic_word",
                                   "kinetic_letter", "rise_word", "wipe", "split", "zoom", "ascend", "descend")},
    transitions={"content": "fade", "shift": "fade", "open": "fade", "sequence": "fade", "data": "fade",
                 "hero": "fade", "section": "fade", "close": "fade"})

# hero compositions drawn onto their plate (the streams, the tunnel) or onto the horizon line, and the all-type
# title: one placement only, so the deck's title DNA has nothing to choose between
FIXED_HEROES = {"flow", "portal", "type", "horizon", "official"}
TOP_RING_HEROES = {"ring", "daylight"}          # the plain Ring heroes also hang it from the top right corner ('d')
for _l in LOOKS.values():
    if _l.hero in FIXED_HEROES:
        _l.dna.setdefault("title", ("a",))
    elif _l.hero not in TOP_RING_HEROES:
        _l.dna.setdefault("title", ("a", "b", "c"))

MODE_LOOK = {"executive": "obsidian", "pitch": "aurora", "keynote": "momentum", "technical": "signal",
             "strategy": "daylight", "training": "daylight",
             "proposal": "brief", "review": "graphite", "readout": "signal", "competitive": "aurora",
             "workshop": "schematic", "launch": "momentum"}


ALIASES = {"cato official": "official", "cato-official": "official", "cato_official": "official", "catoofficial": "official"}


def get(name: str | None, mode: str = "executive") -> Look:
    key = str(name).strip().lower() if name else None
    key = ALIASES.get(key, key)
    return LOOKS.get(key or MODE_LOOK.get(mode, "obsidian"), LOOKS["obsidian"])


def rhythm(look: Look, theme: str) -> tuple:
    """The content surfaces a look cycles on a deck of this theme."""
    return look.rhythm_light if theme == "light" and look.rhythm_light else look.rhythm


def hero_surface(look: Look | None, kind: str, theme: str) -> str | None:
    """The surface a look gives a hero moment; a look with a light form moves it onto that form on a light deck."""
    s = look.hero_surface.get(kind) if look else None
    if s and theme == "light" and look.rhythm_light:
        return look.rhythm_light[0]
    return s


# ------------------------------------------------------------------ atmosphere
LIGHT_PLATES = {"aurora-light.jpg", "schematic-grid.png"}
# 2.1: plates that drew the Ring out of focus, in perspective or as stacked outlines are retired (Brand Hub: the Ring is
# flat, whole and recognisable; "dimensional 3D treatments" are being retired). An old spec naming one gets nothing.
RETIRED_PLATES = ("bokeh-", "ring-tunnel", "topo-rings")


def plate_fits(file: str, surface_name: str) -> bool:
    """A plate goes only on the kind of surface it was made for: an opaque light field would put white paper
    under white text (a light look restyling a dark-theme spec), an opaque dark one would black out a white slide.
    Transparent dark-canvas plates (rings, lines, particles) still sit on a green hero."""
    light = surface_name == "light"
    if file in LIGHT_PLATES:
        return light
    return not light or not file.endswith(".jpg")


def _plate(c, file: str, alpha: float, name: str, drift: bool, rec, motion_on: bool):
    p = PLATES / file
    if file.startswith(RETIRED_PLATES) or not p.exists():
        return None
    el = c.image_cover(p, 0, 0, 13.333, 7.5, name=name, role="backdrop", overlap_ok=True, alpha=int(alpha),
                       descr="Brand atmosphere plate (generated)")
    el.meta["plate"] = file
    el.meta["alpha"] = alpha
    if drift and motion_on and file.endswith(".png"):
        # slow parallax: the transparent layer drifts while the slide is on screen
        from ..animate.engine import Effect
        rec.plan.add(Effect(el.id, "travel", "with", dur_ms=14000, path="M 0 0 L -0.018 0.012 E", is_text_shape=False,
                            decel=False, ambient=True))
    return el


def _hero_ring_pos(look: Look, base: str):
    """(cx, cy, d) of the hero Ring an archetype will draw, so ambient layers can frame it."""
    from .archetypes import hero as H
    if base in ("title", "closing"):
        return H.HERO_LAYOUT.get(look.hero, H.HERO_LAYOUT["ring"])["ring"]
    return H.HERO_POS.get(base)


def atmosphere(c, look: Look, archetype: str, index: int, rec, motion_level: str) -> None:

    """Add the look's background layers to a fresh slide (they sit behind everything)."""
    base = archetype.split(":")[0]
    if base in FULL_BLEED:
        return                          # the slide's own photograph is the atmosphere
    motion_on = motion_level in ("standard", "cinematic")
    hero = base in HERO
    if look.panel == "relief" and c.surface_name == "light":
        # porcelain: a white highlight needs a surface below white, so the light form sits on Pale Grey, lit from the
        # top left like every raised part on it
        c.shape("rect", 0, 0, 13.333, 7.5, name="Atmosphere Porcelain", role="backdrop", overlap_ok=True,
                fill_raw=fx.relief_face("F0F0F0"), line_raw="<a:ln><a:noFill/></a:ln>")
        c.bg_hex = "F0F0F0"
    plates = [p for p in look.hero_plates.get(base, []) if plate_fits(p[0], c.surface_name)] if hero else None
    if plates:
        for k, (f, a) in enumerate(plates):
            _plate(c, f, a, f"Atmosphere {k + 1}", look.drift and k > 0, rec, motion_on)
    elif look.content_plate and not hero:
        f, a = look.content_plate
        if plate_fits(f, c.surface_name):
            _plate(c, f, a, "Atmosphere 1", look.drift, rec, motion_on)
    drift = int((getattr(c.deck, "dna", None) or {}).get("drift", 0))   # each deck starts the round at its own corner
    i = (index + drift) % len(BLOOM_PATH)
    if look.bloom and c.surface_name != "light":
        bx, by, bd = BLOOM_PATH[i]
        c.shape("ellipse", bx - bd / 2, by - bd * 0.45, bd, bd * 0.9, name="!!Ambient Bloom", role="backdrop", overlap_ok=True,
                fill_raw=fx.radial([("128461", 0, look.bloom), ("128461", 34, look.bloom * 0.42), ("128461", 68, 0), ("128461", 100, 0)]),
                line_raw="<a:ln><a:noFill/></a:ln>")
    # 2.1: no ambient or super-graphic Rings. The Brand Hub has one Ring per moment, whole, flat and in its own
    # proportion; faint orbiting outlines and tone-on-tone bands cut by the frame were studio inventions.
    if look.watermark and not hero and archetype != "zoom_focus:detail":   # the zoomed tile fills the frame
        # editorial folio: the slide number set like a magazine page number, top right
        c.text(11.65, 0.5, 1.08, 0.5, f"{index + 1:02d}", name="Folio", role="decor", size=30, font_role="headline_light",
               color=c.s["text_muted"], align="r", anchor="t", fit=False, autofit=False).overlap_ok = True
    if look.tab and not hero:
        # a printed report's section tab: a short Cato Green bar over the headline
        c.shape("rect", 0.6, 0.4, 0.55, 0.06, name="Report Tab", role="decor", overlap_ok=True, fill=c.s["accent"])
    if look.horizon and not hero and c.dark:
        horizon_line(c, index)
    if look.bezel and not hero and c.dark:
        # a quarter of the title's bezel, turning in the corner (pivot on the corner, so it never wanders)
        bezel(c, rec, 13.333, 0.0, 2.9, name="!!Ambient Bezel", alpha=0.6, spin=motion_on)
    if look.vignette and c.surface_name != "light":
        c.shape("rect", 0, 0, 13.333, 7.5, name="Atmosphere Vignette", role="backdrop", overlap_ok=True,
                fill_raw=fx.vignette("000000", look.vignette), line_raw="<a:ln><a:noFill/></a:ln>")
    # no grain, noise or texture is ever laid over a slide: surfaces stay clean (1.26)


# Robin-Video's ring super-graphic: giant tone-on-tone bands cropped by the frame, moving to a
# new corner on every slide (cx, cy, outer diameter) - away from the headline at top left
SUPER_PATH = [(14.6, 1.2, 12.5), (-2.4, 9.4, 11.0), (14.9, 8.6, 13.0), (7.2, 13.4, 13.5), (15.6, 3.8, 9.5), (-3.2, -2.6, 9.0)]
# pine at 36%: at 42% the band's lit edge brought secondary text (C8C8C8) crossing it to 4.4:1 (French webinar
# rebuild, 1.24.1); 36% keeps it above 4.7:1 and the rings still carry the slide
SUPER_TONE = {"pine": ("128461", 36), "green": ("003E34", 55), "charcoal": ("464646", 42), "dark": ("128461", 26),
              "light": ("128461", 12)}


def super_rings(c, index: int, rec, drift: bool, hero: bool) -> list:
    """Two nested open bands (the official Ring proportion, then a thinner echo), shaded so even the
    backdrop is not flat; content slides keep them in the corners, hero slides get them larger."""
    cx, cy, d = SUPER_PATH[index % len(SUPER_PATH)]
    if hero:
        d *= 1.15
    tone, alpha = SUPER_TONE.get(c.surface_name, ("128461", 26))
    out = [c.shape("donut", cx - d / 2, cy - d / 2, d, d, name="Super Ring", role="backdrop", overlap_ok=True,
                   adj={"adj": 11000}, fill_raw=fx.ring_fill(tone, alpha), line_raw="<a:ln><a:noFill/></a:ln>")]
    d2 = d * 0.7
    out.append(c.shape("donut", cx - d2 / 2, cy - d2 / 2, d2, d2, name="Super Ring Echo", role="backdrop", overlap_ok=True,
                       adj={"adj": 6000}, fill_raw=fx.ring_fill(tone, alpha * 0.6), line_raw="<a:ln><a:noFill/></a:ln>"))
    if drift:
        from ..animate.engine import Effect
        for k, el in enumerate(out):
            rec.plan.add(Effect(el.id, "travel", "with", dur_ms=16000, path=f"M 0 0 L {-0.012 * (k + 1):.3f} 0.008 E",
                                is_text_shape=True, decel=False, ambient=True))
    return out


def horizon_line(c, index: int):
    """The Horizon look's lit horizon on content slides: the top of a huge thin ring, low under the footer
    text and brightest under the dawn, rising a little on every slide (the same name, so Morph lifts it)."""
    r, cx = 16.0, 9.0
    top = 7.22 - 0.013 * min(index, 18)
    x0 = (0 - (cx - r)) / (2 * r) * 100            # the slide's left and right edges in the ring's box (%)
    x1 = (13.333 - (cx - r)) / (2 * r) * 100
    mid = (cx - (cx - r)) / (2 * r) * 100
    ln = (f'<a:ln w="{int(1.25 * 12700)}"><a:gradFill><a:gsLst>'
          f'<a:gs pos="{int(x0 * 1000)}"><a:srgbClr val="00FFCC"><a:alpha val="0"/></a:srgbClr></a:gs>'
          f'<a:gs pos="{int(mid * 1000)}"><a:srgbClr val="00FFCC"><a:alpha val="85000"/></a:srgbClr></a:gs>'
          f'<a:gs pos="{int(x1 * 1000)}"><a:srgbClr val="00FFCC"><a:alpha val="10000"/></a:srgbClr></a:gs>'
          f'</a:gsLst><a:lin ang="0" scaled="0"/></a:gradFill></a:ln>')
    el = c.shape("ellipse", cx - r, top, 2 * r, 2 * r, name="!!Ambient Horizon", role="backdrop", overlap_ok=True,
                 fill_raw="<a:noFill/>", line_raw=ln, effects_raw=fx.effects(fx.glow("00FFCC", 5, 30)))
    el.meta["decor"] = "light"
    return el


def bezel(c, rec, cx: float, cy: float, d: float, *, name: str, alpha: float = 1.0, spin: bool = True,
          period: int = 12000, minor: bool = True, color: str | None = None) -> list:
    """A precision bezel (Graphite): 72 fine ticks and 12 major ones on a circle, each set one freeform,
    turning slowly. The pattern repeats every 30 degrees, so a 30-degree turn loops without a seam.
    minor=False draws the 12 major ticks only (Schematic's construction circle); color overrides the greys."""
    from ..animate.engine import Effect
    out = []
    W = int(d * 914400)
    for major in ((False, True) if minor else (True,)):
        segs = []
        for i in range(72):
            if (i % 6 == 0) != major:
                continue
            a = math.radians(i * 5)
            r1, r0 = d / 2, d / 2 * (1 - (0.085 if major else 0.04))
            for rr, tag in ((r0, "moveTo"), (r1, "lnTo")):
                x = int((d / 2 + rr * math.cos(a)) / d * W)
                y = int((d / 2 + rr * math.sin(a)) / d * W)
                segs.append(f'<a:{tag}><a:pt x="{x}" y="{y}"/></a:{tag}>')
        path = f'<a:path w="{W}" h="{W}" fill="none">{"".join(segs)}</a:path>'
        col, a, wpt = ("FFFFFF", 70, 1.25) if major else ("C8C8C8", 42, 0.75)
        ln = c.line_xml(color or col, wpt, alpha=int(a * alpha))
        el = c.custom_shape(cx - d / 2, cy - d / 2, d, d, path, name=f"{name} Major" if major and minor else name,
                            role="backdrop", line_raw=ln, descr="Bezel ticks")
        el.meta["decor"] = "light"
        out.append(el)
        if spin:
            rec.plan.add(Effect(el.id, "spin_slow", "with", dur_ms=period, turn=30, repeat=-1, ambient=True, decel=False))
    return out


def light_sweep(c, rec, box: tuple, *, delay: int = 0, trigger: str = "after", alpha: int = 34):
    """A soft streak of light that passes across a headline once (Momentum).
    It starts and ends off-canvas, so static renders and handouts never show it."""
    p = PLATES / "light-sweep.png"
    if not p.exists():
        return None
    from ..animate.engine import Effect
    x, y, w, h = box
    sw = max(1.6, h * 0.7)
    el = c.picture(p, -sw - 0.3, y - 0.5, sw, h + 1.0, name="Light Sweep", role="backdrop", overlap_ok=True, alpha=alpha,
                   descr="Light sweep (motion accent)")
    el.meta.update({"plate": "light-sweep.png", "alpha": alpha, "offcanvas": True})
    dist = (13.333 + 2 * sw + 0.6) / 13.333
    rec.plan.add(Effect(el.id, "travel", trigger, delay_ms=delay, dur_ms=1900, path=f"M 0 0 L {dist:.3f} 0 E",
                        is_text_shape=False, decel=False))
    return el


def progress_dots(c, k: int, n: int) -> None:

    """Section progress (Travient-style pagination): n dots top-right, the current one lit."""
    if n < 2 or k < 1:
        return
    x0 = 12.73 - (n - 1) * 0.2 - 0.09
    for j in range(n):
        lit = j + 1 == k
        c.shape("ellipse", x0 + j * 0.2, 0.46, 0.09, 0.09, name=f"Progress Dot {j + 1}", role="decor", overlap_ok=True,
                fill=c.s["accent"] if lit else c.s["text_muted"], alpha=None if lit else 60)
