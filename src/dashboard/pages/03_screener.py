"""Interactive financial screener dashboard (Day 24)."""

import pandas as pd
import streamlit as st

from src.dashboard.utils.db import DB_PATH, get_available_years
from src.screener.engine import run_screener
from src.screener.presets import run_preset


st.set_page_config(page_title="Stock Screener", page_icon="🔎", layout="wide")
st.title("Stock Screener")
st.caption(
    "Screen the Nifty 100 universe using financial quality, growth, leverage and valuation metrics. "
    "Note: P/E, P/B, and Dividend Yield come from market_cap.xlsx (SIMULATED dataset)."
)

PRESET_BUTTONS = [
    ("Quality", "Quality Compounder"),
    ("Value", "Value Pick"),
    ("Growth", "Growth Accelerator"),
    ("Dividend", "Dividend Champion"),
    ("Debt-Free", "Low-Debt Blue Chip"),
    ("Turnaround", "Turnaround Watch"),
]

DISPLAY_COLUMNS = {
    "company_id": "Ticker",
    "company_name": "Company",
    "broad_sector": "Sector",
    "composite_quality_score": "Quality Score",
    "return_on_equity_pct": "ROE (%)",
    "debt_to_equity": "Debt / Equity",
    "free_cash_flow_cr": "Free Cash Flow (₹ Cr)",
    "revenue_cagr_5yr": "Revenue CAGR 5Y (%)",
    "pat_cagr_5yr": "PAT CAGR 5Y (%)",
    "operating_profit_margin_pct": "OPM (%)",
    "pe_ratio": "P/E",
    "pb_ratio": "P/B",
    "dividend_yield_pct": "Dividend Yield (%)",
    "interest_coverage": "Interest Coverage",
}


def _year_number(value):
    """Convert reporting labels such as 'Mar 2024' to 2024."""
    text = str(value).strip()
    try:
        return int(text[-4:])
    except (TypeError, ValueError):
        return None


def _format_results(frame):
    """Return a readable, stable set of columns available in the data."""
    columns = [column for column in DISPLAY_COLUMNS if column in frame.columns]
    result = frame.loc[:, columns].copy()
    result = result.rename(columns=DISPLAY_COLUMNS)
    numeric = result.select_dtypes(include="number").columns
    result[numeric] = result[numeric].round(2)
    return result


def _render_filters():
    """Render optional thresholds; disabled filters do not constrain results."""
    st.subheader("Custom filters")
    st.caption("Enable a metric to apply its threshold. Disabled metrics are ignored.")

    settings = [
        ("ROE minimum (%)", "roe_min", 0.0, 100.0, 1.0, 0.0),
        ("Debt / Equity maximum", "debt_to_equity_max", 0.0, 10.0, 0.1, 10.0),
        ("Free Cash Flow minimum (₹ Cr)", "fcf_min", -50000.0, 50000.0, 100.0, -50000.0),
        ("Revenue CAGR 5Y minimum (%)", "revenue_cagr_5yr_min", -100.0, 200.0, 1.0, -100.0),
        ("PAT CAGR 5Y minimum (%)", "pat_cagr_5yr_min", -100.0, 300.0, 1.0, -100.0),
        ("OPM minimum (%)", "opm_min", -100.0, 100.0, 1.0, -100.0),
        ("P/E maximum", "pe_max", 0.0, 300.0, 1.0, 300.0),
        ("P/B maximum", "pb_max", 0.0, 50.0, 0.5, 50.0),
        ("Dividend yield minimum (%)", "dividend_yield_min", 0.0, 20.0, 0.1, 0.0),
        ("Interest coverage minimum", "icr_min", 0.0, 100.0, 1.0, 0.0),
    ]

    active_filters = {}
    columns = st.columns(2)
    for index, (label, key, minimum, maximum, step, default) in enumerate(settings):
        with columns[index % 2]:
            enabled = st.checkbox(
                f"Apply {label}",
                value=False,
                key=f"enable_{key}",
            )
            value = st.slider(
                label,
                min_value=minimum,
                max_value=maximum,
                value=default,
                step=step,
                key=f"value_{key}",
                disabled=not enabled,
            )
            if enabled:
                active_filters[key] = float(value)

    return active_filters


def main():
    try:
        available_years = get_available_years()
    except Exception as exc:
        st.error(f"Could not load reporting years: {exc}")
        st.stop()

    if not available_years:
        st.warning("No reporting periods are available in the database.")
        st.stop()

    selected_year_label = st.selectbox(
        "Reporting period",
        available_years,
        index=0,
        help="The custom screener uses the selected annual reporting year.",
    )
    selected_year = _year_number(selected_year_label)

    st.subheader("Quick screens")
    st.caption("These buttons run the six existing Sprint 3 preset definitions.")
    button_columns = st.columns(6)
    selected_preset = None

    for index, (button_label, preset_name) in enumerate(PRESET_BUTTONS):
        with button_columns[index]:
            if st.button(button_label, key=f"preset_{button_label}", use_container_width=True):
                selected_preset = preset_name

    if selected_preset:
        try:
            with st.spinner(f"Running {selected_preset}..."):
                st.session_state["day24_preset_name"] = selected_preset
                st.session_state["day24_preset_results"] = run_preset(
                    selected_preset,
                    db_path=DB_PATH,
                )
                st.session_state.pop("day24_custom_results", None)
        except Exception as exc:
            st.error(f"Preset '{selected_preset}' could not be run: {exc}")

    if st.session_state.get("day24_preset_results") is not None:
        preset_name = st.session_state.get("day24_preset_name", "Preset")
        preset_results = st.session_state["day24_preset_results"]
        st.success(f"{preset_name}: {len(preset_results)} companies matched.")
        st.caption(
            "Preset results use the existing preset engine's latest available snapshot; "
            "the reporting-period selector applies to custom filters."
        )
        display = _format_results(preset_results)
        st.dataframe(display, use_container_width=True, hide_index=True)
        st.download_button(
            "Download preset results (CSV)",
            data=display.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"{preset_name.lower().replace(' ', '_')}_screener.csv",
            mime="text/csv",
            use_container_width=False,
        )
        if st.button("Clear preset and use custom filters", key="clear_day24_preset"):
            st.session_state.pop("day24_preset_results", None)
            st.session_state.pop("day24_preset_name", None)
            st.rerun()

    st.divider()
    active_filters = _render_filters()

    if st.button("Run custom screener", type="primary", use_container_width=True):
        try:
            with st.spinner("Applying filters to the Nifty 100 universe..."):
                results = run_screener(
                    filters=active_filters,
                    db_path=DB_PATH,
                    as_of_year=selected_year,
                )
                st.session_state["day24_custom_results"] = results
                st.session_state.pop("day24_preset_results", None)
                st.session_state.pop("day24_preset_name", None)
        except Exception as exc:
            st.error(f"The screener could not be completed: {exc}")

    if "day24_custom_results" in st.session_state:
        results = st.session_state["day24_custom_results"]
        st.subheader("Screener results")
        st.metric("Companies matching all active filters", len(results))
        if results.empty:
            st.info("No companies matched the selected filters. Try relaxing one or more thresholds.")
        else:
            display = _format_results(results)
            st.dataframe(display, use_container_width=True, hide_index=True)
            st.download_button(
                "Download filtered results (CSV)",
                data=display.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"nifty100_screener_{selected_year or 'latest'}.csv",
                mime="text/csv",
            )


main()
