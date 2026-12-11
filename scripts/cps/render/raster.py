"""PDF -> slide PNGs and the labelled contact sheet."""
from __future__ import annotations

from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont

from ..core import font_file

BADGE = {"object_animation": ("ANIM", "00FFCC"), "morph_transition": ("MORPH", "FFC820"),
         "slide_transition": ("TRANS", "C8C8C8"), "embedded_motion_media": ("MEDIA", "FF3749"), "static": ("STATIC", "646464")}


def pdf_to_pngs(pdf: Path, out_dir: Path, width_px: int = 1600) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("slide-*.png"):
        old.unlink()
    doc = pdfium.PdfDocument(str(pdf))
    paths = []
    for i in range(len(doc)):
        page = doc[i]
        scale = width_px / page.get_width()
        p = out_dir / f"slide-{i + 1:02d}.png"
        page.render(scale=scale).to_pil().convert("RGB").save(p)
        paths.append(p)
    return paths


def contact_sheet(pngs: list[Path], manifest: dict, out: Path, cols: int = 4, thumb_w: int = 460, title: str = "") -> Path:
    th = int(thumb_w * 9 / 16)
    pad, lab = 18, 40
    rows = (len(pngs) + cols - 1) // cols
    head = 70 if title else 0
    W = cols * thumb_w + (cols + 1) * pad
    H = head + rows * (th + lab + pad) + pad
    sheet = Image.new("RGB", (W, H), (14, 14, 14))
    d = ImageDraw.Draw(sheet)
    f_lab = ImageFont.truetype(str(font_file("body_semibold")), 15)
    f_badge = ImageFont.truetype(str(font_file("body_bold")), 11)
    f_title = ImageFont.truetype(str(font_file("headline")), 28)
    if title:
        d.text((pad, 22), title, font=f_title, fill=(255, 255, 255))
    for i, p in enumerate(pngs):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + pad)
        y = head + pad + r * (th + lab + pad)
        im = Image.open(p).convert("RGB").resize((thumb_w, th), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x - 1, y - 1, x + thumb_w, y + th], outline=(60, 60, 60))
        s = manifest["slides"][i] if i < len(manifest["slides"]) else {"archetype": "?", "motion": []}
        d.text((x, y + th + 10), f"{i + 1:02d}  {s['archetype'].replace('_', ' ')}", font=f_lab, fill=(220, 220, 220))
        bx = x + thumb_w
        for kind in reversed(s.get("motion", [])):
            txt, col = BADGE.get(kind, (kind[:5].upper(), "969696"))
            w = d.textlength(txt, font=f_badge) + 12
            bx -= w + 6
            rgb = tuple(int(col[k:k + 2], 16) for k in (0, 2, 4))
            d.rounded_rectangle([bx, y + th + 10, bx + w, y + th + 30], radius=9, outline=rgb, width=2)
            d.text((bx + 6, y + th + 13), txt, font=f_badge, fill=rgb)
    sheet.save(out)
    return out
