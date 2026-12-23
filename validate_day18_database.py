import sqlite3
import pandas as pd

conn = sqlite3.connect("db/nifty100.db")

print("=" * 65)
print("DAY 18 DATABASE VALIDATION")
print("=" * 65)

print("\n1. TABLE SCHEMA")
for row in conn.execute("PRAGMA table_info(peer_percentiles)"):
    print(row)

print("\n2. TOTAL RECORDS")
print(conn.execute(
    "SELECT COUNT(*) FROM peer_percentiles"
).fetchone()[0])

print("\n3. DISTINCT METRICS")
print(*conn.execute("""
    SELECT metric, COUNT(*), COUNT(DISTINCT company_id)
    FROM peer_percentiles
    GROUP BY metric
    ORDER BY metric
""").fetchall(), sep="\n")

print("\n4. PEER GROUP DISTRIBUTION")
print(*conn.execute("""
    SELECT peer_group_name,
           COUNT(DISTINCT company_id),
           COUNT(*)
    FROM peer_percentiles
    GROUP BY peer_group_name
    ORDER BY peer_group_name
""").fetchall(), sep="\n")

print("\n5. REPORTING YEAR DISTRIBUTION")
print(*conn.execute("""
    SELECT year, COUNT(*)
    FROM peer_percentiles
    GROUP BY year
    ORDER BY year
""").fetchall(), sep="\n")

print("\n6. PERCENTILE VALIDATION")
print(conn.execute("""
    SELECT MIN(percentile_rank),
           MAX(percentile_rank),
           COUNT(*)
    FROM peer_percentiles
    WHERE percentile_rank < 0
       OR percentile_rank > 1
       OR percentile_rank IS NULL
""").fetchone())

print("\n7. DUPLICATE OUTPUT KEYS")
print(conn.execute("""
    SELECT COUNT(*)
    FROM (
        SELECT company_id, peer_group_name, metric, year
        FROM peer_percentiles
        GROUP BY company_id, peer_group_name, metric, year
        HAVING COUNT(*) > 1
    )
""").fetchone()[0])

print("\n8. D/E RANKING SPOT CHECK")
print(pd.read_sql_query("""
    SELECT company_id, peer_group_name, year,
           value, percentile_rank
    FROM peer_percentiles
    WHERE metric = 'debt_to_equity'
      AND peer_group_name = 'Private Banks'
      AND year = 'Mar 2024'
    ORDER BY value ASC
""", conn).to_string(index=False))

print("\n9. BACKUP TABLE CHECK")
print(conn.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
      AND name IN (
          'peer_percentiles',
          'peer_percentiles_day17_backup'
      )
    ORDER BY name
""").fetchall())

conn.close()
