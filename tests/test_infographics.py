"""1.8: what the Infographics + Vector study added (references/infographic-study.md) - real geography, the glyph
kit, seven archetypes, nine layout variants, three native chart styles and the glide entrance. Without PowerPoint."""
import zipfile
from pathlib import Path

import pytest
import yaml

from cps import build as B
from cps.animate import engine
from cps.compose import geo, glyphs
from cps.compose.archetypes.base import FIRST_KEEPS_ORIGINAL, VARIANTS, Ctx


def _build(tmp_path, slides, look="obsidian", facts=None, name="d"):
    spec = {"meta": {"title": f"Infographics {name}", "mode": "technical", "look": look},
            "facts": facts or [{"id": "A1", "assumption": True, "text": "synthetic test values", "value": "1"}],
            "slides": [{"archetype": "title", "headline": "A test deck for *new compositions*"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    res = B.build(p, tmp_path / f"{name}-out", render=False, history=None)
    report = (tmp_path / f"{name}-out" / "qa-report.md").read_text()
    return res, report, tmp_path / f"{name}-out"


def _clean(res, report):
    noise = ("deck.repetition", "deck.variety", "call to action", "narrative.pacing")
    warns = [l for l in report.splitlines() if "**WARN**" in l and not any(n in l for n in noise)]
    return res["summary"]["fail"] == 0 and not warns, (res["fails"], warns)


# ------------------------------------------------------------------ geography
@pytest.mark.parametrize("city, iso", [("London", "GB"), ("Miami", "US"), ("Mumbai", "IN"), ("Sydney", "AU"),
                                       ("Sao Paulo", "BR"), ("Frankfurt", "DE"), ("Tokyo", "JP"), ("Nairobi", "KE"),
                                       ("Mexico City", "MX"), ("Madrid", "ES"), ("Toronto", "CA"), ("Tel Aviv", "IL")])
def test_cities_land_in_their_country(city, iso):
    """The template map drifts (the Americas sat ~1.1 degrees north, India ~1.7); after the extent correction and the
    city anchors a city's true position falls inside its own country's freeform."""
    lat, lon = geo.locate(city)
    rings = geo.world()["countries"][iso]["rings"]
    assert any(geo.inside((lon, lat), r) for r in rings), city


def test_every_table_city_is_in_its_country_or_on_its_coast():
    import csv
    import math
    w = geo.world()["countries"]
    for r in csv.DictReader(open(geo.GEO / "cities.csv")):
        c = w.get(r["iso2"])
        if not c:
            continue                                  # countries too small to draw (Singapore, Bahrain) are points
        lon, lat = float(r["lon"]), float(r["lat"])
        if not any(geo.inside((lon, lat), g) for g in c["rings"]):
            d = min(math.hypot(x - lon, y - lat) for g in c["rings"] for x, y in g)
            assert d < 0.12, (r["name"], d)          # a coastal city sits on its coastline (~10 km)


def test_world_asset_is_named_and_compact():
    w = geo.world()
    assert len(w["countries"]) >= 165 and w["correction"]["mean_err_after"] < 0.25
    assert (geo.GEO / "world.json").stat().st_size < 700_000


def test_resolve_countries_by_code_name_region_and_area():
    assert geo.resolve_countries(["DE", "France", "uk"]) == ["DE", "FR", "GB"]
    apac = geo.resolve_countries(["APAC"])
    assert "SG" in apac and "AU" in apac and "DE" not in apac
    assert "?Atlantis" in geo.resolve_countries(["Atlantis"])
    assert set(geo.resolve_countries(["Latin America"])) >= {"BR", "MX", "AR"}


def test_frame_round_trip_and_fit():
    fr = geo.Frame(geo.VIEWS["europe"], 1, 1, 10, 5)
    x, y = fr(2.35, 48.86)
    assert fr.x <= x <= fr.x + fr.w and fr.y <= y <= fr.y + fr.h
    v = geo.fit_view([(51.5, -0.1), (40.4, -3.7)])
    assert v[0] < -3.7 and v[1] > -0.1 and v[1] - v[0] >= 25


@pytest.mark.parametrize("style, look", [("dots", "signal"), ("solid", "obsidian"), ("outline", "brief"),
                                         ("solid", "daylight"), ("dots", "pulse")])
def test_map_styles_are_clean(tmp_path, style, look):
    slides = [{"archetype": "map", "headline": "Sites where they *really are*", "view": "europe", "style": style,
               "highlight": ["DE", "FR", "NL"], "legend": "Countries in scope",
               "sites": [{"city": "Frankfurt", "label": "Frankfurt", "kind": "hub"}, "Paris", "Amsterdam", "Madrid"],
               "routes": "hub"}]
    res, report, out = _build(tmp_path, slides, look=look, name=f"map-{style}-{look}")
    ok, why = _clean(res, report)
    assert ok, why
    xml = zipfile.ZipFile(out / "presentation.pptx").read("ppt/slides/slide2.xml").decode()
    assert "Map DE" in xml and "Route 1" in xml and xml.count("<a:custGeom>") >= 3


def test_map_side_layout_auto_view_and_unknown_site(tmp_path):
    slides = [{"archetype": "map", "headline": "Two regions carry most of the traffic",
               "stats": [{"value": "31", "label": "branches"}], "facts": ["A1"],
               "sites": ["Toronto", "Dallas", "Atlantis"], "highlight": ["US", "CA"]}]
    facts = [{"id": "A1", "assumption": True, "text": "synthetic", "value": "31"}]
    res, report, _ = _build(tmp_path, slides, facts=facts, name="map-side")
    assert res["summary"]["fail"] == 0
    assert "Atlantis" in report                       # an unknown city is named, not silently dropped


# ------------------------------------------------------------------ glyphs and motion
def test_iris_and_swirl_tile_the_ring():
    for n in (3, 5, 6, 8):
        for pens in (glyphs.iris(5, 4, 2, n), glyphs.swirl(5, 4, 2, n)):
            assert len(pens) == n
            for p in pens:
                x0, y0, x1, y1 = p.bbox()
                assert 2.8 <= x0 and x1 <= 7.2 and 1.8 <= y0 and y1 <= 6.2      # every blade stays in the disc
                assert "<a:close/>" in p.xml()


def test_swirl_never_draws_four_hooked_blades(tmp_path):
    """Four rotationally symmetric curled blades read as a forbidden symbol: the swirl falls back to the iris."""
    slides = [{"archetype": "cycle", "variant": "swirl", "headline": "Four stages that *repeat*",
               "stages": [{"title": t} for t in ("See", "Decide", "Act", "Learn")]}]
    res, report, out = _build(tmp_path, slides, name="swirl4")
    assert res["summary"]["fail"] == 0
    man = (out / "presentation-source" / "manifest.json").read_text()
    assert "Stage 4 Blade" in man


@pytest.mark.parametrize("look", ["obsidian", "daylight", "schematic", "pulse"])
def test_swirl_and_aperture_with_five_and_six_stages(tmp_path, look):
    slides = []
    for v, n in (("swirl", 5), ("aperture", 6), ("swirl", 6)):
        slides.append({"archetype": "cycle", "variant": v, "headline": "Each pass feeds *the next*",
                       "stages": [{"title": t} for t in ("See", "Understand", "Decide", "Act", "Learn", "Tune")[:n]],
                       **({"center": "Cato SASE Platform"} if n == 5 else {})})   # a caption sits on the hole
        slides.append({"archetype": "statement", "text": "Keep the loop *turning*"})
    res, report, _ = _build(tmp_path, slides, look=look, name=f"cycles-{look}")
    ok, why = _clean(res, report)
    assert ok, why


def test_glide_writes_a_fade_with_a_directional_travel():
    e = engine.Effect(7, "glide", dx=-0.03, dy=0.02, dur_ms=600)
    cls, pid, sub, beh = engine._behaviours(engine._Ids(), e)
    from lxml import etree
    xml = "".join(etree.tostring(b).decode() for b in beh)
    assert cls == "entr" and pid == 42
    assert "#ppt_x-0.03" in xml and "#ppt_y+0.02" in xml and 'filter="fade"' in xml


def test_new_variants_keep_the_original_on_first_use():
    """Rebuilding a deck made before 1.26 keeps a lone cycle, roadmap ... as it was (the classic chooser); repeats
    rotate. A deck dealt today may open with any form that fits."""
    for a in FIRST_KEEPS_ORIGINAL:
        ctx = Ctx(deck=None, seed=12345, classic=True)
        first, second = ctx.variant(a, {}), ctx.variant(a, {})
        assert first == VARIANTS[a][0] and second == VARIANTS[a][1]
    firsts = {a: {Ctx(deck=None, seed=s).variant(a, {}) for s in range(40)} for a in FIRST_KEEPS_ORIGINAL}
    assert all(len(v) >= 2 for v in firsts.values()), firsts


# ------------------------------------------------------------------ archetypes and charts
def test_gantt_warns_about_overlapping_bars_and_labels(tmp_path):
    slides = [{"archetype": "gantt", "headline": "A plan with a clash", "columns": ["W1", "W2", "W3", "W4", "W5", "W6"],
               "rows": [{"label": "Waves", "bars": [{"start": 1, "end": 3.5, "state": "done"},
                                                     {"start": 3, "end": 5, "state": "planned"}]},
                        {"label": "Users", "start": 2, "end": 4, "state": "active", "note": "ZTNA"}],
               "today": 3}]
    res, report, _ = _build(tmp_path, slides, name="gantt-clash")
    assert "overlapping bars" in report


@pytest.mark.parametrize("look", ["obsidian", "daylight", "graphite", "brief"])
def test_chart_styles_are_native_and_clean(tmp_path, look):
    facts = [{"id": "A1", "assumption": True, "text": "synthetic", "value": "12 18 27 41 30 45 20 9 8 14 5"}]
    slides = [
        {"archetype": "chart", "variant": "classic", "headline": "Detections climbed as *coverage* grew", "facts": ["A1"],
         "chart": {"type": "column", "style": "fade", "categories": ["Q1", "Q2", "Q3", "Q4"],
                   "series": [{"name": "Detections", "values": [12, 18, 27, 41]}], "highlight": 4}},
        {"archetype": "statement", "text": "Light, not bricks"},
        {"archetype": "chart", "variant": "classic", "headline": "Where the time goes before and after", "facts": ["A1"],
         "chart": {"type": "bar", "style": "lollipop", "categories": ["Triage", "Investigation", "Reporting"],
                   "series": [{"name": "Before", "values": [30, 45, 9]}, {"name": "With Cato", "values": [8, 14, 5]}],
                   "highlight": "With Cato"}},
        {"archetype": "statement", "text": "Stems and dots"},
        {"archetype": "chart", "variant": "classic", "headline": "Hours per task, legacy against *Cato*", "facts": ["A1"],
         "chart": {"type": "butterfly", "categories": ["Triage", "Investigation", "Reporting"],
                   "series": [{"name": "Legacy", "values": [30, 45, 9]}, {"name": "Cato", "values": [8, 14, 5]}]}},
    ]
    res, report, out = _build(tmp_path, slides, look=look, facts=facts, name=f"charts-{look}")
    ok, why = _clean(res, report)
    assert ok, why
    z = zipfile.ZipFile(out / "presentation.pptx")
    charts = [z.read(n).decode() for n in sorted(z.namelist()) if n.startswith("ppt/charts/chart") and n.endswith(".xml")]
    assert any('<c:errBarType val="minus"/>' in x and 'headEnd type="oval"' in x for x in charts)   # lollipop
    assert any('val="-30"' in x or "<c:v>-30</c:v>" in x for x in charts)                           # mirrored wing
    assert any('alpha val="8000"' in x for x in charts)                                              # fade to floor
