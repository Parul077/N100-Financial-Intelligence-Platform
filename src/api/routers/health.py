"""Health check router (`GET /api/v1/health`)."""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, HTTPException

from src.api.db import API_VERSION, APP_START_TIME, get_connection

router = APIRouter(tags=["Health"])

CORE_TABLES = [
    "companies",
    "profitandloss",
    "balancesheet",
    "cashflow",
    "analysis",
    "documents",
    "prosandcons",
    "sectors",
    "stock_prices",
    "market_cap",
    "financial_ratios",
    "peer_groups",
    "peer_percentiles",
]


@router.get("/health", summary="API & Database Health Check")
def get_health() -> dict[str, Any]:
    """Return server status, SQLite row counts for all tables, uptime, and version."""
    try:
        with get_connection() as conn:
            existing = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            row_counts: dict[str, int] = {}
            for tbl in CORE_TABLES:
                if tbl in existing:
                    row_counts[tbl] = int(conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}") from exc

    return {
        "status": "ok",
        "db_row_counts": row_counts,
        "uptime_seconds": round(time.monotonic() - APP_START_TIME, 3),
        "version": API_VERSION,
    }
