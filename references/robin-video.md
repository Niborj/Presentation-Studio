# Robin-Video in PowerPoint

Robin-Video (the `/robin-video` skill) turns Cato documents into social videos with HyperFrames. Its kit (`assets/kit/cato.css`, `cato-motion.js`) and its delivered videos define a Cato motion-graphics language people already see on LinkedIn. The studio rebuilds that language natively in PowerPoint, so a deck and a video from the same document feel like one campaign.

Sources studied:
- the kit and its scene archetypes (`references/scene-archetypes.md` in the robin-video skill);
- three delivered videos in `Social Creator Skill/robin-video-output/`, sampled every 2 s.

Nothing is copied from those projects into decks: the elements are re-implemented as native shapes and effects.

## What carries over

| Robin-Video element | In the studio (native, editable) | Where |
|---|---|---|
| Ring super-graphics: giant tone-on-tone open rings cropped by the frame (`.ring--super`) | Retired in 2.1 (the Brand Hub keeps the Ring Cato Green, never a tone-on-tone ghost). What remains: the giant Cato Green Ring of the Pulse title, and the Ring cropped by the right edge beside a ring list | Pulse title, `ring_list` |
| Backgrounds `.bg-pine`, `.bg-green`, `.bg-dark` (the Hub neutral gradient) | Surfaces `pine` (002C28) and `charcoal` (474747 to 000000), alongside `green` and `dark` | `tokens.json`; Pulse alternates pine and charcoal by chapter |
| Hook: headline anchored low under a giant Ring | Hero variant `super`: the hero Ring *is* the super-graphic, so Morph carries it to the next Ring | Pulse title and closing |
| Masked word rise (`CatoMotion.rise`) | Effect `rise_word`: Wipe From Bottom iterated by word, so each word rises from its own baseline | Statements and hero headlines in all looks except Momentum (letters) and Editorial (fades) |
| Stat scene: number inside a Ring, Highlight arc drawn to the value | `big_number` gauge: track, arc wheeling to the percentage, gradient number inside | Automatic for % values in Pulse; `gauge: true` anywhere |
| `list`: open-ring bullets drawn along a rail | Archetype `ring_list` | All looks |
| Unit chart ("each dot is one false alarm") | Archetype `dot_matrix`: the whole grid is one custom freeform; lit dots fill in like a queue | All looks |
| Latency and false-positive range charts | Archetype `range_bars`: Cato's range lit and wiped in from its minimum | All looks |
| `doc`: a real page with a Highlight frame and a tag | Archetype `source_page`; `./cps ingest` renders PDF pages to `pages/` | All looks |
| Chapter eyebrow ("02 · HOW THE ENGINE WORKS") | Automatic kicker on content slides inside a chapter, named `!!Chapter k` so the section title Morphs into it | All decks with sections |
| Progress bar along the bottom edge | `!!Progress`: a thin glowing line whose length is the share of the story told | All decks of four or more slides |
| Iris transition (the Ring opening) | The Circle transition on hero, section, opening and closing cuts | Pulse vocabulary (Aurora uses it for sections) |
| Cards (dark containers, thin white rim) and the CTA pill | Glass panels and shaded, lit pills (nothing flat; see `visual-design-rules.md`) | All looks |

## What does not carry over

- **Count-ups.** PowerPoint cannot animate a number's value; the number zooms in instead.
- **Burned-in captions.** Speaker notes carry the narration.
- **Music, SFX and voice.** A deck is presented live.
- **Ken Burns on long pages.** `source_page` uses a gentle zoom-in plus the frame landing.
