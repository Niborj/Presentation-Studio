"""Ingestion readers, fact extraction, icons and the base template."""
import json
import zipfile

from cps.compose import icons
from cps.core import BASE_TEMPLATE, contrast
from cps.ingest.extract import candidate_facts, ingest


def test_markdown_csv_docx_pptx_pdf(tmp_path, fixtures):
    md = tmp_path / "brief.md"
    md.write_text("# Title\n\nAttackers move 4x faster than last year.\n\n- point one\n- point two\n")
    csvf = tmp_path / "data.csv"
    csvf.write_text("quarter,tools\nQ1,12\nQ2,18\n")
    import docx
    d = docx.Document()
    d.add_heading("Heading", 1)
    d.add_paragraph("Cato connects 3 sites.")
    d.save(tmp_path / "doc.docx")
    from pptx import Presentation
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Slide title"
    s.placeholders[1].text = "A body line"
    p.save(tmp_path / "deck.pptx")
    sources, facts = ingest([md, csvf, tmp_path / "doc.docx", tmp_path / "deck.pptx", fixtures / "sample.pdf"],
                            idea="Security at machine speed")
    kinds = [s.type for s in sources]
    assert kinds == ["md", "csv", "docx", "pptx", "pdf", "idea"]
    assert any(f["kind"] == "number" and "4x" in f["value"] for f in facts)
    assert any(f["kind"] == "table" for f in facts)
    assert all(f["locator"] for f in facts)
    assert sources[3].chunks[0].kind == "title"


def test_dates_and_urls_are_not_facts():
    from cps.ingest.extract import Chunk, Source
    s = Source("S1", "x", "md", chunks=[Chunk("c", "S1", "section 1", "para", "Retrieved 2026-10-20 from https://x.com/a1.")])
    assert candidate_facts([s]) == []


def test_icon_svgs_drop_office_theme_classes():
    svg = '<svg><style>.MsftOfcThm_Background1_Stroke_v2 { stroke:#FFFFFF; }</style><path class="MsftOfcThm_Background1_Stroke_v2" stroke="#62E3B1"/></svg>'
    out = icons.brand_svg(svg, "dark")
    assert "MsftOfcThm" not in out and "#00FFCC" in out


def test_icon_search_synonyms():
    assert icons.find("ZTNA") == "password-protected"
    assert icons.find("branch offices") == "branch-hq"
    assert icons.find("AI agents") == "ai-driven"


def test_base_template_is_rethemed():
    z = zipfile.ZipFile(BASE_TEMPLATE)
    names = z.namelist()
    assert not any(n.startswith("ppt/slides/slide") for n in names), "example slides must be stripped"
    theme = z.read("ppt/theme/theme1.xml").decode()
    assert "Archivo Medium" in theme and "Inter" in theme and "Poppins" not in theme
    assert "MSIP_Label" in z.read("docProps/custom.xml").decode(), "sensitivity label preserved"
    layouts = "".join(z.read(n).decode() for n in names if n.startswith("ppt/slideLayouts/slideLayout") and n.endswith(".xml"))
    assert "Poppins" not in layouts


def test_brand_text_contrast_tokens():
    t = json.loads((BASE_TEMPLATE.parents[2] / "assets" / "brand" / "tokens.json").read_text())
    for name, s in t["surfaces"].items():
        bg = s["background"].get("solid") or s["background"]["gradient"][0]
        assert contrast(s["text"], bg) >= 7, name
        assert contrast(s["text_secondary"], bg) >= 4.5, name
