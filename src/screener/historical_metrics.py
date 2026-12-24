from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd


FCF_YEARS = list(range(2019, 2025))
CFO_PAT_YEARS = list(range(2020, 2025))


def _annual_values(
    frame: pd.DataFrame,
    metric: str,
) -> pd.DataFrame:
    """Keep annual March observations; exclude conflicting values."""
    data = frame[
        frame["year"].astype(str).str.match(
            r"^Mar \d{4}$", na=False
        )
    ].copy()

    data["calendar_year"] = (
        data["year"].str[-4:].astype(int)
    )

    rows = []

    for (company, year), group in data.groupby(
        ["company_id", "calendar_year"]
    ):
        values = pd.to_numeric(
            group[metric], errors="coerce"
        ).dropna().unique()

        # Exact duplicate values are acceptable.
        # Multiple distinct values are ambiguous.
        value = float(values[0]) if len(values) == 1 else np.nan

        rows.append({
            "company_id": company,
            "calendar_year": year,
            metric: value,
        })

    return pd.DataFrame(rows)


def _consecutive_window(
    frame: pd.DataFrame,
    company_id: str,
    years: list[int],
    metric: str,
) -> list[float] | None:
    selected = frame[
        (frame["company_id"] == company_id)
        & frame["calendar_year"].isin(years)
    ].sort_values("calendar_year")

    if selected["calendar_year"].tolist() != years:
        return None

    values = selected[metric].to_numpy(dtype=float)

    if len(values) != len(years) or not np.isfinite(values).all():
        return None

    return values.tolist()


def calculate_historical_metrics(
    db_path: str | Path,
) -> pd.DataFrame:
    """
    Calculate FCF CAGR, CFO/PAT quality and positive-FCF
    consistency for each company.

    This function is read-only and does not update SQLite.
    """
    db_path = Path(db_path)

    with sqlite3.connect(db_path) as connection:
        ratios = pd.read_sql_query(
            """
            SELECT company_id, year,
                   free_cash_flow_cr,
                   cash_from_operations_cr
            FROM financial_ratios
            """,
            connection,
        )

        pnl = pd.read_sql_query(
            """
            SELECT company_id, year, net_profit
            FROM profitandloss
            """,
            connection,
        )

    for frame in (ratios, pnl):
        frame["company_id"] = (
            frame["company_id"].astype(str).str.strip().str.upper()
        )
        frame["year"] = frame["year"].astype(str).str.strip()

    fcf = _annual_values(ratios, "free_cash_flow_cr")
    cfo = _annual_values(ratios, "cash_from_operations_cr")
    pat = _annual_values(pnl, "net_profit")

    # Join annual CFO and PAT only after independently
    # resolving duplicate/conflicting company-year records.
    cash = cfo.merge(
        pat,
        on=["company_id", "calendar_year"],
        how="outer",
        validate="one_to_one",
    )

    companies = sorted(
        set(ratios["company_id"])
        | set(pnl["company_id"])
    )

    rows = []

    for company in companies:
        fcf_values = _consecutive_window(
            fcf, company, FCF_YEARS, "free_cash_flow_cr"
        )

        fcf_cagr = np.nan
        positive_consistency = np.nan

        if fcf_values is not None:
            start, end = fcf_values[0], fcf_values[-1]

            if start > 0 and end > 0:
                fcf_cagr = (
                    ((end / start) ** (1 / 5)) - 1
                ) * 100

            positive_consistency = (
                sum(value > 0 for value in fcf_values)
                / len(fcf_values)
            ) * 100

        cash_values = _consecutive_window(
            cash, company, CFO_PAT_YEARS, "cash_from_operations_cr"
        )
        pat_values = _consecutive_window(
            cash, company, CFO_PAT_YEARS, "net_profit"
        )

        cfo_pat = np.nan

        if cash_values is not None and pat_values is not None:
            if all(value != 0 for value in pat_values):
                ratios_5yr = [
                    cfo_value / pat_value
                    for cfo_value, pat_value
                    in zip(cash_values, pat_values)
                ]
                if np.isfinite(ratios_5yr).all():
                    cfo_pat = float(np.mean(ratios_5yr))

        rows.append({
            "company_id": company,
            "fcf_cagr_5yr": fcf_cagr,
            "cfo_pat_quality_5yr": cfo_pat,
            "fcf_positive_consistency": positive_consistency,
        })

    result = pd.DataFrame(rows)

    return result.replace([np.inf, -np.inf], np.nan)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    result = calculate_historical_metrics(root / "db" / "nifty100.db")

    print("Historical metric coverage")
    print("Companies:", result["company_id"].nunique())

    for column in [
        "fcf_cagr_5yr",
        "cfo_pat_quality_5yr",
        "fcf_positive_consistency",
    ]:
        print(f"{column}: {result[column].notna().sum()}")

    print(result.head(10).to_string(index=False))
