"""Build the studio's world geometry from the licensed map bundle (29_Maps, World_maps.pptx).

    python -m cps.analyse.maps build WORLD_MAPS_PPTX OUT_JSON

The bundle's world map is drawn in an isotropic Mercator projection (fitted against
continental extremes to ~0.01in). Every country freeform is flattened, inverse-projected
to longitude/latitude, simplified (Douglas-Peucker) and named by the capital it contains,
so the studio can re-project it (any crop, any projection) and place sites by lat/lon.
"""
from __future__ import annotations

import json
import math
import re
import sys
import zipfile
from pathlib import Path

E = 914400
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}


def _parser():
    from lxml import etree
    return etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True)


def _bez(p0, p1, p2, p3, n=6):
    out = []
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        out.append((mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
                    mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _xf(el):
    x = el.find("a:off", NS), el.find("a:ext", NS), el.find("a:chOff", NS), el.find("a:chExt", NS)
    return [None if v is None else (int(v.get("x", v.get("cx", 0))), int(v.get("y", v.get("cy", 0)))) for v in x], \
        el.get("flipH") == "1", el.get("flipV") == "1", int(el.get("rot", "0") or 0)


def shapes(slide_xml: bytes) -> list[dict]:
    """Every custGeom shape on a slide as polygons in slide inches (group transforms applied)."""
    from lxml import etree
    root = etree.fromstring(slide_xml, _parser())
    tree = root.find("p:cSld/p:spTree", NS)
    out = []

    def walk(node, tf):
        for el in node:
            tag = el.tag.split("}")[-1]
            if tag == "grpSp":
                xf = el.find("p:grpSpPr/a:xfrm", NS)
                (off, ext, choff, chext), fh, fv, rot = _xf(xf)
                def g(pt, off=off, ext=ext, choff=choff, chext=chext, fh=fh, fv=fv, parent=tf):
                    sx = ext[0] / chext[0] if chext[0] else 1
                    sy = ext[1] / chext[1] if chext[1] else 1
                    x = (pt[0] - choff[0]) * sx
                    y = (pt[1] - choff[1]) * sy
                    if fh:
                        x = ext[0] - x
                    if fv:
                        y = ext[1] - y
                    return parent((off[0] + x, off[1] + y))
                walk(el, g)
            elif tag == "sp":
                cg = el.find(".//a:custGeom", NS)
                xf = el.find("p:spPr/a:xfrm", NS)
                if cg is None or xf is None:
                    continue
                (off, ext, _, _), fh, fv, rot = _xf(xf)
                name = el.find(".//p:cNvPr", NS).get("name")
                polys = []
                for path in cg.iter("{%s}path" % NS["a"]):
                    pw = int(path.get("w", ext[0]) or ext[0]) or 1
                    ph = int(path.get("h", ext[1]) or ext[1]) or 1

                    def m(pt, pw=pw, ph=ph):
                        x = pt[0] * ext[0] / pw
                        y = pt[1] * ext[1] / ph
                        if fh:
                            x = ext[0] - x
                        if fv:
                            y = ext[1] - y
                        X, Y = tf((off[0] + x, off[1] + y))
                        return X / E, Y / E
                    cur, ring = None, []
                    for cmd in path:
                        c = cmd.tag.split("}")[-1]
                        pts = [(int(p.get("x")), int(p.get("y"))) for p in cmd.findall("a:pt", NS)]
                        if c == "moveTo":
                            if len(ring) > 2:
                                polys.append(ring)
                            cur = m(pts[0])
                            ring = [cur]
                        elif c == "lnTo":
                            cur = m(pts[0])
                            ring.append(cur)
                        elif c == "cubicBezTo" and cur is not None:
                            p1, p2, p3 = (m(p) for p in pts)
                            ring.extend(_bez(cur, p1, p2, p3))
                            cur = p3
                        elif c == "close":
                            if len(ring) > 2:
                                polys.append(ring)
                            ring = []
                    if len(ring) > 2:
                        polys.append(ring)
                if rot:
                    cx, cy = (off[0] + ext[0] / 2), (off[1] + ext[1] / 2)
                    X0, Y0 = tf((cx, cy))
                    X0, Y0 = X0 / E, Y0 / E
                    a = math.radians(rot / 60000)
                    polys = [[(X0 + (x - X0) * math.cos(a) - (y - Y0) * math.sin(a),
                               Y0 + (x - X0) * math.sin(a) + (y - Y0) * math.cos(a)) for x, y in r] for r in polys]
                out.append({"name": name, "polys": polys})
    walk(tree, lambda p: p)
    return out


# Mercator frame of the bundle's country map (World_maps.pptx slide 1), fitted to the extremes of
# Greenland, Canada, Brazil, China and Argentina: residuals <= 0.05in (< 1 degree).
FRAME = {"s": 1.7699741533638895, "ox": 5.86256526757702, "oy": 5.355941136060924}


def inverse(x: float, y: float, f=FRAME) -> tuple[float, float]:
    lon = math.degrees((x - f["ox"]) / f["s"])
    lat = math.degrees(2 * math.atan(math.exp((f["oy"] - y) / f["s"])) - math.pi / 2)
    return lon, lat


def inside(pt, ring) -> bool:
    x, y = pt
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def simplify(ring, tol):
    """Douglas-Peucker on a ring; a closed ring is split at its farthest point first (its chord is zero)."""
    if len(ring) < 5:
        return ring
    if ring[0] == ring[-1]:
        far = max(range(len(ring)), key=lambda i: math.hypot(ring[i][0] - ring[0][0], ring[i][1] - ring[0][1]))
        if far == 0:
            return ring[:1]
        return _dp(ring[:far + 1], tol)[:-1] + _dp(ring[far:], tol)
    return _dp(ring, tol)


def _dp(ring, tol):
    if len(ring) < 3:
        return ring
    keep = [False] * len(ring)
    keep[0] = keep[-1] = True
    stack = [(0, len(ring) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = ring[a], ring[b]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1e-12
        best, idx = -1, None
        for i in range(a + 1, b):
            x0, y0 = ring[i]
            d = abs(dy * x0 - dx * y0 + x2 * y1 - y2 * x1) / L
            if d > best:
                best, idx = d, i
        if idx is not None and best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(ring, keep) if k]


def ring_area(r) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]))) / 2


def _extremes(c):
    xs = [p[0] for r in c["rings"] for p in r]
    ys = [p[1] for r in c["rings"] for p in r]
    return {"W": min(xs), "E": max(xs), "S": min(ys), "N": max(ys)}, (sum(xs) / len(xs), sum(ys) / len(ys))


def correct(countries: dict, other: list, control_csv: Path, sigma: float = 14.0) -> dict:
    """Move every vertex by a smooth drift field measured at known country extents (Gaussian-weighted,
    falling back to the global median far from any control). Returns before/after error statistics."""
    import csv
    import statistics
    rows = [r for r in csv.DictReader(l for l in open(control_csv) if not l.startswith("#"))]
    ctrl = {"lon": [], "lat": []}
    for r in rows:
        c = countries.get(r["iso2"])
        if not c:
            continue
        ext, (cx, cy) = _extremes(c)
        truth = float(r["value"])
        d = ext[r["side"]] - truth
        if abs(d) > 3:            # wrong or partial shape (islands drawn apart): not a control
            continue
        if r["side"] in "WE":
            ctrl["lon"].append((truth, cy, d, r))
        else:
            ctrl["lat"].append((cx, truth, d, r))

    def field(lon, lat, pts, med):
        num = den = 0.0
        for x, y, d, _ in pts:
            w = math.exp(-((lon - x) ** 2 + (lat - y) ** 2) / sigma ** 2)
            num += w * d
            den += w
        k = 0.05     # pull toward the median where controls are sparse
        return (num + k * med) / (den + k)

    med = {a: statistics.median(d for *_, d, _ in ctrl[a]) for a in ctrl}

    def fix(lon, lat):
        return (round(lon - field(lon, lat, ctrl["lon"], med["lon"]), 2),
                round(lat - field(lon, lat, ctrl["lat"], med["lat"]), 2))

    before = [abs(d) for a in ctrl for *_, d, _ in ctrl[a]]
    for c in list(countries.values()) + other:
        c["rings"] = [[fix(lo, la) for lo, la in r] for r in c["rings"]]
    after = []
    for a in ctrl:
        for *_, d, r in ctrl[a]:
            ext, _ = _extremes(countries[r["iso2"]])
            after.append(abs(ext[r["side"]] - float(r["value"])))
    stats = {"controls": len(before), "median_lon": round(med["lon"], 2), "median_lat": round(med["lat"], 2),
             "mean_err_before": round(sum(before) / len(before), 2), "max_err_before": round(max(before), 2),
             "mean_err_after": round(sum(after) / len(after), 2), "max_err_after": round(max(after), 2)}
    print("drift correction:", stats)
    return stats


def anchor(countries: dict, other: list, cities_csv: Path, sigma: float = 2.2, margin: float = 0.1, rounds: int = 4) -> dict:
    """Second, local pass: every city in the table anchors the map. A city already inside its country holds the
    geometry around it (lightly); a coastal city left in the sea pulls its coast out to just past it. A tight
    Gaussian keeps each fix local (fixing Mumbai does not move Karachi); a few rounds settle it."""
    import csv
    rows = [r for r in csv.DictReader(open(cities_csv)) if r["iso2"] in countries]

    def one_round():
        pts = []
        for r in rows:
            c = countries[r["iso2"]]
            lon, lat = float(r["lon"]), float(r["lat"])
            if any(inside((lon, lat), ring) for ring in c["rings"]):
                pts.append((lon, lat, 0.0, 0.0, 0.25))
                continue
            d, (x, y) = min(((math.hypot(x - lon, y - lat), (x, y)) for ring in c["rings"] for x, y in ring),
                            key=lambda t: t[0])
            if d > 1.5:                              # not a coastal drift: leave it
                continue
            k = (d + margin) / max(d, 1e-6)
            pts.append((lon, lat, (lon - x) * k, (lat - y) * k, 1.0))
        pulls = [p for p in pts if p[2] or p[3]]
        if not pulls:
            return 0

        def shift(lon, lat):
            sx = sy = den = 0.0
            for x, y, dx, dy, wt in pts:
                dd = (lon - x) ** 2 + (lat - y) ** 2
                if dd > 9 * sigma * sigma:
                    continue
                w = wt * math.exp(-dd / sigma ** 2)
                sx, sy, den = sx + w * dx, sy + w * dy, den + w
            return (sx / (den + 0.05), sy / (den + 0.05)) if den else (0.0, 0.0)

        for c in list(countries.values()) + other:
            c["rings"] = [[(round(lo + d[0], 3), round(la + d[1], 3)) for lo, la in ring for d in [shift(lo, la)]]
                          for ring in c["rings"]]
        return len(pulls)

    pulled = [one_round() for _ in range(rounds)]
    for c in list(countries.values()) + other:
        c["rings"] = [[(round(lo, 2), round(la, 2)) for lo, la in ring] for ring in c["rings"]]
    outside = [r["name"] for r in rows if not any(inside((float(r["lon"]), float(r["lat"])), ring)
                                                  for ring in countries[r["iso2"]]["rings"])]
    stats = {"anchors": len(rows), "pulled_per_round": pulled, "cities_outside_after": outside}
    print("city anchors:", stats)
    return stats


def centroid(g):
    r = max(g["rings"], key=ring_area)
    return sum(x for x, _ in r) / len(r), sum(y for _, y in r) / len(r)


def build(pptx: Path, out: Path, countries_csv: Path, tol: float = 0.06, min_area: float = 0.02) -> dict:
    import csv
    z = zipfile.ZipFile(pptx)
    sh = shapes(z.read("ppt/slides/slide1.xml"))
    geo = []
    for s in sh:
        rings = []
        for r in s["polys"]:
            g = [inverse(x, y) for x, y in r]
            g = simplify(g + [g[0]], tol)[:-1]
            if len(g) >= 3 and ring_area(g) >= min_area:
                rings.append([(round(lo, 2), round(la, 2)) for lo, la in g])
        if rings:
            geo.append({"name": s["name"], "rings": rings, "area": sum(ring_area(r) for r in rings)})
    table = list(csv.DictReader(open(countries_csv)))
    owner: dict[int, dict] = {}
    pending, missing, clashes = [], [], []
    # pass 1: every label inside a shape bids for the smallest shape containing it; a shape goes to the
    # bidder nearest its centroid (Saudi Arabia, not Bahrain, whose label falls inside the Saudi shape)
    bids: dict[int, list] = {}
    for row in table:
        pt = (float(row["lon"]), float(row["lat"]))
        hit = [i for i, g in enumerate(geo) if any(inside(pt, r) for r in g["rings"])]
        if hit:
            bids.setdefault(min(hit, key=lambda k: geo[k]["area"]), []).append(row)
        else:
            pending.append(row)
    for i, rows in bids.items():
        cx, cy = centroid(geo[i])
        rows.sort(key=lambda r: math.hypot(float(r["lon"]) - cx, float(r["lat"]) - cy))
        owner[i] = rows[0]
        for r in rows[1:]:
            clashes.append((rows[0]["iso2"], r["iso2"]))
            pending.append(r)
    # pass 2: small or coastal countries take the nearest shape nobody owns (within 1.2 degrees),
    # assigned globally nearest-first so a tiny neighbour never takes a shape another label sits on
    cands = []
    for row in pending:
        pt = (float(row["lon"]), float(row["lat"]))
        for i, g in enumerate(geo):
            if i in owner:
                continue
            d = min(math.hypot(pt[0] - x, pt[1] - y) for r in g["rings"] for x, y in r)
            if any(inside(pt, r) for r in g["rings"]):
                d = 0.0
            if d <= 1.2:
                cands.append((d, row["iso2"], i, row))
    placed = set()
    for d, iso, i, row in sorted(cands, key=lambda c: c[0]):
        if iso in placed or i in owner:
            continue
        owner[i] = row
        placed.add(iso)
        cx, cy = centroid(geo[i])
        print(f"  nearest: {iso} -> shape {i} ({geo[i]['area']:.2f} sq deg at {cx:.1f},{cy:.1f}; {d:.2f} deg away)")
    missing = [r["iso2"] for r in pending if r["iso2"] not in placed]
    countries, other = {}, []
    for i, g in enumerate(geo):
        r = owner.get(i)
        if r is None:
            other.append({"rings": g["rings"]})
        elif r["iso2"] in countries:
            countries[r["iso2"]]["rings"] += g["rings"]
        else:
            countries[r["iso2"]] = {"name": r["name"], "region": r["region"], "area": r["area"],
                                    "label": [float(r["lon"]), float(r["lat"])], "rings": g["rings"]}
    # unnamed shapes: drop exact duplicates of a named shape (the template repeats some freeforms), and
    # give the rest to the one country whose label point they contain or whose body holds their centroid
    def sig(g):
        cx, cy = centroid(g)
        return round(cx, 1), round(cy, 1), round(sum(ring_area(r) for r in g["rings"]), 0)
    named_sigs = {sig(c) for c in countries.values()}
    keep = []
    for o in other:
        if sig(o) in named_sigs:
            continue
        labels = [iso for iso, c in countries.items() if any(inside(tuple(c["label"]), r) for r in o["rings"])]
        host = None
        if len(labels) == 1:
            host = labels[0]
        else:
            cxy = centroid(o)
            hosts = [iso for iso, c in countries.items() if any(inside(cxy, r) for r in c["rings"])]
            host = hosts[0] if len(hosts) == 1 else None
        if host:
            countries[host]["rings"] += o["rings"]
        else:
            keep.append(o)
    other[:] = keep
    corr = correct(countries, other, Path(countries_csv).with_name("control.csv"))
    # composite countries the template draws in parts (Australian states, New Zealand's islands, Hawaii,
    # Papua New Guinea's provinces, the Galapagos, Kaliningrad)
    for iso, (w, e, so, n) in {"AU": (112, 154.5, -44.5, -9.5), "NZ": (165.5, 179.5, -48, -33.5),
                               "US": (-161, -154, 18.5, 22.5), "PG": (140.9, 157, -12, -1),
                               "EC": (-92.5, -89, -1.6, 0.8), "RU": (19.4, 23, 54.2, 55.4)}.items():
        keep = []
        for o in other:
            cx, cy = centroid(o)
            if w <= cx <= e and so <= cy <= n:
                countries[iso]["rings"] += o["rings"]
            else:
                keep.append(o)
        other[:] = keep
    corr["anchors"] = anchor(countries, other, Path(countries_csv).with_name("cities.csv"))
    res = {"source": "29_Maps/World_maps.pptx slide 1 (licensed Infografity bundle), inverse Mercator, drift-corrected",
           "frame": FRAME, "tolerance_deg": tol, "correction": corr, "countries": countries, "other": other}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, separators=(",", ":")))
    print(f"{len(countries)} countries named, {len(other)} unnamed shapes, too small to draw {missing}, label clashes {clashes}")
    print(f"{sum(len(r) for c in countries.values() for r in c['rings']) + sum(len(r) for o in other for r in o['rings'])} "
          f"points, {out.stat().st_size // 1024} KB")
    return res


if __name__ == "__main__":
    if sys.argv[1] == "build":
        here = Path(__file__).resolve().parents[3]
        build(Path(sys.argv[2]), Path(sys.argv[3]), here / "assets/geo/countries.csv")
