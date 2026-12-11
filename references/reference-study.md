# Reference study: what 912 decks taught the studio

The `Reference Presentations` folder (four Drive exports) holds 912 readable decks and
76,137 slides: commercial template bundles, premium templates, Cato material and the 2026
template. It was studied twice.

- **Scan.** `python -m cps.analyse.style_inventory` streams every deck as a zip and runs regex over the slide XML; nothing is executed or uploaded. It counts depth and light signals, transitions, effects, Morph, motion paths, full-bleed pictures and dark slides per deck. Output: `reference/library2/style_scan.json` (project folder, not shipped).
- **Look.** `python -m cps.analyse.study` takes 73 decks: the most stylised ones by score, plus a spread across bundles.
  - It renders 20 evenly spaced slides of each through PowerPoint into a contact sheet.
  - For the Morph-flow decks it also exports the first ten slides as a movie, to see how the motion behaves.

Outputs live in `reference/library2/study/` in the project folder, not in the skill.
Proprietary material stays local, and nothing from the library is copied into generated decks.

## What the numbers say

Depth and light signals, by share of decks using each at least once:

| signal | decks | reading |
|---|---|---|
| transparency (alpha) | 89% | layering is universal; almost nothing premium is fully opaque |
| linear gradients | 72% | the default way to add light |
| outer shadows | 69% | elevation, mostly soft and large-radius in the good decks |
| radial gradients | 53% | light blooms and vignettes, the "lit from within" feel |
| reflection | 31% | almost always in the dated decks, so rejected |
| artistic effects (blur etc.) | 17% | photos pushed out of focus behind text |
| soft edges | 12% | out-of-focus shapes |
| 3D bevel / scene | 10-11% | dated, and off-brand (the Hub retired the 3D Ring) |
| glow | 6% | rare; it works when it is the one accent on a dark canvas |
| duotone | 6% | brand-tinted photography |

Motion:

- Fade is the most common transition by far (10,657 slides), ahead of Pull, Push, Pan and Fly Through.
- Prism, Switch, Blinds, Flip and Conveyor are common in bundles, and they are exactly what makes those decks feel like templates.
- Entrances are dominated by Fade (208k), Fade Zoom (136k) and Wipe (120k).
- Only 9 decks use Morph (544 slides), but those 9 are the most cinematic in the library.
  - In *Malika*, 460 of 474 slides use Morph.
  - In *Multipurpose Dark/Light*, all 18 slides do.
  - Both put Morph on every transition and use almost no object animation: persistent background shapes simply glide.
- 84 decks use custom motion paths (1,060 paths).

## Techniques we adopted (and where they live)

| reference technique | how the studio does it natively | where |
|---|---|---|
| Morph on every transition; background shapes glide (Malika, Multipurpose) | Morph flow: a persistent `!!Ambient Bloom` changes position on every slide, and every plain transition becomes Morph (the ambient ring was retired in 2.1) | look `momentum`, `deck.finalize` |
| Soft radial light behind content | radial-gradient bloom ellipse fading to 0 alpha by 68% (no visible edge) | `looks.atmosphere`, `fx.radial` |
| Vignette | radial vignette rectangle (the film grain that came with it was removed in 1.26: no texture over slides) | all dark looks |
| Out-of-focus shapes for depth of field | was: pre-blurred ring plates at four depths. Retired in 2.1: the Brand Hub keeps the Ring sharp and whole; depth now comes from the light fields (`aurora-hero`) | `brand/plates.py` |
| Glass cards over imagery (Travient, i9) | glass material (gradient body, gradient rim, soft elevation) and a photo glass card | `fx.glass`, `photo_split` |
| Giant watermark numerals | an editorial folio. Full-size watermarks behind content read as clutter in our renders, so only section numbers stay huge | look `editorial` |
| Featured tier raised above the rest | recommended option raised, lit from inside, with a pill | `options` |
| Bento / mixed tiles | 2-6 tile bento grid, one feature tile with brand light and a ring | `bento` |
| World maps with glowing nodes | dotted-globe plate, native glowing PoPs with looping radar ripples, routes that draw in | `globe`, Signal title |
| Particle networks, line fields | `particles`, `flow-lines` plates; the streams converge on the Ring | Signal, Aurora |
| Ring tunnels / portals (keynote openers) | was: a ring tunnel plate. Retired in 2.1 (the Hub does not repeat the Ring as a pattern); the Momentum opener zooms into a field of light and the Ring comes out of it | Momentum title |
| Device mockups for product screens | native laptop / phone / browser built from shapes, with screen glare and the Hub neutral gradient | `device` |
| Pagination dots (Travient) | section progress dots, top right | content slides in sectioned decks |
| Camera push-in (zoom decks) | two slides; Morph scales the focus tile to fill the frame while the others rush out of shot | `zoom_focus` |
| Light sweeps across headlines | soft streak travelling on a motion path, starting and ending off-canvas | Momentum (title, statement, big number) |
| Orbiting satellites / loops | satellite on a closed Bezier motion path (loops), dotted orbit spinning slowly | `orbit` |
| One neon accent on a dark canvas | Highlight Green 00FFCC as the only bright colour; glow reserved for one emphasised object | `canvas.panel`, `canvas.ring` |

## Techniques we rejected

- **3D bevels, reflections, extrusions.** Dated, and the Brand Hub retired the 3D Ring.
- **Prism, Switch, Flip, Conveyor, Blinds, Random Bars, Spinner, Grow & Turn.** Gimmicky. The studio's vocabulary is fade, reveal, push/pan, split, circle (an iris that echoes the Ring), zoom, fly through and Morph.
- **Stock photography and generated people.** Photos come from the user or not at all; a brand light field stands in.
- **Rainbow palettes.** Brand Hub greens with one highlight; secondary colours only for data.
- **Icon fonts and emoji.** The official icon set only.
- **Animation on everything.** The reference decks with the most effects look the cheapest. The studio keeps motion purposeful (`references/animation-rules.md`) and lets ambient loops carry the energy.

## Verified in PowerPoint

Each native effect was rendered through PowerPoint for Mac before it was adopted.

- **Work as expected:** gradient text, glow, the glass panel, lift shadows.
- **Radial bloom:** needs its stops to reach 0 alpha by about 68%, or the ellipse edge shows.
- **Soft edge on thin donuts:** nearly erases them, so the out-of-focus rings are plates.

Transitions were checked by read-back and movie export:

- **Read back exactly:** circle, split, reveal (smooth and through black), fly through, pan, push and fade through black.
- **Zoom:** `<p:zoom/>` reads back as "box out" (PowerPoint for Mac's name for the classic zoom).

Ambient loops were checked in the exported movie:

- **Orbit satellite:** loops the track.
- **PoP ripples:** pulse.
- **90-second orbit spin:** holds a movie-exported slide for one cycle. In a live show the presenter advances whenever they like.
