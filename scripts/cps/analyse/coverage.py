"""Per-file coverage ledger for the Infographics + Vector study: every file in both bundles, how it was read and
where the findings are.

    python -m cps.analyse.coverage "<Reference Presentations>" <reference/library3>

Writes notes/COVERAGE.csv (one row per file) and notes/COVERAGE.md (totals, and the render check below).

The render check groups every PowerPoint slide by a strict design fingerprint (shape kinds, presets, boxes and the
freeform path data, not colour or text) and requires every group to have at least one slide rendered as itself.
The study's own dedup fingerprint ignored freeform paths, which merged 25 designs; those were rendered afterwards
(renders/_strict-unseen) and the check now proves it.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from .infographics import _slides, slug

REVIEW = {  # category -> catalogue
    "00": "g1", "01": "g1", "02": "g1", "03": "g1", "05": "g1", "10": "g1",
    "04": "g2", "06": "g2", "07": "g2", "09": "g2", "30": "g2", "31": "g2", "33": "g2",
    "08": "g3", "11": "g3", "14": "g3",
    "12": "g4", "13": "g4",
    "15": "g5", "16": "g5", "17": "g5", "18": "g5", "19": "g5", "20": "g5",
    "21": "g6", "22": "g6", "23": "g6", "24": "g6", "25": "g6", "28": "g6",
    "26": "g7", "27": "g7", "29": "g7", "32": "g7",
}
CHECKED_BY_HAND = {  # files read directly by the lead (not by a reviewer catalogue)
    "icons": "icon decks: the six Dark decks are pixel-identical (correlation 1.0 on all 10 pages), so are the six "
             "Light ones; ~500 glyph icons on tiles (rejected: official icons only)",
    "g5-vector": "SWOT / Strategy / Education / McKinsey / Agenda vector boards viewed by the lead (match their decks)",
    "medical-vector": "vector/sheet-30-Medical-01.png viewed by the lead: the deck's 12 designs on white (red/teal "
                      "pictorial objects, rejected; #7 stethoscope loop is the source of single_pass)",
}
EXTRA_RENDERS = {  # renders made during the coverage audit -> what the lead found there
    "_fingerprint-collisions": "7 cross-category matches viewed beside their twins: the same designs, recoloured",
    "_strict-unseen": "25 designs the dedup fingerprint merged, viewed: 24 calendar month grids (week start, grid "
                      "side) and one glass pie with a pulled-out quarter; nothing new to adopt",
}
STATED = {  # render sheets each catalogue's scope paragraph says it read (icon-deck renders excluded)
    "00": 4, "01": 6, "02": 8, "03": 7, "04": 11, "05": 6, "06": 10, "07": 3, "08": 10, "09": 2, "11": 17, "12": 23,
    "13": 13, "14": 5, "15": 4, "16": 5, "17": 6, "18": 15, "19": 2, "20": 6, "21": 7, "22": 4, "23": 3, "24": 7,
    "25": 35, "26": 21, "27": 10, "28": 4, "29": 15, "30": 2, "31": 2, "32": 7, "33": 4,
}
_RX = re.compile(rb'<(p:sp|p:pic|p:grpSp|p:graphicFrame|p:cxnSp)\b|prst="(\w+)"|<a:off x="(-?\d+)" y="(-?\d+)"/>'
                 rb'<a:ext cx="(\d+)" cy="(\d+)"|<a:pathLst>(.*?)</a:pathLst>', re.S)


def strict_skeleton(xml: bytes) -> str:
    """Design fingerprint including freeform paths: two slides match only if every shape and path matches."""
    toks = []
    for a, b, x, y, cx, cy, path in _RX.findall(xml):
        if a:
            toks.append(a.decode())
        elif b:
            toks.append(b.decode())
        elif path:
            toks.append(hashlib.md5(re.sub(rb"\s+", b"", path)).hexdigest()[:8])
        else:
            toks.append(f"{int(x) // 91440},{int(y) // 91440},{int(cx) // 91440},{int(cy) // 91440}")
    return hashlib.md5("|".join(toks).encode()).hexdigest()[:12]


def rendered_slides(lib: Path, decks: list[str]) -> set[tuple[str, int]]:
    """Every (deck, slide) that has its own PNG under renders/, whichever pass made it."""
    by_slug = {slug(d): d for d in decks}
    got = set()
    for p in (lib / "renders").rglob("*.png"):
        m = re.fullmatch(r"s(\d{3})", p.stem)
        if m and p.parent.name in by_slug:
            got.add((by_slug[p.parent.name], int(m[1])))
            continue
        m = re.fullmatch(r"(.+)-s(\d{3})", p.stem)
        if m and m[1] in by_slug:
            got.add((by_slug[m[1]], int(m[2])))
    return got


def main(src: Path, lib: Path) -> None:
    sk = json.loads((lib / "skeletons.json").read_text())
    kx = json.loads((lib / "keynote" / "index.json").read_text())
    vx = json.loads((lib / "vector" / "index.json").read_text())
    inf = src / "Infographics"
    decks = sorted(str(p.relative_to(inf)) for p in inf.rglob("*.pptx") if not p.name.startswith("~$"))
    rendered = rendered_slides(lib, decks)
    groups, design_of = defaultdict(list), {}
    for d in decks:
        z = zipfile.ZipFile(inf / d)
        for i, n in enumerate(_slides(z)):
            f = strict_skeleton(z.read(n))
            groups[f].append((d, i + 1))
            design_of[(d, i + 1)] = f
    seen = {f for f, members in groups.items() if any(m in rendered for m in members)}
    unseen = [f for f in groups if f not in seen]

    rows = []
    files = sorted(f for b in ("Infographics", "Vector") for f in (src / b).rglob("*"))
    for p in files:
        if not p.is_file() or p.name == ".DS_Store":
            continue
        rel = str(p.relative_to(src))
        top, rest = rel.split("/", 1)
        cat = rest.split("/")[0] if "/" in rest else ""
        num = cat[:2]
        ext = p.suffix.lower()
        kind, how, where = ext.lstrip("."), "", ""
        if top == "Infographics" and ext == ".pptx":
            n = len(sk["skeletons"].get(rest, []))
            if p.name.startswith("~$"):
                how, where = "Office lock file (owner file of an open deck), not a presentation", "-"
            else:
                own = sum(1 for i in range(1, n + 1) if (rest, i) in rendered)
                cover = sum(1 for i in range(1, n + 1) if design_of[(rest, i)] in seen)
                how = (f"scanned all {n} slides; {own} rendered as themselves, {cover - own} share their exact design "
                       f"(paths included) with a rendered slide" + ("" if cover == n else f"; {n - cover} NOT RENDERED"))
                where = (("lead: " + CHECKED_BY_HAND["icons"]) if "/Icons_[" in rest
                         else f"{REVIEW.get(num, '?')} catalogue; renders/{slug(rest)}/" if own
                         else f"{REVIEW.get(num, '?')} catalogue (designs rendered from a twin deck)")
        elif top == "Infographics" and ext == ".key":
            v = kx.get(rest, {})
            how = (f"Keynote export of all {v.get('slides', '?')} slides to PDF + contact sheets; transitions read over "
                   f"AppleScript; build effects decoded from .iwa")
            where = f"{'g8' if int(num or 0) <= 16 else 'g9'} Keynote review; keynote/{slug(rest)}/"
        elif top == "Vector" and ext == ".ai":
            v = vx["files"].get(rest, {})
            how = (f"{'Illustrator-native art decoded and drawn' if v.get('native') else 'PDF content rendered'}: "
                   f"{v.get('artboards', 0)} artboards")
            if num in ("15", "16", "17", "19", "20"):
                where = "lead: " + CHECKED_BY_HAND["g5-vector"]
            elif num == "30":
                where = "lead: " + CHECKED_BY_HAND["medical-vector"]
            else:
                where = (f"{REVIEW.get(num, '?')} catalogue; vector/sheet-"
                         f"{slug(rest.split('/')[0] if not rest.startswith('29_Maps') else '/'.join(rest.split('/')[:2]))}-*.png")
        elif top == "Vector" and ext == ".png":
            how, where = "viewed on flag contact sheets", "g7 catalogue (flags: rejected as off-palette symbols)"
        elif ext == ".xml":
            how, where = "parsed: theme colour scheme (12 colours)", "infographic-study.md (palettes are sequential ramps)"
        elif ext == ".pdf" and p.name == "Read_me.pdf":
            how, where = "text read: purchase note, fonts, colour-scheme install, Google Slides import", "infographic-study.md (licence)"
        elif ext == ".pdf":
            how, where = ("text and page viewed: a purchase note with links to Canva copies of the same templates "
                          "(external, not followed)"), "-"
        elif ext in (".png", ".psd"):
            how, where = "viewed (composites): 3D-rendered hands, pinch and hold poses, six tints", "rejected: 3D-rendered people"
        elif ext == ".xlsx":
            how, where = "read: a percentage drives a 10x10 grid of 1/0 cells feeding the linked waffle charts", "g1 catalogue (native waffle)"
        elif ext == ".mp4":
            how, where = "frames every 5 s viewed: editing the Excel-linked charts and relinking the waffles", "g1 catalogue (native charts)"
        elif ext in (".ttf", ".txt"):
            how, where = "font family Lexend Mega (SIL OFL) used by the Neobrutalism deck; licence text read", "not adopted: Archivo/Inter only"
        else:
            how, where = "listed", "-"
        rows.append({"bundle": top, "category": cat, "file": rest, "kind": kind, "how_read": how, "findings": where})

    out = lib / "notes"
    with open(out / "COVERAGE.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    by_kind = Counter((r["bundle"], r["kind"]) for r in rows)
    by_cat = defaultdict(Counter)
    for r in rows:
        by_cat[(r["bundle"], r["category"])][r["kind"]] += 1
    slides = sum(len(m) for m in groups.values())
    md = ["# Coverage ledger: every file in Infographics and Vector", "",
          f"{len(rows)} files. One row per file in `COVERAGE.csv` (how it was read, where the findings are).", "",
          "## Render check", "",
          f"- PowerPoint: {slides} slides in {len(decks)} decks, {len(groups)} distinct designs by the strict "
          f"fingerprint (freeform paths included). {len(rendered)} slides have their own render; "
          f"**{len(groups) - len(unseen)} of {len(groups)} designs have at least one rendered slide**"
          + (f"; NOT RENDERED: {len(unseen)}." if unseen else "."),
          f"- Keynote: {len(kx)} decks, {sum(v.get('slides', 0) for v in kx.values())} slides, every slide exported "
          f"(keynote/<deck>/ PDFs and sheets).",
          f"- Illustrator: {len(vx['files'])} files, {sum(v.get('artboards', 0) for v in vx['files'].values())} "
          f"artboards on {len(list((lib / 'vector').glob('sheet-*.png')))} sheets.", ""]
    md += [f"- `renders/{k}/`: {v}" for k, v in EXTRA_RENDERS.items()]
    on_disk = Counter(d.name[:2] for d in (lib / "renders").iterdir()
                      if d.is_dir() and "-Icons-" not in d.name and not d.name.startswith("_")
                      for _ in d.glob("sheet-*.png"))
    md += ["", "## Catalogue scope against the sheets on disk", "",
           "Each catalogue opens with the sheets its reviewer read. Icon-deck renders are left out (the lead read "
           "them), so are the audit renders above.", "",
           "| category | sheets on disk | catalogue says it read | catalogue | match |", "|---|---|---|---|---|"]
    for c in sorted(set(on_disk) | set(STATED)):
        md.append(f"| {c} | {on_disk.get(c, 0)} | {STATED.get(c, '-')} | {REVIEW.get(c, '-')} | "
                  f"{'yes' if on_disk.get(c, 0) == STATED.get(c) else 'NO'} |")
    md += ["", "## Files by kind", "", "| bundle | kind | files |", "|---|---|---|"]
    md += [f"| {b} | {k} | {n} |" for (b, k), n in sorted(by_kind.items())]
    md += ["", "## Files by category", "", "| bundle | category | files by kind | catalogue |", "|---|---|---|---|"]
    for (b, c), cnt in sorted(by_cat.items()):
        md.append(f"| {b} | {c or '-'} | {', '.join(f'{k} {n}' for k, n in sorted(cnt.items()))} | "
                  f"{REVIEW.get(c[:2], '-') if c else '-'} |")
    unread = [r for r in rows if r["how_read"] == "listed"]
    md += ["", f"Files only listed (no content to read): {len(unread)}" + (": " + ", ".join(r['file'] for r in unread) if unread else ".")]
    (out / "COVERAGE.md").write_text("\n".join(md) + "\n")
    print(len(rows), "files;", len(unread), "only listed;", len(groups), "designs;", len(unseen), "not rendered")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
