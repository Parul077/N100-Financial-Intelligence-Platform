
import pandas as pd
from pathlib import Path

df = pd.read_csv("data/processed/financial_ratios.csv")

key_columns = ["company_id", "year"]
comparison_columns = [
    col for col in df.columns
    if col not in ["id", *key_columns]
]

duplicate_groups = df.groupby(key_columns).filter(
    lambda group: len(group) > 1
)

results = []

for (company, year), group in duplicate_groups.groupby(key_columns):

    financial_records = group[comparison_columns].astype(object)

    # Treat missing values as equal when comparing records
    financial_records = financial_records.fillna("<MISSING>")

    distinct_records = financial_records.drop_duplicates()

    if len(distinct_records) == 1:
        classification = "IDENTICAL_RECORDS"
    else:
        classification = "CONFLICTING_RECORDS"

    results.append({
        "company_id": company,
        "year": year,
        "record_count": len(group),
        "distinct_financial_records": len(distinct_records),
        "classification": classification,
        "record_ids": ", ".join(group["id"].astype(str))
    })

summary = pd.DataFrame(results)

print("\nDUPLICATE GROUP CLASSIFICATION")
print("=" * 70)

print("\nClassification counts:")
print(summary["classification"].value_counts())

print("\nDetailed results:")
print(summary.to_string(index=False))

output_path = Path(
    "reports/financial_ratio_duplicate_classification.csv"
)

summary.to_csv(output_path, index=False)

print(f"\nReport saved to: {output_path}")
