# Slide archetype library

Generated from `scripts/cps/compose/archetypes/__init__.py` (`python -m cps.docs`). Rendered previews: `templates/archetypes/<name>.png`; full deck: `examples/gallery/`.

Choose by the *shape of the idea*, not by habit. `archetype: auto` picks from the fields you supply and avoids three identical compositions in a row.

| Archetype | Group | Purpose | Use when |
|---|---|---|---|
| `title` | hero | Open with the deck's single most important idea as a takeaway headline. | Always first. Headline states the thesis, not the topic. |
| `section` | hero | Signal a new chapter and show progress through the story. | Decks of 10+ slides with 3+ chapters. Not needed in short decks. After the closing, a divider titled Appendix (or `appendix: true`) opens an appendix: it becomes a linked index of the pages that follow, filed by their kickers ('Appendix · AMER · Metric 6'). |
| `statement` | hero | Land one big idea with dramatic type and nothing else. | Tension, turning point or punchline. Max ~1 per 4 slides. |
| `big_number` | hero | Make one statistic impossible to ignore, with its meaning beside it. | A single, sourced number carries the argument. |
| `quote` | proof | Let a customer or analyst say it in their words. | Verbatim, attributable quote only (never invented). |
| `closing` | hero | Close the loop on the opening idea; the ring returns to where it started. | Always last. |
| `exec_summary` | narrative | Give the whole argument in 3-4 claims an executive can repeat. | Slide 2 of an executive or strategy deck (pyramid principle). |
| `agenda` | narrative | Show the route through the story; reused with 'active' as a progress recap. | Talks over ~20 minutes. Skip in short decks. |
| `pillars` | narrative | Three (or four) parallel ideas of equal weight - e.g. Visibility, Context, Control. | A framework with parallel parts. Not for sequences (use process). |
| `stat_row` | data | 2-4 sourced metrics that together prove one claim. | Evidence slide; every number needs a source. |
| `comparison` | narrative | Contrast the status quo with the Cato way, point by point. | Legacy vs converged, before vs after, option A vs B. |
| `before_after` | signature | Signature convergence story: scattered point products Morph into one platform. | Once per deck, at the turn from problem to solution. Produces 2 slides. |
| `timeline` | narrative | Change over time - history, milestones, threat evolution. `variant: horizon` stands 3-6 events on the lit edge of a planet. | 3-7 dated events. |
| `roadmap` | narrative | What happens when: phases with outcomes - or, with `milestones`, 5-12 milestones on a racetrack road that runs out along the top and back along the bottom. `variant: groove` presses either road into the surface, its milestones dished buttons that light as the light reaches them. | Plans, adoption journeys, migration phases (2-4 phases); a 12-month programme, a quarterly release train or site waves (5-12 milestones: variant racetrack). |
| `case_study` | proof | Customer proof: challenge, approach, measured outcome. | Only with a real, approved customer story and sourced outcomes. |
| `cta` | narrative | The ask: concrete next steps with owners and dates. `variant: climb` raises the steps like a staircase to the ask, lit at the top. | Penultimate slide of pitch, executive and strategy decks. |
| `process` | diagram | A linear sequence where order matters. | How something works, step by step (3-6 steps). |
| `cycle` | diagram | A continuous loop built from ring segments. | Lifecycles and feedback loops (detect, respond, learn). |
| `layers` | diagram | Layered technical architecture, explained bottom-up. `explode: true` adds a slide before it: the platform as one closed block, which Morph then opens into the stack. | Stacks: edges -> network -> security -> management. |
| `hub_spoke` | diagram | One platform at the centre, connected to everything it serves. | Platform overviews: users, sites, cloud, AI agents around the Cato Ring. |
| `flow` | diagram | A data path through the platform - where traffic goes and what inspects it. | Technical briefings: users/sites -> Cato PoP/SPACE -> internet/SaaS/DC. |
| `matrix` | diagram | Position options on two dimensions; highlight where Cato sits. | Market maps, prioritisation, risk vs effort. |
| `capability_grid` | diagram | A family of capabilities shown as one system (icon, name, one line). `variant: hive` sets 3-6 of them as interlocking hexagon cells of one honeycomb. | Product breadth; 3-8 capabilities. Not for steps or proof. |
| `ring_stats` | data | Percentages as Cato Ring gauges - the arc sweeps to each value. `variant: dial` sets each value as a native doughnut in a moulded dial; `variant: faders` shows 2-8 values as lit levels rising on pressed tracks. | 1-4 sourced percentages (adoption, coverage, reduction); up to 8 as faders. |
| `venn` | diagram | Two or three domains converging on one idea (networking + security + AI = Cato). | Convergence and intersection stories. |
| `chart` | data | A native, editable chart with one insight called out. | Trends, comparisons and shares from real data. |
| `table` | data | Precise comparison where exact values matter. | Feature/requirement matrices (up to 7 rows); report tables in compact mode (up to 18 rows and 10 columns; rows as {cells, level 0-2, highlight} for total, group and sub-group). |
| `image_ring` | media | Brand Hub 'frame and silhouette': imagery revealed through the Cato Ring. | Industry or human context; needs a real, licensed, high-resolution image. |
| `demo` | media | Product demonstration with numbered callouts revealed one by one. | Walkthrough of a real screenshot of the Cato Management Application. |
| `bento` | signature | A rich overview in mixed-size tiles: one glowing feature tile and 1-5 supporting tiles (metrics, icons, short text). | Platform overviews, 'what you get', a launch summary. More visual than a capability grid. |
| `orbit` | signature | Capabilities or edges orbiting the Cato Ring - one platform, everything connected. | 3-8 parts of one platform, or everything one service reaches. Optional lead text on the left. |
| `globe` | signature | The global network: a dotted globe with lit PoPs, radar ripples and routes, beside sourced numbers. | Global reach, backbone, PoP coverage, follow-the-sun operations. Numbers must be sourced. |
| `map` | signature | Real geography: the world, a region or any crop, with the countries that matter lit, sites and PoPs where they really are, and routes with light running them. | Coverage, regional footprint, customer sites, data residency, PoP reach - anything where *where* is the point. Sites by city name (assets/geo/cities.csv) or lat/lon; numbers sourced. |
| `gantt` | data | A programme plan: workstreams against weeks (or sprints, months), bars by state, milestones and a today line. | Rollout, migration, PoV or deployment plans - who does what, when, and where the plan stands today. |
| `single_pass` | diagram | One path through every engine: the traffic loops once through each inspection step, with light circling every loop. | Single-pass inspection (Cato SPACE), or any journey that goes through stages rather than past them. 3-6 engines. |
| `converge` | signature | Many become one: point products narrow as beams of light into the platform and fan out as outcomes (bowtie), or each capability's tail sweeps into the Ring (spiral). | The convergence thesis in one picture: tools, inputs or teams becoming one platform. Pair with before_after or use instead of it. |
| `funnel` | data | Narrowing stages with sourced values: what goes in, what survives each stage, the few things that come out. | Noise to signal (events -> alerts -> stories -> actions), pipelines, triage. Every value needs a source. |
| `maturity` | narrative | A staircase of maturity levels: where the customer stands today, the target, and the steps between. | Maturity models, adoption journeys, 'from here to SASE' - when the steps are cumulative. |
| `tree` | diagram | A hierarchy: who reports to whom, escalation tiers, governance, or a taxonomy - with one lit path from the root to what matters. | Account and project governance, support and escalation paths, org charts, capability trees. Up to 4 levels and 24 nodes; wide trees stack their lower levels on rails. |
| `calendar` | data | A real month with the plan on it: change windows as lit bars behind the days, a freeze in Risk, milestones ringed, workshops dotted, each named in a rail. | Cutover dates, change windows and freezes, workshop schedules, a PoV month - when the dates themselves matter. |
| `acronym` | narrative | An acronym unpacked letter by letter: each letter large on its own card, its term and what it means. | Explaining SASE, SSE, ZTNA, CASB, XDR - or a customer's own initiative name. 2-6 letters. |
| `switchboard` | diagram | Controls as switches: what the policy turns on, and what stays off. | Policy and capability toggles, a 'what we switch on in phase 1' list, feature enablement. 3-10 items. |
| `options` | narrative | 2-4 options or packages side by side, with the recommended one raised and lit. | A decision slide: options, tiers, deployment paths. Mark exactly one recommended. |
| `device` | media | A real product screenshot on a native laptop, browser, monitor, tablet or phone mockup standing on a contact shadow - one device (phones and tablets may turn), an ecosystem of two or three, or a fan of screens - with numbered points. | Product moments. Supply the screenshot (never mock up UI); without one a labelled placeholder is used. |
| `photo_split` | media | An editorial moment: the user's photograph full-bleed with a glass card carrying the message. | Customer, people or place stories. Photos come from the user (no stock, no generated people). |
| `zoom_focus` | signature | Two slides: an overview of 3-6 tiles, then Morph pushes the camera into one tile for detail. | Drilling from a framework into one part. Produces 2 slides. |
| `ring_list` | narrative | 3-6 short points with open-ring bullets drawn along a rail (Robin-Video's list scene). | Checklists, 'what you get', takeaways - points short enough to read at a glance. |
| `dot_matrix` | data | A unit chart: every dot is one event (an alert, a user, a site) and the ones that matter are lit. | A scale story - '1,000 false alarms a day' - where counting makes the point. Numbers sourced. |
| `range_bars` | data | Ranges on one axis (latency, error rates, cost bands), with the Cato range lit. `variant: faders` stands each range on its own pressed track against a round scale. | Comparing typical ranges rather than single values; mark lower_is_better when it is. |
| `source_page` | proof | Show the source: a real page with a focus frame on the key region and a tag naming the takeaway. | Proof from a report, a policy, a dashboard export. Page images come from ./cps ingest (pages/). |
| `screen` | media | The user's own screenshots or screen recordings, framed on the look's stage; a recording plays natively and glides up to fill the slide. | Product demos and walkthroughs. Real captures only (never mocked-up UI); 1-2 screenshots, or one video. |
| `build_step` | diagram | One step of a rollout: a progress rail, a diagram around the Cato SASE Platform that gains this step's parts, and what the team does and gets. | Step-by-step deployments and adoption rollouts told over several slides (3-12 steps); consecutive steps Morph. |
| `topology` | diagram | A system architecture drawn natively: zones (clouds, planes, sites) holding components, joined by straight, filleted-elbow or curved neon links with traffic running them, with notes on what travels where. | Architecture and deployment-model slides that must stay faithful to an engineering diagram; two slides of the same system Morph (a boundary moves, a part leaves). |
| `sequence` | diagram | A sequence diagram: participants (Cato parts lit), lifelines, calls and returns in order, processing notes, and the outcomes as an alt fragment. | How a request travels and what decides it - an inspection path, an API exchange, an enforcement flow. 2-7 participants, up to ~16 rows. |
| `team` | media | The people behind the account: portraits framed by a thin Cato Ring, with name, role and contact, and a note on how the team works. `variant: fan` puts the customer at the centre and fans the team round them, light running in along each line. | Account-team and introductions slides. Photos come from the user (never stock or generated people). |
| `template_slide` | reuse | Reuse an approved component slide from the official template, re-themed. | The marketechture, platform diagram, world map or product features artwork fits the point. |
| `radar` | data | Several qualities scored on one scale of 0 to 100 and read as a shape: where something is strong, where it is thin, and how two or three things compare. | A maturity, readiness or fit assessment: 4-8 short axis names and 1-3 series, each a name and one score per axis (0-100). The first series is lit unless another has `highlight: true`. `note` adds a line under the key. `variant: petals` draws a single series as a rose of petals. |
| `treemap` | data | How one whole divides into its parts, each drawn with an area in proportion to its share. | A budget, a traffic mix, where the time or the risk goes: 3-8 parts, each a `label` and a `value` (a number, or written with its unit such as "$1.2M"), with an optional short `note`. `unit` sets the unit for plain numbers. The largest part is lit. `variant: strip` cuts one bar across the slide instead. |
| `trend` | data | One measure over time as a single large line, with the latest value called out large. | A KPI, an adoption curve, incidents by month: 4-24 numbers in `trend`, in order. `labels` names the points (the first and last, or one per point); `unit` ("%", "ms", "$") is set with the numbers; up to three `marks`, each `at` (a point's position counted from 0, or its label) and a short `note`, annotate moments on the line; `target` draws the goal as a dashed rule. `variant: area` fills under the line and names the gap to the target. |
| `pictogram` | data | A count made human: how many out of how many, drawn as rows of people with the counted ones lit. | Adoption, coverage, a survey result: 1-3 counts, each a `label`, a `value` and the `of` it is out of ("38 of 50 sites"). Large totals are scaled so one figure stands for several, and the slide says how many; `unit` names what is counted ("users") for that line. `variant: bars` sets each count as a bar of pips instead. |
| `battlecard` | narrative | Position against one alternative on a single card: where we win, where they push back, what to ask. | An internal competitive brief or deal review that arms a seller against one named alternative. 2-4 wins, 1-4 pushbacks and 1-4 questions, each a short line. |
| `harvey` | data | Score several options against the same capabilities with Harvey balls, from none to full. | A side-by-side coverage comparison where the answer is a degree, and the pattern should read before the words. 2-5 options across, 3-8 capabilities down, scores 0-4. |
| `objections` | narrative | Answer the objections a buyer raises, each beside the reply and the proof behind it. | Preparing a seller for the pushback they will hear: what the other side says, what to say back, and the evidence. 2-4 objections, one short sentence each, a reply of one or two. |
| `landscape` | data | Place the players in a market on two axes, and show where we stand among them. | A positioning or market map: two dimensions that matter to the buyer, three to eight players, ours among them. Each axis names its two ends. |
| `decision_tree` | diagram | Lay out one question and where each answer to it leads, with the path you recommend lit. | A decision with two to four possible answers, each leading to a different next step: an if-this-then-that for a design choice, a rollout order or a buying decision. Mark one branch `recommended`. `variant: paths` sets the question across the top with the answers dropping beneath. |
| `scenarios` | narrative | Show the futures a plan could run into, side by side, with the one you plan for marked. | A forecast, a business case or a risk discussion with two to four scenarios, listed from best to worst. Mark the one you plan around `base: true`; give each a `value` (a number for the outcome) and a `likelihood` if you have them. `variant: cards` sets them as cards with a likelihood meter on each. |
| `forces` | diagram | Weigh what pushes a change forward against what holds it back. | A change being argued for (a migration, a new policy, a vendor switch) with two to five driving and two to five restraining forces, each a short phrase with an optional `weight` of 1 to 3. Name the change in `change`. `variant: field` sets the forces as chips around the change with a count on each side. |
| `spectrum` | diagram | Place one or more things on a line between two opposite ends. | Where something sits between two poles: a maturity stance, an operating model, a risk appetite, or where we are against where we are going. `poles` names the two ends; each of the one to five `positions` has a label, an `at` from 0 to 100 and an optional note, and one may be `highlight`. `variant: scale` gives each position its own short track, stacked as rows. |
| `anatomy` | diagram | Show what one thing is made of: name the subject and point out its parts, each with a line on what it does. | Explaining a product, a site, a service or a stack by its parts: a Socket, a PoP, the platform. 3-6 parts, each a short title and, when there is more to say, one line. `variant: exploded` cuts the subject into slices pulled apart, for parts that sit in layers. |
| `equation` | narrative | Show that a few things together make one result: this plus this gives that. | A proposal, a launch or a pitch where the value is a combination: two to four parts that add up to an outcome. Each term and the result a short title and, when there is more to say, one line. `variant: blocks` stacks the terms beside a result block of the same height. |
| `myths` | narrative | Set straight what people believe about a subject: each myth beside the fact that answers it. | Training, enablement or an early meeting where a room holds a few wrong ideas (it is slow, it means a rip and replace, it is only for big companies). 2-4 pairs, the myth a sentence as people say it, the fact a sentence or two. `variant: split` sets them as a page in two. |
| `glossary` | narrative | Say what the words mean: a few terms the room will hear, each with a plain meaning. | Training, onboarding or the opening of a technical session: 3-8 terms (acronyms, product names, jargon) with a sentence each. `variant: list` sets them as a dictionary page. One acronym spelled out letter by letter is `acronym`. |
| `whats_new` | narrative | What shipped: the changes in a release, each tagged new, improved, fixed or in preview. | A launch, a quarterly what's-new or a release briefing that lists what changed. 3-8 changes, each a short title, its tag, and (on every change or none) one line on what it means. |
| `spotlight` | narrative | One feature in the spotlight: its name, what it is, why it matters and how to start using it. | A launch or what's-new deck that gives one feature its own slide. A name of a few words, one sentence on what it is, one on why it matters, and up to four short steps to use it. |
| `positioning` | narrative | The positioning statement: for whom, what they need, what the product is and does, and what sets it apart. | A launch, pitch or messaging slide that states the positioning in one sentence. Each clause a short line (audience, need, product, category, benefit, the alternative, the difference). |
| `talk_track` | narrative | How to talk about it: the beats of a pitch or demo, what to say at each, what to ask and what to show. | Enablement for a launch: a talk track, demo script or call plan in 2-5 beats. Each beat says something; a question to ask, a thing to show and a time are optional. |
| `plans` | narrative | Lay out the plans or editions a customer can choose from: what each costs, who it suits and what it includes. | A proposal or pitch that ends on a choice of packages. 2-4 plans, each a name, an optional price and 'for' line, and 2-6 short included lines; one may be `recommended`. Set `cumulative: true` when each plan includes everything in the one before (it then lists only what it adds), and `per` for the price's unit ("per site per month"). |
| `tco` | data | Compare what two or three ways of running the estate cost in total, part by part, and name the gap. | A business case, proposal or executive readout that weighs today's cost against the alternatives over the same term. 2-3 scenarios in `costs`, each a `name` and 2-5 `parts` (a label and a number); set `unit` ({prefix, suffix, label}) once for every figure. The last scenario is the one argued for unless one says `highlight: true`; the first other one is the reference. |
| `bom` | data | List what is in the order: each item with its quantity and a short note, and the total at the foot. | A proposal, quote or technical readout that shows what the customer is buying (sockets, licences, services) line by line. 3-10 `lines`, each an `item`, an optional `qty` and an optional `note`; an optional `total` (a figure, or {label, value}). Lines without a quantity show as included. |
| `commitments` | proof | State what is promised in numbers: each commitment a figure and what it means, and what happens if it is missed. | A proposal, contract summary or executive readout that sets out service levels or guarantees. 2-5 `commitments`, each a `metric` ("99.999%", "4h"), a `title` and an optional `text`; add `if_missed` to say the remedy, and `highlight: true` on the one to light. |
| `stakeholders` | narrative | Show who has a say in a decision, how much, and whether they are for it or against it. | An account plan, deal review or proposal that maps the people around a decision: 3-8 people, each with a stance (champion, supporter, neutral, sceptic) and an influence from 1 to 3. |
| `customer_journey` | narrative | What a customer goes through stage by stage, how each stage feels to them and what we fix where it hurts: a mood line rising and falling across the stages. | Showing a customer's or user's experience as stages with their highs and lows (onboarding, a support case, buying, the first ninety days), and where we step in. |
| `voices` | proof | What people said in their own words: a few short quotes from customers, users or the team, each with who said it, one of them lit. | Letting customers, users, analysts or the team speak for a point: interview findings, pilot feedback, what the help desk heard after the change. |
| `contacts` | narrative | Whom to call: the people on our side (or theirs) with their role, what to ask each of them about and how to reach them. | Closing a proposal or a kickoff with the team the customer will deal with, an escalation path, or the named contacts for a project. |
| `criteria` | proof | Show where each requirement or success criterion stands: met, partly met, open or not applicable. | An RFP compliance summary, the acceptance criteria of a pilot, or the exit gates of a phase. 3-10 criteria of a short line each, every one with a state and an optional note of a few words. When the slide lists only some of a larger set (the five exceptions of 46 requirements), give `total: 46`: every count then reads against it ("41 of 46"), and the requirements not listed count as met, so list every one that is not. `tally: false` hides every count in every layout, `total` with them. |
| `scope` | narrative | Draw the line around the work: what is in scope, what is left out, and what the plan takes as given. | A proposal, statement of work or pilot plan that has to be clear about its boundaries. 2-7 things in scope, 1-6 out of scope and up to 4 assumptions, each a short line. |
| `risks` | narrative | Name the risks, how likely and how costly each is, and what holds it down. | A proposal, plan or review that has to show its risks were thought about. 3-6 risks, each with a likelihood and an impact of low, medium or high, and an optional mitigation and owner. |
| `raci` | narrative | Say who does what: for each task, who is responsible, who is accountable, who is consulted and who is told. | A proposal or delivery plan that has to agree roles between the customer, Cato and a partner. 2-6 roles across and 3-8 tasks down, each cell R, A, C or I (or empty). |
| `faq` | narrative | Answer the questions a buyer or a board will ask, one plain answer each. | The objections and clarifications slide of a proposal or RFP response, or a briefing's Q&A. 2-6 questions of a line or two, each with an answer of a few sentences at most. |
| `findings` | proof | What a proof of concept, a pilot or an assessment found: each finding with how serious it is, the evidence for it and the action it calls for. | A results readout. 2-5 findings, each with a severity (high, medium, low or info) and, when there is more to say, one line of evidence and one action. `variant: ledger` sets them as rows of one sheet. |
| `recommendation` | narrative | The one thing we advise: the recommendation as a sentence, the reasons for it, what it takes and by when. | The slide a readout builds up to. One sentence of advice, 2-4 reasons, and optionally up to four things it needs and a date. `variant: stamp` centres a short recommendation and seals it with a Ring. |
| `swot` | narrative | Strengths, weaknesses, opportunities and threats as four fields: what is ours and what is outside us, what helps and what harms. | An assessment's summary view, or the case for change. 1-4 short items in each of the four lists. `variant: bands` sets them as four rows instead of a grid. |
| `gap` | data | Where each dimension stands today against where it should be, on one scale of 0 to 5. | A maturity or capability assessment: 2-6 dimensions, each with a score for now and a target. `scale` names the ends of the scale or every step. |
| `kpi` | data | Show a handful of measures against their targets: each value, which way it is heading and whether that is good. | A quarterly or account review that opens on the numbers. 2-6 KPIs, each a display value with an optional target, trend and recent history. `good: true` or `false` on a KPI says whether it is where it should be, and its word depends on the period. A closed period (`period: closed`, a quarter that has ended; the default in review and readout decks) reads "Target met" or "Target missed": set `good` by whether the figure met its target. An open period (`period: open`, the default in every other deck type) reads "On track" or "Off track". A KPI's own `status:` (up to three words) replaces its word; `labels:` renames any of them (good, bad, met, missed, target, up, down, flat), and `words:` still works for the same. |
| `retro` | data | Look back on a quarter, a pilot or a rollout: what went well, what to improve, and what happens next. | A review that has to be honest about both sides and end on actions. 1-5 short notes a group. |
| `waterfall` | data | Walk from one total to another through the steps that moved it: what added, what took away, where it landed. | A cost, revenue, headcount or site-count bridge in a review or a business case. A start value and 2-6 signed steps; the end total is worked out. |
| `heatmap` | data | Show how much of something there is across two dimensions at once, so the pattern reads before any cell does. | Coverage, readiness, adoption or risk by site and by control, by team and by quarter. 2-7 rows by 3-8 columns, each cell a level from 0 to 4. |
| `open_questions` | narrative | What the room still has to find out: the questions nobody can answer yet, who is chasing each one and by when. | A workshop, review or proposal that ends with things still open. 2-6 questions of about ten words, with an `owner` and a `by` date where they are known; mark the one that matters most with `lead: true`. Use `faq` instead when the slide holds answers. |
| `breakout_groups` | narrative | Who goes where in a workshop and what each group does: the groups, their tasks, the people in them and the room each one uses. | A workshop or training day that splits the room. 2-6 groups, each with a short `name` and a `task` of about twelve words, and `people` (a short string) and a `room` where they are known. |
| `parking_lot` | narrative | What the room parked: the points raised that are worth keeping but not for today, who raised each one and what happens to it next. | A workshop, review or readout that set things aside. 2-9 parked items as short titles, with `raised_by` and a `next` step where they are known. Use `open_questions` when the items are questions with owners and dates. |
| `pros_cons` | narrative | The case for and against one choice, point by point, with how much each point weighs and where the room came down. | A decision slide in a proposal, review or workshop. 1-5 `pros` and 1-5 `cons` as short phrases, each with an optional `weight` of 1-3; an optional `subject` (the choice being weighed) and `verdict`. |
| `kill_chain` | diagram | How an attack runs, stage by stage, and where a control breaks the chain. | A security pitch, a threat briefing or an incident review that shows the attacker's steps in order. 3-7 stages; each a `stage`, optionally `what` the attacker does there and `stopped_by` naming the control that breaks the chain at that stage. `variant: lanes` sets the defence's answer under every stage. |
| `policy_rule` | diagram | One access or security rule, read out as a sentence: who, using what, from where and when, then what happens. | A policy design, a proof of concept or a training deck that explains a single rule. `rule` holds `who`, `what` (the application or traffic), `then` (the action) and optionally `where` and `when`; `examples` (1-3) are short lines of traffic the rule matches. `variant: blocks` sets the parts on a rail that runs into the action. |
| `incident` | narrative | How an incident unfolded, entry by entry, and how long it took to detect, contain and recover. | An incident review, a post-mortem or a readout of a proof of concept. 3-8 `entries` in time order, each a `time` (09:40, Day 2 09:40, Tue 09:40, 2026-03-04 09:40 or T+15m), a `title`, optional `text` and an optional `state` (detect, contain or recover) on the entries where the incident changed state. `variant: clock` lays the entries on a time axis with the spans bracketed. |
| `site_profile` | narrative | One site's facts on a page: what it is, how many people work there, what is installed and how it connects. | A design, rollout or cutover deck that introduces a site before its plan. `profile` holds the site's `name` and optionally its `type`, `users`, `circuits` (a short list), `kit` (a short list of what is installed) and `notes`. `variant: sheet` sets the facts as a data sheet beside a small living diagram of the site. |
| `poll` | data | Show what the room said: the answers to one question, each option's share, the leader lit. | A workshop, session readout or survey result. 2-6 options, each a `label` and a `value` (a count of votes, or a share written with %); optional `question` and `total` (how many answered). |
| `decisions` | narrative | Record what a session decided: each decision in plain words, who owns it and by when. | The end of a workshop, steering meeting or working session. 2-6 decisions, each a `title` with an optional `by` (owner), `when` and a line of `text`; `highlight: true` lights the one that matters most. A decision not agreed yet takes `open: true`: it draws an open Ring with no tick, and any owner or date it lacks as a blank rule to write on. `open: true` on the slide opens every decision: a blank log the room fills in during the session (leave `by` and `when` out; never type underscores). |
| `takeaways` | narrative | Leave the room with the two to four things to remember, each big enough to read from the back. | The close of a talk, a workshop or a training module: 2-4 takeaways, each a short `title` with an optional line of `text`. The first is lit, or the one with `highlight: true`. |
| `day_in_life` | narrative | Walk through one person's working day, morning to night, and show where it hurts. | A persona or user-journey moment in a discovery readout, workshop or pitch: 3-7 moments in time order, each a `time` and a `title` with an optional line of `text`; `pain: true` marks the moments that hurt. |
| `pyramid` | diagram | Show what rests on what: a few tiers that narrow from a broad base to the one thing at the top. | A hierarchy of needs, priorities or capabilities where each layer depends on the one beneath it. 3-5 tiers, apex first; one may be lit. |
| `iceberg` | diagram | Show that what everyone sees is the small part: a few visible things above a waterline, the larger hidden ones under it. | Hidden costs, hidden risk or hidden work: the licence bill everyone knows about and the effort nobody counts. 1-3 things above the surface, 2-5 below. |
| `bullseye` | diagram | Rank a few things by how close to the centre they sit: what is core, what comes next, what is at the edge. | Priorities, scope or focus: the one thing that matters most and the rings around it. 2-4 rings, centre first. |
| `fishbone` | diagram | Trace an effect back to its causes: the problem at the head, the groups of causes branching off one spine, the specific reasons on each branch. | A root-cause review, a post-incident readout or a workshop that sorts why something happens. One effect and 3-6 causes, each with up to three short sub-causes. |
| `status` | data | Where each workstream of a programme stands: on track, at risk, off track or done, with how far it has come and the one thing to know about it. | A programme or project status update, a steering-committee review, a rollout readout. 3-7 workstreams, each with a state and, when there is more to say, a short note, an owner and progress (0-100). `variant: wells` groups them by state with a count on each group. |
| `okrs` | narrative | One objective and the key results that measure it, each with how far it has come: the goal first, then the evidence of progress toward it. | An OKR review, a quarterly plan, a programme's success measures. One objective in a sentence and 2-5 key results, each a short title with, when known, progress (0-100) and a value such as '38 of 60 sites'. `variant: bars` sets the objective as a banner over upright progress bars with a target tick. |
| `waves` | narrative | A rollout told as waves: which sites or teams went in each wave, when, how many, and which waves are finished, under way and still to come. | A migration or deployment plan in waves, a phased cutover, a rollout readout. 2-6 waves, each with a name and, when known, a date (`when`), a count (24 or '24 sites'), a short list of `items` and a `state` (done, now, next). `variant: stairs` stacks the counts into a running total. |
| `countdown` | hero | How long is left before a date that matters: the days to go as one large number, the time already used, and the few dated things on the way. | A deadline the room must feel: an end of support, a contract renewal, a cutover weekend, a go-live. Give the deadline, the days left and, when known, `of` (the days in the whole period) and 2-5 `marks` (a label with its `when`, `done: true` once passed). `variant: strip` lays the days out as ticks to the deadline and places each mark by its date: a day and month in `when` (with the date in `deadline`) or `in_days` (days from today, negative once passed). |
| `storyboard` | narrative | A short story told in pictures: a user's morning, an attack, a site going live, one frame per moment. | A sequence the room should watch happen. 3-6 frames, each a title and a line of text, with an `icon` on every frame or on none (then the frames are numbered). `highlight: true` on one frame lights it. `variant: reel` sets the frames on a strip of film. |
| `principles` | narrative | What we hold to: design principles, rules of engagement, what a team believes, each stated as a line worth remembering. | 3-6 principles, each a short statement and, when it needs one, a line of text on what it means in practice. `variant: manifesto` sets them as a typographic page. |
| `impact_chain` | diagram | One thing leads to the next: a late circuit, a late store, lost trading days. Each consequence in order, ending in what it costs the business. | A knock-on effect told as a chain of 3-6 consequences, each a short title and, if needed, a line of text; the last is the business outcome. `variant: dominoes` sets them as plates falling into each other. |
| `use_cases` | narrative | What people do with it: each use case with who it is for, what happens and what it changed. | 3-6 use cases, each a short title, a line on what happens and, when known, `who` it is for and the `result`. `variant: wheel` sets them round a Ring that names the platform (`center`). |
| `north_star` | narrative | The one goal everything in the plan serves, and the measures that show we are getting there. | A strategy, a programme or a kick-off that should open on its aim. One goal of a sentence and 2-5 measures, each a short title with an optional value (on every measure or none) and a short line. `variant: compass` sets the goal beside a compass rose with the measures as numbered bearings. |
| `change_impact` | narrative | Who a change touches and how much: each group of people, what changes for them and the support they get. | A rollout, a migration or a reorganisation that must show it thought about people. 2-6 groups, each with what changes for them and, on every group or none, a level from 1 (light) to 3 (most affected) and the support offered. `change` names the change itself. `variant: rings` sets the groups on three rings round the change, the most affected closest. |
| `standards` | proof | Which frameworks and regulations the design supports, in part or on the roadmap. | A proposal or review where the buyer reports against named standards (ISO 27001, NIS2, PCI DSS). 2-8 frameworks, each with a state: covered (the design supports it), partial or roadmap, and an optional short note. Say what the design supports, never that Cato holds a certificate, and keep a source line that names who confirmed it. `variant: grid` sets them as a matrix with a column per state. |
| `benefits` | narrative | What each audience gains: one benefit per role, in that person's own terms. | A proposal, pitch or launch that must land with several people at once (the CIO, the network team, the board). 2-5 benefits, each with `for` (who gains), a `title` (what they gain) and an optional `text`; a role's Ring holds its icon when the role names one (security, network, finance, users ...), else a monogram; `initials` sets the monogram. `variant: ladder` sets the audiences as rungs rising from the desk to the board. |
| `swimlanes` | diagram | Show who does what at each stage: one lane per team or owner, the work handed from lane to lane. | A process that crosses teams (a change, a cutover, an onboarding): 2-5 stages across and 2-5 owners, each cell a short phrase or empty. |
| `kanban` | narrative | Show where the work stands: a board of columns (to do, doing, done) with the items in each. | A status update, a rollout tracker or a pilot review: 2-4 columns of 1-5 short items, an optional tag on any item (blocked, pilot, this week). |
| `day_plan` | narrative | Lay out a day with its times: sessions, breaks and hands-on exercises, in order. | A workshop, onsite, training day or event agenda that has times: 3-8 slots, each a time and a title, an optional line of detail, breaks and exercises marked. |
| `dependencies` | diagram | Show what has to happen before what: pieces of work and the ones each of them waits on. | A plan, a readiness review or a launch with 3-7 pieces of work where order matters: each a short title and the titles it needs, an optional owner and state. |
| `exercise` | narrative | Hand the room a timed task: what to do, how long it takes, how to go about it and what to bring back. | A workshop, training or working session that sets an exercise or a breakout. One task, a time in minutes, up to four steps and the output each group returns. `groups` says who works on it in a few words ("Groups of four", "Same tables, then the whole room"): six words at most. |
| `quiz` | narrative | Ask the room a question with lettered answers, and show which one is right when you are ready. | A training, enablement or workshop deck checking what the room took in. One question, 2-5 choices; name the `answer` to light it on its own click. |
| `persona` | narrative | Put one person in front of the room: who they are, what they care about, what gets in their way and what to say to them. | Enablement, training or a deal workshop where the team is about to meet a buyer or a role. One persona; 2-4 cares and struggles, 1-4 lines to say, up to 3 things to avoid. |
| `do_dont` | narrative | Set out what to do and what not to do, side by side, so the room leaves with the habit and its opposite. | Enablement, training or a working session on a practice: talking to a buyer, writing policy, running a cutover. 2-5 dos and 2-5 don'ts; `labels` renames the two sides. |

Aliases: `kinetic` -> `statement`, `convergence` -> `before_after`, `stats` -> `stat_row`, `summary` -> `exec_summary`, `architecture` -> `layers`, `platform` -> `hub_spoke`, `data_flow` -> `flow`, `next_steps` -> `cta`, `thank_you` -> `closing`, `divider` -> `section`, `metric` -> `big_number`, `grid` -> `capability_grid`, `reuse` -> `template_slide`, `customer_story` -> `case_study`, `tiles` -> `bento`, `ecosystem` -> `orbit`, `global` -> `globe`, `network` -> `globe`, `tiers` -> `options`, `packages` -> `options`, `laptop` -> `device`, `mockup` -> `device`, `photo` -> `photo_split`, `zoom` -> `zoom_focus`, `drilldown` -> `zoom_focus`, `checklist` -> `ring_list`, `list` -> `ring_list`, `unit_chart` -> `dot_matrix`, `waffle` -> `dot_matrix`, `ranges` -> `range_bars`, `latency` -> `range_bars`, `page` -> `source_page`, `evidence` -> `source_page`, `video` -> `screen`, `recording` -> `screen`, `screenshot` -> `screen`, `step` -> `build_step`, `rollout` -> `build_step`, `people` -> `team`, `account_team` -> `team`, `plan` -> `gantt`, `schedule` -> `gantt`, `programme` -> `gantt`, `program` -> `gantt`, `spa` -> `single_pass`, `inspection` -> `single_pass`, `convergence_fan` -> `converge`, `bowtie` -> `converge`, `pipeline` -> `funnel`, `triage` -> `funnel`, `staircase` -> `maturity`, `journey` -> `maturity`, `toggles` -> `switchboard`, `controls` -> `switchboard`, `geography` -> `map`, `world_map` -> `map`, `footprint` -> `map`, `coverage` -> `map`, `regions` -> `map`, `cutover` -> `calendar`, `month` -> `calendar`, `acronyms` -> `acronym`, `unpack` -> `acronym`, `org_chart` -> `tree`, `org` -> `tree`, `hierarchy` -> `tree`, `governance` -> `tree`, `escalation` -> `tree`, `racetrack` -> `roadmap`, `deployment` -> `topology`, `system_diagram` -> `topology`, `sequence_diagram` -> `sequence`, `swimlane` -> `sequence`, `spider` -> `radar`, `spider_chart` -> `radar`, `share_map` -> `treemap`, `breakdown` -> `treemap`, `trend_line` -> `trend`, `time_series` -> `trend`, `isotype` -> `pictogram`, `people_count` -> `pictogram`, `battle_card` -> `battlecard`, `harvey_balls` -> `harvey`, `coverage_matrix` -> `harvey`, `objection_handling` -> `objections`, `they_say` -> `objections`, `positioning_map` -> `landscape`, `market_map` -> `landscape`, `choice_tree` -> `decision_tree`, `if_then` -> `decision_tree`, `what_if` -> `scenarios`, `outlook` -> `scenarios`, `force_field` -> `forces`, `push_pull` -> `forces`, `continuum` -> `spectrum`, `where_we_sit` -> `spectrum`, `cutaway` -> `anatomy`, `exploded_view` -> `anatomy`, `labelled_diagram` -> `anatomy`, `formula` -> `equation`, `adds_up` -> `equation`, `myth_busting` -> `myths`, `misconceptions` -> `myths`, `myths_facts` -> `myths`, `jargon` -> `glossary`, `terminology` -> `glossary`, `dictionary` -> `glossary`, `release_notes` -> `whats_new`, `changelog` -> `whats_new`, `feature` -> `spotlight`, `feature_spotlight` -> `spotlight`, `positioning_statement` -> `positioning`, `talk_tracks` -> `talk_track`, `script` -> `talk_track`, `pricing` -> `plans`, `price_plans` -> `plans`, `total_cost` -> `tco`, `cost_comparison` -> `tco`, `bill_of_materials` -> `bom`, `order_summary` -> `bom`, `sla` -> `commitments`, `service_levels` -> `commitments`, `promises` -> `commitments`, `stakeholder_map` -> `stakeholders`, `power_map` -> `stakeholders`, `influence_map` -> `stakeholders`, `experience_map` -> `customer_journey`, `journey_map` -> `customer_journey`, `user_journey` -> `customer_journey`, `quotes` -> `voices`, `testimonials` -> `voices`, `quote_wall` -> `voices`, `what_they_said` -> `voices`, `contact_cards` -> `contacts`, `who_to_call` -> `contacts`, `key_contacts` -> `contacts`, `requirements` -> `criteria`, `compliance` -> `criteria`, `acceptance` -> `criteria`, `in_out` -> `scope`, `boundaries` -> `scope`, `risk_register` -> `risks`, `raid` -> `risks`, `responsibilities` -> `raci`, `questions` -> `faq`, `q_and_a` -> `faq`, `observations` -> `findings`, `issues` -> `findings`, `recommend` -> `recommendation`, `our_advice` -> `recommendation`, `gap_analysis` -> `gap`, `now_target` -> `gap`, `scorecard` -> `kpi`, `metrics` -> `kpi`, `retrospective` -> `retro`, `wins_misses` -> `retro`, `bridge_chart` -> `waterfall`, `value_bridge` -> `waterfall`, `heat_grid` -> `heatmap`, `unknowns` -> `open_questions`, `still_open` -> `open_questions`, `workshop_groups` -> `breakout_groups`, `syndicates` -> `breakout_groups`, `parked_items` -> `parking_lot`, `bike_rack` -> `parking_lot`, `pros_and_cons` -> `pros_cons`, `trade_offs` -> `pros_cons`, `attack_chain` -> `kill_chain`, `attack_path` -> `kill_chain`, `firewall_rule` -> `policy_rule`, `access_rule` -> `policy_rule`, `incident_timeline` -> `incident`, `postmortem` -> `incident`, `site_card` -> `site_profile`, `site_facts` -> `site_profile`, `survey` -> `poll`, `show_of_hands` -> `poll`, `decision_log` -> `decisions`, `agreed_actions` -> `decisions`, `key_takeaways` -> `takeaways`, `remember_this` -> `takeaways`, `a_day_in_the_life` -> `day_in_life`, `user_day` -> `day_in_life`, `triangle` -> `pyramid`, `maslow` -> `pyramid`, `hidden_costs` -> `iceberg`, `tip_of_the_iceberg` -> `iceberg`, `target` -> `bullseye`, `priorities` -> `bullseye`, `ishikawa` -> `fishbone`, `root_cause` -> `fishbone`, `cause_and_effect` -> `fishbone`, `rag` -> `status`, `programme_status` -> `status`, `project_status` -> `status`, `okr` -> `okrs`, `objectives` -> `okrs`, `key_results` -> `okrs`, `migration_waves` -> `waves`, `wave_plan` -> `waves`, `phased_rollout` -> `waves`, `deadline` -> `countdown`, `days_left` -> `countdown`, `time_left` -> `countdown`, `story_frames` -> `storyboard`, `scenes` -> `storyboard`, `tenets` -> `principles`, `beliefs` -> `principles`, `knock_on` -> `impact_chain`, `domino_effect` -> `impact_chain`, `use_case` -> `use_cases`, `ways_to_use` -> `use_cases`, `true_north` -> `north_star`, `goal_and_measures` -> `north_star`, `stakeholder_impact` -> `change_impact`, `impact_map` -> `change_impact`, `regulations` -> `standards`, `standards_map` -> `standards`, `value_by_role` -> `benefits`, `who_gains` -> `benefits`, `swim_lanes` -> `swimlanes`, `handoffs` -> `swimlanes`, `lane_flow` -> `swimlanes`, `task_board` -> `kanban`, `status_board` -> `kanban`, `work_board` -> `kanban`, `day_agenda` -> `day_plan`, `timetable` -> `day_plan`, `run_of_show` -> `day_plan`, `depends_on` -> `dependencies`, `dependency_map` -> `dependencies`, `prerequisites` -> `dependencies`, `activity` -> `exercise`, `breakout` -> `exercise`, `knowledge_check` -> `quiz`, `check_question` -> `quiz`, `buyer` -> `persona`, `audience_profile` -> `persona`, `dos_and_donts` -> `do_dont`, `do_not` -> `do_dont`

## `title`

![title](../templates/archetypes/title.png)

**Purpose.** Open with the deck's single most important idea as a takeaway headline.

**Use when.** Always first. Headline states the thesis, not the topic.

**Required fields:** `headline`  
**Optional fields:** `kicker`, `subtitle`, `presenter`, `role`, `date`, `points`, `points_label`, `path`, `logo`, `logo_alt`  
**Content limits:** headline_words 14, subtitle_words 18

**Motion.** Ring zooms in (1.2s), echo rings fade, headline floats up, details fade. Ring Morphs onward.

## `section`

![section](../templates/archetypes/section.png)

**Purpose.** Signal a new chapter and show progress through the story.

**Use when.** Decks of 10+ slides with 3+ chapters. Not needed in short decks. After the closing, a divider titled Appendix (or `appendix: true`) opens an appendix: it becomes a linked index of the pages that follow, filed by their kickers ('Appendix · AMER · Metric 6').

**Required fields:** `headline`  
**Optional fields:** `number`, `lead`, `surface`, `appendix`, `variant`  
**Content limits:** headline_words 8, lead_words 20

![section-glass](../templates/archetypes/section-glass.png)

**Layouts (5):** `ring`, `type`, `split`, `chevrons`, `glass`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

**Motion.** Morph transition (ring travels); progress arc sweeps (wheel) to show chapter k of n.

## `statement`

![statement](../templates/archetypes/statement.png)

**Purpose.** Land one big idea with dramatic type and nothing else.

**Use when.** Tension, turning point or punchline. Max ~1 per 4 slides.

**Required fields:** `text`  
**Optional fields:** `kicker`, `attribution`, `surface`, `ring`, `size`, `background`, `variant`  
**Content limits:** text_words 16

![statement-frost](../templates/archetypes/statement-frost.png) ![statement-sonar](../templates/archetypes/statement-sonar.png)

**Layouts (6):** `ring`, `centered`, `rule`, `paper`, `sonar`, `frost`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`). `frost` is drawn only when a slide asks for it by name.

**Motion.** Kinetic typography - the line builds word by word; ring Morphs in from the previous hero.

## `big_number`

![big_number](../templates/archetypes/big_number.png)

**Purpose.** Make one statistic impossible to ignore, with its meaning beside it.

**Use when.** A single, sourced number carries the argument.

**Required fields:** `value`, `label`  
**Optional fields:** `kicker`, `headline`, `context`, `source`, `variant`  
**Content limits:** value_chars 7, label_words 12, context_words 45

![big_number-slice](../templates/archetypes/big_number-slice.png)

**Layouts (7):** `split`, `hero`, `stacked`, `terraces`, `slice`, `meter`, `frame`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `meter`: The number set large with its supporting line beside it, above a track that shows it against its scale: the track fills to the value, a Ring marks where it stops, and the scale's ends are labelled. Dealt only a value that carries its own scale, a percentage or a count of a whole ("9 of 10").
- `frame`: The number inside a large open frame drawn by four lit corner brackets, as a viewfinder frames what it is focused on; the claim sits under the number inside the frame and the supporting text stands at the right. The brackets close in on the number as it arrives.

**Motion.** Number zoom-fades in, label follows, divider draws down, context fades.

## `quote`

![quote](../templates/archetypes/quote.png)

**Purpose.** Let a customer or analyst say it in their words.

**Use when.** Verbatim, attributable quote only (never invented).

**Required fields:** `quote`, `name`  
**Optional fields:** `role`, `company`, `source`, `surface`, `size`, `variant`  
**Content limits:** quote_words 40

![quote-card](../templates/archetypes/quote-card.png) ![quote-pull](../templates/archetypes/quote-pull.png)

**Layouts (6):** `left`, `centered`, `bubble`, `margin`, `card`, `pull`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `bubble`: The words in one large speech bubble in the look's material, cut to their length, its tail pointing down to the speaker's Ring with the name and role beside it. For a quote of up to six lines that sounds like someone talking.
- `margin`: The speaker stands in a wide left margin (a Ring, the name, the role and the company) behind a hairline, and the words are set large to the right of it, ranged left, with the marked words in the accent colour. For a quote of up to eight lines whose speaker's title matters.
- `card`: The words stand on one large card in the look's material, an oversized quotation mark set as type across its top edge; who said them is on a lit bar along the card's foot. For a quote of up to six lines with a byline that fits one line.
- `pull`: A pull quote: the words are set very large in the left two thirds, hanging from a tall lit bar; the name, the role and the company stand in a column at the right under a Cato Ring. For a quote of up to seven lines.

**Motion.** Quote mark then quote fade (word build in cinematic), attribution follows.

## `closing`

![closing](../templates/archetypes/closing.png)

**Purpose.** Close the loop on the opening idea; the ring returns to where it started.

**Use when.** Always last.

**Required fields:** -  
**Optional fields:** `headline`, `contact`, `logo`, `logo_alt`  
**Content limits:** headline_words 10

**Motion.** Morph back to the title ring position - a cinematic bookend.

## `exec_summary`

![exec_summary](../templates/archetypes/exec_summary.png)

**Purpose.** Give the whole argument in 3-4 claims an executive can repeat.

**Use when.** Slide 2 of an executive or strategy deck (pyramid principle).

**Required fields:** `headline`, `points`  
**Optional fields:** `kicker`, `layout`, `source`, `variant`  
**Content limits:** points [2, 4], point_title_words 12, point_text_words 30

![exec_summary-lead](../templates/archetypes/exec_summary-lead.png) ![exec_summary-spine](../templates/archetypes/exec_summary-spine.png)

**Layouts (5):** `rows`, `memo`, `quad`, `spine`, `lead`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `memo`: The summary as a one-page memo: the first point at the left as a lead in large type, the others in a ruled, numbered column at the right, and an ask, when the slide gives one, boxed in a lit foot. For three or four points read as a note to a decision maker.
- `quad`: Two to four tall tiles side by side, numbered, each claim set as a headline with its detail under it and its number large at the foot of the tile. For short claims of equal weight that each rest on one figure; a `tone: risk` tile is marked in Risk Red.
- `spine`: The points hang on one lit spine: each claim is set right-aligned up to a numbered Ring on it, and its proof (a number, a detail, what someone said) reads away from it on the right. Light runs down the spine from point to point. For two to four claims that each have something to back them.
- `lead`: The first point is the conclusion: it is set large on one lit plate across the slide, its number beside it. The other two or three points are cards beneath it, the reasons it rests on. For a summary whose first line is the answer.

**Motion.** Each row: rule wipes in, number and claim float up; rows step on click in click mode.

## `agenda`

![agenda](../templates/archetypes/agenda.png)

**Purpose.** Show the route through the story; reused with 'active' as a progress recap.

**Use when.** Talks over ~20 minutes. Skip in short decks.

**Required fields:** `items`  
**Optional fields:** `headline`, `lead`, `active`, `variant`  
**Content limits:** items [2, 7], item_words 6

![agenda-arc](../templates/archetypes/agenda-arc.png) ![agenda-spine](../templates/archetypes/agenda-spine.png)

**Layouts (6):** `list`, `tiles`, `track`, `arc`, `spine`, `clock`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `track`: The chapters as numbered stations on one line that crosses the slide from margin to margin, their names set above and below it in turn. The line is lit as far as the chapter we are in, which stands larger. For three to seven chapters; the alternation gives long names room.
- `arc`: The chapters sit along the rim of one very large Cato Ring that bleeds off the left edge, each a point of light on the rim with its number and name beside it; the headline stands in the Ring's hole. The rim is lit as far as the chapter we are in. For an agenda with a short headline and up to seven chapters.
- `spine`: A centred agenda: the headline stands over one lit line down the middle of the slide, a numbered Ring on it for each chapter, the chapters' names alternating left and right of it. The chapter we are in is lit and set a size up. For two to six chapters.
- `clock`: The agenda as a clock face at the left: one numbered segment per item round a Cato Ring, read clockwise from twelve, and the list at the right keyed by the same numbers. The item we are on, when given, is lit in both places and its number stands in the Ring's hole. For two to seven items.

**Motion.** Ring markers pop in sequence with their items; list: a spine draws down ring to ring, light runs its longer stretches and the rings breathe on dark. With 'active' the spine is lit only as far as that chapter, and only its ring breathes.

## `pillars`

![pillars](../templates/archetypes/pillars.png)

**Purpose.** Three (or four) parallel ideas of equal weight - e.g. Visibility, Context, Control.

**Use when.** A framework with parallel parts. Not for sequences (use process).

**Required fields:** `headline`, `pillars`  
**Optional fields:** `kicker`, `lead`, `source`, `variant`  
**Content limits:** pillars [2, 4], pillar_title_words 4, pillar_text_words 35

![pillars-portico](../templates/archetypes/pillars-portico.png) ![pillars-steps](../templates/archetypes/pillars-steps.png)

**Layouts (5):** `columns`, `rows`, `portico`, `steps`, `banners`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `portico`: The pillars as the columns of a portico: tall, slim, standing on a stepped plinth and carrying a lintel. A `lead` (the promise the pillars hold up) is set on the lintel, which is then the lit plate; the portico is dealt only to a slide that has one (asked for by name without one, the lintel is a slim beam). The columns rise, the lintel lands on them, and light runs under it.
- `steps`: The pillars as the steps of one stair, numbered, each a step higher than the last, with a line of light climbing them. For pillars that build on one another - the second needs the first. The stair spans the field and stands on its floor, rising left to right; the lower treads show through the taller steps as faint lines where the words leave room. A pillar's `icon` takes the place of its number, beside a one-line title or over a longer one.
- `banners`: The pillars as banners hanging side by side from one lit rail, each with a large numeral at its head, its name and what it means beneath, and a pointed foot. For principles or commitments of equal standing; an `icon` on every pillar is drawn beside its numeral. The banners unroll from the rail one after another.

**Motion.** Columns rise in left to right (rows: top to bottom, and a point of light circles each mark's lit ring).

## `stat_row`

![stat_row](../templates/archetypes/stat_row.png)

**Purpose.** 2-4 sourced metrics that together prove one claim.

**Use when.** Evidence slide; every number needs a source.

**Required fields:** `headline`, `stats`  
**Optional fields:** `kicker`, `source`, `size`, `variant`  
**Content limits:** stats [2, 4], value_chars 7, label_words 14

![stat_row-band](../templates/archetypes/stat_row-band.png) ![stat_row-glass](../templates/archetypes/stat_row-glass.png) ![stat_row-rows](../templates/archetypes/stat_row-rows.png)

**Layouts (6):** `cards`, `glass`, `band`, `rows`, `tower`, `spotlight`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `band`: The numbers on one wide plate in the look's material, hairlines of light between them: a set read as one line. A `highlight` stat is set in the accent over a lit bar. Values count in left to right.
- `rows`: Each number on its own line: the value set large at the left, a small Ring between, the label beside it at reading size - for numbers whose labels are sentences. Hairlines part the rows; a `highlight` row is lit.
- `tower`: Each number stands on a column as tall as the number, the columns rising in the order given to the last and tallest, which is lit, with the labels under them. For two to four numbers in one unit that build toward the one that matters most; numbers in different units, or that do not rise, are dealt another layout.
- `spotlight`: One number in the spotlight: the highlighted stat (or the first) set very large on a lit plate at the left, what it measures under it; the others stacked as a quiet column at the right, parted by hairlines. For a set of numbers where one carries the claim and the rest support it.

**Motion.** Values zoom-fade in a stagger; accent marks wipe; labels fade.

## `comparison`

![comparison](../templates/archetypes/comparison.png)

**Purpose.** Contrast the status quo with the Cato way, point by point.

**Use when.** Legacy vs converged, before vs after, option A vs B.

**Required fields:** `headline`, `left`, `right`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** rows [2, 5], point_words 16

![comparison-ledger](../templates/archetypes/comparison-ledger.png) ![comparison-versus](../templates/archetypes/comparison-versus.png)

**Layouts (6):** `panel`, `pairs`, `versus`, `ledger`, `split`, `tally`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `versus`: Two cards face each other across the Cato Ring: the left side set back and dimmed, its points ranged right; the right side the lit card, a little larger. Points sit on shared rows, so each faces its answer where the counts match (they need not). The left arrives first; the right lands on its own step.
- `ledger`: Read pair by pair: each row a slim card in the look's material holding one point from the left, a small Ring, and its answer on the right. The answers stand on one lit plate that runs down every row, so the right column reads as a single thing. Needs the same number of points on both sides; rows build one at a time.
- `split`: Two plates either side of a lit seam, the old way quiet on the left and the new way lit on the right, each side set against the seam so every pair of points sits level across it while light runs down the seam. Needs the same number of points on both sides.
- `tally`: A score sheet: a ruled row per pair of points, an open Ring against each point of the old way and a filled, numbered Ring for each of Cato's down a lit column, the totals at the foot under a double rule. Needs the same number of points on both sides, and Cato on the right.

**Motion.** Left side fades in muted; right panel steps in with emphasis.

## `before_after`

![before_after](../templates/archetypes/before_after.png)

**Purpose.** Signature convergence story: scattered point products Morph into one platform.

**Use when.** Once per deck, at the turn from problem to solution. Produces 2 slides.

**Required fields:** `before`, `after`  
**Optional fields:** `source`, `variant`  
**Content limits:** items [3, 10], item_chars 18

![before_after-after](../templates/archetypes/before_after-after.png) ![before_after-before](../templates/archetypes/before_after-before.png)

**Layouts (2):** `classic`, `fold`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `fold`: Before and after on one slide, read left to right: the old tools as separate small cards, a lit seam, and the same controls listed on one lit panel, with light crossing the seam on every row. For 3-10 short items.

**Motion.** Slide A: chips pop in chaotically with loose, crossing curves. Slide B: Morph pulls every chip into orbit around the Cato Ring; bowed neon spokes draw in, traffic runs through the platform and an orbit turns.

## `timeline`

![timeline](../templates/archetypes/timeline.png)

**Purpose.** Change over time - history, milestones, threat evolution. `variant: horizon` stands 3-6 events on the lit edge of a planet.

**Use when.** 3-7 dated events.

**Required fields:** `headline`, `events`  
**Optional fields:** `kicker`, `span`, `source`, `variant`  
**Content limits:** events [3, 7], event_title_words 8

![timeline-horizon](../templates/archetypes/timeline-horizon.png) ![timeline-ribbon](../templates/archetypes/timeline-ribbon.png) ![timeline-stairs](../templates/archetypes/timeline-stairs.png)

**Layouts (6):** `axis`, `wave`, `horizon`, `stairs`, `ribbon`, `spine`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `stairs`: The events as a staircase rising from left to right: each step a column of light with the date on its riser and the title standing on its tread. A lit edge runs up the whole staircase and light climbs it. For a story that builds: every event stands on the one before.
- `ribbon`: One folded ribbon crosses the slide from edge to edge, an event at every fold. Each event flies a small flag with its date: flags on the peaks stand above the ribbon, flags in the valleys hang below, so neighbours never collide and every label has room for a title and a line of detail. Light runs the ribbon.
- `spine`: A vertical spine: each date set large to its left, a Ring on the spine, and the event and its line of text to its right, so time reads down the page. The block stands centred on the slide (long text keeps the spine at the left third). Light runs down the spine; a highlighted event's Ring is lit. For three to six events.

**Motion.** Neon axis draws left to right with light running along it, then each milestone pops in (on click in click mode).

## `roadmap`

![roadmap](../templates/archetypes/roadmap.png)

**Purpose.** What happens when: phases with outcomes - or, with `milestones`, 5-12 milestones on a racetrack road that runs out along the top and back along the bottom. `variant: groove` presses either road into the surface, its milestones dished buttons that light as the light reaches them.

**Use when.** Plans, adoption journeys, migration phases (2-4 phases); a 12-month programme, a quarterly release train or site waves (5-12 milestones: variant racetrack).

**Required fields:** `headline`, `phases` or `milestones`  
**Optional fields:** `kicker`, `current`, `source`, `panels`, `milestones`, `lead`, `shape`, `variant`  
**Content limits:** phases [2, 4], items_per_phase 5, milestones [5, 12], milestone_label_chars 8, milestone_text_words 10

![roadmap-gauge](../templates/archetypes/roadmap-gauge.png) ![roadmap-perspective](../templates/archetypes/roadmap-perspective.png) ![roadmap-racetrack](../templates/archetypes/roadmap-racetrack.png) ![roadmap-switchback](../templates/archetypes/roadmap-switchback.png)

**Layouts (8):** `track`, `road`, `racetrack`, `groove`, `perspective`, `gauge`, `lanes`, `arcs`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `lanes`: The milestones sorted into three lanes across the slide by where they stand against `current`: what is done, what is happening now and what comes next. The done and next lanes carry their milestones as cards on one column grid; the now lane is lit and sets the current milestone large with its text beside it (with no text, the current milestone is a lit card on the same grid). A rail runs down through the three lanes' marks and light travels it. For five to twelve milestones with something on each side of the current one.
- `arcs`: Three horizon arcs sweeping out from the lower left like ripples, near term, mid term and long term; the milestones sit on them in order, each named just outside its arc, and the current one is lit. Light runs out along every arc. For five to nine milestones.

**Motion.** Neon track draws with light running towards the arrow, phases step in left to right. Racetrack: the road draws in its direction of travel, each chip presses in as the road reaches it, then light runs the road.

## `case_study`

![case_study](../templates/archetypes/case_study.png)

**Purpose.** Customer proof: challenge, approach, measured outcome.

**Use when.** Only with a real, approved customer story and sourced outcomes.

**Required fields:** `headline`, `challenge`, `solution`, `outcomes`  
**Optional fields:** `customer`, `industry`, `kicker`, `source`, `variant`  
**Content limits:** outcomes [1, 3], text_words 45

![case_study-results](../templates/archetypes/case_study-results.png)

**Layouts (5):** `story`, `results`, `metrics`, `dossier`, `headline`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `results`: The result first: the outcomes on one lit band across the slide, each number large with what it measures beneath it, and the challenge and the approach as two cards under the band, joined by a lit link. The band lands first; the two cards follow, one click each in click mode.
- `metrics`: The outcomes lead: two to four result numbers set large across one lit band, a lit rule under them like a scoreboard's, and the challenge and the approach as two open columns beneath. For a story whose numbers are the reason it is being told.
- `dossier`: The story as a case file: one folder card in the look's material with the customer's sector on its tab, the challenge and the approach as ruled sections inside it, each labelled in a margin, and the outcome lit at the foot of the file. For a story told as evidence: read top to bottom, the result last.
- `headline`: The story led by its main result: the first outcome set very large on a lit panel at the left, under the customer's name. Beside it the challenge and the approach read as a two-step run, and any other outcomes stand on a strip beneath. For a customer story with one number worth a headline.

**Motion.** Challenge and approach fade in; outcome panel steps in with metrics.

## `cta`

![cta](../templates/archetypes/cta.png)

**Purpose.** The ask: concrete next steps with owners and dates. `variant: climb` raises the steps like a staircase to the ask, lit at the top.

**Use when.** Penultimate slide of pitch, executive and strategy decks.

**Required fields:** `headline`, `steps`  
**Optional fields:** `kicker`, `ask`, `source`, `variant`  
**Content limits:** steps [1, 4], step_title_words 8

![cta-climb](../templates/archetypes/cta-climb.png) ![cta-runway](../templates/archetypes/cta-runway.png)

**Layouts (5):** `columns`, `rows`, `climb`, `banner`, `runway`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `banner`: The ask first, in large type on one wide lit band beside the Cato Ring, then the steps as a row of numbered cards with their owner and date, light running the rail from the first number to the last. For two to four steps and an ask.
- `runway`: The steps are lit markers along one path that runs across the slide into the ask: a lit plate at the path's end, read as the last and largest step. Light travels the path toward it. For one to four steps that lead to a decision.

**Motion.** Steps sequence left to right (in rows, top to bottom down a lit spine that runs on into the ask, light travelling toward the decision); the ask pill rises last.

## `process`

![process](../templates/archetypes/process.png)

**Purpose.** A linear sequence where order matters.

**Use when.** How something works, step by step (3-6 steps).

**Required fields:** `headline`, `steps`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** steps [2, 6], step_title_words 4, step_text_words 14

![process-arc](../templates/archetypes/process-arc.png) ![process-chevrons](../templates/archetypes/process-chevrons.png) ![process-serpentine](../templates/archetypes/process-serpentine.png)

**Layouts (5):** `row`, `column`, `serpentine`, `chevrons`, `arc`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `chevrons`: The steps as interlocking arrow plates in one band across the slide, each pointing into the next. A numbered Ring is pinned above every plate, the step's title sits on it and what happens stands below. The highlighted step stands proud of the band, lit. Light sweeps the band from left to right.
- `arc`: The steps as lit nodes on one rising arc that crosses the slide, the last the highest, with an arrow carrying on past it. Each node drops a dotted line to its title and words, which stand on one common line at the foot. Light relays up the arc from node to node.

**Motion.** Progressive disclosure: node with a breathing halo, label, then a neon hop arc to the next step; once built, one light relays down the whole chain forever.

## `cycle`

![cycle](../templates/archetypes/cycle.png)

**Purpose.** A continuous loop built from ring segments.

**Use when.** Lifecycles and feedback loops (detect, respond, learn).

**Required fields:** `headline`, `stages`  
**Optional fields:** `kicker`, `center`, `lead`, `callout`, `source`, `variant`  
**Content limits:** stages [3, 6], stage_words 4

![cycle-belt](../templates/archetypes/cycle-belt.png) ![cycle-iso](../templates/archetypes/cycle-iso.png) ![cycle-knot](../templates/archetypes/cycle-knot.png) ![cycle-rim](../templates/archetypes/cycle-rim.png)

**Layouts (9):** `ring`, `aperture`, `swirl`, `infinity`, `dish`, `iso`, `rim`, `belt`, `knot`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

**Motion.** Each glowing ring segment wheels in with its label; a comet with a tail circles the loop and an inner orbit turns.

## `layers`

![layers](../templates/archetypes/layers.png)

**Purpose.** Layered technical architecture, explained bottom-up. `explode: true` adds a slide before it: the platform as one closed block, which Morph then opens into the stack.

**Use when.** Stacks: edges -> network -> security -> management.

**Required fields:** `headline`, `layers`  
**Optional fields:** `explode`, `closed_headline`, `closed_label`, `closed_text`, `kicker`, `source`, `variant`  
**Content limits:** layers [2, 6], items_per_layer 6

![layers-glass](../templates/archetypes/layers-glass.png)

**Layouts (5):** `bars`, `stack`, `glass`, `slices`, `terraces`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `slices`: Layers standing side by side like books on a shelf, the foundation at the left: each slice carries its name on a tab at the top, its parts on the face and its number at the foot. The highlighted layer stands a little taller and lit; light runs along the shelf from the foundation up.
- `terraces`: Layers as terraces stepping back and up from the front, the foundation widest, each carrying its name and its parts on its front face. They rise from the foundation; the highlighted one is lit, light running along its lip.

**Motion.** Builds from the foundation up, one layer per click in click mode; a scan beam then sweeps every layer and the highlighted one breathes.

## `hub_spoke`

![hub_spoke](../templates/archetypes/hub_spoke.png)

**Purpose.** One platform at the centre, connected to everything it serves.

**Use when.** Platform overviews: users, sites, cloud, AI agents around the Cato Ring.

**Required fields:** `headline`, `spokes`  
**Optional fields:** `kicker`, `hub`, `highlight`, `source`, `variant`  
**Content limits:** spokes [3, 8], spoke_words 3

![hub_spoke-beacon](../templates/archetypes/hub_spoke-beacon.png) ![hub_spoke-constellation](../templates/archetypes/hub_spoke-constellation.png) ![hub_spoke-lens](../templates/archetypes/hub_spoke-lens.png)

**Layouts (5):** `radial`, `branches`, `lens`, `constellation`, `beacon`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

**Motion.** Ring zoom-fades inside a radar sweep and two counter-turning orbits; bowed neon spokes wipe out to haloed nodes, then traffic runs in and out on every spoke.

## `flow`

![flow](../templates/archetypes/flow.png)

**Purpose.** A data path through the platform - where traffic goes and what inspects it.

**Use when.** Technical briefings: users/sites -> Cato PoP/SPACE -> internet/SaaS/DC.

**Required fields:** `headline`, `sources`, `destinations`  
**Optional fields:** `kicker`, `core`, `labels`, `packet`, `source`, `variant`  
**Content limits:** sources [1, 5], destinations [1, 5], core_items 8

**Layouts (3):** `classic`, `river`, `rails`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `river`: The data path read top to bottom: sources along the top, the engine as one lit band across the slide with its stages inside, destinations along the bottom, and light running down every link. For 1-5 ends on each side.
- `rails`: The data path as a railway: a rail from every source, light running along each, merging into one line whose stations are the stages the traffic passes, then parting again to every destination. For 1-5 sources and destinations with short names and two to eight stages.

**Motion.** Sources, S-curve ingress fan, core engine (breathing halo), egress fan, destinations; light streams into and out of the core on every curve.

## `matrix`

![matrix](../templates/archetypes/matrix.png)

**Purpose.** Position options on two dimensions; highlight where Cato sits.

**Use when.** Market maps, prioritisation, risk vs effort.

**Required fields:** `headline`, `quadrants`  
**Optional fields:** `kicker`, `lead`, `x_label`, `y_label`, `highlight`, `source`, `variant`  
**Content limits:** quadrants [4, 4], quadrant_text_words 20

**Layouts (2):** `classic`, `cards`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `cards`: The two by two as four cards, each listing its items under its title, with the axes as rising ramps named along the left and the foot. The highlighted quadrant is the one lit card. Suits quadrants that hold a short list each (a list, or lines in the text) more than a sentence.

**Motion.** Neon axes draw, quadrants fade in, the highlighted quadrant pulses and keeps breathing; light runs up both axes.

## `capability_grid`

![capability_grid](../templates/archetypes/capability_grid.png)

**Purpose.** A family of capabilities shown as one system (icon, name, one line). `variant: hive` sets 3-6 of them as interlocking hexagon cells of one honeycomb.

**Use when.** Product breadth; 3-8 capabilities. Not for steps or proof.

**Required fields:** `headline`, `items`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** items [3, 8], item_text_words 16

![capability_grid-hive](../templates/archetypes/capability_grid-hive.png) ![capability_grid-rail](../templates/archetypes/capability_grid-rail.png) ![capability_grid-ribbon](../templates/archetypes/capability_grid-ribbon.png)

**Layouts (5):** `grid`, `hive`, `rail`, `ribbon`, `tiles`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `rail`: The capabilities as Rings along one lit rail, light running through every one of them: one service after another on the same line. Each capability's name and line fly from a slim pole, above the rail and below it in turn, so eight of them still have room. A highlighted capability's Ring is lit and breathes.
- `ribbon`: One wide plate in the look's material, parted by hairlines of light into a cell per capability: a family read as one thing. Three to five sit in one row, six to eight in two. Each cell carries a small Ring (or the capability's icon), its name and its line; a highlighted cell is washed with light. Light runs the plate's rim.
- `tiles`: Large near-square tiles, one per capability: its icon big and centred, its name under it and its detail in smaller type at the foot. For three to eight capabilities that each have an icon; a highlighted one is lit.

**Motion.** Tiles reveal in reading order.

## `ring_stats`

![ring_stats](../templates/archetypes/ring_stats.png)

**Purpose.** Percentages as Cato Ring gauges - the arc sweeps to each value. `variant: dial` sets each value as a native doughnut in a moulded dial; `variant: faders` shows 2-8 values as lit levels rising on pressed tracks.

**Use when.** 1-4 sourced percentages (adoption, coverage, reduction); up to 8 as faders.

**Required fields:** `headline`, `stats`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** stats [1, 4], stats_faders [2, 8], label_words 14

**Layouts (5):** `gauges`, `radial`, `arc`, `dial`, `faders`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

**Motion.** Track fades in, the glowing arc wheels round to the value, number zooms in; light keeps running up to the value and the tip breathes. Dial: plates rise on the 250 ms beat, the doughnut wheels round. Faders: each level wipes up with its cap, 150 ms apart.

## `venn`

![venn](../templates/archetypes/venn.png)

**Purpose.** Two or three domains converging on one idea (networking + security + AI = Cato).

**Use when.** Convergence and intersection stories.

**Required fields:** `headline`, `sets`  
**Optional fields:** `kicker`, `lead`, `center`, `source`, `variant`  
**Content limits:** sets [2, 3], set_words 3

**Layouts (3):** `classic`, `chain`, `petals`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `chain`: The sets as Rings linked in a row, each named under its Ring, and what they share lit where they overlap (with three sets, named once above the chain with a lit bracket into both overlaps). Suits two or three domains and a shared idea of a word or two.
- `petals`: The sets as long petals of light that meet at a lit centre, where what they share is named; each set is named at its petal's outer end, and light runs down every petal into the centre. For two or three domains.

**Motion.** Glowing rings zoom in one by one; the centre disc lands, pulses and breathes; a comet circles the domains.

## `chart`

![chart](../templates/archetypes/chart.png)

**Purpose.** A native, editable chart with one insight called out.

**Use when.** Trends, comparisons and shares from real data.

**Required fields:** `headline`, `chart`  
**Optional fields:** `kicker`, `insight`, `source`, `chart_width`, `variant`  
**Content limits:** categories 8, series 4, data_table_categories 12, data_table_series 8

**Layouts (4):** `classic`, `ranked`, `slope`, `spark`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `ranked`: One series as ranked horizontal bars, longest first: each category at the left of its bar and its value at the bar's end, the highlighted (or the first) bar lit. For 3-10 categories of one measure where the order is the point.
- `slope`: Two points in time as a slope chart: one line per thing, from its first value on the left axis to its last on the right, labelled at both ends, the steepest (or the highlighted) line lit. For before-and-after comparisons of 2-8 things, where who moved most is the point. More than three lines are named at both ends.
- `spark`: Small multiples: a row of quiet cards, one small line each and its last value set large. For showing that several things all moved the same way; each line keeps its own scale, so the shape is what compares.

**Motion.** Chart builds by category (bars/columns) or by series (lines); doughnut wheels in.

## `table`

![table](../templates/archetypes/table.png)

**Purpose.** Precise comparison where exact values matter.

**Use when.** Feature/requirement matrices (up to 7 rows); report tables in compact mode (up to 18 rows and 10 columns; rows as {cells, level 0-2, highlight} for total, group and sub-group).

**Required fields:** `headline`, `columns`, `rows`  
**Optional fields:** `kicker`, `highlight_column`, `widths`, `note`, `ask`, `source`, `density`, `align`, `size`, `variant`  
**Content limits:** rows 7, columns 6, compact_rows 18, compact_columns 10

![table-columns](../templates/archetypes/table-columns.png) ![table-ledger](../templates/archetypes/table-ledger.png) ![table-records](../templates/archetypes/table-records.png) ![table-scorecard](../templates/archetypes/table-scorecard.png)

**Layouts (6):** `classic`, `ledger`, `scorecard`, `records`, `columns`, `spotlight`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `ledger`: Each row a slim card in the look's material, the column labels small above them. A highlighted column stands as one lit plate over every row, taller than the rows, so the eye reads down it. Rows build one after another.
- `scorecard`: A table of verdicts: yes, partial and no are drawn as marks - a lit disc, a half disc, a hollow ring - so the pattern reads before a word does. A highlighted column gets a band of light; the legend uses the table's own words.
- `records`: Each row a card: its first cell is the card's name and every other column a labelled field under it. For a table of two to four things with a few facts each - owners and dates, sites and links, phases and outcomes.
- `columns`: A comparison table turned on its side: each compared column a card, the rows its labelled fields, the highlighted column lifted and lit. The others arrive first; the highlighted one lands last.
- `spotlight`: The highlighted column lifted out of the table as one lit plate that runs past the header and the last row; the other columns stay a quiet grid of hairlines. For a comparison where one option (usually ours) is the answer: it needs a highlighted column and short cells.

**Motion.** Table fades in as one object (PowerPoint cannot animate rows natively).

## `image_ring`

![image_ring](../templates/archetypes/image_ring.png)

**Purpose.** Brand Hub 'frame and silhouette': imagery revealed through the Cato Ring.

**Use when.** Industry or human context; needs a real, licensed, high-resolution image.

**Required fields:** `headline`  
**Optional fields:** `kicker`, `text`, `image`, `alt`, `source`  
**Content limits:** text_words 45

**Motion.** Ring image zoom-fades in; Morph from the previous ring.

## `demo`

![demo](../templates/archetypes/demo.png)

**Purpose.** Product demonstration with numbered callouts revealed one by one.

**Use when.** Walkthrough of a real screenshot of the Cato Management Application.

**Required fields:** `headline`, `callouts`  
**Optional fields:** `kicker`, `screenshot`, `alt`, `source`  
**Content limits:** callouts [1, 5], callout_text_words 18

**Motion.** Frame and screenshot fade; each numbered marker and its note on click.

## `bento`

![bento](../templates/archetypes/bento.png)

**Purpose.** A rich overview in mixed-size tiles: one glowing feature tile and 1-5 supporting tiles (metrics, icons, short text).

**Use when.** Platform overviews, 'what you get', a launch summary. More visual than a capability grid.

**Required fields:** `headline`, `tiles`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** tiles [2, 6], tile_title_words 6, tile_text_words 22, value_chars 7

![bento-crown](../templates/archetypes/bento-crown.png) ![bento-strip](../templates/archetypes/bento-strip.png)

**Layouts (4):** `mosaic`, `strip`, `crown`, `rail`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `strip`: The feature tile stands as one tall lit plate at the left; the other tiles run beside it as slim rows, each led by its number or icon. For an overview with one thing that matters most and two to five facts that back it.
- `crown`: The feature tile runs as one wide lit band across the top, its number at the left and its words beside it; the other tiles stand in an even row beneath. For one headline fact with two to five supporting ones of equal weight.
- `rail`: The feature tile stands as a tall lit plate at the right edge; the other tiles hang from one rail at the left like tags, each on a short drop and as deep as its words, and light runs along the rail into the plate. For one thing that matters most and one to four facts that lead to it.

**Motion.** Feature tile zooms in, the rest rise in reading order; the tile ring wheels round.

## `orbit`

![orbit](../templates/archetypes/orbit.png)

**Purpose.** Capabilities or edges orbiting the Cato Ring - one platform, everything connected.

**Use when.** 3-8 parts of one platform, or everything one service reaches. Optional lead text on the left.

**Required fields:** `headline`, `items`  
**Optional fields:** `kicker`, `center`, `lead`, `source`, `variant`  
**Content limits:** items [3, 8], label_words 4, lead_words 45

![orbit-iso](../templates/archetypes/orbit-iso.png)

**Layouts (3):** `ring`, `iso`, `arcs`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `arcs`: The platform as a half Ring rising from the left edge, everything it reaches set on concentric arcs that sweep to the right, each satellite labelled beside it. Light runs down every arc, forever.

**Motion.** Track draws round, hub zooms in over a radar sweep, haloed nodes pop in around the orbit; then a comet with a tail loops the track under the nodes and the dotted outer orbit turns (ambient loops).

## `globe`

![globe](../templates/archetypes/globe.png)

**Purpose.** The global network: a dotted globe with lit PoPs, radar ripples and routes, beside sourced numbers.

**Use when.** Global reach, backbone, PoP coverage, follow-the-sun operations. Numbers must be sourced.

**Required fields:** `headline`  
**Optional fields:** `kicker`, `stats`, `text`, `pops`, `source`  
**Content limits:** stats [0, 3], value_chars 7, label_words 12, pops [0, 8]

**Motion.** Globe zoom-fades in, PoPs light up, neon routes draw between them and carry traffic both ways, ripples pulse on a loop; stats rise in.

## `map`

![map](../templates/archetypes/map.png)

**Purpose.** Real geography: the world, a region or any crop, with the countries that matter lit, sites and PoPs where they really are, and routes with light running them.

**Use when.** Coverage, regional footprint, customer sites, data residency, PoP reach - anything where *where* is the point. Sites by city name (assets/geo/cities.csv) or lat/lon; numbers sourced.

**Required fields:** `headline`  
**Optional fields:** `kicker`, `view`, `style`, `highlight`, `legend`, `sites`, `routes`, `stats`, `lead`, `source`  
**Content limits:** sites [0, 24], stats [0, 3], label_chars 22

**Motion.** The land settles in, lit countries light up west to east, sites pop with radar ripples, routes draw and carry looping light.

## `gantt`

![gantt](../templates/archetypes/gantt.png)

**Purpose.** A programme plan: workstreams against weeks (or sprints, months), bars by state, milestones and a today line.

**Use when.** Rollout, migration, PoV or deployment plans - who does what, when, and where the plan stands today.

**Required fields:** `headline`, `rows`  
**Optional fields:** `kicker`, `columns`, `weeks`, `phases`, `milestones`, `today`, `today_label`, `source`, `variant`  
**Content limits:** rows [2, 9], columns [2, 16], phases [0, 4], milestones [0, 6], bar_label_chars 24

**Layouts (2):** `classic`, `bands`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `bands`: The plan as wide rounded bands on a quiet calendar field that runs the full width of the slide: one row per workstream, its name set small above its bands, each band's label inside it; milestones as Rings on their own row and the today line lit. For two to six workstreams with short bar labels.

**Motion.** Header fades, workstreams wipe in on a 250 ms beat, milestones drop in, the today line falls; light runs along the bars in flight.

## `single_pass`

![single_pass](../templates/archetypes/single_pass.png)

**Purpose.** One path through every engine: the traffic loops once through each inspection step, with light circling every loop.

**Use when.** Single-pass inspection (Cato SPACE), or any journey that goes through stages rather than past them. 3-6 engines.

**Required fields:** `headline`, `steps`  
**Optional fields:** `kicker`, `input`, `output`, `source`, `variant`  
**Content limits:** steps [3, 6], step_title_words 4, step_text_words 16

**Layouts (2):** `classic`, `pipeline`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `pipeline`: The inspection engines as stations on one long pipe: the traffic enters at the left once, passes through every station and leaves at the right once, light running through it the whole time. Each engine is named under its station; a highlighted one is ringed and breathes.

**Motion.** The cable draws left to right and each engine lands as it arrives; light then runs the whole path, circling every loop, forever.

## `converge`

![converge](../templates/archetypes/converge.png)

**Purpose.** Many become one: point products narrow as beams of light into the platform and fan out as outcomes (bowtie), or each capability's tail sweeps into the Ring (spiral).

**Use when.** The convergence thesis in one picture: tools, inputs or teams becoming one platform. Pair with before_after or use instead of it.

**Required fields:** `headline`, `inputs`  
**Optional fields:** `kicker`, `outputs`, `hub`, `lead`, `source`, `variant`  
**Content limits:** inputs [2, 8], outputs [0, 6], item_title_words 5, item_text_words 10

![converge-lock](../templates/archetypes/converge-lock.png)

**Layouts (4):** `bowtie`, `spiral`, `lock`, `braid`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `braid`: Many become one, drawn as a braid: each input a strand named where it starts at the left, the strands crossing and narrowing until they run as one thick lit line into the result at the right. For two to six inputs; the result's outcomes are listed on it.

**Motion.** Inputs glide in on the 250 ms beat, beams wipe to the hub, the hub lands, outcomes fan out; light keeps flowing through.

## `funnel`

![funnel](../templates/archetypes/funnel.png)

**Purpose.** Narrowing stages with sourced values: what goes in, what survives each stage, the few things that come out.

**Use when.** Noise to signal (events -> alerts -> stories -> actions), pipelines, triage. Every value needs a source.

**Required fields:** `headline`, `stages`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** stages [3, 6], value_chars 9, stage_text_words 18

**Layouts (3):** `classic`, `bars`, `steps`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `bars`: The funnel as centred bars that narrow down the slide, each as wide as its count, the count inside it, and the share kept from the stage above written in the gap between. Stage names and their lines sit at the left. For a funnel whose numbers are the point: every stage needs a numeric value, they only narrow, and the first is at most twenty times the last (a wider range goes to a funnel that does not draw widths).
- `steps`: The stages as a staircase of equal steps, each set in from the one above by the same amount, the value inside each step and what the stage is right beside it; the stage that matters is the lit one. The steps never change length, so nothing reads as a bar drawn to scale. For 3-6 stages with a short value each.

**Motion.** Tiers wipe down one beat apart, values zoom in, leaders draw to the notes; noise falls in and the result breathes at the spout.

## `maturity`

![maturity](../templates/archetypes/maturity.png)

**Purpose.** A staircase of maturity levels: where the customer stands today, the target, and the steps between.

**Use when.** Maturity models, adoption journeys, 'from here to SASE' - when the steps are cumulative.

**Required fields:** `headline`, `levels`  
**Optional fields:** `kicker`, `lead`, `current`, `current_label`, `target`, `source`, `variant`  
**Content limits:** levels [3, 6], level_title_words 5, level_text_words 18

![maturity-track](../templates/archetypes/maturity-track.png)

**Layouts (4):** `stairs`, `track`, `summit`, `dial`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `track`: The levels as stations along a rail, a card under each. The stretch already travelled is lit; light runs along the stretch the plan covers, from today's station to the Ring that marks the target; the rest is dashed. Today's card is the lit one and carries the tag (`current_label`). The rail draws first, the stations and cards follow left to right, then the light starts moving.
- `summit`: The levels as numbered markers on a ridge that climbs from the left to a peak at the right, their names and notes in one row at its foot. The stretch already climbed is drawn heavy, today's marker is lit and tagged (`current_label`), light runs up the next pitch and a pennant marks the target. For a journey that is a climb: each level harder won than the last.
- `dial`: The levels as numbered segments of a half dial: the levels behind us a quieter green, the current one lit with the needle pointing at it, the target ringed, every level named round the outside of the dial and the current level's words set under the hub beneath the 'We are here' tag. Light climbs the rim as far as today. For three to six levels with somewhere to point.

**Motion.** Steps rise one beat apart, the lit line climbs to today's step, the tag lands; light keeps climbing, the target breathes.

## `tree`

![tree](../templates/archetypes/tree.png)

**Purpose.** A hierarchy: who reports to whom, escalation tiers, governance, or a taxonomy - with one lit path from the root to what matters.

**Use when.** Account and project governance, support and escalation paths, org charts, capability trees. Up to 4 levels and 24 nodes; wide trees stack their lower levels on rails.

**Required fields:** `headline`, `root` or `nodes`  
**Optional fields:** `kicker`, `highlight`, `variant`, `source`, `variant`  
**Content limits:** nodes [2, 24], levels [2, 4], children_per_node 6, title_words 5, role_words 6

![tree-bilateral](../templates/archetypes/tree-bilateral.png)

**Layouts (4):** `down`, `right`, `bilateral`, `shelves`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`). `bilateral` is drawn only when a slide asks for it by name. `right` is drawn only when a slide asks for it by name.

- `shelves`: A three-level hierarchy as indented shelves: the root is a banner across the top, each branch a shelf that holds its children as chips, joined to the banner by elbow links down the left edge. The path to the highlighted node is lit and light runs down it.

**Motion.** The root lands, then level by level the links draw away from the parent and the boxes land on the beat; light then runs the lit path and the target breathes.

## `calendar`

![calendar](../templates/archetypes/calendar.png)

**Purpose.** A real month with the plan on it: change windows as lit bars behind the days, a freeze in Risk, milestones ringed, workshops dotted, each named in a rail.

**Use when.** Cutover dates, change windows and freezes, workshop schedules, a PoV month - when the dates themselves matter.

**Required fields:** `headline`, `month`, `events`  
**Optional fields:** `kicker`, `year`, `week_start`, `note`, `source`, `variant`  
**Content limits:** events [1, 6], label_words 8

**Layouts (2):** `classic`, `strip`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `strip`: The month as one long strip of days across the slide, weeks a hair apart and weekends quiet; change windows and freezes run along the strip behind their days, milestones are ringed and workshops dotted, and every marked day is raised as a flag above the strip carrying its dates and name. The active event's flag is lit. For one to six events in one month.

**Motion.** The month lands day by day, then each event in date order: its window wipes across its days or its milestone rings in, and the rail names it; the active window breathes.

## `acronym`

![acronym](../templates/archetypes/acronym.png)

**Purpose.** An acronym unpacked letter by letter: each letter large on its own card, its term and what it means.

**Use when.** Explaining SASE, SSE, ZTNA, CASB, XDR - or a customer's own initiative name. 2-6 letters.

**Required fields:** `headline`, `letters`  
**Optional fields:** `kicker`, `word`, `source`, `variant`  
**Content limits:** letters [2, 6], term_words 3, text_words 14

**Layouts (3):** `classic`, `tiles`, `spine`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `tiles`: Each letter alone on a large square tile, the tiles joined by a hairline so they read as one word, with the term under each tile and its line beneath (a `highlight` letter's tile is lit). For 2-6 letters with short lines.
- `spine`: The acronym reads down one lit spine at the left, a letter to a row, and each letter's term and what it means run to the right of it. For an acronym whose letters each need a line of explanation; a `highlight` letter stands on a bright tile and its row is lit.

**Motion.** The letters rise one beat apart and spell the word; each card's lit rule draws and its words follow; a highlighted letter's card is lit and breathes.

## `switchboard`

![switchboard](../templates/archetypes/switchboard.png)

**Purpose.** Controls as switches: what the policy turns on, and what stays off.

**Use when.** Policy and capability toggles, a 'what we switch on in phase 1' list, feature enablement. 3-10 items.

**Required fields:** `headline`, `items`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** items [3, 10], item_title_words 5, item_text_words 14

![switchboard-lamps](../templates/archetypes/switchboard-lamps.png)

**Layouts (3):** `toggles`, `lamps`, `panel`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `lamps`: A console of key-sized tiles, one per control, each with an indicator lamp: lit and breathing when the control is on, hollow when it is off. Tiles that are on carry a lit edge. The tiles arrive together, then the lamps come on one beat apart.
- `panel`: One control panel plate with a row per control: its name and what it does at the left, and at the right a slide switch with its state written beside it. On sits right and lit, off sits left and quiet, and a state that is neither ("pilot") sits half way in an outlined track; the switches that are on slide home one after another.

**Motion.** Switches fade in; then every 'on' knob slides home one beat apart and its track lights and breathes.

## `options`

![options](../templates/archetypes/options.png)

**Purpose.** 2-4 options or packages side by side, with the recommended one raised and lit.

**Use when.** A decision slide: options, tiers, deployment paths. Mark exactly one recommended.

**Required fields:** `headline`, `options`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** options [2, 4], points_per_option 5, point_words 10

![options-podium](../templates/archetypes/options-podium.png) ![options-rows](../templates/archetypes/options-rows.png)

**Layouts (5):** `cards`, `rows`, `podium`, `tickets`, `spotlight`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `rows`: Each option one full-width row in the look's material, read left to right: its name and tagline, its points across the middle, its value at the right. The recommended row is the lit one: wider than the rest, its badge on its top edge, landing last. For options compared line by line rather than card by card. Where no option has a value the points run across the row (one line each) or, failing that, stack in its right half.
- `podium`: The options stand on blocks on one floor, as on a podium: each option's name on top of its block, its value and points on the block's face. The recommended block is the tallest and the lit one, its badge above it; the others step down away from it and rise first. Needs exactly one recommended option.
- `tickets`: Each option is a ticket whose stub, set off by a perforation, carries its effort (or its number) in large light type above its name, tagline and points; the recommended ticket is lit, stands a little forward and arrives last. For two to four options filled alike.
- `spotlight`: The recommended option takes centre stage on a large lit plate with a soft light behind it and every point in full, the alternatives beside it as smaller quiet cards that arrive first. For two or three options with exactly one recommended.

**Motion.** Alternatives rise first; the recommended card lands last with its pill (on click in click mode).

## `device`

![device](../templates/archetypes/device.png)

**Purpose.** A real product screenshot on a native laptop, browser, monitor, tablet or phone mockup standing on a contact shadow - one device (phones and tablets may turn), an ecosystem of two or three, or a fan of screens - with numbered points.

**Use when.** Product moments. Supply the screenshot (never mock up UI); without one a labelled placeholder is used.

**Required fields:** `headline`  
**Optional fields:** `kicker`, `image`, `device`, `angle`, `crop`, `devices`, `layout`, `images`, `layers`, `text`, `points`, `alt`, `source`  
**Content limits:** points [0, 4], point_words 14, devices [2, 3], images [2, 4], layers [2, 4]

![device-crop](../templates/archetypes/device-crop.png) ![device-ecosystem](../templates/archetypes/device-ecosystem.png) ![device-fan](../templates/archetypes/device-fan.png) ![device-layers](../templates/archetypes/device-layers.png)

**Motion.** Device rises as one object while its shadow gathers, the glare settles; an ecosystem's devices glide in back to front; a fan's cards glide in and their numbers pop; each point steps in.

## `photo_split`

![photo_split](../templates/archetypes/photo_split.png)

**Purpose.** An editorial moment: the user's photograph full-bleed with a glass card carrying the message.

**Use when.** Customer, people or place stories. Photos come from the user (no stock, no generated people).

**Required fields:** `headline`  
**Optional fields:** `image`, `kicker`, `text`, `side`, `credit`, `alt`  
**Content limits:** headline_words 14, text_words 45

**Motion.** Ken Burns pull-back on the photo, scrim fades, glass card floats up, text follows.

## `zoom_focus`

![zoom_focus](../templates/archetypes/zoom_focus.png)

**Purpose.** Two slides: an overview of 3-6 tiles, then Morph pushes the camera into one tile for detail.

**Use when.** Drilling from a framework into one part. Produces 2 slides.

**Required fields:** `headline`, `items`, `detail`  
**Optional fields:** `kicker`, `focus`, `source`, `variant`  
**Content limits:** items [3, 6], detail_text_words 45, detail_points 5

![zoom_focus-detail](../templates/archetypes/zoom_focus-detail.png) ![zoom_focus-overview](../templates/archetypes/zoom_focus-overview.png)

**Layouts (2):** `classic`, `callout`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `callout`: The whole at the left, small, its focused part lit; a cone of light opens from that part to a large detail plate at the right that holds the detail's headline, text and points. Overview and close-up share one slide.

**Motion.** Morph: the focus tile grows to fill the frame while the others rush out of shot; detail fades in.

## `ring_list`

![ring_list](../templates/archetypes/ring_list.png)

**Purpose.** 3-6 short points with open-ring bullets drawn along a rail (Robin-Video's list scene).

**Use when.** Checklists, 'what you get', takeaways - points short enough to read at a glance.

**Required fields:** `headline`, `items`  
**Optional fields:** `kicker`, `lead`, `source`, `callout`, `variant`  
**Content limits:** items [2, 6], item_words 8, item_text_words 16

![ring_list-columns](../templates/archetypes/ring_list-columns.png) ![ring_list-ladder](../templates/archetypes/ring_list-ladder.png)

**Layouts (4):** `rail`, `ladder`, `columns`, `zigzag`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `ladder`: The points as the rungs of a ladder: two lit rails, a numbered Ring where each rung meets the left rail, the Ring and the point standing on their rung. With a lead or a callout card beside it the detail hangs under the rung; alone, the ladder takes the full width and the detail stands on the same rung at the right. Light climbs both rails. Every point carries a line of detail.
- `columns`: Four to six points in two balanced columns of slim cards, read down the first column and then the second. Each card carries a numbered Ring; with five points the second column's two cards sit half a row down, between the first column's three, so every card is the same size.
- `zigzag`: A lit spine runs down the middle of the slide, a numbered Ring on it for each point and light running down it, the points flagged off it as cards to the left and the right in turn. For three to five points, each with a line of detail or none, and no callout.

**Motion.** The rail draws down; each ring draws itself and its line rises word by word.

## `dot_matrix`

![dot_matrix](../templates/archetypes/dot_matrix.png)

**Purpose.** A unit chart: every dot is one event (an alert, a user, a site) and the ones that matter are lit.

**Use when.** A scale story - '1,000 false alarms a day' - where counting makes the point. Numbers sourced.

**Required fields:** `headline`, `total`, `value`, `label`  
**Optional fields:** `count`, `caption`, `context`, `color`, `kicker`, `source`, `variant`  
**Content limits:** total [10, 2400], label_words 14

**Layouts (3):** `classic`, `hundred`, `strip`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `hundred`: A share as a hundred cells: a ten by ten square at the left with the share lit from the bottom up, the number large at the right with its claim under it. For a percentage that should feel like a part of a whole; each cell is one per cent, so the share must be (near) whole.
- `strip`: A very large number with what it means beside it, over one band of dots that spans the slide: every dot is one unit, and the counted share is lit at the start of the band. Suits a share of a whole up to 500 units, where each dot can still be told from its neighbours; a larger total goes to the kind's other layouts.

**Motion.** The number lands, the grid fades up, then the lit dots fill in like a queue (wipe).

## `range_bars`

![range_bars](../templates/archetypes/range_bars.png)

**Purpose.** Ranges on one axis (latency, error rates, cost bands), with the Cato range lit. `variant: faders` stands each range on its own pressed track against a round scale.

**Use when.** Comparing typical ranges rather than single values; mark lower_is_better when it is.

**Required fields:** `headline`, `ranges`  
**Optional fields:** `unit`, `min`, `max`, `ticks`, `lower_is_better`, `kicker`, `source`, `variant`  
**Content limits:** ranges [2, 6], label_words 5

**Layouts (3):** `bars`, `faders`, `dumbbell`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `dumbbell`: Each range as two dots joined by a bar on one shared scale: the low end an open dot at the left, the high end a solid dot at the right, both values written beside them. Rows stack under one axis and the best range (or the highlighted ones) is lit. For comparing spreads, where both ends of each range matter.

**Motion.** Axis draws, then each range wipes out from its minimum; the highlighted one lands on click in click mode.

## `source_page`

![source_page](../templates/archetypes/source_page.png)

**Purpose.** Show the source: a real page with a focus frame on the key region and a tag naming the takeaway.

**Use when.** Proof from a report, a policy, a dashboard export. Page images come from ./cps ingest (pages/).

**Required fields:** `headline`, `image`  
**Optional fields:** `focus`, `tag`, `crop`, `text`, `kicker`, `alt`, `source`  
**Content limits:** tag_words 6, text_words 45

**Motion.** The page eases in, then the Highlight Green frame lands on the evidence and the tag rises.

## `screen`

![screen](../templates/archetypes/screen.png)

**Purpose.** The user's own screenshots or screen recordings, framed on the look's stage; a recording plays natively and glides up to fill the slide.

**Use when.** Product demos and walkthroughs. Real captures only (never mocked-up UI); 1-2 screenshots, or one video.

**Required fields:** `headline`  
**Optional fields:** `kicker`, `image`, `images`, `labels`, `video`, `poster`, `start`, `zoom`, `loop`, `volume`, `fullscreen`, `callouts`, `points`, `text`, `alt`, `source`  
**Content limits:** images [0, 2], callouts [0, 4], points [0, 3], callout_words 10

**Motion.** Frame fades, capture eases in, numbered callouts step in. A video plays on click: it grows from its frame to fill the slide, then plays (click it to pause).

## `build_step`

![build_step](../templates/archetypes/build_step.png)

**Purpose.** One step of a rollout: a progress rail, a diagram around the Cato SASE Platform that gains this step's parts, and what the team does and gets.

**Use when.** Step-by-step deployments and adoption rollouts told over several slides (3-12 steps); consecutive steps Morph.

**Required fields:** `headline`  
**Optional fields:** `kicker`, `steps`, `current`, `hub`, `nodes`, `panel`, `source`  
**Content limits:** steps [0, 12], hub_rows 8, nodes_per_side 6, panel_sections 2

**Motion.** Rail, hub and existing nodes are present with traffic already running into the cloud; new rows wipe in, new nodes zoom in with their neon links and start their own traffic, then the panel rises. Between consecutive steps Morph holds the diagram and grows the rail.

## `topology`

![topology](../templates/archetypes/topology.png)

**Purpose.** A system architecture drawn natively: zones (clouds, planes, sites) holding components, joined by straight, filleted-elbow or curved neon links with traffic running them, with notes on what travels where.

**Use when.** Architecture and deployment-model slides that must stay faithful to an engineering diagram; two slides of the same system Morph (a boundary moves, a part leaves).

**Required fields:** `headline`, `nodes`  
**Optional fields:** `kicker`, `zones`, `links`, `brackets`, `annotations`, `panel`, `legend`, `legend_x`, `legend_y`, `projection`, `source`  
**Content limits:** zones [0, 8], nodes [2, 18], links [0, 24], annotations [0, 4], label_words 4

![topology-iso](../templates/archetypes/topology-iso.png)

**Motion.** Zones and components are the frame (hero parts breathe); each later step (links, annotations) arrives on a click - links wipe in their direction of travel, then light runs every lit link for good. Between two topology slides Morph carries every like-named part, so only what changed moves.

## `sequence`

![sequence](../templates/archetypes/sequence.png)

**Purpose.** A sequence diagram: participants (Cato parts lit), lifelines, calls and returns in order, processing notes, and the outcomes as an alt fragment.

**Use when.** How a request travels and what decides it - an inspection path, an API exchange, an enforcement flow. 2-7 participants, up to ~16 rows.

**Required fields:** `headline`, `participants`, `messages`  
**Optional fields:** `kicker`, `outcomes`, `band`, `fragment`, `legend`, `source`, `variant`  
**Content limits:** participants [2, 7], outcomes [0, 4], message_words 4

**Layouts (2):** `classic`, `steps`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `steps`: The exchange as numbered step cards laid between the participants' columns, read top to bottom: each card starts with its number on the sender's lifeline and points into the receiver's. Cato lanes are lit and light runs down them.

**Motion.** Headers zoom in (Cato lanes breathe) and lifelines draw down, light descending every Cato lifeline; the request path draws message by message (neon arrows wipe in their direction, notes pop on the lifeline); each outcome branch arrives on its own click. Consecutive sequences Morph the lanes they share.

## `team`

![team](../templates/archetypes/team.png)

**Purpose.** The people behind the account: portraits framed by a thin Cato Ring, with name, role and contact, and a note on how the team works. `variant: fan` puts the customer at the centre and fans the team round them, light running in along each line.

**Use when.** Account-team and introductions slides. Photos come from the user (never stock or generated people).

**Required fields:** `headline`, `people`  
**Optional fields:** `kicker`, `note`, `customer`, `source`, `variant`  
**Content limits:** people [2, 6], role_words 6

![team-fan](../templates/archetypes/team-fan.png)

**Layouts (3):** `row`, `fan`, `cards`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `cards`: A card for each person, like a business card: their monogram in a Cato Ring (or their photograph, when the spec gives one), the name, the role and how to reach them. For two to six people; a note on how the team works runs under the cards.

**Motion.** Rings and portraits zoom in left to right with their names; a lit rail draws in between each pair and light runs along it, and on dark looks each ring breathes. The note bar rises on its own click.

## `template_slide`

![template_slide](../templates/archetypes/template_slide.png)

**Purpose.** Reuse an approved component slide from the official template, re-themed.

**Use when.** The marketechture, platform diagram, world map or product features artwork fits the point.

**Required fields:** `component`  
**Optional fields:** `headline`, `kicker`, `source`  
**Content limits:** component ['marketechture', 'platform', 'world-map', 'product-features']

![template_slide-marketechture](../templates/archetypes/template_slide-marketechture.png)

**Motion.** Imported objects fade in as a group.

## `radar`

![radar](../templates/archetypes/radar.png)

**Purpose.** Several qualities scored on one scale of 0 to 100 and read as a shape: where something is strong, where it is thin, and how two or three things compare.

**Use when.** A maturity, readiness or fit assessment: 4-8 short axis names and 1-3 series, each a name and one score per axis (0-100). The first series is lit unless another has `highlight: true`. `note` adds a line under the key. `variant: petals` draws a single series as a rose of petals.

**Required fields:** `headline`, `axes`, `series`  
**Optional fields:** `note`, `kicker`, `source`, `variant`  
**Content limits:** axes [4, 8], series [1, 3], values [0, 100], axis_words 3, name_words 4, note_words 20

**Layouts (2):** `web`, `petals`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `petals`: A rose for a single series: one petal on each axis, its length the score, the longest lit and the rest stepping down one green round a small Ring, inside a slowly turning dotted full-score guide. Suits one profile where the eye should find the strongest and the thinnest quality first.

**Motion.** The web and the key fade in; the quiet series open out from the centre, then the lit one, its points landing on the axes; the axis names follow round the clock. Light keeps running round the lit shape.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: radar
headline: Two options against the incumbent on *the eight things the board scored*
kicker: Option review
axes:
- Remote access
- Branch security
- Cloud app control
- Data protection
- Threat prevention
- Visibility
- Day-two operations
- Cost to run
series:
- name: The incumbent as it runs today
  values:
  - 55
  - 60
  - 40
  - 35
  - 58
  - 30
  - 45
  - 50
- name: Vendor A with add-ons
  values:
  - 70
  - 62
  - 66
  - 60
  - 64
  - 58
  - 50
  - 45
- name: Cato SASE Platform
  values:
  - 90
  - 85
  - 82
  - 78
  - 88
  - 92
  - 80
  - 76
  highlight: true
note: Scored out of 100 at the joint workshop with the network and security leads.
source: Option review workshop
```

## `treemap`

![treemap](../templates/archetypes/treemap.png)

**Purpose.** How one whole divides into its parts, each drawn with an area in proportion to its share.

**Use when.** A budget, a traffic mix, where the time or the risk goes: 3-8 parts, each a `label` and a `value` (a number, or written with its unit such as "$1.2M"), with an optional short `note`. `unit` sets the unit for plain numbers. The largest part is lit. `variant: strip` cuts one bar across the slide instead.

**Required fields:** `headline`, `parts`  
**Optional fields:** `unit`, `kicker`, `source`, `variant`  
**Content limits:** parts [3, 8], label_words 4, note_words 5

**Layouts (2):** `blocks`, `strip`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `strip`: One bar across the slide cut into its parts in proportion, the largest lit and each part named with its share on a short leader, above and below the bar in turn. Suits a whole of three to eight parts where none is a sliver.

**Motion.** The blocks land largest first, the lit one on its own beat; the names on the small blocks then draw in along their leaders. A soft light breathes in the lit block's top corner.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: treemap
headline: Eight renewal lines, and *one* carries most of the cost
kicker: Renewal review
parts:
- label: MPLS circuits
  value: $940k
  note: Three carriers
- label: Branch firewalls
  value: $410k
  note: Refresh due
- label: VPN concentrators
  value: $220k
  note: Near capacity
- label: Web proxy
  value: $150k
  note: Yearly term
- label: SD-WAN licences
  value: $120k
  note: Six-site pilot
- label: Log storage
  value: $45k
  note: Ninety days
- label: Sandbox
  value: $30k
  note: Firewall add-on
- label: Training
  value: $12k
  note: Two courses
source: Renewal list
```

## `trend`

![trend](../templates/archetypes/trend.png)

**Purpose.** One measure over time as a single large line, with the latest value called out large.

**Use when.** A KPI, an adoption curve, incidents by month: 4-24 numbers in `trend`, in order. `labels` names the points (the first and last, or one per point); `unit` ("%", "ms", "$") is set with the numbers; up to three `marks`, each `at` (a point's position counted from 0, or its label) and a short `note`, annotate moments on the line; `target` draws the goal as a dashed rule. `variant: area` fills under the line and names the gap to the target.

**Required fields:** `headline`, `trend`  
**Optional fields:** `labels`, `unit`, `marks`, `target`, `kicker`, `source`, `variant`  
**Content limits:** trend [4, 24], marks [0, 3], note_words 10, label_words 3

**Layouts (2):** `line`, `area`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `area`: The area under the line filled with light, the target a dashed rule across it and the gap to it shaded and named, with the latest value large above. Suits a measure with a goal and no moments to annotate.

**Motion.** The line draws in from the left on one beat and the latest value lands; then each marked moment in order. A light keeps running along the line.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: trend
headline: Median app response time fell as the *last sites moved over*
kicker: Performance
trend:
- 182
- 180
- 181
- 176
- 170
- 158
- 151
- 149
- 138
- 126
- 118
- 117
- 112
- 104
- 98
- 97
- 96
- 91
- 88
- 84
- 83
- 82
- 80
- 80
labels:
- W1
- W2
- W3
- W4
- W5
- W6
- W7
- W8
- W9
- W10
- W11
- W12
- W13
- W14
- W15
- W16
- W17
- W18
- W19
- W20
- W21
- W22
- W23
- W24
unit: ms
target: 90
marks:
- at: 4
  note: First region cut over
- at: 12
  note: Data centre links moved
- at: 19
  note: Last stores live
source: Synthetic tests, weekly median
```

## `pictogram`

![pictogram](../templates/archetypes/pictogram.png)

**Purpose.** A count made human: how many out of how many, drawn as rows of people with the counted ones lit.

**Use when.** Adoption, coverage, a survey result: 1-3 counts, each a `label`, a `value` and the `of` it is out of ("38 of 50 sites"). Large totals are scaled so one figure stands for several, and the slide says how many; `unit` names what is counted ("users") for that line. `variant: bars` sets each count as a bar of pips instead.

**Required fields:** `headline`, `counts`  
**Optional fields:** `unit`, `kicker`, `source`, `variant`  
**Content limits:** counts [1, 3], label_words 6

**Layouts (2):** `figures`, `bars`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `bars`: Each count as one bar of pips on a shared scale, the counted pips in green and the lead count lit, with the value large beside its bar and the total at the bar's end. Suits two or three counts compared on one scale.

**Motion.** The rows of figures fade in quiet, then the counted ones light from the left, the lead count on its own beat; a soft light keeps passing over the lead count's figures.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: pictogram
headline: Head office has *all but finished* the security training
kicker: Awareness
unit: people
counts:
- label: Head office staff
  value: 1180
  of: 1200
  highlight: true
- label: Store managers
  value: 315
  of: 400
- label: Contractors with network access
  value: 90
  of: 90
source: Learning system export
```

## `battlecard`

![battlecard](../templates/archetypes/battlecard.png)

**Purpose.** Position against one alternative on a single card: where we win, where they push back, what to ask.

**Use when.** An internal competitive brief or deal review that arms a seller against one named alternative. 2-4 wins, 1-4 pushbacks and 1-4 questions, each a short line.

**Required fields:** `headline`, `against`, `win`, `watch`, `ask`  
**Optional fields:** `proof`, `labels`, `kicker`, `source`, `variant`  
**Content limits:** win [2, 4], watch [1, 4], ask [1, 4], line_words 12, against_words 8, proof_words 16

**Layouts (3):** `zones`, `sheet`, `duel`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `sheet`: The battlecard as one card: a narrow lit column at the left names the alternative, with the proof at its foot, and ruled sections fill the rest with where we win, where they push back and what to ask. For a seller who wants the whole brief on one page they can glance at.
- `duel`: Two ranks facing each other across a lit spine: what we win on at the left, lit, and what they will say at the right, each line ranged toward the middle. The spine runs down into a strip of the questions to ask. For a card whose two lists are short lines of about the same length.

**Motion.** The Win panel lands first and its lines rise in order; Watch and Ask follow, one click each in click mode.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: battlecard
headline: Vendor A sells a refresh, and we sell *the last one* they plan
kicker: Deal review
against: Vendor A's bundled firewall and SD-WAN renewal
win:
- Every site and remote user sits behind one policy and one log
- A new branch goes live the day its circuit arrives
- Threat prevention runs in the PoP, with no box to upgrade
- The renewal turns into one subscription on one date
watch:
- Two years are left on the hardware lease
- Their engineers hold certifications on the current platform
- A bundle discount lands in the last week of the quarter
- The security team has never run a cloud service
ask:
- How many change windows did the last firmware upgrade take?
- Which sites would wait if you opened ten next month?
- Where is a home worker's traffic inspected today?
- Who owns an incident that crosses network and security?
proof: The pilot moved nine branches in three weeks and retired four consoles.
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {against: "..."}`): against "Against", win "Where we win", watch "Where they push back", ask "Questions to ask", proof "Proof", us "Cato", vs "VS".

## `harvey`

![harvey](../templates/archetypes/harvey.png)

**Purpose.** Score several options against the same capabilities with Harvey balls, from none to full.

**Use when.** A side-by-side coverage comparison where the answer is a degree, and the pattern should read before the words. 2-5 options across, 3-8 capabilities down, scores 0-4.

**Required fields:** `headline`, `vendors`, `capabilities`  
**Optional fields:** `highlight`, `legend`, `labels`, `kicker`, `source`, `variant`  
**Content limits:** vendors [2, 5], capabilities [3, 8], scores [0, 4], label_words 6, vendor_words 3

**Layouts (3):** `grid`, `meters`, `columns`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `meters`: A row for each capability and a column for each option, every score a short segmented meter filled by quarters from none to full; our column of meters is lit and our name stands on a tag. For a comparison read across a row, where lengths are quicker to compare than balls.
- `columns`: Each option a column card: its name at the top and every capability listed under it with a small Harvey ball beside it. Ours is the lit card, standing a little proud, and lands last. For two to four options and up to five capabilities with short names.

**Motion.** The lit plate wipes down our column, then each row arrives with its balls popping in left to right.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: harvey
headline: Scored against the requirements list, the single service *leads on six* of eight lines
kicker: Coverage, option by option
vendors:
- Today
- The incumbent
- Vendor A
- Vendor B
- Cato
highlight: 5
capabilities:
- label: Private access without a VPN
  scores:
  - 1
  - 2
  - 3
  - 2
  - 4
- label: Threat prevention on every flow
  scores:
  - 2
  - 2
  - 3
  - 3
  - 4
- label: One policy for sites and users
  scores:
  - 0
  - 1
  - 2
  - 1
  - 4
- label: Firewall inside the data centre
  scores:
  - 3
  - 3
  - 4
  - 2
  - 2
- label: A new site live in a day
  scores:
  - 0
  - 0
  - 1
  - 3
  - 4
- label: Inline data protection for SaaS
  scores:
  - 0
  - 1
  - 2
  - 3
  - 3
- label: A single management console
  scores:
  - 0
  - 0
  - 1
  - 2
  - 4
- label: Hardware the customer already owns
  scores:
  - 4
  - 3
  - 4
  - 1
  - 1
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {none: "..."}`): none "None", full "Full".

## `objections`

![objections](../templates/archetypes/objections.png)

**Purpose.** Answer the objections a buyer raises, each beside the reply and the proof behind it.

**Use when.** Preparing a seller for the pushback they will hear: what the other side says, what to say back, and the evidence. 2-4 objections, one short sentence each, a reply of one or two.

**Required fields:** `headline`, `objections`  
**Optional fields:** `labels`, `kicker`, `source`, `variant`  
**Content limits:** objections [2, 4], they_words 10, you_words 14, proof_words 8

**Layouts (3):** `bubbles`, `ledger`, `cards`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `ledger`: The objections as a ledger on one sheet: what they say, what you say and the proof in three columns, rows parted by hairlines, and the replies on a lit plate that runs the full height of the sheet. Calmer than a conversation; for answers read row by row, every one with a proof or none.
- `cards`: Rows of three parts: what they say on a numbered card at the left, a link with light running to what you say on a card with a lit edge, and the proof in its own column at the right end of that card. Calmer than the bubbles; for replies of up to three lines, every one with a proof or none.

**Motion.** Each objection pops in and its reply lands beside or beneath it a beat later; one pair a click in click mode.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: objections
headline: Four things Vendor A's champion will raise, each with *an answer you can prove*
kicker: Objection handling
objections:
- they: Your price is higher than the quote on my desk.
  you: That quote leaves out circuits, VPN licences and the next refresh.
  proof: Three-year cost model, tab two
- they: We cannot move forty sites at once.
  you: Nobody should. Sites move one at a time beside the old network.
  proof: Pilot plan, nine sites in three weeks
- they: Our auditors want the firewall on site.
  you: They want control and evidence, and both sit in one log.
  proof: Audit evidence pack
- they: Users hated the last cloud gateway.
  you: That one crossed the public internet. This one runs on a private backbone.
  proof: Backbone latency by region
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {they: "..."}`): they "They say", you "You say", proof "Proof".

## `landscape`

![landscape](../templates/archetypes/landscape.png)

**Purpose.** Place the players in a market on two axes, and show where we stand among them.

**Use when.** A positioning or market map: two dimensions that matter to the buyer, three to eight players, ours among them. Each axis names its two ends.

**Required fields:** `headline`, `x_axis`, `y_axis`, `players`  
**Optional fields:** `labels`, `kicker`, `source`, `variant`  
**Content limits:** players [3, 8], x [0, 100], y [0, 100], axis_end_words 4, name_words 3, note_words 6

**Layouts (2):** `map`, `diagonal`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `diagonal`: The market as one rising line: each player stands on a diagonal that runs from where both axes are low to where both are high, placed by the sum of its two scores, with its name above or below the line by turns, tied to its node by a short tick. Ours is lit, larger and haloed; light runs up the line. The low ends of both axes are named at its foot, the high ends at its head. For a market that is better read as a single climb than as four quadrants.

**Motion.** The plate and its quadrants settle, the axes draw, then the players land left to right; ours lands last and its halo keeps breathing.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: landscape
headline: The customer's shortlist, placed by *what they would actually run* day to day
kicker: Positioning
x_axis:
  low: Hardware at every site
  high: Delivered as one service
  label: How it is delivered
y_axis:
  low: Connectivity only
  high: Network and security together
  label: What it covers
players:
- name: Cato
  x: 90
  y: 90
  us: true
  note: One service, one policy
- name: The incumbent
  x: 12
  y: 82
  note: Strong firewall, box by box
- name: Vendor A
  x: 34
  y: 66
  note: Appliances with a cloud console
- name: Vendor B
  x: 80
  y: 34
  note: Cloud network, security bolted on
- name: Vendor C
  x: 62
  y: 62
  note: Two products, one contract
- name: Vendor D
  x: 66
  y: 54
  note: Security service, no backbone
- name: Carrier MPLS
  x: 22
  y: 10
  note: A managed circuit
- name: Regional integrator
  x: 44
  y: 30
  note: Someone else's boxes, managed
source: where this comes from, with a locator (p.4, slide 7)
```

## `decision_tree`

![decision_tree](../templates/archetypes/decision_tree.png)

**Purpose.** Lay out one question and where each answer to it leads, with the path you recommend lit.

**Use when.** A decision with two to four possible answers, each leading to a different next step: an if-this-then-that for a design choice, a rollout order or a buying decision. Mark one branch `recommended`. `variant: paths` sets the question across the top with the answers dropping beneath.

**Required fields:** `headline`, `question`, `branches`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** branches [2, 4], question_words 16, answer_words 4, then_words 10, note_words 14

**Layouts (2):** `tree`, `paths`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `paths`: The question across the top; each answer drops straight down from a pill to its outcome card, so the answers read side by side. The recommended column is lit and light runs down it.

**Motion.** The question plate rises, then each branch in turn: its curve draws out of the decision node, the answer fades onto it and the outcome card lands. Light keeps running along the recommended path.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: decision_tree
headline: Our advice depends on the *pilot*
kicker: Rollout
question: How many pilot sites hit their targets by week twelve?
branches:
- answer: All nine
  then: Roll out to every branch
  note: Sockets ordered in June.
- answer: Seven or eight
  then: Fix what missed, then roll out to the remaining branches
  note: Adds about a month.
  recommended: true
- answer: Four to six
  then: Extend the pilot six weeks
  note: Same sites.
- answer: Fewer
  then: Review the design
  note: Nothing is switched off.
source: Pilot plan
```

**Words it writes itself** (change any with `labels: {question: "..."}`): question "The question", recommended "Recommended".

## `scenarios`

![scenarios](../templates/archetypes/scenarios.png)

**Purpose.** Show the futures a plan could run into, side by side, with the one you plan for marked.

**Use when.** A forecast, a business case or a risk discussion with two to four scenarios, listed from best to worst. Mark the one you plan around `base: true`; give each a `value` (a number for the outcome) and a `likelihood` if you have them. `variant: cards` sets them as cards with a likelihood meter on each.

**Required fields:** `headline`, `scenarios`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** scenarios [2, 4], name_words 4, text_words 16, value_chars 7

**Layouts (2):** `fan`, `cards`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `cards`: The scenarios as cards side by side, each with its name, a large value, a line on what happens and a small meter of how likely it is. The base case is raised and lit, and lands last.

**Motion.** The past draws in to the point marked today; then each path fans out to its scenario, which lands with its value and words. Light keeps running out along the base case.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: scenarios
headline: How the *year* could turn out
kicker: Planning range
scenarios:
- name: Hiring plan holds
  text: Two new regions open on time
  value: +18%
  likelihood: 20
- name: Steady year
  text: Growth runs at last year's pace
  value: +8%
  likelihood: 50
  base: true
- name: One region pauses
  text: Its sites wait a quarter
  value: +3%
  likelihood: 20
- name: Budget freeze
  text: Only renewals go ahead
  value: -4%
  likelihood: 10
source: Finance model
```

**Words it writes itself** (change any with `labels: {today: "..."}`): today "Today", base "Base case", likelihood "Likelihood".

## `forces`

![forces](../templates/archetypes/forces.png)

**Purpose.** Weigh what pushes a change forward against what holds it back.

**Use when.** A change being argued for (a migration, a new policy, a vendor switch) with two to five driving and two to five restraining forces, each a short phrase with an optional `weight` of 1 to 3. Name the change in `change`. `variant: field` sets the forces as chips around the change with a count on each side.

**Required fields:** `headline`, `driving`, `restraining`  
**Optional fields:** `change`, `kicker`, `source`, `labels`, `variant`  
**Content limits:** driving [2, 5], restraining [2, 5], force_words 6, change_words 10, weight [1, 3]

**Layouts (2):** `arrows`, `field`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `field`: The change on a lit plate in the middle, driving forces as chips at the left and restraining forces at the right, each joined to the plate under a count of its side. Weights show as filled marks and as the thickness of each link; light runs in along the driving links.

**Motion.** The change and its line arrive first; the driving arrows push in from the left one by one, then the restraining arrows from the right. Light keeps running down the line of the change.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: forces
headline: More is pushing for the move than *against* it
kicker: Force field
change: Retire the VPN for every remote user by the autumn
driving:
- text: Concentrators are out of support
  weight: 3
- text: Users complain about speed
  weight: 2
- text: Audit asked for per-app access
  weight: 2
- text: One client for all
  weight: 1
- text: Licences come up in May
  weight: 1
restraining:
- text: Help desk needs training
  weight: 2
- text: Some apps need a legacy port
  weight: 3
- text: Summer holidays
  weight: 1
source: Workshop notes
```

**Words it writes itself** (change any with `labels: {driving: "..."}`): driving "Driving forces", restraining "Restraining forces", change "The change".

## `spectrum`

![spectrum](../templates/archetypes/spectrum.png)

**Purpose.** Place one or more things on a line between two opposite ends.

**Use when.** Where something sits between two poles: a maturity stance, an operating model, a risk appetite, or where we are against where we are going. `poles` names the two ends; each of the one to five `positions` has a label, an `at` from 0 to 100 and an optional note, and one may be `highlight`. `variant: scale` gives each position its own short track, stacked as rows.

**Required fields:** `headline`, `poles`, `positions`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** positions [1, 5], pole_words 4, label_words 5, note_words 10, at [0, 100]

**Layouts (2):** `slider`, `scale`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `scale`: Each position on its own short track, stacked as rows under the two poles: the label and note at the left, the marker on its row's track, a faint line down the middle for the balance point. Suits several things placed on the same scale, such as teams, products or sites.

**Motion.** The track draws from one pole to the other; the markers land from left to right, each with its leader and words. Light runs along the track toward the highlighted position.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: spectrum
headline: The plan puts us just past the *median*
kicker: Zero trust
poles:
- Trust by default
- Check every request
positions:
- label: Flat network
  at: 6
  note: Where we started
- label: Median peer
  at: 40
  note: Survey of 60 firms
- label: Our plan
  at: 47
  note: Per-app access by Q3
  highlight: true
- label: Audit ask
  at: 54
  note: Minimum for the audit
- label: Full ZTNA
  at: 92
  note: Every app, every user
source: Industry survey
```

## `anatomy`

![anatomy](../templates/archetypes/anatomy.png)

**Purpose.** Show what one thing is made of: name the subject and point out its parts, each with a line on what it does.

**Use when.** Explaining a product, a site, a service or a stack by its parts: a Socket, a PoP, the platform. 3-6 parts, each a short title and, when there is more to say, one line. `variant: exploded` cuts the subject into slices pulled apart, for parts that sit in layers.

**Required fields:** `headline`, `subject`, `parts`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** parts [3, 6], subject_words 4, title_words 5, text_words 16

**Layouts (2):** `callouts`, `exploded`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `exploded`: The subject as a disc cut into slices and pulled apart, top to bottom, a bracket spanning the whole and its name beside it; each slice is labelled at the right on a leader. Suits parts that sit in layers, one on another.

**Motion.** The Ring lands with the subject's name in it; the numbered markers then pop onto its band one by one, each leader drawing out to its callout (a click each in click mode). Light runs out along the leaders and a halo breathes around the Ring.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: anatomy
headline: '*One small box* holds a whole branch network'
kicker: Site anatomy
subject: The Cato Socket
parts:
- title: Two uplinks
  text: Fibre and broadband share the load.
- title: 5G backup
  text: Takes over if both wired links drop.
- title: Encrypted tunnels
  text: One per uplink to the nearest PoP.
- title: Zero-touch setup
  text: Plug it in and it pulls its policy.
  highlight: true
- title: LAN segments
  text: Guest wifi and tills stay apart.
- title: High availability
  text: A standby Socket takes over in seconds.
source: Socket data sheet
```

## `equation`

![equation](../templates/archetypes/equation.png)

**Purpose.** Show that a few things together make one result: this plus this gives that.

**Use when.** A proposal, a launch or a pitch where the value is a combination: two to four parts that add up to an outcome. Each term and the result a short title and, when there is more to say, one line. `variant: blocks` stacks the terms beside a result block of the same height.

**Required fields:** `headline`, `terms`, `result`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** terms [2, 4], title_words 5, text_words 12, result_title_words 7, result_text_words 16

**Layouts (2):** `sum`, `blocks`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `blocks`: The terms stacked as blocks on top of one another, a plus sign before each after the first, like a sum written in a column; an equals sign, and beside them the result as one lit block of the same total height.

**Motion.** The terms rise left to right with a plus sign landing between each; then the equals sign and the lit result arrive as one beat (a click in click mode), and a halo breathes around the result.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: equation
headline: The board's asks add up to *a smaller bill*
kicker: The business case
terms:
- title: Fewer circuits
  text: Broadband replaces the costly MPLS lines.
- title: No more boxes
  text: Branch firewalls retire at refresh.
- title: One contract
  text: A single subscription replaces five.
- title: Less firefighting
  text: Nobody patches hardware overnight.
result:
  title: A network that costs less each year
  text: Spend falls in year two and stays flat.
source: Cost model, sample figures
```

## `myths`

![myths](../templates/archetypes/myths.png)

**Purpose.** Set straight what people believe about a subject: each myth beside the fact that answers it.

**Use when.** Training, enablement or an early meeting where a room holds a few wrong ideas (it is slow, it means a rip and replace, it is only for big companies). 2-4 pairs, the myth a sentence as people say it, the fact a sentence or two. `variant: split` sets them as a page in two.

**Required fields:** `headline`, `myths`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** myths [2, 4], myth_words 12, fact_words 16

**Layouts (2):** `cards`, `split`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `split`: A page in two: the myths down the left in quotation marks, the facts on one lit page at the right, and each pair joined across the seam by a link with a numbered marker where it lands. Suits myths read one by one, in order.

**Motion.** The myths arrive first on their quiet cards; then, as one beat (a click in click mode), an arrow draws down from each and its fact rises on a lit card beneath.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: myths
headline: Heard in *every first meeting*
kicker: Myths and facts
labels:
  myth: Belief
  fact: Reality
myths:
- myth: Cutover means a risky weekend.
  fact: Sites move one by one and can roll back.
- myth: Traffic will crawl through the cloud.
  fact: Each site uses the nearest PoP.
- myth: Auditors will never sign off.
  fact: Every flow stays searchable for a year.
- myth: The team needs new skills.
  fact: Rules read like users, sites and apps.
source: Field notes
```

**Words it writes itself** (change any with `labels: {myth: "..."}`): myth "Myth", fact "Fact".

## `glossary`

![glossary](../templates/archetypes/glossary.png)

**Purpose.** Say what the words mean: a few terms the room will hear, each with a plain meaning.

**Use when.** Training, onboarding or the opening of a technical session: 3-8 terms (acronyms, product names, jargon) with a sentence each. `variant: list` sets them as a dictionary page. One acronym spelled out letter by letter is `acronym`.

**Required fields:** `headline`, `definitions`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** definitions [3, 8], term_words 3, meaning_words 14

**Layouts (2):** `cards`, `list`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `list`: A dictionary page: one sheet across the slide, the terms in a column at the left set large, their meanings at the right, a lit gutter between and hairlines between the entries. Suits terms read in order, top to bottom.

**Motion.** The cards rise row by row, left to right; each term's lit rule draws out under it as its meaning fades in.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: glossary
headline: Today's session *in plain words*
kicker: Reference
definitions:
- term: PoP
  meaning: A data centre running the service.
- term: Socket
  meaning: A branch's link to the nearest PoP.
- term: Backbone
  meaning: The private network joining the PoPs.
- term: Single pass
  meaning: Every engine checks a flow once.
- term: ZTNA
  meaning: Access to one app at a time.
- term: SWG
  meaning: The gateway that filters web traffic.
- term: DLP
  meaning: Rules that keep sensitive data inside.
- term: XDR
  meaning: Detection joined across network and endpoint.
source: Session notes
```

## `whats_new`

![whats_new](../templates/archetypes/whats_new.png)

**Purpose.** What shipped: the changes in a release, each tagged new, improved, fixed or in preview.

**Use when.** A launch, a quarterly what's-new or a release briefing that lists what changed. 3-8 changes, each a short title, its tag, and (on every change or none) one line on what it means.

**Required fields:** `headline`, `changes`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** changes [3, 8], title_words 6, text_words 12, tag ['new', 'improved', 'fixed', 'preview']

**Layouts (3):** `cards`, `lead`, `notes`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `lead`: One change leads: the first (or the one change tagged new) set large on a lit panel with its line in full, and the others in a compact list at the right, each with its tag pill, title and line (a long list narrows the lead so its lines stay readable). For a release with one headline change and a few smaller ones.
- `notes`: Release notes grouped by tag: each group a plate with its count set large and its tag pill at the left, and its changes as lines at the right, a hairline between them. Suits a longer or wordier release, and one where only some changes carry a line of detail.

**Motion.** Cards rise row by row in reading order; each tag pill lands with its card, the words follow.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: whats_new
headline: Everything that shipped *this quarter*
kicker: Quarterly release briefing
changes:
- title: Policy search
  tag: new
  text: Every rule that touches a user, site or app.
- title: Site health view
  tag: new
  text: Links, tunnels and the nearest PoP, live.
- title: Scheduled reports
  tag: new
  text: The weekly summary lands on the day you pick.
- title: Laptop tunnel setup
  tag: improved
  text: Hotel and airport networks connect twice as fast.
- title: Month-long log search
  tag: improved
  text: Thirty days of events back in seconds.
- title: Saved report filters
  tag: fixed
  text: Reports open exactly the way they were saved.
- title: Audit trail time zones
  tag: fixed
  text: Each entry shows local time beside UTC.
- title: Policy suggestions
  tag: preview
  text: Draft rules from real traffic, for you to approve.
source: where this comes from, with a locator (p.4, slide 7)
```

## `spotlight`

![spotlight](../templates/archetypes/spotlight.png)

**Purpose.** One feature in the spotlight: its name, what it is, why it matters and how to start using it.

**Use when.** A launch or what's-new deck that gives one feature its own slide. A name of a few words, one sentence on what it is, one on why it matters, and up to four short steps to use it.

**Required fields:** `headline`, `feature`, `what`, `why`  
**Optional fields:** `how`, `tag`, `kicker`, `source`, `variant`  
**Content limits:** how [0, 4], feature_words 4, what_words 20, why_words 20, step_words 8, tag_words 4

**Layouts (2):** `stage`, `banner`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `banner`: The feature's name set very large across the full width on a lit band, a Ring glowing at the band's far end when the name leaves room for it; what it is and why it matters in two columns under the band, and the steps to use it as a numbered strip at the foot. For a launch slide that names one feature loudly.

**Motion.** The stage lights first and its Ring keeps breathing over the name; what, why and the steps follow in reading order, the steps on a click of their own in click mode.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: spotlight
headline: The console now *drafts your rules*
kicker: Feature spotlight
feature: Policy suggestions
tag: Pilot preview
what: It reads a month of traffic and drafts rules for what people already do.
why: Teams leaving an old firewall start with a first draft on day one.
how:
- Turn on suggestions in Policy
- Let traffic run for a week
- Approve or edit each rule
- Publish to one site first
source: Product briefing
```

## `positioning`

![positioning](../templates/archetypes/positioning.png)

**Purpose.** The positioning statement: for whom, what they need, what the product is and does, and what sets it apart.

**Use when.** A launch, pitch or messaging slide that states the positioning in one sentence. Each clause a short line (audience, need, product, category, benefit, the alternative, the difference).

**Required fields:** `headline`, `audience`, `need`, `product`, `category`, `benefit`, `unlike`, `difference`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** clause_words 10, product_words 4

**Layouts (2):** `sentence`, `blocks`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `blocks`: The six clauses of the positioning statement as a board of labelled cards, three by two, read left to right; the difference is the lit card that closes it. Suits a statement whose clauses run long.

**Motion.** The sentence builds a clause at a time, each label lighting with its line; the difference lands last, on a click of its own in click mode, with the margin lit beside it.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: positioning
headline: Where every launch asset *starts*
kicker: Messaging house
audience: IT leaders at firms with offices on three continents
need: need one rule set for every office and laptop
product: Cato SASE Platform
category: one cloud service for network and security
benefit: puts every user and site under one policy
unlike: a stack of appliances, each with its own console
difference: inspect every flow once, at the nearest PoP
source: Messaging workshop
```

## `talk_track`

![talk_track](../templates/archetypes/talk_track.png)

**Purpose.** How to talk about it: the beats of a pitch or demo, what to say at each, what to ask and what to show.

**Use when.** Enablement for a launch: a talk track, demo script or call plan in 2-5 beats. Each beat says something; a question to ask, a thing to show and a time are optional.

**Required fields:** `headline`, `beats`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** beats [2, 5], say_words 18, ask_words 10, show_words 6, time_words 2

**Layouts (3):** `script`, `prompter`, `beats`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `prompter`: A teleprompter: what to say set large and centred, beat under beat, on a tall pane of the look's material; the beat's number and its time in the left margin, what to ask and what to show as small notes in the right margin. The first line sits on a lit reading line with cues at both ends and a light that reads along it. For a talk track the presenter rehearses line by line.
- `beats`: The beats as a run of cards hung from a lit rail, light running along it from beat to beat: each card has the beat's time as a tag, the line to say set large, and what to ask and show as two small labelled lines. Suits a short talk track whose beats all carry the same fields.

**Motion.** The column heads, then the beats one by one down the rail, each number lighting as its row lands.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: talk_track
headline: A first call that ends with a *pilot booked*
kicker: Launch enablement
beats:
- say: 'Open on the pain: three consoles, no single view.'
  ask: Who owns an outage?
  show: Their diagram
  time: 3 min
- say: One policy for a store, a laptop and a cloud app.
  ask: How many rule sets today?
  show: The policy page
  time: 5 min
- say: Trace a blocked threat from the event to the rule.
  ask: How long does that take?
  show: An event
  time: 5 min
- say: Plan the cutover for their first five sites.
  ask: Which site goes first?
  show: A rollout plan
  time: 4 min
- say: 'Agree the pilot: two sites, thirty days, one goal.'
  ask: Who signs off?
  show: The pilot page
  time: 3 min
source: where this comes from, with a locator (p.4, slide 7)
```

## `plans`

![plans](../templates/archetypes/plans.png)

**Purpose.** Lay out the plans or editions a customer can choose from: what each costs, who it suits and what it includes.

**Use when.** A proposal or pitch that ends on a choice of packages. 2-4 plans, each a name, an optional price and 'for' line, and 2-6 short included lines; one may be `recommended`. Set `cumulative: true` when each plan includes everything in the one before (it then lists only what it adds), and `per` for the price's unit ("per site per month").

**Required fields:** `headline`, `plans`  
**Optional fields:** `per`, `cumulative`, `words`, `kicker`, `source`, `variant`  
**Content limits:** plans [2, 4], includes [2, 6], name_words 3, include_words 7, for_words 10, price_chars 9

**Layouts (2):** `columns`, `ladder`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `ladder`: Plans that build on each other as a staircase: a card per plan (its name, its price, what it adds), each standing on a band that says "everything in" the plan below and runs on under every higher plan, so the top plan visibly stands on all the others. The recommended card is lit. Dealt only when the spec says `cumulative`.

**Motion.** The sheet settles; each column's price plate lands and its lines tick in from the top; the recommended plan rises last, lit.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: plans
headline: Every plan runs on *the same platform*
kicker: Pricing
per: per site per month
plans:
- name: Essentials
  price: $400
  for: Branches that need a secure link
  includes:
  - SD-WAN and the private backbone
  - Firewall as a service
  - One console
- name: Professional
  price: $650
  for: Most retail and office estates
  recommended: true
  includes:
  - SD-WAN and the private backbone
  - Threat prevention on every flow
  - Secure web access for users
  - One console
- name: Enterprise
  price: $900
  for: Regulated and global estates
  includes:
  - Everything in Professional
  - Data protection for SaaS apps
  - Managed detection and response
  - A named success manager
source: where this comes from, with a locator (p.4, slide 7)
```

## `tco`

![tco](../templates/archetypes/tco.png)

**Purpose.** Compare what two or three ways of running the estate cost in total, part by part, and name the gap.

**Use when.** A business case, proposal or executive readout that weighs today's cost against the alternatives over the same term. 2-3 scenarios in `costs`, each a `name` and 2-5 `parts` (a label and a number); set `unit` ({prefix, suffix, label}) once for every figure. The last scenario is the one argued for unless one says `highlight: true`; the first other one is the reference.

**Required fields:** `headline`, `costs`  
**Optional fields:** `unit`, `words`, `kicker`, `source`, `variant`  
**Content limits:** costs [2, 3], parts [2, 5], name_words 4, part_words 5

**Layouts (2):** `stacks`, `bars`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `bars`: A horizontal stacked bar per scenario on one scale, the parts coloured by a shared legend; the cheaper bar of the pair carries a dashed ghost out to the dearer total and the saving is called out on a lit card at the right. Dealt when the scenarios share their part labels (five at most).

**Motion.** The plate settles; each column builds from the floor part by part with its labels; the total lands on top; then the gap to the reference rises as a dashed step beside the cheaper column and is named.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: tco
headline: Over three years, the platform costs *a third less*
kicker: Total cost of ownership
unit:
  prefix: $
  suffix: k
  label: Three-year cost, USD thousands
costs:
- name: Today
  parts:
  - label: MPLS circuits
    value: 1200
  - label: Firewall appliances
    value: 600
  - label: VPN and remote access
    value: 300
  - label: Operations staff
    value: 900
- name: Refresh in place
  parts:
  - label: MPLS circuits
    value: 1100
  - label: Firewall appliances
    value: 800
  - label: VPN and remote access
    value: 300
  - label: Operations staff
    value: 800
- name: With Cato
  parts:
  - label: Internet circuits
    value: 500
  - label: Cato service
    value: 900
  - label: Operations staff
    value: 500
source: where this comes from, with a locator (p.4, slide 7)
```

## `bom`

![bom](../templates/archetypes/bom.png)

**Purpose.** List what is in the order: each item with its quantity and a short note, and the total at the foot.

**Use when.** A proposal, quote or technical readout that shows what the customer is buying (sockets, licences, services) line by line. 3-10 `lines`, each an `item`, an optional `qty` and an optional `note`; an optional `total` (a figure, or {label, value}). Lines without a quantity show as included.

**Required fields:** `headline`, `lines`  
**Optional fields:** `total`, `words`, `kicker`, `source`, `variant`  
**Content limits:** lines [3, 10], item_words 6, note_words 10, qty_chars 12

**Layouts (2):** `receipt`, `shelf`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `shelf`: The items as tiles standing on shelves, each with its quantity on a badge pinned to its corner; the total takes the last place on the last shelf, lit. Dealt when every line has a quantity.

**Motion.** The receipt settles; the lines print one after another, each leader running out to its quantity; the double rule draws and the total lands.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: bom
headline: Everything the rollout needs, *in one order*
kicker: Bill of materials
lines:
- item: Cato Socket X1600
  qty: 40
  note: Branch sites, high availability pairs
- item: Cato Socket X1700
  qty: 4
  note: Data centres and regional hubs
- item: SASE users
  qty: 2,000
  note: Remote access and secure web
- item: Threat prevention
  qty: All sites
  note: IPS, anti-malware and DNS security
- item: Professional services
  note: Design, migration and handover
total:
  label: Annual total
  value: $480,000
source: where this comes from, with a locator (p.4, slide 7)
```

## `commitments`

![commitments](../templates/archetypes/commitments.png)

**Purpose.** State what is promised in numbers: each commitment a figure and what it means, and what happens if it is missed.

**Use when.** A proposal, contract summary or executive readout that sets out service levels or guarantees. 2-5 `commitments`, each a `metric` ("99.999%", "4h"), a `title` and an optional `text`; add `if_missed` to say the remedy, and `highlight: true` on the one to light.

**Required fields:** `headline`, `commitments`  
**Optional fields:** `words`, `kicker`, `source`, `variant`  
**Content limits:** commitments [2, 5], metric_chars 8, title_words 6, text_words 12, if_missed_words 10

**Layouts (2):** `seals`, `rows`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `rows`: A ledger of commitments: the number large at the left, the promise beside it, and what happens if it is missed on a panel down the right, one line per row. Dealt when every commitment says what happens if it is missed.

**Motion.** The charter plate settles; the seals press onto its edge one by one, each Ring turning in; the promises fade up under them.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: commitments
headline: Every service level has *a remedy behind it*
kicker: Service levels
commitments:
- metric: 99.999%
  title: Backbone uptime
  text: Measured every month
  if_missed: Ten percent credit
- metric: 15 min
  title: Critical response
  highlight: true
  text: An engineer on the line
  if_missed: Escalation
- metric: 4h
  title: Hardware on site
  text: Weekends included
  if_missed: Hourly credit
- metric: 30 days
  title: Policy review
  text: With your team
  if_missed: Free review
- metric: 1 year
  title: Log retention
  text: Searchable online
  if_missed: Gap restored
source: where this comes from, with a locator (p.4, slide 7)
```

## `stakeholders`

![stakeholders](../templates/archetypes/stakeholders.png)

**Purpose.** Show who has a say in a decision, how much, and whether they are for it or against it.

**Use when.** An account plan, deal review or proposal that maps the people around a decision: 3-8 people, each with a stance (champion, supporter, neutral, sceptic) and an influence from 1 to 3.

**Required fields:** `headline`, `stakeholders`  
**Optional fields:** `decision`, `labels`, `kicker`, `source`, `variant`  
**Content limits:** stakeholders [3, 8], influence [1, 3], name_words 4, role_words 6, decision_words 12

**Layouts (2):** `map`, `rings`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `rings`: The decision on a lit panel at the foot of the slide and the people on concentric arcs around it, the most influential on the arc closest to it, each tag centred on its arc; sceptics sit to the left, champions to the right, and every arc's right end in sight with its influence word under it. For a slide about one decision and who will make it.

**Motion.** The field settles and its axes draw; the people land column by column from the sceptics to the champions, and the most influential champion's halo keeps breathing.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: stakeholders
headline: Our strongest sceptics sit *in finance and security*
kicker: Deal review
decision: Replace the MPLS contract and the branch firewalls with one service by Q3
stakeholders:
- name: Sample Name
  role: Chief Information Officer
  stance: champion
  influence: 3
- name: Alex Sample
  role: Head of Network Engineering
  stance: champion
  influence: 2
- name: Sam Example
  role: Chief Financial Officer
  stance: sceptic
  influence: 3
- name: Jo Placeholder
  role: Chief Information Security Officer
  stance: sceptic
  influence: 3
- name: Kim Sample
  role: Procurement lead
  stance: neutral
  influence: 2
- name: Lee Example
  role: Regional IT manager, EMEA
  stance: supporter
  influence: 1
- name: Robin Sample
  role: Service desk manager
  stance: neutral
  influence: 1
- name: Dana Example
  role: Head of Infrastructure
  stance: supporter
  influence: 2
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {sceptic: "..."}`): sceptic "Sceptic", neutral "Neutral", supporter "Supporter", champion "Champion", top_left "Win them over", top_right "Lean on them", bottom_left "Keep informed", bottom_right "Keep them close", influence "Influence", support "Support", high "High", medium "Medium", low "Low", decision "The decision", name "Who", closer "Closer to the decision, more influence".

## `customer_journey`

![customer_journey](../templates/archetypes/customer_journey.png)

**Purpose.** What a customer goes through stage by stage, how each stage feels to them and what we fix where it hurts: a mood line rising and falling across the stages.

**Use when.** Showing a customer's or user's experience as stages with their highs and lows (onboarding, a support case, buying, the first ninety days), and where we step in.

**Required fields:** `headline`, `journey`  
**Optional fields:** `labels`, `kicker`, `source`, `variant`  
**Content limits:** journey [3, 6], stage_words 3, doing_words 10, fix_words 10, feeling [-2, 2]

**Layouts (2):** `curve`, `stages`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `stages`: A card per stage, numbered, with what the person does there and a small mood meter at its foot (five marks from Frustrated to Delighted, theirs lit and named); what we fix runs along a lit strip at the foot, each fix tagged with its stage's number. For a slide where the stages carry more words than the mood line can.

**Motion.** The stages read in left to right; the mood line draws through them and each stage's dot lands as the line reaches it; the fixes drop in under the low points and a light keeps running the line.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: customer_journey
headline: Both painful stages have a *fix we can name*
kicker: Service review
journey:
- stage: Discover
  doing: Hears about us from a peer and books a call
  feeling: 1
- stage: Evaluate
  doing: Runs a two week trial on three branch sites
  feeling: 1
  fix: A trial plan with success criteria agreed on day one
- stage: Contract
  doing: Waits six weeks for legal and procurement to agree
  feeling: -2
  fix: Standard terms sent with the quote so legal starts sooner
- stage: Deploy
  doing: Moves forty sites in waves, two regions at a time
  feeling: 0
- stage: Support
  doing: Explains the network again to each new engineer
  feeling: -1
  fix: A named engineer who knows the sites and owns cases
- stage: Renew
  doing: Reviews the year and plans the next sites with us
  feeling: 2
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {fix: "..."}`): fix "What we fix", name "Who".

## `voices`

![voices](../templates/archetypes/voices.png)

**Purpose.** What people said in their own words: a few short quotes from customers, users or the team, each with who said it, one of them lit.

**Use when.** Letting customers, users, analysts or the team speak for a point: interview findings, pilot feedback, what the help desk heard after the change.

**Required fields:** `headline`, `voices`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** voices [2, 6], quote_words 18, name_words 4, role_words 6

**Layouts (2):** `wall`, `strip`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `strip`: A row of speech cards of one height standing on a lit line, each tail pointing down to its speaker's name under the line; the highlighted voice (or the first) lit. For a few short quotes heard side by side.

**Motion.** The lit quote lands first, then the others settle into the wall around it, column by column.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: voices
headline: People at every site said *the same thing*
kicker: Interview findings
voices:
- quote: The change window used to be a whole weekend. This time it took ninety minutes on a Tuesday.
  name: Sample Name
  role: Network operations manager, EMEA
- quote: I stopped carrying a second laptop for the plant floor.
  name: Alex Sample
  role: Plant IT lead
- quote: Our auditors asked for the access logs and we sent them the same afternoon.
  name: Sam Example
  role: Head of Information Security
  highlight: true
- quote: Calls to the help desk about slow apps have mostly stopped.
  name: Kim Sample
  role: Service desk lead
- quote: New sites now go live in days. We used to plan for a quarter and still slip.
  name: Lee Example
  role: Regional IT manager, APAC
- quote: One policy for the office and the road means one place to look when something breaks.
  name: Robin Sample
  role: Security engineer
source: where this comes from, with a locator (p.4, slide 7)
```

## `contacts`

![contacts](../templates/archetypes/contacts.png)

**Purpose.** Whom to call: the people on our side (or theirs) with their role, what to ask each of them about and how to reach them.

**Use when.** Closing a proposal or a kickoff with the team the customer will deal with, an escalation path, or the named contacts for a project.

**Required fields:** `headline`, `contacts`  
**Optional fields:** `labels`, `kicker`, `source`, `variant`  
**Content limits:** contacts [1, 6], name_words 4, role_words 6, for_words 10

**Layouts (2):** `cards`, `list`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `list`: A directory: a row per person with a small Ring monogram, name and role at the left, what to ask them about in the middle and how to reach them ranged right; the primary contact's row lit. For a longer team or an escalation path where the cards would crowd.

**Motion.** The cards rise left to right, each monogram drawing in before its name; the lit card's Ring keeps a slow halo.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: contacts
headline: Every question has a name, from *design to support*
kicker: Project contacts
contacts:
- name: Sample Name
  role: Customer success manager, EMEA
  for: The project plan, the dates and anything that needs escalating
  email: sample.name@example.com
  phone: +1 555 0100
  primary: true
- name: Alex Sample
  role: Senior sales engineer
  for: Network design, the site survey and sizing for new sites
  email: alex.sample@example.com
  phone: +1 555 0101
- name: Sam Example
  role: Professional services lead
  for: Cutover windows, runbooks and the order of site moves
  email: sam.example@example.com
  phone: +1 555 0102
- name: Jo Placeholder
  role: Account executive
  for: Licences, orders, renewals and the commercial terms
  email: jo.placeholder@example.com
  phone: +1 555 0103
- name: Kim Sample
  role: Support engineering manager
  for: Open cases, outages and how a ticket is handled
  email: kim.sample@example.com
  phone: +1 555 0104
- name: Lee Example
  role: Security architect
  for: Policy design, threat prevention and the audit evidence
  email: lee.example@example.com
  phone: +1 555 0105
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {for: "..."}`): for "Ask about", email "Email", phone "Phone", name "Who", contact "How to reach them".

## `criteria`

![criteria](../templates/archetypes/criteria.png)

**Purpose.** Show where each requirement or success criterion stands: met, partly met, open or not applicable.

**Use when.** An RFP compliance summary, the acceptance criteria of a pilot, or the exit gates of a phase. 3-10 criteria of a short line each, every one with a state and an optional note of a few words. When the slide lists only some of a larger set (the five exceptions of 46 requirements), give `total: 46`: every count then reads against it ("41 of 46"), and the requirements not listed count as met, so list every one that is not. `tally: false` hides every count in every layout, `total` with them.

**Required fields:** `headline`, `criteria`  
**Optional fields:** `kicker`, `total`, `tally`, `labels`, `source`, `variant`  
**Content limits:** criteria [3, 10], text_words 8, note_words 6, states ['met', 'partial', 'open', 'na']

**Layouts (3):** `ticks`, `bar`, `gates`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `bar`: The tally is the hero: "8 of 10" set very large, one long bar under it cut into a segment per criterion that applies with each state's mark beneath, and only the criteria not yet met written out on cards with their notes. One that does not apply has a card but no segment, and the legend says it apart from the counts. For a compliance or acceptance summary that is mostly met, where the count is the message. With a `total` ("41 of 46"), the met ones not listed lead the bar as one lit run as wide as their share.
- `gates`: The criteria grouped by state into columns, each under a plate whose count is set large; the met plate is the lit one. For "where do we stand" at a glance, when at least two states are present. With a `total` the counts read against it and the met column ends on a line for the ones not listed; `tally: false` drops the counts.

**Motion.** The sheet rises and its lines arrive in reading order, each state mark landing with its line; then the tally's lit arc sweeps round to the share met and the count lands inside it.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: criteria
headline: Eight of ten requirements are *met on day one*
kicker: Compliance summary
labels:
  met: Compliant
  partial: Partial
  open: Roadmap
criteria:
- text: Every branch reaches its PoP over two links
  state: met
  note: Fibre plus 5G at small stores
- text: One policy for users, sites and workloads
  state: met
  note: Written once in the console
- text: Threat prevention on all traffic, east to west
  state: met
- text: Remote users reach private apps, no VPN
  state: met
  note: Client or clientless, by group
- text: Data controls for the six named SaaS apps
  state: partial
  note: Four at go-live, two later
- text: Change windows cut to one a quarter
  state: met
- text: Security events kept searchable for a year
  state: met
  note: Exported nightly to your store
- text: A named engineer for the first ninety days
  state: met
- text: Local breakout in two regulated countries
  state: open
  note: Waiting on a legal decision
- text: Monthly report on blocked threats by site
  state: met
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {met: "..."}`): met "Met", partial "Partly", open "Open", na "N/A", unlisted "The other {n}, met in full".

## `scope`

![scope](../templates/archetypes/scope.png)

**Purpose.** Draw the line around the work: what is in scope, what is left out, and what the plan takes as given.

**Use when.** A proposal, statement of work or pilot plan that has to be clear about its boundaries. 2-7 things in scope, 1-6 out of scope and up to 4 assumptions, each a short line.

**Required fields:** `headline`, `in_scope`, `out_of_scope`  
**Optional fields:** `assumptions`, `kicker`, `source`, `variant`  
**Content limits:** in_scope [2, 7], out_of_scope [1, 6], assumptions [0, 4], item_words 9, assumption_words 8

**Layouts (3):** `fence`, `cut`, `columns`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `cut`: One list of everything on one sheet with a dashed cut line across it: what is in scope above the line, lit, and what is out below it, quiet. What the plan assumes stands in a narrow column at the right margin. For a statement of work read top to bottom, where the line itself is the point.
- `columns`: In scope, out of scope and what we assume as two or three columns under a filled, an open and a dotted Ring; the in-scope column is the lit one. Every list starts at the top on one row pitch. Columns of about equal length only.

**Motion.** The enclosure rises and its boundary lights; what is in scope arrives inside it, what is out arrives on its card beside it, and the assumptions strip follows. Light rests on the boundary.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: scope
headline: The boundaries of the first phase, *agreed before we start*
kicker: Statement of work
in_scope:
- All 64 stores and both offices on one backbone
- Remote access for head office and field sales
- One firewall, web and threat policy for every site
- Data controls for the four SaaS apps named
- Monitoring of every last-mile link, alerts to the desk
- Two training days for network and security teams
- A named engineer for ninety days after cutover
out_of_scope:
- Store Wi-Fi and its access points
- The warehouse scanners and their network
- Moving any application to the cloud
- Replacing the identity provider
- Changes to the payment terminals
- Support for the old proxy after cutover
assumptions:
- A second circuit installed at every store
- A two-hour window per store on weeknights
- The identity provider reachable from the console
- Store managers told a week ahead
source: where this comes from, with a locator (p.4, slide 7)
```

## `risks`

![risks](../templates/archetypes/risks.png)

**Purpose.** Name the risks, how likely and how costly each is, and what holds it down.

**Use when.** A proposal, plan or review that has to show its risks were thought about. 3-6 risks, each with a likelihood and an impact of low, medium or high, and an optional mitigation and owner.

**Required fields:** `headline`, `risks`  
**Optional fields:** `kicker`, `note`, `source`, `variant`  
**Content limits:** risks [3, 6], title_words 8, mitigation_words 14, owner_words 3, note_words 22, levels ['low', 'medium', 'high']

**Layouts (3):** `register`, `cards`, `heat`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `cards`: A card per risk. Each carries two small three-step meters, likelihood and impact, rising like a signal and named by level, then the risk, the mitigation in the body and the owner on the foot. For three to six risks whose mitigations are worth reading in full.
- `heat`: A 3 by 3 grid of likelihood against impact with a numbered marker for each risk in its cell, and a numbered legend beside it giving each risk's mitigation, severity and owner. For a risk slide where the pattern matters.

**Motion.** Rows rise one by one; each severity mark lands as its row does, and the level meters light step by step.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: risks
headline: Six risks to the programme, and who holds each one
kicker: Risk register
risks:
- title: Second circuits are late at rural stores
  likelihood: high
  impact: high
  mitigation: Stores go live on 5G and move to fibre when it lands
  owner: Network team
- title: A legacy firewall rule hides an app dependency
  likelihood: medium
  impact: high
  mitigation: Two weeks of traffic review before each wave, signed by app owners
  owner: Cato engineer
- title: Remote users ignore the new client prompt
  likelihood: medium
  impact: medium
  mitigation: The client is pushed by device management, with no user step
  owner: Desktop team
- title: The holiday change freeze moves wave four
  likelihood: high
  impact: low
  mitigation: No waves planned from mid-December to the new year
  owner: Programme lead
- title: Auditors ask for logs held in-country
  likelihood: low
  impact: medium
  mitigation: A nightly export lands in your own storage in each region
  owner: Security team
- title: Key staff are pulled onto the ERP upgrade
  likelihood: medium
  impact: medium
note: Scores are reviewed at every steering meeting, and anything rated high is reported the same week.
source: where this comes from, with a locator (p.4, slide 7)
```

## `raci`

![raci](../templates/archetypes/raci.png)

**Purpose.** Say who does what: for each task, who is responsible, who is accountable, who is consulted and who is told.

**Use when.** A proposal or delivery plan that has to agree roles between the customer, Cato and a partner. 2-6 roles across and 3-8 tasks down, each cell R, A, C or I (or empty).

**Required fields:** `headline`, `roles`, `tasks`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** roles [2, 6], tasks [3, 8], role_words 3, task_words 8, letters ['R', 'A', 'C', 'I']

**Layouts (2):** `grid`, `roles`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `roles`: A column per role, headed by a Ring monogram: first the tasks the role does or answers for, each with its R or A chip, then under a rule and quieter the tasks it is consulted or informed on. For a RACI read role by role, "what is mine", when each role holds a handful of tasks.

**Motion.** The sheet rises and the role names arrive across its top; then each task's row arrives with its chips landing left to right, and the legend follows.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: raci
headline: Roles for the full programme, *agreed at kickoff*
kicker: RACI
roles:
- Customer network team
- Customer security team
- Cato delivery
- Cato support
- Implementation partner
- Regional IT leads
tasks:
- title: Install a second circuit at every store
  roles:
    Customer network team: A
    Implementation partner: R
    Regional IT leads: C
- title: Design the network and the first policy
  roles:
    Customer network team: A
    Customer security team: C
    Cato delivery: R
- title: Review traffic before each wave
  roles:
    Customer security team: A
    Cato delivery: R
    Regional IT leads: I
- title: Fit the sockets and run cutover nights
  roles:
    Customer network team: A
    Implementation partner: R
    Cato support: C
    Regional IT leads: I
- title: Push the client to every laptop
  roles:
    Customer security team: A/R
    Cato delivery: C
- title: Watch the links and raise faults
  roles:
    Cato support: R
    Customer network team: A
    Regional IT leads: I
- title: Train the network and security teams
  roles:
    Cato delivery: R
    Customer network team: A
    Customer security team: C
- title: Sign off each wave
  roles:
    Customer network team: A
    Customer security team: C
    Cato delivery: C
    Implementation partner: I
    Regional IT leads: C
source: where this comes from, with a locator (p.4, slide 7)
```

## `faq`

![faq](../templates/archetypes/faq.png)

**Purpose.** Answer the questions a buyer or a board will ask, one plain answer each.

**Use when.** The objections and clarifications slide of a proposal or RFP response, or a briefing's Q&A. 2-6 questions of a line or two, each with an answer of a few sentences at most.

**Required fields:** `headline`, `questions`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** questions [2, 6], q_words 14, a_words 34

**Layouts (2):** `pairs`, `cards`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `cards`: Question cards in a grid: a large Q in each card's top corner, the question beside it and the answer beneath a short lit rule. For three to six questions that each deserve a card of their own.

**Motion.** The sheet rises, then rows arrive one after another: the rule draws, the Q mark lands and the question appears, then its answer.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: faq
headline: Six questions from the RFP, *answered plainly*
kicker: Clarifications
questions:
- q: How many PoPs will our sites use?
  a: Each site connects to its nearest two. In your regions that means five PoPs in all.
- q: What if a store loses its fibre?
  a: Traffic moves to the 5G link in seconds. The store keeps working and we raise the fault with the carrier for
    you.
- q: Is TLS traffic inspected, and can we leave some sites alone?
  a: Yes, by category. Banking and health sites are left alone by default, and you can add your own exceptions.
- q: Can our auditors get the logs?
  a: Yes. Logs are kept a year and exported nightly to your own storage.
- q: Do remote staff need a VPN?
  a: No. A light client, or a browser for contractors, gives them only the apps they need.
- q: What does the pilot cost?
  a: Nothing for the first sixty days at three sites. You keep the setup if you go ahead.
source: where this comes from, with a locator (p.4, slide 7)
```

## `findings`

![findings](../templates/archetypes/findings.png)

**Purpose.** What a proof of concept, a pilot or an assessment found: each finding with how serious it is, the evidence for it and the action it calls for.

**Use when.** A results readout. 2-5 findings, each with a severity (high, medium, low or info) and, when there is more to say, one line of evidence and one action. `variant: ledger` sets them as rows of one sheet.

**Required fields:** `headline`, `findings`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** findings [2, 5], title_words 6, evidence_words 16, action_words 8

**Layouts (3):** `cards`, `lanes`, `ledger`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `lanes`: The findings sorted into lanes by severity, the worst at the top: each lane headed by its severity mark, how many findings it holds and its word, with its findings as cards along it. For a readout where how the findings spread across the severities is the first thing the room should see.
- `ledger`: The findings as the rows of one sheet, under column heads: severity, finding, evidence, action, each in its own aligned column. Suits findings that all carry the same fields and are read across, like a register.

**Motion.** The cards rise left to right, each severity mark landing in its card; the actions then draw in along the foot of the cards as one beat (their own click in click mode). A high finding's mark keeps breathing.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: findings
headline: Five findings, and the first *cannot wait*
kicker: Assessment results
source: Assessment workshop
findings:
- title: Flat store network
  severity: high
  evidence: Tills and guests share one segment.
  action: Segment now
- title: Unmanaged file sharing
  severity: high
  evidence: Forty uploads a day.
  action: Enforce the policy
- title: Slow SaaS at two sites
  severity: medium
  evidence: Traffic hairpins through head office.
  action: Break out locally
- title: Legacy VPN client
  severity: low
  evidence: Fourteen laptops.
  action: Retire it
- title: Logs kept 30 days
  severity: info
  evidence: Policy asks for ninety.
  action: Extend retention
```

**Words it writes itself** (change any with `labels: {high: "..."}`): high "High", medium "Medium", low "Low", info "Info", severity "Severity", evidence "Evidence", action "Action", finding "Finding".

## `recommendation`

![recommendation](../templates/archetypes/recommendation.png)

**Purpose.** The one thing we advise: the recommendation as a sentence, the reasons for it, what it takes and by when.

**Use when.** The slide a readout builds up to. One sentence of advice, 2-4 reasons, and optionally up to four things it needs and a date. `variant: stamp` centres a short recommendation and seals it with a Ring.

**Required fields:** `headline`, `recommend`, `because`  
**Optional fields:** `needs`, `by`, `kicker`, `source`, `labels`, `variant`  
**Content limits:** recommend_words 24, because [2, 4], because_words 12, needs [0, 4], need_words 5, by_words 4

**Layouts (3):** `brief`, `path`, `stamp`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `path`: The reasons as stepping stones that zigzag from the left toward the recommendation, joined by a path with light running along it into the lit destination plate; what it takes and by when sit under the plate. For advice the room should see being arrived at, one reason after another.
- `stamp`: A short recommendation centred and large on a lit stage, sealed at the right by a Ring that carries "Recommended" and the date; the reasons stand beneath it as a row of short numbered columns. Suits advice that fits in a dozen words and reasons of a few words each.

**Motion.** The lit panel rises with the recommendation on it; the reasons then arrive one by one, each numbered Ring landing before its words; the strip of what it takes wipes in last (on its own click in click mode).

**Example** (every field it shows is one the kind reads):

```yaml
archetype: recommendation
headline: Start in spring, while the contracts allow it
kicker: Our advice
source: Pilot report
recommend: Replace the branch firewalls and the VPN with one Cato service, one region at a time.
because:
- Nine pilot sites, no outages
- Three renewals due this year
- One policy replaces four
- The team knows the console
needs:
- April budget approval
- A project lead
- May carrier notice
- Two part-time engineers
by: end of Q3
```

**Words it writes itself** (change any with `labels: {recommend: "..."}`): recommend "We recommend", because "Because", needs "What it takes", by "By", recommended "Recommended".

## `swot`

![swot](../templates/archetypes/swot.png)

**Purpose.** Strengths, weaknesses, opportunities and threats as four fields: what is ours and what is outside us, what helps and what harms.

**Use when.** An assessment's summary view, or the case for change. 1-4 short items in each of the four lists. `variant: bands` sets them as four rows instead of a grid.

**Required fields:** `headline`, `strengths`, `weaknesses`, `opportunities`, `threats`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** strengths [1, 4], weaknesses [1, 4], opportunities [1, 4], threats [1, 4], item_words 6, item_chars 40

**Layouts (3):** `cross`, `wheel`, `bands`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `wheel`: A wheel of four quarter arcs round a central Ring, each quarter carrying its letter large, with its items listed outside the wheel beside it: what helps lit at the left, what harms quiet at the right. For a SWOT that should read as one picture before it reads as four lists.
- `bands`: Four bands across the slide, one for each list: the letter large at the left with its word, the items in a row to the right, on one column grid down all four bands. Suits lists read one after another, top to bottom, with items short enough to share a row.

**Motion.** The axis words fade in and the centre mark lands; the four fields then rise in reading order, each letter arriving before its items. The centre mark keeps breathing.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: swot
headline: More going for the programme than against it
kicker: Assessment
source: Workshop notes
strengths:
- Experienced team
- Budget approved
- Clean address plan
- Board sponsor
weaknesses:
- Five policy consoles
- Slow change process
- Ageing firewalls
- No inline DLP
opportunities:
- Contracts ending
- Store refresh planned
- Cloud move started
- Two new regions
threats:
- End of support
- Skills hard to hire
- Another acquisition
- Stricter audits
```

**Words it writes itself** (change any with `labels: {strengths: "..."}`): strengths "Strengths", weaknesses "Weaknesses", opportunities "Opportunities", threats "Threats", internal "Internal", external "External", helpful "Helpful", harmful "Harmful".

## `gap`

![gap](../templates/archetypes/gap.png)

**Purpose.** Where each dimension stands today against where it should be, on one scale of 0 to 5.

**Use when.** A maturity or capability assessment: 2-6 dimensions, each with a score for now and a target. `scale` names the ends of the scale or every step.

**Required fields:** `headline`, `gaps`  
**Optional fields:** `scale`, `kicker`, `source`, `labels`, `variant`  
**Content limits:** gaps [2, 6], now [0, 5], target [0, 5], label_words 4, note_words 8, scale [0, 6], scale_words 2

**Layouts (2):** `tracks`, `ladder`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `ladder`: A small staircase of five steps for each dimension: a marker on the step it stands on today, a flag planted on the target step and the steps still to climb lit between them. Suits two to four dimensions scored in whole steps, where the climb ahead is the message.

**Motion.** The scale and its guides draw in; each row then arrives top to bottom: the dot for today lands, the lit stretch runs from it to the target and the Ring closes it. Light keeps running from now to target.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: gap
headline: The gap is widest where the appliances are oldest
kicker: Assessment results
source: Assessment workshop, sample data
scale:
- Ad hoc
- Repeatable
- Defined
- Managed
- Optimised
gaps:
- label: Site connectivity
  now: 3
  target: 4
  note: MPLS and broadband mixed
- label: Remote access
  now: 1
  target: 4
  note: One VPN concentrator
- label: Threat prevention
  now: 2
  target: 4
  note: Signatures updated by hand
- label: Data protection
  now: 1
  target: 3
  note: No inline DLP today
- label: Visibility
  now: 2
  target: 5
  note: Logs in three places
- label: Operations
  now: 3
  target: 3
  note: Change windows work well
```

**Words it writes itself** (change any with `labels: {now: "..."}`): now "Now", target "Target".

## `kpi`

![kpi](../templates/archetypes/kpi.png)

**Purpose.** Show a handful of measures against their targets: each value, which way it is heading and whether that is good.

**Use when.** A quarterly or account review that opens on the numbers. 2-6 KPIs, each a display value with an optional target, trend and recent history. `good: true` or `false` on a KPI says whether it is where it should be, and its word depends on the period. A closed period (`period: closed`, a quarter that has ended; the default in review and readout decks) reads "Target met" or "Target missed": set `good` by whether the figure met its target. An open period (`period: open`, the default in every other deck type) reads "On track" or "Off track". A KPI's own `status:` (up to three words) replaces its word; `labels:` renames any of them (good, bad, met, missed, target, up, down, flat), and `words:` still works for the same.

**Required fields:** `headline`, `kpis`  
**Optional fields:** `kicker`, `source`, `period`, `labels`, `words`, `variant`  
**Content limits:** kpis [2, 6], label_words 4, value_chars 8, target_chars 8, note_words 8, status_words 3, spark [4, 12], period ['closed', 'open']

**Layouts (3):** `tiles`, `strip`, `bullets`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `strip`: Every measure on one wide band across the slide, parted by hairlines, with no cards: each value set very large, its label under it, a trend chevron and its word under that and the target in small type. For a scorecard of two to six numbers that reads as one line.
- `bullets`: Rows of bullet graphs on one plate: the label at the left, a track filled to the share of the target reached with a tick where the target stands, the value at the right with its trend mark and target. For KPIs that are progress toward a number; every KPI needs `progress` (0 to 100).

**Motion.** Tiles rise in reading order and each value lands with its tile; the sparklines then draw left to right and their last points light and keep breathing.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: kpi
headline: The six measures the steering group reviews, with this quarter's targets beside them
kicker: Quarterly scorecard
kpis:
- label: Sites on the platform
  value: '41'
  target: '45'
  trend: up
  good: true
  spark:
  - 18
  - 20
  - 22
  - 24
  - 26
  - 29
  - 31
  - 33
  - 35
  - 38
  - 40
  - 41
  note: Four sites wait on new circuits.
- label: Remote users enrolled
  value: 2,860
  target: 3,000
  trend: up
  good: true
  spark:
  - 900
  - 1200
  - 1450
  - 1700
  - 1980
  - 2150
  - 2300
  - 2480
  - 2600
  - 2710
  - 2800
  - 2860
  note: The last two teams enrol in October.
- label: Service uptime
  value: 99.95%
  target: 99.9%
  trend: flat
  good: true
  spark:
  - 99.93
  - 99.96
  - 99.94
  - 99.95
  - 99.96
  - 99.95
  - 99.97
  - 99.94
  - 99.95
  - 99.96
  - 99.95
  - 99.95
  note: One planned window, no outages.
- label: Open support tickets
  value: '12'
  target: '10'
  trend: down
  good: true
  spark:
  - 44
  - 40
  - 37
  - 31
  - 29
  - 27
  - 22
  - 21
  - 19
  - 15
  - 14
  - 12
  note: Most are requests for policy changes.
- label: Days to add a site
  value: '6'
  target: '3'
  trend: up
  good: false
  spark:
  - 3
  - 3
  - 3
  - 4
  - 4
  - 4
  - 5
  - 4
  - 5
  - 5
  - 6
  - 6
  note: Circuit lead times grew in two regions.
- label: Threats blocked a week
  value: 1,340
  target: 1,000
  trend: up
  good: true
  spark:
  - 620
  - 700
  - 760
  - 840
  - 910
  - 980
  - 1040
  - 1100
  - 1180
  - 1250
  - 1300
  - 1340
  note: Phishing links lead the list.
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {good: "..."}`): good "On track", bad "Off track", met "Target met", missed "Target missed", target "Target", up "Rising", down "Falling", flat "Steady".

## `retro`

![retro](../templates/archetypes/retro.png)

**Purpose.** Look back on a quarter, a pilot or a rollout: what went well, what to improve, and what happens next.

**Use when.** A review that has to be honest about both sides and end on actions. 1-5 short notes a group.

**Required fields:** `headline`, `went_well`, `to_improve`  
**Optional fields:** `next`, `labels`, `kicker`, `source`, `variant`  
**Content limits:** went_well [1, 5], to_improve [1, 5], next [0, 5], note_words 10, label_words 3

**Layouts (3):** `columns`, `arrow`, `lanes`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `arrow`: One long arrow across the slide in three stretches: what went well behind it (quiet), what to improve at the present (lit) and what comes next at the arrowhead (drawn, not yet travelled); each stretch's notes hang under it. For a look back that has to end on what happens next.
- `lanes`: The same groups as lanes stacked down the slide: each has its mark and label on a tab at the left and its notes running to the right, side by side. What comes next sits on the lit tab. For a look back with a few short notes a group, read row by row.

**Motion.** The three marks arrive left to right; under each, its notes rise one after another.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: retro
headline: A full year on the platform, looked at honestly by the people who ran it
kicker: Annual review
labels:
  went_well: Worked
  to_improve: Fell short
  next: Next quarter
went_well:
- All 41 sites cut over inside their planned change window
- The help desk took fewer calls than in a normal week
- One policy now covers stores, offices and people at home
- New sites come online in days, where it used to take weeks
- Security and network events arrive on a single screen
to_improve:
- Circuits were ordered after the hardware had shipped
- Store managers heard about each cutover too late
- Two printer models needed rules that nobody had listed
- Runbooks still describe the firewalls we have retired
- Reports for the board are still assembled by hand
next:
- Order every circuit eight weeks before its site
- Brief each region a fortnight before its first cutover
- Add a device survey to the site readiness checklist
- Rewrite the runbooks with the operations team
- Build the board report once and schedule it monthly
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {went_well: "..."}`): went_well "Went well", to_improve "To improve", next "Next".

## `waterfall`

![waterfall](../templates/archetypes/waterfall.png)

**Purpose.** Walk from one total to another through the steps that moved it: what added, what took away, where it landed.

**Use when.** A cost, revenue, headcount or site-count bridge in a review or a business case. A start value and 2-6 signed steps; the end total is worked out.

**Required fields:** `headline`, `start`, `deltas`  
**Optional fields:** `end`, `unit`, `note`, `kicker`, `source`, `variant`  
**Content limits:** deltas [2, 6], label_words 4, note_words 16

**Layouts (3):** `bridge`, `sum`, `ledger`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `sum`: The bridge as arithmetic: the start, each change and the end set as large numerals in one row with plus, minus and equals signs set as type between them, a thin bar under each figure in proportion to it and its name under that. The end stands on the one lit plate. For a bridge the room should be able to add up.
- `ledger`: The bridge lying down, read like a ledger: a row per step, each a bar that steps right or left along one shared scale from where the row above ended, the signed change and the running total at the right. The end total stands on a lit band under the sheet. For bridges whose steps have names worth reading in full.

**Motion.** The start column rises from the baseline; each step then draws from where the last one ended, its value landing above it; the end total rises last and keeps a soft halo.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: waterfall
headline: How the count of connected sites moved over the year, wave by wave
kicker: Sites on the platform
start:
  label: Sites last January
  value: 120
deltas:
- label: Pilot sites added
  value: 9
- label: Wave one cut over
  value: 34
- label: Two acquisitions joined
  value: 22
- label: Stores closed
  value: -14
- label: Held back by circuits
  value: -11
  bad: true
- label: Wave two cut over
  value: 28
end:
  label: Sites this January
unit:
  suffix: sites
note: Eleven sites wait on circuits and move into the first wave of next year.
source: where this comes from, with a locator (p.4, slide 7)
```

## `heatmap`

![heatmap](../templates/archetypes/heatmap.png)

**Purpose.** Show how much of something there is across two dimensions at once, so the pattern reads before any cell does.

**Use when.** Coverage, readiness, adoption or risk by site and by control, by team and by quarter. 2-7 rows by 3-8 columns, each cell a level from 0 to 4.

**Required fields:** `headline`, `across`, `down`  
**Optional fields:** `scale`, `note`, `kicker`, `source`, `variant`  
**Content limits:** across [3, 8], down [2, 7], values [0, 4], scale [2, 5], label_words 3, note_words 14

**Layouts (3):** `grid`, `strips`, `dots`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `strips`: Each row a strip of its own, sorted by its total so the hottest row is on top, with the total as a short bar at the strip's right end. The leader is marked by a lit frame, its name and its total in the lit colour; its cells keep the legend's colours, as every row's do. For a heatmap whose ranking matters as much as its pattern.
- `dots`: The same rows and columns as discs on a light lattice: five sizes, bigger and deeper green meaning more, and an open Ring where there is none. Calmer than tinted cells, and the sizes read without colour. For a pattern shown to a room that should not be shouted at.

**Motion.** Column labels fade in; the rows then fill one after another, each cell arriving left to right; the legend follows.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: heatmap
headline: Seven regions against eight controls, as the steering group scored them in March
kicker: Coverage review
across:
- Firewall
- Web gateway
- Threat prevention
- Remote access
- Data controls
- Cloud apps
- Device posture
- Managed detection
down:
- label: United Kingdom and Ireland
  values:
  - 4
  - 4
  - 4
  - 4
  - 3
  - 3
  - 2
  - 2
- label: Northern Europe
  values:
  - 4
  - 4
  - 4
  - 3
  - 3
  - 2
  - 2
  - 1
- label: Southern Europe
  values:
  - 4
  - 3
  - 3
  - 3
  - 2
  - 2
  - 1
  - 0
- label: North America
  values:
  - 4
  - 4
  - 4
  - 4
  - 4
  - 3
  - 3
  - 2
- label: Latin America
  values:
  - 3
  - 3
  - 2
  - 2
  - 1
  - 1
  - 0
  - 0
- label: Middle East and Africa
  values:
  - 3
  - 2
  - 2
  - 1
  - 1
  - 0
  - 0
  - 0
- label: Asia Pacific
  values:
  - 4
  - 3
  - 3
  - 2
  - 2
  - 1
  - 1
  - 0
scale:
- Not started
- Planned
- In pilot
- Rolling out
- Live
note: Scored by each regional lead against the same checklist.
source: where this comes from, with a locator (p.4, slide 7)
```

## `open_questions`

![open_questions](../templates/archetypes/open_questions.png)

**Purpose.** What the room still has to find out: the questions nobody can answer yet, who is chasing each one and by when.

**Use when.** A workshop, review or proposal that ends with things still open. 2-6 questions of about ten words, with an `owner` and a `by` date where they are known; mark the one that matters most with `lead: true`. Use `faq` instead when the slide holds answers.

**Required fields:** `headline`, `unresolved`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** unresolved [2, 6], question_words 12, owner_words 3

**Layouts (2):** `wall`, `spotlight`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `spotlight`: The question that matters most set very large across the slide, behind a lit marker, with a question mark drawn in light beside it; the others follow as a quiet numbered list under a rule. For a session that has one question it must not leave without.

**Motion.** The cards rise in reading order, each question mark settling into its corner; the lit card for the question that matters most lands last.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: open_questions
headline: '*Five things* stay open as the room leaves'
kicker: Open questions
unresolved:
- question: Do branch firewalls stay until the pilot ends?
  owner: Network team
  by: Week 2
  lead: true
- question: Which users go first?
  owner: HR and IT
  by: Week 1
- question: Who staffs the help desk on cutover night?
- question: Is the old VPN switched off or left idle?
  owner: Security lead
- question: When do we tell the regional teams?
  owner: Comms
  by: Friday
```

**Words it writes itself** (change any with `labels: {owner: "..."}`): owner "Owner", by "By", by_inline "by", no_owner "No owner yet", no_date "No date yet".

## `breakout_groups`

![breakout_groups](../templates/archetypes/breakout_groups.png)

**Purpose.** Who goes where in a workshop and what each group does: the groups, their tasks, the people in them and the room each one uses.

**Use when.** A workshop or training day that splits the room. 2-6 groups, each with a short `name` and a `task` of about twelve words, and `people` (a short string) and a `room` where they are known.

**Required fields:** `headline`, `breakouts`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** breakouts [2, 6], name_words 3, task_words 14, people_words 6

**Layouts (2):** `tables`, `cards`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `cards`: One card per group under a tab carrying its number and name, the task large in headline type and the people and the room on the card's foot. For two, three, four or six groups whose tasks are the point.

**Motion.** The tables arrive one by one in reading order, each Ring drawing round, its seats filling, then its task beside it.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: breakout_groups
headline: Each table owns *one piece* of the plan
kicker: Breakout groups
breakouts:
- name: Sites
  task: Agree the first wave of branches
  people: Ana, Joe
  room: Hall A
- name: Users
  task: Pick the pilot group
  people: HR and IT
  room: Hall A
- name: Policy
  task: Draft the first ten rules
  people: Sam, Priya
- name: Support
  task: Plan cutover night
  room: Hall B
- name: Budget
  task: Map the contract renewals
  people: Lee
  room: Hall C
```

**Words it writes itself** (change any with `labels: {room: "..."}`): room "Room", no_room "No room yet", people "Who", no_people "Open to all".

## `parking_lot`

![parking_lot](../templates/archetypes/parking_lot.png)

**Purpose.** What the room parked: the points raised that are worth keeping but not for today, who raised each one and what happens to it next.

**Use when.** A workshop, review or readout that set things aside. 2-9 parked items as short titles, with `raised_by` and a `next` step where they are known. Use `open_questions` when the items are questions with owners and dates.

**Required fields:** `headline`, `parked`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** parked [2, 9], title_words 8, next_words 8, raised_by_words 3

**Layouts (2):** `board`, `list`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `list`: A ledger of the parked items: the item at the left, who raised it in the middle and its next step on one lit plate down the right, a hairline between rows. For up to nine items that each have a next step.

**Motion.** The board settles, then the notes are pinned to it one at a time in reading order, each pin landing last.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: parking_lot
headline: What we set aside *this morning*
kicker: Parking lot
parked:
- title: Branch printers on the old VLAN
  raised_by: Ana
  next: Check with the print vendor
- title: A second PoP for the Asia offices
  raised_by: Network team
  next: Latency test in May
- title: Training for the help desk
  next: Book after the pilot
- title: Who pays for the extra circuits
  raised_by: Finance
- title: Logging to the current SIEM
  raised_by: SecOps
  next: Demo the integration
```

**Words it writes itself** (change any with `labels: {raised_by: "..."}`): raised_by "Raised by", in_room "From the room", next "Next step", no_next "Next step to agree", parked "Parked".

## `pros_cons`

![pros_cons](../templates/archetypes/pros_cons.png)

**Purpose.** The case for and against one choice, point by point, with how much each point weighs and where the room came down.

**Use when.** A decision slide in a proposal, review or workshop. 1-5 `pros` and 1-5 `cons` as short phrases, each with an optional `weight` of 1-3; an optional `subject` (the choice being weighed) and `verdict`.

**Required fields:** `headline`, `pros`, `cons`  
**Optional fields:** `kicker`, `subject`, `verdict`, `source`, `labels`, `variant`  
**Content limits:** pros [1, 5], cons [1, 5], point_words 10, weight [1, 3], verdict_words 16

**Layouts (2):** `split`, `scale`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `scale`: A balance beam on a fulcrum, tipped toward the side whose points weigh more in sum, the pros and cons stacked as chips under its two pans and the verdict under the fulcrum. Level when the two sides weigh the same.

**Motion.** The pros come in down their column, then the cons down theirs; the verdict lands last on its lit band.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: pros_cons
headline: '*The pros* tip the scale'
kicker: Pros and cons
subject: Putting remote users on the platform this quarter
pros:
- text: One client replaces the VPN
  weight: 3
- text: One policy, office or home
  weight: 2
- text: Help desk sees every session
  weight: 1
cons:
- text: Laptops need a new client
  weight: 2
- text: Training before rollout
  weight: 1
verdict: Go ahead, starting with the sales team in May
```

**Words it writes itself** (change any with `labels: {pros: "..."}`): pros "Pros", cons "Cons", verdict "Verdict", weight "Weight".

## `kill_chain`

![kill_chain](../templates/archetypes/kill_chain.png)

**Purpose.** How an attack runs, stage by stage, and where a control breaks the chain.

**Use when.** A security pitch, a threat briefing or an incident review that shows the attacker's steps in order. 3-7 stages; each a `stage`, optionally `what` the attacker does there and `stopped_by` naming the control that breaks the chain at that stage. `variant: lanes` sets the defence's answer under every stage.

**Required fields:** `headline`, `attack`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** attack [3, 7], stage_words 4, what_words 14, control_words 5

**Layouts (2):** `chain`, `lanes`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `lanes`: Two lanes: the attacker's moves along the top linked in red, and under each one the defence's answer, joined to it by a link the light climbs. Suits defence in depth, where every stage has its own control.

**Motion.** The plates rise left to right; the attacker's progress then draws in red along the track to the gate, which lands on its own beat (a click in click mode). A comet runs the red track and the gate breathes.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: kill_chain
headline: Seven steps to a data theft, two places it stops
kicker: Threat briefing
source: where this comes from, with a locator (p.4, slide 7)
attack:
- stage: Recon
  what: Staff names gathered.
- stage: Phishing
  what: A payroll email lands.
- stage: Stolen login
  what: A fake portal takes it.
- stage: Remote sign-in
  what: Tried from abroad.
  stopped_by: Remote access policy
- stage: Spread
  what: Shares probed.
- stage: Staging
  what: Files zipped.
  stopped_by: Data loss prevention
- stage: Theft
  what: Archive uploaded.
```

**Words it writes itself** (change any with `labels: {stopped_by: "..."}`): stopped_by "Stopped by", also "Also stopped by", reached "Reached", not_reached "Not reached", what "Application", attacker "Attacker", defence "Defence".

## `policy_rule`

![policy_rule](../templates/archetypes/policy_rule.png)

**Purpose.** One access or security rule, read out as a sentence: who, using what, from where and when, then what happens.

**Use when.** A policy design, a proof of concept or a training deck that explains a single rule. `rule` holds `who`, `what` (the application or traffic), `then` (the action) and optionally `where` and `when`; `examples` (1-3) are short lines of traffic the rule matches. `variant: blocks` sets the parts on a rail that runs into the action.

**Required fields:** `headline`, `rule`  
**Optional fields:** `examples`, `kicker`, `source`, `labels`, `variant`  
**Content limits:** part_words 3, action_words 3, examples [0, 3], example_words 10

**Layouts (2):** `sentence`, `blocks`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `blocks`: The rule's conditions as blocks on a rail that runs into the lit action plate, light travelling the rail as a match would, the traffic it matches listed under it. Suits a rule read as a pipeline of checks.

**Motion.** The sentence builds part by part in reading order; the action lands lit on its own beat (a click in click mode) and breathes; the matching traffic follows.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: policy_rule
headline: Late-night access to production asks for a second factor
kicker: Access policy
source: where this comes from, with a locator (p.4, slide 7)
rule:
  who: Remote engineers
  what: Production SSH
  where: Outside the EU
  when: Out of hours
  then: Ask for MFA
examples:
- An engineer in Lisbon opens SSH to db-07 at 23:40
- A contractor laptop reaches the build server on Sunday
- A jump host session starts from a hotel network
```

**Words it writes itself** (change any with `labels: {who: "..."}`): who "Who", what "Application", then "Action", matches "Matches", where "Where", when "When".

## `incident`

![incident](../templates/archetypes/incident.png)

**Purpose.** How an incident unfolded, entry by entry, and how long it took to detect, contain and recover.

**Use when.** An incident review, a post-mortem or a readout of a proof of concept. 3-8 `entries` in time order, each a `time` (09:40, Day 2 09:40, Tue 09:40, 2026-03-04 09:40 or T+15m), a `title`, optional `text` and an optional `state` (detect, contain or recover) on the entries where the incident changed state. `variant: clock` lays the entries on a time axis with the spans bracketed.

**Required fields:** `headline`, `entries`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** entries [3, 8], title_words 6, text_words 14

**Layouts (2):** `log`, `clock`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `clock`: The entries on a time axis spaced by when they happened, bracketed spans above it for the time to detect, contain and recover, each entry flagged below. Suits an incident where the waiting is the story.

**Motion.** The log writes itself top to bottom, the rail drawing down with it; the time to detect, contain and recover lands on its own beat (a click in click mode). A comet runs the rail.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: incident
headline: Two days from first beacon to a clean network
kicker: Post-mortem
source: where this comes from, with a locator (p.4, slide 7)
entries:
- time: Mon 14:05
  title: Laptop beacons out
  text: One call every ten minutes.
- time: Mon 16:40
  title: Second host infected
- time: Mon 18:15
  title: Beacon pattern found
  state: detect
  text: Threat hunting.
- time: Mon 18:32
  title: Both hosts isolated
  state: contain
- time: Mon 21:00
  title: Domain blocked
- time: Tue 09:30
  title: Hosts reimaged
  text: From clean builds.
- time: Tue 15:00
  title: Passwords rotated
- time: Wed 10:00
  title: Back to normal
  state: recover
```

**Words it writes itself** (change any with `labels: {detect: "..."}`): detect "Detected", contain "Contained", recover "Recovered", to_detect "to detect", to_contain "to contain", to_recover "to recover", u_min "min", u_h "h", u_day "day", u_days "days".

## `site_profile`

![site_profile](../templates/archetypes/site_profile.png)

**Purpose.** One site's facts on a page: what it is, how many people work there, what is installed and how it connects.

**Use when.** A design, rollout or cutover deck that introduces a site before its plan. `profile` holds the site's `name` and optionally its `type`, `users`, `circuits` (a short list), `kit` (a short list of what is installed) and `notes`. `variant: sheet` sets the facts as a data sheet beside a small living diagram of the site.

**Required fields:** `headline`, `profile`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** name_words 5, circuits [0, 4], kit [0, 6], item_words 8, notes_words 30

**Layouts (2):** `card`, `sheet`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `sheet`: The site's facts as a data sheet in two columns beside a small living diagram of how it connects (users, socket, circuits as links of light, PoP). Suits a design deck where the connectivity is the point.

**Motion.** The lit plate lands first with the site's name and its users; the lists beside it follow row by row on their own beat (a click in click mode). The plate breathes.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: site_profile
headline: Head office moves last, with the most to carry
kicker: Rollout plan
source: where this comes from, with a locator (p.4, slide 7)
profile:
  name: Madrid head office
  type: Head office
  users: 640
  circuits:
  - 2 Gbps fibre
  - 500 Mbps cable
  - 4G backup
  - MPLS until cutover
  kit:
  - Cato Socket, HA pair
  - Core switch stack
  - Badge readers on their own VLAN
  - 24 access points
  - Two print servers
  - Door entry system
  notes: Finance and the service desk sit here. Cutover runs on a Saturday night.
```

**Words it writes itself** (change any with `labels: {users: "..."}`): users "Users", installed "Installed", circuits "Circuits", notes "Notes", socket "Socket", pop "Cato PoP", users_unit "users".

## `poll`

![poll](../templates/archetypes/poll.png)

**Purpose.** Show what the room said: the answers to one question, each option's share, the leader lit.

**Use when.** A workshop, session readout or survey result. 2-6 options, each a `label` and a `value` (a count of votes, or a share written with %); optional `question` and `total` (how many answered).

**Required fields:** `headline`, `votes`  
**Optional fields:** `kicker`, `question`, `total`, `unit`, `words`, `source`, `variant`  
**Content limits:** votes [2, 6], label_words 8, question_words 22

**Layouts (2):** `bars`, `dots`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `dots`: One dot per vote, gathered in a cluster under each answer in the order they were offered, so the room's weight shows as mass; the leader's dots are lit. When there are many votes a dot stands for several, and the key under the clusters says how many.

**Motion.** The question lands first; the bars grow from the left in rank order and each share arrives at its tip. A sweep of light keeps crossing the leader's bar.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: poll
headline: Rule reviews worry people more than the *cutover nights*
kicker: Workshop survey
question: Looking at the rollout plan as it stands, which part worries your team the most?
votes:
- label: Reviewing every firewall rule before go-live
  value: 41
- label: Cutover nights at the larger sites
  value: 27
- label: Training the service desk in time
  value: 18
- label: Moving remote users off the old VPN
  value: 14
- label: Agreeing who owns policy changes
  value: 9
- label: Nothing in particular
  value: 3
total: 112
unit: answers
source: where this comes from, with a locator (p.4, slide 7)
```

## `decisions`

![decisions](../templates/archetypes/decisions.png)

**Purpose.** Record what a session decided: each decision in plain words, who owns it and by when.

**Use when.** The end of a workshop, steering meeting or working session. 2-6 decisions, each a `title` with an optional `by` (owner), `when` and a line of `text`; `highlight: true` lights the one that matters most. A decision not agreed yet takes `open: true`: it draws an open Ring with no tick, and any owner or date it lacks as a blank rule to write on. `open: true` on the slide opens every decision: a blank log the room fills in during the session (leave `by` and `when` out; never type underscores).

**Required fields:** `headline`, `decisions`  
**Optional fields:** `open`, `kicker`, `words`, `source`, `variant`  
**Content limits:** decisions [2, 6], title_words 12, text_words 20, by_words 4, when_words 3

**Layouts (2):** `log`, `cards`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `cards`: One card per decision: a ticked Ring beside the decision in headline type, any note under it, and the owner and the date on a strip across the card's foot. For two to six decisions that each have an owner or a date; a highlighted decision is the one lit card.

**Motion.** Rows land one after another; each Ring's tick draws as its row arrives, as if the decision were being signed off. An open decision's blank rules draw in where the tick would.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: decisions
headline: What we agreed today, and *who owns it*
kicker: Decision log
decisions:
- title: Nine sites move in the first wave
  by: Network team
  when: Week 2
- title: One policy for users and sites from day one
  by: IT security
  when: Week 2
  highlight: true
- title: The old firewalls stay on standby for a month
  by: Operations
  when: Week 6
- title: The service desk gets a runbook before go-live
  by: Service desk
  when: Week 4
```

**Words it writes itself** (change any with `words: {decision: "..."}`): decision "Decision", note "Note", owner "Owner", when "When", unassigned "Unassigned", no_date "No date".

## `takeaways`

![takeaways](../templates/archetypes/takeaways.png)

**Purpose.** Leave the room with the two to four things to remember, each big enough to read from the back.

**Use when.** The close of a talk, a workshop or a training module: 2-4 takeaways, each a short `title` with an optional line of `text`. The first is lit, or the one with `highlight: true`.

**Required fields:** `headline`, `takeaways`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** takeaways [2, 4], title_words 10, text_words 28

**Layouts (2):** `cards`, `bands`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `bands`: Full-width bands stacked down the slide, one per takeaway, each led by a very large numeral with the point and its note beside it. The first band, or the highlighted one, is lit.

**Motion.** The cards rise in reading order; the lit card arrives last on its own beat.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: takeaways
headline: What to *hold on to* after the workshop
kicker: Before you go
takeaways:
- title: Every retired box is one less patch
  text: Night work drops as sites move.
- title: Remote users get the same rules
  text: Home and office traffic share one set of checks.
- title: Cutover is a weekend per site
  text: The old firewall waits a month as fallback.
  highlight: true
- title: Progress is reported monthly
  text: 'One page: sites live, issues open.'
source: where this comes from, with a locator (p.4, slide 7)
```

## `day_in_life`

![day_in_life](../templates/archetypes/day_in_life.png)

**Purpose.** Walk through one person's working day, morning to night, and show where it hurts.

**Use when.** A persona or user-journey moment in a discovery readout, workshop or pitch: 3-7 moments in time order, each a `time` and a `title` with an optional line of `text`; `pain: true` marks the moments that hurt.

**Required fields:** `headline`, `moments`  
**Optional fields:** `kicker`, `words`, `source`, `variant`  
**Content limits:** moments [3, 7], title_words 8, text_words 16

**Layouts (2):** `strip`, `dial`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `dial`: The moments on an arc of the day's own hours at the left (morning at lower left, over the top, evening at lower right), each a numbered marker at its true time, with the list keyed by number at the right. The dial's centre counts the moments that hurt; those sit in an open red Ring.

**Motion.** The day draws across the slide, then each moment lands in time order on its stem; the painful ones keep a slow red halo and the sun keeps travelling its arc.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: day_in_life
headline: Most of the friction lands *before lunch*
kicker: Field engineer
moments:
- time: 06:45
  title: Checks overnight alerts
  text: Three tools.
  pain: true
- time: 08:00
  title: Drives to site
  text: Phone tethered.
- time: 09:30
  title: Asset system unreachable
  text: Link down.
  pain: true
- time: '11:00'
  title: Waits on a rule change
  text: Two days.
  pain: true
- time: '13:30'
  title: Logs the repair
  text: From a tablet.
- time: '16:00'
  title: Uploads site photos
  text: Scanned in transit.
- time: '21:30'
  title: Night desk calls
  text: Signs in from home.
words:
  pain: Friction
  pain_one: point of friction
  pains: points of friction
source: where this comes from, with a locator (p.4, slide 7)
```

## `pyramid`

![pyramid](../templates/archetypes/pyramid.png)

**Purpose.** Show what rests on what: a few tiers that narrow from a broad base to the one thing at the top.

**Use when.** A hierarchy of needs, priorities or capabilities where each layer depends on the one beneath it. 3-5 tiers, apex first; one may be lit.

**Required fields:** `headline`, `tiers`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** tiers [3, 5], title_words 5, text_words 16

**Layouts (2):** `tiers`, `steps`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `steps`: A stepped ziggurat seen from the side, each tier a slab with its words on it, widest at the base, with light climbing the steps to the summit. For tiers whose words are short enough to sit on the slabs.

**Motion.** The bands arrive from the apex down, each with its leader and words; then light climbs the pyramid's lit edge to the apex and keeps climbing.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: pyramid
headline: What the pilot has to prove, from the ground up
kicker: Pilot scope
tiers:
- title: A case for the board
  text: Costs and risk next to the incumbent.
- title: Users notice nothing
  text: No speed tickets in two weeks.
- title: Policy holds everywhere
  text: One rule set at the office and on the road.
  highlight: true
- title: Sites stay up
  text: Failover tested at two branches.
- title: Traffic reaches a PoP
  text: Every pilot site on a socket.
source: Illustrative example
```

## `iceberg`

![iceberg](../templates/archetypes/iceberg.png)

**Purpose.** Show that what everyone sees is the small part: a few visible things above a waterline, the larger hidden ones under it.

**Use when.** Hidden costs, hidden risk or hidden work: the licence bill everyone knows about and the effort nobody counts. 1-3 things above the surface, 2-5 below.

**Required fields:** `headline`, `above`, `below`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** above [1, 3], below [2, 5], title_words 5, text_words 12

**Layouts (2):** `berg`, `waterline`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `waterline`: No drawn ice: what everyone sees on a slim lit band, a waterline with light running along it, and a deep band beneath holding a card for each thing under the surface. For hidden costs told in words more than in pictures.

**Motion.** The waterline draws across with light running along it; the lit tip rises with what everyone sees, then the mass below is revealed and each hidden thing arrives on its leader, deepest last.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: iceberg
headline: Most of the old network's cost *never shows up on an invoice*
kicker: Hidden effort
above:
- title: Licences
  text: Firewalls, proxies and VPN seats.
- title: Circuits
  text: MPLS links to every branch.
- title: Appliances
  text: Racked at forty sites.
below:
- title: Change requests
  text: Two weeks to open one port.
- title: Patching
  text: Weekend windows at every site.
- title: Troubleshooting
  text: Four consoles per slow call.
- title: Audits
  text: Logs pulled by hand.
- title: Travel
  text: A site visit for every swap.
source: Illustrative example
```

## `bullseye`

![bullseye](../templates/archetypes/bullseye.png)

**Purpose.** Rank a few things by how close to the centre they sit: what is core, what comes next, what is at the edge.

**Use when.** Priorities, scope or focus: the one thing that matters most and the rings around it. 2-4 rings, centre first.

**Required fields:** `headline`, `rings`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** rings [2, 4], title_words 5, text_words 16

**Layouts (2):** `rings`, `sectors`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `sectors`: A half target rising from the foot of the slide with its centre lit, each ring's words set around the rim on a leader from inside its band and read clockwise. For two to four rings with a few words each.

**Motion.** The lit centre lands first with its words, then each ring grows out around it as its leader and words arrive; the centre keeps breathing and light runs out along its leader.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: bullseye
headline: What we protect first, and what can wait for phase two
kicker: Priorities
rings:
- title: Payment systems
  text: Card data and the apps that touch it.
- title: Customer records
  text: The CRM and the shared drives that copy from it.
- title: Internal tools
  text: Wikis, ticketing and the build pipeline.
- title: Guest access
  text: Wi-Fi for visitors, kept apart from everything else.
source: Illustrative example
```

## `fishbone`

![fishbone](../templates/archetypes/fishbone.png)

**Purpose.** Trace an effect back to its causes: the problem at the head, the groups of causes branching off one spine, the specific reasons on each branch.

**Use when.** A root-cause review, a post-incident readout or a workshop that sorts why something happens. One effect and 3-6 causes, each with up to three short sub-causes.

**Required fields:** `headline`, `effect`, `causes`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** causes [3, 6], subs [0, 3], title_words 4, sub_words 6, effect_words 12

**Layouts (2):** `bones`, `branches`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `branches`: The causes as cards in two staggered rows, each on a rib slanting into one spine that runs into a tall lit plate holding the effect. For a root-cause slide whose causes read as short lists rather than a drawing.

**Motion.** The spine draws into the lit effect; then the causes branch off it one by one, above and below in turn, each bone growing out from the spine to its title with its sub-causes after it. Light runs the spine into the effect.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: fishbone
headline: Everything that made the outage last four hours
kicker: Post-incident review
effect: Four hours of lost access at twelve sites
causes:
- title: Change process
  subs:
  - Friday push
  - No review
  - No rollback
- title: Monitoring
  subs:
  - Shared inbox
  - No path checks
- title: Architecture
  subs:
  - One hub
  - No breakout
  - Single ISP
- title: People
  subs:
  - One on call
  - Old runbook
- title: Vendors
  subs:
  - Slow carrier
  - Duplicate tickets
- title: Tooling
  subs:
  - Four consoles
  - Short log retention
  - No packet capture
source: Illustrative example
```

## `status`

![status](../templates/archetypes/status.png)

**Purpose.** Where each workstream of a programme stands: on track, at risk, off track or done, with how far it has come and the one thing to know about it.

**Use when.** A programme or project status update, a steering-committee review, a rollout readout. 3-7 workstreams, each with a state and, when there is more to say, a short note, an owner and progress (0-100). `variant: wells` groups them by state with a count on each group.

**Required fields:** `headline`, `workstreams`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** workstreams [3, 7], name_words 5, note_words 10, owner_words 3

**Layouts (2):** `board`, `wells`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `wells`: The workstreams as tiles sunk into wells by state, trouble first and finished work last, each well headed by its mark, its word and how many it holds: the count reads before any name does. For a review that asks how many are in trouble before it asks which.

**Motion.** The rows rise top to bottom, each state mark landing with its row; then the progress tracks fill as one beat (their own click in click mode). An off-track mark keeps breathing in the risk red.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: status
headline: Where each workstream stands after *week twelve*
kicker: Steering committee
workstreams:
- name: Branch cutover
  state: on_track
  progress: 64
  owner: Network team
  note: Wave 2 booked for March
- name: Remote access
  state: done
  progress: 100
  owner: End-user IT
  note: Old VPN switched off
- name: Data centre links
  state: at_risk
  progress: 40
  owner: Carrier desk
  note: Second circuit is late
- name: Cloud connectors
  state: on_track
  progress: 55
  owner: Cloud team
  note: Two regions live
- name: Policy migration
  state: off_track
  progress: 15
  owner: Security team
  note: Waiting on the rule review
- name: Mobile users
  state: on_track
  progress: 30
  owner: End-user IT
  note: Pilot group signed up
- name: Support handover
  state: at_risk
  progress: 0
  owner: Service desk
  note: Runbooks not started
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {on_track: "..."}`): on_track "On track", at_risk "At risk", off_track "Off track", done "Done", status "Status", workstream "Workstream", owner "Owner", progress "Progress".

## `okrs`

![okrs](../templates/archetypes/okrs.png)

**Purpose.** One objective and the key results that measure it, each with how far it has come: the goal first, then the evidence of progress toward it.

**Use when.** An OKR review, a quarterly plan, a programme's success measures. One objective in a sentence and 2-5 key results, each a short title with, when known, progress (0-100) and a value such as '38 of 60 sites'. `variant: bars` sets the objective as a banner over upright progress bars with a target tick.

**Required fields:** `headline`, `objective`, `key_results`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** key_results [2, 5], objective_words 18, title_words 10, value_words 6

**Layouts (2):** `tree`, `bars`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `bars`: The objective as a lit banner across the top, the key results under it as upright bars filled to their progress, a tick on each at its target. For a quarterly review where the gap to target is the point.

**Motion.** The objective's plate lands first; light runs out along each link to its key result, whose Ring then draws its arc to the figure (the arcs are the build: their own click in click mode). Light keeps running out along the links.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: okrs
headline: Two key results are done and one has not started
kicker: Programme objective
objective: Run the whole estate on one platform with one policy
key_results:
- title: Branch sites on Cato sockets
  progress: 64
  value: 38 of 60
- title: Remote users off the old VPN
  progress: 100
  value: 5,000 users
- title: Firewall rules in one policy
  progress: 45
  value: 900 of 2,000
- title: Data centre circuits retired
  progress: 0
  value: 0 of 4
- title: Security tools consolidated
  progress: 100
  value: 6 down to 1
source: Sample data
```

**Words it writes itself** (change any with `labels: {progress: "..."}`): progress "Progress", objective "Objective", target "Target".

## `waves`

![waves](../templates/archetypes/waves.png)

**Purpose.** A rollout told as waves: which sites or teams went in each wave, when, how many, and which waves are finished, under way and still to come.

**Use when.** A migration or deployment plan in waves, a phased cutover, a rollout readout. 2-6 waves, each with a name and, when known, a date (`when`), a count (24 or '24 sites'), a short list of `items` and a `state` (done, now, next). `variant: stairs` stacks the counts into a running total.

**Required fields:** `headline`, `waves`  
**Optional fields:** `kicker`, `source`, `unit`, `labels`, `variant`  
**Content limits:** waves [2, 6], name_words 4, items 4, item_words 3

**Layouts (2):** `bands`, `stairs`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `stairs`: A cumulative staircase: each wave a step whose height is the running total, the total written on its tread and what the wave added marked on its riser. For a rollout readout where the question is how far along we are.

**Motion.** The bands sweep in from the left one after another, as the waves themselves did (the sweep is the build: its own click in click mode); each wave's items follow it. The wave under way keeps breathing.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: waves
headline: From pilot to every region in six steps
kicker: Rollout waves
unit: sites
waves:
- name: Pilot
  when: Jan
  count: 4
  items:
  - Head office
  - Lab
  state: done
- name: UK
  when: Mar
  count: 18
  items:
  - London
  - Leeds
  state: done
- name: Benelux
  when: May
  count: 12
  items:
  - Utrecht
  - Ghent
  state: now
- name: DACH
  when: Jul
  count: 14
  items:
  - Munich
  - Zurich
  state: next
- name: Nordics
  when: Sep
  count: 9
  items:
  - Oslo
  - Malmo
  state: next
- name: Americas
  when: Nov
  count: 31
  items:
  - Austin
  - Toronto
  state: next
source: Sample data
```

**Words it writes itself** (change any with `labels: {done: "..."}`): done "Done", status "Status", wave_done "Done", now "Now", next "Next".

## `countdown`

![countdown](../templates/archetypes/countdown.png)

**Purpose.** How long is left before a date that matters: the days to go as one large number, the time already used, and the few dated things on the way.

**Use when.** A deadline the room must feel: an end of support, a contract renewal, a cutover weekend, a go-live. Give the deadline, the days left and, when known, `of` (the days in the whole period) and 2-5 `marks` (a label with its `when`, `done: true` once passed). `variant: strip` lays the days out as ticks to the deadline and places each mark by its date: a day and month in `when` (with the date in `deadline`) or `in_days` (days from today, negative once passed).

**Required fields:** `headline`, `deadline`, `days`  
**Optional fields:** `kicker`, `source`, `of`, `marks`, `labels`, `variant`  
**Content limits:** days [0, 9999], marks [2, 5], label_words 8, deadline_words 6

**Layouts (2):** `dial`, `strip`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `strip`: A strip of ticks running to the deadline, the days gone quiet and the days left lit, the dated things flagged along it and the days left written large at its end. For a plan where what happens on the way matters as much as the date.

**Motion.** The Ring's arc draws round to the time already used while the number lands inside it (the build); the deadline and its marks follow. The tip of the arc keeps breathing.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: countdown
headline: Most of the runway is already behind us
kicker: End of support
deadline: Old VPN off on 31 March
days: 38
of: 180
marks:
- when: Nov
  label: Pilot users moved
  done: true
- when: Jan
  label: Head office moved
  done: true
- when: 2 Mar
  label: Contractors move to ZTNA
- when: 7 Mar
  label: Final branch cutover weekend
- when: 28 Mar
  label: Concentrators powered down
source: Sample data
```

**Words it writes itself** (change any with `labels: {done: "..."}`): done "Done", status "Status", total "in all", days "days to go", day "day to go", deadline "Deadline", gone "days gone", of "of", until "until", today "Today".

## `storyboard`

![storyboard](../templates/archetypes/storyboard.png)

**Purpose.** A short story told in pictures: a user's morning, an attack, a site going live, one frame per moment.

**Use when.** A sequence the room should watch happen. 3-6 frames, each a title and a line of text, with an `icon` on every frame or on none (then the frames are numbered). `highlight: true` on one frame lights it. `variant: reel` sets the frames on a strip of film.

**Required fields:** `headline`, `frames`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** frames [3, 6], title_words 5, text_words 14

**Layouts (2):** `frames`, `reel`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `reel`: One strip of film across the slide, sprocket holes along both edges and the frames inside it, the captions beneath. A lit frame is where the projector's light comes to rest. Suits a story of three to six moments read as one continuous take.

**Motion.** The frames cut in one after another in reading order, each caption arriving with its frame; a lit frame's picture keeps a breathing halo.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: storyboard
headline: One phishing link, stopped *on a Tuesday*
kicker: Incident replay
frames:
- title: A link lands in an inbox
  text: A parcel notice, apparently.
  icon: users
- title: Someone clicks it
  text: On a branch laptop.
  icon: mobile-laptop
- title: The PoP reads the page
  text: The domain is two days old.
  icon: threat-prevention
- title: The download is held
  text: Nothing reaches the laptop.
  icon: firewall
- title: The analyst sees one story
  text: Each step in order.
  icon: detection-and-response
  highlight: true
- title: Every site learns it
  text: Blocked everywhere in minutes.
  icon: network
source: where this comes from, with a locator (p.4, slide 7)
```

## `principles`

![principles](../templates/archetypes/principles.png)

**Purpose.** What we hold to: design principles, rules of engagement, what a team believes, each stated as a line worth remembering.

**Use when.** 3-6 principles, each a short statement and, when it needs one, a line of text on what it means in practice. `variant: manifesto` sets them as a typographic page.

**Required fields:** `headline`, `principles`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** principles [3, 6], title_words 10, text_words 20

**Layouts (2):** `tablets`, `manifesto`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `manifesto`: A typographic page: large numerals in a left column, each principle set in headline type with its line of text beside it, hairlines between. Suits principles read as one declaration, top to bottom.

**Motion.** The ledge is drawn, then the tablets rise onto it one after another, each numeral landing before its statement.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: principles
headline: Our *rules of engagement*
kicker: Programme charter
principles:
- title: Start from the user
  text: Every rule names who it protects.
- title: Write policy once
  text: Sites and remote users share it.
- title: See before you block
  text: Monitor for a week first.
- title: Measure the experience
  text: Latency is a security metric too.
- title: Retire what we replace
  text: No appliance outlives its project.
- title: Tell people why
  text: A block page explains itself.
source: where this comes from, with a locator (p.4, slide 7)
```

## `impact_chain`

![impact_chain](../templates/archetypes/impact_chain.png)

**Purpose.** One thing leads to the next: a late circuit, a late store, lost trading days. Each consequence in order, ending in what it costs the business.

**Use when.** A knock-on effect told as a chain of 3-6 consequences, each a short title and, if needed, a line of text; the last is the business outcome. `variant: dominoes` sets them as plates falling into each other.

**Required fields:** `headline`, `chain`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** chain [3, 6], title_words 5, text_words 12

**Layouts (2):** `rings`, `dominoes`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `dominoes`: Plates standing in a row, each leaning on the next, pushed over from the left: every consequence on its own plate in level words, and the business outcome on the last, upright and lit. Suits a chain of cause and effect the room should feel gathering weight.

**Motion.** The Rings come on one after another, each drawn from the last by its link (a click each in click mode); light then runs the chain, over each Ring and along each link, into the last Ring, which glows and breathes.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: impact_chain
headline: What a slow WAN *really costs*
kicker: Knock-on effects
chain:
- title: Traffic hairpins
  text: Cloud apps go via the data centre.
- title: Calls break up
  text: Voice and video lose packets.
- title: People find workarounds
  text: Personal hotspots and shadow IT.
- title: Blind spots grow
  text: Security cannot see that traffic.
- title: An incident slips through
  text: Nobody notices for weeks.
- title: Customers notice
  text: Revenue and trust take the hit.
source: where this comes from, with a locator (p.4, slide 7)
```

## `use_cases`

![use_cases](../templates/archetypes/use_cases.png)

**Purpose.** What people do with it: each use case with who it is for, what happens and what it changed.

**Use when.** 3-6 use cases, each a short title, a line on what happens and, when known, `who` it is for and the `result`. `variant: wheel` sets them round a Ring that names the platform (`center`).

**Required fields:** `headline`, `cases`  
**Optional fields:** `kicker`, `center`, `source`, `variant`  
**Content limits:** cases [3, 6], title_words 5, who_words 3, text_words 14, result_words 6

**Layouts (2):** `cards`, `wheel`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `wheel`: The use cases as segments of one wheel round a central Ring that names the platform, numbered clockwise from 12 o'clock, each labelled outside the wheel on its own side (down the right, then up the left): who, the case, what happens, the result. Suits cases that all run on one platform.

**Motion.** The cards rise left to right; the results then light along their feet as one beat (their own click in click mode).

**Example** (every field it shows is one the kind reads):

```yaml
archetype: use_cases
headline: Six use cases, *one platform*
cases:
- title: Replace MPLS
  who: Retail
  text: Stores on broadband.
  result: 30% cheaper
- title: Retire the VPN
  who: Finance
  text: Private apps from anywhere.
  result: Faster logins
- title: Secure plants
  who: Industry
  text: OT under one policy.
  result: Devices seen
- title: Merge networks
  who: Healthcare
  text: Joined in weeks.
  result: Day one access
- title: Control AI apps
  who: Legal
  text: Prompts checked.
  result: Data stays put
- title: Open in Asia
  who: Logistics
  text: Hubs live in days.
  result: On time
source: where this comes from, with a locator (p.4, slide 7)
```

## `north_star`

![north_star](../templates/archetypes/north_star.png)

**Purpose.** The one goal everything in the plan serves, and the measures that show we are getting there.

**Use when.** A strategy, a programme or a kick-off that should open on its aim. One goal of a sentence and 2-5 measures, each a short title with an optional value (on every measure or none) and a short line. `variant: compass` sets the goal beside a compass rose with the measures as numbered bearings.

**Required fields:** `headline`, `goal`, `measures`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** measures [2, 5], goal_words 16, title_words 5, value_chars 9, text_words 10

**Layouts (2):** `star`, `compass`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `compass`: A compass rose at the left, built from a Ring and four thin points with the north one lit; the goal set beside it in headline type and the measures listed under it as numbered bearings. Suits a goal that reads as a direction, with measures that have a sentence each.

**Motion.** The star lights on the goal's plate, then the measures land left to right and their links draw up into the plate. Light keeps climbing each link and the star breathes.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: north_star
headline: Five numbers say the *plan* works
kicker: Programme goal
goal: Every site, user and cloud app on one network by December
measures:
- title: Sites on the platform
  value: 140 of 140
  text: Counted as circuits close.
- title: Users off the VPN
  value: 6,200
  text: Every laptop runs the client.
- title: Rules in the policy
  value: '310'
  text: Down from four rule sets.
- title: Hours per new site
  value: '4'
  text: Order to first packet.
- title: Access tickets
  value: -40%
  text: Against last year.
source: Programme plan, sample
```

**Words it writes itself** (change any with `labels: {measures: "..."}`): measures "How we will know", 1 "Low".

## `change_impact`

![change_impact](../templates/archetypes/change_impact.png)

**Purpose.** Who a change touches and how much: each group of people, what changes for them and the support they get.

**Use when.** A rollout, a migration or a reorganisation that must show it thought about people. 2-6 groups, each with what changes for them and, on every group or none, a level from 1 (light) to 3 (most affected) and the support offered. `change` names the change itself. `variant: rings` sets the groups on three rings round the change, the most affected closest.

**Required fields:** `headline`, `impacts`  
**Optional fields:** `kicker`, `change`, `source`, `labels`, `variant`  
**Content limits:** impacts [2, 6], who_words 4, what_changes_words 14, support_words 8, change_words 8

**Layouts (2):** `grid`, `rings`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `rings`: The change at the centre and each group as a marker on one of three rings by how much it touches them, the most affected closest, with its words outside the rings. Suits a few groups where the picture of near and far says it.

**Motion.** The rows rise one by one; each level meter fills bar by bar as its row lands.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: change_impact
headline: Six groups feel the rollout, and each gets *its own help*
kicker: Change impact
change: Every user onto the Cato Client by March
impacts:
- who: Remote sales staff
  what_changes: The client replaces the VPN on every laptop.
  level: 3
  support: Drop-in clinics for two weeks
- who: Service desk
  what_changes: New scripts for access tickets, one console.
  level: 3
  support: A runbook and shadowing
- who: Contractors
  what_changes: Two apps only, in the browser, no install.
  level: 2
  support: A one-page guide
- who: Security team
  what_changes: Users and sites share one rule base.
  level: 2
  support: A policy workshop
- who: Office staff
  what_changes: The client starts with the laptop.
  level: 1
  support: A short intranet video
- who: Executives
  what_changes: Their devices move first, as a pilot.
  level: 1
  support: Setup at their desk
source: Rollout plan, sample
```

**Words it writes itself** (change any with `labels: {change: "..."}`): change "The change", who "Who", what "What changes", level "Impact", support "Support", 1 "Low", 2 "Medium", 3 "High", unrated "Not rated".

## `standards`

![standards](../templates/archetypes/standards.png)

**Purpose.** Which frameworks and regulations the design supports, in part or on the roadmap.

**Use when.** A proposal or review where the buyer reports against named standards (ISO 27001, NIS2, PCI DSS). 2-8 frameworks, each with a state: covered (the design supports it), partial or roadmap, and an optional short note. Say what the design supports, never that Cato holds a certificate, and keep a source line that names who confirmed it. `variant: grid` sets them as a matrix with a column per state.

**Required fields:** `headline`, `frameworks`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** frameworks [2, 8], name_chars 14, note_words 9

**Layouts (2):** `badges`, `grid`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `grid`: A matrix with a row per framework and a column per state: the mark sits in the column that applies, the count of each state heads its column and the note runs at the right. Suits a longer list read row by row.

**Motion.** Each badge lands in reading order; its rim fills to its state and the state mark settles on it.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: standards
headline: The design covers most of the *standards you report on*
frameworks:
- name: ISO 27001
  state: covered
  note: Controls mapped in the design pack.
- name: NIS2
  state: covered
  note: Logging and incident reports in scope.
- name: PCI DSS
  state: partial
  note: Card zones need a segment review.
- name: SOC 2
  state: roadmap
  note: Evidence pack planned for next year.
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {covered: "..."}`): covered "Supported", partial "Partly supported", roadmap "On the roadmap", note "Note", framework "Framework".

## `benefits`

![benefits](../templates/archetypes/benefits.png)

**Purpose.** What each audience gains: one benefit per role, in that person's own terms.

**Use when.** A proposal, pitch or launch that must land with several people at once (the CIO, the network team, the board). 2-5 benefits, each with `for` (who gains), a `title` (what they gain) and an optional `text`; a role's Ring holds its icon when the role names one (security, network, finance, users ...), else a monogram; `initials` sets the monogram. `variant: ladder` sets the audiences as rungs rising from the desk to the board.

**Required fields:** `headline`, `benefits`  
**Optional fields:** `kicker`, `source`, `labels`, `variant`  
**Content limits:** benefits [2, 5], for_words 3, title_words 8, text_words 22

**Layouts (2):** `roles`, `ladder`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`). `ladder` is drawn only when a slide asks for it by name.

- `ladder`: The audiences as treads of a stair rising left to right, from the desk to the board, each naming what that person gains; a light climbs the stair. Suits benefits that grow in reach as they go up the organisation.

**Motion.** Column by column: the monogram's Ring turns in, then who it is for, the benefit and its words.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: benefits
headline: Five roles, five *reasons to say yes*
kicker: Who gains
benefits:
- for: CFO
  title: One bill that shrinks
  text: Eleven contracts fold into one.
- for: CIO
  title: Sites live in days
  text: No boxes to ship to a new office.
- for: CISO
  title: One policy everywhere
  text: Users, sites and cloud apps alike.
- for: Network team
  title: Nights back
  text: Changes go out from one console.
- for: Users
  title: Apps that just open
  text: No VPN to start.
source: Discovery notes, sample
```

## `swimlanes`

![swimlanes](../templates/archetypes/swimlanes.png)

**Purpose.** Show who does what at each stage: one lane per team or owner, the work handed from lane to lane.

**Use when.** A process that crosses teams (a change, a cutover, an onboarding): 2-5 stages across and 2-5 owners, each cell a short phrase or empty.

**Required fields:** `headline`, `across`, `lanes`  
**Optional fields:** `highlight`, `kicker`, `source`, `variant`  
**Content limits:** across [2, 5], lanes [2, 5], cell_words 6, name_words 3

**Layouts (2):** `lanes`, `board`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `board`: A grid board: the stages as a band of interlocking chevrons across the top, each owner a lane band under them with the owner on a tab at the left and a card wherever the lane acts; where it does nothing the lane shows through. For a who-does-what matrix that is mostly filled.

**Motion.** The lanes draw in, then the work moves: each card lands in reading order with its link wiping in ahead of it, a stage at a time; light keeps running the hand-offs.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: swimlanes
headline: Moving a branch to Cato, stage by stage and *team by team*
kicker: Site cutover
across:
- Plan
- Order
- Install
- Cut over
- Hand over
highlight: 4
lanes:
- name: Project lead
  cells:
  - Picks the cutover date
  - Books the engineer
  - ''
  - ''
  - Closes the change
- name: Branch IT
  cells:
  - ''
  - Confirms the rack space
  - Racks the socket
  - Moves the users
  - ''
- name: Network team
  cells:
  - Builds the site in the console
  - ''
  - Checks both tunnels
  - Swings the default route
  - ''
- name: Security team
  cells:
  - ''
  - ''
  - ''
  - Watches the first hour
  - Reviews the events
- name: Service desk
  cells:
  - ''
  - ''
  - ''
  - ''
  - Takes the first calls
source: where this comes from, with a locator (p.4, slide 7)
```

## `kanban`

![kanban](../templates/archetypes/kanban.png)

**Purpose.** Show where the work stands: a board of columns (to do, doing, done) with the items in each.

**Use when.** A status update, a rollout tracker or a pilot review: 2-4 columns of 1-5 short items, an optional tag on any item (blocked, pilot, this week).

**Required fields:** `headline`, `board`  
**Optional fields:** `highlight`, `kicker`, `source`, `variant`  
**Content limits:** board [2, 4], cards [1, 5], card_words 6, tag_words 2

**Layouts (2):** `board`, `stacks`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `stacks`: Each column a stack of cards seen from above: the count set large, the top card readable in full and the cards behind it showing their titles on the edges that peek out. For a status at a glance, short titles.

**Motion.** The columns open, then each column's cards rise into its well, a column at a time; the lit column carries the light.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: kanban
headline: Where every workstream of the *migration* stands
kicker: Programme board
highlight: Testing
board:
- title: Not started
  cards:
  - Retire the old VPN
  - Move guest Wi-Fi
  - title: Data centre links
    tag: Q3
- title: Building
  cards:
  - Site policies
  - title: Client rollout plan
    tag: Blocked
  - Log export to the SIEM
  - Admin roles
  - Change templates
- title: Testing
  cards:
  - title: Branch sockets
    tag: Pilot
  - Remote users
  - Failover drills
  - Firewall rules
- title: Done
  cards:
  - Account set up
  - Identity provider linked
  - Pilot sites chosen
  - Support contacts agreed
  - Training booked
source: where this comes from, with a locator (p.4, slide 7)
```

## `day_plan`

![day_plan](../templates/archetypes/day_plan.png)

**Purpose.** Lay out a day with its times: sessions, breaks and hands-on exercises, in order.

**Use when.** A workshop, onsite, training day or event agenda that has times: 3-8 slots, each a time and a title, an optional line of detail, breaks and exercises marked.

**Required fields:** `headline`, `slots`  
**Optional fields:** `end`, `highlight`, `kicker`, `source`, `variant`  
**Content limits:** slots [3, 8], title_words 7, text_words 14

**Layouts (2):** `rows`, `clock`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `clock`: The day on a clock face: each slot an arc at its real time round a dial at the left (breaks thin and quiet, exercises thick and lit), numbered, with the list at the right keyed by number. For a day that fits on one face.

**Motion.** The time rail draws down, then the slots arrive in order beside their times, each one's time bar growing out to its length; light runs down the rail.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: day_plan
headline: A full day with both teams, from *first coffee* to the plan
kicker: Design workshop
highlight: 4
slots:
- time: 08:30
  title: Coffee
  kind: break
- time: 09:00
  title: Where we are today
  text: Sites, users and this year's renewals.
- time: 09:45
  title: One policy for every user
- time: '10:45'
  title: Design the first ten sites
  kind: exercise
  text: Two groups, then we compare.
- time: '12:15'
  title: Lunch
  text: upstairs
  kind: break
- time: '13:00'
  title: Threats and data in one rule base
- time: '14:15'
  title: Plan the cutover weekends
  kind: exercise
- time: '15:30'
  title: What we agree today
end: '16:15'
source: where this comes from, with a locator (p.4, slide 7)
```

## `dependencies`

![dependencies](../templates/archetypes/dependencies.png)

**Purpose.** Show what has to happen before what: pieces of work and the ones each of them waits on.

**Use when.** A plan, a readiness review or a launch with 3-7 pieces of work where order matters: each a short title and the titles it needs, an optional owner and state.

**Required fields:** `headline`, `dependencies`  
**Optional fields:** `kicker`, `source`, `variant`  
**Content limits:** dependencies [3, 7], title_words 4, owner_words 2, state_words 2

**Layouts (2):** `chain`, `web`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `web`: The one piece of work most of the rest waits on, lit at the centre, the others round it on a circle with spokes to the centre and chords between the ones that depend on each other. For a plan with a clear bottleneck.

**Motion.** The work that needs nothing arrives first, then each column after the links that feed it; light runs along the longest chain.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: dependencies
headline: What stands between us and the *first cutover*
kicker: Migration plan
dependencies:
- title: Contract signed
  owner: Procurement
  state: Done
- title: Identity provider linked
  needs:
  - Contract signed
  owner: Security
  state: Done
- title: Sockets shipped
  needs:
  - Contract signed
  owner: Logistics
  state: In progress
- title: Site policies
  needs:
  - Identity provider linked
  owner: Network
  state: In progress
- title: Client rollout
  needs:
  - Identity provider linked
  owner: Desktop team
  state: Blocked
- title: Admin roles
  needs:
  - Identity provider linked
  owner: Security
  state: Done
- title: First cutover
  needs:
  - Site policies
  - Sockets shipped
  - Client rollout
  - Admin roles
  owner: Project lead
  state: Not started
source: where this comes from, with a locator (p.4, slide 7)
```

## `exercise`

![exercise](../templates/archetypes/exercise.png)

**Purpose.** Hand the room a timed task: what to do, how long it takes, how to go about it and what to bring back.

**Use when.** A workshop, training or working session that sets an exercise or a breakout. One task, a time in minutes, up to four steps and the output each group returns. `groups` says who works on it in a few words ("Groups of four", "Same tables, then the whole room"): six words at most.

**Required fields:** `headline`, `task`, `minutes`  
**Optional fields:** `steps`, `output`, `groups`, `kicker`, `source`, `variant`  
**Content limits:** steps [0, 4], minutes [1, 120], task_words 30, step_words 14, output_words 20, groups_words 6

**Layouts (3):** `card`, `worksheet`, `stations`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `worksheet`: A worksheet the room fills in: the task at the top, each step a numbered prompt with an empty ruled answer box beside it, and what to bring back in a lit box at the foot of the sheet. The minutes stand on a badge over the sheet's top right, with the groups under them. For an exercise whose steps each ask for something written down.
- `stations`: The task across the slide with who works on it in a pill under it, then the steps as stations on a lit path that starts at a small timer and ends in the output, lit as the place the work arrives. For an exercise of two to four steps where the order matters and the room should see where it ends.

**Motion.** The timer's arc sweeps in from twelve o'clock as the task appears; a light keeps circling the dial. The steps follow in order, then the strip of what to bring back.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: exercise
headline: Plan the pilot cutover for your own region
kicker: Breakout
task: Agree which three sites go first and what must be true before each one moves.
minutes: 25
groups: Regional teams, then the whole room
steps:
- Choose three sites and say why
- Name the owner for the night
- Write the test that proves it worked
- Note what would stop you
output: A one-page plan per region
source: where this comes from, with a locator (p.4, slide 7)
```

## `quiz`

![quiz](../templates/archetypes/quiz.png)

**Purpose.** Ask the room a question with lettered answers, and show which one is right when you are ready.

**Use when.** A training, enablement or workshop deck checking what the room took in. One question, 2-5 choices; name the `answer` to light it on its own click.

**Required fields:** `headline`, `question`, `choices`  
**Optional fields:** `answer`, `explain`, `kicker`, `source`, `variant`  
**Content limits:** choices [2, 5], question_words 30, choice_words 12, explain_words 30

**Layouts (3):** `tiles`, `versus`, `list`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `versus`: Two choices as two large halves facing each other across a lit seam, the question above them, the word or where the seam crosses the middle. When the spec names the answer, that half lights on its own click, so the room can pick a side first. Only for a question with exactly two choices.
- `list`: The question set very large down the left, the choices as lettered rows stacked at the right. For a question that is a sentence or two; the named answer lights on its own click and its reason appears under the question.

**Motion.** The question first, then the answer tiles one after another. The right answer lights on its own click, with the reason beneath it.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: quiz
headline: One more before the break
kicker: Check yourself
question: The pilot added five sites in a week. What saved the most time?
choices:
- More engineers
- Sockets that ship ready
- Longer change windows
- Fewer users per site
- Skipping tests
answer: 2
explain: Sockets arrived ready, so each night was plug in and check.
source: where this comes from, with a locator (p.4, slide 7)
```

## `persona`

![persona](../templates/archetypes/persona.png)

**Purpose.** Put one person in front of the room: who they are, what they care about, what gets in their way and what to say to them.

**Use when.** Enablement, training or a deal workshop where the team is about to meet a buyer or a role. One persona; 2-4 cares and struggles, 1-4 lines to say, up to 3 things to avoid.

**Required fields:** `headline`, `persona`, `cares`, `pains`, `say`  
**Optional fields:** `avoid`, `kicker`, `source`, `variant`  
**Content limits:** cares [2, 4], pains [2, 4], say [1, 4], avoid [0, 3], item_words 8, about_words 20

**Layouts (3):** `profile`, `map`, `card`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `map`: An empathy map: the person stands where two axes cross, their initial in a Ring with the name, role and a line about them under it; what they care about and what they struggle with fill the upper quarters, what to say and what to avoid the lower ones. For a persona with something in every quarter.
- `card`: An identity card: a lit panel at the left holds the person (the initial in a Ring at the top, the name, role and a line about them at the foot), and labelled rows at the right say what they care about, what they struggle with, what to say and what to avoid. For a persona whose lists are short.

**Motion.** The person arrives first, then the three columns left to right, the lit Say this column last; the things to avoid come in quietly at the foot.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: persona
headline: The security lead *signs off* the pilot
kicker: Persona
persona:
  name: Sam Okafor
  role: Security lead
  about: Owns the audit and the board report.
cares:
- A clean audit
- Seeing every user
- Short reports
- Fewer alerts
pains:
- Laptop blind spots
- Logs in five places
- Slow incident reviews
say:
- One log for every flow
- Proof from the pilot
avoid:
- Big promises
- Jargon
- Rival bashing
source: where this comes from, with a locator (p.4, slide 7)
```

## `do_dont`

![do_dont](../templates/archetypes/do_dont.png)

**Purpose.** Set out what to do and what not to do, side by side, so the room leaves with the habit and its opposite.

**Use when.** Enablement, training or a working session on a practice: talking to a buyer, writing policy, running a cutover. 2-5 dos and 2-5 don'ts; `labels` renames the two sides.

**Required fields:** `headline`, `do`, `dont`  
**Optional fields:** `labels`, `kicker`, `source`, `variant`  
**Content limits:** do [2, 5], dont [2, 5], item_words 14

**Layouts (3):** `split`, `grid`, `pairs`. Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` on a slide to choose (`references/variety.md`).

- `grid`: Every rule its own tile, the dos first and the don'ts after them in reading order, wrapping into a grid (four rules sit two by two, the dos over the don'ts). A do is a card in the look's material led by a filled Ring and its word; a don't is a ghosted card led by a crossed Ring. For up to ten rules of thumb that each deserve a moment on their own.
- `pairs`: Each don't on a ghosted card at the left, joined by a lit link to the do that replaces it on a card at the right: the habit and its fix read as one row. For lists of equal length where every don't has its own do.

**Motion.** The Do side lands lit, its marks filling one after another; the Don't side follows quietly and each of its marks is struck through as it arrives.

**Example** (every field it shows is one the kind reads):

```yaml
archetype: do_dont
headline: Writing a rule the whole team can read
kicker: Policy hygiene
labels:
  do: Keep
  dont: Drop
do:
- Name the rule after what it allows
- Group users by role
- Log every block
- Review rules each quarter
- Test in one site first
dont:
- Use any-any rules
- Name a rule after a person
- Copy old rules over
source: where this comes from, with a locator (p.4, slide 7)
```

**Words it writes itself** (change any with `labels: {do: "..."}`): do "Do", dont "Don't".
