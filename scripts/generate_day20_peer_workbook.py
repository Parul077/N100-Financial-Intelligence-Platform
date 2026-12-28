"""Generate the Day 20 peer-comparison Excel workbook.

Source of peer membership: SQLite peer_groups table (56 companies, 11 groups).
The workbook excludes companies without a peer-group assignment.
"""

from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_PATH = ROOT / "output" / "peer_comparison.xlsx"

EXPECTED_COMPANIES = 56
EXPECTED_GROUPS = 11
EXPECTED_BENCHMARKS = 11

# The percentile is a relative position within the peer group.
# For lower-is-better metrics, the rank is inverted.
METRICS = {
    "return_on_equity_pct": {"label": "ROE", "lower_is_better": False},
    "roce_percentage": {"label": "ROCE", "lower_is_better": False},
    "net_profit_margin_pct": {"label": "Net Profit Margin", "lower_is_better": False},
    "operating_profit_margin_pct": {"label": "Operating Profit Margin", "lower_is_better": False},
    "revenue_cagr_5yr": {"label": "Revenue CAGR 5yr", "lower_is_better": False},
    "pat_cagr_5yr": {"label": "PAT CAGR 5yr", "lower_is_better": False},
    "eps_cagr_5yr": {"label": "EPS CAGR 5yr", "lower_is_better": False},
    "debt_to_equity": {"label": "Debt-to-Equity", "lower_is_better": True},
    "interest_coverage": {"label": "Interest Coverage", "lower_is_better": False},
    "asset_turnover": {"label": "Asset Turnover", "lower_is_better": False},
    "free_cash_flow_cr": {"label": "Free Cash Flow", "lower_is_better": False},
    "capex_cr": {"label": "CapEx", "lower_is_better": False},
    "earnings_per_share": {"label": "Earnings Per Share", "lower_is_better": False},
    "book_value_per_share": {"label": "Book Value Per Share", "lower_is_better": False},
    "dividend_payout_ratio_pct": {"label": "Dividend Payout Ratio", "lower_is_better": False},
    "total_debt_cr": {"label": "Total Debt", "lower_is_better": True},
    "cash_from_operations_cr": {"label": "Cash from Operations", "lower_is_better": False},
    "fcf_conversion_pct": {"label": "FCF Conversion", "lower_is_better": False},
    "cfo_quality_score": {"label": "CFO Quality Score", "lower_is_better": False},
    "capex_intensity_pct": {"label": "CapEx Intensity", "lower_is_better": True},
}

METRIC_COLUMNS = list(METRICS)
PERCENTILE_COLUMNS = [f"{metric}_percentile" for metric in METRIC_COLUMNS]

HEADER_FILL = PatternFill("solid", fgColor="17365D")
HEADER_FONT = Font(color="FFFFFF", bold=True)
BENCHMARK_FILL = PatternFill("solid", fgColor="FFD966")
BENCHMARK_FONT = Font(bold=True, color="7F6000")
MEDIAN_FILL = PatternFill("solid", fgColor="D9EAD3")
MEDIAN_FONT = Font(bold=True, color="274E13")
GREEN_FILL = PatternFill("solid", fgColor="B6D7A8")
YELLOW_FILL = PatternFill("solid", fgColor="FFE599")
RED_FILL = PatternFill("solid", fgColor="E6B8AF")
THIN_GREY = Side(style="thin", color="D9E1F2")


def _single_unambiguous_value(series: pd.Series):
    """Return one value if all non-null observations agree; otherwise NaN."""
    values = pd.to_numeric(series, errors="coerce").replace(
        [np.inf, -np.inf], np.nan
    ).dropna()
    unique_values = values.drop_duplicates()
    if len(unique_values) == 1:
        return float(unique_values.iloc[0])
    if len(unique_values) == 0:
        return np.nan
    return np.nan


def load_data() -> pd.DataFrame:
    """Load the 56 mapped companies and their latest annual March metrics."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    with sqlite3.connect(DB_PATH) as connection:
        mapping = pd.read_sql_query(
            """SELECT company_id, peer_group_name, is_benchmark
               FROM peer_groups
               ORDER BY peer_group_name, company_id""",
            connection,
        )
        companies = pd.read_sql_query(
            """SELECT id AS company_id, company_name,
                      roce_percentage, roe_percentage
               FROM companies""",
            connection,
        )
        ratios = pd.read_sql_query(
            "SELECT * FROM financial_ratios", connection
        )

    if mapping.empty:
        raise ValueError("peer_groups contains no company assignments.")
    if mapping["company_id"].duplicated().any():
        duplicates = mapping.loc[
            mapping["company_id"].duplicated(keep=False), "company_id"
        ].tolist()
        raise ValueError(f"Duplicate peer-group assignments: {duplicates}")
    if len(mapping) != EXPECTED_COMPANIES:
        raise ValueError(
            f"Expected {EXPECTED_COMPANIES} assigned companies, found {len(mapping)}."
        )
    if mapping["peer_group_name"].nunique() != EXPECTED_GROUPS:
        raise ValueError(f"Expected exactly {EXPECTED_GROUPS} peer groups.")

    # SQLite may return is_benchmark as integer 0/1. Normalize it explicitly.
    mapping["is_benchmark"] = pd.to_numeric(
        mapping["is_benchmark"], errors="coerce"
    ).fillna(0).astype(int).astype(bool)

    if int(mapping["is_benchmark"].sum()) != EXPECTED_BENCHMARKS:
        raise ValueError(
            f"Expected {EXPECTED_BENCHMARKS} benchmark companies, "
            f"found {int(mapping['is_benchmark'].sum())}."
        )

    if companies["company_id"].duplicated().any():
        raise ValueError("Duplicate company IDs found in companies table.")

    required_ratio_columns = [
        metric for metric in METRIC_COLUMNS
        if metric not in {"roce_percentage"}
    ]
    missing_columns = [
        column for column in required_ratio_columns
        if column not in ratios.columns
    ]
    if missing_columns:
        raise ValueError(
            "Required metric columns missing from financial_ratios: "
            + ", ".join(missing_columns)
        )

    # Use the latest annual March period for each company. Do not choose an
    # arbitrary duplicate row: a metric is populated only when all available
    # observations for that company's latest March period agree.
    year_text = ratios["year"].astype(str).str.strip()
    ratios["_year_number"] = pd.to_numeric(
        year_text.str.extract(r"(\d{4})")[0], errors="coerce"
    )
    ratios["_is_march"] = year_text.str.startswith("Mar", na=False)
    annual = ratios.loc[
        ratios["_is_march"] & ratios["_year_number"].notna()
    ].copy()

    if annual.empty:
        raise ValueError("No annual March records found in financial_ratios.")

    latest_year = annual.groupby("company_id")["_year_number"].transform("max")
    latest_annual = annual.loc[annual["_year_number"].eq(latest_year)].copy()

    metric_rows = []
    conflict_counts = {metric: 0 for metric in required_ratio_columns}
    for company_id, company_rows in latest_annual.groupby("company_id"):
        row = {"company_id": company_id}
        for metric in required_ratio_columns:
            numeric = pd.to_numeric(
                company_rows[metric], errors="coerce"
            ).replace([np.inf, -np.inf], np.nan).dropna()
            distinct = numeric.drop_duplicates()
            if len(distinct) > 1:
                conflict_counts[metric] += 1
                row[metric] = np.nan
            elif len(distinct) == 1:
                row[metric] = float(distinct.iloc[0])
            else:
                row[metric] = np.nan
        metric_rows.append(row)

    latest_metrics = pd.DataFrame(metric_rows)
    data = mapping.merge(
        companies, on="company_id", how="left", validate="one_to_one"
    )
    data = data.merge(
        latest_metrics, on="company_id", how="left", validate="one_to_one"
    )

    missing_names = data.loc[data["company_name"].isna(), "company_id"].tolist()
    if missing_names:
        raise ValueError(f"Company names missing for IDs: {missing_names}")

    # ROE fallback to the company-level value if the latest ratio is absent
    # or ambiguous. ROCE is sourced from the companies table and is a current
    # company-level value, not a historical period-specific ratio.
    data["return_on_equity_pct"] = data["return_on_equity_pct"].combine_first(
        pd.to_numeric(data["roe_percentage"], errors="coerce")
    )
    data["roce_percentage"] = pd.to_numeric(
        data["roce_percentage"], errors="coerce"
    )

    for metric in METRIC_COLUMNS:
        data[metric] = pd.to_numeric(
            data[metric], errors="coerce"
        ).replace([np.inf, -np.inf], np.nan)

    if conflict_counts:
        conflicts = {
            metric: count for metric, count in conflict_counts.items() if count
        }
        if conflicts:
            print(
                "Note: conflicting duplicate latest-period values were left blank "
                f"(metric: affected company count): {conflicts}"
            )

    return data


def calculate_percentiles(data: pd.DataFrame) -> pd.DataFrame:
    """Calculate 0–100 PERCENT_RANK-style percentiles within each peer group."""
    result = data.copy()

    for metric, definition in METRICS.items():
        percentile_column = f"{metric}_percentile"
        result[percentile_column] = np.nan

        for _, indexes in result.groupby("peer_group_name").groups.items():
            values = result.loc[indexes, metric]
            valid = values.dropna()
            if valid.empty:
                continue
            if len(valid) == 1:
                ranks = pd.Series(0.5, index=valid.index)
            else:
                ranks = (valid.rank(method="min") - 1) / (len(valid) - 1)
            if definition["lower_is_better"]:
                ranks = 1 - ranks
            result.loc[ranks.index, percentile_column] = ranks * 100.0

    return result


def _write_metric_value(value):
    return float(value) if pd.notna(value) else None


def build_workbook(data: pd.DataFrame) -> None:
    """Create one worksheet per peer group with 20 metrics and 20 percentiles."""
    workbook = Workbook()
    workbook.remove(workbook.active)

    group_names = sorted(data["peer_group_name"].dropna().unique())
    if len(group_names) != EXPECTED_GROUPS:
        raise ValueError(
            f"Expected {EXPECTED_GROUPS} groups while building workbook, "
            f"found {len(group_names)}."
        )

    headers = ["company_id", "company_name"] + METRIC_COLUMNS + PERCENTILE_COLUMNS

    for group_name in group_names:
        group = data.loc[data["peer_group_name"].eq(group_name)].copy()
        group["is_benchmark"] = group["is_benchmark"].astype(bool)
        group = group.sort_values(
            ["is_benchmark", "company_id"], ascending=[False, True]
        ).reset_index(drop=True)

        benchmark_rows = group.loc[group["is_benchmark"]]
        if len(benchmark_rows) != 1:
            raise ValueError(
                f"{group_name}: expected exactly one benchmark, "
                f"found {len(benchmark_rows)}."
            )
        benchmark_id = benchmark_rows["company_id"].iloc[0]

        sheet_name = str(group_name)[:31]
        if sheet_name in workbook.sheetnames:
            raise ValueError(f"Duplicate/ambiguous Excel sheet name: {sheet_name}")
        worksheet = workbook.create_sheet(sheet_name)
        worksheet.append(headers)

        for cell in worksheet[1]:
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(
                horizontal="center", vertical="center", wrap_text=True
            )
        worksheet.row_dimensions[1].height = 42

        for _, row in group.iterrows():
            values = [row["company_id"], row["company_name"]]
            values.extend(_write_metric_value(row[metric]) for metric in METRIC_COLUMNS)
            values.extend(
                _write_metric_value(row[f"{metric}_percentile"])
                for metric in METRIC_COLUMNS
            )
            worksheet.append(values)

        first_company_row = 2
        last_company_row = worksheet.max_row
        percentile_start = 3 + len(METRIC_COLUMNS)
        percentile_end = percentile_start + len(PERCENTILE_COLUMNS) - 1

        # Apply percentile fills: >=75 green, <=25 red, otherwise yellow.
        for row_number in range(first_company_row, last_company_row + 1):
            for column_number in range(percentile_start, percentile_end + 1):
                cell = worksheet.cell(row_number, column_number)
                if cell.value is None:
                    continue
                if cell.value >= 75:
                    cell.fill = GREEN_FILL
                elif cell.value <= 25:
                    cell.fill = RED_FILL
                else:
                    cell.fill = YELLOW_FILL

        benchmark_row = first_company_row + int(
            group.index[group["is_benchmark"]][0]
        )
        for cell in worksheet[benchmark_row]:
            cell.fill = BENCHMARK_FILL
            cell.font = BENCHMARK_FONT

        # Summary row: median for each of the 20 metrics and 20 percentiles.
        median_row = last_company_row + 1
        worksheet.cell(median_row, 1, "PEER GROUP MEDIAN")
        worksheet.cell(median_row, 2, group_name)

        for column_number, metric in enumerate(METRIC_COLUMNS, start=3):
            values = pd.to_numeric(group[metric], errors="coerce").dropna()
            worksheet.cell(
                median_row,
                column_number,
                float(values.median()) if not values.empty else None,
            )

        percentile_offset = 3 + len(METRIC_COLUMNS)
        for column_number, metric in enumerate(
            METRIC_COLUMNS, start=percentile_offset
        ):
            values = pd.to_numeric(
                group[f"{metric}_percentile"], errors="coerce"
            ).dropna()
            worksheet.cell(
                median_row,
                column_number,
                float(values.median()) if not values.empty else None,
            )

        for cell in worksheet[median_row]:
            cell.fill = MEDIAN_FILL
            cell.font = MEDIAN_FONT

        worksheet.freeze_panes = "C2"
        worksheet.auto_filter.ref = (
            f"A1:{get_column_letter(len(headers))}{last_company_row}"
        )
        worksheet.column_dimensions["A"].width = 19
        worksheet.column_dimensions["B"].width = 38
        for column_number in range(3, len(headers) + 1):
            worksheet.column_dimensions[
                get_column_letter(column_number)
            ].width = 19

        for row in worksheet.iter_rows():
            for cell in row:
                cell.border = Border(bottom=THIN_GREY)
                cell.alignment = Alignment(vertical="center", wrap_text=True)

        # Reapply benchmark and median styling after general cell formatting.
        for cell in worksheet[benchmark_row]:
            cell.fill = BENCHMARK_FILL
            cell.font = BENCHMARK_FONT
        for cell in worksheet[median_row]:
            cell.fill = MEDIAN_FILL
            cell.font = MEDIAN_FONT

        worksheet.sheet_view.showGridLines = False
        print(
            f"Created {group_name}: {len(group)} companies, "
            f"benchmark={benchmark_id}"
        )

    if len(workbook.sheetnames) != EXPECTED_GROUPS:
        raise ValueError(
            f"Workbook should contain {EXPECTED_GROUPS} sheets, "
            f"found {len(workbook.sheetnames)}."
        )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUTPUT_PATH)
    print("\nWorkbook saved:", OUTPUT_PATH)


def main() -> None:
    print("=" * 70)
    print("DAY 20 — PEER COMPARISON EXCEL REPORT")
    print("=" * 70)

    data = load_data()
    print("Assigned companies:", data["company_id"].nunique())
    print("Peer groups:", data["peer_group_name"].nunique())
    print("Benchmark companies:", int(data["is_benchmark"].sum()))

    data = calculate_percentiles(data)
    build_workbook(data)
    print("\nDAY 20 WORKBOOK GENERATION COMPLETE")


if __name__ == "__main__":
    main()
