# Animation rules

Motion is native PowerPoint: transitions, Morph and per-object animation timelines
written as OOXML that matches what PowerPoint for Mac 16.x writes itself (golden files in
`tests/fixtures/`). Every effect stays editable in PowerPoint's Animation Pane.

## Five kinds of motion (never interchangeable)

| Class | What | Implementation | Manifest label |
|---|---|---|---|
| Static | no motion | - | `static` |
| Slide transition | Fade (default 0.7s), Reveal, Circle, Split, Push, Pan, Zoom, Fly Through, Cut | `p:transition` / `p14:*` in `mc:AlternateContent` (p14 duration, plain fallback) | `slide_transition` |
| Object animation | entrance / emphasis / exit / motion path per shape | `p:timing` main sequence + `p:bldLst` | `object_animation` |
| Morph | objects interpolate between consecutive slides | `p159:morph option="byObject"` + Fade fallback; forced pairs named `!!...` | `morph_transition` |
| Embedded motion media | video/GIF when native cannot do it | media part, labelled non-editable | `embedded_motion_media` |

## The Cato motion language - "calmly confident"

- **Purpose first**: reveal in reading order; show causality and flow; carry the Ring.
- **Durations**: micro 300ms, standard 500, emphasis 700, hero 1000-1200, Morph 1300-1900.
- **Stagger** 90-250ms; entrances decelerate (ease-out), paths ease in and out.
- **Vocabulary**: `fade`, `float_up` (Float In, 3.5% travel), `wipe` (lines, connectors,
  axes - in the direction of flow), `zoom_fade` (from 60-90%, nodes and rings), `wheel`
  (ring segments, progress arcs, doughnuts), `kinetic_word` (by-word build), `kinetic_letter`
  (letter build, short keynote statements only), `rise_word` (Robin-Video's masked rise: Wipe
  From Bottom iterated by word), `appear`; emphasis `pulse` (105%), `dim`,
  `color_accent`, `grow`, `ripple` (radar ring: grow 230% + fade out), `spin_slow` (with `turn`
  for counter-rotation), `breathe` (a slow looped Flash Bulb for halos); exit `fade_out`; path
  `travel` (incl. closed orbits, light sweeps and packets of light that follow a link's own Bézier,
  with `fade_ends` and `rest_ms`); `glide` (1.8: a fade while the part slides home from an `dx`/`dy` offset
  in slide fractions - an iso plate down its diagonal, a step rising, a branch pill moving in from its side,
  a switch knob sliding to "on"; reads back as Ascend, becomes a fade in the fades-only looks).
- **The 250 ms beat** (infographic study: 11,873 of the bundles' stagger steps): parts of one diagram arrive one
  beat apart, "with previous", and the whole build lands in 1-3 s. New archetypes use it; keep a diagram's
  automatic build under about 3 s and let the ambient light carry the slide after that.
- **Living diagrams** (`references/living-diagrams.md`): every diagram stays in motion once it is
  drawn - packets of light run every lit path, halos breathe, orbits and radar sweeps turn, comets
  circle loops, scan beams sweep layers. They are ambient loops (`repeat: -1`, flagged `ambient`)
  that start with the part they belong to.
- **Ambient loops** also cover orbit satellites, PoP ripples, hub ripples and plate parallax drift.
  They run in parallel with the build, never delay "after previous" steps, never take a click and
  never sit on text. Outside diagrams keep them to one or two per slide.
- **Transitions by look** (`references/looks.md`): Obsidian fade / reveal through black;
  Aurora reveal / circle; Momentum Morph flow; Signal push left / split; Daylight fade /
  pan up; Editorial fade / fade through black. Prism, Switch, Flip, Conveyor and similar
  showpieces are banned (reference study: they make decks read as templates).
- **Banned**: fly-ins from off-screen, bounce, spinner, swivel, boomerang, random,
  checkerboard - none fit the brand.

## Intensity (meta.motion)

| level | transitions | builds | Morph |
|---|---|---|---|
| none | fade | none | off (downgraded to fade) |
| subtle | fade | hero moments and diagram steps only | signature moments |
| standard | fade + Morph | all content, staggered | yes |
| cinematic | Morph-first, continuity ring | all content + kinetic type + motion paths | yes |

`trigger: auto` plays builds on slide entry (safe for executives - no fumbling).
`trigger: click` turns diagram steps into clicks (progressive disclosure for technical,
training and keynotes); the first group still auto-plays so the slide never opens empty.

## Signature sequences

0. **Look openers** - each look's title has its own move: the Ring zooms in (Obsidian,
   Daylight); data streams wipe in and converge on the Ring (Aurora); the camera falls
   into a ring tunnel, the Ring flies out, the headline builds and a light sweeps across
   it (Momentum); the orbit draws round a globe while PoPs light and ripple (Signal); a
   rule wipes and the headline fades (Editorial).

1. **Ring continuity** - `!!Ring Hero` appears on title, section, statement, quote and
   closing in different positions and sizes. Morph carries it: it shrinks into the statement,
   grows into a section divider, and returns to the title position on the closing slide.
   In cinematic mode (`continuity`) content slides carry a small anchor ring top-right, so the
   ring never leaves the stage.
2. **Convergence** (`before_after`) - scattered point products (`!!Chip n`) Morph into
   orbit around the Ring; spokes then draw in.
3. **Kinetic statement** - one sentence builds word by word (`iterate type="wd"`).
4. **Progress arc** - section dividers sweep an arc showing chapter k of n.
5. **Packet travel** - in `flow`, a highlight dot travels source -> engine -> destination
   on a motion path (cinematic).
6. **Data builds** - native charts build by category (columns/bars) or series (lines);
   doughnuts and ring gauges wheel to their values.
7. **Morph flow** (Momentum) - every plain transition becomes Morph; `!!Ambient Bloom` changes
   position slide to slide (`looks.BLOOM_PATH`) so light glides through the whole deck (reference:
   Malika 460/474, Multipurpose 18/18). 2.1 retired the `!!Ambient Ring` that travelled with it: the
   Brand Hub keeps the Ring whole and Cato Green, never a thin ghost of itself.
8. **Camera push-in** (`zoom_focus`) - Morph scales the focus tile to fill the frame while
   the other `!!Focus Tile` objects rush out of shot.
9. **Orbit** (`orbit`) - the track wheels round, nodes pop in around it, then a satellite
   loops a closed Bezier path and the dotted outer orbit turns slowly.
10. **Light sweep** (Momentum) - a soft streak travels across a hero headline once; it
    starts and ends off-canvas so static renders never show it.
11. **Draw-then-arrive** (1.8: `single_pass`, `timeline` wave, `roadmap` road) - the path wipes in along its
    direction of travel and each stop lands as the wipe reaches it (delay = its x share of the wipe); then a
    packet of light runs the whole path forever, circling every loop on the single-pass cable.
12. **Power-on** (`switchboard`) - every 'on' knob glides from off to on one beat apart; its track then
    lights and breathes. Use it where Cato switches something on.
13. **Converge** (`converge` bow-tie) - inputs glide in, their beams wipe to the hub, the hub lands, outcomes
    fan out; light keeps flowing in along every beam and out the other side.

## The transition planner (Deck.plan_transitions)

Transitions are chosen by what each cut means, then styled by the look (`references/looks.md`):

| role | the cut is... | default |
|---|---|---|
| `open` | the first content slide after a hero moment (title, section, statement...) | fade |
| `content` | content to content, same kind of idea | fade |
| `shift` | content to content, a different kind of idea (narrative, diagram, proof, data) | reveal |
| `sequence` | between process, timeline, roadmap, cycle, flow, CTA, list slides | push left |
| `data` | into a chart, table, gauge, unit chart or range chart | wipe |
| `hero` | into a statement, quote, big number, image ring or photo | fade through black |
| `section` | into a section divider | reveal through black |
| `close` | into the closing slide | fade through black |

**Morph wins when something genuinely travels**, using forced `!!` names:
- **The Ring's journey.** The hero Ring between hero moments, or into a hub.
- **Agenda to chapter.** An agenda item growing into its section title (agenda items are named `!!Chapter k` when they match the sections).
- **Chapter to eyebrow.** The section title shrinking into the next slide's chapter eyebrow ("01 · WHY THE OLD MODEL BREAKS").
- **Convergence.** Chips converging (`before_after`).
- **Camera push-in.** A tile zooming to fill the frame (`zoom_focus`).
- **Same composition.** Two consecutive slides of the same composition: their like-named parts are paired automatically.

Shared objects that would not move (less than 0.3 in), persistent chrome (`!!Progress`, `!!Ambient`, a corner anchor ring, the chapter eyebrow between slides of one chapter) never trigger Morph.

**Objects Morph carries arrive by the Morph.** Their entrance effects are removed. Otherwise PowerPoint hides them during the transition and replays them afterwards, so the journey is invisible (found in the movie export). This includes the chrome a Morph-flow look holds still between content slides (chapter eyebrow, progress line); `motion.plan` warns if one slips through.

Never three identical plain cuts in a row: the planner switches to the `shift` or `open` alternate. Momentum's Morph flow applies to `content` and `shift` cuts only; structural cuts keep their own transitions. An explicit `transition:` in the spec always wins.

## Engineering rules (learned the hard way, enforced by code and tests)

- Shapes are referenced by `spid` = `cNvPr id`. Plans are built after shapes exist; the
  validator re-checks every reference, every timing id and every build entry.
- **Each whole-shape effect needs its own `grpId`** with a matching `<p:bldP>`;
  PowerPoint silently drops a second effect that shares one (found via read-back).
  Paragraph builds of one text body share a group with `build="p"`.
- `p:transition` (or its `mc:AlternateContent`) precedes `p:timing` in the slide.
- Morph is only kept when the slide shares a `!!` object with the previous one;
  otherwise it is downgraded to Fade (unmatched Morph only cross-fades or mis-pairs).
- Never animate the footer or layout objects; animate slide objects only.
- Tables animate as one object (PowerPoint has no row builds).
- Looping motion paths carry no accel/decel (otherwise every loop eases to a stop).
- A shape that loops must still enter: give it an entrance first (pulse rings fade in
  with their dot), or it sits visible before its loop starts.
- `<p:zoom/>` reads back as "box out" in PowerPoint for Mac - that is the classic zoom.
- Wipe filters name the direction of travel: From Bottom is subtype 4 with `wipe(up)`, From Top
  is subtype 1 with `wipe(down)` (corrected in 1.2.0; verified in the movie export).
- A long ambient loop holds an exported *movie* on that slide for one cycle, so spins stay at 36 s
  or less; in a live show the presenter advances whenever they choose.
- A looping packet hides its seam: the fade at both ends and the rest are one fade-out `animEffect`
  whose `tmFilter` spans the whole cycle, inside the path effect (read-back: one custom path).
- Living light is named per slide (`Light S<n> ...`) so Morph never pairs two slides' traffic, and
  `Deck._arrive_by_morph` never hands a carried step's click to an ambient effect.

## Embedded motion media

Only for ambient motion native PowerPoint cannot produce - an endless loop behind a
statement. `statement` takes `background: ring-ripple` (a branded flat-ring loop generated
by `cps.brand.motion_assets`, `assets/motion/ring-ripple.gif`) or a path to a GIF. GIFs play
automatically in PowerPoint with no timing node. The footer is redrawn above the loop, the
manifest marks the slide `embedded_motion_media`, and the QA report lists the file as a
non-editable motion element. Prefer native motion everywhere else.

Product recordings are the other legitimate case (`screen` with `video:`): the user's own
demo, kept as recorded. The timing mirrors what PowerPoint writes for Insert > Video: a
`mediacall` effect (`playFrom(0.0)`, lasting the video's duration) in the main sequence, a
`p:video` media node after it, and an interactive sequence so a click on the video toggles
pause. The play click also runs Grow/Shrink (`scale_by`) plus a motion path so the recording
leaves its frame and fills the slide; the video is moved above the chrome for that, and a play
badge on the poster fades out on the same click. Read-back reports `media play`.

## Verification


1. **Static** - `animation.references`, `animation.morph_pairs` (package check).
2. **PowerPoint read-back** - PowerPoint opens the deck and lists every slide's transition
   and main-sequence effects (shape, type, exit, duration); QA compares with the plan.
3. **Motion plan** (`motion.plan`, every build, milliseconds) - reads the plan for what only a movie used
   to show: an animated shape that sits off the slide, an object Morph carries that still has an entrance
   (it blinks out for the transition - this is how the Momentum chapter-eyebrow flicker was found in 1.6),
   a slide that should move with nothing moving, and an automatic build longer than 15 s. It also reports
   the longest automatic build in the deck.
4. **Movie** (optional, `--movie`) - exports an MP4 with PowerPoint (all clicks auto-advance) and frame-differences
   it. Not part of the normal workflow since 1.6: read-back plus the motion plan prove the motion, and the
   export cost about a minute and ~200 MB per deck (24 kept movies had grown to 4.9 GB). When you do want to
   watch it, the MP4 is deleted after analysis unless you add `--keep-movie`; the motion strip stays.

## Bounce (1.11)

`Effect(bounce=n)` on a `glide`, `float` or `spin` makes the last n% of the move bounce as it lands - PowerPoint 2010's
"Bounce end", written exactly as PowerPoint writes it (Maps bundle, Europe #1): `p14:presetBounceEnd` on the effect,
`p14:bounceEnd` on its motion, and the slide's timing inside an `mc:AlternateContent` whose Fallback is the same timing
without them, so an older reader plays a clean glide. Slides without a bounce keep their plain timing. A movie export
showed the landing overshoot and settle. Used where things should land with weight: map countries assembling, acronym
letters dropping onto their cards. Calm looks (Boardroom, Brief) never bounce (`living.calm`).

A spin bounces too (1.14; 30-60-90 #31 writes `p14:bounceEnd` on the `animRot`): the `roadmap` gauge's needle swings
past the current phase and settles. A needle turns about its pivot only when its box is centred on the pivot, so it is
drawn on a square box around the hub; to keep the static render showing where we are, the needle is laid out at the
target, wound back by an instant unseen spin before its entrance, then spun forward.
