# Sprint 2 Day 13 — Financials Sector Carve-Out and Edge-Case Validation

## Objective
Implement and validate sector-aware leverage handling and Financials-sector ROCE benchmarking, while documenting ratio calculation anomalies and source-data limitations.

## Implementation
- Applied the high-leverage warning carve-out for Financials companies without changing their underlying debt-to-equity values.
- Validated sector-specific warning behaviour.
- Compared available Financials ROCE observations against the annual sector median.
- Added reusable edge-case classification logic in `src/analytics/edge_cases.py`.
- Added focused unit tests in `tests/kpi/test_edge_cases.py`.

## Validation Results

| Check | Result |
|---|---:|
| Financials companies | 23 |
| Financials D/E observations with warning suppressed | 306 |
| Non-Financials high-leverage observations flagged | 18 |
| Financials ROCE benchmark comparisons | 22 |
| Initial anomaly records | 41 |
| New edge-case tests | 9 passed |
| Full project tests | 171 passed |

## Documented Edge Cases
- BEL, HAL and INDIGO: potential balance-sheet scale inconsistencies requiring source verification.
- PNB: conventional ROCE comparison has a bank-sector methodology limitation.
- TCS: source and calculated ROE may differ because of denominator methodology.
- LT: capital-employed methodology requires review.
- SBIN: balance-sheet data unavailable for the relevant comparison.
- Other unexplained differences remain subject to investigation.

## Data Integrity and Limitations
- Original financial source records were preserved.
- No unsupported unit conversions were applied.
- Calculated ratios were not overwritten to force agreement with source company-level percentages.
- The five-percentage-point threshold is an investigation trigger, not proof of a formula error.
- Financials benchmark coverage is limited to records with available matching annual data.

## Outcome
Day 13 implementation and automated test validation completed. Source-data and methodology limitations have been documented for subsequent review.