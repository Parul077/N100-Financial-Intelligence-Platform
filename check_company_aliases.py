
import pandas as pd
from pathlib import Path

companies = pd.read_excel(
    Path("data/raw/companies.xlsx"),
    header=1
)

master_ids = (
    companies["id"]
    .dropna()
    .astype(str)
    .str.strip()
    .str.upper()
)

print("Checking AGTL and ATGL in company master:\n")

for ticker in ["AGTL", "ATGL"]:
    matches = companies[
        companies["id"]
        .astype(str)
        .str.strip()
        .str.upper() == ticker
    ]

    if not matches.empty:
        print(f"{ticker}: FOUND")
        print(matches.to_string(index=False))
    else:
        print(f"{ticker}: NOT FOUND")
