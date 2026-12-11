"""meta.language: the renderer's own words and the proofing language follow the deck language."""
import zipfile

import yaml

from cps import build as B
from cps.compose import i18n


def _build(tmp_path, language):
    spec = {"meta": {"title": "Language", "mode": "pitch", "language": language},
            "facts": [{"id": "F1", "assumption": True, "text": "x"}],
            "slides": [{"archetype": "title", "headline": "Uma plataforma, *uma política*"},
                       {"archetype": "options", "headline": "Dois caminhos", "source": "SE Cato", "facts": ["F1"],
                        "options": [{"name": "A", "points": ["um"]}, {"name": "B", "points": ["dois"], "recommended": True}]},
                       {"archetype": "closing", "headline": "Próximos passos"}]}
    p = tmp_path / "deck.yaml"
    p.write_text(yaml.safe_dump(spec, allow_unicode=True))
    B.build(p, tmp_path / "out", render=False, readback=False)
    with zipfile.ZipFile(tmp_path / "out" / "presentation.pptx") as z:
        return {n: z.read(n).decode("utf8") for n in z.namelist() if n.endswith(".xml")}


def test_portuguese_deck_localises_renderer_words(tmp_path):
    parts = _build(tmp_path, "pt-BR")
    layouts = "".join(v for k, v in parts.items() if "slideLayout" in k or "slideMaster" in k)
    slides = "".join(v for k, v in parts.items() if k.startswith("ppt/slides/slide"))
    assert "Confidencial e proprietário" in layouts and "Confidential and proprietary" not in layouts
    assert "Fonte: SE Cato" in slides and "Source:" not in slides
    assert "RECOMENDADO" in slides
    assert 'lang="pt-BR"' in slides and 'lang="en-US"' not in slides


def test_language_defaults_to_english(tmp_path):
    parts = _build(tmp_path, None)
    slides = "".join(v for k, v in parts.items() if k.startswith("ppt/slides/slide"))
    assert "Source: SE Cato" in slides and "RECOMMENDED" in slides
    assert i18n.lang() == "en-US"
