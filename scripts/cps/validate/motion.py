"""Animation QA against PowerPoint itself.

1. read-back: PowerPoint lists every effect it parsed per slide; it must match the
   manifest (count, target shape, effect type, exit flag) and the transition type.
2. movie: PowerPoint renders an MP4 in which transitions and animations play; frame
   differencing proves motion actually occurs (static rendering cannot)."""
from __future__ import annotations

import subprocess
from pathlib import Path

from .result import Check

KIND_TO_PPT = {
    "appear": "appear", "fade": "fade", "kinetic_word": "fade", "rise_word": "wipe", "float_up": "ascend", "float_down": "descend", "glide": "ascend",
    "wipe": "wipe", "zoom_fade": "fade zoom", "split": "split", "wheel": "wheel", "fade_out": "fade",
    "pulse": "flash bulb", "grow": "grow shrink", "spin": "spin", "dim": "transparency", "undim": "transparency",
    "color_accent": "change fill color", "travel": "custom", "kinetic_letter": "fade", "spin_slow": "spin",
    "ripple": "grow shrink", "media_play": "media play", "breathe": "flash bulb",
}
TRANSITION_TO_PPT = {"fade": "fade", "morph": "morph by object", "push_up": "push up", "push_left": "push left",
                     "fade_black": "fade", "wipe": "wipe", "cut": "cut", "none": "none", None: "none",
                     # <p:zoom/> is the classic zoom transition; PowerPoint for Mac's dictionary calls it "box out"
                     "circle": "circle", "split": "split", "zoom": "box out", "reveal": "reveal", "reveal_black": "reveal",

                     "flythrough": "fly through", "pan_up": "pan"}



def check_readback(manifest: dict, readback: list[dict]) -> list[Check]:
    out = []
    if len(readback) != manifest["slide_count"]:
        return [Check("motion.readback", "fail", f"PowerPoint opened {len(readback)} slides, expected {manifest['slide_count']}")]
    ok_slides = 0
    for s, rb in zip(manifest["slides"], readback):
        n = s["index"]
        exp = []
        for e in s["effects"]:
            steps = 1
            if e.get("chart_build"):
                el = next((x for x in s["elements"] if x["id"] == e["spid"]), None)
                steps = 1 + ((el or {}).get("meta", {}).get("categories" if e["chart_build"] == "category" else "series", 0))
            exp += [e] * steps
        got = rb["effects"]
        problems = []
        if len(got) != len(exp):
            problems.append(f"{len(got)} effects in PowerPoint vs {len(exp)} planned")
        for a, b in zip(exp, got):
            want = KIND_TO_PPT.get(a["kind"], a["kind"])
            if a["shape"] != b["shape"]:
                problems.append(f"target '{b['shape']}' != '{a['shape']}'")
            if want not in b["type"].replace("animation type ", "") and not (a["kind"] == "travel"):
                problems.append(f"'{a['shape']}': {b['type']} != {want}")
            if (a["kind"] == "fade_out") != bool(b["exit"]):
                problems.append(f"'{a['shape']}': exit flag mismatch")
        tw = TRANSITION_TO_PPT.get(s["transition"]["type"], s["transition"]["type"])
        tg = rb["transition"].replace("entry effect ", "")
        if tw == "none" and tg not in ("none", "unset", "cut"):
            problems.append(f"transition {tg} but none planned")
        elif tw != "none" and tw not in tg and not (tw == "fade" and "fade" in tg):
            problems.append(f"transition '{tg}' != planned '{tw}'")
        if problems:
            out.append(Check("motion.readback", "fail", f"PowerPoint parsed the slide's motion differently: {problems[0]}",
                             problems[:6], n))
        else:
            ok_slides += 1
        text_names = {e["name"] for e in s["elements"] if e["role"] in ("title", "text")}
        # PowerPoint's bounds run 0.2-0.27 em past the last glyph (textfit.END_EM): that end allowance is not ink
        end = {e["name"]: 0.27 * (e.get("size_pt") or 0) for e in s["elements"]}
        for sh in rb["shapes"]:
            if sh["name"] not in text_names:
                continue  # decorative glyphs and imported artwork are judged visually
            if "text_h" in sh and sh["text_h"] > sh["h"] + 2.5:

                out.append(Check("text.overflow_powerpoint", "fail",
                                 f"PowerPoint measures '{sh['name']}' text at {sh['text_h']:.0f}pt in a {sh['h']:.0f}pt box",
                                 [], n))
            if "text_w" in sh and sh["text_w"] > sh["w"] + max(6, end.get(sh["name"], 0) + 2) and not sh["name"].startswith("Footer"):

                out.append(Check("text.overflow_powerpoint", "warn",
                                 f"PowerPoint measures '{sh['name']}' {sh['text_w']:.0f}pt wide in a {sh['w']:.0f}pt box", [], n))
    total = sum(len(r["effects"]) for r in readback)
    out.insert(0, Check("motion.readback_summary", "pass" if ok_slides == len(readback) else "fail",
                        f"PowerPoint parsed {total} effects; {ok_slides}/{len(readback)} slides match the motion plan exactly"))
    return out


def _timeline(effects: list[dict]) -> list[float]:
    """Seconds each click-step takes to finish its build (ambient loops excluded): [entry, click 1, click 2...]."""
    # PowerPoint times a "with previous" effect from the start of its group (the click or after-previous effect
    # that opened it), each with its own delay - not from the previous effect's start
    segs, seg_end, base = [0.0], 0.0, 0.0
    for e in effects:
        if e.get("ambient"):
            continue
        d, dur = e.get("delay_ms", 0) / 1000, e.get("duration_ms", 0) / 1000
        if e["trigger"] == "click":
            segs.append(0.0)
            seg_end = base = 0.0
        elif e["trigger"] == "after":
            base = seg_end
        seg_end = max(seg_end, base + d + dur)
        segs[-1] = seg_end
    return segs


def check_plan(manifest: dict) -> list[Check]:
    """Motion proof from the plan itself, in milliseconds and without PowerPoint (the movie export it replaces took
    a minute per deck and hundreds of MB). With the read-back - PowerPoint parsed every effect, target and transition
    as planned - it covers what the movie was there to catch: animation on a shape nobody can see, an object that
    Morph carries but that also has an entrance (it vanishes for the Morph), a slide that should move but has nothing
    moving, and an automatic build that keeps the audience waiting."""
    from ..animate.engine import ENTRANCE
    out: list[Check] = []
    n_fx = moving = 0
    longest = (0.0, 0)
    prev_morph: set = set()
    for s in manifest["slides"]:
        n = s["index"]
        els = {e["id"]: e for e in s["elements"]}
        fx = s["effects"]
        n_fx += len(fx)
        moving += bool(fx) or s["transition"]["type"] == "morph"
        for e in fx:
            el = els.get(e["spid"])
            if el is None:
                continue
            x0, y0, x1, y1 = el["x"], el["y"], el["x"] + el["w"], el["y"] + el["h"]
            off = x1 <= 0.02 or y1 <= 0.02 or x0 >= 13.31 or y0 >= 7.48
            if off and not (el.get("meta") or {}).get("offcanvas") and e["kind"] != "travel":
                out.append(Check("motion.plan", "fail", f"'{el['name']}' animates ({e['kind']}) but sits off the slide", [], n))
        if s["transition"]["type"] == "morph":
            carried = prev_morph & set(s.get("morph_objects", []))
            for e in fx:
                if e["shape"] in carried and e["kind"] in ENTRANCE and not e.get("ambient"):
                    out.append(Check("motion.plan", "warn", f"'{e['shape']}' arrives by Morph and also has an entrance "
                                     f"({e['kind']}): it is hidden while the Morph plays", [], n))
        if "object_animation" in s.get("motion", []) and not fx:
            out.append(Check("motion.plan", "warn", "the slide is meant to animate but has no effects", [], n))
        segs = _timeline(fx)
        auto = segs[0]
        if auto > longest[0]:
            longest = (auto, n)
        if auto > 15:
            out.append(Check("motion.plan", "warn", f"the build plays for {auto:.0f}s before the slide is complete - "
                             "split it across clicks or shorten it", [], n))
        prev_morph = set(s.get("morph_objects", []))
    fails = [c for c in out if c.status == "fail"]
    where = f"{len(fails)} animated shape(s) need attention (listed below)" if fails else "every animated shape is on the slide"
    out.insert(0, Check("motion.plan", "fail" if fails else "pass",
                        f"{n_fx} effects on {moving} moving slides; {where}; longest "
                        f"automatic build {longest[0]:.1f}s (slide {longest[1]})"))
    out += check_transition_runs(manifest)
    return out


def check_transition_runs(manifest: dict) -> list[Check]:
    """Never three identical cuts in a row (SKILL.md): the planner varies them, so a run left in a deck was pinned by
    the spec. Morph is exempt (each one carries something different), so are appendix pages (a quick fade each, by
    design) and a deck with motion: none (fades only). 2.0 trials: six Brief fades in a row and QA said nothing."""
    if ((manifest.get("meta") or {}).get("motion")) == "none":
        return []
    cuts = [(s["index"], s["transition"]["type"]) for s in manifest["slides"][1:] if not s.get("appendix")]
    runs, k = [], 0
    while k < len(cuts):
        j = k
        while j + 1 < len(cuts) and cuts[j + 1][1] == cuts[k][1] and cuts[j + 1][0] == cuts[j][0] + 1:
            j += 1
        if j - k >= 2 and cuts[k][1] not in ("morph", "none"):
            runs.append((cuts[k][0], cuts[j][0], cuts[k][1]))
        k = j + 1
    if not runs:
        return [Check("motion.transitions", "pass", "no three identical transitions in a row")]
    return [Check("motion.transitions", "warn", f"slides {a}-{b} all enter with {t}: three identical cuts in a row "
                  "read as a template. Unpin `transition:` on one of them, or pin a different one", [], a)
            for a, b, t in runs]


def movie_motion(mp4: Path, frames_dir: Path, fps: float = 4.0) -> dict:
    """Frame-difference an exported movie. Returns activity windows (seconds) and a strip image."""
    from PIL import Image, ImageChops
    frames_dir.mkdir(parents=True, exist_ok=True)
    for f in frames_dir.glob("f*.png"):
        f.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps={fps},scale=320:-1", str(frames_dir / "f%04d.png")],
                   check=True)
    files = sorted(frames_dir.glob("f*.png"))
    diffs = []
    prev = None
    for f in files:
        im = Image.open(f).convert("L")
        if prev is not None:
            diffs.append(sum(ImageChops.difference(im, prev).histogram()[10:]))
        prev = im
    # static holds difference to exactly 0; a small orbiting satellite or a ripple scores ~90,
    # so a low threshold catches ambient loops without counting encoder noise
    active = [d > 24 for d in diffs]
    windows, start = [], None
    for i, a in enumerate(active + [False]):
        if a and start is None:
            start = i
        elif not a and start is not None:
            windows.append((round(start / fps, 2), round((i + 1) / fps, 2)))
            start = None
    return {"frames": len(files), "duration_s": round(len(files) / fps, 2), "motion_windows": windows,
            "moving_seconds": round(sum(active) / fps, 2), "diffs": diffs}


def check_movie(info: dict, manifest: dict) -> list[Check]:
    animated = sum(1 for s in manifest["slides"] if "object_animation" in s["motion"] or "morph_transition" in s["motion"])
    n_windows = len(info["motion_windows"])
    # living diagrams (endless packets, halos, orbits) keep slides moving between cuts, so their windows merge:
    # motion that fills most of the movie is as much proof as one window per cut
    living = info["moving_seconds"] >= 0.6 * max(info["duration_s"], 0.01)
    status = "pass" if info["moving_seconds"] > 0 and (n_windows >= max(1, manifest["slide_count"] - 1) or living) else "warn"
    return [Check("motion.movie", status,
                  f"PowerPoint's movie export shows motion in {n_windows} windows ({info['moving_seconds']}s of "
                  f"{info['duration_s']}s) across {manifest['slide_count']} slides ({animated} with object animation or Morph)"
                  + ("; ambient loops keep the slides alive between cuts" if living and n_windows < manifest["slide_count"] - 1
                     else ""))]


def motion_strip(frames_dir: Path, info: dict, out: Path, fps: float = 4.0, max_frames: int = 32) -> Path:
    """One image of frames sampled inside each motion window: evidence that motion renders."""
    from PIL import Image, ImageDraw
    files = sorted(frames_dir.glob("f*.png"))
    picks = []
    for a, b in info["motion_windows"]:
        for t in (a, (a + b) / 2, b):
            i = min(len(files) - 1, int(t * fps))
            if not picks or picks[-1][0] != i:
                picks.append((i, t))
    if len(picks) > max_frames:
        step = len(picks) / max_frames
        picks = [picks[int(k * step)] for k in range(max_frames)]
    if not picks:
        picks = [(0, 0.0)]
    w, h = Image.open(files[0]).size
    cols = 8
    rows = (len(picks) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 18)), (14, 14, 14))
    d = ImageDraw.Draw(sheet)
    for k, (i, t) in enumerate(picks):
        x, y = (k % cols) * w, (k // cols) * (h + 18)
        sheet.paste(Image.open(files[i]).convert("RGB"), (x, y + 18))
        d.text((x + 4, y + 3), f"{t:5.2f}s", fill=(200, 200, 200))
    sheet.save(out)
    return out
