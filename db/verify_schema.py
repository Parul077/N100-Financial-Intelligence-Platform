
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "nifty100.db"

connection = sqlite3.connect(DB_PATH)

# Enable foreign key enforcement
connection.execute("PRAGMA foreign_keys = ON")

print("DATABASE SCHEMA VERIFICATION")
print("=" * 65)

# Get all user-created tables
tables = connection.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
    ORDER BY name;
""").fetchall()

print(f"\nTotal tables found: {len(tables)}")

for (table_name,) in tables:
    print(f"\nTable: {table_name}")

    columns = connection.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    for column in columns:
        print(
            f"  {column[1]:30} "
            f"{column[2]:10} "
            f"Primary Key: {column[5]}"
        )

    foreign_keys = connection.execute(
        f"PRAGMA foreign_key_list({table_name})"
    ).fetchall()

    for fk in foreign_keys:
        print(
            f"  Foreign Key: {fk[3]} "
            f"-> {fk[2]}.{fk[4]}"
        )

# Check foreign-key enforcement
fk_status = connection.execute(
    "PRAGMA foreign_keys"
).fetchone()[0]

print("\n" + "=" * 65)
print("Foreign key enforcement:", "ON" if fk_status else "OFF")

if len(tables) == 12:
    print("RESULT: All 12 tables exist.")
else:
    print("RESULT: Table count does not match expected 12.")

connection.close()
