"""Unit and output validation tests for Sprint 5 Day 29 NLP parser."""

from pathlib import Path

import pandas as pd
import pytest

from src.nlp.parser import (
    DEFAULT_CROSS_VAL_CSV,
    DEFAULT_FAILURES_CSV,
    DEFAULT_PARSED_CSV,
    PARSED_COLUMNS,
    parse_analysis_dataframe,
    parse_metric_text,
    run_parser,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("10 Years: 21%", (10, 21.0)),
        ("5 Years:       24%", (5, 24.0)),
        ("5 Years          14%", (5, 14.0)),  # missing colon
        ("3 Years:      -1%", (3, -1.0)),     # negative return
        ("1 Year:         -2%", (1, -2.0)),   # singular Year + negative
        ("1 Year:        13%", (1, 13.0)),    # singular Year
        ("10 Years: 12.5%", (10, 12.5)),      # decimal percentage
    ],
)
def test_parse_metric_text_valid(raw: str, expected: tuple[int, float]) -> None:
    assert parse_metric_text(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "TTM:            43%",
        "TTM:           -3%",
        "Last Year:      12%",
        "",
        None,
        "Not a percentage",
    ],
)
def test_parse_metric_text_invalid_returns_none(raw) -> None:
    assert parse_metric_text(raw) is None


def test_parse_analysis_dataframe_splits_parsed_and_failures() -> None:
    df = pd.DataFrame(
        [
            {
                "id": 1,
                "company_id": " tcs ",
                "compounded_sales_growth": "10 Years: 11%",
                "compounded_profit_growth": "TTM: 8%",
                "stock_price_cagr": "1 Year: -2%",
                "roe": "5 Years 44%",
            }
        ]
    )
    parsed, failures = parse_analysis_dataframe(df, valid_companies={"TCS"})

    assert list(parsed.columns) == PARSED_COLUMNS
    assert len(parsed) == 3
    assert set(parsed["company_id"]) == {"TCS"}
    assert len(failures) == 1
    assert failures.iloc[0]["metric_type"] == "compounded_profit_growth"
    assert "TTM" in failures.iloc[0]["reason"]


def test_run_parser_real_data(tmp_path: Path) -> None:
    parsed_out = tmp_path / "analysis_parsed.csv"
    fail_out = tmp_path / "parse_failures.csv"
    cv_out = tmp_path / "analysis_cross_validation.csv"

    parsed, failures, cv = run_parser(
        parsed_csv_path=parsed_out,
        failures_csv_path=fail_out,
        cross_val_csv_path=cv_out,
    )

    assert len(parsed) + len(failures) == 80  # 20 rows x 4 target text fields
    assert list(parsed.columns) == PARSED_COLUMNS
    assert parsed_out.exists()
    assert fail_out.exists()
    assert cv_out.exists()
    assert len(cv) == len(parsed)
    # 5 companies x 3 non-matching fields (sales TTM, profit TTM, roe Last Year) = 15
    assert len(failures) == 15
    assert len(parsed) == 65


def test_committed_day29_outputs_exist_and_valid() -> None:
    assert DEFAULT_PARSED_CSV.exists()
    assert DEFAULT_FAILURES_CSV.exists()
    assert DEFAULT_CROSS_VAL_CSV.exists()
    parsed = pd.read_csv(DEFAULT_PARSED_CSV)
    failures = pd.read_csv(DEFAULT_FAILURES_CSV)
    assert list(parsed.columns) == PARSED_COLUMNS
    assert len(parsed) == 65
    assert len(failures) == 15
