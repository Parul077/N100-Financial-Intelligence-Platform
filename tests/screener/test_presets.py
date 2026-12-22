import pandas as pd
import pytest

from src.screener.presets import (
    PRESET_DEFINITIONS,
    _strict_filter,
    get_preset_filters,
)


def test_six_presets_are_defined():
    assert len(PRESET_DEFINITIONS) == 6


def test_preset_names():
    expected = {
        "Quality Compounder",
        "Value Pick",
        "Growth Accelerator",
        "Dividend Champion",
        "Low-Debt Blue Chip",
        "Turnaround Watch",
    }
    assert set(get_preset_filters()) == expected


def test_quality_compounder_thresholds():
    filters = PRESET_DEFINITIONS["Quality Compounder"]
    assert filters["roe_min"] == 15
    assert filters["debt_to_equity_max"] == 1.0
    assert filters["fcf_min"] == 0
    assert filters["revenue_cagr_5yr_min"] == 10


def test_value_pick_thresholds():
    filters = PRESET_DEFINITIONS["Value Pick"]
    assert filters["pe_max"] == 35
    assert filters["pb_max"] == 6.0
    assert filters["debt_to_equity_max"] == 2.0
    assert filters["dividend_yield_min"] == 0.5


def test_growth_accelerator_thresholds():
    filters = PRESET_DEFINITIONS["Growth Accelerator"]
    assert filters["pat_cagr_5yr_min"] == 20
    assert filters["revenue_cagr_5yr_min"] == 15
    assert filters["debt_to_equity_max"] == 2.0


def test_dividend_champion_thresholds():
    filters = PRESET_DEFINITIONS["Dividend Champion"]
    assert filters["dividend_yield_min"] == 2.0
    assert filters["dividend_payout_max"] == 80
    assert filters["fcf_min"] == 0


def test_low_debt_blue_chip_thresholds():
    filters = PRESET_DEFINITIONS["Low-Debt Blue Chip"]
    assert filters["debt_to_equity_max"] == 0.10
    assert filters["roe_min"] == 12
    assert filters["sales_min"] == 5000


def test_turnaround_watch_thresholds():
    filters = PRESET_DEFINITIONS["Turnaround Watch"]
    assert filters["revenue_cagr_3yr_min"] == 10
    assert filters["fcf_min"] == 0
    assert filters["debt_to_equity_declining"] is True


def test_strict_greater_than():
    data = pd.DataFrame({"roe": [15, 15.01, 20, None]})
    result = _strict_filter(data, "roe", 15, "gt")
    assert result["roe"].tolist() == [15.01, 20]


def test_strict_less_than():
    data = pd.DataFrame({"pe": [19.99, 20, 25, None]})
    result = _strict_filter(data, "pe", 20, "lt")
    assert result["pe"].tolist() == [19.99]


def test_strict_maximum_debt_to_equity():
    data = pd.DataFrame({"de": [0, 0.05, 0.10, 0.15, None]})
    result = _strict_filter(data, "de", 0.10, "lt")
    assert result["de"].tolist() == [0, 0.05]