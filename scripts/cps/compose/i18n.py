"""Deck language (meta.language, a BCP-47 tag such as pt-BR; default en-US).

The renderer writes a few words itself - the footer confidentiality line, the "Source:"
prefix and default labels (Recommended, Today, Challenge...) - and tags every text run
with a proofing language. Everything else on a slide is the spec's own copy.
"""
from __future__ import annotations

from ..brand.build_base import CONFIDENTIAL, YEAR

STRINGS = {
    "en": {"confidential": CONFIDENTIAL, "source": "Source", "sources": "Sources", "note": "Note",
           "recommended": "Recommended", "today": "Today", "with_cato": "With Cato", "challenge": "Challenge",
           "approach": "Approach", "outcome": "Outcome", "agenda": "Agenda", "thanks": "Thank you", "lower_better": "lower is better",
           "reference": "Reference", "appendix_index": "Appendix index", "back_to_close": "Back to the close",
           "detail_in_appendix": "Detail in the appendix"},
    "pt": {"confidential": f"©{YEAR} Cato Networks, Inc. Confidencial e proprietário.", "source": "Fonte",
           "sources": "Fontes", "note": "Nota", "recommended": "Recomendado", "today": "Hoje",
           "with_cato": "Com a Cato", "challenge": "Desafio", "approach": "Abordagem", "outcome": "Resultado",
           "agenda": "Agenda", "thanks": "Obrigado", "lower_better": "menor é melhor",
           "reference": "Referência", "appendix_index": "Índice do anexo", "back_to_close": "Voltar ao encerramento",
           "detail_in_appendix": "Detalhe no anexo"},
    "es": {"confidential": f"©{YEAR} Cato Networks, Inc. Confidencial y propietario.", "source": "Fuente",
           "sources": "Fuentes", "note": "Nota", "recommended": "Recomendado", "today": "Hoy",
           "with_cato": "Con Cato", "challenge": "Desafío", "approach": "Enfoque", "outcome": "Resultado",
           "agenda": "Agenda", "thanks": "Gracias", "lower_better": "menor es mejor",
           "reference": "Referencia", "appendix_index": "Índice del anexo", "back_to_close": "Volver al cierre",
           "detail_in_appendix": "Detalle en el anexo"},
    "fr": {"confidential": f"©{YEAR} Cato Networks, Inc. Confidentiel et propriétaire.", "source": "Source",
           "sources": "Sources", "note": "Note", "recommended": "Recommandé", "today": "Aujourd’hui",
           "with_cato": "Avec Cato", "challenge": "Défi", "approach": "Approche", "outcome": "Résultat",
           "agenda": "Programme", "thanks": "Merci", "lower_better": "le plus bas est le mieux",
           "reference": "Référence", "appendix_index": "Index de l’annexe", "back_to_close": "Retour à la conclusion",
           "detail_in_appendix": "Détail en annexe"},
}

_lang = "en-US"


def use(language: str | None) -> str:
    """Set the deck language for this build (compose() calls it once per spec)."""
    global _lang
    _lang = language or "en-US"
    return _lang


def lang() -> str:
    """The proofing language written on every a:rPr."""
    return _lang


def t(key: str) -> str:
    table = STRINGS.get(_lang.split("-")[0].lower(), STRINGS["en"])
    return table.get(key, STRINGS["en"][key])


def source_prefixes() -> tuple[str, ...]:
    """Lower-case openings that mean a source line already names itself ("Fonte: ...")."""
    words = {"source", "sources", "note", t("source"), t("sources"), t("note")}
    return tuple(w.lower() for w in words)


def localize_masters(prs) -> None:
    """Rewrite the footer confidentiality line on every master and layout in the deck language."""
    if t("confidential") == CONFIDENTIAL and _lang == "en-US":
        return
    for master in prs.slide_masters:
        for shp in [*master.shapes, *(s for lay in master.slide_layouts for s in lay.shapes)]:
            if not shp.has_text_frame:
                continue
            if shp.name.startswith("Footer Confidential"):
                runs = [r for p in shp.text_frame.paragraphs for r in p.runs]
                if runs:
                    runs[0].text = t("confidential")
                    for r in runs[1:]:
                        r.text = ""
            for p in shp.text_frame.paragraphs:
                for r in p.runs:
                    r._r.get_or_add_rPr().set("lang", _lang)
