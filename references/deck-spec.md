# Deck spec

A deck spec is YAML (or JSON). It is the contract between your editorial decisions and
the renderer: the renderer decides geometry, type sizes and motion timing; you decide
argument, copy, evidence and archetypes. Worked examples: `examples/benchmark-*/deck.yaml`,
`examples/gallery/gallery.yaml` (every archetype).

```yaml
meta:
  title: "Deck title (used for the contact sheet and QA report)"
  mode: executive            # executive | pitch | keynote | strategy | technical | training |
                             # proposal | review | readout | competitive | workshop | launch
  look: obsidian             # obsidian | aurora | momentum | signal | daylight | editorial | pulse | boardroom | horizon |
                             # contour | graphite | schematic | brief | relief | none (default from mode; references/looks.md)
  arc: proof-first          # the story shape (./cps plan lists the mode's arcs and suggests one; references/variety.md)
  seed: 7                   # optional: changing it deals the deck another hand of layouts (default: from the title)
  variety: fresh            # optional: fresh moves a deck first built before 1.26 onto the deal; classic keeps the
                            # old chooser (references/variety.md). Leave it out for a new deck.
  dna: {corners: crisp}     # optional: fix a style choice the deck would be dealt - corners (soft|crisp|round),
                            # frame (plain|bar|rule|ring), progress (line|top|segments), title (a|b|c|d),
                            # chart (solid|fade|lollipop)
  icons: official           # optional: keep the icon set's own three colour families (white, mint, threat red). Left
                            # out, every icon in the deck is drawn in one ink that suits its surface (Icons, below)
  voice: source             # optional: the words are someone else's (a restyle): voice tells warn, never fail
  language: en-US           # BCP-47 deck language (pt-BR, es-ES, fr-FR...): footer line, 'Source:' prefix, default labels, proofing language
  audience: "who is in the room"
  objective: "what must be true after the talk"
  slide_count: 10            # target; QA warns if far off
  theme: dark                # dark | light (default from the look, else the mode)
  motion: subtle             # none | subtle | standard | cinematic (default from mode)
  trigger: auto              # auto (builds play on entry) | click (progressive disclosure)
  continuity: true           # small Ring anchor on content slides that Morphs into hero rings (default: cinematic only)
sources:
  - {id: S1, title: "Report name, publisher, date", path: "relative/or/absolute/file.pdf"}
facts:                       # the ledger: every number, quote, customer and claim you show
  - {id: F1, source: S1, locator: "p.4", text: "verbatim or faithful paraphrase", value: "73%"}
  - {id: A1, assumption: true, text: "editorial recommendation, flagged in the QA report"}
slides:
  - archetype: title          # or 'auto' to choose from the fields
    headline: "Takeaway with *accent words*"   # a sentence someone would say aloud (storytelling-rules.md 5a)
    facts: [F1]               # cite the ledger
    notes: "speaker notes"     # checked for machine-written phrasing too (voice.machine)
    # optional per slide: motion, trigger, transition_ms, surface (dark|light|green), id, variant (one
    # particular layout of the archetype - references/archetypes.md lists them; leave it out and the deck is
    # dealt one), voice: verbatim (the slide's words are quoted and are not checked for machine phrasing), and
    # transition: fade | morph | reveal | reveal_black | circle | split | zoom | push_left |
    #             push_up | pan_up | flythrough | wipe | fade_black | cut | none
    # (an explicit transition always beats the look's vocabulary and Morph flow)
```

## Text markup

- `*words*` - surface accent colour (Highlight Green on dark/green, Cato Green on light). 1-3 words.
- `**words**` - Inter Bold.
- Line breaks: `\n` in a field (a headline included: your break is kept and the line balancing steps aside),
  or list items for multi-paragraph bodies. A title slide's headline may take one extra line per break; each
  part still wraps on its own, so break where a reader would pause, not to force a short last line.

## Evidence rules the QA enforces

- Any number in slide text (other than years, ordinals and step labels) must appear in a
  cited fact or the slide must cite facts (`content.unsupported_number`).
- `quote` and `case_study` slides must carry `source` or `facts`.
- A slide's `source:` is printed after "Source:" (in the deck's language), so write the source itself
  ("Service report, March, p.4"; "Our proposal, to confirm at the workshop"), never a sentence about it.
- Facts need a known `source` id or `assumption: true`.

## Archetype fields (summary - full list in `archetypes.md`)

| archetype | required | notable optional |
|---|---|---|
| title | headline | kicker, subtitle, presenter, role, date, points[] (objectives, 1-4) + points_label, path{points[[x, y]...], stop} (an attack path a lit Ring interrupts: three or more points in slide inches, 13.33 wide by 7.5 high, drawn left to right; `stop` is the number of the point where the Ring stands, counted from 0, default the middle one), logo (customer logo beside the Cato logo) + logo_alt |
| section | headline | number (false hides it), lead, surface, variant: glass (the chapter on frosted glass over green and light orbs) |
| statement | text | kicker, attribution, surface (green), ring: false, size, background (`ring-ripple` or a .gif path - embedded, non-editable loop), variant (ring, centered, rule; on request `paper`), variant: sonar (arcs radiating from a lit point; once per deck) or frost (the words under a frosted band; once per deck) |

| big_number | value, label | headline, kicker, context, source, gauge (ring gauge for % values; default on in Pulse), variant: terraces or slice (a % value lifted out of the whole as a glass wedge) |
| quote | quote, name | role, company, source, surface |
| closing | - | headline, contact, logo + logo_alt |
| exec_summary | headline, points[{title, text, metric, quote, tone (risk)}] | kicker, layout (grid: four points as a 2 x 2 of cards), source |
| agenda | items[] | headline, lead, active |
| pillars | headline, pillars[{title, text, icon}] | kicker, lead (one line the pillars hold up: drawn on the lintel of `variant: portico`, which a `lead` selects) |
| stat_row | headline, stats[{value, label, source}] | size, variant: glass (glass cards; a stat's trend[] - values from the source - draws a sparkline) |
| ring_stats | headline, stats[{percent, value, label, highlight}] (1-4; 2-8 as faders) | variant (gauges, radial, arc; on request dial, faders), source |
| comparison | headline, left{label,points[]}, right{...} | tag on either side (default "Today" / "With Cato" only when the right label names Cato; otherwise no tag) |
| before_after | before{headline, items[], caption, kicker}, after{headline, center, caption, items?} | |
| timeline | headline, events[{date, title, text, highlight}] | span{from, to, label, tone (risk, accent)} - an interval band over the axis, on its own click |
| roadmap | headline, phases[{label, timeframe, title, items[], quote, tone (risk)}] - or milestones[{label (8 chars), title, text, state: active marks the current one}] (5-12) for the racetrack; milestones before the current one show as done | current (1-based), panels, lead (racetrack infield), shape (steps: the road climbs as a stair; switchback: a hairpin road down the left half, the words in a column beside it), variant: perspective (2-5 phases on a road into the distance), variant: gauge (2-5 phases on a half dial; `current` is where the needle lands) |
| case_study | headline, challenge, solution, outcomes[{value,label}] | customer, industry, source |
| cta | headline, steps[{title, owner, when, text}] | ask |
| process | headline, steps[{title, text, icon, highlight}], variant: serpentine (3-6 steps as one folded ribbon; highlight on a step lights it) |
| cycle | headline, stages[{title, highlight}] | center, lead (str or list), callout{title, text} (a documented case under the lead), variant: infinity, dish, iso (the ring lying on the isometric ground), rim (lit-edge discs), belt (a pulley belt) or knot (3, 5 or 6 loops woven at the centre) |
| layers | headline, layers[{title, items[], highlight}] (top -> bottom), explode (with closed_headline, closed_label, closed_text), variant: glass (glass sheets in isometric view) |
| hub_spoke | headline, spokes[{title, icon, text}] (a spoke's `text` is at most two short lines; spokes with text are never dealt a layout that drops it: radial draws titles only, branches draws text that fits) | hub, highlight (1-based: the lit disc in `variant: lens` or `constellation`), variant: lens (glass over the hub), constellation (a seeded mesh, light running to the hub) or beacon (3-6 spokes round a pedestal and beam) |
| flow | headline, sources[{title, icon}], destinations[...] | core{title, items[]}, labels[3] (column eyebrows), packet (false: no light streams through the core) |
| venn | headline, sets[2-3] (one to three short words each: a long word is set smaller) | center (a few words), lead |
| matrix | headline, quadrants[4 x {title, text}] | x_label, y_label, highlight, lead |
| capability_grid | headline, items[{title, text, icon, highlight}] | |
| chart | headline, chart{type (column, bar, line, stacked, area, doughnut, butterfly), categories, series[{name, values}], highlight, unit, style (solid, fade: fills dissolve to the floor; lollipop: stem and dot, column or bar)} | insight{value, text}, source. `butterfly` takes exactly two series and mirrors the first to the left (labels stay unsigned) |
| table | headline, columns[], rows[[]] | highlight_column, widths (one number per column, read as shares of the width: `[2, 3, 2, 3]`), note, ask (the next step as a lit bar; counts as the call to action) |
| image_ring | headline | text, image, alt |
| demo | headline, callouts[{title, text, x, y}] | screenshot, alt |
| bento | headline, tiles[{title, text, icon, value, feature}] (2-6; the feature tile takes the big slot) | kicker, source |
| orbit | headline, items[{label, icon}] (3-8) | center, lead, kicker, source, variant: iso (3-6 items with text: satellites on pads around a flat platform) |
| globe | headline | stats[{value, label}] (sourced, 0-3), text, pops[names] (labels only if real), kicker, source |
| options | headline, options[{name, tagline, points[], value, recommended, badge}] (2-4, one recommended) | kicker, source |
| device | headline | image (real screenshot), device (laptop, browser, monitor, tablet, phone), angle (phones and tablets: three_quarter_left, three_quarter_right, tilt, flat), crop: right (laptop, browser, monitor or tablet bleeding off the right edge), devices[{kind, image, alt}] (2-3, an ecosystem on one ground line, back to front), layout: fan with images[] (2-4 screens fanned like cards), layout: layers with layers[{title, text, image}] (2-4, listed top down: the device lies flat and the layers float above it), text, points[{title, text}], alt |
| photo_split | headline | image (user's photograph), kicker, text, side (left, right), credit, alt |
| zoom_focus | headline, items[{title, icon}] (3-6), detail{headline, text, points[]} | focus (which tile the camera moves into, counted from 0; default 0), kicker, source - produces 2 slides |
| ring_list | headline, items[str or {title, text}] (2-6) | lead, callout{title, text} (a card under the lead), kicker, source |
| dot_matrix | headline, total (<= 2400), value, label | count (lit dots), caption ("Each dot is one alert"), context, color (`risk`, the default, lights the dots red for bad news such as alerts; set `accent` for good news such as sites moved), source |
| range_bars | headline, ranges[{label, min, max, highlight, value}] (2-6) | unit, min, max, ticks[], lower_is_better, variant (bars; on request faders), source |
| source_page | headline, image (a page PNG from ingest pages/) | focus [x, y, w, h] fractions, tag, crop [x, y, w, h], text, alt, source |
| template_slide | component (marketechture, platform, world-map, product-features) | headline |
| screen | headline | image, or images[2] (cascaded) with labels, or video (+ poster, start click/auto, zoom, loop, volume, fullscreen); callouts[{x, y, text, side}], points, text, alt |
| map | headline | view (world, europe, emea, americas, north_america, latin_america, apac, asia, middle_east, africa, oceania, [w, e, s, n] or auto), style (solid, dots, outline; the look picks one), highlight[ISO codes, country names, EMEA/APAC/Americas, or areas such as Europe, Latin America], legend, sites[city name or {city, lat, lon, label, value, kind: site/hub/pop}] (up to 24), routes[[a, b] by label or city] or "hub", stats[{value, label}] or lead (puts the map on the right), kicker, source |
| gantt | headline, rows[{label, bars[{start, end, state (done, active, planned, risk), label}]} or {label, start, end, state, note}] (2-9; `note` is the text set on the bar, an owner for example. States: `done` a deep bar that recedes, `active` the lit bar, `planned` an outline, `risk` a red outline) | columns[] (or weeks: N), phases[{name, span [first, last], current}], milestones[{at, label, mid}], today (column number, fractional), today_label, kicker, source. Columns count from 1; a bar from 2 to 4 fills columns 2, 3 and 4. A milestone `at: 3` stands at the end of column 3 (`mid: true` puts it in the middle of the column; fractions work) |
| single_pass | headline, steps[{title, text, icon, highlight}] (3-6) | input{label}, output{label}, kicker, source |
| converge | headline, inputs[{title, text, icon, highlight}] (2-8: two or four can lock into one isometric plate, `lock`; three to six run through a `bowtie`; three to eight sweep into a `spiral`, never four) | outputs[...] (0-6, bowtie), hub{title}, lead (spiral and lock), variant (bowtie, spiral, lock; two inputs are always a lock), kicker, source |
| funnel | headline, stages[{value, title, text, highlight}] (3-6; values sourced) | kicker, source |
| maturity | headline, levels[{title, text}] (3-6) | current (1-based, default 1; `current: 0` when nobody has said where the customer stands: no step is lit and no tag is drawn), current_label, target, lead, kicker, source |
| switchboard | headline, items[{title, text, state: on/off}] (3-10) | kicker, source |
| tree | headline, root{title, subtitle, children[...]} (nested) or nodes[{id, parent, title, subtitle}] (flat); up to 4 levels, 6 children per node, 24 nodes | highlight (a node title or id: lights the path from the root; or `highlight: true` on the node), variant (down / right), kicker, source, variant: bilateral (children split left and right; `side: left|right` on a child) |
| acronym | headline, letters[{letter (defaults to the term's initial), term, text, highlight}] (2-6) | word, kicker, source |
| calendar | headline, month (name or 1-12), events[{date or from/to, label, kind: window/freeze/milestone/workshop, active}] (1-6) | year, week_start (mon/sun), note, kicker, source |
| build_step | headline | steps[], current, hub{title, subtitle, rows[str or {text, new}], footer}, nodes[{id, title, text, side, slot, span, link, new}], panel{title, label, sections[{label, items[]}]} |
| topology | headline, nodes[{id, title, x, y, w, h}] | zones[{id, title, x, y, w, h, tone (cato), inner, step}], nodes: subtitle, tone (cato, risk), hero (brighter, breathing halo), pulse (breathing halo on a Cato part), gpu, icon, size, step; links[{from, to, x or y, path[[x, y]...], route (straight, elbow, diagonal, curve; default straight when the ends share a row or column, else one elbow), tone (cato, neutral, muted, risk), dash, both, curve (same as route: curve), flow (false: no traffic on a lit link), step}], brackets[{id, x, y1, y2}], annotations[{id, text, title, x, y, w, to[[x, y]], step}], zones: label_w; nodes: text (body lines); links: label (\\n for two lines), label_at[x, y]; panel{title, items[] (**bold:** lead-ins), x, y}, legend[{line (cato, neutral, risk), label, dash}], legend_x, legend_y, projection: iso (zones as ground plates, nodes as pads by `zone:`, links on the isometric axes; 3-9 nodes) |
| sequence | headline, participants[{id, title, subtitle, cato}], messages[{from, to, text, return, risk} or {note, at}] | outcomes[{guard, risk, messages[] (may hold {loop, messages[]})}] (the alt fragment), fragment (tag on the frame, e.g. Scenario), band{from, to, label, text} (region behind lanes), legend{cato, other, risk} |
| team | headline, people[{name, role, email, photo}] (2-6) | kicker, note{title, text}, source |
| radar | headline, axes (4-8), series (1-3) | note, kicker, source |
| treemap | headline, parts (3-8) | unit, kicker, source |
| trend | headline, trend (4-24) | labels, unit, marks, target, kicker, source |
| pictogram | headline, counts (1-3) | unit, kicker, source |
| battlecard | headline, against, win (2-4), watch (1-4), ask (1-4) | proof, labels, kicker, source |
| harvey | headline, vendors (2-5), capabilities (3-8) | highlight, legend, labels, kicker, source |
| objections | headline, objections (2-4) | labels, kicker, source |
| landscape | headline, x_axis, y_axis, players (3-8) | labels, kicker, source |
| decision_tree | headline, question, branches (2-4) | kicker, source, labels |
| scenarios | headline, scenarios (2-4) | kicker, source, labels |
| forces | headline, driving (2-5), restraining (2-5) | change, kicker, source, labels |
| spectrum | headline, poles, positions (1-5) | kicker, source |
| anatomy | headline, subject, parts (3-6) | kicker, source |
| equation | headline, terms (2-4), result | kicker, source |
| myths | headline, myths (2-4) | kicker, source, labels |
| glossary | headline, definitions (3-8) | kicker, source |
| whats_new | headline, changes (3-8) | kicker, source |
| spotlight | headline, feature, what, why | how, tag, kicker, source |
| positioning | headline, audience, need, product, category, benefit, unlike, difference (the IS line reads "product, category", so write the category as a noun phrase: "one cloud service for network and security") | kicker, source |
| talk_track | headline, beats (2-5) | kicker, source |
| plans | headline, plans (2-4) | per, cumulative, words, kicker, source |
| tco | headline, costs (2-3) | unit, words, kicker, source |
| bom | headline, lines (3-10) | total, words, kicker, source |
| commitments | headline, commitments (2-5) | words, kicker, source |
| stakeholders | headline, stakeholders (3-8) | decision, labels, kicker, source |
| customer_journey | headline, journey (3-6) | labels, kicker, source |
| voices | headline, voices (2-6) | kicker, source |
| contacts | headline, contacts (1-6) | labels, kicker, source |
| criteria | headline, criteria (3-10) | total (the whole count when the slide lists only some, usually the exceptions: counts read "42 of 46" and the ones not listed count as met, so list every one that is not; the total itself needs a fact; the bar layout holds a total of about 50, beyond that ticks or gates), tally (`false` hides every count in every layout), kicker, labels, source |
| scope | headline, in_scope (2-7), out_of_scope (1-6) | assumptions, kicker, source |
| risks | headline, risks (3-6) | kicker, note, source |
| raci | headline, roles (2-6), tasks (3-8) | kicker, source |
| faq | headline, questions (2-6) | kicker, source |
| findings | headline, findings (2-5) | kicker, source, labels |
| recommendation | headline, recommend, because (2-4) | needs, by, kicker, source, labels |
| swot | headline, strengths (1-4), weaknesses (1-4), opportunities (1-4), threats (1-4) | kicker, source, labels |
| gap | headline, gaps (2-6) | scale, kicker, source, labels |
| kpi | headline, kpis (2-6) | period (`closed` reads `good: true` as "Target met" and `good: false` as "Target missed"; `open` reads "On track" / "Off track"; review and readout decks default to closed, every other deck type to open), per-KPI `status` (up to three words, replaces the word), kicker, source, labels (or `words`) |
| retro | headline, went_well (1-5), to_improve (1-5) | next, labels, kicker, source |
| waterfall | headline, start, deltas (2-6) | end, unit, note, kicker, source |
| heatmap | headline, across (3-8), down (2-7) | scale, note, kicker, source |
| open_questions | headline, unresolved (2-6) | kicker, source, labels |
| breakout_groups | headline, breakouts (2-6) | kicker, source, labels |
| parking_lot | headline, parked (2-9) | kicker, source, labels |
| pros_cons | headline, pros (1-5), cons (1-5) | kicker, subject, verdict, source, labels |
| kill_chain | headline, attack (3-7) | kicker, source, labels |
| policy_rule | headline, rule | examples, kicker, source, labels |
| incident | headline, entries (3-8) | kicker, source, labels |
| site_profile | headline, profile | kicker, source, labels |
| poll | headline, votes (2-6) | kicker, question, total, unit, words, source |
| decisions | headline, decisions (2-6) | open (`open: true` on a decision draws it not yet agreed: an open Ring, and blank lines to write the owner and date on; `open: true` on the slide gives a blank log for the room. Leave `by` and `when` out rather than typing underscores), kicker, words, source |
| takeaways | headline, takeaways (2-4) | kicker, source |
| day_in_life | headline, moments (3-7) | kicker, words, source |
| pyramid | headline, tiers (3-5) | kicker, source |
| iceberg | headline, above (1-3), below (2-5) | kicker, source |
| bullseye | headline, rings (2-4) | kicker, source |
| fishbone | headline, effect, causes (3-6) | kicker, source |
| status | headline, workstreams (3-7) | kicker, source, labels |
| okrs | headline, objective, key_results (2-5) | kicker, source, labels |
| waves | headline, waves (2-6) | kicker, source, unit, labels |
| countdown | headline, deadline, days (0-9999) | kicker, source, of, marks, labels |
| storyboard | headline, frames (3-6) | kicker, source |
| principles | headline, principles (3-6) | kicker, source |
| impact_chain | headline, chain (3-6) | kicker, source |
| use_cases | headline, cases (3-6) | kicker, center, source |
| north_star | headline, goal, measures (2-5) | kicker, source, labels |
| change_impact | headline, impacts (2-6) | kicker, change, source, labels |
| standards | headline, frameworks (2-8) | kicker, source, labels |
| benefits | headline, benefits (2-5) | kicker, source, labels |
| swimlanes | headline, across (2-5), lanes (2-5) | highlight, kicker, source |
| kanban | headline, board (2-4) | highlight, kicker, source |
| day_plan | headline, slots (3-8) | end (when the day ends: without it the last slot gets no length bar), highlight, kicker, source |
| dependencies | headline, dependencies (3-7) | kicker, source |
| exercise | headline, task, minutes (1-120) | steps, output, groups (six words at most: "Same tables, then the whole room"), kicker, source |
| quiz | headline, question, choices (2-5) | answer, explain, kicker, source |
| persona | headline, persona, cares (2-4), pains (2-4), say (1-4) | avoid, kicker, source |
| do_dont | headline, do (2-5), dont (2-5) | labels, kicker, source |

Technical diagrams: `topology` takes coordinates in inches (slide 13.333 x 7.5; keep x 0.6-12.73,
y below the headline at ~1.55 and above 6.45). A link between two boxes that share a row or a column
is routed straight (pin it with `y:` or `x:`); anything else takes a `path`. Zones nest by geometry. Step 0
is the frame, each later `step` is one click. Two consecutive topology slides with the same ids Morph:
keep unchanged parts at the same coordinates and only what changed moves. `sequence` fits its rows to
the space (about 16 rows with a legend), anchors each label beside its arrow's tail, and breaks a
lifeline around a label too long for one lane gap. Lanes pair across consecutive sequences by `id`, so
give different actors different ids (`app_built`, `app_public`).

Chart types: `column`, `bar`, `line`, `stacked`, `doughnut`, `area`. `highlight` is a
1-based category index or a series name. A series may carry its own palette `color` (status
colours in a stacked chart). `data_table: true` adds PowerPoint's native data table under the
plot (exact values stay editable; its legend keys replace the legend; set `number_format`,
e.g. `'0.00'`); with an insight, `chart_width` (default 7.7in) widens the chart. `gap_width`
sets the bar gap.

Report tables: `table` switches to compact mode by itself above 7 rows or 6 columns, or with
`density: compact`. Compact mode fits up to 18 rows and 10 columns with the real font metrics
(13pt down to 10.5pt), right-aligns numeric columns, mutes `n/a`, and wraps sentence columns
when they would overflow. Rows may be dicts for a hierarchy:
`{cells: [...], level: 0}` total (tinted, semibold), `1` group (closed by a Cato Green rule),
`2` sub-group (indented, quieter); `highlight: true` lights one row. Header labels may use
`\n` for a two-line header. Keep the `note` to two lines.

Icons: any concept word - `branch`, `store`, `remote access`, `VPN`, `ZTNA`, `AI agents`, `firewall`, `SaaS`,
`data center`, `IoT`, `XDR`, `attacker`... resolved by `cps.compose.icons.find` to one of the 42 official Cato
icons (from the skill folder, `PYTHONPATH=scripts .venv/bin/python -c "from cps.compose import icons; print(icons.names())"` lists them). A word with no match draws
no icon, and there is no picture of an attacker: threat words get the malware icon, protection words the shield.
Look at the render before trusting an icon to say what you meant. Every icon in a deck is drawn in one ink (the
accent on a dark slide, Cato green on white, white on a green tile), so a row of them reads as one set, and the
shapes an icon uses to cover its own lines take the colour of the card under it. `meta.icons: official` keeps the
set's official colours, with the firewall and sandbox icons in threat red.

Video: `screen` with `video:` embeds the file as PowerPoint does (one media part, the 2006
video link and the 2010 `p14:media` embed, a poster frame, a media hyperlink). It plays In
Click Sequence by default (`start: auto` plays after the builds); on the play click the video
grows from its frame to fill the slide (`zoom: false` keeps it framed) and a click on the video
pauses it. Without `poster:` a frame is grabbed with ffmpeg. Videos are not re-encoded, so the
deck is as large as its media.

Customer logo: `logo:` on `title` and `closing` sets the supplied file (PNG/JPG, transparent background) to the right of
the Cato logo behind a hairline divider, unaltered, on a shaded white plate where the surface is dark or green, so a
coloured mark keeps its contrast; it fades in with the kicker. Use the customer's own artwork, never a screenshot.

Imagery: `device`, `photo_split`, `image_ring`, `demo` and `screen` show only what the user supplies
(screenshots, approved photography). Without a file they render a clearly labelled brand
placeholder and QA warns - never stock photos, generated people or mocked-up product UI.

A running order with no room for section dividers can still have chapters: put `chapter: "Title"` on the
first content slide of each one. It numbers the chapter, gives it and the slides after it the eyebrow, and
drives the Pulse pine/charcoal rhythm, exactly as a `section` slide would.

An appendix follows the `closing`. It opens with a `section` titled Appendix (Anexo, Annexe and Anhang work too) or
marked `appendix: true`; `appendix: false` keeps a section of that name as an ordinary chapter. Give each page a
kicker in the form `Appendix · GROUP · ITEM` (add `· 1 of 2` for a table split across pages). The divider becomes an
index of the pages: one column per group (pages with no group go under Reference), each entry a link to its page,
split pages merged into one entry ("63–64"). Every page links back to the index, and the index links back to the
close. On a story slide, `detail: GROUP · ITEM` (or an appendix slide's `id`) adds a footer link to that detail.
A page or two needs no divider. When every slide after the last `closing` or `cta` has a kicker (or headline)
starting with Appendix, or is marked `appendix: true`, those slides are the appendix, with no index. Each one links
back to the close.

The limits in the table are per field. A slide still has to stay inside its mode's word budget
(`storytelling-rules.md`): six list items of 24 words each fit the list and overrun every budget. On one slide,
`motion: none` draws it complete with no build (its transition stays), and `motion: standard` gives it a fuller
build than the deck's.

Content slides inside a chapter get a chapter eyebrow ("01 · CHAPTER TITLE") automatically
when they have no `kicker`; set `eyebrow: false` on a slide to drop it, or `short:` on a
section for a shorter eyebrow. A `kicker` takes the eyebrow's place, so that slide shows no
chapter number: leave the kicker off the first slide of a chapter if the number matters. Relative
`image`/`screenshot`/`photo` paths resolve against the spec's folder, then the skill folder.

Words a layout writes itself (column heads such as "Owner", states such as "On track", tags such as
"Recommended", the "By" before a date) are English defaults. A 2.0 kind that lists `labels` among its
fields takes your own words: `labels: {on_track: "Green", by: "Due"}`. A few room kinds (poll, decisions,
day_in_life) call the same field `words:`. references/archetypes.md lists
the words each kind writes and their keys. Write the field a label leads into to read after it: with the
default "By", a recommendation's `by:` is a date ("By 30 June"), not "Date to agree".
