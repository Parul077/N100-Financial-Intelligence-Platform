
import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard.utils.db import (
    get_home_data,
    get_sector_counts,
    get_top_quality_companies,
)

st.set_page_config(
    page_title="Home | Nifty 100 Analytics",
    page_icon="🏠",
    layout="wide",
)

st.title("Nifty 100 Analytics")
st.caption("Market overview and financial intelligence")

# ---------------------------------------------------------
# Sidebar year selector
# ---------------------------------------------------------
st.sidebar.subheader("Dashboard Filters")

selected_year = st.sidebar.selectbox(
    "Financial year",
    options=list(range(2024, 2018, -1)),
    index=0,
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


def numeric_series(frame: pd.DataFrame, column: str) -> pd.Series:
    if column not in frame.columns:
        return pd.Series(dtype="float64")
    return pd.to_numeric(frame[column], errors="coerce").dropna()


def display_number(value, suffix="", decimals=2):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}{suffix}"


# ---------------------------------------------------------
# KPI calculations
# ---------------------------------------------------------
roe = numeric_series(data, "return_on_equity_pct")
pe = numeric_series(data, "pe_ratio")
de = numeric_series(data, "debt_to_equity")
revenue_cagr = numeric_series(data, "revenue_cagr_5yr")

average_roe = roe.mean() if not roe.empty else float("nan")
median_pe = pe.median() if not pe.empty else float("nan")
median_de = de.median() if not de.empty else float("nan")
median_revenue_cagr = (
    revenue_cagr.median() if not revenue_cagr.empty else float("nan")
)

total_companies = data["company_id"].nunique()

debt_free_count = (
    int((de <= 0).sum()) if not de.empty else 0
)

# ---------------------------------------------------------
# KPI tiles
# ---------------------------------------------------------
st.subheader(f"Market Overview — {selected_year}")

kpi_values = [
    ("Average ROE", display_number(average_roe, "%")),
    ("Median P/E", display_number(median_pe)),
    ("Median D/E", display_number(median_de)),
    ("Companies", f"{total_companies}"),
    ("Revenue CAGR (5Y)", display_number(median_revenue_cagr, "%")),
    ("Debt-Free", f"{debt_free_count}"),
]

first_row = st.columns(3)
second_row = st.columns(3)

for column, (label, value) in zip(first_row, kpi_values[:3]):
    column.metric(label, value)

for column, (label, value) in zip(second_row, kpi_values[3:]):
    column.metric(label, value)

st.divider()



# ---------------------------------------------------------
# Sector Distribution
# ---------------------------------------------------------
st.subheader("Sector Distribution")

sector_counts = get_sector_counts()

if not sector_counts.empty:
    fig = px.pie(
        sector_counts,
        names="broad_sector",
        values="company_count",
        hole=0.45,
        title="Companies by Broad Sector",
    )

    fig.update_layout(
        height=450,
        legend_title_text="Sector",
        margin=dict(l=20, r=20, t=60, b=20),
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )
else:
    st.info("Sector distribution data is unavailable.")

st.divider()

# ---------------------------------------------------------
# Top five quality companies
# ---------------------------------------------------------
st.subheader("Top 5 Companies by Quality Score")

if top_companies.empty:
    st.info(
        f"No composite quality scores are available for {selected_year}."
    )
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
        height=250,
        column_config={
            "Ticker": st.column_config.TextColumn(
                "Ticker",
                width="medium",
            ),
            "Company": st.column_config.TextColumn(
                "Company",
                width="large",
            ),
            "Sector": st.column_config.TextColumn(
                "Sector",
                width="medium",
            ),
            "Quality Score": st.column_config.NumberColumn(
                "Quality Score",
                format="%.2f",
            ),
            "ROE (%)": st.column_config.NumberColumn(
                "ROE (%)",
                format="%.2f",
            ),
            "D/E": st.column_config.NumberColumn(
                "D/E",
                format="%.4f",
            ),
        },
    )

st.divider()

# ---------------------------------------------------------
# Data availability note
# ---------------------------------------------------------
available_roe = int(roe.count())
available_pe = int(pe.count())
available_de = int(de.count())
available_cagr = int(revenue_cagr.count())

st.caption(
    f"Data availability for {selected_year}: "
    f"ROE {available_roe}/{total_companies} | "
    f"P/E {available_pe}/{total_companies} | "
    f"D/E {available_de}/{total_companies} | "
    f"Revenue CAGR {available_cagr}/{total_companies}. "
    "Missing values are excluded from statistical calculations."
)
