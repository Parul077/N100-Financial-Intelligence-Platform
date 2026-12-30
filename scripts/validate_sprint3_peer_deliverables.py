import sqlite3
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path.cwd()
WORKBOOK = ROOT / "output" / "peer_comparison.xlsx"
DB_PATH = ROOT / "db" / "nifty100.db"

print("=" * 72)
print("SPRINT 3 — PEER WORKBOOK AND DATABASE VALIDATION")
print("=" * 72)

# ---------------------------------------------------------
# 1. PEER COMPARISON WORKBOOK
# ---------------------------------------------------------

print("\n========== 1. EXCEL WORKBOOK ==========")

if not WORKBOOK.exists():
    raise FileNotFoundError(f"Workbook not found: {WORKBOOK}")

wb = load_workbook(WORKBOOK, read_only=True, data_only=True)
sheet_names = wb.sheetnames

print("Workbook:", WORKBOOK)
print("Sheet count:", len(sheet_names))
print("Sheet names:")
for name in sheet_names:
    print(" -", name)

assert len(sheet_names) == 11, (
    f"Expected exactly 11 sheets, found {len(sheet_names)}"
)

wb.close()
print("WORKBOOK VALIDATION: PASSED")

# ---------------------------------------------------------
# 2. SQLITE PEER PERCENTILES TABLE
# ---------------------------------------------------------

print("\n========== 2. SQLITE TABLE ==========")

if not DB_PATH.exists():
    raise FileNotFoundError(f"Database not found: {DB_PATH}")

with sqlite3.connect(DB_PATH) as con:
    cur = con.cursor()

    table = cur.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name = 'peer_percentiles'
    """).fetchone()

    assert table is not None, "peer_percentiles table does not exist"

    schema = cur.execute(
        "PRAGMA table_info(peer_percentiles)"
    ).fetchall()

    columns = [row[1] for row in schema]
    expected_columns = [
        "company_id",
        "peer_group_name",
        "metric",
        "value",
        "percentile_rank",
        "year",
    ]

    print("Columns:", columns)
    assert columns == expected_columns, (
        f"Unexpected peer_percentiles schema: {columns}"
    )

    total = cur.execute(
        "SELECT COUNT(*) FROM peer_percentiles"
    ).fetchone()[0]

    groups = cur.execute("""
        SELECT DISTINCT peer_group_name
        FROM peer_percentiles
        ORDER BY peer_group_name
    """).fetchall()

    metrics = cur.execute("""
        SELECT DISTINCT metric
        FROM peer_percentiles
        ORDER BY metric
    """).fetchall()

    invalid_ranks = cur.execute("""
        SELECT COUNT(*)
        FROM peer_percentiles
        WHERE percentile_rank IS NULL
           OR percentile_rank < 0
           OR percentile_rank > 1
    """).fetchone()[0]

    duplicate_keys = cur.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT company_id, peer_group_name, metric, year
            FROM peer_percentiles
            GROUP BY company_id, peer_group_name, metric, year
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]

    null_keys = cur.execute("""
        SELECT COUNT(*)
        FROM peer_percentiles
        WHERE company_id IS NULL
           OR peer_group_name IS NULL
           OR metric IS NULL
           OR year IS NULL
    """).fetchone()[0]

    print("Total records:", total)
    print("Peer groups:", len(groups))
    print("Metrics:", len(metrics))
    print("Invalid percentile ranks:", invalid_ranks)
    print("Duplicate composite keys:", duplicate_keys)
    print("Null key records:", null_keys)

    print("\nPeer groups:")
    for (group,) in groups:
        print(" -", group)

    print("\nMetrics:")
    for (metric,) in metrics:
        print(" -", metric)

    assert len(groups) == 11
    assert len(metrics) == 10
    assert invalid_ranks == 0
    assert duplicate_keys == 0
    assert null_keys == 0

    # -----------------------------------------------------
    # 3. SPOT CHECK IT SERVICES AND FMCG
    # -----------------------------------------------------

    print("\n========== 3. PEER GROUP SPOT CHECKS ==========")

    for group_name in ["IT Services", "FMCG"]:
        group_count = cur.execute("""
            SELECT COUNT(DISTINCT company_id)
            FROM peer_percentiles
            WHERE peer_group_name = ?
        """, (group_name,)).fetchone()[0]

        metric_counts = cur.execute("""
            SELECT metric, COUNT(*) AS records,
                   COUNT(DISTINCT company_id) AS companies
            FROM peer_percentiles
            WHERE peer_group_name = ?
            GROUP BY metric
            ORDER BY metric
        """, (group_name,)).fetchall()

        print(f"\n{group_name}: {group_count} companies")
        for metric, records, companies in metric_counts:
            print(
                f"  {metric:30} "
                f"records={records:3} companies={companies:2}"
            )

        assert group_count > 0, (
            f"No records found for {group_name}"
        )
        assert len(metric_counts) == 10, (
            f"{group_name} does not contain all 10 metrics"
        )

        # Display sample stored values and percentile ranks.
        samples = cur.execute("""
            SELECT company_id, metric, value, percentile_rank, year
            FROM peer_percentiles
            WHERE peer_group_name = ?
            ORDER BY metric, year DESC, company_id
            LIMIT 20
        """, (group_name,)).fetchall()

        print("Sample observations:")
        for company, metric, value, rank, year in samples:
            print(
                f"  {company:14} {metric:27} "
                f"value={value!s:>12} percentile={rank!s:>8} "
                f"year={year}"
            )

print("\nDATABASE AND PEER GROUP VALIDATION: PASSED")
print("\nALL PEER WORKBOOK / DATABASE CHECKS PASSED")
