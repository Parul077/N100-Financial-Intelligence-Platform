"""Sector REST API endpoints (`GET /sectors`, `GET /sectors/{sector}/companies`)."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from src.api.db import query_all

router = APIRouter(tags=["Sectors"])


def _safe_float(val: Any) -> float | None:
    if val is None or pd.isna(val):
        return None
    f = float(val)
    return None if (math.isnan(f) or math.isinf(f)) else round(f, 2)


def _load_sector_company_frame(year: int | None = None) -> pd.DataFrame:
    rows = query_all(
        """
        WITH latest_ratios AS (
            SELECT
                fr.*,
                ROW_NUMBER() OVER (
                    PARTITION BY fr.company_id
                    ORDER BY CAST(substr(fr.year, -4) AS INTEGER) DESC,
                             CASE WHEN fr.year LIKE 'Mar %' THEN 0 ELSE 1 END,
                             fr.id DESC
                ) AS rn
            FROM financial_ratios fr
            WHERE (? IS NULL OR CAST(substr(fr.year, -4) AS INTEGER) = ?)
        ),
        latest_mc AS (
            SELECT
                mc.*,
                ROW_NUMBER() OVER (
                    PARTITION BY mc.company_id
                    ORDER BY CAST(substr(mc.year, -4) AS INTEGER) DESC, mc.id DESC
                ) AS rn
            FROM market_cap mc
            WHERE (? IS NULL OR CAST(mc.year AS INTEGER) = ?)
        )
        SELECT
            c.id AS company_id,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            c.roce_percentage,
            lr.year,
            lr.return_on_equity_pct,
            lr.net_profit_margin_pct,
            lr.operating_profit_margin_pct,
            lr.debt_to_equity,
            lr.free_cash_flow_cr,
            lr.revenue_cagr_5yr,
            lm.pe_ratio,
            lm.pb_ratio
        FROM companies c
        JOIN sectors s ON s.company_id = c.id
        LEFT JOIN latest_ratios lr ON lr.company_id = c.id AND lr.rn = 1
        LEFT JOIN latest_mc lm ON lm.company_id = c.id AND lm.rn = 1
        ORDER BY s.broad_sector, c.id
        """,
        (year, year, year, year),
    )
    df = pd.DataFrame(rows)
    if not df.empty:
        df["company_name"] = df["company_name"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    return df


@router.get("/sectors", summary="List all sectors with median KPIs")
def list_sectors() -> list[dict[str, Any]]:
    """Return all broad sectors with company count and median ROE, P/E, D/E."""
    df = _load_sector_company_frame()
    if df.empty:
        return []
    out: list[dict[str, Any]] = []
    for sector_name, grp in df.groupby("broad_sector", sort=True):
        out.append(
            {
                "sector_name": sector_name,
                "company_count": int(grp["company_id"].nunique()),
                "median_roe": _safe_float(pd.to_numeric(grp["return_on_equity_pct"], errors="coerce").median()),
                "median_roce": _safe_float(pd.to_numeric(grp["roce_percentage"], errors="coerce").median()),
                "median_pe": _safe_float(pd.to_numeric(grp["pe_ratio"], errors="coerce").median()),
                "median_de": _safe_float(pd.to_numeric(grp["debt_to_equity"], errors="coerce").median()),
            }
        )
    return sorted(out, key=lambda x: x["company_count"], reverse=True)


@router.get("/sectors/{sector}/companies", summary="List companies in a sector")
def get_sector_companies(
    sector: str,
    year: int | None = Query(default=None, description="Optional reporting year (e.g. 2024)"),
) -> list[dict[str, Any]]:
    """Return all companies in a broad sector with 8 key KPIs (404 if unknown)."""
    df = _load_sector_company_frame(year=year)
    matched = df.loc[df["broad_sector"].str.lower() == sector.strip().lower()].copy()
    if matched.empty:
        raise HTTPException(status_code=404, detail=f"Sector '{sector}' not found.")

    records: list[dict[str, Any]] = []
    for r in matched.itertuples(index=False):
        records.append(
            {
                "company_id": r.company_id,
                "company_name": r.company_name,
                "broad_sector": r.broad_sector,
                "sub_sector": r.sub_sector,
                "year": r.year,
                "return_on_equity_pct": _safe_float(r.return_on_equity_pct),
                "roce_percentage": _safe_float(r.roce_percentage),
                "net_profit_margin_pct": _safe_float(r.net_profit_margin_pct),
                "operating_profit_margin_pct": _safe_float(r.operating_profit_margin_pct),
                "debt_to_equity": _safe_float(r.debt_to_equity),
                "free_cash_flow_cr": _safe_float(r.free_cash_flow_cr),
                "revenue_cagr_5yr": _safe_float(r.revenue_cagr_5yr),
                "pe_ratio": _safe_float(r.pe_ratio),
            }
        )
    return records
