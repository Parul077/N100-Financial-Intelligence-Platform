# Sprint 5 — Day 29: NLP Analysis Text Parser Report

## 1. Objective

Implement `src/nlp/parser.py` to parse text-formatted growth and return metrics from `data/raw/analysis.xlsx` (`header=1`), log non-matching entries to `output/parse_failures.csv`, and cross-validate parsed CAGR figures against the Sprint 2 Ratio Engine (flagging divergences `> 5%`).

## 2. Scope and Parsing Rules

- **Source file:** `data/raw/analysis.xlsx` (`header=1`, 20 rows × 4 target fields = **80 text entries**).
- **Companies covered:** `HDFCBANK`, `INFY`, `SBILIFE`, `TCS` (in `companies` table) and `WIPRO` (orphan ticker — not in `companies` master table).
- **Target fields:** `compounded_sales_growth`, `compounded_profit_growth`, `stock_price_cagr`, `roe`.
- **Regex pattern:** `r"(\d+)\s*Years?:?\s*(-?[\d.]+)%"` (case-insensitive).
  - Extends the spec pattern `(\d+)\s*Years?:?\s*([\d.]+)%` with optional `-?` to capture real negative returns (`3 Years: -1%` for `WIPRO`, `1 Year: -2%` for `SBILIFE`).
  - Handles optional colon (`5 Years          14%` for `SBILIFE`) and singular/plural `Year`/`Years`.
  - Non-numeric period labels (`TTM:` and `Last Year:`) are intentionally logged to `output/parse_failures.csv` instead of coercing them silently.

## 3. Summary Results

| Metric | Count |
|---|---:|
| Total text entries processed | 80 |
| Successfully parsed (`output/analysis_parsed.csv`) | 65 |
| Parse failures (`output/parse_failures.csv`) | 15 |
| Cross-validation rows (`output/analysis_cross_validation.csv`) | 65 |
| CAGR comparisons within `±5%` (`OK`) | 23 |
| CAGR divergence `> 5%` (`REVIEW_REQUIRED`) | 1 |
| Display-only entries (`stock_price_cagr`, `roe`) | 28 |
| Orphan company entries (`WIPRO`) | 13 |

### Parse Failures Breakdown (15 Entries)

All 15 unparsed entries are non-numeric period labels across the 5 companies (3 per company):
- `compounded_sales_growth`: `TTM: <X>%` (5 entries)
- `compounded_profit_growth`: `TTM: <X>%` (5 entries)
- `roe`: `Last Year: <X>%` (5 entries)

## 4. Cross-Validation Findings (Parsed vs Ratio Engine)

23 of 24 comparable Revenue/PAT CAGR entries (3yr, 5yr, 10yr across `HDFCBANK`, `INFY`, `SBILIFE`, `TCS`) agree within **`0.05%` to `1.37%`**.

### Flagged Divergence (`> 5%`)

| Company | Metric | Period | Parsed (`analysis.xlsx`) | Computed (Ratio Engine) | Divergence | Status |
|---|---|---:|---:|---:|---:|---|
| **`INFY`** | `compounded_sales_growth` | 3 yr | **5.00%** | **15.22%** | **-10.22%** | **`REVIEW_REQUIRED`** |

**Interpretation:** `INFY`'s 3-year sales growth in `analysis.xlsx` reads `3 Years: 5%`, while `profitandloss.sales` from 2021 to 2024 computes a 3-year CAGR of `15.22%`. All other 23 entries match closely, strongly suggesting a likely source typo (`15%` → `5%`) in `analysis.xlsx`. Source data was left unmodified per project policy.

## 5. Deliverables

- `src/nlp/__init__.py`
- `src/nlp/parser.py` — Regex parser, failure logger, and Ratio Engine CAGR cross-validator.
- `output/analysis_parsed.csv` — 65 rows (`company_id, metric_type, period_years, value_pct`).
- `output/parse_failures.csv` — 15 non-matching rows with diagnostic reasons and `in_companies_table` flag.
- `output/analysis_cross_validation.csv` — 65 rows with benchmark sources, divergence, and `> 5%` review flags.
- `tests/nlp/test_parser.py` — Unit and output validation tests.
- `reports/sprint5_day29_analysis_parser.md` — This report.

## 6. How to Re-Run

```bash
python -m src.nlp.parser
```

**Day 29 Status: COMPLETED**
