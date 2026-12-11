"""1.24.0: an appendix is reference pages after the close - an index on its divider links every page, every page links
back, and the pacing checks leave it out (found rebuilding an 82-slide QBR whose 30 appendix tables raised 30
repetition warnings and a 'does not end on a closing'). Synthetic content only."""
import json

import yaml
from pptx import Presentation

from cps import build as B
from cps.compose import appendix


def _table(kicker, head):
    return {"archetype": "table", "kicker": kicker, "headline": head, "columns": ["Group", "POVs", "ACV $M"],
            "rows": [["West", "31", "5.2"], ["South", "22", "3.9"], ["Central", "18", "2.4"]], "density": "compact",
            "source": "Synthetic placeholder", "facts": ["F1"]}


def _spec(divider=None, trigger="auto"):
    pages = [_table("Appendix · Data coverage", "Every metric is *populated*"),
             _table("Appendix · Definitions", "KPI and date reference")]
    for met in ("Metrics 1–2", "Metric 6"):
        pages += [_table(f"Appendix · AMER · {met} · {k} of 2", f"AMER {met} detail") for k in (1, 2)]
    pages += [_table("Appendix · EMEA · Metric 6", "EMEA Metric 6 detail"),
              _table("Appendix · APJ · Metric 6", "APJ Metric 6 detail")]
    return {"meta": {"title": "Appendix test", "mode": "executive", "look": "obsidian", "trigger": trigger},
            "facts": [{"id": "F1", "assumption": True, "text": "synthetic regional figures"}],
            "slides": [{"archetype": "title", "headline": "Quarterly review, *synthetic*"},
                       {"archetype": "exec_summary", "headline": "Three regions, *one view*",
                        "points": [{"title": "AMER", "text": "Held volume"}, {"title": "EMEA", "text": "Grew"},
                                   {"title": "APJ", "text": "Led on count"}]},
                       {"archetype": "statement", "text": "Every region grew its pipeline this quarter"},
                       {"archetype": "cta", "headline": "Three asks for *next quarter*",
                        "steps": [{"title": "Agree definitions", "owner": "Field Ops", "when": "Week 1"},
                                  {"title": "Publish the deck", "owner": "SE leads", "when": "Week 6"}]},
                       {"archetype": "closing", "headline": "One review, *the same definitions*"},
                       divider or {"archetype": "section", "headline": "Appendix: definitions and *full detail*",
                                   "short": "Appendix", "lead": "Reporting basis and every regional table"},
                       *pages]}


def _build(tmp_path, spec, name="app"):
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    return res, (out / "qa-report.md").read_text(), man, Presentation(str(out / "presentation.pptx"))


def test_a_kicker_files_the_page():
    assert appendix.entry("Appendix · AMER · Metric 6 · 1 of 2", "x") == ("AMER", "Metric 6", (1, 2))
    assert appendix.entry("Appendix · Data coverage", "x") == ("", "Data coverage", None)
    assert appendix.entry("Anexo · EMEA · Métrica 6", "x") == ("EMEA", "Métrica 6", None)
    group, item, _ = appendix.entry(None, "Every group and sub-group table for the three regions, region by region")
    assert group == "" and item.endswith("…") and len(item) <= 40


def test_the_index_links_every_page_and_every_page_links_back(tmp_path):
    _, _, man, prs = _build(tmp_path, _spec())
    slides = list(prs.slides)
    div = next(s for s in man["slides"] if s.get("appendix") == "divider")
    pages = [s for s in man["slides"] if s.get("appendix") == "page"]
    assert div["index"] == 6 and len(pages) == 8
    # four groups, the two-page items merged: 2 + 2 + 1 + 1 entries
    entries = {sh.name: sh for sh in slides[div["index"] - 1].shapes if sh.name.startswith("Index Entry")}
    assert len(entries) == 6
    targets = sorted(slides.index(sh.click_action.target_slide) + 1 for sh in entries.values())
    assert targets == [7, 8, 9, 11, 13, 14]                     # each two-page item opens on its first page
    pages_txt = [sh.text_frame.text for sh in slides[div["index"] - 1].shapes if sh.name.startswith("Index Page")]
    assert "9–10" in pages_txt and "11–12" in pages_txt
    for s in pages:                                             # and every page back to the index
        back = next(sh for sh in slides[s["index"] - 1].shapes if sh.name == "Footer Appendix Link")
        assert slides.index(back.click_action.target_slide) + 1 == div["index"]
    close = next(sh for sh in slides[div["index"] - 1].shapes if sh.name == "Footer Close Link")
    assert slides.index(close.click_action.target_slide) + 1 == 5  # the index returns to the close


def test_the_pacing_checks_end_at_the_close(tmp_path):
    res, report, man, _ = _build(tmp_path, _spec())
    assert "deck.repetition" not in report and "narrative.closing" not in report
    assert "8 reference pages after slide 5, 6 entries on its index" in report
    pages = [s for s in man["slides"] if s.get("appendix") == "page"]
    assert all(s["transition"]["type"] in ("fade", "morph") for s in pages)
    assert not any(e["name"] == "!!Progress" for s in pages for e in s["elements"])   # past the end of the story
    assert res["summary"]["fail"] == 0, res["fails"]


def test_a_page_opened_from_the_index_is_whole(tmp_path):
    _, _, man, _ = _build(tmp_path, _spec(trigger="click"), "click")
    pages = [s for s in man["slides"] if s.get("appendix") == "page"]
    assert pages and not any(e["trigger"] == "click" for s in pages for e in s["effects"])


def test_appendix_false_keeps_a_chapter(tmp_path):
    div = {"archetype": "section", "headline": "Appendix: *what we left out*", "appendix": False}
    _, report, man, _ = _build(tmp_path, _spec(divider=div), "chapter")
    assert not any(s.get("appendix") for s in man["slides"])
    assert "deck.appendix" not in report


def test_a_story_slide_links_to_its_detail(tmp_path):
    spec = _spec()
    spec["slides"][1]["detail"] = "AMER · Metric 6"            # the exec summary names its appendix detail
    spec["slides"][2]["detail"] = "Metric 42"                  # a name no page carries
    _, report, _, prs = _build(tmp_path, spec, "detail")
    slides = list(prs.slides)
    link = next(sh for sh in slides[1].shapes if sh.name == "Footer Detail Link")
    assert slides.index(link.click_action.target_slide) + 1 == 11 and "11–12" in link.text_frame.text
    assert "detail 'Metric 42' matches no appendix page" in report     # the composer's warnings, in the report


def test_a_page_after_the_close_needs_no_divider(tmp_path):
    """1.25.0 (a PoV deck rebuild): one table of reference after the closing, its kicker 'Appendix · ...', and no
    divider: QA said the deck did not end on a closing. A run of such pages is an appendix with no index - each page
    links back to the close, and the story checks end at the close. A slide after the close that isn't marked as
    reference still counts as the story's end."""
    spec = _spec()
    spec["slides"] = spec["slides"][:5] + [_table("Appendix · Site design", "Addressing for the *three sites*")]
    res, report, man, prs = _build(tmp_path, spec, "loose")
    slides = list(prs.slides)
    assert man["slides"][5].get("appendix") == "page" and not any(s.get("appendix") == "divider" for s in man["slides"])
    back = next(sh for sh in slides[5].shapes if sh.name == "Footer Close Link")
    assert slides.index(back.click_action.target_slide) + 1 == 5
    assert "narrative.closing" not in report and "1 reference page after the close at slide 5" in report
    assert res["summary"]["fail"] == 0, res["fails"]
    spec["slides"][5] = _table("Site design", "Addressing for the *three sites*")      # not marked: the story's end
    _, report, man, _ = _build(tmp_path, spec, "unmarked")
    assert not any(s.get("appendix") for s in man["slides"]) and "narrative.closing" in report
