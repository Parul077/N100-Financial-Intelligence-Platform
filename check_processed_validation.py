
from pathlib import Path
import pandas as pd

from src.etl.validator import (
    validate_data,
    save_validation_failures,
)

PROCESSED_DIR = Path("data/processed")
OUTPUT_PATH = Path("output/validation_failures_processed.csv")

data = {}

# Load all processed CSV files.
for file_path in sorted(PROCESSED_DIR.glob("*.csv")):
    try:
        df = pd.read_csv(file_path)

        # Keep the original Excel filename as the dictionary key.
        # This is required by validate_data().
        source_name = f"{file_path.stem}.xlsx"

        data[source_name] = df

        print(
            f"[LOADED] {file_path.name}: "
            f"{len(df)} rows"
        )

    except Exception as error:
        print(f"[FAILED] {file_path.name}: {error}")

# Run the same validation rules on processed datasets.
print("\nRunning validation on processed data...")

issues = validate_data(data, check_urls=False)

# Save to a separate report so the raw report is preserved.
output_path = save_validation_failures(
    issues,
    output_path=OUTPUT_PATH,
)

# Display summary.
print("\n========== PROCESSED DATA VALIDATION ==========")
print(f"Files loaded: {len(data)}")
print(f"Total validation issues: {len(issues)}")

if not issues.empty:
    print("\nIssues by rule:")
    print(issues["rule_id"].value_counts().sort_index())

    print("\nIssues by severity:")
    print(issues["severity"].value_counts())

    print(
        "\nCritical issues:",
        (issues["severity"] == "CRITICAL").sum()
    )
    print(
        "Warnings:",
        (issues["severity"] == "WARNING").sum()
    )
    print(
        "Info:",
        (issues["severity"] == "INFO").sum()
    )
else:
    print("No validation issues found.")

print(f"\nReport saved to: {output_path}")
