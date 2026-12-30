"""Unit and output validation tests for Sprint 4 Day 26 valuation module."""

from pathlib import Path

import pandas as pd
import pytest

from src.analytics.valuation import (
    DEFAULT_FLAGS_CSV,
    DEFAULT_SUMMARY_XLSX,
    REQUIRED_SUMMARY_COLUMNS,
    build_valuation_summary,
    classify_pe_flag,
    compute_fcf_yield,
    compute_pe_vs_sector_pct,
    run_valuation,
)


def test_compute_fcf_yield_normal() -> None:
    assert compute_fcf_yield(500.0, 10000.0) == pytest.approx(5.0, rel=1e-4)


def test_compute_fcf_yield_negative_fcf_allowed() -> None:
    assert compute_fcf_yield(-250.0, 10000.0) == pytest.approx(-2.5, rel=1e-4)


def test_compute_fcf_yield_zero_or_none_market_cap() -> None:
    assert compute_fcf_yield(500.0, 0.0) is None
    assert compute_fcf_yield(500.0, -100.0) is None
    assert compute_fcf_yield(500.0, None) is None
    assert compute_fcf_yield(None, 10000.0) is None


def test_classify_pe_flag_thresholds() -> None:
    # Sector median = 20.0 -> Caution > 30.0, Discount < 14.0, else Fair
    assert classify_pe_flag(31.0, 20.0) == "Caution"
    assert classify_pe_flag(30.0, 20.0) == "Fair"
    assert classify_pe_flag(20.0, 20.0) == "Fair"
    assert classify_pe_flag(14.0, 20.0) == "Fair"
    assert classify_pe_flag(13.9, 20.0) == "Discount"
    assert classify_pe_flag(None, 20.0) == "N/A"
    assert classify_pe_flag(20.0, 0.0) == "N/A"
    assert classify_pe_flag(-5.0, 20.0) == "N/A"


def test_compute_pe_vs_sector_pct() -> None:
    assert compute_pe_vs_sector_pct(30.0, 20.0) == pytest.approx(50.0)
    assert compute_pe_vs_sector_pct(14.0, 20.0) == pytest.approx(-30.0)
    assert compute_pe_vs_sector_pct(20.0, 20.0) == pytest.approx(0.0)
    assert compute_pe_vs_sector_pct(None, 20.0) is None
    assert compute_pe_vs_sector_pct(20.0, 0.0) is None


def test_build_valuation_summary_conflicting_fcf_left_blank() -> None:
    companies = pd.DataFrame(
        [
            {"company_id": "AAA", "company_name": "Alpha Ltd"},
            {"company_id": "BBB", "company_name": "Beta Ltd"},
            {"company_id": "CCC", "company_name": "Gamma Ltd"},
        ]
    )
    sectors = pd.DataFrame(
        [
            {"company_id": "AAA", "sector": "IT"},
            {"company_id": "BBB", "sector": "IT"},
            {"company_id": "CCC", "sector": "IT"},
        ]
    )
    market_cap = pd.DataFrame(
        [
            # 2024 latest year -> IT median PE = 20.0
            {"company_id": "AAA", "year_int": 2024, "market_cap_crore": 1000.0, "enterprise_value_crore": 1100.0, "pe_ratio": 40.0, "pb_ratio": 5.0, "ev_ebitda": 20.0, "dividend_yield_pct": 1.0},
            {"company_id": "BBB", "year_int": 2024, "market_cap_crore": 2000.0, "enterprise_value_crore": 2100.0, "pe_ratio": 20.0, "pb_ratio": 3.0, "ev_ebitda": 12.0, "dividend_yield_pct": 2.0},
            {"company_id": "CCC", "year_int": 2024, "market_cap_crore": 1000.0, "enterprise_value_crore": 900.0, "pe_ratio": 10.0, "pb_ratio": 1.5, "ev_ebitda": 8.0, "dividend_yield_pct": 3.0},
            # Historical rows for 5yr median check
            {"company_id": "AAA", "year_int": 2020, "market_cap_crore": 800.0, "enterprise_value_crore": 850.0, "pe_ratio": 30.0, "pb_ratio": 4.0, "ev_ebitda": 15.0, "dividend_yield_pct": 1.0},
            {"company_id": "AAA", "year_int": 2019, "market_cap_crore": 700.0, "enterprise_value_crore": 750.0, "pe_ratio": 100.0, "pb_ratio": 4.0, "ev_ebitda": 15.0, "dividend_yield_pct": 1.0},
        ]
    )
    ratios = pd.DataFrame(
        [
            {"company_id": "AAA", "year": "Mar 2024", "year_int": 2024, "free_cash_flow_cr": 100.0},
            {"company_id": "AAA", "year": "Mar 2024", "year_int": 2024, "free_cash_flow_cr": 200.0},  # conflict
            {"company_id": "BBB", "year": "Mar 2024", "year_int": 2024, "free_cash_flow_cr": 100.0},
            {"company_id": "BBB", "year": "Mar 2024", "year_int": 2024, "free_cash_flow_cr": 100.0},  # identical dup
            {"company_id": "CCC", "year": "Mar 2024", "year_int": 2024, "free_cash_flow_cr": 50.0},
        ]
    )

    summary, flags, sector_summary = build_valuation_summary(
        market_cap=market_cap,
        companies=companies,
        sectors=sectors,
        ratios=ratios,
        as_of_year=2024,
    )

    assert len(summary) == 3
    aaa = summary.loc[summary["company_id"] == "AAA"].iloc[0]
    bbb = summary.loc[summary["company_id"] == "BBB"].iloc[0]
    ccc = summary.loc[summary["company_id"] == "CCC"].iloc[0]

    assert pd.isna(aaa["FCF_yield_pct"])
    assert "Conflicting" in aaa["fcf_note"]
    assert aaa["5yr_median_PE"] == pytest.approx(35.0)  # excludes 2019 (100.0)
    assert aaa["flag"] == "Caution"

    assert bbb["FCF_yield_pct"] == pytest.approx(5.0)
    assert bbb["flag"] == "Fair"

    assert ccc["FCF_yield_pct"] == pytest.approx(5.0)
    assert ccc["flag"] == "Discount"

    assert set(flags["company_id"]) == {"AAA", "CCC"}
    assert len(sector_summary) == 1
    assert int(sector_summary.iloc[0]["caution_count"]) == 1
    assert int(sector_summary.iloc[0]["fair_count"]) == 1
    assert int(sector_summary.iloc[0]["discount_count"]) == 1


def test_real_valuation_outputs(tmp_path: Path) -> None:
    xlsx_out = tmp_path / "valuation_summary.xlsx"
    csv_out = tmp_path / "valuation_flags.csv"
    summary, flags, _ = run_valuation(xlsx_path=xlsx_out, csv_path=csv_out)

    assert len(summary) == 92
    for col in REQUIRED_SUMMARY_COLUMNS:
        assert col in summary.columns
    assert summary["flag"].isin(["Caution", "Fair", "Discount"]).all()
    assert len(flags) == int(summary["flag"].isin(["Caution", "Discount"]).sum())
    assert set(flags["flag"]).issubset({"Caution", "Discount"})
    assert xlsx_out.exists()
    assert csv_out.exists()


def test_committed_valuation_deliverables_exist_and_valid() -> None:
    assert DEFAULT_SUMMARY_XLSX.exists()
    assert DEFAULT_FLAGS_CSV.exists()
    xl = pd.read_excel(DEFAULT_SUMMARY_XLSX, sheet_name="Valuation Summary")
    assert len(xl) == 92
    for col in REQUIRED_SUMMARY_COLUMNS:
        assert col in xl.columns
    flags = pd.read_csv(DEFAULT_FLAGS_CSV)
    assert set(flags["flag"]).issubset({"Caution", "Discount"})
