"""Unit and coverage validation tests for Sprint 5 Day 30 pros/cons generator."""

import pandas as pd
import pytest

from src.nlp.pros_cons_generator import (
    DEFAULT_OUTPUT_CSV,
    OUTPUT_COLUMNS,
    evaluate_company_rules,
    generate_pros_cons,
)


def _sample_frames() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    r_df = pd.DataFrame(
        [
            {"company_id": "AAA", "year_int": y, "return_on_equity_pct": 22.0 + i, "operating_profit_margin_pct": 28.0, "debt_to_equity": 0.0, "interest_coverage": None, "free_cash_flow_cr": 100.0 + i * 10, "revenue_cagr_5yr": 18.0, "pat_cagr_5yr": 24.0, "eps_cagr_5yr": 22.0, "dividend_payout_ratio_pct": 40.0, "earnings_per_share": 10.0 + i, "total_debt_cr": 0.0}
            for i, y in enumerate(range(2020, 2025))
        ]
    )
    p_df = pd.DataFrame(
        [
            {"company_id": "AAA", "year_int": y, "sales": 1000.0 + i * 100, "operating_profit": 280.0, "interest": 0.0, "profit_before_tax": 250.0, "net_profit": 190.0, "eps": 10.0 + i, "dividend_payout": 40.0}
            for i, y in enumerate(range(2020, 2025))
        ]
    )
    b_df = pd.DataFrame(
        [
            {"company_id": "AAA", "year_int": y, "equity_capital": 100.0, "reserves": 500.0 + i * 50, "borrowings": 0.0, "investments": 50.0, "total_assets": 800.0 + i * 60}
            for i, y in enumerate(range(2020, 2025))
        ]
    )
    m_df = pd.DataFrame(
        [{"company_id": "AAA", "year_int": 2024, "dividend_yield_pct": 3.0}]
    )
    return r_df, p_df, b_df, m_df


def test_strong_company_triggers_pro_rules() -> None:
    r_df, p_df, b_df, m_df = _sample_frames()
    rows = evaluate_company_rules("AAA", "Information Technology", r_df, p_df, b_df, m_df)
    ids = {r["rule_id"] for r in rows}
    assert {"PRO-01", "PRO-02", "PRO-03", "PRO-04", "PRO-05", "PRO-06", "PRO-07", "PRO-08", "PRO-09", "PRO-10", "PRO-11"}.issubset(ids)
    assert all(r["confidence_pct"] > 60.0 for r in rows)


def test_distressed_company_triggers_con_rules() -> None:
    r_df = pd.DataFrame(
        [
            {"company_id": "BAD", "year_int": 2022, "return_on_equity_pct": 5.0, "operating_profit_margin_pct": 15.0, "debt_to_equity": 1.8, "interest_coverage": 1.2, "free_cash_flow_cr": -10.0, "revenue_cagr_5yr": 2.0, "pat_cagr_5yr": -5.0, "eps_cagr_5yr": -4.0, "dividend_payout_ratio_pct": 120.0, "earnings_per_share": 5.0, "total_debt_cr": 180.0},
            {"company_id": "BAD", "year_int": 2023, "return_on_equity_pct": 3.0, "operating_profit_margin_pct": 12.0, "debt_to_equity": 2.2, "interest_coverage": 1.0, "free_cash_flow_cr": -20.0, "revenue_cagr_5yr": 2.0, "pat_cagr_5yr": -5.0, "eps_cagr_5yr": -4.0, "dividend_payout_ratio_pct": 120.0, "earnings_per_share": 3.0, "total_debt_cr": 220.0},
            {"company_id": "BAD", "year_int": 2024, "return_on_equity_pct": -2.0, "operating_profit_margin_pct": 8.0, "debt_to_equity": 2.6, "interest_coverage": 0.8, "free_cash_flow_cr": -30.0, "revenue_cagr_5yr": 2.0, "pat_cagr_5yr": -5.0, "eps_cagr_5yr": -4.0, "dividend_payout_ratio_pct": 120.0, "earnings_per_share": -1.0, "total_debt_cr": 260.0},
        ]
    )
    p_df = pd.DataFrame(
        [
            {"company_id": "BAD", "year_int": 2022, "sales": 500.0, "operating_profit": 50.0, "interest": 30.0, "profit_before_tax": 10.0, "net_profit": 5.0, "eps": 5.0, "dividend_payout": 120.0},
            {"company_id": "BAD", "year_int": 2023, "sales": 450.0, "operating_profit": 45.0, "interest": 35.0, "profit_before_tax": 5.0, "net_profit": 2.0, "eps": 3.0, "dividend_payout": 120.0},
            {"company_id": "BAD", "year_int": 2024, "sales": 400.0, "operating_profit": 40.0, "interest": 40.0, "profit_before_tax": -10.0, "net_profit": -15.0, "eps": -1.0, "dividend_payout": 120.0},
        ]
    )
    b_df = pd.DataFrame(
        [
            {"company_id": "BAD", "year_int": 2024, "equity_capital": 50.0, "reserves": 50.0, "borrowings": 260.0, "investments": 10.0, "total_assets": 400.0},
        ]
    )
    m_df = pd.DataFrame([{"company_id": "BAD", "year_int": 2024, "dividend_yield_pct": 0.5}])

    rows = evaluate_company_rules("BAD", "Industrials", r_df, p_df, b_df, m_df)
    ids = {r["rule_id"] for r in rows}
    assert {
        "CON-01", "CON-02", "CON-03", "CON-04", "CON-05", "CON-06",
        "CON-07", "CON-08", "CON-09", "CON-10", "CON-11", "CON-12",
    }.issubset(ids)


def test_financials_carve_out_suppresses_de_and_net_debt_cons() -> None:
    r_df = pd.DataFrame(
        [
            {"company_id": "BANK", "year_int": 2024, "return_on_equity_pct": 16.0, "operating_profit_margin_pct": 30.0, "debt_to_equity": 6.5, "interest_coverage": 2.5, "free_cash_flow_cr": 100.0, "revenue_cagr_5yr": 12.0, "pat_cagr_5yr": 14.0, "eps_cagr_5yr": 12.0, "dividend_payout_ratio_pct": 20.0, "earnings_per_share": 50.0, "total_debt_cr": 5000.0}
        ]
    )
    p_df = pd.DataFrame([{"company_id": "BANK", "year_int": 2024, "sales": 1000.0, "operating_profit": 300.0, "interest": 100.0, "profit_before_tax": 200.0, "net_profit": 150.0, "eps": 50.0, "dividend_payout": 20.0}])
    b_df = pd.DataFrame([{"company_id": "BANK", "year_int": 2024, "equity_capital": 100.0, "reserves": 900.0, "borrowings": 5000.0, "investments": 100.0, "total_assets": 7000.0}])
    m_df = pd.DataFrame([{"company_id": "BANK", "year_int": 2024, "dividend_yield_pct": 1.0}])

    rows = evaluate_company_rules("BANK", "Financials", r_df, p_df, b_df, m_df)
    ids = {r["rule_id"] for r in rows}
    assert "CON-01" not in ids
    assert "CON-11" not in ids


def test_real_universe_all_92_companies_have_pro_and_con(tmp_path) -> None:
    out_csv = tmp_path / "pros_cons_generated.csv"
    df = generate_pros_cons(output_csv=out_csv)

    assert out_csv.exists()
    assert list(df.columns) == OUTPUT_COLUMNS
    assert df["company_id"].nunique() == 92
    assert (df["confidence_pct"] > 60.0).all()
    assert (df["confidence_pct"] <= 100.0).all()

    counts = df.pivot_table(index="company_id", columns="type", values="rule_id", aggfunc="count", fill_value=0)
    assert (counts["pro"] >= 1).all()
    assert (counts["con"] >= 1).all()


def test_committed_day30_output_valid() -> None:
    assert DEFAULT_OUTPUT_CSV.exists()
    df = pd.read_csv(DEFAULT_OUTPUT_CSV)
    assert list(df.columns) == OUTPUT_COLUMNS
    assert df["company_id"].nunique() == 92
    assert (df["confidence_pct"] > 60.0).all()
    counts = df.pivot_table(index="company_id", columns="type", values="rule_id", aggfunc="count", fill_value=0)
    assert (counts["pro"] >= 1).all()
    assert (counts["con"] >= 1).all()
