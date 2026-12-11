
from pathlib import Path
import pandas as pd

from src.etl.loader import load_source_file
from src.etl.deduplicator import remove_identical_duplicates


# Project directories
RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
REPORT_DIR = Path("reports")

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# Only these datasets require duplicate handling
DEDUPLICATE_FILES = {
    "profitandloss.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
}


def main():

    processing_summary = []

    excel_files = sorted(RAW_DIR.glob("*.xlsx"))

    if not excel_files:
        raise FileNotFoundError(
            f"No Excel files found in {RAW_DIR}"
        )

    print(f"Found {len(excel_files)} Excel files.")

    for file_path in excel_files:

        print(f"\nProcessing: {file_path.name}")

        # Load and standardize source data
        df = load_source_file(file_path)

        original_rows = len(df)
        cleaned_df = df.copy()

        # Apply deduplication only to selected datasets
        if file_path.name.lower() in DEDUPLICATE_FILES:

            cleaned_df = remove_identical_duplicates(
                df,
                ignore_columns=("id",)
            )

        removed_rows = original_rows - len(cleaned_df)

        # Save processed dataset
        output_path = (
            PROCESSED_DIR /
            f"{file_path.stem}.csv"
        )

        cleaned_df.to_csv(
            output_path,
            index=False
        )

        processing_summary.append({
            "file_name": file_path.name,
            "original_rows": original_rows,
            "processed_rows": len(cleaned_df),
            "removed_rows": removed_rows,
            "output_file": str(output_path),
        })

        print(f"Original rows: {original_rows}")
        print(f"Processed rows: {len(cleaned_df)}")
        print(f"Removed rows: {removed_rows}")
        print(f"Saved to: {output_path}")

    # Generate processing report
    summary_df = pd.DataFrame(processing_summary)

    report_path = REPORT_DIR / "processing_summary.csv"

    summary_df.to_csv(
        report_path,
        index=False
    )

    print("\n" + "=" * 50)
    print("PROCESSING COMPLETED")
    print("=" * 50)

    print(summary_df.to_string(index=False))

    print(f"\nSummary saved to: {report_path}")


if __name__ == "__main__":
    main()
