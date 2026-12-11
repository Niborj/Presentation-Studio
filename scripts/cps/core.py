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


# Brand Hub type (catonetworks.com/company/brand/#type): Archivo for headlines, Inter for body copy, in the weights the
# Hub lists (Light, Regular, Medium, Bold). Every font role in tokens.json resolves to one of those. A strict deck (the
# Cato Official look) narrows that to the Hub's "type hierarchy in use": Archivo Medium for the primary message, Inter
# Bold for supporting hierarchy, Inter Regular for body copy - nothing else is set.
STRICT_ROLES = {"headline": "headline", "headline_light": "headline", "headline_semibold": "headline",
                "body": "body", "body_light": "body", "body_medium": "body_bold", "body_semibold": "body_bold",
                "body_bold": "body_bold"}
_TYPE = {"strict": False}


def set_strict_type(on: bool) -> None:
    """Set by compose() for every deck: True for a look that keeps to the Hub's three type styles."""
    _TYPE["strict"] = bool(on)


def strict_type() -> bool:
    return _TYPE["strict"]


def type_role(role: str) -> str:
    """The font role a role is set in on this deck (itself, unless the deck keeps to the Hub's three styles)."""
    return STRICT_ROLES.get(role, role) if _TYPE["strict"] else role


def font_file(role: str) -> Path:
    return SKILL_ROOT / tokens()["typography"]["families"][type_role(role)]["file"]


def font_face(role: str) -> tuple[str, bool]:
    f = tokens()["typography"]["families"][type_role(role)]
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
