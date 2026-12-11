"""Measure and fit text with the real brand font files.

PowerPoint wraps text by advance widths, so laying out with the same TTFs gives
line breaks that match the rendered deck closely. Heights are calibrated against
PowerPoint's own read-back (see tests/test_textfit_calibration.py).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from fontTools.ttLib import TTFont
from PIL import ImageFont

from ..core import font_file, type_role

_SCALE = 20  # measure at 20x to keep sub-point precision


def _font(role: str, pt10: int) -> ImageFont.FreeTypeFont:
    return _font_file(str(font_file(role)), pt10)


@lru_cache(maxsize=64)
def _font_file(path: str, pt10: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size=max(1, round(pt10 / 10 * _SCALE)))


def _vmetrics(role: str) -> tuple[float, float]:
    """(line height, cap height) per point of font size, from the font tables (of the face this deck sets the role in)."""
    return _vmetrics_file(str(font_file(role)))


@lru_cache(maxsize=16)
def _vmetrics_file(path: str) -> tuple[float, float]:
    f = TTFont(path, lazy=True)
    upm = f["head"].unitsPerEm
    hhea = f["hhea"]
    line = (hhea.ascent - hhea.descent + hhea.lineGap) / upm
    cap = getattr(f["OS/2"], "sCapHeight", 0.7 * upm) / upm
    return line, cap


# PowerPoint for Mac sets Archivo and Inter at their plain advance widths: it does not kern (our runs carry no `kern`
# attribute) and it breaks lines on those advances. Its own text bounds then add an end allowance of 0.2-0.27 em past
# the last glyph (END_EM) that is not ink and plays no part in wrapping. Measured against 1,264 read-back text boxes
# (1.24.0): unkerned advances predict its line breaks better than the old per-face stretch, which kerned each line
# and scaled it by 3-5% - too narrow for a kerned pair ("17.5" ran 7% past its box), too wide for a long line.
MARGIN_EM = 0.1     # a box sized to its text never sits exactly on PowerPoint's breaking point
END_EM = {"headline": 0.205, "headline_light": 0.215, "headline_semibold": 0.205, "body": 0.27, "body_light": 0.27,
          "body_medium": 0.27, "body_semibold": 0.245, "body_bold": 0.245}   # body_semibold is set in Inter Bold (2.1)
_ADV: dict[tuple[str, str], float] = {}


def _advance(role: str, ch: str) -> float:
    """One character's advance per point of size (advances scale linearly; measured at 100pt for precision)."""
    role = type_role(role)                       # a strict deck sets some roles in another Hub style
    v = _ADV.get((role, ch))
    if v is None:
        v = _ADV[(role, ch)] = _font(role, 1000).getlength(ch) / (100 * _SCALE)
    return v


def advance_pt(text: str, role: str, pt: float, spacing_pt: float = 0.0) -> float:
    """The set width of one line as PowerPoint draws it: where its ink ends, and what it breaks a word on."""
    return sum(_advance(role, ch) for ch in text) * pt + spacing_pt * max(0, len(text) - 1)


def width_pt(text: str, role: str, pt: float, spacing_pt: float = 0.0) -> float:
    """The room a line needs: its advances plus the margin that keeps it off PowerPoint's breaking point."""
    return advance_pt(text, role, pt, spacing_pt) + (MARGIN_EM * pt if text else 0.0)


def bounds_pt(text: str, role: str, pt: float) -> float:
    """The width PowerPoint's read-back reports for a one-line text: its advances plus its end allowance."""
    return sum(_advance(role, ch) for ch in text) * pt + END_EM.get(type_role(role), 0.27) * pt



# PowerPoint for Mac lays out Archivo and Inter on a line pitch of 1.2 x size x line spacing.
# The first line is shorter when spacing > 1 (only half the extra leading sits above it).
# Calibrated against PowerPoint's own text bounds (tests/test_textfit_calibration.py).
PPT_LINE = 1.2


def line_height_pt(role: str, pt: float, line_spacing: float = 1.0) -> float:
    return PPT_LINE * pt * line_spacing


def first_line_pt(pt: float, line_spacing: float = 1.0) -> float:
    return PPT_LINE * pt * (line_spacing if line_spacing <= 1 else 1 + 0.5 * (line_spacing - 1))


def text_height_pt(n_lines: int, role: str, pt: float, line_spacing: float = 1.0, n_para_gaps: int = 0,
                   para_space_pt: float = 0.0) -> float:
    if n_lines <= 0:
        return 0.0
    return first_line_pt(pt, line_spacing) + (n_lines - 1) * line_height_pt(role, pt, line_spacing) + n_para_gaps * para_space_pt


def cap_height_pt(role: str, pt: float) -> float:
    return _vmetrics(role)[1] * pt


def wrap(text: str, role: str, pt: float, max_w_pt: float, spacing_pt: float = 0.0) -> list[str]:
    """Break text as PowerPoint does. A run of spaces sets at its full width inside a line - the studio joins items
    with "  ·  ", and collapsing those to one space under-measured a balanced layer row by a word (1.25.2) - and
    hangs past the end of the line it breaks."""
    lines: list[str] = []
    for para in text.split("\n"):
        cur = ""
        for gap, w in re.findall(r"( *)([^ ]+)", para):
            trial = cur + gap + w if cur else w
            if width_pt(trial, role, pt, spacing_pt) <= max_w_pt or not cur:
                if not cur and advance_pt(w, role, pt, spacing_pt) > max_w_pt:
                    # a single word wider than the box: PowerPoint breaks it mid-word
                    lines.append(w)
                    cur = ""
                    continue
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


@dataclass
class Fit:
    pt: float
    lines: list[str]
    height_pt: float
    width_pt: float
    fits: bool
    broken_word: bool


def measure(text: str, role: str, pt: float, max_w_pt: float, line_spacing: float = 1.0,
            spacing_pt: float = 0.0, para_space_pt: float = 0.0) -> Fit:
    lines = wrap(text, role, pt, max_w_pt, spacing_pt)
    n_paras = text.count("\n")
    h = text_height_pt(len(lines), role, pt, line_spacing, n_paras, para_space_pt)
    w = max((advance_pt(l, role, pt, spacing_pt) for l in lines), default=0.0)
    broken = any(advance_pt(l, role, pt, spacing_pt) > max_w_pt + 0.5 for l in lines)
    return Fit(pt, lines, h, w, True, broken)


def fit(text: str, role: str, box_w_pt: float, box_h_pt: float, max_pt: float, min_pt: float,
        line_spacing: float = 1.0, max_lines: int | None = None, step: float = 1.0,
        spacing_pt: float = 0.0, para_space_pt: float = 0.0) -> Fit:
    """Largest size in [min_pt, max_pt] whose wrapped text fits the box."""
    pt = max_pt
    last = None
    while pt >= min_pt - 1e-6:
        m = measure(text, role, pt, box_w_pt, line_spacing, spacing_pt, para_space_pt)
        ok = m.height_pt <= box_h_pt and not m.broken_word and (max_lines is None or len(m.lines) <= max_lines)
        if ok:
            return m
        last = m
        pt -= step
    assert last is not None
    last.fits = False
    return last


def balance(text: str, role: str, pt: float, max_w_pt: float, spacing_pt: float = 0.0) -> float:
    """Narrowest width that keeps the same line count - avoids a lonely last word (widow). Never narrower than the
    longest word, and a text whose longest word already outgrows the box keeps the box: there the line count holds
    however narrow the box gets, because the word breaks either way."""
    n = len(wrap(text, role, pt, max_w_pt, spacing_pt))
    longest = max((width_pt(w_, role, pt, spacing_pt) for w_ in text.split()), default=0.0)
    if n <= 1 or longest > max_w_pt:
        return max_w_pt
    lo, hi = max(max_w_pt * 0.5, longest), max_w_pt
    for _ in range(18):
        mid = (lo + hi) / 2
        if len(wrap(text, role, pt, mid, spacing_pt)) > n:
            lo = mid
        else:
            hi = mid
    return hi


def balanced_lines(text: str, role: str, pt: float, max_w_pt: float, spacing_pt: float = 0.0) -> list[str]:
    """The text broken into the lines it needs, evened out so the last is never one lonely word: set them as separate
    lines ("Cato engineering with / Example IT", not "Cato engineering with Example / IT")."""
    return wrap(text, role, pt, balance(text, role, pt, max_w_pt, spacing_pt), spacing_pt)
