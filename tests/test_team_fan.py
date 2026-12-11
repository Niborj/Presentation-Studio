"""1.21: the team fanned out round the customer - a line from each person in to them, names beside the portraits."""
import json
import math

import yaml

from cps import build as B

PEOPLE = [{"name": "Dana Reyes", "role": "Account Executive", "email": "dana.reyes@example.com"},
          {"name": "Sam Okafor", "role": "Sales Engineer", "email": "sam.okafor@example.com"},
          {"name": "Lee Park", "role": "Solutions Architect"},
          {"name": "Ana Silva", "role": "Customer Success Manager"},
          {"name": "Tom Becker", "role": "Support Escalation"},
          {"name": "Ravi Mehta", "role": "Executive Sponsor"}]


def _build(tmp_path, slides, look, name):
    spec = {"meta": {"title": f"Fan {name}", "mode": "strategy", "look": look},
            "slides": [{"archetype": "title", "headline": "The people *behind it*"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    report = (out / "qa-report.md").read_text()
    warns = [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l)
             and not any(n in l for n in ("variety", "narrative", "deck.repetition"))]
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    return res, warns, man


def _seg_hits(a, b, e):
    """Does the segment a-b pass through the box of element e?"""
    for k in range(41):
        x = a[0] + (b[0] - a[0]) * k / 40
        y = a[1] + (b[1] - a[1]) * k / 40
        if e["x"] < x < e["x"] + e["w"] and e["y"] < y < e["y"] + e["h"]:
            return True
    return False


def test_the_team_fans_out_round_the_customer(tmp_path):
    fan = {"archetype": "team", "variant": "fan", "headline": "The team behind *your account*",
           "customer": "Acme Logistics"}
    for look in ("aurora", "daylight", "relief", "boardroom"):
        for n, note in ((2, None), (3, {"title": "How we work", "text": "One team, to your requirements"}), (6, None)):
            slide = {**fan, "people": PEOPLE[:n], **({"note": note} if note else {})}
            res, warns, man = _build(tmp_path, [slide], look, f"{look}-{n}")
            assert res["summary"]["fail"] == 0 and not warns, (look, n, warns)
            assert man["slides"][1]["variant"] == "fan"
            els = {e["name"].lstrip("!"): e for e in man["slides"][1]["elements"]}
            hub = els["Customer"]
            hc = (hub["x"] + hub["w"] / 2, hub["y"] + hub["h"] / 2)
            words = [e for k, e in els.items() if k.startswith("Person") and k.split()[-1] in ("Name", "Role", "Email")]
            words += [els["Team Note"]] if "Team Note" in els else []                  # nor through the note
            if n <= 3:
                assert hub["x"] > 1.2                     # a short team is centred across the slide, not hugging the left
            for i in range(1, n + 1):
                ring = els[f"Person {i} Ring"]
                pc = (ring["x"] + ring["w"] / 2, ring["y"] + ring["h"] / 2)
                assert pc[0] > hc[0] + hub["w"] / 2                         # every person to the customer's right
                assert els[f"Person {i} Name"]["x"] > ring["x"] + ring["w"]   # the words beside the portrait
                assert not any(_seg_hits(pc, hc, e) for e in words)           # no line through anyone's words
            ys = [els[f"Person {i} Ring"]["y"] for i in range(1, n + 1)]
            assert all(a < b for a, b in zip(ys, ys[1:]))
            xs = [els[f"Person {i} Ring"]["x"] for i in range(1, n + 1)]
            if n >= 3:
                assert max(xs) - min(xs) > 0.2 and xs[0] < max(xs)          # an arc, bowing away from the customer


def test_horizon_leads_with_the_fan_and_the_row_is_unchanged(tmp_path):
    row = {"archetype": "team", "headline": "Three people behind *your account*", "people": PEOPLE[:3]}
    _, _, man = _build(tmp_path, [row], "horizon", "horizon")
    assert man["slides"][1]["variant"] == "fan"
    _, warns, man = _build(tmp_path, [{**row, "variant": "row"}], "obsidian", "row")
    els = {e["name"].lstrip("!"): e for e in man["slides"][1]["elements"]}
    assert man["slides"][1].get("variant") != "fan" and not warns
    assert math.isclose(els["Person 1 Ring"]["w"], els["Person 1 Photo"]["w"] + 0.2, abs_tol=1e-3)   # the row as before
