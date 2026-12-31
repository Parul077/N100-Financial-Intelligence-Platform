# Sprint 5 — Day 31: Cash Flow Intelligence Module Report

## 1. Objective

Extend `src/analytics/cashflow_kpis.py` with full Cash Flow Intelligence analytics across all 92 Nifty 100 companies and generate `output/cashflow_intelligence.xlsx` and `output/distress_alerts.csv`.

## 2. Implemented Features

- **CFO Quality Score (5-year avg `CFO / PAT`):**
  - `> 1.0`: `High Quality` (61 companies)
  - `0.5 – 1.0`: `Moderate` (12 companies)
  - `< 0.5`: `Accrual Risk` (17 companies)
  - Insufficient (< 5 yrs): `Insufficient Data` (2 companies)
- **CapEx Intensity (`|CFI| / sales × 100`):**
  - `< 3%`: `Asset Light` (21 companies)
  - `3% – 8%`: `Moderate` (24 companies)
  - `> 8%`: `Capital Intensive` (46 companies)
- **FCF CAGR (5-year):** Computed via `src/analytics/cagr.py` with edge-case flags (`TURNAROUND`, `DECLINE_TO_LOSS`, `BOTH_NEGATIVE`, `INSUFFICIENT`).
- **FCF Conversion Rate (`FCF / operating_profit × 100`):** Computed for all companies with valid non-zero EBITDA.
- **Distress Signal (`CFO < 0 AND CFF > 0`):** Flagged **13 companies** in `output/distress_alerts.csv` (9 Financials where negative CFO reflects loan-book expansion + 4 Non-Financials: `BHEL`, `GRASIM`, `M&M`, `TVSMOTOR`).
- **Deleveraging Flag (`CFF < 0 AND borrowings declining YoY`):** Flagged **25 companies**.
- **Capital Allocation 8-Pattern Label:** Applied across all 92 companies (`ABB` Mar 2024 conflicting duplicates safely suppressed as `MISSING_CASH_FLOW_DATA`; `ICICIPRULI` & `JIOFIN` with `(-, +, -)` marked `Unclassified (-,+,-)`).

## 3. Summary Results

| Metric | Count |
|---|---:|
| Total Companies | 92 |
| High Quality CFO (`> 1.0`) | 61 |
| Moderate CFO (`0.5–1.0`) | 12 |
| Accrual Risk CFO (`< 0.5`) | 17 |
| Asset Light (`< 3%`) | 21 |
| Moderate CapEx (`3–8%`) | 24 |
| Capital Intensive (`> 8%`) | 46 |
| Distress Alerts (`CFO < 0 & CFF > 0`) | 13 |
| Deleveraging (`CFF < 0 & Debt Declining`) | 25 |

## 4. Deliverables

- `src/analytics/cashflow_kpis.py` — Extended with distress detection, deleveraging detection, 5yr FCF CAGR, and Excel/CSV export.
- `output/cashflow_intelligence.xlsx` — 3 worksheets (`Cash Flow Intelligence`, `Distress Alerts`, `Summary`), 92 rows, colour-coded flags.
- `output/distress_alerts.csv` — 13 flagged companies with CFO, CFI, CFF, FCF, Net Profit, sector context, and alert rationale.
- `tests/kpi/test_cashflow_intelligence.py` — Unit and deliverable validation tests.
- `reports/sprint5_day31_cashflow_intelligence.md` — This report.

## 5. How to Re-Run

```bash
python -m src.analytics.cashflow_kpis
```

**Day 31 Status: COMPLETED**
