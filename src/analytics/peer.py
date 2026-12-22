from pathlib import Path
import sqlite3

import pandas as pd
import yaml

from src.screener.engine import load_screener_data


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PEER_CONFIG = PROJECT_ROOT / "config" / "peer_groups.yaml"

PEER_METRICS = {
    "return_on_equity_pct": "higher",
    "roce_percentage": "higher",
    "net_profit_margin_pct": "higher",
    "revenue_cagr_5yr": "higher",
    "pat_cagr_5yr": "higher",
    "eps_cagr_5yr": "higher",
    "debt_to_equity": "lower",
    "interest_coverage": "higher",
    "pe_ratio": "lower",
    "pb_ratio": "lower",
    "dividend_yield_pct": "higher",
}


def load_peer_mapping(config_path=None):
    path = Path(config_path) if config_path else DEFAULT_PEER_CONFIG

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    groups = config.get("peer_groups", {})

    if len(groups) != 11:
        raise ValueError(
            f"Expected exactly 11 peer groups, found {len(groups)}"
        )

    return groups


def assign_peer_groups(data, config_path=None):
    groups = load_peer_mapping(config_path)

    with sqlite3.connect(PROJECT_ROOT / "db" / "nifty100.db") as conn:
        sectors = pd.read_sql_query(
            """
            SELECT company_id, broad_sector, sub_sector
            FROM sectors
            """,
            conn
        )

    assignments = []

    for peer_group, sub_sectors in groups.items():
        for sub_sector in sub_sectors:

            matches = sectors[
                sectors["sub_sector"] == sub_sector
            ]

            # Conglomerates must be disambiguated using broad_sector.
            if sub_sector == "Conglomerates":
                if peer_group == "Energy & Utilities":
                    matches = matches[
                        matches["broad_sector"] == "Energy"
                    ]

                elif peer_group == "Industrials & Capital Goods":
                    matches = matches[
                        matches["broad_sector"] == "Industrials"
                    ]

                else:
                    continue

            for _, row in matches.iterrows():
                assignments.append({
                    "company_id": row["company_id"],
                    "peer_group": peer_group,
                    "sub_sector": row["sub_sector"],
                })

    mapping = pd.DataFrame(assignments)

    if mapping.empty:
        raise ValueError("No peer-group assignments were generated.")

    duplicates = mapping[
        mapping.duplicated("company_id", keep=False)
    ]

    if not duplicates.empty:
        raise ValueError(
            "Companies assigned to multiple peer groups:\n"
            + duplicates.to_string(index=False)
        )

    result = data.merge(
        mapping[["company_id", "peer_group"]],
        on="company_id",
        how="left",
        validate="one_to_one",
    )

    if result["peer_group"].isna().any():
        missing = result.loc[
            result["peer_group"].isna(), "company_id"
        ].tolist()

        raise ValueError(f"Unassigned companies: {missing}")

    return result


def calculate_peer_percentiles(data, config_path=None):
    grouped = assign_peer_groups(data, config_path)

    records = []

    for peer_group, group in grouped.groupby("peer_group"):
        group_size = group["company_id"].nunique()

        for metric, direction in PEER_METRICS.items():
            if metric not in group.columns:
                continue

            values = pd.to_numeric(
                group[metric],
                errors="coerce"
            ).replace([float("inf"), float("-inf")], pd.NA)

            valid = values.dropna()

            if valid.empty:
                continue

            percentile = valid.rank(
                method="average",
                pct=True
            ) * 100

            if direction == "lower":
                percentile = 100 - percentile

            for index, score in percentile.items():
                records.append({
                    "company_id": group.loc[index, "company_id"],
                    "peer_group": peer_group,
                    "metric": metric,
                    "metric_value": values.loc[index],
                    "percentile_rank": round(float(score), 2),
                    "peer_group_size": group_size,
                })

    return pd.DataFrame(records)


def run_peer_analysis(db_path=None, config_path=None):
    data = load_screener_data(db_path=db_path)

    return calculate_peer_percentiles(
        data,
        config_path=config_path,
    )
