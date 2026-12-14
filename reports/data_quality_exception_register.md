# Data Quality Exception Register

## DQ-03: Company ID Reconciliation

### Exception: AGTL vs ATGL

- Source file: cashflow.xlsx
- Processed file: data/processed/cashflow.csv
- Source company ID: AGTL
- Master company ID: ATGL
- Master company name: Adani Total Gas Ltd.
- Affected records: 7
- Reporting periods: March 2018 to March 2024
- Finding: AGTL exists in both the original and processed cash-flow datasets but is absent from the companies master table.
- Decision: Retain the original source ticker. Do not automatically rename AGTL to ATGL without independent verification.
- Status: Documented; pending verification.


## DQ-03: Eight Unmatched Company IDs

- Source: Original financial and supporting datasets.
- Affected company IDs: ULTRACEMCO, UNIONBANK, UNITDSPR, VBL, VEDL, WIPRO, ZOMATO, ZYDUSLIFE.
- Finding: These IDs appear in child datasets but are absent from the original companies master workbook.
- Additional verification: All eight IDs are absent from processed companies, sectors, market_cap, and stock_prices datasets.
- Decision: Retain source records without creating artificial master records or deleting financial data.
- Status: Documented; unresolved source-level exceptions.
- Validation impact: Contributes to DQ-03 foreign-key violations.

## DQ-02: ABB Cash Flow Duplicate Company-Year Records

- Source file: cashflow.xlsx
- Processed file: data/processed/cashflow.csv
- Company ID: ABB
- Affected records: 22 duplicate rows across 11 reporting periods.
- Reporting periods: March 2014 to March 2024.
- Finding: Two records exist for each reporting period, with different financial values.
- Source verification: The same records are present in the original cashflow.xlsx workbook.
- Decision: Retain both source records. Do not arbitrarily delete or select either record.
- Status: Documented; source-level duplication requires further source clarification.
- Validation impact: Contributes 22 DQ-02 critical violations.


## Processed Dataset Validation: Warning Summary

- Validation report: output/validation_failures_processed.csv
- Total warnings: 359
- DQ-05: 234 warnings
- DQ-06: 1 warning
- DQ-09: 1 warning
- DQ-11: 108 warnings
- DQ-12: 7 warnings
- DQ-14: 5 warnings
- DQ-16: 3 warnings
- Status: Counts documented; individual warning records remain subject to review.
- Decision: Preserve the processed datasets. Do not treat warnings as resolved without investigating their underlying records.
