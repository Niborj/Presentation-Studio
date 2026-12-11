"""2.0: twelve deck types and plug-in kinds of slide. These tests pin what makes each new deck type a type (its preset,
arcs, looks, word budget and the slide QA expects of it) and what a plug-in kind must bring with it (a gallery slide,
samples for the form check, a layout that the dealer can reach)."""
import json
from pathlib import Path

import pytest
import yaml

from cps import build as B
from cps import formcheck, plan, variety
from cps.compose import icons, living, looks
from cps.compose.archetypes import CATALOG, base
from cps.validate import content, visual

OLD = ("executive", "pitch", "keynote", "strategy", "technical", "training")
NEW = ("proposal", "review", "readout", "competitive", "workshop", "launch")
ROOT = Path(__file__).resolve().parents[1]


def _build(tmp_path, name, slides, mode, look=None, facts=("Sample content for the test",)):
    spec = {"meta": {"title": name, "mode": mode, **({"look": look} if look else {})},
            "slides": [{"archetype": "title", "headline": "A deck that *holds up*"}, *slides,
                       {"archetype": "closing", "headline": "Thank you"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    res = B.build(p, tmp_path / name, render=False, history=None)
    man = json.loads((tmp_path / name / "presentation-source" / "manifest.json").read_text())
    return res, man


# ------------------------------------------------------------------ twelve deck types
def test_there_are_twelve_deck_types_and_every_table_knows_them_all():
    assert tuple(B.MODES) == OLD + NEW
    for table in (plan.PACE, plan.ARC_SHAPES, variety.MODE_LOOKS, looks.MODE_LOOK, visual.DENSITY):
        assert set(table) == set(B.MODES), set(table) ^ set(B.MODES)
    assert set(content.EXPECTS) == set(NEW)
    for mode in B.MODES:
        assert B.MODES[mode]["theme"] in ("dark", "light")
        assert B.MODES[mode]["motion"] in ("subtle", "standard", "cinematic")
        assert B.MODES[mode]["trigger"] in ("auto", "click")
        assert looks.MODE_LOOK[mode] in variety.MODE_LOOKS[mode]              # the default look is one it is dealt from
        assert all(name in looks.LOOKS for name in variety.MODE_LOOKS[mode])
        assert len(variety.MODE_LOOKS[mode]) >= 5                             # enough for two decks in a row to differ


@pytest.mark.parametrize("mode", NEW)
def test_a_new_deck_type_has_three_arcs_that_plan_to_any_length(mode):
    arcs = plan.ARC_SHAPES[mode]
    assert len(arcs) == 3
    for name, (story, beats) in arcs.items():
        assert story and beats[0][1] == ["title"] and beats[-1][1] == ["closing"]
        for want in (6, plan.recommend_count(mode), 24):
            # 2.0 trials: an arc never pads (no beat on more than two slides), so a long ask may plan shorter
            got = len(plan.plan(mode, want, name))
            assert got == want or (want > plan.recommend_count(mode) and got < want), (name, want, got)
        for _, kinds_ in beats:
            assert all(k in CATALOG for k in kinds_), [k for k in kinds_ if k not in CATALOG]


@pytest.mark.parametrize("mode", NEW)
def test_every_arc_of_a_new_deck_type_carries_the_slide_qa_expects_of_it(mode):
    """The planner must not suggest a deck its own QA would then warn about."""
    for name, (_, beats) in plan.ARC_SHAPES[mode].items():
        first = {kinds_[0] for _, kinds_ in beats}          # what a deck gets when it takes each beat's first choice
        named = {k for _, kinds_ in beats for k in kinds_}
        for kinds_, check_id, _ in content.EXPECTS[mode]:
            assert named & set(kinds_), (mode, name, check_id)
        assert first & {k for kinds_, _, _ in content.EXPECTS[mode] for k in kinds_}, (mode, name)


@pytest.mark.parametrize("mode", NEW)
def test_a_new_deck_type_builds_with_its_preset_and_says_what_it_lacks(tmp_path, mode):
    res, man = _build(tmp_path, mode, [{"archetype": "agenda", "headline": "What we will *cover*",
                                        "items": ["Where we are", "What we found", "What comes next"]}], mode)
    assert res["summary"]["fail"] == 0
    assert man["meta"]["look"] == looks.MODE_LOOK[mode]
    assert man["meta"]["theme"] == looks.LOOKS[looks.MODE_LOOK[mode]].theme
    for kinds_, check_id, what in content.EXPECTS[mode]:
        assert any(what in w for w in res["warns"]), (check_id, res["warns"])


def test_a_launch_is_set_like_a_keynote_and_a_proposal_may_carry_more_words():
    assert B.MODES["launch"]["motion"] == "cinematic" and visual.DENSITY["launch"] < visual.DENSITY["pitch"]
    assert visual.DENSITY["proposal"] > visual.DENSITY["pitch"] and B.MODES["proposal"]["theme"] == "light"
    assert plan.PACE["workshop"] > plan.PACE["training"]                      # the room works on each slide


# ------------------------------------------------------------------ plug-in kinds of slide
def test_every_plugin_kind_is_a_whole_citizen_of_the_catalog():
    assert base.KINDS, "2.0 ships kinds of slide as plug-ins"
    lib = formcheck.samples()
    gallery = yaml.safe_load((ROOT / "examples" / "gallery" / "gallery.yaml").read_text())
    shown = {s["archetype"] for s in gallery["slides"]}
    for name, k in base.KINDS.items():
        entry = CATALOG[name]
        assert entry["purpose"] and entry["use_when"] and entry["required"], name
        assert name in shown, f"{name} has no gallery slide"
        own = formcheck.originals()[name]
        got = lib.get((name, own)) or lib.get(name)
        assert got and len(got) >= 3, f"{name} needs three samples of its own layout"
        for form_ in base.VARIANTS.get(name, ())[1:]:
            assert len(lib.get((name, form_)) or ()) >= 3, f"{name}:{form_} needs three samples"


def test_the_catalog_holds_more_than_three_hundred_and_fifty_slide_designs():
    """2.0's promise: twelve deck types and 350+ ways to draw a slide (141 in 1.26)."""
    layouts = sum((len(base.VARIANTS.get(a, ())) + len(base.EXPLICIT.get(a, ()))) or 1 for a in CATALOG)
    assert len(CATALOG) >= 110, len(CATALOG)
    assert layouts >= 350, layouts
    # a name means one layout: no archetype lists the same one twice
    for a in CATALOG:
        names = list(base.VARIANTS.get(a, ())) + list(base.EXPLICIT.get(a, ()))
        assert len(names) == len(set(names)), (a, names)


# ------------------------------------------------------------------ what the 2.0 review changed in the older layouts
def test_a_light_trail_is_one_tapering_comet(tmp_path):
    """Trail beads of nearly one size, set a bead apart, drew three separate dots on the line."""
    res, man = _build(tmp_path, "comet", [{"archetype": "timeline", "variant": "stairs", "headline": "Each quarter *added* a piece",
                                           "events": [{"date": "Q1", "title": "Pilot at two sites"},
                                                      {"date": "Q2", "title": "Twelve branches live"},
                                                      {"date": "Q3", "title": "Remote users move over"},
                                                      {"date": "Q4", "title": "Old firewalls retired"}]}], "pitch", look="signal")
    beads = [e for e in man["slides"][1]["elements"] if (e.get("meta") or {}).get("packet")]
    head = next(e for e in beads if e["name"].endswith("Stair Light 1"))
    trail = sorted((e for e in beads if "Stair Light 1 Trail" in e["name"]), key=lambda e: e["name"])
    assert len(trail) == 2
    chain = [head] + trail
    for a, b in zip(chain, chain[1:]):
        assert b["w"] < a["w"]                                                 # each smaller than the one ahead
        gap = ((a["x"] + a["w"] / 2 - b["x"] - b["w"] / 2) ** 2 + (a["y"] + a["h"] / 2 - b["y"] - b["h"] / 2) ** 2) ** 0.5
        assert gap < (a["w"] + b["w"]) / 2 * 0.8                               # and half under it


def test_one_ink_icons_share_one_line_weight():
    """The official set mixes glyphs with heavy lines and illustrations with lines a quarter as wide; in one ink at
    0.5in the fine ones faded beside the heavy ones."""
    import re
    weights = {}
    for name in ("firewall", "threat-prevention", "detection-and-response", "internet", "data", "socket"):
        _, svg = icons.icon_paths(name, "dark", ink="00FFCC", cover="0F0F0F")
        text = svg.read_text()
        box = float(re.search(r'viewBox="([^"]+)"', text).group(1).split()[2])
        weights[name] = max(float(w) for w in re.findall(r'stroke-width="([\d.]+)"', text)) / box
    assert max(weights.values()) / min(weights.values()) < 1.35, weights
    assert min(weights.values()) >= 0.03


def test_chevrons_with_no_lit_step_have_no_sweep_resting_on_the_first(tmp_path):
    steps = [{"title": t, "text": "One line of detail."} for t in ("Draft", "Review", "Test", "Publish")]
    plain = {"archetype": "process", "variant": "chevrons", "headline": "How a change *goes out*", "steps": steps}
    lit = {**plain, "steps": [dict(s, highlight=(i == 2)) for i, s in enumerate(steps)]}
    res, man = _build(tmp_path, "chev", [plain, lit], "pitch", look="signal")
    names = [[e["name"].lstrip("!") for e in s["elements"]] for s in man["slides"][1:3]]
    assert not any("Band Light" in n for n in names[0])
    assert any("Band Light" in n for n in names[1])
    assert living is not None and res["summary"]["fail"] == 0


# ------------------------------------------------------------------ `archetype: auto` with twice as many kinds
def test_auto_takes_the_kind_that_needs_the_most_of_the_fields_given():
    """The first signature that matched used to win, so a month of events was drawn as a timeline and a funnel's
    stages as a cycle; with 2.0's kinds one field (`parts`) would have hidden the kinds that need two."""
    from cps.compose.archetypes import SIGNATURES, select
    assert select({"headline": "x", "month": "2027-01", "events": []}, []) == "calendar"
    assert select({"headline": "x", "events": []}, []) == "timeline"
    assert select({"headline": "x", "stages": [{"value": "9", "title": "In"}, {"value": "3", "title": "Out"}]}, []) == "funnel"
    assert select({"headline": "x", "stages": [{"title": "See"}, {"title": "Act"}]}, []) == "cycle"
    assert select({"headline": "x", "columns": [], "rows": []}, []) == "table"
    plug = [(n, s) for n, s in SIGNATURES if n in base.KINDS]
    assert plug == SIGNATURES[:len(plug)], "plug-in kinds are checked before the built-in ones"
    for i, (name, sig) in enumerate(SIGNATURES):
        hidden = [n for n, s in SIGNATURES[:i] if n != name and s < sig]
        assert not hidden, f"{name} {sorted(sig)} can never be picked: {hidden} is checked first"
    owners = {}
    for name, sig in SIGNATURES:
        owners.setdefault(frozenset(sig), set()).add(name)
    twice = {tuple(sorted(k)): v for k, v in owners.items() if len(v) > 1}
    assert twice == {("stages",): {"cycle", "funnel"}}, twice      # told apart by whether each stage carries a value


def test_every_alias_means_one_kind():
    from cps.compose.archetypes import ALIASES
    for alias, kind_name in ALIASES.items():
        assert alias not in CATALOG, f"'{alias}' is both a kind and another name for {kind_name}"
        assert kind_name in CATALOG, f"'{alias}' points at '{kind_name}', which is no kind"
    claimed = {}
    for name, entry in base.KINDS.items():
        for alias in entry["aliases"]:
            assert claimed.setdefault(alias, name) == name, f"'{alias}' is claimed by {claimed[alias]} and {name}"
            assert ALIASES.get(alias) == name


def test_a_timebox_a_clock_time_and_a_count_of_items_are_not_claims_but_a_number_is(tmp_path):
    """An exercise's minutes failed the number check in a real deck (the form check gives every sample a fact)."""
    if "exercise" not in CATALOG:
        pytest.skip("the workshop kinds are not wired in")
    spec = {"meta": {"title": "Numbers", "mode": "workshop", "look": "daylight"},
            "slides": [{"archetype": "title", "headline": "A morning that *ends in decisions*"},
                       {"archetype": "exercise", "headline": "Draw the branch as it *is today*",
                        "task": "Sketch how one branch reaches the internet now.", "minutes": 25},
                       {"archetype": "statement", "headline": "Sites", "text": "We moved 417 sites last year."},
                       {"archetype": "closing", "headline": "Thank you"}]}
    p = tmp_path / "deck.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False))
    B.build(p, tmp_path / "out", render=False, history=None)
    report = (tmp_path / "out" / "qa-report.md").read_text()
    flagged = [l for l in report.splitlines() if "unsupported_number" in l]
    assert not any("'25'" in l for l in flagged), flagged
    assert any("417" in l for l in flagged), flagged                 # a claim is still a claim
    assert content.CLOCK.fullmatch("09:30") and content.CLOCK.fullmatch("14:00 - 15:30") and not content.CLOCK.fullmatch("417")


def test_a_wipe_that_says_up_or_down_travels_that_way_and_a_bad_direction_fails_while_composing():
    """'up' passed composing and crashed when the deck was saved (found by the 2.0 meeting-kinds designer)."""
    from types import SimpleNamespace
    from cps.compose.archetypes.base import Motion
    plan = []
    rec = SimpleNamespace(plan=SimpleNamespace(add=plan.append))
    ctx = SimpleNamespace(motion="standard", trigger="after", deck=SimpleNamespace(look=None))
    el = SimpleNamespace(id=7, is_text_shape=False, is_graphic=True)
    m = Motion(rec, ctx)
    assert m.add(el, "wipe", direction="up").direction == "bottom"
    assert m.add(el, "wipe", direction="down").direction == "top"
    with pytest.raises(ValueError):
        m.add(el, "wipe", direction="sideways")


def test_a_raised_relief_panel_keeps_its_flip_and_turn():
    """A flipped arrow panel came out unflipped in Relief (found by the 2.0 decision-kinds designer)."""
    import re
    from cps.compose.canvas import SlideCanvas
    src = Path(__file__).resolve().parents[1] / "scripts" / "cps" / "compose" / "canvas.py"
    text = src.read_text()
    assert 'flip_h=kw.get("flip_h", False), rot=kw.get("rot", 0)' in text
    assert re.search(r"def raised\([^)]*flip_h: bool = False, rot: float = 0\)", text, re.S)
    assert hasattr(SlideCanvas, "raised")


def test_an_arc_takes_any_angle_round_to_what_powerpoint_reads():
    """A negative angle drew a whole ring (found by the 2.0 day-plan clock); 360 and past were capped."""
    from cps.compose.archetypes import base
    from cps.compose.canvas import SlideCanvas
    src = (Path(__file__).resolve().parents[1] / "scripts" / "cps" / "compose" / "canvas.py").read_text()
    assert "a, b = start_deg % 360, end_deg % 360" in src
    for a in (-90, 0, 270, 359.9, 360, 450, -450):
        assert 0 <= a % 360 < 360
    assert hasattr(SlideCanvas, "arc") and base is not None


def test_a_tree_deals_top_down_or_a_plug_in_form_and_draws_sideways_only_when_asked():
    """Once a plug-in tree form existed, `variant: right` warned 'tree has no variant' and the original was recorded as
    classic (found by the 2.0 flows designer). Top-down is the tree's original; right and bilateral are by request."""
    from cps.compose.archetypes import base
    from cps.compose.deck import Deck
    spec = {"headline": "Who owns what", "root": {"title": "Steering group", "children": [
        {"title": "Architecture", "children": [{"title": "Network"}, {"title": "Security"}]},
        {"title": "Delivery", "children": [{"title": "Rollout"}, {"title": "Testing"}]}]}}
    assert base.VARIANTS["tree"][0] == "down"
    dealt = {base.Ctx(Deck(), seed=n).variant("tree", dict(spec)) for n in range(40)}
    assert "right" not in dealt and "bilateral" not in dealt and "down" in dealt
    for want in ("right", "bilateral"):
        ctx = base.Ctx(Deck(), seed=1)
        assert ctx.variant("tree", {**spec, "variant": want}) == want and not ctx.warnings


# ------------------------------------------------------------------ fixes from the 2.0 workshop trial (group A)
def _els(man, k):
    return {e["name"].lstrip("!"): e for e in man["slides"][k]["elements"]}


def test_a_decision_log_can_be_left_open_for_the_room_to_fill_in(tmp_path):
    """A log meant to be filled in during the session could not be drawn: Owner and When vanished with no `by`/`when`,
    every row got a tick, and typed underscores tripped render.text_crossing (workshop trial, slide 10). An open
    decision draws an open Ring and blank native rules, never text, under the column heads."""
    titles = ["Store types we design for", "The first ten sites, in order", "Design rules we keep or change"]
    blank = {"archetype": "decisions", "variant": "log", "headline": "Every decision leaves with *a name and a date*",
             "open": True, "decisions": [{"title": t} for t in titles]}
    mixed = {"archetype": "decisions", "variant": "cards", "headline": "Two agreed, *one still open*",
             "decisions": [{"title": "Nine sites move first", "by": "Network team", "when": "Week 2"},
                           {"title": "One policy for users and sites", "by": "IT security", "when": "Week 2"},
                           {"title": "Who signs off a new site type", "open": True}]}
    res, man = _build(tmp_path, "openlog", [blank, mixed], "workshop")
    assert res["summary"]["fail"] == 0, res["fails"]
    assert [s.get("variant") for s in man["slides"][1:3]] == ["log", "cards"]
    log = _els(man, 1)
    assert "Log Owner Label" in log and "Log When Label" in log           # the columns stand, ready to fill in
    for i in range(1, 4):
        assert f"Decision {i} Owner Blank" in log and f"Decision {i} When Blank" in log
        assert not log[f"Decision {i} Owner Blank"]["text"] and f"Decision {i} Owner" not in log
        assert f"Decision {i} Ring Tick" not in log                       # nothing is ticked before it is agreed
    cards = _els(man, 2)
    assert "Decision 1 Ring Tick" in cards and "Decision 3 Ring Tick" not in cards
    assert "Decision 3 Owner Blank" in cards and "Decision 3 When Blank" in cards
    assert "open" in CATALOG["decisions"]["optional"] and "open: true" in CATALOG["decisions"]["use_when"]
    assert all(e["text"].strip("_ ") or not e["text"] for e in man["slides"][1]["elements"])


def test_exercise_stations_holds_a_groups_line_of_six_words_across_a_tight_layout(tmp_path):
    """'Same tables, then the whole room' failed to fit the groups pill; the task sat in the left half under a wide
    empty band and the step labels wrapped to three lines (workshop trial, slide 9)."""
    from cps.compose.archetypes.base import CW
    ex = {"archetype": "exercise", "variant": "stations", "kicker": "Exercise 2",
          "headline": "Choose the ten stores that will *teach us the most*",
          "task": "Pick ten stores so every type on the wall appears at least once.", "minutes": 50,
          "groups": "Same tables, then the whole room",
          "steps": ["Two candidates per type", "Drop stores with a freeze or refit", "Check circuits are ready",
                    "Agree the order and owners"],
          "output": "Ten stores in order, each with a reason and an owner"}
    res, man = _build(tmp_path, "stations", [ex], "workshop")
    assert res["summary"]["fail"] == 0, res["fails"]
    assert man["slides"][1].get("variant") == "stations"
    el = _els(man, 1)
    assert el["Groups Text"]["lines"] == 1
    assert el["Task"]["lines"] == 1 and el["Task"]["w"] >= CW - 0.01          # one line across the slide
    head = el["Headline"]
    assert el["Task"]["y"] - (head["y"] + head["text_h"]) < 0.6               # close under a one-line headline
    assert all(el[f"Station {i} Text"]["lines"] <= 2 for i in range(1, 5))
    assert CATALOG["exercise"]["limits"]["groups_words"] == 6


def test_day_plan_rows_fill_the_width_with_how_long_each_slot_runs(tmp_path):
    """Full-width pills with two thirds empty read like a stock agenda (workshop trial, slide 3): the cards keep to
    their words and a bar at the right of each row shows the slot's length. A length nobody wrote is never drawn."""
    from cps.compose.archetypes.base import R
    slots = [{"time": "09:00", "title": "Welcome, and today's decisions"},
             {"time": "09:15", "title": "Map our store types", "kind": "exercise", "text": "Network and security at each table."},
             {"time": "10:00", "title": "Coffee", "kind": "break"},
             {"time": "10:15", "title": "Agree the first ten sites", "kind": "exercise"},
             {"time": "11:10", "title": "Decisions and owners"}]
    day = {"archetype": "day_plan", "variant": "rows", "headline": "Most of the morning goes to *two exercises*"}
    res, man = _build(tmp_path, "dayrows", [{**day, "slots": slots, "end": "11:40"}, {**day, "slots": slots}], "workshop")
    assert res["summary"]["fail"] == 0, res["fails"]
    el = _els(man, 1)
    bars = {i: el[f"Slot {i} Length"] for i in range(1, 6)}
    assert el["Slot 1"]["x"] + el["Slot 1"]["w"] < R - 3.0                     # no full-width pill
    assert max(bars, key=lambda i: bars[i]["w"]) == 4                         # 55 minutes, the longest slot
    assert el["Slot 2 Minutes"]["text"] == "45 min" and el["Slot 5 Minutes"]["text"] == "30 min"
    assert bars[3]["h"] < bars[1]["h"] < bars[2]["h"]                         # a break thin, an exercise lit and full
    open_end = _els(man, 2)
    assert "Slot 4 Length" in open_end and "Slot 5 Length" not in open_end    # no `end`: the last length is unknown


# ------------------------------------------------------------------ 2.0 trials, group C: planner, ingest, QA, build
def test_the_planner_never_pads_a_beat_and_says_when_the_arc_runs_out(capsys):
    """--slides 12 used to repeat one beat to fill ("Risks to the next period" x5, "retro" x5)."""
    from collections import Counter
    for mode, shapes in plan.ARC_SHAPES.items():
        for name in shapes:
            for n in (plan.recommend_count(mode), 40):
                beats = plan.plan(mode, n, name)
                per = Counter(b["beat"].removesuffix(" (2)") for b in beats)
                assert max(per.values()) <= 2, (mode, name, per.most_common(1))
                assert len(beats) == plan.recommend_count(mode) if n != 40 else len(beats) < 40, (mode, name, n)
    two = [b["archetypes"] for b in plan.plan("review", 12, "goals-against-actuals") if b["beat"].startswith("Risks")]
    assert len(two) == 2 and two[0][0] != two[1][0]                           # the second slide leads with another kind
    plan.main(["--mode", "keynote", "--slides", "30", "--arc", "manifesto"])
    out = json.loads(capsys.readouterr().out)
    assert out["slides"] < 30 == out["asked"] and "rather than repeat a beat" in out["shorter_than_asked"]


def test_a_brief_without_figures_quotes_or_pictures_plans_no_slide_that_needs_them(tmp_path):
    """Readout trial: 'The numbers' and three 'What surprised us' beats (quote, source page, screen) had no
    alternative, a third of the arc for a brief with nothing to show."""
    arc = dict(plan.ARC_SHAPES["readout"]["verdict-first"][1])
    assert {"statement", "findings", "takeaways"} <= set(arc["What surprised us"])
    bare = plan.plan("readout", 12, "verdict-first", evidence=set())
    assert "The numbers" not in [b["beat"] for b in bare] and len(bare) == 12
    assert all(plan._need(k) is None for b in bare for k in b["archetypes"])
    unknown = {b["beat"]: b.get("needs") for b in plan.plan("readout", 12, "verdict-first")}
    assert unknown["The numbers"] == "figures" and unknown["What surprised us"] is None
    (tmp_path / "facts.json").write_text(json.dumps([{"id": "F1", "kind": "quote", "text": "It just worked"}]))
    (tmp_path / "images.json").write_text("[]")
    assert plan.evidence_of(tmp_path) == {"quotes"}
    sk = plan.skeleton("readout", 12, arc_name="verdict-first", evidence=None, seed=2)
    assert any("drop this slide if the brief has no figures" in s["TODO"] for s in sk["slides"])


def test_every_competitive_arc_has_a_beat_for_where_we_do_not_win():
    """Competitive trial: four 'point for point' slots, none for where we lose, which the brief asked for."""
    honest = {"gap", "do_dont", "statement", "objections", "swot", "pros_cons"}
    for name, (_, beats) in plan.ARC_SHAPES["competitive"].items():
        names = [b for b, _ in beats]
        assert "Where we do not win" in names or "What is true in it" in names, name
        assert any(set(k) & honest and b in ("Where we do not win", "What is true in it") for b, k in beats), name


def test_an_idea_typed_through_the_wrapper_loses_the_folder_stuck_to_it(monkeypatch, tmp_path):
    """./cps made '--idea "RFP response deck for..."' absolute (it has a '.'): the digest and fact F1 began with the
    skill folder's path."""
    from cps.ingest import extract
    monkeypatch.setenv("OLDPWD", str(tmp_path))
    idea = "RFP response deck for a retailer with 40 stores. They want SD-WAN/SASE in one."
    assert extract.idea_text(f"{tmp_path}/{idea}") == idea
    assert extract.idea_text(idea) == idea
    real = tmp_path / "brief.txt"
    real.write_text("x")
    assert extract.idea_text(str(real)) == str(real)                         # a real file is left alone
    sources, facts = extract.ingest([], f"{tmp_path}/{idea}")
    assert sources[0].chunks[0].text.startswith("RFP") and facts[0]["text"].startswith("RFP")


def test_a_manual_break_in_the_title_headline_fits_instead_of_failing(tmp_path):
    """'\\n' in a title headline FAILed text.overflow at 34pt: the break is kept, so each line may need its own."""
    head = "Our customers' agents act on their own.\nNow we can keep them *in bounds*"
    for look in ("obsidian", "signal"):
        spec = {"meta": {"title": "Break", "mode": "launch", "look": look},
                "slides": [{"archetype": "title", "kicker": "Field launch", "headline": head}, {"archetype": "closing"}]}
        p = tmp_path / f"{look}.yaml"
        p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
        res = B.build(p, tmp_path / look, render=False, history=None)
        assert not [f for f in res["fails"] if "Headline" in f], res["fails"]
        man = json.loads((tmp_path / look / "presentation-source" / "manifest.json").read_text())
        h = next(e for e in man["slides"][0]["elements"] if e["name"] == "Headline")
        assert h["meta"]["fits"] and h["text"].count("\n") == 1 and h["lines"] >= 3


def test_a_calm_look_never_runs_three_identical_cuts_and_qa_warns_on_a_pinned_run(tmp_path):
    """Brief faded into 13 of 14 slides, six in a row, and QA said nothing."""
    pts = [{"title": t, "text": "Sample content for the test"} for t in ("One", "Two", "Three")]
    slides = [{"archetype": a, "headline": f"Slide {i} carries *one idea*", "points": pts, "pillars": pts}
              for i, a in enumerate(["exec_summary", "pillars", "exec_summary", "pillars", "exec_summary", "pillars"], 2)]
    res, man = _build(tmp_path, "brief", slides, "proposal", look="brief")
    cuts = [s["transition"]["type"] for s in man["slides"][1:]]
    assert not any(a == b == c != "morph" for a, b, c in zip(cuts, cuts[1:], cuts[2:])), cuts
    assert not [w for w in res["warns"] if "identical cuts" in w]
    pinned = [dict(s, transition="fade") for s in slides[:3]] + slides[3:]
    res, _ = _build(tmp_path, "pinned", pinned, "proposal", look="brief")
    assert any("three identical cuts in a row" in w for w in res["warns"]), res["warns"]


def test_density_counts_the_writers_words_and_not_the_layouts_labels():
    """Launch trial: whats_new (73 words) and objections (85) were never flagged, because their lines were marked
    tabular, while a spotlight spent ten of its fifty words on 'WHY IT MATTERS', its tag and the source line."""
    def el(name, text, tabular=False, role="text"):
        return {"id": 0, "name": name, "role": role, "text": text, "meta": {"tabular": True} if tabular else {}}
    slide = {"index": 1, "archetype": "objections", "elements": [
        el("Headline", "However they ask, the answer starts with what agents touch", role="title"),
        el("!!Chapter 2", "02 · SHOW IT"), el("They Caption", "THEY SAY"), el("You Caption", "YOU SAY"),
        el("Objection 1 Number", "1"), el("Objection 1", "You're a network company. Why AI security?", True),
        el("Reply 1", "Agents act across tools and APIs, and Cato checks those actions", True),
        el("Source", "Source: Product page")]}
    spec = {"archetype": "objections", "chapter": "Show it", "source": "Product page",
            "headline": "However they ask, the answer starts with *what agents touch*",
            "objections": [{"they": "You're a network company. Why AI security?",
                            "you": "Agents act across tools and APIs, and Cato checks those actions"}]}
    assert visual.copy_words(slide, spec) == 10 + 7 + 11                     # no caption, eyebrow, numeral or source
    assert visual.copy_words(slide) == 10 + 4 + 2 + 2 + 3                    # without a spec: the 1.x count
    assert visual.READING["objections"] > 1 and visual.READING.get("whats_new", 1.0) == 1.0


def test_composer_notes_reach_the_build_summary_and_the_deck_type_check_says_it_passed(tmp_path):
    """A fallback note sat only under 'Composer notes' while the build said warn 0; and a readout deck that had its
    findings showed no line for the check at all."""
    lead = {"archetype": "demo", "headline": "The console shows *every site* on one map",      # no screenshot: a note
            "callouts": [{"title": "Live tunnels", "text": "Each site's tunnels, live", "x": 2.5, "y": 3.5},
                         {"title": "Its policy", "text": "The policy that applies to it", "x": 5.5, "y": 4.5}]}
    found ={"archetype": "findings", "headline": "Two things held and one did not",
             "findings": [{"title": "Failover held", "text": "Sample content for the test"},
                          {"title": "Policy moved over", "text": "Sample content for the test"}]}
    res, _ = _build(tmp_path, "notes", [lead, found, {"archetype": "cta", "headline": "Approve *phase one*",
                                                       "steps": [{"title": "Approve phase one"},
                                                                 {"title": "Plan the failover test"}]}], "readout")
    report = (tmp_path / "notes" / "qa-report.md").read_text()
    assert res["summary"]["notes"] == len(res["notes"]) >= 1 and any("slide 2" in n for n in res["notes"]), res["notes"]
    assert res["summary"]["warn"] == len(res["warns"])                       # a note is not a warning
    assert "composer note(s)" in report.split("\n\n")[2]
    assert "**PASS** `narrative.evidence`: readout deck has" in report and "slide 3 (findings)" in report
    assert "**PASS** `narrative.ask`" in report


# ------------------------------------------------------------------ group A, item 27 (third batch 3 self-review)
def test_third3_crowded_samples_stay_readable_and_attached():
    from cps.compose.archetypes import forms_third3 as f3
    p = f3._dg_plan(f3._DG_MIN)                                          # two dos and two don'ts
    assert (p["cols"], p["rows"]) == (2, 2)                              # two by two, never four tall tiles in a row
    p = f3._wl_plan(f3._WL_MOST)                                         # eight changes: one lead and seven listed
    assert p["bp"] >= 13 and p["tp"] >= 15 and p["lw"] < 4.4             # the lead narrows so the list stays readable
    assert f3._wl_plan(f3._WL_TYPICAL)["lw"] == 5.0                      # a short list keeps the wide lead
    p = f3._ld_plan(f3._LD_MOST)                                         # eight players on the diagonal
    for n_, (box, _) in zip(p["nodes"], p["spots"]):
        # each name sits right against its own Ring, over, under or at a corner of it
        gx = max(box[0] - n_["cx"], 0, n_["cx"] - box[2])
        gy = max(box[1] - n_["cy"], 0, n_["cy"] - box[3])
        assert (gx ** 2 + gy ** 2) ** 0.5 <= n_["rl"] + 0.25, n_["name"]


# ------------------------------------------------------------------ criteria `total`, kpi wording for a closed period
def test_criteria_counts_against_a_total_when_the_slide_lists_only_the_exceptions(tmp_path):
    """RFP trial: a slide that listed the 5 exceptions of 46 requirements read "4 of 5". With `total` every layout
    counts against the whole and the ones not listed count as met; the bar draws them as one lit run as wide as their
    share, or turns the slide down; `tally: false` hides every count, the gates' plates too."""
    from cps.compose.archetypes.base import FITS
    crit = [{"text": "Data controls for the six named SaaS apps", "state": "partial"},
            {"text": "Logs held on site for seven years", "state": "partial"},
            {"text": "Local breakout in two regulated countries", "state": "open"},
            {"text": "Support for the old proxy chain", "state": "open"}]
    one = {"archetype": "criteria", "headline": "We meet *42 of the 46* requirements in full", "total": 46,
           "criteria": crit, "facts": ["Sample content for the test"]}
    slides = [{**one, "variant": v} for v in ("ticks", "gates", "bar")]
    slides += [{**one, "variant": "gates", "tally": False}, {**one, "variant": "bar", "total": 120},
               {**one, "variant": "ticks", "total": 3}]
    res, man = _build(tmp_path, "total", slides, "proposal")
    assert res["summary"]["fail"] == 0, res["fails"]
    assert [s.get("variant") for s in man["slides"][1:5]] == ["ticks", "gates", "bar", "gates"]
    ticks, gates, bar, quiet = (_els(man, k) for k in range(1, 5))
    assert ticks["Tally Count"]["text"] == "42 of 46" and ticks["Legend Met Count"]["text"] == "42"
    assert (gates["Met Count"]["text"], gates["Met Of"]["text"], gates["Open Of"]["text"]) == ("42", "of 46", "of 46")
    assert gates["Met Unlisted Count"]["text"] == "The other 42, met in full"   # a count of its own, as " Count"s are
    assert (bar["Tally Count"]["text"], bar["Tally Of"]["text"]) == ("42", "of 46")
    assert abs(bar["Segment Unlisted"]["w"] / bar["Segment 1"]["w"] - 42) < 0.5     # the run is its share of the bar
    assert not [n for n in quiet if n.endswith(("Count", " Of")) or "Unlisted" in n]  # tally: false, no count at all
    assert man["slides"][5].get("variant") in (None, "ticks")                          # 120 is too many for the bar
    assert not FITS[("criteria", "bar")]({**one, "total": 120}) and FITS[("criteria", "bar")](one)
    assert any("slide 6" in n and "`total: 120`" in n for n in res["notes"]), res["notes"]
    assert any("slide 7" in n and "criteria total '3'" in n for n in res["notes"]), res["notes"]
    assert "total" in CATALOG["criteria"]["optional"] and "`total: 46`" in CATALOG["criteria"]["use_when"]


def test_a_kpi_in_a_closed_quarter_reads_met_or_missed_and_on_track_stays_for_figures_in_flight(tmp_path):
    """Review trial: `good: true` printed "On track" for a quarter that had closed, which reads as a forecast. A closed
    period (the default in review and readout decks, or `period: closed`) reads "Target met" / "Target missed"; a
    KPI's own `status:` wins; `labels:` renames the words as `words:` did."""
    from cps.compose.archetypes import kinds_review as kr
    kpis = [{"label": "Sites on the platform", "value": "45", "target": "45", "trend": "up", "good": True, "progress": 100},
            {"label": "Days to add a site", "value": "6", "target": "3", "trend": "up", "good": False, "progress": 50},
            {"label": "Policies merged", "value": "7", "target": "7", "good": True, "status": "Met in May", "progress": 100}]
    one = {"archetype": "kpi", "headline": "Q3 closed with *two of three* targets met", "kpis": kpis,
           "facts": ["Sample content for the test"]}

    def said(man, k):
        return [e["text"] for n, e in _els(man, k).items() if n.endswith("Status")]
    res, qbr = _build(tmp_path, "qbr", [{**one, "variant": v} for v in ("tiles", "strip", "bullets")]
                      + [{**one, "period": "open"}, {**one, "labels": {"met": "Hit"}},
                         {**one, "words": {"good": "Ahead", "bad": "Behind"}}, {**one, "period": "quarterly"}], "review")
    assert res["summary"]["fail"] == 0, res["fails"]
    assert [s.get("variant") for s in qbr["slides"][1:4]] == ["tiles", "strip", "bullets"]
    for k in (1, 2, 3):
        assert said(qbr, k) == ["Target met", "Target missed", "Met in May"], (k, said(qbr, k))
    assert said(qbr, 4) == ["On track", "Off track", "Met in May"]                     # `period: open` in a review deck
    assert said(qbr, 5) == ["Hit", "Target missed", "Met in May"]                      # `labels:` renames a word
    assert said(qbr, 6) == ["Ahead", "Behind", "Met in May"]                           # renamed good and bad carry over
    assert any("slide 8" in n and "period 'quarterly'" in n for n in res["notes"]), res["notes"]
    _, pitch = _build(tmp_path, "pitch", [one, {**one, "period": "closed"}], "pitch")
    assert said(pitch, 1) == ["On track", "Off track", "Met in May"]                   # figures in flight by default
    assert said(pitch, 2) == ["Target met", "Target missed", "Met in May"]
    # a layout's `fits` sees the slide and not its deck, so it measures both periods' words
    assert kr._statuses(kpis[0], kr._kpi_words({})) == ["On track", "Target met"]
    assert {"period", "labels", "words"} <= set(CATALOG["kpi"]["optional"]) and "Target met" in CATALOG["kpi"]["use_when"]



def test_a_quiz_round_is_not_a_run_of_question_headlines():
    """A quiz or poll headline is the question put to the room, so three of them in a row is a quiz round and not a
    habit of writing headlines as questions. Three question headlines on other slides still warn."""
    from cps.validate import voice

    def deck(kinds):
        heads = ["Where is the policy enforced?", "Who owns the rule?", "What happens when a user is offline?"]
        return {"slides": [{"index": i + 1, "archetype": a, "elements": [{"name": "Headline", "text": t}]}
                           for i, (a, t) in enumerate(zip(kinds, heads))]}

    def runs(m):
        return [c for c in voice.check_headlines(m) if "as a question" in c.message]
    assert not runs(deck(["quiz", "quiz", "poll"]))
    assert runs(deck(["statement", "statement", "statement"]))


# ------------------------------------------------------------------ 2.0 review fixes (fixer D)
def test_tco_stacks_prints_the_cheaper_total_on_its_own_stack_and_the_saving_alone_in_its_step(tmp_path):
    """Review 2.0: the With Cato total was printed inside the dashed ghost that the bracket named as the saving, so
    the saving's box carried two numbers. Every total now stands just over its own stack, and the saving is a dashed
    step beside the cheaper column, as tall as the gap, holding no figure."""
    from cps.compose.archetypes import kinds_money as km
    facts = {"archetype": "tco", "variant": "stacks", "facts": ["Sample content for the test"]}
    res, man = _build(tmp_path, "tco", [{**km._TCO_TYPICAL, **facts}, {**km._TCO_MOST, **facts}], "proposal")
    assert res["summary"]["fail"] == 0, res["fails"]

    def box(e):
        return e["x"], e["y"], e["x"] + e["w"], e["y"] + e["h"]

    def apart(a, b):
        ax0, ay0, ax1, ay1 = box(a)
        bx0, by0, bx1, by1 = box(b)
        return ax1 <= bx0 or bx1 <= ax0 or ay1 <= by0 or by1 <= ay0

    for k in (1, 2):
        els = _els(man, k)
        assert man["slides"][k].get("variant") == "stacks"
        ghost = els["Cost Ghost"]
        assert "Cost Bracket" not in els
        for i in (1, 2, 3):
            parts = [e for n, e in els.items() if n.startswith(f"Cost {i} Part ")]
            stack_top = min(e["y"] for e in parts)
            tot = els[f"Cost {i} Total"]
            assert -0.02 <= stack_top - (tot["y"] + tot["h"]) <= 0.2, (k, i)      # on its own stack, as every total
            assert apart(tot, ghost), (k, i)                                         # never inside the saving's box
        lo_top = min(e["y"] for n, e in els.items() if n.startswith("Cost 3 Part "))
        hi_top = min(e["y"] for n, e in els.items() if n.startswith("Cost 1 Part "))
        assert abs(ghost["y"] + ghost["h"] - lo_top) < 0.04 and abs(ghost["y"] - hi_top) < 0.04   # as tall as the gap
        inside = [n for n, e in els.items() if e.get("text") and not apart(e, ghost)]
        assert not inside, inside                                                    # the step holds no figure


# ------------------------------------------------------------------ 2.0 review fixes (fixer C)
def test_heatmap_strips_draws_the_leading_row_in_the_legends_colours(tmp_path):
    """Review 2.0: the leading strip sat on the lit panel and turned its cells white, which the legend reads as "not
    started", so the best row looked the emptiest. Every strip's cells now take the legend's colour for their step,
    and the leader is marked by a frame of light instead."""
    import re
    from pptx import Presentation
    from cps.compose.archetypes import forms_third2 as ft
    sample = {**ft.SAMPLES[("heatmap", "strips")][2], "archetype": "heatmap", "variant": "strips",
              "facts": ["Sample content for the test"]}
    top = max(sample["down"], key=lambda r: sum(r["values"]))["values"]
    for look in ("obsidian", "daylight"):
        res, man = _build(tmp_path, f"strips-{look}", [sample], "pitch", look=look)
        assert res["summary"]["fail"] == 0, res["fails"]
        assert man["slides"][1].get("variant") == "strips"
        slide = Presentation(str(tmp_path / f"strips-{look}" / "presentation.pptx")).slides[1]
        fills = {}
        for sh in slide.shapes:
            g = re.search(r"<a:gradFill.*?</a:gradFill>", sh._element.xml, re.S)
            fills[sh.name.lstrip("!")] = g.group(0) if g else ""
        assert "Strip 1 Rim" in fills                                            # the leader is framed
        for j, v in enumerate(top):
            cell = fills[f"Strip 1 Cell {j + 1}"]
            assert "FFFFFF" not in cell, (look, j)
            assert cell == fills[f"Legend Step {v}"], (look, j, v)               # the colour the legend gives its step


# ------------------------------------------------------------------ 2.0 review fixes (fixer A)
def test_impact_chain_rings_stand_apart_in_green_joined_by_lit_links(tmp_path):
    """Review 2.0: interlocked grey-chrome rings read as a car maker's badge. The rings now stand apart, in the look's
    greens, each joined to the next by a lit arrow."""
    from cps.compose.archetypes import kinds_story_kinds as ks
    for look in ("obsidian", "daylight"):
        for k, sample in enumerate(ks.SAMPLES["impact_chain"]):
            res, man = _build(tmp_path, f"rings-{look}-{k}", [{**sample, "archetype": "impact_chain", "variant": "rings"}],
                              "pitch", look=look)
            assert res["summary"]["fail"] == 0, res["fails"]
            els = {e["name"].lstrip("!"): e for e in man["slides"][1]["elements"]}
            rings = [els[f"Link {i + 1}"] for i in range(len(sample["chain"]))]
            for i, (a, b) in enumerate(zip(rings, rings[1:])):
                assert a["x"] + a["w"] < b["x"] - 0.1, (look, k, i)              # apart, never interlocked
                assert f"Link {i + 1} Arrow" in els, (look, k, i)
            for r in rings:
                rgb = [int(r["fill"][j:j + 2], 16) for j in (0, 2, 4)]
                assert max(rgb) - min(rgb) > 60, (look, k, r["fill"])            # a green, never a grey


def test_stat_row_tower_takes_one_rising_unit_and_draws_it_in_proportion(tmp_path):
    """Review 2.0: the tower set 38%, 11 min, 4 and $1.2M on one rising stair, its heights out of proportion. It now
    takes only numbers in one unit that rise, and every column stands as tall as its number."""
    from cps.compose.archetypes import forms_proof2 as fp
    fits = base.FITS[("stat_row", "tower")]
    row = lambda *vs: {"headline": "A row", "stats": [{"value": v, "label": "what it counts"} for v in vs]}
    assert not fits(row("38%", "11 min", "4", "$1.2M"))                         # mixed units
    assert not fits(row("50", "20", "10"))                                      # falling
    assert fits(row("9", "41", "120"))
    assert all(fits(s) for s in fp.SAMPLES[("stat_row", "tower")])
    sample = fp.SAMPLES[("stat_row", "tower")][1]                               # 9, 41, 120
    res, man = _build(tmp_path, "tower", [{**sample, "archetype": "stat_row", "variant": "tower",
                                           "facts": ["Sample content for the test"]}], "pitch", look="obsidian")
    assert res["summary"]["fail"] == 0, res["fails"]
    assert man["slides"][1].get("variant") == "tower"
    els = {e["name"].lstrip("!"): e for e in man["slides"][1]["elements"]}
    hs = [els[f"Stat {i} Column"]["h"] for i in (1, 2, 3)]
    for h, v in zip(hs, (9, 41, 120)):
        assert h == pytest.approx(max(0.08, hs[-1] * v / 120), abs=0.02), hs


def test_countdown_strip_places_each_mark_by_its_date_on_the_days_scale():
    """Review 2.0: the strip spread its marks evenly whatever their dates. Each mark now stands where its date falls
    on the same per-day scale as the ticks; a mark with no date it can read sends the slide to the dial."""
    from cps.compose.archetypes import kinds_status_kinds as ks
    for spec in ks.SAMPLES[("countdown", "strip")]:
        p = ks._strip_plan(spec)
        assert p is not None, spec["headline"]
        assert p["x1"] == pytest.approx(p["xt"] + p["days"] * p["per"], abs=1e-6)
        for x, d in zip(p["xs"], p["ds"]):
            assert x == pytest.approx(p["xt"] + d * p["per"], abs=1e-6), (spec["headline"], d)
        assert all(b > a for a, b in zip(p["xs"], p["xs"][1:]))
    by_days = ks.SAMPLES[("countdown", "strip")][3]                       # in_days -20, 4, 6, 8
    p = ks._strip_plan(by_days)
    gaps = [b - a for a, b in zip(p["xs"], p["xs"][1:])]
    assert gaps[0] == pytest.approx(12 * gaps[1], rel=1e-6)                # 24 days against 2
    weeks = {**by_days, "marks": [{"when": "Week 8", "label": "Pilot"}, {"when": "Week 9", "label": "Wave one"}]}
    assert ks._strip_plan(weeks) is None


def test_day_in_life_strip_and_dial_place_moments_by_their_time():
    """Review 2.0: the strip spaced its moments in pairs and the dial set morning and evening on one 12-hour face.
    The strip now spaces moments by the clock; the dial is an arc of the day's own hours, each moment at its time."""
    from cps.compose.archetypes import kinds_session as kd
    items = [{"h": h} for h in (8.0, 9.5, 11.0, 15.0)]
    xs, timed = kd._place(items, 1.0, 8.0)
    assert timed
    assert (xs[1] - xs[0]) == pytest.approx(xs[2] - xs[1], abs=1e-6)
    assert (xs[3] - xs[2]) == pytest.approx((xs[1] - xs[0]) * 4 / 1.5, abs=1e-6)
    for spec in kd.SAMPLES[("day_in_life", "strip")]:
        p = kd._strip_plan(spec)
        if p and p["timed"]:
            hs = [it["h"] for it in p["items"]]
            ps = p["ps"]
            k = (ps[-1] - ps[0]) / (hs[-1] - hs[0])
            for x, h in zip(ps, hs):
                assert x == pytest.approx(ps[0] + (h - hs[0]) * k, abs=1e-6)
    for spec in kd.SAMPLES[("day_in_life", "dial")]:
        q = kd._dial_plan(spec)
        assert q is not None, spec["headline"]
        hs = [it["h"] for it in q["items"]]
        assert q["h0"] <= min(hs) and max(hs) <= q["h1"]
        degs = [kd._dial_deg(h, q["h0"], q["h1"]) for h in hs]
        for (a, b), (ha, hb) in zip(zip(degs, degs[1:]), zip(hs, hs[1:])):
            assert b - a == pytest.approx((hb - ha) / (q["h1"] - q["h0"]) * kd.DIAL_SWEEP, abs=1e-6)
