"""1.23.4: a 33-slide rebuild lost its whole QA report when PowerPoint stopped answering during the read-back. A
stuck PowerPoint now costs only the checks it holds; PowerPoint itself is stubbed here."""
import subprocess

import pytest
import yaml

from cps import build as B
from cps.render import powerpoint, raster
from cps.validate import visual


def _spec(tmp_path):
    spec = {"meta": {"title": "PowerPoint hang", "mode": "technical", "look": "signal"},
            "slides": [{"archetype": "title", "headline": "When PowerPoint *stops answering*"},
                       {"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / "hang.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False))
    return p


@pytest.fixture
def stub(monkeypatch):
    calls = []
    monkeypatch.setattr(powerpoint, "available", lambda: True)
    monkeypatch.setattr(powerpoint, "export_pdf", lambda pptx, pdf: pdf.write_bytes(b"%PDF-stub"))
    monkeypatch.setattr(raster, "pdf_to_pngs", lambda pdf, d: [])
    monkeypatch.setattr(raster, "contact_sheet", lambda *a, **k: None)
    monkeypatch.setattr(visual, "check_renders", lambda pngs, man: [])
    monkeypatch.setattr(visual, "check_clarity", lambda pngs, man: [])
    return monkeypatch, calls


def _hang(*a, **k):
    raise powerpoint.PowerPointTimeout("PowerPoint did not answer within 930s")


def test_a_hung_readback_keeps_the_report(tmp_path, stub):
    mp, _ = stub
    mp.setattr(powerpoint, "readback", _hang)
    res = B.build(_spec(tmp_path), tmp_path / "out", history=None)
    report = (tmp_path / "out" / "qa-report.md").read_text()
    assert "motion.readback" in report and "did not finish reading" in report
    assert res["summary"]["fail"] == 0 and (tmp_path / "out" / "presentation-preview.pdf").exists()


def test_a_hung_pdf_export_skips_what_it_holds(tmp_path, stub):
    mp, calls = stub
    mp.setattr(powerpoint, "export_pdf", _hang)
    mp.setattr(powerpoint, "readback", lambda pptx: calls.append("readback"))
    B.build(_spec(tmp_path), tmp_path / "out", history=None)
    report = (tmp_path / "out" / "qa-report.md").read_text()
    assert "did not finish the PDF export" in report
    assert "readback" not in calls                          # no second wait on the same stuck PowerPoint


def test_a_timed_out_job_closes_only_its_own_copy(monkeypatch, tmp_path):
    sent = []
    def osa(script, timeout=900):
        sent.append(script)
        if "close presentation" not in script:
            raise powerpoint.PowerPointTimeout("PowerPoint did not answer within 930s")
        return ""
    monkeypatch.setattr(powerpoint, "_osascript", osa)
    monkeypatch.setattr(powerpoint, "CONTAINER", tmp_path / "container")    # never stage into PowerPoint's own
    deck = tmp_path / "d.pptx"
    deck.write_bytes(b"stub")
    with pytest.raises(powerpoint.PowerPointTimeout):
        powerpoint.readback(deck)
    assert any('close presentation "cps-' in s for s in sent)
    assert not any("close every presentation" in s for s in sent)   # a deck the user has open stays open


def test_osascript_timeout_becomes_powerpoint_timeout(monkeypatch):
    def run(*a, **k):
        raise subprocess.TimeoutExpired(cmd="osascript", timeout=k.get("timeout"))
    monkeypatch.setattr(powerpoint.subprocess, "run", run)
    with pytest.raises(powerpoint.PowerPointTimeout):
        powerpoint._run_osascript('return "x"', 5)
