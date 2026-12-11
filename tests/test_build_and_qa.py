"""Compose every archetype, then check the package and design QA without PowerPoint."""
import copy
import shutil
import zipfile
from pathlib import Path

import pytest

from cps import build as B
from cps.compose.archetypes import CATALOG, select
from cps.validate import package as vpackage
from cps.validate import visual as vvisual
from conftest import requires_powerpoint


@pytest.fixture(scope="module")
def gallery(tmp_path_factory, request):
    skill = Path(__file__).resolve().parents[1]
    out = tmp_path_factory.mktemp("gallery")
    res = B.build(skill / "examples" / "gallery" / "gallery.yaml", out, render=False)
    return out, res


def test_gallery_covers_every_archetype(gallery):
    out, _ = gallery
    import json
    m = json.loads((out / "presentation-source" / "manifest.json").read_text())
    used = {s["archetype"].split(":")[0] for s in m["slides"]}
    assert set(CATALOG) <= used, f"missing from gallery: {set(CATALOG) - used}"


def test_gallery_passes_structural_and_design_qa(gallery):
    _, res = gallery
    assert res["summary"]["fail"] == 0, res["fails"]


def test_validator_catches_broken_animation_reference(gallery, tmp_path):
    out, _ = gallery
    src = out / "presentation.pptx"
    bad = tmp_path / "bad.pptx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(bad, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            data = zin.read(it.filename)
            if it.filename == "ppt/slides/slide1.xml":
                data = data.replace(b'<p:spTgt spid="', b'<p:spTgt spid="9', 1)
            zout.writestr(it, data)
    checks = {c.id: c for c in vpackage.check_package(bad)}
    assert checks["animation.references"].status == "fail"


def test_spec_validation_rejects_missing_fields():
    checks = B.validate_spec({"slides": [{"archetype": "timeline", "headline": "x"}]})
    assert checks and checks[0].status == "fail" and "events" in checks[0].message


def test_auto_selection_reads_the_content():
    assert select({"events": [], "headline": "x"}, []) == "timeline"
    assert select({"sources": [], "destinations": [], "headline": "x"}, []) == "flow"
    assert select({"stats": [{"value": "40%", "label": "a"}, {"value": "20%", "label": "b"}], "headline": "x"}, []) == "ring_stats"
    assert select({"stats": [{"value": "4", "label": "a"}, {"value": "60", "label": "b"}], "headline": "x"}, []) == "stat_row"
    # variety guard: a third exec_summary in a row becomes pillars
    s = {"headline": "x", "points": [{"title": "a"}, {"title": "b"}, {"title": "c"}]}
    assert select(copy.deepcopy(s), ["exec_summary", "exec_summary"]) == "pillars"


def test_contrast_and_overflow_are_detected():
    manifest = {"slide_count": 1, "slides": [{"index": 1, "archetype": "statement", "surface": "dark", "elements": [
        {"id": 2, "name": "Low", "role": "text", "x": 1, "y": 1, "w": 4, "h": 0.5, "text": "grey on black", "size_pt": 14,
         "color": "333333", "font_role": "body", "text_h": 0.3, "meta": {}},
        {"id": 3, "name": "Long", "role": "text", "x": 1, "y": 2, "w": 4, "h": 0.3, "text": "too much text", "size_pt": 14,
         "color": "FFFFFF", "font_role": "body", "text_h": 0.9, "meta": {"fits": False}}]}]}
    ids = {c.id for c in vvisual.check_slides(manifest, "executive")}
    assert {"text.contrast", "text.overflow"} <= ids


@requires_powerpoint
def test_powerpoint_reads_back_golden_effects(fixtures):
    from cps.render import powerpoint
    rb = powerpoint.readback(fixtures / "powerpoint_golden_effects.pptx")
    assert len(rb) == 3 and len(rb[0]["effects"]) == 20
    assert "morph" in rb[2]["transition"]


def test_embedded_motion_media_is_labelled(tmp_path):
    import json
    import yaml
    spec = {"meta": {"title": "t", "mode": "keynote"}, "slides": [
        {"archetype": "statement", "text": "Ambient *motion*", "background": "ring-ripple"}]}
    p = tmp_path / "s.yaml"
    p.write_text(yaml.safe_dump(spec))
    B.build(p, tmp_path / "out", render=False)
    m = json.loads((tmp_path / "out" / "presentation-source" / "manifest.json").read_text())
    s = m["slides"][0]
    assert "embedded_motion_media" in s["motion"]
    assert s["embedded_media"][0]["editable"] is False
    assert any(e["name"] == "Footer Logo (slide)" for e in s["elements"])
