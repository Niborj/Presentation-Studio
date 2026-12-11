"""1.26: every deck is dealt its own hand - layouts from every form that fits, and a DNA of style choices - steering
away from what the last decks used. A rebuild plays the same hand; decks built before 1.26 keep the classic chooser.
And nothing is ever laid over a slide as grain."""
import json
import zipfile
from pathlib import Path

import pytest
import yaml

from cps import build as B, variety
from cps.compose import looks
from cps.compose.archetypes import base
from cps.compose.archetypes.base import DNA, EXPLICIT, VARIANTS, Ctx

SKILL = Path(__file__).resolve().parents[1]

SLIDES = [
    {"archetype": "title", "headline": "A plan the network team *can run*"},
    {"archetype": "section", "headline": "Where things stand"},
    {"archetype": "statement", "text": "Policy follows the user"},
    {"archetype": "pillars", "headline": "Three things change", "pillars": [{"title": "Sites", "text": "Online in a day"},
                                                                          {"title": "Users", "text": "One client"},
                                                                          {"title": "Apps", "text": "One rule base"}]},
    {"archetype": "process", "headline": "How a site goes live", "steps": [{"title": "Ship"}, {"title": "Plug in"},
                                                                          {"title": "Apply policy"}]},
    {"archetype": "cycle", "headline": "The loop that keeps it current", "stages": [{"title": "See"}, {"title": "Decide"},
                                                                                  {"title": "Act"}]},
    {"archetype": "section", "headline": "What happens next"},
    {"archetype": "hub_spoke", "headline": "One platform, five edges", "hub": "Cato SASE Platform",
     "spokes": [{"title": "Sites"}, {"title": "Users"}, {"title": "Clouds"}, {"title": "Apps"}, {"title": "Partners"}]},
    {"archetype": "timeline", "headline": "The first quarter", "events": [{"date": "Jan", "title": "Pilot"},
                                                                         {"date": "Feb", "title": "Rollout"},
                                                                         {"date": "Mar", "title": "Review"}]},
    {"archetype": "table", "headline": "Who does what", "columns": ["Site", "Owner", "Week"],
     "rows": [["Rotterdam", "Network team", "Two"], ["Lyon", "Regional IT", "Four"], ["Austin", "Network team", "Six"]]},
    {"archetype": "cta", "headline": "Start with two sites", "steps": [{"title": "Pick the sites"}, {"title": "Run the pilot"}]},
    {"archetype": "closing", "headline": "Thank you"},
]


def _spec(title, look="obsidian", **meta):
    return {"meta": {"title": title, "mode": "pitch", "look": look, **meta}, "slides": SLIDES}


def _build(tmp_path, name, spec, history=None, **kw):
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    res = B.build(p, tmp_path / name, render=False, history=history, **kw)
    return res, json.loads((tmp_path / name / "presentation-source" / "manifest.json").read_text())


def _forms(man):
    return [(s["archetype"].split(":")[0], s.get("variant")) for s in man["slides"]]


def test_a_rebuild_plays_the_same_hand_and_a_reshuffle_deals_another(tmp_path):
    hist = tmp_path / "history.jsonl"
    _, first = _build(tmp_path, "deck", _spec("Hand one"), hist)
    _, again = _build(tmp_path, "deck", _spec("Hand one"), hist)
    assert _forms(first) == _forms(again) and first["variety"]["dna"] == again["variety"]["dna"]
    assert first["variety"]["seed"] == again["variety"]["seed"] and not first["variety"]["classic"]
    _, other = _build(tmp_path, "deck", _spec("Hand one"), hist, reshuffle=True)
    assert other["variety"]["seed"] != first["variety"]["seed"]
    # the history record carries the deal too: a rebuild into a fresh folder still finds it
    _, moved = _build(tmp_path, "deck", _spec("Hand one"), hist)
    assert moved["variety"]["seed"] == other["variety"]["seed"]


def test_the_next_deck_steers_away_from_what_the_last_one_used(tmp_path):
    hist = tmp_path / "history.jsonl"
    _, a = _build(tmp_path, "a", _spec("Deck A"), hist)
    _, b = _build(tmp_path, "b", _spec("Deck B"), hist)
    _, c = _build(tmp_path, "c", _spec("Deck C"), hist)
    assert b["variety"]["avoid"] and c["variety"]["avoid"]
    recs = {r["title"]: r for r in variety.load(hist)}
    # same running order, same look: still a different hand each time
    for x, y in (("Deck B", "Deck A"), ("Deck C", "Deck B"), ("Deck C", "Deck A")):
        share, shared = variety.reuse(recs[x], recs[y])
        assert share <= 0.35, (x, y, share, shared)
    assert len({json.dumps(m["variety"]["dna"], sort_keys=True) for m in (a, b, c)}) == 3


def test_a_deck_built_before_the_deal_keeps_the_classic_chooser(tmp_path):
    src = tmp_path / "old" / "presentation-source"
    src.mkdir(parents=True)
    (src / "manifest.json").write_text(json.dumps({"meta": {"title": "Old deck"}, "slides": []}))    # no variety block
    _, man = _build(tmp_path, "old", _spec("Old deck"))
    assert man["variety"]["classic"]
    assert man["variety"]["dna"] == {k: v[0] for k, v in DNA.items()}             # drawn as every deck was before
    assert all(v is None or v not in EXPLICIT.get(a, ()) or a == "section" for a, v in _forms(man))
    _, asked = _build(tmp_path, "asked", _spec("Asked", variety="classic"))
    assert asked["variety"]["classic"]
    _, fresh = _build(tmp_path, "old", _spec("Old deck", variety="fresh"))
    assert not fresh["variety"]["classic"]


def test_the_deal_reaches_the_forms_that_used_to_wait_to_be_asked_for():
    class Deck:
        look = None
    seen = {a: set() for a in EXPLICIT}
    for seed in range(40):
        ctx = Ctx(deck=Deck(), seed=seed)
        for a in EXPLICIT:
            for _ in range(3):
                seen[a].add(ctx.variant(a, {}))
    for a, extra in EXPLICIT.items():
        unfenced = [v for v in extra if (a, v) not in base.FITS               # no content rule: an empty spec fits
                    and f"{a}:{v}" not in base.ASKED]                          # and not one drawn only on request
        assert set(unfenced) <= seen[a], (a, set(unfenced) - seen[a])


def test_a_form_never_repeats_back_to_back_and_chapters_keep_one_style():
    class Deck:
        look = None
    for seed in range(20):
        ctx = Ctx(deck=Deck(), seed=seed)
        run = [ctx.variant("cycle", {"stages": [1, 2, 3]}) for _ in range(6)]
        assert all(x != y for x, y in zip(run, run[1:])), run
        assert len({ctx.variant("section", {}) for _ in range(4)}) == 1


def test_what_the_last_decks_used_goes_to_the_back_of_the_queue():
    class Deck:
        look = None
    opts = VARIANTS["cycle"] + EXPLICIT["cycle"]
    spec = {"stages": [1, 2, 3]}
    for seed in range(10):
        free = Ctx(deck=Deck(), seed=seed).variant("cycle", spec)
        steered = Ctx(deck=Deck(), seed=seed, avoid={f"cycle:{free}": 1.0}).variant("cycle", spec)
        assert steered != free and steered in opts


def test_dna_is_dealt_per_deck_and_can_be_fixed(tmp_path):
    _, man = _build(tmp_path, "fixed", _spec("Fixed", dna={"corners": "crisp", "frame": "bar", "progress": "segments",
                                                           "title": "b"}))
    dna = man["variety"]["dna"]
    assert (dna["corners"], dna["frame"], dna["progress"], dna["title"]) == ("crisp", "bar", "segments", "b")
    names = {e["name"].lstrip("!") for s in man["slides"] for e in s["elements"]}
    assert "Headline Bar" in names and any(n.startswith("Progress Rail") for n in names)
    _, top = _build(tmp_path, "top", _spec("Top", dna={"progress": "top", "frame": "rule"}))
    bars = [e for s in top["slides"] for e in s["elements"] if e["name"] == "!!Progress"]
    assert bars and all(e["y"] == 0 for e in bars)
    assert any(e["name"] == "Kicker Rule" for s in top["slides"] for e in s["elements"]) or \
        not any(e["name"].lstrip("!").startswith(("Kicker", "Chapter")) for s in top["slides"] for e in s["elements"])
    # Brief carries its own tab over every headline: no second frame mark is dealt
    _, brief = _build(tmp_path, "brief", _spec("Brief deck", look="brief"))
    assert brief["variety"]["dna"]["frame"] == "plain"
    _, bad = _build(tmp_path, "bad", _spec("Bad", dna={"corners": "wavy"}))
    assert bad["variety"]["dna"]["corners"] in DNA["corners"]
    assert "meta.dna.corners" in (tmp_path / "bad" / "qa-report.md").read_text()


def test_a_deck_is_dealt_one_manner_for_its_charts(tmp_path):
    bars = {"type": "column", "categories": ["North", "South", "East"], "series": [{"name": "Sites", "values": [42, 31, 18]}]}
    slides = [SLIDES[0],
              {"archetype": "chart", "variant": "classic", "headline": "Most sites sit in *two regions*", "chart": bars, "source": "Sample"},
              {"archetype": "statement", "text": "One policy reaches all of them"},
              {"archetype": "chart", "variant": "classic", "headline": "The asked-for style is kept", "chart": {**bars, "style": "solid"}, "source": "Sample"},
              {"archetype": "chart", "variant": "classic", "headline": "A line stays a line", "source": "Sample",
               "chart": {"type": "line", "categories": ["Q1", "Q2", "Q3"], "series": [{"name": "Sites", "values": [12, 40, 91]}]}},
              SLIDES[-1]]
    for manner in ("fade", "lollipop"):
        spec = {"meta": {"title": f"Charts {manner}", "mode": "pitch", "look": "obsidian", "dna": {"chart": manner}},
                "slides": slides}
        res, man = _build(tmp_path, manner, spec)
        assert res["summary"]["fail"] == 0
        styles = [e["meta"]["style"] for s_ in man["slides"] for e in s_["elements"] if e["name"] == "Chart"]
        assert styles == [manner, "solid", "solid"], styles
        assert man["variety"]["dna"]["chart"] == manner
    # the chart manner only counts toward reuse in a deck that has a chart
    with_, without = {"archetypes": ["chart"], "dna": {"chart": "fade"}, "forms": []}, {"archetypes": ["pillars"], "dna": {"chart": "fade"}, "forms": []}
    assert "dna.chart:fade" in variety.reuse(with_, with_)[1] and "dna.chart:fade" not in variety.reuse(without, with_)[1]


def test_corner_style_scales_every_panel():
    from cps.compose.archetypes.base import CORNERS
    radii = {}
    for corners in DNA["corners"]:
        deck, _, _ = B.compose(_spec("Corners", dna={"corners": corners}))
        radii[corners] = deck.slides[3].canvas.radius()
    assert radii["crisp"] < radii["soft"] < radii["round"]
    assert radii["crisp"] == pytest.approx(radii["soft"] * CORNERS["crisp"])


# ------------------------------------------------------------------ no grain, ever
def test_no_look_lays_grain_over_a_slide(tmp_path):
    assert not hasattr(looks.LOOKS["obsidian"], "grain")
    assert not (SKILL / "assets" / "plates" / "grain.jpg").exists()
    code = "".join(p.read_text() for p in (SKILL / "scripts" / "cps" / "compose").rglob("*.py"))
    assert "grain.jpg" not in code


@pytest.mark.parametrize("look", list(looks.LOOKS))
def test_no_deck_carries_a_noise_layer(tmp_path, look):
    """Every picture in a built deck is a named plate or the user's media; none is a full-slide noise texture."""
    _build(tmp_path, look, _spec(f"Clean {look}", look=look))
    with zipfile.ZipFile(tmp_path / look / "presentation.pptx") as z:
        xml = "".join(z.read(n).decode("utf8", "ignore") for n in z.namelist()
                      if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
    assert "grain" not in xml.lower() and "noise" not in xml.lower()


def test_a_rebuild_keeps_its_hand_when_the_studio_has_gained_layouts(tmp_path, monkeypatch):
    """The deck is dealt while some layouts do not exist yet; they arrive (an update to the studio); the rebuild
    still shows the slides as they were made, and the style choices with them."""
    later = {f"{a}:{v}" for a in ("pillars", "process", "cycle", "timeline", "statement", "hub_spoke", "cta")
             for v in (VARIANTS[a] + EXPLICIT.get(a, ()))[1:2]}
    hist = tmp_path / "history.jsonl"
    monkeypatch.setattr(base, "ASKED", base.ASKED | later)
    _, first = _build(tmp_path, "deck", _spec("Kept hand"), hist)
    assert not later & set(first["variety"]["forms"])
    monkeypatch.setattr(base, "ASKED", base.ASKED - later)
    _, again = _build(tmp_path, "deck", _spec("Kept hand"), hist)
    assert _forms(again) == _forms(first)
    assert again["variety"]["forms"] == first["variety"]["forms"] and again["variety"]["dna"] == first["variety"]["dna"]
    (tmp_path / "deck" / "presentation-source" / "manifest.json").unlink()        # the folder is gone: the history remembers
    _, third = _build(tmp_path, "deck", _spec("Kept hand"), hist)
    assert third["variety"]["forms"] == first["variety"]["forms"] and third["variety"]["dna"] == first["variety"]["dna"]
    _, fresh = _build(tmp_path, "deck", _spec("Kept hand"), hist, reshuffle=True)  # asked for: a new hand
    assert fresh["variety"]["seed"] != first["variety"]["seed"]
