"""Unit and output validation tests for Sprint 5 Day 31 Cash Flow Intelligence."""

from pathlib import Path

import pandas as pd

from src.analytics.cashflow_kpis import (
    DEFAULT_DISTRESS_CSV,
    DEFAULT_INTELLIGENCE_XLSX,
    DISTRESS_CSV_COLUMNS,
    REQUIRED_INTELLIGENCE_COLUMNS,
    detect_deleveraging,
    detect_distress_signal,
    run_cashflow_intelligence,
)


def test_detect_distress_signal() -> None:
    assert detect_distress_signal(-100.0, 50.0) is True
    assert detect_distress_signal(100.0, 50.0) is False
    assert detect_distress_signal(-100.0, -50.0) is False
    assert detect_distress_signal(None, 50.0) is False


def test_detect_deleveraging() -> None:
    assert detect_deleveraging(-50.0, 500.0, 400.0) is True
    assert detect_deleveraging(-50.0, 400.0, 500.0) is False
    assert detect_deleveraging(50.0, 500.0, 400.0) is False
    assert detect_deleveraging(-50.0, None, 400.0) is False


def test_run_cashflow_intelligence_real_universe(tmp_path: Path) -> None:
    xlsx_out = tmp_path / "cashflow_intelligence.xlsx"
    csv_out = tmp_path / "distress_alerts.csv"

    intel_df, alerts_df = run_cashflow_intelligence(xlsx_path=xlsx_out, csv_path=csv_out)

    assert len(intel_df) == 92
    for col in REQUIRED_INTELLIGENCE_COLUMNS:
        assert col in intel_df.columns
    assert xlsx_out.exists()
    assert csv_out.exists()
    assert len(alerts_df) == int(intel_df["distress_flag"].sum())
    assert list(alerts_df.columns) == DISTRESS_CSV_COLUMNS
    assert (alerts_df["cfo_cr"] < 0).all()
    assert (alerts_df["cff_cr"] > 0).all()


def test_committed_day31_deliverables_valid() -> None:
    assert DEFAULT_INTELLIGENCE_XLSX.exists()
    assert DEFAULT_DISTRESS_CSV.exists()
    xl = pd.read_excel(DEFAULT_INTELLIGENCE_XLSX, sheet_name="Cash Flow Intelligence")
    assert len(xl) == 92
    for col in REQUIRED_INTELLIGENCE_COLUMNS:
        assert col in xl.columns
    alerts = pd.read_csv(DEFAULT_DISTRESS_CSV)
    assert (alerts["cfo_cr"] < 0).all()
    assert (alerts["cff_cr"] > 0).all()
