"""1.14: the orbit on the ground, comet and sonar arcs, and numbers on glass."""
import json
import zipfile

import yaml

from cps import build as B

FACTS = [{"id": "F1", "assumption": True, "text": "synthetic 73% 4 60 12 18 27 41", "value": "73% 4 60 12 18 27 41"}]


def _build(tmp_path, slides, look="obsidian", name="d", mode="strategy"):
    spec = {"meta": {"title": f"Arcs {name}", "mode": mode, "look": look}, "facts": FACTS,
            "slides": [{"archetype": "title", "headline": "Seeing it *first*"}] + slides +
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


ITEMS = [{"label": "SD-WAN", "text": "Every site on the backbone"}, {"label": "SSE", "text": "SWG, CASB, DLP and ZTNA"},
         {"label": "XDR", "text": "Detection across every edge"}, {"label": "AI security", "text": "Prompts in policy"}]


def test_orbit_on_the_ground(tmp_path):
    orb = {"archetype": "orbit", "variant": "iso", "headline": "Four services, *one platform under them*",
           "center": "Cato SASE Platform", "items": ITEMS}
    lead = dict(orb, headline="Three ways in, *one platform*", lead="Whichever door a customer starts with, the same "
                "platform is behind it.", items=ITEMS[:3])
    for look in ("obsidian", "daylight"):
        res, warns, man, z = _build(tmp_path, [orb, lead], look=look, name=f"iso-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "iso"
        assert {"Hub", "Hub Groove", "Orbit Back", "Hub Label", "Hub Stake"} <= set(els)
        sats = [els[f"Satellite {i}"] for i in range(1, 5)]
        assert all(a["y"] < b["y"] for a, b in zip(sats, sats[1:]))                # the satellites fan down the right
        assert all(s_["x"] > els["Hub"]["x"] + els["Hub"]["w"] for s_ in sats)
        assert all(f"Satellite {i} Path" in els and f"Orbit {i}" in els for i in range(1, 5))
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert xml.count('<a:camera prst="isometricTopUp"/>') >= 4               # the Ring and numerals lie flat


def test_orbit_hub_has_comets_that_turn(tmp_path):
    orb = {"archetype": "orbit", "variant": "ring", "headline": "Everything the platform *reaches*",
           "items": [{"label": t} for t in ("Branches", "Users", "Cloud", "Data centres", "AI agents")]}
    res, warns, man, z = _build(tmp_path, [orb], name="comets")             # obsidian leads with iso: ask for the ring
    assert res["summary"]["fail"] == 0 and not warns, warns
    els = _els(man)
    comets = [n for n in els if "Hub Comet" in n]
    assert len(comets) == 3
    e = els[comets[0]]
    assert abs(e["w"] - e["h"]) < 0.01                                          # boxed on its circle: turns about the hub
    xml = z.read("ppt/slides/slide2.xml").decode()
    assert xml.count("<p:animRot") >= 3                                         # each comet turns on its own loop
    res, warns, man, z = _build(tmp_path, [orb], look="boardroom", name="comets-calm")
    assert res["summary"]["fail"] == 0


def test_statement_sonar(tmp_path):
    st = {"archetype": "statement", "variant": "sonar", "kicker": "Detection",
          "text": "If it moves on your network, *we see it*", "attribution": "Every flow, every edge, inspected once"}
    for look in ("obsidian", "daylight", "relief"):
        res, warns, man, _ = _build(tmp_path, [st], look=look, name=f"sonar-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "sonar"
        arcs = [els[f"Sonar {k}"] for k in range(1, 13)]
        assert all(a["x"] > b["x"] for a, b in zip(arcs, arcs[1:]))                 # radiating outward, to the left
        assert els["Statement"]["x"] + els["Statement"]["w"] < arcs[-1]["x"] + 0.6   # the words stay clear of the arcs


def test_stat_row_on_glass(tmp_path):
    sr = {"archetype": "stat_row", "variant": "glass", "headline": "Three numbers from *the first quarter*",
          "facts": ["F1"], "source": "Synthetic placeholder data",
          "stats": [{"value": "73%", "label": "fewer tickets", "trend": [12, 18, 27, 41, 73], "source": "Synthetic"},
                    {"value": "4", "label": "consoles retired", "highlight": True},
                    {"value": "60", "label": "days saved per change", "trend": [12, 18, 27, 41]}]}
    for look in ("obsidian", "daylight"):
        res, warns, man, z = _build(tmp_path, [sr], look=look, name=f"glass-{look}", mode="pitch")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "glass"
        assert {"Light Orb 1", "Light Orb 2", "Front Orb", "Stat 1 Trend", "Stat 3 Trend", "Stat 2 Ring"} <= set(els)
        assert "Stat 2 Trend" not in els
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert xml.count('useBgFill="1"') == 3
    sr2 = {k: v for k, v in sr.items() if k != "variant"}
    res, warns, man, _ = _build(tmp_path, [sr2], look="pulse", name="glass-pulse", mode="pitch")
    assert res["summary"]["fail"] == 0 and man["slides"][1]["variant"] == "glass"


def test_roadmap_gauge_swings_the_needle_to_now(tmp_path):
    gauge = {"archetype": "roadmap", "variant": "gauge", "headline": "Halfway through *Secure*",
             "current": 2, "phases": [{"label": "Phase 1", "title": "Connect", "items": ["Sites", "Users"]},
                                      {"label": "Phase 2", "title": "Secure", "items": ["Retire SWG and VPN"]},
                                      {"label": "Phase 3", "title": "Optimise", "items": ["XDR"]}]}
    for look in ("obsidian", "daylight", "boardroom"):
        res, warns, man, z = _build(tmp_path, [gauge], look=look, name=f"gauge-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "gauge"
        nd = els["Needle"]
        assert abs(nd["w"] - nd["h"]) < 0.01                                      # boxed on its pivot: turns about the hub
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert xml.count("<p:animRot") >= 2                                        # wound back unseen, then the swing
        if look != "boardroom":
            assert 'p14:bounceEnd="80000"' in xml and "mc:AlternateContent" in xml # it swings past and settles
        else:
            assert "bounceEnd" not in xml                                          # a calm look lands without it
