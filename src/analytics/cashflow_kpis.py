
import logging
import math
import sqlite3
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.analytics.cagr import calculate_cagr

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
DEFAULT_INTELLIGENCE_XLSX = PROJECT_ROOT / "output" / "cashflow_intelligence.xlsx"
DEFAULT_DISTRESS_CSV = PROJECT_ROOT / "output" / "distress_alerts.csv"

REQUIRED_INTELLIGENCE_COLUMNS = [
    "company_id",
    "sector",
    "cfo_quality_score",
    "cfo_quality_label",
    "capex_intensity_pct",
    "capex_label",
    "fcf_cagr_5yr",
    "fcf_conversion_pct",
    "distress_flag",
    "deleveraging_flag",
    "capital_allocation_label",
]

FULL_INTELLIGENCE_COLUMNS = REQUIRED_INTELLIGENCE_COLUMNS + [
    "company_name",
    "year",
    "cfo_cr",
    "cfi_cr",
    "cff_cr",
    "free_cash_flow_cr",
    "net_profit_cr",
    "fcf_cagr_5yr_flag",
    "data_note",
]

DISTRESS_CSV_COLUMNS = [
    "company_id",
    "company_name",
    "sector",
    "year",
    "cfo_cr",
    "cfi_cr",
    "cff_cr",
    "free_cash_flow_cr",
    "net_profit_cr",
    "capital_allocation_label",
    "sector_context",
    "alert_reason",
]


def _valid_number(value) -> bool:
    """Return True for finite numeric values."""
    if value is None:
        return False

    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def calculate_free_cash_flow(
    operating_activity: Optional[float],
    investing_activity: Optional[float],
) -> Optional[float]:
    """Calculate FCF as CFO + CFI."""
    if not (
        _valid_number(operating_activity)
        and _valid_number(investing_activity)
    ):
        return None

    return float(operating_activity) + float(investing_activity)


def classify_cfo_quality(score: Optional[float]) -> Optional[str]:
    """Classify CFO/PAT quality score."""
    if not _valid_number(score):
        return None

    if score > 1.0:
        return "High Quality"
    if score >= 0.5:
        return "Moderate"
    return "Accrual Risk"


def calculate_cfo_quality_score(
    cfo_values: Sequence[float],
    pat_values: Sequence[float],
) -> Optional[float]:
    """
    Calculate the average CFO/PAT ratio across five valid
    consecutive annual observations.

    Inputs must be supplied in chronological order.
    Zero PAT observations are invalid.
    """
    if len(cfo_values) != len(pat_values):
        return None

    if len(cfo_values) < 5:
        return None

    cfo_pat_ratios = []

    for cfo, pat in zip(cfo_values[-5:], pat_values[-5:]):
        if not (_valid_number(cfo) and _valid_number(pat)):
            return None

        if float(pat) == 0:
            return None

        cfo_pat_ratios.append(float(cfo) / float(pat))

    return sum(cfo_pat_ratios) / 5


def classify_capex_intensity(
    intensity: Optional[float],
) -> Optional[str]:
    """Classify capital expenditure intensity."""
    if not _valid_number(intensity):
        return None

    if intensity < 3:
        return "Asset Light"
    if intensity <= 8:
        return "Moderate"
    return "Capital Intensive"


def calculate_capex_intensity(
    investing_activity: Optional[float],
    sales: Optional[float],
) -> Optional[float]:
    """Calculate absolute CFI as a percentage of sales."""
    if not (
        _valid_number(investing_activity)
        and _valid_number(sales)
    ):
        return None

    if float(sales) == 0:
        return None

    return abs(float(investing_activity)) / float(sales) * 100


def calculate_fcf_conversion_rate(
    free_cash_flow: Optional[float],
    operating_profit: Optional[float],
) -> Optional[float]:
    """Calculate FCF as a percentage of operating profit."""
    if not (
        _valid_number(free_cash_flow)
        and _valid_number(operating_profit)
    ):
        return None

    if float(operating_profit) == 0:
        return None

    return float(free_cash_flow) / float(operating_profit) * 100


def get_cash_flow_sign(value: Optional[float]) -> Optional[int]:
    """Return 1 for positive, -1 for negative, and 0 for zero."""
    if not _valid_number(value):
        return None

    value = float(value)

    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


def classify_capital_allocation(
    cfo: Optional[float],
    cfi: Optional[float],
    cff: Optional[float],
    cfo_quality_score: Optional[float] = None,
) -> Optional[str]:
    """
    Classify capital allocation using CFO, CFI, and CFF signs.

    For (+, -, -), a valid five-year CFO quality score
    above 1.0 identifies Shareholder Returns.
    """
    signs = (
        get_cash_flow_sign(cfo),
        get_cash_flow_sign(cfi),
        get_cash_flow_sign(cff),
    )

    if any(sign is None for sign in signs):
        return None

    patterns = {
        (1, 1, -1): "Liquidating Assets",
        (-1, 1, 1): "Distress Signal",
        (-1, -1, 1): "Growth Funded by Debt",
        (1, 1, 1): "Cash Accumulator",
        (-1, -1, -1): "Pre-Revenue",
        (1, -1, 1): "Mixed",
    }

    if signs == (1, -1, -1):
        if not _valid_number(cfo_quality_score):
            return None

        if float(cfo_quality_score) > 1.0:
            return "Shareholder Returns"

        return "Reinvestor"

    return patterns.get(signs)



def get_capital_allocation_status(
    cfo,
    cfi,
    cff,
    cfo_quality_score=None,
):
    """Explain why a capital-allocation pattern is unclassified."""

    signs = (
        get_cash_flow_sign(cfo),
        get_cash_flow_sign(cfi),
        get_cash_flow_sign(cff),
    )

    if any(sign is None for sign in signs):
        return "MISSING_CASH_FLOW_DATA"

    if 0 in signs:
        return "ZERO_SIGN_PATTERN_NOT_DEFINED"

    if signs == (1, -1, -1):
        if not _valid_number(cfo_quality_score):
            return "INSUFFICIENT_CFO_QUALITY_HISTORY"

    return "CLASSIFIED"


# =====================================================================
# Sprint 5 — Day 31: Cash Flow Intelligence Module
# =====================================================================


def detect_distress_signal(
    cfo: Optional[float],
    cff: Optional[float],
) -> bool:
    """Return True when CFO < 0 and CFF > 0 in the latest year."""
    if not (_valid_number(cfo) and _valid_number(cff)):
        return False
    return float(cfo) < 0.0 and float(cff) > 0.0


def detect_deleveraging(
    cff: Optional[float],
    prev_borrowings: Optional[float],
    curr_borrowings: Optional[float],
) -> bool:
    """Return True when CFF < 0 and borrowings declined year-over-year."""
    if not (
        _valid_number(cff)
        and _valid_number(prev_borrowings)
        and _valid_number(curr_borrowings)
    ):
        return False
    return float(cff) < 0.0 and float(curr_borrowings) < float(prev_borrowings)


def _norm_ticker(val: Any) -> str:
    if pd.isna(val):
        return ""
    return str(val).strip().upper()


def _extract_year_int(val: Any) -> Optional[int]:
    if pd.isna(val):
        return None
    text = str(val).strip()
    if len(text) >= 4 and text[-4:].isdigit():
        return int(text[-4:])
    try:
        return int(float(text))
    except (TypeError, ValueError):
        return None


def _single_unambiguous(series: pd.Series) -> tuple[Optional[float], bool]:
    """Return (value, had_conflict) using unambiguous non-null values."""
    clean = (
        pd.to_numeric(series, errors="coerce")
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )
    uniq = clean.drop_duplicates()
    if len(uniq) == 1:
        return float(uniq.iloc[0]), False
    if len(uniq) == 0:
        return None, False
    return None, True


def _dedup_annual(df: pd.DataFrame, numeric_cols: list[str]) -> pd.DataFrame:
    """Collapse to one row per (company_id, year_int), preferring March records."""
    if df.empty:
        return pd.DataFrame(columns=["company_id", "year_int", "year", "conflict_cols"] + numeric_cols)

    work = df.copy()
    work["company_id"] = work["company_id"].map(_norm_ticker)
    work["year_int"] = work["year"].map(_extract_year_int)
    work = work.dropna(subset=["year_int"]).copy()
    work["year_int"] = work["year_int"].astype(int)
    work["_is_mar"] = work["year"].astype(str).str.strip().str.startswith("Mar ")

    rows: list[dict[str, Any]] = []
    for (cid, yr), grp in work.groupby(["company_id", "year_int"], sort=True):
        march = grp.loc[grp["_is_mar"]]
        chosen = march if not march.empty else grp
        row: dict[str, Any] = {
            "company_id": cid,
            "year_int": int(yr),
            "year": str(chosen.iloc[-1]["year"]).strip(),
        }
        conflicts: list[str] = []
        for col in numeric_cols:
            val, conflicted = _single_unambiguous(chosen[col]) if col in chosen.columns else (None, False)
            row[col] = val
            if conflicted:
                conflicts.append(col)
        row["conflict_cols"] = ", ".join(conflicts)
        rows.append(row)

    return pd.DataFrame(rows).sort_values(["company_id", "year_int"]).reset_index(drop=True)


def build_cashflow_intelligence(
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute Cash Flow Intelligence metrics and distress alerts for all 92 companies."""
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
            "SELECT company_id, year, sales, operating_profit, net_profit FROM profitandloss",
            conn,
        )
        bs_raw = pd.read_sql_query(
            "SELECT company_id, year, borrowings FROM balancesheet",
            conn,
        )

    companies["company_id"] = companies["company_id"].map(_norm_ticker)
    companies["company_name"] = (
        companies["company_name"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    )
    sectors["company_id"] = sectors["company_id"].map(_norm_ticker)
    sectors["sector"] = sectors["sector"].fillna("Unclassified").astype(str).str.strip()
    sector_map = dict(zip(sectors["company_id"], sectors["sector"]))

    cf = _dedup_annual(cf_raw, ["operating_activity", "investing_activity", "financing_activity"])
    pl = _dedup_annual(pl_raw, ["sales", "operating_profit", "net_profit"])
    bs = _dedup_annual(bs_raw, ["borrowings"])

    intel_rows: list[dict[str, Any]] = []
    alert_rows: list[dict[str, Any]] = []

    for rec in companies.sort_values("company_id").itertuples(index=False):
        cid = rec.company_id
        cname = rec.company_name
        sector = sector_map.get(cid, "Unclassified")

        c_cf = cf.loc[cf["company_id"] == cid].sort_values("year_int")
        c_pl = pl.loc[pl["company_id"] == cid].sort_values("year_int")
        c_bs = bs.loc[bs["company_id"] == cid].sort_values("year_int")

        panel = c_cf.merge(
            c_pl[["company_id", "year_int", "sales", "operating_profit", "net_profit"]],
            on=["company_id", "year_int"],
            how="left",
        ).sort_values("year_int")

        notes: list[str] = []
        if not c_cf.empty:
            last_cf = c_cf.iloc[-1]
            latest_year_str = str(last_cf["year"])
            latest_year_int = int(last_cf["year_int"])
            cfo_latest = last_cf["operating_activity"]
            cfi_latest = last_cf["investing_activity"]
            cff_latest = last_cf["financing_activity"]
            if last_cf["conflict_cols"]:
                notes.append(f"Conflicting duplicate CF ({latest_year_str}): {last_cf['conflict_cols']}")
        else:
            latest_year_str = ""
            latest_year_int = None
            cfo_latest = cfi_latest = cff_latest = None
            notes.append("No cashflow records")

        fcf_latest = calculate_free_cash_flow(cfo_latest, cfi_latest)

        # Match latest P&L for the same year_int (fallback to latest available P&L)
        pl_match = c_pl.loc[c_pl["year_int"] == latest_year_int] if latest_year_int is not None else pd.DataFrame()
        if pl_match.empty and not c_pl.empty:
            pl_match = c_pl.tail(1)
        if not pl_match.empty:
            sales_latest = pl_match.iloc[-1]["sales"]
            op_profit_latest = pl_match.iloc[-1]["operating_profit"]
            net_profit_latest = pl_match.iloc[-1]["net_profit"]
        else:
            sales_latest = op_profit_latest = net_profit_latest = None

        # 5-year CFO quality score (last 5 matched observations)
        matched_5 = panel.dropna(subset=["operating_activity", "net_profit"])
        cfo_quality_score = calculate_cfo_quality_score(
            matched_5["operating_activity"].tolist(),
            matched_5["net_profit"].tolist(),
        )
        cfo_quality_label = classify_cfo_quality(cfo_quality_score)

        # CapEx intensity & FCF conversion
        capex_intensity = calculate_capex_intensity(cfi_latest, sales_latest)
        capex_label = classify_capex_intensity(capex_intensity)
        fcf_conversion = calculate_fcf_conversion_rate(fcf_latest, op_profit_latest)

        # 5-year FCF CAGR (year_int - 5 -> latest year_int)
        fcf_cagr_5yr: Optional[float] = None
        fcf_cagr_flag: Optional[str] = "INSUFFICIENT"
        if latest_year_int is not None and fcf_latest is not None:
            base_cf = c_cf.loc[c_cf["year_int"] == (latest_year_int - 5)]
            if not base_cf.empty:
                fcf_base = calculate_free_cash_flow(
                    base_cf.iloc[-1]["operating_activity"],
                    base_cf.iloc[-1]["investing_activity"],
                )
                fcf_cagr_5yr, fcf_cagr_flag = calculate_cagr(fcf_base, fcf_latest, 5)
            else:
                fcf_cagr_flag = "INSUFFICIENT"

        # Distress & deleveraging flags
        distress_flag = detect_distress_signal(cfo_latest, cff_latest)

        deleveraging_flag = False
        if latest_year_int is not None and not c_bs.empty:
            curr_b = c_bs.loc[c_bs["year_int"] == latest_year_int, "borrowings"]
            prev_b = c_bs.loc[c_bs["year_int"] == (latest_year_int - 1), "borrowings"]
            if not curr_b.empty and not prev_b.empty:
                deleveraging_flag = detect_deleveraging(
                    cff_latest,
                    prev_b.iloc[-1],
                    curr_b.iloc[-1],
                )

        # Capital allocation 8-pattern label
        cap_alloc = classify_capital_allocation(
            cfo_latest,
            cfi_latest,
            cff_latest,
            cfo_quality_score=cfo_quality_score,
        )
        if cap_alloc is None:
            status = get_capital_allocation_status(
                cfo_latest, cfi_latest, cff_latest, cfo_quality_score=cfo_quality_score
            )
            if status == "INSUFFICIENT_CFO_QUALITY_HISTORY":
                # Sub-classify (+,-,-) cleanly if <5yr CFO/PAT history
                cap_alloc = "Reinvestor"
                notes.append("(+,-,-) assigned Reinvestor (<5yr CFO/PAT history)")
            elif status == "CLASSIFIED":
                cap_alloc = "Unclassified (-,+,-)"
            else:
                cap_alloc = status

        def _r2(v: Optional[float]) -> Optional[float]:
            return round(float(v), 2) if _valid_number(v) else None

        intel_row = {
            "company_id": cid,
            "sector": sector,
            "cfo_quality_score": round(float(cfo_quality_score), 3) if _valid_number(cfo_quality_score) else None,
            "cfo_quality_label": cfo_quality_label or "Insufficient Data",
            "capex_intensity_pct": _r2(capex_intensity),
            "capex_label": capex_label or "N/A",
            "fcf_cagr_5yr": _r2(fcf_cagr_5yr),
            "fcf_conversion_pct": _r2(fcf_conversion),
            "distress_flag": bool(distress_flag),
            "deleveraging_flag": bool(deleveraging_flag),
            "capital_allocation_label": cap_alloc,
            "company_name": cname,
            "year": latest_year_str,
            "cfo_cr": _r2(cfo_latest),
            "cfi_cr": _r2(cfi_latest),
            "cff_cr": _r2(cff_latest),
            "free_cash_flow_cr": _r2(fcf_latest),
            "net_profit_cr": _r2(net_profit_latest),
            "fcf_cagr_5yr_flag": fcf_cagr_flag or "OK",
            "data_note": "; ".join(notes),
        }
        intel_rows.append(intel_row)

        if distress_flag:
            is_fin = sector.lower() == "financials"
            ctx = (
                "Financials (negative CFO often reflects loan-book expansion)"
                if is_fin
                else "Non-Financials (operating cash burn funded via financing)"
            )
            alert_rows.append(
                {
                    "company_id": cid,
                    "company_name": cname,
                    "sector": sector,
                    "year": latest_year_str,
                    "cfo_cr": _r2(cfo_latest),
                    "cfi_cr": _r2(cfi_latest),
                    "cff_cr": _r2(cff_latest),
                    "free_cash_flow_cr": _r2(fcf_latest),
                    "net_profit_cr": _r2(net_profit_latest),
                    "capital_allocation_label": cap_alloc,
                    "sector_context": ctx,
                    "alert_reason": (
                        f"CFO ({_r2(cfo_latest):,.2f} Cr) < 0 while CFF ({_r2(cff_latest):,.2f} Cr) > 0"
                    ),
                }
            )

    intel_df = pd.DataFrame(intel_rows, columns=FULL_INTELLIGENCE_COLUMNS)
    alerts_df = pd.DataFrame(alert_rows, columns=DISTRESS_CSV_COLUMNS)
    if not alerts_df.empty:
        alerts_df = alerts_df.sort_values("cfo_cr", ascending=True).reset_index(drop=True)

    return intel_df, alerts_df


def _autosize_columns(ws, max_width: int = 42) -> None:
    for col_idx in range(1, ws.max_column + 1):
        letter = get_column_letter(col_idx)
        max_len = 0
        for row_idx in range(1, ws.max_row + 1):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                max_len = max(max_len, len(str(val)))
        ws.column_dimensions[letter].width = min(max(max_len + 3, 12), max_width)


def _write_styled_sheet(ws, df: pd.DataFrame) -> None:
    header_fill = PatternFill("solid", fgColor="17365D")
    header_font = Font(color="FFFFFF", bold=True)
    red_fill = PatternFill("solid", fgColor="F4CCCC")
    red_font = Font(color="990000", bold=True)
    green_fill = PatternFill("solid", fgColor="D9EAD3")
    green_font = Font(color="274E13", bold=True)
    amber_fill = PatternFill("solid", fgColor="FFF2CC")
    amber_font = Font(color="7F6000", bold=True)
    thin = Border(
        left=Side(style="thin", color="D9E1F2"),
        right=Side(style="thin", color="D9E1F2"),
        top=Side(style="thin", color="D9E1F2"),
        bottom=Side(style="thin", color="D9E1F2"),
    )

    headers = list(df.columns)
    for col_idx, name in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin

    num_formats = {
        "cfo_quality_score": "0.000",
        "capex_intensity_pct": "0.00",
        "fcf_cagr_5yr": "0.00",
        "fcf_conversion_pct": "0.00",
        "cfo_cr": "#,##0.00",
        "cfi_cr": "#,##0.00",
        "cff_cr": "#,##0.00",
        "free_cash_flow_cr": "#,##0.00",
        "net_profit_cr": "#,##0.00",
    }

    for row_idx, row in enumerate(df.itertuples(index=False, name=None), start=2):
        for col_idx, (col_name, val) in enumerate(zip(headers, row), start=1):
            clean = None if pd.isna(val) else val
            cell = ws.cell(row=row_idx, column=col_idx, value=clean)
            cell.border = thin
            if col_name in num_formats and clean is not None:
                cell.number_format = num_formats[col_name]
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if col_name == "distress_flag" and clean is True:
                cell.fill = red_fill
                cell.font = red_font
            elif col_name == "deleveraging_flag" and clean is True:
                cell.fill = green_fill
                cell.font = green_font
            elif col_name == "cfo_quality_label":
                if clean == "High Quality":
                    cell.fill = green_fill
                    cell.font = green_font
                elif clean == "Accrual Risk":
                    cell.fill = red_fill
                    cell.font = red_font
                elif clean == "Moderate":
                    cell.fill = amber_fill
                    cell.font = amber_font

    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "C2" if len(headers) >= 3 else "A2"
    ws.auto_filter.ref = ws.dimensions
    _autosize_columns(ws)


def export_cashflow_intelligence(
    intel_df: pd.DataFrame,
    alerts_df: pd.DataFrame,
    xlsx_path: Path = DEFAULT_INTELLIGENCE_XLSX,
    csv_path: Path = DEFAULT_DISTRESS_CSV,
) -> tuple[Path, Path]:
    """Export cashflow_intelligence.xlsx and distress_alerts.csv."""
    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws_main = wb.active
    ws_main.title = "Cash Flow Intelligence"
    _write_styled_sheet(ws_main, intel_df)

    ws_alerts = wb.create_sheet("Distress Alerts")
    _write_styled_sheet(ws_alerts, alerts_df)

    ws_summary = wb.create_sheet("Summary")
    summary_rows = [
        ("Metric", "Value"),
        ("Total Companies", int(len(intel_df))),
        ("High Quality CFO (>1.0)", int((intel_df["cfo_quality_label"] == "High Quality").sum())),
        ("Moderate CFO (0.5-1.0)", int((intel_df["cfo_quality_label"] == "Moderate").sum())),
        ("Accrual Risk CFO (<0.5)", int((intel_df["cfo_quality_label"] == "Accrual Risk").sum())),
        ("Asset Light (<3%)", int((intel_df["capex_label"] == "Asset Light").sum())),
        ("Moderate CapEx (3-8%)", int((intel_df["capex_label"] == "Moderate").sum())),
        ("Capital Intensive (>8%)", int((intel_df["capex_label"] == "Capital Intensive").sum())),
        ("Distress Alerts (CFO < 0 & CFF > 0)", int(intel_df["distress_flag"].sum())),
        ("Deleveraging (CFF < 0 & Debt Declining)", int(intel_df["deleveraging_flag"].sum())),
    ]
    for r_idx, (k, v) in enumerate(summary_rows, start=1):
        ws_summary.cell(row=r_idx, column=1, value=k)
        ws_summary.cell(row=r_idx, column=2, value=v)
    ws_summary.column_dimensions["A"].width = 40
    ws_summary.column_dimensions["B"].width = 18

    wb.save(xlsx_path)
    alerts_df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    logger.info("Saved %s (%d companies)", xlsx_path, len(intel_df))
    logger.info("Saved %s (%d distress alerts)", csv_path, len(alerts_df))
    return xlsx_path, csv_path


def run_cashflow_intelligence(
    db_path: Path = DEFAULT_DB_PATH,
    xlsx_path: Path = DEFAULT_INTELLIGENCE_XLSX,
    csv_path: Path = DEFAULT_DISTRESS_CSV,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run Day 31 Cash Flow Intelligence pipeline and export deliverables."""
    intel_df, alerts_df = build_cashflow_intelligence(db_path=db_path)
    export_cashflow_intelligence(intel_df, alerts_df, xlsx_path=xlsx_path, csv_path=csv_path)
    return intel_df, alerts_df


def main() -> None:
    """CLI entrypoint for Sprint 5 Day 31 Cash Flow Intelligence."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    intel_df, alerts_df = run_cashflow_intelligence()
    logger.info(
        "Distress alerts: %d | Deleveraging: %d",
        len(alerts_df),
        int(intel_df["deleveraging_flag"].sum()),
    )


if __name__ == "__main__":
    main()
