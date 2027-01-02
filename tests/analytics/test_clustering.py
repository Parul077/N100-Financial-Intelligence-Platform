"""Unit and deliverable validation tests for Sprint 6 Day 36 KMeans clustering."""

from pathlib import Path

import pandas as pd

from src.analytics.clustering import (
    CLUSTERING_FEATURES,
    DEFAULT_CLUSTER_CSV,
    DEFAULT_ELBOW_PLOT,
    OUTPUT_COLUMNS,
    impute_by_sector_median,
    run_clustering,
)


def test_impute_by_sector_median_removes_all_nans() -> None:
    df = pd.DataFrame(
        [
            {"company_id": "A", "broad_sector": "IT", "return_on_equity_pct": 20.0, "debt_to_equity": 0.1, "revenue_cagr_5yr": 15.0, "fcf_cagr_5yr": 10.0, "operating_profit_margin_pct": 25.0},
            {"company_id": "B", "broad_sector": "IT", "return_on_equity_pct": None, "debt_to_equity": 0.2, "revenue_cagr_5yr": None, "fcf_cagr_5yr": 12.0, "operating_profit_margin_pct": 22.0},
            {"company_id": "C", "broad_sector": "Energy", "return_on_equity_pct": 12.0, "debt_to_equity": 0.8, "revenue_cagr_5yr": 8.0, "fcf_cagr_5yr": None, "operating_profit_margin_pct": 15.0},
        ]
    )
    out = impute_by_sector_median(df, CLUSTERING_FEATURES)
    assert out[CLUSTERING_FEATURES].isna().sum().sum() == 0
    assert out.loc[out["company_id"] == "B", "return_on_equity_pct"].iloc[0] == 20.0
    # Energy has no fcf_cagr_5yr -> falls back to universe median (11.0)
    assert out.loc[out["company_id"] == "C", "fcf_cagr_5yr"].iloc[0] == 11.0


def test_run_clustering_92_companies(tmp_path: Path) -> None:
    elbow_png = tmp_path / "elbow_plot.png"
    labels_csv = tmp_path / "cluster_labels.csv"

    out_df, _, inertias = run_clustering(
        elbow_plot_path=elbow_png,
        cluster_csv_path=labels_csv,
    )

    assert elbow_png.exists() and elbow_png.stat().st_size > 10_000
    assert labels_csv.exists()
    assert len(out_df) == 92
    assert list(out_df.columns) == OUTPUT_COLUMNS
    assert out_df["cluster_id"].isna().sum() == 0
    assert set(out_df["cluster_id"].unique()) == {0, 1, 2, 3, 4}
    assert (out_df["distance_from_centroid"] >= 0).all()
    assert inertias[2] >= inertias[5] >= inertias[10]


def test_committed_day36_deliverables_valid() -> None:
    assert DEFAULT_ELBOW_PLOT.exists()
    assert DEFAULT_CLUSTER_CSV.exists()
    df = pd.read_csv(DEFAULT_CLUSTER_CSV)
    assert len(df) == 92
    assert list(df.columns) == OUTPUT_COLUMNS
    assert df["cluster_id"].isna().sum() == 0
    assert set(df["cluster_id"].unique()) == {0, 1, 2, 3, 4}
