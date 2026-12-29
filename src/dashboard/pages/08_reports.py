
"""Financial reports and downloads dashboard (Day 25)."""

from io import BytesIO

import pandas as pd
import streamlit as st

from src.dashboard.utils.db import (
    get_companies,
    get_annual_reports,
    get_pl,
    get_bs,
    get_cf,
    get_ratios,
)


def clean_export(frame):
    """Return a clean copy suitable for CSV and Excel exports."""
    if frame is None:
        return pd.DataFrame()

    data = frame.copy()
    data = data.loc[:, ~data.columns.astype(str).str.startswith("_")]

    for column in data.select_dtypes(include=["object"]).columns:
        data[column] = (
            data[column]
            .astype("string")
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

    return data


def make_excel_workbook(sheets):
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, frame in sheets.items():
            export = clean_export(frame)
            if export.empty:
                export = pd.DataFrame({"Information": ["No data available"]})

            export.to_excel(
                writer,
                sheet_name=sheet_name[:31],
                index=False,
            )

    output.seek(0)
    return output.getvalue()


def main():
    st.title("Annual Reports & Financial Downloads")
    st.caption(
        "Access available annual reports and export company financial "
        "statements for further analysis."
    )

    try:
        companies = get_companies()
    except Exception as exc:
        st.error(f"Could not load company information: {exc}")
        st.stop()

    companies = companies.drop_duplicates("company_id").copy()

    if companies.empty:
        st.warning("No companies are available.")
        st.stop()

    companies["display"] = companies.apply(
        lambda row: f"{row['company_name']} ({row['company_id']})",
        axis=1,
    )

    selected = st.selectbox("Select company", companies["display"].tolist())
    company = companies.loc[companies["display"] == selected].iloc[0]
    ticker = company["company_id"]

    st.subheader(company["company_name"])
    st.caption(
        f"Ticker: {ticker}  |  Sector: "
        f"{company.get('broad_sector') or 'Not available'}"
    )

    website = company.get("website")
    nse_profile = company.get("nse_profile")
    bse_profile = company.get("bse_profile")

    link_cols = st.columns(3)

    for col, label, url in [
        (link_cols[0], "Company Website", website),
        (link_cols[1], "NSE Profile", nse_profile),
        (link_cols[2], "BSE Profile", bse_profile),
    ]:
        if pd.notna(url) and str(url).strip().startswith(("http://", "https://")):
            col.link_button(label, str(url), use_container_width=True)
        else:
            col.caption(f"{label}: Not available")

    st.divider()
    st.header("Available annual reports")

    try:
        reports = get_annual_reports(ticker)
    except Exception as exc:
        st.error(f"Could not load annual reports: {exc}")
        reports = pd.DataFrame()

    if reports.empty:
        st.info("No annual-report records are available for this company.")
    else:
        reports = reports.copy()
        reports["annual_report"] = reports["annual_report"].astype("string").str.strip()

        def report_link(value):
            if pd.isna(value):
                return False
            return str(value).startswith(("http://", "https://"))

        reports["Link Available"] = reports["annual_report"].map(report_link)

        st.dataframe(
            reports[["year", "Link Available"]],
            use_container_width=True,
            hide_index=True,
        )

        for _, report in reports.iterrows():
            url = report["annual_report"]
            if report_link(url):
                st.link_button(
                    f"Open Annual Report — {report['year']}",
                    str(url),
                )
            elif pd.notna(url) and str(url).strip():
                st.caption(
                    f"{report['year']}: Report reference is stored, "
                    "but it is not a direct HTTP(S) link."
                )

    st.divider()
    st.header("Financial statement exports")

    try:
        pl = get_pl(ticker)
        bs = get_bs(ticker)
        cf = get_cf(ticker)
        ratios = get_ratios(ticker)
    except Exception as exc:
        st.error(f"Could not load financial statements: {exc}")
        st.stop()

    pl_export = clean_export(pl)
    bs_export = clean_export(bs)
    cf_export = clean_export(cf)
    ratios_export = clean_export(ratios)

    summary = pd.DataFrame([
        {
            "Statement": "Profit & Loss",
            "Records": len(pl_export),
            "Available": not pl_export.empty,
        },
        {
            "Statement": "Balance Sheet",
            "Records": len(bs_export),
            "Available": not bs_export.empty,
        },
        {
            "Statement": "Cash Flow",
            "Records": len(cf_export),
            "Available": not cf_export.empty,
        },
        {
            "Statement": "Financial Ratios",
            "Records": len(ratios_export),
            "Available": not ratios_export.empty,
        },
    ])

    st.subheader("Data availability")
    st.dataframe(summary, use_container_width=True, hide_index=True)

    st.subheader("Preview financial statements")

    tab_pl, tab_bs, tab_cf, tab_ratios = st.tabs([
        "Profit & Loss",
        "Balance Sheet",
        "Cash Flow",
        "Financial Ratios",
    ])

    with tab_pl:
        if pl_export.empty:
            st.info("No Profit & Loss records available.")
        else:
            st.dataframe(pl_export, use_container_width=True, hide_index=True)

    with tab_bs:
        if bs_export.empty:
            st.info("No Balance Sheet records available.")
        else:
            st.dataframe(bs_export, use_container_width=True, hide_index=True)

    with tab_cf:
        if cf_export.empty:
            st.info("No Cash Flow records available.")
        else:
            st.dataframe(cf_export, use_container_width=True, hide_index=True)

    with tab_ratios:
        if ratios_export.empty:
            st.info("No financial ratio records available.")
        else:
            st.dataframe(ratios_export, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Download reports")

    sheets = {
        "Profit and Loss": pl_export,
        "Balance Sheet": bs_export,
        "Cash Flow": cf_export,
        "Financial Ratios": ratios_export,
        "Annual Reports": clean_export(reports),
    }

    try:
        workbook = make_excel_workbook(sheets)

        st.download_button(
            "Download complete company report (Excel)",
            data=workbook,
            file_name=f"{ticker.lower()}_financial_report.xlsx",
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            use_container_width=True,
        )
    except Exception as exc:
        st.error(f"Could not generate the Excel workbook: {exc}")

    csv_cols = st.columns(4)

    for col, label, frame, filename in [
        (csv_cols[0], "Profit & Loss CSV", pl_export, "profit_and_loss"),
        (csv_cols[1], "Balance Sheet CSV", bs_export, "balance_sheet"),
        (csv_cols[2], "Cash Flow CSV", cf_export, "cash_flow"),
        (csv_cols[3], "Ratios CSV", ratios_export, "financial_ratios"),
    ]:
        col.download_button(
            label,
            data=frame.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"{ticker.lower()}_{filename}.csv",
            mime="text/csv",
            disabled=frame.empty,
            use_container_width=True,
        )

    st.caption(
        "Exports contain the records currently stored in the project database. "
        "Missing records are not fabricated or filled with estimated values."
    )


main()
