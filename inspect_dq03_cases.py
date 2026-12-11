
from pathlib import Path

from src.etl.loader import load_source_file

RAW_DIR = Path("data/raw")

# Load master company list
companies = load_source_file(RAW_DIR / "companies.xlsx")

master_ids = (
    companies["id"]
    .dropna()
    .astype(str)
    .str.strip()
    .str.upper()
)

print("\nMASTER COMPANY CHECK")
print("=" * 70)

for ticker in ["ATGL", "AGTL", "ULTRACEMCO", "UNIONBANK", "WIPRO"]:
    print(f"{ticker}: {ticker in set(master_ids)}")

# Inspect AGTL and ATGL in Cash Flow
cashflow = load_source_file(RAW_DIR / "cashflow.xlsx")

print("\nCASH FLOW: AGTL / ATGL RECORDS")
print("=" * 70)

mask = (
    cashflow["company_id"]
    .astype(str)
    .str.strip()
    .str.upper()
    .isin(["AGTL", "ATGL"])
)

print(cashflow.loc[mask].to_string(index=False))

# Inspect all five companies in Analysis
analysis = load_source_file(RAW_DIR / "analysis.xlsx")

print("\nANALYSIS COMPANY COVERAGE")
print("=" * 70)
print(sorted(analysis["company_id"].dropna().unique().tolist()))

# Inspect all five companies in Pros and Cons
prosandcons = load_source_file(RAW_DIR / "prosandcons.xlsx")

print("\nPROS AND CONS COMPANY COVERAGE")
print("=" * 70)
print(sorted(prosandcons["company_id"].dropna().unique().tolist()))

# Inspect missing companies in selected source files
checks = {
    "balancesheet.xlsx": ["SBIN"],
    "cashflow.xlsx": ["ATGL"],
    "documents.xlsx": ["DIVISLAB"],
    "financial_ratios.xlsx": ["ATGL", "SBIN"],
}

print("\nMISSING MASTER COMPANY RECORDS")
print("=" * 70)

for filename, tickers in checks.items():
    df = load_source_file(RAW_DIR / filename)
    ids = set(
        df["company_id"]
        .dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

    for ticker in tickers:
        print(f"{filename}: {ticker} present = {ticker in ids}")

print("\nATGL MASTER COMPANY DETAILS")
print("=" * 70)

atgl_details = companies[
    companies["id"].astype(str).str.strip().str.upper() == "ATGL"
]

print(atgl_details.to_string(index=False))
