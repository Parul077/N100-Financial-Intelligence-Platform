
import sqlite3
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


# --------------------------------------------------
# TABLES TO VERIFY
# --------------------------------------------------

TABLES = [
    "companies",
    "analysis",
    "balancesheet",
    "cashflow",
    "documents",
    "financial_ratios",
    "market_cap",
    "peer_groups",
    "profitandloss",
    "prosandcons",
    "sectors",
    "stock_prices"
]


# --------------------------------------------------
# NORMALIZE DATA FOR COMPARISON
# --------------------------------------------------


def normalize_dataframe(df):
    """
    Normalize DataFrames so CSV and SQLite values
    can be compared consistently.
    """

    df = df.copy()

    df.columns = df.columns.astype(str)
    df = df.reindex(sorted(df.columns), axis=1)

    for column in df.columns:

        # Normalize Boolean values (True/False and 1/0)
        if column == "is_benchmark":
            df[column] = df[column].map(
                lambda value: (
                    None if pd.isna(value)
                    else "1" if str(value).strip().lower()
                    in ("true", "1")
                    else "0" if str(value).strip().lower()
                    in ("false", "0")
                    else str(value).strip()
                )
            )

        else:
            df[column] = df[column].map(
                lambda value: (
                    None if pd.isna(value)
                    else str(value).strip()
                )
            )

    if "id" in df.columns:
        df = df.sort_values(
            by="id",
            kind="stable",
            na_position="last"
        ).reset_index(drop=True)

    return df


# --------------------------------------------------
# MAIN VERIFICATION
# --------------------------------------------------

def verify_staging_consistency():

    connection = sqlite3.connect(DB_PATH)

    print("\nSTAGING DATA CONSISTENCY VERIFICATION")
    print("=" * 75)

    all_passed = True

    for table in TABLES:

        csv_path = PROCESSED_DIR / f"{table}.csv"
        staging_table = f"stg_{table}"

        print(f"\nTable: {table}")
        print("-" * 50)

        if not csv_path.exists():
            print("Status: FAIL - CSV file not found")
            all_passed = False
            continue

        # Read processed CSV
        csv_df = pd.read_csv(csv_path)

        # Read staging table
        staging_df = pd.read_sql_query(
            f'SELECT * FROM "{staging_table}"',
            connection
        )

        # Check column names
        csv_columns = set(csv_df.columns)
        staging_columns = set(staging_df.columns)

        if csv_columns != staging_columns:
            print("Column comparison: FAIL")
            print("CSV columns missing in staging:",
                  csv_columns - staging_columns)
            print("Extra staging columns:",
                  staging_columns - csv_columns)

            all_passed = False
            continue

        print("Column comparison: PASS")

        # Check row counts
        csv_count = len(csv_df)
        staging_count = len(staging_df)

        print(f"CSV records: {csv_count}")
        print(f"Staging records: {staging_count}")

        if csv_count != staging_count:
            print("Row count comparison: FAIL")
            all_passed = False
            continue

        print("Row count comparison: PASS")

        # Normalize and compare values
        normalized_csv = normalize_dataframe(csv_df)
        normalized_staging = normalize_dataframe(staging_df)

        try:
            pd.testing.assert_frame_equal(
                normalized_csv,
                normalized_staging,
                check_dtype=False,
                check_exact=True
            )

            print("Data value comparison: PASS")
            print("Overall table status: PASS")

        except AssertionError as error:
            print("Data value comparison: FAIL")
            print("Difference details:")
            print(str(error)[:1000])

            all_passed = False

    connection.close()

    print("\n" + "=" * 75)
    print(
        "OVERALL RESULT:",
        "PASS" if all_passed else "FAIL"
    )

    return all_passed


# --------------------------------------------------
# EXECUTION
# --------------------------------------------------

if __name__ == "__main__":
    verify_staging_consistency()
