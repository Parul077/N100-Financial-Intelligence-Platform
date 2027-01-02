"""Cluster Profiling, Correlation Heatmap, Outlier Detection & Portfolio Stats (Sprint 6 — Day 37).

Outputs:
    - ``output/cluster_profiles.csv`` (mean & median of 5 clustering features per cluster)
    - ``reports/correlation_heatmap.png`` (Pearson correlation of 10 KPIs via seaborn)
    - ``output/outlier_report.csv`` (sector-wise |Z-score| > 3 flags)
    - ``output/portfolio_stats.csv`` (P10, P25, P50, P75, P90, Mean, Std across 92 companies)
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.analytics.clustering import (
    CLUSTERING_FEATURES,
    DEFAULT_CLUSTER_CSV,
    DEFAULT_DB_PATH,
    DEFAULT_CF_INTEL_XLSX,
    impute_by_sector_median,
    load_clustering_dataset,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HEATMAP_PNG = PROJECT_ROOT / "reports" / "correlation_heatmap.png"
DEFAULT_OUTLIER_CSV = PROJECT_ROOT / "output" / "outlier_report.csv"
DEFAULT_PORTFOLIO_STATS_CSV = PROJECT_ROOT / "output" / "portfolio_stats.csv"
DEFAULT_CLUSTER_PROFILES_CSV = PROJECT_ROOT / "output" / "cluster_profiles.csv"

TEN_KPIS = [
    "return_on_equity_pct",
    "roce_percentage",
    "net_profit_margin_pct",
    "operating_profit_margin_pct",
    "debt_to_equity",
    "interest_coverage",
    "asset_turnover",
    "free_cash_flow_cr",
    "revenue_cagr_5yr",
    "pat_cagr_5yr",
]

KPI_DISPLAY_NAMES = {
    "return_on_equity_pct": "ROE (%)",
    "roce_percentage": "ROCE (%)",
    "net_profit_margin_pct": "NPM (%)",
    "operating_profit_margin_pct": "OPM (%)",
    "debt_to_equity": "Debt / Equity",
    "interest_coverage": "ICR (x)",
    "asset_turnover": "Asset Turnover",
    "free_cash_flow_cr": "FCF (₹ Cr)",
    "revenue_cagr_5yr": "Rev CAGR 5Y (%)",
    "pat_cagr_5yr": "PAT CAGR 5Y (%)",
}

OUTLIER_COLUMNS = [
    "company_id",
    "metric",
    "value",
    "z_score",
    "sector",
    "sector_mean",
    "sector_std",
]

PORTFOLIO_STATS_COLUMNS = [
    "metric",
    "count",
    "P10",
    "P25",
    "P50",
    "P75",
    "P90",
    "Mean",
    "Std",
]


def _norm_ticker(val: Any) -> str:
    if pd.isna(val):
        return ""
    return str(val).strip().upper()


def _single_unambiguous(series: pd.Series) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    uniq = clean.drop_duplicates()
    if len(uniq) == 1:
        return float(uniq.iloc[0])
    return None


def load_latest_ten_kpis(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Load latest-year 10 KPIs and broad_sector for all 92 companies."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        companies = pd.read_sql_query(
            "SELECT id AS company_id, company_name, roce_percentage FROM companies",
            conn,
        )
        sectors = pd.read_sql_query(
            "SELECT company_id, broad_sector AS sector FROM sectors",
            conn,
        )
        ratios_raw = pd.read_sql_query(
            """
            SELECT company_id, year, return_on_equity_pct, net_profit_margin_pct,
                   operating_profit_margin_pct, debt_to_equity, interest_coverage,
                   asset_turnover, free_cash_flow_cr, revenue_cagr_5yr, pat_cagr_5yr
            FROM financial_ratios
            """,
            conn,
        )

    companies["company_id"] = companies["company_id"].map(_norm_ticker)
    companies["roce_percentage"] = pd.to_numeric(companies["roce_percentage"], errors="coerce")
    sectors["company_id"] = sectors["company_id"].map(_norm_ticker)
    sectors["sector"] = sectors["sector"].fillna("Unclassified").astype(str).str.strip()

    ratios_raw["company_id"] = ratios_raw["company_id"].map(_norm_ticker)
    ratios_raw["year_int"] = pd.to_numeric(ratios_raw["year"].astype(str).str[-4:], errors="coerce")
    ratios_raw = ratios_raw.dropna(subset=["year_int"])
    ratios_raw["_is_mar"] = ratios_raw["year"].astype(str).str.strip().str.startswith("Mar ")

    ratio_cols = [c for c in TEN_KPIS if c != "roce_percentage"]
    latest_rows: list[dict[str, Any]] = []
    for cid, grp in ratios_raw.groupby("company_id"):
        max_yr = int(grp["year_int"].max())
        yr_grp = grp.loc[grp["year_int"] == max_yr]
        march = yr_grp.loc[yr_grp["_is_mar"]]
        chosen = march if not march.empty else yr_grp
        rec: dict[str, Any] = {"company_id": cid}
        for col in ratio_cols:
            rec[col] = _single_unambiguous(chosen[col])
        latest_rows.append(rec)

    latest_df = pd.DataFrame(latest_rows)
    df = (
        companies[["company_id", "company_name", "roce_percentage"]]
        .drop_duplicates("company_id")
        .merge(sectors[["company_id", "sector"]], on="company_id", how="left")
        .merge(latest_df, on="company_id", how="left")
        .sort_values("company_id")
        .reset_index(drop=True)
    )
    df["sector"] = df["sector"].fillna("Unclassified")
    return df


def build_cluster_profiles(
    cluster_csv: Path = DEFAULT_CLUSTER_CSV,
    db_path: Path = DEFAULT_DB_PATH,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
    output_csv: Path = DEFAULT_CLUSTER_PROFILES_CSV,
) -> pd.DataFrame:
    """Compute mean and median of all 5 clustering features for each cluster."""
    labels_df = pd.read_csv(cluster_csv)
    labels_df["company_id"] = labels_df["company_id"].map(_norm_ticker)

    raw_df = load_clustering_dataset(db_path=db_path, cf_intel_xlsx=cf_intel_xlsx)
    imputed_df = impute_by_sector_median(raw_df, CLUSTERING_FEATURES)
    merged = labels_df.merge(imputed_df[["company_id"] + CLUSTERING_FEATURES], on="company_id", how="left")

    rows: list[dict[str, Any]] = []
    for (cid, cname), grp in merged.groupby(["cluster_id", "cluster_name"], sort=True):
        rec: dict[str, Any] = {
            "cluster_id": int(cid),
            "cluster_name": str(cname),
            "company_count": int(len(grp)),
            "sample_tickers": ", ".join(sorted(grp["company_id"].tolist())[:6]),
        }
        for feat in CLUSTERING_FEATURES:
            rec[f"{feat}_mean"] = round(float(grp[feat].mean()), 2)
            rec[f"{feat}_median"] = round(float(grp[feat].median()), 2)
        rows.append(rec)

    profiles = pd.DataFrame(rows).sort_values("cluster_id").reset_index(drop=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    profiles.to_csv(output_csv, index=False, encoding="utf-8-sig")
    logger.info("Saved cluster profiles to %s (%d clusters)", output_csv, len(profiles))
    return profiles


def generate_correlation_heatmap(
    kpi_df: pd.DataFrame,
    output_png: Path = DEFAULT_HEATMAP_PNG,
    kpis: list[str] = TEN_KPIS,
) -> Path:
    """Compute Pearson correlation across 10 KPIs and save annotated seaborn heatmap."""
    output_png.parent.mkdir(parents=True, exist_ok=True)
    corr_input = kpi_df[kpis].apply(pd.to_numeric, errors="coerce")
    corr = corr_input.corr(method="pearson")
    labels = [KPI_DISPLAY_NAMES.get(c, c) for c in kpis]
    corr.index = labels
    corr.columns = labels

    fig, ax = plt.subplots(figsize=(10.5, 8.2))
    sns.heatmap(
        corr,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        center=0.0,
        vmin=-1.0,
        vmax=1.0,
        square=True,
        linewidths=0.5,
        cbar_kws={"shrink": 0.8},
        ax=ax,
    )
    ax.set_title(
        "Nifty 100 — Pearson Correlation Matrix (10 Core KPIs, Latest Year)",
        fontsize=12.5,
        fontweight="bold",
        color="#17365D",
        pad=14,
    )
    plt.xticks(rotation=35, ha="right", fontsize=8.5)
    plt.yticks(rotation=0, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(output_png, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info("Saved correlation heatmap to %s", output_png)
    return output_png


def detect_sector_outliers(
    kpi_df: pd.DataFrame,
    kpis: list[str] = TEN_KPIS,
    z_threshold: float = 3.0,
    output_csv: Path = DEFAULT_OUTLIER_CSV,
) -> pd.DataFrame:
    """Compute Z-score per metric per broad_sector and flag |Z| > z_threshold."""
    rows: list[dict[str, Any]] = []
    for metric in kpis:
        vals = pd.to_numeric(kpi_df[metric], errors="coerce")
        work = pd.DataFrame(
            {
                "company_id": kpi_df["company_id"],
                "sector": kpi_df["sector"],
                "value": vals,
            }
        ).dropna(subset=["value"])

        for sector, grp in work.groupby("sector", sort=True):
            if len(grp) < 3:
                continue
            mean_v = float(grp["value"].mean())
            std_v = float(grp["value"].std(ddof=1))
            if std_v <= 0 or not np.isfinite(std_v):
                continue
            for rec in grp.itertuples(index=False):
                z = (float(rec.value) - mean_v) / std_v
                if abs(z) > z_threshold:
                    rows.append(
                        {
                            "company_id": rec.company_id,
                            "metric": metric,
                            "value": round(float(rec.value), 3),
                            "z_score": round(float(z), 3),
                            "sector": sector,
                            "sector_mean": round(mean_v, 3),
                            "sector_std": round(std_v, 3),
                        }
                    )

    out_df = pd.DataFrame(rows, columns=OUTLIER_COLUMNS)
    if not out_df.empty:
        out_df["_abs_z"] = out_df["z_score"].abs()
        out_df = out_df.sort_values(["_abs_z", "company_id"], ascending=[False, True]).drop(columns=["_abs_z"]).reset_index(drop=True)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(output_csv, index=False, encoding="utf-8-sig")
    logger.info("Saved %s (%d outlier flags with |Z| > %.1f)", output_csv, len(out_df), z_threshold)
    return out_df


def compute_portfolio_stats(
    kpi_df: pd.DataFrame,
    kpis: list[str] = TEN_KPIS,
    output_csv: Path = DEFAULT_PORTFOLIO_STATS_CSV,
) -> pd.DataFrame:
    """Compute P10, P25, P50, P75, P90, Mean, Std for each KPI across all 92 companies."""
    rows: list[dict[str, Any]] = []
    for metric in kpis:
        series = pd.to_numeric(kpi_df[metric], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if series.empty:
            rows.append(
                {
                    "metric": metric,
                    "count": 0,
                    "P10": None,
                    "P25": None,
                    "P50": None,
                    "P75": None,
                    "P90": None,
                    "Mean": None,
                    "Std": None,
                }
            )
            continue
        rows.append(
            {
                "metric": metric,
                "count": int(series.count()),
                "P10": round(float(np.percentile(series, 10)), 3),
                "P25": round(float(np.percentile(series, 25)), 3),
                "P50": round(float(np.percentile(series, 50)), 3),
                "P75": round(float(np.percentile(series, 75)), 3),
                "P90": round(float(np.percentile(series, 90)), 3),
                "Mean": round(float(series.mean()), 3),
                "Std": round(float(series.std(ddof=1)), 3),
            }
        )

    stats_df = pd.DataFrame(rows, columns=PORTFOLIO_STATS_COLUMNS)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    stats_df.to_csv(output_csv, index=False, encoding="utf-8-sig")
    logger.info("Saved %s (%d metrics)", output_csv, len(stats_df))
    return stats_df


def run_day37_statistics(
    db_path: Path = DEFAULT_DB_PATH,
    cluster_csv: Path = DEFAULT_CLUSTER_CSV,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
    heatmap_png: Path = DEFAULT_HEATMAP_PNG,
    outlier_csv: Path = DEFAULT_OUTLIER_CSV,
    portfolio_stats_csv: Path = DEFAULT_PORTFOLIO_STATS_CSV,
    cluster_profiles_csv: Path = DEFAULT_CLUSTER_PROFILES_CSV,
) -> dict[str, pd.DataFrame]:
    """Run all Day 37 profiling, correlation, outlier, and portfolio stats tasks."""
    profiles_df = build_cluster_profiles(
        cluster_csv=cluster_csv,
        db_path=db_path,
        cf_intel_xlsx=cf_intel_xlsx,
        output_csv=cluster_profiles_csv,
    )
    kpi_df = load_latest_ten_kpis(db_path=db_path)
    generate_correlation_heatmap(kpi_df, output_png=heatmap_png, kpis=TEN_KPIS)
    outliers_df = detect_sector_outliers(kpi_df, kpis=TEN_KPIS, z_threshold=3.0, output_csv=outlier_csv)
    stats_df = compute_portfolio_stats(kpi_df, kpis=TEN_KPIS, output_csv=portfolio_stats_csv)

    return {
        "cluster_profiles": profiles_df,
        "outliers": outliers_df,
        "portfolio_stats": stats_df,
    }


def main() -> None:
    """CLI entrypoint for Sprint 6 Day 37 statistics."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    res = run_day37_statistics()
    logger.info("Portfolio stats:\n%s", res["portfolio_stats"].to_string(index=False))
    logger.info("Top outliers:\n%s", res["outliers"].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
