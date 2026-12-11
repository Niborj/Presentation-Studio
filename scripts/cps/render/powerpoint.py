"""Drive Microsoft PowerPoint for Mac through AppleScript.

PowerPoint is sandboxed: opening or saving outside its container triggers a
"Grant File Access" dialog that blocks automation. Every job is therefore staged
inside the container's Documents folder and the results are copied back.

Functions here are the *true* renderer for the skill: PDF/PNG export uses the real
layout engine and fonts, movie export plays transitions and animations, and the
read-back functions report what PowerPoint actually parsed from our OOXML.
"""
from __future__ import annotations

import contextlib
import fcntl
import json
import os
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

APP = "Microsoft PowerPoint"
APP_PATH = Path("/Applications/Microsoft PowerPoint.app")
CONTAINER = Path.home() / "Library/Containers/com.microsoft.Powerpoint/Data/Documents/cps_render"


class PowerPointUnavailable(RuntimeError):
    pass


class PowerPointTimeout(RuntimeError):
    """PowerPoint stopped answering (a modal dialog, or a job stuck inside it): waiting longer will not help."""


def available() -> bool:
    return APP_PATH.exists()


@contextlib.contextmanager
def _exclusive():
    """One PowerPoint job at a time across processes: AppleScript drives a single app."""
    CONTAINER.mkdir(parents=True, exist_ok=True)
    with open(CONTAINER / ".lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _osascript(script: str, timeout: int = 900) -> str:
    if not available():
        raise PowerPointUnavailable("Microsoft PowerPoint for Mac is not installed")
    with _exclusive():
        for attempt in range(3):
            try:
                return _run_osascript(script, timeout)
            except RuntimeError as e:
                # PowerPoint occasionally crashes or drops the AppleEvent connection after a heavy
                # export (movie); relaunch and retry the whole job rather than fail the build.
                transient = any(k in str(e) for k in ("-609", "Connection is invalid", "isn't running", "-600", "-1712"))
                if not transient or attempt == 2:
                    raise
                subprocess.run(["open", "-g", "-a", str(APP_PATH)], check=False)
                time.sleep(6 + 4 * attempt)



def _run_osascript(script: str, timeout: int) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".applescript", delete=False) as f:
        f.write(script)
        path = f.name
    try:
        r = subprocess.run(["osascript", path], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise PowerPointTimeout(f"PowerPoint did not answer within {timeout}s") from None
    finally:
        os.unlink(path)
    if r.returncode != 0:
        raise RuntimeError(f"osascript failed: {r.stderr.strip()}")
    return r.stdout.strip()


def _prune_stale(hours: float = 6) -> None:
    """Remove job folders an interrupted export left behind (a hung movie could leave hundreds of MB). Only our own
    10-hex job folders, and only old ones, so a build another session is running right now is never touched."""
    import re
    import time
    if not CONTAINER.exists():
        return
    cutoff = time.time() - hours * 3600
    for d in CONTAINER.iterdir():
        if d.is_dir() and re.fullmatch(r"[0-9a-f]{10}", d.name) and d.stat().st_mtime < cutoff:
            shutil.rmtree(d, ignore_errors=True)


def _stage(src: Path) -> tuple[Path, Path]:
    _prune_stale()
    tag = uuid.uuid4().hex[:10]
    job = CONTAINER / tag
    job.mkdir(parents=True, exist_ok=True)
    staged = job / (f"cps-{tag}" + src.suffix)   # unique name: addressable as `presentation "<name>"`

    shutil.copy2(src, staged)
    return job, staged


def _q(p: Path | str) -> str:
    return str(p).replace("\\", "\\\\").replace('"', '\\"')


def close_all() -> None:
    try:
        _osascript(f'tell application "{APP}" to close every presentation saving no', timeout=60)
    except Exception:
        pass


def _close_staged(staged: Path) -> None:
    """After a job timed out: close only our own staged copy (by its unique name), never a deck the user has open."""
    try:
        _osascript(f'tell application "{APP}" to close presentation "{staged.name}" saving no', timeout=60)
    except Exception:
        pass


def export_pdf(pptx: Path, pdf: Path, timeout: int = 900) -> Path:
    """Export with PowerPoint's own renderer (fonts, effects, charts exactly as shown)."""
    pptx, pdf = Path(pptx), Path(pdf)
    job, staged = _stage(pptx)
    out = job / "deck.pdf"
    try:
        _osascript(f'''
with timeout of {timeout} seconds
tell application "{APP}"
  open POSIX file "{_q(staged)}"
  set p to presentation "{staged.name}"
  save p in POSIX file "{_q(out)}" as save as PDF
  close p saving no
end tell
end timeout''', timeout=timeout + 30)
        _wait_for(out)
        pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out, pdf)
    except PowerPointTimeout:
        _close_staged(staged)
        raise
    finally:
        shutil.rmtree(job, ignore_errors=True)
    return pdf


def export_movie(pptx: Path, mp4: Path, timeout: int = 1800) -> Path:
    """Export an MP4 in which PowerPoint plays every transition and animation.

    Used by animation QA: frames sampled from the movie prove motion actually renders.
    """
    pptx, mp4 = Path(pptx), Path(mp4)
    job, staged = _stage(pptx)
    out = job / "deck.mp4"
    try:
        _osascript(f'''
with timeout of {timeout} seconds
tell application "{APP}"
  open POSIX file "{_q(staged)}"
  set p to presentation "{staged.name}"
  save p in POSIX file "{_q(out)}" as save as movie
  close p saving no
end tell
end timeout''', timeout=timeout + 30)
        _wait_for(out, settle=3.0, max_wait=timeout)
        mp4.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(out), mp4)               # move, not copy: a deck's movie runs to hundreds of MB
    finally:
        shutil.rmtree(job, ignore_errors=True)   # a hung export used to leave its folder (and movie) behind
    return mp4


def _wait_for(path: Path, settle: float = 1.0, max_wait: float = 120) -> None:
    """Saving can return before the file is flushed; wait until its size is stable."""
    t0, last = time.time(), -1
    while time.time() - t0 < max_wait:
        if path.exists():
            size = path.stat().st_size
            if size > 0 and size == last:
                return
            last = size
        time.sleep(settle)
    if not path.exists():
        raise RuntimeError(f"PowerPoint did not produce {path.name}")


READBACK_SCRIPT = r'''
on esc(t)
  set AppleScript's text item delimiters to "\""
  set parts to text items of (t as text)
  set AppleScript's text item delimiters to "'"
  set t2 to parts as text
  set AppleScript's text item delimiters to ""
  return t2
end esc
with timeout of %(timeout)d seconds
tell application "Microsoft PowerPoint"
  open POSIX file "%(path)s"
  set p to presentation "%(name)s"
  set jsn to "["
  set nS to count of slides of p
  repeat with i from 1 to nS
    set s to slide i of p
    set tr to slide show transition of s
    set jsn to jsn & "{\"slide\":" & i & ",\"transition\":\"" & ((entry effect of tr) as text) & "\",\"transition_duration\":" & (transition duration of tr) & ",\"shapes\":["
    set nSh to count of shapes of s
    repeat with k from 1 to nSh
      set sh to shape k of s
      set ov to ""
      try
        if (has text frame of sh) then
          set tf to text frame of sh
          if (has text of tf) then
            set tr2 to text range of tf
            set ov to ",\"text_h\":" & (bounds height of tr2) & ",\"text_w\":" & (bounds width of tr2) & ",\"text_top\":" & (top bounds of tr2) & ",\"text_left\":" & (left bounds of tr2)
          end if
        end if
      end try
      set jsn to jsn & "{\"name\":\"" & my esc(name of sh) & "\",\"left\":" & (left position of sh) & ",\"top\":" & (top of sh) & ",\"w\":" & (width of sh) & ",\"h\":" & (height of sh) & ov & "}"
      if k < nSh then set jsn to jsn & ","
    end repeat
    set jsn to jsn & "],\"effects\":["
    set seq to main sequence of timeline of s
    set nE to count of effects of seq
    repeat with j from 1 to nE
      set e to effect j of seq
      set tm to timing of e
      set jsn to jsn & "{\"shape\":\"" & my esc(name of shape of e) & "\",\"type\":\"" & ((animation effect type of e) as text) & "\",\"exit\":" & (exit animation of e) & ",\"duration\":" & (duration of tm) & "}"
      if j < nE then set jsn to jsn & ","
    end repeat
    set jsn to jsn & "]}"
    if i < nS then set jsn to jsn & ","
  end repeat
  set jsn to jsn & "]"
  close p saving no
end tell
end timeout
return jsn
'''


def readback(pptx: Path, timeout: int = 900) -> list[dict]:
    """Ask PowerPoint what it parsed: per slide transition, shapes (with text height
    measured by PowerPoint's own layout) and the main animation sequence."""
    job, staged = _stage(Path(pptx))
    try:
        raw = _osascript(READBACK_SCRIPT % {"timeout": timeout, "path": _q(staged), "name": staged.name}, timeout=timeout + 30)
    except PowerPointTimeout:
        _close_staged(staged)                        # leave PowerPoint free for the next job, not holding our copy
        raise
    finally:
        shutil.rmtree(job, ignore_errors=True)
    # AppleScript prints indefinite durations as an infinity sign and unset values as "missing value"
    raw = raw.replace(":∞", ":null").replace(":-∞", ":null").replace(":missing value", ":null")
    return json.loads(raw)


if __name__ == "__main__":
    import sys
    cmd, src, *rest = sys.argv[1:]
    if cmd == "pdf":
        print(export_pdf(Path(src), Path(rest[0])))
    elif cmd == "movie":
        print(export_movie(Path(src), Path(rest[0])))
    elif cmd == "readback":
        print(json.dumps(readback(Path(src)), indent=1))
