
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/processed")
OUTPUT_DIR = Path("reports")
OUTPUT_DIR.mkdir(exist_ok=True)

companies = pd.read_csv(DATA_DIR / "companies.csv")

company_ids = set(
    companies["id"].dropna().astype(str).str.strip()
)

exceptions = []

for file_path in sorted(DATA_DIR.glob("*.csv")):

    if file_path.name == "companies.csv":
        continue

    df = pd.read_csv(file_path)

    if "company_id" not in df.columns:
        continue

    df["company_id"] = df["company_id"].astype("string").str.strip()

    # Apply the known ticker alias.
    df["company_id"] = df["company_id"].replace({
        "AGTL": "ATGL"
    })

    missing_mask = (
        df["company_id"].notna()
        & ~df["company_id"].isin(company_ids)
    )

    if missing_mask.any():
        unmatched = df.loc[missing_mask].copy()
        unmatched["source_file"] = file_path.name
        exceptions.append(unmatched)

if exceptions:
    exception_df = pd.concat(exceptions, ignore_index=True)

    output_path = OUTPUT_DIR / "foreign_key_exceptions.csv"
    exception_df.to_csv(output_path, index=False)

    print("FOREIGN KEY EXCEPTION REPORT")
    print("=" * 60)
    print("Total unmatched records:", len(exception_df))
    print("\nRecords by source:")
    print(exception_df["source_file"].value_counts())
    print("\nUnmatched company IDs:")
    print(
        exception_df["company_id"]
        .value_counts()
        .to_string()
    )
    print(f"\nReport saved to: {output_path}")

else:
    print("No foreign-key exceptions found.")
