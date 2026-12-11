
import sqlite3
import pandas as pd

from pathlib import Path
from datetime import datetime


# ==========================================================
# PROJECT CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"
DATA_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_DIR = PROJECT_ROOT / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================================
# OFFICIAL DATASET CLASSIFICATION
# ==========================================================

CORE_DATASETS = [
    "companies",
    "profitandloss",
    "balancesheet",
    "cashflow",
    "analysis",
    "documents",
    "prosandcons"
]

SUPPLEMENTARY_DATASETS = [
    "sectors",
    "stock_prices",
    "market_cap",
    "financial_ratios",
    "peer_groups"
]

LOAD_PLAN = [
    ("core", table) for table in CORE_DATASETS
] + [
    ("supplementary", table)
    for table in SUPPLEMENTARY_DATASETS
]

# All child tables reference companies.
CHILD_TABLES = [
    table for table in CORE_DATASETS + SUPPLEMENTARY_DATASETS
    if table != "companies"
]


# ==========================================================
# LOAD FUNCTION
# ==========================================================

def load_datasets():

    """
    Reload all 12 processed datasets.

    1. Load all CSVs into staging tables.
    2. Clear existing relational records safely.
    3. Load companies master first.
    4. Load core and supplementary datasets.
    5. Preserve unmatched company references.
    6. Generate load audit.
    7. Verify foreign key integrity.
    """

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    timestamp = datetime.now().isoformat(timespec="seconds")

    audit_records = []
    exceptions = []

    try:

        # --------------------------------------------------
        # STEP 1: LOAD ALL CSV FILES INTO STAGING
        # --------------------------------------------------

        print("\nSTEP 1: LOADING STAGING TABLES")
        print("=" * 70)

        source_data = {}

        for load_order, (group, table) in enumerate(
            LOAD_PLAN, start=1
        ):

            file_path = DATA_DIR / f"{table}.csv"

            if not file_path.exists():
                raise FileNotFoundError(
                    f"Missing source file: {file_path}"
                )

            df = pd.read_csv(file_path)

            source_data[table] = df

            staging_table = f"stg_{table}"

            df.to_sql(
                staging_table,
                connection,
                if_exists="replace",
                index=False
            )

            print(
                f"{load_order:02d}. {staging_table}: "
                f"{len(df)} records"
            )

        # --------------------------------------------------
        # STEP 2: BEGIN RELATIONAL RELOAD TRANSACTION
        # --------------------------------------------------

        print("\nSTEP 2: PREPARING RELATIONAL TABLES")
        print("=" * 70)

        connection.execute("BEGIN")

        # Delete child records before deleting the parent.
        for table in reversed(CHILD_TABLES):

            connection.execute(
                f"DELETE FROM {table}"
            )

        connection.execute("DELETE FROM companies")

        print("Existing relational records cleared safely.")

        # --------------------------------------------------
        # STEP 3: LOAD COMPANIES MASTER FIRST
        # --------------------------------------------------

        print("\nSTEP 3: LOADING CORE DATASETS")
        print("=" * 70)

        companies = source_data["companies"].copy()

        companies["id"] = (
            companies["id"]
            .astype("string")
            .str.strip()
        )

        companies.to_sql(
            "companies",
            connection,
            if_exists="append",
            index=False
        )

        company_ids = set(
            companies["id"].dropna()
        )

        print(
            f"01. companies: {len(companies)} records loaded"
        )

        audit_records.append({
            "load_timestamp": timestamp,
            "load_order": 1,
            "dataset_group": "core",
            "table_name": "companies",
            "source_file": "companies.csv",
            "source_records": len(companies),
            "loaded_records": len(companies),
            "exception_records": 0,
            "load_status": "SUCCESS"
        })

        # --------------------------------------------------
        # STEP 4: LOAD REMAINING CORE AND SUPPLEMENTARY
        # --------------------------------------------------

        for load_order, (group, table) in enumerate(
            LOAD_PLAN[1:], start=2
        ):

            df = source_data[table].copy()

            # Normalize the known company ticker alias.
            df["company_id"] = (
                df["company_id"]
                .astype("string")
                .str.strip()
                .replace({"AGTL": "ATGL"})
            )

            valid_mask = (
                df["company_id"].notna()
                & df["company_id"].isin(company_ids)
            )

            valid_df = df.loc[valid_mask].copy()
            exception_df = df.loc[~valid_mask].copy()

            # Preserve unmatched records.
            if not exception_df.empty:

                exception_df["source_file"] = (
                    f"{table}.csv"
                )

                exception_df["dataset_group"] = group

                exceptions.append(exception_df)

            # Insert valid records into relational table.
            valid_df.to_sql(
                table,
                connection,
                if_exists="append",
                index=False
            )

            audit_records.append({
                "load_timestamp": timestamp,
                "load_order": load_order,
                "dataset_group": group,
                "table_name": table,
                "source_file": f"{table}.csv",
                "source_records": len(df),
                "loaded_records": len(valid_df),
                "exception_records": len(exception_df),
                "load_status": "SUCCESS"
            })

            print(
                f"{load_order:02d}. {table}: "
                f"{len(valid_df)} loaded, "
                f"{len(exception_df)} exceptions"
            )

        # --------------------------------------------------
        # STEP 5: FOREIGN KEY VALIDATION
        # --------------------------------------------------

        print("\nSTEP 5: FOREIGN KEY VALIDATION")
        print("=" * 70)

        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:

            print("Foreign key violations detected:")
            print(violations[:10])

            raise RuntimeError(
                "Foreign key validation failed."
            )

        print("No foreign key violations found.")

        # --------------------------------------------------
        # STEP 6: VERIFY LOADED ROW COUNTS
        # --------------------------------------------------

        print("\nSTEP 6: RELATIONAL ROW COUNT VERIFICATION")
        print("=" * 70)

        for record in audit_records:

            table = record["table_name"]

            actual_count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            if actual_count != record["loaded_records"]:
                raise RuntimeError(
                    f"Row count mismatch in {table}: "
                    f"expected {record['loaded_records']}, "
                    f"found {actual_count}"
                )

        # --------------------------------------------------
        # STEP 7: COMMIT RELATIONAL RELOAD
        # --------------------------------------------------

        connection.commit()

        print("\nRelational data load committed successfully.")

        # --------------------------------------------------
        # STEP 8: SAVE EXCEPTION REPORT
        # --------------------------------------------------

        exception_path = (
            REPORT_DIR / "database_loading_exceptions.csv"
        )

        if exceptions:

            all_exceptions = pd.concat(
                exceptions,
                ignore_index=True
            )

            all_exceptions.to_csv(
                exception_path,
                index=False
            )

        else:

            pd.DataFrame().to_csv(
                exception_path,
                index=False
            )

        print(
            "Exception report saved:",
            exception_path
        )

        # --------------------------------------------------
        # STEP 9: SAVE LOAD AUDIT
        # --------------------------------------------------

        audit_df = pd.DataFrame(audit_records)

        audit_path = REPORT_DIR / "load_audit.csv"

        audit_df.to_csv(
            audit_path,
            index=False
        )

        print("\nLOAD AUDIT")
        print("=" * 100)

        print(
            audit_df.to_string(index=False)
        )

        print("\nTotal source records:",
              audit_df["source_records"].sum())

        print("Total relational records:",
              audit_df["loaded_records"].sum())

        print("Total exception records:",
              audit_df["exception_records"].sum())

        print("\nLoad audit saved:", audit_path)

        # --------------------------------------------------
        # STEP 10: SAVE LOADING SUMMARY
        # --------------------------------------------------

        summary_df = audit_df[
            [
                "table_name",
                "source_records",
                "loaded_records",
                "exception_records"
            ]
        ].copy()

        summary_path = (
            REPORT_DIR / "database_loading_summary.csv"
        )

        summary_df.to_csv(
            summary_path,
            index=False
        )

        print("\nDATABASE LOADING COMPLETED SUCCESSFULLY!")

    except Exception:

        connection.rollback()

        print("\nERROR: Loading failed.")
        print("Relational transaction rolled back.")

        raise

    finally:

        connection.close()


if __name__ == "__main__":
    load_datasets()
