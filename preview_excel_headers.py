
import pandas as pd

file_path = "data/raw/companies.xlsx"

df = pd.read_excel(
    file_path,
    header=None,
    nrows=15
)

for index, row in df.iterrows():
    print(f"\nROW {index}:")
    for col_index, value in enumerate(row):
        if pd.notna(value):
            print(f"  Column {col_index}: {value}")
