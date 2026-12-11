
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/processed")

companies = pd.read_csv(DATA_DIR / "companies.csv")

# Convert IDs to strings for consistent comparison.
company_ids = set(companies["id"].dropna().astype(str).str.strip())

print("FOREIGN KEY VALIDATION")
print("=" * 70)

for file_path in sorted(DATA_DIR.glob("*.csv")):
    if file_path.name == "companies.csv":
        continue

    df = pd.read_csv(file_path)

    if "company_id" not in df.columns:
        print(f"\n{file_path.name}: No company_id column")
        continue

    references = df["company_id"].dropna().astype(str).str.strip()
    missing_refs = sorted(set(references) - company_ids)

    print(f"\nDataset: {file_path.name}")
    print(f"Total records: {len(df)}")
    print(f"Missing company references: {len(missing_refs)}")

    if missing_refs:
        print("Unmatched IDs:", ", ".join(missing_refs))
    else:
        print("Status: PASS")
