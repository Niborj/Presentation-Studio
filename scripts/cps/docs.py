"""Generate references/archetypes.md from the archetype catalog (keeps docs in sync with code).

    python -m cps.docs
"""
from __future__ import annotations

from pathlib import Path

from .compose.archetypes import ALIASES, CATALOG
from .compose.archetypes.base import ASKED
from .core import SKILL_ROOT


def _forms(name: str) -> list[Path]:
    """Previews of an archetype's other forms and parts (templates/archetypes/<name>-<form>.png)."""
    return sorted((SKILL_ROOT / "templates" / "archetypes").glob(f"{name}-*.png"))


def _form_notes(name: str) -> list[str]:
    """One line per plug-in layout (compose/archetypes/forms_*.py), from its docstring."""
    from .compose.archetypes.base import PLUG
    out = []
    for (a, v), fn in PLUG.items():
        if a == name and fn.__doc__:
            out.append(f"- `{v}`: " + " ".join(fn.__doc__.split("\n\n")[0].split()))
    return out + [""] if out else []


def archetypes_md() -> str:
    L = ["# Slide archetype library", "",
         "Generated from `scripts/cps/compose/archetypes/__init__.py` (`python -m cps.docs`). "
         "Rendered previews: `templates/archetypes/<name>.png`; full deck: `examples/gallery/`.", "",
         "Choose by the *shape of the idea*, not by habit. `archetype: auto` picks from the fields you supply and "
         "avoids three identical compositions in a row.", "",
         "| Archetype | Group | Purpose | Use when |", "|---|---|---|---|"]
    for name, a in CATALOG.items():
        L.append(f"| `{name}` | {a['group']} | {a['purpose']} | {a['use_when']} |")
    L += ["", f"Aliases: " + ", ".join(f"`{k}` -> `{v}`" for k, v in ALIASES.items()), ""]
    for name, a in CATALOG.items():
        L += [f"## `{name}`", "", f"![{name}](../templates/archetypes/{name}.png)", "",
              f"**Purpose.** {a['purpose']}", "", f"**Use when.** {a['use_when']}", "",
              f"**Required fields:** {', '.join(' or '.join('`%s`' % x for x in f.split('|')) for f in a['required']) or '-'}  ",
              f"**Optional fields:** {', '.join('`%s`' % f for f in a['optional']) or '-'}  ",
              f"**Content limits:** " + ", ".join(f"{k} {v}" for k, v in a['limits'].items()), "",
              *([" ".join(f"![{p.stem}](../templates/archetypes/{p.name})" for p in _forms(name)), ""] if _forms(name) else []),
              *([f"**Layouts ({len(a['variants']) + len(a.get('explicit') or [])}):** "
                 + ", ".join(f"`{v}`" for v in list(a["variants"]) + list(a.get("explicit") or []))
                 + ". Each deck is dealt one that fits the content and that recent decks did not use; set `variant:` "
                   "on a slide to choose (`references/variety.md`)."
                 + "".join(f" `{k.split(':')[1]}` is drawn only when a slide asks for it by name."
                           for k in sorted(ASKED) if k.startswith(name + ":")), "",
                 *_form_notes(name)]
                if a.get("variants") else []),
              f"**Motion.** {a['motion']}", "",
              *_example(name), *_words(name)]
    return "\n".join(L)


def _paths(v, at="") -> set:
    """Every field path a sample uses (`decisions[].by`), to pick the sample that shows the most of them."""
    if isinstance(v, dict):
        return {at + k for k in v} | {p for k, x in v.items() for p in _paths(x, at + k + ".")}
    if isinstance(v, list):
        return {p for x in v for p in _paths(x, at[:-1] + "[]." if at else "[].")}
    return set()


def _example(name: str) -> list[str]:
    """A 2.0 kind's worked example: of the samples of its own layout, the one that uses the most fields, as YAML."""
    from .compose.archetypes.base import KINDS
    if name not in KINDS:
        return []
    import re
    import yaml
    from . import formcheck
    got = formcheck.samples().get((name, formcheck.originals().get(name))) or formcheck.samples().get(name) or []
    if not got:
        return []
    best = max(got, key=lambda x: (len(_paths(x)), -abs(got.index(x) - 1)))
    best = {k: ("where this comes from, with a locator (p.4, slide 7)" if k == "source" and re.search(
        r"form check|sample content|invented|placeholder", str(v), re.I) else v) for k, v in best.items()}
    body = yaml.safe_dump({"archetype": name, **{k: v for k, v in best.items() if k != "archetype"}},
                          sort_keys=False, allow_unicode=True, width=110).rstrip()
    return ["**Example** (every field it shows is one the kind reads):", "", "```yaml", body, "```", ""]


def _words(name: str) -> list[str]:
    """The words a 2.0 kind writes itself (column heads, states, tags), each one a writer can change with `labels:`.
    Found by reading the kind's own code and its layouts' code for the keys of its module's WORDS table, plus the
    states its samples use (a state's word is looked up from the item, so it never appears as a literal)."""
    import inspect
    import re
    import sys
    from .compose import archetypes as A
    from .compose.archetypes.base import KINDS
    k = KINDS.get(name)
    opt = (k or {}).get("optional") or []
    field = "labels" if "labels" in opt else "words" if "words" in opt else None
    if not field:
        return []
    from . import formcheck
    said = set()
    def walk(v):
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, str):
            said.add(v)
    for key, got in formcheck.samples().items():
        if (key[0] if isinstance(key, tuple) else key) == name:
            walk(got)
    found = {}
    for fn0 in [k["fn"]] + [f for (a, _), f in A._PLUG.items() if a == name]:
        mod = sys.modules[fn0.__module__]
        table = getattr(mod, "WORDS", None)
        table = table if isinstance(table, dict) else {}
        seen, todo, src = set(), [fn0], ""
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.add(f)
            try:
                s = inspect.getsource(f)
            except (OSError, TypeError):
                continue
            src += s
            for ident in set(re.findall(r"\b(_?[a-z][a-z0-9_]*)\(", s)):
                g = getattr(mod, ident, None)
                if inspect.isfunction(g) and g.__module__ == mod.__name__:
                    todo.append(g)
        for key, val in table.items():
            if key in said or re.search(r"[\"']" + re.escape(key) + r"[\"']", src):
                found[key] = val
        for tname, t in vars(mod).items():                  # a kind that keeps its words in its own small tables
            if tname == "WORDS" or not re.fullmatch(r"_?[A-Z][A-Z_]*", tname) or not isinstance(t, dict) or not t:
                continue
            if not all(isinstance(a, str) and isinstance(b, str) and len(b) <= 40 for a, b in t.items()):
                continue
            if sum(b[:1].isupper() for b in t.values()) * 2 < len(t) or not re.search(r"\b" + tname + r"\b", src):
                continue
            for key, val in t.items():
                found.setdefault(key, val)
        for tname, t in vars(mod).items():                  # (key, default word, ...) rows, as a retro's columns
            if (re.fullmatch(r"_?[A-Z][A-Z_]*", tname) and isinstance(t, tuple) and t and re.search(r"\b" + tname + r"\b", src)
                    and all(isinstance(r, tuple) and len(r) >= 2 and isinstance(r[0], str) and isinstance(r[1], str)
                            and r[1][:1].isupper() for r in t)):
                for r in t:
                    found.setdefault(r[0], r[1])
        import ast                                          # default words written inline: _words(spec, {"asked": "Question"})
        for m in re.finditer(r'\{(?:\s*"[a-z_0-9]+"\s*:\s*"[^"\n]*"\s*,?)+\s*\}', src):
            try:
                t = ast.literal_eval(m.group(0))
            except (ValueError, SyntaxError):
                continue
            if len(t) >= 2 and sum(str(b)[:1].isupper() for b in t.values()) * 2 >= len(t):
                for key, val in t.items():
                    found.setdefault(key, val)
        en = (getattr(mod, "_WORDS", None) or {}).get("en") if isinstance(getattr(mod, "_WORDS", None), dict) else None
        for m in re.finditer(r'(?:lab(?:el)?s?|words?)(?:\(spec\))?\.get\(\s*"(\w+)"\s*\)\)?\s*(?:or\s*"([^"]+)")?', src):
            key, word = m.group(1), m.group(2) or (en or {}).get(m.group(1))
            if word:
                found.setdefault(key, word)
    if not found:
        return []
    pairs = ", ".join(f'{k} "{v}"' for k, v in found.items())
    return [f"**Words it writes itself** (change any with `{field}: {{{next(iter(found))}: \"...\"}}`): {pairs}.", ""]


def previews(build_out: Path) -> list[Path]:
    """Copy a built gallery's renders to templates/archetypes/<archetype>.png (multi-slide
    archetypes also get <base>-<part>.png; the last part doubles as <base>.png)."""
    import json
    import shutil
    src = build_out / "presentation-source"
    man = json.loads((src / "manifest.json").read_text())
    dest = SKILL_ROOT / "templates" / "archetypes"
    dest.mkdir(parents=True, exist_ok=True)
    out, plain, seen = [], set(), set()
    for s in man["slides"]:
        a = s["archetype"]
        render = src / "renders" / f"slide-{s['index']:02d}.png"
        if not render.exists():
            continue
        base, _, part = a.partition(":")
        if not part and base in seen and s.get("variant"):
            part = s["variant"]          # a later slide of the same archetype in another form: <base>-<variant>.png
        seen.add(base)
        names = [f"{base}-{part}"] if part else [base]
        if part and base not in plain:
            names.append(base)
        else:
            plain.add(base)
        for n in names:
            shutil.copy(render, dest / f"{n}.png")
            out.append(dest / f"{n}.png")
    return out


LOOK_SLIDES = (1, 3, 11, 8)        # in examples/looks/showcase.yaml: title, section, bento, hub and spoke


def look_previews(root: Path) -> list[Path]:
    """templates/looks/<look>.png (title, section, bento, hub and spoke) and overview.png from the showcase
    rendered in every look: root/<look>/presentation-source/renders/ (e.g. examples/looks/output)."""
    from PIL import Image, ImageDraw, ImageFont
    from .compose.looks import LOOKS
    dest = SKILL_ROOT / "templates" / "looks"
    dest.mkdir(parents=True, exist_ok=True)
    font = SKILL_ROOT / "assets" / "fonts" / "archivo" / "Archivo-Medium.ttf"
    bg, fg = (18, 18, 18), (240, 240, 240)
    out, rows = [], []
    for name, look in LOOKS.items():
        renders = root / name / "presentation-source" / "renders"
        shots = [renders / f"slide-{n:02d}.png" for n in LOOK_SLIDES]
        if not all(p.exists() for p in shots):
            continue
        ims = [Image.open(p).convert("RGB") for p in shots]
        w, h, g = 800, 450, 12
        sheet = Image.new("RGB", (2 * w + 3 * g, 80 + 2 * h + 3 * g), bg)
        ImageDraw.Draw(sheet).text((g, 22), look.label, fill=fg, font=ImageFont.truetype(str(font), 34))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((w, h), Image.LANCZOS), (g + (i % 2) * (w + g), 80 + g + (i // 2) * (h + g)))
        p = dest / f"{name}.png"
        sheet.save(p, optimize=True)
        out.append(p)
        rows.append((look.label, ims))
    if rows and len(rows) < len(LOOKS):
        # a partial run (some showcases not rendered) would shrink the overview to the looks it has: keep the old one
        import sys
        missing = [lk.label for lk in LOOKS.values() if lk.label not in {r[0] for r in rows}]
        print(f"overview.png kept: no renders for {', '.join(missing)}", file=sys.stderr)
        rows = []
    if rows:
        tw, th, g, lw = 480, 270, 10, 200
        ov = Image.new("RGB", (lw + 4 * (tw + g) + g, len(rows) * (th + g) + g), bg)
        d = ImageDraw.Draw(ov)
        f = ImageFont.truetype(str(font), 26)
        for r, (label, ims) in enumerate(rows):
            y = g + r * (th + g)
            d.text((g + 6, y + th // 2 - 16), label, fill=fg, font=f)
            for i, im in enumerate(ims):
                ov.paste(im.resize((tw, th), Image.LANCZOS), (lw + g + i * (tw + g), y))
        p = dest / "overview.png"
        ov.save(p, optimize=True)
        out.append(p)
    return out


def main(argv=None):
    import sys
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--previews"]:
        for p in previews(Path(argv[1])):
            print(p.name)
    if argv[:1] == ["--look-previews"]:
        for p in look_previews(Path(argv[1])):
            print(p.name)
        return
    out = SKILL_ROOT / "references" / "archetypes.md"
    out.write_text(archetypes_md())
    print(out)


if __name__ == "__main__":
    main()
