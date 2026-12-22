import pandas as pd

from src.screener.scoring import (
    calculate_composite_quality_score,
)


def sample_data():
    return pd.DataFrame({
        "company_id": ["A", "B", "C", "D", "E", "F"],
        "broad_sector": ["IT"] * 6,
        "return_on_equity_pct": [10, 15, 20, 25, 30, 35],
        "roce_percentage": [8, 12, 16, 20, 24, 28],
        "net_profit_margin_pct": [5, 8, 10, 12, 15, 18],
        "revenue_cagr_5yr": [4, 6, 8, 10, 12, 14],
        "pat_cagr_5yr": [3, 5, 7, 9, 11, 13],
        "sales": [100, 100, 100, 100, 100, 100],
        "free_cash_flow_cr": [5, 10, 15, 20, 25, 30],
        "debt_to_equity": [3, 2, 1.5, 1, 0.5, 0.2],
        "interest_coverage": [2, 3, 4, 5, 6, 7],
    })


def test_composite_score_is_calculated():
    result = calculate_composite_quality_score(sample_data())

    assert result["composite_quality_score"].notna().all()


def test_scores_are_between_zero_and_one_hundred():
    result = calculate_composite_quality_score(sample_data())

    valid = result["composite_quality_score"].dropna()

    assert valid.between(0, 100).all()


def test_higher_quality_company_scores_higher():
    result = calculate_composite_quality_score(sample_data())

    scores = result.set_index("company_id")[
        "composite_quality_score"
    ]

    assert scores["F"] > scores["A"]


def test_missing_values_are_not_treated_as_zero():
    data = sample_data()
    data.loc[0, "return_on_equity_pct"] = None

    result = calculate_composite_quality_score(data)

    assert pd.isna(
        result.loc[0, "return_on_equity_pct_percentile"]
    )


def test_low_coverage_produces_null_score():
    data = sample_data()

    data.loc[0, [
        "return_on_equity_pct",
        "roce_percentage",
        "net_profit_margin_pct",
        "revenue_cagr_5yr",
        "pat_cagr_5yr",
        "free_cash_flow_cr",
        "debt_to_equity",
        "interest_coverage",
    ]] = None

    result = calculate_composite_quality_score(data)

    assert pd.isna(
        result.loc[0, "composite_quality_score"]
    )


def test_financial_sector_uses_sector_percentiles():
    data = sample_data()
    data["broad_sector"] = ["Financials"] * 6

    result = calculate_composite_quality_score(data)

    assert result["composite_quality_score"].notna().all()
