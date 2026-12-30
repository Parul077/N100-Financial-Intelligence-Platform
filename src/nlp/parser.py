"""Analysis text parser and CAGR cross-validator (Sprint 5 — Day 29).

Parses text entries in ``data/raw/analysis.xlsx`` (``header=1``) across:
- ``compounded_sales_growth``
- ``compounded_profit_growth``
- ``stock_price_cagr``
- ``roe``

Primary regex pattern:
    ``r"(\\d+)\\s*Years?:?\\s*(-?[\\d.]+)%"``
(Extends ``[\\d.]+`` with optional ``-?`` to capture negative returns such as
``3 Years: -1%`` and ``1 Year: -2%`` accurately while still logging non-numeric
period labels like ``TTM:`` and ``Last Year:`` to ``output/parse_failures.csv``.)

Exports:
- ``output/analysis_parsed.csv`` (``company_id, metric_type, period_years, value_pct``)
- ``output/parse_failures.csv`` (non-matching raw text entries with reasons)
- ``output/analysis_cross_validation.csv`` (parsed vs Ratio Engine CAGR, >5% flag)
"""

from __future__ import annotations

import logging
import re
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

from src.analytics.cagr import calculate_cagr

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ANALYSIS_PATH = PROJECT_ROOT / "data" / "raw" / "analysis.xlsx"
DEFAULT_DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
DEFAULT_PARSED_CSV = PROJECT_ROOT / "output" / "analysis_parsed.csv"
DEFAULT_FAILURES_CSV = PROJECT_ROOT / "output" / "parse_failures.csv"
DEFAULT_CROSS_VAL_CSV = PROJECT_ROOT / "output" / "analysis_cross_validation.csv"

TARGET_FIELDS = [
    "compounded_sales_growth",
    "compounded_profit_growth",
    "stock_price_cagr",
    "roe",
]

# Day 29 spec pattern extended with optional minus sign for negative growth/returns.
YEARS_PATTERN = re.compile(r"(\d+)\s*Years?:?\s*(-?[\d.]+)%", re.IGNORECASE)

DIVERGENCE_THRESHOLD_PCT = 5.0

PARSED_COLUMNS = ["company_id", "metric_type", "period_years", "value_pct"]
FAILURE_COLUMNS = [
    "row_id",
    "company_id",
    "metric_type",
    "raw_value",
    "reason",
    "in_companies_table",
]
CROSS_VAL_COLUMNS = [
    "company_id",
    "metric_type",
    "period_years",
    "parsed_value_pct",
    "computed_value_pct",
    "benchmark_source",
    "divergence_pct",
    "flag_gt_5pct",
    "status",
]


def normalize_ticker(value: Any) -> str:
    """Strip whitespace and upper-case a ticker identifier."""
    if pd.isna(value):
        return ""
    return str(value).strip().upper()


def parse_metric_text(raw_text: Any) -> tuple[int, float] | None:
    """Extract ``(period_years, value_pct)`` from text like ``'10 Years: 21%'``."""
    if raw_text is None or pd.isna(raw_text):
        return None
    text = str(raw_text).strip()
    if not text:
        return None
    match = YEARS_PATTERN.search(text)
    if not match:
        return None
    try:
        period_years = int(match.group(1))
        value_pct = float(match.group(2))
    except ValueError:
        return None
    return period_years, value_pct


def classify_failure_reason(raw_text: Any) -> str:
    """Return a clear diagnostic reason for an unparseable analysis text cell."""
    if raw_text is None or pd.isna(raw_text) or not str(raw_text).strip():
        return "Empty or null text entry"
    text = " ".join(str(raw_text).split())
    if text.lower().startswith("ttm"):
        return "Non-numeric period label (TTM) — does not match '<N> Years: <X>%'"
    if text.lower().startswith("last year"):
        return "Non-numeric period label (Last Year) — does not match '<N> Years: <X>%'"
    return "Does not match regex r'(\\d+)\\s*Years?:?\\s*(-?[\\d.]+)%'"


def load_analysis_excel(path: Path = DEFAULT_ANALYSIS_PATH) -> pd.DataFrame:
    """Load core ``analysis.xlsx`` using ``header=1`` and normalise identifiers."""
    if not path.exists():
        raise FileNotFoundError(f"Analysis Excel file not found: {path}")
    df = pd.read_excel(path, header=1)
    df.columns = [str(c).strip() for c in df.columns]
    missing = ({"company_id"} | set(TARGET_FIELDS)) - set(df.columns)
    if missing:
        raise ValueError(f"analysis.xlsx missing expected columns: {sorted(missing)}")
    df["company_id"] = df["company_id"].map(normalize_ticker)
    return df


def parse_analysis_dataframe(
    df: pd.DataFrame,
    valid_companies: set[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Parse all target text fields into ``(parsed_df, failures_df)``."""
    parsed_rows: list[dict[str, Any]] = []
    failure_rows: list[dict[str, Any]] = []

    for idx, row in df.iterrows():
        row_id = row.get("id", idx)
        company_id = normalize_ticker(row.get("company_id", ""))
        in_master = (company_id in valid_companies) if valid_companies is not None else True

        for field in TARGET_FIELDS:
            raw_val = row.get(field)
            parsed = parse_metric_text(raw_val)
            if parsed is not None:
                period_years, value_pct = parsed
                parsed_rows.append(
                    {
                        "company_id": company_id,
                        "metric_type": field,
                        "period_years": period_years,
                        "value_pct": round(value_pct, 2),
                    }
                )
            else:
                clean_raw = "" if (raw_val is None or pd.isna(raw_val)) else " ".join(str(raw_val).split())
                failure_rows.append(
                    {
                        "row_id": row_id,
                        "company_id": company_id,
                        "metric_type": field,
                        "raw_value": clean_raw,
                        "reason": classify_failure_reason(raw_val),
                        "in_companies_table": in_master,
                    }
                )

    parsed_df = pd.DataFrame(parsed_rows, columns=PARSED_COLUMNS)
    if not parsed_df.empty:
        parsed_df = parsed_df.sort_values(
            ["company_id", "metric_type", "period_years"],
            ascending=[True, True, False],
        ).reset_index(drop=True)

    failures_df = pd.DataFrame(failure_rows, columns=FAILURE_COLUMNS)
    if not failures_df.empty:
        failures_df = failures_df.sort_values(
            ["company_id", "metric_type", "row_id"]
        ).reset_index(drop=True)

    return parsed_df, failures_df


def _load_db_benchmarks(
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[set[str], pd.DataFrame, pd.DataFrame]:
    """Load master company IDs, financial_ratios, and profitandloss from SQLite."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")
    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        companies = pd.read_sql_query("SELECT id AS company_id FROM companies", conn)
        ratios = pd.read_sql_query(
            """
            SELECT company_id, year, revenue_cagr_5yr, pat_cagr_5yr, return_on_equity_pct
            FROM financial_ratios
            """,
            conn,
        )
        pl = pd.read_sql_query(
            "SELECT company_id, year, sales, net_profit FROM profitandloss",
            conn,
        )

    valid_ids = set(companies["company_id"].map(normalize_ticker).tolist())
    for frame in (ratios, pl):
        frame["company_id"] = frame["company_id"].map(normalize_ticker)
        frame["year_int"] = pd.to_numeric(
            frame["year"].astype(str).str.strip().str[-4:], errors="coerce"
        )
    return valid_ids, ratios, pl


def _get_annual_pl_value(
    pl: pd.DataFrame,
    company_id: str,
    target_year: int,
    column: str,
) -> float | None:
    """Fetch a single unambiguous annual P&L value (preferring March)."""
    sub = pl.loc[(pl["company_id"] == company_id) & (pl["year_int"] == target_year)]
    if sub.empty:
        return None
    march = sub.loc[sub["year"].astype(str).str.strip().str.startswith("Mar ")]
    chosen = march if not march.empty else sub
    vals = pd.to_numeric(chosen[column], errors="coerce").dropna().drop_duplicates()
    if len(vals) == 1:
        return float(vals.iloc[0])
    return None


def _get_latest_ratio_value(
    ratios: pd.DataFrame,
    company_id: str,
    column: str,
) -> tuple[float | None, int | None]:
    """Return latest March/annual Ratio Engine value and its 4-digit year."""
    sub = ratios.loc[ratios["company_id"] == company_id].dropna(subset=["year_int"])
    if sub.empty:
        return None, None
    sub = sub.copy()
    sub["_is_mar"] = sub["year"].astype(str).str.strip().str.startswith("Mar ")
    sub = sub.sort_values(["year_int", "_is_mar"], ascending=[False, False])
    latest_year = int(sub.iloc[0]["year_int"])
    latest_rows = sub.loc[sub["year_int"] == latest_year]
    vals = pd.to_numeric(latest_rows[column], errors="coerce").dropna().drop_duplicates()
    if len(vals) == 1:
        return float(vals.iloc[0]), latest_year
    return None, latest_year


def cross_validate_parsed_metrics(
    parsed_df: pd.DataFrame,
    valid_companies: set[str],
    ratios: pd.DataFrame,
    pl: pd.DataFrame,
    threshold_pct: float = DIVERGENCE_THRESHOLD_PCT,
) -> pd.DataFrame:
    """Cross-validate parsed CAGR values against the Ratio Engine (>5% flagged)."""
    rows: list[dict[str, Any]] = []
    pl_column_map = {
        "compounded_sales_growth": "sales",
        "compounded_profit_growth": "net_profit",
    }
    ratio_5yr_map = {
        "compounded_sales_growth": "revenue_cagr_5yr",
        "compounded_profit_growth": "pat_cagr_5yr",
    }

    for rec in parsed_df.itertuples(index=False):
        cid = rec.company_id
        metric = rec.metric_type
        period = int(rec.period_years)
        parsed_val = float(rec.value_pct)

        computed_val: float | None = None
        source_label = ""
        status = "NO_BENCHMARK"

        if cid not in valid_companies:
            status = "ORPHAN_COMPANY"
            source_label = "Not in companies master table"
        elif metric == "stock_price_cagr":
            status = "DISPLAY_ONLY"
            source_label = "stock_price_cagr (display only per spec)"
        elif metric == "roe":
            roe_val, yr = _get_latest_ratio_value(ratios, cid, "return_on_equity_pct")
            computed_val = round(roe_val, 2) if roe_val is not None else None
            source_label = f"financial_ratios.return_on_equity_pct ({yr or 'latest'})"
            status = "DISPLAY_ONLY" if computed_val is not None else "NO_BENCHMARK"
        elif metric in pl_column_map:
            if period == 5:
                val, yr = _get_latest_ratio_value(ratios, cid, ratio_5yr_map[metric])
                computed_val = round(val, 2) if val is not None else None
                source_label = f"financial_ratios.{ratio_5yr_map[metric]} ({yr or 'latest'})"
            else:
                _, latest_yr = _get_latest_ratio_value(ratios, cid, ratio_5yr_map[metric])
                if latest_yr is not None:
                    start_v = _get_annual_pl_value(pl, cid, latest_yr - period, pl_column_map[metric])
                    end_v = _get_annual_pl_value(pl, cid, latest_yr, pl_column_map[metric])
                    cagr_val, cagr_flag = calculate_cagr(start_v, end_v, period)
                    if cagr_val is not None:
                        computed_val = round(cagr_val, 2)
                        source_label = (
                            f"profitandloss.{pl_column_map[metric]} "
                            f"({latest_yr - period}->{latest_yr})"
                        )
                    else:
                        source_label = f"profitandloss CAGR unavailable ({cagr_flag})"

            if computed_val is not None:
                diff = abs(parsed_val - computed_val)
                status = "REVIEW_REQUIRED" if diff > threshold_pct else "OK"
            else:
                status = "NO_BENCHMARK"

        divergence_pct: float | None = None
        flag_gt_5 = False
        if computed_val is not None:
            divergence_pct = round(parsed_val - computed_val, 2)
            flag_gt_5 = abs(divergence_pct) > threshold_pct

        rows.append(
            {
                "company_id": cid,
                "metric_type": metric,
                "period_years": period,
                "parsed_value_pct": round(parsed_val, 2),
                "computed_value_pct": computed_val,
                "benchmark_source": source_label,
                "divergence_pct": divergence_pct,
                "flag_gt_5pct": flag_gt_5,
                "status": status,
            }
        )

    return pd.DataFrame(rows, columns=CROSS_VAL_COLUMNS)


def run_parser(
    analysis_path: Path = DEFAULT_ANALYSIS_PATH,
    db_path: Path = DEFAULT_DB_PATH,
    parsed_csv_path: Path = DEFAULT_PARSED_CSV,
    failures_csv_path: Path = DEFAULT_FAILURES_CSV,
    cross_val_csv_path: Path = DEFAULT_CROSS_VAL_CSV,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Run end-to-end Day 29 parsing, failure logging, and CAGR cross-validation."""
    df = load_analysis_excel(analysis_path)
    valid_companies, ratios, pl = _load_db_benchmarks(db_path)

    parsed_df, failures_df = parse_analysis_dataframe(df, valid_companies=valid_companies)
    cross_val_df = cross_validate_parsed_metrics(
        parsed_df=parsed_df,
        valid_companies=valid_companies,
        ratios=ratios,
        pl=pl,
    )

    for out_path in (parsed_csv_path, failures_csv_path, cross_val_csv_path):
        out_path.parent.mkdir(parents=True, exist_ok=True)

    parsed_df.to_csv(parsed_csv_path, index=False, encoding="utf-8-sig")
    failures_df.to_csv(failures_csv_path, index=False, encoding="utf-8-sig")
    cross_val_df.to_csv(cross_val_csv_path, index=False, encoding="utf-8-sig")

    logger.info("Saved %s (%d parsed rows)", parsed_csv_path, len(parsed_df))
    logger.info("Saved %s (%d parse failures)", failures_csv_path, len(failures_df))
    logger.info("Saved %s (%d cross-validation rows)", cross_val_csv_path, len(cross_val_df))

    return parsed_df, failures_df, cross_val_df


def main() -> None:
    """CLI entrypoint for Sprint 5 Day 29 analysis text parser."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    parsed_df, failures_df, cross_val_df = run_parser()
    review_count = int((cross_val_df["status"] == "REVIEW_REQUIRED").sum())
    logger.info("Total text cells processed: %d", len(parsed_df) + len(failures_df))
    logger.info("CAGR divergence > 5%% flagged for manual review: %d", review_count)


if __name__ == "__main__":
    main()
