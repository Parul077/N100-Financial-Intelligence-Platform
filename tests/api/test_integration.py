"""API integration & screener consistency tests (Sprint 6 — Day 42)."""

import pandas as pd

from src.api.routers.screener import screen_companies
from src.screener.engine import run_screener
from src.screener.presets import run_preset


def test_api_screener_matches_engine_results() -> None:
    api_rows = screen_companies(
        min_roe=15.0,
        max_de=1.0,
        min_fcf=0.0,
        sector=None,
        min_rev_cagr_5yr=None,
        min_pat_cagr_5yr=None,
        max_pe=None,
    )
    engine_df = run_screener(
        filters={"roe_min": 15.0, "debt_to_equity_max": 1.0, "fcf_min": 0.0}
    )
    api_tickers = [r["company_id"] for r in api_rows]
    engine_tickers = engine_df["company_id"].tolist()
    assert api_tickers == engine_tickers


def test_api_screener_consistent_with_quality_compounder_preset() -> None:
    preset_df = run_preset("Quality Compounder")
    api_rows = screen_companies(
        min_roe=15.0,
        max_de=1.0,
        min_fcf=0.0,
        sector=None,
        min_rev_cagr_5yr=10.0,
        min_pat_cagr_5yr=None,
        max_pe=None,
    )
    api_ids = {r["company_id"] for r in api_rows}
    preset_ids = set(preset_df["company_id"].tolist())
    # run_screener carves out Financials from debt_to_equity_max, so preset_ids <= api_ids
    assert preset_ids.issubset(api_ids)

    # Cross-check against committed screener_output.xlsx Quality Compounder sheet
    xl = pd.read_excel("output/screener_output.xlsx", sheet_name="Quality Compounder")
    assert set(xl["company_id"].tolist()) == preset_ids
