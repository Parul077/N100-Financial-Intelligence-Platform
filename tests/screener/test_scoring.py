import pandas as pd

from src.screener.scoring import (
    METRIC_WEIGHTS,
    calculate_composite_quality_score,
)


def sample_data():
    return pd.DataFrame({
        "company_id": list("ABCDEF"),
        "broad_sector": ["IT"] * 6,
        "return_on_equity_pct": [10, 15, 20, 25, 30, 35],
        "roce_percentage": [8, 12, 16, 20, 24, 28],
        "net_profit_margin_pct": [5, 8, 10, 12, 15, 18],
        "fcf_cagr_5yr": [2, 4, 6, 8, 10, 12],
        "cfo_pat_quality_5yr": [0.4, 0.6, 0.8, 1.0, 1.2, 1.4],
        "fcf_positive_consistency": [20, 40, 60, 80, 90, 100],
        "revenue_cagr_5yr": [4, 6, 8, 10, 12, 14],
        "pat_cagr_5yr": [3, 5, 7, 9, 11, 13],
        "debt_to_equity": [3, 2, 1.5, 1, 0.5, 0.2],
        "interest_coverage": [2, 3, 4, 5, 6, 7],
    })


def test_day17_weights_total_100():
    assert sum(METRIC_WEIGHTS.values()) == 100
    assert len(METRIC_WEIGHTS) == 10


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

    # Remove enough weighted inputs to leave only 65% coverage.
    data.loc[0, [
        "return_on_equity_pct",
        "roce_percentage",
        "net_profit_margin_pct",
        "fcf_cagr_5yr",
    ]] = None

    result = calculate_composite_quality_score(data)

    assert result.loc[0, "score_coverage_pct"] < 80
    assert pd.isna(result.loc[0, "composite_quality_score"])


def test_financial_sector_uses_sector_percentiles():
    data = sample_data()
    data["broad_sector"] = ["Financials"] * 6

    result = calculate_composite_quality_score(data)

    assert result["composite_quality_score"].notna().all()


def test_debt_to_equity_is_inverse_ranked():
    data = sample_data()

    result = calculate_composite_quality_score(data)

    scores = result.set_index("company_id")[
        "debt_to_equity_percentile"
    ]

    assert scores["F"] > scores["A"]


def test_coverage_is_based_on_available_weights():
    data = sample_data()
    data.loc[0, "fcf_cagr_5yr"] = None

    result = calculate_composite_quality_score(data)

    assert result.loc[0, "score_coverage_pct"] == 85.0


def test_missing_metric_columns_are_not_created_as_zero():
    data = sample_data().drop(
        columns=["cfo_pat_quality_5yr"]
    )

    result = calculate_composite_quality_score(data)

    assert result["cfo_pat_quality_5yr"].isna().all()
    assert result["score_coverage_pct"].eq(90.0).all()
