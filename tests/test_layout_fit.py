"""Layout that PowerPoint used to set differently from the composer (Zscaler deck, 2026-10-22): flow core pills
whose items wrapped inside one-line pills, presentation tables whose rows PowerPoint grew into the source line,
and timeline span legs that cut through the year and title labels. Built and checked without PowerPoint."""
import json

import pytest
import yaml
from pptx import Presentation

from cps import build as B
from cps.compose import textfit
from cps.validate import visual as vvisual

ITEMS = ["Identity and device posture", "Least-privilege access", "IPS and anti-malware", "DLP and CASB", "AI controls"]
TABLE5 = {"archetype": "table", "headline": "Cato replaces web security and *removes the seams* around it",
          "columns": ["", "Incumbent", "Cato SASE Platform"], "highlight_column": 3, "widths": [1.9, 5.1, 5.13],
          "rows": [
              ["Scope", "Internet and SaaS security; private access, branch and data protection are separate services or SKUs",
               "Web security plus SD-WAN, firewall, threat prevention, CASB/DLP, ZTNA and AI controls on one platform"],
              ["Traffic context", "Policy centred on internet- and SaaS-bound traffic",
               "Policy uses user, device, app, site, network and data context"],
              ["Operations", "Separate products keep distinct policy domains", "One policy engine and one telemetry model"],
              ["Network", "Public internet and service-edge peering; no owned private backbone",
               "A purpose-built global private backbone"],
              ["Coverage", "Branch and WAN traffic depends on Branch Connector, Zero Trust Branch or third-party SD-WAN",
               "Branch, WAN, internet, cloud and remote users under the same inspection"]],
          "source": "Vendor briefs"}
TABLE7 = {"archetype": "table", "headline": "Even against a full AI portfolio, Cato *covers more, more simply*",
          "columns": ["", "Incumbent with AI products", "Cato AI Security"], "highlight_column": 3, "widths": [2.0, 5.05, 5.08],
          "rows": [
              ["Apps you build", "AI Guard as a proxy, API call or gateway plugin; every route needs an app change",
               "Inline Guards in front of major model providers and custom endpoints, no code change"],
              ["Self-hosted models", "Only through the API route", "Inline through a custom endpoint"],
              ["Detection", "A fixed set of detectors", "AI-native detectors plus custom categories in plain language"],
              ["Interactions", "Prompt and response content", "Input, output, tools and MCP interactions"],
              ["Coding agents", "Integrations installed per developer, each with its own key",
               "Claude Code, Cursor, Codex, GitHub Copilot and others, enforced at every tool call"],
              ["Agent posture", "Discovery and pre-release checks; no scanning of agent skills or MCP servers",
               "Local agents plus managed agents in Bedrock, Foundry, Copilot Studio and ChatGPT"],
              ["Deployment", "Cloud; hybrid on-premises limited to AI Guard", "The same engine in Cato's cloud or yours"]],
          "source": "Vendor briefs"}


@pytest.fixture(scope="module")
def deck(tmp_path_factory):
    d = tmp_path_factory.mktemp("layout_fit")
    spec = {"meta": {"title": "Layout fit", "mode": "pitch", "look": "aurora"}, "slides": [
        TABLE5,
        {"archetype": "flow", "variant": "classic", "headline": "Every user type takes the *same inspected path* to private apps",
         "labels": ["Every user type", "One single-pass engine", "Every application"],
         "sources": [{"title": "Employees"}, {"title": "Contractors and partners"}, {"title": "BYOD and unmanaged"},
                     {"title": "Branch sites"}],
         "core": {"title": "Cato PoP · SPACE", "items": ITEMS},
         "destinations": [{"title": "Data-centre apps"}, {"title": "Cloud workloads"}, {"title": "SaaS and internet"}]},
        {"archetype": "timeline", "headline": "The incumbent grew by *acquisition* every year",
         "events": [{"date": "2021", "title": "Trustdome and Smokescreen"}, {"date": "2022", "title": "ShiftRight"},
                    {"date": "2023", "title": "Canonic"}, {"date": "2024", "title": "Avalor and Airgap"},
                    {"date": "2025", "title": "Red Canary and SPLX"},
                    {"date": "2026", "title": "SquareX and Symmetry", "highlight": True}],
         "span": {"from": 5, "to": 6, "label": "Four in ten months", "tone": "risk"}},
        TABLE7,
    ]}
    (d / "deck.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(d / "deck.yaml", d / "out", render=False)
    man = json.loads((d / "out" / "presentation-source" / "manifest.json").read_text())
    return res, man, Presentation(str(d / "out" / "presentation.pptx"))


def _els(man, i):
    return {e["name"]: e for e in man["slides"][i]["elements"]}


def test_builds_clean(deck):
    res, _, _ = deck
    assert res["summary"]["fail"] == 0, res["fails"]


def test_flow_core_pills_hold_their_text(deck):
    _, man, _ = deck
    els = _els(man, 1)
    core = els["Core Panel"]
    pills = [els[f"Core Item {j}"] for j in range(1, len(ITEMS) + 1)]
    assert len({p["size_pt"] for p in pills}) == 1 and pills[0]["size_pt"] >= 10.5   # one size for every pill
    for p in pills:
        # measured here, not taken from the composer: the wrapped text inside the pill's 0.1in / 0.05in insets
        lines = textfit.wrap(p["text"], "body_medium", p["size_pt"], (p["w"] - 0.2) * 72 - 1)
        assert textfit.text_height_pt(len(lines), "body_medium", p["size_pt"]) / 72 + 0.1 <= p["h"] + 1e-6, p["name"]
        assert p["y"] + p["h"] <= core["y"] + core["h"] - 0.1, p["name"]               # inside the core panel
    ring, title = els["!!Ring Hero"], els["Core Title"]
    assert ring["y"] + ring["h"] <= title["y"] and title["y"] + title["h"] <= pills[0]["y"]


def test_flow_core_that_cannot_fit_fails_qa(tmp_path):
    long = ["An inspection capability with a name far too long for any pill"] * 6
    spec = {"meta": {"title": "t", "mode": "pitch"}, "slides": [
        {"archetype": "flow", "variant": "classic", "headline": "A *crowded* core", "labels": ["In", "Core", "Out"],
         "sources": [{"title": "Users"}], "destinations": [{"title": "Apps"}], "core": {"title": "Core", "items": long}}]}
    (tmp_path / "s.yaml").write_text(yaml.safe_dump(spec))
    res = B.build(tmp_path / "s.yaml", tmp_path / "out", render=False)
    assert any("Core Item" in f and "does not fit its shape" in f for f in res["fails"]), res["fails"]


def _row_needs(tbl, r):
    """What PowerPoint needs for row r: each cell's wrapped lines x 1.2 x size, plus its top and bottom margins."""
    need = 0.0
    for k, col in enumerate(tbl.columns):
        cell = tbl.cell(r, k)
        run = next((ru for p in cell.text_frame.paragraphs for ru in p.runs), None)
        if run is None:
            continue
        pt, role = run.font.size.pt, "body_semibold" if "SemiBold" in run.font.name else "body"
        inner = (col.width - cell.margin_left - cell.margin_right) / 914400 * 72 - 1
        lines = len(textfit.wrap(cell.text, role, pt, inner))
        need = max(need, textfit.text_height_pt(lines, role, pt) / 72 + (cell.margin_top + cell.margin_bottom) / 914400)
    return need


@pytest.mark.parametrize("slide", [0, 3])
def test_table_rows_are_measured_and_end_above_the_source(deck, slide):
    _, man, prs = deck
    els = _els(man, slide)
    table, source = els["Table"], els["Source"]
    assert table["y"] + table["h"] <= source["y"] - 0.05                  # the composed table clears the source line
    tbl = next(sh for sh in prs.slides[slide].shapes if sh.has_table).table
    heights = [r.height / 914400 for r in tbl.rows]
    assert abs(sum(heights) - table["h"]) < 0.01                           # the manifest carries the real height
    for r, h in enumerate(heights):
        assert h + 0.005 >= _row_needs(tbl, r), f"row {r} would grow in PowerPoint"


def test_long_tables_shrink_or_go_compact_before_overflowing(deck):
    _, man, _ = deck
    five, seven = _els(man, 0)["Table"], _els(man, 3)["Table"]
    assert 13 <= five["meta"]["size_pt"] < 16                              # sentences wrap to three lines at 16pt
    assert seven["meta"]["size_pt"] <= 14


def test_table_too_long_for_13pt_goes_compact_with_its_column_widths(tmp_path):
    them = "Through a separate connector and a separate policy domain that has to be configured for each application"
    us = "Inline in the same single-pass engine that inspects internet traffic, with the same policy and the same logs"
    spec = {"meta": {"title": "t", "mode": "pitch"}, "slides": [
        {"archetype": "table", "headline": "Seven long rows *fall back* to the compact table", "source": "Vendor briefs",
         "columns": ["Question", "Incumbent", "Cato"], "rows": [[f"Question {k}", them, us] for k in "ABCDEFG"]}]}
    (tmp_path / "s.yaml").write_text(yaml.safe_dump(spec))
    res = B.build(tmp_path / "s.yaml", tmp_path / "out", render=False)
    assert res["summary"]["fail"] == 0, res["fails"]
    assert "set as a compact table" in (tmp_path / "out" / "qa-report.md").read_text()
    man = json.loads((tmp_path / "out" / "presentation-source" / "manifest.json").read_text())
    els = _els(man, 0)
    assert els["Table"]["y"] + els["Table"]["h"] <= els["Source"]["y"]
    tbl = next(sh for sh in Presentation(str(tmp_path / "out" / "presentation.pptx")).slides[0].shapes if sh.has_table).table
    widths = [c.width for c in tbl.columns]
    assert max(widths) - min(widths) < 9144                                   # equal thirds, no squeezed column


def test_timeline_span_legs_never_cross_labels(deck):
    _, man, _ = deck
    els = _els(man, 2)
    # event 5 stands above the axis (alternating layout): no leg through its year; event 6 is below: dashed leg
    assert "Span End 1" not in els and "Span End 2" in els
    leg = els["Span End 2"]["meta"]
    words = [e for e in els.values() if e["role"] in ("text", "title") and e.get("text")]
    assert not any(vvisual._crosses((leg["x1"], leg["y1"], leg["x2"], leg["y2"]), vvisual._ink_box(t)) for t in words)


def _slide(elements, archetype="flow"):
    return {"slide_count": 1, "slides": [{"index": 1, "archetype": archetype, "surface": "dark", "elements": elements}]}


def test_qa_fails_a_line_through_text_and_an_overflowing_pill():
    date = {"id": 2, "name": "Event 5 Date", "role": "text", "x": 8.0, "y": 2.25, "w": 2.6, "h": 0.5, "text": "2025",
            "size_pt": 24, "color": "00FFCC", "font_role": "headline", "text_h": 0.43,
            "meta": {"anchor": "b", "align": "ctr", "text_w": 0.83}}
    leg = {"id": 3, "name": "Span End 1", "role": "diagram", "x": 9.3, "y": 2.14, "w": 0.001, "h": 1.8, "overlap_ok": True,
           "meta": {"x1": 9.3, "y1": 2.14, "x2": 9.3, "y2": 3.94}}
    clear = {**leg, "id": 4, "name": "Span End 2", "x": 10.2, "meta": {"x1": 10.2, "y1": 2.14, "x2": 10.2, "y2": 3.94}}
    pill = {"id": 5, "name": "Core Item 1", "role": "panel", "x": 4.6, "y": 5.2, "w": 1.99, "h": 0.19, "fill": "128461",
            "text": "Identity and device posture", "size_pt": 13, "color": "FFFFFF", "font_role": "body_medium",
            "text_h": 0.43, "meta": {"prst": "roundRect"}}
    checks = vvisual.check_slides(_slide([date, leg, clear, pill]), "pitch")
    lines = [c.message for c in checks if c.id == "layout.line_through_text"]
    assert lines == ["'Span End 1' cuts through 'Event 5 Date'"]          # the leg beside the year is clear
    assert any(c.id == "text.overflow" and "Core Item 1" in c.message for c in checks)


def test_readback_layout_catches_what_powerpoint_grew():
    table = {"id": 2, "name": "Table", "role": "table", "x": 0.6, "y": 2.3, "w": 12.13, "h": 4.08, "container": 9, "meta": {}}
    panel = {"id": 9, "name": "Table Panel", "role": "panel", "x": 0.42, "y": 2.16, "w": 12.49, "h": 4.36, "meta": {}}
    source = {"id": 3, "name": "Source", "role": "text", "x": 0.6, "y": 6.56, "w": 9.5, "h": 0.22, "text": "Vendor briefs",
              "size_pt": 9, "text_h": 0.16, "meta": {}}
    pill = {"id": 4, "name": "Core Item 1", "role": "panel", "x": 4.6, "y": 5.2, "w": 1.99, "h": 0.19,
            "text": "Identity and device posture", "size_pt": 13, "meta": {}}
    man = _slide([panel, table, source, pill], "table")
    grown = [{"shapes": [{"name": "Table", "left": 43.2, "top": 165.6, "w": 873.6, "h": 328.3},
                         {"name": "Source", "left": 43.2, "top": 472.3, "w": 684, "h": 15.8, "text_h": 11.5},
                         {"name": "Core Item 1", "left": 331.2, "top": 374.4, "w": 143.3, "h": 13.8, "text_h": 31.2}]}]
    checks = vvisual.check_readback_layout(man, grown)
    assert {c.id for c in checks} == {"render.table_overflow", "render.text_overflow"}
    assert "runs into 'Source'" in next(c.message for c in checks if c.id == "render.table_overflow")
    as_composed = [{"shapes": [{"name": "Table", "left": 43.2, "top": 165.6, "w": 873.6, "h": 293.8},
                               {"name": "Core Item 1", "left": 331.2, "top": 374.4, "w": 143.3, "h": 30.0, "text_h": 15.6}]}]
    assert [c.status for c in vvisual.check_readback_layout(man, as_composed)] == ["pass"]
