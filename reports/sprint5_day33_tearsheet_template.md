# Sprint 5 — Day 33: PDF Tearsheet Template Report

## 1. Objective

Implement `src/reports/tearsheet.py` using ReportLab and Matplotlib to generate a 2-page A4 institutional Company Tearsheet PDF, and validate layout, page count, file size, and zero-overflow formatting on 5 companies across distinct sectors (`TCS`, `HDFCBANK`, `RELIANCE`, `SUNPHARMA`, `TATASTEEL`).

## 2. Template Architecture

- **Page size & margins:** A4 (`21.0 cm × 29.7 cm`), `2.2 cm` left/right margins → **Usable Width (`UW`) = `16.6 cm`**. All table column widths sum exactly to `UW`.
- **Overflow protection:** Every table cell uses ReportLab `Paragraph` with `WORDWRAP` (`wordWrap="CJK"`), XML escaping, and `200`-character ellipsis truncation.
- **Page 1:**
  - Navy header bar (`#17365D`) with company name, NSE ticker, sector, sub-sector, and latest financial year.
  - Brief business summary (`about_company`).
  - 6 KPI tiles (`2 × 3` grid): ROE, ROCE, Net Profit Margin, Debt/Equity, Revenue CAGR (5Y), Free Cash Flow.
  - 10-year Revenue vs Net Profit grouped bar chart (`180 DPI`).
  - 10-year ROE & ROCE dual-axis line chart (`180 DPI`).
- **Page 2:**
  - Navy header bar + Capital Allocation badge (`Shareholder Returns`, `Reinvestor`, `Mixed`, `Distress Signal`, etc.) + CFO Quality & CapEx profile pills.
  - 10-year Balance Sheet composition stacked bar chart (Total Equity, Borrowings, Other Liabilities), with graceful placeholder if Balance Sheet is missing (e.g., `SBIN`).
  - Latest-year Cash Flow waterfall chart (`CFO`, `CFI`, `CFF`, `Net Cash Flow`), with safe suppression if source data conflicts (e.g., `ABB` Mar 2024).
  - 2-column Strengths (Pros — green bullets) & Risks (Cons — red bullets) sourced from `output/pros_cons_generated.csv`.
  - Page footer (`Page 1 of 2` / `Page 2 of 2`).

## 3. Five-Sector Validation Results

| Ticker | Broad Sector | Output File | Pages | File Size | Overflow / Errors |
|---|---|---|---:|---:|---|
| `TCS` | Information Technology | `reports/tearsheets/TCS_tearsheet.pdf` | 2 | 184.6 KB | None |
| `HDFCBANK` | Financials | `reports/tearsheets/HDFCBANK_tearsheet.pdf` | 2 | 183.0 KB | None |
| `RELIANCE` | Energy | `reports/tearsheets/RELIANCE_tearsheet.pdf` | 2 | 191.4 KB | None |
| `SUNPHARMA` | Healthcare | `reports/tearsheets/SUNPHARMA_tearsheet.pdf` | 2 | 188.4 KB | None |
| `TATASTEEL` | Materials | `reports/tearsheets/TATASTEEL_tearsheet.pdf` | 2 | 191.6 KB | None |

Edge-case unit tests also verified `SBIN` (missing BS), `JIOFIN` (< 5 yrs history), and `ABB` (conflicting 2024 cash flow) — all render cleanly in **2 pages** with zero `LayoutError`.

## 4. Deliverables

- `src/reports/__init__.py`
- `src/reports/tearsheet.py` — 2-page PDF tearsheet template and generator.
- `reports/tearsheets/{TCS,HDFCBANK,RELIANCE,SUNPHARMA,TATASTEEL}_tearsheet.pdf` — Validated sample tearsheets.
- `tests/reports/test_tearsheet.py` — Unit and layout tests.
- `reports/sprint5_day33_tearsheet_template.md` — This report.
- Updated `requirements.txt` (`matplotlib`, `reportlab`).

## 5. How to Re-Run

```bash
python -m src.reports.tearsheet
```

**Day 33 Status: COMPLETED**
