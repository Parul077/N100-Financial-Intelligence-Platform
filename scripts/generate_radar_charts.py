from pathlib import Path
import re
import sqlite3

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


DB = Path("db/nifty100.db")
OUTPUT_DIR = Path("reports/radar_charts")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

METRICS = [
    "return_on_equity_pct",
    "roce_percentage",
    "net_profit_margin_pct",
    "revenue_cagr_5yr",
    "pat_cagr_5yr",
    "eps_cagr_5yr",
    "debt_to_equity",
    "interest_coverage",
    "pe_ratio",
    "pb_ratio",
    "dividend_yield_pct",
]

LABELS = [
    "ROE",
    "ROCE",
    "Net Profit Margin",
    "Revenue CAGR",
    "PAT CAGR",
    "EPS CAGR",
    "Debt / Equity",
    "Interest Coverage",
    "P/E",
    "P/B",
    "Dividend Yield",
]

with sqlite3.connect(DB) as conn:
    data = pd.read_sql_query("""
        SELECT
            pp.company_id,
            c.company_name,
            pp.peer_group,
            pp.metric,
            pp.percentile_rank
        FROM peer_percentiles pp
        LEFT JOIN companies c
            ON pp.company_id = c.id
    """, conn)

if data.empty:
    raise ValueError("No peer percentile data found in SQLite.")

generated = []
skipped = []

for company_id, company_data in data.groupby("company_id"):

    company_name = company_data["company_name"].iloc[0]
    peer_group = company_data["peer_group"].iloc[0]

    if company_data["peer_group"].nunique() != 1:
        raise ValueError(
            f"{company_id} has multiple peer-group assignments."
        )

    scores = (
        company_data.set_index("metric")["percentile_rank"]
        .reindex(METRICS)
    )

    valid = scores.notna()

    if valid.sum() < 3:
        skipped.append(company_id)
        continue

    values = scores[valid].to_numpy(dtype=float)
    labels = [
        LABELS[i]
        for i, metric in enumerate(METRICS)
        if valid.iloc[i]
    ]

    # Peer-group median percentile reference.
    peer_median = np.full(len(values), 50.0)

    angles = np.linspace(
        0,
        2 * np.pi,
        len(values),
        endpoint=False
    )

    values_closed = np.concatenate([values, [values[0]]])
    median_closed = np.concatenate([
        peer_median,
        [peer_median[0]]
    ])
    angles_closed = np.concatenate([angles, [angles[0]]])

    fig, ax = plt.subplots(
        figsize=(10, 9),
        subplot_kw={"polar": True}
    )

    ax.plot(
        angles_closed,
        values_closed,
        linewidth=2,
        marker="o",
        label=company_id,
    )

    ax.fill(
        angles_closed,
        values_closed,
        alpha=0.18,
    )

    ax.plot(
        angles_closed,
        median_closed,
        linewidth=2,
        linestyle="--",
        label="Peer-group median (50th percentile)",
    )

    ax.set_xticks(angles)
    ax.set_xticklabels(labels, fontsize=9)

    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(
        ["20", "40", "60", "80", "100"],
        fontsize=8
    )

    ax.set_title(
        f"{company_name}\n"
        f"{company_id} | Peer Group: {peer_group}",
        pad=28,
        fontsize=13,
        fontweight="bold",
    )

    ax.legend(
        loc="upper right",
        bbox_to_anchor=(1.35, 1.15),
        fontsize=8,
    )

    fig.tight_layout()

    safe_id = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        company_id
    )

    filepath = OUTPUT_DIR / f"{safe_id}_radar.png"

    fig.savefig(
        filepath,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)
    generated.append(filepath.name)

# Save a manifest of generated charts.
manifest = pd.DataFrame({
    "company_id": [
        name.replace("_radar.png", "")
        for name in generated
    ],
    "filename": generated,
})

manifest.to_csv(
    OUTPUT_DIR / "radar_chart_manifest.csv",
    index=False
)

print("========== RADAR CHART GENERATION ==========")
print("Companies in source:", data["company_id"].nunique())
print("Charts generated:", len(generated))
print("Companies skipped:", len(skipped))
print("Output directory:", OUTPUT_DIR.resolve())

if skipped:
    print("Skipped company IDs:", skipped)

print("\n========== PEER GROUP CHART COUNTS ==========")

for group, subset in data.groupby("peer_group"):
    print(
        f"{group}: "
        f"{subset['company_id'].nunique()} companies"
    )

assert len(generated) + len(skipped) == data["company_id"].nunique()

print("\nRadar chart generation complete.")
