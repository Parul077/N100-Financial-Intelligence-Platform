
import pandas as pd
import pytest

from src.etl.loader import (
    load_excel,
    load_companies,
    load_source_file,
    clean_column_names,
    clean_dataframe,
)


def test_load_excel_success(tmp_path):
    """Test loading a valid Excel file."""

    file_path = tmp_path / "sample.xlsx"

    df = pd.DataFrame({
        "Company Name": [" TCS ", " INFY "],
        "Symbol": [" tcs ", " infy "]
    })

    df.to_excel(file_path, index=False)

    result = load_excel(file_path, header=0)

    assert len(result) == 2
    assert "company_name" in result.columns
    assert result.iloc[0]["company_name"] == "TCS"
    assert result.iloc[1]["symbol"] == "infy"


def test_load_excel_file_not_found():
    with pytest.raises(FileNotFoundError):
        load_excel("nonexistent.xlsx")


def test_load_excel_invalid_extension(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("test")

    with pytest.raises(ValueError):
        load_excel(file_path)


def test_clean_column_names():
    df = pd.DataFrame({
        " Company Name ": ["TCS"],
        "Stock Symbol": ["TCS"]
    })

    result = clean_column_names(df)

    assert list(result.columns) == [
        "company_name",
        "stock_symbol"
    ]


def test_clean_dataframe_removes_empty_rows():
    df = pd.DataFrame({
        "company": ["TCS", None],
        "symbol": ["TCS", None]
    })

    result = clean_dataframe(df)

    assert len(result) == 1


def test_clean_dataframe_removes_empty_columns():
    df = pd.DataFrame({
        "company": ["TCS"],
        "empty_column": [None]
    })

    result = clean_dataframe(df)

    assert "empty_column" not in result.columns


def test_clean_dataframe_trims_whitespace():
    df = pd.DataFrame({
        "company": ["  TCS  "]
    })

    result = clean_dataframe(df)

    assert result.iloc[0]["company"] == "TCS"


def test_load_companies(tmp_path):
    file_path = tmp_path / "companies.xlsx"

    df = pd.DataFrame({
        "ID": [1, 2],
        "Company Name": ["TCS", "INFY"]
    })

    # Add a title row so the actual headers are on row 2
    with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
        pd.DataFrame([["Companies Dataset"]]).to_excel(
            writer, index=False, header=False
        )
        df.to_excel(
            writer, index=False, startrow=1
        )

    result = load_companies(file_path)

    assert len(result) == 2
    assert "company_name" in result.columns


def test_load_source_file_unknown_file(tmp_path):
    file_path = tmp_path / "unknown.xlsx"

    pd.DataFrame({"value": [1]}).to_excel(
        file_path, index=False
    )

    with pytest.raises(ValueError):
        load_source_file(file_path)
