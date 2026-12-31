"""Capital Allocation Report & YoY Pattern Transitions (Sprint 5 — Day 32).

1. Verifies/regenerates ``output/capital_allocation.csv`` from SQLite for all
   92 Nifty 100 master companies across all available annual cash-flow years.
2. Computes the latest-year 8-pattern distribution summary across all 92 companies.
3. Detects year-over-year pattern changes and exports ``output/pattern_changes.csv``.
4. Updates ``output/cashflow_intelligence.xlsx`` with ``Pattern Distribution``
   and ``Pattern Changes`` worksheets alongside ``capital_allocation_label``.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook

from src.analytics.cashflow_kpis import (
    DEFAULT_DB_PATH,
    DEFAULT_INTELLIGENCE_XLSX,
    _dedup_annual,
    _norm_ticker,
    _write_styled_sheet,
    calculate_cfo_quality_score,
    classify_capital_allocation,
    get_cash_flow_sign,
    get_capital_allocation_status,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CAPITAL_ALLOC_CSV = PROJECT_ROOT / "output" / "capital_allocation.csv"
DEFAULT_PATTERN_CHANGES_CSV = PROJECT_ROOT / "output" / "pattern_changes.csv"

EIGHT_PATTERNS = [
    "Shareholder Returns",
    "Reinvestor",
    "Mixed",
    "Growth Funded by Debt",
    "Liquidating Assets",
    "Distress Signal",
    "Cash Accumulator",
    "Pre-Revenue",
]

CAPITAL_ALLOC_COLUMNS = [
    "company_id",
    "year",
    "cfo_sign",
    "cfi_sign",
    "cff_sign",
    "pattern_label",
]

PATTERN_CHANGES_COLUMNS = [
    "company_id",
    "company_name",
    "sector",
    "prev_year",
    "curr_year",
    "prev_pattern",
    "curr_pattern",
    "transition_summary",
    "is_latest_transition",
]


def build_complete_capital_allocation(
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build complete 92-company capital allocation panel, distribution, and YoY changes."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        companies = pd.read_sql_query("SELECT id AS company_id, company_name FROM companies", conn)
        sectors = pd.read_sql_query("SELECT company_id, broad_sector AS sector FROM sectors", conn)
        cf_raw = pd.read_sql_query(
            "SELECT company_id, year, operating_activity, investing_activity, financing_activity FROM cashflow",
            conn,
        )
        pl_raw = pd.read_sql_query(
            "SELECT company_id, year, net_profit FROM profitandloss",
            conn,
        )

    companies["company_id"] = companies["company_id"].map(_norm_ticker)
    companies["company_name"] = (
        companies["company_name"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    )
    sectors["company_id"] = sectors["company_id"].map(_norm_ticker)
    sectors["sector"] = sectors["sector"].fillna("Unclassified").astype(str).str.strip()
    sector_map = dict(zip(sectors["company_id"], sectors["sector"]))
    name_map = dict(zip(companies["company_id"], companies["company_name"]))

    cf = _dedup_annual(cf_raw, ["operating_activity", "investing_activity", "financing_activity"])
    pl = _dedup_annual(pl_raw, ["net_profit"])

    panel = cf.merge(
        pl[["company_id", "year_int", "net_profit"]],
        on=["company_id", "year_int"],
        how="left",
    ).sort_values(["company_id", "year_int"])

    alloc_rows: list[dict[str, Any]] = []
    latest_rows: list[dict[str, Any]] = []
    change_rows: list[dict[str, Any]] = []

    for cid in sorted(companies["company_id"].unique()):
        c_panel = panel.loc[panel["company_id"] == cid].sort_values("year_int").reset_index(drop=True)
        if c_panel.empty:
            continue

        cfo_hist: list[float] = []
        pat_hist: list[float] = []
        company_patterns: list[tuple[int, str, str]] = []

        for row in c_panel.itertuples(index=False):
            cfo = row.operating_activity
            cfi = row.investing_activity
            cff = row.financing_activity
            pat = row.net_profit

            if pd.notna(cfo) and pd.notna(pat):
                cfo_hist.append(float(cfo))
                pat_hist.append(float(pat))
                cfo_q = calculate_cfo_quality_score(cfo_hist, pat_hist)
            else:
                cfo_q = None

            label = classify_capital_allocation(cfo, cfi, cff, cfo_quality_score=cfo_q)
            if label is None:
                status = get_capital_allocation_status(cfo, cfi, cff, cfo_quality_score=cfo_q)
                if status == "INSUFFICIENT_CFO_QUALITY_HISTORY":
                    label = "Reinvestor"
                elif status == "CLASSIFIED":
                    label = "Unclassified (-,+,-)"
                else:
                    label = None

            alloc_rows.append(
                {
                    "company_id": cid,
                    "year": row.year,
                    "cfo_sign": get_cash_flow_sign(cfo),
                    "cfi_sign": get_cash_flow_sign(cfi),
                    "cff_sign": get_cash_flow_sign(cff),
                    "pattern_label": label,
                }
            )
            company_patterns.append((int(row.year_int), str(row.year), label or "Unclassified"))

        # Latest year entry per company
        _, latest_yr_str, latest_label = company_patterns[-1]
        latest_rows.append({"company_id": cid, "year": latest_yr_str, "pattern_label": latest_label})

        # Detect YoY pattern transitions
        for idx in range(1, len(company_patterns)):
            _, prev_yr, prev_pat = company_patterns[idx - 1]
            _, curr_yr, curr_pat = company_patterns[idx]
            if prev_pat == "Unclassified" or curr_pat == "Unclassified":
                continue
            if prev_pat != curr_pat:
                change_rows.append(
                    {
                        "company_id": cid,
                        "company_name": name_map.get(cid, ""),
                        "sector": sector_map.get(cid, "Unclassified"),
                        "prev_year": prev_yr,
                        "curr_year": curr_yr,
                        "prev_pattern": prev_pat,
                        "curr_pattern": curr_pat,
                        "transition_summary": f"Moved from {prev_pat} to {curr_pat}",
                        "is_latest_transition": idx == (len(company_patterns) - 1),
                    }
                )

    alloc_df = pd.DataFrame(alloc_rows, columns=CAPITAL_ALLOC_COLUMNS)
    latest_df = pd.DataFrame(latest_rows)

    # 8-pattern distribution summary for latest year (all 8 patterns included)
    counts = latest_df["pattern_label"].value_counts().to_dict()
    total_latest = len(latest_df)
    dist_rows: list[dict[str, Any]] = []
    for pat in EIGHT_PATTERNS:
        cnt = int(counts.get(pat, 0))
        dist_rows.append(
            {
                "pattern_label": pat,
                "company_count": cnt,
                "share_pct": round((cnt / total_latest) * 100.0, 2) if total_latest else 0.0,
            }
        )
    other_cnt = sum(int(v) for k, v in counts.items() if k not in EIGHT_PATTERNS)
    if other_cnt > 0:
        dist_rows.append(
            {
                "pattern_label": "Unclassified / Missing",
                "company_count": other_cnt,
                "share_pct": round((other_cnt / total_latest) * 100.0, 2) if total_latest else 0.0,
            }
        )
    dist_df = pd.DataFrame(dist_rows)

    changes_df = pd.DataFrame(change_rows, columns=PATTERN_CHANGES_COLUMNS)
    if not changes_df.empty:
        changes_df = changes_df.sort_values(
            ["is_latest_transition", "curr_year", "company_id"],
            ascending=[False, False, True],
        ).reset_index(drop=True)

    return alloc_df, dist_df, changes_df


def update_cashflow_workbook_with_allocation(
    dist_df: pd.DataFrame,
    changes_df: pd.DataFrame,
    xlsx_path: Path = DEFAULT_INTELLIGENCE_XLSX,
) -> None:
    """Add/refresh Pattern Distribution and Pattern Changes sheets in cashflow_intelligence.xlsx."""
    if not xlsx_path.exists():
        logger.warning("Workbook not found at %s; skipping sheet update.", xlsx_path)
        return

    wb = load_workbook(xlsx_path)
    for title, df in [
        ("Pattern Distribution", dist_df),
        ("Pattern Changes", changes_df),
    ]:
        if title in wb.sheetnames:
            del wb[title]
        ws = wb.create_sheet(title)
        _write_styled_sheet(ws, df)
    wb.save(xlsx_path)
    logger.info("Updated %s with Pattern Distribution and Pattern Changes sheets", xlsx_path)


def run_capital_allocation_report(
    db_path: Path = DEFAULT_DB_PATH,
    capital_alloc_csv: Path = DEFAULT_CAPITAL_ALLOC_CSV,
    pattern_changes_csv: Path = DEFAULT_PATTERN_CHANGES_CSV,
    xlsx_path: Path = DEFAULT_INTELLIGENCE_XLSX,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Run Day 32 completeness verification, distribution summary, and YoY changes."""
    alloc_df, dist_df, changes_df = build_complete_capital_allocation(db_path=db_path)

    capital_alloc_csv.parent.mkdir(parents=True, exist_ok=True)
    pattern_changes_csv.parent.mkdir(parents=True, exist_ok=True)

    alloc_df.to_csv(capital_alloc_csv, index=False, encoding="utf-8-sig")
    changes_df.to_csv(pattern_changes_csv, index=False, encoding="utf-8-sig")
    update_cashflow_workbook_with_allocation(dist_df, changes_df, xlsx_path=xlsx_path)

    logger.info(
        "Saved %s (%d rows, %d companies)",
        capital_alloc_csv,
        len(alloc_df),
        alloc_df["company_id"].nunique(),
    )
    logger.info("Saved %s (%d YoY pattern transitions)", pattern_changes_csv, len(changes_df))
    return alloc_df, dist_df, changes_df


def main() -> None:
    """CLI entrypoint for Sprint 5 Day 32 Capital Allocation Report."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    alloc_df, dist_df, changes_df = run_capital_allocation_report()
    latest_transitions = int(changes_df["is_latest_transition"].sum()) if not changes_df.empty else 0
    logger.info("92-company coverage: %d/92", alloc_df["company_id"].nunique())
    logger.info("Latest-year distribution:\n%s", dist_df.to_string(index=False))
    logger.info("Latest-year transitions: %d (total historical: %d)", latest_transitions, len(changes_df))


if __name__ == "__main__":
    main()
