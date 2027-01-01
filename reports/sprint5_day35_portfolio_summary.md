# Sprint 5 — Day 35: Portfolio Summary PDF Report

## 1. Objective

Generate `reports/portfolio/portfolio_summary.pdf` containing one page per Nifty 100 company in alphabetical order by NSE ticker (`92` pages total), displaying top 6 KPIs with directional trend arrows (`↑` improved, `↓` declined, `→` flat within `±2%`), 3-year trajectory, Cash Flow Intelligence profile, and top qualitative strengths/risks.

## 2. Implementation Notes

- **Module:** `src/reports/portfolio_report.py`
- **Unicode arrow glyphs:** Registered `Arial` / `Arial-Bold` (`C:\Windows\Fonts\arial.ttf`) via ReportLab `TTFont` (with automatic `Helvetica` fallback) so `↑`, `↓`, and `→` render cleanly.
- **Alphabetical ordering:** `ABB` (Page 1) through `TVSMOTOR` (Page 92).
- **Layout safety:** `UW = 16.6 cm`, `WORDWRAP` `Paragraph` cells, explicit `PageBreak()` after each company (except the final page) to enforce an exact **1 page per company = 92 pages** structure.

## 3. Output Verification

| Deliverable | Pages | File Size | Status |
|---|---:|---:|---|
| `reports/portfolio/portfolio_summary.pdf` | 92 | 367.8 KB | PASS |

## 4. How to Re-Run

```bash
python -m src.reports.portfolio_report
```

**Day 35 Status: COMPLETED**
