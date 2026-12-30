"""Valuation & market data analytics module (Sprint 4 — Day 26).

Uses ``data/raw/market_cap.xlsx`` (SIMULATED market valuation data) together
with SQLite company, sector, and financial ratio tables to compute:
- FCF Yield (%) = free_cash_flow_cr / market_cap_crore * 100
- Sector median P/E and EV/EBITDA in the latest year
- Overvaluation flags:
    * Caution  : P/E > sector_median_PE * 1.5
    * Discount : P/E < sector_median_PE * 0.7
    * Fair     : otherwise
- 5-year median valuation multiples (ending in the latest year)

Exports:
- ``output/valuation_summary.xlsx`` (92 companies + Sector Summary + Notes)
- ``output/valuation_flags.csv`` (only Caution and Discount flagged companies)
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
DEFAULT_MARKET_CAP_PATH = PROJECT_ROOT / "data" / "raw" / "market_cap.xlsx"
DEFAULT_SUMMARY_XLSX = PROJECT_ROOT / "output" / "valuation_summary.xlsx"
DEFAULT_FLAGS_CSV = PROJECT_ROOT / "output" / "valuation_flags.csv"

OVERVALUATION_MULTIPLIER = 1.5
DISCOUNT_MULTIPLIER = 0.7
EV_EBITDA_CAUTION_MULTIPLIER = 1.2
SIMULATED_NOTE = "SIMULATED (market_cap.xlsx)"

REQUIRED_SUMMARY_COLUMNS = [
    "company_id",
    "company_name",
    "sector",
    "P/E",
    "P/B",
    "EV/EBITDA",
    "FCF_yield_pct",
    "5yr_median_PE",
    "PE_vs_sector_median_pct",
    "flag",
]

FULL_SUMMARY_COLUMNS = REQUIRED_SUMMARY_COLUMNS + [
    "year",
    "market_cap_crore",
    "enterprise_value_crore",
    "free_cash_flow_cr",
    "sector_median_PE",
    "5yr_median_PB",
    "5yr_median_EV_EBITDA",
    "sector_median_EV_EBITDA",
    "ev_ebitda_vs_sector_pct",
    "ev_ebitda_flag",
    "dividend_yield_pct",
    "sector_pe_rank",
    "fcf_yield_rank",
    "fcf_note",
    "data_source",
]

FLAGS_CSV_COLUMNS = [
    "company_id",
    "company_name",
    "sector",
    "year",
    "P/E",
    "sector_median_PE",
    "PE_vs_sector_median_pct",
    "5yr_median_PE",
    "P/B",
    "EV/EBITDA",
    "FCF_yield_pct",
    "market_cap_crore",
    "dividend_yield_pct",
    "flag",
    "rationale",
    "data_source",
]

# OpenPyXL styling consistent with Day 20 peer_comparison.xlsx
HEADER_FILL = PatternFill("solid", fgColor="17365D")
HEADER_FONT = Font(color="FFFFFF", bold=True)
CAUTION_FILL = PatternFill("solid", fgColor="F4CCCC")
CAUTION_FONT = Font(color="990000", bold=True)
DISCOUNT_FILL = PatternFill("solid", fgColor="D9EAD3")
DISCOUNT_FONT = Font(color="274E13", bold=True)
FAIR_FILL = PatternFill("solid", fgColor="E8F0FE")
FAIR_FONT = Font(color="17365D", bold=False)
NOTE_FILL = PatternFill("solid", fgColor="FFF2CC")
THIN_BORDER = Border(
    left=Side(style="thin", color="D9E1F2"),
    right=Side(style="thin", color="D9E1F2"),
    top=Side(style="thin", color="D9E1F2"),
    bottom=Side(style="thin", color="D9E1F2"),
)


def normalize_ticker(value: Any) -> str:
    """Normalise NSE ticker by stripping whitespace and upper-casing."""
    if pd.isna(value):
        return ""
    return str(value).strip().upper()


def _clean_text(value: Any) -> str:
    """Collapse internal whitespace/newlines in text fields."""
    if pd.isna(value):
        return ""
    return " ".join(str(value).split())


def _extract_year_int(value: Any) -> int | None:
    """Extract 4-digit calendar/financial year integer from period labels."""
    if pd.isna(value):
        return None
    text = str(value).strip()
    if len(text) >= 4 and text[-4:].isdigit():
        return int(text[-4:])
    try:
        return int(float(text))
    except (TypeError, ValueError):
        return None


def _single_unambiguous_value(series: pd.Series) -> tuple[float | None, str]:
    """Return a single unambiguous numeric value, or None if missing/conflicting."""
    numeric = (
        pd.to_numeric(series, errors="coerce")
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )
    unique_values = numeric.drop_duplicates()
    if len(unique_values) == 1:
        return float(unique_values.iloc[0]), ""
    if len(unique_values) == 0:
        return None, "Missing FCF"
    vals = ", ".join(f"{float(v):,.2f}" for v in unique_values.tolist())
    return None, f"Conflicting duplicate FCF values in source: [{vals}]"


def compute_fcf_yield(
    free_cash_flow_cr: float | None,
    market_cap_crore: float | None,
) -> float | None:
    """Compute FCF yield (%) = FCF / market_cap_crore * 100."""
    if (
        free_cash_flow_cr is None
        or market_cap_crore is None
        or pd.isna(free_cash_flow_cr)
        or pd.isna(market_cap_crore)
    ):
        return None
    market_cap = float(market_cap_crore)
    if market_cap <= 0:
        return None
    return round((float(free_cash_flow_cr) / market_cap) * 100.0, 4)


def classify_pe_flag(
    pe_ratio: float | None,
    sector_median_pe: float | None,
    caution_multiplier: float = OVERVALUATION_MULTIPLIER,
    discount_multiplier: float = DISCOUNT_MULTIPLIER,
) -> str:
    """Classify P/E relative to sector median as Caution, Discount, Fair, or N/A."""
    if (
        pe_ratio is None
        or sector_median_pe is None
        or pd.isna(pe_ratio)
        or pd.isna(sector_median_pe)
    ):
        return "N/A"
    pe_val = float(pe_ratio)
    med_val = float(sector_median_pe)
    if pe_val <= 0 or med_val <= 0:
        return "N/A"
    if pe_val > med_val * caution_multiplier:
        return "Caution"
    if pe_val < med_val * discount_multiplier:
        return "Discount"
    return "Fair"


def compute_pe_vs_sector_pct(
    pe_ratio: float | None,
    sector_median_pe: float | None,
) -> float | None:
    """Compute percentage difference of P/E versus sector median P/E."""
    if (
        pe_ratio is None
        or sector_median_pe is None
        or pd.isna(pe_ratio)
        or pd.isna(sector_median_pe)
    ):
        return None
    med_val = float(sector_median_pe)
    if med_val <= 0:
        return None
    return round(((float(pe_ratio) - med_val) / med_val) * 100.0, 2)


def load_market_cap_excel(path: Path = DEFAULT_MARKET_CAP_PATH) -> pd.DataFrame:
    """Load supplementary market_cap.xlsx (header=0) and normalise identifiers."""
    if not path.exists():
        raise FileNotFoundError(f"Market cap file not found: {path}")
    df = pd.read_excel(path, header=0)
    df.columns = [str(c).strip() for c in df.columns]
    required = {
        "company_id",
        "year",
        "market_cap_crore",
        "enterprise_value_crore",
        "pe_ratio",
        "pb_ratio",
        "ev_ebitda",
        "dividend_yield_pct",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"market_cap.xlsx missing columns: {sorted(missing)}")

    df["company_id"] = df["company_id"].map(normalize_ticker)
    df["year_int"] = df["year"].map(_extract_year_int)
    for col in [
        "market_cap_crore",
        "enterprise_value_crore",
        "pe_ratio",
        "pb_ratio",
        "ev_ebitda",
        "dividend_yield_pct",
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def load_reference_tables(
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load companies, sectors, and financial_ratios (FCF) from SQLite."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")
    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        companies = pd.read_sql_query(
            "SELECT id AS company_id, company_name FROM companies", conn
        )
        sectors = pd.read_sql_query(
            "SELECT company_id, broad_sector AS sector FROM sectors", conn
        )
        ratios = pd.read_sql_query(
            "SELECT company_id, year, free_cash_flow_cr FROM financial_ratios",
            conn,
        )

    companies["company_id"] = companies["company_id"].map(normalize_ticker)
    companies["company_name"] = companies["company_name"].map(_clean_text)
    sectors["company_id"] = sectors["company_id"].map(normalize_ticker)
    sectors["sector"] = sectors["sector"].map(_clean_text)
    ratios["company_id"] = ratios["company_id"].map(normalize_ticker)
    ratios["year_int"] = ratios["year"].map(_extract_year_int)
    ratios["free_cash_flow_cr"] = pd.to_numeric(
        ratios["free_cash_flow_cr"], errors="coerce"
    )
    return companies, sectors, ratios


def _resolve_annual_fcf(ratios: pd.DataFrame, target_year: int) -> pd.DataFrame:
    """Resolve one unambiguous FCF per company for target_year (preferring March)."""
    subset = ratios.loc[ratios["year_int"] == target_year].copy()
    rows: list[dict[str, Any]] = []
    for company_id, group in subset.groupby("company_id", sort=True):
        march_rows = group.loc[
            group["year"].astype(str).str.strip().str.startswith("Mar ")
        ]
        chosen = march_rows if not march_rows.empty else group
        fcf_val, note = _single_unambiguous_value(chosen["free_cash_flow_cr"])
        if note:
            logger.warning("%s (%s): %s", company_id, target_year, note)
        rows.append(
            {
                "company_id": company_id,
                "free_cash_flow_cr": fcf_val,
                "fcf_note": note,
            }
        )
    return pd.DataFrame(rows, columns=["company_id", "free_cash_flow_cr", "fcf_note"])


def _build_rationale(row: pd.Series) -> str:
    """Generate a concise human-readable rationale for Caution/Discount flags."""
    flag = row["flag"]
    pe = row["P/E"]
    med = row["sector_median_PE"]
    diff_pct = row["PE_vs_sector_median_pct"]
    sector = row["sector"]
    if flag == "Caution":
        return (
            f"P/E ({pe:.2f}x) is {diff_pct:+.1f}% above {sector} median "
            f"({med:.2f}x), exceeding 1.5x threshold"
        )
    if flag == "Discount":
        return (
            f"P/E ({pe:.2f}x) is {diff_pct:+.1f}% below {sector} median "
            f"({med:.2f}x), under 0.7x threshold"
        )
    return f"P/E ({pe:.2f}x) is within 0.7x-1.5x of {sector} median ({med:.2f}x)"


def build_valuation_summary(
    market_cap: pd.DataFrame,
    companies: pd.DataFrame,
    sectors: pd.DataFrame,
    ratios: pd.DataFrame,
    as_of_year: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compute valuation summary, flagged subset, and sector summary DataFrames."""
    valid_years = sorted(market_cap["year_int"].dropna().astype(int).unique())
    if not valid_years:
        raise ValueError("No valid reporting years found in market_cap data.")

    latest_year = int(as_of_year) if as_of_year is not None else int(valid_years[-1])
    window_start = latest_year - 4  # inclusive 5-year window ending in latest_year

    # 5-year median multiples per company (2020-2024 when latest_year=2024)
    hist_5yr = market_cap.loc[
        market_cap["year_int"].between(window_start, latest_year)
    ].copy()
    medians_5yr = (
        hist_5yr.groupby("company_id", as_index=False)
        .agg(
            **{
                "5yr_median_PE": ("pe_ratio", "median"),
                "5yr_median_PB": ("pb_ratio", "median"),
                "5yr_median_EV_EBITDA": ("ev_ebitda", "median"),
            }
        )
    )

    latest_mc = market_cap.loc[market_cap["year_int"] == latest_year].copy()
    if latest_mc["company_id"].duplicated().any():
        latest_mc = latest_mc.drop_duplicates(subset=["company_id"], keep="last")

    fcf_df = _resolve_annual_fcf(ratios, latest_year)

    df = (
        companies[["company_id", "company_name"]]
        .drop_duplicates(subset=["company_id"])
        .merge(sectors[["company_id", "sector"]], on="company_id", how="left")
        .merge(
            latest_mc[
                [
                    "company_id",
                    "market_cap_crore",
                    "enterprise_value_crore",
                    "pe_ratio",
                    "pb_ratio",
                    "ev_ebitda",
                    "dividend_yield_pct",
                ]
            ],
            on="company_id",
            how="left",
        )
        .merge(medians_5yr, on="company_id", how="left")
        .merge(fcf_df, on="company_id", how="left")
    )

    df["sector"] = df["sector"].fillna("Unclassified")
    df["year"] = latest_year
    df["fcf_note"] = df["fcf_note"].fillna("")

    df = df.rename(
        columns={
            "pe_ratio": "P/E",
            "pb_ratio": "P/B",
            "ev_ebitda": "EV/EBITDA",
        }
    )

    # Sector medians in the latest year
    sector_medians = (
        df.groupby("sector", as_index=False)
        .agg(
            sector_median_PE=("P/E", "median"),
            sector_median_EV_EBITDA=("EV/EBITDA", "median"),
        )
    )
    df = df.merge(sector_medians, on="sector", how="left")

    # Computed metrics
    df["FCF_yield_pct"] = [
        compute_fcf_yield(fcf, mcap)
        for fcf, mcap in zip(df["free_cash_flow_cr"], df["market_cap_crore"])
    ]
    df["PE_vs_sector_median_pct"] = [
        compute_pe_vs_sector_pct(pe, med)
        for pe, med in zip(df["P/E"], df["sector_median_PE"])
    ]
    df["flag"] = [
        classify_pe_flag(pe, med)
        for pe, med in zip(df["P/E"], df["sector_median_PE"])
    ]

    df["ev_ebitda_vs_sector_pct"] = [
        compute_pe_vs_sector_pct(ev, med)
        for ev, med in zip(df["EV/EBITDA"], df["sector_median_EV_EBITDA"])
    ]
    df["ev_ebitda_flag"] = [
        (
            "Elevated (>20% vs sector)"
            if (pd.notna(ev) and pd.notna(med) and med > 0 and ev > med * EV_EBITDA_CAUTION_MULTIPLIER)
            else ("Normal" if (pd.notna(ev) and pd.notna(med) and med > 0) else "N/A")
        )
        for ev, med in zip(df["EV/EBITDA"], df["sector_median_EV_EBITDA"])
    ]

    # Rankings
    df["sector_pe_rank"] = (
        df.groupby("sector")["P/E"].rank(method="min", ascending=True)
    )
    df["fcf_yield_rank"] = df["FCF_yield_pct"].rank(method="min", ascending=False)
    df["data_source"] = SIMULATED_NOTE

    # Round numeric columns cleanly
    round_2 = [
        "P/E",
        "P/B",
        "EV/EBITDA",
        "5yr_median_PE",
        "5yr_median_PB",
        "5yr_median_EV_EBITDA",
        "sector_median_PE",
        "sector_median_EV_EBITDA",
        "PE_vs_sector_median_pct",
        "ev_ebitda_vs_sector_pct",
        "market_cap_crore",
        "enterprise_value_crore",
        "free_cash_flow_cr",
        "dividend_yield_pct",
    ]
    for col in round_2:
        df[col] = pd.to_numeric(df[col], errors="coerce").round(2)
    df["FCF_yield_pct"] = pd.to_numeric(df["FCF_yield_pct"], errors="coerce").round(4)

    summary_df = (
        df[FULL_SUMMARY_COLUMNS]
        .sort_values(["sector", "company_id"], ascending=[True, True])
        .reset_index(drop=True)
    )

    # Flagged companies (Caution or Discount only)
    flags_df = summary_df.loc[summary_df["flag"].isin(["Caution", "Discount"])].copy()
    flags_df["rationale"] = flags_df.apply(_build_rationale, axis=1)
    flags_df = (
        flags_df[FLAGS_CSV_COLUMNS]
        .sort_values(["flag", "PE_vs_sector_median_pct"], ascending=[True, False])
        .reset_index(drop=True)
    )

    # Sector summary sheet
    sector_summary = (
        summary_df.groupby("sector", as_index=False)
        .agg(
            companies=("company_id", "nunique"),
            median_PE=("P/E", "median"),
            median_PB=("P/B", "median"),
            median_EV_EBITDA=("EV/EBITDA", "median"),
            median_FCF_yield_pct=("FCF_yield_pct", "median"),
            median_dividend_yield_pct=("dividend_yield_pct", "median"),
            caution_count=("flag", lambda s: int((s == "Caution").sum())),
            fair_count=("flag", lambda s: int((s == "Fair").sum())),
            discount_count=("flag", lambda s: int((s == "Discount").sum())),
        )
        .sort_values("companies", ascending=False)
        .reset_index(drop=True)
    )
    for col in [
        "median_PE",
        "median_PB",
        "median_EV_EBITDA",
        "median_FCF_yield_pct",
        "median_dividend_yield_pct",
    ]:
        sector_summary[col] = sector_summary[col].round(2)

    return summary_df, flags_df, sector_summary


def _autosize_columns(ws, max_width: int = 44) -> None:
    """Set readable column widths based on content length."""
    for col_idx in range(1, ws.max_column + 1):
        letter = get_column_letter(col_idx)
        max_len = 0
        for row_idx in range(1, ws.max_row + 1):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                max_len = max(max_len, len(str(val)))
        ws.column_dimensions[letter].width = min(max(max_len + 3, 12), max_width)


def _write_dataframe_sheet(ws, df: pd.DataFrame, highlight_flag_col: bool = False) -> None:
    """Write a DataFrame to an openpyxl worksheet with project styling."""
    headers = list(df.columns)
    for col_idx, name in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER

    flag_col_idx = (headers.index("flag") + 1) if (highlight_flag_col and "flag" in headers) else None

    num_formats = {
        "P/E": "0.00",
        "P/B": "0.00",
        "EV/EBITDA": "0.00",
        "FCF_yield_pct": "0.00",
        "5yr_median_PE": "0.00",
        "5yr_median_PB": "0.00",
        "5yr_median_EV_EBITDA": "0.00",
        "sector_median_PE": "0.00",
        "sector_median_EV_EBITDA": "0.00",
        "PE_vs_sector_median_pct": '+0.00;-0.00;0.00',
        "ev_ebitda_vs_sector_pct": '+0.00;-0.00;0.00',
        "market_cap_crore": "#,##0.00",
        "enterprise_value_crore": "#,##0.00",
        "free_cash_flow_cr": "#,##0.00",
        "dividend_yield_pct": "0.00",
        "median_PE": "0.00",
        "median_PB": "0.00",
        "median_EV_EBITDA": "0.00",
        "median_FCF_yield_pct": "0.00",
        "median_dividend_yield_pct": "0.00",
        "sector_pe_rank": "0",
        "fcf_yield_rank": "0",
    }

    for row_idx, row in enumerate(df.itertuples(index=False, name=None), start=2):
        for col_idx, (col_name, val) in enumerate(zip(headers, row), start=1):
            clean_val = None if pd.isna(val) else val
            cell = ws.cell(row=row_idx, column=col_idx, value=clean_val)
            cell.border = THIN_BORDER
            if col_name in num_formats and clean_val is not None:
                cell.number_format = num_formats[col_name]
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if flag_col_idx is not None and col_idx == flag_col_idx:
                cell.alignment = Alignment(horizontal="center", vertical="center")
                if clean_val == "Caution":
                    cell.fill = CAUTION_FILL
                    cell.font = CAUTION_FONT
                elif clean_val == "Discount":
                    cell.fill = DISCOUNT_FILL
                    cell.font = DISCOUNT_FONT
                elif clean_val == "Fair":
                    cell.fill = FAIR_FILL
                    cell.font = FAIR_FONT

    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "C2" if len(headers) >= 3 else "A2"
    ws.auto_filter.ref = ws.dimensions
    _autosize_columns(ws)


def export_valuation_outputs(
    summary_df: pd.DataFrame,
    flags_df: pd.DataFrame,
    sector_summary: pd.DataFrame,
    xlsx_path: Path = DEFAULT_SUMMARY_XLSX,
    csv_path: Path = DEFAULT_FLAGS_CSV,
) -> tuple[Path, Path]:
    """Export valuation_summary.xlsx and valuation_flags.csv."""
    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()

    ws_summary = wb.active
    ws_summary.title = "Valuation Summary"
    _write_dataframe_sheet(ws_summary, summary_df, highlight_flag_col=True)

    ws_sectors = wb.create_sheet("Sector Summary")
    _write_dataframe_sheet(ws_sectors, sector_summary, highlight_flag_col=False)

    ws_flags = wb.create_sheet("Flagged Companies")
    _write_dataframe_sheet(ws_flags, flags_df, highlight_flag_col=True)

    ws_notes = wb.create_sheet("Methodology & Notes")
    notes = [
        ("Item", "Detail"),
        ("Data Source (Valuation)", "data/raw/market_cap.xlsx — SIMULATED dataset (2019–2024). Do not use for live trading decisions."),
        ("Data Source (FCF & Sectors)", "db/nifty100.db — tables: companies, sectors, financial_ratios."),
        ("FCF Yield Formula", "FCF_yield_pct = free_cash_flow_cr / market_cap_crore × 100"),
        ("5-Year Median P/E", "Median of pe_ratio across the 5-year window ending in latest year (2020–2024)."),
        ("Overvaluation Threshold (Caution)", "P/E > sector_median_PE × 1.5"),
        ("Undervaluation Threshold (Discount)", "P/E < sector_median_PE × 0.7"),
        ("Fair Valuation Band", "0.7 × sector_median_PE <= P/E <= 1.5 × sector_median_PE"),
        ("EV/EBITDA Elevated Flag", "EV/EBITDA > sector_median_EV_EBITDA × 1.2 (20%+ above sector median)"),
        ("Conflicting Source Duplicates", "Where a company-year has conflicting non-null FCF rows (e.g., ABB Mar 2024), FCF and FCF_yield_pct are left blank rather than choosing an arbitrary value."),
        ("Total Companies", int(len(summary_df))),
        ("Caution Count", int((summary_df["flag"] == "Caution").sum())),
        ("Fair Count", int((summary_df["flag"] == "Fair").sum())),
        ("Discount Count", int((summary_df["flag"] == "Discount").sum())),
        ("Blank FCF Yield Count", int(summary_df["FCF_yield_pct"].isna().sum())),
    ]
    for row_idx, (k, v) in enumerate(notes, start=1):
        c1 = ws_notes.cell(row=row_idx, column=1, value=k)
        c2 = ws_notes.cell(row=row_idx, column=2, value=v)
        c1.border = THIN_BORDER
        c2.border = THIN_BORDER
        if row_idx == 1:
            c1.fill = HEADER_FILL
            c2.fill = HEADER_FILL
            c1.font = HEADER_FONT
            c2.font = HEADER_FONT
        elif row_idx == 2:
            c1.fill = NOTE_FILL
            c2.fill = NOTE_FILL
            c1.font = Font(bold=True)
        else:
            c1.font = Font(bold=True)
        c2.alignment = Alignment(wrap_text=True, vertical="center")
    ws_notes.column_dimensions["A"].width = 36
    ws_notes.column_dimensions["B"].width = 92

    wb.save(xlsx_path)
    flags_df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    logger.info("Saved %s (%d rows)", xlsx_path, len(summary_df))
    logger.info("Saved %s (%d rows)", csv_path, len(flags_df))
    return xlsx_path, csv_path


def run_valuation(
    market_cap_path: Path = DEFAULT_MARKET_CAP_PATH,
    db_path: Path = DEFAULT_DB_PATH,
    xlsx_path: Path = DEFAULT_SUMMARY_XLSX,
    csv_path: Path = DEFAULT_FLAGS_CSV,
    as_of_year: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Run end-to-end valuation calculation and export deliverables."""
    market_cap = load_market_cap_excel(market_cap_path)
    companies, sectors, ratios = load_reference_tables(db_path)
    summary_df, flags_df, sector_summary = build_valuation_summary(
        market_cap=market_cap,
        companies=companies,
        sectors=sectors,
        ratios=ratios,
        as_of_year=as_of_year,
    )
    export_valuation_outputs(
        summary_df=summary_df,
        flags_df=flags_df,
        sector_summary=sector_summary,
        xlsx_path=xlsx_path,
        csv_path=csv_path,
    )
    return summary_df, flags_df, sector_summary


def main() -> None:
    """CLI entrypoint for generating Sprint 4 valuation deliverables."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    summary_df, flags_df, _ = run_valuation()
    counts = summary_df["flag"].value_counts().to_dict()
    logger.info("Valuation flags summary: %s", counts)
    logger.info("Flagged rows exported (Caution + Discount): %d", len(flags_df))


if __name__ == "__main__":
    main()
