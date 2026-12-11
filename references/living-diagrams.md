# Living diagrams

Every technical diagram, drawing and design the studio produces is drawn in light, with
lines shaped by what they mean, and never stands still. A diagram is a picture of something that moves (traffic,
decisions, data, time), so a flat box-and-arrow drawing undersells it. The kit is
`scripts/cps/compose/living.py`; every diagram archetype uses it, and anything new must too.

## The three rules

1. **The line fits the relationship.** Not every line curves: a diagram mixes straight, diagonal,
   elbowed, curved and elliptical lines, each chosen by what it shows. Every link is one editable freeform
   (right-click > Edit Points; straight runs are true straight segments) that a motion path can follow
   exactly, and its manifest meta records its shape (`straight`, `diagonal`, `elbow`, `curve`, `arc`, `ellipse`).
   - **Straight** for a sequence and for parts that line up: process steps hand on to the next step, sequence
     messages, timeline and roadmap axes, matrix axes, links between boxes in one row or column. (The horizon
     timeline is the one curved axis: time stands on the edge of a planet, so its axis is that edge, an arc.)
   - **Straight diagonals** for anything radiating from a centre: hub-and-spoke spokes, the converged products
     running into the platform (`before_after`), a topology link with `route: diagonal`.
   - **Elbows** (filleted, like circuit traces) for architectures on a grid: a topology link between boxes that
     share no row or column turns one corner by default.
   - **S-curves** where a fan of sources merges into one core and splits out again (`flow`), and on a topology link
     with `route: curve`.
   - **Arcs and ellipses** for loops, orbits and cycles: comets on `cycle`, `venn`, `orbit`, gauge fills, the
     orbits behind a hub, great-circle routes on `globe`.
   - **Loose bows** only where the mess is the point: the point-to-point tangle of `before_after` mixes bows
     with straight cross-wires, so no two links agree. And one smooth curve for the title's attack path.
   - A slide with several kinds of relationship shows several kinds of line: the hub's straight spokes turn
     inside elliptical orbits, the process runs straight under its breathing halos.
2. **Neon on dark.** A lit link is a light tube: a pale-hot core of its colour (lumMod/lumOff
   tint, so palette QA still passes) inside a glow of the same colour. Lit nodes get a halo of
   light just outside them. Cato parts and their paths are lit in Highlight Green; a risk path
   burns Risk red; neutral parts (what is not Cato) stay unlit, so the light still *means* Cato.
   On white (Daylight) the stroke keeps its colour with a soft bloom instead.
3. **Constant motion.** Once a part is drawn it stays alive for as long as the slide is up:
   - **Packets** of light run every lit path, fading up as they leave and out as they arrive,
     resting between runs. They follow the curve exactly (the motion path is the link's own Bézier).
     Two-way links (`both: true`) carry light both ways.
   - **Relays**: on a `process`, one light walks the whole chain hop by hop once every step is there.
   - **Halos breathe** (a slow Flash Bulb: dim, swell 4%, return) around hero nodes, Cato lanes, the
     highlighted step, layer or quadrant, and the protection Ring.
   - **Orbits turn** (dotted rings of light, counter-rotating), **radar sweeps** circle hubs,
     **comets** with a short tail circle loops, and **scan beams** sweep each architecture layer.

## Where each archetype gets its life

| archetype | lines | neon | constant motion |
|---|---|---|---|
| `process` | straight hand-offs between steps | connectors, node halos | relay light walks the chain; halos breathe |
| `cycle` | ring band | segments glow | comet circles the band; inner orbit turns |
| `layers` | - | highlighted layer halo | a scan beam sweeps every layer (under its chips) |
| `hub_spoke` | straight radial spokes inside elliptical orbits | spokes, node halos, orbits | traffic in and out on every spoke; radar sweep; two orbits turn; ripple |
| `flow` | S-curve fans in and out | fans, core halo | streams into and out of the core |
| `matrix` | - | axes, highlighted quadrant halo | light runs up both axes |
| `ring_stats` | value arc | arcs glow, lit tip | light runs to each value; the tip breathes |
| `venn` | elliptical orbit | set rings glow, core halo | comet circles the domains |
| `timeline`, `roadmap` | - | lit axis / track | light runs the axis under the events |
| `topology` | straight when aligned, filleted elbows otherwise; `route: diagonal` or `curve` on request | Cato and risk links, hero node halos | traffic on every lit link (both ways on `both`) |
| `sequence` | - | Cato and blocked messages, Cato lane halos | light descends every Cato lifeline |
| `orbit` | track | node halos | comet with tail on the track; radar; outer orbit turns; three comet arcs turn round the hub at mismatched paces (1.14) |
| `orbit` `iso` | the lit arc of an isometric orbit; dotted trajectories to the satellites | the lit arc | light runs the lit arc; satellites drop onto their pads |
| `hub_spoke` `constellation` | a seeded Delaunay mesh | the platform, a lit spoke | light runs shortest mesh paths to the hub; a few edges shimmer |
| `statement` `sonar` | broken concentric arcs from one point | the source point | a ripple runs out through the arcs every seven seconds |
| `globe` | great-circle routes | routes | traffic crosses every route, east and west |
| `before_after` | a tangle of bows and straight cross-wires (before), straight spokes (after) | spokes | traffic through the platform; orbit turns |
| `build_step` | - | every link | traffic into the cloud on running and new links |
| `title` `path` | one smooth curve through the steps | the live part burns Risk red | the attack keeps coming and dies at the Ring |

Two flourishes from the Keynote reviews (g8) live in `living.py` for any composition to use:

- `living.comets(c, m, cx, cy, radii, name=...)`: thin arcs whose stroke fades from nothing at the tail to a bright
  head (a gradient line plus a head disc in one shape). They need no glow, so they read in any renderer. Each is boxed on
  its own circle so `spin_slow` turns it about the hub; neighbours turn at `MISMATCH` periods in opposite senses.
- `living.sonar(c, m, ox, oy, facing=..., name=...)`: 12 broken concentric arcs (60-140 degrees each, seeded, fading
  outward) that appear outward 80 ms apart and ripple every seven seconds (a `breathe` dip per arc, staggered).

## Spec controls

- `meta.motion: none` keeps the lines and light and drops the loops (static decks, PDF pre-reads).
- A calm look (`Look.ambient` < 1, the Boardroom look) keeps the light and slows the life: one packet per lit path,
  slower and resting longer, halos that glow without breathing, and no comets, orbits, radar sweeps or scan beams.
- `topology` links: `route: straight | elbow | diagonal | curve` (default: straight when the boxes share a row or
  column, else one elbow; `curve: true` still means `route: curve`), `flow: false` (no traffic on a
  lit link), `both: true` (arrowheads and traffic both ways), `tone: risk` (red neon and red traffic).
- `flow`: `packet: false` turns its streams off.
- The look sets the strength (`Look.neon`): Signal 1.2, Momentum 1.15, Aurora and Pulse 1.0,
  Daylight 0.9 (bloom on white), Obsidian 0.85, Editorial 0.6.

## Engineering notes (verified in PowerPoint for Mac read-back and, while it was the default, movie export)

- A packet's motion path is the link's own Bézier, written as `C` segments relative to where the
  dot sits in the static render (mid-flight); the path may start away from `0 0` and PowerPoint
  follows it exactly.
- The end fades and the rest are one `animEffect` (fade out) whose `tmFilter` spans the whole cycle
  (run + rest) inside the path effect, so a loop never shows its jump back to the start. Read-back
  still reports one custom path effect.
- Every living effect is `ambient` (`repeat: -1`): it never delays "after previous" steps, never takes
  a click (also when Morph carries the part it belongs to), and is named per slide (`Light S<n> ...`)
  so Morph never pairs two slides' traffic.
- `breathe` is preset 26 (Flash Bulb) with a slow `tmFilter`; read-back reports `flash bulb`.
- `spin_slow` takes `turn` (degrees; negative turns anticlockwise) for counter-rotating orbits. Keep
  spins at 36 s or less: an exported movie holds a slide for one full cycle of its longest loop.
- With living diagrams the movie moves almost all the time, so its motion windows merge; the movie
  check passes when motion fills most of the export.
- Draw light under the parts it passes: `canvas.place_before(light, part)` (the timeline light under the
  event dots, comets under orbit nodes, roadmap light under the phase pills). Scan beams are the exception:
  they pass over a layer's chips at low alpha, so the sweep reads as a scanner and text stays legible.

## Adding a diagram

Draw links with `living.link(c, path, ...)` from a `Path` (`Path.line`, `s_curve`, `bow`, `fillet`,
`smooth`, `circle`, `arc`), not `c.line`. Give every lit path `living.packets(...)` right after the
link's entrance; give the node that matters `living.halo(...)` (draw with `m=None`, then
`living.animate_halo` after the node's entrance); add an `orbit`, `radar`, `beam` or comet where the
idea has a centre, a loop or a stack. Keep the light on the paths and parts, never on text. A packet
sits mid-flight in the static frame (PDF, contact sheet), which is where a label centred on its link
goes: pass the labels' boxes as `avoid=[(x0, y0, x1, y1), ...]` and it rests at the nearest clear point
of its run (topology does this for every link label, and keeps a return light clear of the outbound one).
