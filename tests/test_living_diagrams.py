"""Living diagrams: lines shaped by meaning, neon and constant motion in every diagram - checked without PowerPoint."""
import json
import math
import re
import zipfile
from pathlib import Path

import pytest
import yaml
from lxml import etree

from cps import build as B
from cps.animate.engine import Effect, MotionPlan, build_timing
from cps.compose import living

SKILL = Path(__file__).resolve().parents[1]
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
DIAGRAMS = {"process", "cycle", "layers", "hub_spoke", "flow", "timeline", "roadmap", "ring_stats", "venn", "matrix",
            "orbit", "globe", "build_step", "topology", "sequence", "before_after:after"}
CURVED = {"flow", "before_after:before", "title"}        # compositions that keep at least one curve


def _deck(tmp_path_factory, motion: str, look: str = "signal"):
    g = yaml.safe_load((SKILL / "examples" / "gallery" / "gallery.yaml").read_text())
    keep = {a.split(":")[0] for a in DIAGRAMS | CURVED} | {"closing"}
    if look == "daylight":
        keep -= {"build_step", "sequence"}          # dark-only compositions (technical decks)
    g["slides"] = [s for s in g["slides"] if s.get("archetype") in keep]
    for s in g["slides"]:
        if s["archetype"] in ("flow", "before_after"):
            s.setdefault("variant", "classic")      # the curved originals: the newer layouts run on straight rails
        if s["archetype"] == "title":
            s["path"] = {"points": [[7.6, 5.9], [8.9, 4.6], [10.1, 5.3], [11.2, 3.9], [12.3, 4.5]], "stop": 3}
    g["meta"].update({"look": look, "motion": motion, "theme": "light" if look == "daylight" else "dark"})
    d = tmp_path_factory.mktemp(f"living-{motion}-{look}")
    (d / "deck.yaml").write_text(yaml.safe_dump(g, sort_keys=False, allow_unicode=True))
    res = B.build(d / "deck.yaml", d / "out", render=False)
    z = zipfile.ZipFile(d / "out" / "presentation.pptx")
    man = json.loads((d / "out" / "presentation-source" / "manifest.json").read_text())
    xml = {s["index"]: z.read(f"ppt/slides/slide{s['index']}.xml").decode() for s in man["slides"]}
    return res, man, xml


@pytest.fixture(scope="module")
def alive(tmp_path_factory):
    return _deck(tmp_path_factory, "standard")


@pytest.fixture(scope="module")
def still(tmp_path_factory):
    return _deck(tmp_path_factory, "none")


def test_paths_are_true_curves():
    b = living.bow((0, 0), (4, 0), 0.15)
    assert min(y for _, y in (b.at(t / 20) for t in range(21))) == pytest.approx(-0.6, abs=0.02)   # apex 0.15 x chord, upward
    s = living.s_curve((0, 0), (3, 2))
    assert s.at(0) == pytest.approx((0, 0)) and s.at(1) == pytest.approx((3, 2), abs=1e-6)
    f = living.fillet([(0, 0), (2, 0), (2, 2)], 0.3)
    assert f.end == (2, 2) and all(math.dist(f.at(t / 10), (2, 0)) > 0.05 for t in range(11))   # the corner is rounded off
    c = living.circle(5, 3, 1)
    assert c.closed and math.dist(c.start, c.end) < 1e-6 and c.length() == pytest.approx(2 * math.pi, rel=0.01)
    assert living.arc(0, 0, 1, 180, 360).at(0.5) == pytest.approx((0, -1), abs=0.01)          # clockwise over the top
    mo = c.motion(c.at(0.25))
    assert mo.startswith("M ") and mo.count(" C ") == 4 and mo.endswith(" E")


def test_packet_loops_hide_their_seam_and_halos_breathe():
    plan = MotionPlan([Effect(4, "appear", "after", ambient=True),
                       Effect(4, "travel", "with", dur_ms=2000, path="M -0.1 0 C 0 0 0.1 0 0.2 0 E", repeat=-1, ambient=True,
                              decel=False, fade_ends=True, rest_ms=500),
                       Effect(5, "breathe", "with", dur_ms=3000, repeat=-1, ambient=True, scale_by=1.04),
                       Effect(6, "spin_slow", "with", dur_ms=30000, repeat=-1, ambient=True, turn=-360)])
    x = etree.tostring(build_timing(plan)).decode()
    path = re.search(r'presetClass="path".*?</p:par>', x, re.S).group(0)
    assert 'repeatCount="indefinite"' in path and "accel" not in path and "decel" not in path
    assert 'filter="fade"' in path and 'tmFilter="0, 1; 0.096, 0; 0.688, 0; 0.800, 1; 1, 1"' in path   # run 80% of the cycle
    assert 'presetID="26" presetClass="emph"' in x and 'tmFilter="0, 0; .5, 0.60; 1, 0"' in x
    assert 'by="-21600000"' in x


def test_every_diagram_is_lit_and_keeps_moving(alive):
    res, man, xml = alive
    assert res["summary"]["fail"] == 0, res["fails"]
    for s in man["slides"]:
        if s["archetype"] not in DIAGRAMS:
            continue
        x = xml[s["index"]]
        assert 'repeatCount="indefinite"' in x, f"{s['archetype']} stops moving"
        assert "<a:glow" in x, f"{s['archetype']} has no light"
        light = [e for e in s["elements"] if e["meta"].get("decor") == "light"]
        assert light, f"{s['archetype']} has no living light"
        # living light never takes a click and never sits on text
        assert not any(e["trigger"] == "click" and e["shape"].startswith("Light S") for e in s["effects"])
        assert all(e["role"] == "decor" for e in light)


# the line follows the relationship (references/living-diagrams.md): which shapes each composition may draw
SHAPES = {"process": {"straight"}, "hub_spoke": {"straight", "diagonal"}, "flow": {"curve", "straight"},
          "topology": {"straight", "elbow"}, "before_after:before": {"curve", "diagonal", "straight"},
          "before_after:after": {"straight", "diagonal"}, "title": {"curve"}, "matrix": {"straight"},
          "timeline": {"straight"}, "roadmap": {"straight"}, "build_step": {"straight"}, "sequence": {"straight"},
          "timeline:horizon": {"arc"}}                  # the one curved axis: time on the planet's edge


def _shapes(s):
    return {e["meta"]["shape"] for e in s["elements"] if e.get("meta", {}).get("shape") and not e["meta"].get("packet")}


def test_lines_take_the_shape_of_what_they_mean(alive):
    _, man, xml = alive
    seen = set()
    for s in man["slides"]:
        got = _shapes(s)
        seen |= got
        key = f'{s["archetype"]}:{s.get("variant")}' if f'{s["archetype"]}:{s.get("variant")}' in SHAPES else s["archetype"]
        if key in SHAPES and got:
            assert got <= SHAPES[key], (key, got)
    assert "curve" in _shapes(next(s for s in man["slides"] if s["archetype"] == "flow"))
    assert {"curve", "diagonal"} <= _shapes(next(s for s in man["slides"] if s["archetype"] == "before_after:before"))
    # one deck, many kinds of line - not one bow everywhere
    assert {"straight", "diagonal", "curve", "elbow"} <= seen, seen
    # straight runs are written as straight segments, so Edit Points shows a line
    proc = next(s for s in man["slides"] if s["archetype"] == "process")
    flow1 = re.search(r'name="Flow 1".*?</p:sp>', xml[proc["index"]], re.S).group(0)
    assert "<a:lnTo>" in flow1 and "<a:cubicBezTo>" not in flow1


def test_topology_routes_by_request():
    from cps.compose.archetypes.technical import _route
    a, b = (1.0, 1.0, 3.0, 2.0), (5.0, 4.0, 7.0, 5.0)          # no shared row or column
    assert len(_route(a, b, {})) == 3                          # an elbow by default (it used to be dropped)
    assert len(_route(a, b, {"route": "diagonal"})) == 2
    assert _route(a, b, {"route": "straight"}) is None         # straight cannot be honoured: the spec gives a path
    assert _route(a, (5.0, 1.2, 7.0, 1.8), {}) == [(3.0, 1.5), (5.0, 1.5)]


def test_light_follows_the_line(alive):
    _, man, xml = alive
    hub = next(s for s in man["slides"] if s["archetype"] == "hub_spoke")
    packets = [e for e in hub["elements"] if e["meta"].get("packet")]
    paths = re.findall(r'<p:animMotion[^>]*path="([^"]+)"', xml[hub["index"]])
    assert len(packets) >= len([e for e in hub["elements"] if e["name"].startswith("Spoke") and e["name"].endswith("Line")])
    assert paths and all(" C " in p for p in paths)
    # the dots sit mid-flight in a static render, on their own link
    assert all(not p.startswith("M 0.0000 0.0000") for p in paths)


def test_neon_is_a_pale_core_inside_its_own_glow(alive):
    _, man, xml = alive
    flow = next(s for s in man["slides"] if s["archetype"] == "flow")
    link = re.search(r'name="Ingress 1".*?</p:sp>', xml[flow["index"]], re.S).group(0)
    assert re.search(r'<a:ln w="\d+" cap="rnd"><a:solidFill><a:srgbClr val="00FFCC"><a:lumMod val="45000"/><a:lumOff val="55000"/>', link)
    assert re.search(r'<a:glow rad="\d+"><a:srgbClr val="00FFCC">', link)


def test_motion_none_keeps_the_light_and_drops_the_loops(still):
    res, man, xml = still
    assert res["summary"]["fail"] == 0, res["fails"]
    for s in man["slides"]:
        assert 'repeatCount="indefinite"' not in xml[s["index"]]
        if s["archetype"] in CURVED:
            assert "<a:cubicBezTo>" in xml[s["index"]]


def test_light_surface_gets_bloom_not_neon(tmp_path_factory):
    res, man, xml = _deck(tmp_path_factory, "standard", look="daylight")
    assert res["summary"]["fail"] == 0, res["fails"]
    flow = next(s for s in man["slides"] if s["archetype"] == "flow")
    link = re.search(r'name="Ingress 1".*?</p:sp>', xml[flow["index"]], re.S).group(0)
    assert '<a:srgbClr val="128461"/>' in link or '<a:srgbClr val="128461"></a:srgbClr>' in link   # its own colour on white
    assert "<a:glow" in link
