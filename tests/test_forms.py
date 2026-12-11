"""1.26 plug-in layouts (compose/archetypes/forms_*.py): each one builds clean from its own samples in every look,
is reachable by the deal, documents itself, and hands a slide it cannot hold back to the original layout."""
import pytest

from cps import formcheck
from cps.compose import looks
from cps.compose.archetypes import CATALOG, base
from cps.compose.archetypes.base import EXPLICIT, FITS, PLUG, VARIANTS, Ctx
from cps.validate import voice


def test_there_are_plugin_layouts_and_each_has_samples_and_a_description():
    assert len(PLUG) >= 6
    lib = formcheck.samples()
    for (a, v), fn in PLUG.items():
        assert a in CATALOG and v in EXPLICIT[a] and a in VARIANTS, (a, v)
        assert lib.get((a, v)) or lib.get(a), f"{a}:{v} has no SAMPLES"
        assert fn.__doc__ and len(fn.__doc__.split()) >= 8, f"{a}:{v} needs a docstring: the archetype docs print it"
        assert v in CATALOG[a]["explicit"]


@pytest.mark.parametrize("look", list(looks.LOOKS))
def test_every_plugin_layout_is_clean_in_every_look(tmp_path, look):
    """No QA warning or failure, no composer note, and the layout asked for is the layout drawn."""
    r = formcheck.check(formcheck.forms(), look, tmp_path)
    assert not r["notes"], r["notes"][:6]
    assert not r["composer"], r["composer"][:6]
    assert not r["fell_back"], r["fell_back"][:6]


def test_sample_copy_reads_as_a_person_wrote_it():
    """Samples are what a contributor copies: none may carry a machine-written tell."""
    def texts(o):
        if isinstance(o, str):
            yield o
        elif isinstance(o, dict):
            for k, x in o.items():
                if k not in ("variant", "archetype", "icon", "state", "tone"):
                    yield from texts(x)
        elif isinstance(o, (list, tuple)):
            for x in o:
                yield from texts(x)
    for key, specs in formcheck.samples().items():
        for t in texts(specs):
            assert not voice.tells(t), (key, t, voice.tells(t))


def test_every_plugin_layout_is_dealt_to_some_deck():
    """A layout nobody is ever dealt is dead weight: with content it fits, some seed deals it."""
    class Deck:
        look = None
    lib = formcheck.samples()
    for (a, v) in PLUG:
        fits = FITS.get((a, v))
        spec = next((s for s in (lib.get((a, v)) or lib.get(a) or []) if fits is None or fits(s)), None)
        assert spec is not None, f"{a}:{v} fits none of its own samples"
        if f"{a}:{v}" in base.ASKED:
            continue                                                  # drawn only when a slide asks for it by name
        assert any(Ctx(deck=Deck(), seed=seed).variant(a, spec) == v for seed in range(400)), f"{a}:{v} is never dealt"


def test_a_plugin_layout_is_only_dealt_content_it_can_hold():
    """`fits` is the contract: a deck is never dealt a layout for content its own rule turns down."""
    class Deck:
        look = None
    big = {"headline": "A long table", "columns": [f"Column {i}" for i in range(7)],
           "rows": [[f"A cell with rather a lot of words in it, row {r}" for _ in range(7)] for r in range(9)]}
    for seed in range(60):
        v = Ctx(deck=Deck(), seed=seed).variant("table", big)
        fits = FITS.get(("table", v))
        assert fits is None or fits(big), v


def test_asked_for_by_name_with_content_it_cannot_hold_a_layout_hands_the_slide_back(tmp_path):
    import json
    import yaml
    from cps import build as B
    rows = [[f"A cell with rather a lot of words in it, row {r}" for _ in range(6)] for r in range(9)]
    spec = {"meta": {"title": "Too much for a ledger", "mode": "pitch", "look": "daylight"},
            "slides": [{"archetype": "title", "headline": "Too much"},
                       {"archetype": "table", "variant": "ledger", "headline": "Nine long rows",
                        "columns": [f"Column {i}" for i in range(6)], "rows": rows},
                       {"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / "deck.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False))
    B.build(p, tmp_path / "out", render=False, history=None)
    man = json.loads((tmp_path / "out" / "presentation-source" / "manifest.json").read_text())
    assert man["slides"][1].get("variant") != "ledger"
    assert "ledger" in (tmp_path / "out" / "qa-report.md").read_text()          # and the report says why


def test_draft_modules_stay_out_unless_asked_for():
    from cps.compose import archetypes
    import os
    asked = [m for m in os.environ.get("CPS_DRAFT_FORMS", "").split(",") if m]
    assert all(m.startswith(("forms_", "kinds_")) or m in asked for m in archetypes.FORM_MODULES)
    assert base.PLUG                                                         # and the shipped modules are loaded


# ------------------------------------------------------------------ 2.0 trial faults, group B (FINDINGS 5-10)
def _b_build(tmp_path, slides, look="signal"):
    import json
    import yaml
    from cps import build as B
    spec = {"meta": {"title": "Group B", "mode": "pitch", "look": look},
            "slides": [{"archetype": "title", "headline": "Group B"}]
            + [{"facts": ["Sample content for the test"], **s} for s in slides]
            + [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / "deck.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    res = B.build(p, tmp_path / "out", render=False, readback=False, history=None)
    man = json.loads((tmp_path / "out" / "presentation-source" / "manifest.json").read_text())
    return res, man, (tmp_path / "out" / "qa-report.md").read_text()


def test_a_frame_keeps_a_value_and_its_suffix_on_one_line_by_powerpoints_measure():
    """99.99% measured as fitting a 6.2in frame at 126pt with nothing to spare; PowerPoint broke off the %."""
    from cps.compose.archetypes import forms_proof2 as F
    s = {"headline": "Downtime stayed at a *tenth* of what the target allows", "value": "99.99%",
         "label": "availability this quarter, against a 99.9% target",
         "context": "Over a quarter, 99.9% leaves room for a little over two hours of downtime."}
    p = F._frame_plan(s)
    assert p is not None and F._one_line("99.99%", "headline", p["vpt"]) + 0.05 <= p["iw"]


def test_a_layout_that_hands_a_slide_back_names_the_cause(tmp_path):
    from cps.compose.archetypes import forms_proof2 as F, forms_story as S
    why = []
    assert F._meter_plan({"headline": "Uptime", "value": "83", "label": "sites"}, why) is None
    assert "'83'" in why[0] and "percentage" in why[0]
    why = []
    assert F._frame_plan({"headline": "Uptime", "value": "99.99999% uptime", "label": "x"}, why) is None
    assert "too wide" in why[0]
    lead = "Four parts, about ten minutes each, with time left for your questions at the end of each part and a " \
           "longer slot at the close for anything we did not reach."
    res, man, report = _b_build(tmp_path, [{"archetype": "agenda", "variant": "arc", "headline": "Numbers first",
                                            "lead": lead, "items": ["How it ran", "What moved", "What is next"]}])
    assert "`lead`" in report.split("## Composer notes", 1)[1]                # the field that blocked it, by name


def test_a_meter_shortens_its_own_stack_before_it_gives_up():
    from cps.compose.archetypes import forms_proof2 as F
    s = {"kicker": "The verdict", "headline": "Nothing the team set out to prove *failed*", "value": "5 of 6",
         "label": "success criteria passed",
         "context": "The sixth, the failover test, did not run because its test circuit arrived late. It stays open "
                    "until it runs in a change window with the network lead next month, and we report it then."}
    p = F._meter_plan(s)
    assert p is not None and p["need"] <= F.FLOOR - p["top"]


def test_the_arc_sets_a_short_headline_on_two_lines_in_its_hole():
    from cps.compose.archetypes import forms_story as S
    for lead in (None, "Four parts, about ten minutes each, with time left for your questions."):
        s = {"headline": "Numbers first, *asks* last", "items": ["How the service ran", "The move off MPLS",
                                                                 "What we will do better", "Next quarter's asks"]}
        if lead:
            s["lead"] = lead
        p = S._arc_plan(s)
        assert p is not None and p["head_lines"] == 2, lead


def test_branches_shows_spoke_text_and_is_not_dealt_text_it_cannot_hold(tmp_path):
    from cps.compose.archetypes.base import DROPS
    spokes = [{"title": "120 depots", "icon": "branch", "text": "Nine countries"},
              {"title": "Users", "icon": "users", "text": "At every depot"},
              {"title": "Applications", "text": "Wherever they're hosted"},
              {"title": "Data", "text": "Wherever it flows"}, {"title": "AI agents", "text": "As they take on tasks"}]
    hub = {"archetype": "hub_spoke", "headline": "Everything runs through the *same cloud*", "spokes": spokes}
    res, man, report = _b_build(tmp_path, [{**hub, "variant": "branches"}])
    texts = {e["text"] for e in man["slides"][1]["elements"] if e["name"].startswith("Branch") and
             e["name"].endswith("Text")}
    assert texts == {s["text"] for s in spokes} and res["summary"]["fail"] == 0

    class Deck:
        look = None
    long = [dict(s, text="Wherever they are hosted, in your own data centres, in the public cloud or as SaaS")
            for s in spokes]
    assert DROPS["hub_spoke:branches"]({"spokes": long}) == ("spokes.text",)
    for spec in ({"spokes": long}, {"spokes": spokes}):
        dealt = {Ctx(deck=Deck(), seed=k).variant("hub_spoke", {"headline": "x", **spec}) for k in range(120)}
        assert "radial" not in dealt                     # the radial hub sets titles only
        assert ("branches" in dealt) == (spec["spokes"] is spokes)


def test_exec_summary_rows_make_room_for_a_detail_beside_a_metric(tmp_path):
    from cps.compose.archetypes.base import FITS
    pts = [{"title": "Move all 120 depots off MPLS and onto the Cato SASE Platform",
            "text": "Networking and security run as one cloud service, so each depot changes both in one cutover."},
           {"title": "41 of your 46 requirements are met in full", "metric": "41 of 46",
            "text": "Four are met in part, each with a workaround. One is not: storing logs on your premises."},
           {"title": "Depots move in waves, earliest MPLS end date first",
            "text": "Late circuits are the main risk. A depot whose circuit is late stays on MPLS until it arrives."},
           {"title": "Prices sit in the separate commercial response",
            "text": "This deck covers the solution and delivery. Commercial terms have their own document."}]
    s = {"archetype": "exec_summary", "variant": "rows", "points": pts,
         "headline": "We meet *41 of your 46* requirements in full, and say where we fall short"}
    res, man, report = _b_build(tmp_path, [s])
    assert not [f for f in res["fails"] if "does not fit" in f], res["fails"]
    long = [dict(p, text=p["text"] * 3) for p in pts]
    assert FITS[("exec_summary", "rows")]({**s, "points": long}) is False        # never dealt what it cannot hold


def _road_clearance(tmp_path, monkeypatch, variant, slides):
    """Build roadmap slides and return, per phase text, how far it stays off the road's band (below 0: on it)."""
    import math
    from cps.compose import glyphs
    from cps.compose.archetypes import variants as V
    got = []
    real = V.stroke

    def stroke(c, pen, *, name, **kw):
        if name in ("Road Line", "Perspective Road Line"):
            got.append((c, pen))
        return real(c, pen, name=name, **kw)
    monkeypatch.setattr(V, "stroke", stroke)
    _b_build(tmp_path, [{"archetype": "roadmap", "variant": variant, **s} for s in slides])
    out = []
    for c, pen in got:
        path = glyphs.to_living(pen)
        pts = [path.at(k / 400) for k in range(401)]
        for e in c.elements:
            if not e.text or not e.name.lstrip("!").startswith("Phase") or e.name.endswith("Label"):
                continue
            tw = min(e.w, e.meta.get("text_w") or e.w)
            x0 = e.x + {"ctr": (e.w - tw) / 2, "r": e.w - tw}.get(e.meta.get("align"), 0.0)
            box = (x0, e.y, x0 + tw, e.y + min(e.h, e.text_h or e.h))
            half = (lambda t: 0.5 * (1 - t) ** 1.25 + 0.035) if variant == "perspective" else (lambda t: 0.222)
            out.append((e.name, min(math.hypot(max(box[0] - x, 0, x - box[2]), max(box[1] - y, 0, y - box[3]))
                                    - half(k / 400) for k, (x, y) in enumerate(pts))))
    return out


_PHASES = [{"label": "Step 1", "timeframe": "Before any cutover", "title": "Agree what phase two covers",
            "items": ["Sites and users", "Baseline policy", "DLP"]},
           {"label": "Step 2", "timeframe": "Weeks 0-6", "title": "Run the failover test",
            "items": ["One plant at a time", "Existing network kept as the fallback"]},
           {"label": "Step 3", "timeframe": "One plant at a time", "title": "Cut over the four sites",
            "items": ["Agree what phase 2 covers"]},
           {"label": "Step 4", "timeframe": "Once the sites are stable", "title": "Hand over to operations",
            "items": ["On the circuit that arrived late", "Closes criterion six"]}]


def test_a_road_keeps_every_phase_off_the_road_and_never_breaks_inside_an_item(tmp_path, monkeypatch):
    long = "The failover test goes first, then the four plants cut over one at a time, and then *operations takes over*"
    slides = [{"headline": "The failover test goes first, then the *cutovers*", "phases": _PHASES[1:]},
              {"headline": long, "kicker": "Plan", "phases": _PHASES, "source": "Sample content for the test"}]
    near = [(n, round(d, 3)) for n, d in _road_clearance(tmp_path, monkeypatch, "road", slides) if d < 0.03]
    assert not near, near
    import json
    man = json.loads((tmp_path / "out" / "presentation-source" / "manifest.json").read_text())
    items = next(e["text"] for e in man["slides"][1]["elements"] if e["name"].endswith("Phase 1 Items"))
    assert items == "One plant at a time\nExisting network kept as the fallback"     # one item to a line


def test_the_perspective_road_keeps_its_words_and_the_source_off_the_road(tmp_path, monkeypatch):
    gallery = [{"label": "Now", "timeframe": "Weeks 0-6", "title": "Connect", "items": ["Sites and users", "Baseline policy"]},
               {"label": "Next", "timeframe": "Weeks 6-12", "title": "Secure", "items": ["Retire SWG and VPN", "Enable DLP"]},
               {"label": "Later", "timeframe": "Quarter 2", "title": "Optimise",
                "items": ["AI security controls", "XDR operations"]},
               {"label": "Vision", "timeframe": "Next year", "title": "Autonomous", "items": ["AI closes routine incidents"]}]
    slides = [{"headline": "From today's estate to *the platform we want*", "current": 1, "phases": gallery},
              {"headline": "The failover test goes first, then the *cutovers*", "phases": _PHASES[1:],
               "source": "Sample content for the test"},
              {"headline": "Two steps", "phases": _PHASES[:2]}]
    near = [(n, round(d, 3)) for n, d in _road_clearance(tmp_path, monkeypatch, "perspective", slides) if d < 0.0]
    assert not near, near
    import json
    man = json.loads((tmp_path / "out" / "presentation-source" / "manifest.json").read_text())
    road = next(e for e in man["slides"][2]["elements"] if e["name"].lstrip("!") == "Perspective Road")
    src = next(e for e in man["slides"][2]["elements"] if e["name"] == "Source")
    assert road["y"] + road["h"] <= src["y"]           # the road's near end clears the source line
