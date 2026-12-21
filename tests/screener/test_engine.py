
import pandas as pd
import pytest

from src.screener.engine import apply_filters


@pytest.fixture
def sample_data():
    return pd.DataFrame({
        "company_id": ["AAA", "BBB", "CCC", "DDD"],
        "broad_sector": [
            "Industrials", "Financials", "Healthcare", "IT"
        ],
        "return_on_equity_pct": [20, 8, 18, None],
        "debt_to_equity": [0.5, 5.0, 1.5, 0.2],
        "free_cash_flow_cr": [100, -20, 50, 40],
        "interest_coverage": [5.0, None, 2.0, None],
        "interest_coverage_label": [
            None, "Debt Free", None, None
        ],
        "composite_quality_score": [80, 70, None, 90],
    })


def test_minimum_filter(sample_data):
    result = apply_filters(
        sample_data,
        {"roe_min": 15},
    )
    assert set(result["company_id"]) == {"AAA", "CCC"}


def test_maximum_filter(sample_data):
    result = apply_filters(
        sample_data,
        {"debt_to_equity_max": 1},
    )
    assert set(result["company_id"]) == {"AAA", "BBB", "DDD"}


def test_financials_sector_skips_de_filter(sample_data):
    result = apply_filters(
        sample_data,
        {"debt_to_equity_max": 1},
    )
    assert "BBB" in set(result["company_id"])


def test_debt_free_passes_icr_minimum(sample_data):
    result = apply_filters(
        sample_data,
        {"icr_min": 10},
    )
    assert set(result["company_id"]) == {"BBB"}


def test_missing_values_do_not_pass_minimum(sample_data):
    result = apply_filters(
        sample_data,
        {"roe_min": 10},
    )
    assert "DDD" not in set(result["company_id"])


def test_multiple_filters_use_and_logic(sample_data):
    result = apply_filters(
        sample_data,
        {
            "roe_min": 15,
            "fcf_min": 0,
        },
    )
    assert set(result["company_id"]) == {"AAA", "CCC"}


def test_results_sorted_by_composite_score(sample_data):
    result = apply_filters(sample_data, {})
    assert result["company_id"].tolist() == [
        "DDD", "AAA", "BBB", "CCC"
    ]


def test_unknown_filter_raises_error(sample_data):
    with pytest.raises(ValueError):
        apply_filters(sample_data, {"unknown_filter": 10})


def test_missing_metric_column_raises_error(sample_data):
    with pytest.raises(KeyError):
        apply_filters(
            sample_data.drop(columns=["return_on_equity_pct"]),
            {"roe_min": 10},
        )


def test_financials_sector_filter_is_case_insensitive(sample_data):
    sample_data.loc[1, "broad_sector"] = " financials "
    result = apply_filters(
        sample_data,
        {"debt_to_equity_max": 1},
    )
    assert "BBB" in set(result["company_id"])
