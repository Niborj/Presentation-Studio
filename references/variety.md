# Variety: every deck should feel made for its brief

Decks built by the studio used to share one shape. Fourteen decks from October 2026 showed it:

- **One look per mode.** All five pitch decks were Aurora; every executive deck was Obsidian.
- **One arc per mode.** The pitch decks opened "title, exec summary, statement, agenda" and closed
  "table, CTA, closing".
- **One layout per archetype.** 40 of the 46 compositions had a single geometry, so a section divider, a big
  number or a comparison looked the same in every deck.
- **The same copy habits.** About half the headlines put the accent on their last words, and titles kept
  reaching for "one network, one policy".

Six levers now pull against that. Use all of them; none needs extra work from the user.

| lever | what differs from deck to deck |
|---|---|
| arc | where the story opens, how it turns, how it ends |
| look | the art direction: atmosphere, materials, hero compositions, motion |
| the deal (1.26) | which layout each slide gets, from every layout that fits its content |
| deck DNA (1.26) | corner style, the mark beside the headline, the progress device, the title composition, where the light starts |
| memory | the studio remembers its last decks and steers the next one away from them |
| copy | words that read as written for this audience (`storytelling-rules.md` section 5a) |

Two decks built from the same spec in the same look now share about a third of their layouts or fewer, and none
of their style choices. A deck is never reshuffled behind your back: the hand it was dealt is stored with it.

## 1. Arcs: pick the story shape, not just the mode

`./cps plan --mode MODE` lists every arc for the mode and suggests the one that reads least like the last three
decks of that mode. It compares each arc's running order with what those decks actually did, so decks built
before arcs had names still count. Set `meta.arc` to the arc you follow.

| mode | arcs |
|---|---|
| executive | `pyramid` (answer first), `decision-memo` (the decision on slide two, options weighed), `exposure-first` (start from the risk carried) |
| pitch | `situation-complication`, `proof-first` (open on what a customer got), `question-led` (a question the room is asking, answered slide by slide) |
| keynote | `tension-release`, `three-acts`, `manifesto` (a short list of beliefs, each shown) |
| strategy | `options-to-decision`, `from-to` (today against the target, then the bridge) |
| technical | `progressive-disclosure`, `request-journey` (one request end to end, then the architecture), `build-it-up` (one part per slide) |
| training | `concept-to-practice`, `case-first` (a real case, then the concept behind it) |
| proposal | `requirement-led` (each requirement and how we meet it), `solution-first` (the design, then the requirements it answers), `risk-led` (what can go wrong in a change like this, and how each risk is held) |
| review | `scorecard-first` (the numbers, what moved them, what we need), `story-of-the-quarter` (the period in order, then the lesson), `goals-against-actuals` (goal by goal) |
| readout | `verdict-first`, `criteria-walk` (one success criterion per slide, with its evidence), `before-and-after` (the estate before the trial and after it) |
| competitive | `where-we-win`, `head-to-head` (criterion by criterion), `objection-led` (the hardest thing they say, answered honestly) |
| workshop | `diverge-converge` (open the question, then narrow to decisions), `discovery` (map today, name the pain, agree the target), `teach-then-do` (a short lesson, a check, then practice) |
| launch | `whats-new`, `problem-to-product` (what customers kept asking for, and what we built), `demo-led` (show it first, explain it second) |

Arcs change where the deck opens and how it ends, not only the middle. Not every deck needs an agenda or an
executive summary on slide two, and not every deck has to close on a CTA followed by the brand promise.

## 2. Looks: chosen, not defaulted

The planner suggests the first look that suits the mode and was not used in the last three decks
(`variety.MODE_LOOKS`), and lists the other fitting looks. The audience can override this: banks still get
Boardroom. QA warns when the last two decks of a mode used the same look.

## 3. The deal: every deck gets its own hand of layouts

Most compositions can be drawn several ways: a roadmap as a track, a winding road, a racetrack, a groove pressed into
the surface, a road into the distance or a needle on a dial; a table as a grid, a ledger of row cards, a scorecard of
marks or a set of record cards. `references/archetypes.md` lists every layout of every archetype.

You do not choose them. When a deck is first built it is **dealt** a hand:

1. **What fits.** For each slide, the pool is every layout that can hold that slide's content in that look: a gauge
   waits for a `current` phase, a hive holds six cells, a ledger wants short cells. Nothing is squeezed into a
   layout that cannot take it.
2. **What is fresh.** Layouts the last six decks used go to the back of the queue, the most recent deck's furthest
   back. A layout nobody has used for two decks counts as fresh again, and the deck's seed (`meta.seed`, else its
   title) picks among the fresh ones, so slide types with four or more layouts do not all come round on the same
   deck. Every layout is counted, a slide type's original included.
3. **No repeats.** Within the deck the least-used layout is taken, and an archetype never draws the same layout
   twice running. A few bold layouts appear once per deck at most.
4. **The look still speaks.** A look's own layout (Relief's groove, Horizon's planet) leads the first time its
   archetype appears, unless the last deck led with it too.
5. **Chapters stay chapters.** Section dividers are dealt one style for the whole deck.

The hand is stored in the deck's manifest (`presentation-source/manifest.json`, `variety`) and in the history, so:

| you want | do this |
|---|---|
| the same layouts while you edit copy | nothing: a rebuild plays the same hand |
| the same layouts after the studio gains new ones | nothing: the hand is replayed layout by layout, not dealt again from the seed |
| the same deck in another look | `--look NAME`: the story and the seed stay, and the layouts are dealt for the new look |
| another hand for the whole deck | `./cps build deck.yaml --out OUT --reshuffle` (or change `meta.seed`) |
| one slide in one particular layout | `variant: NAME` on the slide |
| a deck built before 1.26 exactly as it was | nothing: it has no stored hand, so it keeps the old chooser |
| an older deck moved onto the deal | `meta.variety: fresh` |
| the old chooser for a new deck | `meta.variety: classic` |

Asking for a layout by name with content it cannot hold still draws the slide: the build says what did not fit and
uses the archetype's original layout.

### The layouts

The first layout in each row is the original; before 1.26 only these rotated.

| archetype | variants (the first is the original) |
|---|---|
| `section` | `ring` (number and headline left, Ring right), `split` (the Ring with the number in its hole, on a tile left; headline right), `type` (headline across the frame over a progress rule) |
| `statement` | `ring`, `centered` (words on the centre line under a small Ring), `rule` (a lit bar beside the words, a tone-on-tone Ring bleeding off the right) |
| `big_number` | `split` (number left, context right), `hero` (one huge number centred, label beneath), `stacked` (number and label on one line, context below a rule) |
| `quote` | `left`, `centered` |
| `process` | `row`, `column` (the steps down the page, a checklist read) |
| `pillars` | `columns`, `rows` (each pillar a row: mark, name, meaning) |
| `comparison` | `panel`, `pairs` (point for point across lit arrows; needs equal point counts) |
| `agenda` | `list`, `tiles` (the chapters as numbered tiles; up to five) |
| `cta` | `columns`, `rows` (number, step, owner and date in their own column) |
| `converge` | `bowtie` (inputs narrow as beams of light into the hub, outcomes fan out), `spiral` (each capability's tail sweeps into the Ring; four items fall back to the bow-tie) |
| `cycle` (1.8) | `ring`, `aperture` (camera-iris blades round a polygon centre), `swirl` (blades curling into the centre; four stages fall back to the aperture) |
| `timeline` (1.8) | `axis`, `wave` (the line swings above and below between events; light runs it) |
| `roadmap` (1.8) | `track`, `road` (a rising road winding through the phases, chips in sockets, a packet travelling it) |
| `ring_stats` (1.8) | `gauges`, `radial` (concentric bars on tracks, with a legend), `arc` (a row of half gauges) |
| `layers` (1.8) | `bars`, `stack` (an exploded stack of flat isometric plates, traffic falling through them) |
| `hub_spoke` (1.8) | `radial`, `branches` (a two-sided mind map: pills on S-curves either side of the platform) |

**The layouts that used to wait to be asked for (1.9-1.23).** Before 1.26 these were drawn only when a slide set
`variant:` or the deck's look preferred them. They are now dealt like any other, wherever the content suits them
(`FITS` in `archetypes/base.py`): a beacon or an isometric orbit holds six parts, so eight keep the usual hub or
orbit and every part; a gauge or a lit rim says "we are here", so it waits for a `current` phase or a `highlight`
stage; a lock needs halves or quarters; a slice needs a percentage. "Preferred by" names the look that leads with it.

| archetype | layout | what it is | preferred by |
|---|---|---|---|
| `roadmap` | `racetrack` | 5-12 `milestones` out along the top and back along the bottom (chosen whenever a roadmap has `milestones`) | - |
| `roadmap` | `groove` | the road pressed into the surface; milestones are dished buttons that light as the light reaches them (phases or milestones) | Relief |
| `roadmap` | `perspective` | a ghost road winding from the near corner (now) to a glow on the horizon (the vision), narrowing as it recedes; each phase a pin that shrinks with distance and drops in with a bounce, its words set where neither the road nor a pin is (beside the head, or hung from a hairline stem) | Horizon |
| `hub_spoke` | `beacon` | a pedestal with a beam of light and the Ring floating in it, spokes over an isometric orbit to cards on glass | Graphite |
| `hub_spoke` | `constellation` | a seeded plexus mesh across the slide, the platform glowing at its heart, light running the mesh from every spoke to the hub, a few edges shimmering | Signal |
| `hub_spoke` | `lens` | lit discs on a ring under a frosted polygon: what the glass covers shows through blurred (clipped twins over the slide's own background), numbers on the glass, the platform at its heart, light circling inside the rim | Aurora |
| `roadmap` | `gauge` | a half dial of 2-5 phases, done ones filled; a needle swings to the current phase and settles (one step per click in click mode) | Brief (with `current`) |
| `ring_stats` | `dial` | each value a native doughnut in a pressed dial set into a raised plate, a knob over the arc's start | Relief |
| `ring_stats` | `faders` | 2-8 values as lit levels rising on pressed tracks to a dome cap | - |
| `range_bars` | `faders` | each range a lit span on its own pressed track against a round scale | Relief |
| `statement` | `frost` | the words set large, their last line running under a band of frosted glass that blurs the letters it covers; once per deck, and only when a slide asks for it (`variant: frost`), since the glass hides half of the last line | on request |
| `statement` | `sonar` | the words, and broken concentric arcs radiating from a lit point on the right that ripple outward | - |
| `statement` | `paper` | layers cut from the slide's background part around the words and breathe (the Parallax paper cut) | Momentum |
| `section` | `glass` | the chapter on a pane of real frosted glass over the green hero gradient and light orbs (one style per deck) | Aurora |
| `section` | `chevrons` | four paper chevrons cut from the background fly in from the left, then breathe (forward motion) | Momentum |
| `cycle` | `infinity` | the stages on a figure eight around the platform, light riding it forever | Relief |
| `cycle` | `iso` | the stages as sectors of a ring lying on the isometric ground, the lit one lifted over its shadow, numerals on the plane | Schematic |
| `process` | `serpentine` | one folded ribbon up and down the slide, a column per step, numbered pucks, light running its length | - |
| `cycle` | `knot` | one teardrop loop per stage, legs crossing at the centre (3, 5 or 6 stages; four fall back to `rim`) | - |
| `cycle` | `rim` | slate discs on a soft plate, each with a rim of light on its inward edge; the current one lit (Morph it round the loop across slides) | Brief (with a `highlight` stage) |
| `cycle` | `belt` | a pulley belt round every stage, each stage's stretch in its own colour, the current one lit; light runs the belt | - |
| `cycle` | `dish` | one moulded dish divided by straight spokes into the stages, the lit sector rimmed | - |
| `big_number` | `terraces` | the number at the centre of five breathing ripple terraces | Relief |
| `layers` | `glass` | glass sheets in isometric view, each hiding what it covers and showing the sheet beneath as a soft silhouette; the lit layer glows | Contour |
| `converge` | `lock` | 2 or 4 parts fly in along isometric diagonals and lock into one platform plate; seams light, a rim wipes round, the name lands as a badge | Schematic (2 or 4 inputs) |
| `orbit` | `iso` | the platform a flat disc on an isometric orbit; numbered satellites drop onto pads that point back at their nodes | Obsidian (up to 6 items) |
| `stat_row` | `glass` | numbers on panes of glass in front of light orbs; a `trend` draws a sparkline | Pulse, Boardroom |
| `big_number` | `slice` | a percentage as a share lifted out of the whole: a lit disc, the share pulled out along its bisector as a glass wedge, its number on a leader beside it | Editorial (a percentage) |
| `capability_grid` | `hive` | the capabilities as interlocking hexagon cells of one honeycomb in the look's material, one outline and its light round them all (3-6) | Signal (up to 6) |
| `team` | `fan` | the customer a lit disc on the left, the team fanned out on an arc round them, light running in along each line; names beside the portraits (2-6) | Horizon |
| `timeline` | `horizon` | the events on the lit edge of a planet curving across the slide, dates in the sky, names on the ground, light travelling the limb (3-6; a `span` keeps the axis) | Horizon |
| `cta` | `climb` | the steps as plates rising like a staircase to the ask, a lit destination disc at the top; a lit edge and light climb the treads (1-4, needs an `ask`) | Aurora (with an `ask`) |

They are drawn in the Relief material in the Relief look and in the panel colour in every other look.

**Plug-in layouts (1.26).** New layouts live in their own modules (`compose/archetypes/forms_*.py`), one function
each, and join the deal the moment the file exists. `references/archetypes.md` describes each under its archetype;
`references/authoring-forms.md` is the guide to writing one, and `./cps forms` builds every plug-in layout in every
look and reports anything QA would flag.

| Slide type | New layout | What it looks like |
|---|---|---|
| `agenda` | `arc` | The chapters sit along the rim of one very large Cato Ring that bleeds off the left edge, each a point of light on the rim with its number and name beside it; the headline stands in the Ring's hole |
| `agenda` | `spine` | A centred agenda: the headline stands over one lit line down the middle of the slide, a numbered Ring on it for each chapter, the chapters' names alternating left and right of it |
| `bento` | `strip` | The feature tile stands as one tall lit plate at the left; the other tiles run beside it as slim rows, each led by its number or icon |
| `bento` | `crown` | The feature tile runs as one wide lit band across the top, its number at the left and its words beside it; the other tiles stand in an even row beneath |
| `capability_grid` | `rail` | The capabilities as Rings along one lit rail, light running through every one of them: one service after another on the same line |
| `capability_grid` | `ribbon` | One wide plate in the look's material, parted by hairlines of light into a cell per capability: a family read as one thing |
| `case_study` | `results` | The result first: the outcomes on one lit band across the slide, each number large with what it measures beneath it, and the challenge and the approach as two cards under the band, joined by a lit link |
| `comparison` | `versus` | Two cards face each other across the Cato Ring: the left side set back and dimmed, its points ranged right; the right side the lit card, a little larger |
| `comparison` | `ledger` | Read pair by pair: each row a slim card in the look's material holding one point from the left, a small Ring, and its answer on the right |
| `cta` | `runway` | The steps are lit markers along one path that runs across the slide into the ask: a lit plate at the path's end, read as the last and largest step |
| `exec_summary` | `spine` | The points hang on one lit spine: each claim is set right-aligned up to a numbered Ring on it, and its proof (a number, a detail, what someone said) reads away from it on the right |
| `exec_summary` | `lead` | The first point is the conclusion: it is set large on one lit plate across the slide, its number beside it |
| `maturity` | `track` | The levels as stations along a rail, a card under each |
| `options` | `rows` | Each option one full-width row in the look's material, read left to right: its name and tagline, its points across the middle, its value at the right |
| `options` | `podium` | The options stand on blocks on one floor, as on a podium: each option's name on top of its block, its value and points on the block's face |
| `pillars` | `portico` | The pillars as the columns of a portico: tall, slim, standing on a stepped plinth and carrying a lintel |
| `pillars` | `steps` | The pillars as the steps of one stair, numbered, each a step higher than the last, with a line of light climbing them |
| `process` | `chevrons` | The steps as interlocking arrow plates in one band across the slide, each pointing into the next |
| `process` | `arc` | The steps as lit nodes on one rising arc that crosses the slide, the last the highest, with an arrow carrying on past it |
| `quote` | `card` | The words stand on one large card in the look's material, an oversized quotation mark set as type across its top edge; who said them is on a lit bar along the card's foot |
| `quote` | `pull` | A pull quote: the words are set very large in the left two thirds, hanging from a tall lit bar; the name, the role and the company stand in a column at the right under a Cato Ring |
| `ring_list` | `ladder` | The points as the rungs of a ladder: two lit rails, a numbered Ring where each rung meets the left rail, the point standing on its rung and its detail hanging under it |
| `ring_list` | `columns` | Four to six points in two balanced columns of slim cards, read down the first column and then the second |
| `stat_row` | `band` | The numbers on one wide plate in the look's material, hairlines of light between them: a set read as one line |
| `stat_row` | `rows` | Each number on its own line: the value set large at the left, a small Ring between, the label beside it at reading size - for numbers whose labels are sentences |
| `switchboard` | `lamps` | A console of key-sized tiles, one per control, each with an indicator lamp: lit and breathing when the control is on, hollow when it is off |
| `table` | `ledger` | Each row a slim card in the look's material, the column labels small above them |
| `table` | `scorecard` | A table of verdicts: yes, partial and no are drawn as marks - a lit disc, a half disc, a hollow ring - so the pattern reads before a word does |
| `table` | `records` | Each row a card: its first cell is the card's name and every other column a labelled field under it |
| `table` | `columns` | A comparison table turned on its side: each compared column a card, the rows its labelled fields, the highlighted column lifted and lit |
| `timeline` | `stairs` | The events as a staircase rising from left to right: each step a column of light with the date on its riser and the title standing on its tread |
| `timeline` | `ribbon` | One folded ribbon crosses the slide from edge to edge, an event at every fold |

Those are the 32 plug-in layouts 1.26 added across 17 slide types. 2.0 gave the 56 older slide types 58 more, and
each of its 77 new slide types two or three of its own: 372 layouts in all. The table is written from the layouts'
own descriptions, and `./cps docs` puts the same words under each slide type in `references/archetypes.md`, which
describes every layout.

Every layout passes the same QA as the original in all fourteen looks (`tests/test_variety.py`,
`tests/test_infographics.py`, `tests/test_forms.py`).

## 4. Deck DNA: the small choices that make a deck one piece

A hand-made deck has a manner: how its corners are cut, what sits beside a headline, how it shows progress. Each
deck is dealt one of each, steering away from the last decks like the layouts do, and keeps it on every slide.

| choice | options | what it changes |
|---|---|---|
| `corners` | `soft`, `crisp`, `round` | the corner radius of every card, panel and plate |
| `frame` | `plain`, `bar`, `rule`, `ring` | the mark that travels with the headline: nothing, a lit bar beside it, a short rule before the kicker, a small Ring before the kicker |
| `progress` | `line`, `top`, `segments` | how the deck shows how far through the story it is: a line along the foot, a line along the top edge, one segment per chapter |
| `title` | `a`, `b`, `c`, `d` | where the Ring sits on the title and closing slides, within the look's own hero style (large at the right, bleeding off the lower corner, small and whole, hanging from the top corner) |
| `chart` | `solid`, `fade`, `lollipop` | how bar and column charts are drawn when a slide names no `style`: solid bars, bars that fade like light, or lollipops (one series only; stacked, line and doughnut charts stay as they are) |
| `drift` | `0`-`5` | where the ambient light starts its round of the corners |

A look can rule options out: Brief carries its own tab over every headline, so it is never dealt a second frame
mark; looks whose title is one fixed image (Horizon's sunrise, the type-led heroes) keep title `a`. To fix a
choice, set it in the spec:

```yaml
meta:
  dna: {corners: crisp, frame: bar, progress: segments}
```

Nothing is ever laid over a slide as texture. The film grain some looks carried was removed in 1.26: gradients
are dithered when the plates are made, so they stay smooth without a "fuzz" over the picture
(`tests/test_deal.py` checks every look).

## 5. Memory: the studio knows what it built lately

Every CLI build records the deck's fingerprint in `state/history.jsonl`: look, arc, running order, the hand it
was dealt (layouts and DNA), how it opens and closes, and the shape of its title. The next deck's deal reads it.
The build's QA (`variety.recent`) then warns when:

- **the hand is too close (1.26):** 60% or more of the deck's layouts and style choices were also in one of the
  last four decks. This only happens when layouts were pinned by hand or the history was switched off;

- **the running order is too close:** the new deck is 70% or more like a recent one (archetype sequence,
  opening and close);
- **the look repeats:** the last two decks of the mode used the same look;
- **the title repeats its shape:** recent title slides were built the same way ("X. Y.", "X: Y", ...).

The planner uses the same memory. `./cps plan` lists `fresh_slide_types` (archetypes none of the last six decks
used) and `worn_slide_types` (in most of them), so the running order varies as well as the drawing: a comparison
can be a `before_after`, a list a `ring_list` or a `maturity` staircase, three numbers a `ring_stats` or a
`dot_matrix`. Reach for a fresh type wherever the idea has its shape; never bend the idea to fit one.

A deck is never compared with itself: rebuilding replaces its record. `./cps history` lists recent decks, and
`./cps history --import FOLDER` learns from decks built before the history existed. `--no-history` skips both
the comparison and the recording (`CPS_HISTORY` points at another file, for example one shared by a team).

A team that shares one history file (`CPS_HISTORY`) gets decks that differ from each other's, not only from
their own.

## 6. Copy

QA reads every slide for machine-written phrasing (`voice.machine`); the strong tells fail the build
(`storytelling-rules.md` section 5a). It also flags these habits:

- **Accent placement:** most accented headlines stressing their last words. Stress the word you would say loudest.
- **Headline shape:** one headline shape carrying the deck ("X. Y." three times running, or over 40% of headlines).
- **Ladders:** "one X, one Y, one Z" in titles and taglines.
- **Lists of three (1.26):** a quarter or more of the headlines carrying "X, Y and Z".
- **Openers (1.26):** a third of the headlines starting on the same word, or most of them on an -ing verb.
