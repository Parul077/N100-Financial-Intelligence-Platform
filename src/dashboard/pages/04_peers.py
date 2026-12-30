"""Peer-group comparison dashboard (Day 24)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dashboard.utils.db import get_peer_group_names, get_peers


st.set_page_config(page_title="Peer Comparison", page_icon="📊", layout="wide")
st.title("Peer Comparison")
st.caption("Compare a company with its assigned peer group using the project's peer-percentile dataset.")

# These are metrics produced by the Day 18 peer-percentile pipeline.
METRIC_LABELS = {
    "return_on_equity_pct": "ROE",
    "roce_percentage": "ROCE",
    "net_profit_margin_pct": "Net Profit Margin",
    "debt_to_equity_inverse": "Debt / Equity (inverse)",
    "free_cash_flow_cr": "Free Cash Flow",
    "pat_cagr_5yr": "PAT CAGR 5Y",
    "revenue_cagr_5yr": "Revenue CAGR 5Y",
    "interest_coverage": "Interest Coverage",
    "eps_cagr_5yr": "EPS CAGR 5Y",
    "asset_turnover": "Asset Turnover",
}


def _year_number(value):
    text = str(value).strip()
    try:
        return int(text[-4:])
    except (TypeError, ValueError):
        return -1


def _latest_metric_rows(peers):
    """Keep one common latest reporting year per metric across the group."""
    data = peers.copy()
    data["value"] = pd.to_numeric(data["value"], errors="coerce")
    data["percentile_rank"] = pd.to_numeric(data["percentile_rank"], errors="coerce")
    data["_year_number"] = data["year"].map(_year_number)
    data = data.dropna(subset=["company_id", "metric", "percentile_rank"])
    if data.empty:
        return data

    latest_year_by_metric = data.groupby("metric")["_year_number"].transform("max")
    data = data.loc[data["_year_number"].eq(latest_year_by_metric)].copy()
    # The database pipeline removes conflicting observations. This final
    # duplicate guard protects the chart from repeated join rows.
    data = data.drop_duplicates(
        subset=["company_id", "peer_group_name", "metric", "year"]
    )
    return data


def _metric_columns(available_metrics):
    preferred = list(METRIC_LABELS)
    selected = [metric for metric in preferred if metric in available_metrics]
    return selected[:8]


def _radar_chart(metric_frame, selected_id, selected_name, group_name, metrics):
    company_rows = metric_frame.loc[metric_frame["company_id"] == selected_id]
    peer_rows = metric_frame.loc[metric_frame["company_id"] != selected_id]

    company_values = (
        company_rows.set_index("metric")["percentile_rank"].reindex(metrics) * 100
    )
    peer_values = (
        peer_rows.groupby("metric")["percentile_rank"].mean().reindex(metrics) * 100
    )

    labels = [METRIC_LABELS.get(metric, metric) for metric in metrics]
    company_plot = company_values.astype(float).tolist()
    peer_plot = peer_values.astype(float).tolist()

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=company_plot + company_plot[:1],
            theta=labels + labels[:1],
            fill="toself",
            name=selected_name,
            line=dict(width=2),
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=peer_plot + peer_plot[:1],
            theta=labels + labels[:1],
            fill="toself",
            name=f"{group_name} average",
            line=dict(width=2, dash="dash"),
        )
    )
    fig.update_layout(
        title="Company percentile vs peer-group average",
        polar=dict(radialaxis=dict(visible=True, range=[0, 100], ticksuffix="%")),
        showlegend=True,
        height=520,
        margin=dict(l=45, r=45, t=70, b=60),
        legend=dict(orientation="h", yanchor="bottom", y=-0.18, xanchor="center", x=0.5),
    )
    return fig, company_values, peer_values


def main():
    try:
        groups = get_peer_group_names()
    except Exception as exc:
        st.error(f"Could not load peer groups: {exc}")
        st.stop()

    if not groups:
        st.warning("No peer-group assignments were found in the database.")
        st.stop()

    group_name = st.selectbox("Peer group", groups)

    try:
        peers = get_peers(group_name)
    except Exception as exc:
        st.error(f"Could not load the selected peer group: {exc}")
        st.stop()

    if peers.empty:
        st.info("No companies are assigned to this peer group.")
        st.stop()

    company_info = (
        peers[["company_id", "company_name", "is_benchmark", "broad_sector", "sub_sector"]]
        .drop_duplicates(subset=["company_id"])
        .sort_values(["is_benchmark", "company_name"], ascending=[False, True])
        .reset_index(drop=True)
    )
    company_info["display_name"] = company_info.apply(
        lambda row: (
            f"{row['company_name']} ({row['company_id']})"
            + (" — Benchmark" if bool(row["is_benchmark"]) else "")
        ),
        axis=1,
    )

    metric_frame = _latest_metric_rows(peers)
    metrics = _metric_columns(set(metric_frame["metric"].dropna().unique()))

    st.subheader(f"{group_name}")
    total_companies = company_info["company_id"].nunique()
    benchmark_count = int(company_info["is_benchmark"].fillna(0).astype(bool).sum())
    k1, k2, k3 = st.columns(3)
    k1.metric("Companies in group", total_companies)
    k2.metric("Benchmark companies", benchmark_count)
    k3.metric("Metrics available", len(metrics))

    if metric_frame.empty or not metrics:
        st.warning("Peer membership exists, but usable peer-percentile metrics were not found.")
        st.dataframe(company_info.drop(columns="display_name"), use_container_width=True, hide_index=True)
        st.stop()

    options = company_info["display_name"].tolist()
    selected_label = st.selectbox("Select company", options)
    selected_row = company_info.loc[company_info["display_name"] == selected_label].iloc[0]
    selected_id = selected_row["company_id"]
    selected_name = selected_row["company_name"]

    available_for_company = set(
        metric_frame.loc[metric_frame["company_id"] == selected_id, "metric"]
    )
    chart_metrics = [metric for metric in metrics if metric in available_for_company]

    left, right = st.columns([1.5, 1])
    with left:
        if chart_metrics:
            fig, company_values, peer_values = _radar_chart(
                metric_frame, selected_id, selected_name, group_name, chart_metrics
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption(
                "Radar values are percentile ranks (0–100). The peer average excludes "
                "the selected company and averages the other companies' percentile ranks."
            )
        else:
            st.info("No percentile metrics are available for this company.")
    with right:
        st.subheader("Selected company")
        st.write(f"**Ticker:** {selected_id}")
        st.write(f"**Sector:** {selected_row.get('broad_sector') or 'Not available'}")
        st.write(f"**Sub-sector:** {selected_row.get('sub_sector') or 'Not available'}")
        if chart_metrics:
            summary = pd.DataFrame({
                "Metric": [METRIC_LABELS.get(metric, metric) for metric in chart_metrics],
                "Company percentile": [
                    round(float(company_values.loc[metric]), 1)
                    if pd.notna(company_values.loc[metric]) else np.nan
                    for metric in chart_metrics
                ],
                "Peer average percentile": [
                    round(float(peer_values.loc[metric]), 1)
                    if pd.notna(peer_values.loc[metric]) else np.nan
                    for metric in chart_metrics
                ],
            })
            st.dataframe(summary, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Peer-group company metrics")
    st.caption("Latest common reporting year per metric. Raw metric values are shown where available.")
    latest = metric_frame.loc[metric_frame["metric"].isin(metrics)].copy()
    latest["metric_label"] = latest["metric"].map(METRIC_LABELS).fillna(latest["metric"])
    latest["percentile_rank_pct"] = (latest["percentile_rank"] * 100).round(1)

    value_table = latest.pivot_table(
        index=["company_id", "company_name"],
        columns="metric_label",
        values="value",
        aggfunc="first",
    ).reset_index()
    percentile_table = latest.pivot_table(
        index=["company_id", "company_name"],
        columns="metric_label",
        values="percentile_rank_pct",
        aggfunc="first",
    ).reset_index()

    benchmark_ids = set(
        company_info.loc[company_info["is_benchmark"].fillna(0).astype(bool), "company_id"]
    )
    if not value_table.empty:
        value_table.insert(
            0,
            "Benchmark",
            value_table["company_id"].map(lambda value: "★" if value in benchmark_ids else ""),
        )
        st.markdown("**Raw metric values**")
        st.dataframe(value_table, use_container_width=True, hide_index=True)

    if not percentile_table.empty:
        st.markdown("**Percentile rankings (0–100)**")
        st.dataframe(percentile_table, use_container_width=True, hide_index=True)


main()
