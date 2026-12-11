
import pandas as pd


def remove_identical_duplicates(
    df: pd.DataFrame,
    ignore_columns: tuple = ("id",)
) -> pd.DataFrame:
    """
    Remove records that are identical except for ignored columns.

    For financial datasets, record IDs may differ even when
    all company, year, and financial values are identical.

    Conflicting financial records are preserved.
    The original DataFrame is not modified.
    """

    if df.empty:
        return df.copy()

    comparison_columns = [
        column
        for column in df.columns
        if column not in ignore_columns
    ]

    if not comparison_columns:
        raise ValueError(
            "No columns available for duplicate comparison."
        )

    cleaned_df = df.drop_duplicates(
        subset=comparison_columns,
        keep="first"
    ).copy()

    return cleaned_df
