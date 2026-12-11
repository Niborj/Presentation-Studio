"""Real geography for maps: countries, regions, cities, projection, clipping and freeform paths.

The world geometry (`assets/geo/world.json`) comes from the licensed map bundle studied in
references/infographic-study.md: 172 named countries in true longitude/latitude (drift-corrected to
about 0.15 degrees), so a slide can crop any region, re-project it and put sites where they really are.
Everything drawn from it is native: each country is one editable freeform, dotted land is one freeform
of tiny circles, markers are shapes.
"""
from __future__ import annotations

import csv
import json
import math
from functools import lru_cache

from ..core import ASSETS, emu

GEO = ASSETS / "geo"

# (west, east, south, north) in degrees; the world view keeps Chukotka (lon > 180) and drops Antarctica
VIEWS = {
    "world": (-169, 191, -56, 78),
    "europe": (-25, 42, 34, 71.5),
    "emea": (-26, 62, -36, 71.5),
    "americas": (-168, -32, -56, 72),
    "north_america": (-168, -52, 13, 72),
    "latin_america": (-118, -33, -56, 33),
    "apac": (62, 180, -48, 52),
    "asia": (26, 148, -11, 56),
    "middle_east": (24, 64, 11, 42.5),
    "africa": (-19, 55, -36, 38),
    "oceania": (110, 180, -48, -5),
}
REGION_NAMES = {"emea": "EMEA", "americas": "Americas", "apac": "APAC"}


@lru_cache(maxsize=1)
def world() -> dict:
    return json.loads((GEO / "world.json").read_text())


@lru_cache(maxsize=1)
def countries_table() -> dict:
    return {r["iso2"]: r for r in csv.DictReader(open(GEO / "countries.csv"))}


@lru_cache(maxsize=1)
def cities() -> dict:
    return {r["name"].lower(): (float(r["lat"]), float(r["lon"]), r["iso2"]) for r in csv.DictReader(open(GEO / "cities.csv"))}


def _norm(s: str) -> str:
    return " ".join(str(s).lower().replace("-", " ").replace("_", " ").split())


def resolve_countries(names) -> list[str]:
    """ISO codes for a mix of ISO codes, country names, regions (EMEA, APAC, Americas) and areas
    (Europe, Latin America, Middle East, Africa ...). Unknown names are returned with a leading '?'."""
    tab = countries_table()
    by_name = {_norm(r["name"]): iso for iso, r in tab.items()}
    aliases = {"uk": "GB", "usa": "US", "united states of america": "US", "america": "US", "uae": "AE", "korea": "KR",
               "holland": "NL", "czech republic": "CZ", "turkiye": "TR", "ivory coast": "CI", "russia": "RU"}
    out = []
    for n in names or []:
        k = _norm(n)
        if k.upper() in tab and len(k) == 2:
            out.append(k.upper())
        elif k in by_name:
            out.append(by_name[k])
        elif k in aliases:
            out.append(aliases[k])
        elif k in ("emea", "apac", "americas"):
            out += [iso for iso, r in tab.items() if r["region"].lower() == k]
        elif any(_norm(r["area"]) == k for r in tab.values()):
            out += [iso for iso, r in tab.items() if _norm(r["area"]) == k]
        elif k == "north america":
            out += ["US", "CA", "MX", "GL"]
        else:
            out.append("?" + str(n))
    seen = set()
    return [x for x in out if not (x in seen or seen.add(x))]


def locate(site) -> tuple[float, float] | None:
    """(lat, lon) for a site given as {lat, lon}, {city}, a city name or 'lat,lon'."""
    if isinstance(site, dict):
        if "lat" in site and "lon" in site:
            return float(site["lat"]), float(site["lon"])
        site = site.get("city") or site.get("name") or ""
    s = str(site).strip()
    if "," in s:
        try:
            a, b = (float(v) for v in s.split(",")[:2])
            return a, b
        except ValueError:
            pass
    hit = cities().get(s.lower())
    if hit:
        return hit[0], hit[1]
    c = countries_table().get(s.upper()) or next((r for r in countries_table().values() if _norm(r["name"]) == _norm(s)), None)
    if c:
        return float(c["lat"]), float(c["lon"])
    return None


# ------------------------------------------------------------------ projection
def miller_y(lat: float) -> float:
    lat = max(-85.0, min(85.0, lat))
    return 1.25 * math.log(math.tan(math.pi / 4 + 0.4 * math.radians(lat)))


class Frame:
    """Maps lon/lat to slide inches for a view fitted into a box (Miller projection, aspect kept)."""

    def __init__(self, view: tuple[float, float, float, float], x: float, y: float, w: float, h: float,
                 align: str = "ctr"):
        self.view = view
        lw, le, ls, ln = view
        self.px0, self.px1 = math.radians(lw), math.radians(le)
        self.py0, self.py1 = miller_y(ls), miller_y(ln)
        bw, bh = self.px1 - self.px0, self.py1 - self.py0
        self.s = min(w / bw, h / bh)
        self.w, self.h = bw * self.s, bh * self.s
        self.x = x + (w - self.w) / 2 if align == "ctr" else (x + w - self.w if align == "r" else x)
        self.y = y + (h - self.h) / 2

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        return (self.x + (math.radians(lon) - self.px0) * self.s, self.y + (self.py1 - miller_y(lat)) * self.s)

    def contains(self, lon: float, lat: float, pad: float = 0.0) -> bool:
        x, y = self(lon, lat)
        return self.x - pad <= x <= self.x + self.w + pad and self.y - pad <= y <= self.y + self.h + pad

    @property
    def deg_per_in(self) -> float:
        return (self.view[1] - self.view[0]) / self.w


def to_aspect(view: tuple, aspect: float, limit: float = 1.6) -> tuple:
    """Widen (or deepen) a view so its projected shape matches the box: more geography instead of empty space.
    Grows at most `limit` times in one dimension, and never past the poles' crop or 360 degrees."""
    w, e, s, n = view
    pw = math.radians(e - w)
    ph = miller_y(n) - miller_y(s)
    if pw / max(ph, 1e-6) < aspect:
        grow = min(aspect * ph, pw * limit) - pw
        d = math.degrees(grow) / 2
        w, e = max(-180, w - d), min(195, e + d)
    else:
        target = min(pw / aspect, ph * limit)
        mid = (miller_y(s) + miller_y(n)) / 2
        inv = lambda y: math.degrees((math.atan(math.exp(y / 1.25)) - math.pi / 4) / 0.4)  # noqa: E731
        s, n = max(-56, inv(mid - target / 2)), min(80, inv(mid + target / 2))
    return (w, e, s, n)


def fit_view(points: list[tuple[float, float]], pad_deg: float = 6.0, aspect: float = 1.6) -> tuple:
    """A view around (lat, lon) points with padding, widened to roughly the box aspect."""
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    w, e = min(lons) - pad_deg, max(lons) + pad_deg
    s, n = max(-56, min(lats) - pad_deg), min(78, max(lats) + pad_deg)
    # widen the narrow dimension (in projected units) so small sets are not over-zoomed
    pw = math.radians(e - w)
    ph = miller_y(n) - miller_y(s)
    if pw / max(ph, 1e-6) < aspect:
        grow = (aspect * ph - pw) / 2
        w, e = w - math.degrees(grow), e + math.degrees(grow)
    else:
        need = pw / aspect - ph
        mid = (miller_y(s) + miller_y(n)) / 2
        lo, hi = mid - (ph + need) / 2, mid + (ph + need) / 2
        inv = lambda y: math.degrees((math.atan(math.exp(y / 1.25)) - math.pi / 4) / 0.4)  # noqa: E731
        s, n = max(-56, inv(lo)), min(78, inv(hi))
    if e - w < 25:
        mid = (w + e) / 2
        w, e = mid - 12.5, mid + 12.5
    return (max(-180, w), min(195, e), s, n)


# ------------------------------------------------------------------ geometry
def _clip(ring: list[tuple[float, float]], x0, y0, x1, y1) -> list[tuple[float, float]]:
    """Sutherland-Hodgman clip of a polygon to an axis-aligned rectangle (slide inches)."""
    def edge(pts, inside, cut):
        out = []
        for i, p in enumerate(pts):
            q = pts[i - 1]
            if inside(p):
                if not inside(q):
                    out.append(cut(q, p))
                out.append(p)
            elif inside(q):
                out.append(cut(q, p))
        return out

    def cx(v):
        return lambda a, b: (v, a[1] + (b[1] - a[1]) * (v - a[0]) / ((b[0] - a[0]) or 1e-12))

    def cy(v):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (v - a[1]) / ((b[1] - a[1]) or 1e-12), v)

    pts = ring
    for inside, cut in ((lambda p: p[0] >= x0, cx(x0)), (lambda p: p[0] <= x1, cx(x1)),
                        (lambda p: p[1] >= y0, cy(y0)), (lambda p: p[1] <= y1, cy(y1))):
        if not pts:
            break
        pts = edge(pts, inside, cut)
    return pts


def _simplify(pts, tol):
    from ..analyse.maps import simplify
    return simplify(pts, tol)


def project_rings(rings, fr: Frame, tol_in: float = 0.008, min_in2: float = 0.0004) -> list[list[tuple[float, float]]]:
    """Rings (lon/lat) -> clipped, simplified rings in slide inches; slivers smaller than min_in2 dropped."""
    out = []
    x0, y0, x1, y1 = fr.x, fr.y, fr.x + fr.w, fr.y + fr.h
    for r in rings:
        lons = [p[0] for p in r]
        if max(lons) < fr.view[0] - 2 or min(lons) > fr.view[1] + 2:
            continue
        pts = [fr(lo, la) for lo, la in r]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1:
            continue
        pts = _clip(pts, x0, y0, x1, y1)
        if len(pts) < 3:
            continue
        pts = _simplify(pts + [pts[0]], tol_in)[:-1]
        if len(pts) >= 3 and _area(pts) >= min_in2:
            out.append(pts)
    return out


def _area(r) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]))) / 2


def bbox(rings) -> tuple[float, float, float, float]:
    xs = [p[0] for r in rings for p in r]
    ys = [p[1] for r in rings for p in r]
    return min(xs), min(ys), max(xs), max(ys)


def path_xml(rings, box: tuple[float, float, float, float]) -> str:
    """One <a:path> holding every ring (subpaths), in EMU of the shape's own box."""
    x0, y0, x1, y1 = box
    W, H = max(1, emu(x1 - x0)), max(1, emu(y1 - y0))
    parts = []
    for r in rings:
        p0 = r[0]
        parts.append(f'<a:moveTo><a:pt x="{emu(p0[0] - x0)}" y="{emu(p0[1] - y0)}"/></a:moveTo>')
        parts.extend(f'<a:lnTo><a:pt x="{emu(x - x0)}" y="{emu(y - y0)}"/></a:lnTo>' for x, y in r[1:])
        parts.append("<a:close/>")
    return f'<a:path w="{W}" h="{H}">{"".join(parts)}</a:path>'


def lines_xml(rings, box: tuple[float, float, float, float], frame: tuple[float, float, float, float],
              eps: float = 0.004) -> str:
    """Coastlines and borders as open subpaths (no fill): the pen lifts wherever a ring runs along the frame's
    edge, so a cropped map never shows the straight cut where the view ends."""
    x0, y0, x1, y1 = box
    fx0, fy0, fx1, fy1 = frame
    W, H = max(1, emu(x1 - x0)), max(1, emu(y1 - y0))

    def on_edge(a, b):
        return ((abs(a[0] - fx0) < eps and abs(b[0] - fx0) < eps) or (abs(a[0] - fx1) < eps and abs(b[0] - fx1) < eps) or
                (abs(a[1] - fy0) < eps and abs(b[1] - fy0) < eps) or (abs(a[1] - fy1) < eps and abs(b[1] - fy1) < eps))

    parts = []
    for r in rings:
        pts = r + [r[0]]
        pen = False
        for a, b in zip(pts, pts[1:]):
            if on_edge(a, b):
                pen = False
                continue
            if not pen:
                parts.append(f'<a:moveTo><a:pt x="{emu(a[0] - x0)}" y="{emu(a[1] - y0)}"/></a:moveTo>')
                pen = True
            parts.append(f'<a:lnTo><a:pt x="{emu(b[0] - x0)}" y="{emu(b[1] - y0)}"/></a:lnTo>')
    return f'<a:path w="{W}" h="{H}" fill="none">{"".join(parts)}</a:path>'


def dots_xml(centres: list[tuple[float, float]], r: float, box: tuple[float, float, float, float]) -> str:
    """Many small circles as one path: moveTo + a full arcTo per dot."""
    x0, y0, x1, y1 = box
    W, H = max(1, emu(x1 - x0)), max(1, emu(y1 - y0))
    re = emu(r)
    parts = []
    for x, y in centres:
        parts.append(f'<a:moveTo><a:pt x="{emu(x - x0 + r)}" y="{emu(y - y0)}"/></a:moveTo>'
                     f'<a:arcTo wR="{re}" hR="{re}" stAng="0" swAng="21600000"/><a:close/>')
    return f'<a:path w="{W}" h="{H}">{"".join(parts)}</a:path>'


def inside(pt, ring) -> bool:
    x, y = pt
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def land_dots(shapes: dict[str, list], fr: Frame, pitch: float) -> dict[str, list[tuple[float, float]]]:
    """A halftone grid over the frame: each dot that falls on land, keyed by the country it falls in."""
    out: dict[str, list] = {}
    boxes = {k: [(bbox([r]), r) for r in rings] for k, rings in shapes.items() if rings}
    y = fr.y + pitch / 2
    row = 0
    while y < fr.y + fr.h:
        x = fr.x + pitch / 2 + (pitch / 2 if row % 2 else 0)
        while x < fr.x + fr.w:
            for k, rs in boxes.items():
                if any(b[0] <= x <= b[2] and b[1] <= y <= b[3] and inside((x, y), r) for b, r in rs):
                    out.setdefault(k, []).append((x, y))
                    break
            x += pitch
        y += pitch * 0.866
        row += 1
    return out
