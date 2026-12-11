
import pytest

from src.etl.normaliser import normalize_ticker


@pytest.mark.parametrize(
    "input_ticker, expected",
    [
        ("AGTL", "ATGL"),
        ("agtl", "ATGL"),
        (" AGTL ", "ATGL"),
        ("ATGL", "ATGL"),
        ("WIPRO", "WIPRO"),
        (" wipro ", "WIPRO"),
        ("", None),
        (None, None),
    ],
)
def test_normalize_ticker(input_ticker, expected):
    assert normalize_ticker(input_ticker) == expected
