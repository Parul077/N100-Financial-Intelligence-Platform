from pathlib import Path
import sqlite3
import sys

import numpy as np
from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"
WORKBOOK_PATH = ROOT / "output" / "peer_comparison.xlsx"

METRICS = [
    "return_on_equity_pct",
    "roce_percentage",
    "net_profit_margin_pct",
    "operating_profit_margin_pct",
    "revenue_cagr_5yr",
    "pat_cagr_5yr",
    "eps_cagr_5yr",
    "debt_to_equity",
    "interest_coverage",
    "asset_turnover",
    "free_cash_flow_cr",
    "capex_cr",
    "earnings_per_share",
    "book_value_per_share",
    "dividend_payout_ratio_pct",
    "total_debt_cr",
    "cash_from_operations_cr",
    "fcf_conversion_pct",
    "cfo_quality_score",
    "capex_intensity_pct",
]
PERCENTILE_COLUMNS = [f"{metric}_percentile" for metric in METRICS]
EXPECTED_HEADERS = ["company_id", "company_name"] + METRICS + PERCENTILE_COLUMNS

BENCHMARK_RGB = "FFD966"
MEDIAN_LABEL = "PEER GROUP MEDIAN"


def fail(message):
    raise AssertionError(message)


def rgb(cell):
    color = cell.fill.fgColor
    if color.type == "rgb" and color.rgb:
        return color.rgb[-6:].upper()
    return None


def main():
    print("=" * 70)
    print("DAY 20 — PEER COMPARISON WORKBOOK VALIDATION")
    print("=" * 70)

    if not DB_PATH.exists():
        fail(f"Database not found: {DB_PATH}")
    if not WORKBOOK_PATH.exists():
        fail(f"Workbook not found: {WORKBOOK_PATH}")

    with sqlite3.connect(DB_PATH) as con:
        mapping_rows = con.execute(
            """
            SELECT company_id, peer_group_name, is_benchmark
            FROM peer_groups
            ORDER BY peer_group_name, company_id
            """
        ).fetchall()

    expected = {}
    for company_id, group_name, is_benchmark in mapping_rows:
        expected.setdefault(group_name, {})[company_id] = bool(is_benchmark)

    if len(mapping_rows) != 56:
        fail(f"Expected 56 SQLite peer assignments; found {len(mapping_rows)}.")
    if len(expected) != 11:
        fail(f"Expected 11 SQLite peer groups; found {len(expected)}.")
    if sum(flag for group in expected.values() for flag in group.values()) != 11:
        fail("SQLite mapping does not contain exactly 11 benchmark companies.")

    wb = load_workbook(WORKBOOK_PATH, data_only=False)

    if len(wb.sheetnames) != 11:
        fail(f"Expected exactly 11 sheets; found {len(wb.sheetnames)}.")

    expected_sheet_names = {name[:31] for name in expected}
    if set(wb.sheetnames) != expected_sheet_names:
        fail(
            "Workbook sheet names do not match SQLite peer groups. "
            f"Expected {sorted(expected_sheet_names)}, got {sorted(wb.sheetnames)}."
        )

    total_companies = 0
    total_benchmarks = 0

    for group_name, members in sorted(expected.items()):
        ws = wb[group_name[:31]]

        headers = [cell.value for cell in ws[1]]
        if headers != EXPECTED_HEADERS:
            fail(
                f"{group_name}: incorrect headers or column order. "
                f"Expected {len(EXPECTED_HEADERS)} columns, found {len(headers)}."
            )

        if ws.freeze_panes != "C2":
            fail(f"{group_name}: freeze panes should be C2.")

        company_rows = []
        for row_num in range(2, ws.max_row + 1):
            company_id = ws.cell(row_num, 1).value
            if company_id == MEDIAN_LABEL:
                median_row = row_num
                break
            if company_id is not None:
                company_rows.append(row_num)
        else:
            fail(f"{group_name}: median summary row is missing.")

        actual_ids = [ws.cell(row_num, 1).value for row_num in company_rows]
        if len(actual_ids) != len(set(actual_ids)):
            fail(f"{group_name}: duplicate company IDs in workbook.")
        if set(actual_ids) != set(members):
            fail(
                f"{group_name}: company membership mismatch. "
                f"Missing={sorted(set(members) - set(actual_ids))}; "
                f"unexpected={sorted(set(actual_ids) - set(members))}."
            )

        benchmark_rows = [
            row_num for row_num in company_rows
            if members[ws.cell(row_num, 1).value]
        ]
        if len(benchmark_rows) != 1:
            fail(f"{group_name}: expected exactly one benchmark row.")

        benchmark_row = benchmark_rows[0]
        for cell in ws[benchmark_row]:
            if rgb(cell) != BENCHMARK_RGB:
                fail(
                    f"{group_name}: benchmark row is not consistently gold "
                    f"(cell {cell.coordinate}, fill={rgb(cell)})."
                )

        for row_num in company_rows:
            for col_num in range(3 + len(METRICS), 3 + 2 * len(METRICS)):
                value = ws.cell(row_num, col_num).value
                if value is not None:
                    if not isinstance(value, (int, float)):
                        fail(
                            f"{group_name}: non-numeric percentile at "
                            f"{ws.cell(row_num, col_num).coordinate}."
                        )
                    if not 0 <= value <= 100:
                        fail(
                            f"{group_name}: percentile outside 0–100 at "
                            f"{ws.cell(row_num, col_num).coordinate}: {value}."
                        )

        if ws.cell(median_row, 1).value != MEDIAN_LABEL:
            fail(f"{group_name}: median row label is incorrect.")

        # Verify each displayed median against the workbook's company rows.
        for col_num in range(3, 3 + 2 * len(METRICS)):
            values = [
                ws.cell(row_num, col_num).value
                for row_num in company_rows
                if isinstance(ws.cell(row_num, col_num).value, (int, float))
            ]
            expected_median = float(np.median(values)) if values else None
            actual_median = ws.cell(median_row, col_num).value
            if expected_median is None:
                if actual_median is not None:
                    fail(
                        f"{group_name}: expected blank median at "
                        f"{ws.cell(median_row, col_num).coordinate}."
                    )
            elif actual_median is None or not np.isclose(
                actual_median, expected_median, rtol=1e-9, atol=1e-8
            ):
                fail(
                    f"{group_name}: median mismatch at "
                    f"{ws.cell(median_row, col_num).coordinate}; "
                    f"expected {expected_median}, found {actual_median}."
                )

        total_companies += len(company_rows)
        total_benchmarks += len(benchmark_rows)
        print(
            f"PASS {group_name}: {len(company_rows)} companies, "
            f"1 benchmark, 40 metric/percentile columns, median verified"
        )

    if total_companies != 56:
        fail(f"Expected 56 workbook companies; found {total_companies}.")
    if total_benchmarks != 11:
        fail(f"Expected 11 benchmark rows; found {total_benchmarks}.")

    print("-" * 70)
    print("PASS: Exactly 11 peer-group sheets")
    print("PASS: Exactly 56 companies; membership matches SQLite")
    print("PASS: Exactly 11 benchmark rows; gold highlighting verified")
    print("PASS: 20 metric columns and 20 percentile columns")
    print("PASS: Percentile values are numeric and within 0–100")
    print("PASS: All 11 peer-group median rows verified")
    print("DAY 20 WORKBOOK VALIDATION PASSED")
    print("Workbook:", WORKBOOK_PATH)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nVALIDATION FAILED: {exc}")
        sys.exit(1)
