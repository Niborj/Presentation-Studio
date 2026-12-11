# Changelog

## 2.1.1 - Cato Official, checked on real decks (2026-12-11)

Three sample decks rebuilt in Cato Official turned up three places where it still stepped outside the Hub, and it
gains a light mode.

- **The emphasised panel is flat Cato Green** (`signature.feature_panel`): no gradient, lit rim, glow or shadow. Its
  last pass had turned the panel Cato Green but left a mint outline, and a grey tagline set for the dark gradient
  read at 3.1:1. In Cato Official, text inside a panel now turns white (or black) wherever its colour would read
  below 4.5:1 on the panel's flat colour (`canvas.text`).
- **No isometric stack.** A `layers` slide with `explode: true` drew the exploded isometric stack whatever the look;
  in Cato Official it takes a flat layout, and `layers:stack` joins `STRICT_OFF`.
- **A cycle's ring is a diagram's ring:** its band is 12% of the diameter (was 13%), inside the 2.1 rule.
- **Light mode and dark mode.** Cato Official was Black only; `theme: light` ("Cato Official light") now puts every
  slide on White, heroes and sections too (`rhythm_light`), with the flat Cato Green Ring on White. Dark mode stays
  the default. A number set inside a ring (steps, the hub) reads on what shows through the hole: white on Black,
  Dark Pine on White.
- `tests/test_brand_hub.py` covers all four.

## 2.1.0 - the Ring and the type as the Brand Hub sets them, and Cato Official (2026-12-11)

Marketing's feedback: decks from the studio drifted too far from the official Cato Ring and fonts. The looks drew the
Ring with echoes, out-of-focus copies, tunnels, bezels, construction lines and terraces, lit it with glow and tinted
it tone-on-tone; and several type roles were set in SemiBold, a weight the Hub does not list. 2.1 holds every deck to
the Brand Hub (catonetworks.com/company/brand, #ring and #type) and adds a look that adds nothing to it.

- **The Ring, one rule everywhere.** `canvas.ring()` and `canvas.shape()` now decide the Ring, not the archetype: one
  of the Hub's four forms (solid disc, open ring, double ring, concentric rings) in its official proportion (band
  21.94% of the diameter), 1:1, flat Cato Green or the Hub's green gradient, opaque, with no glow, shadow, soft edge,
  bevel or 3D, whatever colour or effect the caller passes. It is never set on a green surface (`canvas.ring_ok`,
  2.4:1 against the surface): there the slide goes without it. A ring-shaped mark in a diagram keeps its own colour
  but is flat and no thicker than 12% of its diameter.
- **Retired around the Ring:** echo rings, the out-of-focus ring plates (`bokeh-*`), the ring tunnel, the stacked
  contour rings, the ambient Ring of Momentum's Morph flow, Pulse's tone-on-tone super rings, Graphite's bezel and rim
  light on the hero, Schematic's construction drawing, Relief's terraces, the halos behind hero Rings, the light
  that circled the pillar marks and the glowing ring emblem on the spotlight banner. The heroes that used them now stand on light: a new `aurora-hero` plate for
  Obsidian, Aurora, Momentum and Boardroom, terrain contour lines for Contour, flow lines that fade out before the
  Ring for Aurora. Horizon's Ring stands whole above the horizon; Signal's Ring frames the PoP globe.
- **Type in the Hub's three styles.** Archivo Medium for headlines and numbers, Inter Bold for supporting hierarchy
  (labels, kickers, presenters: the roles that were SemiBold), Inter Regular for body. Bullets, tables, imported
  decks (Poppins, Calibri, Arial, SemiBold faces) and the base template follow. Text fitting is measured in the new
  faces.
- **QA proves it.** `brand.ring` fails a Ring outside the Hub's form (band, ratio, colour, translucency, effects, 3D,
  centre off the slide, a surface it disappears on) and any retired ring plate; `fonts.brand` fails a face outside
  Archivo and Inter in the Hub's weights, SemiBold included, Arial bullets and italics.
- **Cato Official** (`look: official`, or "Cato Official"): the Brand Hub with nothing added. Black, White and Cato
  Green; the flat Cato Green Ring; Archivo Medium, Inter Bold and Inter Regular only; flat colour (a last pass turns
  any other gradient into its colour, and `brand.flat` fails an effect or 3D); the plain layouts of every kind
  (`archetypes.base.STRICT_OFF` lists the art-directed ones it never deals); fades only. The planner never picks it
  by itself.
- Fifteen looks: previews in `templates/looks/` are re-rendered, `tests/test_brand_hub.py` covers the rules above,
  and the tests that asserted the retired treatments now assert their absence.

## 2.0.0 - twelve kinds of deck, and the slides real work asks for (2026-12-11)

The studio made six kinds of deck well: an executive briefing, a pitch, a keynote, a strategy paper, a technical
walkthrough and a training session. The decks people actually ask for at work also include an RFP response, a
quarterly review, the readout of a pilot, a brief on a competitor, a workshop and a launch. Those need slides the
studio did not have: a requirement scorecard, a RACI grid, a risk register, a KPI scorecard, a decision log, a
battlecard. This release adds the six kinds of deck and the slides they need.

- **Twelve kinds of deck.** `proposal` (RFP and RFI responses), `review` (QBRs, account and programme reviews),
  `readout` (a PoC, pilot or assessment), `competitive` (an internal brief on an alternative), `workshop` and
  `launch` join the six. Each has three story arcs of its own, its own pace and word budget, and a default look.
  QA checks each one for the slide that makes it what it is: a proposal answers the requirements point by point, a
  review shows its numbers, a readout shows what was found and what to do about it, a competitive brief compares
  point for point, a workshop gives the room something to do, a launch shows the thing.
- **133 kinds of slide, drawn 372 ways.** 1.26 had 56 kinds and 141 layouts. The 77 new kinds, grouped by the
  deck that needs them (SKILL.md has the table):
  - requirements, scope and delivery: `criteria`, `scope`, `risks`, `raci`, `faq`, `commitments`, `site_profile`.
  - money, only with figures the user gave: `plans`, `tco`, `bom`.
  - numbers against targets: `kpi`, `status`, `okrs`, `north_star`, `waterfall`, `trend`, `retro`, `waves`,
    `kanban`.
  - what a trial found: `findings`, `gap`, `radar`, `recommendation`, `voices`.
  - point for point: `battlecard`, `objections`, `harvey`, `landscape`, `myths`, `positioning`, `talk_track`,
    `swot`, `pros_cons`.
  - running the room: `day_plan`, `exercise`, `breakout_groups`, `quiz`, `poll`, `open_questions`, `parking_lot`,
    `decisions`, `stakeholders`, `takeaways`.
  - what shipped: `whats_new`, `spotlight`, `use_cases`, `benefits`, `storyboard`, `countdown`.
  - how a thing works or why: `anatomy`, `equation`, `glossary`, `pyramid`, `iceberg`, `bullseye`,
    `decision_tree`, `scenarios`, `swimlanes`, `dependencies`, `impact_chain`, `fishbone`, `forces`, `spectrum`,
    `principles`, `do_dont`.
  - security stories: `kill_chain`, `policy_rule`, `incident`, `standards`.
  - people: `persona`, `day_in_life`, `customer_journey`, `change_impact`, `contacts`.
  - shares and counts: `treemap`, `pictogram`, `heatmap`.
  - Every new kind has two or three layouts, and the 56 older kinds have 58 more between them. All of them are dealt
    like the 1.26 layouts: each deck gets its own hand, steered away from the last six decks.
- **A kind of slide is a plug-in.** A new kind is one decorated function in a `kinds_*.py` module (`@kind`, with its
  fields, limits, purpose and motion), and a new layout one in a `forms_*.py` module (`@form`). Both load
  themselves. `python -m cps.formcheck` builds every layout with short, typical and long content in all fourteen
  looks and says what QA found; `--render` adds PowerPoint renders and a contact sheet, and `--pick` builds one
  sample per layout for a quick pass.
- **The reference shows each new kind at work.** `references/archetypes.md` has a picture of every kind, a worked
  YAML example that uses each field the kind reads, and the words the layout writes itself ("Owner", "On track",
  "Recommended") with the `labels:` key that changes each one. `references/deck-spec.md` lists every new kind's
  fields, and `references/storytelling-rules.md` the word budget of each kind of deck.
- **What six trial decks turned up.** Six briefs, one for each new kind of deck, were built cold, with
  nothing but the skill's own instructions. What went wrong led to these fixes:
  - A decision log can hold decisions not yet made: `open: true` draws an open Ring and blank lines to write the
    owner and date on, and `open: true` on the slide gives a blank log for the room.
  - A criteria slide that lists only the exceptions can count against the whole: `total: 46` reads "42 of 46
    met". `tally: false` hides the counts in every layout; one layout ignored it.
  - A KPI in a closed quarter read "On track", which sounds like a forecast. Review and readout decks read "Target
    met" or "Target missed"; `period:` and a per-KPI `status:` say otherwise.
  - A hero number of six characters broke onto two lines in PowerPoint and ran over the headline, though the
    plain build passed it. The frame sizes the whole value to one line by PowerPoint's own measure.
  - The planner padded a short arc by repeating one beat up to five times. A beat now fills two slides at most,
    and when the arc runs out the plan says it is shorter than asked. `--ingest` and `--evidence` drop beats the
    sources cannot feed, such as a proof slide with no figures.
  - The readout arc had three "what surprised us" beats that needed quotes or screenshots. They can be a
    statement, findings or takeaways slide. The competitive arcs have a beat for where we do not win.
  - Brief faded into thirteen slides of fourteen. Calm looks break a run of fades with a plain cut, and QA warns
    on three identical transitions in a row.
  - The word count missed some of the new kinds and counted the layout's own labels against the writer. It counts
    the writer's words from the spec, table-like lines included, and nothing the layout sets itself.
  - A layout that could not hold a slide's content said why only in the report, under a build summary of "warn 0".
    The build prints its notes, and each note names the field to change (a `lead`, a long context, a total too
    large for the bar).
  - A dealt hub and spokes dropped every spoke's text in silence. Spokes with text are dealt a layout that draws it.
  - An executive summary point with a metric squeezed its detail until it failed; the row widens first.
  - On the road roadmap a step's title sat on the road's dashed line and items broke mid-phrase. Words keep clear
    of the road and of each other, and the perspective road's preview is drawn again.
  - A manual break in a title headline failed at 34pt. Each break may take one extra line.
  - The exercise groups line held two words; it holds six. The day plan's slots fill the width with a bar for
    each slot's length.
  - The sideways trees and the benefits ladder (which reads as a ranking) are drawn when a slide asks for them by
    name, not dealt.
  - `--idea` text picked up the skill folder's path in front of it, and that reached the first candidate fact.
  - Lit dots default to threat red, which is wrong for good news: the reference says so and shows `color: accent`.
- **What four reviewers found in 536 slides.** Every layout added in 1.26 and 2.0 was rendered in PowerPoint, with
  typical content in Obsidian and the fullest content in Daylight, and four reviewers who had not seen the code went
  through the new ones slide by slide. No text was clipped and none fell under the size floor. These are the faults
  they found, fixed:
  - A row of impact rings overlapped in grey chrome, like a car maker's four-ring badge. The rings stand apart in
    the look's greens, joined by lit arrows.
  - The tower drew 9, 41 and 120 at about 1 : 2 : 3, and stacked a percentage, minutes and dollars on one
    staircase. It takes only a rising row in one unit, drawn to scale.
  - The countdown strip placed its marks in order, not by date. They sit on the scale of days, and a mark with no
    date sends the slide to the dial.
  - The day-in-the-life strip spaced its moments in pairs. They sit by time. Its dial was a 12-hour face that put
    19:00 beside 8am; it is an arc of the day's own hours.
  - The leading row of a strip heat map turned its cells white, which its own legend reads as "not started". It
    keeps the legend's colours and is marked by a lit frame.
  - The cost stacks printed the cheaper total inside the box the bracket called the saving. The saving is a dashed
    step beside the cheaper column, and every total sits on its own stack.
  - Funnel bars hand a range wider than 20 to 1 to another layout, and funnel steps are an even staircase that
    claims no scale. A slope chart of more than three lines names both ends. The requirement bar leaves "not
    applicable" out of the count. A zero draws no bar. The dot strip stops at 500 dots. Heat dots deepen as they
    grow. Risk meters take the colour of their level. The pros and cons scale tips as far as the weights say.
  - A point of light no longer comes to rest where it reads as a value: on a dumbbell bar, a spectrum track, a
    workshop timer, or beside a bullseye with no ring under it.
  - Numbers run the way the eye does: down each orbit, clockwise round the use-case wheel.
  - Seven layouts repeated a sibling and are gone: spotlight `card`, ring_list `index`, before_after `slider`,
    timeline `film`, matrix `field`, landscape `fields` and gap `meters`. The principles tablets looked like the
    pillar banners; they are arch-topped tablets standing on a ledge. The swimlane board drew a dashed box for every
    empty cell; empty cells are plain lane, and a board less than 40% full is drawn as lanes.
  - In Daylight the pyramid tiers, the anatomy slices and the benefits ladder were grey where they should be green.
    The parking-lot notes were a muddy olive in Obsidian and flat mint in Daylight; they are lit Cato green. A
    hard streak of light crossed the treemap and the retro header, and the film reel's glow ran over its sprockets.
  - Fishbone ribs slant to the head. Each ladder Ring stands on its rung. Contact cards share one grid; scope,
    retro and do-and-don't lists share one row pitch; swot bands share one column grid. The portico is dealt only
    to a slide with a lead for its roof, and the pillar steps fill the slide at two or three. The radar key shows a
    petal. Seven more layouts balance their lines so no word sits alone.
- **Smaller fixes.**
  - Raised panels in Relief ignored a flip or a turn. They take it, and their shadow stays where the light puts it.
  - An arc given negative angles drew a full ring. Angles are normalised first.
  - A wipe from the top or the bottom travels away from the edge it starts at, as PowerPoint's own From Top and
    From Bottom do.
  - A number set in its own small Ring and the timers, clocks, counts and tallies of a slide's frame are not
    claims: the number check and the render check leave them alone.
  - A kind with a single layout records which one it drew, so the deck memory counts it.
  - A quiz or poll headline is the question put to the room, so a round of three is not flagged as a habit of
    writing headlines as questions.
  - The review arc that sets goals against actuals opened its gap beat on a slide with no numbers. It opens on the
    waterfall.
  - The index layout's large numerals overflowed their rows. They are sized by their line height.

## 1.26.0 - every deck is dealt its own hand (2026-12-10)

Two decks from the studio could pass for siblings: the same layout for the same kind of slide, the same corners,
the same progress line, and now and then a sentence nobody would say aloud. This release is about that. It is also
the first one prepared for sharing with colleagues who do not write code.

- **Every deck is dealt its own hand of layouts.** There are 56 slide types and 141 ways to draw them.
  - On its first build a deck gets a layout for every slide, taken from the ones that can hold that slide's
    content and steered away from what the last six decks used. No layout is drawn twice running inside a deck.
  - Layouts that used to wait to be asked for by name are dealt like any other.
  - Measured on 24 decks built one after another from the same 16-slide outline: on the 14 slides that have a
    choice of layout, no deck shared a single layout with the deck before it.
  - Measured on six decks written from six different briefs and built one after another: any two of them drew
    at most two slide types the same way, most pairs none or one, across five looks.
  - The hand is stored with the deck and replayed layout by layout, so editing copy moves nothing, and neither
    does a later update that adds layouts. `--reshuffle` deals again, `variant:` fixes one slide, and decks first
    built before this release rebuild exactly as they were (`meta.variety: fresh` moves one onto the deal).
- **Each deck has a manner of its own.** A deck is also dealt its corner style (soft, crisp, round), the mark
  beside its headlines (none, a bar, a rule, the Ring), its progress device (a line at the foot, a line at the
  top, segments), one of four title compositions, how its charts are drawn (solid, fading or lollipop columns),
  and where the light starts. It keeps them on every slide. `meta.dna` fixes any of them.
- **32 new layouts across 17 slide types** (`references/variety.md` has the table, `references/archetypes.md` a
  picture of each):
  - agenda: `arc`, `spine`. Executive summary: `spine`, `lead`. Quote: `card`, `pull`. Call to action: `runway`.
  - options: `rows`, `podium`. Pillars: `portico`, `steps`. Comparison: `versus`, `ledger`.
  - capability grid: `rail`, `ribbon`. Ring list: `ladder`, `columns`. Bento: `strip`, `crown`.
  - process: `chevrons`, `arc`. Timeline: `stairs`, `ribbon`. Maturity: `track`. Switchboard: `lamps`.
  - stat row: `band`, `rows`. Table: `ledger`, `scorecard`, `records`, `columns`. Case study: `results`.
- **No grain.** The film grain some looks laid over the slide is gone from all of them, and the grain plate with
  it. Nothing is laid over a slide as texture. Depth comes from light, gradients and materials.
- **Machine-sounding copy fails the build.** QA already read every slide for the phrasing people now recognise
  as generated. In a newly dealt deck the strong tells are failures, not warnings: a stock word, an em dash,
  "not just X, but Y" and its relatives, a question the next words answer, a stock opener, an emoji.
  - `voice: verbatim` marks a slide whose words are quoted and not yours to change. `meta.voice: source` marks a
    deck that restyles someone else's copy.
  - Two deck-wide habits are flagged as well: a quarter of the headlines carrying a list of three, and a third of
    them opening on the same word.
- **The planner knows which slide types are worn.** `./cps plan` lists the types no recent deck used and the ones
  most of them used. QA warns when 60% of a deck's layouts and style choices were in one of the last four decks.
- **What making decks from a brief turned up.** Six briefs were built cold, with nothing but the skill's own
  instructions. What went wrong led to these fixes:
  - The third slide of a run of `build_step` slides lost its Morph and replayed every entrance. A run of any
    length now carries its parts forward.
  - The deck memory did not count a slide type's original layout, so the deal kept returning to it. It counts
    now, and a layout nobody has used for two decks is fresh again, which stops every slide type coming round on
    the same deck.
  - Two things converging were dealt a bowtie drawn for three or more. They are dealt the lock. Beside a lead,
    the lock's notes have columns wide enough for a sentence.
  - On a roadmap track the current phase is the lit one. It was the dim one.
  - The frosted statement blurred a punchline nobody asked it to. It is drawn when a slide asks for it by name.
  - A line break typed into a headline is kept. PowerPoint used to drop it.
  - About sixty everyday words find an icon: VPN, MPLS, store, warehouse, clinic, attacker, remote access.
  - Process steps that carry icons are not dealt the ribbon that shows numbers in their place.
  - The new agenda layouts name their chapters as the dividers do, so each chapter still grows into its divider.
  - In Editorial and Brief a long one-line headline over a diagram ran under the page number. It stops short.
  - The wide feature tile of a six-tile bento sets its icon beside its words. Stacked, they did not fit.
  - An icon on a highlighted step takes the ink that reads on the lit disc. A red-lined icon on green was lost.
  - Rails given an opacity as a fraction drew at under one percent, so the team row, the plan spine and the hive
    outline had lines nobody could see. A fraction is read as a share of full strength.
  - Two quote slides in a row are a Morph pair, and the second lost its exemption from the headline checks.
  - A chart's `insight` can be plain words.
  - The portico's lintel settled from above with an effect PowerPoint knows under another name, so every portico
    with a lead failed the motion check. It is written as Descend. Over two columns the lintel and the plinth
    span the colonnade and no longer the page.
  - On the converged half of a before and after, the platform's orbit ran through the top and bottom chips. The
    chips stand on a taller ellipse and the orbit passes inside them.
  - The folded ribbon ended in a square stub, and a step with fewer words sat lower than its neighbours. The
    ribbon ends round and every step starts on one line.
  - A list's rail showed through the hole of every ring. It runs from ring to ring.
  - The summary spine ends at its last Ring. The short tail under it read as a leftover.
  - The scorecard's first column label stands on the line of the others.
  - The closing slide was the title slide again. It takes another of the look's hero compositions.
  - The sonar was drawn behind a line about stitching tools together. It is dealt to a statement about seeing,
    finding or catching something.
  - A cycle with a centre label is not dealt a layout with no place for one.
  - A maturity model drew "We are here" on level one when nobody had said so and offered no way to switch it
    off. `current: 0` draws the staircase with no step lit.
  - A plan chart stood still in a calm deck while the table before it built. Its bars build.
  - A Venn label starts at a size whose longest word clears its box. PowerPoint had broken one word in two.
- **Messages a person can act on.**
  - A slide with a missing field no longer stops the build with a Python traceback. The build says which slide,
    which field, and where to look it up.
  - The QA report lists every assumption in full, and any other list it shortens ends with how many more there are.
  - A text that fits its width but runs to too many lines is told so: shorten it, or choose another layout.
  - The word-count note compared an unrounded limit and printed a rounded one ("88 words, target 88"). It rounds
    first.
  - A layout named by hand that has no place for a field the slide carries says so (`lead` outside the portico,
    for one), and so does a staircase step too short for its text. Both were dropped in silence.
  - A voice finding in the speaker notes quotes the sentence it is about. It quoted the first words of the notes.
  - A clean report says the copy was read (`voice.read`). It said nothing, so nobody could tell.
  - A step's own numeral is not counted as a word. The same list was 33 words on a rail and 37 on a ladder, and
    the ladder drew a density warning the copy had not earned.
  - The motion summary no longer says every shape is on the slide above a line that says one is not.
  - A stretched beat in `./cps plan` is numbered ("Walkthrough (3)"). It piled up as "(cont.) (cont.)". A plan
    beat offers a `gantt`.
  - The spec reference says what it left to guesswork: table `widths`, the text and states of a gantt bar, the
    title's attack `path`, which tile `focus` counts from, the `relief` look, how to mark the presenter's own
    advice on a slide, and what to do when a failure is the layout's fault and not the copy's.
- **Icons in a deck are drawn in one ink.** The official set comes in three colour families: white outline, mint
  two-tone and threat red. Side by side on one slide they read as three icon sets, and the mint icons carry dark
  cover shapes that showed as blots on a teal or a white tile.
  - Every icon is now drawn in the slide's accent: mint on dark, Cato green on white, white on a green tile, deep
    green on a lit disc. Its cover shapes take the colour of the card under it.
  - `meta.icons: official` keeps the set's own colours, with the firewall and sandbox icons in threat red.
- **What five reviewers found in 1,344 slides.** Every new layout was rendered in PowerPoint with short, medium and
  long content in all fourteen looks, and five reviewers who had not seen the code read the renders. No text was
  clipped or overlapping in any look. These are the faults they did find, fixed:
  - Crown bento: the tiles' titles start on one line, and a tile with neither a number nor an icon carries a small
    Ring. A tile with a line of detail used to carry its title higher than its neighbour's.
  - Five points in two columns: every card is one size and the second column stands half a row down. Its two cards
    used to stretch to the height of the other three.
  - Chevrons: one green for the band and one lit plate. The ramp ran from a pale mint to near black, and the light
    that sweeps the band rested on a joint, where it looked like a fault in the fill.
  - Folded timeline: the ribbon ends one fold after the last event. With six or seven events it used to fold on to
    the slide's edge, and the empty folds read as missing events. Its beads are white in every look.
  - Timeline stairs: the columns keep to greens that stand off the surface, so the first step on white is no longer
    a near-black slab, and every column ends in the same faint foot.
  - Case study results: one outcome alone is set larger and shares the band with a Ring. It used to leave more
    than half the band empty.
  - Capability rail: the rail ends in an arrow at the margin, and eight labels have more room between them.
  - Stat rows: a pair of numbers is set larger than three or four, the numbers start at the margin, and each label
    and its source centre on the Ring beside the number.
  - Portico: the lintel and the plinth are green stone that shows on black and on white. The four hairline flutes
    under the words, which read as stray ticks, are a wash of light at each column's foot.
  - Ladder: a point with no detail sits level with its Ring, and the rung runs on from its last word.
  - Maturity track: a stage on the way to the target is drawn in the light, as the target is, and the rail and the
    stem stop at the rim of the target's Ring.
  - Lamps: one row of tiles is as tall as its words need and set in larger type. It stood a third empty.
  - Ledger tables: two or three rows are set larger on taller cards, and the lit column ends on the margin (the
    comparison ledger's too).
  - Option rows without a value: the points run across the row. They used to stack in the middle and leave the
    right third empty.
  - Summary cards: a warning's number is set in ink. It was green under a red tab.
  - Stat band on Contour and Relief: the small source line under each number measured 4.0:1 in PowerPoint's render.
    It is set in the secondary text colour.
  - Zoom: the detail tile's icon, headline and text stand as one block near the middle of the tile.
  - On white looks, the maturity steps a customer has not reached are cards, and a plan chart's tracks are a green
    wash under white capsules. Both were grey blocks that read as switched off.
  - A pine, charcoal or green slide in a light deck takes the dark footer. Its logo and page number were dark green
    on dark green.
  - A sequence diagram's "plain" legend key has a rim on dark looks, so it can be seen.
- **The motion was watched.** Three of the trial decks were exported as movies and read frame by frame: the title's
  light sweep, the Morph of the Ring into the next slide, chips gliding from a tangle into an orbit, and light
  travelling a ribbon all play as designed. PowerPoint's read-back matched every slide of all three.
- **For people who add layouts.** A layout is one function in a `forms_*.py` module and joins the deal the
  moment the file exists. `fits` says what content it holds, `hand_back` returns a slide it cannot hold to the
  original layout with a note, and `./cps forms` builds every such layout in all fourteen looks and reports
  anything QA would flag (`--render --previews` writes the pictures for the docs). Work in a `draft_*.py` module
  until it is clean: drafts are not loaded. `references/authoring-forms.md` is the guide.
- **Ready to share.** The README is written for someone who has never opened a terminal. Customer names are out
  of the code comments, the tests and this file. `.gitignore` keeps built decks, caches and the deck history out
  of the repository.

## 1.25.1 - a team that's joined up, a plan that leads to the ask (2026-10-30)

The two plainest templates in the gallery come alive, and a pass over five more decks found two colours that weren't
on the palette.

- **A team row is one team.** The row used to be three portraits with empty space between them. Now:
  - A lit rail joins each portrait to the next, and light runs along it left to right.
  - On dark looks each ring breathes once its person has arrived.
  - With six across, the rings nearly touch and the row carries it alone, so there are no rails.
  - A row with no note under it stands mid-stage instead of hanging from the headline with the lower third empty.
- **A plan of rows leads to the ask.** A lit spine runs from each step's ring to the next, and on into the ask, with
  light travelling down it toward the decision. The rules between rows now start at the words, so the ring column
  belongs to the spine. On dark looks each ring breathes like a station on a line.
- **Two colours are back on the palette.**
  - A rebuilt access deck flagged #1C1C1C six times: the screenshot callout chip's gradient. It is now a Dark Grey sheen
    over black.
  - On a light look, the risk box faded to #FBF3F3. It now fades to Risk Red lifted to a blush.
  - Both were outside the gallery's reach: its capture has no callouts, and its attack path is on dark.
- **Five more decks, no other studio faults.** An access deck, an enablement deck, an RFI deck, a Portuguese pitch
  and a competitive deck were built without a PowerPoint render. All are ready apart from one deck's "Cato SASE Cloud" naming, which stays as
  chosen. Their other warnings are about their own copy and running order.

## 1.25.0 - no lonely last word, and three more rebuilds (2026-10-30)

Across ten rebuilt decks, 39% of the headlines that wrapped and 47% of the short texts ended on a line with one word
on it: "POV deals made up nearly 40% of Q3 / bookings". A designer would never set it that way, and it was the most
common thing that made a slide look generated.

- **A headline of two or three lines sets as even lines.** "POV deals made / up nearly 40% of / Q3 bookings" and
  "AMER and EMEA carry the / ACV; APJ runs the most POVs" now share their weight across the lines.
- **A short text whose last line is a single word, or under 40% of its box, is evened out too.** Labels, leads and
  captions of up to four lines are covered. Text of five lines and more is a column, and it keeps its box.
- **The frosted statement evens its lines too.** It sets its own lines so the blurred letters under the glass line
  up, which meant balancing never reached it. "Securing it shouldn't / be hard" left two words under the band. It
  now reads "Securing it / shouldn't be hard", and the glass crosses a full last line.
- **The box is narrowed, not broken.** Balancing narrows the text box to the width where its lines come out even, so
  every line stays one editable paragraph with no hard breaks. A centred box narrows about its centre and a
  right-aligned one about its right edge.
- **It stops where it would do harm.**
  - A box is never narrower than its longest word, and a word already wider than its box keeps the box. The first
    version halved an agenda item to "The / converged / platform".
  - A box keeps its width when narrowing would move no word. Otherwise it only puts the text on PowerPoint's
    breaking point, and "Microsoft" broke.
  - The narrowed box keeps PowerPoint's end allowance (1.24.0) as room.
  - Bullets and tracked capitals keep their box, and `text(..., balance=False)` opts any box out.
- **Measured on the same two decks** (SE QBR, Model Armor):
  - Headlines ending on one word: 21 of 39 before, 1 now. The one left is a 54pt closing whose only three-line break
    ends on "definitions".
  - Short texts ending on one word: 42 of 104 before, 21 now. The rest are two-word labels ("Microsoft / Copilot")
    or a long last word in a box whose paragraphs share one width.
  - Both decks render ready with no failures.

I also rebuilt three older decks with today's studio: a PoV-results deck (Obsidian, 29 slides), a bank's technical
deck (Boardroom, 27) and a competitive deck (Aurora, 30). Their copy is unchanged. The competitive deck came out
ready. The other two turned up five studio faults, now fixed below. The PoV deck keeps only its "Cato SASE Cloud"
naming, as chosen.

- **A bento feature title that wraps keeps room for its two lines.** The bank deck's bento feature tile failed: the body is fitted first, and it kept room for one title line only. Once 1.24.0's
  measurements let the 17pt body fit in three lines, "Patented agentic protection" was left 0.67in and overflowed
  at its 21pt floor. When a title won't fit on one line, the body now leaves room for two title lines at that floor.
- **A build-step run is one beat.** The PoV deck tells its four requirements as one rollout over four build steps, each
  Morphing into the next, and QA warned twice about "three 'build_step' slides in a row". That's how the archetype is
  meant to be used. A run of build steps no longer counts as repetition, and variety counts it once. Three slides of
  any other archetype in a row still warn.
- **One reference page after the close needs no divider.** The PoV deck ends on a table of site addressing kicked
  "Appendix · PoV site design" after its closing, and QA said the deck didn't end on a closing. When every slide after
  the last closing or cta starts its kicker with Appendix (or is marked `appendix: true`), those slides are now the
  appendix. They have no index, and each links back to the close: "← Back to the close". Like any appendix, they
  arrive on a quick fade and sit outside the story checks. A slide after the close that isn't marked stays part of
  the story, and the warning still holds.
- **A tight sequence keeps its notes and labels apart.** The bank deck's sequences are tightened to fit, to about 0.77 of their
  natural height. In a tightened row each message label rises 0.035in above its row, into the note pill above it:
  "Decrypt TLS" sat on "Inspect request", and "Scan & classify" sat on "Verdict". The band marking the Outpost has
  its dashed edge halfway across a gap, where a label centred in that gap also sits, so the edge ran through every
  "Response". Now:
  - A note pill rises as far as the label below it, and its lifeline breaks around it.
  - A label on the band's edge moves to the wider side of its gap, dropping to the 10.5pt floor when only that fits.
  - With the rim fix below, the bank deck's render warnings about lines crossing text fall from 14 to 3. The three left are
    "Response" labels set close under the lit arrow of the row above, which is how a row tightened to 0.77 reads.
- **A node's own rim isn't a line through its title.** On the bank deck's topology slides, "AZ 1" sits 0.02in under its lit
  node's top edge. The render check reads a strip 0.02in around the words, so it took that rim for a line through
  them: six warnings on one slide, and one more on "Proxy Connector". The check now stays inside the text's own
  container, whose border frames the words. A text without a container is read as before.

## 1.24.1 - three older decks, and links from the story into the appendix (2026-10-30)

I rebuilt three decks built on Oct 21 with today's studio: a customer pitch (Aurora, 14 slides), Packets to Prompts
(Obsidian roundtable, 16) and the French customer webinar (Pulse, 25). Their copy is unchanged. Packets to Prompts
came out ready to present. The other two each had a studio fault, now fixed, and all three keep some voice warnings
on their own copy.

- **A long ask kicker takes two lines.** The climb's ask kicker is set in tracked capitals. "YOUR DECISION TODAY"
  measures 2.2in at 11pt, and the disc is 1.8in across inside, so the kicker wrapped into the ask below it. A kicker
  that doesn't fit on one line now sets on two lines at 10.5pt, and the ask moves down under it. A step's owner or
  date that wraps is now evened out ("Cato engineering / with the customer's IT"), not left with one word on its own line
  (new `textfit.balanced_lines`).
- **Pulse's pine rings are a shade quieter.** On the webinar's demo slide, secondary text crossing a pine super ring
  rendered at 4.4:1, because the band's lit edge came through at 42% opacity. The pine rings now draw at 36%, which
  keeps that text above 4.7:1, and the rings still carry the slide. The other surfaces were already clear.
- **A story slide can link to its detail.** A slide that names its appendix detail gets a footer link straight to
  those pages, for example "Detail in the appendix · 63–64 ›". The name can be the page's kicker after "Appendix ·"
  (`detail: AMER · Metric 6`) or an appendix slide's `id`. A name that matches no page is reported. With 1.24.0's
  index and back-links, the appendix can now be reached from the story, from its own index, and back again.

## 1.24.0 - text measured as PowerPoint sets it, and a linked appendix (2026-10-30)

The 82-slide SE QBR deck (Obsidian), rebuilt with today's studio. It had built clean in 1.20; now it failed eight
checks and raised 30 repetition warnings for its appendix of tables.

- **Text is measured the way PowerPoint sets it.** Compared against 1,264 text boxes PowerPoint read back from four
  decks, PowerPoint for Mac sets Archivo and Inter at their plain advance widths. It does not kern, because our runs
  carry no `kern` attribute, and it breaks lines on those advances. Its reported bounds add 0.2-0.27 em past the last
  glyph. That allowance is not ink and plays no part in wrapping.
  - textfit used to kern each line and then stretch it 3-5% per face. That was too narrow for a kerned pair: a
    "17.5" measured 7% short of what PowerPoint drew. It was too wide for a long line.
  - Widths are now unkerned advances plus a 0.1 em margin, so a box sized to its text never sits on the breaking
    point. This predicts 1,229 of PowerPoint's line breaks exactly, against 1,213 before.
  - `advance_pt` gives where the ink ends and `bounds_pt` gives PowerPoint's own bounds. `bounds_pt` lands within
    1.5% of every one-line calibration record, with a median error of 0.18%.
  - The read-back width check now allows the end allowance, so a "308" that fits its box no longer warns.
- **A row of four money stats keeps each value on one line.** The stat row's cards hold 2.09 in. of value at four
  across, and the row size had a 40pt floor, so "$15.64M" wrapped its "M" onto a line of its own: four failures on
  each of two slides. Both the cards and the glass variant now step down to 28pt, which puts this row at 36pt. A
  value too long even at 28pt is now reported instead of drawn broken.
- **An appendix is part of the deck's design, not a run of warnings.** A `section` after the closing titled
  Appendix, Anexo, Annexe or Anhang opens one; so does `appendix: true`, and `appendix: false` keeps a section of
  that name as an ordinary chapter. Everything from the divider to the end is reference:
  - **The divider becomes the appendix's index.** The chapter number and headline sit compactly over the progress
    rule. Below them, every page is filed by its kicker: `Appendix · AMER · Metric 6 · 1 of 2` goes under AMER as
    "Metric 6, 63-64", and pages with no group go under Reference. Up to four columns are set at the largest size
    that fits.
  - **Every entry is a native PowerPoint link to its page**, with a tooltip. Every page carries "↩ Appendix index"
    in its footer, and the index carries "← Back to the close". In the Q&A a presenter can open any table and get
    back.
  - **Appendix pages arrive on a 0.5s fade** unless Morph carries a pair. A click-triggered build plays on its own,
    so a page opened from the index is complete, and the progress line ends at the close.
  - **QA leaves the appendix out of the story checks**: repetition, variety and "ends on a closing". It reports the
    appendix instead ("31 reference pages after slide 50, 25 entries on its index, each page linked back"). Appendix
    pages get 1.4 times the word allowance, and the index's entries and page numbers are navigation, not words or
    claims to trace.

## 1.23.5 - title kickers and device screenshots (2026-10-30)

Two bugs the eleven CCE AI Security training decks worked around in their specs.

- **A title kicker keeps off the Cato logo.** The kicker stands 0.45in above the headline's first line, so a
  headline that filled its bottom-anchored box (three lines, or a box squeezed by objectives) lifted it to 0.84in,
  onto the hero logo at 0.6-1.05in. Any left-aligned hero could do it; the CCE decks hit it in Schematic, Pulse and
  Signal. With a kicker the headline's box now starts at 1.7in, so the kicker starts no higher than 1.25in, below the
  logo's clear space. With objectives as well, the headline may go to 30pt, the portal's floor. A headline that
  already left room is unchanged. QA could not see this, because the logo is layout art: the new
  `layout.logo_collision` check fails anything on a Title or Closing slide that reaches into the logo or its clear
  space.
- **`devices[].image` paths resolve** against the spec's folder like every other media path, and so do a layered
  device slide's `layers[].image`. A relative path no longer leaves "Screenshot to come" on the screen.

## 1.23.4 - two competitive decks and a stuck PowerPoint (2026-10-30)

The 33-slide Microsoft E7 and 31-slide Model Armor Aurora decks, rebuilt with today's studio (copy unchanged). Model
Armor had no failures but seven warnings; E7 never reached its report.

- **A stuck PowerPoint no longer costs the whole report.** E7's read-back hung for 15 minutes and the timeout killed
  the build after the PDF and renders were already written. A PowerPoint call that stops answering now raises
  `PowerPointTimeout`. A hung read-back becomes a `motion.readback` warning (what went unchecked, and to rebuild once
  PowerPoint is free). A hung PDF export becomes a `render.powerpoint` warning and skips the read-back and movie.
  Each timed-out job closes only its own staged copy, by name, so a deck someone has open in PowerPoint stays open.
  The same deck rebuilt with nothing else in PowerPoint read back in 3 minutes.
- **A tightened sequence row shares its air.** Below 0.34in a row set its arrow at its foot, so the arrow above ran
  along the next label's top and lit arrows' glow ran behind the words (five warnings on two slides). A tight row
  now splits its air evenly above and below the words. Its label drops to the 10.5pt floor in a box its line just
  fills (0.18in), and its lit arrows' glow reaches no further than that air. Rows of 0.34in and up are unchanged.

## 1.23.3 - a Portuguese deck and an RFI deck (2026-10-30)

A 25-slide Aurora pitch in Brazilian Portuguese and a 35-slide Signal RFI deck from October, rebuilt with today's
studio (copy unchanged): 2 and 10 failures, now none. Portuguese runs longer than English, which is what found most
of these.

- **The hive measures its words before it is chosen.** Five capabilities with RFI-length lines overflowed their
  cells at 10.5pt. Signal now leads with the hive only when every name and line fits inside the walls at the
  smallest sizes (`hive.words_fit`); otherwise the capabilities keep the grid. Asked for by name, a hive that
  cannot hold its words is drawn as the grid with a warning.
- **The climb's destination grows for a long ask** (2.5in to 2.9in) and the ask may take four lines at 13pt;
  Aurora chooses the climb only when the ask fits it.
- **The hero big number** gave its number a fixed 2.7in, so a three-line context ran into the source line; the
  number now takes what the label and context leave above the source (down to its 96pt floor).
- **A full table ends clear of its source.** Seven rows filled the table's 4.1in of room, so the panel's padded
  edge ran along the source words (2.3:1 behind 'Source'). With a source, the table now leaves 0.16in for it.

## 1.23.2 - more real decks: Signal and Pulse (2026-10-30)

A 44-slide Signal deck and a 12-slide Pulse training deck from October, rebuilt with today's studio (their copy
unchanged). The Pulse deck was clean; the Signal deck had 23 failures and 66 warnings, now 10 and 28 - the 10 are
the deck's own "Cato SASE Cloud" (`brand.naming`), the rest its copy. Signal's new hive took the deck's four
capabilities without a change.

- **Morph and an entrance on one shape.** Pairing slide N+1 with slide N renames N's parts for Morph after N's
  own arrivals were settled, so in a run of three build steps the middle slide's stepper both Morphed in and faded
  in (38 `motion.plan` warnings). A last pass now reconciles every Morph slide with the names it really shares.
- **Layer chips** that wrap ("Analyst workbench with AI assistance") get the smaller size and a chip deep enough
  for two lines; PowerPoint set them 0.40in tall in 0.33in.
- **The isometric stack and glass layers** keep their words beside their plates while they fit, widen the column
  into the room before the plates when that brings an item list onto one line, and otherwise spread the rows down
  the slide on their own pitch with the leaders angling in - five layers of long lists overlapped the next title.
- **A bento feature number** too long to sit beside the tile's ring ("0.057%") drops below it instead of breaking
  across lines.

## 1.23.1 - what rebuilding real decks found (2026-10-29)

Three October decks (a 30-slide Aurora competitive brief, a 29-slide Obsidian results deck, a 27-slide Boardroom
technical deep dive) were rebuilt with today's studio. Their own copy is unchanged; what the studio did with it:

- **A rotated statement layout too narrow for its words.** `rule` sets the statement 9in wide; a sixteen-word
  statement that fits `ring` at 40pt overflowed it. When the deck's rotation (not the spec) picks the layout and the
  words do not fit it, the statement steps to `ring` or `centered`. Asked for by name, the layout is kept.
- **A dense sequence ran into the legend and the footer.** Rows became 0.3in in 1.6 (clear air between label and
  arrow), and a 20-row data-capture flow no longer fitted at the 0.88 floor. Dense sequences now tighten to 0.76,
  the arrow moving to the row's foot so the label keeps what air it can, and the build warns that the diagram
  "fits only tightened - it reads better split across two slides".
- **The climb** let an owner that wraps ("Cato engineers and your architects") run past a two-line cap, and a long
  step name past its fixed box; both are sized to their words now.
- **The isometric orbit with a lead** drew its dotted left edge through a long lead paragraph; with a lead the orbit
  is a little smaller and the lead ends short of it.
- **Diagram subtitles on glass** used the muted grey whenever it passed against the panel's recorded colour; glass
  shows the atmosphere through it, lighter than that, so on glass they take the secondary grey (4.1:1 -> passes).
- **Frosted glass on dark looks is a touch deeper** (14% toward black before the sheen), so secondary text on it
  keeps 4.5:1 where Aurora's light fields are brightest (a topology subtitle read 4.1:1).

## 1.23.0 - the climb (2026-10-29)

- **`cta` `variant: climb`** (`archetypes/climb.py`; on request, and Aurora's own form - the pitch look ends on an
  ask): the next steps are plates in the look's material rising left to right like a staircase - number, name,
  owner and date, and a line - and the `ask` waits at the top as a lit destination disc. An ask written as
  "Decision today: approve the pilot" is set as a small kicker over the decision itself. A lit edge runs along every
  tread, up each riser and into the disc; the steps rise on the beat, the edge draws up the stairs, the decision
  lands last with a breathing halo, and light keeps climbing. Owner and date share a line, or take a line each
  rather than wrap mid-phrase. 1-4 steps; without an `ask` there is nothing to climb to, so the columns stay.

## 1.22.0 - time on the planet's edge (2026-10-29)

- **`timeline` `variant: horizon`** (`archetypes/planet.py`; on request, and the Horizon look's own form): the
  events stand on the lit limb of a planet that curves gently across the slide - the dates large in the sky above the
  edge, the names and lines on the ground below it. A faint glow lies on the ground under the edge and fades into the
  slide, a soft band of atmosphere hangs over the limb, and the lit event breathes. The limb draws from the past to
  the present with each event landing as the edge reaches it (one per click in click mode), and light keeps
  travelling it. Names alone sit a little lower, so the slide stays centred. 3-6 events; an exposure `span` keeps the
  axis (with a warning when the horizon was asked for).

## 1.21.0 - the team round the customer (2026-10-29)

- **`team` `variant: fan`** (on request, and Horizon's own form - the kick-off look introduces the team): the
  customer (`customer:`, else "You") is a lit disc on the left with a breathing halo; the people fan out on an arc
  that bows away from them, each portrait (the user's photograph, or initials - never a stock or generated face)
  joined to the customer by a line that light runs in along. Names, roles and addresses sit beside the portraits, so
  no line crosses a word; on a crowded arc the address joins the role's line. The note on how the team works sits
  under the customer. 2-6 people; the customer arrives first, then each person down the arc with their line.
- **Fix:** team email addresses (row and fan) take the readable accent; the pale accent read at 1.8:1 on white.

## 1.20.0 - the hive (2026-10-29)

- **`capability_grid` `variant: hive`** (`archetypes/hive.py`; on request, and Signal's own form): the capabilities
  as cells of one honeycomb. Flat-topped hexagons in the look's own panel material (real frosted glass, metal,
  drafted paper, raised relief cells, lifted cards) interlock in a strip that steps up and down, so the cells share
  their walls the way the services share the platform. Each cell holds its icon, name and line inside the slanted
  walls; one type size per role across the hive. The lit capability is a deep green cell with a lit rim and a
  breathing halo. One outline runs round the whole hive (every wall only one cell owns, chained into a loop) and
  light travels it. Cells set in left to right; consecutive hives Morph cell to cell. 3-6 capabilities: seven or
  eight keep the grid (with a warning when the hive was asked for; quietly in Signal).
- **Panels take any preset outline** (`canvas.panel(prst=, adj=)`): the look's material, its real frost and the
  Relief raise now follow a hexagon (or any preset) as well as a rounded rectangle.

## 1.19.0 - every look leads with its own form (2026-10-29)

- **Signature forms for the seven looks that had none** (`Look.variants`): Obsidian puts the platform on an
  isometric orbit (`orbit: iso`), Daylight sets its first statement under frosted glass (`statement: frost`),
  Editorial lifts a percentage out of the whole (`big_number: slice`), Boardroom sets its numbers on glass
  (`stat_row: glass`), Graphite stands the engine on a pedestal in its beam (`hub_spoke: beacon`), Schematic draws
  its loops and mergers on the isometric board (`cycle: iso`, `converge: lock`), and Brief shows where we are at a
  glance (`roadmap: gauge`, `cycle: rim`). Every look now has at least one (references/looks.md).
- **A look's form waits for content that suits it** (`FITS` in `archetypes/base.py`). Beacon and the isometric orbit
  hold six parts, so a hub or orbit of eight keeps its usual layout and every part instead of dropping two; a gauge
  or lit rim says "we are here", so it needs a `current` phase or a `highlight` stage rather than inventing one; a
  lock needs two or four inputs; a perspective road gives way to milestones. It falls back quietly; `variant:` still
  asks for the form and is told what it cannot take.
- **Cross-look audit of the 23 forms from 1.12-1.18** in Relief, Graphite, Brief and Schematic. Fixed: on light
  looks the isometric map's name chips are near-opaque, so a lit link no longer shows through the names; on glass
  stat cards the index and source take the text colours, readable over the orbs' light in every look (Relief and
  Graphite failed contrast). The plain stat cards' source lines take the secondary text colour too: Brief's satin
  cards shade toward the foot, where the muted grey read at 4.4:1.
- **Fix:** a `statement` asked for as `sonar` or `frost` over a motion `background` no longer fails; like `paper`,
  the drawn forms step aside for the motion and the statement is set as `ring`.
- **`statement` `frost` without an attribution** is a slim glass strip just past the covered letters, not the
  attribution-deep band left mostly empty (seen when Daylight's first statement became frost).

## 1.18.0 - the network on the isometric ground (2026-10-29)

- **`topology` `projection: iso`** (`archetypes/isomap.py`; Isometric #8, #11, g3 I-5): the architecture told as a
  place. Zones are translucent plates on the isometric ground, side by side along one axis; each part is a flat pad
  with its icon standing on it and its name on a chip underneath (so a link passing behind never runs through the
  words). Links run only along the two isometric axes, turning one isometric corner, over a faint ground lattice; lit
  links carry traffic (both ways on `both`), the hero part glows and breathes. Positions come from zone membership
  (`zone:` on each node), not coordinates; each zone's name takes the first corner of its plate clear of every pad,
  name and other zone. Engineering drawings keep the flat `topology`. 3-9 nodes, up to 4 zones; links arrive by `step`.

## 1.17.0 - the two-sided mind map, the beacon, the loop knot (2026-10-24)

- **`tree` `variant: bilateral`** (Neobrutalism #185-#189, Diagrams #12-#16, g5): a mind map that fans both ways -
  the root at the centre, its children split left and right (by `side`, or the first half to the left), each side a
  tree growing outward, joined by S-curves that leave and land level like a fish skeleton. Light runs each lit link
  on its own, so it never crosses a box's words.
- **`hub_spoke` `variant: beacon`** (on request; Isometric #12, g3 I-6): one engine revealed as the centre of a
  system - a pedestal on the ground with a beam of light rising from it (its foot is the disc's front edge), the Ring
  floating in the beam, an isometric orbit with straight spokes to dots, and each spoke's card on frosted glass
  outside. The beam rises, the Ring appears, the spokes reach out; the beam breathes and light circles the orbit.
- **`statement` `variant: frost`** (on request; Glassmorphism #2, g4 G7): the words run under a band of frosted glass.
  The statement is set large as live text; a full-width glass band crosses the lower part of its last line, and the
  band's picture is the slide's atmosphere plus the covered letters themselves - drawn with the brand face where
  PowerPoint sets them (calibrated against its render: at display sizes no width correction, baseline at 0.916 of the
  size) and blurred by 7% of the cap height - so the letters run sharp into the glass and frosted under it. The
  picture's description carries the covered words; `render.clarity` knows these words run under glass on purpose.
- **`cycle` `variant: knot`** (on request; Cycle P1 #122-#127, g7 T3): every stage is one teardrop loop of thick
  gradient stroke (tangent in, round the far side, tangent out) and neighbouring legs cross at the centre - the
  stages as one inseparable fabric; the first leg is drawn again on top, so the last loop passes under it. Three,
  five or six stages only: four curled loops round a centre are never drawn, so four stages fall back to `rim`.

## 1.16.0 - real frosted glass, glass on green (2026-10-24)

- **Frosted glass** (`compose/frost.py`; Glassmorphism, g4 G1): every glass panel on a dark surface now shows the
  atmosphere behind it blurred. PowerPoint cannot blur what lies under a shape, so the studio composes the slide's
  atmosphere as PowerPoint draws it - the surface, the look's plates, the bloom and any orbs - blurs it, and places
  the panel's own crop beneath its tint and rim (Glass #21's method). Frost and tint form one group, so the panel
  still animates, Morphs and contains its words as one object. In Aurora the light fields glow through the panes; in
  Contour the contour lines stop at the glass. Light looks (lifted cards) and Signal (outline panels) are unchanged;
  a panel with nothing behind it to frost stays as it was.
- **`section` `variant: glass`** (on request; Aurora's chapter style; Glassmorphism 02, g4 G2): the chapter on a pane
  of glass over the green hero gradient, with light orbs in Highlight Green and Cato Green and deep ones in Forest and
  Dark Pine behind it. The pane is real frost - the orbs it covers show through blurred - lit from the top left with a
  Dark Pine shadow; a small sharp orb sits in front, the orbs breathe and chapter dots count the way through the deck.
- `canvas.to_front(el)`: a layout placeholder (the title) starts at the back of the slide; compositions that put a
  pane over the title's ground bring the title forward.

## 1.15.0 - lit-edge discs, the belt loop, devices at real size (2026-10-24)

- **`cycle` `variant: rim`** (on request; Cycle P2 #68-#73, g7 T2): slate discs on the corners of a soft plate, each
  with a rim of light on its inward edge; the current stage's rim is lit and glows, the rest stay quiet. On consecutive
  slides the lit rim Morphs round the loop ("we are here" in a lifecycle).
- **`cycle` `variant: belt`** (on request; Cycle P2 #104-#109, g7 T1): a band runs round every stage like a pulley
  belt, hugging each node and running on a straight tangent to the next; each stage owns its stretch (the current one
  lit), graphite nodes sit on top and light runs the whole belt.
- Cycle names now sit beside their own node and are sized to the room they have (never pushed back onto the node);
  a belt's top name sits above the band, clear of the headline.
- **`device` `crop: right`** (Mockups #20, #46, #47, g3 D-9): a laptop, browser, monitor or tablet larger than the half
  it sits in, bleeding off the right edge so the screen gets real size; the copy column stays left.
- **`process` `variant: serpentine`** (on request; Timeline 21 #77, 28 #24, g6 technique 5): the steps as one ribbon
  running up and down the slide in hairpin turns, a column per step; each turn folds (a darker inner band), a numbered
  puck marks where each step begins and its words sit beside its column. The ribbon draws step by step (one per click
  in click mode), then light runs its whole length.
- **Device colourways** (g3 D-10): the bezel follows the canvas - green clay on Dark Pine and green surfaces,
  porcelain on white, the Brand Hub neutral on black and charcoal.
- **`timeline`** (axis): in an auto build each event lands as the drawing axis reaches it (Keynote 22 #2-#4), so the
  axis takes its time and the events ride its front; click mode still brings them in one by one.

## 1.14.0 - the orbit on the ground, comets and sonar, numbers on glass (2026-10-24)

- **`orbit` `variant: iso`** (on request; Isometric #36-#38, g3 I-3): the platform a flat disc with the Ring lying on
  it, the orbit an isometric ellipse lit in a green ramp where the items sit and dotted behind, a node per item, and
  each item a numbered satellite that drops onto a translucent pad whose tail - and a dotted trajectory - points back
  at its node. The satellites fan down the right with their words beside them; light runs the lit arc.
- **Comet arcs** (`living.comets`; Keynote Neumorphic v1 #3, g8 idea 5): three thin arcs fading from tail to a bright
  head now turn round the `orbit` hub at mismatched paces, in opposite senses. No glow needed; a calm look keeps them
  still.
- **`statement` `variant: sonar`** (on request; Neumorphic v1 PPT #9, g8 idea 6; `living.sonar`): the words on the left
  and a signal going out from a lit point on the right - twelve broken concentric arcs that appear outward and ripple
  every seven seconds. For a statement about seeing or catching something; once per deck.
- **`roadmap` `variant: gauge`** (on request; 30-60-90 #29-#31, g6 technique 3, g9 idea 4): where we are, as a half
  dial. Done and current phases are filled segments, the rest are outlines; a needle (boxed on its pivot, so it turns
  about the hub) is wound back unseen, then swings to the current phase and settles - PowerPoint's own bounce on a
  spin (`p14:bounceEnd` on `animRot`, now written by the engine). In click mode it steps one phase per click. The
  current phase's detail sits under the hub and light runs the progress so far.
- **`stat_row` `variant: glass`** (on request; Pulse's own; Glass #12, g4 G5): numbers on panes of glass in front of
  two light orbs. Each pane hides what it covers and shows the orb behind it as a glow from the orb's own centre, under
  a tint and rim; a sharp orb sits in front of the last card. A stat with `trend` (values from the source) draws a
  sparkline with a lit end; without one the number takes the middle of the pane, and the lit card carries the Ring.

## 1.13.0 - the constellation, the cycle on the ground, glass panes (2026-10-24)

- **`hub_spoke` `variant: constellation`** (on request; Signal's own; Social Media #8, g3 S-1): the backbone as a
  living mesh. A plexus of points is seeded per deck across the slide and triangulated (Bowyer-Watson,
  `glyphs.delaunay`); only what connects to the platform stays, and no edge crosses a label. The platform glows at its
  heart with the Ring lit on it, the spokes sit on vertices, light runs along the mesh from spokes to the hub by the
  shortest way, and a few edges shimmer. The whole mesh is one freeform, so the slide stays light.
- **`cycle` `variant: iso`** (on request; Isometric #39-#44, g3 I-2): the stages are sectors of a ring lying on the
  isometric ground, a darker copy beneath for depth (no walls), the lit stage lifted over its own shadow, numerals
  lying on the plane (`isometricTopUp`), the Ring flat in the hole, names upright on ticks; sectors rise clockwise and
  light circles the ellipse.
- **`converge` `variant: lock`** (on request; Isometric #20 -> #23, g3 I-4): one platform plate on the isometric
  ground cut into quarters (four inputs) or halves (two). The parts fly in along isometric diagonals in a pinwheel,
  so none cross, and lock: the seams light, a rim wipes round the plate, the platform's name lands as a lit badge
  where the seams cross, then light circles the edge. Other counts are drawn as the bowtie.
- **`layers` `variant: glass`** (on request; Contour's own; Glass #14, g4 G4): sheets of glass in isometric view,
  drawn bottom-up. Each pane hides what it covers (a `useBgFill` cut of the background), shows the sheet beneath as
  a soft silhouette, and takes a tint lit from the top left and a rim; on dark looks each pane is lit from within
  (glass on black reads as a grey box otherwise). The lit layer glows; words hang on dotted leaders.

## 1.12.0 - roads into the distance, Device 2.0, the glass lens (2026-10-24)

The next batch from the infographic study (g3 D-1 to D-4, g4 G3, g6 roads), each verified in PowerPoint renders.

- **`roadmap` `variant: perspective`** (on request; Horizon's own; Timeline #36, #4, #49): time runs into the distance.
  A ghost road comes in from the near corner and winds off to a glow on the horizon, narrowing as it recedes; each
  phase is a pin that shrinks with distance, with a soft cast shadow. The words are placed by a small beam search over
  every phase's placings - beside the pin's head, or hung from a hairline stem rising out of it - scored against the
  road (sampled as a polygon), the pins and each other, and kept nearest their own pin. Pins drop in near to far and
  land with a bounce; light runs off toward the horizon.
- **`roadmap` `shape: switchback`** (Timeline #17, #18, #53, #69): a hairpin road down the left half, one run per
  phase read top to bottom, the phases' words in a column beside their runs. Road or groove; the road wipes in from
  the top.
- **Device 2.0** (Mockups; g3 D-1 to D-4): `device` gains `monitor` (16:10 on a stand and foot) and `tablet` (upright
  4:3, rounded screen) kinds; every device stands on a **contact shadow** tinted with the canvas hue (a wide ambient
  pool and a tight core; floating devices hover above theirs). Phones and tablets take an **`angle`**
  (`three_quarter_left`, `three_quarter_right`, `tilt`, `flat`): bezel, screen and glare share one `scene3d` camera, a
  flat plane in perspective with no depth or bevel, so they stay registered. **`devices:`** places two or three on one
  ground line back to front (monitor, tablet, phone - one experience across form factors); **`layout: fan`** fans 2-4
  screens like cards, each copy behind shifted and turned about its lower-left corner and shaded, with numbered chips
  where the fan opens. Screens are named per device, so a fan never Morph-pairs with the next slide by accident.
  **`layout: layers`** (g3 D-5, Mockups #10, #17): the phone or tablet lies flat on the ground plane and 2-4
  translucent layers (a screenshot or a lit tint, rimmed) float above it at even gaps, each named on a leader to the
  right; device and layers share one isometric camera, and the layers lift off the device one by one.
- **`hub_spoke` `variant: lens`** (on request; Aurora's own; Glass #15-#20, g4 G3): the spokes are lit discs on a
  ring, and a frosted polygon with a flat side facing each disc covers their inner third. What the glass covers shows
  through it blurred: each disc's covered part is clipped to the glass (Sutherland-Hodgman) and softened, over the
  slide's own background cut out beneath (`useBgFill`), so the frost is real rather than a grey box. Numbers sit on
  the glass at each disc, the platform at the heart, light circles inside the rim.
- **`big_number` `variant: slice`** (on request; Glass #35, g4 G6): a percentage as a share lifted out of the whole -
  a lit disc, the share cut from it and pulled out along its bisector as a glass wedge (its colour blurred inside over
  the slide's background, tint, lit rim), the number on a leader beside it. The wedge glides out of the disc; light
  circles the whole. A value that is not a percentage keeps the original split layout.
- QA: a ghost freeform that winds across its box (the perspective road) no longer counts as the background of every
  word inside that box; `render.clarity` judges those words by pixels.

## 1.11.0 - the wow pass: the gallery's weakest slides rebuilt (2026-10-24)

An audit of every gallery slide and every layout variant in PowerPoint renders found the compositions that read as
templates. They were rebuilt:

- **`stat_row`**: each number on its own card in the look's material (glass, relief, lift ...), one type size for
  the set, an index, a lit rule drawn under the number, the source at the card's foot; a `highlight` stat gets the lit
  feature card and the Ring. Cards are sized to their content and centred, so the slide never ends halfway down.
- **`quote`**: the type is set by length (52 pt for a short line, down to 32 pt for a long one) and the whole block sits
  on the optical centre; the attribution follows a short lit rule.
- **`case_study`**: a journey. Challenge and approach on cards joined by lit links whose light runs into the outcome,
  the one lit card, where the results are set large.
- **`comparison`** (panel): the old way gets the same frame, ghosted - a dashed outline with nothing lit inside.
- **`section`** (type): the chapter number drawn in outline at 215 pt, standing on the progress rule
  (`canvas.outline_text`), drifting a fraction while the title is read.
- **`statement` `variant: paper`** (on request; Momentum's own): the Parallax bundle's paper cut. The slide's background
  becomes a brand plate and six slanted layers cut from it (`useBgFill`, `canvas.paper`) show only as soft shadows at
  rest; in the show they part once and keep breathing, each carrying its slice of the image. The words sit on top, so
  print and static renders always read.
- **`section` `variant: chevrons`** (on request; Momentum's own, for every chapter): four paper chevrons cut from the
  background (Parallax s12) fly in from the left nearest first, then breathe on a scale ramp; the chapter's words sit
  on the nearest layer. A look's preferred chapter style holds for every divider (dividers stay one style per deck).
- **`agenda`** (tiles): the chapter we are in is the one lit tile.
- **`calendar` archetype** (the 56th; Calendar 2026 #1, #37, #85): a real month with the plan on it - change windows
  as lit bars behind the days, a freeze in Risk, milestones ringed, workshops dotted, each named in a date-ordered
  rail. The month lands, then each event in date order wipes or rings in as the rail names it. Days and event dates are
  exempt from the number-traceability check (they are the frame, not claims).
- **`layers` `explode: true`** (Isometric #22, Mockups #10): a slide before the stack shows the platform as one closed
  block of plates; the deck's Morph then opens it into the labelled stack ("open the platform").
- **Native bounce** (`Effect(bounce=n)`): PowerPoint's own p14 "Bounce end", written as PowerPoint writes it, with a
  plain fallback timing; verified by a movie export (the landing overshoots and settles). Map countries now drop into
  place west to east and bounce; acronym letters drop onto their cards. Calm looks land without it.
- **`cycle` `variant: dish`** (on request; g4 N10): one moulded dish divided by straight spokes into the stages,
  numbered in their sectors and named outside the rim; the lit stage's sector is tinted and rimmed, light circles the
  rim. Without a lead the dish takes the centre.
- **`roadmap` `shape: steps`** (Timeline #2, #67): the road (or the groove) climbs as a stair with rounded risers, a
  tread per phase, its words under the tread.
- **`acronym` archetype** (the 55th; SWOT #17, McKinsey #5): an acronym unpacked letter by letter - each letter large
  on its own card in the look's material with a lit rule, its term and a line on what it means; the letters rise one
  beat apart and spell the word; a `highlight` letter gets the lit card.
- **`cycle` `variant: infinity`** (on request; Relief's own, g4 N7): the stages sit on a figure eight around the platform
  at its crossing, light rides the eight forever; in Relief the eight is a groove pressed into the surface.
- **`big_number` `variant: terraces`** (on request; Relief's own, g4 N6): the number at the centre of five ripple
  terraces that rise from the outside in, then breathe at five different periods.
- **`before_after`**: on the fragmented slide a few tools raise their own Risk alert lights, flickering out of
  step; on the converged slide they are gone.
- **`ring_list`**: a short list takes more room per point and sits centred; with nothing beside it the Ring runs as a
  tone-on-tone super-graphic off the right edge. **`zoom_focus`** tiles set their words at the foot, larger, with the
  Ring on the focus tile. **Faders** take generous slots.
- **Charts**: the quiet bars of a highlighted column chart are Moss (006F53) on dark and Soft Green (7BCF91) on white,
  rather than grey bricks. **`layers`** on white: the chips are white cards on the Pale Grey bars.
- **Tables (bug fix)**: the highlighted header was green text on its green cell (unreadable on white) and plain
  headers were muted grey on grey (3.5:1). Headers now take the ink for their fill. Table cells were invisible to
  contrast QA (a table is one graphic frame); the composers now record each kind of cell's text and fill
  (`meta.cells`) and `text.contrast` checks them.
- **Glass** is lit from the top left (g4 G1): a diagonal body and a rim that catches the light and dies by the far corner.
- **Living light** never pulses in step: halos breathe and packets rest for mismatched periods (`living.MISMATCH`).
- `tests/test_wow_pass.py`.

## 1.10.0 - Relief's controls: the dial, the faders and the groove road (2026-10-24)

Three more recipes from the Neumorphic notes (g4 N4, N5, N8), in `compose/archetypes/relief.py`. They are drawn in the
Relief material in the Relief look and in the panel colour in every other look:

- **`ring_stats` `variant: dial`.** Each value is a native two-point doughnut (editable in PowerPoint; hole 86%,
  remainder open) in a pressed dial set into a raised ring plate. A dome knob covers the arc's flat start, the value
  sits in the hole, and light runs up to it. Plates rise on the 250 ms beat and the doughnut wheels round.
- **`ring_stats` `variant: faders`** (2-8 values) and **`range_bars` `variant: faders`.** Pressed tracks stand on a
  floor line with a lit level (or span) inside. Values get a dome cap that glides up with the level; ranges get a
  round scale (0, 100, 200, 300 rather than 71.5) with faint gridlines. Only the highlighted value is lit.
- **`roadmap` `variant: groove`.** The road is pressed into the surface: a freeform channel (the path's outline,
  offset and closed with round ends, so it takes an inner shadow a stroke cannot). Its milestones are dished buttons:
  a raised pill with a pressed well that lights, done in Moss and current in the lit green, as the light reaches it.
  It works for phases (the road) and for 5-12 `milestones` (the racetrack); in the Relief look every road is grooved.
- **On-request variants** (`base.EXPLICIT`) never rotate in, so older decks keep their layouts: `dial`, `faders`,
  `groove` and `racetrack` are used when a slide asks or when the look prefers them. **`Look.variants`** gives a
  look its own forms on first use; Relief prefers dial, faders and groove.
- `fx.dome()` for knobs and caps; `fx.pressed(size=)` for long grooves. A steep gradient under a label reads as a line
  to `render.clarity`, so lit button faces use the shaded accent.
- `tests/test_relief_controls.py`; `tests/test_variety.py` now builds every on-request variant in all 14 looks.

## 1.9.0 - from the study's notes: Relief, the tree and the racetrack (2026-10-24)

The next batch of ideas catalogued in `reference/library3/notes` (`references/infographic-study.md`), built:

- **Relief look** (the fourteenth; Neumorphic bundle). Parts are the surface itself, raised or pressed by light:
  - `canvas.raised()`: two copies of one shape in a group, a dark shadow down-right on the back and a light one
    up-left on the front (PowerPoint allows one outer shadow per shape); `fx.relief_sizes` scales the shadows to
    the part, from the bundle's buttons (14/9 pt) to its plates (19/13 pt). One group, so it animates and morphs
    as one shape.
  - `canvas.pressed()`: wells, sockets and tracks under an inner shadow from the top left.
  - Pine relief on Dark Pine; with `meta.theme: light` the porcelain form on Pale Grey. New `Look.rhythm_light`
    and `looks.hero_surface()` let a look carry a light form.
  - Hero `relief`: the Ring on four ripple terraces that press up on the 250 ms beat and breathe.
  - Panels everywhere become raised plates; `switchboard` presses its off switches into the surface.
- **`tree` archetype** (`compose/archetypes/hierarchy.py`; Organizational and Neobrutalism org charts). A nested
  `root` or flat `nodes` with parent ids, up to 4 levels and 24 nodes:
  - Top-down with rounded-elbow bus connectors. Levels that no longer fit side by side stack on rails under
    their row's box (the cut level is chosen per tree), so 9-12 leaves stay legible.
  - `variant: right` draws a bracket tree left to right.
  - `highlight` lights the path from the root to one node: neon links, the target lit with a halo, light running
    the path. Titles are sized once per level, so boxes never drift.
  - Aliases `org_chart`, `org`, `hierarchy`, `governance`, `escalation`.
- **Racetrack roadmap** (Timeline #57, #65/#66). `roadmap` with `milestones` (5-12) runs out along the top row,
  turns, and comes back along the bottom: chips in sockets on the road, words above and below, the current one
  lit. The road draws in its direction of travel, each chip presses in as the road reaches it, then light runs
  the road. Optional `lead` sits in the infield. It is tagged `roadmap:racetrack` and gets a reading-slide word
  allowance (as do `gantt` and `tree`).
- Spec validation accepts either-or required fields (`phases|milestones`, `root|nodes`).
- `tests/test_relief_tree_racetrack.py`; the gallery adds a tree and a racetrack, and every archetype passes QA with
  no warnings in all 14 looks.

## 1.8.0 - the infographic study: real shapes, real places, real plans (2026-10-23)

Robin added the **Infographics** and **Vector** bundles to `Reference Presentations`. All of them were read
(`references/infographic-study.md`):

- 190 PowerPoint decks, 11,669 slides. 3,818 unique designs were found by geometry fingerprint and every one
  was rendered through PowerPoint.
- 94 Keynote decks, 5,291 slides. Keynote was driven for PDFs and transitions; the `.iwa` streams were decoded
  for build effects.
- 318 Illustrator files, 2,024 artboards. 20 had no PDF content, so their art streams were decompressed and
  drawn.
- 128 flags, 862 colour schemes and the readmes.

Seven parallel reviews catalogued every design family. The studio changed as follows.

### Added
- **Glyph kit** (`compose/glyphs.py`). 89% of the bundles' designs are freeform paths. The kit is a `Pen` (lines,
  cubic curves, arcs, subpaths) plus parametric pieces: annular sectors, iris blades, swirl blades, petals,
  elbow arrows, funnel tiers, iso plates, pins and smooth paths.
  - `glyph()` draws a piece in the studio's material: shaded fill, a cut stroke in the surface colour
    (`cut_color` keeps it on palette over gradients), soft depth or light.
  - `stroke()` draws open strokes with gradients and glow. `ramp()` steps the item colours down a green ramp
    that stays distinct from any surface.
- **Real geography** (`assets/geo/`, `compose/geo.py`, `analyse/maps.py`). 172 named countries in true lon/lat
  (534 KB), 216 cities, regions (EMEA, APAC, Americas) and areas.
  - Built from the licensed bundle's world map: an isotropic Mercator, inverse-projected.
  - Its drift was measured and corrected in two passes. 223 country extents bring the mean error from 0.46° to
    0.15°; 216 city anchors put every city inside its country or within 0.1° of its coast.
  - Views can be a named region, `auto`, or any `[w, e, s, n]`. Each slide is re-projected (Miller), clipped and
    simplified to its scale.
- **Seven archetypes** (53 in all):
  - **`map`**: solid, dotted-halftone or outline land. Lit countries and regions, sites by city name, hub
    rings, routes with travelling light, label chips that avoid each other and the routes, and cropped land
    that dissolves at the frame. There is a side layout with sourced stats.
  - **`gantt`**: weeks by workstreams. Bars by state (done, active, planned, risk), phases, milestones and a
    today line. It warns on overlapping bars and on labels with no room.
  - **`single_pass`**: one cable looping once through each engine, with light circling every loop.
  - **`converge`**: `bowtie` (inputs narrow as beams into the hub, outcomes fan out) and `spiral` (tails sweep
    into the Ring).
  - **`funnel`**, **`maturity`** (staircase, "we are here", target) and **`switchboard`** (the 'on' knobs slide
    home and light up).
- **Nine layout variants** (sixteen archetypes now have variants): `cycle` `aperture | swirl`, `timeline` `wave`,
  `roadmap` `road`, `ring_stats` `radial | arc`, `layers` `stack`, `hub_spoke` `branches`, and `converge`'s two.
  Archetypes that gain variants in 1.8 keep the original layout on first use (`base.FIRST_KEEPS_ORIGINAL`), so
  rebuilding an older deck does not change it.
- **Native chart techniques from the Excel deck**, all still editable in Excel:
  - `chart.style: fade`: bars and areas dissolve to the floor.
  - `chart.style: lollipop`: invisible bars plus a 100% minus error bar with an oval head. Value labels are
    offset per point, the legend is drawn, and bar lollipops read top-down.
  - `chart.type: butterfly`: the first series is mirrored left, labels stay unsigned and categories read
    top-down.
- **`glide` entrance**: a fade while a part slides home from an x/y offset (the bundles' signature arrival).
  It reads back as Ascend and becomes a fade in the fades-only looks. The new archetypes build on the bundles'
  250 ms beat.
- **Study tooling**: `cps.analyse.infographics` (`skeletons`, `render`, `scan`, `keynote`, `vector`, including a
  Snappy decoder for Keynote and an AI-art-to-SVG renderer), `cps.analyse.maps` and `cps.analyse.coverage`.
  The coverage ledger has one row per source file and proves that every design (strict fingerprint, freeform
  paths included) has a rendered slide. Outputs live in the project's `reference/library3/`, never in the skill.
- `tests/test_infographics.py` covers geography accuracy, map styles in five looks, swirl and iris tiling, the
  four-arm rule, the `glide` XML, first-use stability, gantt warnings and the chart styles in four looks.
  The gallery adds the seven archetypes, and every archetype and variant passes QA with no warnings in all 13
  looks.

### Rules
- **Never four curled arms.** Four rotationally symmetric hooked or curled arms can read as a swastika. The
  diagrams bundle has such a family. `cycle` swirl and `converge` spiral fall back at four items, and new
  radial glyphs follow the rule.
- Infographic craft is written into `visual-design-rules.md`: two-stop single-hue gradients, fade to 0% alpha,
  cuts in the surface colour, small tinted shadows, a ramp not a rainbow, direct labels.

### Notes
- The map geometry derives from Robin's licensed bundle. Swap in Natural Earth outlines before sharing the
  skill beyond that licence; the builder takes any named lon/lat polygons.
- Catalogued but not built (exact recipes in `reference/library3/notes/`):
  - the Relief (neumorphic) look and the frosted-glass upgrade;
  - the parallax paper-cut reveal;
  - the exploded iso stack with Morph, and device 2.0;
  - tree, org chart and mind map, and acronym;
  - the calendar cutover, racetrack road, loop knot, belt-loop cycle and constellation mesh.

## 1.7.0 - variety: decks that feel made for their brief (2026-10-23)

Fourteen decks built in October shared one shape: every pitch deck in Aurora, every executive deck in Obsidian,
the same "title, exec summary, statement, agenda ... table, CTA, closing" running order, one geometry per
archetype and the same copy habits (`references/variety.md`).

### Added
- **Layout variants** for the nine most used compositions, picked by the deck's seed (`meta.seed`, else its
  title): section `ring | split | type`, statement `ring | centered | rule`, big_number `split | hero | stacked`,
  quote `left | centered`, process `row | column`, pillars `columns | rows`, comparison `panel | pairs`, agenda
  `list | tiles`, cta `columns | rows`. Chapter dividers keep one style per deck; content compositions rotate,
  so an archetype used twice never repeats its layout back to back. Rebuilds are stable; a slide's `variant`
  fixes one. The manifest records each slide's variant; `archetypes.md` lists them.
- **Several arcs per mode** (`plan.ARC_SHAPES`, 16 in all): executive `pyramid | decision-memo | exposure-first`,
  pitch `situation-complication | proof-first | question-led`, keynote `tension-release | three-acts | manifesto`,
  strategy `options-to-decision | from-to`, technical `progressive-disclosure | request-journey | build-it-up`,
  training `concept-to-practice | case-first`. `meta.arc` records the one a deck follows.
- **Deck history** (`cps/variety.py`, `state/history.jsonl`): every CLI build records its fingerprint (look, arc,
  running order, variants, opening and close, title shape). `./cps plan` suggests the arc whose running order
  reads least like the last three decks of the mode and a look not used in the last three decks, and lists the
  alternatives; `./cps plan --skeleton` rotates each beat's candidates instead of always taking the first.
  `./cps history [--import FOLDER]` lists recent decks and learns from earlier builds (the 18 real decks in
  `work/` were imported; smoke tests and the skill's own examples are skipped).
- **`variety.recent`** QA: a running order 70% or more like a recent deck, the same look as the last two decks of
  the mode, or a title shape repeated across recent decks gets a warning. A deck is never compared with itself;
  `--no-history` skips it, `CPS_HISTORY` points at another history file.
- `voice.machine` also warns when most accented headlines stress their last words.
- `tests/test_variety.py`: every variant passes QA with no warnings in all thirteen looks, seeds are stable and
  spread, two decks from one brief get different layouts, history steers the planner and flags a near-repeat.

### Fixed
- The `centered` statement put its kicker inside the statement's box when a deck used both (the keynote benchmark).

## Unreleased

### Fixed
- A full compact table no longer pushes its panel 0.01in into the source line (`layout.overlap` 'Table Panel' /
  'Source', 0.10 sq in): the table's height budget now allows for the panel's 0.14in bottom margin. Seen on every
  8-12 row table in the Zscaler, Model Armor and Microsoft E7 competitive decks.

## 1.6.0 - lines by meaning, motion proven without a movie, legibility read from the render (2026-10-23)

### Changed
- **Lines take the shape of what they mean** (`compose/living.py`, `references/living-diagrams.md`). Not every
  line curves any more: straight hand-offs between process steps, straight radial spokes inside the hub's
  elliptical orbits, straight spokes into the converged platform, a tangle of bows *and* straight cross-wires for
  point-to-point integrations, S-curves only where a fan merges or splits, arcs and ellipses for loops and orbits.
  `Path.shape()` names each line (straight, diagonal, elbow, curve, arc, ellipse), the manifest records it, and
  straight runs are written as straight segments so Edit Points shows a line.
- `topology` links take `route: straight | elbow | diagonal | curve`. A link between boxes that share no row or
  column now turns one corner by default; it used to be dropped with a warning.
- **The movie is out of the build.** `--movie` is opt-in (when the user wants to watch the motion), and the MP4 is
  deleted after analysis unless `--keep-movie`. A deck builds about 40% faster (the end-to-end deck: 40 s, was 72 s)
  and no longer writes ~200 MB per build; 24 kept movies had reached 5.3 GB. `./cps clean FOLDER` lists old
  movies with sizes and deletes them with `--yes`.
- PowerPoint staging jobs are cleaned up on failure too (a hung movie export used to leave its folder and movie in
  PowerPoint's container), and stale job folders are pruned.

### Added
- **`motion.plan`** (`validate/motion.py`), on every build, in milliseconds: an animated shape that sits off the
  slide (fail), an object Morph carries that still has an entrance (warn), a slide meant to animate with nothing
  moving (warn), an automatic build over 15 s (warn), and the longest automatic build in the report. With the
  read-back it replaces the movie as the proof of motion. Manifest effects record `ambient` and `repeat`.
- **`render.clarity`** (`validate/visual.py`): legibility read from PowerPoint's render, not from the manifest's
  colours. Each text element's glyphs are separated from their background; the background's median against the
  text colour fails text that is too faint (`render.text_contrast`), its worst 5% and a long-run line detector warn
  when a glow, packet of light, ring band or rule runs behind the words (`render.text_crossing`). Read 7,037 text
  elements of the 1.5 renders: it found the cases below and nothing else.
- `tests/test_motion_plan_and_clarity.py`; living-diagram tests check each composition's line shapes and the mix.

### Fixed
- Momentum: the chapter eyebrow and progress line blinked out and faded back on every Morph-flow cut (they kept
  their entrance while the Morph held them). Found by `motion.plan` on its first run.
- Found by `render.clarity`: the orbit hub label was wider than the Ring's hole and ran over the band (the hub is
  larger now); sequence message labels sat on their own lit arrow (rows are 0.3in, the arrow has clear air); the
  bento feature tile's and the zoom detail's grey body text fell to 4.4:1 on the green (white now); build-step's
  next-step number was muted grey on black; hub rows on Graphite's metal used the secondary grey.
- Hub-and-spoke labels sat against their node's halo; matrix axis labels sat on the axis arrows; Aurora's data
  streams ran through the title and closing headlines (the streams are quiet across the left of the frame now).
- `matrix`: the X axis label was always drawn, empty when the spec had none (a 1.5 edit had commented out its
  condition).
- `pillars`: one type size per role across the pillars, and on cards a smaller mark so the body has room - the
  executive benchmark's second pillar overflowed at 13pt while the others sat at 17pt (this predates 1.5).

## 1.5.0 - five more looks, a visual pass over every look, copy that reads as written by a person (2026-10-23)

### Added
- **Five looks** (`compose/looks.py`, `references/looks.md`), thirteen in all:
  - `horizon`: dawn light on a low horizon; the title Ring rises over a lit horizon line and stands half risen on
    the ground; on content slides a thin lit horizon (`!!Ambient Horizon`) climbs a little with every slide.
  - `contour`: Dark Pine slides with contour lines built from the Ring. They are perfect circles whose centres
    move (never a distorted Ring), tight on one side and open on the other; the title Ring is the summit and its
    contours draw outward.
  - `graphite`: the Hub's neutral gradient, machined `metal` panels, a rim-lit Ring inside a precision bezel
    that turns for as long as the slide is up (a 30-degree loop, seamless), and a quarter bezel in the corner of
    content slides.
  - `schematic`: white sheets on a Cato Green drafting grid with registration marks, `drafted` panels, and the
    Ring set out as a construction drawing (centre lines, a turning construction circle, ticks, a dimension).
  - `brief`: print-first white paper with satin panels, an accent tab over every headline, folios, fades only
    and no atmosphere.
- Plates `horizon-dawn`, `horizon-content`, `contour-field`, `contour-corner`, `graphite-sheen`,
  `schematic-grid` (`python -m cps.brand.plates`, `plates.build_looks_2()`).
- `looks.bezel()` and `looks.horizon_line()`; `Look.horizon`, `Look.bezel`, `Look.tab`.
- **Voice QA** (`validate/voice.py`, `voice.machine` warnings): copy that reads as machine-written - stock
  buzzwords (each with the plain word to use), "not just X, but Y", "isn't just", rhetorical question-and-answer,
  throat-clearing openers and essay connectors, dashes standing in for full stops. Slide text and speaker notes;
  verbatim quotes and source lines are exempt. Rules: `references/storytelling-rules.md` 5a "Write like a person".
- The voice check also reads structure: a ladder of three on one repeated word ("one console, one policy, one data
  lake"), the "X, not Y" ending, stock openers ("Introducing...", "It's time to"), emoji, and headline rhythm across
  the deck (the same shape three headlines running, or one shape on over 40% of headlines). Ranges ("Dec 2026 - Jan
  2027", "00:30 – 01:00") and nouns like "agent harness" are not flagged; non-English decks get a reminder instead
  of false alarms. Tried on the 11 decks generated in earlier sessions: no false alarms left after tuning, 18 real
  ladders, 9 "X, not Y" endings and one run of three colon headlines found.
- `SlideCanvas.ink(fill)`: the readable text colour for words on a filled shape.
- `tests/test_looks_v15.py::test_every_archetype_is_clean_in_every_look`: the 46-archetype gallery in each of the 13
  looks must compose with no QA fail and no warning.
- The look showcase (`examples/looks/showcase.yaml`) grew from 9 to 19 slides: agenda, three sections with
  chapter eyebrows, bento, hub and spoke, flow, process, chart, ring stats, roadmap and the CTA are now checked
  in every look. `tests/test_looks_v15.py`.

### Fixed
- `--movie`: when PowerPoint's export hangs and leaves an empty MP4, the build reports `motion.movie` as a FAIL
  instead of crashing in ffmpeg with no QA report.
- Daylight's lifted cards and Signal's outline panels were flat solid fills (the no-flat test only ran three
  looks); both are now shaded, and the test runs the gallery in ten looks.
- On light surfaces the roadmap's current-phase pill, the CTA/table "Ask" bar, highlighted process numbers, the
  Venn centre, the active agenda number and screenshot callout numbers set black text on Cato Green (4.5:1, and
  off-brand); they now take `ink()`: white on Cato Green, black on Highlight Green and Risk Red.
- Range bars: the "lower is better" note is localised and no longer hangs off a dash.
- Found in the visual pass (showcase in all 13 looks, full gallery in seven):
  - A light look restyling a dark-theme spec laid white-paper plates under white text (1.1:1). Plates now go only
    on surfaces they were made for (`looks.plate_fits`, `LIGHT_PLATES`).
  - Title and closing slides on white (Brief) showed the layout's white logo on white paper; a light hero now
    always draws the colour logo.
  - `build_step`, `sequence` guard chips and `team` initials were drawn for dark surfaces only: white words on
    white cards, Risk Red text on white, soft green on grey. They now read on white (QA had 12 contrast fails in a
    light gallery; now none). A light-theme gallery test covers every archetype.
  - Roadmap on white: the current phase looked like the others (accent and brand are both Cato Green there);
    later phases now go pale.
  - `screen`: the capture's stage ran into the source line; the source now sits under the story column when it
    fits there, otherwise the stage stops above it.
  - Pulse: on charcoal, the ring super-graphics were bright enough to cut through body text; toned down.
  - Off-palette greys in the reused marketechture art on white, and two hard-coded tints, mapped to Hub colours.
  - `hub_spoke`: under a two-line headline the top spoke's label ran into the headline (found by an end-to-end deck);
    it now sits beside its node. With seven or eight spokes the flank labels touched the next node; crowded rings
    use smaller nodes. Covered for 3 to 8 spokes by a test.
  - Editorial and Brief: the continuity Ring (cinematic decks) sat on the folio number on every content slide, and
    QA could not see it (both are decoration). A new check, `layout.folio`, fails anything that covers the folio's
    digits (43 slides failed it before the fix); the anchor now steps left of the folio, or of Graphite's bezel, and
    the zoomed tile of `zoom_focus` hides the folio instead of colliding with it.
  - `comparison`: the "TODAY" / "WITH CATO" tags were added to every comparison, so "Inside the company" vs "Outside
    it" read as a before and after (found by the end-to-end deck). The default tags now appear only when the right
    side is Cato; any other pair shows the spec's own tags or none.
  - `matrix` axis labels used the muted grey, too faint over Aurora's corner light (4.1:1); now the secondary grey.
  - Product naming: the QA naming check is case-insensitive (zone labels are set in capitals and hid "CATO SASE
    CLOUD"); the flow core and build-step hub defaults say "Cato SASE Platform".

### Changed
- Example copy rewritten in a plainer, human voice across the gallery, the three benchmarks, Pulse and the
  signature deck: no tricolon ladders ("separate products, separate policies, separate data"), no "the journey",
  no "X, not Y" leads, no dashes as full stops. Verbatim customer quotes are untouched. Every example passes the
  voice check.

## Unreleased - layout QA against PowerPoint's own layout (2026-10-22)

From the Cato vs Zscaler deck (`work/zscaler`): three slides rendered wrongly while `qa-report.md` said PASS -
`flow` core items wrapped inside one-line pills, two `table` slides ran into the source line, and a `timeline`
span's bracket legs cut through the year and title labels.

### Added
- **`render.text_overflow`** and **`render.table_overflow`** (`visual.check_readback_layout`): QA now reads the
  layout PowerPoint itself produced (read-back) - text PowerPoint sets taller than its box (text boxes and pills) and
  a table whose rows PowerPoint grows past the composed height into the source line, a note or the footer. Checked
  against 70 earlier read-backs: no false positives; it fails the three Zscaler slides.
- **`layout.line_through_text`**: a straight rule, tick or bracket that passes through measured text fails (a line
  has no area, so the overlap check never saw it). Text boxes record their measured width (`meta.text_w`).
- `text.overflow` covers shapes that carry their own text (pills) when they record a measured height.
- `tests/test_layout_fit.py`.

### Fixed
- `flow`: core item pills take one size for all items - one line where it fits (13 down to 11pt), else two lines
  (13 down to 10.5pt) - and are as tall as their text; the ring (down to 0.6in) and title give up height first. Items
  that cannot fit even then fail QA with a composer note to shorten them (about 14 characters).
- `table` (presentation mode): rows are measured with the brand fonts (16pt where it fits, down to 13pt) and set to
  their measured height, so PowerPoint no longer grows them past the source line; the manifest carries the real
  height; a note and an `ask` each keep their own room; empty cells no longer grow a row to PowerPoint's 18pt default.
  A table that will not fit at 13pt is set as the compact table (down to 10.5pt) with the same column widths, and a
  composer note says so.
- `timeline` (alternating layout, more than four events): a span's dashed leg drops only to an event whose labels sit
  below the axis; over an event whose year and title stand above it, the band's end sits over the year instead of
  a leg cutting through them.

## Unreleased - Boardroom look and diagram extensions (2026-10-22)

From a restyle of a bank's technical session: the Signal version read as too "cyber" for a bank, and
v5 brought engineering diagrams (SVG) with side panels, loops, an Outpost band and an account-team slide.

### Added
- **`boardroom` look**: Obsidian's black, glass and soft light with `neon` 0.5 and `ambient` 0.5 - no grids, particles,
  radar, orbits or scan beams; statements and list lines fade instead of rising word by word.
- **`Look.ambient`** and `living.calm()`: a calm look keeps the light and slows the life - one packet per lit path,
  slower with long rests, halos that glow without breathing, no comets; `orbit`, `radar` and `beam` return None.
  Lit links keep more of their own colour below neon 0.8 (no pale-hot core).
- **`team` archetype** (`compose/archetypes/people.py`): 2-6 portraits in a thin Cato Ring with name, role and email
  (a long address breaks before the @), initials on a shaded disc when no photo is supplied, and a note bar.
  `people[].photo` paths resolve like `image`.
- **`topology`**: `panel{title, items}` (a "how it works" column, `**bold:**` lead-ins), node `text` (body lines),
  link `label` / `label_at` (two lines with `\n`), `legend`, zone `label_w`; headlines take one line at 24pt or
  more, else two at 28pt, and the diagram and panel start under them (`base.diagram_headline`).
- **`sequence`**: `band{from, to, label, text}` (an Outpost region behind the Cato lanes, with a legend entry),
  `{loop, messages}` fragments inside an outcome, `fragment` tag on the outcomes frame, an amber chip for
  anonymized outcomes, the adaptive headline above.
- **`exec_summary`**: per-point `quote` (an inset under the detail) and `tone: risk`, `layout: grid` (four points as
  2 x 2 cards); the detail column widens when a long detail would not fit beside its claim.
- **`ring_list`** `callout{title, text}` (a card under the lead); **`roadmap`** phase `quote` and `tone: risk`;
  **`section`** `number: false`.
- `tests/test_boardroom_and_extensions.py`; the gallery shows `team`.

### Fixed
- `venn`: the centre label wraps onto two lines at the 10.5pt floor instead of shrinking to 9pt.
- `ingest`: Word paragraphs without a style no longer crash the docx reader.
- `table` (compact mode): a blank header cell no longer crashes the width fitting.
- `range_bars`: when a bar runs to the end of the axis and its value cannot sit before the bar without entering the
  label column, the value sits above the bar's end.
- `statement`: the attribution may take two lines.
- Small-caps labels (zones, panels, annotations) tighten their tracking before they would wrap.
- One type size per role down a list: `ring_list` titles and details and `exec_summary` claims and details take
  the largest size at which every row fits, instead of one short row standing out larger.
- `team`: if one email breaks before the @, all do, and every email starts on the same line (roles share one depth).
- Topology nodes with a title only centre it in the whole box, so a title that PowerPoint keeps on one line no
  longer sits high when the measurement expected two.
- `venn` (three sets): the lower labels sit deeper inside their own ring, three lines at most, instead of
  crossing the ring strokes.

## Unreleased - living diagrams (2026-10-22)

Diagrams looked flat: straight grey connectors between static boxes that stopped moving once built. Every
technical diagram, drawing and design now has curves, neon light and constant motion.

### Added
- **`compose/living.py`**, the living-diagram kit (`references/living-diagrams.md`):
  - `Path`: cubic Bezier chains in slide inches - `line`, `s_curve`, `bow`, `fillet`, `smooth` (Catmull-Rom), `circle`, `arc`, `split`, `outside` (cut at a ring's rim). One path is both an editable freeform (`link`) and the motion path the light follows.
  - `link` / `neon_line`: a lit stroke is a pale-hot core inside a glow of its own colour on dark, its own colour with a soft bloom on white; unlit strokes stay quiet.
  - `packets`: points of light that run a path forever, fading at the ends and resting between runs; mid-flight in static renders; optional comet tail.
  - `halo` (breathing ring of light behind a node), `orbit` (turning dotted ring), `radar` (sweep), `beam` (scan across a bar).
- Engine: `breathe` (looped slow Flash Bulb), `spin_slow` `turn` (counter-rotation), `travel` `fade_ends` and `rest_ms` (one cycle-long fade-out with a `tmFilter` inside the path effect, so a loop never shows its seam).
- `Look.neon` strength per look (Signal 1.2 ... Editorial 0.6).
- Every diagram archetype is alive:
  - `process`: hop arcs, haloed steps and one light relaying down the chain.
  - `cycle`: glowing segments, a comet circling the band and a counter-turning inner orbit.
  - `layers`: a scan beam on every layer; the highlighted layer breathes.
  - `hub_spoke`: bowed spokes turning one way, traffic in and out, radar sweep, two counter-turning orbits.
  - `flow`: S-curve fans into and out of a breathing core, with light streaming through (`packet: false` turns it off).
  - `matrix`: neon axes with light running up them; `ring_stats`: glowing arcs, light running to each value, breathing tips; `venn`: glowing rings, a comet orbit.
  - `timeline` and `roadmap`: lit axes with light running under the events.
  - `topology`: filleted elbows, `curve: true` S-curves, neon Cato and risk links with traffic (`both: true` both ways, `flow: false` off), breathing `hero` / `pulse` nodes.
  - `sequence`: neon Cato and blocked messages, breathing Cato lanes, light descending the Cato lifelines.
  - `orbit`: comet with a tail under the nodes, radar, haloed nodes; `globe`: traffic on every great-circle route.
  - `before_after`: loose crossing curves before, bowed spokes with traffic and an orbit after.
  - `build_step`: neon links with traffic into the cloud; `title` `path`: one smooth curve that burns Risk red and keeps dying at the protection Ring.
- `canvas.place_before`, `canvas.ring(effects_raw=)`, `canvas.arc(effects_raw=)`.
- `tests/test_living_diagrams.py`.

### Changed
- Ambient effects never take a click when Morph carries the step's first part (`Deck._arrive_by_morph`).
- The movie check passes when ambient motion fills most of the export (living slides merge motion windows).
- Ambient spins are capped at 36 s: an exported movie holds a slide for one cycle of its longest loop.
- SKILL.md non-negotiable "Diagrams are alive"; visual design and animation rules updated.
- Archetype previews (`templates/archetypes/`) and the gallery example (`examples/gallery/output/`) rebuilt with living diagrams: 47 slides, READY, PowerPoint read back all 1,056 effects.

### Fixed
- `layers` on light surfaces: the highlighted layer's chips were white on white.
- `matrix`: text on the highlighted quadrant is white (Dark Pine on Cato Green failed AA).

## Unreleased - value assessment fixes (2026-10-22)

From the restyle of a 29-slide executive PoV-results deck.

### Added
- **Customer logo on `title` and `closing`**: `logo` (+ `logo_alt`) places the supplied file beside the Cato logo, outside its clear space, behind a hairline divider. The mark is never recoloured; on dark and green surfaces it sits on a shaded white plate so a coloured logo keeps its contrast. It fades in with the kicker. `logo` paths resolve like `image`. Test in `tests/test_enablement_features.py`.

### Fixed
- `bento`: a feature tile with a `value` keeps the number beside its ring instead of under it, so value, title and text fit (it overflowed and overlapped before).
- `topology`: an annotation with a `title` reserves the full title height, so its text no longer fails `text.overflow` by a hair.
- `build_step` and `screen`: the "next" step dot, hub footer and capture frames use Dark Pine `002C28` instead of the off-palette `1E1E1E` / `1A1A1A`.

## Unreleased - enablement storytelling (2026-10-22)

From the "Outpacing the AI Attacker" sales-enablement deck (`work/outpacing-ai-attacker`), a 12-slide, 30-minute skeleton.

### Added
- **Chapters without dividers**: `chapter: "Title"` on a content slide starts a numbered chapter (eyebrow, Pulse rhythm) when the running order has no room for `section` slides.
- **`title`**: `points` (1-4 objectives, optional `points_label`) under the subtitle, the type block rising to make room; `path: {points, stop}` draws an abstract attack path - live Risk steps, a glowing protection Ring at `stop`, the prevented steps dashed and dim - and animates it after the type.
- **`cycle`**: `callout: {title, text}`, a documented case under the lead, on its own click; `lead` may be a list.
- **`timeline`**: `span: {from, to, label}`, a Risk band over the axis between two events (an exposure window), on its own click.
- **`flow`**: `labels` - eyebrows over the three columns (context, reasoning, enforcement); the diagram drops below a two-line headline.
- **`topology`**: node `tone: risk` (glass with a Coral rim and faint warm glow) beside the lit Cato tone.
- **`table`**: `ask`, the next step as a lit bar under the table; QA counts a last slide with an ask as the call to action.
- `tests/test_enablement_features.py`.

### Fixed
- `demo`: four callouts with text fit above the source line (the pitch tightens); callout numbers no longer raise overlap warnings over the screenshot they mark.
- `topology`: a non-Cato node subtitle switches to the secondary text colour where the muted grey would fail AA contrast (pine surfaces).

## Unreleased - report tables (2026-10-22)

From the Q3 2026 SE regional QBR restyle (`work/se-qbr`), a 59-slide data report.

### Added
- **Compact `table` mode** (`data.dense_table`): above 7 rows or 6 columns, with dict rows, or with `density: compact`.
  - Up to 18 rows and 10 columns, sized with the real font metrics (13pt down to the 10.5pt floor) so values stay on one line; sentence columns wrap when they would overflow.
  - Hierarchy rows `{cells, level, highlight}`: level 0 total (tinted, semibold), 1 group (closed by a Cato Green rule), 2 sub-group (indented, quieter).
  - Numeric columns align right, `n/a` recedes, headers take `\n`, the note sits under the panel above the source line.
- **Chart options**: per-series `color`; `data_table: true` (PowerPoint's native data table, legend keys instead of a legend); `number_format`, `gap_width`; `chart_width` beside an insight.
- `tests/test_report_tables.py`.

### Fixed
- `exec_summary`: four points with both a metric and a detail set them side by side (the detail had 0.05in of room).
- `table` (classic mode): a note no longer lands on the source line when the table has six or more rows.
- `range_bars`: a long value label widens its box instead of wrapping.
- Stacked charts build one step per series (they built per category, so PowerPoint read back steps for series that do not exist).
- `stat_row`: every value shares one type size (the largest at which all fit).

## 1.4.0 - 2026-10-21

Engineering diagrams rebuilt natively, from the restyle of a bank's technical session.

### Added
- **`topology` archetype** (`compose/archetypes/technical.py`): an architecture on explicit coordinates.
  - Zones (Cato lit, customer dashed) nest by geometry; nodes take a tone, an icon or a GPU stack; brackets group nodes.
  - Links route straight between boxes that share a row or column, or follow a `path` as one editable elbow freeform; they wipe in their direction of travel.
  - Dashed `annotations` with leader lines say what travels where.
  - Step 0 is the frame, each later step is one click. Two consecutive topology slides share names, so Morph moves only what changed (a boundary, a component) and the new parts build in.
- **`sequence` archetype**: participant headers (Cato lit, the rest neutral glass), dashed lifelines, calls, returns, processing notes and an outcomes fragment with guard chips (allowed / anonymized / blocked in Risk Red).
  - Rows fit the space; labels sit beside the arrow's tail; a label too long for one lane gap runs on and the lifeline it crosses breaks around it.
  - The request path draws message by message on one click, each outcome on its own click; consecutive sequences Morph the lanes they share (by participant `id`).
- Gallery slides and `tests/test_technical_diagrams.py` for both.

### Fixed
- Morph arrivals: when Morph carries the first part of a click step, the click passes to the step's next effect (it used to play with the previous step). '!!' objects present on both slides (the chapter eyebrow) no longer replay their entrance during a Morph.
- `pillars`: a two-line title no longer pushes the body text past its card and the safe area.
- `capability_grid`: every tile's title and text share one type size (the largest at which all of them fit), instead of each tile fitting on its own.

### Changed
- Visual QA density allowance: `topology` 1.5x, `sequence` 1.6x (diagram labels are not prose).

## 1.3.0 - 2026-10-21

### Added
- **`screen` archetype** (`compose/archetypes/screens.py`): the user's screenshots or screen recordings framed on the look's stage.
  - One screenshot, two cascaded (with optional tags), or one video; numbered glass callouts, or a story column (`points`).
  - **Native video** (`canvas.video`, `compose/mediaprobe.py`): one media part related as video and p14:media, poster frame, media hyperlink; ffprobe reads size and duration, ffmpeg grabs a poster when none is given.
  - Plays In Click Sequence (as recorded decks usually do); the play click grows the video out of its frame to fill the slide and a play badge fades out. A click on the video pauses it.
- **`build_step` archetype**: one step of a rollout - a numbered progress rail, a diagram around the Cato SASE Cloud (capability rows inside, nodes in fixed slots left and right, links), and a panel of what the team does and gets.
  - Consecutive steps share element names, so Morph keeps the diagram still, grows the rail and lets only the new parts (lit with an accent rim) arrive.
  - Panel sections share one type size: the largest that fits.
- Engine: `media_play` effect, `MediaNode` (volume, loop, fullscreen, click-to-pause), `grow` with any `scale_by`; a timing tree with media but no builds has no empty main sequence.
- `Deck.add_progress` keeps a zooming capture above the chrome (`rec.meta["on_top"]`).
- Tests: `tests/test_media_and_steps.py`; the gallery shows both archetypes.

### Changed
- Visual QA: `build_step` density allowance 1.8x (the rail and diagram labels are navigation, not prose).

## 1.2.1 - 2026-10-21

### Added
- **Deck language** (`meta.language`, BCP-47, default `en-US`; `compose/i18n.py`).
  - The renderer's own words follow the deck language: the footer confidentiality line (masters, layouts and the slide-level footer), the source-line prefix (`Fonte:`), and default labels (Recommended, Today, With Cato, Challenge, Approach, Outcome, Agenda, Thank you).
  - Every text run carries the deck's proofing language, so PowerPoint spell-checks Portuguese as Portuguese.
  - Tables for English, Portuguese, Spanish and French; other languages fall back to English labels but still get the proofing tag.

## 1.2.0 - 2026-10-21

Nothing flat, transitions with meaning, and the Robin-Video language in PowerPoint.

### Added
- **Dimensional materials everywhere** (`fx.shade_fill`, `rim_line`, `depth`, `ring_fill`, `light_point`).
  - `canvas.shape()` shades every palette fill, adds a light-catching rim and depth: glow for the accent on dark.
  - Covered: panels, chips, pills, tags, discs, rings, chart series and doughnut segments, table headers (on a material panel), progress lines, light points and imported template artwork.
  - Shades are lumMod/lumOff tints of palette colours, so palette QA still passes.
- **Transition planner** (`Deck.plan_transitions`):
  - Every cut gets a role: open, content, shift, sequence, data, hero, section or close.
  - Each look maps roles to professional transitions: fade, reveal, push, wipe, split, pan, circle, zoom, fade through black.
  - Never three identical cuts in a row.
- **Logical Morphs:**
  - The Ring's journey.
  - An agenda item growing into its section title, and the section title shrinking into the chapter eyebrow (`!!Chapter k`).
  - Chips converging, zoom-focus tiles, and auto-paired parts of consecutive same-composition slides.
  - Objects Morph carries arrive by the Morph (entrance effects dropped).
  - Static or chrome objects never trigger Morph.
- **Robin-Video language** (`references/robin-video.md`):
  - A seventh look, **Pulse**.
  - Pine and charcoal surfaces, giant ring super-graphics, and the `super` hero.
  - The `rise_word` masked word rise (statements and hero headlines in most looks).
  - A ring-gauge `big_number`.
  - Chapter eyebrows and the `!!Progress` line on every deck.
  - Iris (circle) cuts.
- **Four archetypes (41 in total):** `ring_list`, `dot_matrix` (the grid is one custom freeform), `range_bars` and `source_page`. `./cps ingest` now renders PDF pages to `pages/`.
- **Examples:** `examples/pulse/` and Pulse versions of the looks and signature examples.
- **Tests (60):** no flat fills in any look, shaded chart series, transition variety and roles, chapter Morphs, no entrances on Morph-carried objects, Robin compositions and surfaces, the word-rise XML.

### Changed
- Editorial's panels are satin (shaded, rim, depth) instead of flat; `hero_ring: flat` is now `plain`.
- Short agendas (three items or fewer) set their items as chapter titles.
- Section-to-chapter progress now reads from the eyebrow and the progress line; the top-right dots are retired.
- Relative image paths in specs resolve against the spec's folder, then the skill folder.

### Fixed
- Wipe From Top and From Bottom had swapped filters (now `wipe(down)` and `wipe(up)`, verified in the movie).
- Morph-carried titles were hidden during the Morph by their own entrance animation.

## 1.1.0 - 2026-10-20

Art direction release, from a study of the 912-deck reference library (`references/reference-study.md`).

### Added
- **Six looks** (`meta.look`; default by mode), each a complete art direction:
  - **Obsidian:** executive glass and light.
  - **Aurora:** living light fields and data streams.
  - **Momentum:** cinematic Morph flow, ring tunnel, light sweeps, kinetic letters.
  - **Signal:** grid, particles, outline panels, glowing nodes, PoP globe.
  - **Daylight:** white with lifted cards and light rings.
  - **Editorial:** flat, typographic, folio numbers.
  - Guide: `references/looks.md`.
- **Per-look hero compositions** for title and closing (ring, flow, portal, globe, daylight, type), and per-look surfaces for sections and quotes.
- **Atmosphere system:**
  - Choreographed radial blooms, ambient Ring, vignette and grain.
  - Generated plates with true depth of field: bokeh rings at four depths, light fields, flow lines, particles, dotted globe, perspective grid, ring tunnels, light sweep and grain (`python -m cps.brand.plates`).
- **Native materials** (`compose/fx.py`): glass, outline, lift, glowing feature panels, gradient rings with glow or lift, gradient numbers and accent text, glowing connectors.
- **Seven signature archetypes (37 in total):** `bento`, `orbit`, `globe`, `options`, `device`, `photo_split` and `zoom_focus` (a Morph camera push-in).
- **Motion:**
  - Per-look transition vocabularies: reveal, reveal through black, circle, split, pan, push, fly through, zoom, fade through black.
  - Ambient loops: orbit satellite on a closed motion path, orbit spin, radar ripples, plate parallax drift.
  - Light sweeps and letter-by-letter kinetic type (`kinetic_letter`).
- **Pillars on material cards** in looks that use panels.
- **Examples:** `examples/looks/` (one story in six looks), `examples/signature/`, and an extended gallery. Previews: `templates/looks/`.
- **QA:**
  - Plate-aware contrast (composites plate pixels under text).
  - Redrawn-footer awareness.
  - A movie motion detector that sees small ambient loops.
  - Zoom transition read-back mapping.
- Analysis tools: `cps.analyse.style_inventory` and `cps.analyse.study`.
- Ingest extracts the sources' own pictures:
  - PPTX pictures, DOCX images, PDF JPEG streams, and PNG/JPG inputs.
  - Only pictures of 600 px or more are kept, each with a photo, screenshot or graphic hint.
  - Output: `images.json` plus a digest section.
- `./cps build --look NAME` restyles a deck without editing its spec. The source copy records the override.

### Changed
- Benchmarks rebuilt in their default looks (A Obsidian, B Signal, C Momentum); benchmark A's outcomes slide is now a bento.
- Small accent text on light surfaces uses Moss 006F53, and `light.text_muted` is now 646464, both for AA contrast.
- Content QA accepts any title-role element as the slide headline.
- New icon synonyms: shield, security, control, context, networking and others.
- `requirements.txt` adds numpy (plate generation).
- Plates ship at deck-friendly sizes so decks stay light to email:
  - 1920 px for line plates, 1600 px for blurred depth plates.
  - Grain is an opaque 1280 px JPEG at a folded opacity: 0.5 MB, down from 1.6 MB, with the same blend.

### Fixed
- Atmosphere layers covered layout placeholders and the footer (ADR-014).
- Hero decor dimmed placeholder headlines.
- Looping PoP pulses lacked build entries.
- Pulse rings were visible before their PoP appeared.
- Bento text was crushed by the feature ring.
- Option cards had empty lower halves (now sized to their content).

## 1.0.0 - 2026-10-20

First production release.

### Added
- Brand system from the Cato Brand Hub (authoritative) and the 2026 template:
  `assets/brand/tokens.json`, surfaces (dark/green/light), Archivo + Inter, flat ring
  geometry from the official SVG, logo kit, 86 recoloured official icons.
- Base template rebuilt inside the official package: Light/Dark masters, 22 layouts,
  Hub footer, sensitivity label preserved, 3D rings / glow / Poppins retired (156 KB vs 34 MB).
- 30 slide archetypes with motion plans, catalogue, auto-selection with a variety guard,
  rendered previews and a gallery deck.
- Native animation engine (entrance, emphasis, exit, motion path, by-word kinetic text,
  chart builds) and transitions incl. Morph with fallback; PowerPoint-authored golden fixtures.
- Ring continuity (cinematic): `!!Ring Hero` Morphs between hero moments and a corner anchor.
- Text fitting with real font metrics calibrated against PowerPoint read-back.
- PowerPoint for Mac render layer: PDF, MP4 movie, effect/transition/text-bounds read-back;
  sandbox-safe staging, cross-process lock, unique names, crash relaunch and retry.
- QA: package, animation references, Morph pairs, fonts, images, overflow, overlaps,
  margins/footer, contrast, density, palette, balance, repetition, renders, read-back,
  movie motion, headlines, unsupported numbers, quote/case sources, product naming, voice,
  narrative shape; `qa-report.md` with a motion manifest.
- Ingestion for PDF, Word, PowerPoint, Excel, CSV, Markdown, text, HTML and ideas; fact
  candidates with locators; digest. Narrative planner per mode.
- Example design/motion library from 41 supplied decks (1,002 slides), with thumbnails.
- Benchmarks A (executive, Brand Hub platform), B (technical, Cato AI Security for Agents),
  C (keynote from one idea) - all READY.

### Fixed during development (see references/architecture.md ADRs)
- Second effect on a shape was dropped by PowerPoint when it shared a build group.
- White icon outlines invisible on the Black master (Office theme classes in SVGs).
- Quote attribution overlapping the quote (font width calibration).
- Reused marketechture overlapping the footer logo (now grouped and scaled).
- Morph without a forced pair downgraded to Fade.
