
import pytest

from src.analytics.cashflow_kpis import (
    calculate_free_cash_flow,
    calculate_cfo_quality_score,
    classify_cfo_quality,
    calculate_capex_intensity,
    classify_capex_intensity,
    calculate_fcf_conversion_rate,
    get_cash_flow_sign,
    classify_capital_allocation,
)


# Free Cash Flow

def test_free_cash_flow():
    assert calculate_free_cash_flow(100, -40) == 60


def test_free_cash_flow_can_be_negative():
    assert calculate_free_cash_flow(20, -50) == -30


def test_free_cash_flow_missing_input():
    assert calculate_free_cash_flow(None, -50) is None


# CFO Quality

def test_cfo_quality_five_year_average():
    cfo = [120, 130, 140, 150, 160]
    pat = [100, 100, 100, 100, 100]

    assert calculate_cfo_quality_score(cfo, pat) == 1.4


def test_cfo_quality_requires_five_years():
    assert calculate_cfo_quality_score(
        [100, 110, 120],
        [100, 100, 100]
    ) is None


def test_cfo_quality_zero_pat():
    assert calculate_cfo_quality_score(
        [100, 110, 120, 130, 140],
        [100, 100, 0, 100, 100]
    ) is None


def test_cfo_quality_mismatched_lengths():
    assert calculate_cfo_quality_score(
        [100, 110, 120, 130, 140],
        [100, 100, 100]
    ) is None


@pytest.mark.parametrize(
    "score, expected",
    [
        (1.2, "High Quality"),
        (1.0, "Moderate"),
        (0.75, "Moderate"),
        (0.5, "Moderate"),
        (0.4, "Accrual Risk"),
        (None, None),
    ],
)
def test_cfo_quality_classification(score, expected):
    assert classify_cfo_quality(score) == expected


# CapEx Intensity

def test_capex_intensity():
    assert calculate_capex_intensity(-20, 1000) == 2.0


def test_capex_intensity_uses_absolute_value():
    assert calculate_capex_intensity(50, 1000) == 5.0


def test_capex_intensity_zero_sales():
    assert calculate_capex_intensity(-20, 0) is None


def test_capex_intensity_classification():
    assert classify_capex_intensity(2.9) == "Asset Light"
    assert classify_capex_intensity(3.0) == "Moderate"
    assert classify_capex_intensity(8.0) == "Moderate"
    assert classify_capex_intensity(8.1) == "Capital Intensive"


# FCF Conversion

def test_fcf_conversion_rate():
    assert calculate_fcf_conversion_rate(50, 200) == 25.0


def test_fcf_conversion_zero_operating_profit():
    assert calculate_fcf_conversion_rate(50, 0) is None


def test_fcf_conversion_missing_input():
    assert calculate_fcf_conversion_rate(None, 200) is None


# Cash Flow Signs

@pytest.mark.parametrize(
    "value, expected",
    [
        (100, 1),
        (-100, -1),
        (0, 0),
        (None, None),
    ],
)
def test_cash_flow_sign(value, expected):
    assert get_cash_flow_sign(value) == expected


# Capital Allocation Patterns

@pytest.mark.parametrize(
    "cfo, cfi, cff, score, expected",
    [
        (100, -50, -30, 0.8, "Reinvestor"),
        (100, -50, -30, 1.2, "Shareholder Returns"),
        (100, 50, -30, None, "Liquidating Assets"),
        (-100, 50, 30, None, "Distress Signal"),
        (-100, -50, 30, None, "Growth Funded by Debt"),
        (100, 50, 30, None, "Cash Accumulator"),
        (-100, -50, -30, None, "Pre-Revenue"),
        (100, -50, 30, None, "Mixed"),
    ],
)
def test_capital_allocation_patterns(
    cfo, cfi, cff, score, expected
):
    assert classify_capital_allocation(
        cfo, cfi, cff, score
    ) == expected


def test_capital_allocation_missing_sign():
    assert classify_capital_allocation(
        None, -50, -30, 1.2
    ) is None


def test_shareholder_returns_requires_quality_score():
    assert classify_capital_allocation(
        100, -50, -30
    ) is None
