"""1.7: variety - layout variants chosen by a deck seed, several arcs per mode, and a memory of recent decks that
steers the next one away from them. All without PowerPoint."""
import copy
import json
from pathlib import Path

import pytest
import yaml

from cps import build as B
from cps import plan as P
from cps import variety as V
from cps.compose import looks
from cps.compose.archetypes.base import EXPLICIT, VARIANTS, Ctx

SKILL = Path(__file__).resolve().parents[1]


def _variants_deck(tmp_path) -> Path:
    g = yaml.safe_load((SKILL / "examples" / "gallery" / "gallery.yaml").read_text())
    first = {}
    for s in g["slides"]:
        first.setdefault(s["archetype"], s)
    slides = [g["slides"][0]]
    racetrack = next(s for s in g["slides"] if s["archetype"] == "roadmap" and "milestones" in s)
    for a, opts in VARIANTS.items():
        for v in opts + EXPLICIT.get(a, ()):                        # the on-request forms too (Relief's, the racetrack)
            s = copy.deepcopy(racetrack if (a, v) == ("roadmap", "racetrack") else first[a])
            s["variant"] = v
            slides.append(s)
            slides.append(copy.deepcopy(first["ring_list"]))         # a different slide between, so no run of three
    slides.append(first["closing"])
    spec = {"meta": {k: v for k, v in g["meta"].items() if k not in ("theme", "look")} | {"title": "Variants"},
            "sources": g["sources"], "facts": g["facts"], "slides": slides}
    p = tmp_path / "variants.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    return p


@pytest.mark.parametrize("look", list(looks.LOOKS))
def test_every_variant_is_clean_in_every_look(tmp_path, look):
    res = B.build(_variants_deck(tmp_path), tmp_path / "out", render=False, look=look)
    report = (tmp_path / "out" / "qa-report.md").read_text()
    noise = ("variety", "ring_list")                                  # the test deck repeats ring_list on purpose
    warns = [l for l in report.splitlines() if "**WARN**" in l and not any(n in l for n in noise)]
    assert res["summary"]["fail"] == 0 and not warns, (res["fails"], warns)


def test_variants_follow_the_seed():
    def pick(seed, n=6):
        ctx = Ctx(deck=None, seed=seed)
        return [ctx.variant("statement", {}) for _ in range(n)], ctx.variant("section", {}), ctx.variant("section", {})
    a, sec_a1, sec_a2 = pick(11)
    assert a == pick(11)[0]                                           # rebuilding keeps the layouts
    assert all(x != y for x, y in zip(a, a[1:]))                      # the same composition never repeats back to back
    assert sec_a1 == sec_a2                                           # chapter dividers keep one style per deck
    seen = {tuple(pick(s)[0][:2]) for s in range(12)}
    assert len(seen) >= 3                                             # different decks get different geometry
    ctx = Ctx(deck=None, seed=1)
    assert ctx.variant("quote", {"variant": "centered"}) == "centered"


def test_two_decks_from_one_brief_differ(tmp_path):
    spec = yaml.safe_load((SKILL / "examples" / "looks" / "showcase.yaml").read_text())
    out = []
    for title in ("Board briefing, March", "Board briefing, April"):
        spec["meta"]["title"] = title
        p = tmp_path / f"{title[-5:]}.yaml"
        p.write_text(yaml.safe_dump(spec, sort_keys=False))
        B.build(p, tmp_path / title[-5:], render=False)
        m = json.loads((tmp_path / title[-5:] / "presentation-source" / "manifest.json").read_text())
        out.append([s.get("variant") for s in m["slides"]])
    assert out[0] != out[1]


def test_history_steers_the_next_deck(tmp_path, monkeypatch):
    h = tmp_path / "history.jsonl"
    monkeypatch.setenv("CPS_HISTORY", str(h))
    showcase = SKILL / "examples" / "looks" / "showcase.yaml"
    B.build(showcase, tmp_path / "a", render=False, history=h)
    q = json.loads((tmp_path / "a" / "presentation-source" / "qa.json").read_text())
    assert [c["status"] for c in q if c["id"] == "variety.recent"] == ["info"]     # nothing to compare with yet
    spec = yaml.safe_load(showcase.read_text())
    spec["meta"]["title"] = "Another deck, same running order"
    p = tmp_path / "copy.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False))
    B.build(p, tmp_path / "b", render=False, history=h)
    q = json.loads((tmp_path / "b" / "presentation-source" / "qa.json").read_text())
    rec = [c for c in q if c["id"] == "variety.recent"]
    assert any(c["status"] == "warn" and "running order" in c["message"] for c in rec), rec
    # rebuilding a deck replaces its own record instead of comparing with itself
    B.build(p, tmp_path / "b", render=False, history=h)
    assert len(V.load(h)) == 2


def test_planner_avoids_recent_looks_and_arcs():
    past = [{"mode": "pitch", "look": "aurora", "arc": "", "archetypes": [b[1][0] for b in P.ARC_SHAPES["pitch"]
                                                                         ["situation-complication"][1]]}] * 3
    look, others = V.suggest_look("pitch", past)
    assert look != "aurora" and "aurora" in others
    assert V.suggest_arc("pitch", P.ARC_SHAPES["pitch"], past) != "situation-complication"
    assert all(len(shapes) >= 2 for shapes in P.ARC_SHAPES.values())


def test_skeletons_rotate_their_candidates():
    a = [s["archetype"] for s in P.skeleton("pitch", 12, seed=0)["slides"]]
    b = [s["archetype"] for s in P.skeleton("pitch", 12, seed=1)["slides"]]
    assert a != b and a[0] == b[0] == "title"
