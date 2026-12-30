import streamlit as st


st.set_page_config(
    page_title="Nifty 100 Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle global polish: tighter top whitespace, crisp KPI cards, cleaner dividers.
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.75rem;
            padding-bottom: 2rem;
            max-width: 1400px;
        }
        [data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.85rem;
            opacity: 0.82;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.85rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }
        [data-testid="stSidebarNav"] {
            padding-top: 0.5rem;
        }
        hr {
            margin: 1.25rem 0;
            opacity: 0.25;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

pages = {
    "Nifty 100 Analytics": [
        st.Page("pages/01_home.py", title="Home", icon="🏠", default=True),
        st.Page("pages/02_profile.py", title="Company Profile", icon="🏢"),
        st.Page("pages/03_screener.py", title="Stock Screener", icon="🔎"),
        st.Page("pages/04_peers.py", title="Peer Comparison", icon="👥"),
        st.Page("pages/05_trends.py", title="Trend Analysis", icon="📈"),
        st.Page("pages/06_sectors.py", title="Sector Analysis", icon="🧩"),
        st.Page("pages/07_capital.py", title="Capital Allocation", icon="💰"),
        st.Page("pages/08_reports.py", title="Annual Reports", icon="📄"),
    ]
}

navigation = st.navigation(pages, position="sidebar")
navigation.run()
