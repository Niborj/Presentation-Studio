"""2.1: the Cato Ring and the type exactly as the Brand Hub sets them (catonetworks.com/company/brand #ring, #type),
and the Cato Official look, which adds nothing to the Hub. Checked without PowerPoint."""
import math
import re
import shutil
import zipfile
from pathlib import Path

import pytest
import yaml

from cps import build as B
from cps.compose import looks
from cps.compose.canvas import RING_GREEN
from cps.validate import package as vpackage
from cps.validate import visual as vvisual

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
PILLARS = [{"title": t, "text": "Synthetic text for the pillar."} for t in ("Visibility", "Context", "Control")]
SLIDES = [
    {"archetype": "title", "headline": "One platform for *every edge*", "presenter": "Sample Presenter"},
    {"archetype": "section", "headline": "Why the old model breaks", "number": "01"},
    {"archetype": "statement", "text": "More threats don't have to mean *more tools*."},
    {"archetype": "pillars", "variant": "rows", "headline": "Three *pillars*", "pillars": PILLARS},
    {"archetype": "quote", "quote": "Security is complex. Securing it shouldn't be.", "name": "Cato Brand Hub",
     "source": "Cato Networks Brand Hub, catonetworks.com/company/brand"},
    {"archetype": "closing", "headline": "Effortless command over *networking and security*"},
]


def _build(tmp, look, theme=None):
    meta = {"title": "Brand Hub", "mode": "executive", "look": look}
    if theme:
        meta["theme"] = theme
    out = tmp / look
    spec = tmp / f"{look}.yaml"
    spec.write_text(yaml.safe_dump({"meta": meta, "slides": SLIDES}, sort_keys=False))
    res = B.build(spec, out, render=False, history=None)
    return res, out, (out / "qa-report.md").read_text()


@pytest.fixture(scope="module")
def official(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("official"), "official")


@pytest.fixture(scope="module")
def obsidian(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("obsidian"), "obsidian")


def test_cato_official_is_found_by_every_name():
    for name in ("official", "Cato Official", "cato-official", "CATO_OFFICIAL"):
        assert looks.get(name) is looks.LOOKS["official"]
    lk = looks.LOOKS["official"]
    assert lk.strict and lk.label == "Cato Official"
    assert set(lk.transitions.values()) == {"fade"} and set(lk.entrances.values()) == {"fade"}
    assert not lk.hero_plates and not lk.content_plate
    # the planner never deals it by itself: it is asked for by name
    from cps import variety
    assert not any("official" in v for v in variety.MODE_LOOKS.values()) and "official" not in looks.MODE_LOOK.values()


def test_official_builds_clean_in_three_type_styles_and_flat_colour(official):
    res, out, report = official
    assert res["summary"]["fail"] == 0, res["fails"]
    pptx = out / "presentation.pptx"
    used = vpackage.fonts_used(pptx)
    assert set(used) <= vpackage.STRICT_FACES, used                    # Archivo Medium and Inter (Regular and Bold)
    assert vpackage.italics_used(pptx) == 0
    for line in ("`fonts.brand`", "`brand.ring`", "`brand.flat`"):
        assert any(line in l and "PASS" in l.upper() for l in report.splitlines()), line
    # no gradient on a slide but the Hub's two, no effect, no 3D
    z = zipfile.ZipFile(pptx)
    for n in (x for x in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", x)):
        xml = z.read(n).decode()
        assert "<a:sp3d" not in xml and "<a:scene3d" not in xml, n
        assert not re.search(r"<a:(glow|outerShdw|innerShdw|softEdge|reflection)\b", xml), n
        for grad in re.findall(r"<a:gradFill.*?</a:gradFill>", xml, re.S):
            stops = set(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', grad))
            assert stops <= {"128461", "00392F", "474747", "000000"}, (n, stops)


def test_official_keeps_to_plain_layouts(tmp_path):
    spec = {"meta": {"title": "Plain", "mode": "executive", "look": "official"},
            "slides": [{"archetype": "title", "headline": "Plain"},
                       {"archetype": "pillars", "variant": "portico", "headline": "Three *pillars*", "pillars": PILLARS}]}
    deck, _, _ = B.compose(spec)
    assert deck.slides[1].meta.get("variant") != "portico"


def test_official_draws_no_isometric_stack_and_keeps_text_legible_on_cato_green():
    from cps.core import contrast
    layers = [{"title": t, "items": ["One", "Two"]} for t in ("Runtime control", "AI Security Engine", "Discovery")]
    options = [{"name": n, "tagline": "A short tagline for the option", "points": ["One point", "Another point"]}
               for n in ("Network first", "Both at once", "Security first")]
    options[1]["recommended"] = True
    slides = [{"archetype": "title", "headline": "Plain"},
              {"archetype": "layers", "headline": "Three *layers*", "layers": layers, "explode": True},
              {"archetype": "options", "headline": "Three ways to start", "options": options},
              {"archetype": "cycle", "headline": "A loop", "stages": [{"title": t, "text": "Synthetic stage text."}
                                                                       for t in ("Find", "Test", "Fix", "Watch")]}]
    deck, _, _ = B.compose({"meta": {"title": "Plain", "mode": "technical", "look": "official"}, "slides": slides})
    assert deck.slides[1].meta.get("variant") != "stack"                 # `explode` asks for the isometric stack
    lit = 0
    for rec in deck.slides:
        c = rec.canvas
        for e in c.elements:
            if e.meta.get("material") == "feature":                       # the emphasised panel: flat Cato Green
                assert e.fill == RING_GREEN, (rec.archetype, e.name)
                lit += 1
            under = next((p.fill for p in c.elements if p.id == e.container), None) if e.container else None
            if e.text and e.color and under:                              # its text reads at AA on it
                assert contrast(e.color, under) >= 4.5, (rec.archetype, e.name, e.color, under)
        for sp in c.slide.shapes:                                         # a cycle's ring stays a diagram's ring
            band = re.search(r'prst="blockArc".*?name="adj3" fmla="val (\d+)"', sp._element.xml, re.S)
            assert band is None or int(band.group(1)) <= 12000, (rec.archetype, sp.name)
    assert lit                                                            # the recommended option was drawn lit


@pytest.mark.parametrize("which", ["official", "obsidian"])
def test_every_brand_ring_is_the_hubs(which, official, obsidian):
    res, out, _ = official if which == "official" else obsidian
    assert res["summary"]["fail"] == 0, res["fails"]
    import json
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    rings = [(s["index"], e) for s in man["slides"] for e in s["elements"] if (e.get("meta") or {}).get("ring") == "brand"]
    assert rings
    for idx, e in rings:
        assert abs(e["w"] - e["h"]) < 1e-6, (idx, e["name"])              # 1:1, never squashed
        assert e["fill"] in (RING_GREEN, None), (idx, e["name"], e["fill"])
        assert -e["w"] / 2 < e["x"] + e["w"] / 2 < 13.333 and -e["h"] / 2 < e["y"] + e["h"] / 2 < 7.5   # centre on the slide
    # nothing is drawn around the Ring any more
    retired = ("Ring Echo", "Super Ring Echo", "!!Ambient Ring", "Bezel", "Rim Light", "Construction Circle", "Terrace")
    assert not [e["name"] for s in man["slides"] for e in s["elements"] if e["name"].startswith(retired)]


def test_the_ring_is_left_off_a_green_surface(tmp_path):
    deck, _, _ = B.compose({"meta": {"title": "Green", "mode": "strategy", "look": "daylight"}, "slides": SLIDES})
    for rec in deck.slides:
        if not rec.canvas.ring_ok:                                        # Cato Green, Moss, Grass or the green gradient
            assert not [e.name for e in rec.canvas.elements if e.meta.get("ring") == "brand"], rec.archetype


def test_a_ring_asked_for_in_any_colour_comes_out_as_the_hub_draws_it():
    deck, _, _ = B.compose({"meta": {"title": "Ring", "mode": "executive", "look": "obsidian"},
                            "slides": [{"archetype": "title", "headline": "Ring"}]})
    c = deck.slides[0].canvas
    el = c.ring(4, 4, 2.0, name="Test Ring", color="00FFCC", alpha=40, thickness=0.05, role="ring",
                effects_raw="<a:effectLst><a:glow rad='9'/></a:effectLst>")[0]
    assert el.meta["ring"] == "brand" and abs(el.meta["ring_t"] - 0.2194) < 0.001
    xml = c.slide.shapes[-1]._element.xml
    assert "glow" not in xml and 'val="00FFCC"' not in xml and "<a:alpha" not in xml
    mark = c.ring(8, 4, 1.0, name="Status Mark", color="00FFCC", thickness=0.3, role="diagram")[0]
    assert mark.meta["ring_t"] <= 0.12                                    # a diagram mark stays thinner than the Ring


def _tamper(src: Path, dst: Path, fn):
    shutil.copy(src, dst)
    zin = zipfile.ZipFile(src)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if re.match(r"ppt/slides/slide1\.xml$", item.filename):
                data = fn(data.decode()).encode()
            zout.writestr(item, data)
    return dst


def test_qa_fails_a_ring_that_drifts_from_the_hub(obsidian, tmp_path):
    import json
    _, out, _ = obsidian
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    pptx = out / "presentation.pptx"
    assert all(c.status != "fail" for c in vvisual.check_ring(pptx, man))

    def thin(xml):                                                        # a thinner band than the official one
        return re.sub(r'(name="!!Ring Hero".*?<a:gd name="adj" fmla="val )\d+', r"\g<1>9000", xml, count=1, flags=re.S)

    def glow(xml):                                                        # a glow round the Ring
        return re.sub(r'(name="!!Ring Hero".*?)(</p:spPr>)', r'\1<a:effectLst><a:glow rad="101600"><a:srgbClr val="00FFCC"/>'
                      r"</a:glow></a:effectLst>\2", xml, count=1, flags=re.S)

    for fn in (thin, glow):
        bad = _tamper(pptx, tmp_path / f"{fn.__name__}.pptx", fn)
        checks = vvisual.check_ring(bad, man)
        assert any(c.id == "brand.ring" and c.status == "fail" for c in checks), fn.__name__


def test_qa_fails_type_outside_the_hub(obsidian, tmp_path):
    _, out, _ = obsidian
    pptx = out / "presentation.pptx"
    assert all(c.status != "fail" for c in vpackage.check_fonts(pptx, set()) if c.id == "fonts.brand")
    for face in ("Inter SemiBold", "Arial", "Poppins"):
        bad = _tamper(pptx, tmp_path / f"{face.replace(' ', '')}.pptx",
                      lambda xml, f=face: re.sub(r'<a:latin typeface="[^"]+"', f'<a:latin typeface="{f}"', xml, count=1))
        checks = [c for c in vpackage.check_fonts(bad, set()) if c.id == "fonts.brand"]
        assert checks and checks[0].status == "fail" and face in checks[0].message, face


def test_tokens_carry_the_hub_type_hierarchy():
    from cps.core import tokens
    fam = tokens()["typography"]["families"]
    names = {f["name"] for f in fam.values()}
    assert names <= vpackage.HUB_FACES, names                 # the Hub's Light, Regular, Medium and Bold: no SemiBold, no Poppins
    assert all(not f["file"].endswith("SemiBold.ttf") for f in fam.values())
    assert fam["headline"]["name"] == "Archivo Medium" and fam["body"]["name"] == "Inter"
    assert fam["body_bold"].get("bold") and fam["body_semibold"]["file"].endswith("Inter-Bold.ttf")


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_official_has_a_dark_and_a_light_mode(theme):
    from cps.core import contrast
    steps = [{"title": t, "text": "Synthetic step text."} for t in ("Map", "Assess", "Pilot")]
    slides = SLIDES + [{"archetype": "process", "variant": "row", "headline": "Three *steps*", "steps": steps}]
    deck, _, _ = B.compose({"meta": {"title": "Modes", "mode": "executive", "look": "official", "theme": theme},
                            "slides": slides})
    surfaces = {rec.canvas.surface_name for rec in deck.slides}
    if theme == "light":
        assert surfaces == {"light"}, surfaces                              # White on every slide, heroes too
    else:
        assert "light" not in surfaces, surfaces                            # Black, and Cato Green sections
    rings = [e for rec in deck.slides for e in rec.canvas.elements if e.meta.get("ring") == "brand"]
    assert rings and all(e.fill == RING_GREEN for e in rings)               # the flat Cato Green Ring in both modes
    holes = 0
    for rec in deck.slides:
        c = rec.canvas
        for e in c.elements:                                                # text in a ring reads on what shows through
            box = next((x for x in c.elements if x.id == e.container), None) if e.text and e.container else None
            if box is not None and box.meta.get("prst") == "donut":
                hole = box.w / 2 - (box.meta.get("ring_t") or 0.2) * box.w
                if math.hypot(e.x + e.w / 2 - box.x - box.w / 2, e.y + e.h / 2 - box.y - box.h / 2) < hole:
                    under = c.fill_under(e.x + e.w / 2, e.y + e.h / 2) or c.bg_hex
                    assert contrast(e.color, under) >= 4.5, (theme, rec.archetype, e.name, e.color, under)
                    holes += 1
    assert holes                                                            # the step numbers sit in their rings' holes
