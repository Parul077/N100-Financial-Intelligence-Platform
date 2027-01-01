"""Batch tearsheet and sector report validation tests (Sprint 5 — Day 34)."""

from pathlib import Path

from src.reports.sector_report import DEFAULT_SECTOR_DIR, generate_sector_report, load_sector_snapshot
from src.reports.tearsheet import DEFAULT_TEARSHEETS_DIR


def test_generate_single_sector_report(tmp_path: Path) -> None:
    snap = load_sector_snapshot()
    pdf = generate_sector_report("Information Technology", snap, output_dir=tmp_path)
    assert pdf.exists()
    assert pdf.stat().st_size >= 20_000


def test_committed_batch_tearsheets_and_sector_pdfs() -> None:
    tearsheets = list(DEFAULT_TEARSHEETS_DIR.glob("*_tearsheet.pdf"))
    assert len(tearsheets) == 92
    for pdf in tearsheets:
        assert pdf.stat().st_size >= 50_000, f"{pdf.name} too small: {pdf.stat().st_size}"

    sector_pdfs = list(DEFAULT_SECTOR_DIR.glob("*_report.pdf"))
    assert len(sector_pdfs) >= 10
    for pdf in sector_pdfs:
        assert pdf.stat().st_size >= 20_000
