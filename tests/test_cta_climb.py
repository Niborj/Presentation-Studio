"""1.23: the climb - the next steps rise like a staircase to the ask, a lit destination at the top."""
import json

import yaml

from cps import build as B
from cps.compose.archetypes.climb import _ask_parts

STEPS = [{"title": "Map today's stack", "owner": "Security architecture", "when": "Week 1"},
         {"title": "Pilot two sites and remote users", "owner": "Network team", "when": "Weeks 2-6"},
         {"title": "Plan the retirement path", "owner": "CISO office", "when": "Week 8"},
         {"title": "Roll out", "owner": "Programme", "when": "Quarter 2", "text": "Wave by wave, region by region"}]


def _build(tmp_path, slides, look, name):
    spec = {"meta": {"title": f"Climb {name}", "mode": "pitch", "look": look},
            "slides": [{"archetype": "title", "headline": "What *happens next*"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    report = (out / "qa-report.md").read_text()
    warns = [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l)
             and not any(n in l for n in ("variety", "narrative", "deck.repetition"))]
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    return res, warns, man, report


def test_the_ask_reads_as_a_decision():
    assert _ask_parts("Decision today: approve the pilot") == ("Decision today", "Approve the pilot")
    assert _ask_parts("Sign the pilot order this month") == (None, "Sign the pilot order this month")
    assert _ask_parts("Note: one thing, then another: and more words here") [0] == "Note"


def test_steps_climb_to_the_ask(tmp_path):
    cta = {"archetype": "cta", "variant": "climb", "headline": "Three steps to *start converging*",
           "ask": "Decision today: approve the pilot"}
    for look in ("aurora", "daylight", "relief", "graphite", "boardroom"):
        for n in (1, 3, 4):
            res, warns, man, _ = _build(tmp_path, [{**cta, "steps": STEPS[:n]}], look, f"{look}-{n}")
            assert res["summary"]["fail"] == 0 and not warns, (look, n, warns)
            assert man["slides"][1]["variant"] == "climb"
            els = {e["name"].lstrip("!"): e for e in man["slides"][1]["elements"]}
            plates = [els[f"Step {i}"] for i in range(1, n + 1)]
            assert all(a["y"] > b["y"] for a, b in zip(plates, plates[1:]))              # each step higher
            assert all(a["x"] + a["w"] < b["x"] for a, b in zip(plates, plates[1:]))      # side by side
            disc = els["Ask"]
            assert disc["x"] > plates[-1]["x"] + plates[-1]["w"]                          # the ask waits at the top
            assert disc["y"] + disc["h"] / 2 < plates[-1]["y"] + plates[-1]["h"] / 2
            assert "Climb Edge" in els and "Ask Kicker" in els and "Ask Text" in els


def test_no_ask_no_climb(tmp_path):
    cta = {"archetype": "cta", "headline": "Three steps to *start converging*", "steps": STEPS[:3]}
    _, _, man, report = _build(tmp_path, [{**cta, "variant": "climb"}], "obsidian", "no-ask")
    assert man["slides"][1]["variant"] == "columns" and "leads to an `ask`" in report
    _, _, man, report = _build(tmp_path, [cta], "aurora", "aurora-no-ask")
    assert man["slides"][1]["variant"] != "climb" and "leads to an" not in report
    _, _, man, _ = _build(tmp_path, [{**cta, "ask": "Approve the pilot"}], "aurora", "aurora-ask")
    assert man["slides"][1]["variant"] == "climb"
