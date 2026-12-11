
import sqlite3
from pathlib import Path


# Database file location
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"


def create_connection():
    """Create a connection to the SQLite database."""
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables(connection):
    """Create all 12 tables for the Nifty 100 platform."""

    queries = [

        # 1. Companies master table
        """
        CREATE TABLE IF NOT EXISTS companies (
            id TEXT PRIMARY KEY,
            company_logo TEXT,
            company_name TEXT,
            chart_link TEXT,
            about_company TEXT,
            website TEXT,
            nse_profile TEXT,
            bse_profile TEXT,
            face_value REAL,
            book_value REAL,
            roce_percentage REAL,
            roe_percentage REAL
        );
        """,

        # 2. Analysis
        """
        CREATE TABLE IF NOT EXISTS analysis (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            compounded_sales_growth REAL,
            compounded_profit_growth REAL,
            stock_price_cagr REAL,
            roe REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 3. Balance Sheet
        """
        CREATE TABLE IF NOT EXISTS balancesheet (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            year TEXT,
            equity_capital REAL,
            reserves REAL,
            borrowings REAL,
            other_liabilities REAL,
            total_liabilities REAL,
            fixed_assets REAL,
            cwip REAL,
            investments REAL,
            other_asset REAL,
            total_assets REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 4. Cash Flow
        """
        CREATE TABLE IF NOT EXISTS cashflow (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            year TEXT,
            operating_activity REAL,
            investing_activity REAL,
            financing_activity REAL,
            net_cash_flow REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 5. Documents
        """
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            year TEXT,
            annual_report TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 6. Financial Ratios
        """
        CREATE TABLE IF NOT EXISTS financial_ratios (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            year TEXT,
            net_profit_margin_pct REAL,
            operating_profit_margin_pct REAL,
            return_on_equity_pct REAL,
            debt_to_equity REAL,
            interest_coverage REAL,
            asset_turnover REAL,
            free_cash_flow_cr REAL,
            capex_cr REAL,
            earnings_per_share REAL,
            book_value_per_share REAL,
            dividend_payout_ratio_pct REAL,
            total_debt_cr REAL,
            cash_from_operations_cr REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 7. Market Capitalization
        """
        CREATE TABLE IF NOT EXISTS market_cap (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            year TEXT,
            market_cap_crore REAL,
            enterprise_value_crore REAL,
            pe_ratio REAL,
            pb_ratio REAL,
            ev_ebitda REAL,
            dividend_yield_pct REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 8. Peer Groups
        """
        CREATE TABLE IF NOT EXISTS peer_groups (
            id TEXT PRIMARY KEY,
            peer_group_name TEXT,
            company_id TEXT,
            is_benchmark INTEGER,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 9. Profit and Loss
        """
        CREATE TABLE IF NOT EXISTS profitandloss (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            year TEXT,
            sales REAL,
            expenses REAL,
            operating_profit REAL,
            opm_percentage REAL,
            other_income REAL,
            interest REAL,
            depreciation REAL,
            profit_before_tax REAL,
            tax_percentage REAL,
            net_profit REAL,
            eps REAL,
            dividend_payout REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 10. Pros and Cons
        """
        CREATE TABLE IF NOT EXISTS prosandcons (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            pros TEXT,
            cons TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 11. Sectors
        """
        CREATE TABLE IF NOT EXISTS sectors (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            broad_sector TEXT,
            sub_sector TEXT,
            index_weight_pct REAL,
            market_cap_category TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """,

        # 12. Stock Prices
        """
        CREATE TABLE IF NOT EXISTS stock_prices (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            date TEXT,
            open_price REAL,
            high_price REAL,
            low_price REAL,
            close_price REAL,
            volume INTEGER,
            adjusted_close REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    ]

    for query in queries:
        connection.execute(query)

    connection.commit()


if __name__ == "__main__":
    connection = create_connection()

    create_tables(connection)

    print("All 12 database tables created successfully!")

    connection.close()
