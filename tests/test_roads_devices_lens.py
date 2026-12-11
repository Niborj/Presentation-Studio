"""1.12: the road into the distance, the switchback, Device 2.0 (tablet and monitor kinds, contact shadows, angles,
ecosystems, fans) and the glass lens over the hub."""
import json
import zipfile

import yaml
from PIL import Image

from cps import build as B
from cps.compose.archetypes.variants import _clip_convex

FACTS = [{"id": "F1", "assumption": True, "text": "plan weeks 0-6, 6-12", "value": "0 6 12"},
         {"id": "F2", "assumption": True, "text": "synthetic 38%", "value": "38%"}]
PHASES = [{"label": "Now", "timeframe": "Weeks 0-6", "title": "Connect", "items": ["Sites and users", "Baseline policy"]},
          {"label": "Next", "timeframe": "Weeks 6-12", "title": "Secure", "items": ["Retire SWG and VPN", "Turn on DLP"]},
          {"label": "Later", "timeframe": "Quarter 2", "title": "Optimise", "items": ["AI security controls", "XDR"]},
          {"label": "Vision", "timeframe": "Next year", "title": "Autonomous", "items": ["AI closes routine incidents"]}]


def _build(tmp_path, slides, look="obsidian", name="d", mode="strategy"):
    spec = {"meta": {"title": f"Roads {name}", "mode": mode, "look": look}, "facts": FACTS,
            "slides": [{"archetype": "title", "headline": "Where this *goes*"}] + slides +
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
    return {e["name"].lstrip("!"): e for e in man["slides"][k]["elements"]}      # Morph pairs carry a '!!' prefix


def _box(e):
    return e["x"], e["y"], e["x"] + e["w"], e["y"] + e["h"]


def _meet(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _shots(tmp_path, n=3):
    out = []
    for i in range(n):
        p = tmp_path / f"shot{i}.png"
        Image.new("RGB", (1920, 1080), (240 - 30 * i, 244, 242)).save(p)
        out.append(str(p))
    return out


def test_perspective_road_recedes_and_keeps_words_off_it(tmp_path):
    rd = {"archetype": "roadmap", "variant": "perspective", "current": 1, "facts": ["F1"],
          "headline": "From today's estate to *the platform we want*", "phases": PHASES}
    for look in ("obsidian", "daylight"):
        res, warns, man, _ = _build(tmp_path, [rd], look=look, name=f"persp-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        s = man["slides"][1]
        assert s["variant"] == "perspective"
        els = _els(man)
        assert {"Perspective Road", "Perspective Road Line", "Horizon Glow"} <= set(els)
        pins = [els[f"Phase {i} Pin"] for i in range(1, 5)]
        assert all(a["w"] > b["w"] for a, b in zip(pins, pins[1:]))            # smaller with distance
        assert all(a["y"] > b["y"] for a, b in zip(pins, pins[1:]))            # and higher: near is low, far is high
        blocks = []
        for i in range(1, 5):
            parts = [els[n] for n in (f"Phase {i} When", f"Phase {i} Title", f"Phase {i} Items") if n in els]
            blocks.append((min(p["x"] for p in parts), min(p["y"] for p in parts),
                           max(p["x"] + p["w"] for p in parts), max(p["y"] + p["h"] for p in parts)))
        for i, b in enumerate(blocks):                                          # words never on another phase's words
            assert not any(_meet(b, o) for j, o in enumerate(blocks) if j != i)
            assert not any(_meet(b, _box(p)) for p in pins)                    # ...nor on a pin


def test_horizon_prefers_the_perspective_road(tmp_path):
    rd = {"archetype": "roadmap", "facts": ["F1"], "headline": "Four phases into *the distance*", "phases": PHASES}
    res, warns, man, _ = _build(tmp_path, [rd], look="horizon", name="horizon")
    assert res["summary"]["fail"] == 0 and not warns, warns
    assert man["slides"][1]["variant"] == "perspective"


def test_switchback_road_runs_down_beside_its_words(tmp_path):
    rd = {"archetype": "roadmap", "variant": "road", "shape": "switchback", "current": 2, "facts": ["F1"],
          "headline": "Four phases, *one road*", "phases": PHASES}
    for look in ("obsidian", "daylight", "relief"):
        res, warns, man, _ = _build(tmp_path, [rd], look=look, name=f"switch-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        chips = [els.get(f"Phase {i} Chip") or els[f"Phase {i} Well"] for i in range(1, 5)]
        assert len({round(c_["x"], 2) for c_ in chips}) == 1                   # one column of phases
        assert all(a["y"] < b["y"] for a, b in zip(chips, chips[1:]))          # read top to bottom
        titles = [els[f"Phase {i} Title"] for i in range(1, 5)]
        assert all(t["x"] > c_["x"] + c_["w"] for t, c_ in zip(titles, chips))  # words in the column beside
        for t, c_ in zip(titles, chips):
            assert abs((t["y"] + t["h"] / 2) - (c_["y"] + c_["h"] / 2)) < 0.6


def test_device_kinds_stand_on_contact_shadows(tmp_path):
    shot = _shots(tmp_path, 1)[0]
    slides = [{"archetype": "device", "device": kind, "image": shot, "headline": f"The console on a *{kind}*",
               "points": [{"title": "See", "text": "Users, sites and apps in one view."}]}
              for kind in ("monitor", "tablet", "phone", "laptop")]
    res, warns, man, _ = _build(tmp_path, slides, name="kinds", mode="technical")
    assert res["summary"]["fail"] == 0, warns
    for k in range(1, 5):
        els = _els(man, k)
        assert {"Device", "Screen", "Device Ambient Shadow", "Device Contact Shadow"} <= set(els)
        shadow, body = els["Device Contact Shadow"], els["Device"]
        assert shadow["y"] > body["y"] + body["h"] - 0.05                      # on the ground beneath the device
    assert "Device Stand" in _els(man, 1) and "Device Foot" in _els(man, 1)  # the monitor stands
    assert _els(man, 2)["Device"]["h"] / _els(man, 2)["Device"]["w"] > 1.3   # the tablet is upright 4:3


def test_device_angles_turn_phone_parts_with_one_camera(tmp_path):
    shot = _shots(tmp_path, 1)[0]
    slides = [{"archetype": "device", "device": "phone", "angle": "three_quarter_left", "image": shot,
               "headline": "The client tells users *what happened*"},
              {"archetype": "device", "device": "laptop", "angle": "tilt", "image": shot,
               "headline": "Laptops stay *square on*"}]
    res, warns, man, z = _build(tmp_path, slides, name="angles", mode="technical")
    assert res["summary"]["fail"] == 0
    xml = z.read("ppt/slides/slide2.xml").decode()
    assert xml.count("<a:scene3d>") == 3 and 'prst="perspectiveRelaxedModerately"' in xml
    assert 'lon="1800000"' in xml and "<a:sp3d" not in xml                    # a plane in perspective: no extrusion
    assert "<a:scene3d>" not in z.read("ppt/slides/slide3.xml").decode()     # the laptop stays frontal
    assert "phones and tablets" in (tmp_path / "angles-out" / "qa-report.md").read_text()


def test_device_ecosystem_and_fan(tmp_path):
    a, b, c = _shots(tmp_path, 3)
    eco = {"archetype": "device", "headline": "One experience on *every screen*",
           "devices": [{"kind": "monitor", "image": a}, {"kind": "tablet", "image": b}, {"kind": "phone", "image": c}],
           "points": [{"title": "Desktop", "text": "The full console."}, {"title": "Mobile", "text": "The client."}]}
    fan = {"archetype": "device", "layout": "fan", "headline": "Three screens, *one policy*", "images": [a, b, c],
           "points": [{"title": "Firewall"}, {"title": "Data"}, {"title": "Events"}]}
    res, warns, man, z = _build(tmp_path, [eco, fan], name="eco", mode="technical")
    assert res["summary"]["fail"] == 0 and not warns, warns
    els = _els(man, 1)
    assert man["slides"][1]["variant"] == "ecosystem"
    feet = [els["Device 1 Foot"]["y"] + els["Device 1 Foot"]["h"] - 0.13,
            els["Device 2"]["y"] + els["Device 2"]["h"], els["Device 3"]["y"] + els["Device 3"]["h"]]
    assert max(feet) - min(feet) < 0.2                                         # one ground line
    assert els["Device 3"]["x"] > els["Device 2"]["x"] > els["Device 1"]["x"]  # back to front, left to right
    els = _els(man, 2)
    assert man["slides"][2]["variant"] == "fan"
    assert {"Card 1", "Card 2", "Card 3", "Card 2 Shade", "Card 1 Chip", "Card 3 Number"} <= set(els)
    xml = z.read("ppt/slides/slide3.xml").decode()
    assert 'rot="21360000"' in xml and 'rot="21120000"' in xml                # -4 and -8 degrees about the corner
    chips = [els[f"Card {i} Chip"] for i in (1, 2, 3)]
    assert chips[0]["y"] > chips[1]["y"] > chips[2]["y"]                       # the fan opens up and to the right


def test_clip_convex():
    sq = [(0, 0), (2, 0), (2, 2), (0, 2)]
    tri = [(1, -1), (3, 1), (1, 3)]
    part = _clip_convex(sq, tri)
    area = 0.5 * abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(part, part[1:] + part[:1])))
    assert abs(area - 2.0) < 1e-9


def test_glass_lens_hub(tmp_path):
    hub = {"archetype": "hub_spoke", "variant": "lens", "headline": "Every edge meets *one platform*",
           "hub": "Cato SASE Platform", "highlight": 1,
           "spokes": [{"title": t} for t in ("Users", "Branches", "Cloud", "Data centres", "AI agents")]}
    for look in ("obsidian", "daylight"):
        res, warns, man, z = _build(tmp_path, [hub], look=look, name=f"lens-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "lens"
        assert {"Lens", "Lens Ground", "Lens Light", "Hub Label"} <= set(els)
        assert sum(n.endswith(" Twin") for n in els) == 5                      # every disc shows through the glass
        assert all(els[f"Spoke {i} Number"]["container"] == els[f"Spoke {i} Twin"]["id"] for i in range(1, 6))
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert 'useBgFill="1"' in xml and "<a:softEdge" in xml
    hub.pop("variant")
    res, warns, man, _ = _build(tmp_path, [hub], look="aurora", name="lens-aurora")
    assert res["summary"]["fail"] == 0 and man["slides"][1]["variant"] == "lens"


def test_device_layers_lift_off_a_flat_phone(tmp_path):
    a, b = _shots(tmp_path, 2)
    sl = {"archetype": "device", "layout": "layers", "device": "phone", "image": a,
          "headline": "One app, *three layers* beneath it",
          "layers": [{"title": "Console", "text": "Policy and events in one place", "image": b},
                     {"title": "Data lake", "text": "Every flow, normalised"},
                     {"title": "AI engine", "text": "Detection across the lake"}]}
    for look in ("obsidian", "daylight"):
        res, warns, man, z = _build(tmp_path, [sl], look=look, name=f"layers-{look}", mode="technical")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "layers"
        plates = [els[f"Layer {i}"] for i in (1, 2, 3)]
        assert plates[0]["y"] < plates[1]["y"] < plates[2]["y"] < els["Device"]["y"]   # the first named is the top
        assert all(els[f"Layer {i} Title"]["x"] > els[f"Layer {i} Leader"]["x"] for i in (1, 2, 3))
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert xml.count('<a:camera prst="isometricTopUp"/>') == 3 + 3 + 1   # device parts, plates, one layer screen


def test_big_number_slice_lifts_the_share_out_as_glass(tmp_path):
    bn = {"archetype": "big_number", "variant": "slice", "headline": "Most incidents start *in the browser*",
          "value": "38%", "label": "of incidents began with a web session", "facts": ["F2"],
          "context": "Synthetic example value.", "source": "Synthetic placeholder data"}
    for look in ("obsidian", "daylight"):
        res, warns, man, z = _build(tmp_path, [bn], look=look, name=f"slice-{look}", mode="pitch")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "slice"
        assert {"Whole", "Slice Ground", "Slice Twin", "Slice", "Slice Leader", "Hero Number"} <= set(els)
        # the slice is pulled out along its bisector (38% from twelve o'clock: up and to the right)
        assert els["Slice"]["x"] > els["Whole"]["x"] + els["Whole"]["w"] / 2 - 0.05
    bad = dict(bn, value="4x")
    res, warns, man, _ = _build(tmp_path, [bad], name="slice-bad", mode="pitch")
    assert man["slides"][1]["variant"] == "split"                      # a slice needs a percentage
