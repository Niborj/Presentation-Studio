# Infographic study: what the Infographics and Vector bundles taught the studio

The third reference study (October 2026, studio 1.8). Robin added two folders to `Reference Presentations`:
**Infographics**, 33 categories of infographic template decks, and **Vector**, the Illustrator sources and map
sets behind them. They are commercial bundles Robin bought (Infografity, from Etsy). They were read in full,
and this page records what changed in the studio as a result.

## What was read, and how

| source | count | how it was read |
|---|---|---|
| PowerPoint decks | 190 decks, 11,669 slides | Every slide was parsed (`python -m cps.analyse.infographics scan`). 3,818 unique designs were found by geometry fingerprint and rendered through PowerPoint (`render`). A stricter fingerprint that also compares freeform paths finds 3,843; the 25 extra (calendar month grids and one glass pie) and the twelve icon decks were rendered afterwards, so every design has at least one rendered slide. |
| Keynote decks | 94 decks, 5,291 slides | Keynote was driven over AppleScript to export a PDF and read every transition. The `.iwa` streams were decoded with a built-in Snappy reader to count build effects. Two reviews then read all 200 contact sheets (`g8`, `g9`). Every deck matches its PowerPoint twin design for design, in the same order (a few slides missing or reordered); no design exists only in Keynote. Keynote gave the first full light renders of many decks, and showed that the scan had missed animation (below). |
| Illustrator files | 318 files, 2,024 artboards | 298 have PDF content, rendered with pdfium. 20 were saved without PDF content, so their AI art streams were decompressed (zstd and zlib) and drawn by a small AI-to-SVG renderer. |
| Flags, PSDs, colour schemes | 128 PNG flags, 12 hand PSDs/PNGs, 862 theme colour XMLs | Viewed (flags, hands), parsed (colour schemes) |
| Readme and Canva PDFs | 51 | Read. They cover licence, fonts and install notes; the Canva files are links only. |
| Excel sources, videos, fonts | 3 XLSX, 2 MP4, 9 TTF + 2 licences | The waffle workbooks were read, the two instruction videos viewed frame by frame, and the font licence read. |

Seven parallel reviews each catalogued a group of categories, slide by slide, against one brief: every design
family, how it is built, what to adopt, what to reject, and the light against dark treatment. Two more reviews
read the Keynote exports. Everything outside a reviewer's scope was viewed by the lead: the icon decks, the vector
boards of five categories, the hands, the Canva pages and the audit renders.

The catalogues, renders, sheets and scan data are in the project folder, not in the skill. Proprietary material
stays local.

- `reference/library3/notes/COVERAGE.md` and `COVERAGE.csv`: one row per file (all 1,684), with how it was read
  and where the findings are. It also checks the render coverage and matches each catalogue's stated scope against
  the sheets on disk. Rebuild with `python -m cps.analyse.coverage "<Reference Presentations>" reference/library3`.
- `reference/library3/notes/g1`-`g7` (catalogues), `g8`-`g9` (the Keynote reviews: twins, light renders, portability) and `BRIEF.md`
- `reference/library3/renders/<deck>/sheet-NN.png`, `vector/`, `keynote/`
- `reference/library3/scan.jsonl` (per-slide structure), `skeletons.json`, `render_index.json`

## What the numbers say

**Shapes.** 3,407 of 3,818 unique designs (89%) are built from freeform paths, not presets: petals, iris
blades, swirl blades, ribbons, elbow arrows, funnel tiers, puzzle pieces and iso plates. Presets carry only the
simple parts, such as rectangles and ellipses. The studio drew almost everything from presets, so it could not
reach these shapes. The new glyph kit (`compose/glyphs.py`) draws them from parameters.

**Colour craft.**
- Gradients are two-stop (64% of slides use a linear gradient). The stops are the same hue or within 20°
  (98%), about 10-15% apart in lightness, mostly at 90° or 45°.
- 5,134 gradient stops fade to 0% alpha: lines, glows and shadows that dissolve rather than end.
- Palettes are sequential ramps across a narrow hue band, not rainbows. The rainbow ones re-cut cleanly as a
  Cato green ramp (`glyphs.ramp`).

**Depth.**
- The shadow is soft and small: blur 13 pt, distance 4-7 pt, 30% alpha, tinted with the piece's own hue on
  dark (1,108 + 926 slides).
- Gaps between interlocking pieces are strokes in the background colour (2.5-3 pt), so the cuts follow the
  surface when a deck flips between light and dark. This is `glyph(cut=)`.
- Bevels, extrusions and 3D charts are a small minority, and the dated ones.

**Data visualisation.**
- Every design in the Excel deck is a native, editable chart. The craft is in fill tricks:
  - lollipops are invisible bars plus a 100% minus error bar with an oval line head;
  - progress bars are two series overlapped 100%;
  - KPI rings are 2-point doughnuts;
  - butterflies are mirrored series;
  - columns and areas fade to the floor.
- Legends, titles and gridlines are almost never shown; values are labelled directly.

**Motion.**
- No slide transitions. 3,812 of 3,818 PowerPoint designs and all but 7 of 5,291 Keynote slides have none:
  these are libraries to copy from, not shows.
- 3,609 of the 3,818 designs carry an automatic build. 50,982 of 51,993 effects run "with previous", on a
  **250 ms beat** (the commonest delays are 500, 750, 1,000 and 1,250 ms), and a whole build lasts 1-3 s
  (most about 2 s).
- Pieces fade in, fly in from the side they sit on, or drop and bounce (maps assemble country by country).
- 1,227 motion paths are short glides home:
  - isometric blocks travel down their 30° diagonals;
  - puzzle pieces drop into their sockets;
  - parallax layers each move a different distance.
- 1,004 effects loop forever: glass orbs bob on a 6.75 s up-and-back path, gears spin over 2-5 s, and parallax
  layers breathe in scale over 4 s.
- Keynote's builds count the same way: Move In 35k, Dissolve 30k, Wipe 4.3k, Zoom 3.9k.
- *Correction (1.9).* The first scan read only animation outside `mc:AlternateContent`. PowerPoint keeps newer
  effects there (the `p14` bounce among them), so 30,064 effects on 1,564 slides were missed, and Doodle,
  Illustrations, Isometric, the maps and Medical looked static when they are not. The Keynote reviews caught it;
  `scan.jsonl` was re-run with the fix, and the numbers above are the corrected ones (the first scan's are in
  `scan-1.8.jsonl`: 2,669 designs, 35,109 effects). The studio does not write `p14` effects yet.

**Maps.** The map set holds a full world of 253 country freeforms (272k points) and continent shapes, plus
country and region sets. It encodes no data (no choropleth, bubbles or routes), so data on maps had to be
designed.

## What the studio adopted, and where it lives

| from the bundles | in the studio | where |
|---|---|---|
| Freeform pieces (89% of designs) | Parametric glyph kit: annular sectors, iris blades, swirl blades, petals, elbow arrows, funnel tiers, iso plates, map pins, Catmull-Rom paths. Pieces are drawn in the studio's material: shaded fill, cut in the surface colour, soft depth or light. | `compose/glyphs.py` |
| World map (licensed) | 172 named countries in true longitude and latitude, drift-corrected; 216 cities; regions (EMEA, APAC, Americas) and areas. Re-projected per slide. | `assets/geo/`, `compose/geo.py`, `analyse/maps.py` |
| Maps with no data on them | **`map`** archetype: world, region, auto or any crop. Three styles: solid, dotted halftone, outline. Lit countries and regions, sites by city name, hub rings, routes with travelling light, label chips that avoid each other and the routes, cropped land that dissolves at the frame. | `archetypes/maps.py` |
| Phase Gantt (30-60-90 plans) | **`gantt`**: weeks by workstreams, bars by state (done, active, planned, risk), phases, milestones, today line; light runs the bars in flight. | `archetypes/infographic.py` |
| Threaded loop path (Medical #7) | **`single_pass`**: one cable loops once through each engine, with light circling every loop (Cato SPACE). | same |
| Convergence fan and bow-tie (Org #72, Realistic #8, Minimal #104) | **`converge`**, variant `bowtie` (inputs narrow as beams into the hub, outcomes fan out) or `spiral` (tails sweep into the Ring) | same |
| Neobrutalism #126 and Isometric funnels | **`funnel`**: tiers with sourced values, noise falling through, the result breathing at the spout | same |
| Strategy staircases | **`maturity`**: steps, a lit climb to "we are here", the target ring | same |
| Neumorphic toggles | **`switchboard`**: the 'on' knobs slide home and light up | same |
| Cycle families C1 and C4 (aperture, swirl) | `cycle` variants `aperture` and `swirl` | `archetypes/variants.py` |
| Arrows #100, wave timelines | `timeline` variant `wave` | same |
| Road roadmaps (24 #3, #45, #57) | `roadmap` variant `road`: a rising, winding road with chips in sockets and a packet travelling it | same |
| Radial bars and half gauges (Excel #31, #33, #35) | `ring_stats` variants `radial` and `arc` | same |
| Iso glass layer stack (Glass #14, Isometric) | `layers` variant `stack`: flat iso plates (no walls), traffic falling through | same |
| McKinsey 7S mind map (#7) | `hub_spoke` variant `branches`: pills on S-curves either side | same |
| Native chart tricks (Excel #2, #4, #14, #26) | `chart` `style: fade` and `style: lollipop` (error bars with an oval head; labels offset per point; drawn legend) and `type: butterfly` | `archetypes/data.py` |
| The 250 ms beat, glide-home entrances | `glide` entrance (fade plus travel from an x/y offset; reads back as Ascend); new archetypes build on the 250 ms beat | `animate/engine.py` |
| Neumorphic material (twin shadows, pressed wells; Neumorphic v1/v2) | **Relief** look (1.9): raised twins and pressed wells moulded from Dark Pine or Pale Grey porcelain; the Ring on ripple terraces | `compose/fx.py`, `canvas.raised`/`pressed`, `looks.py` |
| Org charts and bracket trees (Org #1-#11, #22-#27; Neobrutalism #174-#200) | **`tree`** (1.9): rounded-elbow bus or bracket connectors, lower levels on rails when wide, one lit path | `archetypes/hierarchy.py` |
| Racetrack roads (Timeline #57, #65/#66) | `roadmap` with `milestones` (1.9): 5-12 milestones out along the top and back along the bottom | `archetypes/variants.py` |
| Dial gauges, inset faders and the groove road (Neumorphic v1 #18-#35, v2 #48) | `ring_stats` `dial` and `faders`, `range_bars` `faders`, `roadmap` `groove` (1.10): native doughnut dials, lit levels on pressed tracks, a road pressed in as a groove with buttons that light; Relief prefers them | `archetypes/relief.py` |
| Perspective and switchback roads (Timeline #36, #4, #49; #17, #18, #53, #69) | `roadmap` `variant: perspective` (1.12): a ghost road narrowing into the distance, pins shrinking with it, words placed by a beam search off the road and the pins, hung from stems when they must move; `shape: switchback`: a hairpin road down half the slide beside the words. Horizon prefers the perspective road | `archetypes/variants.py` |
| Device mockups (Mockups #3, #8, #12, #16-#18, #22, #30, #35, #38, #41, #52, #54, #55, #58, #67) | Device 2.0 (1.12): `monitor` and `tablet` kinds, contact shadows tinted with the canvas hue, phone and tablet `angle`s as one `scene3d` camera on registered parts (no depth), `devices:` ecosystems on one ground line, `layout: fan`, `layout: layers` (the device flat, translucent layers floating above) | `archetypes/signature.py` |
| Glass lens over nodes (Glass #15-#20) | `hub_spoke` `variant: lens` (1.12): a frosted polygon over lit discs; the covered parts show through as clipped, softened twins over a `useBgFill` cut of the slide's background. Aurora prefers it | `archetypes/variants.py` |
| Plexus constellation (Social Media #8) | `hub_spoke` `variant: constellation` (1.13): a seeded Delaunay mesh (`glyphs.delaunay`), the platform lit at its heart, light running the mesh to the hub. Signal prefers it | `archetypes/variants.py` |
| Iso ground rings (Isometric #39-#44) | `cycle` `variant: iso` (1.13): sectors on the isometric ground, a darker ground copy for depth, the lit stage lifted, numerals on the plane | same |
| Converge and lock (Isometric #20 -> #23) | `converge` `variant: lock` (1.13): quarter or half plates fly in on iso diagonals and lock; seams light, a rim wipes round | `archetypes/infographic.py` |
| Iso orbit with landing pads (Isometric #36-#38) | `orbit` `variant: iso` (1.14) | `archetypes/signature.py` |
| Comet and sonar arcs (Keynote Neumorphic v1 #3, PPT #9) | `living.comets` round the orbit hub, `statement` `variant: sonar` (1.14) | `compose/living.py` |
| Phase gauge with a bouncing needle (30-60-90 #29-#31) | `roadmap` `variant: gauge` (1.14); bounce on spins in the engine | `archetypes/variants.py`, `animate/engine.py` |
| Lit-edge discs and the belt loop (Cycle P2 #68-#73, #104-#109) | `cycle` `variant: rim` and `belt` (1.15) | `archetypes/variants.py` |
| Off-edge hero crop and device colourways (Mockups #20, #46, #47) | `device` `crop: right`; bezels follow the canvas (1.15) | `archetypes/signature.py` |
| Folded serpentine ribbon (Timeline 21 #77, 28 #24) | `process` `variant: serpentine` (1.15) | `archetypes/variants.py` |
| Events timed to a drawn line (Keynote 22 #2-#4) | `timeline` axis: each event lands as the axis reaches it (1.15) | `archetypes/narrative.py` |
| Frost over content and glass on green (Glass #21, 02 Bright Blue) | real frosted glass panels (`compose/frost.py`) and `section` `variant: glass` (1.16) | `compose/frost.py`, `archetypes/hero.py` |
| Bilateral mind map, beacon and loop knot (Neobrutalism #185-#189, Isometric #12, Cycle P1 #122-#127) | `tree` `bilateral`, `hub_spoke` `beacon`, `cycle` `knot` (1.17) | `archetypes/hierarchy.py`, `archetypes/variants.py` |
| Iso ground-plane topology (Isometric #8, #11) | `topology` `projection: iso` (1.18) | `archetypes/isomap.py` |
| Glass KPI cards (Glass #12) | `stat_row` `variant: glass` (1.14): panes over light orbs, sparklines from `trend`. Pulse prefers it | `archetypes/narrative.py` |
| Glass layer stack (Glass #14) | `layers` `variant: glass` (1.13): panes drawn bottom-up, each a background cut with the sheet below as a silhouette, tint and rim. Contour prefers it | same |
| Lifted glass slice (Glass #35) | `big_number` `variant: slice` (1.12): a percentage lifted out of a lit disc as a glass wedge, its number on a leader | `archetypes/hero.py` |

Variants that came with 1.8 keep the original layout the first time an archetype appears in a deck, so
rebuilding an older deck does not change it. Later uses rotate, and `variant:` chooses deliberately
(`base.FIRST_KEEPS_ORIGINAL`).

## Rejected, and why

- **3D cylinders, cones, 3D pies, extruded puzzle pieces, faceted prism pinwheels, realistic 3D renders.** The
  Hub retired 3D, and these looked dated next to the flat pieces.
- **Rainbow palettes.** The structure is kept and re-coloured as a green ramp, or one lit item with the rest
  quiet.
- **Doodle hand-drawing, cartoon pictograms (rocket, heart, lightbulb, piggy bank), people illustrations and
  stock photos.** Off-brand; the Hub wants authentic imagery only.
- **The icon libraries.** About 2,000 fill, line and neumorphic icons, but the studio uses Cato's official icons
  only. The "official icon on a raised tile" treatment is noted for later.
- **Neobrutalism's flat fills and hard offset shadows.** They break "nothing flat". Its slide types were
  studied instead.
- **Silhouette-mask pictographs.** A background-coloured mask with a hole breaks on any gradient or glow look.
- **10 pt body text everywhere in the bundles.** The studio's floor stays 10.5 pt.

## Never generated: rotational hooked figures

Four rotationally symmetric arms bent or curled the same way can read as a swastika. The Diagrams bundle has
such a family (hooked-arm spokes, Part 2 #33).

- The studio never draws four curled or hooked arms. `cycle` swirl and `converge` spiral fall back to the
  iris or the bow-tie at four items.
- Any new radial glyph must follow the same rule.

## Notes for maintainers

- **Map geometry.** Rebuild with `python -m cps.analyse.maps build <World_maps.pptx> assets/geo/world.json`.
  - The bundle's world map is an isotropic Mercator (fitted to continental extremes) assembled from parts that
    drift: the Americas sat about 1.1° north, India 1.7° north, and longitudes about 0.5° east.
  - Two passes correct it. The first is a Gaussian field from 223 known country extents
    (`assets/geo/control.csv`; mean error 0.46° to 0.15°). The second uses all 216 table cities as anchors, so a
    coastal city sits on its coast: every city lies within 0.1° of its country.
  - The geometry is derived from the licensed bundle, for Robin's own decks. Before the skill is shared outside
    that licence, swap in public-domain Natural Earth outlines; the builder takes any named lon/lat polygons.
- **Re-running the study.** `python -m cps.analyse.infographics skeletons|render|scan|keynote|vector SRC OUT`. The
  render step shares PowerPoint with other sessions through the usual lock.
- **The catalogued ideas and where they landed** (the notes keep the exact recipes): Relief, `tree` and the
  racetrack (1.9); the dial, faders and groove road (1.10); the infinity loop, ripple terraces, paper cut and
  chevrons, the exploded stack, `acronym`, `calendar`, the steps road, the spoke dish, native bounce and mismatched
  idle periods (1.11); the perspective and switchback roads, Device 2.0 with exploded screen layers (g3 D-1 to D-5),
  the glass lens (g4 G3) and the lifted glass slice (g4 G6) (1.12); the constellation (g3 S-1), the iso cycle (g3 I-2),
  converge-and-lock (g3 I-4) and the glass layer stack (g4 G4) (1.13); the iso orbit (g3 I-3), comet and sonar arcs
  (g8), the phase gauge (g6, g9) and glass KPI cards (g4 G5) (1.14); the rim and belt cycles (g7 T1, T2), the device
  crop and colourways (g3 D-9, D-10), the serpentine ribbon (g6) and events timed to the axis (g9) (1.15); frosted glass panels and glass on
  green (g4 G1, G2) (1.16); the bilateral mind map (g5), the beacon (g3 I-6), the loop knot (g7 T3) and the
  frosted headline band (g4 G7) (1.17); the isometric network map (g3 I-5) (1.18). Every adopted recipe in the
  notes is now built.
