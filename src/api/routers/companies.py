"""Company data REST API endpoints (Sprint 6 — Day 39)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from src.api.db import PROJECT_ROOT, query_all, query_one

router = APIRouter(tags=["Companies"])

TEARSHEETS_DIR = PROJECT_ROOT / "reports" / "tearsheets"
PROS_CONS_CSV = PROJECT_ROOT / "output" / "pros_cons_generated.csv"

_MONTH_MAP = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def _norm_ticker(ticker: str) -> str:
    return ticker.strip().upper()


def _clean_text(val: Any) -> Any:
    if isinstance(val, str):
        return " ".join(val.split())
    return val


def _period_to_ym(label: Any) -> tuple[int, int] | None:
    """Convert DB period label (e.g. 'Mar 2024', '2024-03', '2024') to (year, month)."""
    if label is None:
        return None
    text = str(label).strip()
    m_ym = re.fullmatch(r"(\d{4})-(\d{2})", text)
    if m_ym:
        return int(m_ym.group(1)), int(m_ym.group(2))
    m_mon = re.fullmatch(r"([A-Za-z]{3})\s+(\d{4})", text)
    if m_mon:
        mon = _MONTH_MAP.get(m_mon.group(1).lower(), 3)
        return int(m_mon.group(2)), mon
    if text.isdigit() and len(text) == 4:
        return int(text), 3
    return None


def _parse_ym_param(param: str | None, name: str) -> tuple[int, int] | None:
    """Validate YYYY-MM query parameter."""
    if param is None:
        return None
    text = param.strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})", text)
    if not m:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {name} '{param}'. Expected YYYY-MM format (e.g. 2024-03).",
        )
    yr, mo = int(m.group(1)), int(m.group(2))
    if not (1 <= mo <= 12):
        raise HTTPException(status_code=400, detail=f"Invalid month in {name}: {param}")
    return yr, mo


def _require_company(ticker: str) -> dict[str, Any]:
    cid = _norm_ticker(ticker)
    row = query_one(
        """
        SELECT c.*, s.broad_sector, s.sub_sector, s.index_weight_pct, s.market_cap_category
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.id
        WHERE c.id = ?
        """,
        (cid,),
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Company ticker '{cid}' not found.")
    row["company_name"] = _clean_text(row.get("company_name"))
    return row


def _filter_by_year_range(
    rows: list[dict[str, Any]],
    from_ym: tuple[int, int] | None,
    to_ym: tuple[int, int] | None,
) -> list[dict[str, Any]]:
    filtered: list[tuple[tuple[int, int], dict[str, Any]]] = []
    for r in rows:
        ym = _period_to_ym(r.get("year"))
        if ym is None:
            continue
        if from_ym is not None and ym < from_ym:
            continue
        if to_ym is not None and ym > to_ym:
            continue
        r["year_yyyy_mm"] = f"{ym[0]:04d}-{ym[1]:02d}"
        filtered.append((ym, r))
    filtered.sort(key=lambda item: item[0])
    return [item[1] for item in filtered]


@router.get("/companies", summary="List all 92 Nifty 100 companies")
def list_companies(
    sector: str | None = Query(default=None, description="Filter by broad_sector"),
    market_cap_category: str | None = Query(default=None, description="Filter by market_cap_category"),
    search: str | None = Query(default=None, description="Partial ticker or company name"),
) -> list[dict[str, Any]]:
    """Return all matching companies with id, name, sector, roe_pct, and roce_pct."""
    sql = """
        WITH latest_ratios AS (
            SELECT
                fr.company_id,
                fr.return_on_equity_pct,
                ROW_NUMBER() OVER (
                    PARTITION BY fr.company_id
                    ORDER BY CAST(substr(fr.year, -4) AS INTEGER) DESC,
                             CASE WHEN fr.year LIKE 'Mar %' THEN 0 ELSE 1 END,
                             fr.id DESC
                ) AS rn
            FROM financial_ratios fr
        )
        SELECT
            c.id,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            s.market_cap_category,
            lr.return_on_equity_pct AS roe_pct,
            c.roce_percentage AS roce_pct
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.id
        LEFT JOIN latest_ratios lr ON lr.company_id = c.id AND lr.rn = 1
        WHERE 1=1
    """
    params: list[Any] = []
    if sector:
        sql += " AND LOWER(s.broad_sector) = LOWER(?)"
        params.append(sector.strip())
    if market_cap_category:
        sql += " AND LOWER(s.market_cap_category) = LOWER(?)"
        params.append(market_cap_category.strip())
    if search:
        pattern = f"%{search.strip()}%"
        sql += " AND (LOWER(c.id) LIKE LOWER(?) OR LOWER(c.company_name) LIKE LOWER(?))"
        params.extend([pattern, pattern])

    sql += " ORDER BY c.id"
    rows = query_all(sql, tuple(params))
    for r in rows:
        r["company_name"] = _clean_text(r.get("company_name"))
    return rows


@router.get("/companies/{ticker}", summary="Get full company profile")
def get_company_profile(
    ticker: str,
    year: str | None = Query(default=None, description="Optional reporting year"),
) -> dict[str, Any]:
    """Return full company profile, latest KPIs, sector metadata, and pros/cons."""
    comp = _require_company(ticker)
    cid = comp["id"]

    if year:
        ym = _period_to_ym(year)
        all_r = query_all("SELECT * FROM financial_ratios WHERE company_id = ?", (cid,))
        matched = [
            r for r in all_r
            if str(r.get("year")).strip() == year.strip()
            or (ym is not None and _period_to_ym(r.get("year")) == ym)
            or (year.strip().isdigit() and str(r.get("year", "")).endswith(year.strip()))
        ]
        latest_kpis = matched[-1] if matched else None
    else:
        latest_kpis = query_one(
            """
            SELECT * FROM financial_ratios
            WHERE company_id = ?
            ORDER BY CAST(substr(year, -4) AS INTEGER) DESC,
                     CASE WHEN year LIKE 'Mar %' THEN 0 ELSE 1 END,
                     id DESC
            LIMIT 1
            """,
            (cid,),
        )

    pros_cons: dict[str, list[str]] = {"pros": [], "cons": []}
    if PROS_CONS_CSV.exists():
        pc_df = pd.read_csv(PROS_CONS_CSV)
        sub = pc_df.loc[pc_df["company_id"].astype(str).str.strip().str.upper() == cid]
        pros_cons["pros"] = sub.loc[sub["type"] == "pro", "text"].tolist()
        pros_cons["cons"] = sub.loc[sub["type"] == "con", "text"].tolist()

    return {
        **comp,
        "latest_kpis": latest_kpis,
        "pros_cons": pros_cons,
    }


@router.get("/companies/{ticker}/pl", summary="Get Profit & Loss history")
def get_company_pl(
    ticker: str,
    from_year: str | None = Query(default=None, description="Start period (YYYY-MM)"),
    to_year: str | None = Query(default=None, description="End period (YYYY-MM)"),
) -> list[dict[str, Any]]:
    """Return annual P&L history for a company filtered by optional YYYY-MM range."""
    comp = _require_company(ticker)
    from_ym = _parse_ym_param(from_year, "from_year")
    to_ym = _parse_ym_param(to_year, "to_year")
    rows = query_all("SELECT * FROM profitandloss WHERE company_id = ?", (comp["id"],))
    return _filter_by_year_range(rows, from_ym, to_ym)


@router.get("/companies/{ticker}/bs", summary="Get Balance Sheet history")
def get_company_bs(
    ticker: str,
    from_year: str | None = Query(default=None, description="Start period (YYYY-MM)"),
    to_year: str | None = Query(default=None, description="End period (YYYY-MM)"),
) -> list[dict[str, Any]]:
    """Return annual Balance Sheet history for a company filtered by optional YYYY-MM range."""
    comp = _require_company(ticker)
    from_ym = _parse_ym_param(from_year, "from_year")
    to_ym = _parse_ym_param(to_year, "to_year")
    rows = query_all("SELECT * FROM balancesheet WHERE company_id = ?", (comp["id"],))
    return _filter_by_year_range(rows, from_ym, to_ym)


@router.get("/companies/{ticker}/cashflow", summary="Get Cash Flow history")
def get_company_cashflow(
    ticker: str,
    from_year: str | None = Query(default=None, description="Start period (YYYY-MM)"),
    to_year: str | None = Query(default=None, description="End period (YYYY-MM)"),
) -> list[dict[str, Any]]:
    """Return annual Cash Flow history for a company filtered by optional YYYY-MM range."""
    comp = _require_company(ticker)
    from_ym = _parse_ym_param(from_year, "from_year")
    to_ym = _parse_ym_param(to_year, "to_year")
    rows = query_all("SELECT * FROM cashflow WHERE company_id = ?", (comp["id"],))
    return _filter_by_year_range(rows, from_ym, to_ym)


@router.get("/companies/{ticker}/ratios", summary="Get computed financial ratios")
def get_company_ratios(
    ticker: str,
    year: str | None = Query(default=None, description="Optional reporting year (e.g. '2024', '2024-03', or 'Mar 2024')"),
) -> list[dict[str, Any]]:
    """Return computed KPIs per year for a company, or a single year when specified."""
    comp = _require_company(ticker)
    rows = query_all("SELECT * FROM financial_ratios WHERE company_id = ?", (comp["id"],))
    ordered = _filter_by_year_range(rows, None, None)
    if year is None:
        return ordered

    target = year.strip()
    target_ym = _period_to_ym(target)
    return [
        r for r in ordered
        if str(r.get("year")).strip() == target
        or (target_ym is not None and _period_to_ym(r.get("year")) == target_ym)
        or (target.isdigit() and str(r.get("year", "")).strip().endswith(target))
    ]


@router.get("/companies/{ticker}/tearsheet", summary="Download 2-page PDF tearsheet")
def get_company_tearsheet(ticker: str) -> FileResponse:
    """Return the pre-generated 2-page PDF tearsheet as a binary download."""
    comp = _require_company(ticker)
    cid = comp["id"]
    pdf_path = TEARSHEETS_DIR / f"{cid}_tearsheet.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"Tearsheet PDF not found for '{cid}'.")
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"{cid}_tearsheet.pdf",
    )
