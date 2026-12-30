
"""Historical financial trend dashboard (Day 25)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from src.dashboard.utils.db import get_companies, get_pl, get_bs, get_ratios


def year_number(value):
    text = str(value).strip()
    try:
        return int(text[-4:])
    except (TypeError, ValueError):
        return None


def annual_records(frame):
    """Prefer March annual records; use another available record if needed."""
    if frame is None or frame.empty or "year" not in frame.columns:
        return pd.DataFrame()

    data = frame.copy()
    data["_year_num"] = data["year"].map(year_number)
    data = data.dropna(subset=["_year_num"])
    data = data[~data["year"].astype(str).str.contains("TTM", case=False)]

    if data.empty:
        return data

    data["_is_march"] = data["year"].astype(str).str.startswith("Mar ")
    data = data.sort_values(
        ["_year_num", "_is_march", "year"],
        ascending=[True, False, True],
    )
    return data.drop_duplicates("_year_num", keep="first").sort_values("_year_num")


def numeric_column(frame, column):
    if column in frame.columns:
        return pd.to_numeric(frame[column], errors="coerce")
    return pd.Series(np.nan, index=frame.index, dtype=float)


def calculate_roce(pl, bs):
    """Calculate historical ROCE using EBIT / capital employed."""
    if pl.empty or bs.empty:
        return pd.DataFrame(columns=["_year_num", "roce_percentage"])

    pnl = annual_records(pl)
    balance = annual_records(bs)

    if pnl.empty or balance.empty:
        return pd.DataFrame(columns=["_year_num", "roce_percentage"])

    ebit_components = pd.DataFrame({
        "pbt": numeric_column(pnl, "profit_before_tax"),
        "interest": numeric_column(pnl, "interest"),
    })
    pnl["ebit"] = ebit_components.sum(axis=1, min_count=1)

    balance["capital_employed"] = (
        numeric_column(balance, "equity_capital")
        + numeric_column(balance, "reserves")
        + numeric_column(balance, "borrowings")
    )

    merged = pnl[["_year_num", "ebit"]].merge(
        balance[["_year_num", "capital_employed"]],
        on="_year_num",
        how="inner",
    )
    merged["roce_percentage"] = np.where(
        merged["capital_employed"] > 0,
        merged["ebit"] / merged["capital_employed"] * 100,
        np.nan,
    )
    return merged[["_year_num", "roce_percentage"]]


def main():
    st.title("Trend Analysis")
    st.caption(
        "Explore historical revenue, profitability and return trends "
        "for Nifty 100 companies."
    )

    try:
        companies = get_companies()
    except Exception as exc:
        st.error(f"Could not load companies: {exc}")
        st.stop()

    if companies.empty:
        st.warning("No company records are available.")
        st.stop()

    companies = companies.drop_duplicates("company_id").copy()
    companies["display"] = companies.apply(
        lambda r: f"{r['company_name']} ({r['company_id']})",
        axis=1,
    )

    selected = st.selectbox("Select company", companies["display"].tolist())
    company = companies.loc[companies["display"] == selected].iloc[0]
    ticker = company["company_id"]

    try:
        raw_pl = get_pl(ticker)
        raw_bs = get_bs(ticker)
        pl = annual_records(raw_pl)
        bs = annual_records(raw_bs)
        ratios = annual_records(get_ratios(ticker))
    except Exception as exc:
        st.error(f"Could not load historical financial data: {exc}")
        st.stop()

    if pl.empty:
        st.info("No annual profit-and-loss history is available for this company.")
        st.stop()

    pl["sales"] = numeric_column(pl, "sales")
    pl["net_profit"] = numeric_column(pl, "net_profit")
    pl["eps"] = numeric_column(pl, "eps")

    roce = calculate_roce(raw_pl, raw_bs)

    trend = pl[["_year_num", "year", "sales", "net_profit", "eps"]].copy()
    trend = trend.merge(roce, on="_year_num", how="left")

    if not ratios.empty:
        ratio_cols = [
            col for col in [
                "_year_num",
                "return_on_equity_pct",
                "revenue_cagr_5yr",
                "pat_cagr_5yr",
            ]
            if col in ratios.columns
        ]
        ratio_data = ratios.copy()
        ratio_data["_year_num"] = ratio_data["year"].map(year_number)
        ratio_data = ratio_data[ratio_cols].drop_duplicates("_year_num", keep="last")
        trend = trend.merge(ratio_data, on="_year_num", how="left")

    for col in ["return_on_equity_pct", "revenue_cagr_5yr", "pat_cagr_5yr"]:
        if col not in trend.columns:
            trend[col] = np.nan
        trend[col] = pd.to_numeric(trend[col], errors="coerce")

    trend = trend.sort_values("_year_num").reset_index(drop=True)

    st.subheader(company["company_name"])
    st.caption(
        f"Ticker: {ticker}  |  Sector: "
        f"{company.get('broad_sector') or 'Not available'}"
    )

    available_years = trend["_year_num"].dropna().astype(int).tolist()
    if not available_years:
        st.warning("No valid annual reporting periods were found.")
        st.stop()

    selected_year = st.selectbox(
        "Reporting year",
        available_years,
        index=len(available_years) - 1,
        format_func=lambda y: str(y),
    )

    selected_record = trend.loc[trend["_year_num"] == selected_year].iloc[-1]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(
        "Revenue",
        f"₹{selected_record['sales']:,.2f} Cr"
        if pd.notna(selected_record["sales"]) else "N/A",
    )
    k2.metric(
        "Net Profit",
        f"₹{selected_record['net_profit']:,.2f} Cr"
        if pd.notna(selected_record["net_profit"]) else "N/A",
    )
    k3.metric(
        "Revenue CAGR 5Y",
        f"{selected_record['revenue_cagr_5yr']:.2f}%"
        if pd.notna(selected_record["revenue_cagr_5yr"]) else "N/A",
    )
    k4.metric(
        "PAT CAGR 5Y",
        f"{selected_record['pat_cagr_5yr']:.2f}%"
        if pd.notna(selected_record["pat_cagr_5yr"]) else "N/A",
    )

    st.divider()
    st.subheader("Revenue and net profit trend")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["sales"],
            name="Revenue",
            mode="lines+markers",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["net_profit"],
            name="Net Profit",
            mode="lines+markers",
        ),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Revenue (₹ Cr)", secondary_y=False)
    fig.update_yaxes(title_text="Net Profit (₹ Cr)", secondary_y=True)
    fig.update_layout(
        height=430,
        hovermode="x unified",
        legend_orientation="h",
        margin=dict(l=20, r=20, t=40, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)

    if len(trend) < 10:
        st.caption(
            f"Showing {len(trend)} available annual records. "
            "Fewer than 10 years of history are available for this company."
        )

    st.subheader("ROE and ROCE trend")

    return_fig = go.Figure()
    return_fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["return_on_equity_pct"],
            name="ROE",
            mode="lines+markers",
        )
    )
    return_fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["roce_percentage"],
            name="ROCE",
            mode="lines+markers",
        )
    )
    return_fig.update_layout(
        yaxis_title="Return (%)",
        height=400,
        hovermode="x unified",
        legend_orientation="h",
    )
    st.plotly_chart(return_fig, use_container_width=True)

    st.subheader("Historical financial data")
    display_cols = [
        col for col in [
            "year", "sales", "net_profit", "eps",
            "return_on_equity_pct", "roce_percentage",
            "revenue_cagr_5yr", "pat_cagr_5yr",
        ]
        if col in trend.columns
    ]
    display = trend[display_cols].copy()
    display = display.rename(columns={
        "year": "Reporting Period",
        "sales": "Revenue (₹ Cr)",
        "net_profit": "Net Profit (₹ Cr)",
        "eps": "EPS",
        "return_on_equity_pct": "ROE (%)",
        "roce_percentage": "ROCE (%)",
        "revenue_cagr_5yr": "Revenue CAGR 5Y (%)",
        "pat_cagr_5yr": "PAT CAGR 5Y (%)",
    })
    st.dataframe(display, use_container_width=True, hide_index=True)

    st.download_button(
        "Download historical trends (CSV)",
        data=display.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{ticker.lower()}_historical_trends.csv",
        mime="text/csv",
    )

    st.caption(
        "ROCE is calculated as (PBT + interest) / "
        "(equity capital + reserves + borrowings) × 100. "
        "Annual March records are preferred where available."
    )


main()
