"""1.18: the network on the isometric ground (topology projection: iso)."""
import json
import zipfile

import yaml

from cps import build as B

MAP = {"archetype": "topology", "projection": "iso", "headline": "Every edge meets *one cloud*",
       "zones": [{"id": "edges", "title": "Your edges"}, {"id": "cloud", "title": "Cato SASE Platform", "tone": "cato"},
                 {"id": "dc", "title": "Data centre"}],
       "nodes": [{"id": "branch", "title": "Branch", "zone": "edges", "icon": "branch"},
                 {"id": "remote", "title": "Remote users", "zone": "edges", "icon": "remote"},
                 {"id": "iot", "title": "IoT and OT", "zone": "edges", "icon": "iot"},
                 {"id": "pop", "title": "Cato PoP", "subtitle": "SPACE engine", "zone": "cloud", "hero": True,
                  "tone": "cato", "icon": "cloud"},
                 {"id": "apps", "title": "Private apps", "zone": "dc", "icon": "datacenter"},
                 {"id": "saas", "title": "Cloud apps", "zone": "dc", "icon": "saas"}],
       "links": [{"from": "branch", "to": "pop"}, {"from": "remote", "to": "pop"}, {"from": "iot", "to": "pop"},
                 {"from": "pop", "to": "apps", "step": 2}, {"from": "pop", "to": "saas", "step": 2, "both": True}]}


def _build(tmp_path, look, name):
    spec = {"meta": {"title": f"Iso {name}", "mode": "technical", "look": look},
            "slides": [{"archetype": "title", "headline": "The network, *as a place*"}, MAP,
                       {"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    report = (out / "qa-report.md").read_text()
    warns = [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l)
             and not any(n in l for n in ("variety", "narrative", "deck.repetition"))]
    return res, warns, json.loads((out / "presentation-source" / "manifest.json").read_text()), \
        zipfile.ZipFile(out / "presentation.pptx")


def test_iso_map_runs_links_on_the_isometric_axes(tmp_path):
    for look in ("obsidian", "daylight", "relief"):
        res, warns, man, z = _build(tmp_path, look, f"iso-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        s = man["slides"][1]
        assert s["variant"] == "iso"
        els = {e["name"].lstrip("!"): e for e in s["elements"]}
        assert {"Ground Lattice", "Zone edges", "Zone cloud", "Zone dc"} <= set(els)
        assert all(f"Node {n} Tag" in els for n in ("branch", "pop", "saas"))     # names on chips over the links
        # every link turns one isometric corner: two straight runs (three points) or one when the ends share an axis
        xml = z.read("ppt/slides/slide2.xml").decode()
        import re
        for m_ in re.finditer(r'name="Link (\w+)-(\w+)".*?</a:pathLst>', xml, re.S):
            assert m_.group(0).count("<a:lnTo>") in (1, 2)
        # the platform's parts sit between the edges and the data centre on the ground
        assert els["Node branch"]["x"] < els["Node pop"]["x"] < els["Node apps"]["x"] + 1.0
