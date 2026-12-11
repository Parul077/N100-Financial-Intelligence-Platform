
from pathlib import Path

from src.etl.loader import load_source_file

RAW_DIR = Path("data/raw")

expected_files = [
    "companies.xlsx",
    "profitandloss.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "analysis.xlsx",
    "stock_prices.xlsx",
    "financial_ratios.xlsx",
    "documents.xlsx",
    "prosandcons.xlsx",
    "market_cap.xlsx",
    "peer_groups.xlsx",
    "sectors.xlsx",
]

print("\nN100 SOURCE FILE VERIFICATION")
print("=" * 75)

successful = 0
failed = 0

for filename in expected_files:
    file_path = RAW_DIR / filename

    try:
        df = load_source_file(file_path)

        successful += 1

        print(f"\n[OK] {filename}")
        print(f"     Rows: {len(df)}")
        print(f"     Columns ({len(df.columns)}): {list(df.columns)}")

    except Exception as error:
        failed += 1

        print(f"\n[FAILED] {filename}")
        print(f"         Error: {error}")

print("\n" + "=" * 75)
print(f"Successful files: {successful}")
print(f"Failed files: {failed}")
print("=" * 75)
