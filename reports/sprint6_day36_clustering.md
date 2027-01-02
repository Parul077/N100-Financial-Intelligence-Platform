# Sprint 6 — Day 36: KMeans Clustering Report

## 1. Objective

Implement `src/analytics/clustering.py` using `scikit-learn` (`StandardScaler` + `KMeans(n_clusters=5, random_state=42)`) across all 92 Nifty 100 companies, generate the elbow plot (`reports/elbow_plot.png`) for `k = 2..10`, and export `output/cluster_labels.csv`.

## 2. Pipeline Summary

- **5 Clustering Features:** `return_on_equity_pct`, `debt_to_equity`, `revenue_cagr_5yr`, `fcf_cagr_5yr`, `operating_profit_margin_pct`.
- **Imputation:** Missing values imputed using `broad_sector` median (falling back to universe median if an entire sector lacks a feature).
- **Scaling:** `StandardScaler` (zero mean, unit variance).
- **Clustering:** `KMeans(n_clusters=5, random_state=42, n_init="auto")`.

## 3. Cluster Distribution & Elbow Inertia

| Cluster ID | Initial Archetype Name | Companies |
|---:|---|---:|
| `0` | High-Quality Compounders | 46 |
| `1` | Value Cyclicals & Steady | 31 |
| `2` | High-ROE / Outlier Compounders | 2 |
| `3` | Emerging High-Growth | 1 |
| `4` | Leveraged / Financial Titans | 12 |
| **Total** | | **92** |

- **Elbow Inertias (`k = 2..10`):** `2: 368.62`, `3: 279.84`, `4: 250.97`, **`5: 209.18`**, `6: 182.34`, `7: 149.24`, `8: 111.07`, `9: 93.09`, `10: 82.34`.
- **Observation for Day 37 Profiling:** Clusters `2` (2 companies) and `3` (1 company) naturally isolated extreme ROE / growth outliers under un-winsorised `StandardScaler` — to be profiled and flagged in Day 37 (`outlier_report.csv` + cluster profiling).

## 4. Deliverables

- `src/analytics/clustering.py`
- `reports/elbow_plot.png`
- `output/cluster_labels.csv` (92 rows: `company_id, cluster_id, cluster_name, distance_from_centroid`)
- `tests/analytics/test_clustering.py` (3 passed)
- `reports/sprint6_day36_clustering.md`

## 5. How to Re-Run

```bash
python -m src.analytics.clustering
```

**Day 36 Status: COMPLETED**
