"""1.10: Relief's controls from the Neumorphic bundle (g4 N4, N5, N8) - the dial gauge, inset faders and the groove
road - in every look, chosen only on request or by the Relief look. Without PowerPoint."""
import json
import re
import zipfile

import pytest
import yaml

from cps import build as B
from cps.compose.archetypes import relief
from cps.compose.archetypes.base import EXPLICIT, VARIANTS, Ctx

FACTS = [{"id": "F1", "assumption": True, "text": "synthetic values 92 78 64 41 95 88 72 60 45 30 8 22 35 140 60 260",
          "value": "92 78 64 41 95 88 72 60 45 30 8 22 35 140 60 260"}]
DIAL = {"archetype": "ring_stats", "headline": "Most of the estate already runs on *one policy*", "facts": ["F1"],
        "stats": [{"percent": 92, "label": "of sites under one policy", "highlight": True},
                  {"percent": 64, "label": "of apps behind ZTNA"}]}
FADERS = {"archetype": "ring_stats", "variant": "faders", "headline": "Adoption by capability after *six months*",
          "facts": ["F1"], "stats": [{"percent": p, "label": l} for p, l in
                                     ((95, "SD-WAN"), (88, "SWG"), (72, "ZTNA"), (60, "CASB"), (45, "DLP"), (30, "XDR"))]}
RANGES = {"archetype": "range_bars", "headline": "Latency to the apps that matter, *before and after*", "facts": ["F1"],
          "unit": "ms", "lower_is_better": True,
          "ranges": [{"label": "Cato backbone", "min": 8, "max": 22, "highlight": True},
                     {"label": "Internet VPN", "min": 35, "max": 140}, {"label": "MPLS backhaul", "min": 60, "max": 260}]}
PHASES = {"archetype": "roadmap", "headline": "Three phases, each useful *on its own*", "current": 2,
          "phases": [{"label": "Phase A", "timeframe": "First", "title": "Connect", "items": ["Sites and users"]},
                     {"label": "Phase B", "timeframe": "Next", "title": "Secure", "items": ["Retire the VPN"]},
                     {"label": "Phase C", "timeframe": "Then", "title": "Optimise", "items": ["XDR operations"]}]}


def _build(tmp_path, slides, look="relief", theme=None, name="d"):
    meta = {"title": f"Controls {name}", "mode": "technical", "look": look}
    if theme:
        meta["theme"] = theme
    spec = {"meta": meta, "facts": FACTS, "slides": [{"archetype": "title", "headline": "Every control is *moulded*"}]
            + slides + [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    report = (out / "qa-report.md").read_text()
    warns = [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l)
             and not any(n in l for n in ("variety", "narrative", "deck.repetition"))]
    return res, warns, json.loads((out / "presentation-source" / "manifest.json").read_text()), \
        zipfile.ZipFile(out / "presentation.pptx")


def _els(man, k):
    return {e["name"]: e for e in man["slides"][k]["elements"]}


def test_relief_chooses_its_own_controls_first(tmp_path):
    res, warns, man, z = _build(tmp_path, [DIAL, RANGES, PHASES, dict(DIAL, headline="A second set of *rings*")],
                                name="prefs")
    assert res["summary"]["fail"] == 0 and not warns, warns
    variants = [s.get("variant") for s in man["slides"][1:5]]
    assert variants[:3] == ["dial", "faders", "groove"]
    assert variants[3] != "dial"                              # a second ring_stats rotates as usual


def test_dial_is_a_native_doughnut_in_a_moulded_dial(tmp_path):
    res, warns, man, z = _build(tmp_path, [DIAL], name="dial")
    assert res["summary"]["fail"] == 0 and not warns, warns
    els = _els(man, 1)
    assert els["Dial 1 Plate"]["meta"]["material"] == "relief" and els["Dial 1 Base"]["meta"]["material"] == "pressed"
    assert els["Dial 1 Chart"]["role"] == "chart" and els["Dial 1 Knob"]["meta"]["material"] == "relief"
    charts = [z.read(n).decode() for n in z.namelist() if re.match(r"ppt/charts/chart\d+\.xml$", n)]
    assert len(charts) == 2
    for x in charts:
        assert '<c:holeSize val="86"/>' in x and '<c:firstSliceAng val="0"/>' in x
        assert x.count("<c:dPt>") == 2 and "<a:noFill/>" in x            # the value lit, the rest open to the dial


@pytest.mark.parametrize("look, theme", [("relief", None), ("relief", "light"), ("obsidian", None), ("daylight", None),
                                         ("brief", None)])
def test_faders_rise_to_their_values(tmp_path, look, theme):
    res, warns, man, _ = _build(tmp_path, [FADERS, dict(RANGES, variant="faders")], look=look, theme=theme,
                                name=f"faders-{look}-{theme}")
    assert res["summary"]["fail"] == 0 and not warns, warns
    els = _els(man, 1)
    levels = [els[f"Fader {i} Level"] for i in range(1, 7)]
    assert [round(e["h"], 2) for e in levels] == sorted([round(e["h"], 2) for e in levels], reverse=True)
    assert all(f"Fader {i} Cap" in els for i in range(1, 7))
    ranges = _els(man, 2)
    assert "Fader 1 Cap" not in ranges and ranges["Tick 4"]["text"] == "300"     # a round scale, no caps on spans


def test_round_scale():
    assert relief._scale(0, 260) == (300, [0, 100, 200, 300])
    assert relief._scale(0, 92)[0] == 100
    top, ticks = relief._scale(0, 7.5)
    assert top >= 7.5 and len(ticks) <= 6


@pytest.mark.parametrize("look, theme", [("relief", None), ("relief", "light"), ("obsidian", None), ("schematic", None)])
def test_groove_road_presses_the_road_in(tmp_path, look, theme):
    milestones = dict(PHASES, headline="A year from the first site to *one platform*", current=3,
                      phases=None, milestones=[{"label": m, "title": f"Work in {m}"} for m in
                                               "Jan Feb Mar Apr May Jun Jul Aug".split()])
    milestones.pop("phases")
    slides = [dict(PHASES, variant="groove"), dict(milestones, variant="groove")]
    res, warns, man, z = _build(tmp_path, slides, look=look, theme=theme, name=f"groove-{look}-{theme}")
    assert res["summary"]["fail"] == 0 and not warns, warns
    for k in (1, 2):
        s = man["slides"][k]
        assert s["variant"] == "groove"
        els = {e["name"]: e for e in s["elements"]}
        assert els["Groove"]["meta"]["material"] == "pressed"
        xml = z.read(f"ppt/slides/slide{k + 1}.xml").decode()
        groove = re.search(r'name="Groove".*?</p:sp>', xml, re.S).group(0)
        assert "<a:custGeom>" in groove and "<a:innerShdw" in groove      # a freeform channel, sunk under a shadow
    phases = {e["name"] for e in man["slides"][1]["elements"]}
    assert {"Phase 1 Lit", "Phase 2 Lit"} <= phases and "Phase 3 Lit" not in phases   # done and current light up
    months = {e["name"] for e in man["slides"][2]["elements"]}
    assert "Milestone 3 Lit" in months and "Milestone 4 Lit" not in months


def test_on_request_forms_never_rotate_into_other_decks():
    """Decks built before 1.26 keep their layouts: the classic chooser never picks dial, faders, groove or racetrack
    by seed alone. A deck dealt today is dealt them wherever they fit (tests/test_deal.py)."""
    class Deck:
        look = None
    for seed in range(60):
        ctx = Ctx(deck=Deck(), seed=seed, classic=True)
        for a, extra in EXPLICIT.items():
            for _ in range(4):
                assert ctx.variant(a, {}) not in extra
