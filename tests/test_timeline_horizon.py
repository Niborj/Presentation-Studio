"""1.22: time on the planet's edge - the events stand on a lit limb, dates in the sky, names on the ground."""
import json

import yaml

from cps import build as B
from cps.compose.archetypes.planet import _edge_y

EVENTS = [{"date": "2016", "title": "Cloud apps move work off-site"},
          {"date": "2020", "title": "Remote work becomes the default"},
          {"date": "2023", "title": "Employees adopt GenAI apps"},
          {"date": "2025", "title": "AI agents act across systems", "highlight": True},
          {"date": "2026", "title": "Attackers automate with AI"},
          {"date": "2027", "title": "The next shift"}]


def _build(tmp_path, slides, look, name):
    spec = {"meta": {"title": f"Horizon {name}", "mode": "strategy", "look": look},
            "slides": [{"archetype": "title", "headline": "How we *got here*"}] + slides +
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


def test_events_stand_on_the_limb(tmp_path):
    tl = {"archetype": "timeline", "variant": "horizon", "headline": "How the attack surface *expanded*"}
    for look in ("aurora", "daylight", "relief", "boardroom"):
        for n, text in ((3, True), (5, False), (6, True)):
            evs = [dict(e, text="What changed, in one line") if text else e for e in EVENTS[:n]]
            res, warns, man, _ = _build(tmp_path, [{**tl, "events": evs}], look, f"{look}-{n}")
            assert res["summary"]["fail"] == 0 and not warns, (look, n, warns)
            assert man["slides"][1]["variant"] == "horizon"
            els = {e["name"].lstrip("!"): e for e in man["slides"][1]["elements"]}
            assert {"Planet Ground", "Planet Limb", "Planet Atmosphere"} <= set(els)
            dots = [els[f"Event {i} Dot"] for i in range(1, n + 1)]
            offs = [d["y"] + d["h"] / 2 - _edge_y(d["x"] + d["w"] / 2) for d in dots]
            assert max(offs) - min(offs) < 0.01                                  # all on one curve: the limb
            for i, d in enumerate(dots, 1):
                assert els[f"Event {i} Date"]["y"] + els[f"Event {i} Date"]["h"] <= d["y"] + 0.01   # date in the sky
                assert els[f"Event {i} Title"]["y"] >= d["y"] + d["h"]                              # name on the ground
            mids = [d["y"] for d in dots]
            assert min(mids) < mids[0] and min(mids) < mids[-1]                   # the edge curves away at the sides


def test_a_span_keeps_the_axis(tmp_path):
    tl = {"archetype": "timeline", "headline": "The exposure window *closed*", "events": EVENTS[:4],
          "span": {"from": 1, "to": 3, "label": "Exposed"}}
    _, _, man, report = _build(tmp_path, [{**tl, "variant": "horizon"}], "aurora", "span")
    assert man["slides"][1].get("variant") != "horizon" and "no exposure span" in report
    _, _, man, report = _build(tmp_path, [tl], "horizon", "span-look")
    assert man["slides"][1].get("variant") != "horizon" and "no exposure span" not in report
    _, _, man, _ = _build(tmp_path, [{**tl, "span": None}], "horizon", "look")
    assert man["slides"][1]["variant"] == "horizon"
