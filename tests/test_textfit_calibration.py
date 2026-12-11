"""The text model must predict PowerPoint's own text heights (fixture harvested from read-backs)."""
import json

from cps.compose import textfit


def test_heights_match_powerpoint(fixtures):
    data = json.loads((fixtures / "textfit_calibration.json").read_text())["records"]
    good = 0
    errs = []
    for r in data:
        m = textfit.measure(r["text"], r["font_role"], r["size_pt"], r["box_w_pt"], r["line_spacing"])
        err = abs(m.height_pt - r["ppt_text_h"]) / r["ppt_text_h"]
        errs.append(err)
        good += err <= 0.08
    assert len(data) > 200
    assert good / len(data) >= 0.9, f"only {good}/{len(data)} within 8% (median error {sorted(errs)[len(errs) // 2]:.3f})"


def test_widths_are_not_optimistic(fixtures):
    """Our single-line widths should not be narrower than PowerPoint's (that causes overflow)."""
    # kickers are tracked (+1.6pt letter spacing) which the fixture does not record - excluded
    data = [r for r in json.loads((fixtures / "textfit_calibration.json").read_text())["records"]
            if r["ppt_text_w"] > 60 and not r["text"].isupper()]

    narrower = 0
    for r in data:
        lines = textfit.wrap(r["text"], r["font_role"], r["size_pt"], r["box_w_pt"])
        if len(lines) == 1:
            ours = textfit.width_pt(r["text"], r["font_role"], r["size_pt"])
            # PowerPoint's bounds add a few points of side bearing: only count material misses
            narrower += ours < r["ppt_text_w"] - max(8.0, 0.015 * r["ppt_text_w"])

    assert narrower <= max(3, len(data) * 0.05)


def test_widths_are_powerpoints_own_advances(fixtures):
    """1.24.0: PowerPoint sets Archivo and Inter at their plain advances - no kerning - and its bounds add an end
    allowance past the last glyph. That model lands within 1.5% of its read-back width on every one-line record."""
    data = json.loads((fixtures / "textfit_calibration.json").read_text())["records"]
    # the SemiBold roles were measured in Archivo/Inter SemiBold; 2.1 sets them in the Hub's Medium and Bold, so those
    # records no longer describe the face the role uses
    data = [r for r in data if r["font_role"] not in ("body_semibold", "headline_semibold")]
    one = [r for r in data if not r["text"].isupper() and r["ppt_text_h"] < textfit.PPT_LINE * r["size_pt"] * 1.5
           and len(textfit.wrap(r["text"], r["font_role"], r["size_pt"], r["box_w_pt"])) == 1]
    off = [r["text"] for r in one
           if abs(textfit.bounds_pt(r["text"], r["font_role"], r["size_pt"]) - r["ppt_text_w"]) > 0.015 * r["ppt_text_w"]]
    assert len(one) > 150 and not off, off[:5]


def test_a_kerned_pair_is_measured_as_powerpoint_sets_it():
    """The font kerns "7." tight; PowerPoint does not, and a 17.5 measured kerned ran past its box."""
    from PIL import ImageFont
    from cps.core import font_file
    kerned = ImageFont.truetype(str(font_file("headline")), 600).getlength("17.5") / 10
    assert textfit.advance_pt("17.5", "headline", 60) > kerned + 5


def test_fit_steps_down_until_it_fits():
    long = "Converging networking and security lets the business pursue AI with confidence"
    f = textfit.fit(long, "headline", 400, 90, 40, 20, 0.95, max_lines=2)
    assert f.fits and f.pt < 40 and len(f.lines) <= 2
