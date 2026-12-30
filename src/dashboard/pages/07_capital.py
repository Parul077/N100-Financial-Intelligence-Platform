
"""Capital allocation dashboard (Day 25)."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dashboard.utils.db import get_companies, get_cf, get_ratios


def year_number(value):
    try:
        return int(str(value).strip()[-4:])
    except (TypeError, ValueError):
        return None


def annual_records(frame):
    if frame is None or frame.empty:
        return pd.DataFrame()

    data = frame.copy()
    data["_year_num"] = data["year"].map(year_number)
    data = data.dropna(subset=["_year_num"])
    data = data[~data["year"].astype(str).str.contains("TTM", case=False)]
    data["_march"] = data["year"].astype(str).str.startswith("Mar ")
    data = data.sort_values(
        ["_year_num", "_march", "year"],
        ascending=[True, False, True],
    )
    return data.drop_duplicates("_year_num", keep="first").sort_values("_year_num")


def number(frame, column):
    if column in frame.columns:
        return pd.to_numeric(frame[column], errors="coerce")
    return pd.Series(np.nan, index=frame.index, dtype=float)


def main():
    st.title("Capital Allocation Map")
    st.caption(
        "Understand how companies generate, invest and allocate cash "
        "through their operating, investing and financing activities."
    )

    try:
        companies = get_companies()
    except Exception as exc:
        st.error(f"Could not load companies: {exc}")
        st.stop()

    companies = companies.drop_duplicates("company_id").copy()
    companies["display"] = companies.apply(
        lambda row: f"{row['company_name']} ({row['company_id']})",
        axis=1,
    )

    if companies.empty:
        st.warning("No company data is available.")
        st.stop()

    selected = st.selectbox("Select company", companies["display"].tolist())
    company = companies.loc[companies["display"] == selected].iloc[0]
    ticker = company["company_id"]

    try:
        cashflow = annual_records(get_cf(ticker))
        ratios = annual_records(get_ratios(ticker))
    except Exception as exc:
        st.error(f"Could not load cash-flow data: {exc}")
        st.stop()

    if cashflow.empty:
        st.info("No annual cash-flow records are available for this company.")
        st.stop()

    for col in [
        "operating_activity",
        "investing_activity",
        "financing_activity",
        "net_cash_flow",
    ]:
        cashflow[col] = number(cashflow, col)

    cashflow["free_cash_flow"] = (
        cashflow["operating_activity"] + cashflow["investing_activity"]
    )

    if not ratios.empty:
        ratio_columns = [
            col for col in [
                "_year_num",
                "capex_intensity_pct",
                "fcf_conversion_pct",
                "cfo_quality_score",
                "cfo_quality_label",
                "capital_allocation_pattern",
                "free_cash_flow_cr",
            ]
            if col in ratios.columns
        ]
        ratio_data = ratios[ratio_columns].drop_duplicates(
            "_year_num", keep="last"
        )
        cashflow = cashflow.merge(
            ratio_data,
            on="_year_num",
            how="left",
            suffixes=("", "_ratio"),
        )

    st.subheader(company["company_name"])
    st.caption(
        f"Ticker: {ticker}  |  Sector: "
        f"{company.get('broad_sector') or 'Not available'}"
    )

    years = cashflow["_year_num"].astype(int).tolist()
    selected_year = st.selectbox(
        "Reporting year",
        years,
        index=len(years) - 1,
    )
    record = cashflow.loc[cashflow["_year_num"] == selected_year].iloc[-1]

    cfo = record["operating_activity"]
    cfi = record["investing_activity"]
    cff = record["financing_activity"]
    fcf = record["free_cash_flow"]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Operating Cash Flow", f"₹{cfo:,.2f} Cr" if pd.notna(cfo) else "N/A")
    k2.metric("Investing Cash Flow", f"₹{cfi:,.2f} Cr" if pd.notna(cfi) else "N/A")
    k3.metric("Financing Cash Flow", f"₹{cff:,.2f} Cr" if pd.notna(cff) else "N/A")
    k4.metric("Free Cash Flow", f"₹{fcf:,.2f} Cr" if pd.notna(fcf) else "N/A")

    st.divider()
    st.subheader("Cash-flow composition")

    flow_data = pd.DataFrame({
        "Cash-flow activity": [
            "Operating activities",
            "Investing activities",
            "Financing activities",
        ],
        "Cash flow (₹ Cr)": [cfo, cfi, cff],
    }).dropna()

    if flow_data.empty:
        st.info(f"No cash-flow activity values are available for {selected_year}.")
    else:
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=flow_data["Cash-flow activity"],
                y=flow_data["Cash flow (₹ Cr)"],
                text=flow_data["Cash flow (₹ Cr)"].round(2),
                textposition="outside",
                cliponaxis=False,
            )
        )
        fig.update_layout(
            height=390,
            yaxis_title="Cash flow (₹ Cr)",
            showlegend=False,
            margin=dict(l=20, r=20, t=40, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)

    if len(cashflow) < 10:
        st.caption(
            f"Showing {len(cashflow)} available annual cash-flow records. "
            "Fewer than 10 years of history are available for this company."
        )

    st.subheader("Historical cash-flow trends")

    fig = go.Figure()
    for column, label in [
        ("operating_activity", "Operating Cash Flow"),
        ("investing_activity", "Investing Cash Flow"),
        ("financing_activity", "Financing Cash Flow"),
        ("free_cash_flow", "Free Cash Flow"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=cashflow["year"],
                y=cashflow[column],
                name=label,
                mode="lines+markers",
            )
        )

    fig.update_layout(
        height=450,
        yaxis_title="Cash flow (₹ Cr)",
        hovermode="x unified",
        legend_orientation="h",
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Cash-flow quality indicators")

    quality_columns = st.columns(3)

    for column, label, suffix in [
        ("capex_intensity_pct", "CapEx Intensity", "%"),
        ("fcf_conversion_pct", "FCF Conversion", "%"),
        ("cfo_quality_score", "CFO Quality Score", ""),
    ]:
        value = record.get(column, np.nan)
        if pd.notna(value):
            quality_columns[
                ["capex_intensity_pct", "fcf_conversion_pct", "cfo_quality_score"].index(column)
            ].metric(label, f"{float(value):.2f}{suffix}")
        else:
            quality_columns[
                ["capex_intensity_pct", "fcf_conversion_pct", "cfo_quality_score"].index(column)
            ].metric(label, "N/A")

    quality_label = record.get("cfo_quality_label", None)
    allocation_pattern = record.get("capital_allocation_pattern", None)

    st.write(
        f"**CFO Quality Label:** "
        f"{quality_label if pd.notna(quality_label) else 'Not available'}"
    )
    st.write(
        f"**Capital Allocation Pattern:** "
        f"{allocation_pattern if pd.notna(allocation_pattern) else 'Not available'}"
    )

    st.subheader("Historical cash-flow data")

    display_columns = [
        "year",
        "operating_activity",
        "investing_activity",
        "financing_activity",
        "net_cash_flow",
        "free_cash_flow",
    ]
    display = cashflow[display_columns].rename(columns={
        "year": "Reporting Period",
        "operating_activity": "Operating Cash Flow (₹ Cr)",
        "investing_activity": "Investing Cash Flow (₹ Cr)",
        "financing_activity": "Financing Cash Flow (₹ Cr)",
        "net_cash_flow": "Net Cash Flow (₹ Cr)",
        "free_cash_flow": "Free Cash Flow (₹ Cr)",
    })

    st.dataframe(
        display.round(2),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download cash-flow data (CSV)",
        data=display.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{ticker.lower()}_capital_allocation.csv",
        mime="text/csv",
    )

    st.caption(
        "Free Cash Flow is calculated as operating cash flow plus investing "
        "cash flow, consistent with the project's cash-flow KPI definition."
    )


main()
