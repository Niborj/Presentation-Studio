"""Source ingestion: turn input files into located text chunks, tables and fact candidates.

    python -m cps.ingest.extract FILE [FILE ...] --out DIR [--idea "one sentence"]

Writes DIR/source.json (chunks + tables, each with a locator such as 'p.4' or
'slide 7'), DIR/facts.json (candidate facts with ids and locators - the fact
ledger is built from these), DIR/images/ + DIR/images.json (the sources' own
pictures, at least 600 px, with a photo / screenshot / graphic hint - for `device`,
`photo_split`, `image_ring` and `demo`) and DIR/digest.md (a compact, located digest
to plan the narrative from). Nothing leaves the machine.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Chunk:
    id: str
    source: str
    locator: str
    kind: str          # heading | para | bullet | note | title | table
    text: str
    level: int = 0


@dataclass
class Table:
    id: str
    source: str
    locator: str
    columns: list
    rows: list


@dataclass
class Source:
    id: str
    path: str
    type: str
    title: str = ""
    chunks: list = field(default_factory=list)
    tables: list = field(default_factory=list)
    images: list = field(default_factory=list)     # {"locator", "blob", "ext", "descr"} until written out


MIN_IMAGE_PX = 600


def _add_image(src: Source, blob: bytes, ext: str, locator: str, descr: str = "") -> None:
    """Keep pictures big enough to use on a slide (logos and icons are skipped by size)."""
    import hashlib
    import io
    from PIL import Image
    try:
        with Image.open(io.BytesIO(blob)) as im:
            w, h = im.size
    except Exception:
        return
    if max(w, h) < MIN_IMAGE_PX:
        return
    digest = hashlib.sha1(blob).hexdigest()[:10]
    if any(i["sha"] == digest for i in src.images):
        return
    src.images.append({"locator": locator, "blob": blob, "ext": ext.lower().lstrip("."), "descr": descr, "sha": digest,
                       "px": [w, h]})


def classify_image(path: Path) -> str:
    """Rough hint only: 'photo' (continuous tone), 'screenshot' (flat UI colour areas) or 'graphic'
    (transparent artwork, banners). Judged by how much of the picture is flat colour."""
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size
        rgba = im.convert("RGBA")
        if rgba.getchannel("A").getextrema()[0] < 250:
            return "graphic"
        g = np.asarray(rgba.convert("L").resize((160, 160)), dtype=np.int16)
    flat = float((np.abs(np.diff(g, axis=1)) <= 1).mean())
    if flat < 0.35:
        return "photo"
    return "screenshot" if 1.2 <= w / h <= 2.4 else "graphic"


def _clean(t: str) -> str:
    return re.sub(r"[ \t ]+", " ", t or "").strip()


def read_pdf(path: Path, sid: str) -> Source:
    import pdfplumber
    src = Source(sid, str(path), "pdf", path.stem)
    with pdfplumber.open(path) as pdf:
        for pi, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            for k, para in enumerate(re.split(r"\n\s*\n|(?<=[.!?])\n(?=[A-Z])", text)):
                para = _clean(para.replace("\n", " "))
                if len(para) > 2:
                    kind = "heading" if len(para) < 80 and not para.endswith(".") and para[:1].isupper() and len(para.split()) <= 10 else "para"
                    src.chunks.append(Chunk(f"{sid}.p{pi}.{k}", sid, f"p.{pi}", kind, para))
            for ti, tb in enumerate(page.extract_tables() or []):
                if tb and len(tb) > 1:
                    src.tables.append(Table(f"{sid}.p{pi}.t{ti}", sid, f"p.{pi}", [_clean(c or "") for c in tb[0]],
                                            [[_clean(c or "") for c in r] for r in tb[1:]]))
            for im in page.images:                       # JPEG streams can be kept as they are
                try:
                    st = im["stream"]
                    filt = str(st.get("Filter", ""))
                    if "DCTDecode" in filt:
                        _add_image(src, st.get_rawdata(), "jpg", f"p.{pi}")
                except Exception:
                    continue
    if src.chunks:
        src.title = src.chunks[0].text[:120]
    return src


def read_docx(path: Path, sid: str) -> Source:
    import docx
    d = docx.Document(str(path))
    src = Source(sid, str(path), "docx", d.core_properties.title or path.stem)
    sec = 0
    for k, p in enumerate(d.paragraphs):
        t = _clean(p.text)
        if not t:
            continue
        style = ((p.style.name if p.style is not None else "") or "").lower()   # styleless paragraphs exist
        if style.startswith("heading") or style == "title":
            sec += 1
            lvl = int(re.sub(r"\D", "", style) or 1)
            src.chunks.append(Chunk(f"{sid}.s{sec}.{k}", sid, f"section {sec}", "heading", t, lvl))
        elif "list" in style:
            src.chunks.append(Chunk(f"{sid}.s{sec}.{k}", sid, f"section {sec}", "bullet", t))
        else:
            src.chunks.append(Chunk(f"{sid}.s{sec}.{k}", sid, f"section {sec}", "para", t))
    for ti, tb in enumerate(d.tables):
        rows = [[_clean(c.text) for c in r.cells] for r in tb.rows]
        if len(rows) > 1:
            src.tables.append(Table(f"{sid}.t{ti}", sid, f"table {ti + 1}", rows[0], rows[1:]))
    n = 0
    for rel in d.part.rels.values():
        if "image" in rel.reltype and not rel.is_external:
            n += 1
            _add_image(src, rel.target_part.blob, Path(rel.target_part.partname).suffix, f"image {n}")
    return src


def read_pptx(path: Path, sid: str) -> Source:
    from pptx import Presentation
    prs = Presentation(str(path))
    src = Source(sid, str(path), "pptx", path.stem)
    for si, slide in enumerate(prs.slides, 1):
        loc = f"slide {si}"
        for k, sh in enumerate(slide.shapes):
            if sh.has_text_frame and sh.text_frame.text.strip():
                is_title = sh.is_placeholder and sh.placeholder_format.type is not None and "TITLE" in str(sh.placeholder_format.type)
                for pj, para in enumerate(sh.text_frame.paragraphs):
                    t = _clean("".join(r.text for r in para.runs))
                    if t:
                        src.chunks.append(Chunk(f"{sid}.s{si}.{k}.{pj}", sid, loc, "title" if is_title else
                                                ("bullet" if para.level else "para"), t, para.level))
            if getattr(sh, "has_table", False) and sh.has_table:
                rows = [[_clean(c.text) for c in r.cells] for r in sh.table.rows]
                if len(rows) > 1:
                    src.tables.append(Table(f"{sid}.s{si}.t{k}", sid, loc, rows[0], rows[1:]))
            if sh.shape_type == 13:                          # picture
                try:
                    _add_image(src, sh.image.blob, sh.image.ext, loc, sh._element.nvPicPr.cNvPr.get("descr", ""))
                except Exception:
                    pass
            if getattr(sh, "has_chart", False) and sh.has_chart:
                ch = sh.chart
                try:
                    cats = list(ch.plots[0].categories)
                    rows = [[str(c)] + [s.values[i] for s in ch.series] for i, c in enumerate(cats)]
                    src.tables.append(Table(f"{sid}.s{si}.c{k}", sid, loc, ["category"] + [s.name for s in ch.series], rows))
                except Exception:
                    pass
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip():
            src.chunks.append(Chunk(f"{sid}.s{si}.notes", sid, loc, "note", _clean(slide.notes_slide.notes_text_frame.text)))
    return src


def read_xlsx(path: Path, sid: str) -> Source:
    import openpyxl
    wb = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
    src = Source(sid, str(path), "xlsx", path.stem)
    for ws in wb.worksheets:
        rows = [[("" if v is None else v) for v in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(str(v).strip() for v in r)]
        if len(rows) > 1:
            src.tables.append(Table(f"{sid}.{ws.title}", sid, f"sheet '{ws.title}'", [str(c) for c in rows[0]], rows[1:200]))
    return src


def read_csv(path: Path, sid: str) -> Source:
    with open(path, newline="", encoding="utf8", errors="ignore") as f:
        rows = list(csv.reader(f))
    src = Source(sid, str(path), "csv", path.stem)
    if len(rows) > 1:
        src.tables.append(Table(f"{sid}.t0", sid, "table", rows[0], rows[1:500]))
    return src


def read_text(path: Path, sid: str, text: str | None = None) -> Source:
    raw = text if text is not None else path.read_text(encoding="utf8", errors="ignore")
    kind = "md" if path and path.suffix.lower() in (".md", ".markdown") else "txt"
    if path and path.suffix.lower() in (".html", ".htm"):
        raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw, flags=re.S)
        raw = re.sub(r"<h([1-6])[^>]*>", lambda m: "\n" + "#" * int(m.group(1)) + " ", raw)
        raw = re.sub(r"<(br|/p|/li|/div)[^>]*>", "\n", raw)
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        kind = "html"
    src = Source(sid, str(path) if path else "(inline)", kind, path.stem if path else "brief")
    sec, k = 0, 0
    for block in re.split(r"\n\s*\n", raw):
        for line in block.split("\n") if block.lstrip().startswith(("#", "-", "*")) else [block]:
            t = _clean(line.replace("\n", " "))
            if not t:
                continue
            k += 1
            m = re.match(r"^(#{1,6})\s+(.*)", t)
            if m:
                sec += 1
                src.chunks.append(Chunk(f"{sid}.s{sec}.{k}", sid, f"section {sec}", "heading", m.group(2), len(m.group(1))))
            elif re.match(r"^[-*•]\s+", t):
                src.chunks.append(Chunk(f"{sid}.s{sec}.{k}", sid, f"section {sec}", "bullet", re.sub(r"^[-*•]\s+", "", t)))
            else:
                src.chunks.append(Chunk(f"{sid}.s{sec}.{k}", sid, f"section {sec}", "para", t))
    if src.chunks and src.chunks[0].kind == "heading":
        src.title = src.chunks[0].text
    return src


def read_image(path: Path, sid: str) -> Source:
    """A picture supplied directly (screenshot, approved photo): no text, one image."""
    src = Source(sid, str(path), "image", path.stem)
    _add_image(src, path.read_bytes(), path.suffix, "file", path.stem.replace("-", " ").replace("_", " "))
    return src


READERS = {".png": read_image, ".jpg": read_image, ".jpeg": read_image, ".pdf": read_pdf, ".docx": read_docx, ".pptx": read_pptx, ".potx": read_pptx, ".xlsx": read_xlsx,
           ".xlsm": read_xlsx, ".csv": read_csv, ".md": read_text, ".markdown": read_text, ".txt": read_text,
           ".html": read_text, ".htm": read_text}


# ------------------------------------------------------------------ facts
NUM = re.compile(r"(?<![\w.])(\$|€|£)?\d[\d,]*(\.\d+)?\s?(%|x|×|percent|million|billion|bn|k|K|M|B|ms|seconds|minutes|hours|days|weeks|months|years|PoPs|countries|customers|users|sites)?(?![\w])")
QUOTE = re.compile(r"[\"“]([^\"”]{20,400})[\"”]\s*(?:[-—,]\s*|said\s+|says\s+)?([A-Z][^.\n]{2,80})?")


def candidate_facts(sources: list[Source]) -> list[dict]:
    facts, n = [], 0
    for s in sources:
        for c in s.chunks:
            for sent in re.split(r"(?<=[.!?])\s+", c.text):
                sent_n = re.sub(r"https?://\S+|\b\d{4}-\d{2}-\d{2}\b", " ", sent)   # URLs and ISO dates are not facts
                nums = [m.group(0).strip() for m in NUM.finditer(sent_n)

                        if not re.fullmatch(r"(19|20)\d\d", m.group(0).strip()) and len(m.group(0).strip()) > 1 or (m.group(3))]
                if nums and len(sent) > 25:
                    n += 1
                    facts.append({"id": f"F{n}", "kind": "number", "text": sent.strip(), "value": ", ".join(nums[:4]),
                                  "source": s.id, "locator": c.locator, "chunk": c.id})
            for m in QUOTE.finditer(c.text):
                n += 1
                facts.append({"id": f"F{n}", "kind": "quote", "text": m.group(1).strip(), "attribution": (m.group(2) or "").strip(),
                              "source": s.id, "locator": c.locator, "chunk": c.id})
        for t in s.tables:
            n += 1
            facts.append({"id": f"F{n}", "kind": "table", "text": f"table {t.locator}: {', '.join(map(str, t.columns))[:160]}",
                          "value": f"{len(t.rows)} rows", "source": s.id, "locator": t.locator, "table": t.id})
    return facts


def digest(sources: list[Source], facts: list[dict], max_chars: int = 60000) -> str:
    L = ["# Source digest", ""]
    for s in sources:
        L += [f"## [{s.id}] {s.title} ({s.type}, {Path(s.path).name})", ""]
        for c in s.chunks:
            if c.kind == "heading":
                L.append(f"{'#' * min(6, 2 + c.level)} {c.text}  `{c.locator}`")
            elif c.kind in ("bullet",):
                L.append(f"- {c.text}  `{c.locator}`")
            elif c.kind == "title":
                L.append(f"**{c.text}**  `{c.locator}`")
            else:
                L.append(f"{c.text}  `{c.locator}`")
        for t in s.tables:
            L.append(f"\nTable `{t.id}` ({t.locator}): {' | '.join(map(str, t.columns))} - {len(t.rows)} rows")
        L.append("")
    L += ["## Candidate facts (cite these ids in the deck spec)", ""]
    for f in facts:
        L.append(f"- **{f['id']}** [{f['source']} {f['locator']}] ({f['kind']}) {f['text'][:220]}")
    out = "\n".join(L)
    return out if len(out) <= max_chars else out[:max_chars] + "\n\n[digest truncated - see source.json]"


def idea_text(idea: str | None) -> str | None:
    """The brief as typed. The ./cps wrapper makes any argument with a '/' or '.' in it an absolute path, so an idea
    such as "RFP response deck for a retailer." arrived with the caller's folder stuck to its front and flowed into the
    digest and candidate fact F1 (2.0 trials). A real file is left alone; anything else loses that folder again."""
    if not idea or not idea.startswith("/") or Path(idea).exists():
        return idea
    import os
    for base in (os.environ.get("OLDPWD"), os.environ.get("PWD"), os.getcwd()):
        base = (base or "").rstrip("/")
        if base and idea.startswith(base + "/"):
            return idea[len(base) + 1:]
    return idea


def ingest(paths: list[Path], idea: str | None = None) -> tuple[list[Source], list[dict]]:
    idea = idea_text(idea)
    sources = []
    for i, p in enumerate(paths, 1):
        reader = READERS.get(p.suffix.lower())
        if reader is None:
            raise SystemExit(f"unsupported input type: {p.suffix} ({p.name})")
        sources.append(reader(p, f"S{i}"))
    if idea:
        sources.append(read_text(None, f"S{len(sources) + 1}", text=idea))
        sources[-1].type, sources[-1].title = "idea", "Brief / idea"
    return sources, candidate_facts(sources)


def write_images(sources: list[Source], folder: Path) -> list[dict]:
    out = []
    for s in sources:
        for k, im in enumerate(s.images, 1):
            folder.mkdir(parents=True, exist_ok=True)
            ext = "jpg" if im["ext"] in ("jpeg", "jpg") else im["ext"]
            loc = re.sub(r"[^a-z0-9]+", "", im["locator"].lower())
            f = folder / f"{s.id}-{loc}-{k}.{ext}"
            f.write_bytes(im["blob"])
            out.append({"file": str(f), "source": s.id, "locator": im["locator"], "px": im["px"], "descr": im["descr"],
                        "kind": classify_image(f)})
    return out


def render_pages(sources: list[Source], folder: Path, max_pages: int = 40, scale: float = 2.0) -> list[dict]:
    """PDF pages as PNG (144 dpi) for `source_page` slides - showing the real page is the strongest proof."""
    out = []
    for s in sources:
        if s.type != "pdf":
            continue
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(s.path)
        for i in range(min(len(doc), max_pages)):
            folder.mkdir(parents=True, exist_ok=True)
            f = folder / f"{s.id}-p{i + 1:02d}.png"
            doc[i].render(scale=scale).to_pil().save(f)
            out.append({"file": str(f), "source": s.id, "locator": f"p.{i + 1}"})
        doc.close()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--idea", help="a sentence or brief to include as a source")
    a = ap.parse_args(argv)
    sources, facts = ingest(a.files, a.idea)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "source.json").write_text(json.dumps([{**{k: v for k, v in asdict(s).items() if k != "images"},
                                                    "chunks": [asdict(c) for c in s.chunks],

                                                    "tables": [asdict(t) for t in s.tables]} for s in sources], indent=1, default=str))
    (a.out / "facts.json").write_text(json.dumps(facts, indent=1, default=str))
    images = write_images(sources, a.out / "images")
    (a.out / "images.json").write_text(json.dumps(images, indent=1))
    pages = render_pages(sources, a.out / "pages")
    d = digest(sources, facts)
    if images:
        d += "\n## Images in the sources\n\n" + "\n".join(
            f"- `{i['file']}` - {i['source']} {i['locator']}, {i['px'][0]}x{i['px'][1]}px, likely {i['kind']}"
            + (f" - \"{i['descr']}\"" if i["descr"] else "") for i in images) + \
            "\n\nUse real screenshots in `device`/`demo`, approved photography in `photo_split`/`image_ring`. " \
            "Check rights and recency before using a picture from a third-party document.\n"
    if pages:
        d += "\n## Rendered pages\n\n" + ", ".join(f"`{Path(p['file']).name}` ({p['source']} {p['locator']})" for p in pages) + \
            f"\n\nIn `{a.out / 'pages'}`. Use a page in `source_page` (with `focus` on the key region) to show the evidence.\n"
    (a.out / "digest.md").write_text(d)
    words = sum(len(c.text.split()) for s in sources for c in s.chunks)
    print(json.dumps({"sources": [{"id": s.id, "type": s.type, "title": s.title, "chunks": len(s.chunks), "tables": len(s.tables)}
                                  for s in sources], "words": words, "candidate_facts": len(facts), "images": len(images), "pages": len(pages),
                      "digest": str(a.out / "digest.md")}, indent=1))


if __name__ == "__main__":
    main()
