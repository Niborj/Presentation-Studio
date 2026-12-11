# Storytelling rules

A deck is an argument with a shape, not a summary of a document.

## 1. Find the argument before touching slides

From the digest, write down (in your head or the spec's `meta.objective`):

- **The one idea** the audience must leave with - one sentence, ideally the title headline.
- **Audience and their question** - what do they already believe; what would change their mind?
- **The decision or action** this deck is for (sponsor, approve, buy, adopt, learn).
- **The 3-5 load-bearing claims** and the strongest evidence for each (fact ledger ids).
- **What to leave out** - anything that does not serve the idea goes to notes or an appendix (a `section`
  titled Appendix after the `closing`: its divider becomes a linked index of the reference pages that follow).

## 2. Pick the arc for the mode (`./cps plan --mode MODE` prints these)

- **Executive** - pyramid: answer first (title + exec summary), why now, cost of standing
  still, the approach, proof, plan/risk, the decision, close.
- **Pitch** - their world, what is changing, why the current approach breaks (before/after),
  outcomes, how it works, proof, why Cato, path to value, next step.
- **Keynote** - tension and release: cold open, the old world, tension, the turn (the
  convergence Morph), the new idea, make it real, human proof, call to belief, close.
  One idea per slide, few words, big type.
- **Strategy** - purpose, where we are, options, recommendation, plan, risks, decisions and owners.
- **Technical** - problem in one line, requirements, architecture overview, data path, step by
  step, operations, trade-offs, rollout, next steps. Progressive disclosure on click.
- **Training** - objectives, why it matters, concept, step by step, walkthrough, check, recap.
- **Proposal** (an RFP or RFI response) - what they asked for, our answer on one page, each requirement and how
  we meet it (`criteria`), the solution, what is in and out (`scope`), how we deliver and who does what (`gantt`,
  `raci`), the risks and how we hold them (`risks`), why us, the next step. It is read closely and often printed:
  light, calm motion, and it may carry more words than a pitch. Other arcs: solution-first, risk-led.
- **Review** (a QBR or account review) - the period in a line, how we did (`kpi`), what moved the numbers
  (`waterfall`), what went well and what did not (`retro`), where it stands by area (`heatmap`), what we learned,
  the next period, what we need from the room. Other arcs: the story of the quarter, goals against actuals.
- **Readout** (a pilot, proof of concept or assessment) - what we tested, the verdict, the success criteria
  (`criteria`), what we found (`findings`), the numbers, what we recommend (`recommendation`), the path to
  production. Other arcs: one criterion per slide, before and after.
- **Competitive** (an internal brief) - who we are up against, how they pitch, where that breaks, where we win
  (`battlecard`), point for point (`harvey`), what they will say about us (`objections`), proof, how to open.
  Every claim about a competitor needs a source in the fact ledger. Other arcs: head to head, objection-led.
- **Workshop** (a working session) - why we are here, the plan for the day, how we will work (`do_dont`), what we
  know, the exercises (`exercise`), what we decided, who does what by when. Four minutes a slide: the room does
  something with each one. Other arcs: discovery, teach then do (`quiz`).
- **Launch** (a product launch or what's-new briefing) - the headline, why now, what is new (`whats_new`), the
  feature that matters most (`spotlight`), how it works, who it is for (`positioning`, `persona`), how to talk
  about it (`talk_track`), when and where. Other arcs: problem to product, demo-led.

Slide count: about 2 min/slide executive, 1.6 pitch, 1.0 keynote, 1.8 technical, 2.5 proposal, 2 review and
readout, 1.8 competitive, 4 workshop, 1.2 launch. When no duration is given: executive 10, pitch 12, keynote 12,
technical 12, training 14, proposal 14, review 12, readout 12, competitive 12, workshop 10, launch 12.

## 3. Headlines are takeaways

- State the conclusion, not the topic: "Legacy tools were built for a *slower world*", not
  "Legacy tools". QA flags generic labels ("Overview", "Architecture", "Our solution").
- Sentence case, no full stop on slide headlines (statements may use sentence punctuation).
- At most ~14 words, two lines. Accent 1-3 words with `*...*` - the words you would stress aloud.
- Read only the headlines in order: they must tell the whole story.

## 4. Choose the archetype from the shape of the idea

| The idea is... | Use |
|---|---|
| one number that carries the point | big_number (or ring_stats for a percentage) |
| 2-4 numbers proving one claim | stat_row / ring_stats |
| the whole argument | exec_summary |
| parallel parts of a framework | pillars (3) / capability_grid (4-8) |
| old way vs new way | comparison; the full turn of the story: before_after |
| change over time | timeline; future phases: roadmap |
| an ordered mechanism | process; a loop: cycle |
| a system and its parts | layers (stack), hub_spoke (platform), flow (data path), venn (convergence) |
| trade-offs between options | matrix / table |
| proof from a customer | quote (verbatim) / case_study (sourced outcomes) |
| a turning point or provocation | statement |
| what we need from you | cta |
| requirements and where each stands | criteria; what is in and out: scope; who does what: raci |
| what could go wrong and what holds it | risks |
| measures against their targets | kpi; one measure over time: trend; where it moved: waterfall |
| where a programme stands, part by part | status; by wave: waves |
| what a trial found and what to do | findings, then recommendation |
| us against an alternative | battlecard; capability by capability: harvey; their pushback: objections |
| something for the room to do | exercise, quiz, poll, breakout_groups; what it decided: decisions |
| what shipped | whats_new; one feature: spotlight |
| how an attack runs and where it stops | kill_chain; one rule: policy_rule; what happened: incident |
| who has a say | stakeholders; whom to call: contacts |

The rest of the 2.0 kinds, by the deck that needs them: `SKILL.md`, "The working slides".

Rhythm: alternate dense and sparse, dark and green, data and story. Avoid three of the
same archetype in a row (the selector and QA enforce this). A run of `build_step` slides is the
exception: it is one rollout told step by step, and QA counts it as one beat. One `before_after` per deck.
Statements lose force beyond roughly one in four slides.

## 5. Copy

- Cato voice: clear, calmly confident, decisive, human. Plain words; no hype, no fear.
- Slide text is for the audience, notes are for the speaker. Put the full sentence in
  notes, the essence on the slide. Executive and pitch slides target <= 70 words, keynote <= 35, launch 50,
  workshop 80, strategy, review and competitive 90, training and readout 100, technical and proposal 110. Well over
  the target fails the build; a little over warns. Slides that are read rather than glanced at get more room: a summary, a table or
  an options slide about 1.25 to 1.3 times the target, a findings ledger 1.3, a roadmap or day plan 1.15 (QA names the
  number it used). The count is the writer's own words from the spec, table-like lines included; the words a layout
  sets itself (column heads, tags, eyebrows, the source line) and bare numerals do not count.
- Use approved product names (see brand-system.md). Cato SASE Platform, Cato SPACE,
  Cato Client, Cato XDR, Cato Network Stories for XDR, Cato PoPs.

## 5a. Write like a person

Generated copy has a register people now spot at once. One tell is forgivable; three on a slide and the room
stops trusting the deck. QA reads every slide and the speaker notes for it (`voice.machine`, from
`scripts/cps/validate/voice.py`).

**A strong tell fails the build** (1.26): a stock word, an em dash, "not just X, but Y" and its family, a question
the next words answer, a stock opener, an emoji. A soft tell warns (a spaced hyphen is one: people type them too).
Fix both. Two ways out,
for words that are not yours to change:

- `voice: verbatim` on a slide: its words are quoted (an RFP requirement, a policy text, a customer's own slide).
- `meta.voice: source` on a deck: the whole deck restyles someone else's copy. Everything warns, nothing fails.

The rules, each with what to write instead:

- **Say the thing.** "Policies drift apart" beats "Ensures seamless policy alignment". If a sentence would fit
  any company's deck, it is not saying anything yet.
- **No "not just X, but Y".** Also no "isn't just", "it's not X, it's Y", "more than a", and no line that ends on
  ", not a bigger stack". The two-sentence version is the same tell: "The firewall isn't the perimeter. It's the
  bottleneck." Say what it is and let it stand: "The firewall is now the bottleneck."
- **No question-and-answer tricks.** "The result? Faster rollouts." is a tell, and so is "The result: faster
  rollouts." Write "Rollouts got faster."
- **No stock words:** seamless, robust, leverage, utilize, facilitate, unlock, empower, elevate, harness, streamline,
  holistic, synergy, transformative, revolutionize, groundbreaking, cutting-edge, best-in-class, world-class,
  paradigm, delve, embark, foster, pivotal, cornerstone, testament, underscore, myriad, journey, landscape,
  game-changing, future-proof, "in today's world", "in an era of", "when it comes to", "in order to", "plays a key
  role", "a wide range of", "actionable insights", "peace of mind", "now more than ever". `voice.py` lists each
  with the plain word to use.
- **Say how much.** "Significantly", "dramatically", "vastly" and "truly" stand where a number should be. Give
  the number, or make the claim plainly without the adverb.
- **No dashes as full stops.** An em dash, or a spaced hyphen, standing in for a full stop is the most visible
  tell. Use a full stop, a comma or a colon. Ranges ("Weeks 2-6") are fine.
- **Break the rule of three.** Lists of three adjectives and "one X, one Y, one Z" ladders read as machine
  rhythm, and so do three clipped sentences in a row ("Faster. Simpler. Safer.") and "No boxes. No tunnels. Just
  policy." Two strong items, or four real ones, are more believable. QA counts the headlines that carry a list of
  three and says when a quarter of the deck does. Keep the triads the brand owns (the Brand Hub's visibility,
  context and control).
- **No mirrored slogans.** "Less hardware. More coverage." and "Where networking meets security" are slogans, and a
  deck is not an advert. Say what changes and by how much.
- **No bold-label bullets.** "*Visibility:* see every flow" three times down a list is how a chatbot writes a list.
  Write the sentence: "Every flow is visible in one console."
- **No throat-clearing.** Cut "Imagine...", "Let's dive in", "Here's the thing", "Think of it as", "Introducing...",
  "It's time to", "Moreover,", "Overall," and "Ultimately,". No emoji on slides.
- **Plain verbs, short sentences, contractions where people would use them** ("don't", "it's"). Read the
  headline aloud: if no one would say it in a meeting, rewrite it.
- **Vary the shape.** Three headlines in a row built the same way ("X. *Y.*", "X: Y", "From X to Y", "Three
  ways...") read as a template, and QA says so; so does one shape carrying more than 40% of a deck, the same first
  word opening a third of the headlines, or most of them opening on an -ing verb ("Securing...", "Connecting...").
  Mix statements, questions the audience would ask, and plain claims.
- **Be specific to this audience.** Name their sites, their tools, their dates, the thing their CIO said. A line
  that names something only this customer has is a line nobody suspects a machine of writing.
- **What QA cannot judge.** The check catches patterns, not taste. Before delivery, read every headline in order
  and the notes aloud, as the presenter would. Anything you would not say to a customer's face, rewrite.
- The voice check covers English decks; for `meta.language` other than English it reminds you to read the copy
  aloud instead of raising false alarms.

## 6. Evidence and honesty

- Every statistic, quote, customer name and outcome comes from the fact ledger with a
  source and locator. Quotes are verbatim. Customer outcomes need a source.
- Never fabricate supporting evidence. If the source has no number, make the point
  qualitatively - a strong comparison or before/after beats an invented stat.
- Editorial additions (recommended next steps, framings like "eras") are facts with
  `assumption: true`; they are listed in the QA report.
- The audience cannot see the ledger, so an editorial addition is also marked where it is shown. Pick the lightest
  mark that does the job: a `source:` line ("Source: the presenter's framing of the product page"), a kicker
  ("Proposal"), a table `note`, or one sentence on the title slide when most of the deck is advice. A rating, a
  score or a ranking that nobody measured says so beside it ("Our judgement. Not measured.").
- Add a `source:` line on any slide showing data.
- Synthetic/demo content must say so on the slide.

## 7. Speaker notes

Add notes when presenting live: the transition sentence into the slide, the one thing
to say, and timing cues for builds ("click: the platform appears"). For Morph slides, tell
the presenter to let the motion land before speaking.
