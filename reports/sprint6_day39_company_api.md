# Sprint 6 — Day 39: Company Data API Endpoints Report

## 1. Objective

Implement the 7 company-level FastAPI endpoints in `src/api/routers/companies.py` under `/api/v1`.

## 2. Implemented Endpoints

| Method & Path | Description | Key Query Params & Status Codes |
|---|---|---|
| `GET /api/v1/companies` | List all 92 companies with `id`, `company_name`, `broad_sector`, `sub_sector`, `roe_pct`, `roce_pct` | `sector`, `market_cap_category`, `search` (`200`) |
| `GET /api/v1/companies/{ticker}` | Full company profile + latest KPIs + sector + pros/cons | `year` (`200`, `404`) |
| `GET /api/v1/companies/{ticker}/pl` | P&L history array | `from_year`, `to_year` in `YYYY-MM` (`200`, `400`, `404`) |
| `GET /api/v1/companies/{ticker}/bs` | Balance Sheet history array | `from_year`, `to_year` in `YYYY-MM` (`200`, `400`, `404`) |
| `GET /api/v1/companies/{ticker}/cashflow` | Cash Flow history array | `from_year`, `to_year` in `YYYY-MM` (`200`, `400`, `404`) |
| `GET /api/v1/companies/{ticker}/ratios` | All computed KPIs per year (`>= 10` years for `TCS`) | `year` (`200`, `404`) |
| `GET /api/v1/companies/{ticker}/tearsheet` | Binary PDF download (`application/pdf`) | `200`, `404` |

## 3. Verification

- `pytest tests/api/ -v`: **6 passed** (4 new company endpoint tests + 2 health/OpenAPI tests).

**Day 39 Status: COMPLETED**
