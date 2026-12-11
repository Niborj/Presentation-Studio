"""The five looks added in 1.5 (Horizon, Contour, Graphite, Schematic, Brief), the readable-ink rule and
the voice check - all without PowerPoint."""
import json
import re
import zipfile
from pathlib import Path

import pytest
import yaml

from cps import build as B
from cps.compose import looks
from cps.compose.canvas import SlideCanvas
from cps.core import contrast
from cps.validate import voice

SKILL = Path(__file__).resolve().parents[1]
NEW = ["horizon", "contour", "graphite", "schematic", "brief"]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = {}
    for name in NEW:
        d = tmp_path_factory.mktemp(name)
        res = B.build(SKILL / "examples" / "looks" / "showcase.yaml", d, render=False, look=name)
        out[name] = (d, res, json.loads((d / "presentation-source" / "manifest.json").read_text()))
    return out


def _names(slide):
    return [e["name"] for e in slide["elements"]]


def test_new_looks_build_clean(built):
    for name, (_, res, _) in built.items():
        assert res["summary"]["fail"] == 0, (name, res["fails"])


def test_fifteen_looks_and_their_plates():
    assert len(looks.LOOKS) == 15 and looks.LOOKS["official"].strict          # 2.1 added Cato Official
    for f in ("horizon-dawn.jpg", "horizon-content.jpg", "contour-field.png", "contour-corner.png",
              "graphite-sheen.png", "schematic-grid.png"):
        assert (looks.PLATES / f).exists(), f


def test_horizon_rises_over_the_deck(built):
    _, _, m = built["horizon"]
    title = m["slides"][0]
    assert {"Horizon", "Horizon Ground", "Dawn Glow"} <= set(_names(title))
    ys = [e["y"] for s in m["slides"] for e in s["elements"] if e["name"] == "!!Ambient Horizon"]
    assert len(ys) >= 8 and ys == sorted(ys, reverse=True) and ys[0] > ys[-1]   # it climbs, slide by slide
    assert all(y > 6.95 for y in ys)                                             # and stays under the footer text


def test_contour_sets_the_ring_on_terrain_on_pine(built):
    _, _, m = built["contour"]
    title = m["slides"][0]
    # 2.1: the contours are the plate's irregular terrain lines; no ring is drawn around the Ring
    assert not [e for e in title["elements"] if e["name"].startswith("Contour ")]
    assert any((e.get("meta") or {}).get("plate") == "contour-field.png" for e in title["elements"])
    hero = next(e for e in title["elements"] if e["name"] == "!!Ring Hero")
    assert hero["meta"]["ring"] == "brand" and abs(hero["w"] - hero["h"]) < 1e-6
    content = [s for s in m["slides"] if s["archetype"] in ("pillars", "bento", "comparison")]
    assert content and all(s["surface"] == "pine" for s in content)


def test_graphite_bezel_turns_and_panels_are_metal(built):
    d, _, m = built["graphite"]
    title = m["slides"][0]
    # 2.1: the title Ring stands alone (no bezel or rim light around it); the bezel turns in the corner of content slides
    assert not {"Bezel", "Bezel Major", "Rim Light"} & set(_names(title))
    bento = next(s for s in m["slides"] if s["archetype"] == "bento")
    assert "!!Ambient Bezel" in _names(bento) and bento["surface"] == "charcoal"
    assert any(e["kind"] == "spin_slow" for e in bento["effects"])
    assert any((e.get("meta") or {}).get("material") == "metal" for e in bento["elements"])


def test_schematic_is_drafted_on_a_grid(built):
    _, _, m = built["schematic"]
    title = m["slides"][0]
    # 2.1: no construction drawing over the Ring - it stands flat and whole on the drafting sheet
    assert not {"Construction Circle", "Centre Line", "Dimension Line", "Construction Ticks"} & set(_names(title))
    assert "!!Ring Hero" in _names(title)
    assert title["surface"] == "light"
    # whichever layouts the deck's seed picked, its panels are drafted cards on the grid
    assert any((e.get("meta") or {}).get("material") == "drafted" for s in m["slides"] for e in s["elements"])
    content = [s for s in m["slides"] if s["archetype"] in ("pillars", "bento", "comparison", "hub_spoke")]
    assert all(any((e.get("meta") or {}).get("plate") == "schematic-grid.png" for e in s["elements"]) for s in content)


def test_brief_is_print_first(built):
    _, _, m = built["brief"]
    assert all(s["surface"] == "light" for s in m["slides"])
    assert not any((e.get("meta") or {}).get("plate") for s in m["slides"] for e in s["elements"])
    kinds = {e["kind"] for s in m["slides"] for e in s["effects"]}
    assert not kinds & {"float_up", "zoom_fade", "kinetic_word", "rise_word", "kinetic_letter"}, kinds
    content = [s for s in m["slides"] if s["archetype"] in ("pillars", "bento", "chart")]
    assert all({"Report Tab", "Folio"} <= set(_names(s)) for s in content)


def test_ink_reads_on_every_accent():
    for fill in ("00FFCC", "128461", "FF3749", "FFC820"):
        c = SlideCanvas.__new__(SlideCanvas)
        c.s = {"accent": fill}
        ink = c.ink()
        assert contrast(ink, fill) >= 4.5, (fill, ink)
    c.s = {"accent": "128461"}
    assert c.ink() == "FFFFFF"            # white on Cato Green, never black


@pytest.mark.parametrize("text", [
    "A seamless experience for every user",
    "It's not just a firewall, but a platform",
    "SASE isn't just networking",
    "The result? Faster rollouts.",
    "Moreover, the policy follows the user.",
    "Start the journey today",
    "One platform — every edge",
    "Updates go box by box - nobody waits",
    "Separate products, separate policies, separate data",
    "One console, one policy, one data lake",
    "Convergence is the intersection, not a bigger stack.",
    "Introducing the converged platform",
    "Harness the power of AI",
    "Security made simple 🚀",
    "The firewall isn't the perimeter. It's the bottleneck.",
    "No boxes. No tunnels. Just policy.",
    "Faster. Simpler. Safer.",
    "The result: fewer consoles to watch",
    "Cato significantly reduces risk",
    "Less hardware. More coverage.",
    "*Visibility:* see every flow\n*Control:* one rule base",
    "It plays a key role in policy",
])
def test_voice_flags_machine_tells(text):
    assert voice.tells(text), text


@pytest.mark.parametrize("text", [
    "Policies drift apart",
    "Created once, global in seconds",
    "Weeks 2-6",
    "Three phases, each useful on its own",
    "More threats don't have to mean more tools.",
    "Dec 2026 - Jan 2027",
    "00:30 – 01:00",
    "A hook in the coding agent harness sends the prompt",
    "The private cloud, the backbone and the platform",
    "POV bookings share, POV count share, POV ACV share",
    "Rotterdam goes first. Lyon follows in week four.",
    "It isn't cheap, and we say so",
    "No VPN client to install",
    "Owner: Network team",
    "Guards in front of Anthropic, OpenAI and Bedrock",
    "Three sites, two carriers and one contract",
])
def test_voice_leaves_plain_copy_alone(text):
    assert not voice.tells(text), (text, voice.tells(text))


def test_headline_shapes_that_repeat_are_flagged():
    def man(heads):
        return {"slides": [{"index": i, "elements": [{"name": "Headline", "text": h}]} for i, h in enumerate(heads, 1)]}
    same = ["Tools multiply. *Visibility doesn't.*", "Threats move. *Policy waits.*", "Agents act. *Nobody watches.*"]
    assert any("three headlines in a row" in c.message for c in voice.check_headlines(man(same)))
    varied = ["Tools multiply. *Visibility doesn't.*", "Every edge connects to one platform", "Policy follows the user"]
    assert not voice.check_headlines(man(varied))


def test_strong_tells_fail_a_deck_the_studio_wrote():
    """1.26: a strong tell fails a newly dealt deck; a deck first built before 1.26, someone else's words
    (meta.voice: source) and a slide of quoted words (voice: verbatim) do not fail."""
    man = {"slides": [{"index": 1, "elements": [{"name": "Headline", "text": "A seamless rollout"}]},
                      {"index": 2, "elements": [{"name": "Body", "text": "More than a firewall"}]}], "variety": {"classic": False}}
    spec = {"meta": {}, "slides": [{}, {}]}
    res = voice.check_voice(spec, man)
    assert [c.status for c in res if c.slide == 1] == ["fail"] and [c.status for c in res if c.slide == 2] == ["warn"]
    assert all(c.status != "fail" for c in voice.check_voice({"meta": {"voice": "source"}, "slides": [{}, {}]}, man))
    assert all(c.status != "fail" for c in voice.check_voice(spec, {**man, "variety": {"classic": True}}))
    assert all(c.status != "fail" for c in voice.check_voice(spec, {k: v for k, v in man.items() if k != "variety"}))
    quoted = voice.check_voice({"meta": {}, "slides": [{"voice": "verbatim"}, {}]}, man)
    assert not [c for c in quoted if c.slide == 1] and any(c.status == "info" for c in quoted)


def test_deck_wide_rhythm_is_flagged():
    def man(heads):
        return {"slides": [{"index": i, "elements": [{"name": "Headline", "text": h}]} for i, h in enumerate(heads, 1)]}
    plain = ["Policy follows the user", "Sites go live in a day", "The pilot paid back", "What the board asked",
             "Rotterdam goes first", "Costs fall in year two", "Who owns the cutover", "The plan for March"]
    assert not voice.check_headlines(man(plain))
    triads = plain[:5] + ["Fast, simple and secure", "Sites, users and clouds", "Plan, pilot and prove"]
    assert any("list of three" in c.message for c in voice.check_headlines(man(triads)))
    ings = ["Securing every site", "Connecting users", "Reducing cost", "Simplifying operations"] + plain[:4]
    assert any("-ing verb" in c.message for c in voice.check_headlines(man(ings)))
    ones = ["One policy for all", "One console to watch", "One contract to sign"] + plain[:5]
    assert any("open with 'One'" in c.message for c in voice.check_headlines(man(ones)))


def test_voice_check_leaves_other_languages_alone():
    res = voice.check_voice({"meta": {"language": "fr-FR"}, "slides": [{"notes": "≈ 00:00 – 00:30 — un clic"}]},
                            {"slides": []})
    assert [c.status for c in res] == ["info"]


def test_example_decks_read_as_written_by_a_person(tmp_path):
    """Every shipped example passes the voice check (verbatim quotes are exempt by design)."""
    for spec in sorted((SKILL / "examples").glob("*/*.yaml")):
        res = B.build(spec, tmp_path / spec.parent.name, render=False)
        report = (tmp_path / spec.parent.name / "qa-report.md").read_text()
        assert "voice.machine" not in report, (spec.parent.name, [l for l in report.splitlines() if "voice.machine" in l])


@pytest.mark.parametrize("look", list(looks.LOOKS))
def test_every_archetype_is_clean_in_every_look(tmp_path, look):
    """The whole 46-archetype gallery in each of the 13 looks, on the look's own theme: no QA fail and no warning
    (contrast over each look's plates, overlaps, margins, palette, voice). On white, build_step, sequence and team were
    once drawn for dark surfaces only (white words on white cards, Risk Red text on white)."""
    spec = yaml.safe_load((SKILL / "examples" / "gallery" / "gallery.yaml").read_text())
    spec["meta"].pop("theme", None)
    spec["meta"]["look"] = look
    p = tmp_path / "gallery.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    res = B.build(p, tmp_path / "out", render=False)
    report = (tmp_path / "out" / "qa-report.md").read_text()
    assert res["summary"]["fail"] == 0 and res["summary"]["warn"] == 0, \
        [l for l in report.splitlines() if "**FAIL**" in l or "**WARN**" in l]


@pytest.mark.parametrize("n", [3, 5, 7, 8])
def test_hub_spoke_clears_a_two_line_headline(tmp_path, n):
    """A top spoke's label used to sit in a two-line headline, and eight spokes put flank labels on the next node."""
    spokes = [{"title": t, "icon": i} for t, i in [("Branches", "branch"), ("Remote users", "remote"), ("Data centers", "datacenter"),
                                                   ("Cloud apps", "saas"), ("AI agents", "ai"), ("IoT and OT", "iot"),
                                                   ("Partners", "partner"), ("Factories", "factory")][:n]]
    spec = {"meta": {"title": "t", "mode": "technical", "look": "horizon"},
            "slides": [{"archetype": "hub_spoke", "headline": "Everything a customer runs connects to *one platform* today",
                        "hub": "Cato SASE Platform", "spokes": spokes}]}
    p = tmp_path / "d.yaml"
    p.write_text(yaml.safe_dump(spec))
    res = B.build(p, tmp_path / "o", render=False)
    report = (tmp_path / "o" / "qa-report.md").read_text()
    assert res["summary"]["fail"] == 0 and "layout.overlap" not in report, [l for l in report.splitlines() if "overlap" in l]
