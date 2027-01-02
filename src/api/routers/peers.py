"""Peer comparison REST API endpoints (Sprint 6 — Day 40)."""

from __future__ import annotations

from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from src.api.db import query_all, query_one

router = APIRouter(tags=["Peers"])

RADAR_AXES = [
    "return_on_equity_pct",
    "roce_percentage",
    "net_profit_margin_pct",
    "debt_to_equity_inverse",
    "free_cash_flow_cr",
    "pat_cagr_5yr",
    "revenue_cagr_5yr",
    "eps_cagr_5yr",
]


@router.get("/peers/{group_name}", summary="Get peer group percentile rankings")
def get_peer_group(
    group_name: str,
    year: str | None = Query(default=None, description="Optional reporting year"),
) -> dict[str, Any]:
    """Return all companies in a peer group with percentile ranks for 10 metrics."""
    members = query_all(
        """
        SELECT pg.company_id, c.company_name, pg.peer_group_name, pg.is_benchmark
        FROM peer_groups pg
        LEFT JOIN companies c ON c.id = pg.company_id
        WHERE LOWER(pg.peer_group_name) = LOWER(?)
        ORDER BY pg.is_benchmark DESC, pg.company_id
        """,
        (group_name.strip(),),
    )
    if not members:
        raise HTTPException(status_code=404, detail=f"Peer group '{group_name}' not found.")

    canonical_group = members[0]["peer_group_name"]
    pct_rows = query_all(
        """
        SELECT company_id, metric, value, percentile_rank, year
        FROM peer_percentiles
        WHERE peer_group_name = ?
        """,
        (canonical_group,),
    )
    df = pd.DataFrame(pct_rows)
    if not df.empty:
        df["_yr"] = pd.to_numeric(df["year"].astype(str).str[-4:], errors="coerce")
        if year:
            df = df.loc[
                (df["year"].astype(str).str.strip() == year.strip())
                | (df["_yr"].astype("Int64").astype(str) == year.strip())
            ]
        else:
            latest_by_metric = df.groupby("metric")["_yr"].transform("max")
            df = df.loc[df["_yr"] == latest_by_metric]
        df = df.drop_duplicates(subset=["company_id", "metric"])

    company_map: dict[str, dict[str, Any]] = {}
    for m in members:
        cid = m["company_id"]
        company_map[cid] = {
            "company_id": cid,
            "company_name": " ".join(str(m.get("company_name") or "").split()),
            "is_benchmark": bool(m.get("is_benchmark")),
            "metrics": {},
        }

    if not df.empty:
        for r in df.itertuples(index=False):
            if r.company_id in company_map:
                company_map[r.company_id]["metrics"][r.metric] = {
                    "value": None if pd.isna(r.value) else round(float(r.value), 3),
                    "percentile_rank": None if pd.isna(r.percentile_rank) else round(float(r.percentile_rank) * 100.0, 2),
                    "year": r.year,
                }

    return {
        "peer_group_name": canonical_group,
        "company_count": len(company_map),
        "companies": list(company_map.values()),
    }


@router.get("/companies/{ticker}/peers/compare", summary="Get 8-axis radar comparison data")
def compare_company_peers(
    ticker: str,
    year: str | None = Query(default=None, description="Optional reporting year"),
) -> dict[str, Any]:
    """Return 8-axis radar metrics for a company, peer group average, and benchmark."""
    cid = ticker.strip().upper()
    comp = query_one("SELECT id, company_name FROM companies WHERE id = ?", (cid,))
    if comp is None:
        raise HTTPException(status_code=404, detail=f"Company ticker '{cid}' not found.")

    pg = query_one("SELECT peer_group_name FROM peer_groups WHERE company_id = ?", (cid,))
    if pg is None:
        raise HTTPException(status_code=404, detail=f"No peer group assigned for '{cid}'.")

    group_name = pg["peer_group_name"]
    group_data = get_peer_group(group_name, year=year)
    companies_list = group_data["companies"]

    comp_entry = next((c for c in companies_list if c["company_id"] == cid), None)
    bench_entry = next((c for c in companies_list if c["is_benchmark"]), None)

    company_scores: dict[str, float | None] = {}
    peer_avg_scores: dict[str, float | None] = {}
    benchmark_scores: dict[str, float | None] = {}

    for axis in RADAR_AXES:
        company_scores[axis] = (
            comp_entry["metrics"].get(axis, {}).get("percentile_rank") if comp_entry else None
        )
        benchmark_scores[axis] = (
            bench_entry["metrics"].get(axis, {}).get("percentile_rank") if bench_entry else None
        )
        peer_vals = [
            c["metrics"][axis]["percentile_rank"]
            for c in companies_list
            if c["company_id"] != cid
            and axis in c["metrics"]
            and c["metrics"][axis]["percentile_rank"] is not None
        ]
        peer_avg_scores[axis] = round(sum(peer_vals) / len(peer_vals), 2) if peer_vals else None

    return {
        "company_id": cid,
        "peer_group_name": group_name,
        "benchmark_company": bench_entry["company_id"] if bench_entry else None,
        "axes": RADAR_AXES,
        "company_percentiles": company_scores,
        "peer_average_percentiles": peer_avg_scores,
        "benchmark_percentiles": benchmark_scores,
    }
