"""Facts about a video file the composer needs: its pixel size, its duration and a poster frame.

ffprobe/ffmpeg are used when installed (setup.sh does not require them); without them a
video still embeds, but it needs an explicit `poster:` and plays for an unknown duration."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

from ..core import SKILL_ROOT

CACHE = SKILL_ROOT / ".cache" / "posters"


@lru_cache(maxsize=64)
def probe(path: str) -> dict:
    """{'w': px, 'h': px, 'duration_ms': int} - zeros when ffprobe is unavailable."""
    if not shutil.which("ffprobe"):
        return {"w": 0, "h": 0, "duration_ms": 0}
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=False)
    try:
        j = json.loads(out.stdout)
        st = j["streams"][0]
        return {"w": int(st["width"]), "h": int(st["height"]),
                "duration_ms": int(round(float(j["format"]["duration"]) * 1000))}
    except (KeyError, IndexError, ValueError):
        return {"w": 0, "h": 0, "duration_ms": 0}


def poster(path: Path, at_s: float = 0.0) -> Path | None:
    """A PNG poster frame for a video (cached by file content), or None without ffmpeg."""
    if not shutil.which("ffmpeg"):
        return None
    h = hashlib.sha1()
    with open(path, "rb") as f:
        h.update(f.read(1 << 20))
    h.update(f"{path.stat().st_size}:{at_s}".encode())
    out = CACHE / f"{h.hexdigest()[:16]}.png"
    if not out.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at_s), "-i", str(path), "-frames:v", "1", str(out)],
                       check=False)
    return out if out.exists() else None
