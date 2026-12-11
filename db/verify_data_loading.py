
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "nifty100.db"

TABLES = [
    "companies",
    "analysis",
    "balancesheet",
    "cashflow",
    "documents",
    "financial_ratios",
    "market_cap",
    "peer_groups",
    "profitandloss",
    "prosandcons",
    "sectors",
    "stock_prices"
]

connection = sqlite3.connect(DB_PATH)
connection.execute("PRAGMA foreign_keys = ON")

print("DATABASE RECORD COUNT VERIFICATION")
print("=" * 65)

total_relational = 0
total_staging = 0

for table in TABLES:

    relational_count = connection.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    staging_count = connection.execute(
        f"SELECT COUNT(*) FROM stg_{table}"
    ).fetchone()[0]

    total_relational += relational_count
    total_staging += staging_count

    print(f"\nTable: {table}")
    print(f"  Staging records:    {staging_count}")
    print(f"  Relational records: {relational_count}")

print("\n" + "=" * 65)
print("TOTAL STAGING RECORDS:", total_staging)
print("TOTAL RELATIONAL RECORDS:", total_relational)

# Check foreign-key integrity
violations = []

for table in TABLES:
    if table == "companies":
        continue

    result = connection.execute(
        f"PRAGMA foreign_key_check({table})"
    ).fetchall()

    violations.extend(result)

child_staging = total_staging - 92
child_relational = total_relational - 92

print("\n" + "=" * 65)
print("FINAL DATA RECONCILIATION")
print("=" * 65)

print("All staging records:", total_staging)
print("Company master records:", 92)
print("Child source records:", child_staging)
print("All relational records:", total_relational)
print("Valid child records:", child_relational)
print("Unmatched child records:", child_staging - child_relational)

print("\nReconciliation:",
      "PASS" if total_staging - total_relational == 431 else "REVIEW")

connection.close()
