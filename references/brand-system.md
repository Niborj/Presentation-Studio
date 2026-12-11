# Cato brand system (presentation edition)

Machine-readable tokens: `assets/brand/tokens.json`. This page explains them, where
each comes from, and how conflicts between sources were resolved.

## Sources and precedence

1. **Cato Brand Hub** (authoritative) - catonetworks.com/company/brand/ (first read as the blog agent page
   2026-10-20; the Ring and Type sections re-read 2026-12-11 for 2.1). Logos, the Ring, colour, type, iconography,
   photography, writing style, product naming, design principles.
2. **Official 2026 PowerPoint template** (`templates/official/Cato Presentation Template 2026.potx`) -
   layout geometry, footer conventions, light/dark modes, icon library, approved
   component artwork (marketechture, platform diagram, world map).
3. **Example library** (`reference/library/`, see `motion-library.md`) - technique inspiration only.
4. Design judgement - only where 1-3 are silent; such tokens are marked `"derived": true`.

Nothing in tokens.json is invented where a source specifies it.

## Colour

| Role | Hex | Source |
|---|---|---|
| Cato Green (primary, ring) | `128461` | Hub primary |
| Highlight Green (accent on dark/green) | `00FFCC` | Hub primary |
| White / Black / Cato Grey | `FFFFFF` / `000000` / `7D7D7D` | Hub primary |
| Green family: Moss, Grass, Forest, Dark Pine | `006F53` `005543` `003E34` `002C28` | Hub green palette |
| Secondary: Coral, Sunflower, Moss (light), Sky, Plum, Fuchsia | `FF3749` `FFC820` `7BCF91` `00D8E0` `561E9B` `BF00CC` | Hub secondary - "support, never compete" |
| Neutrals | `F0F0F0` `C8C8C8` `969696` `646464` `464646` | Hub neutral greys |
| Primary green gradient | `128461` -> `00392F` | Hub gradients |
| Neutral gradient | `474747` -> `000000` | Hub gradients |

**Surfaces** (`surfaces` in tokens) assign roles per background:

- `dark` - Black background (Hub solid background; matches the Hub's own PowerPoint
  preview). Text white, secondary `C8C8C8`, accent Highlight Green, panels Dark Pine,
  lines Dark Grey.
- `green` - primary green gradient, darker end under the text. Hero moments only:
  title, section, statement, quote, closing.
- `light` - White background, Dark Pine text (the template's dark-green text
  convention), Cato Green accent, Pale Grey panels.

Contrast is enforced by QA (WCAG 4.5:1 body, 3:1 large text). Highlight Green is never
used for text on white (1.2:1) - on light surfaces the accent is Cato Green (4.6:1).

**Data colour rule**: one highlighted series/category in the surface accent, everything
else quiet (grey or green tints). Coral = risk, Sunflower = warning - only when that is
the meaning.

## Typography

| Use | Face | Size (pt) |
|---|---|---|
| Hero / title | Archivo Medium | 46 (66 keynote), min 34 |
| Statement | Archivo Medium | 60 (68 keynote), min 40 |
| Slide headline | Archivo Medium | 34, min 26, max 2 lines, sentence case, no full stop |
| Big numbers | Archivo Medium (Light for section numbers) | 66-160 |
| Subhead / labels | Inter Bold (Inter Medium for list titles) | 15-24 |
| Body | Inter | 16 (min 12) |
| Kicker | Inter Bold, caps, +1.6pt tracking | 11-12 |
| Source line | Inter | 9 |

The Hub (#type) names two families and four weights each: **Archivo** Light, Regular, Medium, Bold for headlines and
**Inter** Light, Regular, Medium, Bold for body copy, and sets the hierarchy in use: "Archivo Medium for the primary
message, Inter Bold for supporting hierarchy, and Inter Regular for readable body copy". No SemiBold and no italic is
listed, so 2.1 removed both: the old `headline_semibold` role is Archivo Medium and `body_semibold` is Inter Bold, bullets
are set in Inter (not Arial), and imported decks have Poppins, Calibri, Arial and the SemiBold faces mapped to the Hub
faces (`media.FONT_MAP`). Every role in tokens.json resolves to a Hub face, and QA `fonts.brand` fails a deck that
names any other face anywhere - slides, layouts, masters, charts, bullets - or sets a run in italic.

The Cato Official look goes one step further and uses only the three styles of the Hub's hierarchy: every headline
role is Archivo Medium, every emphasis role Inter Bold, every body role Inter Regular (`core.STRICT_ROLES`).

Fonts ship in `assets/fonts` (SIL OFL) and must be installed on presenting machines (see
`powerpoint-compatibility.md`).

Text fitting uses the real font files with PowerPoint-calibrated metrics
(line pitch 1.2 x size x spacing; per-face width factors) - so layout decisions match
what PowerPoint renders. Calibration data: `tests/fixtures/textfit_calibration.json`.

## The Ring

The Hub (#ring) calls the Ring the brand's foundational element: a family of four forms - the solid disc, the
foundational open ring, the double ring (inner = the customer's network, outer = Cato's protection) and multiple
concentric rings (core pillars) - "most recognizable in Cato Green" and "used consistently in this color", with a green
gradient application. It frames imagery ("frame and silhouette"), may be cropped to reveal and build depth as long as its
silhouette stays clearly recognisable, and the dimensional 3D treatments (front-lit, angled, tilted) are being retired:
"the Ring should feel simple, confident, and unmistakably Cato."

Marketing found the studio had drifted from this, so 2.1 makes it a rule of the canvas rather than of each layout.
Every ring shape is one of two things (`compose/canvas.py`, `is_brand_ring`):

**The Cato Ring** - any ring with role `ring` or `backdrop`, a name that says it is the Ring (`!!Ring Hero`, `Ring
Echo`), or a double or concentric form. The Hub decides everything about it, whatever the layout asked for:

- One of the four forms in its official proportion: foundational band 21.94% of the diameter (`Cato-Ring-2026.svg`;
  the Hub's own images measure 21%); double 6.85% bands with a 7.26% gap; concentric 4.05% bands with 4.45% gaps
  (the Hub's images measure the same); the disc. Always 1:1.
- Cato Green `128461`, flat - or the Hub's green gradient `128461` to `00392F` where a look's hero Ring takes the
  gradient application - or a photograph framed in it. Opaque. No outline, glow, shadow, soft edge, bevel, rim light
  or perspective, and never laid in an isometric plane.
- Whole: nothing is drawn around or over it (no echo rings, halos, tracks, bezels, terraces or construction lines),
  nothing hides part of it, and when it is cropped by the frame its centre stays on the slide.
- Only on a surface it stands out from: Black, Dark Pine, the neutral gradient or White (2.4:1 or more). On Cato Green,
  Moss, Grass or the green gradient it would vanish, so green slides go without it (`canvas.ring_ok`).

**A diagram mark** - every other ring (a progress track, a status dot, a gauge, a node). It keeps its diagram's colour
but is flat, has no effects and is never wider than 12% of its diameter, so it cannot be mistaken for the Ring.
Ring segments (`blockArc`: gauges, cycles, progress arcs) are marks too.

No generated plate draws the Ring any more: the out-of-focus rings (`bokeh-*`), the ring tunnel and the stacked contour
rings were removed, and the ambient and tone-on-tone super-graphic rings are gone from every look. QA `brand.ring`
checks every ring on every slide against these rules and fails the deck on any miss. `!!Ring Hero` is still the
persistent object that Morph carries between slides (see `animation-rules.md`).

## Logo

Official SVG (PNG fallback) from the Hub kit in `assets/logos`. Colour or black on
light, white on dark/green/imagery. Footer logo 0.62in wide bottom-left; hero logo 1.15in
top-left on title and closing. Never redrawn, recoloured, rotated or separated.

## Grid and footer

16:9, 13.333 x 7.5in. Margins 0.6in; headline top 0.62in (0.86in under a kicker);
content area 2.2-6.45in; source line 6.56in; footer band from 6.86in (logo,
"(c)2026 Cato Networks, Inc. Confidential and proprietary.", slide number). 12 columns,
0.25in gutters. Spacing scale 0.08 / 0.125 / 0.25 / 0.375 / 0.5 / 0.75 / 1.0in.

## Iconography

86 official outline icons extracted from the template's asset slides
(`assets/icons/index.json`, light and dark variants), recoloured to the Hub palette
per surface. Use outline icons for vocabulary; a solid treatment only for the one idea
that must dominate. Icons are conceptual - never evidence of a specific feature
(Hub guidance). `cps.compose.icons.find("ZTNA")` maps concepts to icons.

The template's icons come in three colour families: white outline, mint two-tone, and threat red for the firewall
and sandbox icons. Mixed in one row they read as three icon sets, so a deck draws every icon in one ink for its
surface (mint on dark, Cato Green on white, white on a green tile) and fills each icon's cover shapes with the
colour of the card under it. `meta.icons: official` in a deck spec keeps the template's own colours.

## Photography

Authentic, purposeful, selective focus, perspective, abstract movement - never staged
stock. The Hub's sample images are 612x408 web previews: fine as references, too small
for full-bleed slides (QA flags anything under 110 dpi). Supply licensed high-resolution
images for `image_ring` and `demo`.

## Voice and naming

Clear, not complicated - calmly confident - smart and decisive - human. QA flags hype
("revolutionary", "best-in-class") and fear ("catastrophic") vocabulary, exclamation
marks in headlines, and Hub-incorrect product names (e.g. "Cato SASE Cloud Platform" ->
"Cato SASE Platform"; "Cato XDR Network Stories" -> "Cato Network Stories for XDR").
Validate product names with Product Marketing before customer-facing use.

## Conflicts and resolutions

| # | Template 2026 says | Brand Hub says | Resolution |
|---|---|---|---|
| 1 | Poppins Medium / Poppins Light | Archivo (headlines) + Inter (body) | Hub wins. Theme fonts rewritten; reused template slides remapped to Archivo/Inter. |
| 2 | 3D dimensional green rings on title, divider, closing | 3D treatment retired; flat 2D ring | Hub wins. All 3D ring art removed from masters; flat native rings composed per slide. |
| 3 | Palette 158864 / 38DAA8 mint / FFC857 / 9955BA / FF715B / 55CBF2, dark 182D29 | Cato Green 128461, Highlight 00FFCC, secondary set above | Hub wins. Theme colours replaced; imported template artwork recoloured by mapping table (`media.COLOR_MAP`, `icons.RECOLOR`). |
| 4 | Dark mode = deep green 152A26 with glow image | Solid backgrounds: Cato Green, Moss, Grass, Black; green and neutral gradients | Dark content slides use Black (also the Hub's PowerPoint preview); hero slides use the primary green gradient. Template glow picture removed. |
| 5 | Inset rounded "frame" panel on every slide | Hub preview slides are full-bleed | Full-bleed adopted (Hub is newer and authoritative); frame removed from masters. |
| 6 | Small "CATO" footer mark + dotted arrow device | Hub preview: logo bottom-left, confidentiality line, number bottom-right | Hub footer adopted; template footer geometry kept (band below 6.86in). |
| 7 | Template icon SVGs use Office theme classes | - | Classes stripped so icons keep Hub colours on every master (they rendered invisible on Black otherwise). |
| 8 | Template sensitivity label (MSIP) in document properties | - | Preserved - every generated deck inherits Cato's classification label. |
| 9 | - | Two colours are both named "Moss" (green 006F53, secondary 7BCF91) | Secondary one is token `moss_light` to keep names unique; hex values unchanged. |
| 10 | Raster glow pictures and 3D-lit rings baked into layouts | Imagery "inspired by movement, connectivity, light, data and technology", flat Ring as focal point, frame or backdrop | Template glow art stays retired. Looks add light as native, editable effects in Hub greens only (radial blooms, vignettes, glass, a glow on one emphasised object). 2.1: the plates of out-of-focus rings were removed - light never touches the Ring itself. `references/looks.md` |
| 11 | Title, divider and closing on green | Hub previews use Black and the green gradient as solid backgrounds; the Ring is Cato Green | 2.1: a Cato Green Ring cannot stand on green, so every title and closing that carries the Ring is on Black (or white, or Dark Pine and the neutral gradient in the looks built on them); section dividers stay on the green gradient and go without the Ring. A spec `surface:` overrides. |
| 12 | - | Small text contrast on tinted white | On light surfaces accent labels under 18.5pt use Moss `006F53` (AA over the daylight plate); `light.text_muted` is `646464`. |
| 13 | Flat fills throughout (panels, pills, chips) | "Light" in the imagery direction; gradients are Hub-sanctioned | Every fill is a shaded tint of its own palette colour with a rim and soft depth (lumMod/lumOff, so the palette is unchanged); no bevels or 3D. |
| 14 | Dark slides on deep green only | Dark Pine `002C28` is a Hub green; the Hub's solid backgrounds are Cato Green, Moss, Grass and Black; the neutral gradient 474747 to 000000 is a Hub gradient | Surfaces `pine` and `charcoal` added (as Robin-Video uses them); muted text on charcoal is Light Grey for contrast. The 2026-12-11 re-read found Dark Pine listed as a colour but not as a solid background: the expressive looks keep it, Cato Official does not use it. |
| 15 | - | The Ring is a focal point, frame or backdrop, never distorted; 3D treatments retired | 2.1 removed what the 1.5 looks had added around the Ring: Horizon's ground no longer hides half of it (it has risen whole above the horizon), Contour's lines are irregular terrain contours instead of circles around it, Graphite's rim light and bezel and Schematic's construction drawing no longer surround it, Relief's terraces are gone. Brief and Schematic set heroes on white (Daylight's precedent, conflict 11). |
| 16 | Studio looks interpret the brand (light, glass, glow, depth, plates) | "Simple, confident, and unmistakably Cato" | The fourteen expressive looks stay for decks that want them, inside the Ring and type rules above. The **Cato Official** look (`--look official`) follows the Hub with nothing added: Black, White and the green gradient, the flat Cato Ring, the three type styles, flat palette colour, plain layouts and fades. QA `brand.flat` proves every shape is flat Hub colour. |
| 17 | Template theme bullets in Arial; "SemiBold" weights in the studio's type roles | Archivo and Inter, Light/Regular/Medium/Bold | 2.1: Inter bullets, SemiBold roles moved to Medium (Archivo) and Bold (Inter), QA `fonts.brand` fails anything else. |
