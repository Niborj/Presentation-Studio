"""Looks (atmosphere, materials, hero compositions, transitions), native effects, plates,
ambient motion and the signature archetypes - all without PowerPoint."""
import json
import re
import zipfile
from pathlib import Path

import pytest
import yaml
from lxml import etree

from cps import build as B
from cps.animate.engine import Effect, MotionPlan, _effect_span, build_timing, transition_xml
from cps.compose import fx, looks
from cps.validate import visual as vvisual

SKILL = Path(__file__).resolve().parents[1]
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


def _spec(look: str) -> dict:
    spec = yaml.safe_load((SKILL / "examples" / "looks" / "showcase.yaml").read_text())
    spec["meta"]["look"] = look
    return spec


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """The showcase in every look, composed and QA'd without rendering."""
    out = {}
    for name in looks.LOOKS:
        d = tmp_path_factory.mktemp(name)
        p = d / "deck.yaml"
        p.write_text(yaml.safe_dump(_spec(name), sort_keys=False))
        out[name] = (d / "out", B.build(p, d / "out", render=False))
    return out


def test_every_look_builds_clean(built):
    for name, (_, res) in built.items():
        assert res["summary"]["fail"] == 0, (name, res["fails"])


def test_mode_chooses_a_default_look():
    assert looks.get(None, "keynote").name == "momentum"
    assert looks.get(None, "technical").name == "signal"
    assert looks.get(None, "strategy").theme == "light"
    assert looks.get("nonsense", "executive").name == "obsidian"


def test_every_referenced_plate_exists():
    for lk in looks.LOOKS.values():
        files = [f for plates in lk.hero_plates.values() for f, _ in plates]
        if lk.content_plate:
            files.append(lk.content_plate[0])
        for f in files:
            assert (looks.PLATES / f).exists(), (lk.name, f)
    for f in ("light-sweep.png", "globe-dots.png", "aurora-hero.jpg"):
        assert (looks.PLATES / f).exists(), f
    # 2.1: no plate draws the Ring (out of focus, in a tunnel, or as stacked contour rings)
    assert not [p.name for p in looks.PLATES.iterdir() if p.name.startswith(looks.RETIRED_PLATES)]


def test_atmosphere_sits_behind_the_layout_placeholders(built):
    """Slide-level atmosphere must never cover the headline placeholder or the footer."""
    out, _ = built["aurora"]
    z = zipfile.ZipFile(out / "presentation.pptx")
    checked = 0
    for n in sorted(x for x in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", x)):
        tree = etree.fromstring(z.read(n)).find(f"{P}cSld/{P}spTree")
        names = [c.find(f".//{P}cNvPr").get("name") for c in tree if c.find(f".//{P}cNvPr") is not None]
        atmos = [i for i, nm in enumerate(names) if nm.startswith(("Atmosphere", "!!Ambient"))]
        ph = [i for i, c in enumerate(child for child in tree if child.find(f".//{P}cNvPr") is not None)
              if c.find(f".//{P}nvPr/{P}ph") is not None]
        if atmos and ph:
            assert max(atmos) < min(ph), f"{n}: atmosphere above a placeholder"
            checked += 1
        if atmos:
            assert any(nm in ("Footer Logo (slide)", "Hero Logo (slide)") for nm in names), f"{n}: footer not redrawn"
    assert checked >= 3


def test_looks_change_hero_compositions(built):
    """Each look's title is a different composition, not a re-colour."""
    sigs = {}
    for name, (out, _) in built.items():
        m = json.loads((out / "presentation-source" / "manifest.json").read_text())
        t = m["slides"][0]
        ring = next(e for e in t["elements"] if e["name"] == "!!Ring Hero")
        sigs[name] = (t["surface"], round(ring["x"], 1), round(ring["w"], 1))
    assert len(set(sigs.values())) >= 5, sigs


def test_look_transitions_and_morph_flow(built):
    morphs = {}
    for name, (out, _) in built.items():
        m = json.loads((out / "presentation-source" / "manifest.json").read_text())
        morphs[name] = [s["transition"]["type"] for s in m["slides"][1:]].count("morph")
    assert morphs["momentum"] == max(morphs.values()), morphs   # Morph flow between content slides
    assert morphs["momentum"] >= len(m["slides"]) // 3, morphs
    for name, (out, _) in built.items():
        m = json.loads((out / "presentation-source" / "manifest.json").read_text())
        types = [s["transition"]["type"] for s in m["slides"][1:]]
        assert len(set(types)) >= 2, (name, types)
        for s in m["slides"][1:]:
            if s["transition"]["type"] == "morph":
                assert "Morph" in s["transition"].get("note", ""), (name, s["index"])


def test_editorial_is_restrained_and_fades_only(built):
    m = json.loads((built["editorial"][0] / "presentation-source" / "manifest.json").read_text())
    kinds = {e["kind"] for s in m["slides"] for e in s["effects"]}
    assert not kinds & {"float_up", "zoom_fade", "kinetic_word"}, kinds
    assert not any(e.get("meta", {}).get("plate") for s in m["slides"] for e in s["elements"])


# ------------------------------------------------------------------ native effects
def test_effect_list_is_in_schema_order():
    xml = fx.effects(fx.shadow("md"), fx.soft_edge(4), fx.glow("00FFCC", 6, 30))
    assert xml.index("<a:glow") < xml.index("<a:outerShdw") < xml.index("<a:softEdge")


def test_radial_bloom_fades_to_nothing():
    xml = fx.radial([("128461", 0, 30), ("128461", 68, 0), ("128461", 100, 0)])
    assert 'path="circle"' in xml and '<a:alpha val="0"/>' in xml


def test_glass_material_has_rim_and_elevation():
    fill, line, eff = fx.glass()
    assert "gradFill" in fill and "gradFill" in line and "outerShdw" in eff


# ------------------------------------------------------------------ ambient motion and transitions
def test_ambient_and_looping_effects_never_delay_the_build():
    assert _effect_span(Effect(1, "travel", "with", dur_ms=14000, ambient=True)) == 0
    assert _effect_span(Effect(1, "ripple", "with", dur_ms=2400, repeat=-1)) == 0
    plan = MotionPlan().add(Effect(2, "fade", "after", dur_ms=500),
                            Effect(3, "ripple", "with", dur_ms=2400, repeat=-1, ambient=True),
                            Effect(4, "fade", "after", dur_ms=400))
    t = etree.tostring(build_timing(plan)).decode()
    assert 'repeatCount="indefinite"' in t
    assert '<p:cond delay="500"/>' in t       # the next step starts when the fade ends, not after the loop


def test_looping_motion_path_has_no_easing():
    plan = MotionPlan().add(Effect(2, "travel", "with", dur_ms=9000, path="M 0 0 L 0.1 0 E", repeat=-1, ambient=True))
    t = etree.tostring(build_timing(plan)).decode()
    assert 'presetClass="path"' in t and "accel=" not in t and "decel=" not in t


@pytest.mark.parametrize("kind,marker", [("circle", "<p:circle"), ("split", "<p:split"), ("reveal", "<p14:reveal"),
                                         ("reveal_black", 'thruBlk="1"'), ("flythrough", "<p14:flythrough"),
                                         ("pan_up", "<p14:pan"), ("zoom", "<p:zoom")])
def test_transition_vocabulary_writes_powerpoint_xml(kind, marker):
    xml = etree.tostring(transition_xml(kind, 900)).decode()
    assert marker in xml and "mc:Fallback" in xml


# ------------------------------------------------------------------ signature archetypes
@pytest.fixture(scope="module")
def signature(tmp_path_factory):
    spec = yaml.safe_load((SKILL / "examples" / "signature" / "deck.yaml").read_text())
    for s in spec["slides"]:
        s.pop("image", None)                  # no local test photo needed: the brand stand-in is used
        if s.get("archetype") == "options":
            s["variant"] = "cards"            # these tests are about the cards; the deal has other layouts to give
        if s.get("archetype") == "zoom_focus":
            s["variant"] = "classic"          # the tile that Morphs into its detail
    spec["meta"]["look"] = "signal"
    d = tmp_path_factory.mktemp("sig")
    p = d / "deck.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(p, d / "out", render=False)
    return d / "out", res


def test_signature_archetypes_build_clean(signature):
    _, res = signature
    assert res["summary"]["fail"] == 0, res["fails"]


def test_zoom_focus_pairs_every_tile_for_morph(signature):
    out, _ = signature
    m = json.loads((out / "presentation-source" / "manifest.json").read_text())
    a = next(s for s in m["slides"] if s["archetype"] == "zoom_focus:overview")
    b = next(s for s in m["slides"] if s["archetype"] == "zoom_focus:detail")
    tiles_a = {n for n in a["morph_objects"] if n.startswith("!!Focus Tile")}
    assert tiles_a and tiles_a <= set(b["morph_objects"])
    assert b["transition"]["type"] == "morph"


def test_orbit_and_globe_loop(signature):
    out, _ = signature
    z = zipfile.ZipFile(out / "presentation.pptx")
    m = json.loads((out / "presentation-source" / "manifest.json").read_text())
    for arch in ("orbit", "globe"):
        s = next(s for s in m["slides"] if s["archetype"] == arch)
        xml = z.read(f"ppt/slides/slide{s['index']}.xml").decode()
        assert 'repeatCount="indefinite"' in xml, arch


def test_recommended_option_is_raised(signature):
    out, _ = signature
    m = json.loads((out / "presentation-source" / "manifest.json").read_text())
    s = next(s for s in m["slides"] if s["archetype"] == "options")
    cards = {e["name"]: e for e in s["elements"] if re.match(r"Option \d$", e["name"])}
    raised = [e for e in cards.values() if e["meta"].get("material") == "feature"]
    assert len(raised) == 1 and raised[0]["y"] < min(e["y"] for e in cards.values() if e is not raised[0])


# ------------------------------------------------------------------ plate-aware contrast QA
def test_contrast_qa_sees_the_plate_under_text():
    plate = str(looks.PLATES / "aurora-dark-1.jpg")
    els = [{"id": 1, "name": "Atmosphere 1", "role": "backdrop", "x": 0, "y": 0, "w": 13.333, "h": 7.5,
            "meta": {"src": plate, "alpha": 100}},
           {"id": 2, "name": "Body", "role": "text", "x": 9.5, "y": 1.5, "w": 3, "h": 1, "text": "x", "text_h": 1,
            "meta": {}}]
    seen = vvisual._under_plates(els[1], els, "000000")
    assert seen != "000000"


# ------------------------------------------------------------------ source imagery for device / photo slides
def test_ingest_extracts_usable_pictures(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches
    from cps.ingest.extract import ingest, write_images
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.shapes.add_picture(str(looks.PLATES / "aurora-green.jpg"), 0, 0, Inches(6))          # big enough: kept
    s.shapes.add_picture(str(SKILL / "assets" / "logos" / "cato_logo_rgb_color_art_101.png"), 0, 0, Inches(1))
    deck = tmp_path / "src.pptx"
    prs.save(deck)
    sources, _ = ingest([deck])
    imgs = write_images(sources, tmp_path / "images")
    assert len(imgs) >= 1 and all(max(i["px"]) >= 600 for i in imgs)
    assert imgs[0]["locator"] == "slide 1" and Path(imgs[0]["file"]).exists()
