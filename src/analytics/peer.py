
from pathlib import Path
import sqlite3

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_PEER_MAPPING = (
    PROJECT_ROOT / "data" / "raw" / "peer_groups.xlsx"
)

DEFAULT_DB_PATH = PROJECT_ROOT / "db" / "nifty100.db"

# Exactly the 10 metrics specified in Sprint 3 Day 18.
PEER_METRICS = {
    "return_on_equity_pct": "higher",
    "roce_percentage": "higher",
    "net_profit_margin_pct": "higher",
    "debt_to_equity": "lower",
    "free_cash_flow_cr": "higher",
    "pat_cagr_5yr": "higher",
    "revenue_cagr_5yr": "higher",
    "eps_cagr_5yr": "higher",
    "interest_coverage": "higher",
    "asset_turnover": "higher",
}



def load_peer_mapping(mapping_path=None, validate_group_count=True):
    """Load and validate the original Excel peer-group assignments."""

    path = Path(mapping_path) if mapping_path else DEFAULT_PEER_MAPPING

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    if not path.exists():
        raise FileNotFoundError(f"Peer mapping not found: {path}")

    mapping = pd.read_excel(path)

    required = {
        "peer_group_name",
        "company_id",
        "is_benchmark",
    }

    missing = required - set(mapping.columns)

    if missing:
        raise ValueError(
            f"Peer mapping is missing columns: {sorted(missing)}"
        )

    mapping = mapping[
        ["peer_group_name", "company_id", "is_benchmark"]
    ].copy()

    mapping["company_id"] = (
        mapping["company_id"].astype(str).str.strip()
    )

    mapping["peer_group_name"] = (
        mapping["peer_group_name"].astype(str).str.strip()
    )

    if mapping["company_id"].duplicated().any():
        duplicates = mapping.loc[
            mapping["company_id"].duplicated(keep=False),
            "company_id",
        ].tolist()

        raise ValueError(
            f"Companies assigned to multiple peer groups: {duplicates}"
        )

    if validate_group_count and mapping["peer_group_name"].nunique() != 11:
        raise ValueError(
            "Expected exactly 11 peer groups, found "
            f"{mapping['peer_group_name'].nunique()}"
        )

    return mapping



def assign_peer_groups(data, mapping_path=None):
    """
    Assign peer groups without raising for unassigned companies.

    Unassigned companies receive the message:
    'No peer group assigned'.
    """

    mapping = load_peer_mapping(
        mapping_path,
        validate_group_count=(mapping_path is None),
    )

    result = data.merge(
        mapping,
        on="company_id",
        how="left",
        validate="many_to_one",
    )

    result["assignment_message"] = result["peer_group_name"].apply(
        lambda value: (
            "No peer group assigned"
            if pd.isna(value)
            else None
        )
    )

    return result



def _calculate_peer_percentiles_from_dataframe(data):
    """
    Backward-compatible Day 17 percentile calculation.

    Accepts a DataFrame and returns percentile ranks on a 0-100 scale.
    """

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if data.empty:
        return pd.DataFrame(columns=[
            "company_id",
            "peer_group",
            "metric",
            "metric_value",
            "percentile_rank",
            "peer_group_size",
        ])

    if "company_id" not in data.columns:
        raise ValueError("Input DataFrame must contain company_id.")

    # Preserve the original Day 17 peer assignment workflow.
    assigned = assign_peer_groups(data.copy())

    if "peer_group" not in assigned.columns:
        raise ValueError("Peer assignment did not produce peer_group.")

    lower_is_better = {
        "debt_to_equity",
    }

    excluded_columns = {
        "company_id",
        "peer_group",
        "peer_group_name",
        "broad_sector",
        "sub_sector",
        "company_name",
        "year",
        "is_benchmark",
    }

    metric_columns = [
        col for col in assigned.columns
        if col not in excluded_columns
        and pd.api.types.is_numeric_dtype(assigned[col])
    ]

    results = []

    for metric in metric_columns:
        valid = assigned[
            ["company_id", "peer_group", metric]
        ].dropna(subset=["company_id", "peer_group", metric]).copy()

        if valid.empty:
            continue

        valid["percentile_rank"] = (
            valid.groupby("peer_group")[metric]
            .rank(method="average", pct=True) * 100
        )

        if metric in lower_is_better:
            valid["percentile_rank"] = (
                100 - valid["percentile_rank"]
            )

        valid["metric"] = metric
        valid["metric_value"] = valid[metric]

        valid["peer_group_size"] = (
            valid.groupby("peer_group")[metric].transform("count")
        )

        columns = [
            "company_id",
            "peer_group",
            "metric",
            "metric_value",
            "percentile_rank",
            "peer_group_size",
        ]

        if "year" in valid.columns:
            columns.append("year")

        results.append(valid[columns])

    if not results:
        return pd.DataFrame(columns=[
            "company_id",
            "peer_group",
            "metric",
            "metric_value",
            "percentile_rank",
            "peer_group_size",
        ])

    return pd.concat(results, ignore_index=True)



def calculate_peer_percentiles(
    db_path=None,
    mapping_path=None,
):
    """
    Calculate peer percentile rankings using SQLite PERCENT_RANK().

    Rankings are calculated separately for each:
    peer group, metric, and reporting year.

    Exact duplicate observations are collapsed.
    Conflicting company/metric/year observations are excluded.
    """

    # Backward compatibility with the original Day 17 DataFrame API.
    if isinstance(db_path, pd.DataFrame):
        if mapping_path is not None:
            raise ValueError(
                "mapping_path cannot be supplied with DataFrame input."
            )

        return _calculate_peer_percentiles_from_dataframe(db_path)

    # Day 18 SQLite implementation.
    db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH

    mapping = load_peer_mapping(
        mapping_path,
        validate_group_count=(mapping_path is None),
    )

    mapping = load_peer_mapping(
        mapping_path,
        validate_group_count=(mapping_path is None),
    )

    expected_columns = [
        "company_id",
        "peer_group_name",
        "metric",
        "value",
        "percentile_rank",
        "year",
    ]

    with sqlite3.connect(db_path) as conn:

        # Make the Excel assignments available to the SQL query.
        mapping.to_sql(
            "temp_peer_mapping",
            conn,
            if_exists="replace",
            index=False,
        )

        # Identify companies in the financial database that have no
        # corresponding assignment in the original Excel workbook.
        unassigned = pd.read_sql_query(
            """
            SELECT DISTINCT f.company_id
            FROM financial_ratios f
            LEFT JOIN temp_peer_mapping p
                ON f.company_id = p.company_id
            WHERE p.company_id IS NULL
            ORDER BY f.company_id
            """,
            conn,
        )

        # Build a long-format metric dataset, deduplicate exact copies,
        # exclude conflicting values, and calculate SQL percentiles.
        query = """
        WITH raw_values AS (

            SELECT
                f.company_id,
                p.peer_group_name,
                'return_on_equity_pct' AS metric,
                CAST(f.return_on_equity_pct AS REAL) AS value,
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'roce_percentage',
                CAST(c.roce_percentage AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id
            JOIN companies c
                ON f.company_id = c.id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'net_profit_margin_pct',
                CAST(f.net_profit_margin_pct AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'debt_to_equity',
                CAST(f.debt_to_equity AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'free_cash_flow_cr',
                CAST(f.free_cash_flow_cr AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'pat_cagr_5yr',
                CAST(f.pat_cagr_5yr AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'revenue_cagr_5yr',
                CAST(f.revenue_cagr_5yr AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'eps_cagr_5yr',
                CAST(f.eps_cagr_5yr AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'interest_coverage',
                CAST(f.interest_coverage AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id

            UNION ALL

            SELECT
                f.company_id,
                p.peer_group_name,
                'asset_turnover',
                CAST(f.asset_turnover AS REAL),
                f.year
            FROM financial_ratios f
            JOIN temp_peer_mapping p
                ON f.company_id = p.company_id
        ),

        non_null_values AS (
            SELECT *
            FROM raw_values
            WHERE value IS NOT NULL
              AND year IS NOT NULL
        ),

        deduplicated AS (
            SELECT DISTINCT
                company_id,
                peer_group_name,
                metric,
                value,
                year
            FROM non_null_values
        ),

        conflict_counts AS (
            SELECT
                company_id,
                peer_group_name,
                metric,
                year,
                COUNT(*) AS distinct_value_count
            FROM deduplicated
            GROUP BY
                company_id,
                peer_group_name,
                metric,
                year
        ),

        valid_values AS (
            SELECT d.*
            FROM deduplicated d
            JOIN conflict_counts c
              ON d.company_id = c.company_id
             AND d.peer_group_name = c.peer_group_name
             AND d.metric = c.metric
             AND d.year = c.year
            WHERE c.distinct_value_count = 1
        ),

        ranked AS (
            SELECT
                company_id,
                peer_group_name,
                metric,
                value,

                CASE
                    WHEN metric = 'debt_to_equity'
                    THEN 1.0 - PERCENT_RANK() OVER (
                        PARTITION BY
                            peer_group_name,
                            metric,
                            year
                        ORDER BY value ASC
                    )

                    ELSE PERCENT_RANK() OVER (
                        PARTITION BY
                            peer_group_name,
                            metric,
                            year
                        ORDER BY value ASC
                    )
                END AS percentile_rank,

                year

            FROM valid_values
        )

        SELECT
            company_id,
            peer_group_name,
            metric,
            value,
            percentile_rank,
            year
        FROM ranked
        ORDER BY
            year,
            peer_group_name,
            metric,
            company_id
        """

        result = pd.read_sql_query(query, conn)

        conn.execute("DROP TABLE IF EXISTS temp_peer_mapping")

    result = result[expected_columns]

    result.attrs["unassigned_companies"] = (
        unassigned["company_id"].tolist()
    )

    result.attrs["unassigned_message"] = (
        "No peer group assigned"
        if not unassigned.empty
        else None
    )

    return result


def populate_peer_percentiles(
    db_path=None,
    mapping_path=None,
):
    """
    Populate peer_percentiles transactionally.

    Preserve the previous Day 17 table as peer_percentiles_day17_backup.
    """

    db_path = Path(db_path) if db_path else DEFAULT_DB_PATH

    result = calculate_peer_percentiles(
        db_path=db_path,
        mapping_path=mapping_path,
    )

    expected = {
        "company_id",
        "peer_group_name",
        "metric",
        "value",
        "percentile_rank",
        "year",
    }

    if set(result.columns) != expected:
        raise ValueError("Unexpected peer percentile output schema.")

    if result.empty:
        raise ValueError("No peer percentile records were generated.")

    if not result["percentile_rank"].between(0, 1).all():
        raise ValueError("Percentile ranks outside the 0-1 range.")

    with sqlite3.connect(db_path) as conn:

        conn.execute("BEGIN")

        backup_exists = conn.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'peer_percentiles_day17_backup'
            """
        ).fetchone()

        old_table_exists = conn.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'peer_percentiles'
            """
        ).fetchone()

        if old_table_exists and not backup_exists:
            conn.execute("""
                ALTER TABLE peer_percentiles
                RENAME TO peer_percentiles_day17_backup
            """)

        elif old_table_exists and backup_exists:
            raise RuntimeError(
                "Both old table and backup already exist. "
                "Review database state before replacing anything."
            )

        conn.execute("""
            CREATE TABLE peer_percentiles (
                company_id TEXT NOT NULL,
                peer_group_name TEXT NOT NULL,
                metric TEXT NOT NULL,
                value REAL,
                percentile_rank REAL,
                year TEXT NOT NULL,
                PRIMARY KEY (
                    company_id,
                    peer_group_name,
                    metric,
                    year
                )
            )
        """)

        result.to_sql(
            "peer_percentiles",
            conn,
            if_exists="append",
            index=False,
        )

        count = conn.execute(
            "SELECT COUNT(*) FROM peer_percentiles"
        ).fetchone()[0]

        conn.commit()

    return {
        "records_inserted": count,
        "unassigned_companies": result.attrs.get(
            "unassigned_companies", []
        ),
        "unassigned_message": result.attrs.get(
            "unassigned_message"
        ),
    }


def run_peer_analysis(db_path=None, mapping_path=None):
    """Calculate and return peer percentile rankings."""

    return calculate_peer_percentiles(
        db_path=db_path,
        mapping_path=mapping_path,
    )
