# Cato Presentation Studio

Ask Claude for a deck and get a finished, on-brand, animated PowerPoint back. You bring the idea or the source
documents. The studio plans the story, writes the slides, draws them as native PowerPoint shapes you can edit,
animates them, and checks its own work in PowerPoint before it hands the file over.

It is a Claude Skill for Cato Networks employees. You do not need to know how to code to use it.

![Fifteen looks](templates/looks/overview.png)

## What you can ask for

Open Claude Code in a folder that has this skill and type what you need, the way you would brief a designer:

- "Turn this report into a ten-slide executive briefing for a CFO."
- "Build a customer pitch for a retailer with 400 stores moving off MPLS. Twenty minutes."
- "Make a keynote on security at machine speed. Bold, lots of motion."
- "Restyle this old deck to the 2026 brand. Keep every screenshot."
- "Here is our RFP answer in Word. Give me the slides to present it."
- "The pilot finished on Friday. Build the readout for their steering group."
- "Use the Cato Official template. Marketing will check it against the brand guidelines."
- "Cato Official in light mode, on white, for a printed pre-read."
- "I need a QBR for this account. The numbers are in the spreadsheet."

You can attach PDFs, Word files, PowerPoint decks, spreadsheets, Markdown, screenshots and photos. Claude reads
them, keeps track of where every number and quote came from, and never invents statistics or customer outcomes.

## Twelve kinds of deck

Say what the deck is for and the studio picks the kind. Each kind has its own story shapes, its own pace and
its own slides, so a proposal does not read like a keynote with the lights turned down.

| kind of deck | when to ask for it | what it is built around |
|---|---|---|
| Executive briefing | a board or C-level audience with little time | the answer first, then the reasons |
| Customer pitch | a first or second meeting | their situation, what changes, proof, the next step |
| Keynote | a stage, an event, an all-hands | one idea per slide, big type, motion |
| Strategy | an internal decision | the options, a recommendation, owners |
| Technical briefing | architects and engineers | the design revealed a part at a time |
| Training | enablement and onboarding | a concept, a walkthrough, a check, a recap |
| Proposal | answering an RFP or RFI | each requirement and how you meet it, scope, risks, who does what |
| Review | a QBR or an account review | the numbers against target, what moved them, what is next |
| Readout | the end of a pilot, proof of concept or assessment | the verdict, the evidence, the recommendation |
| Competitive brief | preparing a team to sell against an alternative | where you win, point for point, what they will say |
| Workshop | a working session with a customer or a team | exercises with timings, decisions, owners |
| Launch | a new product or a what's-new briefing | what shipped, the feature that matters, how to talk about it |

## What you get back

| file | what it is |
|---|---|
| `presentation.pptx` | the deck: editable, animated, ready to present |
| `presentation-preview.pdf` | a PDF of every slide, for a quick look or a pre-read |
| `slide-contact-sheet.png` | all slides on one page |
| `qa-report.md` | what was checked, what was assumed, anything to confirm before you present |
| `presentation-source/` | everything needed to rebuild or change the deck later |

Every shape, chart and line of text in the deck is a real PowerPoint object. Click on anything and change it.

## No two decks alike

A deck that looks like last week's deck reads as a template. The studio works to avoid that:

- **Fifteen looks.** Fourteen are complete art directions: Obsidian for boards, Aurora for pitches, Momentum
  for keynotes, Signal for architecture, Daylight for strategy, Boardroom for banks, Brief for pre-reads, and
  seven more. Claude picks one that suits your audience and that your recent decks did not use. The fifteenth,
  **Cato Official**, is the Brand Hub with nothing added; Claude uses it only when you ask for it.
- **Many layouts per slide type.** There are 133 kinds of slide and 372 ways to draw them. A roadmap can be a
  track, a winding road, a racetrack or a dial. A table can be a grid, a ledger, a scorecard or a set of
  cards. A risk register can be cards or a heat map, a requirement list a sheet of ticks or a row of gates. Each deck is dealt its own set of layouts, chosen from the ones that fit your content and away from
  the ones your last decks used. Build the same outline twice in a row and every slide with more than one
  layout to choose from is drawn a different way the second time.
- **A manner of its own.** Each deck also gets its own corner style, its own mark beside the headline, its
  own way of showing progress and its own title composition, and keeps them on every slide.
- **It remembers.** The studio keeps a short history of what it built, so the next deck opens differently,
  runs in a different order and is drawn differently.
- **It stays put while you edit.** Ask for a copy change and the layouts do not move. Ask for "a different
  take" and Claude deals the deck a new hand.

The words get the same care. Slides are written the way a person talks to a customer: plain verbs, short
sentences, specifics from your material. The studio checks every line for the phrasing people now recognise
as machine-written, and will not call a deck ready while any of it remains.

## Things you can say to steer it

| you say | what happens |
|---|---|
| "Use the Boardroom look" | restyles the same deck in another look |
| "Give me a different take" | same story, new layouts and style choices |
| "Make slide 6 a timeline" | changes how one idea is drawn |
| "Keep slide 9 exactly as it is" | pins that slide's layout |
| "Shorter. Twelve slides." | replans the story to fit |
| "This is for a bank" | calmer motion and light, fewer effects |
| "Use the Cato Official template" | the Brand Hub exactly: Black, White, Cato Green, the flat Ring, Archivo and Inter, plain fades |
| "Cato Official, light mode" | the same on White slides; dark mode (Black) is the default |
| "Add speaker notes" | notes written to be spoken, per slide |

## Install (macOS, once)

You need a Mac, Python 3.11 or newer, and Microsoft PowerPoint. PowerPoint is what lets the studio render
the slides and check the animation; without it you still get a deck, with fewer checks.

```bash
brew install cairo
```

```bash
cd .claude/skills/cato-presentation-studio
```

```bash
./setup.sh
```

Setup takes a few minutes. It installs the brand fonts (Archivo and Inter) for your user, prepares the base
template and runs a self-test. The first time a deck is built, macOS asks whether Claude may control
PowerPoint. Say yes.

If you would rather not touch a terminal, ask Claude: "Set up the Cato Presentation Studio skill." It will
run the same steps and tell you when it needs you.

## If something looks wrong

- **PowerPoint asks for file access, or nothing renders.** Open System Settings, Privacy & Security,
  Automation, and allow your terminal or Claude to control Microsoft PowerPoint.
- **Fonts look off on another computer.** The deck uses Archivo and Inter. They are in `assets/fonts/`;
  install them on the presenting machine, or present from the PDF.
- **A slide is too busy.** Say so. Claude will split it or pick a layout that holds less.
- **The QA report says NEEDS FIXES.** Ask Claude to fix what the report lists. It should not hand you a deck
  in that state without telling you why.

## For contributors

Everything Claude needs is in `SKILL.md`, which points into `references/`. The pieces:

```
SKILL.md                 entry point for Claude
references/              brand, design, storytelling, animation, variety, archetypes, spec, architecture
assets/                  tokens, logos, ring, fonts, icons, plates (generated light and depth imagery)
templates/official/      the approved Cato 2026 template (internal - do not publish)
templates/base/          the base template generated from it
templates/archetypes/    a rendered preview of every slide type and layout
templates/looks/         a preview of every look
scripts/cps/             ingest, plan, compose, animate, render, validate, build
tests/                   pytest suite, PowerPoint-authored golden fixtures, calibration data
examples/                gallery (every slide type), three benchmark decks with sources, one story in every look
```

The command line, for when you want to drive it yourself:

```bash
./cps plan --mode pitch --minutes 20
```

```bash
./cps build deck.yaml --out out
```

```bash
./cps build deck.yaml --out out --reshuffle
```

```bash
./cps forms
```

```bash
./cps test
```

`plan` suggests a story shape, a look and slide types your recent decks did not use. `build` writes the five
outputs. `--reshuffle` deals the deck new layouts. `forms` checks every plug-in layout in every look.

**Adding a layout** is one function in one file: see `references/authoring-forms.md`. A new layout joins the
rotation as soon as its file exists, and `./cps forms` tells you whether it is clean in all fifteen looks.
`references/variety.md` explains how layouts and style choices are dealt, and `CHANGELOG.md` has the history.

**Sharing a history.** Point `CPS_HISTORY` at a shared file and a whole team's decks steer away from each
other's, not only from their own.

## Licensing and data

Code: internal Cato use. Fonts: SIL OFL 1.1 (licences alongside). Logos, template, Brand Hub text and
icons: Cato proprietary. Keep this repository private; do not upload its contents to third-party services
or public repositories. Third-party libraries: see `requirements.txt` (MIT/BSD/Apache, CairoSVG LGPL-3.0
as a library). Nothing in the pipeline sends your content off your machine.
