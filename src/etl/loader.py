
from pathlib import Path

import pandas as pd


# Header row configuration for each source file (zero-based)
HEADER_CONFIG = {
    "analysis.xlsx": 1,
    "balancesheet.xlsx": 1,
    "cashflow.xlsx": 1,
    "companies.xlsx": 1,
    "documents.xlsx": 1,
    "profitandloss.xlsx": 1,
    "prosandcons.xlsx": 1,
    "financial_ratios.xlsx": 0,
    "market_cap.xlsx": 0,
    "peer_groups.xlsx": 0,
    "sectors.xlsx": 0,
    "stock_prices.xlsx": 0,
}


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize DataFrame column names."""
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True)
    )

    return df


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Remove empty rows/columns and trim text values."""

    df = df.dropna(how="all")
    df = df.dropna(axis=1, how="all")

    for column in df.select_dtypes(include=["object", "str"]).columns:
        df[column] = df[column].map(
            lambda value: value.strip()
            if isinstance(value, str) else value
        )

    return df


def load_excel(
    file_path: str | Path,
    sheet_name: str | int = 0,
    header: int = 1
) -> pd.DataFrame:
    """Load and clean an Excel file."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Excel file not found: {file_path}"
        )

    if file_path.suffix.lower() not in (".xlsx", ".xlsm"):
        raise ValueError("Unsupported Excel file format.")

    df = pd.read_excel(
        file_path,
        sheet_name=sheet_name,
        header=header,
        engine="openpyxl"
    )

    df = clean_column_names(df)
    df = clean_dataframe(df)

    return df


def load_source_file(
    file_path: str | Path,
    sheet_name: str | int = 0
) -> pd.DataFrame:
    """Load a source file using its configured header row."""

    file_path = Path(file_path)

    header = HEADER_CONFIG.get(file_path.name.lower())

    if header is None:
        raise ValueError(
            f"No header configuration found for {file_path.name}"
        )

    return load_excel(
        file_path,
        sheet_name=sheet_name,
        header=header
    )


def load_companies(file_path: str | Path) -> pd.DataFrame:
    """Load the Nifty 100 companies source file."""
    return load_source_file(file_path)
