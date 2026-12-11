"""Structural validation of a .pptx package.

Checks that matter for PowerPoint actually opening the file and playing it:
content types, relationships, well-formed XML, slide child order, animation
target integrity, build lists, Morph pairing, fonts and images."""
from __future__ import annotations

import posixpath
import re
import zipfile
from collections import Counter
from pathlib import Path

from lxml import etree

from .result import Check

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
SLD_ORDER = ["cSld", "clrMapOvr", "transition", "AlternateContent", "timing", "extLst"]
PARSER = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True)


def _xml(z, name):
    return etree.fromstring(z.read(name), PARSER)


def _rels_path(part: str) -> str:
    d, f = posixpath.split(part)
    return posixpath.join(d, "_rels", f + ".rels")


def _resolve(part: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), target))


def slide_parts(z) -> list[str]:
    pres = _xml(z, "ppt/presentation.xml")
    rels = _xml(z, "ppt/_rels/presentation.xml.rels")
    rmap = {r.get("Id"): r.get("Target") for r in rels}
    return [_resolve("ppt/presentation.xml", rmap[s.get(f"{{{R}}}id")]) for s in pres.iter(f"{{{P}}}sldId")]


def check_package(path: Path, expect_masters: int = 2) -> list[Check]:
    out: list[Check] = []
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile as e:
        return [Check("package.zip", "fail", f"not a zip: {e}")]
    names = set(z.namelist())
    # content types
    ct = _xml(z, "[Content_Types].xml")
    defaults = {d.get("Extension").lower() for d in ct if d.tag.endswith("Default")}
    overrides = {o.get("PartName").lstrip("/") for o in ct if o.tag.endswith("Override")}
    missing_ct = [n for n in names if not n.endswith("/") and n != "[Content_Types].xml"
                  and n not in overrides and n.rsplit(".", 1)[-1].lower() not in defaults]
    out.append(Check("package.content_types", "fail" if missing_ct else "pass",
                     f"{len(missing_ct)} parts without a content type" if missing_ct else "every part has a content type",
                     missing_ct[:10]))
    dangling_ct = [o for o in overrides if o not in names]
    if dangling_ct:
        out.append(Check("package.content_type_overrides", "warn", f"{len(dangling_ct)} overrides for missing parts", dangling_ct[:10]))
    # XML well-formedness + relationships
    bad_xml, broken = [], []
    for n in names:
        if n.endswith((".xml", ".rels")):
            try:
                _xml(z, n)
            except etree.XMLSyntaxError as e:
                bad_xml.append(f"{n}: {e}")
        if n.endswith(".rels"):
            src = n.replace("_rels/", "").removesuffix(".rels")
            for r in _xml(z, n):
                if r.get("TargetMode") == "External":
                    continue
                tgt = _resolve(src, r.get("Target"))
                if tgt not in names:
                    broken.append(f"{n} -> {r.get('Target')}")
    out.append(Check("package.xml", "fail" if bad_xml else "pass", f"{len(bad_xml)} malformed parts" if bad_xml else "all XML parts parse", bad_xml[:5]))
    out.append(Check("package.relationships", "fail" if broken else "pass",
                     f"{len(broken)} broken relationships" if broken else "all internal relationships resolve", broken[:10]))
    # masters/layouts
    masters = [n for n in names if re.match(r"ppt/slideMasters/slideMaster\d+\.xml$", n)]
    layouts = [n for n in names if re.match(r"ppt/slideLayouts/slideLayout\d+\.xml$", n)]
    out.append(Check("package.masters", "pass" if len(masters) == expect_masters else "warn",
                     f"{len(masters)} masters, {len(layouts)} layouts (Cato Light/Dark brand masters)"))
    # slides
    slides = slide_parts(z)
    order_issues, timing_issues, morph_issues, svg_issues = [], [], [], []
    prev_names: set[str] = set()
    for i, sp in enumerate(slides, 1):
        root = _xml(z, sp)
        kids = [etree.QName(c).localname for c in root]
        idx = [SLD_ORDER.index(k) for k in kids if k in SLD_ORDER]
        if idx != sorted(idx):
            order_issues.append(f"slide {i}: {kids}")
        ids = Counter(c.get("id") for c in root.iter(f"{{{P}}}cNvPr"))
        dup = [k for k, v in ids.items() if v > 1]
        if dup:
            timing_issues.append(f"slide {i}: duplicate shape ids {dup}")
        sp_ids = {c.get("id") for c in root.iter(f"{{{P}}}cNvPr")}
        text_sp_ids = {sp_.find(f"{{{P}}}nvSpPr/{{{P}}}cNvPr").get("id") for sp_ in root.iter(f"{{{P}}}sp")
                       if sp_.find(f"{{{P}}}nvSpPr/{{{P}}}cNvPr") is not None}
        from ..animate.engine import slide_timing
        timing = slide_timing(root)
        if timing is not None:
            ctn = Counter(c.get("id") for c in timing.iter(f"{{{P}}}cTn"))
            if any(v > 1 for v in ctn.values()):
                timing_issues.append(f"slide {i}: duplicate timing node ids")
            targets = {t.get("spid") for t in timing.iter(f"{{{P}}}spTgt")}
            missing = targets - sp_ids
            if missing:
                timing_issues.append(f"slide {i}: animation targets missing shapes {sorted(missing)}")
            used = set()
            for c in timing.iter(f"{{{P}}}cTn"):
                if c.get("presetClass"):
                    for t in c.iter(f"{{{P}}}spTgt"):
                        used.add((t.get("spid"), c.get("grpId")))
            blds = {(b.get("spid"), b.get("grpId")) for b in timing.iter(f"{{{P}}}bldP")}
            blds |= {(b.get("spid"), b.get("grpId")) for b in timing.iter(f"{{{P}}}bldGraphic")}
            for b in timing.iter(f"{{{P}}}bldP"):
                if b.get("spid") not in text_sp_ids:
                    timing_issues.append(f"slide {i}: bldP for non-shape {b.get('spid')}")
            need = {u for u in used if u[0] in text_sp_ids}
            if need - blds:
                timing_issues.append(f"slide {i}: animated shapes without build entries {sorted(need - blds)[:5]}")
        names_here = {c.get("name") for c in root.iter(f"{{{P}}}cNvPr") if (c.get("name") or "").startswith("!!")}
        if root.find(f".//{{{MC}}}AlternateContent//{{http://schemas.microsoft.com/office/powerpoint/2015/09/main}}morph") is not None:
            if i == 1:
                morph_issues.append("slide 1 has a Morph transition but no previous slide")
            elif not names_here & prev_names:
                morph_issues.append(f"slide {i}: Morph without a forced pair ('!!' names) shared with slide {i - 1} - "
                                    "PowerPoint will match by shape similarity only")
        prev_names = names_here
        rels = _xml(z, _rels_path(sp)) if _rels_path(sp) in names else []
        rmap = {r.get("Id"): _resolve(sp, r.get("Target")) for r in rels}
        for blip in root.iter(f"{{{A}}}blip"):
            svg = blip.find(f".//{{http://schemas.microsoft.com/office/drawing/2016/SVG/main}}svgBlip")
            if svg is not None and not blip.get(f"{{{R}}}embed"):
                svg_issues.append(f"slide {i}: SVG without PNG fallback")
            for rid in (blip.get(f"{{{R}}}embed"), svg.get(f"{{{R}}}embed") if svg is not None else None):
                if rid and rid not in rmap:
                    svg_issues.append(f"slide {i}: image rId {rid} not related")
    out.append(Check("slides.schema_order", "fail" if order_issues else "pass",
                     "slide children in schema order" if not order_issues else "slide children out of order", order_issues[:5]))
    out.append(Check("animation.references", "fail" if timing_issues else "pass",
                     "every animation target, timing id and build entry resolves" if not timing_issues else f"{len(timing_issues)} animation reference problems",
                     timing_issues[:10]))
    out.append(Check("animation.morph_pairs", "warn" if morph_issues else "pass",
                     "every Morph slide shares a forced '!!' object with its predecessor" if not morph_issues else "Morph pairing issues",
                     morph_issues[:10]))
    out.append(Check("images.resolve", "fail" if svg_issues else "pass",
                     "all pictures resolve (SVG blips carry PNG fallbacks)" if not svg_issues else "image problems", svg_issues[:10]))
    out.append(Check("package.slide_count", "pass", f"{len(slides)} slides"))
    return out


# The Brand Hub's type (catonetworks.com/company/brand/#type): Archivo and Inter in the weights it lists - Light, Regular,
# Medium and Bold (Bold is written as the family with b="1"). A strict deck (the Cato Official look) sets only the Hub's
# three styles: Archivo Medium, Inter Bold and Inter Regular.
HUB_FACES = {"Archivo", "Archivo Light", "Archivo Medium", "Archivo Bold", "Inter", "Inter Light", "Inter Medium", "Inter Bold"}
STRICT_FACES = {"Archivo Medium", "Inter"}


def fonts_used(path: Path) -> Counter:
    """Every face a deck names: Latin runs and defaults, bullet fonts, and complex-script faces on slides and charts.
    Theme <a:font script=...> entries are script fallbacks, not choices, and are not counted."""
    z = zipfile.ZipFile(path)
    c = Counter()
    for n in z.namelist():
        if re.match(r"ppt/(slides|slideLayouts|slideMasters|theme|charts)/[^/]+\.xml$", n):
            x = z.read(n)
            pats = [rb'<a:latin typeface="([^"+][^"]*)"', rb'<a:buFont typeface="([^"+][^"]*)"']
            if re.match(r"ppt/(slides|charts)/", n):
                pats.append(rb'<a:cs typeface="([^"+][^"]*)"')
            for pat in pats:
                for f in re.findall(pat, x):
                    c[f.decode()] += 1
    return c


def italics_used(path: Path) -> int:
    """Italic runs on slides: the Hub lists no italic style."""
    z = zipfile.ZipFile(path)
    return sum(len(re.findall(rb'<a:(?:rPr|defRPr|endParaRPr)[^>]* i="1"', z.read(n))) for n in z.namelist()
               if re.match(r"ppt/slides/[^/]+\.xml$", n))


def installed_fonts() -> set[str]:
    """Family names of fonts installed for the current user/system (macOS)."""
    from fontTools.ttLib import TTFont
    names = set()
    for d in (Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts"),
              Path("/System/Library/Fonts/Supplemental"),
              Path("/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts")):
        if not d.exists():
            continue
        for f in d.iterdir():
            if f.suffix.lower() not in (".ttf", ".otf", ".ttc"):
                continue
            try:
                fonts = [TTFont(str(f), lazy=True, fontNumber=0)]
                for t in fonts:
                    for rec in t["name"].names:
                        if rec.nameID in (1, 4, 16) and rec.platformID in (1, 3):
                            try:
                                names.add(rec.toUnicode())
                            except Exception:
                                pass
            except Exception:
                continue
    return names


def check_fonts(path: Path, allowed: set[str], strict: bool = False) -> list[Check]:
    """fonts.brand fails on any face outside the Hub's families and weights (no SemiBold, no Arial bullets, no italics);
    on a strict deck, on any face but the Hub's three styles."""
    used = fonts_used(path)
    inst = installed_fonts()
    faces = STRICT_FACES if strict else HUB_FACES          # `allowed` (the token faces) is a subset of HUB_FACES
    off_brand = {f: n for f, n in used.items() if f not in faces}
    italic = italics_used(path)
    missing = [f for f in used if f not in inst]
    what = "Archivo Medium, Inter Bold and Inter Regular only (the Hub's type hierarchy)" if strict else \
        "only Archivo and Inter, in the weights the Brand Hub lists, in slides, layouts, masters and charts"
    bad = [f"{f} x{n}" for f, n in sorted(off_brand.items())] + ([f"italic runs x{italic}"] if italic else [])
    out = [Check("fonts.brand", "fail" if bad else "pass",
                 what if not bad else f"type outside the Brand Hub: {', '.join(bad[:6])}", bad[:10]),
           Check("fonts.installed", "fail" if missing else "pass",
                 "every referenced font is installed - no substitution in this render" if not missing else f"fonts PowerPoint will substitute: {missing}",
                 missing)]
    return out
