from __future__ import annotations

import sys
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


# ---------------------------------------------------------
# PATHS AND CONFIGURATION
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
OUTPUT_DIR = PROJECT_ROOT / "reports" / "radar_charts"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Eight Day 19 radar axes.
# FCF Score is explicitly represented by positive FCF consistency.
METRICS = {
    "ROE": {
        "column": "return_on_equity_pct",
        "lower_is_better": False,
    },
    "ROCE": {
        "column": "roce_percentage",
        "lower_is_better": False,
    },
    "NPM": {
        "column": "net_profit_margin_pct",
        "lower_is_better": False,
    },
    "D/E": {
        "column": "debt_to_equity",
        "lower_is_better": True,
    },
    "FCF Score": {
        "column": "fcf_positive_consistency",
        "lower_is_better": False,
    },
    "PAT CAGR": {
        "column": "pat_cagr_5yr",
        "lower_is_better": False,
    },
    "Revenue CAGR": {
        "column": "revenue_cagr_5yr",
        "lower_is_better": False,
    },
    "Composite Score": {
        "column": "composite_quality_score",
        "lower_is_better": False,
    },
}


# ---------------------------------------------------------
# LOAD SCREENER DATA
# ---------------------------------------------------------

from src.screener.engine import load_screener_data


def load_peer_mapping():
    """Load the Day 18 peer mapping from SQLite."""

    with sqlite3.connect(DB_PATH) as connection:
        mapping = pd.read_sql_query(
            """
            SELECT company_id, peer_group_name
            FROM peer_groups
            """,
            connection,
        )

    mapping["company_id"] = (
        mapping["company_id"].astype(str).str.strip().str.upper()
    )

    if mapping["company_id"].duplicated().any():
        duplicates = mapping.loc[
            mapping["company_id"].duplicated(keep=False),
            "company_id",
        ].tolist()

        raise ValueError(
            f"Duplicate peer assignments found: {duplicates}"
        )

    return mapping


# ---------------------------------------------------------
# NORMALIZE METRICS TO 0-100
# ---------------------------------------------------------

def normalize_metrics(data):
    """
    Convert financial metrics to percentile scores.

    Normalization is performed across the Nifty 100 universe.
    Missing values remain NaN.
    """

    result = pd.DataFrame(index=data.index)

    for label, config in METRICS.items():
        column = config["column"]

        if column not in data.columns:
            raise ValueError(
                f"Required radar metric missing: {column}"
            )

        values = pd.to_numeric(
            data[column], errors="coerce"
        ).replace([np.inf, -np.inf], np.nan)

        valid = values.dropna()

        if valid.empty:
            result[label] = np.nan
            continue

        # Average percentile ranks handle tied observations.
        scores = valid.rank(method="average", pct=True) * 100

        if config["lower_is_better"]:
            scores = 100 - scores

        result[label] = np.nan
        result.loc[scores.index, label] = scores

    return result


# ---------------------------------------------------------
# RADAR CHART GENERATION
# ---------------------------------------------------------

def create_radar_chart(
    company_id,
    company_values,
    reference_values,
    reference_name,
    peer_group,
    output_path,
):
    labels = list(METRICS.keys())
    number_of_axes = len(labels)

    angles = np.linspace(
        0,
        2 * np.pi,
        number_of_axes,
        endpoint=False,
    ).tolist()

    # Close the radar chart.
    closed_angles = angles + angles[:1]

    company_array = company_values.reindex(labels).to_numpy(
        dtype=float
    )

    reference_array = reference_values.reindex(labels).to_numpy(
        dtype=float
    )

    company_closed = np.append(company_array, company_array[0])
    reference_closed = np.append(
        reference_array, reference_array[0]
    )

    fig, ax = plt.subplots(
        figsize=(9, 9),
        subplot_kw={"polar": True},
    )

    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)

    ax.set_xticks(angles)
    ax.set_xticklabels(labels, fontsize=10)

    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(
        ["20", "40", "60", "80", "100"],
        fontsize=8,
    )

    # Company polygon. Missing metrics remain gaps.
    ax.plot(
        closed_angles,
        company_closed,
        linewidth=2,
        marker="o",
        markersize=5,
        label=company_id,
    )

    if np.isfinite(company_array).sum() >= 3:
        ax.fill(
            closed_angles,
            company_closed,
            alpha=0.18,
        )

    # Peer or Nifty 100 reference.
    ax.plot(
        closed_angles,
        reference_closed,
        linestyle="--",
        linewidth=2,
        marker=".",
        markersize=4,
        label=reference_name,
    )

    if np.isfinite(reference_array).sum() >= 3:
        ax.fill(
            closed_angles,
            reference_closed,
            alpha=0.06,
        )

    group_label = peer_group or "Unassigned"

    ax.set_title(
        f"{company_id}\nPeer group: {group_label}",
        fontsize=14,
        fontweight="bold",
        pad=25,
    )

    ax.legend(
        loc="upper right",
        bbox_to_anchor=(1.30, 1.12),
        fontsize=9,
    )

    ax.grid(alpha=0.35)

    fig.tight_layout()
    fig.savefig(
        output_path,
        dpi=180,
        bbox_inches="tight",
    )
    plt.close(fig)


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():
    print("=" * 70)
    print("DAY 19 — RADAR CHART GENERATION")
    print("=" * 70)

    data = load_screener_data()

    if data["company_id"].duplicated().any():
        raise ValueError(
            "Duplicate companies found in screener data."
        )

    data["company_id"] = (
        data["company_id"].astype(str).str.strip().str.upper()
    )

    print("Companies loaded:", len(data))

    mapping = load_peer_mapping()

    # Keep Day 18 mapping separate from any existing
    # peer-group column returned by the screener loader.
    mapping = mapping.rename(
        columns={"peer_group_name": "day18_peer_group"}
    )

    data = data.merge(
        mapping,
        on="company_id",
        how="left",
        validate="one_to_one",
    )

    # Use ONLY the Day 18 mapping for radar references.
    data["radar_peer_group"] = data["day18_peer_group"]

    print(
        "Peer-assigned companies:",
        data["radar_peer_group"].notna().sum(),
    )
    print(
        "Unassigned companies:",
        data["radar_peer_group"].isna().sum(),
    )

    normalized = normalize_metrics(data)

    # Calculate actual normalized averages per peer group.
    peer_averages = {}

    for group_name, group in data.groupby(
        "radar_peer_group", dropna=True
    ):
        indices = group.index

        peer_averages[group_name] = (
            normalized.loc[indices].mean(axis=0)
        )

    # Nifty 100 reference for unassigned companies.
    nifty_average = normalized.mean(axis=0)

    manifest = []

    for index, row in data.iterrows():
        company_id = row["company_id"]
        group_name = row["radar_peer_group"]

        company_values = normalized.loc[index]

        if pd.notna(group_name):
            reference_values = peer_averages[group_name]
            reference_name = f"{group_name} average"
            reference_type = "Peer group average"
        else:
            reference_values = nifty_average
            reference_name = "Nifty 100 average"
            reference_type = "Nifty 100 average"

        filename = f"{company_id}_radar.png"
        output_path = OUTPUT_DIR / filename

        create_radar_chart(
            company_id=company_id,
            company_values=company_values,
            reference_values=reference_values,
            reference_name=reference_name,
            peer_group=group_name,
            output_path=output_path,
        )

        missing_metrics = [
            label
            for label in METRICS
            if pd.isna(company_values[label])
        ]

        manifest.append({
            "company_id": company_id,
            "peer_group": (
                group_name if pd.notna(group_name) else ""
            ),
            "reference_type": reference_type,
            "reference_name": reference_name,
            "missing_metrics": ", ".join(missing_metrics),
            "composite_quality_score": row.get(
                "composite_quality_score", np.nan
            ),
            "filename": filename,
            "file_exists": output_path.exists(),
        })

    manifest_df = pd.DataFrame(manifest)

    manifest_path = OUTPUT_DIR / "radar_chart_manifest.csv"
    manifest_df.to_csv(manifest_path, index=False)

    print("\n========== GENERATION SUMMARY ==========")
    print("Companies:", len(data))
    print("Charts generated:", manifest_df["file_exists"].sum())
    print(
        "Peer-group charts:",
        (manifest_df["peer_group"] != "").sum(),
    )
    print(
        "Nifty 100 reference charts:",
        (manifest_df["peer_group"] == "").sum(),
    )
    print("Peer groups:", data["radar_peer_group"].nunique())
    print("Manifest:", manifest_path)

    if not manifest_df["file_exists"].all():
        raise RuntimeError("Some radar charts were not generated.")

    if len(manifest_df) != 92:
        raise RuntimeError(
            f"Expected 92 charts, generated {len(manifest_df)}."
        )

    print("\nDAY 19 RADAR GENERATION PASSED")


if __name__ == "__main__":
    main()
