
import math
from collections.abc import Sequence
from typing import Optional


def _valid_number(value) -> bool:
    """Return True for finite numeric values."""
    if value is None:
        return False

    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def calculate_free_cash_flow(
    operating_activity: Optional[float],
    investing_activity: Optional[float],
) -> Optional[float]:
    """Calculate FCF as CFO + CFI."""
    if not (
        _valid_number(operating_activity)
        and _valid_number(investing_activity)
    ):
        return None

    return float(operating_activity) + float(investing_activity)


def classify_cfo_quality(score: Optional[float]) -> Optional[str]:
    """Classify CFO/PAT quality score."""
    if not _valid_number(score):
        return None

    if score > 1.0:
        return "High Quality"
    if score >= 0.5:
        return "Moderate"
    return "Accrual Risk"


def calculate_cfo_quality_score(
    cfo_values: Sequence[float],
    pat_values: Sequence[float],
) -> Optional[float]:
    """
    Calculate the average CFO/PAT ratio across five valid
    consecutive annual observations.

    Inputs must be supplied in chronological order.
    Zero PAT observations are invalid.
    """
    if len(cfo_values) != len(pat_values):
        return None

    if len(cfo_values) < 5:
        return None

    cfo_pat_ratios = []

    for cfo, pat in zip(cfo_values[-5:], pat_values[-5:]):
        if not (_valid_number(cfo) and _valid_number(pat)):
            return None

        if float(pat) == 0:
            return None

        cfo_pat_ratios.append(float(cfo) / float(pat))

    return sum(cfo_pat_ratios) / 5


def classify_capex_intensity(
    intensity: Optional[float],
) -> Optional[str]:
    """Classify capital expenditure intensity."""
    if not _valid_number(intensity):
        return None

    if intensity < 3:
        return "Asset Light"
    if intensity <= 8:
        return "Moderate"
    return "Capital Intensive"


def calculate_capex_intensity(
    investing_activity: Optional[float],
    sales: Optional[float],
) -> Optional[float]:
    """Calculate absolute CFI as a percentage of sales."""
    if not (
        _valid_number(investing_activity)
        and _valid_number(sales)
    ):
        return None

    if float(sales) == 0:
        return None

    return abs(float(investing_activity)) / float(sales) * 100


def calculate_fcf_conversion_rate(
    free_cash_flow: Optional[float],
    operating_profit: Optional[float],
) -> Optional[float]:
    """Calculate FCF as a percentage of operating profit."""
    if not (
        _valid_number(free_cash_flow)
        and _valid_number(operating_profit)
    ):
        return None

    if float(operating_profit) == 0:
        return None

    return float(free_cash_flow) / float(operating_profit) * 100


def get_cash_flow_sign(value: Optional[float]) -> Optional[int]:
    """Return 1 for positive, -1 for negative, and 0 for zero."""
    if not _valid_number(value):
        return None

    value = float(value)

    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


def classify_capital_allocation(
    cfo: Optional[float],
    cfi: Optional[float],
    cff: Optional[float],
    cfo_quality_score: Optional[float] = None,
) -> Optional[str]:
    """
    Classify capital allocation using CFO, CFI, and CFF signs.

    For (+, -, -), a valid five-year CFO quality score
    above 1.0 identifies Shareholder Returns.
    """
    signs = (
        get_cash_flow_sign(cfo),
        get_cash_flow_sign(cfi),
        get_cash_flow_sign(cff),
    )

    if any(sign is None for sign in signs):
        return None

    patterns = {
        (1, 1, -1): "Liquidating Assets",
        (-1, 1, 1): "Distress Signal",
        (-1, -1, 1): "Growth Funded by Debt",
        (1, 1, 1): "Cash Accumulator",
        (-1, -1, -1): "Pre-Revenue",
        (1, -1, 1): "Mixed",
    }

    if signs == (1, -1, -1):
        if not _valid_number(cfo_quality_score):
            return None

        if float(cfo_quality_score) > 1.0:
            return "Shareholder Returns"

        return "Reinvestor"

    return patterns.get(signs)



def get_capital_allocation_status(
    cfo,
    cfi,
    cff,
    cfo_quality_score=None,
):
    """Explain why a capital-allocation pattern is unclassified."""

    signs = (
        get_cash_flow_sign(cfo),
        get_cash_flow_sign(cfi),
        get_cash_flow_sign(cff),
    )

    if any(sign is None for sign in signs):
        return "MISSING_CASH_FLOW_DATA"

    if 0 in signs:
        return "ZERO_SIGN_PATTERN_NOT_DEFINED"

    if signs == (1, -1, -1):
        if not _valid_number(cfo_quality_score):
            return "INSUFFICIENT_CFO_QUALITY_HISTORY"

    return "CLASSIFIED"
