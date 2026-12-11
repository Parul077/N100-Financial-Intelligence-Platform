
import pandas as pd
from pathlib import Path

files = [
    Path("output/validation_failures.csv"),
    Path("output/validation_failures_processed.csv"),
]

for file_path in files:
    print(f"\n{'=' * 60}")
    print(f"REPORT: {file_path.name}")
    print("=" * 60)

    df = pd.read_csv(file_path)

    print("Columns:", df.columns.tolist())

    # Search every column for AGTL or ATGL
    mask = df.astype(str).apply(
        lambda column: column.str.contains(
            r"AGTL|ATGL",
            case=False,
            regex=True,
            na=False
        )
    ).any(axis=1)

    matches = df[mask]

    print(f"\nMatching validation records: {len(matches)}")

    if not matches.empty:
        print(matches.to_string(index=False))
    else:
        print("No AGTL or ATGL references found.")
