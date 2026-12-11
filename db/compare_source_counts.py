
import pandas as pd
from pathlib import Path

from src.etl.loader import load_source_file

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

FILES = [
    "analysis",
    "balancesheet",
    "cashflow",
    "companies",
    "documents",
    "financial_ratios",
    "market_cap",
    "peer_groups",
    "profitandloss",
    "prosandcons",
    "sectors",
    "stock_prices"
]

results = []

print("\nSOURCE VS PROCESSED DATA COUNT")
print("=" * 80)

for name in FILES:

    raw_path = RAW_DIR / f"{name}.xlsx"
    processed_path = PROCESSED_DIR / f"{name}.csv"

    # Use the actual ETL loader and configured header rows
    raw_df = load_source_file(raw_path)

    processed_df = pd.read_csv(processed_path)

    raw_count = len(raw_df)
    processed_count = len(processed_df)

    difference = raw_count - processed_count

    results.append({
        "file_name": name,
        "original_records": raw_count,
        "processed_records": processed_count,
        "difference": difference
    })

    print(
        f"{name:<20} "
        f"Original: {raw_count:<7} "
        f"Processed: {processed_count:<7} "
        f"Difference: {difference}"
    )

summary = pd.DataFrame(results)

print("\n" + "=" * 80)
print("TOTAL ORIGINAL RECORDS:", summary["original_records"].sum())
print("TOTAL PROCESSED RECORDS:", summary["processed_records"].sum())
print("TOTAL DIFFERENCE:", summary["difference"].sum())

output_path = (
    PROJECT_ROOT / "reports" / "source_count_comparison.csv"
)

summary.to_csv(output_path, index=False)

print("\nReport saved:", output_path)
