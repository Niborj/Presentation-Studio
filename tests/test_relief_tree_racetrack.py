"""1.9: the Relief look (parts raised and pressed out of one surface), the tree archetype and the racetrack roadmap,
all from the infographic study (references/infographic-study.md). Without PowerPoint."""
import json
import re
import zipfile

import pytest
import yaml

from cps import build as B
from cps.compose import looks


def _build(tmp_path, slides, look="obsidian", theme=None, name="d", mode="technical"):
    meta = {"title": f"Batch 1.9 {name}", "mode": mode, "look": look}
    if theme:
        meta["theme"] = theme
    spec = {"meta": meta, "facts": [{"id": "A1", "assumption": True, "text": "synthetic test values", "value": "1"}],
            "slides": [{"archetype": "title", "headline": "A test deck for *new compositions*"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    return res, (out / "qa-report.md").read_text(), man, zipfile.ZipFile(out / "presentation.pptx")


def _warns(report):
    noise = ("deck.repetition", "deck.variety", "call to action", "narrative.pacing", "executive summary")
    return [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l) and not any(n in l for n in noise)]


PILLARS = {"archetype": "pillars", "variant": "columns", "headline": "Three things change on *day one*",
           "pillars": [{"title": "One policy", "text": "Every user and site follows the same rules"},
                       {"title": "One console", "text": "Networking and security in one view"},
                       {"title": "One backbone", "text": "A private global network"}]}


# ------------------------------------------------------------------ relief
def test_relief_is_the_fourteenth_look():
    lk = looks.LOOKS["relief"]
    assert lk.panel == "relief" and lk.hero == "relief"
    assert looks.rhythm(lk, "dark") == ("pine",) and looks.rhythm(lk, "light") == ("light",)
    assert looks.hero_surface(lk, "title", "light") == "light" and looks.hero_surface(lk, "title", "dark") == "pine"


def test_relief_raises_cards_with_two_shadows(tmp_path):
    res, report, man, z = _build(tmp_path, [PILLARS], look="relief", name="relief-dark")
    assert res["summary"]["fail"] == 0 and not _warns(report), _warns(report)
    content = man["slides"][1]
    assert content["surface"] == "pine"
    cards = [e for e in content["elements"] if (e.get("meta") or {}).get("material") == "relief"]
    assert len(cards) == 3
    xml = z.read("ppt/slides/slide2.xml").decode()
    # one group per card: a back copy casting the dark shadow down-right, a front copy the light one up-left
    groups = re.findall(r"<p:grpSp>.*?</p:grpSp>", xml, re.S)
    raised = [g for g in groups if "Shadow" in g and "Face" in g]
    assert len(raised) == 3
    for g in raised:
        assert 'dir="2700000"' in g and 'dir="13500000"' in g
    title = man["slides"][0]
    # 2.1: the title Ring stands alone and flat - the terraces it was lifted on are gone (Brand Hub: no 3D treatments)
    assert not any(e["name"].startswith("Terrace") for e in title["elements"])


def test_relief_light_form_sits_on_porcelain(tmp_path):
    res, report, man, _ = _build(tmp_path, [PILLARS], look="relief", theme="light", name="relief-light")
    assert res["summary"]["fail"] == 0 and not _warns(report), _warns(report)
    for s in man["slides"]:
        assert s["surface"] == "light"
        assert any(e["name"] == "Atmosphere Porcelain" for e in s["elements"])


def test_relief_switchboard_presses_the_off_switches(tmp_path):
    sb = {"archetype": "switchboard", "headline": "Phase one switches on *two controls*",
          "items": [{"title": "Firewall", "state": "on"}, {"title": "IPS", "state": "on"}, {"title": "DLP", "state": "off"}]}
    res, report, man, _ = _build(tmp_path, [sb], look="relief", name="relief-switch")
    assert res["summary"]["fail"] == 0, res["fails"]
    els = {e["name"]: e for e in man["slides"][1]["elements"]}
    assert els["Switch 3"]["meta"]["material"] == "pressed" and els["Switch 3 Knob"]["meta"]["material"] == "relief"
    assert (els["Switch 1"].get("meta") or {}).get("material") is None


def test_other_looks_never_get_relief(tmp_path):
    res, _, man, z = _build(tmp_path, [PILLARS], look="obsidian", name="obsidian")
    assert not any((e.get("meta") or {}).get("material") == "relief" for s in man["slides"] for e in s["elements"])
    xml = z.read("ppt/slides/slide2.xml").decode()
    assert ' Shadow"/>' not in xml and ' Face"/>' not in xml                  # no raised twins (frost groups are fine)


# ------------------------------------------------------------------ tree
ESCALATION = {"archetype": "tree", "headline": "A Sev 1 reaches *engineering* in three steps", "highlight": "Tier 3",
              "root": {"title": "Sponsor", "subtitle": "CIO", "children": [
                  {"title": "Account team", "children": [{"title": "Success"}, {"title": "Design"}]},
                  {"title": "Support", "children": [{"title": "Tier 1", "children": [{"title": "Tier 3"}]},
                                                     {"title": "Tier 2"}]}]}}


@pytest.mark.parametrize("look", ["obsidian", "daylight", "relief", "brief"])
def test_tree_draws_one_lit_path(tmp_path, look):
    res, report, man, _ = _build(tmp_path, [ESCALATION], look=look, name=f"tree-{look}")
    assert res["summary"]["fail"] == 0 and not _warns(report), _warns(report)
    s = man["slides"][1]
    assert s["archetype"] == "tree"
    links = {e["name"]: e for e in s["elements"] if e["name"].startswith("Link ")}
    assert len(links) == 7
    lit = {n for n, e in links.items() if (e.get("meta") or {}).get("lit")}
    assert lit == {"Link Support", "Link Tier 1", "Link Tier 3"}             # root -> Support -> Tier 1 -> Tier 3
    assert any(e["name"].startswith("Light S") for e in s["elements"])         # light runs the lit path


def test_tree_sizes_each_level_once_and_flat_nodes_parse(tmp_path):
    flat = {"archetype": "org_chart", "headline": "Programme governance across *eight workstreams*",
            "nodes": [{"id": "s", "title": "Steering committee"}, {"id": "p", "parent": "s", "title": "Programme lead"}]
            + [{"id": w, "parent": "p", "title": t} for w, t in (("a", "Network"), ("b", "Security"), ("c", "Operations"))]
            + [{"id": f"{w}{k}", "parent": w, "title": f"{w.upper()} workstream {k}"} for w in "abc" for k in range(1, 4)]}
    res, report, man, _ = _build(tmp_path, [flat], name="tree-flat")
    assert res["summary"]["fail"] == 0 and not _warns(report), _warns(report)
    els = man["slides"][1]["elements"]
    titles = [e for e in els if e["name"].startswith("Node ") and e["name"].endswith(" Title") and "workstream" in e["name"]]
    assert len(titles) == 9 and len({e["size_pt"] for e in titles}) == 1
    # nine leaves do not fit side by side: they stack on rails under their workstream
    boxes = {e["name"]: e for e in els if e["name"].startswith("Node A workstream")}
    ys = sorted(b["y"] for n, b in boxes.items() if not n.endswith(("Title", "Role")))
    assert len(ys) == 3 and ys[0] < ys[1] < ys[2]


def test_tree_bracket_variant_and_limits(tmp_path):
    wide = {"archetype": "tree", "headline": "Too many children", "variant": "right",
            "root": {"title": "Root", "children": [{"title": f"Child {i}"} for i in range(8)]}}
    res, report, man, _ = _build(tmp_path, [wide], name="tree-right")
    assert "has 8 children; showing 6" in report
    s = man["slides"][1]
    root = next(e for e in s["elements"] if e["name"] == "Tree Root")
    kids = [e for e in s["elements"] if re_child(e["name"])]
    assert len(kids) == 6 and all(k["x"] > root["x"] + root["w"] for k in kids)


def re_child(name):
    return re.fullmatch(r"Node Child \d", name) is not None


# ------------------------------------------------------------------ racetrack
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


@pytest.mark.parametrize("n, look", [(12, "obsidian"), (9, "relief"), (8, "daylight"), (12, "schematic")])
def test_racetrack_runs_out_and_back(tmp_path, n, look):
    rt = {"archetype": "roadmap", "headline": "A year from the first site to *one platform*", "current": 4,
          "milestones": [{"label": MONTHS[i], "title": f"Work for {MONTHS[i]}", "text": "Short note"} for i in range(n)]}
    res, report, man, _ = _build(tmp_path, [rt], look=look, name=f"race-{n}-{look}")
    assert res["summary"]["fail"] == 0 and not _warns(report), _warns(report)
    s = man["slides"][1]
    assert s["archetype"] == "roadmap:racetrack"
    # the asphalt road has chips in sockets; Relief presses the road in as a groove with buttons
    chips = sorted((e for e in s["elements"] if re.fullmatch(r"Milestone \d+ (Chip|Button)", e["name"])),
                   key=lambda e: int(e["name"].split()[1]))
    assert len(chips) == n
    k = (n + 1) // 2
    top, bottom = chips[:k], chips[k:]
    assert all(a["x"] < b["x"] for a, b in zip(top, top[1:]))                 # out along the top ...
    assert all(a["x"] > b["x"] for a, b in zip(bottom, bottom[1:]))           # ... and back along the bottom
    assert top[0]["y"] < bottom[0]["y"]
    assert any(e["name"] in ("Milestone 4 Chip Halo", "Milestone 4 Lit Halo") for e in s["elements"])   # current is lit
    # Relief leads with its groove; every other look is dealt the racetrack or the groove (1.26)
    assert s.get("variant") in (("groove",) if look == "relief" else ("groove", "racetrack"))


def test_racetrack_is_chosen_by_milestones_and_warns_below_five(tmp_path):
    rt = {"archetype": "racetrack", "headline": "Four is too few for a racetrack",
          "milestones": [{"label": m} for m in MONTHS[:4]]}
    res, report, man, _ = _build(tmp_path, [rt], name="race-few")
    assert man["slides"][1]["archetype"] == "roadmap:racetrack"
    assert "archetype expects at least 5" in report
