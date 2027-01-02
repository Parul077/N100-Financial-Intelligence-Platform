"""Screener REST API endpoint (`GET /api/v1/screener`) — Sprint 6 Day 40."""

from __future__ import annotations

import math
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from src.api.db import get_db_path
from src.screener.engine import run_screener

router = APIRouter(tags=["Screener"])


def _json_safe_records(df) -> list[dict[str, Any]]:
    records = df.to_dict(orient="records")
    cleaned: list[dict[str, Any]] = []
    for row in records:
        item: dict[str, Any] = {}
        for k, v in row.items():
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                item[k] = None
            elif isinstance(v, str):
                item[k] = " ".join(v.split())
            else:
                item[k] = v
        cleaned.append(item)
    return cleaned


@router.get("/screener", summary="Screen Nifty 100 companies")
def screen_companies(
    min_roe: float | None = Query(default=None, description="Minimum ROE (%)"),
    max_de: float | None = Query(default=None, description="Maximum Debt-to-Equity (>= 0)"),
    min_fcf: float | None = Query(default=None, description="Minimum Free Cash Flow (₹ Cr)"),
    sector: str | None = Query(default=None, description="Filter by broad_sector"),
    min_rev_cagr_5yr: float | None = Query(default=None, description="Minimum 5-year Revenue CAGR (%)"),
    min_pat_cagr_5yr: float | None = Query(default=None, description="Minimum 5-year PAT CAGR (%)"),
    max_pe: float | None = Query(default=None, description="Maximum P/E multiple (> 0)"),
) -> list[dict[str, Any]]:
    """Run multi-criteria fundamental screener consistent with Module 3 engine."""
    if max_de is not None and max_de < 0:
        raise HTTPException(status_code=400, detail="max_de must be >= 0.")
    if max_pe is not None and max_pe <= 0:
        raise HTTPException(status_code=400, detail="max_pe must be > 0.")
    if min_roe is not None and (min_roe < -1000 or min_roe > 10000):
        raise HTTPException(status_code=400, detail="min_roe is out of valid bounds.")

    filters: dict[str, Any] = {}
    if min_roe is not None:
        filters["roe_min"] = min_roe
    if max_de is not None:
        filters["debt_to_equity_max"] = max_de
    if min_fcf is not None:
        filters["fcf_min"] = min_fcf
    if sector is not None and sector.strip():
        filters["sector"] = sector.strip()
    if min_rev_cagr_5yr is not None:
        filters["revenue_cagr_5yr_min"] = min_rev_cagr_5yr
    if min_pat_cagr_5yr is not None:
        filters["pat_cagr_5yr_min"] = min_pat_cagr_5yr
    if max_pe is not None:
        filters["pe_max"] = max_pe

    df = run_screener(filters=filters, db_path=get_db_path())
    return _json_safe_records(df)
