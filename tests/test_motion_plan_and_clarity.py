"""1.6: motion proven without a movie (motion.plan), render-level legibility (render.clarity), and the movie
step out of the default build - all without PowerPoint."""
import json
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from cps import build as B
from cps.validate import motion as vmotion
from cps.validate import visual as vvisual

SKILL = Path(__file__).resolve().parents[1]
FONT = SKILL / "assets" / "fonts" / "inter" / "Inter-Regular.ttf"


def _slide(effects, elements=None, transition="fade", morph=(), motion=("object_animation",)):
    return {"index": 1, "effects": effects, "elements": elements or [], "transition": {"type": transition},
            "morph_objects": list(morph), "motion": list(motion)}


def _fx(spid, kind="fade", trigger="after", delay=0, dur=500, shape="X", **kw):
    return {"spid": spid, "shape": shape, "kind": kind, "trigger": trigger, "delay_ms": delay, "duration_ms": dur, **kw}


def test_with_previous_counts_from_its_group():
    # PowerPoint times "with previous" from the group's start: six staggered parts end at 2.4s, not 13s
    fx = [_fx(1, trigger="after", dur=500)] + [_fx(i, trigger="with", delay=i * 300, dur=600) for i in range(2, 8)]
    assert vmotion._timeline(fx)[0] == pytest.approx(2.7, abs=0.01)
    fx += [_fx(9, trigger="click", dur=400), _fx(10, kind="travel", trigger="with", dur=30000, ambient=True)]
    assert vmotion._timeline(fx)[1] == pytest.approx(0.4)     # loops never make a build long


def test_plan_catches_what_the_movie_used_to():
    on = {"id": 1, "name": "Card", "x": 1, "y": 1, "w": 2, "h": 1}
    off = {"id": 2, "name": "Ghost", "x": 14.0, "y": 1, "w": 1, "h": 1}
    man = {"slides": [_slide([], [], morph=["!!Chapter 1"]),
                      dict(_slide([_fx(1), _fx(2), _fx(3, shape="!!Chapter 1")], [on, off], transition="morph",
                                  morph=["!!Chapter 1"]), index=2)]}
    checks = vmotion.check_plan(man)
    msgs = " | ".join(c.message for c in checks)
    assert checks[0].status == "fail" and "'Ghost' animates" in msgs
    assert "arrives by Morph and also has an entrance" in msgs


def test_every_example_moves_cleanly_without_a_movie(tmp_path):
    for spec in ("looks/showcase.yaml", "gallery/gallery.yaml", "benchmark-c-keynote/deck.yaml"):
        res = B.build(SKILL / "examples" / spec, tmp_path / spec.split("/")[0], render=False)
        q = json.loads((tmp_path / spec.split("/")[0] / "presentation-source" / "qa.json").read_text())
        plan = [c for c in q if c["id"] == "motion.plan"]
        assert plan and plan[0]["status"] == "pass" and all(c["status"] == "pass" for c in plan), plan
        assert res["summary"]["fail"] == 0, res["fails"]


def test_momentum_holds_its_chapter_eyebrow_through_the_morph(tmp_path):
    res = B.build(SKILL / "examples" / "looks" / "showcase.yaml", tmp_path / "m", render=False, look="momentum")
    q = json.loads((tmp_path / "m" / "presentation-source" / "qa.json").read_text())
    assert not [c for c in q if c["id"] == "motion.plan" and c["status"] != "pass"]


def test_movie_is_opt_in_and_not_kept():
    import inspect
    sig = inspect.signature(B.build)
    assert sig.parameters["movie"].default is False and sig.parameters["keep_movie"].default is False


def test_clean_lists_and_only_deletes_on_yes(tmp_path, capsys):
    from cps import clean
    mp4 = tmp_path / "a" / "presentation-source" / "motion-check.mp4"
    mp4.parent.mkdir(parents=True)
    mp4.write_bytes(b"0" * 2048)
    clean.main([str(tmp_path)])
    assert mp4.exists() and "1 movies" in capsys.readouterr().out
    clean.main([str(tmp_path), "--yes"])
    assert not mp4.exists()


# ------------------------------------------------------------------ render clarity
def _render(tmp_path, bg, text_rgb, line=None):
    im = Image.new("RGB", (1600, 900), bg)
    d = ImageDraw.Draw(im)
    if line:
        d.line([(100, 470), (900, 470)], fill=line, width=6)
    d.text((120, 440), "Packets of light run every path", fill=text_rgb, font=ImageFont.truetype(str(FONT), 40))
    p = tmp_path / f"r{len(list(tmp_path.iterdir()))}.png"
    im.save(p)
    el = {"id": 1, "name": "Label", "role": "text", "x": 1.0, "y": 3.6, "w": 7.0, "h": 0.5, "text": "Packets of light run every path",
          "color": "%02X%02X%02X" % text_rgb, "size_pt": 15, "font_role": "body", "text_h": 0.5, "meta": {"anchor": "t"}}
    return p, {"slides": [{"index": 1, "elements": [el]}]}


def test_clarity_passes_clean_text(tmp_path):
    p, man = _render(tmp_path, (0, 0, 0), (255, 255, 255))
    assert [c.status for c in vvisual.check_clarity([p], man)] == ["pass"]


def test_clarity_fails_low_contrast_and_warns_on_a_line_behind_the_words(tmp_path):
    p, man = _render(tmp_path, (40, 40, 40), (90, 90, 90))
    assert any(c.id == "render.text_contrast" for c in vvisual.check_clarity([p], man))
    p, man = _render(tmp_path, (0, 0, 0), (255, 255, 255), line=(200, 255, 230))
    assert any(c.id == "render.text_crossing" for c in vvisual.check_clarity([p], man))


def test_a_title_close_under_its_own_node_rim_is_not_crossed(tmp_path):
    """1.25.0 (a bank deck rebuild): "AZ 1" sits 0.02in under its lit node's top edge, and the clarity crop reached 0.02in
    above the words, so the rim read as a line through them - six warnings on one slide. The text's own panel
    frames it: the crop now stays inside the container. A text with no container is still read as before."""
    im = Image.new("RGB", (1600, 900), (0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([120, 462, 288, 552], outline=(0, 255, 204), width=3)          # the node: 1.0-2.4in, top at 3.85in
    font = ImageFont.truetype(str(FONT), 18)
    tw = font.getlength("Zone 12")
    d.text((204 - tw / 2, 468), "Zone 12", fill=(255, 255, 255), font=font)
    p = tmp_path / "rim.png"
    im.save(p)
    node = {"id": 7, "name": "Node z", "role": "panel", "x": 1.0, "y": 3.85, "w": 1.4, "h": 0.75}
    title = {"id": 8, "name": "Node z Title", "role": "text", "x": 1.1, "y": 3.875, "w": 1.2, "h": 0.2, "text": "Zone 12",
             "color": "FFFFFF", "size_pt": 11, "font_role": "body_semibold", "text_h": 0.18,
             "meta": {"anchor": "t", "align": "ctr", "text_w": tw / 120}}
    loose = vvisual.check_clarity([p], {"slides": [{"index": 1, "elements": [node, dict(title)]}]})
    assert any(c.id == "render.text_crossing" for c in loose)                  # the rim is inside the crop
    held = vvisual.check_clarity([p], {"slides": [{"index": 1, "elements": [node, dict(title, container=7)]}]})
    assert [c.status for c in held] == ["pass"]
