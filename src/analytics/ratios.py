"""
Profitability ratio calculations for the Nifty 100 Financial Intelligence Platform.

All monetary inputs must use consistent units.
Percentage outputs are expressed on a 0-100 scale.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def calculate_net_profit_margin(
    net_profit: Optional[float],
    sales: Optional[float],
) -> Optional[float]:
    """Calculate Net Profit Margin (Net Profit / Sales) * 100."""
    if net_profit is None or sales is None or sales == 0:
        return None
    return (net_profit / sales) * 100


def calculate_operating_profit_margin(
    operating_profit: Optional[float],
    sales: Optional[float],
    source_opm: Optional[float] = None,
) -> Optional[float]:
    """
    Calculate Operating Profit Margin and optionally compare it
    with the source opm_percentage value.

    A discrepancy greater than 1 percentage point is logged.
    """
    if operating_profit is None or sales is None or sales == 0:
        return None

    calculated_opm = (operating_profit / sales) * 100

    if source_opm is not None:
        difference = abs(calculated_opm - source_opm)
        if difference > 1:
            logger.warning(
                "OPM mismatch: calculated=%.2f%%, source=%.2f%%, "
                "difference=%.2f percentage points",
                calculated_opm,
                source_opm,
                difference,
            )

    return calculated_opm


def calculate_return_on_equity(
    net_profit: Optional[float],
    equity_capital: Optional[float],
    reserves: Optional[float],
) -> Optional[float]:
    """Calculate ROE; return None when total equity is non-positive."""
    if net_profit is None or equity_capital is None or reserves is None:
        return None

    total_equity = equity_capital + reserves

    if total_equity <= 0:
        return None

    return (net_profit / total_equity) * 100


def calculate_return_on_capital_employed(
    ebit: Optional[float],
    equity_capital: Optional[float],
    reserves: Optional[float],
    borrowings: Optional[float],
) -> Optional[float]:
    """
    Calculate ROCE = EBIT / (Equity + Reserves + Borrowings) * 100.

    EBIT is derived from the available P&L fields as:
    Profit Before Tax + Interest.
    """
    if any(
        value is None
        for value in (ebit, equity_capital, reserves, borrowings)
    ):
        return None

    capital_employed = equity_capital + reserves + borrowings

    if capital_employed <= 0:
        return None

    return (ebit / capital_employed) * 100


def calculate_ebit(
    profit_before_tax: Optional[float],
    interest: Optional[float],
) -> Optional[float]:
    """Derive EBIT from Profit Before Tax + Interest."""
    if profit_before_tax is None or interest is None:
        return None
    return profit_before_tax + interest


def calculate_return_on_assets(
    net_profit: Optional[float],
    total_assets: Optional[float],
) -> Optional[float]:
    """Calculate ROA; return None when total assets are zero."""
    if net_profit is None or total_assets is None or total_assets == 0:
        return None

    return (net_profit / total_assets) * 100

def compare_roce_to_sector_median(
    roce_pct,
    sector_median_roce_pct,
):
    """
    Compare Financials-sector ROCE with the same year's sector median.

    Returns:
        Above Sector Median
        Below Sector Median
        At Sector Median
        None when either value is unavailable.
    """
    if roce_pct is None or sector_median_roce_pct is None:
        return None

    if roce_pct > sector_median_roce_pct:
        return "Above Sector Median"

    if roce_pct < sector_median_roce_pct:
        return "Below Sector Median"

    return "At Sector Median"

