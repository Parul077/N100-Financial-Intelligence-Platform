"""Unit and layout tests for Sprint 5 Day 33 PDF tearsheet generator."""

import re
from pathlib import Path

from src.reports.tearsheet import generate_tearsheet, truncate_text


def _count_pdf_pages(pdf_path: Path) -> int:
    raw = pdf_path.read_bytes()
    # ReportLab emits '/Type /Page\n' for each page (distinct from '/Type /Pages')
    return len(re.findall(rb"/Type\s*/Page\b", raw))


def test_truncate_text_respects_200_char_limit() -> None:
    long_text = "word " * 80
    out = truncate_text(long_text, max_chars=200)
    assert len(out) <= 200
    assert out.endswith("...")


def test_generate_tearsheet_five_sector_samples(tmp_path: Path) -> None:
    for ticker in ["TCS", "HDFCBANK", "RELIANCE", "SUNPHARMA", "TATASTEEL"]:
        pdf_path = generate_tearsheet(ticker, output_dir=tmp_path)
        assert pdf_path.exists()
        assert pdf_path.stat().st_size >= 30_000
        assert _count_pdf_pages(pdf_path) == 2


def test_generate_tearsheet_missing_bs_and_partial_history(tmp_path: Path) -> None:
    # SBIN has no balance sheet; JIOFIN has < 5 years; ABB has conflicting 2024 CF
    for ticker in ["SBIN", "JIOFIN", "ABB"]:
        pdf_path = generate_tearsheet(ticker, output_dir=tmp_path)
        assert pdf_path.exists()
        assert pdf_path.stat().st_size >= 30_000
        assert _count_pdf_pages(pdf_path) == 2
