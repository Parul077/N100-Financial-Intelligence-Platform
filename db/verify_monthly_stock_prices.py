
import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "nifty100.db"

SAMPLE_PATH = (
    Path(__file__).resolve().parent.parent
    / "reports"
    / "day6_review_companies.csv"
)

connection = sqlite3.connect(DB_PATH)
companies = pd.read_csv(SAMPLE_PATH)

results = []

for _, company in companies.iterrows():
    query = """
    SELECT
        COUNT(*) AS total_records,
        COUNT(DISTINCT date) AS distinct_dates,
        COUNT(DISTINCT SUBSTR(date, 1, 7)) AS distinct_months
    FROM stock_prices
    WHERE company_id = ?
    """

    data = pd.read_sql_query(
        query,
        connection,
        params=(company["company_id"],)
    ).iloc[0]

    results.append({
        "company_id": company["company_id"],
        "company_name": company["company_name"],
        "total_records": int(data["total_records"]),
        "distinct_dates": int(data["distinct_dates"]),
        "distinct_months": int(data["distinct_months"]),
        "validation": (
            "PASS"
            if data["total_records"] == 60
            and data["distinct_dates"] == 60
            and data["distinct_months"] == 60
            else "CHECK REQUIRED"
        )
    })

connection.close()

result_df = pd.DataFrame(results)

print("\nDAY 6 – MONTHLY STOCK PRICE VALIDATION")
print("=" * 90)
print(result_df.to_string(index=False))

output_path = (
    Path(__file__).resolve().parent.parent
    / "reports"
    / "day6_monthly_stock_validation.csv"
)

result_df.to_csv(output_path, index=False)

print("\nReport saved to:", output_path)
