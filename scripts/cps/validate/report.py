"""qa-report.md writer."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path

from .result import Check, summarize

ICON = {"pass": "PASS", "warn": "WARN", "fail": "FAIL", "info": "INFO"}
SECTIONS = [
    ("PowerPoint package", ("package.", "slides.", "images.", "fonts.")),
    ("Animation and transitions", ("animation.", "motion.")),
    ("Visual design", ("text.", "layout.", "render.", "image.", "brand.palette", "deck.")),
    ("Brand and content", ("content.", "brand.naming", "brand.voice", "narrative.")),
]


def write(path: Path, *, title: str, checks: list[Check], manifest: dict, outputs: dict, limitations: list[str],
          warnings: list[str], meta: dict) -> Path:
    s = summarize(checks)
    verdict = "READY" if s["fail"] == 0 else "NEEDS FIXES"
    L = [f"# QA report - {title}", "",
         f"Built {datetime.now():%Y-%m-%d %H:%M} | mode **{meta.get('mode')}** | motion **{meta.get('motion')}** "
         f"| trigger **{meta.get('trigger')}** | theme **{meta.get('theme')}** | {manifest['slide_count']} slides", "",
         f"**Verdict: {verdict}** - {s['fail']} fail, {s['warn']} warn, {s['pass']} pass"
         + (f"; {len(dict.fromkeys(warnings))} composer note(s) to read at the end" if warnings else ""), ""]
    L += ["## Outputs", ""] + [f"- `{k}`: {v}" for k, v in outputs.items()] + [""]
    # motion classification table
    L += ["## Motion manifest", "",
          "| # | Archetype | Motion classes | Transition | Effects | Morph objects |",
          "|---|---|---|---|---|---|"]
    for sl in manifest["slides"]:
        L.append(f"| {sl['index']} | {sl['archetype']} | {', '.join(sl['motion'])} | {sl['transition']['type']} "
                 f"({sl['transition']['duration_ms']} ms) | {len(sl['effects'])} | {', '.join(sl['morph_objects']) or '-'} |")
    emb = [m for sl in manifest["slides"] for m in sl.get("embedded_media", [])]
    L += ["", f"Embedded (non-editable) motion elements: {len(emb)}" + ("" if not emb else " - " + ", ".join(m['file'] for m in emb)), ""]
    grouped = defaultdict(list)
    for c in checks:
        for name, prefixes in SECTIONS:
            if c.id.startswith(prefixes):
                grouped[name].append(c)
                break
        else:
            grouped["Other"].append(c)
    for name, _ in SECTIONS + [("Other", ())]:
        cs = grouped.get(name)
        if not cs:
            continue
        L += [f"## {name}", ""]
        for c in sorted(cs, key=lambda c: ({"fail": 0, "warn": 1, "info": 2, "pass": 3}[c.status], c.slide or 0)):
            where = f" (slide {c.slide})" if c.slide else ""
            L.append(f"- **{ICON[c.status]}** `{c.id}`{where}: {c.message}")
            # an assumption list is something the presenter has to read in full; other checks show their first few
            shown = c.details if c.id == "content.assumptions" else c.details[:4]
            for d in shown:
                L.append(f"    - {d}")
            if len(c.details) > len(shown):
                L.append(f"    - ... and {len(c.details) - len(shown)} more")
        L.append("")
    if warnings:
        L += ["## Composer notes", ""] + [f"- {w}" for w in dict.fromkeys(warnings)] + [""]
    L += ["## Known limitations", ""] + [f"- {x}" for x in limitations] + [""]
    path.write_text("\n".join(L))
    return path
