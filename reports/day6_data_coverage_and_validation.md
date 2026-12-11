# Day 6 -- Data Coverage and Validation Report

## 1. Objective

The objective of Day 6 was to review data coverage for five randomly
selected companies, identify companies with fewer than five years of
data, inspect stock-price history, and verify whether any loader
corrections or reloads were required.

## 2. Randomly Selected Companies

The following five companies were selected from the `companies` table
and saved in `reports/day6_review_companies.csv`.

  Company ID     Company Name
  -------------- -----------------------------------------
  `INFY`         Infosys Ltd
  `ADANIPORTS`   Adani Ports & Special Economic Zone Ltd
  `CIPLA`        Cipla Ltd
  `ADANIGREEN`   Adani Green Energy Ltd
  `TVSMOTOR`     TVS Motor Company Ltd

## 3. Financial Data Year-Coverage Review

Year coverage was reviewed across six datasets: Profit and Loss, Balance
Sheet, Cash Flow, Financial Ratios, Market Capitalization, and
Documents.

### 3.1 Annual financial coverage

The P&L coverage query was updated to exclude the `TTM` period from the
annual period count. TTM represents a trailing twelve-month period and
is not counted as an additional financial year.

  -----------------------------------------------------------------------
  Company      Profit & Loss  Balance Sheet      Cash Flow      Financial
                                                                   Ratios
  ----------- -------------- -------------- -------------- --------------
  Infosys                 12             13             12             12

  Adani Ports             12             13             12             12

  Cipla                   12             13             12             12

  Adani Green              8              9              8              8

  TVS Motor               12             13             12             12
  -----------------------------------------------------------------------

### 3.2 Market capitalization and documents coverage

  ------------------------------------------------------------------------
  Company            Market Cap Market Cap   Document Periods Document
                        Periods Range                         Range
  ------------ ---------------- ------------ ---------------- ------------
  Infosys                     6 2019--2024                 16 2009--2024

  Adani Ports                 6 2019--2024                 16 2009--2024

  Cipla                       6 2019--2024                 16 2009--2024

  Adani Green                 6 2019--2024                 16 2009--2024

  TVS Motor                   6 2019--2024                 16 2009--2024
  ------------------------------------------------------------------------

### 3.3 Coverage observations

-   All five selected companies have at least five reported periods in
    each of the six reviewed datasets.
-   Adani Green has the shortest coverage among the selected companies,
    beginning in March 2017 for its annual financial datasets.
-   The Balance Sheet dataset contains 13 distinct periods for each
    selected company, extending through September 2024.
-   The P&L, Cash Flow, and Financial Ratios datasets have 12 periods
    for Infosys, Adani Ports, Cipla, and TVS Motor.
-   No selected company was identified as having fewer than five periods
    in the reviewed datasets.

## 4. Stock-Price Coverage Review

The stock-price dataset was reviewed separately because it uses a `date`
field rather than a `year` field.

  --------------------------------------------------------------------------
  Company ID        Total Records   Distinct Years First Date   Latest Date
  -------------- ---------------- ---------------- ------------ ------------
  `INFY`                       60                5 2020-01-01   2024-12-01

  `ADANIPORTS`                 60                5 2020-01-01   2024-12-01

  `CIPLA`                      60                5 2020-01-01   2024-12-01

  `ADANIGREEN`                 60                5 2020-01-01   2024-12-01

  `TVSMOTOR`                   60                5 2020-01-01   2024-12-01
  --------------------------------------------------------------------------

### 4.1 Monthly stock-price validation

The monthly validation checked the total number of records, distinct
dates, and distinct year-month values for each company.

  --------------------------------------------------------------------------
  Company ID       Total Records  Distinct Dates Distinct Months Result
  -------------- --------------- --------------- --------------- -----------
  `INFY`                      60              60              60 PASS

  `ADANIPORTS`                60              60              60 PASS

  `CIPLA`                     60              60              60 PASS

  `ADANIGREEN`                60              60              60 PASS

  `TVSMOTOR`                  60              60              60 PASS
  --------------------------------------------------------------------------

All five companies passed this validation. Each has 60 records
corresponding to 60 distinct dates and 60 distinct year-month values
across January 2020 to December 2024.

## 5. Database Load Audit Review

The Day 5 load audit was inspected to determine whether the full data
load showed evidence of a loader failure.

  Dataset              Source Records   Loaded Records   Exception Records
  ------------------ ---------------- ---------------- -------------------
  Companies                        92               92                   0
  Profit and Loss               1,263            1,164                  99
  Balance Sheet                 1,225            1,140                  85
  Cash Flow                     1,175            1,086                  89
  Analysis                         20               16                   4
  Documents                     1,585            1,457                 128
  Pros and Cons                    16               14                   2
  Sectors                          92               92                   0
  Stock Prices                  5,520            5,520                   0
  Market Cap                      552              552                   0
  Financial Ratios              1,184            1,160                  24
  Peer Groups                      56               56                   0
  **Total**                **12,780**       **12,349**             **431**

All 12 datasets had a `SUCCESS` status in the load audit.

### 5.1 Unmatched company-reference exceptions

The 431 exception records were not loaded into the relational child
tables because their company references did not match a record in the
companies master table. They were recorded as loading exceptions.

  Dataset              Exception Records
  ------------------ -------------------
  Documents                          128
  Profit and Loss                     99
  Cash Flow                           89
  Balance Sheet                       85
  Financial Ratios                    24
  Analysis                             4
  Pros and Cons                        2
  **Total**                      **431**

These are known referential-integrity exceptions. Their presence alone
does not indicate a loader defect.

## 6. Final Data Reconciliation

The existing `db/verify_data_loading.py` script was executed.

  Reconciliation Metric        Records
  -------------------------- ---------
  Total staging records         12,780
  Company master records            92
  Child source records          12,688
  Valid child records           12,257
  Unmatched child records          431
  Total relational records      12,349

The reconciliation equation was:

`12,780 = 92 + 12,257 + 431`

**Result: PASS**

All staging records were accounted for as company master records, valid
relational child records, or unmatched child records.

## 7. Database Integrity Verification

The existing `db/verify_database_integrity.py` script was executed.

### 7.1 Primary key integrity

All 12 relational tables passed the primary key checks:

-   Zero NULL IDs.
-   Zero duplicate ID groups.

**Result: PASS**

### 7.2 SQLite structural integrity

SQLite returned `ok` for the database integrity check.

**Result: PASS**

### 7.3 Foreign key integrity

The verification script reported no foreign key violations.

**Result: PASS**

## 8. Loader Bug Assessment

The following evidence was reviewed:

-   All 12 datasets had `SUCCESS` status in the load audit.
-   Data reconciliation passed.
-   All 12 tables passed primary key checks.
-   SQLite structural integrity passed.
-   No foreign key violations were found.
-   The five-company financial coverage review found no company with
    fewer than five periods in the reviewed datasets.
-   All five companies passed monthly stock-price validation.

No loader bug was identified from the Day 6 checks. Therefore, no loader
modification or additional data reload was performed.

The 431 unmatched company-reference records remain documented as
exceptions and should be handled separately if the company master or
source mappings are corrected in a future data-quality task.

## 9. Generated Day 6 Reports

The following reports were generated:

  ---------------------------------------------------------------------------------
  File                                          Description
  --------------------------------------------- -----------------------------------
  `reports/day6_review_companies.csv`           The five randomly selected
                                                companies

  `reports/day6_year_coverage.csv`              Financial and document year
                                                coverage

  `reports/day6_stock_price_coverage.csv`       Stock-price record and date
                                                coverage

  `reports/day6_monthly_stock_validation.csv`   Distinct-date and distinct-month
                                                validation
  ---------------------------------------------------------------------------------

## 10. Conclusion

Day 6 data coverage and validation activities were completed.

All five sampled companies had at least five periods in every reviewed
dataset. All five also passed the monthly stock-price validation, with
60 records, 60 distinct dates, and 60 distinct months each.

The full database passed data reconciliation, primary key integrity,
SQLite structural integrity, and foreign key integrity checks. The load
audit showed successful processing for all 12 datasets. The 431
unmatched company-reference records were recorded as exceptions rather
than loaded as invalid relationships.

No loader defect requiring correction was identified, so the loader was
not modified and the data was not reloaded during Day 6.
