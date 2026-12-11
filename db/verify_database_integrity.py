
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

print("DATABASE PRIMARY KEY INTEGRITY")
print("=" * 65)

all_passed = True

for table in TABLES:

    null_ids = connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE id IS NULL"
    ).fetchone()[0]

    duplicate_ids = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT id
            FROM {table}
            GROUP BY id
            HAVING COUNT(*) > 1
        )
        """
    ).fetchone()[0]

    status = "PASS" if null_ids == 0 and duplicate_ids == 0 else "FAIL"

    if status == "FAIL":
        all_passed = False

    print(f"\nTable: {table}")
    print(f"Null IDs: {null_ids}")
    print(f"Duplicate ID groups: {duplicate_ids}")
    print(f"Status: {status}")

print("\n" + "=" * 65)
print("OVERALL RESULT:", "PASS" if all_passed else "FAIL")

print("\nDATABASE STRUCTURAL INTEGRITY")
print("=" * 65)

integrity_result = connection.execute(
    "PRAGMA integrity_check"
).fetchall()

for result in integrity_result:
    print(result[0])

if integrity_result == [("ok",)]:
    print("Database integrity: PASS")
else:
    print("Database integrity: FAIL")


print("\nFOREIGN KEY INTEGRITY")
print("=" * 65)

foreign_key_violations = connection.execute(
    "PRAGMA foreign_key_check"
).fetchall()

if not foreign_key_violations:
    print("No foreign key violations found.")
    print("Foreign key integrity: PASS")
else:
    print("Foreign key violations found:")
    for violation in foreign_key_violations:
        print(violation)

connection.close()
