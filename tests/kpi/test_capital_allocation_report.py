"""Unit and deliverable tests for Sprint 5 Day 32 Capital Allocation Report."""

from pathlib import Path

import pandas as pd

from src.analytics.capital_allocation_report import (
    CAPITAL_ALLOC_COLUMNS,
    DEFAULT_CAPITAL_ALLOC_CSV,
    DEFAULT_PATTERN_CHANGES_CSV,
    EIGHT_PATTERNS,
    PATTERN_CHANGES_COLUMNS,
    build_complete_capital_allocation,
    run_capital_allocation_report,
)


def test_build_complete_capital_allocation_92_companies() -> None:
    alloc_df, dist_df, changes_df = build_complete_capital_allocation()

    assert list(alloc_df.columns) == CAPITAL_ALLOC_COLUMNS
    assert alloc_df["company_id"].nunique() == 92
    assert len(alloc_df) >= 1000

    # All 8 named patterns appear in distribution table; total = 92
    for pat in EIGHT_PATTERNS:
        assert pat in set(dist_df["pattern_label"])
    assert int(dist_df["company_count"].sum()) == 92

    assert list(changes_df.columns) == PATTERN_CHANGES_COLUMNS
    assert not changes_df.empty
    assert (changes_df["prev_pattern"] != changes_df["curr_pattern"]).all()


def test_run_capital_allocation_report_outputs(tmp_path: Path) -> None:
    ca_csv = tmp_path / "capital_allocation.csv"
    pc_csv = tmp_path / "pattern_changes.csv"

    alloc_df, dist_df, changes_df = run_capital_allocation_report(
        capital_alloc_csv=ca_csv,
        pattern_changes_csv=pc_csv,
        xlsx_path=tmp_path / "missing.xlsx",
    )

    assert ca_csv.exists()
    assert pc_csv.exists()
    assert alloc_df["company_id"].nunique() == 92
    assert int(dist_df["company_count"].sum()) == 92
    assert not changes_df.empty


def test_committed_day32_outputs_valid() -> None:
    assert DEFAULT_CAPITAL_ALLOC_CSV.exists()
    assert DEFAULT_PATTERN_CHANGES_CSV.exists()
    ca = pd.read_csv(DEFAULT_CAPITAL_ALLOC_CSV)
    pc = pd.read_csv(DEFAULT_PATTERN_CHANGES_CSV)
    assert ca["company_id"].nunique() == 92
    assert list(pc.columns) == PATTERN_CHANGES_COLUMNS
    assert (pc["prev_pattern"] != pc["curr_pattern"]).all()
