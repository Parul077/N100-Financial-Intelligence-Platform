import pandas as pd
from pathlib import Path

from src.analytics.cagr import calculate_period_aware_cagr

DATA_PATH = Path("data/processed/profitandloss.csv")

PERIODS = [3, 5, 10]
METRICS = ["sales", "net_profit", "eps"]

df = pd.read_csv(DATA_PATH)

required = {"company_id", "year", *METRICS}
missing = required - set(df.columns)

if missing:
    raise ValueError(f"Missing required columns: {sorted(missing)}")

results = []

for company_id, group in df.groupby("company_id"):
    group = group.reset_index(drop=True)

    for metric in METRICS:
        for period in PERIODS:
            value, flag = calculate_period_aware_cagr(
                group[metric].tolist(),
                group["year"].tolist(),
                period,
            )

            results.append({
                "company_id": company_id,
                "metric": metric,
                "period": period,
                "cagr": value,
                "flag": flag,
            })

results_df = pd.DataFrame(results)

output_path = Path("output")
output_path.mkdir(exist_ok=True)

results_df.to_csv(
    output_path / "cagr_validation_results.csv",
    index=False,
)

print("REAL-DATA CAGR VALIDATION")
print("=" * 55)
print("Companies:", df["company_id"].nunique())
print("Calculations:", len(results_df))
print("\nRESULTS BY FLAG:")
print(results_df["flag"].fillna("SUCCESS").value_counts().to_string())

print("\nSAMPLE RESULTS:")
print(results_df.head(20).to_string(index=False))

print("\nSaved: output/cagr_validation_results.csv")
