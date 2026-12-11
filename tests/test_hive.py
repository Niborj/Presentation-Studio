"""1.20: the hive - capabilities as interlocking hexagon cells of one honeycomb, one outline round them all."""
import json
import math

import yaml

from cps import build as B
from cps.compose.archetypes.hive import SQ3, outline

ITEMS = [{"title": "Cato FWaaS", "text": "Firewall as a service for every edge", "icon": "firewall"},
         {"title": "Cato SWG", "text": "Secure web access for users anywhere", "icon": "internet"},
         {"title": "Cato CASB", "text": "Visibility and control of SaaS", "icon": "saas", "highlight": True},
         {"title": "Cato DLP", "text": "Protect sensitive data in motion", "icon": "dlp"},
         {"title": "Cato IPS", "text": "Stop exploits inline", "icon": "threat"},
         {"title": "Cato XDR", "text": "Detect and respond with context", "icon": "xdr"},
         {"title": "Cato ZTNA", "text": "Private apps for remote users", "icon": "remote"}]


def _build(tmp_path, slides, look, name):
    spec = {"meta": {"title": f"Hive {name}", "mode": "strategy", "look": look},
            "slides": [{"archetype": "title", "headline": "Many services, *one platform*"}] + slides +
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


def _inside_hex(px, py, cx, cy, r):
    """Inside a flat-topped regular hexagon of circumradius r centred on (cx, cy)."""
    dx, dy = abs(px - cx), abs(py - cy)
    return dy <= SQ3 / 2 * r + 1e-6 and dx <= r - dy / SQ3 + 1e-6


def test_the_outline_is_one_loop_round_the_whole_hive():
    for n in range(3, 7):
        r, h = 1.0, SQ3
        cs = [(r + 1.5 * r * k, -h / 4 + (k % 2) * h / 2) for k in range(n)]
        loop = outline(cs, r)
        assert len(loop) == len(set(loop)) == 6 * n - 2 * (n - 1)          # every wall shared once drops out
        assert all(math.dist(a, b) < r + 1e-3 for a, b in zip(loop, loop[1:] + loop[:1]))   # edges, never jumps


def test_cells_hold_their_words_inside_the_walls(tmp_path):
    hive = {"archetype": "capability_grid", "variant": "hive", "headline": "Each capability runs on *one platform*"}
    for look in ("aurora", "daylight", "relief", "graphite", "schematic"):
        for n in (3, 6):
            res, warns, man, _ = _build(tmp_path, [{**hive, "items": ITEMS[:n]}], look, f"{look}-{n}")
            assert res["summary"]["fail"] == 0 and not warns, (look, n, warns)
            assert man["slides"][1]["variant"] == "hive"
            els = {e["name"].lstrip("!"): e for e in man["slides"][1]["elements"]}
            assert "Hive Outline" in els
            for i in range(1, n + 1):
                cell = els[f"Cell {i}"]
                cx, cy = cell["x"] + cell["w"] / 2, cell["y"] + cell["h"] / 2
                r = cell["w"] / 2
                for part in (f"Cell {i} Title", f"Cell {i} Text"):
                    e = els[part]
                    corners = [(e["x"], e["y"]), (e["x"] + e["w"], e["y"]), (e["x"], e["y"] + e["h"]),
                               (e["x"] + e["w"], e["y"] + e["h"])]
                    assert all(_inside_hex(px, py, cx, cy, r) for px, py in corners), (look, n, part)


def test_seven_capabilities_keep_the_grid(tmp_path):
    grid = {"archetype": "capability_grid", "headline": "Seven services", "items": ITEMS}
    res, _, man, report = _build(tmp_path, [{**grid, "variant": "hive"}], "aurora", "seven")
    assert man["slides"][1].get("variant") != "hive" and "hive holds 3-6" in report
    # signal leads with the hive, but only where it fits: seven quietly keep the grid
    _, _, man, report = _build(tmp_path, [grid], "signal", "signal-seven")
    assert man["slides"][1].get("variant") != "hive" and "hive holds" not in report
    _, _, man, _ = _build(tmp_path, [{**grid, "items": ITEMS[:5]}], "signal", "signal-five")
    assert man["slides"][1]["variant"] == "hive"
