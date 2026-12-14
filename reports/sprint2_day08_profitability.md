# Sprint 2 ? Day 08: Profitability Ratios

## Implementation

Created `src/analytics/ratios.py` with:
- Net Profit Margin (NPM)
- Operating Profit Margin (OPM)
- Return on Equity (ROE)
- Return on Capital Employed (ROCE)
- Return on Assets (ROA)
- EBIT derivation
- Financials-sector ROCE comparison helper

## Formula Decisions

- NPM = Net Profit / Sales ? 100
- OPM = Operating Profit / Sales ? 100
- ROE = Net Profit / (Equity Capital + Reserves) ? 100
- ROCE = EBIT / (Equity Capital + Reserves + Borrowings) ? 100
- ROA = Net Profit / Total Assets ? 100
- EBIT = Profit Before Tax + Interest

Invalid or non-positive denominators are handled according to the
individual formula requirements.

## OPM Source Reconciliation

- Comparable records: 1,248
- Differences greater than 1 percentage point: 234
- Records within tolerance: 1,014
- Reconciliation output: `output/opm_reconciliation.csv`

Calculated OPM is retained as the analytical value. Source OPM
is preserved for comparison. Original datasets were not modified.

## Financials Sector ROCE Benchmark

- Financials companies identified: 23
- Company-year observations: 246
- Reporting periods: 12
- Benchmark: Year-wise Financials-sector median ROCE
- Output: `output/financials_roce_benchmark.csv`

The supplied sprint instructions mention 19 Financials companies,
while the actual sector dataset identifies 23. The dataset
classification was retained without excluding companies.

## Testing

- Profitability unit tests: 10 passed
- ROCE benchmark helper checks: 5 passed
- Complete project test suite: 99 passed
- Failures: 0

## Outstanding Items

- Integrate sector-relative ROCE comparison into the company-year
  calculation workflow.
- Review the 234 OPM discrepancies and categorize source anomalies.
- Continue with leverage and efficiency ratios on Day 09.

## Status

Day 08 implementation and unit testing completed.
Full ratio-engine integration remains pending.
