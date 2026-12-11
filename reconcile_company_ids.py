
from pathlib import Path
import pandas as pd

from src.etl.loader import load_source_file

RAW_DIR = Path("data/raw")
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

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

def normalize_ids(series):
    return (
        series.dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

# Load master company IDs
companies = load_source_file(RAW_DIR / "companies.xlsx")
master_ids = set(normalize_ids(companies["id"]))

summary = []
details = []

for filename in FILES:
    df = load_source_file(RAW_DIR / filename)

    if "company_id" not in df.columns:
        continue

    ids = normalize_ids(df["company_id"])
    source_ids = set(ids)

    orphan_ids = sorted(source_ids - master_ids)
    missing_master_ids = sorted(master_ids - source_ids)

    summary.append({
        "file": filename,
        "source_unique_ids": len(source_ids),
        "orphan_ids_count": len(orphan_ids),
        "master_ids_missing_from_source": len(missing_master_ids),
        "orphan_ids": ", ".join(orphan_ids),
        "missing_master_ids": ", ".join(missing_master_ids),
    })

    for company_id in orphan_ids:
        count = int((ids == company_id).sum())

        details.append({
            "file": filename,
            "company_id": company_id,
            "row_count": count,
            "issue": "Not present in companies.xlsx",
        })

summary_df = pd.DataFrame(summary)
details_df = pd.DataFrame(details)

summary_path = OUTPUT_DIR / "company_id_reconciliation_summary.csv"
details_path = OUTPUT_DIR / "company_id_reconciliation_details.csv"

summary_df.to_csv(summary_path, index=False)
details_df.to_csv(details_path, index=False)

print("\nCOMPANY ID RECONCILIATION SUMMARY")
print("=" * 90)
print(summary_df.to_string(index=False))

print("\nORPHAN COMPANY DETAILS")
print("=" * 90)

if details_df.empty:
    print("No orphan IDs found.")
else:
    print(details_df.to_string(index=False))

print("\nReports saved:")
print(summary_path)
print(details_path)
