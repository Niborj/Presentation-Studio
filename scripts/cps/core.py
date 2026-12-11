"""Shared paths, design tokens, units and colour maths."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[2]
ASSETS = SKILL_ROOT / "assets"
TEMPLATES = SKILL_ROOT / "templates"
OFFICIAL_TEMPLATE = TEMPLATES / "official" / "Cato Presentation Template 2026.potx"
BASE_TEMPLATE = TEMPLATES / "base" / "cato-base.pptx"

EMU_PER_IN = 914400
EMU_PER_PT = 12700


def emu(inches: float) -> int:
    return int(round(inches * EMU_PER_IN))


def inches(e: int) -> float:
    return e / EMU_PER_IN


@lru_cache(maxsize=1)
def tokens() -> dict:
    return json.loads((ASSETS / "brand" / "tokens.json").read_text())


def surface(name: str) -> dict:
    return tokens()["surfaces"][name]


def font_file(role: str) -> Path:
    return SKILL_ROOT / tokens()["typography"]["families"][role]["file"]


def font_face(role: str) -> tuple[str, bool]:
    f = tokens()["typography"]["families"][role]
    return f["name"], bool(f.get("bold"))


def size(name: str) -> float:
    return tokens()["typography"]["scale_pt"][name]


def grid() -> dict:
    return tokens()["grid"]


def motion() -> dict:
    return tokens()["motion"]


# ---------------------------------------------------------------- colour maths
def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lin(c: float) -> float:
    c = c / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(h: str) -> float:
    r, g, b = hex_to_rgb(h)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a: str, b: str, t: float) -> str:
    """Blend colour a toward b by t (0..1); used to resolve translucent fills for QA."""
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return "%02X%02X%02X" % (round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def brand_colors() -> set[str]:
    """Every hex value the Brand Hub sanctions (used by brand-consistency QA)."""
    c = tokens()["color"]
    out = set()
    for group in ("core", "green", "secondary", "neutral"):
        out |= {v["hex"].upper() for v in c[group].values()}
    for g in c["gradients"].values():
        out |= {s.upper() for s in g["stops"]}
    return out
