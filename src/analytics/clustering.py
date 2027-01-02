"""KMeans Clustering Module (Sprint 6 — Day 36).

Clusters all 92 Nifty 100 companies into 5 archetypes using:
    - ``return_on_equity_pct``
    - ``debt_to_equity``
    - ``revenue_cagr_5yr``
    - ``fcf_cagr_5yr``
    - ``operating_profit_margin_pct``

Pipeline:
    1. Load latest annual metrics + sector mapping (``broad_sector``).
    2. Impute missing values using sector median (fallback: universe median).
    3. Normalise features with ``StandardScaler`` (zero mean, unit variance).
    4. Compute elbow curve for ``k = 2..10`` and save ``reports/elbow_plot.png``.
    5. Fit ``KMeans(n_clusters=5, random_state=42)`` and export
       ``output/cluster_labels.csv`` (``company_id, cluster_id, cluster_name,
       distance_from_centroid``).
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
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
DEFAULT_CF_INTEL_XLSX = PROJECT_ROOT / "output" / "cashflow_intelligence.xlsx"
DEFAULT_ELBOW_PLOT = PROJECT_ROOT / "reports" / "elbow_plot.png"
DEFAULT_CLUSTER_CSV = PROJECT_ROOT / "output" / "cluster_labels.csv"

CLUSTERING_FEATURES = [
    "return_on_equity_pct",
    "debt_to_equity",
    "revenue_cagr_5yr",
    "fcf_cagr_5yr",
    "operating_profit_margin_pct",
]

OUTPUT_COLUMNS = [
    "company_id",
    "cluster_id",
    "cluster_name",
    "distance_from_centroid",
]

N_CLUSTERS = 5
RANDOM_STATE = 42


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


def load_clustering_dataset(
    db_path: Path = DEFAULT_DB_PATH,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
) -> pd.DataFrame:
    """Load all 92 companies with broad_sector and the 5 clustering features."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True) as conn:
        companies = pd.read_sql_query("SELECT id AS company_id, company_name FROM companies", conn)
        sectors = pd.read_sql_query("SELECT company_id, broad_sector FROM sectors", conn)
        ratios_raw = pd.read_sql_query(
            """
            SELECT company_id, year, return_on_equity_pct, debt_to_equity,
                   revenue_cagr_5yr, operating_profit_margin_pct
            FROM financial_ratios
            """,
            conn,
        )

    companies["company_id"] = companies["company_id"].map(_norm_ticker)
    sectors["company_id"] = sectors["company_id"].map(_norm_ticker)
    sectors["broad_sector"] = sectors["broad_sector"].fillna("Unclassified").astype(str).str.strip()

    ratios_raw["company_id"] = ratios_raw["company_id"].map(_norm_ticker)
    ratios_raw["year_int"] = pd.to_numeric(ratios_raw["year"].astype(str).str[-4:], errors="coerce")
    ratios_raw = ratios_raw.dropna(subset=["year_int"])
    ratios_raw["_is_mar"] = ratios_raw["year"].astype(str).str.strip().str.startswith("Mar ")

    ratio_cols = [
        "return_on_equity_pct",
        "debt_to_equity",
        "revenue_cagr_5yr",
        "operating_profit_margin_pct",
    ]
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

    if cf_intel_xlsx.exists():
        cf_df = pd.read_excel(cf_intel_xlsx, sheet_name="Cash Flow Intelligence")[
            ["company_id", "fcf_cagr_5yr"]
        ].copy()
        cf_df["company_id"] = cf_df["company_id"].map(_norm_ticker)
        cf_df["fcf_cagr_5yr"] = pd.to_numeric(cf_df["fcf_cagr_5yr"], errors="coerce")
    else:
        cf_df = pd.DataFrame(columns=["company_id", "fcf_cagr_5yr"])

    df = (
        companies[["company_id", "company_name"]]
        .drop_duplicates("company_id")
        .merge(sectors[["company_id", "broad_sector"]], on="company_id", how="left")
        .merge(latest_df, on="company_id", how="left")
        .merge(cf_df, on="company_id", how="left")
        .sort_values("company_id")
        .reset_index(drop=True)
    )
    df["broad_sector"] = df["broad_sector"].fillna("Unclassified")
    return df


def impute_by_sector_median(
    df: pd.DataFrame,
    features: list[str] = CLUSTERING_FEATURES,
) -> pd.DataFrame:
    """Impute missing feature values using broad_sector median (fallback: universe median)."""
    imputed = df.copy()
    for col in features:
        imputed[col] = pd.to_numeric(imputed[col], errors="coerce")
        sector_med = imputed.groupby("broad_sector")[col].transform("median")
        imputed[col] = imputed[col].fillna(sector_med)
        universe_med = float(imputed[col].median()) if imputed[col].notna().any() else 0.0
        imputed[col] = imputed[col].fillna(universe_med)
    return imputed


def compute_elbow_inertias(
    scaled_features: np.ndarray,
    k_range: range = range(2, 11),
    random_state: int = RANDOM_STATE,
) -> dict[int, float]:
    """Compute KMeans inertia for each ``k`` in ``k_range``."""
    inertias: dict[int, float] = {}
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=random_state, n_init="auto")
        km.fit(scaled_features)
        inertias[int(k)] = float(km.inertia_)
    return inertias


def plot_elbow_curve(
    inertias: dict[int, float],
    output_path: Path = DEFAULT_ELBOW_PLOT,
    chosen_k: int = N_CLUSTERS,
) -> Path:
    """Plot KMeans inertia vs k (2..10) and highlight chosen k=5."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ks = sorted(inertias)
    vals = [inertias[k] for k in ks]

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(ks, vals, marker="o", linewidth=2.2, color="#17365D", label="Within-Cluster SSE (Inertia)")
    if chosen_k in inertias:
        ax.axvline(chosen_k, color="#DC2626", linestyle="--", linewidth=1.4, label=f"Selected k = {chosen_k}")
        ax.scatter([chosen_k], [inertias[chosen_k]], color="#DC2626", s=85, zorder=5)

    ax.set_title("KMeans Elbow Curve (k = 2 to 10)", fontsize=12, fontweight="bold", color="#17365D")
    ax.set_xlabel("Number of Clusters (k)", fontsize=10)
    ax.set_ylabel("Inertia (Within-Cluster Sum of Squares)", fontsize=10)
    ax.set_xticks(ks)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(output_path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    logger.info("Saved elbow plot to %s", output_path)
    return output_path


def assign_initial_cluster_names(profile_df: pd.DataFrame) -> dict[int, str]:
    """Assign descriptive archetype names based on cluster feature medians."""
    # Sort clusters by key traits to assign unique, descriptive names
    remaining = set(profile_df["cluster_id"].tolist())
    mapping: dict[int, str] = {}

    # 1. Highest ROE outlier / hyper-efficiency cluster
    c_top_roe = int(profile_df.loc[profile_df["return_on_equity_pct"].idxmax(), "cluster_id"])
    mapping[c_top_roe] = "High-ROE / Outlier Compounders"
    remaining.discard(c_top_roe)

    # 2. Highest Debt-to-Equity cluster (typically Financials / capital-heavy)
    sub = profile_df.loc[profile_df["cluster_id"].isin(remaining)]
    if not sub.empty:
        c_lev = int(sub.loc[sub["debt_to_equity"].idxmax(), "cluster_id"])
        mapping[c_lev] = "Leveraged / Financial Titans"
        remaining.discard(c_lev)

    # 3. Highest Revenue CAGR cluster (growth leaders)
    sub = profile_df.loc[profile_df["cluster_id"].isin(remaining)]
    if not sub.empty:
        c_growth = int(sub.loc[sub["revenue_cagr_5yr"].idxmax(), "cluster_id"])
        mapping[c_growth] = "Emerging High-Growth"
        remaining.discard(c_growth)

    # 4. Highest Operating Margin / Cash Compounders among remaining
    sub = profile_df.loc[profile_df["cluster_id"].isin(remaining)]
    if not sub.empty:
        c_margin = int(sub.loc[sub["operating_profit_margin_pct"].idxmax(), "cluster_id"])
        mapping[c_margin] = "High-Quality Compounders"
        remaining.discard(c_margin)

    # 5. Remaining cluster -> Value / Cyclical Steady
    for cid in sorted(remaining):
        mapping[cid] = "Value Cyclicals & Steady"

    return mapping


def run_clustering(
    db_path: Path = DEFAULT_DB_PATH,
    cf_intel_xlsx: Path = DEFAULT_CF_INTEL_XLSX,
    elbow_plot_path: Path = DEFAULT_ELBOW_PLOT,
    cluster_csv_path: Path = DEFAULT_CLUSTER_CSV,
    n_clusters: int = N_CLUSTERS,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[int, float]]:
    """Run sector-median imputation, StandardScaler, elbow analysis, and KMeans(n=5)."""
    raw_df = load_clustering_dataset(db_path=db_path, cf_intel_xlsx=cf_intel_xlsx)
    imputed_df = impute_by_sector_median(raw_df, CLUSTERING_FEATURES)

    scaler = StandardScaler()
    scaled = scaler.fit_transform(imputed_df[CLUSTERING_FEATURES].values)

    inertias = compute_elbow_inertias(scaled, k_range=range(2, 11), random_state=random_state)
    plot_elbow_curve(inertias, output_path=elbow_plot_path, chosen_k=n_clusters)

    kmeans = KMeans(n_clusters=n_clusters, random_state=random_state, n_init="auto")
    cluster_ids = kmeans.fit_predict(scaled)
    centroids = kmeans.cluster_centers_
    distances = np.linalg.norm(scaled - centroids[cluster_ids], axis=1)

    imputed_df["cluster_id"] = cluster_ids.astype(int)
    imputed_df["distance_from_centroid"] = np.round(distances, 4)

    profile_df = (
        imputed_df.groupby("cluster_id", as_index=False)[CLUSTERING_FEATURES]
        .median()
    )
    name_map = assign_initial_cluster_names(profile_df)
    imputed_df["cluster_name"] = imputed_df["cluster_id"].map(name_map)

    out_df = imputed_df[OUTPUT_COLUMNS].sort_values(["cluster_id", "company_id"]).reset_index(drop=True)
    cluster_csv_path.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(cluster_csv_path, index=False, encoding="utf-8-sig")

    logger.info("Saved %s (%d companies, %d clusters)", cluster_csv_path, len(out_df), n_clusters)
    return out_df, imputed_df, inertias


def main() -> None:
    """CLI entrypoint for Sprint 6 Day 36 KMeans clustering."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    out_df, imputed_df, inertias = run_clustering()
    counts = out_df.groupby(["cluster_id", "cluster_name"]).size()
    logger.info("Cluster counts:\n%s", counts.to_string())
    logger.info("Elbow inertias (k=2..10): %s", {k: round(v, 2) for k, v in inertias.items()})


if __name__ == "__main__":
    main()
