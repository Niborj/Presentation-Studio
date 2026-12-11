"""Narrative planning helpers.

    python -m cps.plan --mode executive --minutes 20 [--slides N] [--skeleton out.yaml] [--ingest DIR | --evidence ...]

Prints the recommended arc (beats -> candidate archetypes) for a presentation mode
and an appropriate slide count. With --skeleton, writes a starter deck spec whose
beats Claude then fills from the source digest and fact ledger. A beat fills two slides
at most: past that the plan is shorter than asked and says so. With --ingest (or
--evidence) the beats the brief cannot feed (no figures, quotes or pictures) are dropped.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

# minutes per slide by mode (live delivery)
PACE = {"executive": 2.0, "pitch": 1.6, "keynote": 1.0, "strategy": 2.2, "technical": 1.8, "training": 2.5,
        "proposal": 2.5, "review": 2.0, "readout": 2.0, "competitive": 1.8, "workshop": 4.0, "launch": 1.2}

# Several story shapes per mode (references/variety.md): the first is the classic for the mode; the others open,
# develop and close differently. `./cps plan` suggests the one not used by the last two decks of that mode.
ARC_SHAPES = {
    "executive": {
        "pyramid": ("Answer first, then the support, then the decision", [
            ("Thesis", ["title"]), ("The answer up front", ["exec_summary"]),
            ("Why now - the shift", ["big_number", "stat_row", "timeline", "trend"]),
            ("What it costs to stand still", ["comparison", "chart", "statement", "iceberg", "tco"]),
            ("The approach", ["pillars", "before_after", "bento", "hub_spoke", "benefits"]),
            ("Proof", ["case_study", "quote", "stat_row", "commitments", "voices"]),
            ("Plan and risk", ["roadmap", "gantt", "options", "matrix", "risks", "scenarios", "okrs"]), ("The decision we need", ["cta"]), ("Close", ["closing"])]),
        "decision-memo": ("The decision on slide two, the options weighed, the recommendation defended", [
            ("Thesis", ["title"]), ("The decision we need", ["statement", "big_number"]),
            ("The options", ["options", "matrix", "scenarios", "decision_tree", "pros_cons"]), ("What each costs", ["table", "range_bars", "chart", "tco"]),
            ("The recommendation", ["pillars", "ring_list", "exec_summary"]), ("What makes it safe", ["case_study", "quote"]),
            ("Plan, owners, dates", ["roadmap", "cta", "raci", "okrs"]), ("Close", ["statement", "closing"])]),
        "exposure-first": ("Start from the risk the board carries, then show it shrinking", [
            ("Thesis", ["title"]), ("The exposure", ["big_number", "dot_matrix", "stat_row", "iceberg", "heatmap"]),
            ("How it got here", ["timeline", "before_after", "impact_chain"]), ("Where it bites", ["hub_spoke", "capability_grid", "risks", "kill_chain"]),
            ("What closes it", ["flow", "layers", "pillars"]), ("Evidence it works", ["ring_stats", "case_study", "chart", "trend", "kpi"]),
            ("The ask", ["cta"]), ("Close", ["closing"])]),
    },
    "pitch": {
        "situation-complication": ("Their world, what is changing, why the current approach breaks, the way out", [
            ("Their world", ["title"]), ("What is changing for them", ["statement", "timeline", "big_number"]),
            ("Why the current approach breaks", ["before_after", "comparison", "iceberg", "myths"]),
            ("Outcome we deliver", ["pillars", "stat_row", "use_cases", "equation", "benefits"]), ("How it works", ["orbit", "hub_spoke", "flow", "process"]),
            ("Proof", ["case_study", "quote", "photo_split", "voices"]), ("Why Cato", ["bento", "globe", "comparison"]),
            ("Path to value", ["options", "roadmap", "plans", "waves"]), ("Next step", ["cta"]), ("Close", ["closing"])]),
        "proof-first": ("Open on what a customer got, then explain how, then make it theirs", [
            ("Their world", ["title"]), ("What a customer got", ["case_study", "quote", "big_number", "voices", "commitments"]),
            ("The number that matters", ["ring_stats", "stat_row", "chart"]), ("How it worked", ["flow", "process", "orbit", "storyboard"]),
            ("Point for point", ["comparison", "table"]), ("What it looks like for you", ["roadmap", "options", "plans", "use_cases"]),
            ("Next step", ["cta"]), ("Close", ["statement", "closing"])]),
        "question-led": ("A question the room is already asking, answered one slide at a time", [
            ("Their world", ["title"]), ("The question", ["statement"]), ("How we got here", ["timeline", "before_after"]),
            ("What the answer has to do", ["ring_list", "capability_grid", "principles", "bullseye"]), ("The answer", ["hub_spoke", "orbit", "bento"]),
            ("Does it hold up", ["range_bars", "chart", "quote", "radar", "trend"]), ("Ways to start", ["options"]), ("Next step", ["cta"]),
            ("Close", ["closing"])]),
    },
    "keynote": {
        "tension-release": ("Cold open, tension, the turn, the new idea, the call to belief", [
            ("Cold open", ["title", "statement"]), ("The old world", ["statement", "timeline", "storyboard"]),
            ("Tension", ["big_number", "statement", "impact_chain", "pictogram"]), ("Turn", ["before_after", "statement"]),
            ("The new idea", ["orbit", "pillars", "zoom_focus", "equation", "anatomy"]), ("Make it real", ["device", "globe", "flow", "photo_split"]),
            ("Proof / human moment", ["quote", "case_study"]), ("Call to belief", ["statement", "principles"]), ("Close", ["closing"])]),
        "three-acts": ("Three chapters, each with its own turn", [
            ("Cold open", ["title"]), ("Act one", ["section"]), ("The world as it was", ["statement", "big_number", "day_in_life", "pictogram"]),
            ("Act two", ["section"]), ("The break", ["before_after", "dot_matrix", "impact_chain"]), ("The new shape", ["orbit", "globe"]),
            ("Act three", ["section"]), ("Who it is for", ["quote", "photo_split", "voices"]), ("Close", ["statement", "closing"])]),
        "manifesto": ("A short list of beliefs, each one shown, not argued", [
            ("Cold open", ["title"]), ("We believe", ["ring_list", "principles"]), ("Belief one, shown", ["statement", "big_number"]),
            ("Belief two, shown", ["device", "flow"]), ("Belief three, shown", ["image_ring", "globe"]),
            ("What it adds up to", ["statement", "equation"]), ("Close", ["closing"])]),
    },
    "strategy": {
        "options-to-decision": ("Purpose, where we are, the options, the recommendation, owners", [
            ("Purpose", ["title"]), ("Where we are", ["exec_summary", "stat_row", "swot", "status"]), ("Options", ["options", "matrix", "comparison", "scenarios", "decision_tree", "forces", "pros_cons"]),
            ("Recommendation", ["pillars", "statement", "pyramid", "bullseye", "north_star"]), ("Plan", ["roadmap", "gantt", "timeline", "waves", "okrs", "dependencies"]), ("Risks", ["table", "matrix", "risks", "forces", "change_impact"]),
            ("Decisions and owners", ["cta", "raci", "decisions"]), ("Close", ["closing"])]),
        "from-to": ("Today against where we want to be, then the bridge", [
            ("Purpose", ["title"]), ("From", ["before_after", "comparison", "iceberg", "day_in_life"]), ("To", ["bento", "orbit", "pyramid", "principles", "north_star"]),
            ("The gap", ["range_bars", "table", "chart", "gap", "radar"]), ("The bridge", ["roadmap", "process", "waves", "dependencies", "change_impact"]),
            ("What we stop doing", ["ring_list", "statement", "do_dont"]), ("Decisions and owners", ["cta"]), ("Close", ["closing"])]),
    },
    "technical": {
        "progressive-disclosure": ("Problem, requirements, architecture, the data path, step by step, rollout", [
            ("Problem in one line", ["title"]), ("Requirements and constraints", ["capability_grid", "table", "criteria", "standards"]),
            ("Architecture overview", ["layers", "orbit", "hub_spoke", "anatomy"]), ("Data path", ["flow", "policy_rule"]),
            ("How it works step by step", ["process", "cycle", "swimlanes", "kill_chain"]), ("Operations", ["device", "demo", "globe"]),
            ("Comparison / trade-offs", ["comparison", "table", "harvey"]), ("Rollout", ["roadmap", "waves", "site_profile", "dependencies"]), ("Next steps", ["cta"]),
            ("Close", ["closing"])]),
        "request-journey": ("Follow one request end to end, then zoom out to the architecture", [
            ("Problem in one line", ["title"]), ("One request, end to end", ["sequence"]),
            ("Where it is inspected", ["flow", "zoom_focus", "policy_rule"]), ("The architecture around it", ["topology", "layers"]),
            ("What can go wrong", ["sequence", "matrix", "kill_chain", "incident"]), ("Operating it", ["screen", "demo"]),
            ("Rolling it out", ["build_step", "roadmap", "waves"]), ("Next steps", ["cta"]), ("Close", ["closing"])]),
        "build-it-up": ("Start from nothing and add one part per slide until the system stands", [
            ("Problem in one line", ["title"]), ("The starting point", ["topology", "statement", "site_profile"]),
            ("Step one", ["build_step"]), ("Step two", ["build_step"]), ("Step three", ["build_step"]),
            ("The whole system", ["topology", "orbit"]), ("Trade-offs", ["comparison", "table", "harvey"]), ("Next steps", ["cta"]),
            ("Close", ["closing"])]),
    },
    "training": {
        "concept-to-practice": ("Objectives, why it matters, the concept, step by step, check, recap", [
            ("What you will learn", ["title", "agenda", "day_plan"]), ("Why it matters", ["statement", "big_number", "myths"]),
            ("Concept", ["zoom_focus", "pillars", "bento", "anatomy", "glossary", "equation"]), ("Step by step", ["process", "flow", "swimlanes", "storyboard"]),
            ("Walkthrough", ["device", "demo"]), ("Check your understanding", ["matrix", "comparison", "quiz"]),
            ("Recap", ["exec_summary", "takeaways"]), ("Close", ["closing"])]),
        "case-first": ("A real case first, then the concept that explains it, then practice", [
            ("What you will learn", ["title"]), ("The case", ["case_study", "source_page", "timeline", "incident", "storyboard"]),
            ("What went on", ["sequence", "flow", "kill_chain"]), ("The concept behind it", ["pillars", "cycle", "glossary"]),
            ("Spot it yourself", ["matrix", "table", "quiz", "do_dont"]), ("What to do", ["process", "ring_list"]), ("Recap", ["exec_summary", "takeaways"]),
            ("Close", ["closing"])]),
    },
    # ------------------------------------------------------------------ 2.0: six more deck types
    "proposal": {
        "requirement-led": ("What they asked for, how we answer each point, how we deliver, why us", [
            ("What you asked for", ["title"]), ("Our answer on one page", ["exec_summary"]),
            ("What we understood", ["ring_list", "pillars", "statement", "site_profile"]),
            ("How we meet each requirement", ["criteria", "table", "harvey", "standards"]),
            ("The solution", ["layers", "hub_spoke", "topology", "flow"]), ("What is in and what is not", ["scope"]),
            ("How we deliver", ["gantt", "roadmap", "raci"]), ("Risks and how we hold them", ["risks", "table"]),
            ("Why us", ["case_study", "stat_row", "quote", "commitments"]), ("Commercial frame", ["options", "table", "plans", "bom"]),
            ("Next step", ["cta"]), ("Close", ["closing"])]),
        "solution-first": ("Lead with the design, then show it answers every requirement", [
            ("What you asked for", ["title"]), ("The design in one picture", ["topology", "orbit", "layers"]),
            ("What it gives you", ["pillars", "bento"]), ("Requirement by requirement", ["criteria", "table"]),
            ("How it runs day to day", ["process", "switchboard", "device"]), ("Delivery plan", ["gantt", "roadmap", "waves"]),
            ("Who does what", ["raci", "team", "contacts"]), ("Questions you raised", ["faq"]), ("Next step", ["cta"]),
            ("Close", ["closing"])]),
        "risk-led": ("Start from what can go wrong in a change like this, and show each risk held", [
            ("What you asked for", ["title"]), ("What makes this change hard", ["statement", "big_number"]),
            ("The risks we see", ["risks"]), ("How the design removes them", ["before_after", "layers", "comparison"]),
            ("How the plan contains the rest", ["gantt", "build_step", "calendar"]),
            ("What we commit to", ["criteria", "scope", "commitments"]), ("Proof we have done it", ["case_study", "quote"]),
            ("Next step", ["cta"]), ("Close", ["closing"])]),
    },
    "review": {
        "scorecard-first": ("The numbers first, then what moved them, then what we need", [
            ("The period in a line", ["title"]), ("How we did", ["kpi", "stat_row", "ring_stats", "status", "okrs"]),
            ("What moved", ["waterfall", "chart", "range_bars"]), ("What went well and what did not", ["retro", "comparison"]),
            ("Where it stands by area", ["heatmap", "table", "map"]), ("What we learned", ["findings", "ring_list"]),
            ("Next period", ["roadmap", "gantt", "timeline", "waves"]), ("What we need from you", ["cta"]), ("Close", ["closing"])]),
        "story-of-the-quarter": ("Tell the period in order, then draw the lesson", [
            ("The period in a line", ["title"]), ("What happened", ["timeline", "calendar", "incident"]),
            ("The moment that mattered", ["big_number", "statement", "case_study"]), ("The numbers behind it", ["kpi", "chart"]),
            ("What we would do again", ["retro"]), ("What changes next", ["before_after", "roadmap"]),
            ("Asks and owners", ["cta", "decisions"]), ("Close", ["closing"])]),
        "goals-against-actuals": ("Goal by goal: what we said, what we did, what is left", [
            ("The period in a line", ["title"]), ("The goals we set", ["ring_list", "agenda"]),
            ("Where each one landed", ["criteria", "kpi", "okrs", "status"]), ("The gap and why", ["waterfall", "gap"]),
            ("Risks to the next period", ["risks", "matrix"]), ("The plan", ["roadmap", "gantt"]),
            ("Decisions we need", ["cta"]), ("Close", ["closing"])]),
    },
    "readout": {
        "verdict-first": ("The verdict up front, then the evidence, then what to do", [
            ("What we tested", ["title"]), ("The verdict", ["statement", "big_number", "exec_summary"]),
            ("Against the success criteria", ["criteria"]), ("What we found", ["findings"]),
            ("The numbers", ["kpi", "stat_row", "chart", "range_bars", "radar", "trend"]),
            ("What surprised us", ["quote", "source_page", "screen", "statement", "findings", "takeaways"]),
            ("What we recommend", ["recommendation"]), ("Path to production", ["roadmap", "gantt"]), ("Next step", ["cta"]),
            ("Close", ["closing"])]),
        "criteria-walk": ("One success criterion per slide, each with its evidence", [
            ("What we tested", ["title"]), ("How we tested", ["process", "topology", "scope", "site_profile"]),
            ("Criterion one", ["big_number", "screen", "range_bars", "statement"]), ("Criterion two", ["chart", "source_page", "before_after"]),
            ("Criterion three", ["stat_row", "device", "sequence"]), ("The scorecard", ["criteria", "table"]),
            ("What is still open", ["risks", "findings", "open_questions"]), ("What we recommend", ["recommendation", "cta"]),
            ("Close", ["closing"])]),
        "before-and-after": ("The estate before the trial, what changed, and the difference", [
            ("What we tested", ["title"]), ("Where you started", ["gap", "stat_row", "topology"]),
            ("What we changed", ["build_step", "before_after"]), ("What moved", ["waterfall", "kpi", "chart"]),
            ("What users noticed", ["quote", "findings"]), ("What it means at full scale", ["big_number", "map", "dot_matrix"]),
            ("What we recommend", ["recommendation"]), ("Close", ["closing"])]),
    },
    "competitive": {
        "where-we-win": ("Their pitch, where it breaks, where we win, how to open", [
            ("Who we are up against", ["title"]), ("How they pitch", ["statement", "quote", "pillars"]),
            ("Where that breaks", ["before_after", "findings", "comparison", "iceberg", "myths"]), ("Where we win", ["battlecard"]),
            ("Point for point", ["harvey", "table", "comparison"]),
            ("Where we do not win", ["gap", "do_dont", "statement", "objections"]), ("What they will say about us", ["objections"]),
            ("Proof", ["case_study", "stat_row"]), ("How to open the conversation", ["talk_track", "ring_list"]),
            ("Close", ["closing"])]),
        "head-to-head": ("Criterion by criterion, with the evidence for each", [
            ("Who we are up against", ["title"]), ("The field", ["landscape", "matrix"]),
            ("What buyers compare", ["capability_grid", "ring_list", "radar"]), ("Architecture", ["comparison", "layers", "single_pass"]),
            ("Operations", ["comparison", "switchboard", "range_bars"]), ("Cost and time", ["waterfall", "chart", "options", "tco"]),
            ("The scorecard", ["harvey", "table"]), ("Where we do not win", ["gap", "statement", "do_dont", "objections"]),
            ("Traps to avoid", ["do_dont", "objections"]), ("Close", ["closing"])]),
        "objection-led": ("Start from the hardest thing they say, and answer it honestly", [
            ("Who we are up against", ["title"]), ("The hardest objection", ["statement"]),
            ("What is true in it", ["comparison", "swot", "pros_cons", "gap"]), ("What it leaves out", ["findings", "before_after"]),
            ("The questions that change the room", ["battlecard", "ring_list"]), ("They say, you say", ["objections"]),
            ("When to walk away", ["do_dont", "matrix"]), ("Close", ["closing"])]),
    },
    "workshop": {
        "diverge-converge": ("Open the question wide, then narrow to decisions and owners", [
            ("Why we are here", ["title"]), ("Today's plan", ["agenda", "day_plan"]), ("How we will work", ["do_dont", "ring_list"]),
            ("What we know", ["stat_row", "exec_summary", "findings", "open_questions"]), ("First exercise: open it up", ["exercise", "breakout_groups"]),
            ("Second exercise: narrow it down", ["exercise", "matrix"]), ("What we decided", ["criteria", "table", "decisions", "poll"]),
            ("Who does what by when", ["raci", "cta", "contacts", "parking_lot"]), ("Close", ["closing"])]),
        "discovery": ("Map today, name the pain, agree the target", [
            ("Why we are here", ["title"]), ("Today's plan", ["agenda"]), ("Who is in the room", ["team", "persona", "stakeholders"]),
            ("How it works today", ["topology", "flow", "process", "swimlanes", "customer_journey"]), ("Exercise: where it hurts", ["exercise"]),
            ("Ranking the pain", ["heatmap", "matrix", "gap", "poll", "bullseye"]), ("What good looks like", ["before_after", "maturity"]),
            ("Next steps and owners", ["cta", "parking_lot"]), ("Close", ["closing"])]),
        "teach-then-do": ("A short lesson, a check, then practice on a real case", [
            ("Why we are here", ["title"]), ("Today's plan", ["agenda"]), ("The idea in one picture", ["zoom_focus", "pillars", "cycle"]),
            ("Check", ["quiz", "poll"]), ("A worked case", ["case_study", "sequence", "screen"]), ("Your turn", ["exercise", "breakout_groups"]),
            ("What to take away", ["do_dont", "ring_list", "takeaways"]), ("Close", ["closing"])]),
    },
    "launch": {
        "whats-new": ("What shipped, why it matters, how to use it, how to talk about it", [
            ("The headline", ["title"]), ("Why now", ["statement", "big_number", "timeline"]), ("What is new", ["whats_new"]),
            ("The feature that matters most", ["spotlight", "device", "screen"]), ("How it works", ["flow", "process", "single_pass"]),
            ("Who it is for", ["persona", "positioning", "use_cases", "benefits"]), ("How to talk about it", ["talk_track", "objections"]),
            ("When and where", ["roadmap", "calendar", "map", "countdown", "waves"]), ("Close", ["closing"])]),
        "problem-to-product": ("The problem customers kept bringing us, and what we built for it", [
            ("The headline", ["title"]), ("What customers kept telling us", ["quote", "statement", "voices"]),
            ("Why it was hard", ["before_after", "comparison"]), ("What we built", ["spotlight", "orbit", "bento"]),
            ("See it", ["device", "screen", "demo"]), ("What it changes", ["stat_row", "kpi", "range_bars", "equation"]),
            ("How we position it", ["positioning"]), ("What is next", ["roadmap", "whats_new"]), ("Close", ["closing"])]),
        "demo-led": ("Show it first, explain it second", [
            ("The headline", ["title"]), ("Watch this", ["screen", "device", "demo"]),
            ("What you just saw", ["zoom_focus", "sequence", "build_step", "anatomy"]), ("Why it works", ["layers", "single_pass", "hub_spoke"]),
            ("Everything in the release", ["whats_new"]), ("Questions we expect", ["faq", "objections"]),
            ("Try it", ["cta", "exercise", "takeaways"]), ("Close", ["closing"])]),
    },
}
ARCS = {mode: next(iter(shapes.values()))[1] for mode, shapes in ARC_SHAPES.items()}   # the classic arc per mode


def recommend_count(mode: str, minutes: float | None = None, requested: int | None = None) -> int:
    if requested:
        return requested
    if minutes:
        return max(6, min(40, round(minutes / PACE.get(mode, 2.0))))
    return {"executive": 10, "pitch": 12, "keynote": 12, "strategy": 10, "technical": 12, "training": 14,
            "proposal": 14, "review": 12, "readout": 12, "competitive": 12, "workshop": 10, "launch": 12}.get(mode, 10)


# What a slide kind cannot be drawn without. A brief with no figures, quotes or pictures cannot fill a beat whose every
# candidate needs them (2.0 readout trial: "The numbers" and three "What surprised us" slides, a third of the arc).
# `./cps plan --ingest DIR` reads what the ingested sources hold and drops what they cannot feed.
NEEDS = {
    "figures": ("kpi", "stat_row", "ring_stats", "chart", "range_bars", "radar", "trend", "waterfall", "big_number",
                "dot_matrix", "tco", "okrs"),
    "quotes": ("quote", "voices"),
    "pictures": ("source_page", "screen", "device", "demo", "photo_split", "image_ring"),
}


def _need(kind: str) -> str | None:
    return next((what for what, kinds in NEEDS.items() if kind in kinds), None)


def evidence_of(folder: Path) -> set[str]:
    """What an ingested brief (`./cps ingest ... --out DIR`) can feed: figures, quotes, pictures."""
    folder = Path(folder)
    if folder.is_file():                                   # the digest or facts file itself: its folder holds the rest
        folder = folder.parent
    read = lambda name: json.loads((folder / name).read_text()) if (folder / name).exists() else []
    facts, images = read("facts.json"), read("images.json")
    have = set()
    if any(f.get("kind") in ("number", "table") for f in facts):
        have.add("figures")
    if any(f.get("kind") == "quote" for f in facts):
        have.add("quotes")
    if images or any((folder / "pages").glob("*.png")):
        have.add("pictures")
    return have


def _needs_of(kinds: list[str]) -> str | None:
    """What a beat needs when every one of its candidates needs something ("figures", "quotes or pictures")."""
    needs = [_need(k) for k in kinds]
    if not kinds or None in needs:
        return None
    return " or ".join(sorted(set(needs)))


def plan(mode: str, n: int, arc_name: str | None = None, evidence: set[str] | None = None) -> list[dict]:
    """The arc's beats fitted to n slides. With `evidence` (what the brief holds: figures, quotes, pictures) a candidate
    the brief cannot feed is dropped and a beat left with none is skipped. Extra slides go to the beats with the most
    candidates, middle ones first, each beat twice at most and its second slide led by another candidate (a third
    slide of one beat is padding: "Risks to the next period" five times over, 2.0 trials). When every beat that can
    take a second slide has one, the plan is shorter than n: the caller says so rather than pad."""
    shapes = ARC_SHAPES.get(mode, ARC_SHAPES["executive"])
    arc = shapes.get(arc_name, next(iter(shapes.values())))[1]
    beats = []
    for b, kinds in arc:
        kinds = list(kinds)
        if evidence is not None:
            kinds = [k for k in kinds if _need(k) is None or _need(k) in evidence]
            if not kinds:
                continue                                   # nothing in the brief for this beat: skip it, never fake it
        beats.append({"beat": b, "archetypes": kinds})
    if len(beats) < n:
        last, mid = len(beats) - 1, (len(beats) - 1) / 2

        def can_repeat(i: int) -> bool:
            a = beats[i]["archetypes"]
            return i not in (0, last) and len(a) >= 2 and not {"title", "closing"} & set(a)

        def unsure(i: int) -> bool:
            # a beat that may have nothing to show (every candidate needs evidence the brief may lack) is doubled last
            return evidence is None and _needs_of(beats[i]["archetypes"]) is not None
        open_ = sorted((i for i in range(len(beats)) if can_repeat(i)),
                       key=lambda i: (unsure(i), -min(len(beats[i]["archetypes"]), 4), abs(i - mid)))
        extra = set(open_[:n - len(beats)])
        stretched = []
        for i, b in enumerate(beats):
            stretched.append(b)
            if i in extra:
                a = b["archetypes"]
                stretched.append({"beat": f"{b['beat']} (2)", "archetypes": a[1:] + a[:1]})
        beats = stretched
    while len(beats) > n:
        beats.pop(len(beats) // 2)
    out = []
    for b in beats:
        needs = _needs_of(b["archetypes"]) if evidence is None else None
        out.append({"beat": b["beat"], "archetypes": b["archetypes"], **({"needs": needs} if needs else {})})
    return out


def skeleton(mode: str, n: int, title: str = "", arc_name: str | None = None, look: str | None = None,
             seed: int = 0, evidence: set[str] | None = None) -> dict:
    """A starter spec. Each beat's archetype is taken in turn from its candidates (by the seed), not always the
    first, so two skeletons for one mode do not start out identical; a beat's second slide never repeats its first."""
    slides, first = [], {}
    for i, b in enumerate(plan(mode, n, arc_name, evidence)):
        opts = b["archetypes"]
        a = opts[(seed + i) % len(opts)] if b["beat"] not in ("Close",) or len(opts) == 1 else opts[-1]
        base = b["beat"][:-4] if b["beat"].endswith(" (2)") else b["beat"]
        if a == first.get(base) and len(opts) > 1:
            a = next(o for o in opts if o != a)
        first.setdefault(base, a)
        todo = "fill from digest; cite facts"
        if b.get("needs"):
            todo += f"; drop this slide if the brief has no {b['needs']}"
        slides.append({"archetype": a, "beat": b["beat"], "alternatives": [o for o in opts if o != a], "TODO": todo})
    from .compose.looks import MODE_LOOK
    return {"meta": {"title": title or "TODO", "mode": mode, "look": look or MODE_LOOK.get(mode, "obsidian"), "arc": arc_name or "",
                     "slide_count": len(slides)}, "sources": [], "facts": [], "slides": slides}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="executive", choices=list(ARC_SHAPES))
    ap.add_argument("--minutes", type=float)
    ap.add_argument("--slides", type=int)
    ap.add_argument("--arc", help="one of the mode's arcs (default: the one the recent decks have not used)")
    ap.add_argument("--skeleton", type=Path)
    ap.add_argument("--ingest", type=Path, help="the folder `./cps ingest --out` wrote: beats the sources cannot feed "
                    "(no figures, quotes or pictures) are dropped")
    ap.add_argument("--evidence", help="what the brief holds, when it was not ingested: any of figures,quotes,pictures "
                    "or none")
    a = ap.parse_args(argv)
    n = recommend_count(a.mode, a.minutes, a.slides)
    evidence = None
    if a.ingest:
        evidence = evidence_of(a.ingest)
    if a.evidence:
        evidence = {w.strip() for w in a.evidence.split(",") if w.strip() and w.strip() != "none"}
        unknown = evidence - set(NEEDS)
        if unknown:
            ap.error(f"--evidence takes figures, quotes, pictures or none (not {', '.join(sorted(unknown))})")
    from . import variety
    from .compose.looks import LOOKS
    past = variety.recent()
    shapes = ARC_SHAPES[a.mode]
    arc = a.arc if a.arc in shapes else variety.suggest_arc(a.mode, shapes, past)
    look, other_fit = variety.suggest_look(a.mode, past)
    beats = plan(a.mode, n, arc, evidence)
    extra = {}
    if len(beats) < n:
        # never pad: a beat on three slides reads as filler (2.0 trials)
        extra["shorter_than_asked"] = (
            f"The {arc} arc fills {len(beats)} slides with no beat on more than two; {n} were asked for. Build "
            f"{len(beats)}, or add what the brief really holds (a chapter divider, an appendix page, another arc's beat) "
            "rather than repeat a beat.")
    if evidence is None and any(b.get("needs") for b in beats):
        extra["evidence"] = ("A beat marked `needs` can only be drawn from figures, quotes or pictures. Drop it if the "
                             "brief has none, or plan again with --ingest DIR (or --evidence) and the planner drops it.")
    elif evidence is not None:
        extra["evidence"] = f"The brief holds: {', '.join(sorted(evidence)) or 'no figures, quotes or pictures'}."
    print(json.dumps({
        "mode": a.mode, "slides": len(beats), **({"asked": n} if len(beats) != n else {}), **extra,
        "arc": arc, "arc_idea": shapes[arc][0],
        "other_arcs": {k: v[0] for k, v in shapes.items() if k != arc},
        "look": look, "look_summary": LOOKS[look].summary,
        "other_looks_for_this_mode": other_fit,
        "recent_decks": [f"{r['at']}  {r['mode']}/{r.get('arc') or '-'}  {r.get('look')}  {r['title']}" for r in past[-5:]],
        "fresh_slide_types": variety.suggest_archetypes(past)["fresh"],
        "worn_slide_types": variety.suggest_archetypes(past)["worn"],
        "variety": "Use the suggested arc and look unless the brief or audience says otherwise; set meta.arc and meta.look. "
                   "Where the content has the shape of a fresh slide type, prefer it to a worn one (a comparison can be a "
                   "before_after, a list a ring_list or a maturity staircase, three numbers a ring_stats or dot_matrix). "
                   "Each deck is dealt its own layouts, corner style, frame mark and progress device, steering away from "
                   "what the last decks used; a rebuild keeps them, `--reshuffle` deals again, a slide's `variant` fixes one.",
        "beats": beats}, indent=1))
    if a.skeleton:
        import yaml, zlib
        a.skeleton.write_text(yaml.safe_dump(skeleton(a.mode, n, arc_name=arc, look=look, seed=zlib.crc32(str(time.time()).encode()),
                                                      evidence=evidence),
                                             sort_keys=False, allow_unicode=True))


if __name__ == "__main__":
    main()
