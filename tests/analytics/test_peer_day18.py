
import sqlite3

import pandas as pd
import pytest

from src.analytics.peer import (
    PEER_METRICS,
    assign_peer_groups,
    calculate_peer_percentiles,
    load_peer_mapping,
)


def test_exactly_ten_metrics():
    assert len(PEER_METRICS) == 10


def test_debt_to_equity_is_lower_is_better():
    assert PEER_METRICS["debt_to_equity"] == "lower"


def test_excel_mapping_contains_eleven_groups():
    mapping = load_peer_mapping()

    assert mapping["peer_group_name"].nunique() == 11
    assert mapping["company_id"].nunique() == 56


def test_excel_mapping_preserves_benchmark_flag():
    mapping = load_peer_mapping()

    assert "is_benchmark" in mapping.columns
    assert mapping["is_benchmark"].sum() == 11


def test_unassigned_company_does_not_raise():
    data = pd.DataFrame({
        "company_id": ["HDFCBANK", "UNKNOWN_COMPANY"],
        "value": [10, 20],
    })

    result = assign_peer_groups(data)

    unknown = result[
        result["company_id"] == "UNKNOWN_COMPANY"
    ]

    assert len(unknown) == 1
    assert pd.isna(unknown.iloc[0]["peer_group_name"])
    assert (
        unknown.iloc[0]["assignment_message"]
        == "No peer group assigned"
    )


def test_sql_percentile_output_schema():
    result = calculate_peer_percentiles()

    expected = [
        "company_id",
        "peer_group_name",
        "metric",
        "value",
        "percentile_rank",
        "year",
    ]

    assert result.columns.tolist() == expected


def test_all_ten_metrics_are_calculated():
    result = calculate_peer_percentiles()

    assert set(result["metric"].unique()) == set(PEER_METRICS)


def test_percentiles_are_between_zero_and_one():
    result = calculate_peer_percentiles()

    assert result["percentile_rank"].between(0, 1).all()


def test_no_duplicate_output_keys():
    result = calculate_peer_percentiles()

    keys = [
        "company_id",
        "peer_group_name",
        "metric",
        "year",
    ]

    assert not result.duplicated(keys).any()


def test_unassigned_companies_are_reported():
    result = calculate_peer_percentiles()

    assert result.attrs["unassigned_message"] == (
        "No peer group assigned"
    )

    assert len(result.attrs["unassigned_companies"]) == 36


def test_debt_to_equity_ranking_is_inverted(tmp_path):
    db_path = tmp_path / "test.db"

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE financial_ratios (
                id TEXT,
                company_id TEXT,
                year TEXT,
                net_profit_margin_pct REAL,
                return_on_equity_pct REAL,
                debt_to_equity REAL,
                free_cash_flow_cr REAL,
                pat_cagr_5yr REAL,
                revenue_cagr_5yr REAL,
                eps_cagr_5yr REAL,
                interest_coverage REAL,
                asset_turnover REAL
            )
        """)

        conn.execute("""
            CREATE TABLE companies (
                id TEXT,
                roce_percentage REAL
            )
        """)

        conn.executemany("""
            INSERT INTO financial_ratios VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, [
            ("1", "HDFCBANK", "Mar 2024",
             10, 20, 0.1, 100, 10, 10, 10, 5, 1),
            ("2", "ICICIBANK", "Mar 2024",
             10, 20, 0.5, 100, 10, 10, 10, 5, 1),
            ("3", "AXISBANK", "Mar 2024",
             10, 20, 1.0, 100, 10, 10, 10, 5, 1),
        ])

        conn.executemany("""
            INSERT INTO companies VALUES (?, ?)
        """, [
            ("HDFCBANK", 20),
            ("ICICIBANK", 25),
            ("AXISBANK", 30),
        ])

    mapping = pd.DataFrame({
        "peer_group_name": ["Private Banks"] * 3,
        "company_id": ["HDFCBANK", "ICICIBANK", "AXISBANK"],
        "is_benchmark": [True, False, False],
    })

    mapping_path = tmp_path / "peer_groups.xlsx"
    mapping.to_excel(mapping_path, index=False)

    result = calculate_peer_percentiles(
        db_path=db_path,
        mapping_path=mapping_path,
    )

    debt = result[
        result["metric"] == "debt_to_equity"
    ].set_index("company_id")

    assert debt.loc["HDFCBANK", "percentile_rank"] == 1.0
    assert debt.loc["ICICIBANK", "percentile_rank"] == 0.5
    assert debt.loc["AXISBANK", "percentile_rank"] == 0.0
