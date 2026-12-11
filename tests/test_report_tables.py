"""Compact report tables and chart data tables (QBR-style decks) - built and checked without PowerPoint."""
import json
import re
import zipfile

import pytest
import yaml
from lxml import etree

from cps import build as B

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"

ROWS = [{"cells": ["Region overall", "87", "15.64", "179.8"], "level": 0}]
for g in range(3):
    ROWS.append({"cells": [f"Group {g + 1}", "18", "2.45", "135.9"], "level": 1})
    ROWS += [{"cells": [f"Sub-group {g + 1}.{k + 1}", "4", "0.91", "n/a"], "level": 2} for k in range(4)]
TIMING = [["Overall", "44", "59.0", "42.5", "51.6", "17.5", "27", "34.1", "17", "79.4"]] + \
         [[f"Scope {i}", "6", "50.8", "48.0", "35.3", "22.5", "3", "15.0", "3", "55.7"] for i in range(13)]


@pytest.fixture(scope="module")
def deck(tmp_path_factory):
    d = tmp_path_factory.mktemp("report")
    spec = {"meta": {"title": "Report", "mode": "executive", "look": "obsidian"},
            "facts": [{"id": "F1", "assumption": True, "text": "test values"}],
            "slides": [
                {"archetype": "title", "headline": "Report *tables*"},
                {"archetype": "table", "kicker": "Appendix", "headline": "A hierarchy of sixteen rows",
                 "columns": ["Reporting scope", "POV opps", "ACV $M", "Avg ACV $K"], "rows": ROWS,
                 "note": "Distinct Opportunity IDs; aggregate rows are context.", "facts": ["F1"]},
                {"archetype": "table", "headline": "A compact table keeps its next step",
                 "columns": ["Scope", "POV opps", "ACV $M", "Avg ACV $K"], "rows": ROWS[:10],
                 "note": "Short note.", "ask": "Confirm owners and dates", "facts": ["F1"]},
                {"archetype": "table", "headline": "Ten columns stay on one line",
                 "columns": ["Scope", "Won\nn", "Length\navg", "Length\nmedian", "End to CW\navg", "End to CW\nmedian",
                             "< $100K\nn", "< $100K\navg", "> $100K\nn", "> $100K\navg"], "rows": TIMING, "facts": ["F1"]},
                {"archetype": "chart", "headline": "Monthly stocks with their *exact values*",
                 "chart": {"type": "stacked", "categories": ["Jan", "Feb", "Mar"], "labels": False, "data_table": True,
                           "series": [{"name": "Active", "values": [8, 10, 13], "color": "00FFCC"},
                                      {"name": "Other", "values": [150, 139, 150], "color": "464646"}]},
                 "insight": {"value": "13", "text": "Active in March"}, "chart_width": 8.6, "facts": ["F1"]},
            ]}
    (d / "deck.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    res = B.build(d / "deck.yaml", d / "out", render=False)
    return d / "out", res, json.loads((d / "out" / "presentation-source" / "manifest.json").read_text())


def _slide(out, n):
    return etree.fromstring(zipfile.ZipFile(out / "presentation.pptx").read(f"ppt/slides/slide{n}.xml"))


def test_builds_clean(deck):
    _, res, _ = deck
    assert res["summary"]["fail"] == 0, res["fails"]


def test_compact_table_keeps_every_row_above_the_source_line(deck):
    out, _, man = deck
    for n, n_rows in ((2, 17), (4, 15)):
        tbl = _slide(out, n).find(f".//{A}tbl")
        assert len(tbl.findall(f"{A}tr")) == n_rows
        el = next(e for e in man["slides"][n - 1]["elements"] if e["name"].lstrip("!") == "Table")
        assert el["y"] + el["h"] <= 6.45
        assert (el["meta"] or {}).get("size_pt", 0) >= 10.5


def test_hierarchy_indents_sub_groups_and_aligns_numbers(deck):
    out, _, _ = deck
    rows = _slide(out, 2).find(f".//{A}tbl").findall(f"{A}tr")
    first = [r.find(f"{A}tc/{A}tcPr") for r in rows]
    group, sub = int(first[2].get("marL")), int(first[3].get("marL"))
    assert sub > group                                    # sub-groups hang indented under their group
    num_algn = rows[1].findall(f"{A}tc")[1].find(f".//{A}pPr").get("algn")
    assert num_algn == "r"


def test_chart_data_table_is_native(deck):
    out, _, _ = deck
    z = zipfile.ZipFile(out / "presentation.pptx")
    charts = [n for n in z.namelist() if re.match(r"ppt/charts/chart\d+\.xml$", n)]
    xml = [etree.fromstring(z.read(n)) for n in charts]
    with_dt = [x for x in xml if x.find(f".//{C}dTable") is not None]
    assert with_dt, "no native data table"
    x = with_dt[0]
    assert x.find(f".//{C}legend") is None                # legend keys live in the data table
    cols = {e.get("val") for e in x.iter(f"{A}srgbClr")}
    assert "00FFCC" in cols and "464646" in cols          # per-series palette colours


def test_compact_table_ask_sits_above_the_source_line(deck):
    _, _, man = deck
    ask = next(e for e in man["slides"][2]["elements"] if e["name"].lstrip("!") == "Ask")
    assert ask["y"] + ask["h"] <= 6.5


def test_stacked_chart_builds_one_step_per_series(deck):
    out, _, _ = deck
    P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    steps = [g for g in _slide(out, 5).iter(f"{A}chart") if g.getparent().tag == f"{P}graphicEl"
             and g.get("bldStep") == "series"]
    assert sorted({int(g.get("seriesIdx")) for g in steps}) == [0, 1]   # two series, three categories
