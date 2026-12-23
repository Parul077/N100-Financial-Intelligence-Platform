# Sprint 3 — Day 18: Peer Percentile Rankings

**Project:** Nifty 100 Financial Intelligence Platform  
**Sprint:** Sprint 3 — Advanced Screener & Peer Analytics  
**Day:** 18  
**Status:** Completed

---

## 1. Objective

Implement a peer percentile ranking engine to compare companies against their assigned industry peers across 10 financial metrics and 11 peer groups.

The engine uses the original Excel peer-group mapping, calculates percentile rankings using SQLite window functions, and stores the results in the `peer_percentiles` table.

## 2. Peer Group Mapping

Source file: `data/raw/peer_groups.xlsx`

- Total peer groups: 11
- Total company assignments: 56
- Unique companies: 56
- Duplicate company assignments: 0
- Missing mapping values: 0
- Benchmark companies: 11

### Peer groups

1. Automobiles
2. Consumer Finance
3. FMCG
4. IT Services
5. Life Insurance
6. Oil & Gas
7. Pharmaceuticals
8. Power & Utilities
9. Private Banks
10. Public Sector Banks
11. Steel

All 56 Excel assignments were matched to the financial database.

A further 36 companies in the financial database do not have assignments in the original Excel mapping. These companies are reported as **"No peer group assigned"** and do not cause the calculation to fail.

## 3. Financial Metrics Ranked

The engine calculates percentile rankings for the following 10 metrics:

| Metric | Database Column | Ranking Direction |
|---|---|---|
| Return on Equity | `return_on_equity_pct` | Higher is better |
| Return on Capital Employed | `roce_percentage` | Higher is better |
| Net Profit Margin | `net_profit_margin_pct` | Higher is better |
| Debt-to-Equity | `debt_to_equity` | Lower is better |
| Free Cash Flow | `free_cash_flow_cr` | Higher is better |
| PAT CAGR 5yr | `pat_cagr_5yr` | Higher is better |
| Revenue CAGR 5yr | `revenue_cagr_5yr` | Higher is better |
| EPS CAGR 5yr | `eps_cagr_5yr` | Higher is better |
| Interest Coverage | `interest_coverage` | Higher is better |
| Asset Turnover | `asset_turnover` | Higher is better |

## 4. Percentile Calculation Methodology

SQLite's `PERCENT_RANK()` window function is used to calculate rankings separately for each peer group, metric, and reporting year.

The calculation follows:

\[
PERCENT\_RANK =
\frac{Rank - 1}{N - 1}
\]

Where:

- `Rank` is the ranking position of the company.
- `N` is the number of valid observations in the peer group for that metric and reporting year.

For Debt-to-Equity, the percentile is inverted:

\[
DE\ Percentile = 1 - PERCENT\_RANK
\]

This ensures that companies with lower debt-to-equity ratios receive higher percentile scores.

Percentile values are stored on a scale of 0 to 1.

Missing metric values are excluded from ranking calculations.

Exact duplicate observations are collapsed. Conflicting observations for the same company, metric, and reporting period are excluded from ranking to prevent ambiguous results.

## 5. SQLite Database Integration

The `peer_percentiles` table was populated successfully.

### Table schema

| Column | Data Type | Description |
|---|---|---|
| company_id | TEXT | Company identifier |
| peer_group_name | TEXT | Assigned peer group |
| metric | TEXT | Financial metric |
| value | REAL | Actual metric value |
| percentile_rank | REAL | Calculated percentile |
| year | TEXT | Reporting period |

Composite primary key:

`company_id, peer_group_name, metric, year`

### Database results

- Total records inserted: **5,547**
- Distinct peer groups: **11**
- Distinct financial metrics: **10**
- Reporting periods represented: **27**
- Duplicate output keys: **0**
- Invalid percentile values: **0**

The previous Day 17 peer percentile table was preserved as:

`peer_percentiles_day17_backup`

A pre-load database backup was also created:

`db/nifty100_day18_preload_backup.db`

## 6. Metric Coverage

| Metric | Records | Companies |
|---|---:|---:|
| Asset Turnover | 646 | 55 |
| Debt-to-Equity | 646 | 55 |
| EPS CAGR 5yr | 321 | 53 |
| Free Cash Flow | 656 | 56 |
| Interest Coverage | 631 | 55 |
| Net Profit Margin | 658 | 56 |
| PAT CAGR 5yr | 325 | 54 |
| Return on Equity | 646 | 55 |
| Revenue CAGR 5yr | 372 | 56 |
| ROCE | 646 | 55 |
| **Total** | **5,547** | — |

Differences in record counts reflect missing financial observations across reporting periods.

## 7. Validation and Testing

### Functional validation

- Confirmed all 10 required metrics are present.
- Confirmed all 11 peer groups are represented.
- Confirmed all 56 Excel company assignments are unique.
- Confirmed unassigned companies are reported without raising errors.
- Confirmed percentile values remain within the 0–1 range.
- Confirmed no duplicate company/group/metric/year output keys.
- Confirmed D/E inverse ranking using Private Banks data for March 2024.

### D/E ranking spot check

| Company | D/E | Percentile |
|---|---:|---:|
| KOTAKBANK | 4.0037 | 1.00 |
| ICICIBANK | 6.4456 | 0.75 |
| HDFCBANK | 6.8088 | 0.50 |
| INDUSINDBK | 6.8857 | 0.25 |
| AXISBANK | 8.2491 | 0.00 |

The results confirm that lower D/E receives a higher percentile ranking.

### Automated tests

- Day 18 peer ranking tests: 11 passed.
- Legacy Day 17 peer analytics tests: 6 passed.
- Full project regression suite: all test cases passed.

Backward compatibility was maintained so that the original Day 17 DataFrame-based peer percentile API continues to work alongside the new Day 18 SQLite implementation.

## 8. Known Limitations and Data Considerations

1. **Incomplete peer mapping:** The original Excel workbook covers 56 companies. The remaining 36 companies are not assigned to any peer group.
2. **Historical ROCE:** The database stores current ROCE at company level rather than historical ROCE by reporting period. Consequently, the available current ROCE value is used for historical peer-period calculations. These values should not be interpreted as historical ROCE observations.
3. **Missing financial metrics:** Companies with missing metric values are excluded from the corresponding ranking rather than assigned artificial values.
4. **Small peer groups:** Historical periods with only one valid observation can produce a percentile of 0 under SQLite's `PERCENT_RANK()` definition.

## 9. Files Created or Updated

- `src/analytics/peer.py` — Peer mapping, percentile calculation, SQLite integration, and legacy API compatibility.
- `tests/analytics/test_peer_day18.py` — Day 18 functional and ranking tests.
- `reports/sprint3_day18_peer_percentile_rankings.md` — Day 18 implementation and validation report.
- `db/nifty100.db` — Updated with the Day 18 `peer_percentiles` table.
- `db/nifty100_day18_preload_backup.db` — Pre-load database backup.

## 10. Conclusion

Sprint 3 Day 18 was completed successfully.

The peer percentile ranking engine now compares companies across 10 financial metrics and 11 original Excel-defined peer groups. A total of 5,547 percentile records were successfully populated into SQLite.

The implementation handles missing metrics, unassigned companies, duplicate observations, and inverse Debt-to-Equity ranking. Existing Day 17 functionality remains compatible, and the full project regression suite passed.

**Day 18 Status: COMPLETED**