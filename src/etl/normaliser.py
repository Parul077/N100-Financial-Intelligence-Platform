
import re
from datetime import datetime

import pandas as pd


def normalize_year(value):
    """
    Normalize financial year values into YYYY-MM format.

    Examples:
        Mar-23      -> 2023-03
        FY24        -> 2024-03
        FY2024      -> 2024-03
        Dec-22      -> 2022-12
        2019        -> 2019-03
        2020-01     -> 2020-01
        2020-01-01  -> 2020-01

    Returns None for missing or invalid values. Special reporting periods
    such as TTM are intentionally not converted into calendar years.
    """

    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    # Handle financial year formats: FY24, FY2024
    match = re.fullmatch(r"FY\s*(\d{2}|\d{4})", value, re.IGNORECASE)

    if match:
        year_text = match.group(1)
        year = int(year_text)

        if len(year_text) == 2:
            year += 2000 if year <= 49 else 1900

        if 1900 <= year <= 2100:
            return f"{year:04d}-03"

        return None

    # Handle YYYY-MM format
    match = re.fullmatch(r"(\d{4})-(\d{2})", value)

    if match:
        year, month = map(int, match.groups())

        if 1900 <= year <= 2100 and 1 <= month <= 12:
            return f"{year:04d}-{month:02d}"

        return None

    # Handle YYYY format
    if re.fullmatch(r"\d{4}", value):
        year = int(value)

        if 1900 <= year <= 2100:
            return f"{year:04d}-03"

        return None

    # Handle month-year formats: Mar-23, December 2022
    match = re.fullmatch(
        r"([A-Za-z]{3,9})[-\s]+(\d{2}|\d{4})",
        value
    )

    if match:
        month_text, year_text = match.groups()

        month = None

        for month_format in ("%b", "%B"):
            try:
                month = datetime.strptime(
                    month_text.title(),
                    month_format
                ).month
                break
            except ValueError:
                continue

        if month is None:
            return None

        year = int(year_text)

        if len(year_text) == 2:
            year += 2000 if year <= 49 else 1900

        if 1900 <= year <= 2100:
            return f"{year:04d}-{month:02d}"

        return None

    # Handle full date formats: 2020-01-01
    parsed = pd.to_datetime(value, errors="coerce")

    if pd.notna(parsed) and 1900 <= parsed.year <= 2100:
        return parsed.strftime("%Y-%m")

    return None



# Explicit corrections for confirmed source ticker inconsistencies
TICKER_ALIASES = {
    "AGTL": "ATGL",
}


def normalize_ticker(ticker):
    # Handle None, NaN, pd.NA and other missing values
    if pd.isna(ticker):
        return None

    ticker = str(ticker).strip().upper()

    if not ticker:
        return None

    return TICKER_ALIASES.get(ticker, ticker)

