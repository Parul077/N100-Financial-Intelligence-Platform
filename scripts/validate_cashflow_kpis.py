
from pathlib import Path

import pandas as pd

from src.analytics.cashflow_kpis import (
    calculate_free_cash_flow,
    calculate_cfo_quality_score,
    classify_cfo_quality,
    calculate_capex_intensity,
    classify_capex_intensity,
    calculate_fcf_conversion_rate,
    classify_capital_allocation,
)

from src.analytics.cashflow_kpis import (
    get_capital_allocation_status,
)

DATA_DIR = Path("data/processed")
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def normalize_period(value):
    """Normalize standard annual reporting periods."""
    period = pd.to_datetime(value, format="%b %Y", errors="coerce")

    if pd.isna(period):
        period = pd.to_datetime(value, format="%b-%y", errors="coerce")

    if pd.isna(period):
        return None

    return period.strftime("%Y-%m")


def main():
    cf = pd.read_csv(DATA_DIR / "cashflow.csv")
    pl = pd.read_csv(DATA_DIR / "profitandloss.csv")

    # Remove exact duplicate financial observations for analysis.
    financial_columns = [
        "company_id",
        "year",
        "operating_activity",
        "investing_activity",
        "financing_activity",
        "net_cash_flow",
    ]

    cf = cf.drop_duplicates(
        subset=financial_columns,
        keep="first"
    ).copy()

    # Exclude all ambiguous ABB company-year observations.
    abb_periods = cf.loc[
        cf["company_id"] == "ABB", "year"
    ].value_counts()

    ambiguous_abb_periods = abb_periods[abb_periods > 1].index

    cf = cf[
        ~(
            (cf["company_id"] == "ABB") &
            (cf["year"].isin(ambiguous_abb_periods))
        )
    ].copy()

    cf["period_key"] = cf["year"].apply(normalize_period)
    pl["period_key"] = pl["year"].apply(normalize_period)

    # Keep only recognized standard reporting periods.
    cf = cf.dropna(subset=["period_key"]).copy()
    pl = pl.dropna(subset=["period_key"]).copy()

    # Remove exact duplicate observations after period normalization.
    # This handles TCS Mar-13 versus Mar 2013.
    cf = cf.drop_duplicates(
        subset=[
            "company_id",
            "period_key",
            "operating_activity",
            "investing_activity",
            "financing_activity",
            "net_cash_flow",
        ],
        keep="first",
    ).copy()

    # Ensure one observation per company and normalized period.
    if cf.duplicated(["company_id", "period_key"]).any():
        raise ValueError(
            "Conflicting cash-flow records remain after exact deduplication."
        )

    # Defensive P&L uniqueness check.
    if pl.duplicated(["company_id", "period_key"]).any():
        raise ValueError("P&L contains duplicate normalized company-period keys.")

    merged = cf.merge(
        pl[
            [
                "company_id",
                "period_key",
                "sales",
                "operating_profit",
                "net_profit",
            ]
        ],
        on=["company_id", "period_key"],
        how="left",
        validate="many_to_one",
    )

    merged["period_date"] = pd.to_datetime(
        merged["period_key"] + "-01"
    )

    merged = merged.sort_values(
        ["company_id", "period_date"]
    )

    merged["free_cash_flow"] = merged.apply(
        lambda r: calculate_free_cash_flow(
            r["operating_activity"],
            r["investing_activity"],
        ),
        axis=1,
    )

    merged["capex_intensity_pct"] = merged.apply(
        lambda r: calculate_capex_intensity(
            r["investing_activity"],
            r["sales"],
        ),
        axis=1,
    )

    merged["capex_category"] = merged[
        "capex_intensity_pct"
    ].apply(classify_capex_intensity)

    merged["fcf_conversion_pct"] = merged.apply(
        lambda r: calculate_fcf_conversion_rate(
            r["free_cash_flow"],
            r["operating_profit"],
        ),
        axis=1,
    )

    # Five consecutive calendar-year observations are required.
    merged["cfo_quality_score"] = None

    for company_id, group in merged.groupby("company_id"):
        group = group.sort_values("period_date").reset_index()

        for position in range(len(group)):
            current = group.loc[position]
            current_year = current["period_date"].year

            window = group[
                group["period_date"].dt.year.between(
                    current_year - 4,
                    current_year
                )
            ]

            years = window["period_date"].dt.year.tolist()

            if years != list(range(current_year - 4, current_year + 1)):
                continue

            score = calculate_cfo_quality_score(
                window["operating_activity"].tolist(),
                window["net_profit"].tolist(),
            )

            merged.loc[
                current["index"], "cfo_quality_score"
            ] = score

    merged["cfo_quality_label"] = merged[
        "cfo_quality_score"
    ].apply(classify_cfo_quality)

    merged["capital_allocation"] = merged.apply(
        lambda r: classify_capital_allocation(
            r["operating_activity"],
            r["investing_activity"],
            r["financing_activity"],
            r["cfo_quality_score"],
        ),
        axis=1,
    )
    merged["capital_allocation_status"] = merged.apply(
        lambda r: get_capital_allocation_status(
            r["operating_activity"],
            r["investing_activity"],
            r["financing_activity"],
            r["cfo_quality_score"],
        ),
        axis=1,
    )

    # Required capital allocation output.
    merged["cfo_sign"] = merged["operating_activity"].apply(
        lambda v: None if pd.isna(v) else (1 if v > 0 else -1 if v < 0 else 0)
    )
    merged["cfi_sign"] = merged["investing_activity"].apply(
        lambda v: None if pd.isna(v) else (1 if v > 0 else -1 if v < 0 else 0)
    )
    merged["cff_sign"] = merged["financing_activity"].apply(
        lambda v: None if pd.isna(v) else (1 if v > 0 else -1 if v < 0 else 0)
    )

    allocation = merged[
        [
            "company_id",
            "year",
            "cfo_sign",
            "cfi_sign",
            "cff_sign",
            "capital_allocation",
        ]
    ].rename(
        columns={"capital_allocation": "pattern_label"}
    )

    allocation.to_csv(
        OUTPUT_DIR / "capital_allocation.csv",
        index=False,
    )

    merged.to_csv(
        OUTPUT_DIR / "cashflow_kpi_validation.csv",
        index=False,
    )

    print("=" * 60)
    print("CASH FLOW KPI REAL-DATA VALIDATION")
    print("=" * 60)

    print("Analytical cash-flow records:", len(cf))
    print("Matched P&L records:", merged["sales"].notna().sum())
    print("Missing P&L matches:", merged["sales"].isna().sum())

    for column in [
        "free_cash_flow",
        "capex_intensity_pct",
        "fcf_conversion_pct",
        "cfo_quality_score",
    ]:
        print(f"\n{column}")
        print("Available:", merged[column].notna().sum())
        print("Missing:", merged[column].isna().sum())

    print("\nCAPITAL ALLOCATION LABEL COUNTS")
    print(merged["capital_allocation"].value_counts(dropna=False))

    print("\nCAPITAL ALLOCATION STATUS")
    print(
        merged["capital_allocation_status"]
        .value_counts(dropna=False)
    )

    print("\nOUTPUT FILES")
    print("output/capital_allocation.csv")
    print("output/cashflow_kpi_validation.csv")


if __name__ == "__main__":
    main()
