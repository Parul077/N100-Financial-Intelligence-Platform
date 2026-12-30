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


def _clean_company_names(df: pd.DataFrame) -> pd.DataFrame:
    """Collapse embedded newlines and extra whitespace in company_name."""
    if not df.empty and "company_name" in df.columns:
        df = df.copy()
        df["company_name"] = (
            df["company_name"]
            .fillna("Unknown Company")
            .astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )
    return df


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
    return _clean_company_names(_read_query(query))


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
    return _clean_company_names(_read_query(query))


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
    return _clean_company_names(_read_query(query, (group_name,)))


@st.cache_data(ttl=600)
def get_valuation(ticker: str) -> pd.DataFrame:
    """Load latest valuation row joined cleanly on 4-digit year with FCF yield."""
    query = """
        WITH latest_mc AS (
            SELECT *
            FROM market_cap
            WHERE company_id = ?
            ORDER BY CAST(substr(year, -4) AS INTEGER) DESC
            LIMIT 1
        ),
        matched_fcf AS (
            SELECT
                fr.company_id,
                CAST(substr(fr.year, -4) AS INTEGER) AS yr,
                CASE
                    WHEN COUNT(DISTINCT fr.free_cash_flow_cr) = 1
                        THEN MIN(fr.free_cash_flow_cr)
                    ELSE NULL
                END AS free_cash_flow_cr
            FROM financial_ratios fr
            WHERE fr.company_id = ?
              AND fr.free_cash_flow_cr IS NOT NULL
              AND (
                  fr.year LIKE 'Mar %'
                  OR NOT EXISTS (
                      SELECT 1
                      FROM financial_ratios fr2
                      WHERE fr2.company_id = fr.company_id
                        AND CAST(substr(fr2.year, -4) AS INTEGER) = CAST(substr(fr.year, -4) AS INTEGER)
                        AND fr2.year LIKE 'Mar %'
                        AND fr2.free_cash_flow_cr IS NOT NULL
                  )
              )
            GROUP BY fr.company_id, CAST(substr(fr.year, -4) AS INTEGER)
        )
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
            mf.free_cash_flow_cr,
            CASE
                WHEN mc.market_cap_crore > 0 AND mf.free_cash_flow_cr IS NOT NULL
                    THEN ROUND((mf.free_cash_flow_cr / mc.market_cap_crore) * 100.0, 4)
                ELSE NULL
            END AS fcf_yield_pct
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.id
        LEFT JOIN latest_mc mc ON mc.company_id = c.id
        LEFT JOIN matched_fcf mf
            ON mf.company_id = c.id
            AND mf.yr = CAST(substr(mc.year, -4) AS INTEGER)
        WHERE c.id = ?
    """
    return _clean_company_names(_read_query(query, (ticker, ticker, ticker)))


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



@st.cache_data(ttl=600)
def get_home_data(year: int) -> pd.DataFrame:
    """
    Load one annual financial record per company for the Home dashboard.
    March records are preferred when duplicate reporting periods exist.
    """
    query = """
        WITH ranked_ratios AS (
            SELECT
                fr.*,
                ROW_NUMBER() OVER (
                    PARTITION BY fr.company_id
                    ORDER BY
                        CASE WHEN fr.year LIKE 'Mar %' THEN 0 ELSE 1 END,
                        fr.id DESC
                ) AS rn
            FROM financial_ratios fr
            WHERE CAST(substr(fr.year, -4) AS INTEGER) = ?
        ),
        ranked_market AS (
            SELECT
                mc.*,
                ROW_NUMBER() OVER (
                    PARTITION BY mc.company_id
                    ORDER BY
                        CASE WHEN mc.year LIKE 'Mar %' THEN 0 ELSE 1 END,
                        mc.id DESC
                ) AS rn
            FROM market_cap mc
            WHERE CAST(substr(mc.year, -4) AS INTEGER) = ?
        )
        SELECT
            c.id AS company_id,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            r.year,
            r.return_on_equity_pct,
            r.net_profit_margin_pct,
            r.debt_to_equity,
            r.revenue_cagr_5yr,
            r.composite_quality_score,
            m.pe_ratio,
            m.pb_ratio,
            m.dividend_yield_pct
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.id
        LEFT JOIN ranked_ratios r
            ON r.company_id = c.id AND r.rn = 1
        LEFT JOIN ranked_market m
            ON m.company_id = c.id AND m.rn = 1
        ORDER BY c.company_name
    """
    return _clean_company_names(_read_query(query, (year, year)))


@st.cache_data(ttl=600)
def get_sector_counts() -> pd.DataFrame:
    query = """
        SELECT
            broad_sector,
            COUNT(DISTINCT company_id) AS company_count
        FROM sectors
        WHERE broad_sector IS NOT NULL
        GROUP BY broad_sector
        ORDER BY company_count DESC, broad_sector
    """
    return _read_query(query)




@st.cache_data(ttl=600)
def get_top_quality_companies(year: int, limit: int = 5) -> pd.DataFrame:
    """
    Calculate composite scores through the existing screener engine
    and return the top companies for the selected year.
    """
    from src.screener.engine import load_screener_data

    # Use the existing scoring pipeline; do not read stored scores.
    scored_data = load_screener_data(
        db_path=DB_PATH,
        as_of_year=year,
    )

    if scored_data.empty:
        return pd.DataFrame()

    # Keep only companies with a calculated composite score.
    scored_data["composite_quality_score"] = pd.to_numeric(
        scored_data["composite_quality_score"],
        errors="coerce",
    )

    scored_data = scored_data.dropna(
        subset=["composite_quality_score"]
    )

    if scored_data.empty:
        return pd.DataFrame()

    # Return the fields required by the Home screen.
    columns = [
        "company_id",
        "company_name",
        "broad_sector",
        "composite_quality_score",
        "return_on_equity_pct",
        "debt_to_equity",
    ]

    available_columns = [
        column for column in columns
        if column in scored_data.columns
    ]

    return (
        scored_data[available_columns]
        .sort_values(
            "composite_quality_score",
            ascending=False,
        )
        .head(limit)
        .reset_index(drop=True)
    )
