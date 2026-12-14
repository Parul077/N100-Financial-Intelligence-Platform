-- Nifty 100 Financial Intelligence Platform
-- Sprint 1 - Day 7: Exploratory SQL Queries
-- Database: db/nifty100.db

-- Q1. Company and sector overview
SELECT
    c.id,
    c.company_name,
    s.broad_sector,
    s.sub_sector,
    s.index_weight_pct
FROM companies c
LEFT JOIN sectors s ON c.id = s.company_id
ORDER BY s.index_weight_pct DESC;


-- Q2. Financial statement coverage by company
SELECT
    c.company_name,
    COUNT(DISTINCT p.year) AS pnl_years,
    COUNT(DISTINCT b.year) AS balance_sheet_years,
    COUNT(DISTINCT cf.year) AS cashflow_years
FROM companies c
LEFT JOIN profitandloss p ON c.id = p.company_id
LEFT JOIN balancesheet b ON c.id = b.company_id
LEFT JOIN cashflow cf ON c.id = cf.company_id
GROUP BY c.id, c.company_name
ORDER BY pnl_years DESC;


-- Q3. Revenue and net profit by company and reporting year
SELECT
    c.company_name,
    p.year,
    p.sales,
    p.net_profit,
    p.opm_percentage
FROM profitandloss p
JOIN companies c ON p.company_id = c.id
ORDER BY c.company_name, p.year;


-- Q4. Top 10 companies by latest available net profit
WITH latest_year AS (
    SELECT company_id, MAX(year) AS latest_year
    FROM profitandloss
    GROUP BY company_id
)
SELECT
    c.company_name,
    p.year,
    p.sales,
    p.net_profit
FROM profitandloss p
JOIN latest_year ly
    ON p.company_id = ly.company_id
   AND p.year = ly.latest_year
JOIN companies c ON p.company_id = c.id
ORDER BY p.net_profit DESC
LIMIT 10;


-- Q5. Latest available debt-to-equity ratio
WITH latest_year AS (
    SELECT company_id, MAX(year) AS latest_year
    FROM financial_ratios
    GROUP BY company_id
)
SELECT
    c.company_name,
    fr.year,
    fr.debt_to_equity,
    fr.interest_coverage
FROM financial_ratios fr
JOIN latest_year ly
    ON fr.company_id = ly.company_id
   AND fr.year = ly.latest_year
JOIN companies c ON fr.company_id = c.id
WHERE fr.debt_to_equity IS NOT NULL
ORDER BY fr.debt_to_equity DESC
LIMIT 15;


-- Q6. Operating cash flow analysis
SELECT
    c.company_name,
    cf.year,
    cf.operating_activity,
    cf.investing_activity,
    cf.financing_activity,
    cf.net_cash_flow
FROM cashflow cf
JOIN companies c ON cf.company_id = c.id
ORDER BY cf.operating_activity DESC
LIMIT 20;


-- Q7. Latest available market capitalization ranking
WITH latest_year AS (
    SELECT company_id, MAX(year) AS latest_year
    FROM market_cap
    GROUP BY company_id
)
SELECT
    c.company_name,
    mc.year,
    mc.market_cap_crore,
    mc.enterprise_value_crore,
    mc.pe_ratio
FROM market_cap mc
JOIN latest_year ly
    ON mc.company_id = ly.company_id
   AND mc.year = ly.latest_year
JOIN companies c ON mc.company_id = c.id
ORDER BY mc.market_cap_crore DESC
LIMIT 15;


-- Q8. Latest profitability ratio comparison
WITH latest_year AS (
    SELECT company_id, MAX(year) AS latest_year
    FROM financial_ratios
    GROUP BY company_id
)
SELECT
    c.company_name,
    fr.year,
    fr.net_profit_margin_pct,
    fr.operating_profit_margin_pct,
    fr.return_on_equity_pct
FROM financial_ratios fr
JOIN latest_year ly
    ON fr.company_id = ly.company_id
   AND fr.year = ly.latest_year
JOIN companies c ON fr.company_id = c.id
ORDER BY fr.return_on_equity_pct DESC
LIMIT 15;


-- Q9. Monthly stock-price performance by company
WITH ranked_prices AS (
    SELECT
        company_id,
        date,
        close_price,
        ROW_NUMBER() OVER (
            PARTITION BY company_id ORDER BY date
        ) AS first_rank,
        ROW_NUMBER() OVER (
            PARTITION BY company_id ORDER BY date DESC
        ) AS last_rank
    FROM stock_prices
)
SELECT
    c.company_name,
    first_price.date AS first_date,
    first_price.close_price AS first_close,
    last_price.date AS latest_date,
    last_price.close_price AS latest_close,
    ROUND(
        (last_price.close_price - first_price.close_price)
        * 100.0 / NULLIF(first_price.close_price, 0),
        2
    ) AS price_change_pct
FROM ranked_prices first_price
JOIN ranked_prices last_price
    ON first_price.company_id = last_price.company_id
JOIN companies c ON first_price.company_id = c.id
WHERE first_price.first_rank = 1
  AND last_price.last_rank = 1
ORDER BY price_change_pct DESC;


-- Q10. Peer-group composition and benchmark companies
SELECT
    peer_group_name,
    COUNT(DISTINCT company_id) AS company_count,
    SUM(CASE WHEN is_benchmark = 1 THEN 1 ELSE 0 END)
        AS benchmark_count,
    GROUP_CONCAT(c.company_name, ', ') AS companies
FROM peer_groups pg
LEFT JOIN companies c ON pg.company_id = c.id
GROUP BY peer_group_name
ORDER BY company_count DESC;
