"""Portfolio statistics endpoint (`GET /api/v1/portfolio/stats`)."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd
from fastapi import APIRouter

from src.analytics.statistics import DEFAULT_PORTFOLIO_STATS_CSV, TEN_KPIS, compute_portfolio_stats, load_latest_ten_kpis
from src.api.db import get_db_path

router = APIRouter(tags=["Portfolio"])


@router.get("/portfolio/stats", summary="Get P10-P90 portfolio statistics")
def get_portfolio_stats() -> list[dict[str, Any]]:
    """Return P10, P25, P50, P75, P90, Mean, Std for 10 core KPIs across 92 companies."""
    if DEFAULT_PORTFOLIO_STATS_CSV.exists():
        df = pd.read_csv(DEFAULT_PORTFOLIO_STATS_CSV)
    else:
        kpi_df = load_latest_ten_kpis(db_path=get_db_path())
        df = compute_portfolio_stats(kpi_df, kpis=TEN_KPIS)

    records = df.to_dict(orient="records")
    for row in records:
        for k, v in list(row.items()):
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                row[k] = None
    return records
