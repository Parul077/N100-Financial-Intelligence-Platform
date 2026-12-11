
import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "nifty100.db"

SAMPLE_PATH = (
    Path(__file__).resolve().parent.parent
    / "reports"
    / "day6_review_companies.csv"
)

OUTPUT_PATH = (
    Path(__file__).resolve().parent.parent
    / "reports"
    / "day6_year_coverage.csv"
)

# Load the five companies selected in Step 1
companies = pd.read_csv(SAMPLE_PATH)

connection = sqlite3.connect(DB_PATH)

datasets = [
    "profitandloss",
    "balancesheet",
    "cashflow",
    "financial_ratios",
    "market_cap",
    "documents",
]

results = []

for _, company in companies.iterrows():
    company_id = company["company_id"]
    company_name = company["company_name"]

    for table in datasets:
        query = f"""
        SELECT
            COUNT(DISTINCT CASE
                WHEN UPPER(TRIM(year)) != 'TTM' THEN year
            END) AS year_count,

            MIN(CASE
                WHEN UPPER(TRIM(year)) != 'TTM' THEN year
            END) AS first_year,

            MAX(CASE
                 WHEN UPPER(TRIM(year)) != 'TTM' THEN year
            END) AS latest_year
        FROM {table}
        WHERE company_id = ?
        """

        coverage = pd.read_sql_query(
            query,
            connection,
            params=(company_id,)
        ).iloc[0]

        results.append({
            "company_id": company_id,
            "company_name": company_name,
            "dataset": table,
            "year_count": int(coverage["year_count"]),
            "first_year": coverage["first_year"],
            "latest_year": coverage["latest_year"],
        })

connection.close()

coverage_df = pd.DataFrame(results)

coverage_df["coverage_status"] = coverage_df[
    "year_count"
].apply(
    lambda count: "BELOW 5 YEARS" if count < 5 else "5+ YEARS"
)

print("\nDAY 6 – YEAR COVERAGE REVIEW")
print("=" * 90)

print(coverage_df.to_string(index=False))

coverage_df.to_csv(OUTPUT_PATH, index=False)

print("\nYear coverage report saved to:", OUTPUT_PATH)
