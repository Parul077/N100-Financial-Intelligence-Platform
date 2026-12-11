
import pandas as pd
import pytest

from src.etl import validator
from src.etl.validator import validate_data, save_validation_failures



@pytest.fixture
def valid_data():
    """Create valid sample data with 5 years of financial records."""

    years = [
        "2019-03",
        "2020-03",
        "2021-03",
        "2022-03",
        "2023-03",
    ]

    companies = pd.DataFrame({
        "id": ["ABC", "XYZ"],
    })

    pnl = pd.DataFrame([
        {
            "company_id": company,
            "year": year,
            "sales": 100,
            "operating_profit": 20,
            "opm_percentage": 20,
            "tax_percentage": 25,
            "dividend_payout": 30,
            "net_profit": 15,
            "eps": 10,
        }
        for company in ["ABC", "XYZ"]
        for year in years
    ])

    balance = pd.DataFrame([
        {
            "company_id": company,
            "year": year,
            "total_assets": 100,
            "total_liabilities": 100,
            "fixed_assets": 40,
        }
        for company in ["ABC", "XYZ"]
        for year in years
    ])

    cashflow = pd.DataFrame([
        {
            "company_id": company,
            "year": year,
            "operating_activity": 50,
            "investing_activity": -20,
            "financing_activity": -10,
            "net_cash_flow": 20,
        }
        for company in ["ABC", "XYZ"]
        for year in years
    ])

    documents = pd.DataFrame({
        "company_id": ["ABC"],
        "year": ["2023-03"],
        "annual_report": ["https://example.com/report.pdf"],
    })

    sectors = pd.DataFrame({
        "company_id": ["ABC", "XYZ"],
        "broad_sector": ["Technology", "Healthcare"],
    })

    return {
        "companies.xlsx": companies,
        "profitandloss.xlsx": pnl,
        "balancesheet.xlsx": balance,
        "cashflow.xlsx": cashflow,
        "documents.xlsx": documents,
        "sectors.xlsx": sectors,
    }



def test_valid_data_has_no_issues(valid_data):
    issues = validate_data(valid_data)

    assert issues.empty


def test_dq01_duplicate_company_id():
    data = {
        "companies.xlsx": pd.DataFrame({
            "id": ["ABC", "ABC"],
        })
    }

    issues = validate_data(data)

    assert "DQ-01" in issues["rule_id"].values
    assert "CRITICAL" in issues["severity"].values
    assert set(issues.loc[issues["rule_id"] == "DQ-01", "company_id"]) == {"ABC"}


def test_dq02_duplicate_company_year(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"] = pd.concat(
        [
            data["profitandloss.xlsx"],
            data["profitandloss.xlsx"].iloc[[0]],
        ],
        ignore_index=True,
    )

    issues = validate_data(data)

    assert "DQ-02" in issues["rule_id"].values


def test_dq03_orphan_company_id(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"].loc[0, "company_id"] = "UNKNOWN"

    issues = validate_data(data)

    assert "DQ-03" in issues["rule_id"].values


def test_dq03_missing_company_id_is_critical(valid_data):
    data = valid_data.copy()
    data["profitandloss.xlsx"].loc[0, "company_id"] = None

    issues = validate_data(data)
    dq03 = issues[issues["rule_id"] == "DQ-03"]

    assert not dq03.empty
    assert "CRITICAL" in dq03["severity"].values
    assert "missing" in dq03.iloc[0]["issue"].lower()


def test_dq04_balance_sheet_mismatch(valid_data):
    data = valid_data.copy()

    data["balancesheet.xlsx"].loc[0, "total_liabilities"] = 90

    issues = validate_data(data)

    assert "DQ-04" in issues["rule_id"].values


def test_dq05_opm_mismatch(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"].loc[0, "opm_percentage"] = 50

    issues = validate_data(data)

    assert "DQ-05" in issues["rule_id"].values


def test_dq06_non_positive_sales(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"].loc[0, "sales"] = 0

    issues = validate_data(data)

    assert "DQ-06" in issues["rule_id"].values


def test_dq07_invalid_year(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"].loc[0, "year"] = "invalid-year"

    issues = validate_data(data)

    assert "DQ-07" in issues["rule_id"].values


def test_dq07_ttm_is_accepted_as_special_reporting_period(valid_data):
    data = valid_data.copy()
    data["profitandloss.xlsx"].loc[0, "year"] = "TTM"

    issues = validate_data(data)

    assert "DQ-07" not in issues["rule_id"].values


def test_dq08_invalid_ticker_length(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"].loc[0, "company_id"] = "A"

    issues = validate_data(data)

    assert "DQ-08" in issues["rule_id"].values


def test_dq09_net_cash_mismatch(valid_data):
    data = valid_data.copy()

    data["cashflow.xlsx"].loc[0, "net_cash_flow"] = 100

    issues = validate_data(data)

    assert "DQ-09" in issues["rule_id"].values


def test_dq10_negative_fixed_assets(valid_data):
    data = valid_data.copy()

    data["balancesheet.xlsx"].loc[0, "fixed_assets"] = -10

    issues = validate_data(data)

    assert "DQ-10" in issues["rule_id"].values


def test_dq11_tax_rate_out_of_range(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"].loc[0, "tax_percentage"] = 70

    issues = validate_data(data)

    assert "DQ-11" in issues["rule_id"].values


def test_dq12_dividend_payout_exceeds_cap(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"].loc[0, "dividend_payout"] = 250

    issues = validate_data(data)

    assert "DQ-12" in issues["rule_id"].values


def test_dq13_invalid_annual_report_url_is_warning(valid_data, monkeypatch):
    monkeypatch.setattr(validator, "_check_url", lambda url: False)

    issues = validate_data(valid_data, check_urls=True)
    dq13 = issues[issues["rule_id"] == "DQ-13"]

    assert len(dq13) == 1
    assert dq13.iloc[0]["severity"] == "WARNING"


def test_dq14_eps_sign_mismatch(valid_data):
    data = valid_data.copy()

    data["profitandloss.xlsx"].loc[0, "eps"] = -5

    issues = validate_data(data)

    assert "DQ-14" in issues["rule_id"].values


def test_dq15_exact_balance_check(valid_data):
    data = valid_data.copy()

    data["balancesheet.xlsx"].loc[0, "total_liabilities"] = 99

    issues = validate_data(data)

    assert "DQ-15" in issues["rule_id"].values
    assert "INFO" in issues.loc[
        issues["rule_id"] == "DQ-15", "severity"
    ].values


def test_dq16_insufficient_year_coverage():
    data = {
        "companies.xlsx": pd.DataFrame({"id": ["ABC"]}),
        "profitandloss.xlsx": pd.DataFrame({
            "company_id": ["ABC", "ABC", "ABC"],
            "year": ["2021-03", "2022-03", "2023-03"],
        }),
    }

    issues = validate_data(data)

    assert "DQ-16" in issues["rule_id"].values


def test_dq16_ttm_does_not_count_as_an_annual_year():
    data = {
        "companies.xlsx": pd.DataFrame({"id": ["ABC"]}),
        "profitandloss.xlsx": pd.DataFrame({
            "company_id": ["ABC"] * 5,
            "year": ["2020-03", "2021-03", "2022-03", "2023-03", "TTM"],
        }),
    }

    issues = validate_data(data)
    dq16 = issues[issues["rule_id"] == "DQ-16"]

    assert len(dq16) == 1
    assert "4 years" in dq16.iloc[0]["issue"]


def test_dq16_groups_company_ids_after_normalization():
    data = {
        "companies.xlsx": pd.DataFrame({"id": ["ABC"]}),
        "profitandloss.xlsx": pd.DataFrame({
            "company_id": ["abc", " ABC ", "Abc", "ABC", "abc"],
            "year": ["2019-03", "2020-03", "2021-03", "2022-03", "2023-03"],
        }),
    }

    issues = validate_data(data)

    assert "DQ-16" not in issues["rule_id"].values


def test_save_validation_failures(tmp_path):
    issues = pd.DataFrame([
        {
            "rule_id": "DQ-01",
            "company_id": "ABC",
            "year": None,
            "field": "id",
            "issue": "Duplicate company ID",
            "severity": "CRITICAL",
        }
    ])

    output_file = tmp_path / "output" / "validation_failures.csv"

    saved_path = save_validation_failures(issues, output_file)

    assert saved_path.exists()

    saved_data = pd.read_csv(saved_path)

    assert len(saved_data) == 1
    assert saved_data.loc[0, "rule_id"] == "DQ-01"
