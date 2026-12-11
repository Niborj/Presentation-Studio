"""1.17: the two-sided mind map, the beacon, and the loop knot (never at four loops)."""
import json
import zipfile

import yaml

from cps import build as B


def _build(tmp_path, slides, look="obsidian", name="d", mode="strategy"):
    spec = {"meta": {"title": f"Mind {name}", "mode": mode, "look": look},
            "slides": [{"archetype": "title", "headline": "What one platform *covers*"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    report = (out / "qa-report.md").read_text()
    warns = [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l)
             and not any(n in l for n in ("variety", "narrative", "deck.repetition", "voice.machine", "balance"))]
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    return res, warns, man, zipfile.ZipFile(out / "presentation.pptx"), (out / "qa-report.md").read_text()


def _els(man, k=1):
    return {e["name"].lstrip("!"): e for e in man["slides"][k]["elements"]}


def test_bilateral_mind_map(tmp_path):
    tr = {"archetype": "tree", "variant": "bilateral", "headline": "One platform, *two families of control*",
          "highlight": "AI security",
          "root": {"title": "Cato SASE Platform", "children": [
              {"title": "Networking", "side": "left", "children": [{"title": "SD-WAN"}, {"title": "Backbone"}]},
              {"title": "Access", "side": "left", "children": [{"title": "ZTNA"}]},
              {"title": "Security", "side": "right", "children": [{"title": "DLP"}, {"title": "AI security"}]},
              {"title": "Operations", "side": "right", "children": [{"title": "XDR"}]}]}}
    for look in ("obsidian", "daylight"):
        res, warns, man, _, _ = _build(tmp_path, [tr], look=look, name=f"mind-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "bilateral"
        root = els["Tree Root"]
        assert els["Node Networking"]["x"] + els["Node Networking"]["w"] < root["x"]       # one family on the left
        assert els["Node Security"]["x"] > root["x"] + root["w"]                           # the other on the right
        assert els["Node SD-WAN"]["x"] < els["Node Networking"]["x"]                       # each side grows outward
        assert sum("Tree Light" in n for n in els) >= 2                                    # light runs each lit link


def test_beacon(tmp_path):
    hb = {"archetype": "hub_spoke", "variant": "beacon", "headline": "One engine, *every decision*",
          "hub": "Single-pass engine",
          "spokes": [{"title": t, "text": "What it covers"} for t in ("Firewall", "SWG", "DLP", "ZTNA", "IPS")]}
    for look in ("aurora", "daylight"):
        res, warns, man, _, _ = _build(tmp_path, [hb], look=look, name=f"beacon-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "beacon"
        assert {"Pedestal", "Beam", "Beacon Orbit", "Hub Label"} <= set(els)
        assert els["Beam"]["y"] < els["Pedestal"]["y"]                                     # the beam rises from it
        cards = [e for n, e in els.items() if n.endswith(" Card")]
        assert len(cards) == 5 and all(e["x"] + e["w"] < els["Beacon Orbit"]["x"] or
                                       e["x"] > els["Beacon Orbit"]["x"] + els["Beacon Orbit"]["w"] for e in cards)


def test_loop_knot_never_draws_four_loops(tmp_path):
    knot = {"archetype": "cycle", "variant": "knot", "headline": "Five engines, *one pass*",
            "stages": [{"title": t} for t in ("Firewall", "SWG", "DLP", "ZTNA", "IPS")]}
    res, warns, man, z, _ = _build(tmp_path, [knot], name="knot5")
    assert res["summary"]["fail"] == 0 and not warns, warns
    assert man["slides"][1]["variant"] == "knot"
    assert sum(n.endswith(" Loop") for n in _els(man)) == 5 and "Stage 1 Over" in _els(man)
    four = dict(knot, stages=knot["stages"][:4])
    res, warns, man, _, report = _build(tmp_path, [four], name="knot4")
    assert man["slides"][1]["variant"] == "rim" and not any(n.endswith(" Loop") for n in _els(man))
    assert "knot takes 3, 5 or 6 stages" in report


def test_statement_runs_under_a_frosted_band(tmp_path):
    st = {"archetype": "statement", "variant": "frost", "kicker": "The promise", "text": "Security, *simplified*",
          "attribution": "One platform for networking, security and access"}
    for look in ("aurora", "daylight"):
        res, warns, man, z, _ = _build(tmp_path, [st], look=look, name=f"band-{look}", mode="keynote")
        warns = [w for w in warns if "headline_generic" not in w]
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "frost"
        band, words = els["Frost Band"], els["Statement"]
        assert words["y"] < band["y"] < words["y"] + words["h"]                         # the band crosses the words
        assert band["w"] > 13.0 and words["meta"].get("under_glass")
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert "Frosted glass over the words: Security, simplified" in xml               # the covered words, described
        assert xml.index('name="Statement"') < xml.index('name="Frost Band"')           # live words beneath the glass
