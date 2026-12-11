
import pandas as pd
from pathlib import Path

file_path = Path("data/processed/financial_ratios.csv")
df = pd.read_csv(file_path)

duplicate_mask = df.duplicated(
    subset=["company_id", "year"],
    keep=False
)

duplicates = df[duplicate_mask].sort_values(
    ["company_id", "year"]
)

print("FINANCIAL RATIOS DUPLICATE INVESTIGATION")
print("=" * 70)

print("Total records:", len(df))
print("Unique company-year combinations:",
      df[["company_id", "year"]].drop_duplicates().shape[0])
print("Rows belonging to repeated combinations:", len(duplicates))
print("Repeated company-year combinations:",
      duplicates.groupby(["company_id", "year"]).ngroups)

print("\nFirst 30 records:")
print(duplicates.head(30).to_string(index=False))

duplicates.to_csv(
    "reports/financial_ratio_duplicate_investigation.csv",
    index=False
)

print("\nInvestigation saved to:")
print("reports/financial_ratio_duplicate_investigation.csv")
