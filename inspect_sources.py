
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")

TITLE_ROW_FILES = {
    "analysis.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "companies.xlsx",
    "documents.xlsx",
    "profitandloss.xlsx",
    "prosandcons.xlsx",
}

for file_path in sorted(RAW_DIR.glob("*.xlsx")):
    header_row = 1 if file_path.name in TITLE_ROW_FILES else 0

    df = pd.read_excel(file_path, header=header_row)

    print("\n" + "=" * 70)
    print(f"FILE: {file_path.name}")
    print("Shape:", df.shape)
    print("Columns:", df.columns.tolist())
    print("\nFirst 2 records:")
    print(df.head(2).to_string(index=False))
