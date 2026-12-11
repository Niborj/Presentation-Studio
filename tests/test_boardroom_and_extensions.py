"""Boardroom look (calm living diagrams) and the engineering-diagram extensions - built and checked without PowerPoint."""
import json

import pytest
import yaml

from cps import build as B

SEQ = {"archetype": "sequence", "headline": "A request *in order*", "fragment": "Scenario",
       "participants": [{"id": "u", "title": "User"}, {"id": "g", "title": "Guard", "cato": True},
                        {"id": "e", "title": "Engine", "cato": True}, {"id": "m", "title": "Model"}],
       "messages": [{"from": "u", "to": "g", "text": "Send"}, {"from": "g", "to": "e", "text": "Analyze"},
                    {"from": "e", "to": "g", "text": "Verdict", "return": True}],
       "outcomes": [{"guard": "Allowed", "messages": [{"from": "g", "to": "m", "text": "Forward"},
                                                      {"loop": "Each chunk", "messages": [
                                                          {"from": "m", "to": "g", "text": "Chunk", "return": True},
                                                          {"from": "g", "to": "u", "text": "Relay", "return": True}]}]},
                    {"guard": "Anonymized", "messages": [{"from": "g", "to": "m", "text": "Forward masked"}]},
                    {"guard": "Blocked", "risk": True,
                     "messages": [{"from": "g", "to": "u", "text": "Block", "return": True, "risk": True}]}],
       "band": {"from": "g", "to": "e", "label": "Outpost", "text": "runs in the customer environment"}}
TOPO = {"archetype": "topology", "headline": "Inspection runs *in the cloud*",
        "zones": [{"id": "z", "title": "Cato Cloud", "tone": "cato", "x": 3.8, "y": 1.9, "w": 4.5, "h": 3.5}],
        "nodes": [{"id": "a", "title": "Source", "x": 0.9, "y": 3.0, "w": 1.6, "h": 0.5},
                  {"id": "b", "title": "Engine", "tone": "cato", "hero": True, "x": 5.0, "y": 2.8, "w": 2.0, "h": 1.2,
                   "text": ["Scans", "Classifies"]}],
        "links": [{"from": "a", "to": "b", "label": "Prompts\nonly", "step": 1}],
        "legend": [{"line": "cato", "label": "Lit path"}, {"line": "neutral", "label": "Quiet path"}],
        "panel": {"title": "How it works", "items": ["**Intake:** one source", "**Analysis:** one engine"]}}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("boardroom")
    spec = {"meta": {"title": "Boardroom", "mode": "technical", "look": "boardroom", "trigger": "click"},
            "slides": [
                {"archetype": "title", "headline": "Calm *by design*"},
                {"archetype": "team", "variant": "row", "headline": "The *team*", "people": [
                    {"name": "Ada Lovelace", "role": "Engineer", "email": "ada.lovelace.longname@catonetworks.com"},
                    {"name": "Alan Turing", "role": "Architect"}, {"name": "Grace Hopper", "role": "Admiral"},
                    {"name": "Edsger Dijkstra", "role": "Scientist"}, {"name": "Barbara Liskov", "role": "Professor"}],
                 "note": {"title": "Model", "text": "One team"}},
                {"archetype": "section", "headline": "Section", "number": False},
                TOPO, SEQ,
                {"archetype": "hub_spoke", "headline": "One *hub*", "spokes": [{"title": t} for t in ("A", "B", "C", "D")]},
                {"archetype": "exec_summary", "layout": "grid", "headline": "Four *steps*", "points": [
                    {"title": f"Step {k}", "text": "What happens at this step.", "quote": "An example of it.",
                     "tone": "risk" if k % 2 else None} for k in range(1, 5)]},
            ]}
    (d / "deck.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(d / "deck.yaml", d / "out", render=False)
    return res, json.loads((d / "out" / "presentation-source" / "manifest.json").read_text())


def _names(slide):
    return {e["name"] for e in slide["elements"]}


def test_builds_clean(built):
    res, _ = built
    assert res["summary"]["fail"] == 0, res["fails"]


def test_boardroom_is_calm(built):
    _, m = built
    hub = m["slides"][5]
    assert not any("Radar" in n or "Orbit" in n for n in _names(hub))          # no cyber devices
    for s in m["slides"]:
        assert not any(e["kind"] == "breathe" for e in s["effects"]), s["index"]  # halos glow, they do not breathe
    seq = m["slides"][4]
    assert not any("Lifeline" in n and "Light" in n for n in _names(seq))       # no light falling down the lifelines


def test_team_initials_and_email_wrap(built):
    _, m = built
    team = m["slides"][1]
    names = _names(team)
    assert "Person 1 Initials" in names and "Team Note" in names
    mail = next(e for e in team["elements"] if e["name"] == "Person 1 Email")
    assert mail["meta"]["paragraphs"] == 2                                       # broken before the @


def test_section_without_number(built):
    _, m = built
    assert "Section Number" not in _names(m["slides"][2])


def test_topology_panel_labels_legend(built):
    _, m = built
    names = _names(m["slides"][3])
    assert {"Panel", "Panel Items", "Link a-b Label", "Legend 1 Line", "Legend 2 Text", "Node b Body"} <= names


def test_sequence_band_loop_fragment(built):
    _, m = built
    s = m["slides"][4]
    names = _names(s)
    assert "Band" in names and "Legend Band Swatch" in names
    assert any(n.endswith("Loop 1.2 Frame") for n in names) and any(n.endswith("Fragment Tab") for n in names)
    chip = next(e for e in s["elements"] if e["name"].endswith("Branch 2 Guard Text"))
    assert chip["color"] == "FFC820"                                             # anonymized reads amber


def test_exec_summary_grid(built):
    _, m = built
    names = _names(m["slides"][6])
    assert {f"Point {k} Card" for k in range(1, 5)} <= names
    assert {f"Point {k} Quote" for k in range(1, 5)} <= names
