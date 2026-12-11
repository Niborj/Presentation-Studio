# Design and motion library

Built by `./cps library <examples_dir> <out_dir>` from the example decks supplied on
Google Drive ("200,000 Powerpoint Ultimate Bundle"). Each slide is inventoried from its
OOXML (transitions, effects with preset names, triggers, motion paths, media, charts,
tables, density) and rendered by PowerPoint to a thumbnail. Index:
`reference/library/index.json` (project folder); search with
`cps.analyse.library.search(lib, tag=..., motion=..., effect=...)`.

Coverage: 41 decks / 1,002 slides from "(1) Main PowerPoint Templates". The other 13
sub-folders (listed in `reference/examples/DRIVE-MANIFEST.md`) could not be downloaded:
Google Drive refused per-file downloads from the share (quota). Re-run
`reference/examples/download_drive.sh` later, then rebuild the library.

## What the examples do

| Measure | Finding |
|---|---|
| Effects per slide | median 7, 90th percentile 21 |
| Triggers | 99.8% "with previous"/"after previous" - self-playing builds, almost never on click |
| Most used effects (slides) | Fly In 618, Fade 605, Grow/Shrink 218, Wipe 195, Spinner 102, Zoom 89 |
| Transitions | none 693, Push 289, Fade 19 - **no Morph anywhere** |
| Motion paths | 30 slides (mostly cover designs) |
| Embedded media | 14 slides (media play triggers) |
| Words per slide | median 47 (placeholder lorem ipsum) |

## Techniques worth keeping - and how they become Cato

| Technique (example decks) | Why it works | Cato adaptation |
|---|---|---|
| Percentage donut gauges (Statistic and Reports, Business Growth) | A number you can see filling up | `ring_stats`: flat Cato Ring track + arc wheeling to the value, Highlight Green |
| Overlapping circles / Venn (Statistic and Reports) | Shows intersection at a glance | `venn`: thin brand rings, accent disc at the centre, pulse |
| Circular segmented infographics (Circular Infographics Diagram) | Cycles feel continuous | `cycle`: `blockArc` ring segments, wheel entrance per segment |
| Big numerals for steps (Diagram and Process) | Order is obvious | `process`: numbered ring nodes, connectors wipe in flow direction |
| Horizontal timeline with pins (Timeline) | Time reads left to right | `timeline`: axis wipes, milestones pop in, alternating labels > 4 events |
| Staggered auto-builds on entry (most decks) | Reading order without clicks | Default `trigger: auto` with 90-250ms staggers |
| Typographic covers with tracked caps (Cover Designs) | Confident hierarchy | Kicker style (Inter SemiBold caps, +1.6pt) over Archivo headline |
| Push transitions between sections | Sense of progression | Replaced by Morph of the Ring - continuity with meaning |

## Techniques rejected (conflict with the Brand Hub)

- Rainbow multi-hue palettes and colour-per-item -> single accent, green tints.
- 3D cylinders, glossy arrows, bevels, glows -> flat 2D; the 3D ring is retired.
- Fly In from off-screen, Spinner, Swivel, Random Bars -> not "calmly confident".
- Photo-heavy dark overlays with stock imagery -> authentic imagery only, framed by the Ring.
- Lorem-ipsum density (47 words median) -> one idea per slide, executive <= 70 words.

## 2026-10-20 update

The full `Reference Presentations` library (912 decks, 76,137 slides) was studied for
art direction as well as motion - see `reference-study.md` for what was adopted (Morph
flow, depth-of-field plates, glass, bento, globe, device mockups, light sweeps, orbit loops)
and rejected, and `looks.md` for how it reaches every deck.
