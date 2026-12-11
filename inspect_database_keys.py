
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/processed")

companies = pd.read_csv(DATA_DIR / "companies.csv")

master_ids = set(
    companies["id"].dropna().astype(str).str.strip().str.upper()
)

print("COMPANIES MASTER")
print("-" * 60)
print("Total rows:", len(companies))
print("Unique company IDs:", companies["id"].nunique())
print("Duplicate company IDs:", companies["id"].duplicated().sum())

print("\nDATASET KEY INSPECTION")
print("=" * 80)

for file_path in sorted(DATA_DIR.glob("*.csv")):

    df = pd.read_csv(file_path)

    print(f"\n{file_path.name}")
    print("-" * 60)

    if "id" in df.columns:
        print("Rows:", len(df))
        print("Unique IDs:", df["id"].nunique())
        print("Duplicate IDs:", df["id"].duplicated().sum())

    if "company_id" in df.columns:
        references = set(
            df["company_id"]
            .dropna()
            .astype(str)
            .str.strip()
            .str.upper()
        )

        missing = sorted(references - master_ids)

        print("Unique company references:", len(references))
        print("References missing from master:", len(missing))
        print("Missing IDs:", missing)

    if "year" in df.columns:
        print("Unique company-year combinations:",
              df[["company_id", "year"]].drop_duplicates().shape[0])
        print("Duplicate company-year combinations:",
              df.duplicated(["company_id", "year"]).sum())
