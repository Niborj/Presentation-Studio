"""Generate branded, looping motion backgrounds (embedded motion media).

Used only where native PowerPoint motion cannot do the job - an endless ambient loop
behind a statement. Always labelled 'non-editable motion element' in the manifest.

    python -m cps.brand.motion_assets
"""
from __future__ import annotations

from PIL import Image, ImageDraw

from ..core import ASSETS


def ring_ripple(path=ASSETS / "motion" / "ring-ripple.gif", w=1280, h=720, frames=36, cx=0.78, cy=0.62, ss=2) -> str:
    """Flat Cato rings expanding from a focal point and fading - seamless loop, Brand Hub colours on Black.
    Drawn at `ss`x and downsampled so ring edges are anti-aliased."""
    out = []
    W, H = w, h
    w, h = w * ss, h * ss
    ox, oy = int(w * cx), int(h * cy)
    max_r = int(w * 0.75)
    n_rings = 4
    for f in range(frames):
        im = Image.new("RGB", (w, h), (0, 0, 0))
        d = ImageDraw.Draw(im)
        for k in range(n_rings):
            t = ((f / frames) + k / n_rings) % 1.0          # 0..1 life of this ring
            r = int((40 + t * max_r / ss) * ss)

            fade = (1 - t) ** 1.6
            col = tuple(int(c * fade) for c in (18, 132, 97))  # Cato Green fading into black
            width = max(2, int(r * 0.06))
            d.ellipse([ox - r, oy - r, ox + r, oy + r], outline=col, width=width)
        # the foundational ring at the focal point (thickness 21.9% of diameter)
        R = 70 * ss
        d.ellipse([ox - R, oy - R, ox + R, oy + R], outline=(18, 132, 97), width=int(2 * R * 0.219))
        im = im.resize((W, H), Image.LANCZOS)
        out.append(im.convert("P", palette=Image.ADAPTIVE, colors=64))
    out[0].save(path, save_all=True, append_images=out[1:], duration=70, loop=0, optimize=True, disposal=2)
    return str(path)


if __name__ == "__main__":
    print(ring_ripple())
