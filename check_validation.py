
from pathlib import Path

from src.etl.loader import load_source_file
from src.etl.validator import validate_data, save_validation_failures

RAW_DIR = Path("data/raw")

data = {}

# Load all 12 Excel files
for file_path in sorted(RAW_DIR.glob("*.xlsx")):
    try:
        df = load_source_file(file_path)
        data[file_path.name] = df
        print(f"[LOADED] {file_path.name}: {len(df)} rows")

    except Exception as error:
        print(f"[FAILED] {file_path.name}: {error}")

# Run all applicable validation checks
print("\nRunning data quality validation...")

issues = validate_data(data, check_urls=False)

# Save validation report
output_path = save_validation_failures(issues)

# Display summary
print("\n========== VALIDATION SUMMARY ==========")
print(f"Files loaded: {len(data)}")
print(f"Total validation issues: {len(issues)}")

if not issues.empty:
    print("\nIssues by rule:")
    print(issues["rule_id"].value_counts().sort_index())

    print("\nIssues by severity:")
    print(issues["severity"].value_counts())

    print("\nCritical issues:", (issues["severity"] == "CRITICAL").sum())
    print("Warnings:", (issues["severity"] == "WARNING").sum())
    print("Info:", (issues["severity"] == "INFO").sum())
else:
    print("No validation issues found.")

print(f"\nReport saved to: {output_path}")
