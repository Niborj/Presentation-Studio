"""1.19: every look leads with a form of its own, but only where the content suits it - a look's preference never
drops items, invents a "we are here", or breaks a slide that has a motion background."""
import json

import yaml

from cps import build as B
from cps.compose.archetypes.base import EXPLICIT, FITS, VARIANTS
from cps.compose.looks import LOOKS

FACTS = [{"id": "F1", "assumption": True, "text": "synthetic 73%", "value": "73%"},
         {"id": "F2", "assumption": True, "text": "synthetic estate of 41 tools, 1 after", "value": "41 1"}]
PHASES = [{"label": "Now", "timeframe": "Weeks 0-6", "title": "Connect", "items": ["Sites and users"]},
          {"label": "Next", "timeframe": "Weeks 6-12", "title": "Secure", "items": ["Retire SWG and VPN"]},
          {"label": "Later", "timeframe": "Quarter 2", "title": "Optimise", "items": ["AI security controls"]}]
STAGES = [{"title": t} for t in ("Connect", "Classify", "Inspect", "Enforce", "Learn")]
SPOKES = [{"title": t, "text": "A part of the estate"} for t in
          ("Branches", "Remote users", "Data centers", "Cloud apps", "AI agents", "IoT and OT", "Partners", "Labs")]


def _variants(tmp_path, slides, look, name):
    spec = {"meta": {"title": f"Signatures {name}", "mode": "strategy", "look": look}, "facts": FACTS,
            "slides": [{"archetype": "title", "headline": "Where this *goes*"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    report = (out / "qa-report.md").read_text()
    return res, [s.get("variant") for s in man["slides"][1:-1]], report


def test_every_look_leads_with_a_form_it_can_draw():
    for name, look in LOOKS.items():
        if look.strict:                     # Cato Official adds no form of its own to the Hub (2.1)
            assert not look.variants, name
            continue
        assert look.variants, name
        for arch, form in look.variants.items():
            assert form in VARIANTS[arch] + EXPLICIT.get(arch, ()), (name, arch, form)


def test_a_look_form_waits_for_content_that_suits_it(tmp_path):
    hub = {"archetype": "hub_spoke", "headline": "Everything meets in *one platform*", "hub": "Cato SASE Platform"}
    # graphite's beacon holds six spokes: eight keep the usual hub and every spoke, with nothing to warn about
    res, v, report = _variants(tmp_path, [{**hub, "spokes": SPOKES[:5]}], "graphite", "beacon")
    assert v == ["beacon"] and res["summary"]["fail"] == 0
    res, v, report = _variants(tmp_path, [{**hub, "spokes": SPOKES}], "graphite", "eight")
    assert v != ["beacon"] and "showing 6" not in report
    # brief's gauge and rim say "we are here": only when the spec says where
    rd = {"archetype": "roadmap", "facts": ["F1"], "headline": "Three phases", "phases": PHASES}
    cy = {"archetype": "cycle", "headline": "One loop", "stages": STAGES}
    _, v, _ = _variants(tmp_path, [rd, cy], "brief", "unplaced")
    assert "gauge" not in v and "rim" not in v
    lit = [dict(s, highlight=True) if i == 2 else s for i, s in enumerate(STAGES)]
    _, v, _ = _variants(tmp_path, [{**rd, "current": 2}, {**cy, "stages": lit}], "brief", "placed")
    assert v == ["gauge", "rim"]


def test_new_signatures_land_on_first_use(tmp_path):
    cases = {
        "obsidian": ({"archetype": "orbit", "headline": "Five services", "center": "Cato SASE Platform",
                      "items": [{"label": t} for t in ("SD-WAN", "SSE", "XDR", "AI security", "DEM")]}, "iso"),
        # frost is drawn when asked for (1.26): its glass blurs half the last line, so it is never dealt as a surprise
        "daylight": ({"archetype": "statement", "variant": "frost", "text": "Securing it *shouldn't be* hard"}, "frost"),
        "editorial": ({"archetype": "big_number", "headline": "Most teams feel the strain", "value": "73%",
                       "label": "of respondents (synthetic)", "facts": ["F1"]}, "slice"),
        "boardroom": ({"archetype": "stat_row", "headline": "Example results", "facts": ["F2"],
                       "stats": [{"value": "41", "label": "tools before"}, {"value": "1", "label": "platform after"}]},
                      "glass"),
        "schematic": ({"archetype": "converge", "headline": "Four teams *become one*", "hub": {"title": "Cato"},
                       "inputs": [{"title": t} for t in ("Networking", "Security", "Access", "Operations")]}, "lock"),
    }
    for look, (slide, form) in cases.items():
        res, v, _ = _variants(tmp_path, [slide], look, look)
        assert v == [form] and res["summary"]["fail"] == 0, (look, v)
    assert FITS[("converge", "lock")]({"inputs": [1, 2, 3]}) is False


def test_drawn_statements_step_aside_for_a_motion_background(tmp_path):
    for form in ("paper", "sonar", "frost"):
        st = {"archetype": "statement", "variant": form, "text": "Securing it *shouldn't be* hard",
              "background": "ring-ripple"}
        res, v, _ = _variants(tmp_path, [st], "obsidian", f"bg-{form}")
        assert v == ["ring"] and res["summary"]["fail"] == 0
