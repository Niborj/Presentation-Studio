# Visual audit - official template, Brand Hub and assets

## Official template (`Cato Presentation Template 2026.potx`, 34 MB)

- 16:9 (13.333 x 7.5in); 2 masters: Light (24 layouts) and Dark (24 layouts); 72 example
  slides in four sections (Light templates, Light assets, Dark templates, Dark assets).
- Theme "Custom 3": dk1 182D29, lt1 F6F6F7, lt2 158864, accents 38DAA8 (mint), FFC857,
  9955BA, FF715B, 55CBF2, 8FCBB9. Fonts Poppins Medium / Poppins Light.
- Every slide sits on an inset rounded "frame" panel (0.14in inset) with a soft shadow;
  dark layouts add a large 8k glow picture and a deep-green background (152A26).
- Hero layouts (Opening, Divider, Thank you) use **3D dimensional ring renders** (4-5k px PNG).
- Footer: small "CATO" mark bottom-left, dotted arrow + slide number bottom-right.
- No transitions or animations anywhere in the template.
- MSIP sensitivity label in document properties.

### Layouts (both masters)

Opening Slide; Agenda (5 numbered pins on a vertical line); Title+body 1/2; Title+bullets;
Map (world map of PoP dots with pins); Title+body+pic (two variants); Title; Text+Table
(green and sunflower header styles); Title+text; Title+sub; Divider; 6 subjects; 12
companies/logos (two styles); 3 subjects (plain, colour-coded, competitors); Text+chart;
Text+graph; Comparison; Thank you; Title Only.

### Asset slides (approved components)

Template assets (cards, colour chips, numbered timeline pins); Platform icons (17);
Network icons and Security icons (28); Product features (CASB, XDR, LAN NGFW, IoT/OT
illustrations); **Marketechture** (Cato SASE Cloud diagram: PoPs, Socket, Client, SPACE,
backbone, XDR, CMA); **Platform** (SSE 360 ring diagram); Rings (3D ring renders).

### What the skill keeps, adapts, retires

| Element | Status |
|---|---|
| Package, slide size, notes/handout masters, sensitivity label | kept |
| Light/Dark masters, layout names and title geometry | kept (re-themed) |
| 86 icons from the icon slides | kept, recoloured to Hub palette, theme classes stripped |
| Marketechture, Platform diagram, World map, Product features | reusable via `template_slide` (re-themed, grouped, scaled) |
| Agenda pins, numbered steps, table header styles | re-expressed in `agenda`, `process`, `table` archetypes |
| Poppins, template palette | replaced by Archivo/Inter and Hub palette |
| 3D rings, glow pictures, inset frame | retired (Hub) |

## Brand Hub (authoritative, 2026-10-20)

Platform (aspiration, positioning, promise "Effortless command over networking and
security", pillars Visibility/Context/Control, narrative, pitch, boilerplates); logos
(colour/black/white SVG+PNG kit); the flat Ring family (solid disc, foundational, double,
concentric; ring as image frame; 3D retired); colour (primary, green, secondary, neutral,
solid and gradient backgrounds); type (Archivo + Inter with hierarchy); iconography
(outline default, solid for emphasis, isometric for systems); photography (focus,
perspective, movement); templates; writing style; product terminology; design
principles (Reveal, Connect, Resolve; Ring with restraint).

## Asset inventory (in this skill)

| Asset | Location | Notes |
|---|---|---|
| Design tokens | `assets/brand/tokens.json` | colours, surfaces, type, grid, ring geometry, logo, motion |
| Logos | `assets/logos/` | official colour/white/black, SVG + PNG |
| Ring | `assets/rings/Cato-Ring-2026.svg/.png` | official flat ring; proportions in tokens |
| Fonts | `assets/fonts/archivo`, `assets/fonts/inter` | static TTFs + OFL licences |
| Icons | `assets/icons/{light,dark}/`, `index.json` | 86 official icons; recoloured cache in `assets/icons/brand/` |
| Base template | `templates/base/cato-base.pptx` | rebuilt by `./cps base` |
| Official template | `templates/official/` | source of truth for layouts and component artwork |
| Archetype previews | `templates/archetypes/*.png` | rendered by PowerPoint from the gallery |
| Brand Hub imagery | project `reference/brand-hub/assets/` | web previews (612x408): reference only, too small for slides |

## Proposed (and implemented) design system

Tokens -> surfaces (dark, green, light) -> components (ring family, panels, chips,
connectors, icon nodes, gauges, kicker/headline/source frame) -> 30 archetypes -> modes
(theme + motion intensity + trigger). See `brand-system.md`, `visual-design-rules.md`,
`archetypes.md`, `animation-rules.md`.
