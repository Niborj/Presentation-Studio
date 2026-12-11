# Architecture and decisions

## Layers

```
 ingest/   extract.py      files + idea -> located chunks, tables, fact candidates, digest.md
 plan.py                   narrative arcs per mode, slide-count, skeleton spec
 (Claude)                  argument, copy, fact ledger, archetype choice -> deck spec (YAML)
 compose/  deck.py         base template -> slides; manifest (elements, motion, facts)
           canvas.py       native DrawingML: text (font-metric fit), shapes, rings, lines, pictures, icons
           archetypes/     the 1.x compositions, each also emitting its motion plan (signature.py: bento, orbit,
                           globe, options, device, photo_split, zoom_focus; robin.py: ring_list, dot_matrix,
                           range_bars, source_page; maps.py: map; infographic.py: gantt, single_pass, converge,
                           funnel, maturity, switchboard, acronym, calendar; hierarchy.py: tree; relief.py: dial, faders, groove; variants.py: the 1.8 layouts of
                           cycle, timeline, roadmap, ring_stats, layers, hub_spoke, and the 1.9 roadmap racetrack)
                           plug-ins (2.0): kinds_*.py add whole kinds of slide with their catalog entry
                           (@kind: fields, limits, signature, aliases); forms_*.py add layouts to any kind
                           (@form). Every module loads at import; `./cps forms` checks them in every look
           glyphs.py       parametric freeform pieces (Pen, iris, swirl, petal, funnel tier, iso plate, road) in
                           the studio's material; colour ramps; palette-safe cut colour
           geo.py          real geography: countries/regions/cities, Miller projection, views, clipping,
                           freeform and halftone paths (assets/geo/world.json)
           looks.py        fifteen looks: atmosphere layers, materials, hero compositions, motion personality
           fx.py           native light and material effects (radial bloom, vignette, glass, glow, lift, gradient text,
                           relief: raised twins and pressed wells - canvas.raised / canvas.pressed)
           textfit.py      Archivo/Inter metrics calibrated to PowerPoint
           icons.py        official icon set, Brand Hub recolour, concept search
 animate/  engine.py       motion plan -> p:timing + p:bldLst; transitions incl. Morph
 brand/    build_base.py   official .potx -> re-themed base template (masters, layouts, theme)
           plates.py       generated brand plates (light fields, flow lines, terrain contours, particles, globe, grid)
           extract_icons.py
 render/   powerpoint.py   PowerPoint for Mac via AppleScript: PDF, MP4, read-back (sandbox-safe, locked, retrying)
           raster.py       PDF -> PNG, contact sheet with motion badges
 validate/ package.py      zip, content types, rels, schema order, animation refs, Morph pairs, images, fonts
           visual.py       overflow, overlap, margins, footer, contrast, density, palette, balance, repetition
           content.py      headlines, unsupported numbers, quotes/case sources, naming, voice, narrative shape
           voice.py        copy that reads as machine-written (buzzwords, "not just X but Y", dashes as full stops)
           motion.py       PowerPoint read-back vs plan; motion-plan check (no movie needed); optional movie frame analysis
           report.py       qa-report.md
 analyse/  motion_inventory.py, library.py   example decks -> searchable motion/design library
           style_inventory.py, study.py      912-deck style scan; PowerPoint-rendered study sheets and movies
           infographics.py                   Infographics/Vector study: skeleton dedupe, PowerPoint render of every
                                             design, deep scan, Keynote export + IWA effects, .ai artboards
           maps.py                           world geometry from the licensed map bundle (inverse Mercator, drift
                                             correction, city anchors) -> assets/geo/world.json
 build.py                  orchestrates everything; CLI `./cps build`
```

Content planning (Claude + spec), visual design (archetypes/canvas), rendering
(PowerPoint), animation (engine) and validation are separate modules with the deck spec
and the manifest as the interfaces between them.

## Tool evaluation (inspected, not assumed)

| Candidate | Licence | Template/master reuse | Native editability | Animation | Verdict |
|---|---|---|---|---|---|
| **python-pptx 1.0.2** | MIT | Opens the official template; slides from its layouts; keeps masters/theme | Full (shapes, text, native charts, tables) | None - but exposes lxml for any OOXML | **Core package model** |
| **lxml** | BSD | - | - | We write `p:timing`, transitions, Morph directly | **Animation + DrawingML layer** |
| PptxGenJS 4.0.1 | MIT | Cannot open an existing template; `defineSlideMaster` creates new layouts only | Good | 0 references to `p:timing`/`p:transition` in the shipped build (grep) | Rejected: would discard the official masters |
| pptx-automizer 0.9.4 | MIT | Strong at copying slides between files | Good | 0 references to `p:timing`/`spTgt`/`bldP` in dist: animation targets are not remapped when shapes change | Not adopted; our importer rewrites ids and relationships itself |
| Anthropic pptx skill | Proprietary ("all rights reserved") | Guidance for template editing | - | - | Guidance only, no code vendored |
| Aspose.Slides | Commercial | Yes | Yes | API exists | Rejected: licence cost, closed source |
| LibreOffice (headless) | MPL | - | - | Renders no Morph; substitutes fonts | Rejected as renderer; not required |
| **PowerPoint for Mac (AppleScript)** | installed app | - | - | Plays everything; reads back effects | **Renderer and animation oracle** |
| pypdfium2 | Apache/BSD | - | - | - | PDF -> PNG (chosen over AGPL PyMuPDF) |
| fontTools + Pillow | MIT / HPND | - | - | - | Real font metrics for fitting |
| CairoSVG | LGPL-3.0 (library use) | - | - | - | PNG fallbacks for SVG icons |
| pdfplumber, python-docx, openpyxl | MIT | - | - | - | Ingestion |

Security: inputs are parsed with entity resolution off (lxml parser flags / regex
inventory); untrusted example decks are inventoried by zip+regex; nothing is uploaded
anywhere; PowerPoint jobs stay inside its own sandbox container.

## Decisions (ADR log)

1. **Python + lxml on the official template, not a JS generator.** Brand fidelity and
   reuse of masters/layouts outweigh PptxGenJS ergonomics. (2026-10-20)
2. **Rebuild masters/layouts inside the official package** rather than patch 48 template
   layouts carrying retired 3D art, Poppins and glow images. Keeps package, settings,
   notes/handout masters, sensitivity label and layout names; Brand Hub look. (2026-10-20)
3. **Own animation emitter calibrated to PowerPoint's XML.** Golden files authored by
   PowerPoint itself (AppleScript `add effect`) define the structure; tests diff against them. (2026-10-20)
4. **PowerPoint is the oracle.** PDF/PNG renders, effect read-back and movie export from
   the real app; static XML checks are necessary but not sufficient. (2026-10-20)
5. **Unique `grpId` per whole-shape effect.** Read-back showed PowerPoint drops a second
   effect sharing a build group (pulse after fade; path after appear). (2026-10-20)
6. **Real font metrics with PowerPoint calibration** (pitch 1.2 x size x spacing; width
   factors 1.03-1.055). Fixed a quote/attribution collision that renders exposed. (2026-10-20)
7. **Strip Office theme classes from template SVG icons** - white outlines rendered
   black-on-black on the Black master. (2026-10-20)
8. **Morph only with a forced pair**; otherwise Fade. Cinematic continuity ring keeps
   the pair alive across content slides. (2026-10-20)
9. **Black for dark content, green gradient for hero moments** - the Hub's own solid
   backgrounds and PowerPoint preview; template deep green retired. (2026-10-20)
10. **Reused template artwork is grouped and scaled into the content area** - the raw
    marketechture overlapped the footer logo (caught by QA). (2026-10-20)
11. **Looks as a layer above archetypes.** Six art directions (obsidian, aurora, momentum,
    signal, daylight, editorial) change atmosphere, materials, hero composition and motion
    personality without touching layout, brand rules or facts. The mode chooses the default look, so
    every deck gets a considered style with no extra input. (2026-10-20)
12. **Morph flow for keynotes.** The reference decks that feel most cinematic Morph every
    transition with persistent ambient shapes (Malika 460/474, Multipurpose 18/18). Momentum
    does the same with `!!Ambient Ring` and `!!Ambient Bloom` on a choreographed path.
    Explicit spec transitions still win. (2026-10-20; 2.1 kept the bloom and retired the ring,
    decision 21)
13. **Depth of field from generated plates, light from native effects.** Native soft edge
    erased thin rings in PowerPoint renders, and blur cannot be animated. So optical blur is
    pre-rendered into transparent brand plates (`brand/plates.py`), while blooms, vignettes,
    glass, glow and gradients stay native and editable. No stock imagery. (2026-10-20)
14. **Atmosphere behind placeholders, layout art redrawn above it.** Slide-level layers
    drew over the layout's title placeholders and footer (caught in renders). Atmosphere
    nodes now move to the back of the shape tree; the footer or hero logo is redrawn just
    above them; archetype decor uses `behind_content()`. (2026-10-20)
15. **Ambient effects never hold up the build.** Drift, ripple, orbit and spin loops are
    flagged `ambient` (span 0) and looping motion paths drop ease-in/out, so after-previous
    timing stays exactly as planned (read-back 9/9). (2026-10-20)
16. **Contrast QA samples the plates.** Text over imagery is judged by compositing the
    plate pixels under each text box at the plate's opacity. This caught Aurora's bloom under
    body text and Daylight's tinted kickers, which led to the corner-lit `aurora-content` plate
    and Moss 006F53 for small accents on white. The movie detector threshold dropped from 150
    to 24 because static holds difference to exactly 0 while a small orbiting satellite scores
    about 90. (2026-10-20)
17. **Nothing ships flat, enforced in one place.** `canvas.shape()` gives every palette fill a
    shaded gradient, a rim and depth, so no archetype can forget it. Shades are lumMod/lumOff
    transforms of the palette colour (as Office theme tints are), so palette QA still sees only
    Brand Hub colours. A test fails the build if any slide shape keeps a plain solid fill.
    Charts, tables and imported template art are post-processed the same way. (2026-10-21)
18. **Transitions by meaning.** Archetypes no longer pick their own transitions. The deck
    planner names each cut and the look styles it; Morph is used only when a forced object
    moves at least 0.3 in, and persistent chrome is ignored. This replaced fades everywhere,
    plus Morph everywhere in Momentum, with a varied and still calm rhythm. (2026-10-21)
19. **Objects Morph carries have no entrance.** The movie export showed PowerPoint hiding a
    carried title during the Morph and replaying its entrance afterwards. The planner strips
    entrance effects from carried objects. (2026-10-21)
20. **Robin-Video rebuilt natively, not embedded.** The social-video kit's language (super
    rings, pine and charcoal, gauges, ring lists, unit charts, source pages, masked rises,
    iris cuts, progress line, chapter eyebrows) is re-implemented as editable shapes and
    PowerPoint effects, so decks and videos from one document read as one campaign.
    (2026-10-21)
21. **The Ring and the type exactly as the Brand Hub sets them.** Marketing found decks drifting
    from the Hub's Ring and fonts (2026-12). The Ring is now one shape with one rule in
    `canvas.ring()`/`canvas.shape()`: flat Cato Green (or the Hub's green gradient), whole, 1:1,
    the official band, no effects, never on a green surface (`canvas.ring_ok`); ring-shaped
    diagram marks are flat and thinner. Echo, out-of-focus, tunnel, super-graphic, bezel,
    construction and terrace treatments were retired with their plates. Type roles map to the
    Hub's Archivo Medium, Inter Bold and Inter Regular. `brand.ring`, `brand.flat` and
    `fonts.brand` prove it on every build, and the Cato Official look (`strict`) adds nothing
    to the Hub at all. (2026-12-11)
