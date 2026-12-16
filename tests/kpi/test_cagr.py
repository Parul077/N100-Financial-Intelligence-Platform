import pytest

from src.analytics.cagr import calculate_period_aware_cagr

from src.analytics.cagr import (
    calculate_cagr,
    calculate_series_cagr,
    calculate_revenue_cagr,
    calculate_pat_cagr,
    calculate_eps_cagr,
)


def test_normal_cagr():
    value, flag = calculate_cagr(100, 144, 2)
    assert value == pytest.approx(20.0)
    assert flag is None


def test_zero_base():
    assert calculate_cagr(0, 100, 5) == (None, "ZERO_BASE")


def test_decline_to_loss():
    assert calculate_cagr(100, -20, 3) == (None, "DECLINE_TO_LOSS")


def test_turnaround():
    assert calculate_cagr(-100, 50, 3) == (None, "TURNAROUND")


def test_both_negative():
    assert calculate_cagr(-100, -50, 3) == (None, "BOTH_NEGATIVE")


def test_insufficient_data():
    assert calculate_cagr(100, 150, None) == (None, "INSUFFICIENT")


def test_series_cagr():
    values = [100, 110, 121, 133.1]
    value, flag = calculate_series_cagr(values, 3)
    assert value == pytest.approx(10.0)
    assert flag is None


def test_series_insufficient_history():
    assert calculate_series_cagr([100, 110, 120], 3) == (
        None, "INSUFFICIENT"
    )


def test_revenue_pat_and_eps_cagr():
    values = [100, 110, 121, 133.1]

    assert calculate_revenue_cagr(values, 3)[0] == pytest.approx(10.0)
    assert calculate_pat_cagr(values, 3)[0] == pytest.approx(10.0)
    assert calculate_eps_cagr(values, 3)[0] == pytest.approx(10.0)


def test_invalid_period():
    assert calculate_cagr(100, 150, 0) == (None, "INSUFFICIENT")


def test_period_aware_cagr_normal_annual_data():
    values = [100, 110, 121, 133.1]
    periods = ["Mar 2021", "Mar 2022", "Mar 2023", "Mar 2024"]

    value, flag = calculate_period_aware_cagr(values, periods, 3)

    assert value == pytest.approx(10.0)
    assert flag is None


def test_period_aware_cagr_excludes_ttm():
    values = [100, 110, 121, 133.1, 150]
    labels = [
        "Mar 2021", "Mar 2022", "Mar 2023",
        "Mar 2024", "TTM"
    ]

    value, flag = calculate_period_aware_cagr(values, labels, 3)

    assert value == pytest.approx(10.0)
    assert flag is None


def test_period_aware_cagr_excludes_partial_years():
    values = [100, 110, 115, 121, 133.1]
    labels = [
        "Mar 2021", "Mar 2022", "Mar 2022 9m",
        "Mar 2023", "Mar 2024"
    ]

    value, flag = calculate_period_aware_cagr(values, labels, 3)

    assert value == pytest.approx(10.0)
    assert flag is None


def test_period_aware_cagr_detects_missing_year():
    values = [100, 110, 133.1]
    labels = ["Mar 2021", "Mar 2022", "Mar 2024"]

    assert calculate_period_aware_cagr(values, labels, 2) == (
        None, "YEAR_GAP"
    )


def test_period_aware_cagr_sorts_years():
    values = [133.1, 100, 121, 110]
    labels = ["Mar 2024", "Mar 2021", "Mar 2023", "Mar 2022"]

    value, flag = calculate_period_aware_cagr(values, labels, 3)

    assert value == pytest.approx(10.0)
    assert flag is None


def test_period_aware_cagr_detects_duplicate_year():
    values = [100, 110, 115, 121]
    labels = ["Mar 2021", "Mar 2022", "Dec 2022", "Mar 2023"]

    assert calculate_period_aware_cagr(values, labels, 2) == (
        None, "DUPLICATE_YEAR"
    )


def test_period_aware_cagr_insufficient_history():
    values = [100, 110]
    labels = ["Mar 2023", "Mar 2024"]

    assert calculate_period_aware_cagr(values, labels, 3) == (
        None, "INSUFFICIENT"
    )


def test_period_aware_cagr_excludes_fifteen_month_period():
    values = [100, 110, 121, 133.1, 140]
    labels = [
        "Mar 2021", "Mar 2022", "Mar 2023",
        "Mar 2023 15", "TTM"
    ]

    value, flag = calculate_period_aware_cagr(values, labels, 2)

    assert value == pytest.approx(10.0)
    assert flag is None

def test_nan_start_value():
    assert calculate_cagr(float("nan"), 100, 5) == (
        None, "INSUFFICIENT"
    )


def test_nan_end_value():
    assert calculate_cagr(100, float("nan"), 5) == (
        None, "INSUFFICIENT"
    )


def test_infinite_value():
    assert calculate_cagr(float("inf"), 100, 5) == (
        None, "INSUFFICIENT"
    )