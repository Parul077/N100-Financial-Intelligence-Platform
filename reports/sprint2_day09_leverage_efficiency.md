# Sprint 2 — Day 09: Leverage & Efficiency Ratios

## Objective
Implement leverage and efficiency KPIs with appropriate edge-case handling.

## Implementation
Added the following functions to `src/analytics/ratios.py`:

- Debt-to-Equity Ratio
- High Leverage Flag
- Interest Coverage Ratio
- Debt Free Label
- Interest Coverage Warning
- Net Debt
- Asset Turnover

## Business Rules
- Debt-free companies return D/E = 0.
- Non-positive equity returns None for D/E.
- Financials-sector companies are excluded from the high-leverage warning.
- Zero interest returns None for ICR and uses a separate Debt Free label when borrowings are zero.
- ICR below 1.5 triggers a warning.
- Missing inputs and zero denominators are handled explicitly.

## Unit Testing
Day 09 leverage and efficiency tests: 8 passed.

Full project test suite: 107 passed, 0 failures.

Missing-sector handling checks: 4/4 passed.
Debt Free label checks: 3/3 passed.

## Real-Data Validation
- Matched company-year records: 1,079
- High leverage flags: 30
- Debt-free records: 81
- Interest coverage warning flags: 117
- Missing D/E values: 0
- Missing ICR values: 43
- Missing asset turnover values: 1

## Files
- `src/analytics/ratios.py`
- `tests/kpi/test_leverage_efficiency_ratios.py`
- `reports/sprint2_day09_leverage_efficiency.md`

## Completion Note
The Day 09 calculation functions and unit tests are implemented.
Real-data validation was performed. Full population of the
financial_ratios SQLite table remains part of the later integration work.

Status: Implementation and unit-test checks completed.
