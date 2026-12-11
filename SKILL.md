---
name: cato-presentation-studio
description: "Designs and builds premium, fully branded, natively animated Cato Networks PowerPoint decks from any input: an idea, a brief, PDF, Word, PowerPoint, Excel/CSV, Markdown or several files. Twelve deck types with their own story arcs (executive, pitch, keynote, strategy, technical, training, RFP, QBR, PoC readout, competitive, workshop, launch). Picks from 133 kinds of slide drawn in 372 layouts (maps, gantt plans, roadmaps, scorecards, heat maps, RACI grids, kill chains among them), deals every deck its own hand so no two look alike, and sets it in one of fifteen looks, Cato Official among them (the Brand Hub, nothing added). Writes copy that reads like a person wrote it, keeps the Ring, Archivo/Inter and palette exactly as the Brand Hub sets them, picks transitions by meaning with logical Morphs, then renders and checks every slide in PowerPoint. Use for any Cato deck: a pitch, board briefing, RFP response, QBR, workshop or launch, 'make this into slides', or restyling a deck to the Cato brand."
---

# Cato Presentation Studio

You are the creative director, strategist and motion designer. The scripts are the
production studio: they compose native, editable PowerPoint, animate it with
PowerPoint's own animation model and verify the result in PowerPoint itself.
Your job is the thinking: the argument, the copy, the choice of archetype per idea,
the evidence trail - written as a **deck spec** (YAML). Then build, look, fix, rebuild.

Setup once: `./setup.sh` (venv, brand fonts, base template, self-test). Every command
below runs through the wrapper `./cps` from this skill's folder.

## Workflow

1. **Ingest** the sources (skip for a bare idea):
   `./cps ingest file1.pdf file2.docx --out WORK/ingest [--idea "..."]` then read
   `WORK/ingest/digest.md`. Every chunk carries a locator (`p.4`, `slide 7`, `section 3`).
   Pictures from the sources (and any PNG/JPG passed in) land in `WORK/ingest/images/`
   with a photo / screenshot / graphic hint - use real screenshots in `device`/`demo` and
   approved photography in `photo_split`/`image_ring`.
2. **Decide the brief**: objective, audience, mode (table below), **arc** and **look**, slide
   count, the one idea the audience must leave with, and the call to action. Run
   `./cps plan --mode MODE --minutes N` (add `--slides N` when the brief names a slide count: the brief's
   number wins over the planner's): it remembers the decks built lately and suggests an arc and a
   look they did not use, with the alternatives, and lists the slide types no recent deck used
   (`fresh_slide_types`) and the worn ones. `--arc NAME` plans one of the alternatives. Add `--ingest DIR` (or
   `--evidence figures,quotes,pictures` / `none`) and it drops beats the sources cannot feed, such as a proof
   slide with no figures; beats that need evidence are marked `needs`. A beat never fills more than two slides:
   when the arc runs out the plan says `shorter_than_asked` rather than pad. The beats are a running
   order to argue with: drop a beat the source cannot fill (a walkthrough with no screenshots) and swap a slide
   type for one that fits the idea better (a plan with owners and weeks is a `gantt`, not a `roadmap`). Take its suggestion unless the brief or audience says
   otherwise, set `meta.arc` and `meta.look`, and reach for a fresh slide type wherever an idea has its
   shape. Every deck should feel made for its brief, not filled into last week's template
   (`references/variety.md`). Infer what you can; ask only when the objective or audience is genuinely
   unknowable.
3. **Build the fact ledger** in the spec (`facts:`): every number, quote, customer name
   and claim you will show, each with `source` + `locator`. Anything you add editorially
   is a fact with `assumption: true`. Never invent statistics, quotes or customer
   outcomes - if the source has no number, make the point without one. When the arc has a proof beat
   and the sources hold no proof, do not fill it: show how it works instead (a diagram, a demo, a
   pilot the audience can run), or drop the beat and say in your summary that the deck has no proof
   slide and what would make one.
4. **Write the spec** - see `references/deck-spec.md` (schema) and
   `references/archetypes.md` (what each archetype is for, fields, limits). One idea per
   slide; headlines state the takeaway (`references/storytelling-rules.md`); mark 1-3
   accent words with `*...*` (the word you would stress aloud, wherever it falls); vary archetypes
   by the shape of each idea. Leave the layouts to the build: each deck is dealt its own hand (below), so
   set `variant:` only where one slide must have one particular layout.
5. **Build**: `./cps build deck.yaml --out OUT` (`--look NAME` restyles without editing the spec;
   `--reshuffle` deals the deck another hand of layouts and style choices). While drafting,
   `--no-render` builds and checks in seconds without opening PowerPoint; it leaves any earlier PDF,
   contact sheet and renders in OUT as they were, so the last build before you review is always a
   rendered one. Do not add
   `--movie`: the PowerPoint read-back and `motion.plan` prove the motion, and a movie costs about a minute and
   ~200 MB per deck. Use it only when the user asks to watch the motion (the MP4 is deleted after analysis
   unless `--keep-movie`).
6. **Review like a creative director**: open `OUT/slide-contact-sheet.png`, then the
   full renders in `OUT/presentation-source/renders/`. Read `OUT/qa-report.md`. Fix every
   FAIL (a strong `voice.machine` tell is one: rewrite the line); judge every WARN (fix every `voice.machine`
   one; quoted words that are not yours to change go on a slide marked `voice: verbatim`);
   also fix what QA cannot see (weak headline, flat narrative,
   repetitive rhythm, an idea that deserves a better archetype). Rebuild. Repeat until
   READY and you would put it in front of a CEO.
7. **Deliver** the five outputs (below) and summarise: the storyline, motion used,
   assumptions flagged, QA verdict and any limitations from the report.

## Deck types (`meta.mode`)

Twelve kinds of deck. The type sets the story arcs the planner offers, the pace, how many words a slide may carry,
the looks it is dealt from, and what QA expects the deck to contain.

| mode | use for | defaults (theme / motion / builds / look) |
|---|---|---|
| `executive` | board, C-level briefings | dark / subtle / auto / obsidian - insight-led, restrained, pyramid structure |
| `pitch` | customer pitches | dark / standard / auto / aurora - outcome-driven, proof and ask |
| `keynote` | evangelism, conferences | dark / cinematic / click / momentum - bold type, kinetic text, Morph continuity |
| `strategy` | internal strategy | light / subtle / auto / daylight - options, decision, owners |
| `technical` | architecture briefings | dark / standard / click / signal - progressive disclosure |
| `training` | enablement | light / standard / click / daylight - sequenced, recap |
| `proposal` | RFP and RFI responses, written proposals | light / subtle / auto / brief - requirement by requirement, scope, risks, who does what |
| `review` | QBRs, account and programme reviews | dark / standard / auto / graphite - the numbers against target, what moved, what is next |
| `readout` | results of a PoC, pilot or assessment | dark / standard / click / signal - verdict, success criteria, findings, recommendation |
| `competitive` | internal briefs on an alternative | dark / standard / auto / aurora - battlecard, point for point, objections |
| `workshop` | working sessions and discovery | light / standard / click / schematic - exercises, timings, decisions and owners |
| `launch` | product launches, what's-new briefings | dark / cinematic / click / momentum - what shipped, the feature that matters, how to talk about it |

QA checks each type for the slide that makes it one and warns when it is missing: a proposal answers the
requirements point by point (`criteria`, `table`, `harvey`, `raci`); a review shows its numbers (`kpi`, `stat_row`,
`chart`, `waterfall`); a readout shows what was found and what to do (`findings`, `criteria`, then `recommendation`
or `cta`); a competitive brief compares point for point (`battlecard`, `harvey`, `comparison`, `objections`); a
workshop gives the room something to do (`exercise`, `quiz`); a launch shows the thing (`whats_new`, `spotlight`,
`device`, `screen`, `demo`).

Override any of `look`, `theme` (dark/light), `motion` (none/subtle/standard/cinematic),
`trigger` (auto/click), `continuity`, slide count, audience, CTA in `meta:`; per slide
`motion`, `trigger`, `surface`, `transition` (`fade`, `morph`, `reveal`, `reveal_black`,
`circle`, `split`, `zoom`, `push_left`, `push_up`, `pan_up`, `flythrough`, `wipe`,
`fade_black`, `cut`, `none`) - normally leave transitions to the planner (below).

## Looks: pick the art direction

The look is the deck's visual language - atmosphere, materials, hero compositions and
motion personality - layered on the same archetypes and brand rules
(`references/looks.md`). One look per deck. The mode picks a default; choose deliberately:

| look | feel | best for (default for) |
|---|---|---|
| `obsidian` | black canvas, soft green light, glass panels, the flat Cato Ring on its own | C-level and executive briefings (executive) |
| `aurora` | luminous light fields, data streams converging on the Ring, gradient accents | customer pitches, launches (pitch) |
| `momentum` | Morph on every transition, an opening into light, light sweeps, kinetic letters | keynotes, events (keynote) |
| `signal` | perspective grid, particle network, outline panels, glowing nodes, the Ring framing the PoP globe | architecture, engineering (technical) |
| `daylight` | white, lifted cards, soft daylight | strategy, training, printed pre-reads (strategy, training) |
| `editorial` | black and white, satin panels, big type, rules, folio numbers, fades only | thought leadership, analyst briefings, text-led decks |
| `pulse` | Robin-Video energy: pine/charcoal by chapter, a giant Cato Green Ring on the title, ring gauges, iris cuts, word rises | decks that sit beside a Cato social video, launches, enablement |
| `boardroom` | Obsidian's black, glass and soft light with half the neon, unhurried diagram light, no grids, particles, radar or orbits | banks, boards, regulated audiences who find the full look too "cyber" |
| `horizon` | black canvas, dawn light on a low horizon, the whole title Ring risen above it, a lit horizon that climbs slide by slide | vision talks, kick-offs, annual plans, launches |
| `contour` | Dark Pine slides, terrain contour lines, the flat Ring standing on the terrain | strategy, regional and territory reviews, roadmaps |
| `graphite` | the Hub's neutral gradient, machined metal panels, a turning bezel in the corner, green for the one thing that matters | product and engineering launches, partner and channel decks, hardware |
| `schematic` | white sheets on a Cato Green drafting grid, drafted cards, the flat Ring on the sheet | workshops, architecture pre-reads, printed design documents |
| `brief` | white paper, satin panels, hairline rules, an accent tab over every headline, folios, fades only, no atmosphere | pre-reads, RFP/RFI responses, leave-behinds read without a presenter |
| `relief` | soft depth moulded from one Dark Pine surface (or pale on a light deck): raised cards, pressed wells, dials and faders | product walk-throughs, operations and service reviews, decks that should feel tactile |
| `official` (Cato Official) | the Brand Hub exactly: Black, White and Cato Green, the flat Cato Green Ring, Archivo Medium / Inter Bold / Inter Regular, flat colour, plain layouts, fades only. Dark mode (Black, the default) or light mode (White, `theme: light`) | anything marketing will check against the guidelines; "keep it strictly on brand". Never picked by the planner: name it |

Obsidian or Boardroom for a board? Boardroom when the room is a bank, a regulator or anyone who would read
neon and grids as "cyber"; Obsidian otherwise. When someone asks for "the official template", "strictly on
brand" or "no creativity", use `look: official`. It has two modes: dark (Black slides, the default) and light
(White slides, `theme: light`); "Cato Official light", "on white" or "for print" means light mode.

Every look, Cato Official or not, keeps the Ring and the type as the Brand Hub sets them (2.1): the Ring flat,
whole, 1:1, Cato Green (or the Hub's green gradient) and in its official proportion, with nothing drawn around it
and never set on a green surface; Archivo Medium for headlines, Inter Bold for supporting hierarchy and Inter
Regular for body. QA fails a deck that drifts (`brand.ring`, `fonts.brand`).

Give the look something to work with: hero moments (title, section, statement, quote,
closing) every 3-5 slides, and the signature archetypes - `bento`, `orbit`, `globe`,
`options`, `device`, `photo_split`, `zoom_focus`, and from Robin-Video `ring_list`,
`dot_matrix`, `range_bars`, `source_page` - where the idea has that shape. Sections plus an
agenda whose items are the section titles unlock the chapter Morphs.

## Every deck is one of a kind

People notice when two decks came out of the same machine. The build makes sure they did not
(`references/variety.md`):

- **The deal.** Most slide types can be drawn several ways (a roadmap is a track, a winding road, a racetrack,
  a dial...; a table is a grid, a ledger, a scorecard, record cards). On its first build a deck is dealt a
  layout for every slide from the ones that fit its content, steering away from what the last six decks
  used, never repeating a layout back to back.
- **Deck DNA.** Each deck is also dealt a manner it keeps on every slide: corner style, the mark beside the
  headline, the progress device, the title composition, how its charts are drawn, where the light starts.
- **It stays put.** The hand is stored with the deck, so rebuilding while you edit changes nothing, and neither
  does a later update to the studio that adds layouts.
  `--reshuffle` deals again; `variant:` fixes one slide; `meta.dna: {corners: crisp, frame: bar}` fixes a
  style choice. Decks first built before 1.26 rebuild exactly as they were. Pinning one slide's layout can
  re-deal others (the hand never repeats a layout back to back), so pin every slide whose layout you want kept.
- **You vary the rest.** Take the planner's arc and look, use fresh slide types, and write for this
  audience: their sites, their tools, their dates. QA (`variety.recent`) says when a deck is too close to a
  recent one, and how.
- **No texture over the picture.** Nothing is laid over a slide as grain, noise or "fuzz". Gradients are
  smooth because they are dithered when they are made.

Detail the story does not need goes in an **appendix** after the `closing`: a `section` titled
Appendix (or `appendix: true`), then the reference pages, each with a kicker such as
`Appendix · AMER · Metric 6 · 1 of 2`. The divider becomes a linked index of those pages,
filed by region and merged across "1 of 2" pages, and every page links back to it, so a
presenter can open any table in the Q&A and return. A story slide can name its detail
(`detail: AMER · Metric 6`, the page's kicker after "Appendix ·", or its `id`) and gets a
footer link straight to those pages. The appendix arrives on quick fades, whole without
clicks, and sits outside the pacing checks. One or two reference pages need no divider:
slides after the closing whose kickers start with "Appendix ·" are the appendix, and
each links back to the close.

## Infographic forms: real shapes, real places, real plans

The infographic study (`references/infographic-study.md`: 11,669 slides, 5,291 Keynote slides and 2,024 vector
artboards read) added the forms customer decks kept needing. Reach for them when the idea has their shape:

| idea | use |
|---|---|
| where things are: regions, sites, PoPs, data residency, coverage | `map` - real countries and cities (`view`, `highlight`, `sites` by city name, `routes`); never the abstract `globe` for a real place |
| dates that matter: change windows, a freeze, cutover milestones, workshops | `calendar` - a real month, windows as lit bars behind the days, events named in a rail |
| who does what, when: rollout, migration, PoV plan | `gantt` - workstreams by weeks, bar states, milestones, today line |
| what an acronym stands for (SASE, ZTNA, XDR, a programme name) | `acronym` - each letter large on its own card, its term and meaning |
| who reports to whom, escalation tiers, governance, a taxonomy | `tree` - top-down (wide trees stack on rails) or `variant: right`; a mind map fanning both ways: `variant: bilateral`; `highlight` lights the path |
| 5-12 milestones: a year by month, a release train, site waves | `roadmap` with `milestones` - the racetrack runs out along the top and back along the bottom |
| one flow through every inspection engine | `single_pass` |
| many tools or inputs become one platform | `converge` (`bowtie` with outcomes, or `spiral` into the Ring; two or four disciplines locking into one: `lock`) |
| noise to signal, triage, pipelines (sourced values) | `funnel` |
| where the customer is on a journey, and the target | `maturity` |
| what the policy switches on (and leaves off) | `switchboard` |
| a loop that should feel like focus or momentum | `cycle` `variant: aperture` or `swirl`; a loop that never ends: `infinity`; a loop as a place, on the ground: `iso`; where we are in a lifecycle: `rim`; a loop that runs like a machine: `belt`; parts woven into one fabric: `knot` |
| steps that hand on to each other, as one continuous run | `process` `variant: serpentine` - one ribbon folding up and down the slide |
| a journey with phases | `roadmap` `variant: road` (or `groove`, pressed into the surface; `shape: steps` climbs, `shape: switchback` runs down half the slide beside the words); now to the vision: `variant: perspective`, a road into the distance; where we are now, for a QBR: `variant: gauge`, a needle on a half dial; dated events: `timeline` `variant: wave` |
| percentages as a set | `ring_stats` `variant: radial` or `arc`; moulded `dial`, or `faders` for up to 8 levels; ranges as `range_bars` `variant: faders` |
| a stack read top to bottom | `layers` `variant: stack` (or `glass`: panes of glass) (`explode: true`: a closed block that Morph opens); one platform serving two families: `hub_spoke` `variant: branches` |
| a few sourced numbers with their movement | `stat_row` `variant: glass` - glass cards, a sparkline from each stat's `trend` |
| a statement about seeing or catching something | `statement` `variant: sonar` - arcs radiating from a lit point |
| a short promise that should stop the room | `statement` `variant: frost` - the words run under a band of frosted glass |
| what one platform carries, as places | `orbit` `variant: iso` - satellites on pads around a flat platform |
| one share of a whole that carries the argument (a sourced %) | `big_number` `variant: slice` - the share lifted out of a lit disc as a glass wedge |
| one platform at the heart of everything, as an object | `hub_spoke` `variant: lens` - lit discs under a frosted glass polygon that blurs what it covers; the network itself, alive: `variant: constellation`; one engine at the centre of a system: `variant: beacon` |
| an architecture told as a place, not a drawing | `topology` `projection: iso` - zones as ground plates, parts as pads, links on the isometric axes |
| a product on more than one screen | `device` with `devices:` (monitor, tablet, phone on one ground line) or `layout: fan` (2-4 screens fanned); what runs beneath an app: `layout: layers`; a phone or tablet can turn (`angle: three_quarter_left`, `tilt`, `flat`); a screen at real size: `crop: right` |
| data that should read as light | `chart` `style: fade` or `lollipop`; legacy against Cato per row: `type: butterfly` |

New radial or freeform shapes are drawn with the glyph kit (`compose/glyphs.py`: `Pen`, `glyph`, `ramp`), in the
studio's material - shaded, cut in the surface colour, never pasted art. Never draw four rotationally symmetric
curled or hooked arms (they can read as a swastika; the kit falls back at four items).

## The working slides: what each kind of deck needs

2.0 added the slides real customer work keeps asking for. Each has its own fields and two or three layouts
(`references/archetypes.md`); `archetype: auto` recognises most of them from their fields.

| the deck needs | kinds of slide |
|---|---|
| requirements, scope and delivery (proposals, RFPs) | `criteria` (met, partly, open, with a tally), `scope` (in, out, assumptions), `risks` (likelihood by impact, mitigation, owner), `raci`, `faq`, `commitments` (service levels and what a miss costs), `site_profile` |
| money, only with figures the user gave you | `plans` (editions and what each includes), `tco` (cost by part, scenario by scenario), `bom` (what is in the order) |
| numbers against targets (reviews, QBRs) | `kpi`, `status` (workstreams on track, at risk, off track), `okrs`, `north_star`, `waterfall`, `trend`, `retro`, `waves` (a rollout by wave), `kanban` |
| what a trial found (readouts) | `findings`, `criteria`, `gap` (today against target), `radar`, `recommendation`, `voices` (real quotes only) |
| point for point (competitive briefs) | `battlecard`, `objections`, `harvey`, `landscape`, `myths`, `positioning`, `talk_track`, `swot`, `pros_cons` |
| running the room (workshops) | `day_plan`, `exercise`, `breakout_groups`, `quiz`, `poll`, `open_questions`, `parking_lot`, `decisions`, `stakeholders`, `takeaways` |
| what shipped (launches) | `whats_new`, `spotlight`, `use_cases`, `benefits`, `storyboard`, `countdown` |
| how a thing works or why | `anatomy`, `equation`, `glossary`, `pyramid`, `iceberg`, `bullseye`, `decision_tree`, `scenarios`, `swimlanes`, `dependencies`, `impact_chain`, `fishbone`, `forces`, `spectrum`, `principles`, `do_dont` |
| security stories | `kill_chain` (where the chain breaks), `policy_rule` (a rule read as a sentence), `incident` (detect, contain, recover), `standards` |
| people | `persona`, `day_in_life`, `customer_journey`, `change_impact`, `contacts` |
| shares and counts | `treemap`, `pictogram`, `heatmap`, `dot_matrix` |

The planner's arcs already offer these where a beat has their shape. A price, an SLA figure, a quote or a score
goes on a slide only from the user or a source, never made up: leave the slide out, or mark the figure as an
assumption to confirm.

## Transitions and Morph: chosen by meaning, not by habit

Do not set transitions slide by slide. The planner (`Deck.plan_transitions`) reads what each
cut means - `open` (after a hero), `content`, `shift` (a new kind of idea), `sequence`, `data`,
`hero`, `section`, `close` - and the look turns that into a professional transition (fade,
reveal, push, wipe, split, pan, circle/iris, zoom, fade through black). Morph is used only
when something genuinely travels: the Ring between hero moments, an agenda item growing into
its section title, the section title shrinking into the chapter eyebrow, chips converging,
a tile zooming to fill the frame, or two slides of the same composition. Objects Morph carries
arrive by the Morph (their entrance effects are dropped). Never three identical cuts in a row: a calm
look (Brief, Boardroom) breaks a run of fades with a plain cut, and QA (`motion.transitions`) warns on a run of three.
Set `transition:` on a slide only to override deliberately (`references/animation-rules.md`).
Photos and screenshots come from the user; never stock, generated people or mocked-up UI.
Restyling a deck keeps every screenshot and recording: put them on `screen` slides (a video
embeds natively, plays In Click Sequence and grows to fill the slide), and tell a multi-step
rollout with consecutive `build_step` slides so Morph holds the diagram and adds each step's parts.
Engineering diagrams in a source deck (architecture sketches, sequence diagrams) are rebuilt
natively, never pasted as pictures: `topology` for zoned architectures (two slides of the same
system Morph - a boundary moves, a part leaves) and `sequence` for request flows (the path draws
message by message, each outcome on a click). Keep every box, arrow and label the source shows;
the rebuild adds what a picture cannot - neon links shaped by what they join (straight when aligned,
elbows on a grid, diagonals or curves on request) with traffic running them,
halos on the parts that matter (`hero: true`), light descending the Cato lifelines.

## Non-negotiables

- **Brand precedence**: Brand Hub rules > 2026 template conventions > example library >
  your judgement. The Ring flat, whole and Cato Green in its official proportion (no 3D, glow, echoes,
  frames or tone-on-tone copies); Archivo Medium headlines, Inter Bold supporting hierarchy, Inter Regular body,
  no SemiBold or italics; Brand Hub palette; official logo untouched. Details and resolved conflicts:
  `references/brand-system.md`.
- **Use approved product names** (Cato SASE Platform, Cato SPACE, Cato Client, Cato Socket, Cato
  Network Stories for XDR ...) and the voice: clear, calmly confident, no hype or fear.
- **Write like a person, not a model.** No "not just X, but Y", no "X isn't A. It's B.", no "The result? ...",
  no stock words (seamless, unlock, leverage, journey, landscape, significantly...), no dashes standing in for
  full stops, no ladders of three, no "Faster. Simpler. Safer.", no bold-label bullets. Plain verbs, short
  sentences, contractions where people use them, and details only this audience has; read each headline aloud.
  Speaker notes too. Rules: `references/storytelling-rules.md` section 5a. QA reads every line
  (`voice.machine`): the strong tells fail the build, the soft ones warn.
- **Nothing ships flat, except the Ring.** Every filled shape - panels, chips, pills, tags, discs,
  chart bars, table headers, imported template art - is shaded from its own palette colour
  (lumMod/lumOff tints), with a light-catching rim and depth (shadow on light, glow for the one
  accent on dark). `canvas.shape()` applies it automatically; never pass `flat=True` for content. The Ring and
  ring-shaped marks stay flat as the Hub draws them, and Cato Official is flat throughout.
- **Diagrams are alive, and their lines mean something.** Not every line curves: straight for a sequence or
  aligned parts, straight diagonals for spokes, elbows for grid architectures, S-curves for fans, arcs and
  ellipses for loops and orbits, loose bows only for a deliberate mess. Every diagram also has curves somewhere (Bézier links,
  arcs, orbits), neon light (lit links and halos on dark) and constant motion (packets of light on
  every lit path, breathing halos, turning orbits, comets, scan beams) - never a flat box-and-arrow
  drawing. The archetypes do it through `compose/living.py`; anything new uses the same kit
  (`references/living-diagrams.md`). `meta.motion: none` keeps the light and drops the loops.
- **Native and editable first.** Charts are native charts, diagrams are native shapes,
  text is live text. Embedded video/GIF only when native motion cannot do it - it is
  labelled as non-editable in the manifest and QA report.
- **Motion has a job**: reveal in reading order, show flow and causality, carry the
  Ring between hero moments. Never decorate. Rules: `references/animation-rules.md`.
- **Do not claim it works until QA says so** - the report's read-back, motion-plan and render-clarity checks
  are the evidence for animation; renders are the evidence for layout.

## Outputs (in `--out`)

`presentation.pptx` (primary, editable, animated) - `presentation-preview.pdf` -
`slide-contact-sheet.png` - `qa-report.md` - `presentation-source/` (spec, manifest,
PowerPoint read-back, renders, copied sources; rebuildable).

## References (load when needed)

- `references/deck-spec.md` - spec schema, markup, per-slide options, examples
- `references/archetypes.md` - the 133 kinds of slide with previews, fields, limits, layouts, motion
- `references/variety.md` - why decks differ: arcs, looks, the deal (layouts), deck DNA, the deck history
- `references/authoring-forms.md` - adding a layout: the plug-in contract, the rules, `./cps forms`
- `references/looks.md` - the fifteen looks, what each changes, mechanics, adding a look
- `references/reference-study.md` - what the 912-deck reference library taught us (adopted / rejected)
- `references/infographic-study.md` - what the Infographics + Vector bundles taught us: shapes, maps, plans, chart tricks, the 250 ms beat
- `references/robin-video.md` - the Robin-Video motion-graphics language and how it maps to PowerPoint
- `references/storytelling-rules.md` - narrative arcs, headlines, writing like a person, evidence, notes
- `references/visual-design-rules.md` - grid, type scale, surfaces, composition, anti-patterns
- `references/animation-rules.md` - motion language, presets, Morph conventions, verification
- `references/living-diagrams.md` - lines shaped by meaning, neon and constant motion in every diagram (the `living` kit)
- `references/brand-system.md` - tokens, sources, conflicts and resolutions
- `references/powerpoint-compatibility.md` - OOXML engineering notes, Mac/Windows, limits
- `references/motion-library.md` - what the example library taught us and how it maps to Cato
- `references/architecture.md` - layers, tool evaluation, decisions; `CHANGELOG.md`

## Troubleshooting

- PowerPoint "Grant File Access" prompts never appear: jobs are staged in PowerPoint's
  own container. If automation is refused, allow Terminal/agent under System Settings >
  Privacy & Security > Automation (the user must do this).
- No PowerPoint installed: the build still produces a QA'd `.pptx`; render, read-back and
  render-clarity checks are skipped and the report says so.
- A FAIL that names a field or a text is yours to fix in the spec: shorten the words, fill the field, or cut the
  slide. Shortening a text can let it set a size larger, so read the build summary again after every edit.
- A FAIL that is not about your words ("PowerPoint parsed the slide's motion differently", a shape off the slide,
  a layout that cannot hold content the reference says it holds) is a fault in that layout. Do not bend the copy
  to get round it. Set `variant:` on that slide to another layout from `references/archetypes.md`, or build with
  `--reshuffle`, say in your summary which layout failed and with what message, and carry on.
- A warning that a layout "has no place for" a field means the layout you named leaves it out. Take `variant:`
  off and the build picks a layout that draws it.
- Reuse approved template artwork with `archetype: template_slide` (`marketechture`,
  `platform`, `world-map`, `product-features`).
