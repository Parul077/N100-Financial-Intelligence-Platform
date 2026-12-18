# Sprint 2 – Day 11: Cash Flow KPIs & Capital Allocation

## 1. Objective

Implement cash-flow performance indicators and capital-allocation classification for the Nifty 100 Financial Intelligence Platform.

## 2. Implementation

Implemented in `src/analytics/cashflow_kpis.py`:

- Free Cash Flow (FCF): CFO + CFI.
- CFO Quality Score: Five-year average CFO/PAT.
- CFO Quality classification: High Quality, Moderate, Accrual Risk.
- CapEx Intensity: Absolute CFI / Sales × 100.
- CapEx classification: Asset Light, Moderate, Capital Intensive.
- FCF Conversion Rate: FCF / Operating Profit × 100.
- Cash-flow sign calculation.
- Eight-pattern capital-allocation classification.

## 3. Data Quality and Handling

Raw cash-flow records: 1,187.

Analytical records after exact duplicate removal: 1,175.

Further exclusions:
- 22 ABB records belonging to 11 conflicting company-year periods.
- 12 TCS duplicate observations after reporting-period normalization.

Final analytical records: 1,141.

Additional findings:
- Two HDFCLIFE periods have missing cash-flow values.
- Ten cash-flow records have no matching P&L company-period.
- AGTL, AMBUJACEM, HCLTECH, and SHREECEM account for the unmatched records.
- Non-standard and partial reporting periods are not automatically matched to annual periods.

Original source records are preserved. Conflicting ABB observations are excluded from annual KPI calculations rather than arbitrarily selected or aggregated.

## 4. Real-Data Validation

| Metric | Available | Missing |
|---|---:|---:|
| Free Cash Flow | 1,139 | 2 |
| CapEx Intensity | 1,128 | 13 |
| FCF Conversion | 1,116 | 25 |
| CFO Quality Score | 724 | 417 |

Capital-allocation output:
- Total records: 1,141
- Duplicate company-year rows: 0
- Missing cash-flow signs: 2
- Unclassified records: 240

Unclassified records include incomplete cash-flow data, zero-sign combinations outside the defined patterns, and records without a valid five-year CFO Quality Score.

## 5. Unit Testing

Cash-flow KPI unit tests: 34 passed.

Tests cover:
- Formula correctness.
- Negative FCF.
- Zero denominators.
- Missing and invalid values.
- CFO Quality thresholds.
- CapEx thresholds.
- All eight capital-allocation patterns.

## 6. Deliverables

- `src/analytics/cashflow_kpis.py`
- `tests/kpi/test_cashflow_kpis.py`
- `scripts/validate_cashflow_kpis.py`
- `output/capital_allocation.csv`
- `output/cashflow_kpi_validation.csv`

## 7. Conclusion

The Day 11 cash-flow KPI calculations and capital-allocation classification have been implemented and validated against processed financial data.

All 34 dedicated unit tests passed. Remaining source-data exceptions and unclassified observations have been retained transparently rather than assigned misleading values.

The full project test suite and final integration checks remain pending.

**Status: Implementation complete; final project acceptance pending.**