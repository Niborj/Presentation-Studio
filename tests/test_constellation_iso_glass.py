"""1.13: the constellation mesh, the cycle on the isometric ground, and the glass layer stack."""
import json
import zipfile

import yaml

from cps import build as B
from cps.compose.glyphs import delaunay

SPOKES = [{"title": t, "icon": i, "text": x} for t, i, x in (
    ("Branches", "branch", "Sites on SD-WAN"), ("Remote users", "remote", "Office, home, the road"),
    ("Data centers", "datacenter", "Private apps"), ("Cloud apps", "saas", "IaaS and SaaS"),
    ("AI agents", "ai", "Governed like users"))]


def _build(tmp_path, slides, look="obsidian", name="d", mode="strategy", seed=None):
    meta = {"title": f"Mesh {name}", "mode": mode, "look": look}
    if seed is not None:
        meta["seed"] = seed
    spec = {"meta": meta, "slides": [{"archetype": "title", "headline": "Every edge, *one network*"}] + slides +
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


def test_delaunay_triangulates():
    sq = [(0, 0), (1, 0), (1, 1), (0, 1), (0.5, 0.45)]
    e = delaunay(sq)
    assert len(e) == 8 and all((k, 4) in e for k in range(4))                 # a centre point joins every corner


def test_constellation_is_one_network_and_seeded_per_deck(tmp_path):
    hub = {"archetype": "hub_spoke", "variant": "constellation", "headline": "Every edge on *one backbone*",
           "hub": "Cato SASE Platform", "spokes": SPOKES}
    meshes = []
    for look, seed in (("obsidian", 1), ("daylight", 1), ("obsidian", 2)):
        res, warns, man, z = _build(tmp_path, [hub], look=look, name=f"mesh-{look}-{seed}", seed=seed)
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "constellation"
        assert {"Constellation Mesh", "Constellation Shimmer", "Constellation Points", "Hub", "Hub Label"} <= set(els)
        assert all(f"Spoke {i} Node" in els and f"Spoke {i} Label" in els for i in range(1, 6))
        assert any("Mesh Light" in n for n in els)                             # light runs the mesh to the hub
        xml = z.read("ppt/slides/slide2.xml").decode()
        start = xml.index('name="Constellation Mesh"')
        meshes.append(xml[start:start + 4000])
    assert meshes[0] != meshes[2]                                              # another deck, another sky


def test_signal_prefers_the_constellation(tmp_path):
    hub = {"archetype": "hub_spoke", "headline": "Every edge on *one backbone*", "spokes": SPOKES}
    res, warns, man, _ = _build(tmp_path, [hub], look="signal", name="signal")
    assert res["summary"]["fail"] == 0 and man["slides"][1]["variant"] == "constellation"


def test_cycle_lies_on_the_isometric_ground(tmp_path):
    cy = {"archetype": "cycle", "variant": "iso", "headline": "Every flow passes *the same five stages*",
          "lead": "Decrypt once, inspect once, enforce once.",
          "stages": [{"title": t} for t in ("Decrypt", "Classify", "Inspect", "Enforce", "Log")]}
    cy["stages"][2]["highlight"] = True
    for look in ("obsidian", "daylight", "relief"):
        res, warns, man, z = _build(tmp_path, [cy], look=look, name=f"iso-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "iso"
        sec = els["Stage 2 Sector"]
        assert abs(sec["h"] / sec["w"] - 0.577) < 0.25                         # flattened onto the ground
        assert els["Stage 3 Sector"]["y"] < els["Stage 3 Shadow"]["y"]           # the lit stage hovers over its shadow
        assert all(f"Stage {i} Ground" in els and f"Stage {i} Tick" in els for i in range(1, 6))
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert xml.count('<a:camera prst="isometricTopUp"/>') >= 5            # numerals (and the Ring) lie on the plane


def test_glass_layer_stack(tmp_path):
    ly = {"archetype": "layers", "variant": "glass", "headline": "Four layers, *one platform*",
          "layers": [{"title": "Management", "items": ["One console"]},
                     {"title": "Security engines", "items": ["SWG", "CASB", "DLP"], "highlight": True},
                     {"title": "Backbone", "items": ["PoPs on every continent"]},
                     {"title": "Edges", "items": ["Sites", "Users"]}]}
    for look in ("obsidian", "daylight"):
        res, warns, man, z = _build(tmp_path, [ly], look=look, name=f"glass-{look}", mode="technical")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "glass"
        assert all(f"Layer {i} Ground" in els and f"Layer {i} Plate" in els for i in range(1, 5))
        assert all(f"Layer {i} Shows Through" in els for i in range(1, 4)) and "Layer 4 Shows Through" not in els
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert xml.count('useBgFill="1"') == 4
        assert xml.index('name="Layer 4 Plate"') < xml.index('name="Layer 1 Plate"')   # the bottom pane lies beneath
    ly.pop("variant")
    res, warns, man, _ = _build(tmp_path, [ly], look="contour", name="glass-contour", mode="technical")
    assert res["summary"]["fail"] == 0 and man["slides"][1]["variant"] == "glass"


def test_converge_lock_flies_parts_in_and_locks_them(tmp_path):
    lock = {"archetype": "converge", "variant": "lock", "headline": "Four become *one*",
            "lead": "The teams that used to meet only in the incident review now work from the same platform.",
            "hub": {"title": "Cato SASE Platform", "text": "One policy across every edge"},
            "inputs": [{"title": "Networking", "text": "SD-WAN and the backbone"}, {"title": "Security", "text": "SSE"},
                       {"title": "Access", "text": "ZTNA for every user"}, {"title": "Operations", "text": "XDR"}]}
    halves = {"archetype": "converge", "variant": "lock", "headline": "Network and security, *one platform*",
              "inputs": [{"title": "Networking"}, {"title": "Security"}]}
    for look in ("obsidian", "daylight"):
        res, warns, man, z = _build(tmp_path, [lock, halves], look=look, name=f"lock-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        els = _els(man)
        assert man["slides"][1]["variant"] == "lock" and man["slides"][2]["variant"] == "lock"
        assert {"Part 1", "Part 4", "Seams", "Platform Rim", "Platform Badge", "Platform Name"} <= set(els)
        labels = [els[f"Part {i} Label"] for i in range(1, 5)]
        plate = (min(els[f"Part {i}"]["x"] for i in range(1, 5)), max(els[f"Part {i}"]["x"] + els[f"Part {i}"]["w"]
                                                                       for i in range(1, 5)))
        assert labels[1]["x"] >= plate[1] - 0.01 and labels[3]["x"] + labels[3]["w"] <= plate[0] + 0.01  # off the plate
        assert {"Part 1", "Part 2"} <= set(_els(man, 2)) and "Part 3" not in _els(man, 2)
        timing = z.read("ppt/slides/slide2.xml").decode()
        assert timing.count("ppt_x") >= 4                                      # every part travels in
    three = dict(halves, inputs=[{"title": "A"}, {"title": "B"}, {"title": "C"}])
    res, warns, man, _ = _build(tmp_path, [three], name="lock-three")
    assert man["slides"][1].get("variant") != "lock"                           # three parts: drawn as a bowtie
