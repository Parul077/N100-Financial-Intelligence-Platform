
"""Financial screener filter engine."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "screener_config.yaml"


def _period_key(value: Any) -> tuple[int, int]:
    """Convert reporting labels such as 'Sep 2024' or '2024' to sortable keys."""
    if pd.isna(value):
        return (0, 0)

    value = str(value).strip()

    if value.isdigit():
        return (int(value), 12)

    try:
        parsed = pd.to_datetime(value, format="%b %Y")
        return (parsed.year, parsed.month)
    except (ValueError, TypeError):
        return (0, 0)


def _year_key(value: Any) -> int | None:
    year, _ = _period_key(value)
    return year if year else None


def load_config(config_path: str | Path | None = None) -> dict:
    """Load the analyst-editable YAML configuration."""
    path = Path(config_path) if config_path else DEFAULT_CONFIG

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    if not path.exists():
        raise FileNotFoundError(f"Screener configuration not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Screener configuration must contain a YAML mapping.")

    return config


def _deduplicate_exact(
    frame: pd.DataFrame,
    table_name: str,
) -> pd.DataFrame:
    """Remove exact source duplicates without aggregating conflicting records."""
    if frame.empty:
        return frame

    deduplicated = frame.drop_duplicates()

    if deduplicated.duplicated(["company_id", "year"]).any():
        raise ValueError(
            f"{table_name} contains conflicting company-year records. "
            "Resolve the source ambiguity before joining."
        )

    return deduplicated


def _latest_per_company(frame: pd.DataFrame) -> pd.DataFrame:
    """Return one latest reporting period per company."""
    frame = frame.copy()
    frame["_period_sort"] = frame["year"].map(_period_key)
    frame = frame.sort_values(
        ["company_id", "_period_sort"],
        ascending=[True, False],
        kind="stable",
    )
    frame = frame.drop_duplicates("company_id", keep="first")
    return frame.drop(columns=["_period_sort"])


def load_screener_data(
    db_path: str | Path | None = None,
    as_of_year: int | None = None,
    config_path: str | Path | None = None,
) -> pd.DataFrame:
    """
    Load one latest usable record per company.

    as_of_year optionally restricts the data to a historical year.
    """
    config = load_config(config_path)
    database_path = Path(
        db_path or config["database"]["path"]
    )

    if not database_path.is_absolute():
        database_path = PROJECT_ROOT / database_path

    if not database_path.exists():
        raise FileNotFoundError(f"Database not found: {database_path}")

    with sqlite3.connect(database_path) as connection:
        ratios = pd.read_sql_query(
            "SELECT * FROM financial_ratios", connection
        )
        pnl = pd.read_sql_query(
            """
            SELECT company_id, year, sales, net_profit,
                   dividend_payout, eps
            FROM profitandloss
            """,
            connection,
        )
        market = pd.read_sql_query(
            """
            SELECT company_id, year, market_cap_crore,
                   pe_ratio, pb_ratio, dividend_yield_pct
            FROM market_cap
            """,
            connection,
        )
        sectors = pd.read_sql_query(
            """
            SELECT company_id, broad_sector, sub_sector
            FROM sectors
            """,
            connection,
        )
        companies = pd.read_sql_query(
            """
            SELECT id AS company_id, company_name, roce_percentage
            FROM companies
            """,
            connection,
        )
        balance = pd.read_sql_query(
            """
            SELECT company_id, year, borrowings
            FROM balancesheet
            """,
            connection,
        )

    if ratios.empty:
        raise ValueError("financial_ratios contains no records.")

    for name, frame in (
        ("financial_ratios", ratios),
        ("profitandloss", pnl),
        ("market_cap", market),
        ("balancesheet", balance),
    ):
        if not frame.empty:
            frame["company_id"] = (
                frame["company_id"].astype(str).str.strip().str.upper()
            )
            frame["year"] = frame["year"].astype(str).str.strip()

    # Exclude TTM records before selecting annual reporting periods.
    ratios = ratios[
        ratios["year"].str.upper() != "TTM"
        ].copy()

    pnl = pnl[
        pnl["year"].str.upper() != "TTM"
        ].copy()

    if as_of_year is not None:
        ratios = ratios[
            ratios["year"].map(_year_key) == as_of_year
            ]
        pnl = pnl[
            pnl["year"].map(_year_key) == as_of_year
            ]
        market = market[
            market["year"].map(_year_key) == as_of_year
            ]
        balance = balance[
            balance["year"].map(_year_key) == as_of_year
            ]

    # Select the latest ratio record FIRST.
    # Historical duplicates must not block latest-period screening.
    ratios = _latest_per_company(ratios)

    # Validate duplicates only after restricting P&L to
    # the company-periods selected by the ratio engine.
    selected_periods = ratios[["company_id", "year"]].drop_duplicates()

    pnl = pnl.merge(
        selected_periods,
        on=["company_id", "year"],
        how="inner",
        validate="many_to_one",
    )

    pnl = _deduplicate_exact(pnl, "profitandloss")

    market["_calendar_year"] = market["year"].map(_year_key)
    balance["_calendar_year"] = balance["year"].map(_year_key)

    if as_of_year is not None:
        ratios = ratios[
            ratios["year"].map(_year_key) == as_of_year
        ]
        pnl = pnl[pnl["year"].map(_year_key) == as_of_year]
        market = market[
            market["year"].map(_year_key) == as_of_year
        ]
        balance = balance[
            balance["year"].map(_year_key) == as_of_year
        ]

    # Keep only the latest ratio record for each company.
    ratios = _latest_per_company(ratios)

    # Join P&L by company and exact reporting period.
    pnl = pnl.rename(columns={"year": "pnl_year"})
    result = ratios.merge(
        pnl,
        left_on=["company_id", "year"],
        right_on=["company_id", "pnl_year"],
        how="left",
        validate="one_to_one",
    ).drop(columns=["pnl_year"])

    # Market-cap records use calendar-year labels.
    market["_calendar_year"] = market["year"].map(_year_key)
    result["_calendar_year"] = result["year"].map(_year_key)

    result = result.merge(
        market.drop(columns=["year"]),
        on=["company_id", "_calendar_year"],
        how="left",
        validate="one_to_one",
    )

    # Join balance sheet using the exact reporting period.
    # March and September records are distinct observations.
    result = result.merge(
        balance,
        on=["company_id", "year"],
        how="left",
        validate="one_to_one",
    )

    result = result.drop(columns=["_calendar_year"], errors="ignore")

    result = result.merge(
        sectors.drop_duplicates("company_id"),
        on="company_id",
        how="left",
        validate="many_to_one",
    )

    result = result.merge(
        companies.drop_duplicates("company_id"),
        on="company_id",
        how="left",
        validate="many_to_one",
    )

    # Add historical cash-quality metrics before composite scoring.
    from src.screener.historical_metrics import (
        calculate_historical_metrics,
    )

    historical_metrics = calculate_historical_metrics(database_path)

    result = result.merge(
        historical_metrics,
        on="company_id",
        how="left",
        validate="one_to_one",
    )

    result["interest_coverage_label"] = None

    debt_free = (
        result["interest_coverage"].isna()
        & result["borrowings"].eq(0)
    )
    result.loc[debt_free, "interest_coverage_label"] = "Debt Free"

    # Calculate composite quality scores on the complete
    # company universe before any preset filters are applied.
    from src.screener.scoring import (
        calculate_composite_quality_score,
    )

    result = calculate_composite_quality_score(result)

    return result


def apply_filters(
    data: pd.DataFrame,
    filters: dict[str, float],
    config_path: str | Path | None = None,
) -> pd.DataFrame:
    """Apply configured threshold filters using AND logic."""
    config = load_config(config_path)
    definitions = config.get("filters", {})

    if not isinstance(filters, dict):
        raise TypeError("filters must be a dictionary.")

    unknown = set(filters) - set(definitions)
    if unknown:
        raise ValueError(f"Unsupported screener filters: {sorted(unknown)}")

    result = data.copy()

    for filter_name, threshold in filters.items():
        definition = definitions[filter_name]
        column = definition["column"]
        operator = definition["operator"]

        if column not in result.columns:
            raise KeyError(
                f"Required column '{column}' for '{filter_name}' "
                "is missing from the input DataFrame."
            )

        try:
            threshold = float(threshold)
        except (TypeError, ValueError):
            raise ValueError(
                f"Threshold for '{filter_name}' must be numeric."
            )

        if operator == "min":
            passed = pd.to_numeric(
                result[column], errors="coerce"
            ).ge(threshold)

        elif operator == "max":
            values = pd.to_numeric(
                result[column], errors="coerce"
            )
            passed = values.le(threshold)

            # Financials companies are exempt from D/E screening.
            skip_sector = definition.get("skip_sector")
            if skip_sector:
                financials = (
                    result["broad_sector"]
                    .fillna("")
                    .str.strip()
                    .str.casefold()
                    == str(skip_sector).casefold()
                )
                passed = passed | financials

        else:
            raise ValueError(
                f"Unsupported operator '{operator}' in YAML."
            )

        # Debt Free is a valid pass for any minimum ICR threshold.
        if definition.get("debt_free_passes"):
            debt_free = (
                result["interest_coverage_label"]
                .fillna("")
                .str.casefold()
                == "debt free"
            )
            passed = passed | debt_free

        result = result.loc[passed].copy()

    sorting = config.get("sorting", {})
    sort_column = sorting.get(
        "column", "composite_quality_score"
    )

    if sort_column in result.columns:
        result = result.sort_values(
            sort_column,
            ascending=sorting.get("ascending", False),
            na_position=sorting.get("na_position", "last"),
            kind="stable",
        )

    return result.reset_index(drop=True)


def run_screener(
    filters: dict[str, float],
    db_path: str | Path | None = None,
    as_of_year: int | None = None,
    config_path: str | Path | None = None,
) -> pd.DataFrame:
    """Load the data and execute the requested screener."""
    data = load_screener_data(
        db_path=db_path,
        as_of_year=as_of_year,
        config_path=config_path,
    )
    return apply_filters(
        data,
        filters,
        config_path=config_path,
    )
