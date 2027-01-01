"""Unit and deliverable validation tests for Sprint 5 Day 35 Portfolio Summary PDF."""

import re
from pathlib import Path

from src.reports.portfolio_report import (
    DEFAULT_PORTFOLIO_PDF,
    compute_trend_arrow,
    generate_portfolio_summary,
)


def _count_pdf_pages(pdf_path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", pdf_path.read_bytes()))


def test_compute_trend_arrow_logic() -> None:
    assert compute_trend_arrow(10.0, 12.0)[0] == "↑"
    assert compute_trend_arrow(10.0, 8.0)[0] == "↓"
    assert compute_trend_arrow(10.0, 10.1)[0] == "→"
    # Lower is better for D/E
    assert compute_trend_arrow(1.0, 0.5, lower_is_better=True)[0] == "↑"
    assert compute_trend_arrow(0.5, 1.0, lower_is_better=True)[0] == "↓"
    assert compute_trend_arrow(None, 10.0)[0] == "—"


def test_generate_portfolio_summary_92_pages(tmp_path: Path) -> None:
    out_pdf = tmp_path / "portfolio_summary.pdf"
    generate_portfolio_summary(output_pdf=out_pdf)
    assert out_pdf.exists()
    assert _count_pdf_pages(out_pdf) == 92
    assert out_pdf.stat().st_size >= 100_000


def test_committed_portfolio_summary_valid() -> None:
    assert DEFAULT_PORTFOLIO_PDF.exists()
    assert _count_pdf_pages(DEFAULT_PORTFOLIO_PDF) == 92
    assert DEFAULT_PORTFOLIO_PDF.stat().st_size >= 100_000
