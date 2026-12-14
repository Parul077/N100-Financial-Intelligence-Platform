-- Nifty 100 Financial Intelligence Platform
-- Schema extracted from the validated SQLite database.
-- This file documents the existing database structure.

PRAGMA foreign_keys = ON;

-- TABLE: analysis
CREATE TABLE analysis (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            compounded_sales_growth REAL,
            compounded_profit_growth REAL,
            stock_price_cagr REAL,
            roe REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

-- TABLE: balancesheet
CREATE TABLE balancesheet (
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

-- TABLE: cashflow
CREATE TABLE cashflow (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            year TEXT,
            operating_activity REAL,
            investing_activity REAL,
            financing_activity REAL,
            net_cash_flow REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

-- TABLE: companies
CREATE TABLE companies (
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

-- TABLE: documents
CREATE TABLE documents (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            year TEXT,
            annual_report TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

-- TABLE: financial_ratios
CREATE TABLE financial_ratios (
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

-- TABLE: market_cap
CREATE TABLE market_cap (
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

-- TABLE: peer_groups
CREATE TABLE peer_groups (
            id TEXT PRIMARY KEY,
            peer_group_name TEXT,
            company_id TEXT,
            is_benchmark INTEGER,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

-- TABLE: profitandloss
CREATE TABLE profitandloss (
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

-- TABLE: prosandcons
CREATE TABLE prosandcons (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            pros TEXT,
            cons TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

-- TABLE: sectors
CREATE TABLE sectors (
            id TEXT PRIMARY KEY,
            company_id TEXT,
            broad_sector TEXT,
            sub_sector TEXT,
            index_weight_pct REAL,
            market_cap_category TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

-- TABLE: stg_analysis
CREATE TABLE "stg_analysis" (
"id" INTEGER,
  "company_id" TEXT,
  "compounded_sales_growth" TEXT,
  "compounded_profit_growth" TEXT,
  "stock_price_cagr" TEXT,
  "roe" TEXT
);

-- TABLE: stg_balancesheet
CREATE TABLE "stg_balancesheet" (
"id" INTEGER,
  "company_id" TEXT,
  "year" TEXT,
  "equity_capital" REAL,
  "reserves" INTEGER,
  "borrowings" INTEGER,
  "other_liabilities" INTEGER,
  "total_liabilities" INTEGER,
  "fixed_assets" INTEGER,
  "cwip" INTEGER,
  "investments" INTEGER,
  "other_asset" INTEGER,
  "total_assets" INTEGER
);

-- TABLE: stg_cashflow
CREATE TABLE "stg_cashflow" (
"id" INTEGER,
  "company_id" TEXT,
  "year" TEXT,
  "operating_activity" REAL,
  "investing_activity" REAL,
  "financing_activity" REAL,
  "net_cash_flow" REAL
);

-- TABLE: stg_companies
CREATE TABLE "stg_companies" (
"id" TEXT,
  "company_logo" TEXT,
  "company_name" TEXT,
  "chart_link" TEXT,
  "about_company" TEXT,
  "website" TEXT,
  "nse_profile" TEXT,
  "bse_profile" TEXT,
  "face_value" REAL,
  "book_value" REAL,
  "roce_percentage" REAL,
  "roe_percentage" REAL
);

-- TABLE: stg_documents
CREATE TABLE "stg_documents" (
"id" INTEGER,
  "company_id" TEXT,
  "year" INTEGER,
  "annual_report" TEXT
);

-- TABLE: stg_financial_ratios
CREATE TABLE "stg_financial_ratios" (
"id" INTEGER,
  "company_id" TEXT,
  "year" TEXT,
  "net_profit_margin_pct" REAL,
  "operating_profit_margin_pct" REAL,
  "return_on_equity_pct" REAL,
  "debt_to_equity" REAL,
  "interest_coverage" REAL,
  "asset_turnover" REAL,
  "free_cash_flow_cr" REAL,
  "capex_cr" REAL,
  "earnings_per_share" REAL,
  "book_value_per_share" REAL,
  "dividend_payout_ratio_pct" REAL,
  "total_debt_cr" INTEGER,
  "cash_from_operations_cr" REAL
);

-- TABLE: stg_market_cap
CREATE TABLE "stg_market_cap" (
"id" INTEGER,
  "company_id" TEXT,
  "year" INTEGER,
  "market_cap_crore" REAL,
  "enterprise_value_crore" REAL,
  "pe_ratio" REAL,
  "pb_ratio" REAL,
  "ev_ebitda" REAL,
  "dividend_yield_pct" REAL
);

-- TABLE: stg_peer_groups
CREATE TABLE "stg_peer_groups" (
"id" INTEGER,
  "peer_group_name" TEXT,
  "company_id" TEXT,
  "is_benchmark" INTEGER
);

-- TABLE: stg_profitandloss
CREATE TABLE "stg_profitandloss" (
"id" INTEGER,
  "company_id" TEXT,
  "year" TEXT,
  "sales" INTEGER,
  "expenses" INTEGER,
  "operating_profit" REAL,
  "opm_percentage" REAL,
  "other_income" INTEGER,
  "interest" INTEGER,
  "depreciation" INTEGER,
  "profit_before_tax" INTEGER,
  "tax_percentage" REAL,
  "net_profit" INTEGER,
  "eps" REAL,
  "dividend_payout" REAL
);

-- TABLE: stg_prosandcons
CREATE TABLE "stg_prosandcons" (
"id" INTEGER,
  "company_id" TEXT,
  "pros" TEXT,
  "cons" TEXT
);

-- TABLE: stg_sectors
CREATE TABLE "stg_sectors" (
"id" INTEGER,
  "company_id" TEXT,
  "broad_sector" TEXT,
  "sub_sector" TEXT,
  "index_weight_pct" REAL,
  "market_cap_category" TEXT
);

-- TABLE: stg_stock_prices
CREATE TABLE "stg_stock_prices" (
"id" INTEGER,
  "company_id" TEXT,
  "date" TEXT,
  "open_price" REAL,
  "high_price" REAL,
  "low_price" REAL,
  "close_price" REAL,
  "volume" INTEGER,
  "adjusted_close" REAL
);

-- TABLE: stock_prices
CREATE TABLE stock_prices (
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
