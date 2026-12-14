# Nifty 100 Financial Intelligence Platform
# Sprint 1 ? Data Quality Audit Report

**Audit date:** 14 December 2026  
**Processed dataset baseline:** Frozen  
**Freeze manifest:** `reports/processed_dataset_freeze_manifest.csv`

## 1. Dataset Freeze Summary

The 12 processed CSV datasets have been recorded in the freeze manifest.

- Total processed files: 12
- Total processed rows: 12,780
- Freeze manifest includes filename, row count, column count, file size, and SHA-256 hash.
- Processed CSV files were not modified while creating the manifest.

## 2. Validation Summary

| Metric | Raw datasets | Processed datasets |
|---|---:|---:|
| Total reported violations | 1,000 | 812 |
| Critical violations | 641 | 453 |
| Warnings | 359 | 359 |

The processed validation report contains:

| Rule | Severity | Count |
|---|---|---:|
| DQ-02 | Critical | 22 |
| DQ-03 | Critical | 431 |
| DQ-05 | Warning | 234 |
| DQ-06 | Warning | 1 |
| DQ-09 | Warning | 1 |
| DQ-11 | Warning | 108 |
| DQ-12 | Warning | 7 |
| DQ-14 | Warning | 5 |
| DQ-16 | Warning | 3 |
| **Total** | | **812** |

## 3. Documented Critical Exceptions

### DQ-02 ? ABB Cash Flow Duplicate Company-Year Records

- 22 duplicate rows across 11 reporting periods.
- Company: ABB.
- Periods: March 2014 to March 2024.
- The duplicate records contain different financial values.
- The same records were verified in the original `cashflow.xlsx`.
- Both records have been retained; neither was arbitrarily deleted.
- Status: Documented; source clarification remains pending.

### DQ-03 ? Company ID Reconciliation

- Processed validation reports 431 company ID violations.
- Eight unmatched IDs were identified: ULTRACEMCO, UNIONBANK, UNITDSPR, VBL, VEDL, WIPRO, ZOMATO, and ZYDUSLIFE.
- These IDs are absent from the original companies master and the processed companies, sectors, market_cap, and stock_prices datasets.
- Source records have been retained; no artificial master records were created.

#### Additional AGTL / ATGL discrepancy

- Seven cash flow records use source ID AGTL.
- The companies master contains ATGL, identified as Adani Total Gas Ltd.
- The seven AGTL records are present in the reconciliation details.
- No automatic ticker replacement has been made.
- Status: Documented; independent source verification remains pending.

**Reconciliation count caveat:** The DQ-03 processed validation report lists 431 violations, while the reconciliation details total 438 unmatched records when the seven AGTL records are included. These figures are reported separately and must not be treated as identical.

## 4. Outstanding Warning Summary

The processed validation report contains 359 warnings:

- DQ-05: 234
- DQ-06: 1
- DQ-09: 1
- DQ-11: 108
- DQ-12: 7
- DQ-14: 5
- DQ-16: 3

The warning counts are documented in `data_quality_exception_register.md`. Individual warning records have not been declared resolved merely by recording their counts.

## 5. Database Integrity

Previously completed database checks reported:

- SQLite integrity check: `ok`
- Foreign-key violations: 0
- Null IDs and duplicate ID groups: 0 across all 12 database tables.
- Staging records: 12,780
- Relational records: 12,349
- Companies: 92
- Valid child records: 12,257
- Unmatched child records: 431
- Reconciliation: PASS

These database integrity results do not override the separate source-level validation exceptions documented above.

## 6. Automated Tests

The project test suite was previously reported as:

- 89 tests passed.

This records the reported test result; it does not establish that all full-dataset data-quality violations have been resolved.

## 7. Validation Scope and Limitations

- URL validation DQ-13 was disabled because validation was executed with `check_urls=False`.
- Therefore, this audit does not claim that URL checks passed.
- Critical violations and warnings remain outstanding.
- Source-level exceptions were documented without silently deleting or changing records.

## 8. Sprint 1 Audit Conclusion

**Database integrity:** PASS, based on the recorded database checks.

**Processed dataset freeze:** COMPLETE.

**Exception documentation:** COMPLETE for the identified DQ-02 and DQ-03 cases and the warning summary.

**Overall data-quality status:** NOT CLEAN ? outstanding critical violations and warnings remain.

Sprint 1 can be treated as a documented baseline and moved forward only with these limitations recorded. The frozen processed datasets should remain unchanged unless a separately approved correction is made and the validation and freeze manifest are regenerated.
