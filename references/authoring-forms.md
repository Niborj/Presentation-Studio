# Authoring a new form (a layout an archetype can be dealt)

A **form** is one more way to draw an archetype's content: the same spec fields, another composition. Forms are
what keep two decks from looking alike, so the studio wants many of them, and each must be good enough that nobody
could tell which one was "the original".

A form written since 1.26 is a **plug-in**: one function in `scripts/cps/compose/archetypes/forms_<topic>.py`,
registered with `@form`. Nothing else changes: the chooser deals it wherever it fits, `variant: <name>` asks for it,
`./cps docs` lists it, and `python -m cps.formcheck` builds it in all fifteen looks.

Read `forms_data.py` first. It is the reference module: five table forms and two stat forms, each about 80 lines.

## 1. The contract

```python
from .base import BOTTOM, CW, L, R, Ctx, Motion, form, frame_motion, headline_and_kicker, source_line

@form("quote", "card", fits=lambda s: len(plain(s["text"])) <= 180)
def quote_card(spec: dict, ctx: Ctx):
    """One or two sentences that say what the form is and when it suits the content (this becomes its docs)."""
    rec = ctx.deck.add("quote", "Title Only")          # the archetype's own name, and the slide layout
    rec.meta["variant"] = "card"
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head = headline_and_kicker(rec, spec)       # draws kicker + headline (and the deck's frame mark)
    frame_motion(m, kicker, head)                       # their entrance
    ...draw, then animate...
    source_line(rec, spec.get("source"))
    return rec
```

- `@form(archetype, variant, fits=..., bold=False, once=False, original="classic")`
  - `fits(spec) -> bool`: **the form is dealt only where this is true.** It must be false for any content the form
    cannot hold: too many items, text that will not fit, a field the form does not draw. Compute it with the same
    measuring code the form draws with (see `_ledger_plan` in `forms_data.py`: one function plans, `fits` asks
    whether a plan exists, the form draws the plan).
  - `bold=True`: a theatrical form; the calm looks (Boardroom, Brief, Editorial) are never dealt it.
  - `once=True`: at most one per deck.
  - `original`: only for an archetype that had a single built-in layout and no variant name; it names that layout
    (see `stat_row` in `forms_data.py`, whose built-in is called `cards`).
- **Draw everything the spec gives.** Read the archetype's own function and its entry in `archetypes/__init__.py`
  (`required`, `optional`) and support the same fields. A field you do not draw must make `fits` false. Never drop
  content silently.
- Asked for by name with content it cannot hold, a form says why and hands the slide back:
  `return hand_back("table", spec, ctx, "table 'ledger' holds 2-6 rows of short cells; drawn as a grid")`
  (`from .base import hand_back`). It draws the archetype's original layout and records the slide as that. Never
  call the archetype's own function yourself: the slide would be recorded as your form.
- Give the module a `SAMPLES` dict: realistic specs for the form check, keyed by archetype or by
  `(archetype, variant)`. Two or three per form: short content, long content, optional fields on. Write them as a
  person would (see section 4).

## 1b. A whole new kind of slide (since 2.0)

When the content has a shape no archetype takes (a risk register, a quiz, a value bridge), write a new **kind**:
an archetype declared in a plug-in module with `@kind`. It joins the catalog, the docs, `archetype: auto` and the
form check with no other file touched. Put kinds in `kinds_<topic>.py` (drafts: `draft_<topic>.py`).

```python
from .base import BOTTOM, CW, L, R, Ctx, Motion, clamp_items, form, frame_motion, headline_and_kicker, kind, source_line

@kind("risks", group="narrative",
      purpose="Name the risks, how likely and how costly each is, and what holds it down.",
      use_when="A proposal, plan or review that has to show its risks were thought about. 3-6 risks.",
      required=["headline", "risks"], optional=["kicker", "note", "source"],
      limits={"risks": [3, 6], "title_words": 8, "mitigation_words": 16},
      motion="Rows rise one by one; each severity mark lights as its row lands.",
      original="register",                       # the name of the layout this function draws
      fits=lambda s: 3 <= len(s["risks"]) <= 6,  # what that layout holds (leave out if it holds everything)
      signature={"risks"},                       # the fields that identify the kind for `archetype: auto`
      aliases=("risk_register", "raid"))
def risks(spec: dict, ctx: Ctx):
    """One or two sentences on the layout: these become its docs, like a form's."""
    rec = ctx.deck.add("risks", "Title Only")
    ...
    return rec

@form("risks", "heat", fits=...)                 # a second layout of the same kind
def risks_heat(spec: dict, ctx: Ctx): ...
```

- The kind's own function is its first layout. It has nothing to hand a slide back to, so it must hold whatever
  the spec gives within the kind's `limits`: clamp longer lists with `clamp_items(items, lo, hi, ctx, "risks.risks")`
  (it warns) and step the type down. Its other forms hand back to it with `hand_back` as usual.
- Choose list field names nobody else uses (`risks`, `kpis`, `findings`): the `signature` must not be a subset of
  another archetype's fields. Check `SIGNATURES` and the catalog in `archetypes/__init__.py`.
- Do not record the variant yourself in the kind's own function: the deal records it. A `@form` still sets
  `rec.meta["variant"]`.
- `SAMPLES` are keyed by the kind's name, or by `(kind, form)` when a form needs content of its own, exactly as for
  forms. The first sample of each layout becomes its picture in the docs and its slide in the gallery.

## 2. Drawing: the canvas

Units are inches on a 13.333 x 7.5 slide. `L`=0.6 and `R`=12.733 are the margins, `CW` the width between them.
Content lives between y = 2.2 (under a two-line headline) and `BOTTOM` = 6.45; the source line and footer are below.

| call | what it draws |
|---|---|
| `c.panel(x, y, w, h, name=)` | a card **in the look's material** (glass, lifted, outline, metal, drafted, relief). Use it for every card. `signature.feature_panel(c, x, y, w, h, name=)` is the one lit, emphasised card on a slide; text on it is white |
| `c.text(x, y, w, h, text, name=, size=, min_size=, font_role=, color=, align=, anchor=, max_lines=, container=)` | text that steps down from `size` to `min_size` until it fits. `font_role`: `headline` (Archivo), `body`, `body_semibold`, `body_bold`. `container=panel.id` whenever it sits on a panel. `number=True` gives a numeral the look's number treatment. `*word*` in the text sets the accent |
| `c.ring(cx, cy, d, name=, color=, thickness=, role="diagram")` | the Cato Ring: always a perfect circle, returns a list (`[0]` is the ring). `kind="disc"` for a filled dot |
| `c.shape(prst, x, y, w, h, name=, fill=, role=, adj=, fill_raw=, line_raw=, effects_raw=)` | any preset shape. `fill=` a palette colour is shaded for you. For your own gradient pass `fill_raw=fx.linear([...])` or `fx.radial([...])` |
| `c.arc`, `c.custom_shape`, `c.line`, `c.picture`, `c.raised`, `c.pressed` | see `canvas.py` |
| `living.link(c, path, name=)` + `living.packets(c, m, path, name=)` | a connector with light running along it. **Every line that joins two things in a diagram is drawn this way** (paths: `living.Path.line`, `living.s_curve`, `living.bow`, `living.fillet`, `living.arc`, `living.circle`) |

Colours come from the surface palette, never literals: `c.s["text"]`, `["text_secondary"]`, `["text_muted"]`,
`["brand"]` (Cato Green), `["accent"]` (Highlight Green on dark), `["panel"]`, `["rule"]`, `["risk"]`;
`c.accent_text` for small accent words (it deepens on white); `c.dark` tells you the surface.
`fx.glow`, `fx.shadow`, `fx.effects(...)` build effects.

Motion: `m.add(el, kind, trigger, delay=, dur=, level=)` with kinds `fade`, `float_up`, `zoom_fade`, `wipe`
(`direction=`), `wheel`; trigger `"after"`, `"with"`, or `m.step` (a click in click mode, else after previous).
`m.stagger(els, kind, gap=)` for a run. `level="subtle"` marks the few effects that survive the calm motion setting:
give it to the build that carries meaning. Text the audience must read first is never held back behind a build.

## 3. The rules a form must meet

These are checked by QA where they can be, and by eye where they cannot (`references/visual-design-rules.md`).

1. **Nothing flat.** No `fx.solid`, no `<a:solidFill>` fills on shapes. Cards are `c.panel`; fills are shaded
   (`fill=`) or gradients; a rule is a thin gradient bar that fades at its ends (`_hairline` in `forms_data.py`).
2. **Alive.** A diagram's links carry light (`living.link` + `living.packets`); never a bare `c.line` between nodes.
   At least one thing on the slide keeps moving at standard motion where the form is a diagram.
3. **The Ring is a circle.** Never stretched, never four curled arms in rotational symmetry, never clip-art.
4. **Text is at least 10.5 pt** (`min_size=10.5` at the lowest), and body text mostly 13-17 pt. A form that would
   need smaller text does not fit: say so in `fits`.
5. **Fill the frame.** The composition is centred in the content area or spans it; no slide that ends halfway down.
6. **One emphasis.** At most one lit `feature_panel` (or one glowing element) per slide.
7. **Fifteen looks.** Dark, light, green, glass, outline, metal, drafted, relief, and Cato Official's flat colour:
   use `c.panel`, `c.s[...]` and `c.dark`, and it will hold. Do not test `look.name`; test `c.strict` only to drop
   light or effects the Hub does not draw.
7a. **Rings (2.1).** Draw every ring with `c.ring()`. `role="ring"` or `"backdrop"` is the brand Ring: it comes out
   flat Cato Green in the official proportion whatever colour you pass, so set it only where `c.ring_ok` (never on a
   green surface) and never crop its centre off the slide. A ring-shaped mark in a diagram is `role="diagram"`: its
   own palette colour, flat, band at most 12% of its diameter. Nothing around the Ring: no echo, halo, bezel or glow.
   QA `brand.ring` fails the rest.
8. **Names.** Every element has a readable `name=` ("Card 2 Title"). Do not start names with `!!` (that is Morph's
   pairing prefix; the deck adds it).
9. **The deck's DNA is honoured for free** when you use `c.panel` (corner style) and `headline_and_kicker` (frame
   mark). For your own rounded rectangle use `c.radius()`.
10. **Different on purpose.** A form earns its place by being a different composition: another reading order,
    another geometry, another thing that moves. The same cards with a new border are not a form.

## 3b. What review keeps finding

Independent reviewers read every plug-in layout in all fourteen looks before 1.26 and 2.0 shipped. No layout
failed on clipped text. They failed on these, so check each before you call a layout done:

1. **Half-empty cards.** A card is as tall as its words need, plus padding. If the content is short, make the type
   larger or the card shorter, and centre the group in the content area. Never a title at the top of a tall card
   with nothing under it.
2. **Short content must still fill the slide.** Two items are the hardest case: scale them up (type, marks,
   spacing) until the composition spans the frame. A small island in the middle of the slide reads as a template.
3. **The block starts at the headline's margin.** A composition narrower than the content area is either centred
   on purpose (a single hero object) or starts at `L`, under the headline. A list floating 3in in from the left
   under a left-aligned headline looks like a mistake.
4. **Like things alike.** Icons on every item or on none (give the rest numbered Rings, never a stand-in mark on
   just the items without an icon). One node size per role. One ink. Equal gaps between siblings; an emphasised
   card may be lit, never wider than the margins or pushed out of the rhythm.
5. **Nothing that leads nowhere.** A rail, tick or connector must join two things. A line that runs on past the
   last node, or to an empty rail, reads as a column that failed to render.
6. **Lights at rest.** `living.packets` sit on their line when the slide is still (PDF, edit view). Keep them off
   short links (under 1in), pass `avoid=` the boxes of nearby labels and nodes, and never let one rest against a
   node, under a caption or between two stations where it reads as an extra stop. A resting sweep (`living.beam`)
   must rest where it is invisible or where emphasis belongs, never as a stripe on the first item.
7. **Headings on one line across siblings.** If one card's title wraps and its neighbour's does not, fit them all
   at one size and reserve the same title height in every card, so the text under them lines up.
8. **Every field or none.** If only some items carry an optional field (a metric, a note), either the layout
   closes the gap for the others or `fits` turns the slide away. A column that is empty on two rows of three is a
   hole.
9. **Text wraps at the card's width.** Give text the full inner width of its card; a paragraph that wraps at 60%
   of the card leaves a ragged empty third.
10. **Badges read on every surface.** A white pill on a white slide disappears: draw tags and "our pick" marks
    with a brand fill and ink from `c.ink(fill)`.
11. **Clear of the source line and the background.** Content ends at `BOTTOM`; shadows included. In looks with a
    drawn background (Pulse, Momentum) put text on panels or keep it large: small text straight on the backdrop
    crosses the arcs.

## 4. Sample copy

The samples are what people see in the gallery, and the voice check reads them. Write short, concrete, human
sentences: no em dashes, no "not X, but Y", no triads of abstract nouns, no "seamless / robust / leverage /
unlock". Numbers in samples are placeholders; the form check gives every sample slide a fact so the number ledger
stays quiet. Use real Cato product names only as they are written in `references/brand-system.md`.

## 5. Check it

```bash
cd scripts
CPS_SKIP_POWERPOINT=1 ../.venv/bin/python -m cps.formcheck quote            # every plug-in form of `quote`, all 15 looks
../.venv/bin/python -m cps.formcheck quote:card --looks signal,daylight,relief --render --out /tmp/quote-card
```

The first must print `clean`: no QA warning, no composer note, no fallback. The second renders through PowerPoint
and writes `slide-contact-sheet.png` per look, with full-size slides in `presentation-source/renders/`. **Look at
them.** QA proves a form is sound; only your eye says whether it is handsome. Check a dark look, a light look and
Relief at least, and check the longest sample: that is where forms break.

While a module is being written, name it `draft_<topic>.py` and load it with `CPS_DRAFT_FORMS=draft_<topic>` in
front of the commands above. Decks never see a draft. Rename it `forms_<topic>.py` when it is clean.

Then add a test to `tests/test_forms.py` if the form has a rule worth pinning (the parametrised test there already
builds every plug-in form in every look), and run `./cps docs` to regenerate `references/archetypes.md`.
