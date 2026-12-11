
import pytest
import pandas as pd

from src.etl.normaliser import normalize_year, normalize_ticker


@pytest.mark.parametrize(
    "value, expected",
    [
        # Standard year formats
        ("2019", "2019-03"),
        ("2020", "2020-03"),
        (2018, "2018-03"),

        # Month-year formats
        ("Dec 2012", "2012-12"),
        ("Mar-13", "2013-03"),
        ("Jan 2020", "2020-01"),
        ("September 2021", "2021-09"),
        ("Dec-22", "2022-12"),

        # Financial year formats
        ("FY24", "2024-03"),
        ("FY2024", "2024-03"),
        ("fy23", "2023-03"),

        # Full date formats
        ("2020-01-01", "2020-01"),
        ("2015-06-30", "2015-06"),

        # Two-digit year boundary
        ("Mar-49", "2049-03"),
        ("Mar-50", "1950-03"),

        # Existing YYYY-MM format
        ("2020-01", "2020-01"),
        ("2022-12", "2022-12"),

        # Whitespace
        ("  2019  ", "2019-03"),
        (" Dec 2012 ", "2012-12"),

        # Missing and invalid values
        (None, None),
        (float("nan"), None),
        ("", None),
        ("invalid", None),
        ("not a date", None),
        ("1899", None),
        ("2101", None),
        ("Jan 1800", None),
        ("Jan 2200", None),

        # Invalid months
        ("2020-13", None),
        ("2020-00", None),
    ]
)
def test_normalize_year(value, expected):
    assert normalize_year(value) == expected


def test_normalize_year_with_pandas_na():
    assert normalize_year(pd.NA) is None


def test_normalize_year_with_pandas_nat():
    assert normalize_year(pd.NaT) is None


@pytest.mark.parametrize(
    "value, expected",
    [
        ("hdfcbank", "HDFCBANK"),
        ("  hdfcbank ", "HDFCBANK"),
        ("tcs", "TCS"),
        ("INFY", "INFY"),
        ("Reliance", "RELIANCE"),
        ("Bajaj-Auto", "BAJAJ-AUTO"),
        ("  axisbank  ", "AXISBANK"),
        (None, None),
        (float("nan"), None),
    ]
)
def test_normalize_ticker(value, expected):
    assert normalize_ticker(value) == expected


def test_normalize_ticker_with_pandas_na():
    assert normalize_ticker(pd.NA) is None


def test_normalize_ticker_corrects_agtl_to_atgl():
    assert normalize_ticker("AGTL") == "ATGL"


def test_normalize_ticker_preserves_atgl():
    assert normalize_ticker("ATGL") == "ATGL"


def test_normalize_ticker_handles_lowercase_alias():
    assert normalize_ticker("agtl") == "ATGL"
