from src.analytics.ratios import (
    calculate_debt_to_equity,
    check_high_leverage_flag,
    calculate_interest_coverage,
    get_interest_coverage_label,
    check_interest_coverage_warning,
    calculate_net_debt,
    calculate_asset_turnover,
)


def test_debt_to_equity_normal_case():
    assert calculate_debt_to_equity(200, 100, 100) == 1.0


def test_debt_to_equity_debt_free_returns_zero():
    assert calculate_debt_to_equity(0, 100, 100) == 0.0


def test_debt_to_equity_non_positive_equity_returns_none():
    assert calculate_debt_to_equity(100, -100, 0) is None


def test_high_leverage_flag_excludes_financials():
    assert check_high_leverage_flag(6.0, "Industrials") is True
    assert check_high_leverage_flag(6.0, "Financials") is False


def test_interest_coverage_zero_interest_returns_none():
    assert calculate_interest_coverage(100, 20, 0) is None


def test_interest_coverage_normal_case():
    assert calculate_interest_coverage(100, 20, 10) == 12.0


def test_debt_free_label_and_interest_warning():
    assert get_interest_coverage_label(None, 0) == "Debt Free"
    assert get_interest_coverage_label(None, 100) is None
    assert check_interest_coverage_warning(1.2) is True
    assert check_interest_coverage_warning(2.0) is False


def test_net_debt_and_asset_turnover():
    assert calculate_net_debt(500, 100) == 400
    assert calculate_asset_turnover(200, 100) == 2.0
    assert calculate_asset_turnover(200, 0) is None
