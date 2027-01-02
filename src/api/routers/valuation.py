"""Market-cap & valuation multiples endpoint (`GET /api/v1/market-cap/{ticker}`)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from src.api.db import query_all, query_one

router = APIRouter(tags=["Valuation"])


@router.get("/market-cap/{ticker}", summary="Get historical valuation multiples (SIMULATED)")
def get_market_cap_history(
    ticker: str,
    from_year: int | None = Query(default=None, description="Start year (e.g. 2019)"),
    to_year: int | None = Query(default=None, description="End year (e.g. 2024)"),
) -> dict[str, Any]:
    """Return 2019-2024 valuation multiples (P/E, P/B, EV/EBITDA, dividend yield)."""
    cid = ticker.strip().upper()
    comp = query_one("SELECT id, company_name FROM companies WHERE id = ?", (cid,))
    if comp is None:
        raise HTTPException(status_code=404, detail=f"Company ticker '{cid}' not found.")

    sql = """
        SELECT year, market_cap_crore, enterprise_value_crore,
               pe_ratio, pb_ratio, ev_ebitda, dividend_yield_pct
        FROM market_cap
        WHERE company_id = ?
    """
    params: list[Any] = [cid]
    if from_year is not None:
        sql += " AND CAST(year AS INTEGER) >= ?"
        params.append(from_year)
    if to_year is not None:
        sql += " AND CAST(year AS INTEGER) <= ?"
        params.append(to_year)
    sql += " ORDER BY CAST(year AS INTEGER)"

    rows = query_all(sql, tuple(params))
    return {
        "company_id": cid,
        "company_name": " ".join(str(comp["company_name"]).split()),
        "data_status": "SIMULATED (market_cap.xlsx)",
        "history": rows,
    }
