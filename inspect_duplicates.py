
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/raw")
OUTPUT_DIR = Path("output")

FILES = {
    "Profit & Loss": "profitandloss.xlsx",
    "Balance Sheet": "balancesheet.xlsx",
    "Cash Flow": "cashflow.xlsx",
}

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for table_name, filename in FILES.items():
    path = DATA_DIR / filename

    df = pd.read_excel(path, header=1)

    duplicates = df[
        df.duplicated(
            subset=["company_id", "year"],
            keep=False
        )
    ].sort_values(["company_id", "year"])

    output = OUTPUT_DIR / f"{filename.replace('.xlsx', '_duplicates.csv')}"

    duplicates.to_csv(output, index=False)

    print(f"\n{table_name}")
    print("-" * 45)
    print("Duplicate rows:", len(duplicates))
    print(
        "Duplicate groups:",
        duplicates.groupby(["company_id", "year"]).ngroups
    )
    print("Report saved:", output)
