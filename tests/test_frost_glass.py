"""1.16: real frosted glass - glass panels show the atmosphere behind them blurred - and glass on green."""
import json
import zipfile

import yaml

from cps import build as B

PILLARS = {"archetype": "pillars", "variant": "columns", "headline": "Effortless command over *networking and security*",
           "pillars": [{"title": t, "text": "Words that sit on the glass."} for t in ("Visibility", "Context", "Control")]}


def _build(tmp_path, slides, look="aurora", name="d", mode="strategy"):
    spec = {"meta": {"title": f"Frost {name}", "mode": mode, "look": look},
            "slides": [{"archetype": "title", "headline": "One platform, *start to finish*"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    report = (out / "qa-report.md").read_text()
    warns = [l for l in report.splitlines() if ("**WARN**" in l or "**FAIL**" in l)
             and not any(n in l for n in ("variety", "narrative", "deck.repetition"))]
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    return res, warns, man, zipfile.ZipFile(out / "presentation.pptx")


def _els(man, k=1):
    return {e["name"].lstrip("!"): e for e in man["slides"][k]["elements"]}


def test_glass_panels_are_frosted(tmp_path):
    for look in ("aurora", "contour", "obsidian"):
        res, warns, man, z = _build(tmp_path, [PILLARS], look=look, name=f"frost-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        cards = [e for e in man["slides"][1]["elements"] if (e.get("meta") or {}).get("frost")]
        assert len(cards) == 3, look                                          # each pillar card is a frosted group
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert xml.count(" Frost\"") == 3 and xml.count(" Glass\"") == 3 and "<p:grpSp>" in xml
        media = [n for n in z.namelist() if n.startswith("ppt/media/") and n.endswith(".jpg")]
        assert len(media) >= 3


def test_light_and_outline_looks_are_not_frosted(tmp_path):
    for look in ("daylight", "signal"):
        res, warns, man, z = _build(tmp_path, [PILLARS], look=look, name=f"nofrost-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        assert not any((e.get("meta") or {}).get("frost") for e in man["slides"][1]["elements"])


def test_section_glass_on_green(tmp_path):
    sec = {"archetype": "section", "variant": "glass", "headline": "Why the old model *breaks*",
           "lead": "Four consoles, four policies and nobody sees the whole estate."}
    for look in ("obsidian", "daylight"):
        res, warns, man, z = _build(tmp_path, [sec, {"archetype": "statement", "text": "Security is complex. *Securing it should not be.*"},
                                               dict(sec, headline="What changes *for you*")], look=look,
                                    name=f"sec-{look}")
        assert res["summary"]["fail"] == 0 and not warns, (look, warns)
        s = man["slides"][1]
        assert s["variant"] == "glass" and s["surface"] == "green"
        els = _els(man)
        assert {"Orb 1", "Orb 4", "Chapter Glass", "Front Orb", "Section Number"} <= set(els)
        assert els["Chapter Glass"]["meta"].get("frost")                         # the orbs show through the pane
        xml = z.read("ppt/slides/slide2.xml").decode()
        assert xml.index('Chapter Glass"') < xml.index('Chapter 1"')            # the title sits in front of the glass
    res, warns, man, _ = _build(tmp_path, [{k: v for k, v in sec.items() if k != "variant"}], look="aurora",
                                name="sec-aurora")
    assert res["summary"]["fail"] == 0 and man["slides"][1]["variant"] == "glass"
