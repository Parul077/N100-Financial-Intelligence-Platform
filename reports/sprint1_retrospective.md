# Sprint 1 Retrospective
## Nifty 100 Financial Intelligence Platform

**Sprint:** Sprint 1 ? Days 1?7
**Date:** 14 December 2026

## 1. What Went Well

- Successfully collected and organized 12 financial datasets.
- Implemented the ETL workflow and loaded data into SQLite.
- Created 12 staging tables and 12 relational tables.
- Established company-level relationships using foreign keys.
- Completed database integrity and reconciliation checks.
- Created and executed automated data-quality validation rules.
- Achieved 89 passing automated tests.
- Exported the database schema into a reproducible SQL file.
- Created 10 exploratory SQL queries; all 10 executed successfully.
- Documented data-quality exceptions and froze all 12 processed datasets using SHA-256 hashes.

## 2. Challenges Encountered

- Company IDs were unmatched between source datasets and the company master.
- ABB cash flow data contained duplicate company-year records with different values.
- The AGTL versus ATGL discrepancy required source-level investigation.
- Raw and processed datasets continued to contain data-quality violations.
- GitHub and local Git histories diverged during the documentation push.

## 3. What Could Be Improved

- Establish source-level company ID reconciliation before relational loading.
- Investigate duplicate reporting periods before downstream financial analysis.
- Improve validation reporting so that each exception is easier to investigate.
- Separate resolved issues from documented but unresolved exceptions.
- Maintain consistent documentation and Git commits throughout each development day.

## 4. Action Items for Sprint 2

- Carry forward unresolved data-quality exceptions.
- Preserve the frozen processed datasets as the current baseline.
- Avoid silently modifying source financial records.
- Build new functionality on top of the validated relational database.
- Add tests for newly introduced analytical functionality.
- Maintain clear documentation for every new feature.

## 5. Sprint 1 Outcome

Sprint 1 established the data foundation for the Nifty 100 Financial Intelligence Platform.

The database contains 24 tables, including 12 staging tables and 12 relational tables. The project has a reproducible database schema, load audit, exploratory SQL queries, automated tests, and documented data-quality exceptions.

The processed datasets are frozen and their hashes have been verified.

**Outstanding limitation:** Data-quality violations remain. The database integrity checks and automated tests passed, but the overall data-quality status is not a clean PASS.

**Retrospective status:** Documented.
