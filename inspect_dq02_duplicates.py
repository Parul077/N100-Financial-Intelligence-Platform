
from pathlib import Path
import pandas as pd

from src.etl.loader import load_source_file
from src.etl.normaliser import normalize_year, normalize_ticker

PROJECT_DIR = Path(__file__).resolve().parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
OUTPUT_DIR = PROJECT_DIR / "output"

FILES = [
    "profitandloss.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
]

all_duplicates = []

for filename in FILES:
    print(f"\n{'=' * 65}")
    print(f"Checking: {filename}")
    print("=" * 65)

    df = load_source_file(RAW_DIR / filename)

    # Standardise company IDs and years for comparison only.
    df["company_id_check"] = df["company_id"].apply(normalize_ticker)
    df["year_check"] = df["year"].apply(normalize_year)

    # Exclude rows with invalid years; DQ-07 handles those separately.
    valid = df[df["year_check"].notna()].copy()

    duplicate_mask = valid.duplicated(
        subset=["company_id_check", "year_check"],
        keep=False
    )

    duplicates = valid[duplicate_mask].copy()

    if duplicates.empty:
        print("No duplicate company-year records found.")
        continue

    print(f"Duplicate rows: {len(duplicates)}")
    print(
        "Duplicate company-year groups:",
        duplicates.groupby(
            ["company_id_check", "year_check"]
        ).ngroups
    )

    # Check whether financial values are identical.
    excluded_columns = {
        "id",
        "company_id",
        "year",
        "company_id_check",
        "year_check",
    }

    comparison_columns = [
        col for col in duplicates.columns
        if col not in excluded_columns
    ]

    for (company, year), group in duplicates.groupby(
        ["company_id_check", "year_check"]
    ):
        distinct_versions = group[comparison_columns].drop_duplicates()

        status = (
            "EXACT_DUPLICATE"
            if len(distinct_versions) == 1
            else "DIFFERENT_VALUES"
        )

        print(
            f"\n{company} | {year} | "
            f"Rows: {len(group)} | {status}"
        )

        print(group.to_string(index=False))

        for _, row in group.iterrows():
            record = row.to_dict()
            record["source_file"] = filename
            record["duplicate_status"] = status
            all_duplicates.append(record)

if all_duplicates:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report = pd.DataFrame(all_duplicates)
    report.to_csv(
        OUTPUT_DIR / "dq02_duplicate_inspection.csv",
        index=False
    )

    print("\nInspection report saved to:")
    print(OUTPUT_DIR / "dq02_duplicate_inspection.csv")

print("\nDQ-02 inspection completed.")
