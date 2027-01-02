# Sprint 6 — Day 43: Performance & Integration Testing Notes

## 1. Concurrent Screener API Load Test (10 Threads)

| Run | Threads | Total Wall Time | Min Call | Max Call | Target (< 10.0s) | Status |
|---|---:|---:|---:|---:|---:|---|
| Baseline (pre-index) | 10 | 3.089s | 2.984s | 3.085s | < 10.0s | PASS |
| Post-SQLite indexing | 10 | 0.310s | 0.202s | 0.298s | < 10.0s | PASS |

## 2. Company Profile Load Time Benchmark (5 Tickers, Uncached)

| Ticker | Pre-Index (s) | Post-Index (s) | Target (< 3.0s) | Status |
|---|---:|---:|---:|---|
| `TCS` | 0.0364s | 0.0327s | < 3.00s | PASS |
| `HDFCBANK` | 0.0300s | 0.0291s | < 3.00s | PASS |
| `HINDUNILVR` | 0.0283s | 0.0302s | < 3.00s | PASS |
| `RELIANCE` | 0.0314s | 0.0296s | < 3.00s | PASS |
| `SUNPHARMA` | 0.0313s | 0.0293s | < 3.00s | PASS |

## 3. SQLite Query Optimisation Applied

Added 8 non-destructive `CREATE INDEX IF NOT EXISTS` indexes on `(company_id, year)` / `(company_id, date)` / `(peer_group_name, company_id)` across `profitandloss`, `balancesheet`, `cashflow`, `financial_ratios`, `market_cap`, `stock_prices`, `documents`, and `peer_percentiles`.

## 4. End-to-End Architecture & Bottleneck Findings

- **Port separation:** Streamlit runs on port `8501` (`make dashboard`) and FastAPI/Uvicorn runs on port `8000` (`make api`), avoiding port conflicts.
- **Concurrency safety:** Both Streamlit (`db.py`) and FastAPI (`src/api/db.py`) open `db/nifty100.db` with `mode=ro` URI connections, allowing safe concurrent reads across threads and processes without write-lock contention.
- **Observed bottleneck:** `src/screener/engine.py` loads and scores all 92 companies per request (~2.8–3.0s single-call Python/pandas overhead, or ~5–8s across 10 concurrent threads). Caching via `@st.cache_data(ttl=600)` in Streamlit eliminates repeat latency for interactive users.

**Day 43 Status: COMPLETED**