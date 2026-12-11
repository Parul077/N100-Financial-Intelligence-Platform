
import pandas as pd
from pathlib import Path

RAW_DIR = Path("data/raw")

# Load the original company master
companies = pd.read_excel(
    RAW_DIR / "companies.xlsx",
    header=1
)

master_ids = set(
    companies["id"].dropna().astype(str).str.strip().str.upper()
)

financial_files = [
    "analysis.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "financial_ratios.xlsx",
    "profitandloss.xlsx",
]

for filename in financial_files:

    df = pd.read_excel(
        RAW_DIR / filename,
        header=1 if filename in [
            "analysis.xlsx",
            "balancesheet.xlsx",
            "cashflow.xlsx",
            "profitandloss.xlsx",
        ] else 0
    )

    print(f"\n{filename}")
    print("-" * 50)

    if "company_id" not in df.columns:
        print("company_id column not found.")
        print("Available columns:", df.columns.tolist())
        continue

    referenced_ids = set(
        df["company_id"]
        .dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

    missing_ids = sorted(referenced_ids - master_ids)

    print("Unique company references:", len(referenced_ids))
    print("Missing company references:", len(missing_ids))
    print("Missing IDs:", missing_ids)
