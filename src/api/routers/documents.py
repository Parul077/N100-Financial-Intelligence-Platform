"""Documents & annual report endpoint (`GET /api/v1/companies/{ticker}/documents`)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from src.api.db import query_all, query_one

router = APIRouter(tags=["Documents"])


@router.get("/companies/{ticker}/documents", summary="Get company annual report links")
def get_company_documents(
    ticker: str,
    from_year: int | None = Query(default=None, description="Start calendar year"),
    to_year: int | None = Query(default=None, description="End calendar year"),
) -> dict[str, Any]:
    """Return annual report URLs with ``is_url_valid`` boolean flag."""
    cid = ticker.strip().upper()
    comp = query_one("SELECT id, company_name FROM companies WHERE id = ?", (cid,))
    if comp is None:
        raise HTTPException(status_code=404, detail=f"Company ticker '{cid}' not found.")

    sql = "SELECT year, annual_report FROM documents WHERE company_id = ?"
    params: list[Any] = [cid]
    if from_year is not None:
        sql += " AND CAST(year AS INTEGER) >= ?"
        params.append(from_year)
    if to_year is not None:
        sql += " AND CAST(year AS INTEGER) <= ?"
        params.append(to_year)
    sql += " ORDER BY CAST(year AS INTEGER) DESC"

    rows = query_all(sql, tuple(params))
    docs: list[dict[str, Any]] = []
    for r in rows:
        url = str(r.get("annual_report") or "").strip()
        is_valid = url.startswith(("http://", "https://")) and len(url) > 10
        docs.append(
            {
                "year": r.get("year"),
                "annual_report": url or None,
                "is_url_valid": is_valid,
            }
        )

    return {
        "company_id": cid,
        "company_name": " ".join(str(comp["company_name"]).split()),
        "document_count": len(docs),
        "documents": docs,
    }
