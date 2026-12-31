# Sprint 5 — Day 32: Capital Allocation Report

## 1. Objective

Verify `output/capital_allocation.csv` completeness for all 92 Nifty 100 companies across all available years, generate the latest-year 8-pattern distribution summary, update `output/cashflow_intelligence.xlsx`, and export year-over-year pattern transitions to `output/pattern_changes.csv`.

## 2. Completeness Verification & Reconciliation

During the audit of Sprint 2's `output/capital_allocation.csv` (1,141 rows, 100 IDs):
- Master ticker `ATGL` was missing because Sprint 2 still carried the pre-reconciliation alias `AGTL`, alongside 8 non-master tickers (`ULTRACEMCO`, `UNIONBANK`, `UNITDSPR`, `VBL`, `VEDL`, `WIPRO`, `ZOMATO`, `ZYDUSLIFE`).
- `src/analytics/capital_allocation_report.py` rebuilt `output/capital_allocation.csv` directly from the reconciled SQLite database (`db/nifty100.db`), yielding **1,063 annual company-year rows** covering **92 / 92 master companies (100%)**.

## 3. Latest-Year 8-Pattern Distribution (92 Companies)

| Capital Allocation Pattern | Companies | Share (%) |
|---|---:|---:|
| Shareholder Returns | 43 | 46.74% |
| Mixed | 13 | 14.13% |
| Reinvestor | 12 | 13.04% |
| Growth Funded by Debt | 12 | 13.04% |
| Liquidating Assets | 7 | 7.61% |
| Distress Signal | 1 | 1.09% |
| Pre-Revenue | 1 | 1.09% |
| Cash Accumulator | 0 | 0.00% |
| Unclassified / Missing (`ABB` conflict; `ICICIPRULI` & `JIOFIN` `(-,+,-)`) | 3 | 3.26% |
| **Total** | **92** | **100.00%** |

## 4. Year-over-Year Pattern Changes

- Exported **`output/pattern_changes.csv`**: **468 historical transitions** across 92 companies, including **37 transitions** in the latest financial year.
- Each row records `company_id`, `company_name`, `sector`, `prev_year`, `curr_year`, `prev_pattern`, `curr_pattern`, human-readable `transition_summary` (e.g., `"Moved from Reinvestor to Distress Signal"`), and `is_latest_transition`.
- Added `Pattern Distribution` and `Pattern Changes` sheets to `output/cashflow_intelligence.xlsx`.

## 5. Deliverables

- `src/analytics/capital_allocation_report.py` — Completeness builder, 8-pattern distribution summary, YoY transition detector, and Excel updater.
- `output/capital_allocation.csv` — Reconciled **1,063 rows** across all **92/92** master companies.
- `output/pattern_changes.csv` — **468** YoY pattern transitions (37 in latest year).
- `output/cashflow_intelligence.xlsx` — Updated with `Pattern Distribution` and `Pattern Changes` worksheets alongside `capital_allocation_label`.
- `tests/kpi/test_capital_allocation_report.py` — Unit and deliverable validation tests.
- `reports/sprint5_day32_capital_allocation.md` — This report.

## 6. How to Re-Run

```bash
python -m src.analytics.capital_allocation_report
```

**Day 32 Status: COMPLETED**
