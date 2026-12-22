
"""Six predefined financial screeners for the Nifty 100 universe."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from src.screener.engine import load_screener_data


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = PROJECT_ROOT / "db" / "nifty100.db"


import yaml

PRESET_CONFIG_PATH = PROJECT_ROOT / "config" / "preset_config.yaml"


def load_preset_definitions(
    config_path: str | Path = PRESET_CONFIG_PATH,
) -> dict:
    """Load analyst-editable preset definitions from YAML."""

    path = Path(config_path)

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file) or {}

    presets = config.get("presets")

    if not isinstance(presets, dict) or len(presets) != 6:
        raise ValueError(
            "Preset configuration must define exactly six presets."
        )

    return presets


PRESET_DEFINITIONS = load_preset_definitions()

def get_preset_filters() -> dict:
    """Return a copy of all six preset definitions."""
    return {
        name: filters.copy()
        for name, filters in PRESET_DEFINITIONS.items()
    }


def _year_number(value) -> int | None:
    """Extract calendar year from labels such as Mar 2024."""
    if pd.isna(value):
        return None

    value = str(value).strip()

    if value.upper() == "TTM":
        return None

    try:
        return int(value[-4:])
    except (ValueError, TypeError):
        return None


def calculate_revenue_cagr_3yr(
    db_path: str | Path | None = None,
) -> pd.DataFrame:
    """
    Calculate three-year revenue CAGR from annual March sales.

    Uses the latest available annual March observation and the
    corresponding observation three years earlier.
    """
    database = Path(db_path) if db_path else DEFAULT_DB

    if not database.is_absolute():
        database = PROJECT_ROOT / database

    with sqlite3.connect(database) as connection:
        pnl = pd.read_sql_query(
            """
            SELECT company_id, year, sales
            FROM profitandloss
            """,
            connection,
        )

    pnl["company_id"] = (
        pnl["company_id"].astype(str).str.strip().str.upper()
    )

    pnl["calendar_year"] = pnl["year"].map(_year_number)

    # Annual March records only. Exclude TTM and December observations.
    pnl = pnl[
        pnl["year"].astype(str).str.match(r"^Mar \d{4}$", na=False)
    ].copy()

    pnl["calendar_year"] = pnl["calendar_year"].astype(int)

    pnl["sales"] = pd.to_numeric(
        pnl["sales"], errors="coerce"
    )

    pnl = pnl.dropna(subset=["sales"])

    # Exact duplicates are safe to remove. Conflicting company-year
    # values must not be arbitrarily selected.
    pnl = pnl.drop_duplicates()

    conflicts = pnl.duplicated(
        ["company_id", "calendar_year"], keep=False
    )

    if conflicts.any():
        raise ValueError(
            "Conflicting annual P&L sales records detected. "
            "Resolve these records before calculating Revenue CAGR 3yr."
        )

    output = []

    for company_id, group in pnl.groupby("company_id"):
        sales_by_year = group.set_index("calendar_year")["sales"]

        if sales_by_year.empty:
            continue

        latest_year = int(sales_by_year.index.max())
        starting_year = latest_year - 3

        if (
            starting_year not in sales_by_year.index
            or latest_year not in sales_by_year.index
        ):
            continue

        start_sales = float(sales_by_year.loc[starting_year])
        end_sales = float(sales_by_year.loc[latest_year])

        if (
            not np.isfinite(start_sales)
            or not np.isfinite(end_sales)
            or start_sales <= 0
            or end_sales < 0
        ):
            continue

        cagr = (
            (end_sales / start_sales) ** (1 / 3) - 1
        ) * 100

        output.append({
            "company_id": company_id,
            "revenue_cagr_3yr": cagr,
            "revenue_cagr_3yr_start_year": starting_year,
            "revenue_cagr_3yr_end_year": latest_year,
        })

    return pd.DataFrame(output)


def calculate_debt_trend(
    db_path: str | Path | None = None,
) -> pd.DataFrame:
    """
    Determine whether D/E declined across consecutive annual periods.

    Uses the latest two consecutive March observations per company.
    """
    database = Path(db_path) if db_path else DEFAULT_DB

    if not database.is_absolute():
        database = PROJECT_ROOT / database

    with sqlite3.connect(database) as connection:
        ratios = pd.read_sql_query(
            """
            SELECT company_id, year, debt_to_equity
            FROM financial_ratios
            """,
            connection,
        )

    ratios["company_id"] = (
        ratios["company_id"].astype(str).str.strip().str.upper()
    )

    ratios = ratios[
        ratios["year"].astype(str).str.match(
            r"^Mar \d{4}$", na=False
        )
    ].copy()

    ratios["calendar_year"] = ratios["year"].map(_year_number)
    ratios["debt_to_equity"] = pd.to_numeric(
        ratios["debt_to_equity"], errors="coerce"
    )

    ratios = ratios.dropna(
        subset=["calendar_year", "debt_to_equity"]
    )

    ratios["calendar_year"] = ratios["calendar_year"].astype(int)

    # Remove exact source duplicates only.
    ratios = ratios.drop_duplicates()

    conflicts = ratios.duplicated(
        ["company_id", "calendar_year"], keep=False
    )

    if conflicts.any():
        raise ValueError(
            "Conflicting annual D/E records detected. "
            "Cannot establish debt trend safely."
        )

    output = []

    for company_id, group in ratios.groupby("company_id"):
        group = group.sort_values("calendar_year")

        if len(group) < 2:
            continue

        previous = group.iloc[-2]
        latest = group.iloc[-1]

        consecutive = (
            latest["calendar_year"] - previous["calendar_year"] == 1
        )

        declining = (
            consecutive
            and latest["debt_to_equity"] < previous["debt_to_equity"]
        )

        output.append({
            "company_id": company_id,
            "debt_to_equity_previous": previous["debt_to_equity"],
            "debt_to_equity_latest": latest["debt_to_equity"],
            "debt_to_equity_declining": bool(declining),
            "debt_trend_period": (
                f"{int(previous['calendar_year'])}-"
                f"{int(latest['calendar_year'])}"
            ),
        })

    return pd.DataFrame(output)


def _strict_filter(
    data: pd.DataFrame,
    column: str,
    threshold: float,
    operator: str,
) -> pd.DataFrame:
    """Apply strict numeric comparisons."""
    values = pd.to_numeric(data[column], errors="coerce")

    if operator == "gt":
        mask = values.gt(threshold)
    elif operator == "lt":
        mask = values.lt(threshold)
    elif operator == "eq":
        mask = values.eq(threshold)
    else:
        raise ValueError(f"Unsupported operator: {operator}")

    return data.loc[mask].copy()


def run_preset(
    preset_name: str,
    db_path: str | Path | None = None,
) -> pd.DataFrame:
    """Run one of the six predefined financial screeners."""
    if preset_name not in PRESET_DEFINITIONS:
        raise ValueError(f"Unknown preset: {preset_name}")

    data = load_screener_data(db_path=db_path)
    filters = PRESET_DEFINITIONS[preset_name]

    # Basic financial filters.
    mapping = {
        "roe_min": ("return_on_equity_pct", "gt"),
        "fcf_min": ("free_cash_flow_cr", "gt"),
        "revenue_cagr_5yr_min": ("revenue_cagr_5yr", "gt"),
        "pat_cagr_5yr_min": ("pat_cagr_5yr", "gt"),
        "pe_max": ("pe_ratio", "lt"),
        "pb_max": ("pb_ratio", "lt"),
        "dividend_yield_min": ("dividend_yield_pct", "gt"),
        "dividend_payout_max": ("dividend_payout_ratio_pct", "lt"),
        "sales_min": ("sales", "gt"),
    }

    for filter_name, (column, operator) in mapping.items():
        if filter_name in filters:
            data = _strict_filter(
                data,
                column,
                filters[filter_name],
                operator,
            )

    # Apply strict D/E maximum for each preset.
    # Unlike the generic Day 15 screener, Day 16 preset
    # definitions do not provide a Financials-sector exemption.
    if "debt_to_equity_max" in filters:
        data = _strict_filter(
            data,
            "debt_to_equity",
            filters["debt_to_equity_max"],
            "lt",
        )

    # Debt-Free Blue Chip: exact zero D/E.
    if "debt_to_equity_equal" in filters:
        data = _strict_filter(
            data,
            "debt_to_equity",
            filters["debt_to_equity_equal"],
            "eq",
        )

    # Revenue CAGR 3yr.
    if "revenue_cagr_3yr_min" in filters:
        cagr = calculate_revenue_cagr_3yr(db_path)

        data = data.merge(
            cagr,
            on="company_id",
            how="inner",
            validate="one_to_one",
        )

        data = _strict_filter(
            data,
            "revenue_cagr_3yr",
            filters["revenue_cagr_3yr_min"],
            "gt",
        )

    # Year-over-year declining D/E.
    if filters.get("debt_to_equity_declining"):
        trend = calculate_debt_trend(db_path)

        data = data.merge(
            trend,
            on="company_id",
            how="inner",
            validate="one_to_one",
        )

        data = data[
            data["debt_to_equity_declining"]
        ].copy()

    return data.sort_values(
        "composite_quality_score",
        ascending=False,
        na_position="last",
    ).reset_index(drop=True)


def run_all_presets(
    db_path: str | Path | None = None,
) -> dict[str, pd.DataFrame]:
    """Execute all six preset screeners."""
    return {
        name: run_preset(name, db_path=db_path)
        for name in PRESET_DEFINITIONS
    }
