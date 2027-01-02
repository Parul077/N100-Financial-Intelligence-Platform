# Sprint 6 — Day 40: Remaining API Endpoints & OpenAPI Export Report

## 1. Objective

Implement the remaining 8 FastAPI endpoints under `/api/v1` (bringing the REST API to all **16 endpoints**) and export `docs/openapi.json` and `docs/postman_collection.json`.

## 2. Implemented Endpoints

| # | Endpoint | Description | Status Codes |
|---:|---|---|---|
| 9 | `GET /api/v1/screener` | Multi-criteria screener (`min_roe`, `max_de`, `min_fcf`, `sector`, `min_rev_cagr_5yr`, `min_pat_cagr_5yr`, `max_pe`) | `200`, `400` |
| 10 | `GET /api/v1/sectors` | All sectors with company count & median ROE/ROCE/P/E/D/E | `200` |
| 11 | `GET /api/v1/sectors/{sector}/companies` | All companies in sector with 8 key KPIs | `200`, `404` |
| 12 | `GET /api/v1/peers/{group_name}` | All companies in peer group with percentile ranks | `200`, `404` |
| 13 | `GET /api/v1/companies/{ticker}/peers/compare` | 8-axis radar data: company vs peer avg vs benchmark | `200`, `404` |
| 14 | `GET /api/v1/market-cap/{ticker}` | Historical valuation multiples (`2019–2024`, `SIMULATED`) | `200`, `404` |
| 15 | `GET /api/v1/portfolio/stats` | P10–P90, Mean, Std across 10 core KPIs for 92 companies | `200` |
| 16 | `GET /api/v1/companies/{ticker}/documents` | Annual report URLs with `is_url_valid` boolean flag | `200`, `404` |

## 3. Verification & Exports

- `docs/openapi.json`: Exported OpenAPI 3.0 spec covering all **16 endpoints**.
- `docs/postman_collection.json`: Exported Postman Collection v2.1 covering all **16 endpoints**.
- `pytest tests/api/ -v`: **11 passed** (`test_health.py` + `test_companies.py` + `test_endpoints.py`).

**Day 40 Status: COMPLETED**
