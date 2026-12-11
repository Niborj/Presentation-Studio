# Visual design rules

The archetypes implement these rules in code; read this when judging renders, writing
copy lengths, or extending the library.

## Principles (Brand Hub "Reveal. Connect. Resolve.")

1. **Reveal what matters** - one primary idea per slide; hierarchy by scale and contrast,
   not by boxes. If everything is emphasised nothing is.
2. **Connect ideas** - show relationships with proximity, alignment, pathways (connectors,
   rings, flows) and framing. Visuals add meaning, never decoration.
3. **Resolve with clarity** - grid, alignment and containment guide to one takeaway.

## Grid

- 0.6in margins; headline top-left at 0.62in; content 2.2-6.45in; source line 6.56in;
  footer band below 6.86in is reserved (logo, confidentiality, number).
- Align to columns; equal gutters (0.25 / 0.45 / 0.55in by density); left-align text.
- Rings may bleed off-canvas (crop with intent), never over the footer logo.

## Type

- Headline 34pt Archivo Medium (26 minimum), max 2 lines. Hero 46-66pt. Statements 60-68pt.
- Body Inter 15-18pt; never below 12pt (10.5 for dense labels; 9 for source lines).
- Line spacing: headlines 0.95, body 1.15-1.25. Kickers caps, tracked, accent colour.
- Text is fitted with real font metrics calibrated to PowerPoint; fix overflow by
  cutting words, not by shrinking type below the floor.
- No lonely last word (1.25.0). A wrapped headline sets as even lines, and a short text (up to
  four lines) that would end on one word is narrowed to its balanced width. The box narrows; the
  text gets no hard breaks. Columns, bullets and tracked capitals keep their box. Text boxes
  carry no fill, so a narrower box changes nothing visible; an archetype that places something
  from the returned box's width or edge passes `balance=False` to `canvas.text`.

## Surfaces and colour

- Dark (Black) is the default canvas; green gradient for hero moments; light for
  strategy/training or when the customer's room is bright.
- Accent colour on 1-3 words or the single highlighted data point. Never colour whole paragraphs.
- Panels take the look's material (`references/looks.md`): glass on black (Obsidian, Aurora,
  Momentum), outline (Signal), lifted white cards (Daylight), flat (Editorial), metal (Graphite), drafted
  (Schematic), raised and pressed out of the surface (Relief). Radius 0.12in.
- Exactly one emphasised surface per slide may glow or be lit from inside (the feature
  tile, the recommended option, the answer panel); text on it is white.

## Nothing flat

Every filled shape carries light and depth, in every look:
- panels, chips, pills, tags, discs and rings;
- chart bars, doughnut segments and table headers;
- imported template artwork;
- progress lines and light points.

`canvas.shape()` applies the material automatically to any palette fill:

- **Shade.**
  - Light colours brighten toward the top (dark text stays legible).
  - Mid and dark colours deepen toward the bottom (white text never loses contrast).
  - Shades are lumMod/lumOff tints of the palette colour itself, so palette QA still passes.
- **Rim.** A hairline that catches light on the top edge and fades down the sides.
- **Depth.** A soft shadow scaled to the object on light surfaces. On dark surfaces the accent object glows instead.
- **Rings.** The Hub's green-gradient application, lit from the top left: a flat 2D Ring with light, never a bevel.

Text boxes without a fill stay transparent: type is never boxed for decoration. `flat=True` exists only for technical shapes such as scrims, never for content.

## Diagrams are alive: curves, neon, constant motion

Every technical diagram, drawing and design is drawn in light (`references/living-diagrams.md`):
- **Curves**: links are Bézier freeforms - S-curve fans, bowed spokes turning one way, hop arcs,
  filleted elbows, smooth paths through points, orbits and great-circle routes. Straight only where
  straight carries meaning (sequence messages, axes, aligned boxes).
- **Neon**: on dark, a lit link is a pale-hot core inside a glow of its own colour; lit nodes carry a
  halo. Light means Cato (Highlight Green) or risk (Risk red); what is not Cato stays unlit.
- **Constant motion**: packets of light run every lit path, halos breathe, orbits and radar sweeps
  turn, comets circle loops, scan beams read the layers - for as long as the slide is up.
- In static renders the light sits mid-flight, so a PDF handout still shows a network that moves.

## Depth, light and texture (the looks)

- **Depth of field**: out-of-focus rings at four depths (generated plates) behind hero
  moments; sharp native objects in front. Never put a blurred ring inside the hero Ring's hole.
- **Light**: a radial bloom per content slide in a corner (moves slide to slide), light
  fields on hero moments, a vignette to seat the frame; Highlight Green is the one neon.
- **Materials**: glass (gradient body, gradient hairline rim, soft elevation), lift (soft
  Dark Pine shadow on white), outline (brand hairline + faint glow); gradient Ring with glow
  on dark, lifted gradient Ring on white. Relief: the part *is* the surface, edged only by a dark shadow
  down-right and a light one up-left (`canvas.raised`), or sunk under an inner shadow (`canvas.pressed`) - it
  needs a solid surface below white (Dark Pine, Pale Grey), keeps 0.3in of clear surface around each raised
  part for its shadows, and lights only the one part that matters.
- **Gradient type**: hero numbers and large accent words only (28pt+); green surfaces run
  white to Highlight so letters stay bright to the baseline.
- **Texture**: none. No grain, noise or film texture is ever laid over a slide or a picture (removed in 1.26); depth comes from light, gradients and materials.
- **Ring super-graphics** (Pulse, from Robin-Video): two nested tone-on-tone bands bleeding off
  the frame, away from the headline; tone by surface (pine: Cato Green 42%, charcoal: Dark Grey
  75%, green: Forest 55%).

## Composition patterns used by the archetypes

- **Hero**: big type left, ring right (cropped), lots of air.
- **Columns** - hairline dividers (Editorial, stat row, capability grid) or material cards
  (pillars in looks that use panels). Not both on one slide.
- **Bento** - one feature tile plus 1-5 supporting tiles; icons top-left, words at the foot.
- **Raised option** - the recommended card lifted 0.28in and lit; the rest stay quiet.
- **Device and photo** - real screenshots on native mockups; photography under a glass card.
- **Rows with rules** for lists of claims (executive summary).
- **One emphasised panel** to mark the answer (comparison right side, case-study outcome, roadmap current phase).
- **Native diagrams**: ring nodes, block-arc segments, layered bars with chips, curved neon links with
  light travelling them (never a flat box-and-arrow drawing).
- **Freeform pieces** (1.8, `compose/glyphs.py`; `references/infographic-study.md`): 89% of the bundles' designs
  are drawn from freeform paths, and premium infographics live there - iris and swirl blades, petals, funnel
  tiers, elbow arrows, iso plates, roads, pins. Draw them from parameters with `Pen` and `glyph()`, never paste art.
- **Real geography** (`map`, `compose/geo.py`): countries, regions and cities where they really are; never the
  abstract globe's positions for a real place.

## The infographic craft (1.8)

What the 3,818 bundle designs agree on, and the studio now does by default:

- **Two-stop gradients of one hue**: stops at most ~20 degrees of hue apart and 10-15% apart in lightness, at 90 or
  45 degrees. The shading `canvas.shape()` and `glyph()` apply is exactly this.
- **Fade to nothing**: lines, beams, glows and areas end at 0% alpha instead of stopping (5,134 such stops in the
  bundles) - converge beams, cropped map land, fade-to-floor chart fills.
- **Cuts in the surface colour**: neighbouring pieces are separated by a 2.5-3pt stroke in the background
  colour (`glyph(cut=)`, `glyphs.cut_color` keeps it on palette over gradients), so interlocking pieces read as
  clean cuts and follow the deck between light and dark.
- **Small, tinted shadows**: blur ~13pt, distance 4-7pt, ~30% - and in the piece's own hue on dark.
- **A ramp, not a rainbow**: several items step down one green ramp (`glyphs.ramp`) with one item lit; never a
  hue per item.
- **Direct labels**: values sit on their marks; legends, chart titles and gridlines only when nothing else works.
- **Never four curled arms**: rotationally symmetric hooked or curled four-armed figures can read as a swastika;
  swirls and spirals fall back to another layout at four items, and any new radial glyph follows the rule.

## Fill the frame (1.11)

- A composition is sized to its content and set on the content area's optical centre: a short list, a row of stats
  or a quote never hangs from the headline with the bottom third of the slide empty.
- Empty space is composed, not left: when a list has nothing beside it, the Ring runs as a tone-on-tone super-graphic
  off the edge; a chapter divider stands its number in outline at display size. Both are texture - the number is also
  set in the eyebrow, and nothing readable depends on them.
- The old way and the new are framed alike: the legacy side is a ghosted (dashed, unlit) card, the Cato side the lit
  one, so the comparison is visible before a word is read.
- Paper layers (`statement` `paper`) are cut from the slide's own background, so they are invisible at rest except for
  their shadows; the words always sit on top of them.

## Avoid (AI-slop tells)

- Repeating card grids slide after slide; rounded rectangles everywhere; icon grids as filler.
- Flat diagrams: straight grey connectors between static boxes, links that never carry anything,
  a diagram that stops moving once it has built.
- Bevels, reflections, 3D rings or extrusions (retired by the Hub), drop shadows on text,
  hard dark drop shadows, decorative stripes and underline bars under titles.
- Light without intent: a glow that does not mean Cato, risk or the one emphasised surface, a bloom
  bright enough to fight the text, gradient blobs as filler, light on text. Atmosphere stays at the edges and corners; QA composites
  the plate pixels under every text box to prove contrast.
- Centered body copy; bullets for everything; a topic word as headline.
- More than one accent colour competing; rainbow data; secondary colours as decoration.
- Shrinking text to make it fit; content glued to edges; empty lower thirds on content slides.

## What QA checks (and what it cannot)

Checked: overflow (font metrics + PowerPoint measurement), broken words, minimum sizes,
safe area and footer collisions, unintended overlaps, contrast, density, palette,
repetition, variety, balance (content centre and empty lower third), image resolution,
blank renders.

Not checked - you must judge from the renders: whether the headline is the right
takeaway, visual rhythm across the deck, whether the archetype fits the idea, whether a
diagram is truthful, and whether the motion helps.

## Frosted glass (1.16)

A glass panel is only glass if something shows through it. On dark surfaces `canvas.panel` (material `glass`) now
places a frosted view of the slide's atmosphere under the tint: `frost.backdrop(c)` composes the surface, the look's
plates (by their own alpha), the bloom and any shape marked `meta["orb"] = (hex, stops)`, blurs it (0.3in), and
`frost.wrap(c, el, adj)` groups the panel's crop with its glass. Rules:

- Glass needs light behind it. On black, give the slide a bloom or an orb, or the pane reads as a grey box (the
  look's bloom already does this on content slides).
- Anything that should show through glass must be a backdrop plate, the bloom or an orb shape; ordinary content
  shapes (rings, diagrams) are not frosted.
- A panel that carries its own text (`text_xml`) is not grouped, so the words stay readable by QA.
