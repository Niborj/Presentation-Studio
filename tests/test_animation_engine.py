"""The emitter must write the timing structures PowerPoint itself writes (golden fixtures)."""
import re
import zipfile

from lxml import etree

from cps.animate.engine import NS, Effect, MotionPlan, build_timing, transition_xml

P = "{%s}" % NS["p"]


def _golden_slide(fixtures, name, n=1):
    return zipfile.ZipFile(fixtures / name).read(f"ppt/slides/slide{n}.xml").decode()


def _strip_ids(xml: str) -> str:
    xml = re.sub(r' (id|spid|grpId)="\d+"', "", xml)
    return re.sub(r"\s+xmlns:\w+=\"[^\"]+\"", "", xml)


def test_fade_matches_powerpoint_golden(fixtures):
    golden = _golden_slide(fixtures, "powerpoint_golden_effects.pptx")
    g = re.search(r'<p:par><p:cTn id="\d+" presetID="10" presetClass="entr".*?</p:par>', golden, re.S).group(0)
    t = build_timing(MotionPlan([Effect(2, "fade", "click", decel=False)]))
    ours = etree.tostring(t).decode()
    o = re.search(r'<p:par><p:cTn id="\d+" presetID="10" presetClass="entr".*?</p:par>', ours, re.S).group(0)
    assert _strip_ids(o) == _strip_ids(g)


def test_sequencing_structure_matches_golden(fixtures):
    """after (auto-start) + with + after, then click: same skeleton as PowerPoint."""
    golden = _golden_slide(fixtures, "powerpoint_golden_sequencing.pptx")
    t = build_timing(MotionPlan([Effect(2, "fade", "after", decel=False), Effect(3, "fade", "with", decel=False),
                                 Effect(4, "fade", "after", decel=False), Effect(5, "fade", "click", decel=False)]))
    ours = etree.tostring(t).decode()
    skel = lambda x: re.findall(r'nodeType="(\w+)"|<p:cond (?:evt="(\w+)" )?delay="(\w+)"', x)
    gt = re.search(r"<p:timing>.*?</p:tnLst>", golden, re.S).group(0)
    ot = re.search(r"<p:timing.*?</p:tnLst>", ours, re.S).group(0)
    assert skel(ot)[:12] == skel(gt)[:12]
    assert 'evt="onBegin"' in ours                  # first group starts automatically


def test_every_whole_shape_effect_gets_its_own_build_group():
    """Regression: PowerPoint drops a second effect on a shape that reuses a grpId."""
    t = build_timing(MotionPlan([Effect(7, "fade", "after"), Effect(7, "pulse", "after"), Effect(7, "fade_out", "after")]))
    grps = [c.get("grpId") for c in t.iter(P + "cTn") if c.get("presetClass")]
    assert grps == ["0", "1", "2"]
    blds = sorted((b.get("spid"), b.get("grpId")) for b in t.iter(P + "bldP"))
    assert blds == [("7", "0"), ("7", "1"), ("7", "2")]


def test_paragraph_builds_share_one_group():
    t = build_timing(MotionPlan([Effect(4, "fade", "click", paragraph=i) for i in range(3)]))
    assert {c.get("grpId") for c in t.iter(P + "cTn") if c.get("presetClass")} == {"0"}
    b = t.find(f".//{P}bldP")
    assert b.get("build") == "p"


def test_timing_node_ids_unique():
    plan = MotionPlan([Effect(i, k, "after") for i, k in enumerate(["fade", "float_up", "wipe", "zoom_fade", "kinetic_word",
                                                                     "wheel", "pulse", "dim", "travel", "fade_out"], 2)])
    t = build_timing(plan)
    ids = [c.get("id") for c in t.iter(P + "cTn")]
    assert len(ids) == len(set(ids))


def test_chart_build_steps_and_bldgraphic():
    t = build_timing(MotionPlan([Effect(9, "wipe", "after", direction="bottom", chart="category", chart_steps=4,
                                        is_text_shape=False, is_graphic=True)]))
    charts = t.findall(f".//{{{NS['a']}}}chart")
    assert [c.get("bldStep") for c in charts].count("category") == 4 * 2   # set + animEffect per step
    assert t.find(f".//{P}bldGraphic//{{{NS['a']}}}bldChart").get("bld") == "category"


def test_morph_transition_has_fallback():
    x = etree.tostring(transition_xml("morph", 1500)).decode()
    assert "p159:morph" in x and 'Requires="p159"' in x and "<p:fade/>" in x and 'p14:dur="1500"' in x


def test_kinetic_word_iterates_by_word():
    t = build_timing(MotionPlan([Effect(3, "kinetic_word", "after")]))
    it = t.find(f".//{P}iterate")
    assert it is not None and it.get("type") == "wd"
