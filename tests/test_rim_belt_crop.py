"""1.15: lit-edge discs, the belt loop, the off-edge device crop and its colourway, and a timeline that lands each
event as its axis draws past."""
import json
import zipfile

import yaml
from PIL import Image

from cps import build as B

FACTS = [{"id": "F1", "assumption": True, "text": "years 2023 2024 2025 2026", "value": "2023 2024 2025 2026"}]
STAGES = [{"title": t} for t in ("Detect", "Correlate", "Respond", "Recover", "Improve")]


def _build(tmp_path, slides, look="obsidian", name="d", mode="strategy", trigger=None):
    meta = {"title": f"Loop {name}", "mode": mode, "look": look}
    if trigger:
        meta["trigger"] = trigger
    spec = {"meta": meta, "facts": FACTS, "slides": [{"archetype": "title", "headline": "One loop, *every day*"}] + slides +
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
    return {e["name"].lstrip("!"): e for e in man["slides"][k]["elements"]}


def _meet(a, b):
    return a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]


def test_cycle_rim_and_belt(tmp_path):
    st = [dict(s) for s in STAGES]
    st[2]["highlight"] = True
    rim = {"archetype": "cycle", "variant": "rim", "headline": "We are in *stage three*", "stages": st,
           "lead": "Every customer goes round the same loop."}
    belt = {"archetype": "cycle", "variant": "belt", "headline": "Operations that *never stop*", "stages": st,
            "center": "One loop"}
    for look in ("obsidian", "daylight", "boardroom"):
        res, warns, man, _ = _build(tmp_path, [rim, belt], look=look, name=f"loops-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "rim" and man["slides"][2]["variant"] == "belt"
        for i in range(1, 6):
            assert not _meet(els[f"Stage {i} Label"], els[f"Stage {i} Disc"])   # names beside their discs
        belts = _els(man, 2)
        assert all(f"Stage {i} Belt" in belts and f"Stage {i} Node" in belts for i in range(1, 6))


def test_device_crop_bleeds_off_the_right_edge(tmp_path):
    shot = tmp_path / "shot.png"
    Image.new("RGB", (1920, 1080), (240, 244, 242)).save(shot)
    dev = {"archetype": "device", "device": "laptop", "crop": "right", "image": str(shot),
           "headline": "Every event on *one screen*", "text": "One place to see users, sites and applications.",
           "points": [{"title": "See", "text": "Every flow from every edge."}, {"title": "Act", "text": "Change once."}]}
    for look, bezel in (("obsidian", "474747"), ("daylight", "FFFFFF"), ("relief", "005543")):
        res, warns, man, z = _build(tmp_path, [dev], look=look, name=f"crop-{look}", mode="technical")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "crop"
        assert els["Device"]["x"] + els["Device"]["w"] > 13.333 + 1.0            # it bleeds off the slide
        assert els["Point 1 Title"]["x"] + els["Point 1 Title"]["w"] < els["Device"]["x"]
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert f'<a:srgbClr val="{bezel}"' in xml                                 # the colourway follows the canvas


def test_timeline_events_ride_the_axis(tmp_path):
    tl = {"archetype": "timeline", "variant": "axis", "headline": "Four years, *one platform*", "facts": ["F1"],
          "events": [{"date": "2023", "title": "First sites"}, {"date": "2024", "title": "Remote users"},
                     {"date": "2025", "title": "SWG retired"}, {"date": "2026", "title": "AI security"}]}
    res, warns, man, _ = _build(tmp_path, [tl], name="timed")
    assert res["summary"]["fail"] == 0 and not warns, warns
    dots = [(e["delay_ms"], e["trigger"]) for e in man["slides"][1]["effects"]
            if e["shape"].endswith("Dot") and e["kind"] == "zoom_fade"]
    assert len(dots) == 4 and all(t == "with" for _, t in dots)
    assert [d for d, _ in dots] == sorted(d for d, _ in dots) and dots[-1][0] > 1500   # left to right, with the axis
    res, warns, man, _ = _build(tmp_path, [tl], name="timed-click", trigger="click")
    trigs = [e["trigger"] for e in man["slides"][1]["effects"] if e["kind"] == "zoom_fade"]
    assert trigs.count("click") >= 3                                             # the presenter brings each event


def test_process_serpentine_folds_one_ribbon(tmp_path):
    pr = {"archetype": "process", "variant": "serpentine", "headline": "Five steps from *box to backbone*",
          "steps": [{"title": "Ship the Socket", "text": "Plugged in on site"}, {"title": "Connect", "text": "To the PoP"},
                    {"title": "Apply policy", "text": "One rule base", "highlight": True},
                    {"title": "Move traffic", "text": "One segment at a time"}, {"title": "Retire MPLS"}]}
    for look in ("obsidian", "daylight"):
        res, warns, man, _ = _build(tmp_path, [pr], look=look, name=f"serp-{look}", mode="technical")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "serpentine"
        ribbons = [els[f"Step {i} Ribbon"] for i in range(1, 6)]
        assert all(a["x"] < b["x"] for a, b in zip(ribbons, ribbons[1:]))
        assert all(f"Step {i} Fold" in els for i in range(1, 5)) and "Step 5 Fold" not in els   # a fold per turn
        for i in range(1, 5):                                                      # words stay in their own gap
            assert els[f"Step {i} Title"]["x"] + els[f"Step {i} Title"]["w"] < els[f"Step {i + 1} Puck"]["x"]
