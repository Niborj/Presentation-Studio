"""1.26: what two people found when they made a deck with the skill from a brief and nothing else. Each test here is
one of the things that tripped them, so it cannot come back unnoticed."""
import json
import zipfile
from pathlib import Path

import yaml

from cps import build as B
from cps.compose import icons, living, looks
from cps.compose.archetypes import base
from cps.compose.archetypes.base import Ctx
from cps.validate import motion as M
from cps.validate import report, voice
from cps.validate.result import Check


def _build(tmp_path, name, slides, look="obsidian", mode="pitch", **meta):
    spec = {"meta": {"title": name, "mode": mode, "look": look, **meta},
            "slides": [{"archetype": "title", "headline": "A deck that *holds up*"}, *slides,
                       {"archetype": "closing", "headline": "Thank you"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    res = B.build(p, tmp_path / name, render=False, history=None)
    man = json.loads((tmp_path / name / "presentation-source" / "manifest.json").read_text())
    return res, man, tmp_path / name


def _step(n, steps=("Connect", "Protect", "Retire")):
    ids = "abc"
    return {"archetype": "build_step", "headline": f"Step *{n}*", "steps": list(steps), "current": n,
            "hub": {"rows": [{"text": f"Row {ids[k]}", **({"new": True} if k == n - 1 else {})} for k in range(n)]},
            "nodes": [{"id": ids[k], "title": f"Node {ids[k]}", "text": "A part", "side": "left" if k % 2 == 0 else "right",
                       "slot": k // 2, **({"new": True} if k == n - 1 else {})} for k in range(n)],
            "panel": {"title": f"Do {n}", "sections": [{"label": "What you do", "items": ["One thing"]}]}}


def test_the_third_slide_of_a_run_still_morphs_from_the_second(tmp_path):
    _, man, _ = _build(tmp_path, "steps", [_step(1), _step(2), _step(3)], look="signal", mode="technical")
    third = man["slides"][3]
    assert third["transition"]["type"] == "morph"
    assert "!!Node a" in third["morph_objects"] and "!!Node b" in third["morph_objects"]
    animated = {e["shape"] for e in third["effects"]}
    assert "Node c" in animated                                # the new part arrives
    assert not {"!!Node a", "!!Node b"} & animated             # what was already there does not come in again


def test_two_inputs_are_dealt_a_lock_and_never_a_bowtie():
    class Deck:
        look = None
    two = {"inputs": [{"title": "Networking"}, {"title": "Security"}]}
    dealt = {Ctx(deck=Deck(), seed=s).variant("converge", two) for s in range(30)}
    assert "lock" in dealt and dealt <= {"lock", "braid"}                  # two inputs lock or braid, never a bowtie
    four = {"inputs": [{"title": t} for t in "abcd"]}
    assert "spiral" not in {Ctx(deck=Deck(), seed=s).variant("converge", four) for s in range(30)}


def test_a_lock_with_a_lead_holds_its_side_notes(tmp_path):
    slide = {"archetype": "converge", "headline": "Two teams, *one system*",
             "lead": "Networking and security were bought apart and run apart. They meet here.",
             "inputs": [{"title": "Networking", "text": "How every site, user and cloud connects to the rest"},
                        {"title": "Security", "text": "What each connection is allowed to do once it is made"}],
             "hub": {"title": "One platform"}}
    res, man, _ = _build(tmp_path, "lock", [slide])
    assert man["slides"][1]["variant"] == "lock"
    assert res["summary"]["fail"] == 0


def test_the_current_phase_of_a_roadmap_is_the_lit_one(tmp_path):
    slide = {"archetype": "roadmap", "variant": "track", "headline": "Three phases, *one at a time*", "current": 2,
             "phases": [{"label": "Now", "title": "Pilot", "items": ["Two sites"]},
                        {"label": "Next", "title": "Rollout", "items": ["Forty sites"]},
                        {"label": "Later", "title": "Retire", "items": ["Old contracts end"]}]}
    _, man, _ = _build(tmp_path, "road", [slide])
    names = [e["name"].lstrip("!") for e in man["slides"][1]["elements"]]
    assert "Phase 2 Frame" in names and "Phase 1 Frame" not in names and "Phase 3 Frame" not in names


def test_a_chart_takes_its_insight_as_plain_words(tmp_path):
    slide = {"archetype": "chart", "headline": "Tickets fell *every quarter*", "insight": "Down by half in a year",
             "chart": {"type": "column", "categories": ["Q1", "Q2", "Q3", "Q4"],
                       "series": [{"name": "Tickets", "values": [40, 31, 26, 20]}]}}
    _, man, _ = _build(tmp_path, "chart", [slide])                # it used to stop the build
    assert "Down by half in a year" in [e.get("text") for e in man["slides"][1]["elements"]]


def test_a_frosted_statement_is_never_dealt_only_asked_for():
    for name in ("daylight", "obsidian", "aurora"):
        class Deck:
            look = looks.get(name)
        got = {Ctx(deck=Deck(), seed=s).variant("statement", {"text": "Policy follows the user"}) for s in range(40)}
        assert "frost" not in got, name
    assert "statement:frost" in base.ASKED


def test_a_break_typed_into_a_headline_is_kept(tmp_path):
    slide = {"archetype": "pillars", "headline": "Three things change\nfor *every site*",
             "pillars": [{"title": "Sites", "text": "Online in a day"}, {"title": "Users", "text": "One client"},
                         {"title": "Apps", "text": "One rule base"}]}
    _, _, out = _build(tmp_path, "break", [slide])
    with zipfile.ZipFile(out / "presentation.pptx") as z:
        xml = z.read("ppt/slides/slide2.xml").decode()
    assert "<a:br" in xml and "Three things change\n" not in xml         # PowerPoint drops a newline inside a run


def test_everyday_words_find_an_icon():
    for word, icon in (("VPN", "password-protected"), ("MPLS", "network"), ("store", "branch-hq"),
                       ("remote access", "mobile-laptop"), ("attacker", "sandbox-security-research")):
        assert icons.find(word) == icon, word


def test_the_report_lists_every_assumption(tmp_path):
    notes = [f"A{i}: an editorial point the presenter should confirm" for i in range(1, 8)]
    checks = [Check("content.assumptions", "info", "7 material assumptions flagged", notes),
              Check("visual.density", "warn", "Six slides are heavy", [f"slide {i}" for i in range(1, 8)])]
    p = report.write(tmp_path / "qa.md", title="T", checks=checks, manifest={"slide_count": 3, "slides": []},
                     outputs={}, limitations=[], warnings=[], meta={})
    text = p.read_text()
    assert all(n in text for n in notes)                        # all seven, not the first four
    assert "and 3 more" in text                                 # a cut list says that it was cut


def test_link_opacity_given_as_a_fraction_still_draws_a_line():
    class C:
        dark = True
        s = {"accent": "00F5B4"}

        class look:
            ambient = 1.0
            name = "obsidian"
    for a in (0.6, 60):
        ln, _ = living.neon_line(C(), "00F5B4", 1.2, lit=False, alpha=a)
        assert 'alpha val="60000"' in ln, ln


def test_a_quote_paired_for_a_morph_is_still_a_quote():
    assert voice._skip("Quote") and voice._skip("!!Quote") and not voice._skip("Headline")


def test_steps_with_icons_are_not_dealt_the_ribbon_that_hides_them():
    class Deck:
        look = None
    with_icons = {"steps": [{"title": "Ship", "icon": "branch"}, {"title": "Plug in", "icon": "network"},
                            {"title": "Apply policy", "icon": "firewall"}]}
    plain = {"steps": [{"title": "Ship"}, {"title": "Plug in"}, {"title": "Apply policy"}]}
    assert "serpentine" not in {Ctx(deck=Deck(), seed=s).variant("process", with_icons) for s in range(40)}
    assert "serpentine" in {Ctx(deck=Deck(), seed=s).variant("process", plain) for s in range(40)}


def test_a_lead_on_pillars_gets_the_layout_that_shows_it():
    class Deck:
        look = None
    spec = {"lead": "Work from anywhere, on a network you can trust",
            "pillars": [{"title": "See", "text": "Every user"}, {"title": "Decide", "text": "One policy"},
                        {"title": "Enforce", "text": "Every PoP"}]}
    assert {Ctx(deck=Deck(), seed=s).variant("pillars", spec) for s in range(20)} == {"portico"}


def test_a_slide_with_a_missing_field_says_so_in_plain_words(tmp_path):
    import pytest
    slide = {"archetype": "comparison", "headline": "One platform replaces *the stack*",
             "left": {"title": "Today", "items": ["A firewall at every site"]},           # the field is `points`
             "right": {"title": "With Cato", "items": ["Security in the cloud"]}}
    with pytest.raises(B.SlideError) as e:
        _build(tmp_path, "missing", [slide])
    assert "Slide 2 (comparison)" in str(e.value) and "'points'" in str(e.value)


def test_the_deck_memory_counts_a_first_layout_like_any_other(tmp_path):
    """A slide that drew its type's original layout records no variant of its own. Left out of the history, the
    original looked unused to every later deal, and half the decks came back to it."""
    from cps import variety
    hist = tmp_path / "history.jsonl"
    slides = [{"archetype": "roadmap", "headline": "Three phases, *one at a time*",
               "phases": [{"label": "Now", "title": "Pilot", "items": ["Two sites"]},
                          {"label": "Next", "title": "Rollout", "items": ["Forty sites"]},
                          {"label": "Later", "title": "Retire", "items": ["Old contracts end"]}]},
              {"archetype": "process", "headline": "How a site goes live",
               "steps": [{"title": "Ship"}, {"title": "Plug in"}, {"title": "Apply policy"}]}]
    seen = {"roadmap": [], "process": []}
    for k in range(8):
        spec = {"meta": {"title": f"Memory {k}", "mode": "pitch", "look": "obsidian"},
                "slides": [{"archetype": "title", "headline": "A deck that *holds up*"}, *slides,
                           {"archetype": "closing", "headline": "Thank you"}]}
        p = tmp_path / f"m{k}.yaml"
        p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
        B.build(p, tmp_path / f"m{k}", render=False, history=hist)
        forms = dict(f.split(":") for f in variety.load(hist)[-1]["forms"])
        for a in seen:
            seen[a].append(forms[a])
    assert "roadmap:track" in variety.avoid_from(variety.load(hist)) or "track" not in seen["roadmap"][-6:]
    for a, run in seen.items():
        assert all(x != y for x, y in zip(run, run[1:])), (a, run)            # never the same two decks running
        assert len(set(run)) >= 3, (a, run)                                    # and the original takes its turn only


def test_the_new_agendas_still_grow_into_their_dividers(tmp_path):
    chapters = ["Where things stand", "What changes", "What happens next"]
    for form in ("arc", "spine"):
        slides = [{"archetype": "agenda", "variant": form, "headline": "Agenda", "items": chapters}]
        for t in chapters:
            slides += [{"archetype": "section", "headline": t},
                       {"archetype": "statement", "text": f"A point about {t.lower()}"}]
        _, man, _ = _build(tmp_path, f"agenda-{form}", slides, look="momentum", mode="keynote")
        agenda, divider = man["slides"][1], man["slides"][2]
        assert agenda["variant"] == form
        assert {"!!Chapter 1", "!!Chapter 2", "!!Chapter 3"} <= {e["name"] for e in agenda["elements"]}
        assert divider["transition"]["type"] == "morph" and "!!Chapter 1" in divider["morph_objects"], form


# ---- 1.26, second round: what four more trial decks turned up ------------------------------------------------------
def _quick(tmp_path, slides, look="obsidian", mode="pitch", name="t2", meta=None):
    spec = {"meta": {"title": name, "mode": mode, "look": look, **(meta or {})},
            "slides": [{"archetype": "title", "headline": "A plan the team *can run*"}] + slides
            + [{"archetype": "closing", "headline": "Thank you"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(p, tmp_path / name, render=False, history=None)
    man = json.loads((tmp_path / name / "presentation-source" / "manifest.json").read_text())
    return res, man, (tmp_path / name / "qa-report.md").read_text()


def test_a_part_that_settles_from_above_is_written_as_descend():
    """PowerPoint names an effect by its preset. `float_down` was written with Ascend's (42) and read back as
    "ascend", which failed the motion check on every portico with a lead."""
    from cps.animate import engine
    import inspect
    assert "42 if k == \"float_up\" else 47" in inspect.getsource(engine)
    assert M.KIND_TO_PPT["float_down"] == "descend" and M.KIND_TO_PPT["float_up"] == "ascend"


def test_the_orbit_passes_inside_the_converged_chips(tmp_path):
    items = ["Firewall", "SWG", "CASB", "ZTNA", "DLP", "IPS", "SD-WAN", "AI security"]
    ba = {"archetype": "before_after", "variant": "classic", "before": {"headline": "Each new threat got *another* tool", "items": items},
          "after": {"headline": "More threats, *no more tools*", "items": items}}
    res, man, _ = _quick(tmp_path, [ba], name="orbit")
    after = {e["name"]: e for e in man["slides"][2]["elements"]}
    orb = after["Platform Orbit"]
    cy, r = orb["y"] + orb["h"] / 2, orb["h"] / 2
    top, bottom = after["!!Chip 1"], after["!!Chip 5"]
    assert top["y"] + top["h"] < cy - r - 0.05 and bottom["y"] > cy + r + 0.05      # clear of both
    assert res["summary"]["fail"] == 0


def test_maturity_can_say_nobody_knows_where_we_stand(tmp_path):
    lv = [{"title": "Blind", "text": "No list of agents."}, {"title": "Inventory", "text": "Agents are listed."},
          {"title": "Governed", "text": "Every action is checked."}]
    res, man, _ = _quick(tmp_path, [{"archetype": "maturity", "headline": "Work out *where they are*", "levels": lv,
                                     "current": 0}], name="mat")
    names = [e["name"] for e in man["slides"][1]["elements"]]
    assert "Here Tag" not in names and "Climb" not in names and "Ahead" in names
    assert res["summary"]["fail"] == 0 and man["variety"]["forms"][0] == "maturity:stairs"      # the track needs a today


def test_a_layout_named_by_hand_says_what_it_leaves_out(tmp_path):
    pil = {"archetype": "pillars", "variant": "columns", "headline": "Three things *hold it up*", "lead": "One platform",
           "pillars": [{"title": "See", "text": "Every agent."}, {"title": "Know", "text": "Every risk."},
                       {"title": "Stop", "text": "Every attack."}]}
    _, _, report = _quick(tmp_path, [pil], name="lost")
    assert "the pillars layout 'columns' has no place for `lead`" in report


def test_a_cycle_with_a_centre_is_dealt_a_layout_that_draws_it():
    from cps.compose.archetypes import base
    spec = {"stages": [{"title": "Deploy"}, {"title": "Update"}, {"title": "Manage"}], "center": "Per appliance"}
    assert base.DROPS["cycle:knot"](spec) and base.DROPS["cycle:dish"](spec) and not base.DROPS["cycle:knot"]({**spec, "center": None})


def test_the_sonar_is_dealt_to_a_line_about_seeing_only():
    from cps.compose.archetypes import base
    assert base._about_seeing({"text": "You can't govern agents you can't *see*"})
    assert base._about_seeing({"text": "The cloud that spots the risk stops it"})
    assert not base._about_seeing({"text": "You can't stitch your way to *machine speed*"})


def test_the_closing_is_not_a_copy_of_the_title(tmp_path):
    _, man, _ = _quick(tmp_path, [{"archetype": "statement", "text": "Policy follows the *user*"}], look="daylight", name="close")
    ring = lambda s: next((round(e["x"], 2), round(e["y"], 2), round(e["w"], 2)) for e in s["elements"] if "Ring" in e["name"])
    assert ring(man["slides"][0]) != ring(man["slides"][-1])


def test_stretched_plan_beats_are_numbered():
    from cps import plan as P
    beats = [b["beat"] for b in P.plan("training", 16)]
    assert not any("(cont.)" in b for b in beats) and len(set(beats)) == len(beats)
    assert all(set(b) == {"beat", "archetypes"} for b in P.plan("strategy", 14))


def test_a_clean_deck_says_the_copy_was_read_and_notes_quote_the_sentence(tmp_path):
    st = {"archetype": "statement", "text": "Policy follows the *user*",
          "notes": "Open with the customer's own words. Then pause. It's not just a firewall, it's a platform. Move on."}
    _, _, report = _quick(tmp_path, [st], name="voice")
    assert "It's not just a firewall" in report and "Open with the customer" not in report.split("voice.machine")[1].split("\n")[1]
    _, _, clean = _quick(tmp_path, [{"archetype": "statement", "text": "Policy follows the *user*"}], name="voice2")
    assert "voice.read" in clean and "voice.machine" not in clean


def test_the_serpentine_sets_every_step_on_one_line_and_the_gantt_builds_in_a_calm_deck(tmp_path):
    steps = [{"title": "Both sides changed", "text": "Companies secure their own AI and face attackers who use it."},
             {"title": "Legacy is too slow", "text": "Protections were updated appliance by appliance."},
             {"title": "Enforced in seconds", "text": "A protection is created once and enforced everywhere."},
             {"title": "One platform stops it", "text": "Short."}]
    gantt = {"archetype": "gantt", "variant": "classic", "headline": "Every week has *one job*", "weeks": 4,
             "rows": [{"label": "Prepare", "start": 1, "end": 1, "state": "active"},
                      {"label": "Test", "start": 2, "end": 3}, {"label": "Decide", "start": 4, "end": 4}]}
    res, man, _ = _quick(tmp_path, [{"archetype": "process", "variant": "serpentine", "headline": "Four *beats*", "steps": steps},
                                    gantt], mode="strategy", look="daylight", name="serp")
    ys = {round(e["y"], 2) for e in man["slides"][1]["elements"] if e["name"].endswith(" Title") and e["name"].startswith("Step")}
    assert len(ys) == 1
    assert any(e["shape"].startswith("Row") or "Bar" in e["shape"] for e in man["slides"][2]["effects"]), man["slides"][2]["effects"][:3]


# ---- 1.26, third round: polish the reviewers of the trial decks asked for ------------------------------------------
def test_a_light_look_draws_stairs_and_plans_in_its_own_material(tmp_path):
    """On white, the steps a customer has not reached and the tracks of a plan were shaded grey blocks that read as
    switched off. The steps are the look's cards and the tracks a wash of brand green under white capsules."""
    lv = [{"title": "Blind"}, {"title": "Inventory", "text": "Agents are listed."}, {"title": "Governed", "text": "Every action is checked."}]
    gantt = {"archetype": "gantt", "variant": "classic", "headline": "Every week has *one job*", "weeks": 4,
             "rows": [{"label": "Prepare", "start": 1, "end": 1, "state": "done"}, {"label": "Test", "start": 2, "end": 3},
                      {"label": "Access", "start": 2, "end": 2, "state": "risk"}]}
    mat = {"archetype": "maturity", "variant": "stairs", "headline": "Work out *where they are*", "levels": lv, "current": 1}
    res, man, _ = _quick(tmp_path, [mat, gantt], look="daylight", mode="strategy", name="light")
    with zipfile.ZipFile(tmp_path / "light" / "presentation.pptx") as z:
        stairs, plan = z.read("ppt/slides/slide2.xml").decode(), z.read("ppt/slides/slide3.xml").decode()
    track = plan.split('name="Row 1 Track"')[1].split("</p:sp>")[0]
    assert "gradFill" in track and track.count("128461") >= 2 and "alpha" in track        # a green wash
    bar = plan.split('name="Bar 2.1"')[1].split("</p:sp>")[0]
    assert "FFFFFF" in bar and "outerShdw" in bar                                           # a white capsule, lifted
    lvl2 = stairs.split('name="Level 2"')[1].split("</p:sp>")[0]
    assert "outerShdw" in lvl2                                                              # the look's card, not a grey block
    assert res["summary"]["fail"] == 0


def test_the_zoom_detail_stands_in_the_middle_of_its_tile(tmp_path):
    zf = {"archetype": "zoom_focus", "variant": "classic", "headline": "Teams *can't govern* what they can't see",
          "items": [{"title": "Discover"}, {"title": "Assess"}, {"title": "Control"}], "focus": 2,
          "detail": {"headline": "Control stops a risky action *before it runs*", "text": "Agents act at machine speed."}}
    _, man, _ = _quick(tmp_path, [zf], name="zoom")
    els = {e["name"]: e for e in man["slides"][2]["elements"]}
    tile, title, text = els["!!Focus Tile 3"], els["!!Focus Title 3"], els["Focus Text"]
    above = title["y"] - tile["y"]
    below = tile["y"] + tile["h"] - (text["y"] + text["text_h"])
    assert above > 1.0 and below < 2.6 * above       # hung from the top, a short text left three times the room below


def test_a_red_icon_on_a_green_tile_is_set_in_white():
    _, svg = icons.icon_paths("firewall", "green")
    assert "FF3749" not in svg.read_text().upper()
    _, dark = icons.icon_paths("firewall", "dark")
    assert "FF3749" in dark.read_text().upper()      # on black it keeps its threat red


# ---- 1.26, fourth round: what five reviewers found reading every plug-in layout in all fourteen looks --------------
def _sample(tmp_path, arch, variant, i, look="obsidian", name="s4", **over):
    """One of a plug-in layout's own samples, built: (result, its elements by name, the slide's XML)."""
    from cps import formcheck
    lib = formcheck.samples()
    # sample numbers are not claims: one fact per slide keeps the number ledger quiet, as the form check does
    content = {"facts": ["Sample content for the form check"], **(lib.get((arch, variant)) or lib[arch])[i]}
    content.update(over)
    res, man, _ = _quick(tmp_path, [{"archetype": arch, "variant": variant, **content}], look=look, name=name)
    slide = man["slides"][1]
    assert slide.get("variant", variant) == variant, slide.get("handed_back")
    with zipfile.ZipFile(tmp_path / name / "presentation.pptx") as z:
        xml = z.read("ppt/slides/slide2.xml").decode()
    return res, {e["name"].lstrip("!"): e for e in slide["elements"]}, xml


def _shape(xml, name):
    return xml.split(f'name="{name}"')[1].split("</p:sp>")[0]


def test_icons_in_a_deck_are_drawn_in_one_ink(tmp_path):
    """The official set comes in three colour families (white, mint two-tone, threat red). Side by side in one row
    they read as three icon sets, and the mint ones carry dark cover shapes that showed as blots on a teal tile."""
    _, svg = icons.icon_paths("firewall", "dark", ink="00FFCC", cover="0B1F1C")
    txt = svg.read_text().upper()
    assert "FF705B" not in txt and "FF3749" not in txt and "00FFCC" in txt
    _, svg = icons.icon_paths("threat-prevention", "dark", ink="00FFCC", cover="0B1F1C")
    txt = svg.read_text().upper()
    assert "152A26" not in txt                       # the cover shapes take the colour of what the icon sits on
    cap = {"archetype": "capability_grid", "variant": "rail", "headline": "Eight services share *one policy*",
           "items": [{"title": "Firewall", "text": "Rules by app", "icon": "firewall"},
                     {"title": "Threat prevention", "text": "Files checked", "icon": "threat-prevention"},
                     {"title": "SD-WAN", "text": "The best path", "icon": "sd-wan"}]}
    for mode, same in (("matched", True), ("official", False)):
        _, man, _ = _quick(tmp_path, [cap], name=f"icons-{mode}", meta={} if same else {"icons": "official"})
        srcs = [e["meta"]["src"] for e in man["slides"][1]["elements"] if e["role"] == "icon"]
        assert len(srcs) == 3
        assert all("/one-" in s for s in srcs) is same      # `meta.icons: official` keeps the three families


def test_crown_tiles_start_their_titles_on_one_line(tmp_path):
    res, els, _ = _sample(tmp_path, "bento", "crown", 2, name="crown")      # one tile has a line of detail, one has none
    titles = [e for n, e in els.items() if n.startswith("Tile ") and n.endswith(" Title") and n != "Tile 1 Title"]
    assert len(titles) >= 2 and len({round(t["y"], 3) for t in titles}) == 1
    assert res["summary"]["fail"] == 0


def test_five_ring_cards_are_one_size(tmp_path):
    pts = ["Review every rule each quarter", "Name an owner for each site", "Test changes on last week's traffic",
           "Read the weekly threat digest", "Retire what nobody uses"]
    res, man, _ = _quick(tmp_path, [{"archetype": "ring_list", "variant": "columns", "headline": "Habits the console *makes easy*",
                                     "items": pts}], name="cols")
    cards = [e for e in man["slides"][1]["elements"] if e["name"].endswith(" Card")]
    assert len(cards) == 5 and len({round(c["h"], 3) for c in cards}) == 1
    assert cards[3]["y"] > cards[0]["y"] + 0.2       # the short column stands half a row down
    assert res["summary"]["fail"] == 0


def test_one_outcome_fills_its_band(tmp_path):
    res, els, _ = _sample(tmp_path, "case_study", "results", 1, name="one")
    assert "Outcome Ring" in els and els["Outcome 1 Value"]["size_pt"] >= 54
    assert res["summary"]["fail"] == 0


def test_two_stats_in_rows_are_set_large_and_level(tmp_path):
    res, els, _ = _sample(tmp_path, "stat_row", "rows", 1, name="rows")
    assert els["Stat 1 Value"]["size_pt"] >= 70
    ring, lab, src = els["Stat 1 Ring"], els["Stat 1 Label"], els["Stat 1 Source"]
    block_mid = (lab["y"] + src["y"] + src["h"]) / 2
    assert abs(block_mid - (ring["y"] + ring["h"] / 2)) < 0.08      # the label and its source centre on the Ring
    assert els["Stat 1 Value"]["x"] == base.L                       # the numbers start at the margin
    assert res["summary"]["fail"] == 0


def test_the_portico_is_built_of_stone_not_ticks(tmp_path):
    res, els, _ = _sample(tmp_path, "pillars", "portico", 0, name="portico", lead=None)
    assert not [n for n in els if "Flute" in n]
    assert els["Lintel"]["meta"].get("material") == "stone" and els["Plinth Lower"]["meta"].get("material") == "stone"
    assert "Pillar 1 Base" in els
    assert res["summary"]["fail"] == 0


def test_a_ladder_fills_the_width_and_plain_points_go_to_the_rail(tmp_path):
    """2.0 review: a ladder of points with no detail stood narrow in the middle of the slide, its rungs running to
    an empty rail. A rung now holds a point and its detail across the full width; plain points are a rail's."""
    full = {"archetype": "ring_list", "variant": "ladder", "headline": "What changes *on day one*",
            "items": [{"title": "One policy everywhere", "text": "The same rules reach a depot and head office."},
                      {"title": "No VPN for remote staff", "text": "Access follows the person from home to head office."},
                      {"title": "One console", "text": "Five admin screens become one."}]}
    plain = {"archetype": "ring_list", "variant": "ladder", "headline": "What changes *on day one*",
             "items": ["Every site runs the same policy", "Remote users skip the VPN", "One console replaces five"]}
    res, man, _ = _quick(tmp_path, [full, plain], name="ladder")
    assert man["slides"][1].get("variant") == "ladder" and man["slides"][2].get("variant") != "ladder"
    els = {e["name"].lstrip("!"): e for e in man["slides"][1]["elements"]}
    head = next(e for e in man["slides"][1]["elements"] if e["role"] == "title")
    ring, title, text, rung = els["Item 1 Ring"], els["Item 1 Title"], els["Item 1 Text"], els["Item 1 Rung"]
    assert abs(ring["x"] - head["x"]) < 0.02                      # the block starts where the headline does
    assert rung["x"] + rung["w"] > 12.6                           # and its rungs run to the right margin
    assert text["x"] > title["x"] + 3.0                           # the detail stands on the same rung, at the right
    assert abs((title["y"] + title["h"]) - (text["y"] + text["h"])) < 0.03
    assert res["summary"]["fail"] == 0


def test_a_stage_on_the_way_to_the_target_is_not_greyed(tmp_path):
    res, els, xml = _sample(tmp_path, "maturity", "track", 1, look="daylight", name="track")
    assert els["Level 4 Title"]["color"] == els["Level 5 Title"]["color"]        # current 3, target 5
    target = els["Level 5 Station"]
    planned = els["Planned"]
    assert planned["x"] + planned["w"] <= target["x"] + 0.01                       # the rail stops at the Ring's rim
    assert res["summary"]["fail"] == 0


def test_the_ribbon_ends_one_fold_after_the_last_event(tmp_path):
    ev = [{"date": f"Q{i}", "title": f"Milestone {i}"} for i in range(1, 8)]
    res, man, _ = _quick(tmp_path, [{"archetype": "timeline", "variant": "ribbon", "headline": "Seven *milestones*",
                                     "events": ev}], name="ribbon")
    els = man["slides"][1]["elements"]
    faces = [e for e in els if e["name"].lstrip("!").startswith("Ribbon Face")]
    dots = [e for e in els if e["name"].lstrip("!").endswith(" Dot")]
    assert len(faces) == len(dots) + 1               # one face in, one between each pair, one out: no empty folds
    assert res["summary"]["fail"] == 0


def test_chevrons_and_stairs_keep_to_greens_that_read_on_the_surface(tmp_path):
    _, els, _ = _sample(tmp_path, "process", "chevrons", 1, look="pulse", name="chev")
    plates = [e for n, e in els.items() if n.endswith(" Plate")]
    assert len({p["fill"] for p in plates}) <= 2     # one green for the band, one for the lit plate
    _, _, xml = _sample(tmp_path, "timeline", "stairs", 0, look="daylight", name="stairs")
    first = _shape(xml, "Event 1 Step")
    assert "002C28" not in first and "003E34" not in first       # no near-black column on white


def test_the_capability_rail_ends_in_an_arrow(tmp_path):
    _, els, xml = _sample(tmp_path, "capability_grid", "rail", 0, name="rail")
    rails = sorted(n for n in els if n.startswith("Rail ") and n[5:].isdigit())
    assert "tailEnd" in _shape(xml, rails[-1]) and "tailEnd" not in _shape(xml, rails[0])


def test_a_dark_slide_in_a_light_deck_takes_the_dark_footer(tmp_path):
    from pptx import Presentation
    quote = {"archetype": "quote", "variant": "card", "surface": "pine", "name": "Sample Speaker", "role": "Head of IT",
             "quote": "We closed four data centres and *nobody noticed*."}
    stat = {"archetype": "statement", "text": "One platform, *one policy*"}
    _quick(tmp_path, [quote, stat], look="brief", name="footer")
    prs = Presentation(tmp_path / "footer" / "presentation.pptx")
    names = [s.slide_layout.slide_master.name for s in prs.slides]
    # the pine slide stands on the dark master (white logo, light page number); its light neighbours do not
    assert names[1] == "Cato Dark" and names[2] == "Cato Light"


def test_one_row_of_lamps_is_as_tall_as_its_words(tmp_path):
    res, els, _ = _sample(tmp_path, "switchboard", "lamps", 0, name="lamps")
    tile, text = els["Control 2 Tile"], els["Control 2 Text"]
    empty = tile["y"] + tile["h"] - (text["y"] + text["text_h"])
    assert empty < 0.75 and els["Control 1 Title"]["size_pt"] >= 17      # 2.1: Inter Bold sets wider than SemiBold did
    assert res["summary"]["fail"] == 0


def test_a_short_ledger_is_set_larger_and_its_plate_stays_on_the_margin(tmp_path):
    res, els, _ = _sample(tmp_path, "table", "ledger", 2, name="short")
    assert els["Row 1 Cell 1"]["size_pt"] >= 16 and els["Row 1"]["h"] >= 0.72
    _, els, _ = _sample(tmp_path, "table", "ledger", 0, look="daylight", name="plate")
    plate = els["Highlight Column"]
    assert plate["x"] + plate["w"] <= base.R + 0.005
    assert res["summary"]["fail"] == 0


def test_option_rows_without_a_value_run_their_points_across(tmp_path):
    rows = {"archetype": "options", "variant": "rows", "headline": "Both pilots worked, and we can *fund one*",
            "options": [{"name": "Branch pilot", "points": ["Six sites in two regions", "Circuit costs down", "Users noticed nothing"]},
                        {"name": "Remote access pilot", "points": ["Four hundred users", "The VPN is switched off",
                                                                   "Fewer help desk calls"]}]}
    res, man, _ = _quick(tmp_path, [rows], look="daylight", name="rows-wide")
    pts = [e for e in man["slides"][1]["elements"] if "Point" in e["name"] and e["text"] and e["name"].lstrip("!").startswith("Option 1")]
    assert len(pts) == 3 and len({round(p["y"], 2) for p in pts}) == 1        # three points on one line, across the row
    assert res["summary"]["fail"] == 0


def test_a_warning_number_is_not_set_in_green(tmp_path):
    _, els, _ = _sample(tmp_path, "exec_summary", "lead", 1, look="daylight", name="lead")
    risky = [n for n in els if n.endswith(" Metric") and els[n]["text"].startswith("+8")]
    assert risky and els[risky[0]]["color"] == els["Headline"]["color"]
