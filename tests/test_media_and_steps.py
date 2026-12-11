"""Embedded video (screen archetype) and the stepped rollout diagram (build_step) - without PowerPoint."""
import json
import re
import zipfile
from pathlib import Path

import pytest
import yaml
from lxml import etree
from PIL import Image

from cps import build as B
from cps.animate.engine import Effect, MediaNode, MotionPlan, build_timing

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
NS = {"p": P[1:-1]}


def test_media_timing_mirrors_powerpoint():
    plan = MotionPlan()
    plan.add(Effect(7, "fade", "after", dur_ms=400, is_text_shape=False),
             Effect(7, "grow", "click", dur_ms=900, scale_by=1.4, is_text_shape=False),
             Effect(7, "media_play", "with", delay_ms=700, dur_ms=20878, is_text_shape=False))
    plan.media.append(MediaNode(7))
    t = build_timing(plan)
    xml = etree.tostring(t).decode()
    play = t.xpath(".//p:cTn[@presetClass='mediacall'][@nodeType='withEffect']", namespaces=NS)
    assert len(play) == 1 and play[0].get("grpId") is None            # media calls carry no build group
    assert 'cmd="playFrom(0.0)"' in xml and 'dur="20878"' in xml
    assert t.xpath(".//p:video/p:cMediaNode[@vol='80000']/p:tgtEl/p:spTgt[@spid='7']", namespaces=NS)
    iseq = t.xpath(".//p:cTn[@nodeType='interactiveSeq']", namespaces=NS)
    assert len(iseq) == 1 and 'cmd="togglePause"' in xml
    assert 'x="140000"' in xml                                        # grow honours scale_by
    ids = [c.get("id") for c in t.iter(P + "cTn")]
    assert len(ids) == len(set(ids)) and all(i.isdigit() for i in ids)
    # order PowerPoint writes: main sequence, media node, interactive sequence
    kids = [etree.QName(k).localname for k in t.find(f".//{P}tnLst/{P}par/{P}cTn/{P}childTnLst")]
    assert kids == ["seq", "video", "seq"]


def test_media_only_plan_has_no_empty_main_sequence():
    plan = MotionPlan(media=[MediaNode(3, loop=True, fullscreen=True)])
    t = build_timing(plan)
    assert not t.xpath(".//p:cTn[@nodeType='mainSeq']", namespaces=NS)
    assert t.xpath(".//p:video[@fullScrn='1']/p:cMediaNode/p:cTn[@repeatCount='indefinite']", namespaces=NS)


@pytest.fixture(scope="module")
def media_deck(tmp_path_factory):
    d = tmp_path_factory.mktemp("media")
    (d / "clip.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 2048)   # stand-in bytes: packaging only
    Image.new("RGB", (1920, 1080), (20, 40, 36)).save(d / "poster.png")
    Image.new("RGB", (1920, 1080), (240, 240, 240)).save(d / "shot.png")
    steps = ["One", "Two", "Three"]
    spec = {"meta": {"title": "Media", "mode": "technical", "look": "signal", "trigger": "auto"},
            "slides": [
                {"archetype": "title", "headline": "Media *test*"},
                {"archetype": "screen", "headline": "A recording *plays*", "video": "clip.mp4", "poster": "poster.png"},
                {"archetype": "screen", "headline": "A screenshot *speaks*", "image": "shot.png",
                 "callouts": [{"x": 0.3, "y": 0.4, "text": "First note"}]},
                {"archetype": "build_step", "headline": "Step *one*", "steps": steps, "current": 1,
                 "hub": {"rows": [{"text": "Row A", "new": True}]},
                 "nodes": [{"id": "a", "title": "Node A", "text": "First", "side": "left", "slot": 0, "new": True}],
                 "panel": {"title": "Do one", "sections": [{"label": "What you do", "items": ["A thing"]}]}},
                {"archetype": "build_step", "headline": "Step *two*", "steps": steps, "current": 2,
                 "hub": {"rows": ["Row A", {"text": "Row B", "new": True}]},
                 "nodes": [{"id": "a", "title": "Node A", "text": "First", "side": "left", "slot": 0},
                           {"id": "b", "title": "Node B", "text": "Second", "side": "right", "slot": 0, "new": True}],
                 "panel": {"title": "Do two", "sections": [{"label": "What you do", "items": ["Another thing"]}]}},
                {"archetype": "closing", "headline": "Thank you"}]}
    p = d / "deck.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(p, d / "out", render=False)
    return d / "out", res


def test_media_deck_builds_clean(media_deck):
    _, res = media_deck
    assert res["summary"]["fail"] == 0, res["fails"]


def test_video_is_packaged_like_powerpoint(media_deck):
    out, _ = media_deck
    with zipfile.ZipFile(out / "presentation.pptx") as z:
        ct = z.read("[Content_Types].xml").decode()
        sld = z.read("ppt/slides/slide2.xml").decode()
        rels = z.read("ppt/slides/_rels/slide2.xml.rels").decode()
    assert "video/mp4" in ct
    vid = re.findall(r'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/video" Target="([^"]+)"', rels)
    med = re.findall(r'Type="http://schemas.microsoft.com/office/2007/relationships/media" Target="([^"]+)"', rels)
    assert vid and vid == med                                          # one media part, related twice
    assert "<a:videoFile" in sld and "p14:media" in sld and 'action="ppaction://media"' in sld
    assert "mediacall" in sld and "togglePause" in sld


def test_video_manifest_and_zoom(media_deck):
    out, _ = media_deck
    m = json.loads((out / "presentation-source" / "manifest.json").read_text())
    s = m["slides"][1]
    assert "embedded_motion_media" in s["motion"] and s["embedded_media"][0]["editable"] is False
    kinds = [e["kind"] for e in s["effects"]]
    assert kinds[-1] == "media_play" and "grow" in kinds and "travel" in kinds
    grow = next(e for e in s["effects"] if e["kind"] == "grow")
    assert grow["trigger"] == "click"                                   # In Click Sequence, as the source decks had it


def test_consecutive_steps_morph_and_only_new_parts_enter(media_deck):
    out, _ = media_deck
    m = json.loads((out / "presentation-source" / "manifest.json").read_text())
    a, b = m["slides"][3], m["slides"][4]
    assert b["transition"]["type"] == "morph"
    assert "!!Node a" in b["morph_objects"] and "!!Step Progress" in b["morph_objects"]
    animated = {e["shape"] for e in b["effects"]}
    assert "Node b" in animated                                         # the new node arrives
    assert "!!Node a" not in animated                                   # the carried one is already there
    prog_a = next(e for e in a["elements"] if e["name"].endswith("Step Progress"))
    prog_b = next(e for e in b["elements"] if e["name"].endswith("Step Progress"))
    assert prog_b["w"] > prog_a["w"]                                    # the rail fills as the story advances
