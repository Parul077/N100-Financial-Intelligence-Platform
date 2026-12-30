
"""Sector analysis dashboard (Day 25)."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard.utils.db import (
    get_companies,
    get_home_data,
    get_available_years,
)


def main():
    st.title("Sector Analysis")
    st.caption(
        "Compare sector composition, profitability, valuation and "
        "financial performance across the Nifty 100."
    )

    # ---------------------------------------------------------
    # 1. Load data
    # ---------------------------------------------------------
    try:
        companies = get_companies()
        years = get_available_years()
    except Exception as exc:
        st.error(f"Could not load sector data: {exc}")
        st.stop()

    sector_data = companies.dropna(subset=["broad_sector"]).copy()

    if sector_data.empty:
        st.warning("No sector assignments are available.")
        st.stop()

    year_options = sorted(
        {str(y)[-4:] for y in years if str(y)[-4:].isdigit()},
        reverse=True,
    )

    if not year_options:
        st.warning("No reporting years are available.")
        st.stop()

    selected_year = st.selectbox(
        "Reporting year",
        year_options,
    )

    try:
        financials = get_home_data(int(selected_year))
    except Exception as exc:
        st.error(f"Could not load financial data: {exc}")
        st.stop()

    # ---------------------------------------------------------
    # 2. Merge sector and financial data
    # ---------------------------------------------------------
    data = sector_data.merge(
        financials.drop(
            columns=["company_name", "broad_sector", "sub_sector"],
            errors="ignore",
        ),
        on="company_id",
        how="left",
    )

    numeric_columns = [
        "return_on_equity_pct",
        "net_profit_margin_pct",
        "debt_to_equity",
        "pe_ratio",
        "pb_ratio",
        "index_weight_pct",
    ]

    for column in numeric_columns:
        if column in data.columns:
            data[column] = pd.to_numeric(
                data[column],
                errors="coerce",
            )

    # ---------------------------------------------------------
    # 3. Sector-level aggregation
    # ---------------------------------------------------------
    summary = (
        data.groupby("broad_sector", dropna=False)
        .agg(
            companies=("company_id", "nunique"),
            average_roe=("return_on_equity_pct", "mean"),
            median_roe=("return_on_equity_pct", "median"),
            average_npm=("net_profit_margin_pct", "mean"),
            median_npm=("net_profit_margin_pct", "median"),
            median_pe=("pe_ratio", "median"),
            median_pb=("pb_ratio", "median"),
            average_de=("debt_to_equity", "mean"),
            total_index_weight=("index_weight_pct", "sum"),
        )
        .reset_index()
        .sort_values("companies", ascending=False)
    )

    # ---------------------------------------------------------
    # 4. Overview KPIs
    # ---------------------------------------------------------
    st.subheader(f"Sector overview — {selected_year}")

    total_companies = data["company_id"].nunique()
    total_sectors = data["broad_sector"].nunique()

    overall_median_roe = data["return_on_equity_pct"].median()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Companies covered",
        total_companies,
    )

    c2.metric(
        "Sectors represented",
        total_sectors,
    )

    c3.metric(
        "Overall median ROE",
        (
            f"{overall_median_roe:.2f}%"
            if pd.notna(overall_median_roe)
            else "N/A"
        ),
        help=(
            "Median company-level ROE across the available "
            "companies. Median is less sensitive to extreme values."
        ),
    )

    st.divider()

    # ---------------------------------------------------------
    # 5. Company distribution and median ROE
    # ---------------------------------------------------------
    left, right = st.columns(2)

    with left:
        st.subheader("Company distribution by sector")

        fig = px.pie(
            summary,
            names="broad_sector",
            values="companies",
            hole=0.48,
            color_discrete_sequence=px.colors.qualitative.Set3,
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Companies: %{value}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            ),
        )

        fig.update_layout(
            height=450,
            margin=dict(l=10, r=10, t=30, b=70),
            legend_title_text="Sector",
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.08,
                xanchor="center",
                x=0.5,
            ),
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    with right:
        st.subheader("Median ROE by sector")

        roe_data = summary.dropna(
            subset=["median_roe"]
        ).sort_values(
            "median_roe",
            ascending=True,
        )

        if not roe_data.empty:
            fig = px.bar(
                roe_data,
                x="median_roe",
                y="broad_sector",
                orientation="h",
                text="median_roe",
                labels={
                    "median_roe": "Median ROE (%)",
                    "broad_sector": "Sector",
                },
                color="median_roe",
                color_continuous_scale="Blues",
            )

            fig.update_traces(
                texttemplate="%{text:.2f}%",
                textposition="outside",
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Median ROE: %{x:.2f}%"
                    "<extra></extra>"
                ),
            )

            fig.update_layout(
                height=430,
                showlegend=False,
                coloraxis_showscale=False,
                margin=dict(l=10, r=65, t=30, b=10),
                yaxis_title="Sector",
                xaxis_title="Median ROE (%)",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )
        else:
            st.info("ROE data is unavailable.")

    st.divider()

    # ---------------------------------------------------------
    # 6. Sector profitability comparison
    # ---------------------------------------------------------
    st.subheader("Sector profitability comparison")

    profitability = summary.melt(
        id_vars="broad_sector",
        value_vars=["median_roe", "median_npm"],
        var_name="metric",
        value_name="percentage",
    ).dropna(
        subset=["percentage"]
    )

    profitability["metric"] = profitability["metric"].map(
        {
            "median_roe": "Median ROE",
            "median_npm": "Median Net Profit Margin",
        }
    )

    if not profitability.empty:
        fig = px.bar(
            profitability,
            x="broad_sector",
            y="percentage",
            color="metric",
            barmode="group",
            text="percentage",
            labels={
                "broad_sector": "Sector",
                "percentage": "Percentage (%)",
                "metric": "Metric",
            },
            color_discrete_sequence=["#80C8F8", "#0875D1"],
        )

        fig.update_traces(
            texttemplate="%{text:.1f}%",
            textposition="outside",
            cliponaxis=False,
        )

        fig.update_layout(
            height=500,
            xaxis_tickangle=-35,
            margin=dict(l=30, r=30, t=30, b=100),
            legend_title_text="Metric",
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )
    else:
        st.info("Profitability data is unavailable.")

    st.divider()

    # ---------------------------------------------------------
    # 7. Sector valuation comparison
    # ---------------------------------------------------------
    st.subheader("Sector valuation comparison")

    valuation = summary[
        ["broad_sector", "median_pe", "median_pb"]
    ].melt(
        id_vars="broad_sector",
        var_name="valuation_metric",
        value_name="median_value",
    ).dropna(
        subset=["median_value"]
    )

    valuation["valuation_metric"] = valuation[
        "valuation_metric"
    ].map(
        {
            "median_pe": "Median P/E",
            "median_pb": "Median P/B",
        }
    )

    if not valuation.empty:
        fig = px.bar(
            valuation,
            x="broad_sector",
            y="median_value",
            color="valuation_metric",
            barmode="group",
            labels={
                "broad_sector": "Sector",
                "median_value": "Median multiple",
                "valuation_metric": "Metric",
            },
            color_discrete_sequence=["#80C8F8", "#0875D1"],
        )

        fig.update_layout(
            height=470,
            xaxis_tickangle=-35,
            margin=dict(l=30, r=30, t=30, b=100),
            legend_title_text="Metric",
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )
    else:
        st.info(
            "Valuation data is unavailable for this reporting year."
        )

    st.divider()

    # ---------------------------------------------------------
    # 8. Sector summary table
    # ---------------------------------------------------------
    st.subheader("Sector summary table")

    formatted = summary.rename(
        columns={
            "broad_sector": "Sector",
            "companies": "Companies",
            "average_roe": "Average ROE (%)",
            "median_roe": "Median ROE (%)",
            "average_npm": "Average NPM (%)",
            "median_npm": "Median NPM (%)",
            "median_pe": "Median P/E",
            "median_pb": "Median P/B",
            "average_de": "Average D/E",
            "total_index_weight": "Total Index Weight (%)",
        }
    )

    formatted = formatted.round(2)

    st.dataframe(
        formatted,
        use_container_width=True,
        hide_index=True,
        height=420,
        column_config={
            "Sector": st.column_config.TextColumn(
                "Sector",
                width="large",
            ),
            "Companies": st.column_config.NumberColumn(
                "Companies",
                width="small",
                format="%d",
            ),
            "Average ROE (%)": st.column_config.NumberColumn(
                "Average ROE (%)",
                format="%.2f",
            ),
            "Median ROE (%)": st.column_config.NumberColumn(
                "Median ROE (%)",
                format="%.2f",
            ),
            "Average NPM (%)": st.column_config.NumberColumn(
                "Average NPM (%)",
                format="%.2f",
            ),
            "Median NPM (%)": st.column_config.NumberColumn(
                "Median NPM (%)",
                format="%.2f",
            ),
            "Median P/E": st.column_config.NumberColumn(
                "Median P/E",
                format="%.2f",
            ),
            "Median P/B": st.column_config.NumberColumn(
                "Median P/B",
                format="%.2f",
            ),
            "Average D/E": st.column_config.NumberColumn(
                "Average D/E",
                format="%.2f",
            ),
            "Total Index Weight (%)": st.column_config.NumberColumn(
                "Total Index Weight (%)",
                format="%.2f",
            ),
        },
    )

    # ---------------------------------------------------------
    # 9. CSV download
    # ---------------------------------------------------------
    st.download_button(
        "Download sector summary (CSV)",
        data=formatted.to_csv(
            index=False
        ).encode("utf-8-sig"),
        file_name=(
            f"nifty100_sector_summary_{selected_year}.csv"
        ),
        mime="text/csv",
    )

    st.caption(
        "Median ROE and median NPM are used in the profitability "
        "charts to reduce the influence of extreme observations. "
        "Average ROE and average NPM remain available in the table. "
        "Source values are not modified. Missing financial values "
        "are excluded from each metric's calculation. "
        "Index weight is not market capitalization. "
        "Note: P/E and P/B valuation multiples come from market_cap.xlsx (SIMULATED dataset)."
    )


main()
