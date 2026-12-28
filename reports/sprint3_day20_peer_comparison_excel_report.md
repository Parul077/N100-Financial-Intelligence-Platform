# Sprint 3 — Day 20: Peer Comparison Excel Report

## 1. Objective

The objective of Day 20 was to generate a comprehensive Excel-based peer comparison report using the SQLite peer-group mapping established during Day 18.

The report provides company-level financial metrics, peer-relative percentile rankings, benchmark identification, and peer-group median values to support comparative financial analysis.

## 2. Data Source and Scope

The report was generated using the following project resources:

- **Database:** `db/nifty100.db`
- **Peer mapping table:** `peer_groups`
- **Financial data table:** `financial_ratios`
- **Company information table:** `companies`
- **Output workbook:** `output/peer_comparison.xlsx`

The SQLite peer-group mapping was used as the source of truth.

| Item | Count |
|---|---:|
| Assigned companies | 56 |
| Peer groups | 11 |
| Benchmark companies | 11 |
| Unassigned Nifty 100 companies excluded | 36 |

Each peer group contains one designated benchmark company.

## 3. Peer Groups and Benchmark Companies

The workbook contains the following 11 peer-group sheets:

| Peer Group | Companies | Benchmark |
|---|---:|---|
| Automobiles | 7 | MARUTI |
| Consumer Finance | 3 | BAJFINANCE |
| FMCG | 7 | HINDUNILVR |
| IT Services | 5 | TCS |
| Life Insurance | 4 | LICI |
| Oil & Gas | 5 | RELIANCE |
| Pharmaceuticals | 5 | SUNPHARMA |
| Power & Utilities | 7 | NTPC |
| Private Banks | 5 | HDFCBANK |
| Public Sector Banks | 4 | SBIN |
| Steel | 4 | TATASTEEL |
| **Total** | **56** | **11 benchmarks** |

## 4. Financial Metrics Included

Each peer-group sheet contains 20 financial metrics.

### Profitability and Returns
1. Return on Equity (ROE)
2. Return on Capital Employed (ROCE)
3. Net Profit Margin
4. Operating Profit Margin

### Growth Metrics
5. Revenue CAGR (5 Year)
6. PAT CAGR (5 Year)
7. EPS CAGR (5 Year)

### Leverage and Efficiency
8. Debt-to-Equity
9. Interest Coverage
10. Asset Turnover

### Cash Flow and Capital Allocation
11. Free Cash Flow
12. Capital Expenditure (CapEx)
13. Earnings Per Share (EPS)
14. Book Value Per Share
15. Dividend Payout Ratio
16. Total Debt
17. Cash from Operations
18. FCF Conversion
19. CFO Quality Score
20. CapEx Intensity

Each metric has a corresponding percentile column, resulting in 40 metric and percentile columns, in addition to company ID and company name.

## 5. Percentile Ranking Methodology

Percentile rankings were calculated separately within each peer group.

The ranking methodology follows:

\[
PERCENT\_RANK = \frac{RANK - 1}{N - 1} \times 100
\]

Where:

- `RANK` represents the metric rank within the peer group.
- `N` represents the number of valid observations for that metric.
- Tied values receive the minimum rank.
- For metrics where lower values are preferable, the percentile ranking is inverted.

The following interpretation was used for Excel formatting:

| Percentile Range | Colour | Interpretation |
|---|---|---|
| >= 75 | Green | Higher relative percentile |
| 25 to below 75 | Yellow | Middle percentile range |
| <= 25 | Red | Lower relative percentile |

Missing or unavailable metric values were left blank rather than replaced with zero.

## 6. Benchmark and Median Formatting

The workbook includes the following formatting features:

- Benchmark company rows are highlighted in gold/amber.
- Percentile cells use green, yellow, and red fills based on their percentile values.
- A `PEER GROUP MEDIAN` summary row is added at the bottom of every sheet.
- Median values are calculated separately for each metric and its corresponding percentile.
- Header formatting, column widths, borders, and text wrapping improve readability.
- Freeze panes are enabled to keep company identifiers visible while scrolling.
- Auto-filters are enabled for company-level data.

## 7. Data Quality Handling

During workbook generation, conflicting duplicate values were detected for three metrics:

| Metric | Affected Companies |
|---|---:|
| Free Cash Flow | 1 |
| CapEx | 1 |
| Cash from Operations | 1 |

Rather than selecting an arbitrary financial value, the affected metric values were left blank.

This approach preserves data integrity and prevents conflicting source records from being presented as verified financial information.

## 8. Validation Results

A dedicated validation script, `scripts/validate_day20_peer_workbook.py`, was created and executed successfully.

The following checks passed:

| Validation Check | Result |
|---|---|
| Exactly 11 peer-group sheets | PASS |
| Exactly 56 assigned companies | PASS |
| Company membership matches SQLite mapping | PASS |
| Exactly 11 benchmark companies | PASS |
| Benchmark rows highlighted in gold | PASS |
| 20 financial metric columns | PASS |
| 20 percentile columns | PASS |
| Percentile values within 0–100 | PASS |
| All 11 median summary rows verified | PASS |
| No duplicate company IDs within peer groups | PASS |

All 11 peer-group sheets passed individual validation.

**Final validation status: PASSED**

## 9. Deliverables

The following files were created or updated:

| File | Description |
|---|---|
| `scripts/generate_day20_peer_workbook.py` | Generates the peer comparison Excel workbook |
| `scripts/validate_day20_peer_workbook.py` | Validates workbook structure and contents |
| `output/peer_comparison.xlsx` | Final peer comparison Excel report |
| `reports/sprint3_day20_peer_comparison_excel_report.md` | Day 20 implementation and validation report |

## 10. Conclusion

Day 20 successfully completed the peer comparison Excel reporting task.

The final workbook contains 11 peer-group sheets covering 56 assigned companies and 11 benchmark companies. It includes 20 financial metrics, their corresponding percentile rankings, benchmark highlighting, and peer-group median summaries.

All workbook validation checks passed, including SQLite membership verification, percentile range checks, benchmark formatting, and median calculations.

The peer comparison workbook is ready for demonstration to the team lead.

**Day 20 Status: COMPLETED**

## 11. Next Steps — Day 21

The next stage focuses on final testing and Sprint 3 review:

1. Execute the 14 Data Quality rule unit tests.
2. Validate the Quality Compounder preset against its ROE and Debt-to-Equity conditions.
3. Manually verify the top five Quality Compounder companies.
4. Verify ROE percentile ranking within the IT Services peer group.
5. Prepare the Sprint 3 retrospective and demonstrate the final screener and peer comparison workbooks to the team lead.