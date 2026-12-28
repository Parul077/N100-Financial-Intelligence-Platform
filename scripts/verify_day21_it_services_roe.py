import sqlite3
import pandas as pd

DB_PATH = "db/nifty100.db"

query = """
SELECT
    p.company_id,
    c.company_name,
    p.year,
    p.value AS roe,
    p.percentile_rank AS roe_percentile
FROM peer_percentiles p
JOIN peer_groups g
    ON p.company_id = g.company_id
    AND p.peer_group_name = g.peer_group_name
JOIN companies c
    ON c.id = p.company_id
WHERE g.peer_group_name = 'IT Services'
  AND p.metric = 'return_on_equity_pct'
  AND p.year = (
      SELECT MAX(year)
      FROM peer_percentiles
      WHERE peer_group_name = 'IT Services'
        AND metric = 'return_on_equity_pct'
        AND year LIKE 'Mar %'
  )
ORDER BY p.value DESC
"""

with sqlite3.connect(DB_PATH) as con:
    df = pd.read_sql_query(query, con)

print("=" * 70)
print("IT SERVICES — ROE PEER RANKING")
print("=" * 70)

if df.empty:
    raise ValueError("No IT Services ROE percentile records found.")

print(df.to_string(index=False))

highest_roe = df.loc[df["roe"].idxmax()]
highest_percentile = df.loc[df["roe_percentile"].idxmax()]

print("\nHighest ROE company:", highest_roe["company_id"])
print("Highest ROE:", highest_roe["roe"])

print(
    "Highest ROE percentile company:",
    highest_percentile["company_id"]
)
print(
    "Highest ROE percentile:",
    highest_percentile["roe_percentile"]
)

passed = highest_roe["company_id"] == highest_percentile["company_id"]

print("\nVERIFICATION:", "PASSED" if passed else "FAILED")

if not passed:
    raise AssertionError(
        "Highest ROE company does not have the highest ROE percentile."
    )
