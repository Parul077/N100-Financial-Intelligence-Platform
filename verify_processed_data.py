
from pathlib import Path
import pandas as pd

PROCESSED_DIR = Path("data/processed")

FILES = [
    "profitandloss.csv",
    "balancesheet.csv",
    "cashflow.csv",
]

for filename in FILES:
    file_path = PROCESSED_DIR / filename
    df = pd.read_csv(file_path)

    comparison_columns = [
        col for col in df.columns
        if col != "id"
    ]

    duplicate_count = df.duplicated(
        subset=comparison_columns
    ).sum()

    print(f"\n{filename}")
    print("-" * 40)
    print("Total rows:", len(df))
    print("Remaining exact duplicate copies:", duplicate_count)
