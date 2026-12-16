"""
CAGR calculation engine for the Nifty 100 Financial Intelligence Platform.

CAGR values are expressed as percentages.
Each calculation returns (value, flag).
"""
import math
from typing import Optional, Tuple
import re


CAGRResult = Tuple[Optional[float], Optional[str]]


def calculate_cagr(
    start_value: Optional[float],
    end_value: Optional[float],
    years: Optional[int],
) -> CAGRResult:
    """
    Calculate Compound Annual Growth Rate.

    Formula:
        ((end_value / start_value) ** (1 / years) - 1) * 100

    Returns:
        (cagr, None) on successful calculation.
        (None, FLAG) for unsupported edge cases.
    """

    if start_value is None or end_value is None or years is None or years <= 0:
        return None, "INSUFFICIENT"

    # Reject missing and non-finite numeric values.
    try:
        if not math.isfinite(float(start_value)) or not math.isfinite(float(end_value)):
            return None, "INSUFFICIENT"
    except (TypeError, ValueError):
        return None, "INSUFFICIENT"

    if start_value == 0:
        return None, "ZERO_BASE"

    if start_value > 0 and end_value <= 0:
        return None, "DECLINE_TO_LOSS"

    if start_value < 0 and end_value > 0:
        return None, "TURNAROUND"

    if start_value < 0 and end_value < 0:
        return None, "BOTH_NEGATIVE"

    if start_value < 0 or end_value < 0:
        return None, "DECLINE_TO_LOSS"

    cagr = ((end_value / start_value) ** (1 / years) - 1) * 100

    return cagr, None


def calculate_series_cagr(
    values,
    periods: int,
) -> CAGRResult:
    """
    Calculate CAGR using a chronological series of annual values.

    The first and last observations must be separated by exactly
    the requested number of years.
    """

    if values is None or len(values) < 2 or periods <= 0:
        return None, "INSUFFICIENT"

    if len(values) <= periods:
        return None, "INSUFFICIENT"

    start_value = values[-(periods + 1)]
    end_value = values[-1]

    return calculate_cagr(start_value, end_value, periods)



def calculate_period_aware_cagr(
    values,
    reporting_periods,
    periods: int,
) -> CAGRResult:
    """
    Calculate CAGR using reporting-period labels.

    Only standard annual reporting periods are included.
    TTM, partial-year and non-standard reporting periods
    are excluded.

    Annual records are sorted chronologically. The selected
    history must contain consecutive calendar years.

    Returns:
        (cagr, None) on success.
        (None, FLAG) when calculation is not possible.
    """

    if (
        values is None
        or reporting_periods is None
        or periods is None
        or periods <= 0
        or len(values) != len(reporting_periods)
    ):
        return None, "INSUFFICIENT"

    month_pattern = (
        r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"\s+(\d{4})$"
    )

    annual_records = []

    for value, label in zip(values, reporting_periods):
        if not isinstance(label, str):
            continue

        match = re.fullmatch(month_pattern, label.strip())

        # Excludes TTM, nine-month, fifteen-month,
        # and other non-standard reporting periods.
        if not match:
            continue

        year = int(match.group(2))
        annual_records.append((year, value))

    if len(annual_records) < periods + 1:
        return None, "INSUFFICIENT"

    # Sort annual observations by calendar year.
    annual_records.sort(key=lambda record: record[0])

    years = [record[0] for record in annual_records]

    # Do not silently select between duplicate annual records.
    if len(years) != len(set(years)):
        return None, "DUPLICATE_YEAR"

    # Select the latest requested annual history.
    selected_records = annual_records[-(periods + 1):]
    selected_years = [record[0] for record in selected_records]

    # Verify that every year is consecutive.
    expected_years = list(
        range(selected_years[0], selected_years[0] + periods + 1)
    )

    if selected_years != expected_years:
        return None, "YEAR_GAP"

    start_value = selected_records[0][1]
    end_value = selected_records[-1][1]

    return calculate_cagr(start_value, end_value, periods)


def calculate_revenue_cagr(values, periods: int) -> CAGRResult:
    """Calculate Revenue CAGR for a requested period."""
    return calculate_series_cagr(values, periods)


def calculate_pat_cagr(values, periods: int) -> CAGRResult:
    """Calculate PAT CAGR for a requested period."""
    return calculate_series_cagr(values, periods)


def calculate_eps_cagr(values, periods: int) -> CAGRResult:
    """Calculate EPS CAGR for a requested period."""
    return calculate_series_cagr(values, periods)
