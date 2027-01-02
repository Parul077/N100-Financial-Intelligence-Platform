# Sprint 6 — Day 37: Cluster Profiling & Statistics Report

## 1. Objective

Profile the 5 KMeans clusters (`output/cluster_profiles.csv`), generate the 10-KPI Pearson correlation matrix heatmap (`reports/correlation_heatmap.png`), detect sector-level statistical outliers (`|Z| > 3` in `output/outlier_report.csv`), and compute universe percentile distributions (`output/portfolio_stats.csv`).

## 2. Cluster Profiles (Mean & Median)

| ID | Archetype Name | Count | Median ROE (%) | Median D/E | Median Rev CAGR 5Y (%) | Median FCF CAGR 5Y (%) | Median OPM (%) | Key Observation |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| `0` | High-Quality Compounders | 46 | 17.32 | 0.13 | 8.95 | 11.57 | 21.50 | Low leverage, strong cash generation |
| `1` | Value Cyclicals & Steady | 31 | 15.12 | 0.43 | 16.85 | 7.20 | 18.00 | Moderate leverage, solid top-line growth |
| `2` | High-ROE / Outlier Compounders | 2 | 4,280.32 | 0.56 | 9.73 | 37.79 | 28.50 | `BEL`, `HAL` (extreme ROE scale anomaly) |
| `3` | Emerging High-Growth | 1 | 14.34 | 6.81 | 21.95 | -7.36 | -44,685.00 | `HDFCBANK` (bank OPM sign/scale anomaly) |
| `4` | Leveraged / Financial Titans | 12 | 17.09 | 6.87 | 17.83 | -7.36 | 100.50 | Banks/NBFCs & capital-intensive utilities |

## 3. Correlation Heatmap, Outlier Detection & Portfolio Stats

- **`reports/correlation_heatmap.png`:** Annotated Pearson correlation heatmap across 10 core KPIs (`ROE`, `ROCE`, `NPM`, `OPM`, `D/E`, `ICR`, `Asset Turnover`, `FCF`, `Rev CAGR 5Y`, `PAT CAGR 5Y`).
- **`output/outlier_report.csv`:** **12 sector-level outlier flags** (`|Z| > 3.0`), surfacing:
  - `BAJAJHLDNG` (`NPM = 432.73%`, `Z = +4.50`; `ICR = 3,764.5`, `Z = +3.59`)
  - `PNB` (`Asset Turnover = 1.507`, `Z = +4.23`; `ROE = 61.32%`, `Z = +3.25`)
  - `LICI` (`ROCE = 63.79%`, `Z = +4.21`)
  - `HDFCBANK` (`OPM = -44,685.0`, `Z = -3.62`)
  - `INDIGO` (`Asset Turnover = 56.39`, `Z = +3.47`; `ROE = 892.57%`, `Z = +3.47`; `OPM = 16,331.0`, `Z = +3.30`)
  - `ADANIGREEN` (`ROCE = 96.50%`, `Z = +3.25`)
- **`output/portfolio_stats.csv`:** Full `P10`, `P25`, `P50`, `P75`, `P90`, `Mean`, `Std` table across all 10 KPIs (e.g., median `ROE = 16.72%`, median `ROCE = 16.50%`, median `D/E = 0.435`, median `Rev CAGR 5Y = 12.03%`).

## 4. Deliverables

- `src/analytics/statistics.py`
- `output/cluster_profiles.csv`
- `reports/correlation_heatmap.png`
- `output/outlier_report.csv`
- `output/portfolio_stats.csv`
- `tests/analytics/test_statistics.py` (3 passed)
- `reports/sprint6_day37_statistics.md`

**Day 37 Status: COMPLETED**
