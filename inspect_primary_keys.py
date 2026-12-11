
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/processed")

print("PRIMARY KEY VALIDATION")
print("=" * 70)

for file_path in sorted(DATA_DIR.glob("*.csv")):
    df = pd.read_csv(file_path)

    if "id" not in df.columns:
        print(f"\n{file_path.name}: ID COLUMN MISSING")
        continue

    null_ids = df["id"].isna().sum()
    duplicate_ids = df["id"].duplicated().sum()

    print(f"\nDataset: {file_path.name}")
    print(f"Total records: {len(df)}")
    print(f"Null IDs: {null_ids}")
    print(f"Duplicate IDs: {duplicate_ids}")

    if null_ids == 0 and duplicate_ids == 0:
        print("Status: PASS")
    else:
        print("Status: REVIEW REQUIRED")
