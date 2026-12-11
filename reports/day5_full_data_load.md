
# Day 5 – Full Data Load (All 12 Files)

## 1. Objective

Load all 12 processed datasets into the SQLite database, following the official classification of 7 core datasets and 5 supplementary datasets.

## 2. Dataset Classification and Load Order

### Core Datasets

| Load Order | Dataset | Source Records |
|---:|---|---:|
| 1 | companies | 92 |
| 2 | profitandloss | 1,263 |
| 3 | balancesheet | 1,225 |
| 4 | cashflow | 1,175 |
| 5 | analysis | 20 |
| 6 | documents | 1,585 |
| 7 | prosandcons | 16 |

### Supplementary Datasets

| Load Order | Dataset | Source Records |
|---:|---|---:|
| 8 | sectors | 92 |
| 9 | stock_prices | 5,520 |
| 10 | market_cap | 552 |
| 11 | financial_ratios | 1,184 |
| 12 | peer_groups | 56 |

## 3. Loading Process

1. Loaded all 12 processed CSV files into staging tables.
2. Loaded the companies master table first.
3. Loaded the remaining 6 core datasets.
4. Loaded all 5 supplementary datasets.
5. Normalized the known AGTL ticker alias to ATGL.
6. Loaded records with valid company references into relational tables.
7. Preserved unmatched records in a separate exception report.
8. Generated a load audit containing dataset classification, load order, source counts, loaded counts, exception counts and status.

## 4. Loading Summary

| Metric | Records |
|---|---:|
| Total staging records | 12,780 |
| Total relational records | 12,349 |
| Valid child records loaded | 12,257 |
| Company master records | 92 |
| Unmatched child records | 431 |

### Reconciliation

12,257 valid child records + 431 unmatched child records = 12,688 child source records.

12,688 child source records + 92 company master records = 12,780 total staging records.

12,257 valid child records + 92 company master records = 12,349 relational records.

## 5. Data Loading Exceptions

A total of 431 child records had company references that could not be matched to the companies master table.

These records were excluded from relational tables and preserved in:

`reports/database_loading_exceptions.csv`

The unmatched references involve eight distinct company identifiers:

- ULTRACEMCO
- UNIONBANK
- UNITDSPR
- VEDL
- WIPRO
- ZOMATO
- ZYDUSLIFE
- VBL

No artificial company master records were created to force these relationships.

## 6. Load Audit

The load audit was generated successfully at:

`reports/load_audit.csv`

All 12 datasets have a SUCCESS status.

The audit records:
- Load timestamp
- Load order
- Dataset group
- Table name
- Source filename
- Source record count
- Loaded record count
- Exception record count
- Load status

## 7. Database Verification

| Verification | Result |
|---|---|
| Staging record counts | PASS |
| Relational record counts | PASS |
| Final data reconciliation | PASS |
| Primary key integrity | PASS |
| NULL primary keys | 0 |
| Duplicate primary key groups | 0 |
| SQLite integrity check | PASS |
| Foreign key integrity | PASS |
| Foreign key violations | 0 |

SQLite structural integrity returned `ok`.

## 8. Generated Reports

- `reports/load_audit.csv`
- `reports/database_loading_summary.csv`
- `reports/database_loading_exceptions.csv`
- `reports/source_count_comparison.csv`

## 9. Conclusion

The full data loading process for all 12 datasets was completed successfully.

All 7 core datasets and 5 supplementary datasets were loaded according to the defined loading order. A total of 12,349 records were inserted into relational tables, while 431 unmatched records were preserved for investigation.

Independent verification confirmed correct record counts, primary key integrity, SQLite structural integrity and zero foreign key violations.
