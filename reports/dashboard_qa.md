# Sprint 4 — Day 27: Dashboard Integration QA Report

## 1. Objective

Validate all 8 Streamlit dashboard screens (`src/dashboard/app.py`, `src/dashboard/utils/db.py`, and `pages/01_home.py` through `08_reports.py`) across:

- 10+ tickers spanning IT, Financials, Consumer Staples (FMCG), Energy, and Healthcare.
- Partial-data tickers (< 10 years of history) and special edge cases (`SBIN`, `ABB`, `DIVISLAB`).
- All 6 reporting years (2019–2024) on Home and Sector Analysis.
- All 11 peer groups on Peer Comparison.
- All 6 screener presets and extreme slider combinations (all MIN and all MAX).
- Chart sizing, missing-data (`N/A`) handling, simulated dataset labelling, and CSV exports.
- Company Profile load-time benchmark (< 3 seconds per ticker across 5 tickers).

## 2. Issues Found and Fixed

| # | Area | Finding | Fix Applied |
|---|---|---|---|
| 1 | `src/dashboard/utils/db.py` (`get_valuation`) | Year join compared `fr.year = mc.year` (`'Mar 2024'` vs `'2024'`), causing **92/92 tickers** to return `NULL` for `free_cash_flow_cr`. | Rewrote query to join on 4-digit year (`CAST(substr(year, -4) AS INTEGER)`), prefer March records, suppress conflicting duplicates (`ABB`), and compute `fcf_yield_pct`. Post-fix: **91/92 populated** (only `ABB` intentionally `NULL` due to conflicting source FCF). |
| 2 | `src/dashboard/utils/db.py` | 2 company names (`APOLLOHOSP`, `ASIANPAINT`) contained embedded `\n` newlines causing wrapping artifacts in dropdowns and headings. | Added `_clean_company_names()` helper to normalize whitespace across `get_companies()`, `get_sectors()`, `get_peers()`, `get_home_data()`, and `get_valuation()`. Post-fix: **0 embedded newlines**. |
| 3 | Dashboard Python files | 6 files (`app.py`, `db.py`, `01_home.py`, `02_profile.py`, `03_screener.py`, `04_peers.py`) contained a leading UTF-8 BOM (`U+FEFF`), breaking `ast.parse()` under standard UTF-8 reading. | Stripped BOM bytes from all 6 files. Post-fix: **10/10 files clean UTF-8 & syntax OK**. |
| 4 | `01_home.py` | Called `get_sector_counts()` twice unnecessarily and lacked explicit `SIMULATED` label for P/E. | Reused `sector_data` from the initial load and added `SIMULATED` note referencing `market_cap.xlsx`. |
| 5 | `02_profile.py` | Missing guard when `sales` and `net_profit` are all `NaN`; partial-history note only checked P&L, not ratios. | Added all-NaN guard before plotting Revenue/Net Profit and added `< 10 years` note on the ROE/ROCE chart when ratio history is short. |
| 6 | `03_screener.py` | Lacked explicit `SIMULATED` caption for `P/E`, `P/B`, and `Dividend Yield`. | Added `SIMULATED` caption citing `market_cap.xlsx`. |
| 7 | `04_peers.py` | Polar chart margins could clip legend labels on narrower viewports. | Expanded polar chart margins (`l=45, r=45, t=70, b=60`) and adjusted legend offset (`y=-0.18`). |
| 8 | `05_trends.py` | `calculate_roce()` used `fillna(0) + fillna(0)`, turning missing PBT + interest into `0` instead of `NaN`; lacked `< 10 years` caption; called `get_pl`/`get_bs` twice. | Switched to `sum(axis=1, min_count=1)`, reused `raw_pl`/`raw_bs`, added `< 10 years` caption, and set clean chart margins. |
| 9 | `06_sectors.py` | Pie legend positioned at `x=1.02` inside a 2-column layout risked horizontal squeezing; lacked `SIMULATED` note for P/E and P/B. | Moved pie legend horizontally beneath the chart (`y=-0.08`, `b=70`) and added `SIMULATED` caption. |
| 10 | `07_capital.py` | Missing empty-data guard if CFO/CFI/CFF are all `NaN`; bar labels lacked `cliponaxis=False`; lacked `< 10 years` history note. | Added empty-data guard, `cliponaxis=False`, margins, and `< 10 years` note. |

## 3. Post-Fix Automated QA Results

### 3.1 Full Universe & Loader Checks

- Syntax & UTF-8 cleanliness: **10/10 files PASS** (0 BOMs, 0 syntax errors).
- Company master loaded: **92/92 companies**, **0 embedded newlines**.
- `get_pl`, `get_cf`, `get_ratios`, `get_valuation`: **92/92 populated** (0 empty results).
- `get_bs`: **91/92 populated** (`SBIN` has 0 source balance-sheet records — handled gracefully with info caption and disabled BS CSV download).
- `get_valuation().free_cash_flow_cr`: **91/92 populated** (`ABB` intentionally `NULL` due to conflicting `Mar 2024` duplicates `[797.00, 1095.00]`).

### 3.2 Ten-Sector-Representative & Partial-Data Tickers

| Ticker | Sector / Case | PL | BS | CF | Ratios | Docs | Result |
|---|---|---:|---:|---:|---:|---:|---|
| `TCS`, `INFY` | IT | 13 | 13 | 12 | 12 | 16 | PASS |
| `HDFCBANK` | Financials | 13 | 13 | 12 | 12 | 16 | PASS |
| `SBIN` | Financials (no BS) | 13 | 0 | 12 | 12 | 16 | PASS (graceful `N/A`) |
| `HINDUNILVR`, `ITC` | Consumer Staples | 13 | 13 | 12 | 12 | 16 | PASS |
| `RELIANCE`, `NTPC` | Energy | 13 | 13 | 12 | 12 | 16 | PASS |
| `SUNPHARMA`, `CIPLA` | Healthcare | 13 | 13 | 12 | 12 | 16 | PASS |
| `JIOFIN` | Partial (< 10 yrs) | 3 | 3 | 2 | 2 | 16 | PASS (partial-data note shown) |
| `LICI` | Partial (< 10 yrs) | 7 | 7 | 6 | 6 | 16 | PASS (partial-data note shown) |
| `ATGL` | Partial (< 10 yrs) | 8 | 8 | 7 | 7 | 16 | PASS (partial-data note shown) |
| `ADANIGREEN` | Partial (< 10 yrs) | 9 | 9 | 8 | 8 | 16 | PASS (partial-data note shown) |
| `ABB` | Conflicting 2024 FCF | 13 | 13 | 23 | 23 | 16 | PASS (conflict suppressed safely) |
| `DIVISLAB` | Missing annual reports | 13 | 13 | 12 | 12 | 0 | PASS (graceful info note) |

### 3.3 Screener Presets, Extreme Sliders & CSV Export

| Test Case | Result | Rows | Runtime |
|---|---|---:|---:|
| Quality Compounder | PASS | 21 | 2.96s |
| Value Pick | PASS | 5 | 2.90s |
| Growth Accelerator | PASS | 9 | 3.01s |
| Dividend Champion | PASS | 30 | 3.02s |
| Low-Debt Blue Chip | PASS | 23 | 3.08s |
| Turnaround Watch | PASS | 32 | 2.93s |
| Extreme Sliders — ALL MIN | PASS (no crash) | 0 | — |
| Extreme Sliders — ALL MAX | PASS (no crash) | 0 | — |
| CSV Export Round-Trip | PASS (valid headers, UTF-8-SIG) | 21 | — |

### 3.4 Home Screen & Peer Groups

- Home screen (`get_home_data`, 2019–2024): **92 rows per year**, `0.011s – 0.018s` per query.
- Top 5 quality scoring (`get_top_quality_companies`, 2019–2024): **5 rows per year**, `3.14s – 3.66s` uncached (cached for 600s via `@st.cache_data(ttl=600)`).
- Peer groups: **11/11 groups loaded**, 56 assigned companies, 11 benchmarks (1 per group).

### 3.5 Company Profile Load-Time Benchmark (Target: < 3.0s)

| Ticker | Uncached Load + Chart Build | Target | Status |
|---|---:|---:|---|
| `TCS` | 0.339s | < 3.00s | PASS |
| `HDFCBANK` | 0.072s | < 3.00s | PASS |
| `HINDUNILVR` | 0.065s | < 3.00s | PASS |
| `RELIANCE` | 0.060s | < 3.00s | PASS |
| `SUNPHARMA` | 0.053s | < 3.00s | PASS |

### 3.6 Automated Test Suite

- `python -m pytest tests/ -q`: **227 passed in 9.96s** (0 failures, 0 errors).
- Post-fix QA issues count: **0**.

## 4. Environment Note

In the automated execution sandbox, loopback HTTP probing of a backgrounded `streamlit run` server (`http://127.0.0.1:8501/_stcore/health`) and `AppTest` Tornado runtime are restricted by sandbox permissions on `credentials.toml` / local ports. Run the dashboard locally in a normal terminal with:

```bash
streamlit run src/dashboard/app.py
```

(or `make dashboard`) and verify interactively at `http://localhost:8501`.

**Day 27 Status: COMPLETED**
