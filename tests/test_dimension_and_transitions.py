"""No flat elements, a transition vocabulary chosen by meaning, logical Morphs, and the
Robin-Video compositions (Pulse look) - all checked without PowerPoint."""
import json
import re
import zipfile
from pathlib import Path

import pytest
from lxml import etree

from cps import build as B
from cps.animate.engine import ENTRANCE, Effect, MotionPlan, build_timing

SKILL = Path(__file__).resolve().parents[1]
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


@pytest.fixture(scope="module")
def pulse(tmp_path_factory):
    out = tmp_path_factory.mktemp("pulse")
    res = B.build(SKILL / "examples" / "pulse" / "deck.yaml", out, render=False)
    return out, res, json.loads((out / "presentation-source" / "manifest.json").read_text())


@pytest.fixture(scope="module", params=["obsidian", "pulse", "editorial", "daylight", "signal", "horizon", "contour",
                                        "graphite", "schematic", "brief"])
def gallery(request, tmp_path_factory):
    out = tmp_path_factory.mktemp(f"gallery-{request.param}")
    res = B.build(SKILL / "examples" / "gallery" / "gallery.yaml", out, render=False, look=request.param)
    return out, res


RING_GEOMETRY = ("donut", "blockArc")


def test_no_shape_has_a_flat_fill(gallery):
    """Every filled shape - panels, chips, pills, discs, imported template art - is shaded. The Ring is the exception
    (2.1): the Brand Hub keeps it flat Cato Green, and every ring-shaped diagram mark is flat with it."""
    out, res = gallery
    assert res["summary"]["fail"] == 0, res["fails"]
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    rings = {(s["index"], e["name"]) for s in man["slides"] for e in s["elements"] if (e.get("meta") or {}).get("ring")}
    z = zipfile.ZipFile(out / "presentation.pptx")
    flat = []
    for n in z.namelist():
        if re.match(r"ppt/slides/slide\d+\.xml$", n):
            idx = int(re.search(r"(\d+)\.xml$", n).group(1))
            for sp in etree.fromstring(z.read(n)).iter(f"{P}sp"):
                sppr = sp.find(f"{P}spPr")
                geo = sp.find(f".//{A}prstGeom")
                name = sp.find(f".//{P}cNvPr").get("name")
                if geo is not None and geo.get("prst") in RING_GEOMETRY or (idx, name) in rings:
                    continue
                if geo is not None and geo.get("prst") == "pie" and name.endswith("Half"):
                    continue                                        # the half that fills a 'partly' ring mark, flat with it
                if sppr is not None and sppr.find(f"{A}solidFill") is not None:
                    flat.append((n, name))
    assert not flat, flat[:10]


def test_chart_series_are_shaded(gallery):
    out, _ = gallery
    z = zipfile.ZipFile(out / "presentation.pptx")
    charts = [n for n in z.namelist() if re.match(r"ppt/charts/chart\d+\.xml$", n)]
    assert charts
    for n in charts:
        xml = z.read(n).decode()
        for ser in re.findall(r"<c:ser>.*?</c:ser>", xml, flags=re.S):
            assert "<c:spPr><a:solidFill>" not in ser.replace("\n", ""), n


def test_transitions_follow_meaning(pulse):
    _, res, m = pulse
    assert res["summary"]["fail"] == 0, res["fails"]
    slides = m["slides"]
    types = [s["transition"]["type"] for s in slides[1:]]
    assert len(set(types)) >= 3, types
    for i in range(2, len(types)):                         # never three identical plain cuts in a row
        assert not (types[i] == types[i - 1] == types[i - 2] != "morph"), types
    for s in slides:
        if s["archetype"] == "section":
            # a chapter opens by Morph or with Pulse's circle; where two circles came just before it, the look's
            # shift cut stands in (never three identical cuts in a row)
            before = [x["transition"]["type"] for x in slides[max(0, s["index"] - 3):s["index"] - 1]]
            ok = ("morph", "circle", "push_left") if before == ["circle", "circle"] else ("morph", "circle")
            assert s["transition"]["type"] in ok, s["transition"]


def test_agenda_grows_into_chapter_and_chapter_into_eyebrow(pulse):
    _, _, m = pulse
    by = {s["index"]: s for s in m["slides"]}
    sec = next(s for s in m["slides"] if s["archetype"] == "section")
    assert sec["transition"]["type"] == "morph" and "!!Chapter 1" in sec["transition"]["note"]
    after = by[sec["index"] + 1]
    assert after["transition"]["type"] == "morph" and "!!Chapter 1" in after["transition"]["note"]
    eyebrow = next(e for e in after["elements"] if e["name"] == "!!Chapter 1")
    assert eyebrow["text"].startswith("01 · ")


def test_morph_carried_objects_have_no_entrance(pulse):
    """An object Morph carries is on screen already - an entrance would hide it during the Morph."""
    _, _, m = pulse
    for s in m["slides"]:
        if s["transition"]["type"] != "morph":
            continue
        carried = re.findall(r"!![\w ]+?(?=,|\.\.\.|$)", s["transition"].get("note", ""))
        names = {c.strip() for c in carried}
        for e in s["effects"]:
            if e["shape"] in names:
                assert e["kind"] not in ENTRANCE, (s["index"], e)


def test_robin_compositions_and_surfaces(pulse):
    _, _, m = pulse
    arch = {s["archetype"] for s in m["slides"]}
    assert {"ring_list", "dot_matrix", "range_bars", "source_page"} <= arch
    assert {"pine", "charcoal"} <= {s["surface"] for s in m["slides"]}
    gauge = next(s for s in m["slides"] if s["archetype"] == "big_number")
    assert any(e["name"] == "Gauge Arc" for e in gauge["elements"])
    assert any(e["name"] == "!!Progress" for s in m["slides"][1:-1] for e in s["elements"])
    # 2.1: no tone-on-tone super rings; the Ring that remains is the Hub's own, flat and whole
    assert not any(e["name"] in ("Super Ring", "Super Ring Echo", "!!Ambient Ring") for s in m["slides"] for e in s["elements"])


def test_word_rise_is_a_masked_wipe_by_word():
    t = etree.tostring(build_timing(MotionPlan().add(Effect(2, "rise_word", "after", dur_ms=500)))).decode()
    assert 'filter="wipe(up)"' in t and '<p:iterate type="wd">' in t and 'presetSubtype="4"' in t
