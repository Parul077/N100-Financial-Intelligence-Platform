# Sprint 4 — Day 26: Valuation Module Report

## 1. Objective

Implement the valuation and market data module (`src/analytics/valuation.py`) using `data/raw/market_cap.xlsx` (SIMULATED dataset) and SQLite financial tables (`db/nifty100.db`) to compute FCF yield, sector median P/E benchmarks, 5-year median multiples, and overvaluation/discount flags for all 92 Nifty 100 companies.

## 2. Inputs and Data Integrity

- **Valuation input:** `data/raw/market_cap.xlsx` (`header=0`, 552 rows, 92 companies, 2019–2024). Verified exact match (`max diff = 0.0`) with SQLite `market_cap` table.
- **Reference tables (`db/nifty100.db`):** `companies`, `sectors`, `financial_ratios`.
- **Simulated data disclaimer:** `market_cap.xlsx` is explicitly labelled **`SIMULATED (market_cap.xlsx)`** in output columns and the `Methodology & Notes` Excel worksheet.

## 3. Methodology

| Metric / Rule | Formula / Threshold |
|---|---|
| FCF Yield (%) | `(free_cash_flow_cr / market_cap_crore) × 100` |
| 5-Year Median P/E | Median `pe_ratio` across `2020–2024` inclusive |
| Sector Median P/E | Median `pe_ratio` per `broad_sector` in `2024` |
| P/E vs Sector Median (%) | `((P/E - sector_median_PE) / sector_median_PE) × 100` |
| Flag: `Caution` | `P/E > sector_median_PE × 1.5` |
| Flag: `Discount` | `P/E < sector_median_PE × 0.7` |
| Flag: `Fair` | `0.7 × sector_median_PE <= P/E <= 1.5 × sector_median_PE` |
| EV/EBITDA Flag | `EV/EBITDA > sector_median_EV_EBITDA × 1.2` (`Elevated (>20% vs sector)`) |

### Conflicting Source Duplicate Handling

Consistent with Sprint 3 Day 20, duplicate company-year FCF records are collapsed only when all non-null values agree:

- **ABB (Mar 2024):** Two conflicting source FCF values (`797.00` and `1,095.00`). Both `free_cash_flow_cr` and `FCF_yield_pct` are left blank with an explicit explanation in `fcf_note` rather than picking an arbitrary value.
- Identical duplicate rows (`ADANIPORTS`, `ASIANPAINT`, `BAJAJ-AUTO`, `PNB`, `POWERGRID`, `TECHM`) resolve cleanly to their single unambiguous value.

## 4. Valuation Summary Results (FY 2024)

| Flag | Companies | Percentage |
|---|---:|---:|
| Fair | 48 | 52.2% |
| Discount | 30 | 32.6% |
| Caution | 14 | 15.2% |
| **Total** | **92** | **100.0%** |

- Flagged subset exported to `output/valuation_flags.csv`: **44 rows** (14 `Caution` + 30 `Discount`).

### Sector Valuation Breakdown

| Broad Sector | Companies | Median P/E | Median P/B | Median EV/EBITDA | Median FCF Yield (%) | Caution | Fair | Discount |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Financials | 23 | 34.24 | 6.59 | 23.95 | -0.24 | 4 | 12 | 7 |
| Consumer Discretionary | 14 | 38.01 | 8.06 | 26.46 | 0.17 | 5 | 3 | 6 |
| Energy | 14 | 44.92 | 6.00 | 24.86 | 0.63 | 2 | 6 | 6 |
| Industrials | 10 | 47.16 | 7.45 | 22.36 | 0.01 | 3 | 4 | 3 |
| Materials | 9 | 55.62 | 9.21 | 26.58 | 0.17 | 0 | 6 | 3 |
| Consumer Staples | 7 | 50.95 | 8.07 | 17.19 | 0.94 | 0 | 5 | 2 |
| Healthcare | 6 | 47.06 | 7.20 | 24.67 | 0.11 | 0 | 5 | 1 |
| Information Technology | 5 | 63.63 | 6.08 | 29.94 | 1.81 | 0 | 4 | 1 |
| Communication Services | 2 | 48.33 | 7.30 | 25.79 | 3.66 | 0 | 1 | 1 |
| Real Estate | 2 | 49.10 | 10.98 | 22.37 | 0.02 | 0 | 2 | 0 |

## 5. Deliverables

- `src/analytics/valuation.py` — Valuation engine and Excel/CSV exporter.
- `output/valuation_summary.xlsx` — 4 worksheets: `Valuation Summary` (92 rows, colour-coded flags), `Sector Summary`, `Flagged Companies` (44 rows), and `Methodology & Notes`.
- `output/valuation_flags.csv` — 44 flagged companies (`Caution` and `Discount`) with supporting metrics and rationale.
- `tests/analytics/test_valuation.py` — 8 unit and deliverable validation tests (all passing).

## 6. How to Re-Run

```bash
python -m src.analytics.valuation
```

**Day 26 Status: COMPLETED**
