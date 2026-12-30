# Sprint 4 — Retrospective (Days 22–28)

**Sprint:** Sprint 4 — Dashboard & Valuation Module (Days 22–28)
**Date:** 30 December 2026

## 1. Sprint Objective

Deliver a functional 8-screen Streamlit financial intelligence dashboard (`src/dashboard/app.py`), a cached SQLite data loader (`src/dashboard/utils/db.py`), and a Valuation Module (`src/analytics/valuation.py`) producing `output/valuation_summary.xlsx` and `output/valuation_flags.csv`, backed by integration QA and documentation.

## 2. Completed Tasks by Day

| Day | Focus Area | Primary Deliverables | Status |
|---|---|---|---|
| Day 22 | Streamlit App Scaffold | `src/dashboard/app.py`, `src/dashboard/utils/db.py`, 8-page navigation skeleton | Completed |
| Day 23 | Home & Company Profile | `pages/01_home.py`, `pages/02_profile.py` | Completed |
| Day 24 | Screener & Peer Comparison | `pages/03_screener.py`, `pages/04_peers.py` | Completed |
| Day 25 | Remaining 4 Screens | `pages/05_trends.py`, `pages/06_sectors.py`, `pages/07_capital.py`, `pages/08_reports.py` | Completed |
| Day 26 | Valuation Module | `src/analytics/valuation.py`, `output/valuation_summary.xlsx`, `output/valuation_flags.csv`, `tests/analytics/test_valuation.py` | Completed |
| Day 27 | Integration QA & Bug Fixes | `reports/dashboard_qa.md`, fixes across `db.py` & pages 01–07, BOM cleanup, load-time benchmark | Completed |
| Day 28 | Retro & Documentation | Updated `README.md`, `Makefile`, `reports/sprint4_day26_valuation.md`, `reports/sprint4_retrospective.md` | Completed |

## 3. UX Decisions

- **Consistent 8-screen sidebar navigation:** Implemented via `st.navigation()` with `layout="wide"` and expanded sidebar by default.
- **Explicit missing-data UX:** Every missing or unavailable metric displays `N/A` or an informational note rather than crashing or substituting zeros.
- **Simulated dataset transparency:** Added explicit `SIMULATED (market_cap.xlsx)` captions on dashboard screens using valuation multiples (`01_home.py`, `03_screener.py`, `06_sectors.py`) and in `valuation_summary.xlsx` / `valuation_flags.csv`.
- **Responsive chart layouts:** Moved pie chart legend below the Sector Distribution donut in `06_sectors.py`, added `cliponaxis=False` and margins on `07_capital.py`, and increased polar margins on `04_peers.py`.
- **Safe duplicate handling:** Conflicting duplicate `Mar 2024` FCF records for `ABB` (`797.00` vs `1,095.00`) are intentionally left blank in valuation outputs and `db.get_valuation()` with an explicit explanation note.

## 4. Data Edge Cases Discovered & Resolved

- **Year-format join bug (`db.get_valuation`):** `market_cap.year` stores 4-digit years (`'2024'`) while `financial_ratios.year` stores labels (`'Mar 2024'`). Fixing the join restored `free_cash_flow_cr` for **91 of 92** companies (with `ABB` safely left `NULL` due to source conflict).
- **Embedded newlines in company names:** `APOLLOHOSP` and `ASIANPAINT` had `\n` characters in `companies.company_name`; normalized cleanly inside `db.py`.
- **UTF-8 BOM in source files:** Stripped leading `U+FEFF` from 6 dashboard Python files so linting and AST parsing succeed cleanly.
- **Partial-history tickers:** `JIOFIN` (3 yrs), `LICI` (7 yrs), `ATGL` (8 yrs), and `ADANIGREEN` (9 yrs) display clear `< 10 years` availability notices.
- **Missing balance sheet & annual reports:** `SBIN` (0 BS records) and `DIVISLAB` (0 document rows) render gracefully with disabled empty CSV exports and clear captions.
- **ROCE calculation missing-value handling:** Fixed `calculate_roce()` in `05_trends.py` to use `min_count=1` so rows where both PBT and interest are missing produce `NaN` rather than `0`.

## 5. Performance Findings

- Company Profile uncached load + chart build time across 5 benchmark tickers: **`0.053s – 0.339s`** (target: `< 3.0s` — **PASS**).
- Home screen SQL query (`get_home_data`): **`0.011s – 0.018s`** per year.
- Composite quality scoring (`get_top_quality_companies`) takes **`3.14s – 3.66s`** on cold cache due to full-universe screener loading; mitigated via `@st.cache_data(ttl=600)` so repeat views return immediately. Potential future optimization: pre-materialize composite scores or add SQLite indexes in Sprint 6.

## 6. Testing & Exit Criteria Checklist

| Exit Criterion | Result | Evidence |
|---|---|---|
| All 8 Streamlit screens load without errors for all 92 tickers | PASS (QA verified; 0 issues) | `reports/dashboard_qa.md` |
| Company Profile screen loads in under 3 seconds | PASS (0.053s – 0.339s) | `reports/dashboard_qa.md` |
| Screener CSV download produces valid file with correct headers | PASS (UTF-8-SIG round-trip verified) | `reports/dashboard_qa.md` |
| `valuation_summary.xlsx` has 92 rows with all required columns | PASS (92 rows, 4 sheets) | `output/valuation_summary.xlsx` |
| `valuation_flags.csv` contains Caution & Discount companies only | PASS (44 rows: 14 Caution, 30 Discount) | `output/valuation_flags.csv` |
| Automated test suite green | PASS (**227 passed**, 0 failed) | `pytest tests/ -q` |
| README updated with dashboard run instructions | PASS | `README.md` |
| Sprint 4 review demo ready for team lead sign-off | READY | Walk through all 8 screens via `streamlit run src/dashboard/app.py` |

## 7. Demo Walkthrough Checklist (Team Lead Review)

1. Launch app: `streamlit run src/dashboard/app.py` (or `make dashboard`).
2. **Home:** Toggle years 2019–2024; highlight 6 KPI tiles, sector donut, and Top 5 Quality Score table.
3. **Company Profile:** Search `TCS`, `SBIN` (missing BS graceful handling), and `JIOFIN` (partial-history note).
4. **Stock Screener:** Click `Quality` preset (21 matches), download CSV, test extreme slider values.
5. **Peer Comparison:** Select `IT Services`, inspect radar overlay and benchmark highlight (`TCS`).
6. **Trend Analysis:** View `RELIANCE` revenue/profit/ROE/ROCE trends and CSV export.
7. **Sector Analysis:** Explore sector medians across years and download sector summary CSV.
8. **Capital Allocation:** Inspect cash-flow composition & historical trends for `HDFCBANK` / `TCS`.
9. **Annual Reports:** Show annual report links for `TCS`, graceful empty state for `DIVISLAB`, and Excel download workbook.
10. **Valuation Outputs:** Open `output/valuation_summary.xlsx` (4 sheets) and `output/valuation_flags.csv` (44 flagged rows).

**Sprint 4 Status: COMPLETED**
