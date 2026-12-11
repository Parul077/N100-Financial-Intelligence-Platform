
# Duplicate Data Investigation – Sprint 1

## 1. Profit & Loss
- Duplicate groups: 13
- Duplicate rows: 26
- Observation: All duplicate groups have identical financial values.
- Decision: Remove exact duplicate copies in the cleaned dataset.
- Preserve the original source file.

## 2. Balance Sheet
- Duplicate groups: 51
- Duplicate rows: 138
- Observation: All duplicate groups have identical financial values.
- Decision: Remove exact duplicate copies in the cleaned dataset.
- Preserve the original source file.

## 3. Cash Flow
- Duplicate groups: 23
- Duplicate rows: 46
- 12 groups contain identical financial values.
- 11 ABB groups contain conflicting financial values.
- Decision: Remove exact duplicate copies from the cleaned dataset.
- Preserve both conflicting ABB records for investigation.
- Preserve the original source file.

## 4. Initial Investigation Conclusion
Duplicate records were identified in all three
financial datasets.

Exact duplicates will be handled during ETL.
Conflicting ABB records require further verification.

No original source files have been modified.



## 5. Deduplication Implementation and Verification

- Created a reusable deduplication module.
- Added five unit tests for duplicate handling.
- All five deduplication tests passed.
- Existing loader tests also passed.
- Processed all 12 Excel datasets.
- Removed 112 identical duplicate copies:
  - Profit & Loss: 13
  - Balance Sheet: 87
  - Cash Flow: 12
- Preserved conflicting Cash Flow records.
- Saved processed datasets as CSV files in data/processed/.
- Verified zero remaining exact duplicate copies in all
  three financial datasets.
- Original raw Excel files remain unchanged.

## 6. Conclusion

The duplicate-cleaning workflow was implemented and
successfully verified. Processed datasets are available
for downstream validation and database integration.



## 7. Raw vs Processed Validation Comparison

| Metric | Raw Data | Processed Data |
|---|---:|---:|
| Total validation issues | 1000 | 812 |
| DQ-02 duplicate issues | 210 | 22 |
| DQ-03 missing references | 431 | 431 |
| DQ-05 OPM mismatch | 234 | 234 |
| DQ-06 | 1 | 1 |
| DQ-09 | 1 | 1 |
| DQ-11 | 108 | 108 |
| DQ-12 | 7 | 7 |
| DQ-14 | 5 | 5 |
| DQ-16 | 3 | 3 |
| Critical issues | 641 | 453 |
| Warning issues | 359 | 359 |

## Key Findings

- Total validation issues decreased by 188 after deduplication.
- The reduction occurred entirely in DQ-02 duplicate issues.
- All other validation rule counts remained unchanged.
- The processed datasets contain 22 remaining DQ-02 issues associated with
  conflicting ABB Cash Flow records.
- Eight company identifiers remain missing from the company master:
  ULTRACEMCO, UNIONBANK, UNITDSPR, VEDL, WIPRO, ZOMATO, ZYDUSLIFE and VBL.
- AGTL was confirmed as an alias for ATGL, which exists in the company master.
- No AGTL or ATGL references were found in either validation failure report.

## Final Conclusion

The ETL deduplication process reduced duplicate-related validation issues
while preserving conflicting financial records and unrelated data-quality
findings. Remaining company-master reference gaps and ABB conflicts have
been documented for further investigation.
