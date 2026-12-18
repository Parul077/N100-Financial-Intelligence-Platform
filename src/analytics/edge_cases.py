
from typing import Optional


def classify_ratio_edge_case(
    company_id: str,
    metric: str,
    source_value: Optional[float],
    calculated_value: Optional[float],
) -> str:
    """Classify known ratio discrepancies without altering source data."""

    company = (company_id or "").strip().upper()
    metric = (metric or "").strip().upper()

    if source_value is None or calculated_value is None:
        return "Data source issue"

    if company in {"BEL", "HAL", "INDIGO"}:
        return "Potential source-scale inconsistency"

    if company == "PNB" and metric == "ROCE":
        return "Bank-sector methodology limitation"

    if company == "SBIN" and metric in {"ROCE", "ROE"}:
        return "Missing balance-sheet data"

    if company == "TCS" and metric == "ROE":
        return "Source versus calculation methodology difference"

    if company == "LT" and metric == "ROCE":
        return "Capital-employed methodology review"

    difference = abs(source_value - calculated_value)

    if difference > 5:
        return "Unexplained discrepancy - investigate"

    return "Within tolerance"
