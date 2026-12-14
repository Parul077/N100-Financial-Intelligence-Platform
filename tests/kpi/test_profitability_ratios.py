import pytest

from src.analytics.ratios import (
    calculate_net_profit_margin,
    calculate_operating_profit_margin,
    calculate_return_on_equity,
    calculate_return_on_capital_employed,
    calculate_ebit,
    calculate_return_on_assets,
)


def test_net_profit_margin_normal_case():
    assert calculate_net_profit_margin(200, 1000) == pytest.approx(20.0)


def test_net_profit_margin_zero_sales_returns_none():
    assert calculate_net_profit_margin(200, 0) is None


def test_operating_profit_margin_normal_case():
    assert calculate_operating_profit_margin(250, 1000) == pytest.approx(25.0)


def test_operating_profit_margin_logs_mismatch(caplog):
    result = calculate_operating_profit_margin(
        operating_profit=250,
        sales=1000,
        source_opm=20,
    )

    assert result == pytest.approx(25.0)
    assert "OPM mismatch" in caplog.text


def test_return_on_equity_normal_case():
    assert calculate_return_on_equity(150, 100, 400) == pytest.approx(30.0)


def test_return_on_equity_negative_equity_returns_none():
    assert calculate_return_on_equity(150, 100, -150) is None


def test_return_on_capital_employed_normal_case():
    assert calculate_return_on_capital_employed(
        ebit=200,
        equity_capital=100,
        reserves=300,
        borrowings=100,
    ) == pytest.approx(40.0)


def test_return_on_assets_zero_denominator_returns_none():
    assert calculate_return_on_assets(100, 0) is None


def test_ebit_derived_from_pbt_and_interest():
    assert calculate_ebit(1618, 12) == pytest.approx(1630.0)


def test_missing_inputs_return_none():
    assert calculate_net_profit_margin(None, 100) is None
    assert calculate_operating_profit_margin(100, None) is None
    assert calculate_return_on_equity(100, None, 50) is None
    assert calculate_return_on_assets(None, 100) is None
