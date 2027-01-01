# Sprint 5 — Retrospective (Days 29–35)

**Sprint:** Sprint 5 — Intelligence, NLP & PDF Reports (Days 29–35)
**Date:** 01 January 2027

## 1. Sprint Objective

Deliver the NLP text parser and automated pros/cons generator (`src/nlp/`), complete the Cash Flow Intelligence and Capital Allocation reporting modules (`src/analytics/`), and build automated ReportLab PDF generators (`src/reports/`) for all 92 Company Tearsheets, Sector Reports, and the 92-page Portfolio Summary PDF.

## 2. Completed Tasks by Day

| Day | Focus Area | Primary Deliverables | Status |
|---|---|---|---|
| Day 29 | NLP Analysis Text Parser | `src/nlp/parser.py`, `output/analysis_parsed.csv`, `output/parse_failures.csv`, `output/analysis_cross_validation.csv` | Completed |
| Day 30 | Auto Pros/Cons Generator | `src/nlp/pros_cons_generator.py`, `output/pros_cons_generated.csv` (532 rows, 92 companies) | Completed |
| Day 31 | Cash Flow Intelligence | `src/analytics/cashflow_kpis.py` (extended), `output/cashflow_intelligence.xlsx`, `output/distress_alerts.csv` | Completed |
| Day 32 | Capital Allocation Report | `src/analytics/capital_allocation_report.py`, `output/capital_allocation.csv` (reconciled 92/92), `output/pattern_changes.csv` | Completed |
| Day 33 | PDF Tearsheet Template | `src/reports/tearsheet.py`, 5-sector validation (`TCS`, `HDFCBANK`, `RELIANCE`, `SUNPHARMA`, `TATASTEEL`) | Completed |
| Day 34 | Batch Report Generation | `reports/tearsheets/` (92 PDFs), `src/reports/sector_report.py`, `reports/sector/` (10 PDFs), `output/skipped_tearsheets.csv` | Completed |
| Day 35 | Portfolio Summary PDF & Review | `src/reports/portfolio_report.py`, `reports/portfolio/portfolio_summary.pdf` (92 pages), `Makefile`, `README.md` | Completed |

## 3. Key Findings & Data Quality Notes

- **Analysis CAGR Cross-Validation (Day 29):** 23 of 24 comparable CAGR entries (`HDFCBANK`, `INFY`, `SBILIFE`, `TCS`) matched Ratio Engine calculations within `0.05%–1.37%`. One divergence `> 5%` was flagged for manual review: `INFY` 3Y sales CAGR (`5.0%` in `analysis.xlsx` vs `15.22%` computed; `-10.22%` divergence). 15 `TTM:` / `Last Year:` labels were logged to `output/parse_failures.csv`, and orphan ticker `WIPRO` was flagged.
- **Auto Pros/Cons Coverage (Day 30):** All 24 primary rules (`PRO-01..12` and `CON-01..12`) fired on real data, generating 396 pros and 136 cons across **92/92 companies** with `confidence_pct > 60%`.
- **Cash Flow & Capital Allocation (Days 31–32):** Identified 13 distress signals (`CFO < 0 & CFF > 0`), 25 deleveraging companies, reconciled `output/capital_allocation.csv` (`AGTL` → `ATGL`, 1,063 rows across 92/92 companies), and tracked 468 historical YoY pattern transitions (37 in latest year).
- **PDF Generation (Days 33–35):** All 92 tearsheets (`96.0 KB`–`196.6 KB`, 2 pages each), 10 sector PDFs (`23.6 KB`–`68.0 KB`), and the 92-page alphabetical `portfolio_summary.pdf` (`367.8 KB`) rendered cleanly with `WORDWRAP` `Paragraph` cells and zero `LayoutError`.

## 4. Sprint 5 Exit Criteria Verification

| Exit Criterion | Result | Evidence |
|---|---|---|
| `pros_cons_generated.csv` has ≥ 1 pro and ≥ 1 con for every company | PASS (92/92, 532 rows) | `output/pros_cons_generated.csv` |
| All 92 tearsheets exist in `reports/tearsheets/` and are ≥ 30 KB (and ≥ 50 KB) | PASS (92 PDFs, min 96.0 KB) | `reports/tearsheets/` |
| Visual/layout check confirms no text overflow and no blank pages | PASS (2 pages/tearsheet, 0 `LayoutError`) | `tests/reports/test_tearsheet.py` |
| `cashflow_intelligence.xlsx` has 92 rows with all required columns | PASS (92 rows, 5 sheets) | `output/cashflow_intelligence.xlsx` |
| `portfolio_summary.pdf` generated (1 page per company alphabetically) | PASS (92 pages, 367.8 KB) | `reports/portfolio/portfolio_summary.pdf` |
| Automated test suite green | PASS (`263 passed`, 0 failed) | `pytest tests/ -q` |

## 5. Next Steps — Sprint 6 (Days 36–45)

1. KMeans clustering, correlation heatmap, and outlier/portfolio statistics (`src/analytics/clustering.py`).
2. FastAPI REST server with 16 endpoints (`src/api/`).
3. Full QA, load testing, `analyst_guide.pdf`, and final 20-gate acceptance sign-off.

**Sprint 5 Status: COMPLETED**
