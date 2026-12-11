"""Content QA: headlines, evidence traceability, Brand Hub voice and naming, narrative shape."""
from __future__ import annotations

import re

from .result import Check

GENERIC = {"overview", "introduction", "agenda", "background", "summary", "our solution", "solution", "the problem",
           "problem", "about us", "who we are", "next steps", "questions", "q&a", "conclusion", "benefits", "features",
           "architecture", "use cases", "challenges", "why cato", "thank you"}
# Brand Hub product terminology: wrong -> right
NAMING = {
    r"\bCato SASE Cloud Platform\b": "Cato SASE Platform",
    r"\bCato SASE Cloud\b(?! Platform)": "Cato SASE Platform",
    r"\bCato XDR Network Stories\b": "Cato Network Stories for XDR",
    r"\bCato Client ZTNA\b": "Cato Client",
    r"\bCato Universal ZTNA Client\b": "Cato Client",
    r"\bZTNA/SDP\b": "Cato Client",
}
HYPE = r"\b(revolutionary|game[- ]chang\w*|best[- ]in[- ]class|world[- ]class|cutting[- ]edge|unparalleled|next[- ]gen(eration)? leader|silver bullet)\b"
FEAR = r"\b(nightmare|catastroph\w*|devastat\w*|terrifying|apocalyp\w*|doomsday)\b"
NUMBER = re.compile(r"(?<![\w.])(\$?\d[\d,.]*\s?(%|x|×|k|K|M|B|bn|million|billion|ms|seconds|minutes|hours|days|PoPs|countries)?)(?![\w])")

# 2.0: what makes a deck its type. Each entry: the slide kinds any one of which will do, the check's id, and how the
# note names what is missing. A missing part is a warning to the author, never a failed build.
EXPECTS = {
    "proposal": ((("criteria", "table", "harvey", "raci"), "narrative.requirements",
                  "a slide that answers the requirements one by one"),),
    "review": ((("kpi", "stat_row", "ring_stats", "chart", "waterfall", "range_bars", "big_number"), "narrative.numbers",
                "the numbers the period is judged on"),),
    "readout": ((("findings", "criteria", "table"), "narrative.evidence", "what was found, against the success criteria"),
                (("recommendation", "cta"), "narrative.ask", "a recommendation or a next step")),
    "competitive": ((("battlecard", "harvey", "comparison", "objections", "table", "landscape"), "narrative.comparison",
                     "a point-for-point comparison"),),
    "workshop": ((("exercise", "quiz"), "narrative.exercise", "something for the room to do"),),
    "launch": ((("whats_new", "spotlight", "device", "screen", "demo"), "narrative.news", "the thing that shipped"),),
}


# Numbers a layout sets as the slide's frame rather than as claims (2.0): an exercise's timebox, the times on a day
# plan or an incident log, and the counts a layout works out from the items it was given ("3 at risk"). A layout
# marks them by naming the element so; a number the author wrote as a claim keeps its own name and is checked.
FRAME_PREFIX = ("Timer", "Clock", "Time ")
FRAME_SUFFIX = (" Time", " Minutes", " Count", " Tally")
CLOCK = re.compile(r"\d{1,2}[:.]\d{2}(\s*(am|pm))?(\s*[-–]\s*\d{1,2}[:.]\d{2}(\s*(am|pm))?)?", re.I)


def _slide_text(s: dict) -> list[tuple[str, str]]:
    return [(e["name"], e.get("text") or "") for e in s["elements"] if e.get("text")]


def check_content(spec: dict, manifest: dict) -> list[Check]:
    out: list[Check] = []
    facts = spec.get("facts", []) or []
    fact_text = " ".join(str(f.get("text", "")) + " " + str(f.get("value", "")) for f in facts)
    sources = {s["id"]: s for s in spec.get("sources", []) or []}
    allowed_numbers = set(re.findall(r"\d[\d,.]*", fact_text))
    slide_specs = spec.get("_expanded_slides") or spec["slides"]
    for s in manifest["slides"]:
        n = s["index"]
        arch = s["archetype"].split(":")[0]
        texts = _slide_text(s)
        head = next((t for name, t in texts if name in ("Headline", "Statement")), None) or \
            next((e["text"] for e in s["elements"] if e["role"] == "title" and e.get("text")
                  and e["name"].lstrip("!") not in ("Quote", "Hero Number")), None)   # '!!' marks a Morph pair


        if arch not in ("title", "closing", "section", "statement", "quote", "agenda") and not head:
            out.append(Check("content.headline_missing", "warn", "content slide without a takeaway headline", [], n))
        if head and arch not in ("agenda", "closing"):
            words = head.split()
            if head.strip().lower().rstrip(".") in GENERIC or len(words) <= 2:

                out.append(Check("content.headline_generic", "warn", f"headline reads as a topic label: '{head}' - state the takeaway", [], n))
            if len(words) > 16:
                out.append(Check("content.headline_long", "warn", f"headline has {len(words)} words (aim for <= 14)", [], n))
            if head.rstrip().endswith("!"):
                out.append(Check("content.voice", "warn", "exclamation mark in headline - Cato voice is calmly confident", [], n))
        # numbers must be traceable to the fact ledger / sources
        sp = slide_specs[n - 1] if n - 1 < len(slide_specs) else {}
        slide_facts = set(sp.get("facts", []) if isinstance(sp, dict) else [])
        for name, t in texts:
            if name.startswith(("Step", "Point", "Agenda", "Section Number", "Callout", "Event")) and name.endswith(("Number", "Badge")):
                continue
            if name in ("Folio", "Chapter Number") or name.startswith(("!!Chapter", "Index Page", "Index Entry", "Footer")):
                continue  # page and chapter numbers are navigation, not claims (an appendix index, its links)
            if arch == "calendar" and (name.startswith("Day ") or name.endswith(" Date") or name == "Calendar Month"):
                continue  # a calendar's days and event dates are the frame, not claims
            if name.startswith(FRAME_PREFIX) or name.endswith(FRAME_SUFFIX):
                continue  # a timebox, a clock time, a count of the slide's own items: the frame, not a claim
            if CLOCK.fullmatch(t.strip()):
                continue  # a time of day ("09:30", "14:00-15:30") on an agenda or an incident log

            for mt in NUMBER.finditer(t):
                raw = mt.group(1)
                digits = re.sub(r"[^\d.,]", "", raw)
                if not digits or (re.fullmatch(r"0?\d", digits) and not mt.group(2)):
                    continue  # ordinals and single digits used as labels
                if re.fullmatch(r"(19|20)\d\d", digits):
                    continue  # years
                if digits.strip(".,") not in allowed_numbers and not slide_facts:
                    out.append(Check("content.unsupported_number", "fail",
                                     f"'{raw}' in '{name}' is not traceable to a fact in the ledger", [t[:90]], n))
        for name, t in texts:
            for pat, right in NAMING.items():
                if re.search(pat, t, re.I):          # zone and panel labels are set in capitals
                    out.append(Check("brand.naming", "fail", f"use '{right}' (Brand Hub product naming) in '{name}'", [t[:90]], n))
            if re.search(HYPE, t, re.I):
                out.append(Check("brand.voice", "warn", f"hype language in '{name}' - substance over hype", [t[:90]], n))
            if re.search(FEAR, t, re.I):
                out.append(Check("brand.voice", "warn", f"fear language in '{name}' - confidence over fear", [t[:90]], n))
        if arch == "quote" and isinstance(sp, dict) and not (sp.get("source") or sp.get("facts")):
            out.append(Check("content.quote_source", "fail", "quote without a source - quotes must be verbatim and attributable", [], n))
        if arch == "case_study" and isinstance(sp, dict) and not (sp.get("source") or sp.get("facts")):
            out.append(Check("content.case_source", "fail", "customer outcomes without a source", [], n))
    # fact ledger integrity
    for f in facts:
        if f.get("source") and f["source"] not in sources:
            out.append(Check("content.fact_source", "fail", f"fact {f.get('id')} cites unknown source {f['source']}"))
        if not f.get("source") and not f.get("assumption"):
            out.append(Check("content.fact_source", "warn", f"fact {f.get('id')} has no source - mark it as an assumption or cite it"))
    # narrative shape
    arch = [s["archetype"].split(":")[0] for s in manifest["slides"]]
    mode = spec.get("meta", {}).get("mode", "executive")
    if arch and arch[0] != "title":
        out.append(Check("narrative.opening", "warn", "deck does not open on a title slide"))
    # the story ends where the appendix begins: its reference pages come after the close
    main = [s for s in manifest["slides"] if not s.get("appendix")] or manifest["slides"]
    arch_main = [s["archetype"].split(":")[0] for s in main]
    expanded = [s for s in (spec.get("_expanded_slides") or spec.get("slides") or [{}]) if not s.get("_appendix")]
    last = (expanded or [{}])[-1]
    asks = isinstance(last, dict) and bool(last.get("ask"))       # a last slide carrying the ask is a call to action
    if arch_main and arch_main[-1] not in ("closing", "cta") and not asks:
        out.append(Check("narrative.closing", "warn", "deck does not end on a closing or call to action"))
    if mode in ("executive", "pitch", "strategy", "proposal", "review") and "cta" not in arch:
        out.append(Check("narrative.ask", "warn", f"{mode} deck without an explicit call to action (cta)"))
    # 2.0: the slide that makes a deck its type (references/storytelling-rules.md); the first names say what to add
    for kinds_, check_id, what in EXPECTS.get(mode, ()):
        if not any(k in arch for k in kinds_):
            out.append(Check(check_id, "warn", f"{mode} deck without {what} ({', '.join(kinds_[:3])})"))
        else:
            # the pass is said too, so the report shows the deck type was checked (2.0 readout trial: no line at all)
            at = [f"{i} ({a})" for i, a in enumerate(arch, 1) if a in kinds_]
            out.append(Check(check_id, "pass", f"{mode} deck has {what}: {'slide' if len(at) == 1 else 'slides'} "
                             + ", ".join(at[:3]) + (f" and {len(at) - 3} more" if len(at) > 3 else "")))
    if mode == "executive" and "exec_summary" not in arch[:3]:
        out.append(Check("narrative.pyramid", "warn", "executive deck without an executive summary near the front"))
    want = spec.get("meta", {}).get("slide_count")
    if want and abs(want - len(arch)) > max(1, round(0.15 * want)):
        out.append(Check("narrative.length", "warn", f"{len(arch)} slides vs requested {want}"))
    statements = arch.count("statement")
    if statements > max(1, len(arch) // 3):
        out.append(Check("narrative.pacing", "warn", f"{statements} statement slides - big moments lose force when overused"))
    assumptions = [f for f in facts if f.get("assumption")]
    if assumptions:
        out.append(Check("content.assumptions", "info", f"{len(assumptions)} material assumptions flagged",
                         [f"{f.get('id')}: {f.get('text')}" for f in assumptions]))
    return out
