"""Unit and deliverable validation tests for Sprint 6 Day 37 statistics."""

from pathlib import Path

import pandas as pd

from src.analytics.statistics import (
    DEFAULT_CLUSTER_PROFILES_CSV,
    DEFAULT_HEATMAP_PNG,
    DEFAULT_OUTLIER_CSV,
    DEFAULT_PORTFOLIO_STATS_CSV,
    OUTLIER_COLUMNS,
    PORTFOLIO_STATS_COLUMNS,
    TEN_KPIS,
    compute_portfolio_stats,
    detect_sector_outliers,
)


def test_detect_sector_outliers_flags_above_3_sigma(tmp_path: Path) -> None:
    # Create 12 points where 11 are ~10.0 and 1 is extreme (1000.0) -> Z > 3
    rows = [{"company_id": f"C{i}", "sector": "IT", "return_on_equity_pct": 10.0 + (i % 2)} for i in range(11)]
    rows.append({"company_id": "OUTLIER", "sector": "IT", "return_on_equity_pct": 1000.0})
    df = pd.DataFrame(rows)
    for k in TEN_KPIS:
        if k not in df.columns:
            df[k] = None

    out = detect_sector_outliers(df, kpis=["return_on_equity_pct"], z_threshold=3.0, output_csv=tmp_path / "out.csv")
    assert len(out) == 1
    assert out.iloc[0]["company_id"] == "OUTLIER"
    assert abs(out.iloc[0]["z_score"]) > 3.0


def test_compute_portfolio_stats_percentiles_ordered(tmp_path: Path) -> None:
    df = pd.DataFrame({"return_on_equity_pct": list(range(1, 21))})
    stats = compute_portfolio_stats(df, kpis=["return_on_equity_pct"], output_csv=tmp_path / "stats.csv")
    row = stats.iloc[0]
    assert list(stats.columns) == PORTFOLIO_STATS_COLUMNS
    assert row["P10"] <= row["P25"] <= row["P50"] <= row["P75"] <= row["P90"]


def test_committed_day37_deliverables_valid() -> None:
    assert DEFAULT_HEATMAP_PNG.exists() and DEFAULT_HEATMAP_PNG.stat().st_size > 20_000
    assert DEFAULT_OUTLIER_CSV.exists()
    assert DEFAULT_PORTFOLIO_STATS_CSV.exists()
    assert DEFAULT_CLUSTER_PROFILES_CSV.exists()

    outliers = pd.read_csv(DEFAULT_OUTLIER_CSV)
    assert list(outliers.columns) == OUTLIER_COLUMNS
    assert (outliers["z_score"].abs() > 3.0).all()

    stats = pd.read_csv(DEFAULT_PORTFOLIO_STATS_CSV)
    assert list(stats.columns) == PORTFOLIO_STATS_COLUMNS
    assert len(stats) == 10
    assert (stats["P10"] <= stats["P50"]).all()
    assert (stats["P50"] <= stats["P90"]).all()
