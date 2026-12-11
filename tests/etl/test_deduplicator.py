
import pandas as pd
import pytest

from src.etl.deduplicator import remove_identical_duplicates


def test_remove_identical_duplicates():
    df = pd.DataFrame({
        "id": [10, 20, 30],
        "company_id": ["TCS", "TCS", "INFY"],
        "year": ["Mar 2024", "Mar 2024", "Mar 2024"],
        "sales": [500, 500, 700]
    })

    result = remove_identical_duplicates(df)

    assert len(result) == 2
    assert result["company_id"].tolist() == ["TCS", "INFY"]


def test_preserve_conflicting_financial_records():
    df = pd.DataFrame({
        "id": [10, 20],
        "company_id": ["ABB", "ABB"],
        "year": ["Mar 2024", "Mar 2024"],
        "operating_activity": [155, 0],
        "net_cash_flow": [-31, 0]
    })

    result = remove_identical_duplicates(df)

    assert len(result) == 2


def test_original_dataframe_is_not_modified():
    df = pd.DataFrame({
        "id": [10, 20],
        "company_id": ["TCS", "TCS"],
        "year": ["Mar 2024", "Mar 2024"],
        "sales": [500, 500]
    })

    original_length = len(df)

    remove_identical_duplicates(df)

    assert len(df) == original_length


def test_empty_dataframe():
    df = pd.DataFrame(columns=["id", "company_id", "year"])

    result = remove_identical_duplicates(df)

    assert result.empty


def test_no_comparison_columns():
    df = pd.DataFrame({
        "id": [10, 20]
    })

    with pytest.raises(ValueError):
        remove_identical_duplicates(df)
