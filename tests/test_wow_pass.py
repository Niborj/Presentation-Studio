"""1.11: the wow pass - the gallery's weakest compositions rebuilt (stat cards, a quote with presence, the case study as
a journey, a ghosted old way, balanced lists and zoom tiles, warm chart bars, light that never pulses in step)."""
import json
import re
import zipfile

import yaml

from cps import build as B
from cps.compose import fx, living

FACTS = [{"id": "F1", "assumption": True, "text": "synthetic values 4 60 3 40% 3 weeks 12 18 27 41 73%",
          "value": "4 60 3 40% 3 12 18 27 41 73%"}]


def _build(tmp_path, slides, look="obsidian", name="d", mode="pitch"):
    spec = {"meta": {"title": f"Wow {name}", "mode": mode, "look": look}, "facts": FACTS,
            "slides": [{"archetype": "title", "headline": "A deck that *earns* its slides"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    report = (out / "qa-report.md").read_text()
    warns = [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l)
             and not any(n in l for n in ("variety", "narrative", "deck.repetition"))]
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    return res, warns, man, zipfile.ZipFile(out / "presentation.pptx")


def _els(man, k=1):
    return {e["name"]: e for e in man["slides"][k]["elements"]}


STATS = {"archetype": "stat_row", "headline": "Three numbers from a *typical stack*", "facts": ["F1"],
         "stats": [{"value": "4", "label": "separate consoles"}, {"value": "60", "label": "days per change", "highlight": True},
                   {"value": "3", "label": "teams per policy change"}]}


def test_stat_row_sets_numbers_on_cards(tmp_path):
    for look in ("obsidian", "daylight", "relief", "brief"):
        res, warns, man, _ = _build(tmp_path, [{**STATS, "variant": "cards"}], look=look, name=f"stats-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        values = [els[f"Stat {i} Value"] for i in (1, 2, 3)]
        assert len({e["size_pt"] for e in values}) == 1                       # one type size for the set
        assert "Stat 2 Ring" in els and "Stat 1 Ring" not in els               # only the lit card carries the Ring
        cards = [els[f"Stat {i} Card"] for i in (1, 2, 3)]
        assert all(c_["y"] + c_["h"] <= 6.3 for c_ in cards)
        assert cards[0]["y"] > 2.0                                             # centred, not hanging from the headline


def test_quote_is_set_by_length_and_centred(tmp_path):
    short = {"archetype": "quote", "variant": "left", "quote": "Security is complex. Securing it shouldn't be.",
             "name": "Brand Hub", "role": "Voice principle", "source": "Cato Brand Hub"}
    long_ = dict(short, quote="We moved forty branches, two data centres and every remote user onto one platform in a "
                              "quarter, and the security team finally sees the whole estate in one place.")
    res, warns, man, _ = _build(tmp_path, [short, {"archetype": "statement", "text": "Short lines are set *big*"}, long_],
                                name="quotes")
    assert res["summary"]["fail"] == 0 and not warns, warns
    q_short, q_long = _els(man, 1)["Quote"], _els(man, 3)["Quote"]
    assert q_short["size_pt"] >= 50 and q_long["size_pt"] <= 40
    assert 2.0 < q_short["y"] < 3.6                                             # on the optical centre
    assert "Quote Rule" in _els(man, 1)


def test_case_study_reads_as_a_journey(tmp_path):
    cs = {"archetype": "case_study", "variant": "story", "customer": "Example customer", "headline": "One platform replaced a stack",
          "challenge": "Sites and remote users secured by separate tools.", "solution": "Converged on one platform.",
          "outcomes": [{"value": "40%", "label": "less time on policy changes"}, {"value": "3 weeks", "label": "to connect"}],
          "facts": ["F1"]}
    res, warns, man, _ = _build(tmp_path, [cs], name="case")
    assert res["summary"]["fail"] == 0 and not warns, warns
    els = _els(man)
    assert els["Outcome Panel"]["meta"]["material"] == "feature"
    assert {"Story Link 1", "Story Link 2"} <= set(els) and els["Story Link 1"]["meta"]["lit"]
    assert any(n.startswith("Light S2 Story Light") for n in els)


def test_comparison_ghosts_the_old_way(tmp_path):
    cmp_ = {"archetype": "comparison", "variant": "panel", "headline": "From fragmented tools to *one platform*",
            "left": {"label": "Point products", "points": ["A console per tool", "Policies drift"]},
            "right": {"label": "Cato SASE Platform", "points": ["One console", "One policy"]}}
    res, warns, man, z = _build(tmp_path, [cmp_], name="cmp")
    assert res["summary"]["fail"] == 0 and not warns, warns
    xml = z.read("ppt/slides/slide2.xml").decode()
    ghost = re.search(r'name="Left Panel".*?</p:sp>', xml, re.S).group(0)
    assert '<a:noFill/>' in ghost and 'prstDash val="dash"' in ghost


def test_ring_list_is_composed_across_the_slide(tmp_path):
    items = [{"title": "One policy everywhere", "text": "Created once"}, {"title": "One view of every edge"},
             {"title": "One engine to tune"}]
    bare = {"archetype": "ring_list", "variant": "rail", "headline": "What changes for the team", "items": items}
    led = dict(bare, lead="Three changes the team feels in the first month.")
    res, warns, man, _ = _build(tmp_path, [bare, {"archetype": "statement", "text": "A list can fill the *frame*"}, led], name="list")
    assert res["summary"]["fail"] == 0 and not warns, warns
    assert "List Super Ring" in _els(man, 1) and "List Super Ring" not in _els(man, 3)
    first = _els(man, 1)["Item 1 Ring"]
    assert first["y"] > 2.4                                                     # a short list sits lower, centred


def test_chart_quiet_bars_stay_green_on_dark(tmp_path):
    ch = {"archetype": "chart", "headline": "Tools grow, *visibility does not*", "facts": ["F1"],
          "chart": {"type": "column", "categories": ["2023", "2024", "2025", "2026"],
                    "series": [{"name": "Tools", "values": [12, 18, 27, 41]}], "highlight": 4}}
    res, warns, man, z = _build(tmp_path, [ch], name="chart")
    assert res["summary"]["fail"] == 0, res["fails"]
    xml = next(z.read(n).decode() for n in z.namelist() if re.match(r"ppt/charts/chart\d+\.xml$", n))
    points = "".join(re.findall(r"<c:dPt>.*?</c:dPt>", xml, re.S))
    assert 'val="006F53"' in points and 'val="969696"' not in points


def test_glass_is_lit_from_the_top_left():
    fill, line, _ = fx.glass()
    assert 'ang="2700000"' in fill and 'ang="2700000"' in line          # 45 degrees, not top-to-bottom


def test_loops_do_not_pulse_in_step():
    assert len(set(living.MISMATCH)) == len(living.MISMATCH)
    periods = {int(3200 * f) for f in living.MISMATCH}
    assert len(periods) == len(living.MISMATCH) and all(p % 3200 for p in periods if p != 3200)


def test_type_divider_stands_its_number_in_outline(tmp_path):
    sec = {"archetype": "section", "variant": "type", "headline": "Why the old model breaks"}
    res, warns, man, z = _build(tmp_path, [sec], name="numeral")
    assert res["summary"]["fail"] == 0 and not warns, warns
    els = _els(man)
    num = els["Section Numeral"]
    assert num["role"] == "decor" and num["meta"]["outline"]
    xml = z.read("ppt/slides/slide2.xml").decode()
    run = re.search(r'name="Section Numeral".*?</p:sp>', xml, re.S).group(0)
    assert '<a:ln w=' in run and "<a:noFill/>" in run                  # stroke only, no fill
    head = next(e for e in man["slides"][1]["elements"] if e["role"] == "title")
    assert head["x"] + head["w"] <= num["x"] + 0.01                     # the headline never runs into it


def test_paper_statement_cuts_layers_from_the_background(tmp_path):
    st = {"archetype": "statement", "variant": "paper", "text": "More threats don't have to mean *more tools.*"}
    res, warns, man, z = _build(tmp_path, [st], look="momentum", name="paper", mode="keynote")
    assert res["summary"]["fail"] == 0 and not warns, warns
    xml = z.read("ppt/slides/slide2.xml").decode()
    assert xml.count('useBgFill="1"') == 7                              # the base and six slanted layers
    assert "<a:blipFill" in xml.split("<p:spTree>")[0]                  # the slide's own background is an image
    els = _els(man)
    assert not any(n.startswith(("Atmosphere", "!!Ambient")) for n in els)
    effects = man["slides"][1]["effects"]
    travels = [e for e in effects if e["kind"] == "travel"]
    assert len(travels) == 6 and all(e.get("ambient") is not True for e in travels)
    # Momentum chooses the paper itself for its first statement
    res2, _, man2, _ = _build(tmp_path, [{"archetype": "statement", "text": "One platform, *one policy*"}],
                              look="momentum", name="paper-pref", mode="keynote")
    assert man2["slides"][1].get("variant") == "paper"


def test_agenda_lights_the_chapter_we_are_in(tmp_path):
    ag = {"archetype": "agenda", "variant": "tiles", "headline": "Agenda", "active": 2,
          "items": ["Why the old model breaks", "The converged platform", "Proof in practice", "The path forward"]}
    res, warns, man, _ = _build(tmp_path, [ag], name="agenda")
    assert res["summary"]["fail"] == 0 and not warns, warns
    els = _els(man)
    assert els["Agenda 2 Tile"]["meta"]["material"] == "feature"
    assert els["Agenda 1 Tile"]["meta"].get("material") != "feature"


def test_momentum_chapters_are_paper_chevrons(tmp_path):
    secs = [{"archetype": "section", "headline": "Why the old model breaks"},
            {"archetype": "statement", "text": "One platform, *one policy*"},
            {"archetype": "section", "headline": "How the platform works"}]
    res, warns, man, z = _build(tmp_path, secs, look="momentum", name="chevrons", mode="keynote")
    assert res["summary"]["fail"] == 0 and not warns, warns
    assert [man["slides"][k].get("variant") for k in (1, 3)] == ["chevrons", "chevrons"]   # one style for every chapter
    xml = z.read("ppt/slides/slide2.xml").decode()
    assert xml.count('useBgFill="1"') == 5
    glides = [e for e in man["slides"][1]["effects"] if e["kind"] == "glide"]
    assert len(glides) == 4


def test_fragmented_tools_raise_their_own_alerts(tmp_path):
    ba = {"archetype": "before_after", "variant": "classic",
          "before": {"headline": "Today: every new risk adds *another tool*",
                     "items": ["SWG", "CASB", "Firewall", "SD-WAN", "ZTNA", "DLP", "IPS", "RBI"]},
          "after": {"headline": "With Cato: *one platform* and one policy", "center": "Cato SASE Platform"}}
    res, warns, man, _ = _build(tmp_path, [ba], name="alerts")
    assert res["summary"]["fail"] == 0, res["fails"]
    before, after = _els(man, 1), _els(man, 2)
    assert {"Alert 1", "Alert 2", "Alert 3"} <= set(before) and not any(n.startswith("Alert") for n in after)
    loops = [e for e in man["slides"][1]["effects"] if e["kind"] == "breathe"]
    assert len(loops) >= 3


def test_table_cells_are_checked_for_contrast(tmp_path):
    """Table cells are not elements, so a green-on-green header slipped past QA until the composer recorded them."""
    tb = {"archetype": "table", "variant": "classic", "headline": "What changes for the *security team*", "highlight_column": 3,
          "columns": ["Capability", "Today", "With Cato"],
          "rows": [["Policy", "Per product", "One policy"], ["Visibility", "Per console", "One view"]]}
    for look in ("obsidian", "daylight", "brief"):
        res, warns, man, _ = _build(tmp_path, [tb], look=look, name=f"table-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        cells = _els(man)["Table"]["meta"]["cells"]
        from cps.core import contrast
        assert cells and all(contrast(x["color"], x["fill"]) >= 4.5 for x in cells), (look, cells)


def test_infinity_loop_runs_light_around_a_figure_eight(tmp_path):
    cy = {"archetype": "cycle", "variant": "infinity", "headline": "Detection and response feed each other",
          "center": "Cato XDR", "stages": [{"title": t} for t in ("Detect", "Investigate", "Respond", "Harden")]}
    six = dict(cy, headline="Build and run as one loop", lead="Every change ships through the same pipeline.",
               stages=[{"title": t} for t in ("Plan", "Build", "Test", "Release", "Operate", "Learn")])
    six.pop("center")
    for look in ("obsidian", "daylight", "relief"):
        res, warns, man, _ = _build(tmp_path, [cy, {"archetype": "statement", "text": "Every pass is *faster*"}, six],
                                    look=look, name=f"inf-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert ("Infinity Groove" if look == "relief" else "Infinity Band") in els
        assert "Infinity Hub" in els and any(n.startswith("Light S2 Infinity Light") for n in els)
    # Relief chooses the eight for its first cycle
    res, _, man, _ = _build(tmp_path, [dict(cy, variant=None)], look="relief", name="inf-pref")
    assert man["slides"][1].get("variant") == "infinity"


def test_big_number_on_terraces(tmp_path):
    bn = {"archetype": "big_number", "variant": "terraces", "headline": "Most teams already *feel the strain*",
          "value": "73%", "label": "of respondents in a sample survey", "facts": ["F1"]}
    for look in ("obsidian", "daylight", "relief"):
        res, warns, man, _ = _build(tmp_path, [bn], look=look, name=f"terr-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert all(f"Terrace {k}" in els for k in range(1, 6))
        breathes = [e for e in man["slides"][1]["effects"] if e["kind"] == "breathe"]
        assert len({e["duration_ms"] for e in breathes}) == 5                 # five periods, never in step


def test_acronym_spells_the_word_on_cards(tmp_path):
    ac = {"archetype": "acronym", "variant": "classic", "headline": "What SASE actually means",
          "letters": [{"term": "Secure", "text": "Every flow inspected inline"}, {"term": "Access", "text": "Users and sites"},
                      {"term": "Service", "text": "Delivered from the cloud"},
                      {"term": "Edge", "text": "At the nearest PoP", "highlight": True}]}
    for look in ("obsidian", "daylight", "relief", "brief"):
        res, warns, man, _ = _build(tmp_path, [ac], look=look, name=f"acr-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert "".join(els[f"Letter {i}"]["text"] for i in range(1, 5)) == "SASE"
        assert len({els[f"Letter {i}"]["size_pt"] for i in range(1, 5)}) == 1
        assert els["Letter 4 Card"]["meta"]["material"] == "feature"


def test_calendar_puts_the_plan_on_a_real_month(tmp_path):
    cal = {"archetype": "calendar", "variant": "classic", "headline": "March holds the cutover, with a *freeze*", "month": "March", "year": 2026,
           "events": [{"date": 3, "label": "Design workshop", "kind": "workshop"},
                      {"from": 9, "to": 13, "label": "Wave 1 window", "kind": "window"},
                      {"date": 16, "label": "Policy cut-over", "kind": "milestone"},
                      {"from": 26, "to": 31, "label": "Quarter-end freeze", "kind": "freeze"}]}
    for look in ("obsidian", "daylight", "relief"):
        res, warns, man, _ = _build(tmp_path, [cal], look=look, name=f"cal-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert sum(n.startswith("Day ") for n in els) == 31
        assert "Event 2 Bar 3" in els                         # 9-13 March is one week row (1 March is a Sunday)
        assert {"Event 4 Bar 5", "Event 4 Bar 6"} <= set(els)  # the freeze crosses into the last row
        assert "Event 3 Ring" in els and "Event 1 Dot" in els
        dates = [els[f"Rail {k} Date"]["text"] for k in range(1, 5)]
        assert dates == ["3 MAR", "9-13 MAR", "16 MAR", "26-31 MAR"]


def test_exploded_stack_opens_with_morph(tmp_path):
    ly = {"archetype": "layers", "explode": True, "headline": "Inside, four layers work as *one*",
          "closed_headline": "From the outside it is one platform",
          "layers": [{"title": t, "items": ["A", "B"]} for t in ("Management", "Security", "Network", "Edges")]}
    res, warns, man, _ = _build(tmp_path, [ly], name="explode")
    assert res["summary"]["fail"] == 0 and not warns, warns
    a, b = man["slides"][1], man["slides"][2]
    assert a["archetype"] == "layers:closed" and b["archetype"] == "layers"
    assert b["transition"]["type"] == "morph"
    pa = {e["name"]: e for e in a["elements"] if e["name"].startswith("!!Layer")}
    pb = {e["name"]: e for e in b["elements"] if e["name"].startswith("!!Layer")}
    assert set(pa) == set(pb) and len(pa) == 4
    spread = lambda d: max(e["y"] for e in d.values()) - min(e["y"] for e in d.values())   # noqa: E731
    assert spread(pb) > 3 * spread(pa)                                                    # the stack opens
    assert not any(e["kind"] == "glide" and e["shape"].startswith("!!Layer") for e in b["effects"])


def test_bounce_is_written_as_powerpoint_writes_it():
    """PowerPoint 2010's bounce (Maps bundle, Europe #1): p14:presetBounceEnd on the effect, p14:bounceEnd on its
    motion, the timing inside an AlternateContent whose Fallback is the same timing without them. A movie export
    showed the landing overshoot and settle (1.11). Slides without a bounce keep their plain timing."""
    from lxml import etree
    from cps.animate import engine
    P14 = "{http://schemas.microsoft.com/office/powerpoint/2010/main}"
    plan = engine.MotionPlan().add(engine.Effect(5, "glide", dy=-0.05, dur_ms=700, bounce=60),
                                   engine.Effect(6, "fade", "with", dur_ms=400))
    wrap = engine.build_timing(plan)
    assert etree.QName(wrap).localname == "AlternateContent"
    choice, fallback = wrap[0], wrap[1]
    assert choice.get("Requires") == "p14"
    rich = choice.find(engine.P + "timing")
    assert rich is not None and len([c for c in rich.iter(engine.P + "cTn") if c.get(P14 + "presetBounceEnd") == "60000"]) == 1
    assert len([a for a in rich.iter(engine.P + "anim") if a.get(P14 + "bounceEnd") == "60000"]) == 2
    assert "bounceEnd" not in etree.tostring(fallback).decode()               # older readers get a clean glide
    assert not any(c.get("_bounce") for c in wrap.iter(engine.P + "cTn"))
    plain = engine.build_timing(engine.MotionPlan().add(engine.Effect(5, "glide", dy=-0.05)))
    assert etree.QName(plain).localname == "timing"                         # no bounce, no wrapper


def test_calm_looks_land_without_a_bounce(tmp_path):
    ac = {"archetype": "acronym", "variant": "classic", "headline": "What SASE actually means",
          "letters": [{"term": t, "text": "x"} for t in ("Secure", "Access", "Service", "Edge")]}
    for look, want in (("obsidian", True), ("boardroom", False)):
        res, warns, man, z = _build(tmp_path, [ac], look=look, name=f"bounce-{look}")
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert ("presetBounceEnd" in xml) is want, look


def test_spoke_dish_divides_one_dish_with_straight_spokes(tmp_path):
    cy = {"archetype": "cycle", "variant": "dish", "headline": "Every flow passes the same five stages",
          "stages": [{"title": t} for t in ("Decrypt", "Classify", "Inspect", "Enforce", "Log")]}
    cy["stages"][2]["highlight"] = True
    for look in ("obsidian", "daylight", "relief"):
        res, warns, man, _ = _build(tmp_path, [cy], look=look, name=f"dish-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert sum(n.startswith("Spoke ") for n in els) == 5 and "Stage 3 Sector" in els
        assert all(els[f"Stage {i} Label"]["y"] + els[f"Stage {i} Label"]["h"] <= 6.45 for i in range(1, 6))


def test_road_climbs_in_steps(tmp_path):
    rd = {"archetype": "roadmap", "variant": "road", "shape": "steps", "headline": "Three phases, each a step *up*",
          "phases": [{"label": f"Phase {k}", "title": t, "items": ["x"]} for k, t in ((1, "Connect"), (2, "Secure"),
                                                                                     (3, "Optimise"))]}
    res, warns, man, _ = _build(tmp_path, [rd], name="steps")
    assert res["summary"]["fail"] == 0 and not warns, warns
    chips = [_els(man)[f"Phase {k} Chip"] for k in (1, 2, 3)]
    assert chips[0]["y"] > chips[1]["y"] > chips[2]["y"]                     # each tread higher than the last
