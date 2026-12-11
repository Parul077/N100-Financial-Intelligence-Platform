
# Database Implementation Report
## Nifty 100 Financial Intelligence Platform

**Sprint:** Sprint 1  
**Task:** Relational Database Design and Implementation  
**Database:** SQLite  
**Status:** Completed  

---

## 1. Objective

The objective of this task was to design and implement a relational database for the Nifty 100 Financial Intelligence Platform.

The database integrates the processed financial datasets into a structured relational system, establishes primary and foreign key relationships, supports data integrity, and provides a reliable foundation for future financial analysis.

The implementation includes:
- Designing the relational database schema.
- Creating 12 database tables.
- Defining primary and foreign key constraints.
- Loading processed CSV datasets into staging and relational tables.
- Handling unmatched company references.
- Verifying database integrity and data consistency.

---

## 2. Database Architecture

The database was implemented using SQLite.

Database location:

`db/nifty100.db`

The architecture consists of two layers:

### 2.1 Staging Layer

The staging layer stores the processed CSV datasets in temporary-import tables.

Each processed dataset is loaded into a corresponding staging table with the prefix `stg_`.

Examples:
- `stg_companies`
- `stg_analysis`
- `stg_balancesheet`
- `stg_cashflow`
- `stg_financial_ratios`
- `stg_stock_prices`

The staging layer preserves the processed source records before relational loading and validation.

### 2.2 Relational Layer

The relational layer contains 12 structured tables.

The `companies` table acts as the master table. Other tables reference it through the `company_id` foreign key.

The database uses:
- `id` as the primary key in every table.
- `company_id` as a foreign key in the 11 child tables.
- `TEXT` for identifiers and year/date fields.
- `REAL` for financial values.
- `INTEGER` for stock volume and benchmark indicators.

No unique constraint was applied to `(company_id, year)` because repeated company-year records were identified in the source data and some contained conflicting financial values.

---

## 3. Database Tables

The database contains the following 12 tables:

| Table | Description | Source Records |
|---|---|---:|
| companies | Company master information | 92 |
| analysis | Company growth and performance metrics | 20 |
| balancesheet | Balance sheet financial information | 1,225 |
| cashflow | Cash flow information | 1,175 |
| documents | Annual report references | 1,585 |
| financial_ratios | Financial ratios and related metrics | 1,184 |
| market_cap | Market capitalization and valuation metrics | 552 |
| peer_groups | Company peer-group information | 56 |
| profitandloss | Profit and loss statements | 1,263 |
| prosandcons | Company pros and cons | 16 |
| sectors | Sector and industry classification | 92 |
| stock_prices | Historical stock price information | 5,520 |
| **Total** | **12 datasets** | **12,780** |

The total includes 92 company master records and 12,688 child records.

---

## 4. Primary Key and Foreign Key Design

### 4.1 Primary Keys

The `id` column was selected as the primary key in all 12 tables.

Primary key validation was performed by checking:
- NULL IDs.
- Duplicate ID groups.

**Validation results:**

| Metric | Result |
|---|---:|
| Tables checked | 12 |
| Tables passing validation | 12 |
| NULL IDs | 0 |
| Duplicate ID groups | 0 |

All 12 tables passed primary key validation.

### 4.2 Foreign Keys

The `companies` table acts as the parent table.

The following 11 tables reference `companies(id)` through their `company_id` column:

1. analysis
2. balancesheet
3. cashflow
4. documents
5. financial_ratios
6. market_cap
7. peer_groups
8. profitandloss
9. prosandcons
10. sectors
11. stock_prices

Foreign key enforcement was enabled on database connections using:

`PRAGMA foreign_keys = ON`

The relational database was checked for foreign key violations after loading.

**Result:** No foreign key violations were found.

---

## 5. Data Loading Process

The data loading process was implemented in:

`db/load_data.py`

The process followed these steps:

1. Read the 12 processed CSV files from `data/processed/`.
2. Load all datasets into their corresponding staging tables.
3. Load the `companies` master table first.
4. Read the company master identifiers.
5. Normalize company ticker aliases before reference validation.
6. Validate child records against the company master.
7. Insert records with valid company references into relational tables.
8. Preserve unmatched records in a separate exception report.
9. Generate database loading summary and exception reports.

### 5.1 Ticker Normalization

The source data contained the ticker `AGTL`, while the company master contained `ATGL` for Adani Total Gas Ltd.

An alias mapping was implemented:

`AGTL → ATGL`

This allowed matching records to be associated with the correct company master entry without creating an artificial company record.

---

## 6. Data Loading Results

### 6.1 Staging Layer Results

All processed records were successfully loaded into staging tables.

| Metric | Records |
|---|---:|
| Company master records | 92 |
| Child dataset records | 12,688 |
| Total staging records | 12,780 |

### 6.2 Relational Layer Results

The company master was loaded first, followed by child records with valid company references.

| Table | Staging Records | Relational Records | Exceptions |
|---|---:|---:|---:|
| companies | 92 | 92 | 0 |
| analysis | 20 | 16 | 4 |
| balancesheet | 1,225 | 1,140 | 85 |
| cashflow | 1,175 | 1,086 | 89 |
| documents | 1,585 | 1,457 | 128 |
| financial_ratios | 1,184 | 1,160 | 24 |
| market_cap | 552 | 552 | 0 |
| peer_groups | 56 | 56 | 0 |
| profitandloss | 1,263 | 1,164 | 99 |
| prosandcons | 16 | 14 | 2 |
| sectors | 92 | 92 | 0 |
| stock_prices | 5,520 | 5,520 | 0 |
| **Total** | **12,780** | **12,349** | **431** |

The relational layer contains 92 company master records and 12,257 valid child records.

---

## 7. Foreign Key Exceptions

During relational loading, 431 child records were identified with company references that could not be matched to the company master.

These records were excluded from relational tables to maintain referential integrity.

They were preserved in:

`reports/database_loading_exceptions.csv`

### 7.1 Exception Breakdown

| Dataset | Unmatched Records |
|---|---:|
| documents | 128 |
| profitandloss | 99 |
| cashflow | 89 |
| balancesheet | 85 |
| financial_ratios | 24 |
| analysis | 4 |
| prosandcons | 2 |
| **Total** | **431** |

### 7.2 Unmatched Company Identifiers

The exceptions involve eight distinct company identifiers:

| Company Identifier | Unmatched Records |
|---|---:|
| ULTRACEMCO | 66 |
| UNIONBANK | 65 |
| WIPRO | 60 |
| ZYDUSLIFE | 54 |
| VEDL | 54 |
| UNITDSPR | 54 |
| VBL | 41 |
| ZOMATO | 37 |
| **Total** | **431** |

These records were preserved for further investigation.

No artificial company master records were created to force the relationships.

---

## 8. Database Integrity Verification

Database integrity was verified using:

`db/verify_database_integrity.py`

Three categories of checks were performed.

### 8.1 Primary Key Integrity

- All 12 tables were checked.
- No NULL IDs were found.
- No duplicate ID groups were found.

**Result: PASS**

### 8.2 SQLite Structural Integrity

The following SQLite command was executed:

`PRAGMA integrity_check`

Output:

`ok`

**Result: PASS**

### 8.3 Foreign Key Integrity

The following SQLite command was executed:

`PRAGMA foreign_key_check`

Output:

`No foreign key violations found.`

**Result: PASS**

---

## 9. Staging Data Consistency Verification

The staging layer was compared against all 12 processed CSV files using:

`db/verify_staging_consistency.py`

The verification included:
- Column name comparison.
- Record count comparison.
- Data value comparison.
- Record ordering based on IDs.

Boolean values in the `is_benchmark` column were normalized during comparison because CSV Boolean values (`True`/`False`) were represented as SQLite integers (`1`/`0`).

### Verification Results

| Dataset | Column Check | Row Count Check | Data Value Check |
|---|---|---|---|
| companies | PASS | PASS | PASS |
| analysis | PASS | PASS | PASS |
| balancesheet | PASS | PASS | PASS |
| cashflow | PASS | PASS | PASS |
| documents | PASS | PASS | PASS |
| financial_ratios | PASS | PASS | PASS |
| market_cap | PASS | PASS | PASS |
| peer_groups | PASS | PASS | PASS |
| profitandloss | PASS | PASS | PASS |
| prosandcons | PASS | PASS | PASS |
| sectors | PASS | PASS | PASS |
| stock_prices | PASS | PASS | PASS |

**Overall Result: PASS**

All 12 staging tables matched their corresponding processed CSV files in columns, row counts, and normalized data values.

---

## 10. Database Reconciliation

The total records were reconciled between the processed source datasets, staging layer, and relational layer.

| Metric | Records |
|---|---:|
| Company master records | 92 |
| Child source records | 12,688 |
| Total staging records | 12,780 |
| Valid child records loaded | 12,257 |
| Unmatched child records | 431 |
| Total relational records | 12,349 |

Reconciliation:

`12,257 + 431 = 12,688`

`12,349 = 92 + 12,257`

**Reconciliation Result: PASS**

---

## 11. Generated Files and Scripts

### Database Files

- `db/nifty100.db`
- `db/schema.py`
- `db/verify_schema.py`
- `db/load_data.py`
- `db/verify_data_loading.py`
- `db/verify_database_integrity.py`
- `db/verify_staging_consistency.py`

### Reports

- `reports/database_loading_summary.csv`
- `reports/database_loading_exceptions.csv`
- `reports/foreign_key_exceptions.csv`

### Source Datasets

- `data/processed/`

The database scripts and reports provide a repeatable record of the schema creation, data loading, exception handling, and validation process.

---

## 12. Conclusion

The relational database for the Nifty 100 Financial Intelligence Platform was successfully designed and implemented using SQLite.

All 12 database tables were created with primary key constraints, and the 11 child tables were linked to the company master table through foreign key relationships.

A total of 12,780 records were loaded into the staging layer. Of these, 12,257 valid child records and 92 company master records were loaded into the relational database. The remaining 431 unmatched child records were preserved in a separate exception report to maintain referential integrity.

Primary key validation, SQLite structural integrity checks, foreign key validation, data loading reconciliation, and staging consistency verification all passed.

The database is now ready to serve as the structured data foundation for subsequent financial analysis and intelligence workflows.
