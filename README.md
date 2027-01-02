# Nifty 100 Financial Intelligence Platform

A data engineering, financial analytics, and interactive dashboard platform for analyzing fundamental and market data across 92 companies in the Nifty 100 universe.

**Project Status:** Completed (Sprints 1–6, Days 1–45) — 20/20 Acceptance Gates Passed & Signed Off

---

## 1. Project Overview

The Nifty 100 Financial Intelligence Platform consolidates company metadata, financial statements (P&L, Balance Sheet, Cash Flow), market capitalization multiples, historical stock prices, computed financial ratios, screener presets, peer percentile rankings, and an 8-screen interactive Streamlit dashboard backed by SQLite.

The project is executed in weekly sprints covering ETL foundations, financial ratio computation, screening and peer benchmarking, interactive visualization and valuation analytics, and upcoming NLP/PDF reporting and REST API layers.

## 2. Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.11+ |
| Data Processing | Pandas, NumPy, OpenPyXL, PyYAML |
| Database | SQLite (`db/nifty100.db`) |
| Dashboard & Visualization | Streamlit, Plotly |
| Testing | Pytest |
| Development Environment | PyCharm, Git, GitHub |

## 3. Project Structure

```text
N100-Financial-Intelligence-Platform/
│
├── config/
│   ├── peer_groups.yaml
│   ├── preset_config.yaml
│   └── screener_config.yaml
│
├── data/
│   ├── raw/                        # Core & supplementary Excel workbooks
│   └── processed/                  # Standardized CSV outputs
│
├── db/
│   ├── nifty100.db                 # Primary SQLite database
│   ├── schema.sql                  # Relational database schema
│   ├── schema.py
│   └── load_data.py
│
├── notebooks/
│   └── exploratory_queries.sql
│
├── output/
│   ├── load_audit.csv
│   ├── validation_failures.csv
│   ├── capital_allocation.csv
│   ├── screener_output.xlsx        # 6 screener presets (Sprint 3)
│   ├── peer_comparison.xlsx        # 11 peer groups (Sprint 3)
│   ├── valuation_summary.xlsx      # 92 companies with valuation flags (Sprint 4)
│   └── valuation_flags.csv         # Caution & Discount flagged subset (Sprint 4)
│
├── reports/
│   ├── radar_charts/               # 92 company radar PNG charts (Sprint 3)
│   ├── sprint1_retrospective.md
│   ├── sprint2_final_review.md
│   ├── sprint3_retrospective.md
│   ├── sprint4_day26_valuation.md
│   ├── dashboard_qa.md
│   └── sprint4_retrospective.md
│
├── scripts/                        # Batch generation & validation scripts
│
├── src/
│   ├── analytics/
│   │   ├── cagr.py
│   │   ├── cashflow_kpis.py
│   │   ├── edge_cases.py
│   │   ├── peer.py
│   │   ├── ratios.py
│   │   └── valuation.py            # Sprint 4 Day 26 valuation engine
│   ├── dashboard/
│   │   ├── app.py                  # Streamlit multi-page entrypoint
│   │   ├── utils/
│   │   │   └── db.py               # Cached SQLite data loader (@st.cache_data)
│   │   └── pages/
│   │       ├── 01_home.py          # Home / Market Overview
│   │       ├── 02_profile.py       # Company Profile
│   │       ├── 03_screener.py      # Stock Screener
│   │       ├── 04_peers.py         # Peer Comparison
│   │       ├── 05_trends.py        # Trend Analysis
│   │       ├── 06_sectors.py       # Sector Analysis
│   │       ├── 07_capital.py       # Capital Allocation Map
│   │       └── 08_reports.py       # Annual Reports & Downloads
│   ├── etl/
│   │   ├── deduplicator.py
│   │   ├── loader.py
│   │   ├── normaliser.py
│   │   └── validator.py
│   └── screener/
│       ├── engine.py
│       ├── historical_metrics.py
│       ├── presets.py
│       └── scoring.py
│
├── tests/                          # Automated unit & integration tests (227 passed)
├── Makefile
├── requirements.txt
└── README.md
```

## 4. Development Progress

| Sprint | Days | Focus Area | Key Deliverables | Status |
|---|---|---|---|---|
| **Sprint 1** | Days 1–7 | Data Foundation & ETL | `db/nifty100.db`, `db/schema.sql`, `load_audit.csv`, `validation_failures.csv`, `exploratory_queries.sql` | Completed |
| **Sprint 2** | Days 8–14 | Financial Ratio Engine | `financial_ratios` table (1,189 rows), `capital_allocation.csv`, profitability/leverage/CAGR/cash-flow KPIs | Completed |
| **Sprint 3** | Days 15–21 | Screener & Peer Comparison | `screener_config.yaml`, `output/screener_output.xlsx`, `output/peer_comparison.xlsx`, `reports/radar_charts/` (92 PNGs) | Completed |
| **Sprint 4** | Days 22–28 | Dashboard & Valuation Module | 8-screen Streamlit app, `src/analytics/valuation.py`, `output/valuation_summary.xlsx`, `output/valuation_flags.csv`, `reports/dashboard_qa.md` | Completed |
| **Sprint 5** | Days 29–35 | Intelligence, NLP & PDF Reports | `src/nlp/parser.py`, `src/nlp/pros_cons_generator.py`, `cashflow_intelligence.xlsx`, `distress_alerts.csv`, 92 tearsheets, 10 sector PDFs, `portfolio_summary.pdf` | Completed |
| **Sprint 6** | Days 36–45 | Clustering, FastAPI & Final QA | `cluster_labels.csv`, `correlation_heatmap.png`, 16-endpoint FastAPI (`src/api/`), `openapi.json`, `pytest_report.html` (282 passed), `analyst_guide.pdf`, `acceptance_checklist.pdf` | Completed |

## 5. Setup and Installation

### Prerequisites

- Python 3.11 or later
- Git

### Clone and Install

```bash
git clone https://github.com/Parul077/N100-Financial-Intelligence-Platform.git
cd N100-Financial-Intelligence-Platform
python -m venv venv
```

Activate the virtual environment:

**Windows PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
source venv/bin/activate
```

Install dependencies:
```bash
pip install -r requirements.txt
```

## 6. Running the Interactive Dashboard (Sprint 4)

Launch the 8-screen Streamlit dashboard locally:

```bash
streamlit run src/dashboard/app.py
```

Or using Make:

```bash
make dashboard
```

The application opens at `http://localhost:8501` with wide layout and sidebar navigation expanded by default. All SQLite queries are cached with `@st.cache_data(ttl=600)` in `src/dashboard/utils/db.py`.

### Dashboard Screens (8 Pages)

| # | Screen | File | Description |
|---|---|---|---|
| 1 | **Home** | `pages/01_home.py` | Nifty 100 market overview with sidebar year selector (2019–2024), 6 summary KPI tiles (Average ROE, Median P/E, Median D/E, Total Companies, Median Revenue CAGR 5Y, Debt-Free count), sector breakdown donut chart, and Top 5 companies by composite quality score. |
| 2 | **Company Profile** | `pages/02_profile.py` | Searchable ticker/name dropdown showing company card, external links, 6 KPI tiles (ROE, ROCE, NPM, D/E, Revenue CAGR 5Y, FCF), 10-year Revenue vs Net Profit grouped bar chart, dual-axis ROE/ROCE line chart, and Strengths/Risks badges. Handles missing balance-sheet and partial-history companies gracefully. |
| 3 | **Stock Screener** | `pages/03_screener.py` | Interactive filter engine with 6 one-click Sprint 3 presets (Quality, Value, Growth, Dividend, Debt-Free, Turnaround), 10 optional threshold sliders, live result count, formatted table, and UTF-8 CSV download. |
| 4 | **Peer Comparison** | `pages/04_peers.py` | Dropdown for all 11 peer groups, interactive Plotly `Scatterpolar` radar chart comparing company percentiles against peer-group averages, benchmark highlight indicator, raw metric comparison table, and percentile ranking table. |
| 5 | **Trend Analysis** | `pages/05_trends.py` | Company-level historical analysis with reporting year selector, KPI snapshot, dual-axis Revenue vs Net Profit trend chart, ROE vs ROCE trend chart, partial-history notices, and CSV export. |
| 6 | **Sector Analysis** | `pages/06_sectors.py` | Cross-sector analytics by year showing sector count donut, horizontal Median ROE bar chart, grouped profitability and valuation comparisons, full sector summary table, and CSV download. |
| 7 | **Capital Allocation** | `pages/07_capital.py` | Cash-flow composition bar chart (Operating, Investing, Financing), historical cash-flow trend lines including Free Cash Flow, quality indicators (CapEx Intensity, FCF Conversion, CFO Quality Score, Capital Allocation Pattern), and CSV export. |
| 8 | **Annual Reports** | `pages/08_reports.py` | Company website/NSE/BSE links, clickable annual report links with graceful handling for missing or non-HTTP references, tabbed previews of P&L/BS/CF/Ratios, multi-sheet Excel workbook download, and individual CSV downloads. |

> **Simulated Data Notice:** `data/raw/stock_prices.xlsx` and `data/raw/market_cap.xlsx` (including `P/E`, `P/B`, `EV/EBITDA`, `market_cap_crore`, and `dividend_yield_pct`) are **SIMULATED** datasets for analytical demonstration and are labelled accordingly across the dashboard and valuation exports.

## 7. Running the Valuation Module (Sprint 4 — Day 26)

Generate `output/valuation_summary.xlsx` (92 companies, 4 worksheets) and `output/valuation_flags.csv` (44 `Caution` / `Discount` flagged companies):

```bash
python -m src.analytics.valuation
```

Or using Make:

```bash
make valuation
```

Overvaluation classification rules:
- **Caution:** `P/E > sector_median_PE × 1.5` (14 companies)
- **Discount:** `P/E < sector_median_PE × 0.7` (30 companies)
- **Fair:** within `0.7×` to `1.5×` of sector median (48 companies)

## 8. Running the REST API & Automated PDF Reports (Sprints 5–6)

Start the 16-endpoint FastAPI server locally:

```bash
uvicorn src.api.main:app --port 8000
```

Or using Make:

```bash
make api
```

Open interactive OpenAPI docs at `http://localhost:8000/docs` or import [docs/postman_collection.json](docs/postman_collection.json) into Postman.

Generate all automated PDF reports (`92` company tearsheets, `10` sector reports, `92`-page portfolio summary):

```bash
make report
```

See [docs/analyst_guide.pdf](docs/analyst_guide.pdf) (10 pages) for complete analyst workflows, `curl` examples, and troubleshooting.

## 9. Testing

Run the full automated test suite and generate `reports/pytest_report.html`:

```bash
make test
```

Latest result: **282 passed** (0 failures).

## 10. Sprint Reports & Documentation

- [Analyst User Guide (PDF)](docs/analyst_guide.pdf)
- [Acceptance Checklist & Sign-Off (PDF)](docs/acceptance_checklist.pdf)
- [Sprint 1 — Retrospective](reports/sprint1_retrospective.md)
- [Sprint 2 — Final Review](reports/sprint2_final_review.md)
- [Sprint 3 — Retrospective](reports/sprint3_retrospective.md)
- [Sprint 4 — Retrospective](reports/sprint4_retrospective.md)
- [Sprint 5 — Retrospective](reports/sprint5_retrospective.md)
- [Sprint 6 — Retrospective](reports/sprint6_retrospective.md)

*Individual day-by-day implementation, validation, and QA logs are available inside [`reports/`](reports/).*

## 11. Project Repository

**GitHub:** [N100 Financial Intelligence Platform](https://github.com/Parul077/N100-Financial-Intelligence-Platform)
