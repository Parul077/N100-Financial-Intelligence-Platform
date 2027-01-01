# Sprint 5 — Day 34: Batch Report Generation

## 1. Objective

Batch-generate all 92 2-page Company Tearsheets in `reports/tearsheets/` and all broad-sector PDF reports in `reports/sector/` (`src/reports/sector_report.py`).

## 2. Batch Execution Summary

### 2.1 Company Tearsheets (`reports/tearsheets/`)

- **Generated:** **92 / 92** PDF tearsheets (`<TICKER>_tearsheet.pdf`), **2 pages each**.
- **Skipped (`< 3 years` P&L):** **0** (`JIOFIN` has 3 years of P&L/BS data, meeting the 3-year threshold; `output/skipped_tearsheets.csv` logged with 0 skipped entries).
- **File size range:** **96.0 KB** (`SBIN`, missing BS chart) to **196.6 KB** (`BOSCHLTD`), all exceeding both the `30 KB` and `50 KB` acceptance thresholds.
- **Spot-checked edge cases:** `SBIN` (missing BS), `ABB` (conflicting 2024 CF), `JIOFIN` (3-yr history), `TCS`, `RELIANCE` — zero `LayoutError`, zero blank pages, clean chart rendering.

### 2.2 Sector PDF Reports (`reports/sector/`)

Generated **10 sector PDF reports** covering all 10 populated `broad_sector` categories in SQLite (total **92 companies**; the 11th `Conglomerates / Other` label from the initial spec has 0 rows in `sectors.xlsx` / SQLite):

| Sector Report | Companies | File Size |
|---|---:|---:|
| `Communication_Services_report.pdf` | 2 | 26.5 KB |
| `Consumer_Discretionary_report.pdf` | 14 | 51.8 KB |
| `Consumer_Staples_report.pdf` | 7 | 39.3 KB |
| `Energy_report.pdf` | 14 | 56.2 KB |
| `Financials_report.pdf` | 23 | 68.0 KB |
| `Healthcare_report.pdf` | 6 | 34.5 KB |
| `Industrials_report.pdf` | 10 | 38.3 KB |
| `Information_Technology_report.pdf` | 5 | 30.0 KB |
| `Materials_report.pdf` | 9 | 43.2 KB |
| `Real_Estate_report.pdf` | 2 | 23.6 KB |

## 3. Deliverables

- `src/reports/tearsheet.py` — Updated with `generate_all_tearsheets()` and `skipped_tearsheets.csv` logging.
- `src/reports/sector_report.py` — Sector median KPI summary, horizontal ROE bar chart, and 8-metric company table PDF generator.
- `reports/tearsheets/` — **92** 2-page PDF tearsheets.
- `reports/sector/` — **10** broad-sector PDF reports.
- `output/skipped_tearsheets.csv` — Skip log (0 skipped).
- `tests/reports/test_batch_reports.py` — Batch file count and size validation tests.
- `reports/sprint5_day34_batch_reports.md` — This report.

## 4. How to Re-Run

```bash
python -m src.reports.tearsheet
python -m src.reports.sector_report
```

**Day 34 Status: COMPLETED**
