
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from plotly.subplots import make_subplots

from src.dashboard.utils.db import (
    get_companies,
    get_ratios,
    get_pl,
    get_bs,
    get_pros_cons,
)


st.set_page_config(
    page_title="Company Profile | Nifty 100 Analytics",
    page_icon="🏢",
    layout="wide",
)

st.title("Company Profile")
st.caption("Explore company fundamentals and historical financial performance")


# ---------------------------------------------------------
# Load company list
# ---------------------------------------------------------
try:
    companies = get_companies()
except Exception as exc:
    st.error(f"Unable to load company information: {exc}")
    st.stop()

if companies.empty:
    st.warning("No company records are available.")
    st.stop()

companies = companies.drop_duplicates(
    subset=["company_id"]
).copy()

companies["company_name"] = (
    companies["company_name"].fillna("Unknown Company")
)

companies["company_id"] = companies["company_id"].astype(str)


def company_label(ticker):
    match = companies.loc[companies["company_id"] == ticker]

    if match.empty:
        return ticker

    name = match.iloc[0]["company_name"]
    return f"{name} ({ticker})"


# ---------------------------------------------------------
# Searchable company selector
# ---------------------------------------------------------
st.subheader("Search for a company")

selected_ticker = st.selectbox(
    "Search by company name or NSE ticker",
    options=companies["company_id"].tolist(),
    format_func=company_label,
    index=None,
    placeholder="Start typing a company name or ticker...",
)

if selected_ticker is None:
    st.info("Select a company to view its financial profile.")
    st.stop()

company_match = companies.loc[
    companies["company_id"] == selected_ticker
]

if company_match.empty:
    st.warning("Ticker not found — please try another.")
    st.stop()

company = company_match.iloc[0]


# ---------------------------------------------------------
# Load company financial records
# ---------------------------------------------------------
try:
    ratios = get_ratios(selected_ticker)
    pl = get_pl(selected_ticker)
    bs = get_bs(selected_ticker)
    pros_cons = get_pros_cons(selected_ticker)
except Exception as exc:
    st.error(f"Unable to load profile data: {exc}")
    st.stop()


def to_numeric(frame, column):
    if column not in frame.columns:
        return pd.Series(index=frame.index, dtype="float64")

    return pd.to_numeric(frame[column], errors="coerce")


def annual_records(frame):
    """Prefer March annual records; use available records if none exist."""

    if frame.empty or "year" not in frame.columns:
        return frame.copy()

    result = frame.copy()
    result["year"] = result["year"].astype(str)

    annual = result[result["year"].str.startswith("Mar ")].copy()

    if annual.empty:
        annual = result.copy()

    annual["_year_number"] = pd.to_numeric(
        annual["year"].str[-4:],
        errors="coerce",
    )

    annual = annual.dropna(subset=["_year_number"])
    annual = annual.sort_values("_year_number")

    annual = annual.drop_duplicates(
        subset=["_year_number"],
        keep="last",
    )

    return annual.tail(10).copy()


def format_metric(value, suffix="", decimals=2):
    if pd.isna(value):
        return "N/A"

    return f"{value:,.{decimals}f}{suffix}"


# ---------------------------------------------------------
# Company information card
# ---------------------------------------------------------
st.divider()

st.header(company["company_name"])

sector = company.get("broad_sector")
sub_sector = company.get("sub_sector")

st.write(
    f"**Ticker:** {selected_ticker}  |  "
    f"**Sector:** {sector if pd.notna(sector) else 'N/A'}  |  "
    f"**Sub-sector:** {sub_sector if pd.notna(sub_sector) else 'N/A'}"
)

about = company.get("about_company")

if pd.notna(about) and str(about).strip():
    st.write(about)
else:
    st.caption("Company description is not available.")

link_columns = st.columns(2)

nse_profile = company.get("nse_profile")
website = company.get("website")

if pd.notna(nse_profile) and str(nse_profile).strip():
    link_columns[0].link_button(
        "NSE Company Profile",
        nse_profile,
    )

if pd.notna(website) and str(website).strip():
    link_columns[1].link_button(
        "Company Website",
        website,
    )


# ---------------------------------------------------------
# Latest available KPI values
# ---------------------------------------------------------
annual_ratio_records = annual_records(ratios)

latest_ratio = (
    annual_ratio_records.iloc[-1]
    if not annual_ratio_records.empty
    else pd.Series(dtype="object")
)

annual_pl_records = annual_records(pl)

latest_pl = (
    annual_pl_records.iloc[-1]
    if not annual_pl_records.empty
    else pd.Series(dtype="object")
)

roe = latest_ratio.get("return_on_equity_pct", np.nan)
npm = latest_ratio.get("net_profit_margin_pct", np.nan)
de = latest_ratio.get("debt_to_equity", np.nan)
revenue_cagr = latest_ratio.get("revenue_cagr_5yr", np.nan)
fcf = latest_ratio.get("free_cash_flow_cr", np.nan)
roce = company.get("roce_percentage", np.nan)


# ---------------------------------------------------------
# Financial Highlights - Two rows of three KPIs
# ---------------------------------------------------------
st.subheader("Financial Highlights")

kpi_values = [
    ("ROE", format_metric(roe, "%")),
    ("ROCE", format_metric(roce, "%")),
    ("Net Profit Margin", format_metric(npm, "%")),
    ("Debt / Equity", format_metric(de)),
    ("Revenue CAGR (5yr)", format_metric(revenue_cagr, "%")),
    ("Free Cash Flow", format_metric(fcf, " Cr")),
]

# First row: 3 KPI cards
first_row = st.columns(3)

for column, (label, value) in zip(first_row, kpi_values[:3]):
    column.metric(label, value)

# Second row: 3 KPI cards
second_row = st.columns(3)

for column, (label, value) in zip(second_row, kpi_values[3:]):
    column.metric(label, value)


# ---------------------------------------------------------
# Historical annual data
# ---------------------------------------------------------
st.divider()
st.subheader("Revenue and Net Profit — Historical Performance")

annual_pl = annual_records(pl)

if annual_pl.empty:
    st.info("Historical profit-and-loss data is not available.")

else:
    annual_pl["sales"] = to_numeric(annual_pl, "sales")
    annual_pl["net_profit"] = to_numeric(annual_pl, "net_profit")

    if annual_pl["sales"].notna().sum() == 0 and annual_pl["net_profit"].notna().sum() == 0:
        st.info("Revenue and net profit values are not available for this company.")
    else:
        fig = go.Figure()

        fig.add_trace(
            go.Bar(
                x=annual_pl["year"],
                y=annual_pl["sales"],
                name="Revenue",
            )
        )

        fig.add_trace(
            go.Bar(
                x=annual_pl["year"],
                y=annual_pl["net_profit"],
                name="Net Profit",
            )
        )

        fig.update_layout(
            title="Annual Revenue vs Net Profit",
            xaxis_title="Financial Year",
            yaxis_title="Amount (₹ Crore)",
            barmode="group",
            height=430,
            legend_title="Metric",
            margin=dict(l=20, r=20, t=60, b=20),
        )

        st.plotly_chart(fig, use_container_width=True)

    if len(annual_pl) < 10:
        st.caption(
            f"Showing {len(annual_pl)} available annual records. "
            "Fewer than 10 years of data are available for this company."
        )


# ---------------------------------------------------------
# Historical ROE and calculated ROCE
# ---------------------------------------------------------
st.divider()
st.subheader("ROE and ROCE — Historical Trends")

annual_ratios = annual_records(ratios)
annual_bs = annual_records(bs)
annual_profit = annual_records(pl)

if annual_ratios.empty:
    st.info("Historical ROE data is not available.")

else:
    trend = annual_ratios[["year"]].copy()

    trend["ROE (%)"] = to_numeric(
        annual_ratios,
        "return_on_equity_pct",
    ).values

    if not annual_bs.empty and not annual_profit.empty:

        balance = annual_bs.copy()
        profit = annual_profit.copy()

        for column in [
            "equity_capital",
            "reserves",
            "borrowings",
        ]:
            balance[column] = to_numeric(balance, column)

        for column in [
            "profit_before_tax",
            "interest",
        ]:
            profit[column] = to_numeric(profit, column)

        balance = balance[
            [
                "year",
                "equity_capital",
                "reserves",
                "borrowings",
            ]
        ]

        profit = profit[
            ["year", "profit_before_tax", "interest"]
        ]

        historical = balance.merge(
            profit,
            on="year",
            how="inner",
        )

        historical["capital_employed"] = (
            historical["equity_capital"]
            + historical["reserves"]
            + historical["borrowings"]
        )

        historical["EBIT"] = (
            historical["profit_before_tax"]
            + historical["interest"]
        )

        historical["ROCE (%)"] = np.where(
            historical["capital_employed"] > 0,
            historical["EBIT"]
            / historical["capital_employed"]
            * 100,
            np.nan,
        )

        trend = trend.merge(
            historical[["year", "ROCE (%)"]],
            on="year",
            how="left",
        )

    else:
        trend["ROCE (%)"] = np.nan

    fig = make_subplots(
        specs=[[{"secondary_y": True}]]
    )

    fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["ROE (%)"],
            name="ROE",
            mode="lines+markers",
        ),
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["ROCE (%)"],
            name="ROCE",
            mode="lines+markers",
        ),
        secondary_y=True,
    )

    fig.update_layout(
        title="Return on Equity and Return on Capital Employed",
        height=430,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=60, b=20),
    )

    fig.update_xaxes(title_text="Financial Year")

    fig.update_yaxes(
        title_text="ROE (%)",
        secondary_y=False,
    )

    fig.update_yaxes(
        title_text="ROCE (%)",
        secondary_y=True,
    )

    st.plotly_chart(fig, use_container_width=True)

    if trend["ROCE (%)"].notna().sum() == 0:
        st.caption(
            "Historical ROCE could not be calculated because "
            "matching balance-sheet and profit-and-loss records "
            "were unavailable."
        )
    elif len(trend) < 10:
        st.caption(
            f"Showing {len(trend)} available annual ratio records. "
            "Fewer than 10 years of data are available for this company."
        )


# ---------------------------------------------------------
# Pros and cons
# ---------------------------------------------------------
st.divider()
st.subheader("Company Pros and Cons")

if pros_cons.empty:
    st.info("Pros and cons information is not available.")

else:
    record = pros_cons.iloc[0]

    pros_text = record.get("pros")
    cons_text = record.get("cons")

    pros_column, cons_column = st.columns(2)

    with pros_column:
        st.markdown("#### Strengths")

        if pd.notna(pros_text) and str(pros_text).strip():
            for item in str(pros_text).replace(";", "\n").splitlines():
                item = item.strip(" -•\t")

                if item:
                    st.success(f"✓ {item}")

        else:
            st.caption("No strengths information available.")

    with cons_column:
        st.markdown("#### Risks")

        if pd.notna(cons_text) and str(cons_text).strip():
            for item in str(cons_text).replace(";", "\n").splitlines():
                item = item.strip(" -•\t")

                if item:
                    st.error(f"✕ {item}")

        else:
            st.caption("No risks information available.")
