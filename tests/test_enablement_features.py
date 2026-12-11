"""Enablement storytelling features (title objectives and attack path, chapters without dividers, cycle callout,
timeline span, flow column labels, risk nodes, table ask) - built and checked without PowerPoint."""
import json

import pytest
import yaml

from cps import build as B


@pytest.fixture(scope="module")
def deck(tmp_path_factory):
    d = tmp_path_factory.mktemp("enablement")
    spec = {"meta": {"title": "Enablement", "mode": "training", "look": "pulse", "theme": "dark", "trigger": "click"},
            "slides": [
                {"archetype": "title", "headline": "Outpacing the *attacker*", "subtitle": "A subtitle",
                 "points_label": "After this session", "points": ["One", "Two", "Three"],
                 "path": {"points": [[7.0, 6.35], [7.85, 5.62], [8.85, 5.9], [9.85, 4.95], [10.85, 4.0]], "stop": 3}},
                {"archetype": "cycle", "chapter": "First chapter", "headline": "A loop *with evidence*",
                 "lead": ["One line", "Another line"], "stages": [{"title": "Attempt"}, {"title": "Observe"}, {"title": "Modify"}, {"title": "Retry"}],
                 "callout": {"title": "Documented case · a long source name that has to wrap", "text": "What the case showed."}},
                {"archetype": "timeline", "chapter": "Second chapter", "headline": "A gap *between* two events",
                 "events": [{"date": "Detect", "title": "Alert"}, {"date": "Decide", "title": "Choose"},
                            {"date": "Protect", "title": "Control", "highlight": True}],
                 "span": {"from": 1, "to": 3, "label": "Activity can continue"}},
                {"archetype": "flow", "headline": "Evidence to *enforcement*",
                 "labels": ["Context", "Reasoning", "Enforcement"],
                 "sources": [{"title": "Traffic"}, {"title": "Signals"}], "destinations": [{"title": "Users"}, {"title": "Sites"}],
                 "core": {"title": "Engine", "items": ["A", "B"]}},
                {"archetype": "topology", "headline": "A *risk* step", "nodes": [
                    {"id": "a", "title": "Suspicious step", "tone": "risk", "x": 1.0, "y": 3.0, "w": 3.0, "h": 0.6},
                    {"id": "b", "title": "Control", "tone": "cato", "x": 6.0, "y": 3.0, "w": 3.0, "h": 0.6, "step": 1}],
                 "links": [{"from": "a", "to": "b", "step": 1}]},
                {"archetype": "table", "headline": "Objections and *questions*", "columns": ["Comment", "Direction"],
                 "rows": [["One", "Ask this"], ["Two", "Ask that"]], "highlight_column": 2,
                 "ask": "Next step: review one scenario with your SE"},
            ]}
    (d / "deck.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(d / "deck.yaml", d / "out", render=False)
    return res, json.loads((d / "out" / "presentation-source" / "manifest.json").read_text())


def _names(man, i):
    return {e["name"] for e in man["slides"][i]["elements"]}


def test_builds_clean(deck):
    res, _ = deck
    assert res["summary"]["fail"] == 0, res["fails"]
    assert not any("closing or call to action" in w for w in res.get("warns", [])), "a last slide with an ask is a CTA"


def test_title_objectives_and_attack_path(deck):
    _, man = deck
    n = _names(man, 0)
    assert {"Objectives Label", "Objective 1", "Objective 3", "Protection Point"} <= n
    assert sum(x.startswith("Attack Step") for x in n) == 3 and sum(x.startswith("Prevented Step") for x in n) == 1


def test_chapters_without_dividers_give_eyebrows(deck):
    _, man = deck
    assert any(x.endswith("Chapter 1") for x in _names(man, 1))
    assert any(x.endswith("Chapter 2") for x in _names(man, 2))


def test_callout_span_labels_risk_and_ask(deck):
    _, man = deck
    assert {"Callout", "Callout Title", "Callout Text"} <= _names(man, 1)
    assert {"Span Band", "Span Label"} <= _names(man, 2)
    assert {"Column 1 Label", "Column 3 Label"} <= _names(man, 3)
    risk = [e for e in man["slides"][4]["elements"] if e["name"] == "Node a"]
    assert risk and risk[0].get("meta", {}).get("material") == "risk"
    assert "Ask" in _names(man, 5)


def test_customer_logo_on_title_and_closing(tmp_path):
    from PIL import Image
    logo = tmp_path / "customer-logo.png"
    Image.new("RGBA", (500, 168), (15, 91, 98, 255)).save(logo)
    spec = {"meta": {"title": "Co-brand", "mode": "executive", "look": "obsidian"},
            "slides": [{"archetype": "title", "headline": "A *co-branded* opening", "logo": "customer-logo.png",
                        "logo_alt": "Customer Group logo"},
                       {"archetype": "closing", "headline": "Thank *you*", "logo": "customer-logo.png"}]}
    (tmp_path / "deck.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(tmp_path / "deck.yaml", tmp_path / "out", render=False)
    man = json.loads((tmp_path / "out" / "presentation-source" / "manifest.json").read_text())
    assert res["summary"]["fail"] == 0, res["fails"]
    for i in (0, 1):
        els = {e["name"]: e for e in man["slides"][i]["elements"]}
        assert {"Co-brand Divider", "Co-brand Plate", "Co-brand Logo"} <= set(els)
        plate, mark = els["Co-brand Plate"], els["Co-brand Logo"]
        assert plate["x"] <= mark["x"] and mark["x"] + mark["w"] <= plate["x"] + plate["w"] + 1e-6
        assert els["Co-brand Divider"]["x"] > 0.6 + 1.15 + 0.18      # outside the Cato logo's clear space
