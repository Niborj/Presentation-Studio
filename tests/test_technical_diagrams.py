"""Native technical diagrams (topology, sequence) - built and checked without PowerPoint."""
import json
import re
import zipfile

import pytest
import yaml

from cps import build as B

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"

ZONES_A = [{"id": "cloud", "title": "Cato Cloud", "tone": "cato", "x": 5.0, "y": 1.6, "w": 7.7, "h": 3.2},
           {"id": "cust", "title": "Customer cloud", "x": 5.0, "y": 5.0, "w": 7.7, "h": 1.4}]
ZONES_B = [{"id": "cloud", "title": "Cato Cloud", "tone": "cato", "x": 5.0, "y": 1.6, "w": 7.7, "h": 1.2},
           {"id": "cust", "title": "Customer cloud", "x": 5.0, "y": 3.0, "w": 7.7, "h": 3.4}]
NODES = [{"id": "src", "title": "Source", "x": 0.9, "y": 3.5, "w": 2.0, "h": 0.6},
         {"id": "eng", "title": "Engine", "tone": "cato", "gpu": True, "x": 8.0, "y": 3.2, "w": 2.6, "h": 1.5}]


@pytest.fixture(scope="module")
def deck(tmp_path_factory):
    d = tmp_path_factory.mktemp("technical")
    spec = {"meta": {"title": "Technical", "mode": "technical", "look": "signal", "trigger": "click"},
            "slides": [
                {"archetype": "title", "headline": "Diagrams *test*"},
                {"archetype": "topology", "headline": "Boundary *before*", "zones": ZONES_A, "nodes": NODES,
                 "links": [{"from": "src", "to": "eng", "step": 1},
                           {"id": "elbow", "path": [[1.9, 3.5], [1.9, 2.2], [5.0, 2.2]], "step": 2}]},
                {"archetype": "topology", "headline": "Boundary *after*", "zones": ZONES_B,
                 "nodes": NODES + [{"id": "new", "title": "New part", "tone": "cato", "x": 5.4, "y": 5.4, "w": 1.6, "h": 0.6}],
                 "links": [{"from": "src", "to": "eng"}, {"id": "elbow", "path": [[1.9, 3.5], [1.9, 2.2], [5.0, 2.2]]}],
                 "annotations": [{"id": "n", "text": "What travels", "x": 9.0, "y": 5.4, "w": 2.4, "to": [[9.3, 4.7]], "step": 1}]},
                {"archetype": "sequence", "headline": "A request *in order*",
                 "participants": [{"id": "a", "title": "User"}, {"id": "b", "title": "Proxy", "cato": True},
                                  {"id": "c", "title": "Engine", "cato": True}, {"id": "d", "title": "Model"},
                                  {"id": "e", "title": "App"}, {"id": "f", "title": "Store"}],
                 "messages": [{"from": "a", "to": "b", "text": "Send"}, {"note": "Decrypt", "at": "b"},
                              {"from": "b", "to": "c", "text": "Analyze"}, {"from": "c", "to": "b", "text": "Verdict", "return": True}],
                 "outcomes": [{"guard": "allowed", "messages": [{"from": "b", "to": "f", "text": "Forward anonymized request"}]},
                              {"guard": "blocked", "risk": True,
                               "messages": [{"from": "b", "to": "a", "text": "Block", "return": True, "risk": True}]}]},
            ]}
    (d / "deck.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(d / "deck.yaml", d / "out", render=False)
    return d / "out", res, json.loads((d / "out" / "presentation-source" / "manifest.json").read_text())


def test_builds_clean_and_shaded(deck):
    out, res, _ = deck
    assert res["summary"]["fail"] == 0, res["fails"]
    z = zipfile.ZipFile(out / "presentation.pptx")
    from lxml import etree
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    for n in z.namelist():
        if re.match(r"ppt/slides/slide\d+\.xml$", n):
            for sp in etree.fromstring(z.read(n)).iter(f"{P}sp"):
                sppr = sp.find(f"{P}spPr")
                geo = sp.find(f".//{A}prstGeom")
                if geo is not None and geo.get("prst") in ("donut", "blockArc"):
                    continue                                    # rings and ring marks are flat (2.1, Brand Hub)
                assert sppr is None or sppr.find(f"{A}solidFill") is None, sp.find(f".//{P}cNvPr").get("name")


def test_two_topologies_morph_and_only_new_parts_build(deck):
    _, _, m = deck
    b = m["slides"][2]
    assert b["transition"]["type"] == "morph"
    assert {"!!Node src", "!!Node eng", "!!Zone cust", "!!Link elbow"} <= set(b["morph_objects"])
    animated = {e["shape"] for e in b["effects"]}
    assert not animated & {"!!Node src", "!!Node eng", "!!Zone cust"}       # carried parts arrive by Morph
    assert "Node new" in animated and "Note n" in animated
    assert any(e["shape"] == "Note n" and e["trigger"] == "click" for e in b["effects"])
    a = m["slides"][1]
    clicks = [e for e in a["effects"] if e["trigger"] == "click"]
    assert [e["shape"] for e in clicks] == ["!!Link src-eng", "!!Link elbow"]     # one click per step


def test_sequence_beats_and_lifeline_breaks(deck):
    _, _, m = deck
    s = m["slides"][3]
    clicks = [e["shape"] for e in s["effects"] if e["trigger"] == "click"]
    assert clicks[0].endswith("Msg 1") and len(clicks) == 3                   # the path, then one click per outcome
    names = {e["name"] for e in s["elements"]}
    # the long label on a long arrow runs on past the next lifeline, which breaks around it
    assert "Lifeline c 2" in names and "Lifeline a" in names
    msg = next(e for e in s["elements"] if e["name"].endswith("Msg 1.1"))
    assert msg["meta"]["direction"] == "left"
