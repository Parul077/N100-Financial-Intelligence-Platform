import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard.utils.db import (
    get_home_data,
    get_sector_counts,
    get_top_quality_companies,
)


def numeric_series(frame: pd.DataFrame, column: str) -> pd.Series:
    """Return a clean numeric series with missing values dropped."""
    if column not in frame.columns:
        return pd.Series(dtype="float64")
    return pd.to_numeric(frame[column], errors="coerce").dropna()


def display_number(value, suffix: str = "", decimals: int = 2) -> str:
    """Format a numeric KPI value or return 'N/A' when missing."""
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}{suffix}"


# ---------------------------------------------------------
# Header & inline year selector (always visible above fold)
# ---------------------------------------------------------
header_col, filter_col = st.columns([3.4, 1], vertical_alignment="bottom")

with header_col:
    st.title("Nifty 100 Analytics")
    st.caption(
        "Financial Intelligence Platform — Market overview, valuation signals & quality leaders"
    )

with filter_col:
    selected_year = st.selectbox(
        "Financial year",
        options=list(range(2024, 2018, -1)),
        index=0,
        key="home_selected_year",
    )

# ---------------------------------------------------------
# Load data
# ---------------------------------------------------------
try:
    data = get_home_data(selected_year)
    sector_data = get_sector_counts()
    top_companies = get_top_quality_companies(selected_year, 5)
except Exception as exc:
    st.error(f"Unable to load dashboard data: {exc}")
    st.stop()

if data.empty:
    st.warning(f"No company data is available for {selected_year}.")
    st.stop()

# ---------------------------------------------------------
# KPI calculations (outlier-aware ROE handling)
# ---------------------------------------------------------
roe_raw = pd.to_numeric(data["return_on_equity_pct"], errors="coerce")
roe = roe_raw.dropna()
roe_outliers_mask = roe_raw.abs() > 200
roe_outliers = data.loc[roe_outliers_mask, ["company_id", "return_on_equity_pct"]].copy()
roe_clean = roe_raw.loc[~roe_outliers_mask].dropna()

median_roe = roe.median() if not roe.empty else float("nan")
trimmed_mean_roe = roe_clean.mean() if not roe_clean.empty else float("nan")
raw_mean_roe = roe.mean() if not roe.empty else float("nan")

pe = numeric_series(data, "pe_ratio")
de = numeric_series(data, "debt_to_equity")
revenue_cagr = numeric_series(data, "revenue_cagr_5yr")

median_pe = pe.median() if not pe.empty else float("nan")
median_de = de.median() if not de.empty else float("nan")
median_revenue_cagr = revenue_cagr.median() if not revenue_cagr.empty else float("nan")

total_companies = int(data["company_id"].nunique())
debt_free_count = int((de <= 0).sum()) if not de.empty else 0
near_debt_free_count = int((de <= 0.01).sum()) if not de.empty else 0

# Build clear outlier tooltip for ROE
if not roe_outliers.empty:
    outlier_tickers = ", ".join(
        f"{row.company_id} ({row.return_on_equity_pct:,.0f}%)"
        for row in roe_outliers.sort_values("return_on_equity_pct", ascending=False).itertuples()
    )
    roe_help = (
        f"Median ROE is shown to avoid distortion from extreme source-scale outliers: "
        f"{outlier_tickers}. Raw mean = {raw_mean_roe:,.2f}%; "
        f"mean excl. |ROE| > 200% = {trimmed_mean_roe:,.2f}%."
    )
else:
    roe_help = f"Median ROE across available companies. Mean ROE = {raw_mean_roe:,.2f}%."

pe_help = "Median P/E ratio from market_cap.xlsx (SIMULATED dataset)."
de_help = "Median Debt-to-Equity ratio across companies with balance-sheet data."
debt_free_help = (
    f"{debt_free_count} companies have strict D/E = 0. "
    f"{near_debt_free_count} companies have near-zero leverage (D/E ≤ 0.01)."
)
cagr_help = "Median 5-year Revenue CAGR across companies with sufficient history."

# ---------------------------------------------------------
# KPI tiles (2 balanced rows of 3 cards)
# ---------------------------------------------------------
st.markdown(f"#### Market Overview — FY {selected_year}")

kpi_values = [
    ("Median ROE", display_number(median_roe, "%"), roe_help),
    ("Median P/E", display_number(median_pe), pe_help),
    ("Median D/E", display_number(median_de), de_help),
    ("Companies Covered", f"{total_companies}", "Active Nifty 100 universe companies loaded in SQLite."),
    ("Median Rev CAGR (5Y)", display_number(median_revenue_cagr, "%"), cagr_help),
    ("Debt-Free (D/E = 0)", f"{debt_free_count}", debt_free_help),
]

first_row = st.columns(3)
for column, (label, value, help_text) in zip(first_row, kpi_values[:3]):
    column.metric(label, value, help=help_text)

second_row = st.columns(3)
for column, (label, value, help_text) in zip(second_row, kpi_values[3:]):
    column.metric(label, value, help=help_text)

if not roe_outliers.empty:
    outlier_summary = ", ".join(
        f"**{row.company_id}** ({row.return_on_equity_pct:,.1f}%)"
        for row in roe_outliers.sort_values("return_on_equity_pct", ascending=False).itertuples()
    )
    st.caption(
        f"Note: Showing **Median ROE** because {len(roe_outliers)} extreme source-scale "
        f"outlier(s) skew the raw mean to {raw_mean_roe:,.2f}%: {outlier_summary} "
        f"(mean excl. outliers: {trimmed_mean_roe:,.2f}%)."
    )

st.divider()

# ---------------------------------------------------------
# Side-by-side: Sector Distribution + Top 5 Quality Leaders
# ---------------------------------------------------------
chart_col, table_col = st.columns([1.05, 1.25], gap="large")

with chart_col:
    st.subheader("Sector Distribution")
    if not sector_data.empty:
        fig = px.pie(
            sector_data,
            names="broad_sector",
            values="company_count",
            hole=0.52,
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        fig.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate="<b>%{label}</b><br>Companies: %{value}<br>Share: %{percent}<extra></extra>",
        )
        fig.update_layout(
            height=380,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=10, t=15, b=10),
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.04,
                xanchor="center",
                x=0.5,
                font=dict(size=11),
            ),
            annotations=[
                dict(
                    text=f"<b>{total_companies}</b><br>Cos",
                    x=0.5,
                    y=0.5,
                    font=dict(size=16),
                    showarrow=False,
                )
            ],
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sector distribution data is unavailable.")

with table_col:
    st.subheader(f"Top 5 Quality Leaders ({selected_year})")
    if top_companies.empty:
        st.info(f"No composite quality scores are available for {selected_year}.")
    else:
        display_columns = [
            "company_id",
            "company_name",
            "broad_sector",
            "composite_quality_score",
            "return_on_equity_pct",
            "debt_to_equity",
        ]
        display_data = top_companies[display_columns].copy()
        display_data["company_name"] = (
            display_data["company_name"]
            .fillna("N/A")
            .astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )
        display_data = display_data.rename(
            columns={
                "company_id": "Ticker",
                "company_name": "Company",
                "broad_sector": "Sector",
                "composite_quality_score": "Quality Score",
                "return_on_equity_pct": "ROE (%)",
                "debt_to_equity": "D/E",
            }
        )
        st.dataframe(
            display_data,
            use_container_width=True,
            hide_index=True,
            height=265,
            column_config={
                "Ticker": st.column_config.TextColumn("Ticker", width="small"),
                "Company": st.column_config.TextColumn("Company", width="medium"),
                "Sector": st.column_config.TextColumn("Sector", width="medium"),
                "Quality Score": st.column_config.ProgressColumn(
                    "Quality Score",
                    min_value=0,
                    max_value=100,
                    format="%.1f",
                ),
                "ROE (%)": st.column_config.NumberColumn("ROE (%)", format="%.1f%%"),
                "D/E": st.column_config.NumberColumn("D/E", format="%.2f"),
            },
        )
        st.caption(
            "Ranked by Sprint 3 composite quality score (Profitability, Cash Quality, "
            "Growth, and Leverage; winsorised P10–P90, 0–100 scale)."
        )

st.divider()

# ---------------------------------------------------------
# Data availability & transparency footer
# ---------------------------------------------------------
available_roe = int(roe.count())
available_pe = int(pe.count())
available_de = int(de.count())
available_cagr = int(revenue_cagr.count())

st.caption(
    f"Data coverage ({selected_year}): "
    f"ROE {available_roe}/{total_companies} | "
    f"P/E {available_pe}/{total_companies} | "
    f"D/E {available_de}/{total_companies} | "
    f"Rev CAGR 5Y {available_cagr}/{total_companies} | "
    f"Near debt-free (D/E ≤ 0.01): {near_debt_free_count}. "
    "Missing values are excluded from statistics. "
    "P/E multiples are sourced from `market_cap.xlsx` (**SIMULATED** dataset)."
)
