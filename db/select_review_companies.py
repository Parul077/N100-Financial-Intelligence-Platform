
import sqlite3
import pandas as pd

from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "nifty100.db"

connection = sqlite3.connect(DB_PATH)

query = """
SELECT
    id AS company_id,
    company_name
FROM companies
ORDER BY RANDOM()
LIMIT 5
"""

companies = pd.read_sql_query(query, connection)

print("\nDAY 6 – RANDOM COMPANY SAMPLE")
print("=" * 60)

print(companies.to_string(index=False))

output_path = (
    Path(__file__).resolve().parent.parent
    / "reports"
    / "day6_review_companies.csv"
)

companies.to_csv(output_path, index=False)

print("\nSelected companies saved to:", output_path)

connection.close()
