"""Render a sample of reference decks through PowerPoint for visual study.

    python -m cps.analyse.study selection.json OUT_DIR [--per-deck 20] [--movies]

For each deck: keep an evenly spaced sample of slides (python-pptx drops the rest, so only
reachable parts are written), export the sample with PowerPoint, rasterise to thumbnails
and a 5-column contact sheet. With --movies, decks that use Morph also get a short MP4
(first slides) so their motion can be studied, not just their stills.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw


def sample(src: Path, n: int, dst: Path, first: int | None = None) -> int:
    from pptx import Presentation
    prs = Presentation(str(src))
    total = len(prs.slides)
    if first:
        keep = set(range(min(first, total)))
    else:
        step = max(1, total / n)
        keep = {int(i * step) for i in range(min(n, total))}
    lst = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(lst)))):
        if i not in keep:
            prs.part.drop_rel(sld.rId)
            lst.remove(sld)
    prs.save(str(dst))
    return len(keep)


def sheet(pngs: list[Path], out: Path, title: str, cols: int = 5, tw: int = 384):
    th = int(tw * 9 / 16)
    rows = (len(pngs) + cols - 1) // cols
    im = Image.new("RGB", (cols * (tw + 6) + 6, rows * (th + 6) + 34), (20, 20, 20))
    d = ImageDraw.Draw(im)
    d.text((8, 8), title[:150], fill=(230, 230, 230))
    for k, p in enumerate(pngs):
        t = Image.open(p).convert("RGB").resize((tw, th))
        im.paste(t, (6 + (k % cols) * (tw + 6), 28 + (k // cols) * (th + 6)))
    im.save(out)


def main(argv):
    from ..render import powerpoint, raster
    sel = json.loads(Path(argv[0]).read_text())
    out = Path(argv[1])
    per = int(argv[argv.index("--per-deck") + 1]) if "--per-deck" in argv else 20
    movies = "--movies" in argv
    out.mkdir(parents=True, exist_ok=True)
    index = []
    for f in sel:
        src = Path(f)
        rel = f.split("Reference Presentations/")[-1]
        slug = re.sub(r"[^A-Za-z0-9]+", "-", "-".join(rel.split("/")[1:]))[-90:].strip("-")
        d = out / slug
        if (d / "sheet.png").exists():
            index.append({"file": rel, "dir": slug})
            continue
        d.mkdir(exist_ok=True)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                smp = Path(tmp) / "sample.pptx"
                k = sample(src, per, smp)
                pdf = d / "sample.pdf"
                powerpoint.export_pdf(smp, pdf)
                pngs = raster.pdf_to_pngs(pdf, d, width_px=640)
                pdf.unlink(missing_ok=True)
                sheet(pngs, d / "sheet.png", rel)
                rec = {"file": rel, "dir": slug, "sampled": k}
                if movies and re.search(rb"p159:morph", src.read_bytes()[:0] or b"") is None:
                    pass
                index.append(rec)
                print(f"ok {k:3d} {rel[:110]}", flush=True)
        except Exception as e:
            index.append({"file": rel, "dir": slug, "error": repr(e)[:300]})
            print(f"ERR {rel[:100]} {repr(e)[:160]}", flush=True)
    if movies:
        import zipfile
        for rec in index:
            src = Path(next(f for f in sel if f.endswith(rec["file"])))
            try:
                z = zipfile.ZipFile(src)
                has_morph = any(b"p159:morph" in z.read(n) for n in z.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
            except Exception:
                continue
            if not has_morph or (out / rec["dir"] / "motion.mp4").exists():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                smp = Path(tmp) / "first.pptx"
                sample(src, 0, smp, first=10)
                try:
                    powerpoint.export_movie(smp, out / rec["dir"] / "motion.mp4")
                    rec["movie"] = "motion.mp4"
                    print(f"movie {rec['file'][:100]}", flush=True)
                except Exception as e:
                    print(f"movie ERR {rec['file'][:80]} {repr(e)[:120]}", flush=True)
    (out / "study_index.json").write_text(json.dumps(index, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
