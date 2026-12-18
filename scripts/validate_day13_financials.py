
import sqlite3
from pathlib import Path

import pandas as pd

from src.analytics.ratios import (
    calculate_ebit,
    calculate_return_on_capital_employed,
    calculate_return_on_equity,
    check_high_leverage_flag,
    compare_roce_to_sector_median,
)

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"
BENCHMARK_PATH = ROOT / "output" / "financials_roce_benchmark.csv"
OUTPUT_PATH = ROOT / "output" / "ratio_edge_cases.log"
SUMMARY_PATH = ROOT / "output" / "day13_validation_summary.csv"

TOLERANCE_PP = 5.0


def number(value):
    if pd.isna(value):
        return None
    return float(value)


def classify_anomaly(reason, source_value=None, calculated_value=None):
    if source_value is None or calculated_value is None:
        return "Data source issue"

    difference = abs(source_value - calculated_value)

    if difference > TOLERANCE_PP:
        return "Formula discrepancy"

    return "Version difference"


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    if not BENCHMARK_PATH.exists():
        raise FileNotFoundError(BENCHMARK_PATH)

    con = sqlite3.connect(DB_PATH)

    companies = pd.read_sql_query("""
        SELECT
            c.id AS company_id,
            c.company_name,
            c.roce_percentage AS source_roce_pct,
            c.roe_percentage AS source_roe_pct,
            s.broad_sector,
            s.sub_sector
        FROM companies c
        LEFT JOIN sectors s ON c.id = s.company_id
    """, con)

    pnl = pd.read_sql_query("""
        SELECT company_id, year, profit_before_tax, interest,
               net_profit
        FROM profitandloss
    """, con)

    bs = pd.read_sql_query("""
        SELECT company_id, year, equity_capital, reserves,
               borrowings
        FROM balancesheet
    """, con)

    ratios = pd.read_sql_query("""
        SELECT company_id, year, debt_to_equity
        FROM financial_ratios
    """, con)

    con.close()

    benchmark = pd.read_csv(BENCHMARK_PATH)

    for df in [pnl, bs, ratios, companies]:
        if "company_id" in df.columns:
            df["company_id"] = df["company_id"].astype(str).str.strip()

    pnl["year"] = pnl["year"].astype(str).str.strip()
    bs["year"] = bs["year"].astype(str).str.strip()
    ratios["year"] = ratios["year"].astype(str).str.strip()
    benchmark["year"] = benchmark["year"].astype(str).str.strip()

    company_map = companies.set_index("company_id").to_dict("index")
    bs_map = {
        (r.company_id, r.year): r
        for r in bs.itertuples(index=False)
    }
    benchmark_map = dict(
        zip(benchmark["year"], benchmark["median_roce_pct"])
    )

    # Latest annual P&L/BS period per company for company-level
    # source ROCE and ROE comparison.
    annual_pnl = pnl[
        pnl["year"].str.match(
            r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}$",
            na=False,
        )
    ].copy()

    annual_pnl["period_date"] = pd.to_datetime(
        annual_pnl["year"], format="%b %Y", errors="coerce"
    )
    annual_pnl = annual_pnl.dropna(subset=["period_date"])

    anomalies = []
    summary = []
    financials_count = 0
    financials_suppressed = 0
    nonfinancial_flags = 0
    benchmark_comparisons = 0

    # Validate ROCE and ROE against company-level source values.
    for company_id, group in annual_pnl.groupby("company_id"):
        group = group.sort_values("period_date")
        latest = group.iloc[-1]
        year = latest["year"]
        source = company_map.get(company_id, {})

        balance = bs_map.get((company_id, year))

        if balance is None:
            anomalies.append({
                "company_id": company_id,
                "year": year,
                "metric": "ROCE/ROE",
                "category": "Data source issue",
                "source_value": None,
                "calculated_value": None,
                "difference_pp": None,
                "details": "No matching annual balance-sheet record.",
            })
            continue

        ebit = calculate_ebit(
            number(latest["profit_before_tax"]),
            number(latest["interest"]),
        )

        calculated_roce = calculate_return_on_capital_employed(
            ebit,
            number(balance.equity_capital),
            number(balance.reserves),
            number(balance.borrowings),
        )

        calculated_roe = calculate_return_on_equity(
            number(latest["net_profit"]),
            number(balance.equity_capital),
            number(balance.reserves),
        )

        for metric, source_key, calculated in [
            ("ROCE", "source_roce_pct", calculated_roce),
            ("ROE", "source_roe_pct", calculated_roe),
        ]:
            source_value = number(source.get(source_key))

            if source_value is None or calculated is None:
                anomalies.append({
                    "company_id": company_id,
                    "year": year,
                    "metric": metric,
                    "category": "Data source issue",
                    "source_value": source_value,
                    "calculated_value": calculated,
                    "difference_pp": None,
                    "details": "Source or calculated value unavailable.",
                })
                continue

            difference = abs(source_value - calculated)

            if difference > TOLERANCE_PP:
                category = classify_anomaly(
                    "source comparison", source_value, calculated
                )
                anomalies.append({
                    "company_id": company_id,
                    "year": year,
                    "metric": metric,
                    "category": category,
                    "source_value": source_value,
                    "calculated_value": calculated,
                    "difference_pp": difference,
                    "details": (
                        "Difference exceeds 5 percentage points. "
                        "Requires source/formula review; source value "
                        "was not overwritten."
                    ),
                })

        # Same-year Financials-sector ROCE benchmark comparison.
        if (
            str(source.get("broad_sector", "")).strip().lower()
            == "financials"
        ):
            median = number(benchmark_map.get(year))
            comparison = compare_roce_to_sector_median(
                calculated_roce, median
            )
            benchmark_comparisons += 1

            summary.append({
                "company_id": company_id,
                "year": year,
                "metric": "ROCE vs Financials median",
                "calculated_value": calculated_roce,
                "sector_median": median,
                "comparison": comparison,
            })

    # Check Financials-sector D/E carve-out.
    for company in companies.itertuples(index=False):
        sector = company.broad_sector
        is_financials = (
            isinstance(sector, str)
            and sector.strip().lower() == "financials"
        )

        if is_financials:
            financials_count += 1

        company_ratios = ratios[
            ratios.company_id == company.company_id
        ]

        for row in company_ratios.itertuples(index=False):
            de = number(row.debt_to_equity)
            flag = check_high_leverage_flag(de, sector)

            if is_financials and not flag:
                financials_suppressed += 1

            if not is_financials and flag:
                nonfinancial_flags += 1

    OUTPUT_PATH.parent.mkdir(exist_ok=True)

    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        f.write("SPRINT 2 DAY 13 — RATIO EDGE CASE LOG\n")
        f.write("=" * 65 + "\n\n")
        f.write(f"Financials companies: {financials_count}\n")
        f.write(
            f"Financials D/E observations with warning suppressed: "
            f"{financials_suppressed}\n"
        )
        f.write(
            f"Non-Financials high-leverage observations flagged: "
            f"{nonfinancial_flags}\n"
        )
        f.write(
            f"Financials ROCE benchmark comparisons: "
            f"{benchmark_comparisons}\n"
        )
        f.write(f"Anomalies logged: {len(anomalies)}\n\n")

        for item in anomalies:
            f.write(
                f"{item['company_id']} | {item['year']} | "
                f"{item['metric']} | {item['category']} | "
                f"source={item['source_value']} | "
                f"calculated={item['calculated_value']} | "
                f"difference_pp={item['difference_pp']} | "
                f"{item['details']}\n"
            )

    pd.DataFrame(summary).to_csv(SUMMARY_PATH, index=False)

    print("DAY 13 VALIDATION COMPLETED")
    print("Financials companies:", financials_count)
    print("Financials D/E observations suppressed:", financials_suppressed)
    print("Non-Financials high-leverage observations flagged:", nonfinancial_flags)
    print("Financials ROCE benchmark comparisons:", benchmark_comparisons)
    print("Anomalies logged:", len(anomalies))
    print("Edge-case log:", OUTPUT_PATH)
    print("Benchmark summary:", SUMMARY_PATH)


if __name__ == "__main__":
    main()
