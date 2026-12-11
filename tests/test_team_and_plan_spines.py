"""1.25.1: the two plainest templates in the gallery come alive. A team row was three portraits with nothing between
them; a plan of rows was a list with a button under it. Now a lit rail joins each portrait to the next with light
running along it, and a lit spine runs the plan down from ring to ring into the ask. Synthetic content only."""
import re

from cps import build as B

PEOPLE = [{"name": "Alex Moreno", "role": "Account Executive"}, {"name": "Sam Patel", "role": "Sales Engineer"},
          {"name": "Jo Lindqvist", "role": "Customer Success"}]
STEPS = [{"title": "Map today's stack", "owner": "Architecture", "when": "Week 1"},
         {"title": "Pilot two sites", "owner": "Network team", "when": "Weeks 2-6"},
         {"title": "Plan the retirement path", "owner": "CISO office", "when": "Week 8"}]


def _slide(spec, look="obsidian"):
    deck, _, _ = B.compose({"meta": {"title": "Spines", "mode": "pitch", "look": look},
                            "slides": [{"archetype": "title", "headline": "Spines"}, spec]})
    return deck.slides[1]


def _names(rec):
    return {e.name: e for e in rec.canvas.elements}


def test_a_team_row_is_joined_by_lit_rails():
    for look in ("obsidian", "daylight"):
        rec = _slide({"archetype": "team", "variant": "row", "headline": "The team behind *your account*", "people": PEOPLE}, look)
        els = _names(rec)
        rails = [els[f"Team Rail {k}"] for k in (1, 2)]
        rings = [els[f"Person {k} Ring"] for k in (1, 2, 3)]
        for k, rail in enumerate(rails):              # each rail runs between two rings, touching neither
            assert rings[k].x + rings[k].w < rail.x and rail.x + rail.w < rings[k + 1].x
        assert any("Team Light" in n for n in els)
        assert any(n.endswith("Halo") for n in els) == (look == "obsidian")       # rings breathe on dark only


def test_six_across_needs_no_rails():
    six = PEOPLE + [{"name": "Kim Okafor"}, {"name": "Lee Chan"}, {"name": "Ana Silva"}]
    els = _names(_slide({"archetype": "team", "headline": "Six people, *one account*", "people": six}))
    assert not any(n.startswith("Team Rail") for n in els)


def test_a_plan_runs_down_its_spine_into_the_ask():
    rec = _slide({"archetype": "cta", "variant": "rows", "headline": "Three steps to *start*", "steps": STEPS,
                  "ask": "Decision today: approve the pilot"})
    els = _names(rec)
    paths = [els[f"Step {k} Path"] for k in (1, 2, 3)]
    ask, ring = els["Ask"], els["Step 3 Ring"]
    assert ring.y + ring.h < paths[2].y and abs(paths[2].y + paths[2].h - ask.y) < 0.06     # the last runs into the ask
    rules = [els[f"Step {k} Rule"] for k in (1, 2)]
    assert all(r.x > ring.x + ring.w for r in rules)                                         # the ring column is clear
    assert any("Step 3 Light" in n for n in els)
    no_ask = _names(_slide({"archetype": "cta", "variant": "rows", "headline": "Three steps", "steps": STEPS}))
    assert "Step 3 Path" not in no_ask and "Step 2 Path" in no_ask


def test_each_pillar_mark_carries_its_own_light():
    """The rows of pillars: each concentric mark lights one ring (outer, middle, inner), and a point of light now
    circles that ring, so the marks are alive and tell the pillars apart."""
    pills = [{"title": t, "text": "Synthetic text for the pillar."} for t in ("Visibility", "Context", "Control")]
    els = _names(_slide({"archetype": "pillars", "variant": "rows", "headline": "Three *pillars*", "pillars": pills}))
    for i in (1, 2, 3):
        lights = [e for n, e in els.items() if f"Pillar {i} Light" in n]
        outer = els[f"Pillar {i} Ring 1"]
        assert lights, i
        cx, cy = outer.x + outer.w / 2, outer.y + outer.h / 2
        for e in lights:                                       # it rides inside the mark, not out on the slide
            assert abs(e.x + e.w / 2 - cx) <= outer.w / 2 and abs(e.y + e.h / 2 - cy) <= outer.h / 2


CHAPTERS = ["Why the network got in the way", "What one platform changes", "What we ask of you"]


def test_an_agenda_is_one_journey():
    """1.25.2: the list agenda's rings stood apart. A spine now joins each ring to the next, touching neither, and
    light runs the stretches long enough to read as moving; the rings breathe on dark."""
    for look in ("obsidian", "daylight"):
        els = _names(_slide({"archetype": "agenda", "variant": "list", "headline": "Today", "items": CHAPTERS}, look))
        rings = [els[f"Agenda {k} Ring"] for k in (1, 2, 3)]
        for k in (1, 2):
            rail = els[f"Agenda {k} Path"]
            assert rings[k - 1].y + rings[k - 1].h < rail.y and rail.y + rail.h < rings[k].y
        assert any("Agenda 1 Light" in n for n in els)
        assert any(n.endswith("Halo") for n in els) == (look == "obsidian")


def test_a_you_are_here_agenda_lights_the_way_to_its_chapter():
    from lxml import etree
    rec = _slide({"archetype": "agenda", "variant": "list", "headline": "Next", "items": CHAPTERS, "active": 2}, "daylight")
    els = _names(rec)
    lit, ahead = (etree.tostring(rec.canvas._find(els[f"Agenda {k} Path"].id)).decode() for k in (1, 2))
    assert re.findall(r'srgbClr val="(\w+)"', lit) != re.findall(r'srgbClr val="(\w+)"', ahead)   # lit so far, not ahead
    assert [n for n in els if n.endswith("Halo")] == ["Agenda 2 Ring Halo"]
    assert any("Agenda 1 Light" in n for n in els) and not any("Agenda 2 Light" in n for n in els)
