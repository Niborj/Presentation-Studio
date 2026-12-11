# Looks: fifteen visual languages inside the Brand Hub

A **look** is the deck-wide art direction. Archetypes decide *what* a slide says and how
it is laid out; the look decides how it *feels*: the atmosphere behind every slide (light,
depth of field, texture), the materials of panels and rings, the hero compositions for
the title and closing, and the motion personality (transitions, ambient motion, speed).

**What no look changes (2.1).** Every look keeps the Cato Ring as the Brand Hub draws it: one of its four forms
(solid disc, open ring, double ring, concentric rings), Cato Green or the Hub's green gradient, flat, whole,
1:1 and in its official proportion (the band is 21.94% of the diameter). No look puts echo rings, out-of-focus
rings, tunnels, bezels, construction drawings, terraces or a glow around it, and a look whose surface is green
leaves the Ring off rather than set green on green. Type is the Hub's: Archivo Medium headlines, Inter Bold for
supporting hierarchy, Inter Regular for body copy. `brand.ring` and `fonts.brand` fail a deck that drifts from
either (`references/brand-system.md`).

One deck uses one look. Mixing looks slide by slide breaks the art direction; vary
archetypes instead.

```yaml
meta:
  mode: keynote
  look: momentum        # obsidian | aurora | momentum | signal | daylight | editorial | pulse | boardroom
                        # | horizon | contour | graphite | schematic | brief | relief | official | none
```

If you leave `look` out, the mode chooses it:

| mode | default look |
|---|---|
| executive | obsidian |
| pitch | aurora |
| keynote | momentum |
| technical | signal |
| strategy, training | daylight |
| proposal | brief |
| review | graphite |
| readout | signal |
| competitive | aurora |
| workshop | schematic |
| launch | momentum |

The planner does not stop at the default. Each deck type has five or six looks that suit it (`variety.MODE_LOOKS`),
and `./cps plan` suggests the first of them the last three decks did not use: a proposal moves between Brief,
Daylight, Contour, Schematic, Boardroom and Graphite; a launch between Momentum, Pulse, Aurora, Horizon, Relief
and Editorial.

`look: official` (or `look: Cato Official`) is the Brand Hub with nothing added, for decks marketing will hold
to the guidelines line by line. The planner never picks it by itself: ask for it by name.

`look: none` gives the plain 1.0 rendering: flat template surfaces, no atmosphere. Use it
only when a deck must match an existing flat deck.

![Every look: title, section, bento and hub-and-spoke in each](../templates/looks/overview.png)

Previews: `templates/looks/<look>.png` (title, section and two content slides).
Showcase decks: `examples/looks/` (one 19-slide story in every look) and `examples/signature/`.

## The fifteen looks

Each look leads with forms of its own: the first time the archetype appears in a deck it takes the look's form,
when the content suits it (references/variety.md, "On request only"); later uses rotate as usual.

| look | its own forms |
|---|---|
| Obsidian | `orbit: iso` (the platform on an isometric orbit) |
| Aurora | `hub_spoke: lens`, `section: glass`, `cta: climb` (the steps climb to the ask) |
| Momentum | `statement: paper`, `section: chevrons` |
| Signal | `hub_spoke: constellation`, `capability_grid: hive` (one honeycomb of services) |
| Daylight | `statement: frost` (daylight seen through frosted glass; drawn when a slide asks for it by name) |
| Editorial | `big_number: slice` (a share lifted out of the whole) |
| Boardroom | `stat_row: glass` (numbers on glass, soft light, no devices) |
| Pulse | `stat_row: glass` |
| Horizon | `roadmap: perspective`, `team: fan` (the team round the customer at kick-off), `timeline: horizon` (time on the planet's edge) |
| Contour | `layers: glass` |
| Graphite | `hub_spoke: beacon` (the engine on a pedestal in its beam) |
| Schematic | `cycle: iso`, `converge: lock` (the isometric drawing board) |
| Brief | `roadmap: gauge`, `cycle: rim` (where we are, at a glance) |
| Relief | `ring_stats: dial`, `range_bars: faders`, `roadmap: groove`, `cycle: infinity`, `big_number: terraces` |
| Cato Official | none: it keeps to the plain layouts (below) |

### Obsidian: executive calm (default for `executive`)

- **Feel.** A black canvas, soft green light, glass panels and the flat Cato Ring. Quiet and expensive, the
  board-room default.
- **Atmosphere.**
  - Content slides: a radial bloom that moves to a different corner on every slide and a vignette.
  - Hero slides: the `aurora-hero` light field, green light low on the left and dark where the Ring stands.
- **Materials.**
  - Glass panels (faint gradient body, a gradient hairline rim, soft elevation).
  - The Ring flat in Cato Green.
  - Gradient hero numbers.
- **Hero.** `ring`: a black title with the Ring at the right, whole and on its own.
- **Motion.** Fade between content slides, reveal through black into sections, and Morph on hero moments.

### Aurora: living light (default for `pitch`)

- **Feel.** Luminous green light fields behind every slide. Data streams flow into the Ring. Accent words carry a gradient.
- **Atmosphere.**
  - Content slides: `aurora-content`, with the light kept in the corners away from text.
  - Hero slides: the streams plate `flow-lines`.
  - Slow parallax drift on the transparent plates.
- **Hero.** `flow`: a black title on `aurora-hero`.
  - Data streams wipe in from the left and converge on the Ring; they fade out before they reach it, so
    nothing crosses or traces the Ring.
- **Motion.** Reveal transitions between content slides and an iris (circle) into sections. Speed is 1.1x.

### Momentum: cinematic keynote (default for `keynote`)

- **Feel.** Every transition is a Morph, so a bloom glides across the whole deck.
  - The opening moves into a field of light.
  - Headlines get a light sweep.
  - Short statements build letter by letter.
- **Atmosphere.** A particle network on content slides, plus a persistent bloom (`!!Ambient Bloom`) that
  changes position on every slide. (2.1 retired the thin ambient Ring and the ring tunnel: the Hub keeps the
  Ring whole and in Cato Green.)
- **Hero.** `portal`: a centred composition on `aurora-hero`.
  - The particle field zooms in from 62% and the Ring zooms out above the headline.
  - A scrim seats the headline, which builds word by word; then light sweeps across it.
- **Motion.** Morph flow (ADR-012) and light sweeps. Speed is 1.15x.
- **Its own forms (1.11).** The first statement of a Momentum deck is `paper` (layers cut from the background part
  around the words and keep breathing) and every chapter divider is `chevrons` (paper chevrons fly in from the left).

### Signal: technical precision (default for `technical`)

- **Feel.** Blueprint-like: a perspective grid floor, a particle network, outline panels, and glowing nodes and connectors.
- **Atmosphere.** The `grid-perspective` content plate and particles on hero moments.
- **Materials.**
  - Outline panels (dark fill, brand hairline, faint glow).
  - Glowing connectors and nodes.
  - Hub-and-spoke hubs pulse with a radar ripple loop.
- **Hero.** `globe`: the Ring frames a dotted globe.
  - Cato PoPs light up and ripple in a loop.
  - The globe and the Ring fade up together.
- **Motion.** Push-left transitions (the story moves like a pipeline), with a split into sections. Speed is 0.9x, so it reads deliberate.

### Daylight: clarity on white (default for `strategy` and `training`)

- **Feel.** White surfaces with soft green daylight and lifted cards with elevation.
- **Atmosphere.** `aurora-light` behind content and on heroes.
- **Materials.**
  - Lifted cards (white with a soft Dark Pine shadow).
  - The Ring flat in Cato Green (no shadow: the Hub retires dimensional treatments).
  - Small accent text deepens to Moss 006F53 for AA contrast on tinted white.
- **Hero.** `daylight`: a white title with a large Ring. Sections stay green, which gives the deck a rhythm; on
  them the Ring is left off (green on green would lose it).
- **Motion.** Fade between slides and pan up into sections.

### Editorial: magazine restraint

- **Feel.** Black and white restraint: satin panels (shaded, hairline rim, quiet depth - never flat), big type, rules, and a page folio (slide number) top right.
- **Atmosphere.** None, by design.
- **Hero.** `type`: a full-width headline at 72 pt, a hairline rule and the presenter set right; the Ring is a small mark.
- **Motion.** Every entrance becomes a fade, the hero rule wipes in, and hero moments use fade through black.

### Boardroom: mature calm (choose it for banks, boards and regulated audiences)

- **Feel.** Obsidian's black canvas, glass panels and soft green light, about half as "cyber": no perspective
  grids, particle networks, radar sweeps, orbiting rings or scan beams.
- **Diagrams.** Living diagrams in a calm register (`Look.ambient` 0.5, `Look.neon` 0.5): lit links keep their
  colour with half the glow, one packet at a time travels each lit path slowly and rests between runs, halos glow
  but do not breathe, and no comet circles a loop.
- **Type.** Statements and list items fade in as a whole instead of rising word by word.
- **Motion.** Obsidian's vocabulary (fade, reveal, push, fade through black); Morph where something travels.
  Built for a bank's technical session (2026-10-22) after the Signal version read as too "cyber" for a bank.

### Pulse: Robin-Video energy (choose it beside a Cato social video)

- **Feel.** The motion-graphics language of Cato's social videos (`references/robin-video.md`).
  - Content slides alternate pine and charcoal surfaces by chapter.
  - (2.1 retired the giant tone-on-tone ring super-graphics: the Ring is never a ghost of itself.)
- **Signature pieces:**
  - A ring gauge for every percentage.
  - Lists with ring bullets.
  - Statements that rise word by word from a mask.
  - A chapter eyebrow ("02 · HOW IT WORKS") and a glowing progress line.
- **Hero.** `super`: a giant Cato Green Ring on Dark Pine, the headline anchored low; it drifts slowly while
  the slide is up.
- **Motion.** Iris (circle) cuts on hero, section, opening and closing moments; push for a shift of subject; wipe for data.

### Horizon: vision and kick-offs

- **Feel.** A black canvas with dawn light on a low horizon. Made for vision talks, kick-offs, annual plans
  and launches: "here is what comes next".
- **Atmosphere.**
  - Title and closing: the `horizon-dawn` plate, a lit horizon line and a dark ground. The whole Ring stands
    above the horizon (2.1: the Hub lets a crop reveal the Ring, never hide half of it behind the ground).
  - Content slides: `horizon-content` (dawn light low on the right) and a thin lit horizon arc
    (`!!Ambient Horizon`) under the footer text. It climbs a little on every slide (18 steps at most), and it
    keeps its name, so when a cut is a Morph the horizon rises in front of the audience.
  - Sections, statements and quotes get the low dawn light only: a Ring in front of a hard horizon would read
    as a sun on the wrong side of it.
- **Materials.** Glass panels, the flat Cato Green Ring, gradient numbers.
- **Hero.** `horizon`: headline top left, presenter on the ground below the horizon.
  - The horizon opens from the middle (split), the dawn fades up low on the ground, and the Ring rises into place.
- **Motion.** Pan up for a shift of subject and into sections, push for sequences, fade through black on hero
  moments. Statements rise word by word.

### Contour: territory and direction

- **Feel.** Dark Pine slides drawn over with contour lines, like a map of a hill whose summit is the Ring. For
  strategy, regional and territory reviews, journeys and roadmaps.
- **Atmosphere.**
  - Every content slide sits on the Hub's Dark Pine (`rhythm: pine`), with the `contour-corner` plate: a summit
    just off the bottom-right corner whose lines cross only that corner.
  - Title and closing: `contour-field`, faint terrain lines that stay right of the headline.
  - Sections are green (the Hub gradient) for rhythm.
- **Terrain, not rings.** 2.1: the contours are irregular terrain lines, as on a survey map, so none of them
  reads as a copy of the Ring or a distorted one.
- **Hero.** `contour`: the flat Ring at right, standing on the terrain. It fades and zooms in; nothing is drawn
  around it.
- **Motion.** Zoom into the first content slide, iris (circle) into sections and out at the close, reveal for
  a shift of subject.

### Graphite: engineered and neutral

- **Feel.** The Hub's neutral gradient (`474747` to black) with machined metal panels. Green is kept for the
  one thing that matters on each slide. For product and engineering launches, partner and channel decks, and
  anything about hardware such as Sockets.
- **Atmosphere.**
  - Content slides on `charcoal` with a soft diagonal sheen (`graphite-sheen`) and a vignette.
  - A quarter of a precision bezel (`!!Ambient Bezel`) turns in the top-right corner, pivoting on the corner.
- **Materials.** `metal` panels: Hub greys falling from a lit top edge to black, a bright rim along the top,
  a deep soft shadow. Satin metal, not chrome, and never a bevel.
- **Hero.** `graphite`: the flat Ring alone on the graphite sheen. (2.1 took the bezel and rim light off the
  hero Ring: the Hub keeps the Ring free of frames; the bezel stays in the corner of content slides.)
- **Motion.** Push up for a shift of subject, split into sections, fade through black on hero moments.
  Statements fade in as a whole.

### Schematic: the drawing board

- **Feel.** White sheets on a Cato Green drafting grid. For workshops, architecture pre-reads and printed
  design documents: Signal's precision in daylight.
- **Atmosphere.** `schematic-grid` on every slide: dots every quarter inch, hairlines every inch and
  registration marks in the corners. Sections stay green for rhythm.
- **Materials.** `drafted` panels: white paper with a whisper of grey at the foot, a Cato Green hairline
  border and the lightest lift. On a green section they fall back to glass.
- **Hero.** `schematic`: the flat Ring on the drafting sheet. (2.1 retired the construction drawing over the
  Ring: centre lines, dimension lines and a dashed circle around it read as a modified Ring.)
- **Motion.** Wipe for a shift of subject and for data, push for sequences, reveal into sections.

### Brief: made to be read

- **Feel.** White paper, satin panels, hairline rules, a short Cato Green tab over every headline (a printed
  report's section tab) and folio numbers. For pre-reads, RFP and RFI responses and leave-behinds that are
  read without a presenter.
- **Atmosphere.** None: no plates, no blooms, nothing that prints badly.
- **Hero.** `type` (as Editorial) on white: a full-width headline, a hairline rule, the presenter set right,
  the Ring as a small mark. Sections, statements and quotes are white too.
- **Motion.** Every entrance becomes a fade and diagram light runs in the calm register (`ambient` 0.5).
  Fades between slides, wipes for sequences and data.

### Relief: soft depth moulded from one surface

- **Feel.** Every part is the surface itself, raised or pressed by light alone: no outlines, no glass, no glow
  except on the one lit part. Calm and tactile. For product and customer-experience stories, workshops and
  decks that should feel made rather than projected. From the Neumorphic bundle (`references/infographic-study.md`).
- **Surfaces.** Dark Pine on every slide of a dark deck ("pine relief"). With `meta.theme: light` it becomes
  porcelain: Pale Grey F0F0F0 laid over the white slide (a white highlight needs a surface below white).
- **Materials.** `relief` panels: a group of two copies of one shape, the back one casting a dark shadow
  down-right and the front one a light shadow up-left (PowerPoint allows one outer shadow per shape); the face
  is the surface with a 3% fall from the lit corner. `pressed` wells, sockets and off switches sink under an inner
  shadow from the top left. Shadow sizes follow the part (`fx.relief_sizes`). The lit part keeps the brand gradient.
- **Its own forms (1.10, 1.11).** The first `ring_stats` becomes dials (`dial`), the first `range_bars` faders, the
  first `roadmap` a groove pressed into the surface, the first `cycle` a figure eight (`infinity`) and the first
  `big_number` ripple terraces (`Look.variants`); later uses rotate as in any look. Off switches in
  `switchboard` are pressed wells with a raised knob.
- **Hero.** `relief`: the flat Ring on the moulded surface. (2.1 retired the ripple terraces under it: the Hub
  retires dimensional treatments of the Ring.)
- **Motion.** Fades between content slides, reveal for a shift of subject, push for sequences. No word builds.

### Cato Official: the Brand Hub, nothing added (ask for it by name)

- **Feel.** Exactly what catonetworks.com/company/brand shows: Black, White and Cato Green, the flat Cato Green
  Ring in its official proportion, Archivo and Inter. No derivation and no art direction of its own. For decks
  marketing will check against the guidelines, and for anyone told "keep it on brand".
- **Surfaces: dark mode or light mode.** Dark mode (the default): Black for content, title, closing, statements
  and quotes; Cato Green (the Hub's gradient) for sections, where the Ring is left off. Light mode
  (`meta.theme: light`, "Cato Official light"): White on every slide, heroes and sections included, with the flat
  Cato Green Ring on White and Dark Pine text. Both modes keep the same type, layouts and motion; text inside a
  Cato Green panel turns white, and a number inside a ring takes the slide's own text colour.
- **Type.** Three styles only (`core.set_strict_type`): Archivo Medium for every headline and number, Inter Bold
  for every label, kicker and supporting line, Inter Regular for body copy. `fonts.brand` fails anything else.
- **Materials.** Flat colour throughout: no glass, glow, bloom, vignette, plates, particles, gradients other than
  the Hub's two, shadows or 3D. A last pass (`fx.flatten`) turns any other gradient into its main colour, and
  `brand.flat` fails a shape that still carries an effect.
- **Layouts.** The plain layouts of every kind. The art-directed forms (isometric, glass, terraces, dials,
  seals and the rest in `archetypes.base.STRICT_OFF`) are never dealt; asking for one by name warns and draws the
  plain layout.
- **Hero.** `official`: headline left, the Ring right, whole and flat in Cato Green.
- **Motion.** Fades only: every entrance fades and every cut is a fade. Living diagrams keep their structure but
  no packets or halos run.

## Transition vocabulary by look

The planner (`references/animation-rules.md`) names what each cut means; the look decides how it looks. Morph always wins when something genuinely travels.

| cut | obsidian | aurora | momentum | signal | daylight | editorial | pulse | boardroom | horizon | contour | graphite | schematic | brief | relief | official |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| content | fade | reveal | Morph flow | fade | fade | fade | fade | fade | fade | fade | fade | fade | fade | fade | fade |
| shift (new kind of idea) | reveal | pan up | Morph flow | push | reveal | wipe | push | reveal | pan up | reveal | push up | wipe | fade | reveal | fade |
| open (after a hero) | fade | fade | zoom | split | pan up | fade | circle | fade | pan up | zoom | reveal | reveal | fade | fade | fade |
| sequence (steps, phases) | push | push | push | push | push | wipe | push | push | push | push | push | push | wipe | push | fade |
| data | wipe | wipe | wipe | wipe | wipe | wipe | wipe | wipe | wipe | wipe | wipe | wipe | wipe | wipe | fade |
| hero (statement, quote, number) | fade through black | fade | fade through black | fade through black | fade | fade through black | circle | fade through black | fade through black | fade | fade through black | fade | fade | fade | fade |
| section | reveal through black | circle | zoom | split | pan up | fade through black | circle | reveal through black | pan up | circle | split | reveal | fade | fade | fade |
| close | fade through black | circle | circle | fade | fade | fade through black | circle | fade through black | fade through black | circle | fade through black | fade | fade | fade | fade |

## What a look never changes

- Brand rules: palette, Archivo/Inter in the Hub's weights, the flat 2D Ring in Cato Green and its official
  proportion (no 3D, no bevels, no echoes or frames), the logo and the footer.
- The grid, safe areas, archetype layouts, text fitting and QA thresholds.
- Facts and sources. A look adds no content.
- Explicit choices in the spec: a slide's `surface`, `transition` or `motion` always wins over the look.

## Atmosphere mechanics (for maintainers)

- **Layering.** `looks.atmosphere()` runs when a slide is added.
  - Its layers are moved to the very back of the slide, behind the layout placeholders.
  - The footer (or the hero logo) is redrawn just above them, so layout art is never hidden.
  - Archetype decor that must sit under the headline uses `canvas.behind_content()`.
- **Plates.** Plates are generated brand imagery (`python -m cps.brand.plates`).
  - They are full-bleed pictures at a set opacity, never stock.
  - They are listed in the manifest with `meta.plate`, and contrast QA composites the actual plate pixels under each text box.
- **Native effects.** Bloom, vignette, glass, glow, gradient text and lift shadows are native DrawingML (`compose/fx.py`), so they stay editable in Format Shape.
- **Plate sizes.** `plates.ship()` stores line plates at 1920 px and blurred depth layers at 1600 px. No grain plate exists any more (1.26). Measured example decks are 0.3-6.4 MB: Editorial is the smallest and Momentum the largest.
- **Ambient motion.**
  - Drift, ripple, orbit and spin effects are flagged `ambient`: they run in parallel and never delay the build.
  - Light sweeps start and end off-canvas, so PDFs and handouts never show them.

## Adding a look

Add a `Look(...)` to `LOOKS` in `scripts/cps/compose/looks.py`:

- **Atmosphere:** plates and alpha values.
- **Materials:** `panel`, `hero_ring`, `numbers`, `accent_text`, `node_glow`, `line_glow`.
- **Surfaces:** `rhythm` (and `rhythm_light` when the look has a light form, as Relief does).
- **Hero:** `hero` and `hero_surface`.
- **Motion:** `transitions`, `morph_flow`, `drift`, `sweep`, `speed`, `entrances`.

Then:

1. Build `examples/looks/showcase.yaml` with it:
   `./cps build examples/looks/showcase.yaml --out examples/looks/output/NAME --look NAME`.
2. Review every render, the contrast QA and the motion read-back. The showcase covers hero moments, chapters,
   panels, living diagrams, data, a timeline and the ask, so a material or plate that fails anywhere shows up.
3. Add a row to the tables above, then refresh the previews from the rendered showcases:
   `cd scripts && ../.venv/bin/python -m cps.docs --look-previews ../examples/looks/output`.
4. A plate made for white paper goes in `looks.LIGHT_PLATES`, so it is never laid under white text.
