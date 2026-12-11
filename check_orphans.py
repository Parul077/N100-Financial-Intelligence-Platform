
from pathlib import Path

from src.etl.loader import load_source_file

RAW_DIR = Path("data/raw")

FILES = [
    "profitandloss.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "analysis.xlsx",
    "documents.xlsx",
    "prosandcons.xlsx",
    "financial_ratios.xlsx",
    "market_cap.xlsx",
    "peer_groups.xlsx",
    "sectors.xlsx",
    "stock_prices.xlsx",
]

# Load the master company list
companies = load_source_file(RAW_DIR / "companies.xlsx")

master_ids = set(
    companies["id"]
    .dropna()
    .astype(str)
    .str.strip()
    .str.upper()
)

print("=" * 70)
print("MASTER COMPANY REFERENCE CHECK")
print("=" * 70)
print(f"Master companies: {len(master_ids)}")

all_orphans = {}

for filename in FILES:
    path = RAW_DIR / filename

    if not path.exists():
        print(f"\nMISSING FILE: {filename}")
        continue

    df = load_source_file(path)

    if "company_id" not in df.columns:
        print(f"\n{filename}: No company_id column")
        continue

    ids = (
        df["company_id"]
        .dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

    orphan_ids = sorted(set(ids) - master_ids)

    all_orphans[filename] = orphan_ids

    print(f"\n{filename}")
    print(f"  Total rows with company_id: {len(ids)}")
    print(f"  Unique company IDs: {ids.nunique()}")
    print(f"  Orphan company IDs: {len(orphan_ids)}")

    if orphan_ids:
        print("  Missing IDs:")
        for company_id in orphan_ids:
            print(f"    - {company_id}")
    else:
        print("  No orphan company IDs found.")

print("\n" + "=" * 70)
print("ORPHAN CHECK COMPLETED")
print("=" * 70)

