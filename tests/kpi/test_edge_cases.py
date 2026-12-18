
import pytest

from src.analytics.edge_cases import classify_ratio_edge_case


@pytest.mark.parametrize("company", ["BEL", "HAL", "INDIGO"])
def test_source_scale_inconsistency(company):
    result = classify_ratio_edge_case(
        company, "ROCE", 20.0, 100.0
    )
    assert result == "Potential source-scale inconsistency"


def test_pnb_bank_roce_limitation():
    assert classify_ratio_edge_case(
        "PNB", "ROCE", 10.0, 100.0
    ) == "Bank-sector methodology limitation"


def test_tcs_roe_methodology_difference():
    assert classify_ratio_edge_case(
        "TCS", "ROE", 20.0, 50.0
    ) == "Source versus calculation methodology difference"


def test_lt_roce_methodology_review():
    assert classify_ratio_edge_case(
        "LT", "ROCE", 20.0, 100.0
    ) == "Capital-employed methodology review"


def test_missing_data():
    assert classify_ratio_edge_case(
        "SBIN", "ROCE", None, None
    ) == "Data source issue"


def test_unexplained_difference():
    assert classify_ratio_edge_case(
        "OTHER", "ROCE", 10.0, 30.0
    ) == "Unexplained discrepancy - investigate"


def test_within_tolerance():
    assert classify_ratio_edge_case(
        "OTHER", "ROE", 20.0, 23.0
    ) == "Within tolerance"
