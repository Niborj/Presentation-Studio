"""Official Cato outline icons, recoloured from the 2026 template palette to the
Brand Hub palette for each surface (light / dark / green)."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from ..core import ASSETS

ICONS = ASSETS / "icons"
BRANDED = ICONS / "brand"

# template colour -> Brand Hub colour, per target surface
RECOLOR = {
    "light": {"158864": "128461", "18A175": "128461", "FF715B": "FF3749", "FF705B": "FF3749", "FFC857": "FFC820",
              "182E2A": "002C28", "EFEFF0": "F0F0F0", "F6F6F7": "FFFFFF", "F7F7F7": "FFFFFF"},
    "dark": {"62E3B1": "00FFCC", "158864": "128461", "FF715B": "FF3749", "FF705B": "FF3749", "152A26": "000000"},
    # on a green tile the two icons drawn in threat red (firewall, sandbox) are set in white: red on green could not
    # be read (1.26). On black and on white they keep their red.
    "green": {"62E3B1": "00FFCC", "158864": "00FFCC", "FF715B": "FFFFFF", "FF705B": "FFFFFF", "152A26": "00392F"},
}
SOURCE_VARIANT = {"light": "light", "dark": "dark", "green": "dark", "pine": "dark", "charcoal": "dark"}

SYNONYMS = {
    "sase": "cato-sase-cloud-platform", "platform": "cato-sase-cloud-platform", "cloud platform": "cato-sase-cloud-platform",
    "ai": "ai-driven", "agent": "ai-driven", "llm": "ai-driven", "xdr": "detection-and-response", "soc": "detection-and-response",
    "threat": "threat-prevention", "ips": "threat-prevention", "swg": "threat-prevention", "fwaas": "firewall",
    "firewall": "firewall", "branch": "branch-hq", "site": "branch-hq", "office": "branch-hq", "hq": "branch-hq",
    "remote": "work-from-anywhere", "hybrid": "work-from-anywhere", "user": "user", "users": "users", "people": "users",
    "mobile": "mobile-user", "laptop": "mobile-laptop", "byod": "mobile-byod", "datacenter": "data", "data center": "data",
    "database": "data", "dlp": "data", "data": "data", "identity": "password-protected", "zero trust": "password-protected",

    "ztna": "password-protected", "saas": "cloud-app", "app": "application", "apps": "cloud-app", "cloud": "cloud",
    "iaas": "cloud-dc", "internet": "internet", "web": "internet", "wan": "network", "sd-wan": "socket", "sdwan": "socket",
    "socket": "socket", "lan": "lan", "wifi": "wi-fi", "iot": "iot-ot", "ot": "iot-ot", "dem": "dem",
    "experience": "dem", "visibility": "visibility", "insight": "insights", "analytics": "insights",
    "performance": "optimization-performance", "global": "global-distribution", "pop": "global-distribution",
    "management": "unified-management", "policy": "consistent-policy-enforcement", "resilience": "scalable-and-resilient-protection",
    "automation": "autonomous-life-cycle-management", "lifecycle": "autonomous-life-cycle-management",
    "value": "business-value", "roi": "business-value", "support": "product-support", "sandbox": "sandbox-security-research",
    "malware": "sandbox-security-research", "casb": "cloud-app", "rbi": "internet", "edge": "support-all-edges",
    "shield": "threat-prevention", "security": "threat-prevention", "protection": "threat-prevention",
    "protect": "threat-prevention", "control": "consistent-policy-enforcement", "context": "insights",
    "networking": "network", "converged": "cato-sase-cloud-platform", "convergence": "cato-sase-cloud-platform",
    "world": "global-distribution", "backbone": "global-distribution", "simplicity": "unified-management",
    "speed": "optimization-performance", "detect": "detection-and-response", "response": "detection-and-response",
    # words sellers reach for that the official set has no picture of: the nearest honest one
    "vpn": "password-protected", "remote access": "mobile-laptop", "lock": "password-protected", "access": "password-protected",
    "encryption": "password-protected", "key": "password-protected", "mpls": "network", "circuit": "network",
    "router": "network", "link": "network", "store": "branch-hq", "stores": "branch-hq", "shop": "branch-hq",
    "retail": "branch-hq", "depot": "branch-hq", "warehouse": "branch-hq", "plant": "branch-hq", "factory": "branch-hq",
    "clinic": "branch-hq", "hospital": "branch-hq", "campus": "branch-hq", "attacker": "sandbox-security-research",
    "attackers": "sandbox-security-research", "attack": "sandbox-security-research", "hacker": "sandbox-security-research",
    "adversary": "sandbox-security-research", "ransomware": "sandbox-security-research",
    "phishing": "sandbox-security-research", "threat actor": "sandbox-security-research", "home": "wfh",
    "gateway": "internet", "browser": "internet", "partner": "users", "team": "users", "customer": "users",
    "cost": "business-value", "savings": "business-value", "budget": "business-value", "scale": "scalable-and-resilient-protection",
    "monitoring": "visibility", "alert": "detection-and-response", "alerts": "detection-and-response",
    "incident": "detection-and-response", "ai agents": "ai-driven", "agents": "ai-driven", "copilot": "ai-driven",
    "model": "ai-driven", "prompt": "ai-driven", "server": "cloud-dc", "workload": "cloud-dc", "laptops": "mobile-laptop",
    "phone": "mobile-user", "device": "mobile-byod", "devices": "mobile-byod", "printer": "iot-ot", "camera": "iot-ot",
    "sensor": "iot-ot",
}



@lru_cache(maxsize=1)
def index() -> list[dict]:
    return json.loads((ICONS / "index.json").read_text())


def names(variant: str = "dark") -> list[str]:
    return sorted({r["name"] for r in index() if r["variant"] == SOURCE_VARIANT.get(variant, variant)})


def find(query: str, variant: str = "dark") -> str | None:
    """Best icon name for a concept ('ZTNA', 'branch offices', 'AI agents' ...)."""
    q = query.lower().strip()
    avail = set(names(variant))
    if q in avail:
        return q
    for k in sorted(SYNONYMS, key=len, reverse=True):
        if re.search(rf"\b{re.escape(k)}\b", q) and SYNONYMS[k] in avail:
            return SYNONYMS[k]
    words = set(re.findall(r"[a-z]+", q))
    best, score = None, 0
    for n in avail:
        s = len(words & set(n.split("-")))
        if s > score:
            best, score = n, s
    return best


def brand_svg(svg: str, surface: str) -> str:
    """Recolour to the Brand Hub palette and drop Office theme-aware classes.

    The template's SVGs carry classes like 'MsftOfcThm_Background1_Stroke_v2'; PowerPoint
    repaints those with the slide theme's Background 1 - black on the Cato Dark master -
    which made white outline icons invisible. Explicit colours are kept instead."""
    svg = re.sub(r'\sclass="MsftOfcThm_[^"]*"', "", svg)
    svg = re.sub(r"<style>[^<]*MsftOfcThm[^<]*</style>", "", svg)
    for a, b in RECOLOR[surface].items():
        svg = re.sub(f"#{a}", f"#{b}", svg, flags=re.I)
    return svg


# The official icons come in three colour families (white outlines, mint two-tone, threat red) and the two-tone ones
# hide their own construction lines behind cover shapes filled with the template's background colour. Set side by
# side in one row the families read as three icon sets, and on any surface but the template's own black or white
# the cover shapes show as black (or white) blobs. A deck therefore draws every icon in one ink, with the cover
# shapes in the colour of whatever the icon sits on (1.26). `meta.icons: official` keeps the official colours.
COVER = {"dark": ("152A26",), "light": ("FFFFFF", "EFEFF0", "F6F6F7", "F7F7F7")}


def matched_svg(svg: str, src_variant: str, ink: str, cover: str) -> str:
    """The icon in one ink; its cover shapes take the colour of the surface under it."""
    svg = re.sub(r'\sclass="MsftOfcThm_[^"]*"', "", svg)
    svg = re.sub(r"<style>[^<]*MsftOfcThm[^<]*</style>", "", svg)
    covers = COVER[src_variant]
    svg = re.sub(r"#([0-9a-fA-F]{6})\b", lambda m: "#" + (cover if m.group(1).upper() in covers else ink), svg)
    return even_weight(svg)


def even_weight(svg: str) -> str:
    """One line weight across the set. The official icons are two families: glyphs drawn on a 24-unit box with
    lines 3.6% of the box wide, and illustrations on a 64-72 unit box whose lines are a quarter of that. Side by
    side at 0.5in the fine ones fade to a dim trace beside the heavy ones (the 2.0 review: "Firewall nearly
    disappears beside its neighbours"). Each icon's heaviest line is brought up to the glyph weight and no line is
    left thinner than 2% of the box. Icons made of hundreds of strokes (the dotted world map) are left alone."""
    vb = re.search(r'viewBox="([^"]+)"', svg)
    try:
        box = float(vb.group(1).replace(",", " ").split()[2]) if vb else float(re.search(r'\bwidth="([\d.]+)', svg).group(1))
    except (AttributeError, IndexError, ValueError):
        return svg
    widths = [float(x) for x in re.findall(r'stroke-width="([\d.]+)"', svg)]
    if not widths or len(widths) > 60 or box <= 0:
        return svg
    k = max(1.0, 0.032 * box / max(widths))
    floor = 0.02 * box
    return re.sub(r'stroke-width="([\d.]+)"', lambda m: f'stroke-width="{max(float(m.group(1)) * k, floor):.3f}"', svg)


def icon_paths(name: str, surface: str, ink: str | None = None, cover: str | None = None) -> tuple[Path, Path]:

    """(png, svg) recoloured for the surface; generated on first use and cached. With `ink`, the icon is drawn in
    that one colour and its cover shapes in `cover`; with only `cover`, it keeps the official colours and its cover
    shapes take that colour."""
    src_variant = SOURCE_VARIANT[surface]
    rec = next((r for r in index() if r["name"] == name and r["variant"] == src_variant), None)
    if rec is None:
        rec = next((r for r in index() if r["name"] == name), None)
    if rec is None:
        raise KeyError(f"unknown icon {name!r}; try cps.compose.icons.find()")
    ink, cover = (ink or "").upper() or None, (cover or "").upper() or None
    # "w2": the one-ink icons since their line weights were evened (2.0); earlier caches are simply not read
    out = BRANDED / (f"one-{ink}-on-{cover}-w2" if ink else (f"{surface}-on-{cover}" if cover else surface))
    svg_out, png_out = out / f"{name}.svg", out / f"{name}.png"
    if not svg_out.exists() or not png_out.exists():
        out.mkdir(parents=True, exist_ok=True)
        raw = (ICONS / rec["svg"]).read_text()
        if ink:
            svg = matched_svg(raw, rec["variant"], ink, cover or ("000000" if src_variant == "dark" else "FFFFFF"))
        else:
            if cover:
                raw = re.sub("|".join(f"#{c}" for c in COVER[rec["variant"]]), f"#{cover}", raw, flags=re.I)
            svg = brand_svg(raw, surface)

        svg_out.write_text(svg)
        import cairosvg
        cairosvg.svg2png(bytestring=svg.encode(), write_to=str(png_out), output_width=512, output_height=512)
    return png_out, svg_out
