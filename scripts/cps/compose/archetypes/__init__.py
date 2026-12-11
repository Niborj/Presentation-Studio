"""Archetype registry and catalog.

The catalog is the single source of truth for what each archetype is for, which
fields it needs, its content limits and its motion - references/archetypes.md is
generated from it (python -m cps.docs)."""
from __future__ import annotations

from . import data, diagrams, hero, hierarchy, infographic, maps, media, narrative, people, robin, screens, signature, technical

CATALOG: dict[str, dict] = {
    "title": {"fn": hero.title, "group": "hero",
              "purpose": "Open with the deck's single most important idea as a takeaway headline.",
              "use_when": "Always first. Headline states the thesis, not the topic.",
              "required": ["headline"], "optional": ["kicker", "subtitle", "presenter", "role", "date", "points", "points_label", "path", "logo", "logo_alt"],
              "limits": {"headline_words": 14, "subtitle_words": 18},
              "motion": "Ring zooms in (1.2s), echo rings fade, headline floats up, details fade. Ring Morphs onward."},
    "section": {"fn": hero.section, "group": "hero",
                "purpose": "Signal a new chapter and show progress through the story.",
                "use_when": "Decks of 10+ slides with 3+ chapters. Not needed in short decks. After the closing, a "
                            "divider titled Appendix (or `appendix: true`) opens an appendix: it becomes a linked "
                            "index of the pages that follow, filed by their kickers ('Appendix · AMER · Metric 6').",
                "required": ["headline"], "optional": ["number", "lead", "surface", "appendix"],
                "limits": {"headline_words": 8, "lead_words": 20},
                "motion": "Morph transition (ring travels); progress arc sweeps (wheel) to show chapter k of n."},
    "statement": {"fn": hero.statement, "group": "hero",
                  "purpose": "Land one big idea with dramatic type and nothing else.",
                  "use_when": "Tension, turning point or punchline. Max ~1 per 4 slides.",
                  "required": ["text"], "optional": ["kicker", "attribution", "surface", "ring", "size", "background"],

                  "limits": {"text_words": 16},
                  "motion": "Kinetic typography - the line builds word by word; ring Morphs in from the previous hero."},
    "big_number": {"fn": hero.big_number, "group": "hero",
                   "purpose": "Make one statistic impossible to ignore, with its meaning beside it.",
                   "use_when": "A single, sourced number carries the argument.",
                   "required": ["value", "label"], "optional": ["kicker", "headline", "context", "source"],
                   "limits": {"value_chars": 7, "label_words": 12, "context_words": 45},
                   "motion": "Number zoom-fades in, label follows, divider draws down, context fades."},
    "quote": {"fn": hero.quote, "group": "proof",
              "purpose": "Let a customer or analyst say it in their words.",
              "use_when": "Verbatim, attributable quote only (never invented).",
              "required": ["quote", "name"], "optional": ["role", "company", "source", "surface", "size"],
              "limits": {"quote_words": 40},
              "motion": "Quote mark then quote fade (word build in cinematic), attribution follows."},
    "closing": {"fn": hero.closing, "group": "hero",
                "purpose": "Close the loop on the opening idea; the ring returns to where it started.",
                "use_when": "Always last.", "required": [], "optional": ["headline", "contact", "logo", "logo_alt"],
                "limits": {"headline_words": 10},
                "motion": "Morph back to the title ring position - a cinematic bookend."},
    "exec_summary": {"fn": narrative.exec_summary, "group": "narrative",
                     "purpose": "Give the whole argument in 3-4 claims an executive can repeat.",
                     "use_when": "Slide 2 of an executive or strategy deck (pyramid principle).",
                     "required": ["headline", "points"], "optional": ["kicker", "layout", "source"],
                     "limits": {"points": [2, 4], "point_title_words": 12, "point_text_words": 30},
                     "motion": "Each row: rule wipes in, number and claim float up; rows step on click in click mode."},
    "agenda": {"fn": narrative.agenda, "group": "narrative",
               "purpose": "Show the route through the story; reused with 'active' as a progress recap.",
               "use_when": "Talks over ~20 minutes. Skip in short decks.",
               "required": ["items"], "optional": ["headline", "lead", "active"],
               "limits": {"items": [2, 7], "item_words": 6},
               "motion": "Ring markers pop in sequence with their items; list: a spine draws down ring to ring, light "
                         "runs its longer stretches and the rings breathe on dark. With 'active' the spine is lit only "
                         "as far as that chapter, and only its ring breathes."},
    "pillars": {"fn": narrative.pillars, "group": "narrative",
                "purpose": "Three (or four) parallel ideas of equal weight - e.g. Visibility, Context, Control.",
                "use_when": "A framework with parallel parts. Not for sequences (use process).",
                "required": ["headline", "pillars"], "optional": ["kicker", "lead", "source"],
                "limits": {"pillars": [2, 4], "pillar_title_words": 4, "pillar_text_words": 35},
                "motion": "Columns rise in left to right (rows: top to bottom, and a point of light circles each mark's lit ring)."},
    "stat_row": {"fn": narrative.stat_row, "group": "data",
                 "purpose": "2-4 sourced metrics that together prove one claim.",
                 "use_when": "Evidence slide; every number needs a source.",
                 "required": ["headline", "stats"], "optional": ["kicker", "source", "size"],
                 "limits": {"stats": [2, 4], "value_chars": 7, "label_words": 14},  # glass: a stat's trend draws a sparkline
                 "motion": "Values zoom-fade in a stagger; accent marks wipe; labels fade."},
    "comparison": {"fn": narrative.comparison, "group": "narrative",
                   "purpose": "Contrast the status quo with the Cato way, point by point.",
                   "use_when": "Legacy vs converged, before vs after, option A vs B.",
                   "required": ["headline", "left", "right"], "optional": ["kicker", "source"],
                   "limits": {"rows": [2, 5], "point_words": 16},
                   "motion": "Left side fades in muted; right panel steps in with emphasis."},
    "before_after": {"fn": narrative.before_after, "group": "signature",
                     "purpose": "Signature convergence story: scattered point products Morph into one platform.",
                     "use_when": "Once per deck, at the turn from problem to solution. Produces 2 slides.",
                     "required": ["before", "after"], "optional": ["source"],
                     "limits": {"items": [3, 10], "item_chars": 18},
                     "motion": "Slide A: chips pop in chaotically with loose, crossing curves. Slide B: Morph pulls every chip into orbit around the Cato Ring; bowed neon spokes draw in, traffic runs through the platform and an orbit turns."},
    "timeline": {"fn": narrative.timeline, "group": "narrative",
                 "purpose": "Change over time - history, milestones, threat evolution. `variant: horizon` stands 3-6 events on the lit edge of a planet.",
                 "use_when": "3-7 dated events.",
                 "required": ["headline", "events"], "optional": ["kicker", "span", "source"],
                 "limits": {"events": [3, 7], "event_title_words": 8},
                 "motion": "Neon axis draws left to right with light running along it, then each milestone pops in (on click in click mode)."},
    "roadmap": {"fn": narrative.roadmap, "group": "narrative",
                "purpose": "What happens when: phases with outcomes - or, with `milestones`, 5-12 milestones on a racetrack road that runs out along the top and back along the bottom. `variant: groove` presses either road into the surface, its milestones dished buttons that light as the light reaches them.",
                "use_when": "Plans, adoption journeys, migration phases (2-4 phases); a 12-month programme, a quarterly release train or site waves (5-12 milestones: variant racetrack).",
                "required": ["headline", "phases|milestones"], "optional": ["kicker", "current", "source", "panels", "milestones", "lead", "shape"],
                "limits": {"phases": [2, 4], "items_per_phase": 5, "milestones": [5, 12], "milestone_label_chars": 8,
                           "milestone_text_words": 10},
                "motion": "Neon track draws with light running towards the arrow, phases step in left to right. Racetrack: the road draws in its direction of travel, each chip presses in as the road reaches it, then light runs the road."},
    "case_study": {"fn": narrative.case_study, "group": "proof",
                   "purpose": "Customer proof: challenge, approach, measured outcome.",
                   "use_when": "Only with a real, approved customer story and sourced outcomes.",
                   "required": ["headline", "challenge", "solution", "outcomes"],
                   "optional": ["customer", "industry", "kicker", "source"],
                   "limits": {"outcomes": [1, 3], "text_words": 45},
                   "motion": "Challenge and approach fade in; outcome panel steps in with metrics."},
    "cta": {"fn": narrative.cta, "group": "narrative",
            "purpose": "The ask: concrete next steps with owners and dates. `variant: climb` raises the steps like a staircase to the ask, lit at the top.",
            "use_when": "Penultimate slide of pitch, executive and strategy decks.",
            "required": ["headline", "steps"], "optional": ["kicker", "ask", "source"],
            "limits": {"steps": [1, 4], "step_title_words": 8},
            "motion": "Steps sequence left to right (in rows, top to bottom down a lit spine that runs on into the ask, light travelling toward the decision); the ask pill rises last."},
    "process": {"fn": diagrams.process, "group": "diagram",
                "purpose": "A linear sequence where order matters.",
                "use_when": "How something works, step by step (3-6 steps).",
                "required": ["headline", "steps"], "optional": ["kicker", "source"],
                "limits": {"steps": [2, 6], "step_title_words": 4, "step_text_words": 14},
                "motion": "Progressive disclosure: node with a breathing halo, label, then a neon hop arc to the next step; once built, one light relays down the whole chain forever."},
    "cycle": {"fn": diagrams.cycle, "group": "diagram",
              "purpose": "A continuous loop built from ring segments.",
              "use_when": "Lifecycles and feedback loops (detect, respond, learn).",
              "required": ["headline", "stages"], "optional": ["kicker", "center", "lead", "callout", "source"],
              "limits": {"stages": [3, 6], "stage_words": 4},
              "motion": "Each glowing ring segment wheels in with its label; a comet with a tail circles the loop and an inner orbit turns."},
    "layers": {"fn": diagrams.layers, "group": "diagram",
               "purpose": "Layered technical architecture, explained bottom-up. `explode: true` adds a slide before it: the platform as one closed block, which Morph then opens into the stack.",
               "use_when": "Stacks: edges -> network -> security -> management.",
               "required": ["headline", "layers"], "optional": ["explode", "closed_headline", "closed_label", "closed_text", "kicker", "source"],
               "limits": {"layers": [2, 6], "items_per_layer": 6},
               "motion": "Builds from the foundation up, one layer per click in click mode; a scan beam then sweeps every layer and the highlighted one breathes."},
    "hub_spoke": {"fn": diagrams.hub_spoke, "group": "diagram",
                  "purpose": "One platform at the centre, connected to everything it serves.",
                  "use_when": "Platform overviews: users, sites, cloud, AI agents around the Cato Ring.",
                  "required": ["headline", "spokes"], "optional": ["kicker", "hub", "highlight", "source"],
                  "limits": {"spokes": [3, 8], "spoke_words": 3},
                  "motion": "Ring zoom-fades inside a radar sweep and two counter-turning orbits; bowed neon spokes wipe out to haloed nodes, then traffic runs in and out on every spoke."},
    "flow": {"fn": diagrams.flow, "group": "diagram",
             "purpose": "A data path through the platform - where traffic goes and what inspects it.",
             "use_when": "Technical briefings: users/sites -> Cato PoP/SPACE -> internet/SaaS/DC.",
             "required": ["headline", "sources", "destinations"], "optional": ["kicker", "core", "labels", "packet", "source"],
             "limits": {"sources": [1, 5], "destinations": [1, 5], "core_items": 8},
             "motion": "Sources, S-curve ingress fan, core engine (breathing halo), egress fan, destinations; light streams into and out of the core on every curve."},
    "matrix": {"fn": diagrams.matrix, "group": "diagram",
               "purpose": "Position options on two dimensions; highlight where Cato sits.",
               "use_when": "Market maps, prioritisation, risk vs effort.",
               "required": ["headline", "quadrants"], "optional": ["kicker", "lead", "x_label", "y_label", "highlight", "source"],
               "limits": {"quadrants": [4, 4], "quadrant_text_words": 20},
               "motion": "Neon axes draw, quadrants fade in, the highlighted quadrant pulses and keeps breathing; light runs up both axes."},
    "capability_grid": {"fn": diagrams.capability_grid, "group": "diagram",
                        "purpose": "A family of capabilities shown as one system (icon, name, one line). "
                                   "`variant: hive` sets 3-6 of them as interlocking hexagon cells of one honeycomb.",
                        "use_when": "Product breadth; 3-8 capabilities. Not for steps or proof.",
                        "required": ["headline", "items"], "optional": ["kicker", "source"],
                        "limits": {"items": [3, 8], "item_text_words": 16},
                        "motion": "Tiles reveal in reading order."},
    "ring_stats": {"fn": diagrams.ring_stats, "group": "data",
                   "purpose": "Percentages as Cato Ring gauges - the arc sweeps to each value. `variant: dial` sets each value as a native doughnut in a moulded dial; `variant: faders` shows 2-8 values as lit levels rising on pressed tracks.",
                   "use_when": "1-4 sourced percentages (adoption, coverage, reduction); up to 8 as faders.",
                   "required": ["headline", "stats"], "optional": ["kicker", "source"],
                   "limits": {"stats": [1, 4], "stats_faders": [2, 8], "label_words": 14},
                   "motion": "Track fades in, the glowing arc wheels round to the value, number zooms in; light keeps running up to the value and the tip breathes. Dial: plates rise on the 250 ms beat, the doughnut wheels round. Faders: each level wipes up with its cap, 150 ms apart."},
    "venn": {"fn": diagrams.venn, "group": "diagram",
             "purpose": "Two or three domains converging on one idea (networking + security + AI = Cato).",
             "use_when": "Convergence and intersection stories.",
             "required": ["headline", "sets"], "optional": ["kicker", "lead", "center", "source"],
             "limits": {"sets": [2, 3], "set_words": 3},
             "motion": "Glowing rings zoom in one by one; the centre disc lands, pulses and breathes; a comet circles the domains."},
    "chart": {"fn": data.chart, "group": "data",
              "purpose": "A native, editable chart with one insight called out.",
              "use_when": "Trends, comparisons and shares from real data.",
              "required": ["headline", "chart"], "optional": ["kicker", "insight", "source", "chart_width"],
              "limits": {"categories": 8, "series": 4, "data_table_categories": 12, "data_table_series": 8},
              "motion": "Chart builds by category (bars/columns) or by series (lines); doughnut wheels in."},
    "table": {"fn": data.table, "group": "data",
              "purpose": "Precise comparison where exact values matter.",
              "use_when": "Feature/requirement matrices (up to 7 rows); report tables in compact mode (up to 18 rows and 10 "
                          "columns; rows as {cells, level 0-2, highlight} for total, group and sub-group).",
              "required": ["headline", "columns", "rows"],
              "optional": ["kicker", "highlight_column", "widths", "note", "ask", "source", "density", "align", "size"],
              "limits": {"rows": 7, "columns": 6, "compact_rows": 18, "compact_columns": 10},
              "motion": "Table fades in as one object (PowerPoint cannot animate rows natively)."},
    "image_ring": {"fn": media.image_ring, "group": "media",
                   "purpose": "Brand Hub 'frame and silhouette': imagery revealed through the Cato Ring.",
                   "use_when": "Industry or human context; needs a real, licensed, high-resolution image.",
                   "required": ["headline"], "optional": ["kicker", "text", "image", "alt", "source"],
                   "limits": {"text_words": 45},
                   "motion": "Ring image zoom-fades in; Morph from the previous ring."},
    "demo": {"fn": media.demo, "group": "media",
             "purpose": "Product demonstration with numbered callouts revealed one by one.",
             "use_when": "Walkthrough of a real screenshot of the Cato Management Application.",
             "required": ["headline", "callouts"], "optional": ["kicker", "screenshot", "alt", "source"],
             "limits": {"callouts": [1, 5], "callout_text_words": 18},
             "motion": "Frame and screenshot fade; each numbered marker and its note on click."},
    "bento": {"fn": signature.bento, "group": "signature",
              "purpose": "A rich overview in mixed-size tiles: one glowing feature tile and 1-5 supporting tiles (metrics, icons, short text).",
              "use_when": "Platform overviews, 'what you get', a launch summary. More visual than a capability grid.",
              "required": ["headline", "tiles"], "optional": ["kicker", "source"],
              "limits": {"tiles": [2, 6], "tile_title_words": 6, "tile_text_words": 22, "value_chars": 7},
              "motion": "Feature tile zooms in, the rest rise in reading order; the tile ring wheels round."},
    "orbit": {"fn": signature.orbit, "group": "signature",
              "purpose": "Capabilities or edges orbiting the Cato Ring - one platform, everything connected.",
              "use_when": "3-8 parts of one platform, or everything one service reaches. Optional lead text on the left.",
              "required": ["headline", "items"], "optional": ["kicker", "center", "lead", "source"],
              "limits": {"items": [3, 8], "label_words": 4, "lead_words": 45},  # variant: iso takes 3-6 items with text
              "motion": "Track draws round, hub zooms in over a radar sweep, haloed nodes pop in around the orbit; then a comet with a tail loops the track under the nodes and the dotted outer orbit turns (ambient loops)."},
    "globe": {"fn": signature.globe, "group": "signature",
              "purpose": "The global network: a dotted globe with lit PoPs, radar ripples and routes, beside sourced numbers.",
              "use_when": "Global reach, backbone, PoP coverage, follow-the-sun operations. Numbers must be sourced.",
              "required": ["headline"], "optional": ["kicker", "stats", "text", "pops", "source"],
              "limits": {"stats": [0, 3], "value_chars": 7, "label_words": 12, "pops": [0, 8]},
              "motion": "Globe zoom-fades in, PoPs light up, neon routes draw between them and carry traffic both ways, ripples pulse on a loop; stats rise in."},
    "map": {"fn": maps.map_, "group": "signature",
            "purpose": "Real geography: the world, a region or any crop, with the countries that matter lit, sites and PoPs where they really are, and routes with light running them.",
            "use_when": "Coverage, regional footprint, customer sites, data residency, PoP reach - anything where *where* is the point. Sites by city name (assets/geo/cities.csv) or lat/lon; numbers sourced.",
            "required": ["headline"], "optional": ["kicker", "view", "style", "highlight", "legend", "sites", "routes", "stats", "lead", "source"],
            "limits": {"sites": [0, 24], "stats": [0, 3], "label_chars": 22},
            "motion": "The land settles in, lit countries light up west to east, sites pop with radar ripples, routes draw and carry looping light."},
    "gantt": {"fn": infographic.gantt, "group": "data",
              "purpose": "A programme plan: workstreams against weeks (or sprints, months), bars by state, milestones and a today line.",
              "use_when": "Rollout, migration, PoV or deployment plans - who does what, when, and where the plan stands today.",
              "required": ["headline", "rows"], "optional": ["kicker", "columns", "weeks", "phases", "milestones", "today", "today_label", "source"],
              "limits": {"rows": [2, 9], "columns": [2, 16], "phases": [0, 4], "milestones": [0, 6], "bar_label_chars": 24},
              "motion": "Header fades, workstreams wipe in on a 250 ms beat, milestones drop in, the today line falls; light runs along the bars in flight."},
    "single_pass": {"fn": infographic.single_pass, "group": "diagram",
                    "purpose": "One path through every engine: the traffic loops once through each inspection step, with light circling every loop.",
                    "use_when": "Single-pass inspection (Cato SPACE), or any journey that goes through stages rather than past them. 3-6 engines.",
                    "required": ["headline", "steps"], "optional": ["kicker", "input", "output", "source"],
                    "limits": {"steps": [3, 6], "step_title_words": 4, "step_text_words": 16},
                    "motion": "The cable draws left to right and each engine lands as it arrives; light then runs the whole path, circling every loop, forever."},
    "converge": {"fn": infographic.converge, "group": "signature",
                 "purpose": "Many become one: point products narrow as beams of light into the platform and fan out as outcomes (bowtie), or each capability's tail sweeps into the Ring (spiral).",
                 "use_when": "The convergence thesis in one picture: tools, inputs or teams becoming one platform. Pair with before_after or use instead of it.",
                 "required": ["headline", "inputs"], "optional": ["kicker", "outputs", "hub", "lead", "source"],
                 "limits": {"inputs": [2, 8], "outputs": [0, 6], "item_title_words": 5, "item_text_words": 10},
                 "motion": "Inputs glide in on the 250 ms beat, beams wipe to the hub, the hub lands, outcomes fan out; light keeps flowing through."},
    "funnel": {"fn": infographic.funnel, "group": "data",
               "purpose": "Narrowing stages with sourced values: what goes in, what survives each stage, the few things that come out.",
               "use_when": "Noise to signal (events -> alerts -> stories -> actions), pipelines, triage. Every value needs a source.",
               "required": ["headline", "stages"], "optional": ["kicker", "source"],
               "limits": {"stages": [3, 6], "value_chars": 9, "stage_text_words": 18},
               "motion": "Tiers wipe down one beat apart, values zoom in, leaders draw to the notes; noise falls in and the result breathes at the spout."},
    "maturity": {"fn": infographic.maturity, "group": "narrative",
                 "purpose": "A staircase of maturity levels: where the customer stands today, the target, and the steps between.",
                 "use_when": "Maturity models, adoption journeys, 'from here to SASE' - when the steps are cumulative.",
                 "required": ["headline", "levels"], "optional": ["kicker", "lead", "current", "current_label", "target", "source"],
                 "limits": {"levels": [3, 6], "level_title_words": 5, "level_text_words": 18},
                 "motion": "Steps rise one beat apart, the lit line climbs to today's step, the tag lands; light keeps climbing, the target breathes."},
    "tree": {"fn": hierarchy.tree, "group": "diagram",
             "purpose": "A hierarchy: who reports to whom, escalation tiers, governance, or a taxonomy - with one lit path from the root to what matters.",
             "use_when": "Account and project governance, support and escalation paths, org charts, capability trees. Up to 4 levels and 24 nodes; wide trees stack their lower levels on rails.",
             "required": ["headline", "root|nodes"], "optional": ["kicker", "highlight", "variant", "source"],
             "limits": {"nodes": [2, 24], "levels": [2, 4], "children_per_node": 6, "title_words": 5, "role_words": 6},
             "motion": "The root lands, then level by level the links draw away from the parent and the boxes land on the beat; light then runs the lit path and the target breathes."},
    "calendar": {"fn": infographic.calendar, "group": "data",
                 "purpose": "A real month with the plan on it: change windows as lit bars behind the days, a freeze in Risk, milestones ringed, workshops dotted, each named in a rail.",
                 "use_when": "Cutover dates, change windows and freezes, workshop schedules, a PoV month - when the dates themselves matter.",
                 "required": ["headline", "month", "events"], "optional": ["kicker", "year", "week_start", "note", "source"],
                 "limits": {"events": [1, 6], "label_words": 8},
                 "motion": "The month lands day by day, then each event in date order: its window wipes across its days or its milestone rings in, and the rail names it; the active window breathes."},
    "acronym": {"fn": infographic.acronym, "group": "narrative",
                "purpose": "An acronym unpacked letter by letter: each letter large on its own card, its term and what it means.",
                "use_when": "Explaining SASE, SSE, ZTNA, CASB, XDR - or a customer's own initiative name. 2-6 letters.",
                "required": ["headline", "letters"], "optional": ["kicker", "word", "source"],
                "limits": {"letters": [2, 6], "term_words": 3, "text_words": 14},
                "motion": "The letters rise one beat apart and spell the word; each card's lit rule draws and its words follow; a highlighted letter's card is lit and breathes."},
    "switchboard": {"fn": infographic.switchboard, "group": "diagram",
                    "purpose": "Controls as switches: what the policy turns on, and what stays off.",
                    "use_when": "Policy and capability toggles, a 'what we switch on in phase 1' list, feature enablement. 3-10 items.",
                    "required": ["headline", "items"], "optional": ["kicker", "source"],
                    "limits": {"items": [3, 10], "item_title_words": 5, "item_text_words": 14},
                    "motion": "Switches fade in; then every 'on' knob slides home one beat apart and its track lights and breathes."},
    "options": {"fn": signature.options, "group": "narrative",
                "purpose": "2-4 options or packages side by side, with the recommended one raised and lit.",
                "use_when": "A decision slide: options, tiers, deployment paths. Mark exactly one recommended.",
                "required": ["headline", "options"], "optional": ["kicker", "source"],
                "limits": {"options": [2, 4], "points_per_option": 5, "point_words": 10},
                "motion": "Alternatives rise first; the recommended card lands last with its pill (on click in click mode)."},
    "device": {"fn": signature.device, "group": "media",
               "purpose": "A real product screenshot on a native laptop, browser, monitor, tablet or phone mockup standing on a "
                          "contact shadow - one device (phones and tablets may turn), an ecosystem of two or three, or a "
                          "fan of screens - with numbered points.",
               "use_when": "Product moments. Supply the screenshot (never mock up UI); without one a labelled placeholder is used.",
               "required": ["headline"], "optional": ["kicker", "image", "device", "angle", "crop", "devices", "layout", "images",
                                                      "layers", "text", "points", "alt", "source"],
               "limits": {"points": [0, 4], "point_words": 14, "devices": [2, 3], "images": [2, 4], "layers": [2, 4]},
               "motion": "Device rises as one object while its shadow gathers, the glare settles; an ecosystem's devices glide in "
                         "back to front; a fan's cards glide in and their numbers pop; each point steps in."},
    "photo_split": {"fn": signature.photo_split, "group": "media",
                    "purpose": "An editorial moment: the user's photograph full-bleed with a glass card carrying the message.",
                    "use_when": "Customer, people or place stories. Photos come from the user (no stock, no generated people).",
                    "required": ["headline"], "optional": ["image", "kicker", "text", "side", "credit", "alt"],
                    "limits": {"headline_words": 14, "text_words": 45},
                    "motion": "Ken Burns pull-back on the photo, scrim fades, glass card floats up, text follows."},
    "zoom_focus": {"fn": signature.zoom_focus, "group": "signature",
                   "purpose": "Two slides: an overview of 3-6 tiles, then Morph pushes the camera into one tile for detail.",
                   "use_when": "Drilling from a framework into one part. Produces 2 slides.",
                   "required": ["headline", "items", "detail"], "optional": ["kicker", "focus", "source"],
                   "limits": {"items": [3, 6], "detail_text_words": 45, "detail_points": 5},
                   "motion": "Morph: the focus tile grows to fill the frame while the others rush out of shot; detail fades in."},
    "ring_list": {"fn": robin.ring_list, "group": "narrative",
                  "purpose": "3-6 short points with open-ring bullets drawn along a rail (Robin-Video's list scene).",
                  "use_when": "Checklists, 'what you get', takeaways - points short enough to read at a glance.",
                  "required": ["headline", "items"], "optional": ["kicker", "lead", "source", "callout"],
                  "limits": {"items": [2, 6], "item_words": 8, "item_text_words": 16},
                  "motion": "The rail draws down; each ring draws itself and its line rises word by word."},
    "dot_matrix": {"fn": robin.dot_matrix, "group": "data",
                   "purpose": "A unit chart: every dot is one event (an alert, a user, a site) and the ones that matter are lit.",
                   "use_when": "A scale story - '1,000 false alarms a day' - where counting makes the point. Numbers sourced.",
                   "required": ["headline", "total", "value", "label"], "optional": ["count", "caption", "context", "color", "kicker", "source"],
                   "limits": {"total": [10, 2400], "label_words": 14},
                   "motion": "The number lands, the grid fades up, then the lit dots fill in like a queue (wipe)."},
    "range_bars": {"fn": robin.range_bars, "group": "data",
                   "purpose": "Ranges on one axis (latency, error rates, cost bands), with the Cato range lit. `variant: faders` stands each range on its own pressed track against a round scale.",
                   "use_when": "Comparing typical ranges rather than single values; mark lower_is_better when it is.",
                   "required": ["headline", "ranges"], "optional": ["unit", "min", "max", "ticks", "lower_is_better", "kicker", "source"],
                   "limits": {"ranges": [2, 6], "label_words": 5},
                   "motion": "Axis draws, then each range wipes out from its minimum; the highlighted one lands on click in click mode."},
    "source_page": {"fn": robin.source_page, "group": "proof",
                    "purpose": "Show the source: a real page with a focus frame on the key region and a tag naming the takeaway.",
                    "use_when": "Proof from a report, a policy, a dashboard export. Page images come from ./cps ingest (pages/).",
                    "required": ["headline", "image"], "optional": ["focus", "tag", "crop", "text", "kicker", "alt", "source"],
                    "limits": {"tag_words": 6, "text_words": 45},
                    "motion": "The page eases in, then the Highlight Green frame lands on the evidence and the tag rises."},
    "screen": {"fn": screens.screen, "group": "media",
               "purpose": "The user's own screenshots or screen recordings, framed on the look's stage; a recording plays natively and glides up to fill the slide.",
               "use_when": "Product demos and walkthroughs. Real captures only (never mocked-up UI); 1-2 screenshots, or one video.",
               "required": ["headline"], "optional": ["kicker", "image", "images", "labels", "video", "poster", "start", "zoom",
                                                    "loop", "volume", "fullscreen", "callouts", "points", "text", "alt", "source"],
               "limits": {"images": [0, 2], "callouts": [0, 4], "points": [0, 3], "callout_words": 10},
               "motion": "Frame fades, capture eases in, numbered callouts step in. A video plays on click: it grows from its frame to fill the slide, then plays (click it to pause)."},
    "build_step": {"fn": screens.build_step, "group": "diagram",
                   "purpose": "One step of a rollout: a progress rail, a diagram around the Cato SASE Platform that gains this step's parts, and what the team does and gets.",
                   "use_when": "Step-by-step deployments and adoption rollouts told over several slides (3-12 steps); consecutive steps Morph.",
                   "required": ["headline"], "optional": ["kicker", "steps", "current", "hub", "nodes", "panel", "source"],
                   "limits": {"steps": [0, 12], "hub_rows": 8, "nodes_per_side": 6, "panel_sections": 2},
                   "motion": "Rail, hub and existing nodes are present with traffic already running into the cloud; new rows wipe in, new nodes zoom in with their neon links and start their own traffic, then the panel rises. Between consecutive steps Morph holds the diagram and grows the rail."},
    "topology": {"fn": technical.topology, "group": "diagram",
                 "purpose": "A system architecture drawn natively: zones (clouds, planes, sites) holding components, joined by straight, filleted-elbow or curved neon links with traffic running them, with notes on what travels where.",
                 "use_when": "Architecture and deployment-model slides that must stay faithful to an engineering diagram; two slides of the same system Morph (a boundary moves, a part leaves).",
                 "required": ["headline", "nodes"], "optional": ["kicker", "zones", "links", "brackets", "annotations", "panel", "legend", "legend_x", "legend_y", "projection", "source"],
                 "limits": {"zones": [0, 8], "nodes": [2, 18], "links": [0, 24], "annotations": [0, 4], "label_words": 4},
                 "motion": "Zones and components are the frame (hero parts breathe); each later step (links, annotations) arrives on a click - links wipe in their direction of travel, then light runs every lit link for good. Between two topology slides Morph carries every like-named part, so only what changed moves."},
    "sequence": {"fn": technical.sequence, "group": "diagram",
                 "purpose": "A sequence diagram: participants (Cato parts lit), lifelines, calls and returns in order, processing notes, and the outcomes as an alt fragment.",
                 "use_when": "How a request travels and what decides it - an inspection path, an API exchange, an enforcement flow. 2-7 participants, up to ~16 rows.",
                 "required": ["headline", "participants", "messages"], "optional": ["kicker", "outcomes", "band", "fragment", "legend", "source"],
                 "limits": {"participants": [2, 7], "outcomes": [0, 4], "message_words": 4},
                 "motion": "Headers zoom in (Cato lanes breathe) and lifelines draw down, light descending every Cato lifeline; the request path draws message by message (neon arrows wipe in their direction, notes pop on the lifeline); each outcome branch arrives on its own click. Consecutive sequences Morph the lanes they share."},
    "team": {"fn": people.team, "group": "media",
             "purpose": "The people behind the account: portraits framed by a thin Cato Ring, with name, role and contact, and a note on how the team works. `variant: fan` puts the customer at the centre and fans the team round them, light running in along each line.",
             "use_when": "Account-team and introductions slides. Photos come from the user (never stock or generated people).",
             "required": ["headline", "people"], "optional": ["kicker", "note", "customer", "source"],
             "limits": {"people": [2, 6], "role_words": 6},
             "motion": "Rings and portraits zoom in left to right with their names; a lit rail draws in between each pair and light runs along it, and on dark looks each ring breathes. The note bar rises on its own click."},
    "template_slide": {"fn": media.template_slide, "group": "reuse",
                       "purpose": "Reuse an approved component slide from the official template, re-themed.",
                       "use_when": "The marketechture, platform diagram, world map or product features artwork fits the point.",
                       "required": ["component"], "optional": ["headline", "kicker", "source"],
                       "limits": {"component": list(media.COMPONENTS)},
                       "motion": "Imported objects fade in as a group."},
}

# layout variants (references/variety.md): each listed composition takes `variant`; without one the deck is dealt one
from .base import EXPLICIT as _EXPLICIT, PLUG as _PLUG, VARIANTS as _VARIANTS  # noqa: E402
# plug-in forms: compositions written outside their archetype's own function register themselves on import
import importlib as _importlib  # noqa: E402
import pkgutil as _pkgutil  # noqa: E402
FORM_MODULES = sorted(m.name for m in _pkgutil.iter_modules(__path__) if m.name.startswith(("forms_", "kinds_")))
# a module still being written is named draft_*.py and loaded only when asked for (CPS_DRAFT_FORMS=draft_x,draft_y),
# so a half-made form never reaches a deck (references/authoring-forms.md)
import os as _os  # noqa: E402
# a draft asked for after it was finished and renamed (draft_x became kinds_x or forms_x) is already loaded
FORM_MODULES += [m.strip() for m in _os.environ.get("CPS_DRAFT_FORMS", "").split(",")
                 if m.strip() and not {"kinds_" + m.strip()[6:], "forms_" + m.strip()[6:]} & set(FORM_MODULES)]
for _m in FORM_MODULES:
    _importlib.import_module(f"{__name__}.{_m}")
# plug-in kinds (2.0): whole new kinds of slide declared in those modules with @kind join the catalog here
from .base import KINDS as _KINDS  # noqa: E402
for _name, _k in _KINDS.items():
    if _name in CATALOG:
        raise RuntimeError(f"plug-in slide kind '{_name}' has the name of a built-in archetype")
    CATALOG[_name] = {k: v for k, v in _k.items() if k not in ("signature", "aliases")}


RAW: dict = {}          # archetype -> its own function, before the deal wraps it (base.hand_back draws with these)


def _with_forms(name: str, fn):
    """Deal the slide its form before its archetype runs: a plug-in form draws the slide itself, any other form is
    handed to the archetype's own function (`_dealt`). A slide with no recorded variant drew the original."""
    def run(spec: dict, ctx):
        if not any(k[0] == name for k in _PLUG):
            out = fn(spec, ctx)
            if name in _KINDS and _VARIANTS.get(name):   # a kind with no other forms yet still says which layout it drew
                for r in (out if isinstance(out, list) else [out]):
                    r.meta.setdefault("variant", _VARIANTS[name][0])
            return out
        v = ctx.variant(name, spec)
        plug = _PLUG.get((name, v))
        if plug is None:
            out = fn({**spec, "_dealt": (name, v)}, ctx)
            if name in _KINDS:                           # a plug-in kind's own layout is recorded under its name
                for r in (out if isinstance(out, list) else [out]):
                    r.meta.setdefault("variant", v)
            return out
        out = plug(spec, ctx)
        for r in (out if isinstance(out, list) else [out]):
            r.meta.setdefault("variant", v)
        return out
    run.__name__, run.__doc__ = getattr(fn, "__name__", name), fn.__doc__
    return run


for _name, _opts in _VARIANTS.items():
    CATALOG[_name]["optional"] = list(CATALOG[_name]["optional"]) + ["variant"]
    CATALOG[_name]["variants"] = list(_opts)
    CATALOG[_name]["explicit"] = list(_EXPLICIT.get(_name, ()))
    RAW[_name] = CATALOG[_name]["fn"]
    CATALOG[_name]["fn"] = _with_forms(_name, CATALOG[_name]["fn"])

ALIASES = {"kinetic": "statement", "convergence": "before_after", "stats": "stat_row", "summary": "exec_summary",
           "architecture": "layers", "platform": "hub_spoke", "data_flow": "flow", "next_steps": "cta",
           "thank_you": "closing", "divider": "section", "metric": "big_number", "grid": "capability_grid",
           "reuse": "template_slide", "customer_story": "case_study", "tiles": "bento", "ecosystem": "orbit",
           "global": "globe", "network": "globe", "tiers": "options", "packages": "options", "laptop": "device",
           "mockup": "device", "photo": "photo_split", "zoom": "zoom_focus", "drilldown": "zoom_focus",
           "checklist": "ring_list", "list": "ring_list", "unit_chart": "dot_matrix", "waffle": "dot_matrix",
           "ranges": "range_bars", "latency": "range_bars", "page": "source_page", "evidence": "source_page",
           "video": "screen", "recording": "screen", "screenshot": "screen", "step": "build_step", "rollout": "build_step", "people": "team", "account_team": "team",
           "plan": "gantt", "schedule": "gantt", "programme": "gantt", "program": "gantt", "spa": "single_pass",
           "inspection": "single_pass", "convergence_fan": "converge", "bowtie": "converge", "pipeline": "funnel",
           "triage": "funnel", "staircase": "maturity", "journey": "maturity", "toggles": "switchboard", "controls": "switchboard",
           "geography": "map", "world_map": "map", "footprint": "map", "coverage": "map", "regions": "map",
           "cutover": "calendar", "month": "calendar", "acronyms": "acronym", "unpack": "acronym", "org_chart": "tree", "org": "tree", "hierarchy": "tree", "governance": "tree", "escalation": "tree",
           "racetrack": "roadmap", "deployment": "topology", "system_diagram": "topology", "sequence_diagram": "sequence", "swimlane": "sequence"}


for _name, _k in _KINDS.items():
    for _alias in _k["aliases"]:
        ALIASES.setdefault(_alias, _name)


def resolve(name: str) -> str:
    return ALIASES.get(name, name)


# --------------------------------------------------------------- auto selection
SIGNATURES = [  # (archetype, fields that identify it)
    ("before_after", {"before", "after"}), ("flow", {"sources", "destinations"}), ("comparison", {"left", "right"}),
    ("matrix", {"quadrants"}), ("timeline", {"events"}), ("roadmap", {"phases"}), ("cycle", {"stages"}),
    ("layers", {"layers"}), ("hub_spoke", {"spokes"}), ("chart", {"chart"}), ("table", {"columns", "rows"}),
    ("quote", {"quote"}), ("case_study", {"challenge"}), ("demo", {"callouts"}),
    ("big_number", {"value"}), ("pillars", {"pillars"}), ("venn", {"sets"}),
 ("exec_summary", {"points"}), ("template_slide", {"component"}),
    ("zoom_focus", {"items", "detail"}), ("bento", {"tiles"}), ("options", {"options"}), ("orbit", {"items", "center"}),
    ("gantt", {"rows", "today"}), ("gantt", {"rows", "milestones"}), ("funnel", {"stages"}), ("maturity", {"levels"}),
    ("calendar", {"month", "events"}), ("acronym", {"letters"}), ("tree", {"root"}), ("roadmap", {"milestones"}), ("converge", {"inputs"}), ("map", {"sites"}), ("map", {"highlight"}), ("globe", {"pops"}), ("device", {"device"}), ("dot_matrix", {"total"}), ("range_bars", {"ranges"}),
    ("source_page", {"image", "focus"}), ("screen", {"video"}), ("screen", {"images"}), ("build_step", {"steps", "current"}),
    ("sequence", {"participants", "messages"}), ("topology", {"zones", "nodes"}),
    ("image_ring", {"image"}),
]



# a plug-in kind names the fields that identify it; those are checked first (they are the more specific), the
# kinds that need the most fields before the ones a single field identifies, so `subject` + `parts` is never taken
# for the kind that only needs `parts`
SIGNATURES[:0] = [(_name, _k["signature"]) for _name, _k in _KINDS.items() if _k["signature"]]
# ... and within each group the kinds that need more fields come first (a stable sort: ties keep their order), so
# a month of `events` is a calendar before it is a timeline
SIGNATURES.sort(key=lambda kv: (0 if kv[0] in _KINDS else 1, -len(kv[1])))


def select(spec: dict, prev: list[str]) -> str:
    """Pick an archetype from the shape of the content, avoiding monotony."""
    keys = set(spec)
    choice = None
    for name, sig in SIGNATURES:
        if sig <= keys:
            choice = name
            break
    if choice == "cycle" and all(isinstance(x, dict) and str(x.get("value", "")).strip() for x in spec["stages"]):
        choice = "funnel"                # stages that each carry a value narrow; stages without one go round
    if choice is None and "stats" in keys:
        pct = all(str(s.get("value", s.get("percent", ""))).strip().endswith("%") or "percent" in s for s in spec["stats"])
        choice = "ring_stats" if pct and len(spec["stats"]) <= 4 else "stat_row"
        if choice == "ring_stats":
            for s in spec["stats"]:
                s.setdefault("percent", str(s.get("value", "0")).rstrip("%"))
    if choice is None:
        if "steps" in keys:
            choice = "cta" if spec.get("intent") in ("next_steps", "ask") or "ask" in keys else "process"
        elif "items" in keys:
            items = spec["items"]
            choice = "capability_grid" if items and isinstance(items[0], dict) else "agenda"
        elif "text" in keys and len(str(spec["text"]).split()) <= 18:
            choice = "statement"
        else:
            choice = "exec_summary" if "points" in keys else "statement"
    # variety guard: the same composition three times running reads as a template
    if len(prev) >= 2 and prev[-1] == prev[-2] == choice:
        alt = {"exec_summary": "pillars", "pillars": "capability_grid", "capability_grid": "pillars",
               "stat_row": "big_number", "process": "timeline", "statement": "big_number"}.get(choice)
        if alt == "pillars" and "points" in spec and 2 <= len(spec["points"]) <= 4:
            spec.setdefault("pillars", [{"title": p["title"], "text": p.get("text", "")} for p in spec["points"]])
            choice = alt
        elif alt == "big_number" and "stats" in spec and spec["stats"]:
            s0 = spec["stats"][0]
            spec.setdefault("value", s0["value"]); spec.setdefault("label", s0["label"])
            choice = alt
    return choice
