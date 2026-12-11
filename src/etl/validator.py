
import re
from urllib.request import Request, urlopen

import pandas as pd

from src.etl.normaliser import normalize_year, normalize_ticker


# Standard output columns for validation failures
FAILURE_COLUMNS = [
    "rule_id",
    "company_id",
    "year",
    "field",
    "issue",
    "severity",
]


def _add_issue(issues, rule_id, row=None, field="", issue="", severity="WARNING",
               company_id=None, year=None):
    """Add one validation issue to the results list."""

    if row is not None:
        company_id = row.get("company_id", company_id)
        year = row.get("year", year)

    issues.append({
        "rule_id": rule_id,
        "company_id": company_id,
        "year": year,
        "field": field,
        "issue": issue,
        "severity": severity,
    })


def _get_table(data, filename):
    """Return a DataFrame for a source filename, or an empty DataFrame."""

    return data.get(filename, pd.DataFrame())


def _normalised_ids(series):
    """Return company IDs in the standard uppercase format."""

    return series.map(normalize_ticker)


def _check_url(url, timeout=8):
    """Check whether a URL responds with HTTP status 200."""

    if pd.isna(url) or not str(url).strip():
        return False

    try:
        request = Request(
            str(url).strip(),
            method="HEAD",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urlopen(request, timeout=timeout) as response:
            return response.status == 200
    except Exception:
        return False


def validate_data(data, check_urls=False):
    """
    Run the project's 16 data-quality checks.

    Parameters
    ----------
    data : dict
        Dictionary containing source DataFrames.
        Example: {"companies.xlsx": companies_df, ...}

    check_urls : bool
        If True, check annual-report URLs using HTTP HEAD requests.
        Defaults to False to avoid external network requests.

    Returns
    -------
    pandas.DataFrame
        Validation issues with rule ID, company, year, field,
        issue description, and severity.
    """

    issues = []

    companies = _get_table(data, "companies.xlsx")
    pnl = _get_table(data, "profitandloss.xlsx")
    balance = _get_table(data, "balancesheet.xlsx")
    cashflow = _get_table(data, "cashflow.xlsx")
    documents = _get_table(data, "documents.xlsx")

    # ---------------------------------------------------------
    # DQ-01: Company Primary Key Uniqueness
    # companies.id must be unique.
    # ---------------------------------------------------------
    if not companies.empty and "id" in companies.columns:
        # Compare normalized IDs so values such as "abc" and "ABC"
        # are treated as the same company key.
        normalized_ids = companies["id"].map(normalize_ticker)
        duplicate_mask = normalized_ids.duplicated(keep=False) & normalized_ids.notna()

        for index, row in companies.loc[duplicate_mask].iterrows():
            _add_issue(
                issues, "DQ-01",
                field="id",
                issue="Duplicate company primary key.",
                severity="CRITICAL",
                company_id=normalize_ticker(row.get("id")),
            )

    # ---------------------------------------------------------
    # DQ-02: Annual Primary Key Uniqueness
    # (company_id, year) must be unique in P&L, BS and CF.
    # ---------------------------------------------------------
    annual_tables = {
        "profitandloss.xlsx": pnl,
        "balancesheet.xlsx": balance,
        "cashflow.xlsx": cashflow,
    }

    for table_name, df in annual_tables.items():
        required = {"company_id", "year"}

        if df.empty or not required.issubset(df.columns):
            continue

        duplicates = df[df.duplicated(
            subset=["company_id", "year"], keep=False
        )]

        for _, row in duplicates.iterrows():
            _add_issue(
                issues, "DQ-02", row,
                field="company_id, year",
                issue=f"Duplicate company-year record in {table_name}.",
                severity="CRITICAL",
            )

    # ---------------------------------------------------------
    # DQ-03: Foreign Key Integrity
    # Every child-table company_id must exist in companies.id.
    # ---------------------------------------------------------
    if not companies.empty and "id" in companies.columns:
        valid_company_ids = set(
            companies["id"].dropna().map(normalize_ticker)
        )

        for table_name, df in data.items():
            if table_name == "companies.xlsx" or df.empty:
                continue

            if "company_id" not in df.columns:
                continue

            for _, row in df.iterrows():
                company_id = normalize_ticker(row["company_id"])

                if company_id is None:
                    _add_issue(
                        issues, "DQ-03", row,
                        field="company_id",
                        issue=f"Company ID is missing in {table_name}.",
                        severity="CRITICAL",
                    )
                elif company_id not in valid_company_ids:
                    _add_issue(
                        issues, "DQ-03", row,
                        field="company_id",
                        issue=f"Company ID not found in companies table ({table_name}).",
                        severity="CRITICAL",
                    )

    # ---------------------------------------------------------
    # DQ-04: Balance Sheet Balance
    # Absolute difference / total_assets must be below 1%.
    # ---------------------------------------------------------
    required = {"total_assets", "total_liabilities"}

    if not balance.empty and required.issubset(balance.columns):
        for _, row in balance.iterrows():
            assets = pd.to_numeric(row["total_assets"], errors="coerce")
            liabilities = pd.to_numeric(
                row["total_liabilities"], errors="coerce"
            )

            if pd.notna(assets) and pd.notna(liabilities) and assets != 0:
                difference = abs(assets - liabilities) / abs(assets)

                if difference >= 0.01:
                    _add_issue(
                        issues, "DQ-04", row,
                        field="total_assets",
                        issue=f"Balance sheet difference is {difference:.2%}.",
                        severity="WARNING",
                    )

    # ---------------------------------------------------------
    # DQ-05: Operating Profit Margin Cross-Check
    # |source OPM - calculated OPM| must be below 1 percentage point.
    # ---------------------------------------------------------
    required = {"sales", "operating_profit", "opm_percentage"}

    if not pnl.empty and required.issubset(pnl.columns):
        for _, row in pnl.iterrows():
            sales = pd.to_numeric(row["sales"], errors="coerce")
            operating_profit = pd.to_numeric(
                row["operating_profit"], errors="coerce"
            )
            source_opm = pd.to_numeric(
                row["opm_percentage"], errors="coerce"
            )

            if (
                pd.notna(sales)
                and sales != 0
                and pd.notna(operating_profit)
                and pd.notna(source_opm)
            ):
                calculated_opm = operating_profit / sales * 100

                if abs(source_opm - calculated_opm) >= 1.0:
                    _add_issue(
                        issues, "DQ-05", row,
                        field="opm_percentage",
                        issue=(
                            f"Source OPM ({source_opm}) differs from "
                            f"calculated OPM ({calculated_opm:.2f})."
                        ),
                        severity="WARNING",
                    )

    # ---------------------------------------------------------
    # DQ-06: Positive Sales
    # Sales must be positive for non-bank companies.
    # ---------------------------------------------------------
    if not pnl.empty and "sales" in pnl.columns:
        sector_df = _get_table(data, "sectors.xlsx")
        bank_ids = set()

        if {"company_id", "broad_sector"}.issubset(sector_df.columns):
            bank_mask = sector_df["broad_sector"].astype(str).str.contains(
                r"bank|nbfc", case=False, na=False
            )
            bank_ids = set(
                sector_df.loc[bank_mask, "company_id"].map(normalize_ticker)
            )

        for _, row in pnl.iterrows():
            sales = pd.to_numeric(row["sales"], errors="coerce")
            company_id = normalize_ticker(row.get("company_id"))

            if (
                pd.notna(sales)
                and sales <= 0
                and company_id not in bank_ids
            ):
                _add_issue(
                    issues, "DQ-06", row,
                    field="sales",
                    issue="Sales must be greater than zero for non-bank companies.",
                    severity="WARNING",
                )

    # ---------------------------------------------------------
    # DQ-07: Year Format
    # Normalized year must match YYYY-MM.
    # ---------------------------------------------------------
    for table_name, df in data.items():
        if df.empty or "year" not in df.columns:
            continue

        for _, row in df.iterrows():
            raw_year = row["year"]
            normalized_year = normalize_year(raw_year)

            # TTM is a recognized trailing-twelve-month reporting period,
            # not a calendar year. Preserve it as a special period rather
            # than incorrectly reporting it as a malformed year.
            is_ttm = isinstance(raw_year, str) and raw_year.strip().upper() == "TTM"

            if not is_ttm and (
                normalized_year is None
                or not re.fullmatch(r"\d{4}-\d{2}", str(normalized_year))
            ):
                _add_issue(
                    issues, "DQ-07", row,
                    field="year",
                    issue=f"Year could not be normalized: {raw_year}",
                    severity="CRITICAL",
                )

    # ---------------------------------------------------------
    # DQ-08: Ticker Format
    # Normalize to uppercase and check length of 2–12 characters.
    # ---------------------------------------------------------
    for table_name, df in data.items():
        if df.empty:
            continue

        id_column = "id" if table_name == "companies.xlsx" else "company_id"

        if id_column not in df.columns:
            continue

        for _, row in df.iterrows():
            ticker = normalize_ticker(row[id_column])

            if ticker is not None and not 2 <= len(ticker) <= 12:
                _add_issue(
                    issues, "DQ-08", row,
                    field=id_column,
                    issue=f"Ticker length must be 2–12 characters: {ticker}",
                    severity="CRITICAL",
                )

    # ---------------------------------------------------------
    # DQ-09: Net Cash Check
    # Difference between net_cash_flow and CFO + CFI + CFF
    # must be within Rs. 10 crore.
    # ---------------------------------------------------------
    required = {
        "operating_activity",
        "investing_activity",
        "financing_activity",
        "net_cash_flow",
    }

    if not cashflow.empty and required.issubset(cashflow.columns):
        for _, row in cashflow.iterrows():
            cfo = pd.to_numeric(row["operating_activity"], errors="coerce")
            cfi = pd.to_numeric(row["investing_activity"], errors="coerce")
            cff = pd.to_numeric(row["financing_activity"], errors="coerce")
            net_cash = pd.to_numeric(row["net_cash_flow"], errors="coerce")

            if all(pd.notna(v) for v in [cfo, cfi, cff, net_cash]):
                calculated = cfo + cfi + cff

                if abs(net_cash - calculated) > 10:
                    _add_issue(
                        issues, "DQ-09", row,
                        field="net_cash_flow",
                        issue=(
                            f"Net cash flow differs from component total "
                            f"by {abs(net_cash - calculated):.2f} Cr."
                        ),
                        severity="WARNING",
                    )

    # ---------------------------------------------------------
    # DQ-10: Non-Negative Fixed Assets
    # fixed_assets must be >= 0.
    # ---------------------------------------------------------
    if not balance.empty and "fixed_assets" in balance.columns:
        for _, row in balance.iterrows():
            value = pd.to_numeric(row["fixed_assets"], errors="coerce")

            if pd.notna(value) and value < 0:
                _add_issue(
                    issues, "DQ-10", row,
                    field="fixed_assets",
                    issue="Fixed assets cannot be negative.",
                    severity="WARNING",
                )

    # ---------------------------------------------------------
    # DQ-11: Tax Rate Range
    # Tax percentage must be between 0 and 60.
    # ---------------------------------------------------------
    if not pnl.empty and "tax_percentage" in pnl.columns:
        for _, row in pnl.iterrows():
            tax = pd.to_numeric(row["tax_percentage"], errors="coerce")

            if pd.notna(tax) and not 0 <= tax <= 60:
                _add_issue(
                    issues, "DQ-11", row,
                    field="tax_percentage",
                    issue=f"Tax percentage is outside 0–60: {tax}.",
                    severity="WARNING",
                )

    # ---------------------------------------------------------
    # DQ-12: Dividend Payout Cap
    # Dividend payout must not exceed 200%.
    # ---------------------------------------------------------
    if not pnl.empty and "dividend_payout" in pnl.columns:
        for _, row in pnl.iterrows():
            payout = pd.to_numeric(row["dividend_payout"], errors="coerce")

            if pd.notna(payout) and payout > 200:
                _add_issue(
                    issues, "DQ-12", row,
                    field="dividend_payout",
                    issue=f"Dividend payout exceeds 200%: {payout}.",
                    severity="WARNING",
                )

    # ---------------------------------------------------------
    # DQ-13: Annual Report URL Validity
    # Optional HTTP HEAD check; failures are warnings only.
    # ---------------------------------------------------------
    if check_urls and not documents.empty and "annual_report" in documents.columns:
        for _, row in documents.iterrows():
            url = row["annual_report"]

            if pd.notna(url) and str(url).strip():
                if not _check_url(url):
                    _add_issue(
                        issues, "DQ-13", row,
                        field="annual_report",
                        issue=f"Annual report URL did not return HTTP 200: {url}",
                        severity="WARNING",
                    )

    # ---------------------------------------------------------
    # DQ-14: EPS Sign Consistency
    # EPS should be positive when net profit is positive.
    # ---------------------------------------------------------
    required = {"net_profit", "eps"}

    if not pnl.empty and required.issubset(pnl.columns):
        for _, row in pnl.iterrows():
            net_profit = pd.to_numeric(row["net_profit"], errors="coerce")
            eps = pd.to_numeric(row["eps"], errors="coerce")

            if (
                pd.notna(net_profit)
                and pd.notna(eps)
                and net_profit > 0
                and eps <= 0
            ):
                _add_issue(
                    issues, "DQ-14", row,
                    field="eps",
                    issue="EPS is not positive although net profit is positive.",
                    severity="WARNING",
                )

    # ---------------------------------------------------------
    # DQ-15: Strict Balance Sheet Equality
    # Informational check after DQ-04.
    # ---------------------------------------------------------
    if not balance.empty and {
        "total_assets", "total_liabilities"
    }.issubset(balance.columns):
        for _, row in balance.iterrows():
            assets = pd.to_numeric(row["total_assets"], errors="coerce")
            liabilities = pd.to_numeric(
                row["total_liabilities"], errors="coerce"
            )

            if (
                pd.notna(assets)
                and pd.notna(liabilities)
                and assets != liabilities
            ):
                _add_issue(
                    issues, "DQ-15", row,
                    field="total_assets, total_liabilities",
                    issue="Total assets and total liabilities are not exactly equal.",
                    severity="INFO",
                )

    # ---------------------------------------------------------
    # DQ-16: Company Coverage Check
    # Each company should have at least 5 distinct years in P&L,
    # Balance Sheet and Cash Flow.
    # ---------------------------------------------------------
    for table_name, df in annual_tables.items():
        if df.empty or not {"company_id", "year"}.issubset(df.columns):
            continue

        # Normalize company IDs before grouping so mixed casing/spacing
        # does not split one company into multiple coverage groups.
        normalized_company_ids = df["company_id"].map(normalize_ticker)
        working = df.assign(_normalized_company_id=normalized_company_ids)
        working = working[working["_normalized_company_id"].notna()]

        for company_id, group in working.groupby("_normalized_company_id"):
            # TTM is not an annual reporting year and must not count toward
            # the minimum five-year annual coverage requirement.
            valid_years = {
                normalized_year
                for value in group["year"].dropna()
                if (normalized_year := normalize_year(value)) is not None
            }

            if len(valid_years) < 5:
                _add_issue(
                    issues, "DQ-16",
                    field="year",
                    issue=(
                        f"Company has only {len(valid_years)} years "
                        f"of records in {table_name}; minimum is 5."
                    ),
                    severity="WARNING",
                    company_id=company_id,
                )

    return pd.DataFrame(issues, columns=FAILURE_COLUMNS)


def save_validation_failures(issues, output_path="output/validation_failures.csv"):
    """Save validation issues to a CSV file."""

    from pathlib import Path

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    issues.to_csv(output_path, index=False)

    return output_path
