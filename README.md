# Nifty 100 Financial Intelligence Platform

A data engineering and financial analytics project focused on organizing, processing, validating, and analyzing financial and stock market data for companies in the Nifty 100 universe.

**Project Status:** 🚧 In Development

---

## 1. Project Overview

The Nifty 100 Financial Intelligence Platform aims to build a structured financial data platform that brings together company information, financial statements, market capitalization, stock prices, financial ratios, and other relevant datasets.

The project follows a sprint-based development approach, with each sprint focusing on specific stages of data preparation, processing, database implementation, validation, and financial analysis.

The initial development phase focuses on building a reliable data foundation for subsequent analytical features.

## 2. Project Objectives

- Collect and organize financial datasets for Nifty 100 companies.
- Process and standardize raw financial data.
- Identify and investigate duplicate and inconsistent records.
- Reconcile company identifiers across datasets.
- Build a structured relational database.
- Validate data quality and database integrity.
- Establish a reliable foundation for financial analysis.

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Data Processing | Pandas |
| Database | SQLite |
| Testing | Pytest |
| Data Storage | CSV, Excel |
| Development Environment | PyCharm, Git, GitHub |

## 4. Project Structure

```text
N100-Financial-Intelligence-Platform/
│
├── data/
│   └── processed/
│
├── db/
│   ├── schema.py
│   ├── load_data.py
│   ├── verify_schema.py
│   └── verification scripts
│
├── output/
│
├── reports/
│
├── src/
│   └── etl/
│       ├── deduplicator.py
│       ├── loader.py
│       ├── normaliser.py
│       └── validator.py
│
├── tests/
│   └── etl/
│
├── requirements.txt
├── Makefile
├── process_raw_data.py
└── README.md
```

*Note: The structure will evolve as additional sprints and features are implemented.*

## 5. Development Progress

### Sprint 1 – Data Engineering Foundation

**Status: Days 1–6 Completed**

The first sprint focused on understanding the datasets, processing financial information, investigating data quality issues, implementing the database, and validating the loaded data.

| Day | Development Focus | Status |
|---|---|---|
| Day 1 | Initial project setup and dataset exploration | Completed |
| Day 2 | Data processing and standardization | Completed |
| Day 3 | Data quality checks and duplicate investigation | Completed |
| Day 4 | Company ID reconciliation and data validation | Completed |
| Day 5 | Relational database implementation and full data loading | Completed |
| Day 6 | Data coverage review, stock price validation, and database integrity checks | Completed |

### Key outcomes from Sprint 1

- Processed 12 financial and company-related datasets.
- Loaded data for 92 companies into the database.
- Implemented ETL components for normalization, deduplication, validation, and loading.
- Investigated duplicate records and company identifier inconsistencies.
- Implemented relational database tables and data loading workflows.
- Verified database integrity and foreign key relationships.
- Reviewed financial data coverage and historical stock price availability.

### Validation results

| Validation | Result |
|---|---|
| Staging records | 12,780 |
| Relational records | 12,349 |
| Valid child records | 12,257 |
| Unmatched child records | 431 |
| Companies loaded | 92 |
| SQLite integrity check | Passed |
| Foreign key violations | 0 |
| NULL IDs and duplicate ID groups | 0 across all 12 tables |

Additional coverage and validation details are documented in `reports/day6_data_coverage_and_validation.md`.

## 6. Repository Contents

- `data/processed/` – Processed financial and company datasets.
- `src/etl/` – ETL modules for data normalization, deduplication, validation, and loading.
- `db/` – Database schema, loading, and verification scripts.
- `tests/` – Automated tests for ETL components.
- `output/` – Data investigation and reconciliation outputs.
- `reports/` – Sprint reports, validation summaries, and investigation findings.

## 7. Setup and Installation

### Prerequisites

- Python 3.11 or later
- Git
- PyCharm or another Python IDE

### Clone the repository

```bash
git clone https://github.com/Parul077/N100-Financial-Intelligence-Platform.git
cd N100-Financial-Intelligence-Platform
```

### Create a virtual environment

```bash
python -m venv venv
```

### Activate the environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements.txt
```

## 8. Testing

The project uses Pytest for testing ETL components.

Run the test suite using:

```bash
pytest
```

## 9. Future Development

The platform is being developed incrementally through multiple sprints.

Planned development areas include:

- Further financial data analysis.
- Company-level financial insights.
- Comparative financial analysis.
- Stock market trend analysis.
- Additional analytical and reporting capabilities.

These features will be documented as they are implemented and validated.

## 10. Project Repository

**GitHub:** [N100 Financial Intelligence Platform](https://github.com/Parul077/N100-Financial-Intelligence-Platform)

---

*This README represents the initial development stage of the project and will be updated as subsequent sprints are completed.*
