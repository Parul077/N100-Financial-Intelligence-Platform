# Sprint 3 — Final Validation and Completion Report

**Project:** Nifty 100 Financial Intelligence Platform  
**Sprint:** Sprint 3 — Financial Screener, Composite Scoring, Peer Comparison and Radar Charts  
**Status:** Technically validated; formal team-lead sign-off pending

---

## 1. Sprint Overview

Sprint 3 focused on developing a financial screening and peer-analysis system for Nifty 100 companies. The sprint delivered configurable screening presets, composite quality scoring, peer-group percentile calculations, Excel exports, and company-level radar charts.

The implementation was validated against the project database and the automated test suite.

## 2. Deliverables and Validation

### 2.1 Financial Screener and Presets

Implemented the configurable screener engine in:

- `src/screener/engine.py`
- `config/screener_config.yaml`
- `src/screener/presets.py`

Six screening presets were implemented and validated.

| Preset | Companies | Result |
|---|---:|---|
| Quality Compounder | 21 | PASS |
| Value Pick | 5 | PASS |
| Growth Accelerator | 9 | PASS |
| Dividend Champion | 30 | PASS |
| Low-Debt Blue Chip | 23 | PASS |
| Turnaround Watch | 32 | PASS |

All six presets returned between 5 and 50 companies, satisfying the screening exit criterion.

### 2.2 Composite Quality Scoring

Implemented composite quality scoring with weighted financial metrics, missing-value handling, coverage-based score calculation, and sector-relative normalization.

Actual-data validation covered all 92 companies.

| Metric | Coverage |
|---|---:|
| FCF CAGR (5-year) | 47/92 |
| CFO/PAT quality (5-year) | 87/92 |
| FCF-positive consistency | 87/92 |
| Composite quality score | 79/92 |

**Composite score statistics:**

- Companies evaluated: 92
- Companies with a valid score: 79
- Average score: 53.50
- Minimum score: 15.15
- Maximum score: 78.17
- Average metric coverage: 90.22%

Companies below the minimum scoring coverage threshold were left without a composite score rather than being assigned an artificial zero.

### 2.3 Peer Comparison Excel Workbook

Generated:

`output/peer_comparison.xlsx`

Validation confirmed:

- Exactly 11 worksheets.
- All 11 broad peer groups represented.
- Percentile-based cell formatting.
- Workbook validation passed.

The workbook uses the broad 92-company peer mapping.

### 2.4 SQLite Peer Percentile Table

Implemented peer percentile calculations in:

`src/analytics/peer.py`

Validated the SQLite `peer_percentiles` table.

| Validation | Result |
|---|---:|
| Total records | 5,547 |
| Peer groups | 11 |
| Metrics | 10 |
| Invalid percentile ranks | 0 |
| Duplicate composite keys | 0 |
| Null key records | 0 |

The stored percentile ranks use the range 0–1.

Spot checks were performed for:

- IT Services — 5 companies.
- FMCG — 7 companies.

Both groups contained observations for the expected metrics, and the percentile calculations were checked across reporting periods.

The database uses the detailed 56-company peer mapping from `data/raw/peer_groups.xlsx`, which is distinct from the broader mapping used in the Excel workbook.

### 2.5 Radar Chart Generation

Generated company-level radar charts using:

`scripts/generate_radar_charts.py`

Output directory:

`reports/radar_charts/`

Final validation confirmed:

| Category | Charts |
|---|---:|
| Total company charts | 92 |
| Peer-group reference charts | 56 |
| Nifty 100 reference charts | 36 |
| Missing output files | 0 |
| Extra PNG files | 0 |

Each chart includes the company profile and its corresponding peer-group or Nifty 100 reference profile.

The chart manifest was generated at:

`reports/radar_charts/radar_chart_manifest.csv`

Final radar validation passed.

### 2.6 Screener Excel Export

Generated:

`output/screener_output.xlsx`

The workbook contains six preset-based worksheets with colour-coded screening results.

The six preset results were independently validated against the expected company-count range.

---

## 3. Automated Testing

### 3.1 Data Quality Validator Tests

Test file:

`tests/etl/test_validator.py`

**Result: 22 passed**

The tests cover the numbered DQ rules and additional validation behaviour, including special reporting-period handling.

### 3.2 Composite Scoring Tests

Test file:

`tests/screener/test_scoring.py`

Scoring tests passed, covering:

- Composite score calculation.
- Score range validation.
- Missing-value handling.
- Minimum coverage requirements.
- Sector-relative percentile handling.
- Inverse ranking of debt-to-equity.
- Available-weight coverage calculation.

### 3.3 Peer Analysis Tests

Peer analysis and Day 18 tests passed, covering:

- Higher-is-better and lower-is-better ranking.
- Missing-value exclusion.
- Tied percentile values.
- Peer-group size.
- Percentile range validation.
- Excel mapping validation.
- Unassigned company handling.
- SQLite output schema.
- Duplicate-key prevention.

### 3.4 Full Regression Suite

Final command:

`python -m pytest -v`

**Final result: 219 passed in 6.74 seconds.**

No test failures or collection errors were reported in the final run.

---

## 4. Known Limitations and Data Considerations

1. **Composite score coverage:** 79 of 92 companies have valid composite scores. Companies below the minimum coverage threshold remain unscored.

2. **FCF CAGR availability:** Five-year FCF CAGR is available for 47 companies. Missing or invalid historical observations are not treated as zero.

3. **ROCE data:** The company-level ROCE source is not historical. It should not be interpreted as a separately observed ROCE value for every historical reporting period.

4. **Peer mappings:** The Excel workbook and SQLite peer-percentile table use different peer-group mappings. The workbook uses the broader 92-company classification, while the database uses the detailed 56-company mapping. These are distinct analytical views.

5. **Unassigned companies:** Thirty-six companies are not assigned to the detailed peer mapping and use the Nifty 100 reference for radar charts.

6. **Historical financial data:** Duplicate company-period records and conflicting observations require careful handling. Conflicting values should not be silently averaged or treated as exact duplicates.

These limitations are documented to preserve transparency in the analytical outputs.

---

## 5. Sprint 3 Exit Criteria

| Exit criterion | Status |
|---|---|
| Six presets return 5–50 companies | PASS |
| Peer workbook contains exactly 11 sheets | PASS |
| Peer percentile calculations validated | PASS |
| IT Services and FMCG spot checks | PASS |
| All 14 DQ rule unit tests | PASS — 22 validator tests passed |
| Radar charts generated for 92 companies | PASS |
| Full regression suite | PASS — 219 tests passed |
| Sprint review meeting | Pending confirmation |
| Team-lead sign-off | Pending |

---

## 6. Final Conclusion

The Sprint 3 technical deliverables have been implemented and validated against the available project data and automated tests.

The screener presets, composite scoring implementation, peer comparison workbook, SQLite percentile calculations, and radar chart generation have passed their respective validation checks.

The full regression suite completed with 219 passing tests, and the DQ validator completed with 22 passing tests.

**Technical status: VALIDATED**

No formal approval is claimed until the review and sign-off have been completed.