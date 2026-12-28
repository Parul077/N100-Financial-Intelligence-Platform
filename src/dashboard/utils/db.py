from pathlib import Path
import sqlite3

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"


def _read_query(query: str, params: tuple = ()) -> pd.DataFrame:
    """Execute a read-only query against the project database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    with sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True) as con:
        return pd.read_sql_query(query, con, params=params)


@st.cache_data(ttl=600)
def get_companies() -> pd.DataFrame:
    query = """
        SELECT
            c.id AS company_id,
            c.company_name,
            c.company_logo,
            c.about_company,
            c.website,
            c.nse_profile,
            c.bse_profile,
            c.face_value,
            c.book_value,
            c.roce_percentage,
            c.roe_percentage,
            s.broad_sector,
            s.sub_sector,
            s.index_weight_pct,
            s.market_cap_category
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.id
        ORDER BY c.company_name
    """
    return _read_query(query)


@st.cache_data(ttl=600)
def get_ratios(ticker: str, year: str | None = None) -> pd.DataFrame:
    query = """
        SELECT *
        FROM financial_ratios
        WHERE company_id = ?
    """
    params = [ticker]

    if year is not None:
        query += " AND year = ?"
        params.append(year)

    query += """
        ORDER BY CAST(substr(year, -4) AS INTEGER),
                 CASE
                     WHEN year LIKE 'Mar %' THEN 3
                     WHEN year LIKE 'Jun %' THEN 6
                     WHEN year LIKE 'Sep %' THEN 9
                     WHEN year LIKE 'Dec %' THEN 12
                     ELSE 0
                 END
    """
    return _read_query(query, tuple(params))


@st.cache_data(ttl=600)
def get_pl(ticker: str) -> pd.DataFrame:
    query = """
        SELECT *
        FROM profitandloss
        WHERE company_id = ?
        ORDER BY CAST(substr(year, -4) AS INTEGER)
    """
    return _read_query(query, (ticker,))


@st.cache_data(ttl=600)
def get_bs(ticker: str) -> pd.DataFrame:
    query = """
        SELECT *
        FROM balancesheet
        WHERE company_id = ?
        ORDER BY CAST(substr(year, -4) AS INTEGER)
    """
    return _read_query(query, (ticker,))


@st.cache_data(ttl=600)
def get_cf(ticker: str) -> pd.DataFrame:
    query = """
        SELECT *
        FROM cashflow
        WHERE company_id = ?
        ORDER BY CAST(substr(year, -4) AS INTEGER)
    """
    return _read_query(query, (ticker,))


@st.cache_data(ttl=600)
def get_sectors() -> pd.DataFrame:
    query = """
        SELECT
            s.company_id,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            s.index_weight_pct,
            s.market_cap_category
        FROM sectors s
        LEFT JOIN companies c ON c.id = s.company_id
        ORDER BY s.broad_sector, c.company_name
    """
    return _read_query(query)


@st.cache_data(ttl=600)
def get_peers(group_name: str) -> pd.DataFrame:
    query = """
        SELECT
            pg.company_id,
            c.company_name,
            pg.peer_group_name,
            pg.is_benchmark,
            s.broad_sector,
            s.sub_sector,
            pp.metric,
            pp.value,
            pp.percentile_rank,
            pp.year
        FROM peer_groups pg
        LEFT JOIN companies c ON c.id = pg.company_id
        LEFT JOIN sectors s ON s.company_id = pg.company_id
        LEFT JOIN peer_percentiles pp
            ON pp.company_id = pg.company_id
            AND pp.peer_group_name = pg.peer_group_name
        WHERE pg.peer_group_name = ?
        ORDER BY pg.is_benchmark DESC, c.company_name, pp.metric
    """
    return _read_query(query, (group_name,))


@st.cache_data(ttl=600)
def get_valuation(ticker: str) -> pd.DataFrame:
    query = """
        SELECT
            c.id AS company_id,
            c.company_name,
            s.broad_sector AS sector,
            mc.year,
            mc.pe_ratio,
            mc.pb_ratio,
            mc.ev_ebitda,
            mc.market_cap_crore,
            mc.enterprise_value_crore,
            mc.dividend_yield_pct,
            fr.free_cash_flow_cr
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.id
        LEFT JOIN market_cap mc ON mc.company_id = c.id
        LEFT JOIN financial_ratios fr
            ON fr.company_id = c.id
            AND fr.year = mc.year
        WHERE c.id = ?
        ORDER BY CAST(substr(mc.year, -4) AS INTEGER) DESC
        LIMIT 1
    """
    return _read_query(query, (ticker,))


@st.cache_data(ttl=600)
def get_pros_cons(ticker: str) -> pd.DataFrame:
    query = """
        SELECT pros, cons
        FROM prosandcons
        WHERE company_id = ?
    """
    return _read_query(query, (ticker,))


@st.cache_data(ttl=600)
def get_annual_reports(ticker: str) -> pd.DataFrame:
    query = """
        SELECT year, annual_report
        FROM documents
        WHERE company_id = ?
        ORDER BY CAST(year AS INTEGER) DESC
    """
    return _read_query(query, (ticker,))


@st.cache_data(ttl=600)
def get_peer_group_names() -> list[str]:
    query = """
        SELECT DISTINCT peer_group_name
        FROM peer_groups
        ORDER BY peer_group_name
    """
    result = _read_query(query)
    return result["peer_group_name"].dropna().tolist()


@st.cache_data(ttl=600)
def get_available_years() -> list[str]:
    query = """
        SELECT DISTINCT year
        FROM financial_ratios
        WHERE year IS NOT NULL
        ORDER BY CAST(substr(year, -4) AS INTEGER) DESC
    """
    result = _read_query(query)
    return result["year"].dropna().tolist()
