"""Voice QA: copy that reads as machine-written.

Generated decks drift into a recognisable register: stock buzzwords ("seamless", "unlock",
"leverage"), the "not just X, but Y" turn, a rhetorical question answered by the next words,
throat-clearing openers ("In today's...", "Moreover,") and dashes standing in for full stops.
None of it is wrong on its own; together it tells the audience nobody wrote the slide.
references/storytelling-rules.md ("Write like a person") has the rules and plain alternatives.

Verbatim quotes are never checked (they are the speaker's words), and neither are source lines.

1.26: more tells (the two-sentence "isn't X. It's Y." turn, "No X. No Y. Just Z.", staccato triples, label-colon
reveals, vague intensifiers, bold-label bullets), deck-wide rhythm checks (lists of three, repeated openers), and
two strengths. A **strong** tell - a stock word, an em dash, "not just X, but Y" and its family, a self-answered
question, a stock opener - **fails** a deck the studio wrote; a soft one (a spaced hyphen among them) warns. `meta.voice: source`
says the words are someone else's (a restyle of their deck): everything warns. A slide with `voice: verbatim` holds
quoted words (an RFP requirement, a policy text) and is not checked. Decks first built before 1.26 keep warnings.
"""
from __future__ import annotations

import re

from .result import Check

# word or phrase -> what a person would write instead
WORDS = {
    r"seamless(ly)?": "say what actually gets easier",
    r"robust": "say what it withstands",
    r"leverag(e|es|ed|ing)": "use",
    r"unlock(s|ed|ing)?": "say what becomes possible",
    r"empower(s|ed|ing)?": "say who can now do what",
    r"elevat(e|es|ed|ing)": "improve, or say how",
    r"harness(es|ed|ing)? (the|your|our|its|their|this|ai|data|power)": "use",   # the verb; a test or agent harness is fine
    r"streamlin(e|es|ed|ing)": "simplify, or say which steps go away",
    r"holistic": "complete, or name the parts",
    r"synerg(y|ies|istic)": "say what works together",
    r"transformative": "say what changes",
    r"paradigm( shift)?": "say what changed",
    r"tapestry": "drop it",
    r"delv(e|es|ing)": "look at",
    r"embark(s|ed|ing)?": "start",
    r"foster(s|ed|ing)?": "build, encourage",
    r"bolster(s|ed|ing)?": "strengthen",
    r"pivotal": "important, or say why",
    r"ever[- ](evolving|changing)": "drop it, or say what changed",
    r"fast[- ]paced": "drop it",
    r"game[- ]chang(er|ers|ing)": "say what changes",
    r"next[- ]level": "say how much better",
    r"supercharg\w*|turbocharg\w*": "say how much faster",
    r"unleash\w*": "say what it does",
    r"reimagin\w*": "rethink, redesign",
    r"future[- ]proof\w*": "say how long it lasts and why",
    r"state[- ]of[- ]the[- ]art": "say what is new",
    r"in today'?s (world|landscape|environment|digital|fast)": "start with the point",
    r"in an era (of|where)": "start with the point",
    r"(threat|security|digital|evolving|ever[- ]changing|business) landscape": "name the actual change",
    r"(the|your|our|this|a) (security |digital |transformation )?journey": "the work, the move, the rollout",
    r"navigat(e|ing) (the )?(complexit\w+|challenges)": "handle, or name the problem",
    r"at the end of the day": "drop it",
    r"it'?s worth noting( that)?": "drop it",
    r"look no further": "drop it",
    # 1.26
    r"cutting[- ]edge|bleeding[- ]edge": "say what is new",
    r"best[- ]in[- ]class|world[- ]class|industry[- ]leading": "say what it does better, with the evidence",
    r"revolutioni[sz]\w*|groundbreaking": "say what changes",
    r"testament to": "drop it, or say what it shows",
    r"underscor(e|es|ed|ing)": "show, or drop it",
    r"multifaceted|myriad|plethora": "say how many, or name them",
    r"meticulous(ly)?": "careful, or say what was checked",
    r"cornerstone|linchpin": "say what depends on it",
    r"utili[sz](e|es|ed|ing)": "use",
    r"facilitat(e|es|ed|ing)": "help, or say how",
    r"in order to": "to",
    r"when it comes to": "start with the subject",
    r"plays? an? (key|crucial|vital|pivotal|critical|important) role": "say what it does",
    r"it is important to (note|remember|understand)|needless to say|that being said": "drop it",
    r"at its core|in essence|simply put|put simply": "drop it",
    r"the (power|world|realm) of \w+": "name the thing",
    r"dive (in|into|deeper)": "look at",
    r"actionable insights?": "say what someone can now do",
    r"peace of mind": "say what stops going wrong",
    r"now more than ever|it'?s no secret( that)?|let that sink in": "drop it",
    r"that'?s where \w+( \w+)? comes? in": "say what it does",
    r"(a|the) (wide|broad|vast|diverse|comprehensive) (range|array|variety|suite|set) of": "name them, or say how many",
    r"(significantly|dramatically|drastically|substantially|vastly|massively|exponentially)": "say how much",
    r"truly|incredibly|remarkably": "drop it",
}
WORD_RE = [(re.compile(rf"\b({w})\b", re.I), alt) for w, alt in WORDS.items()]

# (pattern, what to do instead, strong). A strong tell fails a deck the studio wrote; a soft one warns.
PATTERNS = [
    (re.compile(r"\bnot (just|only|merely|simply)\b[^.;:!?]{1,80}?\bbut\b", re.I),
     "'not just X, but Y' - say Y", True),
    (re.compile(r"\b(isn't|is not|aren't|are not) (just|only|merely|simply)\b", re.I),
     "'isn't just X' - say what it is", True),
    (re.compile(r"\b(it'?s|it is|this is|that'?s) not (about )?[^.;:!?]{1,50}[,;.]\s*(it'?s|it is)\b", re.I),
     "'it's not X, it's Y' - say Y", True),
    # the same turn over two sentences: "The firewall isn't the perimeter. It's the bottleneck."
    (re.compile(r"\b(isn'?t|is not|aren'?t|are not|wasn'?t|was never|is no longer|doesn'?t|don'?t)\b[^.!?]{1,70}[.!?]\s+"
                r"(it'?s|it is|they'?re|they are|that'?s|this is|it was|it does|they do)\b", re.I),
     "'X isn't A. It's B.' - say what it is", True),
    (re.compile(r"\bno \w+[^.,!?]{0,24}[.,]\s+no \w+[^.,!?]{0,24}[.,]\s+(just|only)\b", re.I),
     "'No X. No Y. Just Z.' - say what there is", True),
    (re.compile(r"\bmore than (just )?an? \w+", re.I), "'more than a ...' - say what it is", False),
    (re.compile(r"\b(the )?(result|answer|catch|truth|kicker|difference|outcome|reality|bottom line|good news|secret|"
                r"best part|upshot|takeaway|twist)\?", re.I),
     "rhetorical question answered by itself - state the answer", True),
    (re.compile(r"\b(the )?(result|answer|takeaway|upshot|bottom line|best part|catch|kicker|truth|verdict|twist)\s*:\s+\S", re.I),
     "label-and-colon reveal ('The result: ...') - state it as a sentence", False),
    (re.compile(r"^(imagine|picture this|let'?s (dive|explore|unpack|take a look|be honest|be clear|face it)|"
                r"here'?s (the thing|why|what|how)|in a world where|ready to|think of it as|enter:?\s)\b", re.I),
     "throat-clearing opener - start with the point", True),
    (re.compile(r"(^|[.!?]\s+)(moreover|furthermore|additionally|ultimately|notably|importantly|crucially|overall|"
                r"in summary|in short|all in all|essentially|interestingly|arguably),", re.I),
     "essay connector - cut it or start a new slide", True),
    (re.compile(r"^(introducing|meet the|say goodbye to|it'?s time to|whether you'?re|in conclusion|to summari[sz]e|"
                r"the bottom line|welcome to the|gone are the days)\b", re.I), "stock opener - start with the point", True),
    # three clipped sentences in a row: "Faster. Simpler. Safer."
    (re.compile(r"(^|[.!?]\s+)([A-Z][\w'-]*( [\w'-]+)?[.!]\s+){2}[A-Z][\w'-]*( [\w'-]+)?[.!]?\s*$"),
     "three clipped sentences in a row ('Faster. Simpler. Safer.') - write one sentence that says it", True),
    (re.compile(r"\b(less|fewer|more) \w+[.,]\s+(more|less|fewer) \w+\b", re.I),
     "'Less X. More Y.' - say what changes and by how much", False),
    (re.compile(r"\bwhere \w+( \w+)? meets? \w+", re.I), "'where X meets Y' - say what the thing does", False),
    # a ladder of three built on one repeated word: "separate products, separate policies, separate data". Function
    # words ("the cloud, the backbone and the platform") and acronyms in data labels ("POV count, POV share") are fine.
    (re.compile(r"\b(?!(?:the|and|for|how|you|our|your|its|their|this|that|with|from|what|who|why|when|where|all|any)\b)"
                r"([A-Za-z][a-z]{2,})\b[^,.;:!?]{1,30},\s+\1\b[^,.;:!?]{1,30},?\s+(and\s+|or\s+)?\1\b", re.I),
     "a ladder of three on one repeated word - keep the two that matter, or say it once", False),
    # the "X, not Y" turn at the end of a line: "...is the intersection, not a bigger stack."
    (re.compile(r"\w,\s+not\s+(a|an|the|just|another|more)\s+[^,;:]{1,40}[.!]?$", re.I),
     "'X, not Y' turn - say X and let it stand", False),
    (re.compile("[\U0001F300-\U0001FAFF☀-➿]"), "emoji - keep them out of slides", True),
]
# a bullet that opens on an accented label and a colon ("*Visibility:* see every flow"), twice or more in one text
LABEL_BULLET = re.compile(r"^\s*\*[^*\n]{2,28}(:\*|\*:)\s+\S", re.M)
# "fast, simple and secure": a list of three single words closing on "and"
TRIAD = re.compile(r"\b[A-Za-z][\w'-]+,\s+[A-Za-z][\w'-]+,?\s+and\s+[A-Za-z][\w'-]+\b")
DASH = re.compile(r"—|\s–\s|\s--\s|\s-\s")
# a dash between two numbers, times or dates is a range ("Weeks 2 - 6", "00:30 – 01:00", "Dec 2026 - Jan 2027")
_END = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|q[1-4])"
RANGE = re.compile(rf"(\d|\b{_END}\w*\.?)\s*(—|–|--|-)\s*(\d|\b{_END}\w*)", re.I)

SKIP_NAMES = ("Quote", "Source", "Footer", "Folio", "Hero Logo", "Chapter", "Section Number", "Hero Number")


def _skip(name: str) -> bool:
    name = name.lstrip("!")                   # two quote slides in a row are a Morph pair: "!!Quote" is still a quote
    return name == "Quote" or name.startswith(SKIP_NAMES[1:]) or "Source" in name


def graded(text: str) -> list[tuple[str, bool]]:
    """Machine-written tells in one piece of copy, each as ('what - instead', strong)."""
    out = []
    for rx, alt in WORD_RE:
        mt = rx.search(text)
        if mt:
            out.append((f"'{mt.group(0)}' - {alt}", True))
    for rx, why, strong in PATTERNS:
        mt = rx.search(text.strip())
        if mt and not (why.startswith("a ladder") and mt.group(1).isupper()):   # "POV x, POV y, POV z" is a data label
            out.append((why, strong))
    rest = RANGE.sub("", text)
    if DASH.search(rest):
        # an em dash is the tell everyone knows; a spaced hyphen is also how people type, so it only warns
        out.append(("a dash standing in for a full stop - use a full stop, comma or colon", "—" in rest))
    if len(LABEL_BULLET.findall(text)) >= 2:
        out.append(("bullets that each open on a bold label and a colon - write them as plain sentences", False))
    return out


def tells(text: str) -> list[str]:
    """Machine-written tells in one piece of copy, each as 'what - instead'."""
    return [why for why, _ in graded(text)]


ASKS = {"quiz", "poll"}     # slides whose headline is the question put to the room


def _shape(head: str) -> str | None:
    """The rhetorical shape of a headline, when it has one a reader would notice repeating."""
    h = re.sub(r"\*+", "", head).strip()
    if re.match(r"^from\b.+\bto\b", h, re.I):
        return "'From X to Y'"
    if h.endswith("?"):
        return "a question"
    if re.search(r"\w[.!]\s+\S", h):
        return "two short sentences ('X. Y.')"
    if ": " in h:
        return "a colon ('X: Y')"
    if re.match(r"^(two|three|four|five|six|seven|\d+)\b", h, re.I):
        return "a number lead ('Three ways...')"
    return None


def check_headlines(manifest: dict) -> list[Check]:
    """Deck rhythm: the same rhetorical shape three headlines running, or across most of the deck, reads as a
    template filled in, not a story told."""
    out: list[Check] = []
    heads = [(s["index"], h) for s in manifest["slides"]
             for h in [next((e.get("text") for e in s["elements"] if e["name"] == "Headline" and e.get("text")), None)] if h]
    asks = {s["index"] for s in manifest["slides"] if s.get("archetype") in ASKS}

    def _shape_at(n: int, h: str) -> str | None:
        sh = _shape(h)
        return None if sh == "a question" and n in asks else sh   # a quiz or poll headline is the question itself
    run: list = []
    for n, h in heads:
        sh = _shape_at(n, h)
        run = (run + [(n, h)]) if sh and run and _shape_at(*run[-1]) == sh else ([(n, h)] if sh else [])
        if len(run) == 3:
            out.append(Check("voice.machine", "warn", f"three headlines in a row are built as {sh} - vary the shape",
                             [t[:60] for _, t in run], run[0][0]))
    shapes = [_shape_at(n, h) for n, h in heads]
    for sh in sorted(set(x for x in shapes if x)):
        if len(heads) >= 8 and shapes.count(sh) > 0.4 * len(heads):
            out.append(Check("voice.machine", "warn", f"{shapes.count(sh)} of {len(heads)} headlines are built as {sh}"))
    # lists of three: one is a choice, a deck full of them is a rhythm ("fast, simple and secure")
    plain_heads = [re.sub(r"\*+", "", h) for _, h in heads]
    triads = [h for h in plain_heads if TRIAD.search(h)]
    if len(heads) >= 8 and len(triads) >= max(3, 0.25 * len(heads)):
        out.append(Check("voice.machine", "warn", f"{len(triads)} of {len(heads)} headlines carry a list of three - keep the "
                         "one that is really three things; give the others two items or a plain claim", [t[:60] for t in triads[:3]]))
    # the same opening word again and again ("One...", "One...", "One..."), or most headlines opening on an -ing verb
    firsts = [h.split()[0].lower().strip(",.:") for h in plain_heads if h.split()]
    for w in sorted(set(firsts)):
        if w not in ("the", "a", "an", "cato", "how", "what", "why") and len(heads) >= 8 and firsts.count(w) >= max(3, 0.3 * len(heads)):
            out.append(Check("voice.machine", "warn", f"{firsts.count(w)} of {len(heads)} headlines open with '{w.capitalize()}' "
                             "- open them differently"))
    gerunds = [w for w in firsts if re.fullmatch(r"[a-z]{3,}ing", w)]
    if len(heads) >= 8 and len(gerunds) > 0.4 * len(heads):
        out.append(Check("voice.machine", "warn", f"{len(gerunds)} of {len(heads)} headlines open on an -ing verb "
                         "('Securing...', 'Connecting...') - state what happens, with a subject"))
    # the accent (*words*) is the word you would stress aloud - it is not always the last one
    accented = [h for _, h in heads if "*" in h]
    at_end = [h for h in accented if re.search(r"\*[^*]+\*[.!?]?\s*$", h.strip())]
    if len(accented) >= 8 and len(at_end) > 0.75 * len(accented):
        out.append(Check("voice.machine", "warn", f"{len(at_end)} of {len(accented)} accented headlines stress their last "
                         "words - stress the word you would say loudest, wherever it falls"))
    return out


def _where(text: str, why: str) -> str:
    """The sentence a tell was found in (or the pair of sentences, for a tell that spans two), to quote in the report."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
    for size in (1, 2):
        for i in range(len(parts) - size + 1):
            piece = " ".join(parts[i:i + size])
            if why in tells(piece):
                return piece[:160]
    return text[:90]


def check_voice(spec: dict, manifest: dict) -> list[Check]:
    out: list[Check] = []
    meta = spec.get("meta") or {}
    lang = str(meta.get("language") or "en-US").lower()
    if not lang.startswith("en"):
        # the word lists and patterns are English; other languages get a reminder, not false alarms
        return [Check("voice.machine", "info", f"voice check covers English copy; this deck is {lang} - read it aloud instead")]
    # a strong tell fails a deck the studio wrote. Someone else's words (meta.voice: source) and decks first built
    # before 1.26 (they rebuild with the classic deal) keep warnings.
    strict = str(meta.get("voice", "")).lower() not in ("source", "lenient") and not (manifest.get("variety") or {"classic": True}).get("classic")
    slides = spec.get("_expanded_slides") or spec.get("slides") or []
    verbatim = {n for n, sp in enumerate(slides, 1) if isinstance(sp, dict) and str(sp.get("voice", "")).lower() == "verbatim"}
    out += check_headlines(manifest)
    for s in manifest["slides"]:
        n = s["index"]
        if n in verbatim:
            continue
        seen = set()
        for e in s["elements"]:
            t = e.get("text") or ""
            if not t or _skip(e["name"]) or (e["name"], t) in seen:
                continue
            seen.add((e["name"], t))
            for why, strong in graded(t):
                out.append(Check("voice.machine", "fail" if strict and strong else "warn",
                                 f"'{e['name']}' reads as machine-written: {why}", [t[:90]], n))
    for n, sp in enumerate(slides, 1):
        notes = sp.get("notes") if isinstance(sp, dict) else None
        if isinstance(notes, str) and n not in verbatim:
            for why in tells(notes):
                out.append(Check("voice.machine", "warn", f"speaker notes read as machine-written: {why}",
                                 [_where(notes, why)], n))
    if verbatim:
        out.append(Check("voice.machine", "info", f"{len(verbatim)} slide(s) marked `voice: verbatim` (quoted words) were not "
                         "checked: " + ", ".join(str(n) for n in sorted(verbatim))))
    if not any(c.id == "voice.machine" and c.status in ("warn", "fail") for c in out):
        # a clean report said nothing at all, so nobody could tell the copy had been read
        # (its own id: a report without the words "voice.machine" is how a clean deck is recognised)
        out.append(Check("voice.read", "pass", f"{len(manifest['slides']) - len(verbatim)} slides and their speaker notes "
                         "read for machine-written phrasing; nothing found"))
    return out
