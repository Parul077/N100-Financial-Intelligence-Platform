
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
    / "day6_stock_price_coverage.csv"
)

companies = pd.read_csv(SAMPLE_PATH)

connection = sqlite3.connect(DB_PATH)

results = []

for _, company in companies.iterrows():
    company_id = company["company_id"]

    query = """
    SELECT
        COUNT(*) AS total_records,
        COUNT(DISTINCT SUBSTR(date, 1, 4)) AS year_count,
        MIN(date) AS first_date,
        MAX(date) AS latest_date
    FROM stock_prices
    WHERE company_id = ?
    """

    coverage = pd.read_sql_query(
        query,
        connection,
        params=(company_id,)
    ).iloc[0]

    results.append({
        "company_id": company_id,
        "company_name": company["company_name"],
        "total_records": int(coverage["total_records"]),
        "year_count": int(coverage["year_count"]),
        "first_date": coverage["first_date"],
        "latest_date": coverage["latest_date"],
    })

connection.close()

coverage_df = pd.DataFrame(results)

print("\nDAY 6 – STOCK PRICE COVERAGE")
print("=" * 80)
print(coverage_df.to_string(index=False))

coverage_df.to_csv(OUTPUT_PATH, index=False)

print("\nReport saved to:", OUTPUT_PATH)
