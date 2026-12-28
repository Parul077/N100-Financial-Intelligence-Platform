import streamlit as st


st.set_page_config(
    page_title="Nifty 100 Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.title("Nifty 100 Analytics")
st.sidebar.caption("Financial Intelligence Platform")
st.sidebar.divider()

pages = [
    st.Page("pages/01_home.py", title="Home", icon="🏠", default=True),
    st.Page("pages/02_profile.py", title="Company Profile", icon="🏢"),
    st.Page("pages/03_screener.py", title="Stock Screener", icon="🔎"),
    st.Page("pages/04_peers.py", title="Peer Comparison", icon="👥"),
    st.Page("pages/05_trends.py", title="Trend Analysis", icon="📈"),
    st.Page("pages/06_sectors.py", title="Sector Analysis", icon="🧩"),
    st.Page("pages/07_capital.py", title="Capital Allocation", icon="💰"),
    st.Page("pages/08_reports.py", title="Annual Reports", icon="📄"),
]

navigation = st.navigation(pages, position="sidebar")
navigation.run()
