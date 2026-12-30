import sys
from pathlib import Path

# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.screener.engine import load_screener_data

data = load_screener_data()

print("=" * 65)
print("DAY 19 — ACTUAL SCORING VALIDATION")
print("=" * 65)

print("\nUniverse:")
print("Rows:", len(data))
print("Unique companies:", data["company_id"].nunique())
print("Duplicate company IDs:", data["company_id"].duplicated().sum())

metrics = [
    "fcf_cagr_5yr",
    "cfo_pat_quality_5yr",
    "fcf_positive_consistency",
    "composite_quality_score",
]

print("\nMetric coverage:")
for metric in metrics:
    if metric in data.columns:
        print(
            f"{metric:35} "
            f"{data[metric].notna().sum():3}/{len(data)}"
        )
    else:
        print(f"{metric:35} MISSING")

print("\nScore coverage:")
print(data["score_coverage_pct"].describe().to_string())

print("\nComposite score statistics:")
print(data["composite_quality_score"].describe().to_string())

print("\nCompanies without scores:")
print(
    data.loc[
        data["composite_quality_score"].isna(),
        ["company_id", "score_coverage_pct"]
    ].to_string(index=False)
)

print("\nTop 10 companies:")
print(
    data.nlargest(10, "composite_quality_score")[
        ["company_id", "composite_quality_score", "score_coverage_pct"]
    ].to_string(index=False)
)

assert len(data) == 92
assert data["company_id"].nunique() == 92
assert data["company_id"].duplicated().sum() == 0
assert data["composite_quality_score"].dropna().between(0, 100).all()

print("\nACTUAL-DATA VALIDATION PASSED")
