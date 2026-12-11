
from pathlib import Path
import pandas as pd

file_path = Path("data/raw/cashflow.xlsx")

# Read the original workbook without applying ETL cleaning.
df = pd.read_excel(
    file_path,
    sheet_name=0,
    header=1,
    engine="openpyxl"
)

# Track the original Excel row number.
df.insert(0, "excel_row", df.index + 3)

# Find ABB records.
abb = df[
    df["company_id"].astype(str).str.strip().str.upper() == "ABB"
].copy()

print("\nABB records from the original cashflow.xlsx:")
print("=" * 100)
print(abb.to_string(index=False))

print("\nTotal ABB records:", len(abb))

# Save the original ABB records for review.
output_path = Path("output/abb_source_review.csv")
abb.to_csv(output_path, index=False)

print(f"\nSaved review file: {output_path}")
