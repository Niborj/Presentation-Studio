"""1.23.5: a title kicker stays off the hero logo (and QA says so when it does not), and a device ecosystem's
relative screenshot paths resolve like every other media path."""
import copy

import pytest
import yaml
from PIL import Image

from cps import build as B
from cps.compose.archetypes.hero import KICKER_TOP
from cps.validate import visual as vvisual

POINTS = ["Explain why a model can't hold a trust boundary", "Say why answers vary, and what to keep as proof",
          "Find every place untrusted text gets in", "Quote OWASP 2026 without embarrassment"]
HEADS = ["The attacker left the model a note, *and went home*",
         "A wrong agent gives you a very bad afternoon, *and a long night*",
         "An agent that is wrong gives you a very bad afternoon and then, *quite often, a long night as well*"]


def _title(look, head, n):
    spec = {"meta": {"look": look, "mode": "training", "seed": 7},
            "slides": [{"archetype": "title", "kicker": "Module 2 · Threats", "headline": head,
                        "subtitle": "Threats to AI applications · Stage 1, The Prompt Gate",
                        "points_label": "By 10:35 you can", "points": POINTS[:n]}]}
    deck, _, _ = B.compose(spec)
    return deck.manifest()


@pytest.mark.parametrize("look", ["schematic", "pulse", "signal", "graphite", "aurora", "horizon"])
@pytest.mark.parametrize("head", HEADS)
@pytest.mark.parametrize("n", [3, 4])
def test_title_kicker_clears_the_logo(look, head, n):
    man = _title(look, head, n)
    els = {e["name"]: e for e in man["slides"][0]["elements"]}
    checks = vvisual.check_slides(man, "training")
    assert els["Kicker"]["y"] >= KICKER_TOP - 1e-6
    assert not [c for c in checks if c.id == "layout.logo_collision"]
    if look == "signal" and head == HEADS[2]:
        # four lines even at 30pt in Signal's narrow column: QA says so, and the kicker still keeps off the logo
        assert any(c.id == "text.overflow" and "'Headline'" in c.message for c in checks)
        return
    assert els["Headline"]["meta"]["fits"]                       # the room comes from the headline's box, honestly
    assert not [c for c in checks if c.id in ("text.overflow", "layout.overlap") and c.status == "fail"], \
        [c.message for c in checks if c.status == "fail"]


def test_qa_catches_text_on_the_hero_logo():
    man = _title("schematic", HEADS[1], 4)
    assert not [c for c in vvisual.check_slides(man, "training") if c.id == "layout.logo_collision"]
    bad = copy.deepcopy(man)
    kicker = next(e for e in bad["slides"][0]["elements"] if e["name"] == "Kicker")
    kicker["y"] = 0.84                                           # where 1.23.4 put it
    hits = [c for c in vvisual.check_slides(bad, "training") if c.id == "layout.logo_collision"]
    assert hits and hits[0].status == "fail" and "'Kicker'" in hits[0].message


def test_device_ecosystem_resolves_relative_screenshots(tmp_path):
    deck = tmp_path / "deck"
    (deck / "shots").mkdir(parents=True)
    for i, name in enumerate(("monitor", "tablet", "layer")):
        Image.new("RGB", (1600, 1000), (240 - 30 * i, 244, 242)).save(deck / "shots" / f"{name}.png")
    spec = {"meta": {"title": "Device paths", "mode": "technical", "look": "obsidian"},
            "slides": [{"archetype": "title", "headline": "Where this *goes*"},
                       {"archetype": "device", "headline": "One experience on *every screen*",
                        "devices": [{"kind": "monitor", "image": "shots/monitor.png", "alt": "Console"},
                                    {"kind": "tablet", "image": "shots/tablet.png", "alt": "Client"}]},
                       {"archetype": "device", "layout": "layers", "device": "tablet", "headline": "Layers *lift off*",
                        "image": "shots/tablet.png",
                        "layers": [{"title": "Console", "image": "shots/layer.png"}, {"title": "Engine"}]},
                       {"archetype": "closing", "headline": "Done"}]}
    p = deck / "spec.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))

    raw = B.load_spec(p)
    B._resolve_media(raw, p)
    devs = raw["slides"][1]["devices"]
    assert [d["image"] for d in devs] == [str((deck / "shots" / f"{k}.png").resolve()) for k in ("monitor", "tablet")]
    assert raw["slides"][2]["layers"][0]["image"] == str((deck / "shots" / "layer.png").resolve())
    assert "image" not in raw["slides"][2]["layers"][1]

    out = tmp_path / "out"
    res = B.build(p, out, render=False, history=None)
    import json
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    els = {e["name"]: e for e in man["slides"][1]["elements"]}
    screens = [e for n, e in els.items() if n.endswith("Screen")]
    assert len(screens) == 2 and all(e["role"] == "image" for e in screens)
    assert not any(n.endswith("Placeholder") for n in els)
    assert not any("has no screenshot" in w for w in res.get("warnings", []) + res.get("warns", []))
    layer = {e["name"]: e for e in man["slides"][2]["elements"]}
    assert "Layer 2 Screen" in layer or "Layer 1 Screen" in layer
